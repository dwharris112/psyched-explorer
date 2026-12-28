"""Plays the game without Unreal, twice: once by running the nodes that the setup draws in BP_Witch,
and once with the editor's understudy. Both must do the same, and the transformation must run through.

The stand-in engine only knows what the nodes need: a clock, keys, a walking capsule and the three ground
meshes. It shows that the graph is wired correctly, not that Unreal draws or plays it.
"""
import gc
import math
import os
import sys
import tempfile
import types
import weakref

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "preview")]
import fake_unreal  # noqa: E402
from fake_unreal import Vec  # noqa: E402

world = fake_unreal.install(tempfile.mkdtemp())
u, setup = world.unreal, world.setup
import psyche_blueprint  # noqa: E402
import psyche_logic  # noqa: E402
import psyche_play  # noqa: E402
from preview import World  # noqa: E402

GROUND = World()
INFO = setup.INFO


class Engine:
    """Position, keys and clocks. One step is one frame."""

    def __init__(self):
        x, y, z = INFO["start"]
        self.at, self.speed, self.yaw, self.facing = [x, y, z + psyche_logic.FEET], [0.0, 0.0], 10.0, 0.0
        self.scalars, self.vectors = dict(setup.SCALARS), dict(setup.VECTORS)
        self.keys, self.new_keys, self.mouse, self.push = set(), set(), (0.0, 0.0), [0.0, 0.0]
        self.dt, self.sounds, self.loud, self.mix, self.boom, self.jumps, self.level = 1 / 60, [], {}, 0, 0.0, 0, None

    def trace(self, x, y, top):
        below = 6000.0 - top
        mesh = {0: GROUND.rest, 20000: GROUND.middle, 40000: GROUND.other}[round(below)]
        z, n = mesh.hit(x, y)
        return Vec(x, y, z - below), Vec(*n)

    def frame(self, held=(), pressed=(), mouse=(0.0, 0.0)):
        self.keys, self.new_keys, self.mouse = set(held) | set(pressed), set(pressed), mouse

    def move(self):
        size = math.hypot(*self.push)
        k = 520.0 / max(1.0, size)
        self.speed = [self.push[0] * k, self.push[1] * k]
        self.push = [0.0, 0.0]
        self.at[0] += self.speed[0] * self.dt
        self.at[1] += self.speed[1] * self.dt
        self.at[2] = GROUND.rest.hit(*self.at[:2])[0] + psyche_logic.FEET


MUSHROOMS = [(x, y, z + psyche_logic.FEET) for x, y, z in INFO["edible"]]


