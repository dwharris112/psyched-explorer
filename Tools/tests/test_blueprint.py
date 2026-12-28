"""Plays the game without Unreal, twice: once by running the nodes that the setup draws in the witch's Blueprint and in
BP_Home, and once with the editor's understudy. Both must do the same, from waking up to the end of the
transformation and the next morning.

The stand-in engine only knows what the nodes need: a clock, keys, a walking capsule and the three ground
meshes. It shows that the graph is wired correctly, not that Unreal draws or plays it.
"""
import gc
import json
import math
import os
import sys
import tempfile
import types
import weakref

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "preview"), os.path.join(HERE, "..", "home")]
import fake_unreal  # noqa: E402
from fake_unreal import Vec  # noqa: E402

world = fake_unreal.install(tempfile.mkdtemp())
u, setup = world.unreal, world.setup
import psyche_blueprint  # noqa: E402
import psyche_body  # noqa: E402
import psyche_files  # noqa: E402
import psyche_home  # noqa: E402
import psyche_logic  # noqa: E402
import psyche_moves  # noqa: E402
import psyche_parts  # noqa: E402
import psyche_play  # noqa: E402
from preview import Ground, World  # noqa: E402

INFO, HOME, WORDS = setup.INFO, setup.HOME, setup.WORDS
with open(os.path.join(setup.PROJECT, "SourceArt", "Quest", "places.json"), encoding="utf-8") as f:
    QUEST_VIEWS = json.load(f)["views"]
SOLID = {m.name: Ground(m) for m in psyche_files.read(os.path.join(HERE, "..", "..", "SourceArt", "Home", "Solid.mesh")) if m.name not in ("CollisionHome", "CollisionDoor")}


class Floors:
    """One of the copies of the ground, with the floor of the house on it."""

    def __init__(self, ground): self.ground = ground

    def hit(self, x, y):
        a, b = self.ground.hit(x, y), SOLID["CollisionGroundHome"].hit(x, y)
        return b if b[0] and b[0] > a[0] else a


GROUND = World()
GROUND.rest, GROUND.middle, GROUND.other = Floors(GROUND.rest), Floors(SOLID["CollisionGroundMiddleb"]), Floors(Ground(psyche_files.read(os.path.join(HERE, "..", "..", "SourceArt", "Quest", "Hill.mesh"))[0]))


class Engine:
    """Position, keys and clocks. One step is one frame."""

    def __init__(self):
        # What a saved game keeps. This one goes on without the start menu, which has its own test: test_menu.py.
        self.disk = {"PsychedExplorer": {n: float(n == "Straight") for n in psyche_parts.progress()}}
        self.reload()

    def reload(self):
        """What opening the map again does: everything is new, apart from the disk."""
        x, y, z = INFO["start"]
        self.at, self.speed, self.yaw, self.pitch, self.facing = [x, y, z + psyche_logic.FEET], [0.0, 0.0], 10.0, -10.0, 0.0
        self.rises, self.flying, self.jumping, self.wall, self.camera, self.fov = 0.0, False, False, None, 0.0, 0.0
        self.scalars, self.vectors = ({n: v for found in setup.collections() for n, v in found[k].items()} for k in (1, 2))
        self.view, self.views, self.dark, self.door, self.things, self.close_up = "her", [], None, True, False, None
        self.keys, self.new_keys, self.mouse, self.push = set(), set(), (0.0, 0.0), [0.0, 0.0]
        self.dt, self.sounds, self.loud, self.mix, self.boom, self.jumps, self.level = 1 / 30, [], {}, 0, 0.0, 0, None

    def trace(self, x, y, top):
        below = 6000.0 - top
        mesh = {0: GROUND.rest, 20000: GROUND.middle, 40000: GROUND.other, 60000: SOLID["CollisionTrail"]}[round(below)]
        z, n = mesh.hit(x, y)
        if round(below) == 60000 and not z:
            return None
        return Vec(x, y, z - below), Vec(*n)

    def frame(self, held=(), pressed=(), mouse=(0.0, 0.0)):
        self.keys, self.new_keys, self.mouse = set(held) | set(pressed), set(pressed), mouse

    def shut(self, what, on):
        if what == TAGS["CabinDoor"][0]:
            self.door = on
        else:
            assert what == TAGS["QuestSolid"][0]
            self.things = on

    def look_through(self, target, seconds):
        self.view = target if target == "her" else CAMERAS[target]
        self.views.append((self.view, seconds))

    def move(self):
        """Roughly what Unreal's character movement does with these settings."""
        m, size, dt = psyche_body.MOVEMENT, math.hypot(*self.push), self.dt
        k = m["max_walk_speed"] / max(1.0, size)
        dx, dy = self.push[0] * k - self.speed[0], self.push[1] * k - self.speed[1]
        most = (m["max_acceleration"] * min(1.0, size) if size else m["braking_deceleration_walking"] + 2 * m["braking_friction"] * math.hypot(*self.speed)) * dt
        part = min(1.0, most / max(1e-6, math.hypot(dx, dy)))
        self.speed = [self.speed[0] + dx * part, self.speed[1] + dy * part]
        if size > 0.01:
            turn = (math.degrees(math.atan2(self.push[1], self.push[0])) - self.facing + 180) % 360 - 180
            self.facing += max(-psyche_body.TURNS * dt, min(psyche_body.TURNS * dt, turn))
        self.push = [0.0, 0.0]
        self.at[0] += self.speed[0] * dt
        self.at[1] += self.speed[1] * dt
        floor = GROUND.rest.hit(*self.at[:2])[0] + psyche_logic.FEET
        if self.jumping and not self.flying:
            self.flying, self.rises, self.jumps = True, m["jump_z_velocity"], self.jumps + 1
        if self.flying:
            self.rises -= 980 * m["gravity_scale"] * dt
            self.at[2] += self.rises * dt
        if not self.flying or self.at[2] <= floor:
            self.at[2], self.rises, self.flying = floor, 0.0, False

    def ball(self, what, start, end, radius):
        """How far a ball gets. what: ground, or things (only a wall that the test puts there)."""
        far = math.dist((start.x, start.y, start.z), (end.x, end.y, end.z))
        if what == "things":
            return self.wall if self.wall is not None and self.wall < far else None
        for k in range(1, 9):
            x, y, z = (a + (b - a) * k / 8 for a, b in ((start.x, end.x), (start.y, end.y), (start.z, end.z)))
            if z - radius < GROUND.rest.hit(x, y)[0]:
                return far * k / 8
        return None