class Graph:
    """Runs a drawn graph the way Unreal does: nodes with execution pins once, in order, keeping their outputs;
    the others are worked out again each time somebody asks."""

    def __init__(self, nodes, engine):
        self.nodes, self.e, self.kept, self.steps = nodes, engine, {}, 0
        self.tick = next(n for n in nodes if n.ref == "event ReceiveTick")
        self.timeline = next(n for n in nodes if n.ref == "timeline")
        self.playing = None

    def pin(self, node, name, default=None):
        if name in node.links:
            source, out = node.links[name]
            return self.out(source)[out]
        return node.values.get(name, default)

    def out(self, node):
        if node.runs:
            assert node in self.kept, node.ref + " is read before it ran"
            return self.kept[node]
        return self.work(node)

    def follow(self, node, name):
        step = node.next.get(name)
        while step:
            node, name = step
            self.steps += 1
            assert self.steps < 5000, "the graph runs in a circle"
            if node.ref == "timeline":
                assert name == "PlayFromStart"
                self.playing = 0.0
                return
            if node.ref == "branch":
                step = node.next.get("then" if self.pin(node, "Condition") else "else")
                continue
            self.kept[node] = self.work(node)
            step = node.next.get("then")

    def run(self):
        self.steps, e = 0, self.e
        self.follow(self.tick, "then")
        if self.playing is not None:        # a new Timeline lasts five seconds
            self.playing += e.dt
            self.follow(self.timeline, "Update")
            if self.playing >= 5.0:
                self.playing = None
                self.follow(self.timeline, "Finished")

    def work(self, node):
        e, short = self.e, node.ref.split(".")[-1]
        p = lambda name, default=0.0: self.pin(node, name, default)     # noqa: E731
        one = lambda v: {"ReturnValue": v}                              # noqa: E731
        two = {"Add_DoubleDouble": lambda a, b: a + b, "Subtract_DoubleDouble": lambda a, b: a - b, "Multiply_DoubleDouble": lambda a, b: a * b, "Divide_DoubleDouble": lambda a, b: a / b if b else 0.0,
               "Greater_DoubleDouble": lambda a, b: a > b, "GreaterEqual_DoubleDouble": lambda a, b: a >= b, "Less_DoubleDouble": lambda a, b: a < b, "FMin": min, "FMax": max,
               "BooleanAND": lambda a, b: a and b, "BooleanOR": lambda a, b: a or b}
        if short in two:
            return one(two[short](p("A"), p("B")))
        if short in ("Sin", "Cos", "Sqrt"):
            return one(getattr(math, short.lower())(p("A")))
        if short == "Abs":
            return one(abs(p("A")))
        if short == "FFloor":
            return one(math.floor(p("A")))
        if short == "Conv_IntToDouble":
            return one(float(p("InInt")))
        if short == "FClamp":
            return one(max(p("Min"), min(p("Max"), p("Value"))))
        if short == "Lerp":
            return one(p("A") + (p("B") - p("A")) * p("Alpha"))
        if short == "MapRangeClamped":
            k = max(0.0, min(1.0, (p("Value") - p("InRangeA")) / (p("InRangeB") - p("InRangeA"))))
            return one(p("OutRangeA") + (p("OutRangeB") - p("OutRangeA")) * k)
        if short == "FInterpTo":
            return one(p("Current") + (p("Target") - p("Current")) * max(0.0, min(1.0, p("DeltaTime") * p("InterpSpeed"))))
        if short == "SelectFloat":
            return one(p("A") if p("bPickA", False) else p("B"))
        if short == "MakeColor":
            return one(tuple(p(k) for k in "RGBA"))
        if short == "BreakColor":
            return dict(zip("RGBA", p("InColor")))
        if short == "MakeVector":
            return one(Vec(p("X"), p("Y"), p("Z")))
        if short == "BreakVector":
            v = p("InVec")
            return {"X": v.x, "Y": v.y, "Z": v.z}
        if short == "MakeRotator":
            return one((p("Roll"), p("Pitch"), p("Yaw")))
        if short == "BreakRotator":
            return dict(zip(("Roll", "Pitch", "Yaw"), p("InRot")))
        if short in ("GetForwardVector", "GetRightVector"):
            a = math.radians(p("InRot")[2] + (90 if short == "GetRightVector" else 0))
            return one(Vec(math.cos(a), math.sin(a), 0))
        if short == "VSizeXY":
            return one(math.hypot(p("A").x, p("A").y))
        if short in ("GetScalarParameterValue", "GetVectorParameterValue"):
            return one((e.scalars if "Scalar" in short else e.vectors)[p("ParameterName")])
        if short in ("SetScalarParameterValue", "SetVectorParameterValue"):
            where = e.scalars if "Scalar" in short else e.vectors
            assert p("ParameterName") in where, p("ParameterName")
            where[p("ParameterName")] = p("ParameterValue")
            return {}
        if short == "GetWorldDeltaSeconds":
            return one(e.dt)
        if short in ("GetPlayerController", "GetPlayerCameraManager"):
            return one(short)
        if short == "GetAllActorsWithTag":
            assert p("Tag") == "EdibleMushroom"
            return {"OutActors": MUSHROOMS}
        if short == "FindNearestActor":
            o = p("Origin")
            best = min(p("ActorsToCheck"), key=lambda m: math.dist(m, (o.x, o.y, o.z)))
            return {"ReturnValue": best, "Distance": math.dist(best, (o.x, o.y, o.z))}
        if short == "K2_GetActorLocation":
            return one(Vec(*(p("self") if "self" in node.links else e.at)))
        if short == "GetVelocity":
            return one(Vec(*e.speed, 0))
        if short == "GetControlRotation":
            return one((0.0, 0.0, e.yaw))
        if short in ("IsInputKeyDown", "WasInputKeyJustPressed"):
            return one(p("Key") in (e.keys if short == "IsInputKeyDown" else e.new_keys))
        if short == "GetInputMouseDelta":
            return {"DeltaX": e.mouse[0], "DeltaY": e.mouse[1]}
        if short == "GetInputAnalogStickState":
            assert p("WhichStick") in ("CAS_LeftStick", "CAS_RightStick")
            return {"StickX": 0.0, "StickY": 0.0}
        if short == "CanJump":
            return one(True)
        if short == "LineTraceSingle":
            spot, normal = e.trace(p("Start").x, p("Start").y, p("Start").z)
            assert p("End").z < spot.z < p("Start").z
            return {"OutHit": (spot, normal), "ReturnValue": True}
        if short == "BreakHitResult":
            return dict(zip(("ImpactPoint", "ImpactNormal"), p("Hit")))
        if short == "AddMovementInput":
            v = p("WorldDirection")
            e.push[0] += v.x * p("ScaleValue")
            e.push[1] += v.y * p("ScaleValue")
        elif short == "AddControllerYawInput":
            e.yaw += p("Val") * 2.5
        elif short == "Jump":
            e.jumps += 1
        elif short == "PlaySoundAtLocation":
            e.sounds.append(p("Sound").split(".")[-1])
        elif short == "PushSoundMixModifier":
            e.mix += 1
        elif short == "SetSoundMixClassOverride":
            e.loud[p("InSoundClass").split(".")[-1]] = (p("Volume"), p("Pitch"))
        elif short == "OpenLevel":
            e.level = p("LevelName")
        elif short == "Boom":
            return {"Boom": "Boom"}
        elif short == "K2_SetRelativeLocation":
            assert p("self") == "Boom"
            e.boom = p("NewLocation").z
        elif short == "GetCameraLocation":
            return one(Vec(e.at[0] - 300, e.at[1], e.at[2] + 60))
        elif short not in ("AddControllerPitchInput", "StopJumping"):
            raise AssertionError("the test does not know " + node.ref)
        return {}


REAL = psyche_play.Runner


def understudy(e):
    """psyche_play.Runner with its engine calls pointed at the stand-in."""
    r = REAL.__new__(REAL)
    r.assets = setup.asset_paths()
    direct = dict(
        get=lambda n: e.scalars[n], set=lambda n, v: e.scalars.__setitem__(n, float(v)), set4=lambda n, *v: e.vectors.__setitem__(n, tuple(float(x) for x in v)), get4=lambda n: e.vectors[n],
        delta=lambda: e.dt, place=lambda: tuple(e.at), speed=lambda: math.hypot(*e.speed), on_ground=lambda: True, look_yaw=lambda: e.yaw,
        key=lambda n: n in e.keys, pressed=lambda n: n in e.new_keys, mouse=lambda: e.mouse, stick=lambda left: (0.0, 0.0), sound=lambda n, v, p: e.sounds.append(n),
        open_sound_mix=lambda: setattr(e, "mix", e.mix + 1), loudness=lambda n, v, p: e.loud.__setitem__("SC_" + n, (max(v, 0.0001), p)),
        camera_place=lambda: e.vectors.__setitem__("CameraPos", (e.at[0] - 300, e.at[1], e.at[2] + 60, 0)), raise_camera=lambda h: setattr(e, "boom", h), restart=lambda: setattr(e, "level", setup.MAP),
        turn=lambda y, p: setattr(e, "yaw", e.yaw + y * 2.5), jump=lambda on: setattr(e, "jumps", e.jumps + bool(on)))

    def ground(x, y, below):
        spot, n = e.trace(x, y, 6000.0 - below)
        return spot.z + below, -n.x / n.z, -n.y / n.z

    def walk(yaw, ahead, aside):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        e.push[0] += c * ahead - s * aside
        e.push[1] += s * ahead + c * aside

    def mushroom():
        best = min(MUSHROOMS, key=lambda m: math.dist(m, e.at))
        return (math.dist(best, e.at), *best)
    r.__dict__.update(direct, ground=ground, walk=walk, mushroom=mushroom)
    return r