import psyche_journal  # noqa: E402

PAGE, CELLS = psyche_journal.index, psyche_journal.CELLS


def spot(x, y, z): return x, y, z + psyche_logic.FEET


MUSHROOMS = [spot(*HOME["first"])]
THINGS = {spot(x, y, HOME["site"]["at"][2]): name for name, (x, y) in HOME["things"].items()}
CAMERAS = {tuple(p[:3]): name for name, p in {**HOME["views"], **QUEST_VIEWS}.items()}
TAGS = {"Curious": list(psyche_body.THINGS.values()), "CuriousThere": [tuple(w["at"]) for w in INFO["watchers"]], "EdibleMushroom": MUSHROOMS, "Interactable": list(THINGS), "CabinDoor": [(0.0, 0.0, 0.0)], "QuestSolid": [(0.0, 0.0, 1.0)], **{"View" + name: [place] for place, name in CAMERAS.items()}}


def yaw_to(x, y, tx, ty): return math.degrees(math.atan2(ty - y, tx - x))


class Graph:
    """Runs a drawn graph the way Unreal does: nodes with execution pins once, in order, keeping their outputs;
    the others are worked out again each time somebody asks."""

    def __init__(self, nodes, engine):
        self.nodes, self.e, self.kept, self.steps = nodes, engine, {}, 0
        self.tick = next(n for n in nodes if n.ref == "event ReceiveTick")
        self.timeline = next((n for n in nodes if n.ref == "timeline"), None)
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
            assert self.steps < 9000, "the graph runs in a circle"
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
        if node.ref.startswith("get "):
            return {short.split()[-1]: self.pin(node, "self")[short.split()[-1]]}
        if node.ref.startswith("set "):
            self.pin(node, "self")[short.split()[-1]] = self.pin(node, short.split()[-1])
            return {}
        if node.ref.startswith("cast "):
            return {"AsSG Player Progress": self.pin(node, "Object")}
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
        if short == "GetSubstring":
            return one(p("SourceString", "")[max(p("StartIndex"), 0):][:p("Length")] if p("StartIndex") >= 0 else "")
        if short == "TrimTrailing":
            return one(p("SourceString", "").rstrip())
        if short == "Conv_StringToName":
            return one(p("InString", ""))
        if short == "Conv_StringToDouble":
            return one(float(p("InString", "") or 0.0))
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
            a, up = math.radians(p("InRot")[2] + (90 if short == "GetRightVector" else 0)), math.radians(0 if short == "GetRightVector" else p("InRot")[1])
            return one(Vec(math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))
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
            return {"OutActors": TAGS[p("Tag")]}
        if short == "FindNearestActor":
            o = p("Origin")
            assert (o.x, o.y) == tuple(e.at[:2]), "distances are counted from the player"
            best = min(p("ActorsToCheck"), key=lambda m: math.dist(m, (o.x, o.y, o.z)))
            return {"ReturnValue": best, "Distance": math.dist(best, (o.x, o.y, o.z))}
        if short == "K2_GetActorLocation":
            who = p("self") if "self" in node.links else "her"
            return one(Vec(*(e.at if who == "her" else who)))
        if short == "GetPlayerPawn":
            return one("her")
        if short == "FindLookAtRotation":
            a, b = p("Start"), p("Target")
            return one((0.0, math.degrees(math.atan2(b.z - a.z, math.hypot(b.x - a.x, b.y - a.y))), yaw_to(a.x, a.y, b.x, b.y)))
        if short == "ActorHasTag":
            return one(THINGS[p("self")] == p("Tag"))
        if short == "DoesSaveGameExist":
            return one(p("SlotName") in e.disk)
        if short == "LoadGameFromSlot":
            return one(dict(e.disk[p("SlotName")]))
        if short == "CreateSaveGameObject":
            assert p("SaveGameClass").endswith(".SG_PlayerProgress_C")
            return one({n: 0.0 for n in psyche_parts.progress()})
        if short == "GetVelocity":
            return one(Vec(*e.speed, e.rises))
        if short == "K2_GetActorRotation":
            return one((0.0, 0.0, e.facing))
        if short == "NormalizedDeltaRotator":
            return one(tuple((a - b + 180) % 360 - 180 for a, b in zip(p("A"), p("B"))))
        if short in ("SphereTraceSingle", "SphereTraceSingleByProfile"):
            assert short == "SphereTraceSingle" or p("ProfileName") == "Pawn"
            away = e.ball("ground" if short == "SphereTraceSingle" else "things", p("Start"), p("End"), p("Radius"))
            return {"OutHit": (None, None, away), "ReturnValue": away is not None}
        if short == "GetControlRotation":
            return one((0.0, e.pitch % 360.0, e.yaw))
        if short in ("IsInputKeyDown", "WasInputKeyJustPressed"):
            return one(p("Key") in (e.keys if short == "IsInputKeyDown" else e.new_keys))
        if short == "GetInputMouseDelta":
            return {"DeltaX": e.mouse[0], "DeltaY": e.mouse[1]}
        if short == "GetInputAnalogStickState":
            assert p("WhichStick") in ("CAS_LeftStick", "CAS_RightStick")
            return {"StickX": 0.0, "StickY": 0.0}
        if short == "CanJump":
            return one(not e.flying)
        if short == "LineTraceSingle":
            found = e.trace(p("Start").x, p("Start").y, p("Start").z)
            if not found:
                return {"OutHit": None, "ReturnValue": False}
            spot, normal = found
            assert p("End").z < spot.z < p("Start").z
            return {"OutHit": (spot, normal, 0.0), "ReturnValue": True}
        if short == "BreakHitResult":
            return dict(zip(("ImpactPoint", "ImpactNormal", "Distance"), p("Hit") or (None, None, 0.0)))
        if short == "AddMovementInput":
            v = p("WorldDirection")
            e.push[0] += v.x * p("ScaleValue")
            e.push[1] += v.y * p("ScaleValue")
        elif short == "AddControllerYawInput":
            e.yaw += p("Val") * 2.5
        elif short == "AddControllerPitchInput":
            e.pitch = max(-89.0, min(89.0, e.pitch - p("Val") * 2.5))
        elif short in ("Jump", "StopJumping"):
            e.jumping = short == "Jump"
        elif short == "Camera":
            return {"Camera": "Camera"}
        elif short == "K2_SetRelativeLocation":
            assert p("self") == "Camera"
            e.camera = p("NewLocation").x
        elif short == "SetFieldOfView":
            e.fov = p("InFieldOfView")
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
        elif short == "K2_SetWorldLocation":
            assert p("self") == "Boom"
            e.boom = (p("NewLocation").x - e.at[0], p("NewLocation").y - e.at[1], p("NewLocation").z - e.at[2])
        elif short == "SetViewTargetWithBlend":
            assert p("BlendFunc") == "VTBlend_Cubic"
            e.look_through(p("NewViewTarget"), p("BlendTime"))
        elif short == "K2_SetActorLocationAndRotation":
            v = p("NewLocation")
            if node.links["self"][0].ref.endswith("GetPlayerPawn"):
                e.at, e.facing = [v.x, v.y, v.z], p("NewRotation")[2]
            else:
                e.close_up = (v.x, v.y, v.z, *p("NewRotation")[1:])
        elif short == "K2_SetActorRotation":
            e.facing = p("NewRotation")[2]
        elif short == "SetControlRotation":
            e.yaw, e.pitch = p("NewRotation")[2], p("NewRotation")[1]
        elif short == "SetActorEnableCollision":
            e.shut(p("self"), p("bNewActorEnableCollision"))
        elif short == "SetManualCameraFade":
            e.dark = p("InFadeAmount")
        elif short == "SaveGameToSlot":
            e.disk[p("SlotName")] = dict(p("SaveGameObject"))
        elif short == "GetCameraLocation":
            return one(Vec(e.at[0] - 300, e.at[1], e.at[2] + 60))
        else:
            raise AssertionError("the test does not know " + node.ref)
        return {}