bp = u.BlueprintEditorLibrary
count, skipped = psyche_blueprint.draw(types.SimpleNamespace(name="graph"), setup.asset_paths(), INFO)
assert not skipped, skipped
one, two = Engine(), Engine()
graph, runner = Graph(bp.nodes, one), understudy(two)
goal, checks, eaten_at, prompt, worst = MUSHROOMS[0], 0, None, 0.0, (0.0, "")
STAGES = {}
for k in range(60 * 34):
    for e in (one, two):
        away = math.hypot(goal[0] - e.at[0], goal[1] - e.at[1])
        held, pressed, mouse = set(), set(), (0.0, 0.0)
        if e.scalars["Started"] < 0.5:
            want = math.degrees(math.atan2(goal[1] - e.at[1], goal[0] - e.at[0]))
            mouse = (max(-4.0, min(4.0, (want - e.yaw) * 0.3)), 0.0)
            if away > 120:
                held.add("W")
            elif k % 60 == 0:
                pressed.add("E")
        else:
            held |= {"W"} if k % 400 < 300 else {"W", "D", "LeftShift"}
            mouse = (0.6, 0.1)
        if k == 100:
            held.add("SpaceBar")
        e.frame(held, pressed, mouse)
    graph.run()
    psyche_logic.tick(runner, INFO)
    prompt = max(prompt, one.scalars["Prompt"])
    if one.scalars["Started"] > 0.5 and eaten_at is None:
        eaten_at = k / 60
    for e in (one, two):
        e.move()
    # The Blueprint's Timeline moves on after the tick, the understudy inside it, so clocks may be a frame apart.
    if k % 30 == 0:
        for name in one.scalars:
            gap = abs(one.scalars[name] - two.scalars[name])
            if name not in ("PoseFrame", "LastStep"):
                scale = {"FogDist": 1000.0, "Clock": 5, "FlowPhase": 5, "Stride": 20.0, "ShownSpeed": 100.0, "Lift": 30.0, "Heartbeat": 1.0, "Seconds": 1.0}.get(name, 1.0)
                worst = max(worst, (gap / scale, name))
                assert gap <= 0.04 * scale, (k, name, one.scalars[name], two.scalars[name])
        checks += 1
    t = one.scalars["Seconds"]
    if eaten_at is not None:
        # What the materials get against the curves and the ground meshes themselves.
        STAGES[round(t)] = {n: one.scalars[n] for n in ("Morph", "SkyPink", "Faces", "Watchers")}
        if k % 45 == 0:
            for name in ("Morph", "Breath", "Palette", "SkyOrange"):
                assert abs(one.scalars[name] - GROUND.curve(name, t)) < 0.03, name

assert prompt > 0.9, "the hint never showed"
assert eaten_at is not None and one.scalars["Seconds"] == 20.0, "the transformation did not finish"
assert one.sounds.count("S_Bite") == 1 and one.sounds.count("S_Step") > 20 and one.mix == 1 and one.jumps > 0
assert one.loud["SC_Birds"][0] < 0.001 and one.loud["SC_OtherAir"][0] > 0.9
assert one.vectors["Eaten"][3] == 1.0 and one.level is None
x, y = one.at[:2]
z0, slope, rise, lift = GROUND.under(*one.vectors["PlayerPos"][:2], one.scalars["Morph"], one.scalars["Undulate"], one.vectors["Origin"], one.scalars["Clock"])
assert abs(lift - one.scalars["Lift"]) < 0.05 and abs(one.boom - lift - psyche_logic.CAMERA + psyche_logic.FEET) < 0.05, (lift, one.scalars["Lift"])
assert max(abs(a - b) for a, b in zip(one.vectors["GroundInfo"], (*slope, rise))) < 0.01
one.frame((), ("R",))
graph.run()
assert one.level == setup.MAP
print("played %d seconds with %d nodes: the mushroom was eaten after %.1f s, all four stages ran, and Blueprint and understudy agree (%d comparisons, largest gap %.4f in %s)" % (
    34, count, eaten_at, checks, *worst))


# ---- Play in the editor, with whoever Unreal puts in as the player. Unreal stops the editor when Python still
# holds the game's level as Play ends. Without Python's own tidying, everything must be gone after each tick.
gc.collect()
gc.disable()
Real = psyche_play.Runner
handed_out = []


class Thing:
    def __init__(self, kind, **what):
        self.kind = kind
        self.__dict__.update(what)
        handed_out.append(weakref.ref(self))

    def get_class(self): return types.SimpleNamespace(get_name=lambda: self.kind)