REAL = psyche_play.Runner


def understudy(e):
    """psyche_play.Runner with its engine calls pointed at the stand-in."""
    r = REAL.__new__(REAL)
    r.assets = setup.asset_paths()
    direct = dict(
        get=lambda n: e.scalars[n], set=lambda n, v: e.scalars.__setitem__(n, float(v)), set4=lambda n, *v: e.vectors.__setitem__(n, tuple(float(x) for x in v)), get4=lambda n: e.vectors[n],
        delta=lambda: e.dt, place=lambda: tuple(e.at), speed=lambda: math.hypot(*e.speed), on_ground=lambda: not e.flying, velocity=lambda: (*e.speed, e.rises), facing=lambda: e.facing, turn_her=lambda yaw: setattr(e, "facing", yaw), look_pitch=lambda: e.pitch,
        look_way=lambda: (math.cos(math.radians(e.yaw)) * math.cos(math.radians(e.pitch)), math.sin(math.radians(e.yaw)) * math.cos(math.radians(e.pitch)), math.sin(math.radians(e.pitch))), look_yaw=lambda: e.yaw,
        key=lambda n: n in e.keys, pressed=lambda n: n in e.new_keys, mouse=lambda: e.mouse, stick=lambda left: (0.0, 0.0), sound=lambda n, v, p: e.sounds.append(n),
        open_sound_mix=lambda: setattr(e, "mix", e.mix + 1), loudness=lambda n, v, p: e.loud.__setitem__("SC_" + n, (max(v, 0.0001), p)),
        camera_place=lambda: e.vectors.__setitem__("CameraPos", (e.at[0] - 300, e.at[1], e.at[2] + 60, 0)), touches=lambda x, y, below: e.trace(x, y, 6000.0 - below) is not None,
        raise_camera=lambda h: setattr(e, "boom", (0, 0, h)), lens=lambda closer, view: (setattr(e, "camera", closer), setattr(e, "fov", view)),
        tagged=lambda thing, tag: THINGS[thing] == tag, view=lambda name, seconds: e.look_through(TAGS["View" + name][0], seconds), view_player=lambda seconds: e.look_through("her", seconds),
        put_player=lambda x, y, z, yaw: (setattr(e, "at", [x, y, z]), setattr(e, "facing", yaw)), look_along=lambda yaw, pitch: (setattr(e, "yaw", yaw), setattr(e, "pitch", pitch)),
        face=lambda x, y: setattr(e, "facing", yaw_to(*e.at[:2], x, y)), solid=lambda tag, on: e.shut(TAGS[tag][0], on), get_by=lambda n: e.scalars[n], set_by=lambda n, v: e.scalars.__setitem__(n, float(v)), view_by=lambda name, seconds: e.look_through(TAGS[name][0], seconds), fade=lambda a: setattr(e, "dark", a),
        save=lambda names: e.disk.__setitem__("PsychedExplorer", {n: e.scalars[n] for n in names}), restart=lambda: setattr(e, "level", setup.MAP),
        turn=lambda y, p: (setattr(e, "yaw", e.yaw + y * 2.5), setattr(e, "pitch", max(-89.0, min(89.0, e.pitch - p * 2.5)))), jump=lambda on: setattr(e, "jumping", bool(on)))

    def ground(x, y, below):
        spot, n = e.trace(x, y, 6000.0 - below)
        return spot.z + below, -n.x / n.z, -n.y / n.z

    def walk(yaw, ahead, aside):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        e.push[0] += c * ahead - s * aside
        e.push[1] += s * ahead + c * aside

    def way_back(what, x, y, z, ax, ay, az, far, radius):
        away = e.ball(what, Vec(x, y, z), Vec(x - ax * far, y - ay * far, z - az * far), radius)
        return far if away is None else away

    def nearest_spot(tag):
        best = min(TAGS[tag], key=lambda m: math.dist(m, e.at))
        return (math.dist(best, e.at), *best)

    def mushroom(): return nearest_spot("EdibleMushroom")

    def thing():
        best = min(THINGS, key=lambda m: math.dist(m, e.at))
        return math.dist(best, e.at), best

    def load(names):
        e.scalars.update({n: v for n, v in e.disk.get("PsychedExplorer", {}).items() if n in names})
        e.scalars["SavesItself"] = 1.0

    def set_view_near(name, x, y, z, r=weakref.proxy(r)):
        moved = types.SimpleNamespace(set_actor_location_and_rotation=lambda v, turn, *a: setattr(e, "close_up", (v.x, v.y, v.z, *turn)))
        r.nearest, r.refused = (lambda tag: (0, moved, None)), {}
        psyche_play.MATH = types.SimpleNamespace(find_look_at_rotation=lambda a, b: (math.degrees(math.atan2(b.z - a.z, math.hypot(b.x - a.x, b.y - a.y))), yaw_to(a.x, a.y, b.x, b.y)))
        REAL.set_view_near(r, name, x, y, z)
        assert not r.refused, r.refused
        del r.nearest
    r.__dict__.update(direct, way_back=way_back, nearest_spot=nearest_spot, ground=ground, walk=walk, mushroom=mushroom, thing=thing, load=load, set_view_near=set_view_near)
    return r


bp = u.BlueprintEditorLibrary
setup.psyche_home_setup.make_progress()     # the nodes for the saved game need its Blueprint
bp.nodes.clear()
count, skipped = psyche_blueprint.draw(types.SimpleNamespace(name="graph"), setup.asset_paths(), INFO)
drawn, more = [list(bp.nodes)], 0
PARTS = [(part, psyche_parts.data(part)) for part in psyche_parts.modules()]
for part, _ in PARTS:
    bp.nodes.clear()
    n, skipped_too = psyche_blueprint.draw_part(types.SimpleNamespace(name=part.NAME), setup.asset_paths(), part)
    skipped += skipped_too
    more += n
    drawn.append(list(bp.nodes))
assert not skipped, skipped
one, two = Engine(), Engine()
graphs, runner = [Graph(nodes, one) for nodes in (*drawn[1:], drawn[0])], understudy(two)
checks, worst, clock = 0, (0.0, ""), 0.0
# UnderZ is measured 245 cm away in a direction that turns with the clock, so one frame apart it is some cm further along a slope.
SCALE = {"FogDist": 1000.0, "Clock": 5, "FlowPhase": 5, "Stride": 20.0, "ShownSpeed": 100.0, "Lift": 30.0, "Heartbeat": 1.0, "Facing": 30.0, "TurnRate": 200.0, "CamFar": 60.0, "LastFeet": 10.0, "LastSpeed": 100.0, "FallSpeed": 100.0, "Bump": 5.0, "CamStay": 5.0, "GroundFeet": 10.0, "UnderZ": 30.0, "GazeRight": 6.0, "GazeDown": 3.0, "SmallStep": 20.0, "Drift": 5.0, "Lead": 5.0, "ActTime": 2.0, "StillTime": 2.0, "NextIdle": 2.0, "Sink": 3.0, "Seconds": 1.0, "HomeBeat": 1.0}