class Witch(Thing, u.Character):
    __getattr__ = None


class Play:
    """One press of Play. rules: the pawn that the game mode asks for."""

    def __init__(self, rules, stubborn=False, level="/Game/MushroomForest/Maps/UEDPIE_0_Forest.Forest"):
        self.pawn, self.rules, self.stubborn, self.level, self.ticks, self.told, self.shown, self.on = rules, rules, stubborn, level, 0, [], [], True
        self.engine = Engine()
        self.watch = psyche_play.Watch(setup.asset_paths(), INFO, lambda ok, text: self.told.append((ok, text)), lambda: "BP_WitchSimple_C")

    def person(self):
        def gone(): self.pawn = None
        return None if self.pawn is None else Witch(self.pawn) if "Witch" in self.pawn else Thing(self.pawn, destroy_actor=gone)

    def mode(self):
        def restart(player):
            assert self.pawn is None, "the old player has to go first"
            self.pawn = "DefaultPawn" if self.stubborn else self.rules
        return Thing("BP_ForestGameMode_C", get_editor_property=lambda k: self.rules, set_editor_property=lambda k, v: setattr(self, "rules", v), restart_player=restart)

    def runner(self, w, assets, refused):
        r = understudy(self.engine)
        r.world, r.refused, r.pawn, r.player = w, refused, self.person(), Thing("PlayerController", un_possess=lambda: None)
        handed_out.append(weakref.ref(r))
        r.ready = lambda pawn=isinstance(r.pawn, u.Character): pawn
        return r

    def run(self, frames):
        psyche_play.Runner = self.runner
        psyche_play.GS = types.SimpleNamespace(get_time_seconds=lambda w: self.ticks / 60, get_game_mode=lambda w: self.mode(), get_player_pawn=lambda w, i: self.person())
        u.get_editor_subsystem = lambda c: types.SimpleNamespace(get_game_world=lambda: Thing("World", get_path_name=lambda: self.level) if self.on else None)
        u.SystemLibrary.print_string = lambda w, text, *a: self.shown.append(text)
        for _ in range(frames):
            self.ticks += 1
            self.watch(1 / 60)
            held = [t().kind if isinstance(t(), Thing) else "Runner" for t in handed_out if t() is not None]
            assert not held, "the editor script holds on to %s" % held
            handed_out.clear()
        assert not self.watch.broken, self.told
        return self

    def moved(self): return self.engine.scalars["Heartbeat"]


def said(play): return " | ".join(text for _, text in play.told)


# The simple witch is moved by the editor script.
right = Play("BP_WitchSimple_C").run(60)
assert right.moved() > 30 and "the editor script moves her" in said(right) and not right.shown
right.on = False
right.run(1)
assert right.watch.mine is None
# What happened in a real Unreal: the game starts with its flying default pawn, which cannot even stop jumping.
flying = Play("DefaultPawn").run(60)
assert flying.pawn == "BP_WitchSimple_C" and flying.moved() > 30 and "started with DefaultPawn" in said(flying) and "put her in" in said(flying)
nobody = Play(None).run(60)
assert nobody.pawn == "BP_WitchSimple_C" and nobody.moved() > 30
# If even that fails, the player is told, and nothing breaks.
stuck = Play("DefaultPawn", stubborn=True).run(60)
assert stuck.moved() == 0 and any("The witch is missing" in t for t in stuck.shown) and len(stuck.shown) == 1
# Another level is left alone.
away = Play("DefaultPawn", level="/Game/Somewhere/UEDPIE_0_Town.Town").run(60)
assert away.pawn == "DefaultPawn" and away.moved() == 0 and "not the forest" in away.shown[0]


# A step that Unreal refuses is written down once, and the game goes on.
class Fussy(Real):
    calls = 0

    @psyche_play.soft()
    def sound(self, name, volume, pitch):
        Fussy.calls += 1
        raise TypeError("no such sound")


why = {}
for _ in range(5):
    Fussy(None, {"collection": "x.x"}, why).sound("S_Step", 1, 1)
assert Fussy.calls == 1 and "no such sound" in why["sound"]
print("the editor script moves the simple witch, puts her in when the game starts without her, and lets go of the level after every tick")