def frame(held=(), pressed=(), mouse=(0.0, 0.0)):
    """One frame of both games. The same keys go to both."""
    global checks, worst, clock
    for e in (one, two):
        e.frame(held, pressed, mouse)
    for g in graphs:
        g.run()
    for part, data in PARTS:
        part.tick(runner, *data)
    psyche_logic.tick(runner, INFO)
    for e in (one, two):
        e.move()
    clock += one.dt
    checks += 1
    # The Blueprint's Timeline moves on after the tick, the understudy inside it, so clocks may be a frame apart.
    if checks % 15 == 0:
        for name in one.scalars:
            gap = abs(one.scalars[name] - two.scalars[name])
            if name not in ("PoseFrame", "LastStep"):
                scale = SCALE.get(name, 1.0)
                worst = max(worst, (gap / scale, name))
                assert gap <= 0.08 * scale, (clock, name, one.scalars[name], two.scalars[name])
        assert one.view == two.view and one.door == two.door and one.things == two.things and math.dist(one.at, two.at) < 1.0, (one.view, two.view, one.at, two.at)
        assert (one.dark is None) == (two.dark is None) and abs((one.dark or 0) - (two.dark or 0)) < 0.05


def now(name): return one.scalars[name]


def until(name, test, most, **keys):
    """Plays on until a number is what it should be."""
    begin = clock
    while not test(now(name)):
        frame(**keys)
        assert clock - begin < most, "%s stays at %s" % (name, now(name))
    return clock - begin


def wait(seconds, **keys):
    for _ in range(round(seconds / one.dt)):
        frame(**keys)


def go(x, y, near=30.0, run=False, stop=None):
    """Walks somewhere the way a player does, by turning the view and pressing W."""
    begin = clock
    while math.hypot(x - one.at[0], y - one.at[1]) > near and not (stop and stop()):
        turn = (yaw_to(*one.at[:2], x, y) - one.yaw + 180) % 360 - 180
        frame({"W", "LeftShift"} if run else {"W"}, (), (max(-6.0, min(6.0, turn * 0.36)), 0.0))
        assert clock - begin < 90, "never got to %s, stuck at %s" % ((x, y), one.at)
    return clock - begin


def slip():
    """What the slip of paper says."""
    n = round(now("Tag"))
    return next(k for k, v in WORDS["prompts"].items() if v == n) if now("TagUp") > 0.5 else None


def progress(): return one.disk.get("PsychedExplorer", {})


# ---- the first morning
frame()
assert one.dark == 1.0 and one.view == "WakeA" and now("LieDown") == 1.0 and now("Mode") == psyche_home.WAKING and one.vectors["PoseC"][0] == 1.0
wait(2.0)
assert one.dark == 1.0, "it stays black for a moment, with birds"
wait(4.0)
assert one.dark < 0.02 and now("LieDown") == 1.0
until("StretchUp", lambda v: v > 0.95, 9)
assert one.view == "WakeB" and now("SitDown") == 1.0 and now("LieDown") < 0.01
at = list(one.at)
frame({"W"})
until("Mode", lambda v: v == psyche_home.PLAY, 6, held={"W"})
assert math.dist(at, one.at) < 20 and one.view == "her", "she stands up where she sat"
woke = clock
frame()
assert now("Hold") == 0.0 and progress()["OpeningPlayed"] == 1.0
assert now("Inside") > 0.9 and now("OnWood") == 1.0

# ---- how she moves: three paces, jumping, looking and the camera. This is out on the grass, and then she is put back.
home = list(one.at)
for e in (one, two):
    e.at = [300.0, 100.0, GROUND.rest.hit(300.0, 100.0)[0] + psyche_logic.FEET]
wait(0.3)
assert abs(one.camera - two.camera) < 1 and one.fov == 80.0


def pace(held, seconds=1.2):
    for _ in range(round(seconds * 30)):
        frame(held)
    return now("ShownSpeed")


assert abs(pace({"W"}) - 340) < 4
frame({"W"}, ("LeftControl",))
assert abs(pace({"W"}) - 160) < 4, "Control makes her stroll"
assert abs(pace({"W", "LeftShift"}, 1.5) - 550) < 6 and now("RunView") > 0.9 and one.fov > 86 and one.camera < -20, "Shift runs, also then"
assert abs(pace({"W", "D"}, 1.5) - 160) < 6 and now("RunView") < 0.05, "and lets her stroll again"
frame({"W"}, ("LeftControl",))
steps = now("LastStep")
assert abs(pace({"W"}, 2.0) - 340) < 4 and 6 <= now("LastStep") - steps <= 9
lean = 0.0
for k in range(20):
    frame({"D", "LeftShift"} if k > 3 else {"W", "LeftShift"})
    lean = max(lean, now("LeanRight"))
assert lean > 0.08, "she leans into a turn: %.3f" % lean
begin = clock
until("ShownSpeed", lambda v: v < 10, 1.0)
assert clock - begin < 0.6
jumps, top, floor = one.jumps, 0.0, one.at[2]
frame((), ("SpaceBar",))
for _ in range(40):
    frame()
    top = max(top, one.at[2] - floor)
assert one.jumps == jumps + 1 and 70 < top < 110 and now("InAir") < 0.05, (one.jumps - jumps, top)
until("ActAmount", lambda v: v > 0.0, 9)
assert now("Act") > 0.5 and now("ActIdle") == 1.0, "after a while she finds something to do"
until("ActAmount", lambda v: v == 1.0, 2)
frame({"W"})
until("Act", lambda v: v == 0.0, 1.5, held={"W"})
for e in (one, two):
    e.wall = 150.0
wait(0.4)
assert abs(one.camera - 190) < 4, "something behind her brings the camera closer"
for e in (one, two):
    e.wall = None
wait(2.0)
assert abs(one.camera) < 6
for _ in range(45):
    frame({"RightMouseButton"})
assert one.camera > 140 and one.fov < 58, "a closer look"
wait(1.5)
for e in (one, two):
    psyche_moves.turn_to(runner if e is two else types.SimpleNamespace(place=lambda: tuple(one.at), aim=REAL.aim.__get__(runner), set=lambda n, v: one.scalars.__setitem__(n, float(v))), e.at[0] - 100, e.at[1])
turned = 0.0
for _ in range(27):
    frame()
    turned = max(turned, now("SmallAmount"))
assert abs(abs(one.facing) - 180) < 4 and turned > 0.5, ("she turns on the spot with small steps", one.facing, turned)
for e in (one, two):
    e.at, e.speed, e.yaw = list(home), [0.0, 0.0], 10.0
wait(0.5)
for e in (one, two):
    e.sounds.clear()

# ---- the desk, the journal and its first page
frame((), ("J",))
assert now("Mode") == psyche_home.PLAY, "there is no journal yet"
go(*HOME["things"]["Desk"])
wait(0.5)
assert slip() == "journal" and "S_StepWood" in one.sounds and "S_StepGrass" not in one.sounds
frame((), ("E",))
assert now("Mode") == psyche_home.READING and one.view == "Desk" and now("Taken") == 1.0 and not progress()["JournalOwned"]
wait(0.2)
assert abs(now("ReachOn")) == 1.0 and one.vectors["PoseH"][3] == now("ReachOn") and one.vectors["PoseH"][2] > 40, "her hand goes to the desk"
until("BookOpen", lambda v: v >= 1.0, 3)
assert now("PageFrom") == now("PageTo") == 0.0 and now("Pause") == 1.0
at = list(one.at)
frame({"W"}, ("D",))
frame({"W"})
until("Turn", lambda v: v == 0.0 and now("TurnDir") == 0.0, 2, held={"W"})
assert now("Page") == PAGE("forest") and now("Shown") == 0.0 and now("Unlocked") == 1.0, "the atlas is next, with the woods and nothing that would give away more"
assert math.dist(at, one.at) < 1.0, "she stays where she is while she reads"
first = [step["at"] for w in psyche_journal.WORLDS for step in w["steps"]]
assert first[round(now("Step"))] == "tree", "the map says what to do next"
assert now("AtlasUp") == 1.0 and [now(n) for n in ("FaceL", "FaceR")] == [100.0, 101.0]
frame((), ("MouseScrollUp",))
wait(0.6)
assert 0.3 < now("Zoom") < 0.4 and now("Page") == PAGE("forest"), "the wheel comes closer on a map"
x = now("ZoomX")
wait(0.4, held={"D"})
assert now("ZoomX") > x + 2 and now("Page") == PAGE("forest"), "close up the keys move the map"
frame((), ("MouseScrollDown",))
wait(0.6)
assert now("Zoom") == 0.0
for name in ("specimens", "thoughts", "discoveries", "discoveries"):
    frame((), ("D",))
    wait(1)
    assert now("Page") == PAGE(name), (name, "nothing says that pages are missing")
assert now("Marked") == 3.0 and now("Shown") == -1.0 and now("AtlasUp") == 0.0
for key, name in (("Three", "thoughts"), ("Two", "specimens"), ("One", "forest"), ("Four", "discoveries")):
    frame((), (key,))
    wait(1)
    assert now("Page") == PAGE(name), key
until("CursorX", lambda v: v > 16.0, 3, mouse=(1.0, 0.0))
until("CursorY", lambda v: v > 7.0, 3, mouse=(0.0, 1.0))
assert now("Hover") == 0.0
frame((), ("LeftMouseButton",))
wait(1)
assert now("Page") == PAGE("forest") and now("PageFrom") == now("PageTo") == PAGE("forest"), "a click on a cloth mark turns to its page"
until("CursorX", lambda v: v < 5.4, 3, mouse=(-1.0, 0.0))
until("CursorY", lambda v: v > 10.5, 3, mouse=(0.0, 1.0))
assert now("Hover") == -1.0, "where a mushroom will be one day is nothing yet"
until("CursorX", lambda v: v < 3.0, 3, mouse=(-1.0, 0.0))
assert now("Hover") == 10.0
until("CursorY", lambda v: v < 2.0, 3, mouse=(0.0, -1.0))
frame((), ("LeftMouseButton",))
until("Zoom", lambda v: v == 1.0, 2)
assert 2 < now("ZoomX") < 4
frame((), ("M",))
until("Mode", lambda v: v == psyche_home.PLAY, 4)
frame()
assert now("JournalOwned") == 1.0 and progress()["JournalOwned"] == 1.0 and one.view == "her"
wait(0.4)
assert slip() == "window", "the desk has a window, too"
frame((), ("E",))
wait(1)
assert one.view == "Out" and now("ThoughtUp") == 1.0 and slip() == "back"
frame((), ("Q",))
assert one.view == "her"

# ---- the rest of the house
go(*HOME["things"]["Stove"])
wait(0.4)
assert slip() == "fire"
frame((), ("E",))
wait(4)
assert now("Fire") < 0.6
frame((), ("E",))
go(*HOME["things"]["Chair"])
wait(0.3)
frame((), ("E",))
until("SitDown", lambda v: v == 1.0, 2)
yaw = one.yaw
frame((), (), (20.0, 0.0))
assert one.yaw > yaw + 5, "she may look around while she sits"
frame((), ("W",))
until("Hold", lambda v: v == 0.0, 2)
go(*HOME["things"]["Shelf"])
wait(0.3)
frame((), ("E",))
wait(0.5)
assert now("Thought") == WORDS["thoughts"]["shelf"]
frame((), ("E",))
wait(0.5)
frame((), ("E",))
go(*HOME["things"]["Door"], near=60)
wait(0.3)
assert slip() == "door_open" and one.door
frame((), ("E",))
wait(1.4)
assert now("DoorOpen") > 0.98 and not one.door and slip() == "door_close"

# ---- the trail to the fallen tree. The points are the ones of the trail itself.
import places  # noqa: E402
way = [places.out(430, -6), *places.DOOR_TRAIL[1:], *places.WALK]
walked = 0.0
for x, y in way:
    walked += go(x, y, near=70)
walked += go(*places.FIRST, near=20, stop=lambda: now("Near") == psyche_home.MUSHROOM)
wait(0.4)
assert slip() == "examine" and 20 < walked < 45, walked
assert one.sounds.count("S_StepDirt") > 20 and now("Inside") < 0.01 and now("OnWood") == 0.0
seen = round(now("MapSeen"))
assert [n for k, (n, _, _) in enumerate(HOME["landmarks"]) if seen >> k & 1] == ["Home", "The fork", "Log bridge", "Fallen tree"], bin(seen)

# ---- leave it, write it down, eat it
keys = psyche_parts.progress()
frame((), ("E",))
until("ThoughtUp", lambda v: v == 1.0, 3)
assert now("Crouch") == 1.0 and one.view == "Mushroom" and now("Thought") == WORDS["thoughts"]["choices"]
ex, ey, ez = one.close_up[:3]
assert 80 < math.dist((ex, ey), places.FIRST) < 110 and math.dist(one.close_up, two.close_up) < 0.5 and abs(one.close_up[4] - yaw_to(ex, ey, *places.FIRST)) < 1
assert abs((one.facing - yaw_to(*one.at[:2], *places.FIRST) + 180) % 360 - 180) < 1
frame((), ("Q",))
frame()
assert progress()["Choice1"] == 3.0 and progress()["Stage1"] == 0.0 and now("Mode") == psyche_home.PLAY
until("Hold", lambda v: v == 0.0, 2)
frame((), ("Gamepad_FaceButton_Left",))
wait(1.5)
assert now("Thought") == WORDS["thoughts"]["choices_pad"], "the slip shows the buttons of what was used last"
frame((), ("E",))
until("BookOpen", lambda v: v >= 1.0, 4)
assert now("Page") == PAGE("Lantern") and now("FaceR") == CELLS["Lantern_right_0"] and progress()["Choice1"] == 1.0 and progress()["Stage1"] == 1.0 and now("Started") == 0.0
frame((), ("A",))
wait(1)
assert now("Page") == PAGE("specimens")
until("CursorX", lambda v: v < -6.0, 3, mouse=(-1.0, 0.0))
frame((), ("Q",))
until("Hold", lambda v: v == 0.0, 5)
frame((), ("E",))
wait(1.5)
frame((), ("F",))
until("Started", lambda v: v == 1.0, 2)
eaten = clock
assert one.vectors["Eaten"][3] == 1.0 and math.dist(one.vectors["Eaten"][:2], places.FIRST) < 1 and one.sounds.count("S_Bite") == 1

# ---- the transformation runs as before, and stands still while she reads
stages, k = {}, 0
while now("Seconds") < 20.0:
    k += 1
    frame({"W"} if k % 200 < 150 else {"W", "D", "LeftShift"}, (), (0.6, 0.1))
    t = now("Seconds")
    stages[round(t)] = now("Morph")
    if k % 45 == 0:
        for name in ("Morph", "Breath", "Palette", "SkyOrange"):
            assert abs(now(name) - GROUND.curve(name, t)) < 0.03, name
    if k == 420:
        # Over there, M shows the new map, and the woods are one mushroom away. Moving about in the atlas moves nobody.
        assert now("World") == 1.0 and progress()["Been1"] == 1.0
        frame((), ("M",))
        until("BookOpen", lambda v: v >= 1.0, 4)
        wait(0.5)
        assert first[round(now("Step"))] == "workshop" and abs(now("StepX") - (-2200 + 12300) / 24600) < 1e-4
        assert now("Page") == PAGE("eternal_afternoon") and now("Unlocked") == 3.0 and now("Shown") == 1.0
        at = list(one.at)
        until("CursorY", lambda v: v > 10.5, 3, mouse=(0.0, 1.0))
        until("CursorX", lambda v: 1.6 < v < 3.4, 3, mouse=(1.0 if now("CursorX") < 2.4 else -1.0, 0.0))
        assert now("Hover") == 10.0
        frame((), ("LeftMouseButton",))
        wait(1)
        assert now("Page") == PAGE("forest") and now("World") == 1.0 and math.dist(at, one.at) < 1
        frame((), ("M",))
        wait(1)
        assert now("Page") == PAGE("eternal_afternoon"), "M goes back to the map of where she is"
        frame((), ("M",))
        until("Mode", lambda v: v == psyche_home.PLAY, 4)
        until("Hold", lambda v: v == 0.0, 5)
    if k == 150:
        frame((), ("J",))
        until("BookOpen", lambda v: v >= 1.0, 3)
        t = now("Seconds")
        wait(2)
        assert now("Seconds") == t
        frame((), ("J",))
        until("Hold", lambda v: v == 0.0, 5)
    assert clock - eaten < 60
assert one.mix == 1 and one.loud["SC_Birds"][0] < 0.001 and one.loud["SC_OtherAir"][0] > 0.9
x, y = one.at[:2]
z0, slope, rise, lift = GROUND.under(*one.vectors["PlayerPos"][:2], now("Morph"), now("Undulate"), one.vectors["Origin"], now("Clock"))
assert abs(lift - now("Lift")) < 0.05 and abs(one.boom[2] - lift - psyche_logic.CAMERA + psyche_logic.FEET) < 12, (lift, now("Lift"))
wait(2.5)
assert slip() == "home" and progress()["Stage1"] == 2.0 and progress()["CabinStage"] == 1.0 and progress()["Shelf1"] == 0.0
frame((), ("R",))
assert one.level == two.level == setup.MAP
assert one.disk == two.disk

# ---- the next morning: no opening, and everything is still there
for e in (one, two):
    e.reload()
graphs = [Graph(g.nodes, one) for g in graphs]
frame()
assert now("Mode") == psyche_home.PLAY and one.view == "her" and one.dark > 0.9
wait(1.5)
assert one.dark == 0.0 and now("Hold") == 0.0
assert (now("JournalOwned"), now("Taken"), now("Stage1"), now("Choice1"), now("Shelf1"), round(now("MapSeen"))) == (1.0, 1.0, 2.0, 2.0, 0.0, seen + 2 ** 9)
frame((), ("J",))
until("BookOpen", lambda v: v >= 1.0, 3)
frame((), ("Four",))
wait(1)
frame((), ("D",))
wait(1)
# There is room for somebody's drawing, and when it has been made, this is the one page with other colours.
assert now("Page") == PAGE("morrow") and now("FaceL") == CELLS["eternal_afternoon_left"] and now("FaceR") == CELLS["eternal_afternoon_blank"]
for e in (one, two):
    e.scalars["PageMorrow"] = 1.0
wait(0.1)
assert now("FaceR") == 200.0
frame((), ("D",))
wait(1)
assert now("Page") == PAGE("eternal_afternoon_notes") and now("Notes1") >= 3.0 and [now(n) for n in ("FaceL", "FaceR")] == [300.0, 301.0]
# The name of the dimension beside the mushroom leads to its map, from anywhere.
frame((), ("Two",))
wait(1)
frame((), ("D",))
wait(1)
assert now("Page") == PAGE("Lantern") and now("FaceR") == CELLS["Lantern_right_1"]
until("CursorY", lambda v: v > 7.5, 3, mouse=(0.0, 1.0))
until("CursorX", lambda v: v > 4.0, 3, mouse=(1.0, 0.0))
frame((), ("LeftMouseButton",))
wait(1)
assert now("Page") == PAGE("eternal_afternoon") and now("World") == 0.0 and now("Zoom") == 0.0
frame((), ("Escape",))
until("Hold", lambda v: v == 0.0, 5)
walked_on = sum(bin(int(progress()[psyche_journal.walk(0, r)])).count("1") for r in range(16))
assert 8 < walked_on < 40, "the fields of the map on her way: %d" % walked_on
# Another part opens the book at a page. In a conversation it goes back to that.
for e in (one, two):
    e.scalars.update(BookAsk=PAGE("morrow"), Mode=6.0, Hold=1.0)
until("BookOpen", lambda v: v >= 1.0, 4)
assert now("Page") == PAGE("morrow")
frame((), ("Q",))
until("BookUp", lambda v: v == 0.0, 4)
frame()
assert now("Mode") == 6.0 and now("Hold") == 1.0
for e in (one, two):
    e.scalars.update(Mode=0.0, Hold=0.0)
# Her head and shoulders are quicker than her feet, and her steps go where she really goes
wait(1.1, held={"W"})
assert abs(now("Lead")) < 0.05, now("Lead")
leads = [frame({"D"}) or now("Lead") for _ in range(14)]
assert max(leads) > 0.25, leads
wait(1.0, held={"D"})
assert abs(now("Lead")) < 0.08, "then all of her has come round"
frame()
wait(0.5)
# A saved game from before the atlas: she ate it, so she has been there.
for e in (one, two):
    e.scalars["Been1"] = 0.0
frame()
frame()
assert progress()["Been1"] == 1.0
# A dimension that is complete tells the rest.
frame({"LeftControl"}, ("End",))
frame()
frame()
assert progress()["Stage1"] == 3.0 and progress()["Dimension1"] == 1.0
frame({"LeftControl"}, ("Delete",))
assert set(progress().values()) == {0.0} and one.level == setup.MAP and set(progress()) == set(keys)
print("played %d seconds with %d and %d nodes: she wakes up, takes the journal, uses the house, walks %.0f s to the first mushroom, decides, all four stages run, and the next morning everything is kept. "
      "Blueprints and understudy agree in %d frames (largest gap %.3f in %s)" % (clock, count, more, walked, checks, *worst))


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
