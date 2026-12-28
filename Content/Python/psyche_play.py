"""The understudy. While you play in the editor it watches the Blueprint. If the Blueprint does not move
the game, because Unreal could not make its nodes, this runs the same steps itself, straight from
psyche_logic.py. If the game starts without the witch, it puts her in. It also notes in
Saved/PsycheSetup.txt who is playing.

Nothing that belongs to the running game may be kept from one tick to the next: Unreal stops the editor
when Python still holds the game's level as Play ends. So a Runner lives for one tick only.
"""
import json
import math
import os
import traceback

import unreal

import psyche_logic
import psyche_moves
import psyche_parts

GS, MATH = unreal.GameplayStatics, unreal.MathLibrary


def soft(default=None):
    """For steps the game can do without. If Unreal refuses one, that is written down once and the rest goes on."""
    def wrap(method):
        def run(self, *values):
            if method.__name__ in self.refused:
                return default
            try:
                return method(self, *values)
            except Exception:
                self.refused[method.__name__] = traceback.format_exc()
                return default
        return run
    return wrap


class Runner:
    has_timeline = False

    def __init__(self, world, assets, refused=None):
        """refused: name of a step -> why Unreal refused it. Only text, so it may be kept between ticks."""
        self.world, self.assets, self.keys, self.loaded = world, assets, {}, {}
        self.refused = {} if refused is None else refused
        self.pawn, self.player = None, None

    def ready(self):
        self.pawn, self.player = GS.get_player_pawn(self.world, 0), GS.get_player_controller(self.world, 0)
        return bool(self.pawn and self.player and isinstance(self.pawn, unreal.Character))

    def asset(self, path):
        if path not in self.loaded:
            self.loaded[path] = unreal.load_asset(path.split(".")[0])
        return self.loaded[path]

    def add(self, a, b): return a + b
    def sub(self, a, b): return a - b
    def mul(self, a, b): return a * b
    def div(self, a, b): return a / b if b else 0.0
    def minimum(self, a, b): return min(a, b)
    def maximum(self, a, b): return max(a, b)
    def gt(self, a, b): return a > b
    def ge(self, a, b): return a >= b
    def lt(self, a, b): return a < b
    def both(self, a, b): return a and b
    def either(self, a, b): return a or b
    def sin(self, a): return math.sin(a)
    def cos(self, a): return math.cos(a)
    def root(self, a): return math.sqrt(max(0.0, a))
    def absolute(self, a): return abs(a)
    def floor(self, a): return float(math.floor(a))
    def clamp(self, v, low, high): return max(low, min(high, v))
    def lerp(self, a, b, amount): return a + (b - a) * amount
    def pick(self, choice, a, b): return a if choice else b

    def remap(self, v, a, b, c, d):
        return c + (d - c) * max(0.0, min(1.0, (v - a) / (b - a)))

    def interp(self, now, goal, dt, speed):
        return now + (goal - now) * max(0.0, min(1.0, dt * speed))

    def book(self, name): return self.asset(self.assets["collections"][name])
    def get(self, name): return unreal.MaterialLibrary.get_scalar_parameter_value(self.world, self.book(name), name)
    def set(self, name, value): unreal.MaterialLibrary.set_scalar_parameter_value(self.world, self.book(name), name, float(value))

    def keep(self, name, value):
        self.set(name, value)
        return value

    def set4(self, name, x, y, z, w):
        unreal.MaterialLibrary.set_vector_parameter_value(self.world, self.book(name), name, unreal.LinearColor(x, y, z, w))

    def get4(self, name):
        c = unreal.MaterialLibrary.get_vector_parameter_value(self.world, self.book(name), name)
        return c.r, c.g, c.b, c.a

    # ---- tables: see psyche_blueprint.py
    def digits(self, column, row, width): return float(self.word(column, row, width) or 0.0)

    def word(self, column, row, width):
        start = int(math.floor(row + 0.5 / width)) * width
        return column[start:start + width].strip()

    def get_by(self, name): return unreal.MaterialLibrary.get_scalar_parameter_value(self.world, self.book("QuestBeat"), name)
    def set_by(self, name, value): unreal.MaterialLibrary.set_scalar_parameter_value(self.world, self.book("QuestBeat"), name, float(value))

    def when(self, choice, then, otherwise=None):
        if choice:
            then()
        elif otherwise:
            otherwise()

    def delta(self): return GS.get_world_delta_seconds(self.world)

    def place(self):
        v = self.pawn.get_actor_location()
        return v.x, v.y, v.z

    def speed(self):
        v = self.pawn.get_velocity()
        return math.hypot(v.x, v.y)

    def velocity(self):
        v = self.pawn.get_velocity()
        return v.x, v.y, v.z

    def facing(self): return self.pawn.get_actor_rotation().yaw
    @soft()
    def turn_her(self, yaw): self.pawn.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), True)

    def look_pitch(self):
        p = self.pawn.get_control_rotation().pitch
        return p - 360.0 if p > 180.0 else p

    def look_way(self):
        turn = self.pawn.get_control_rotation()
        cy, sy, cp, sp = (f(math.radians(a)) for a in (turn.yaw, turn.pitch) for f in (math.cos, math.sin))
        return cy * cp, sy * cp, sp

    def aim(self, x, y, z, tx, ty, tz):
        return math.degrees(math.atan2(ty - y, tx - x)), math.degrees(math.atan2(tz - z, math.hypot(tx - x, ty - y)))

    @soft(True)
    def on_ground(self): return self.pawn.can_jump()
    def look_yaw(self): return self.pawn.get_control_rotation().yaw

    def _key(self, name):
        if name not in self.keys:
            key = unreal.Key()
            try:
                key.set_editor_property("key_name", name)
            except Exception:
                key.import_text(name)
            self.keys[name] = key
        return self.keys[name]

    def key(self, name): return self.player.is_input_key_down(self._key(name))
    @soft(False)
    def pressed(self, name): return self.player.was_input_key_just_pressed(self._key(name))
    def mouse(self): return self.player.get_input_mouse_delta()

    def stick(self, left):
        return self.player.get_input_analog_stick_state(unreal.ControllerAnalogStick.CAS_LEFT_STICK if left else unreal.ControllerAnalogStick.CAS_RIGHT_STICK)

    def walk(self, yaw, ahead, aside):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.pawn.add_movement_input(unreal.Vector(c, s, 0.0), ahead)
        self.pawn.add_movement_input(unreal.Vector(-s, c, 0.0), aside)

    @soft()
    def turn(self, yaw, pitch):
        self.pawn.add_controller_yaw_input(yaw)
        self.pawn.add_controller_pitch_input(pitch)

    @soft()
    def jump(self, on):
        if on:
            self.pawn.jump()
        else:
            self.pawn.stop_jumping()

    @soft((0.0, 0.0, 0.0))
    def ground(self, x, y, below):
        hit = unreal.SystemLibrary.line_trace_single(self.world, unreal.Vector(x, y, 6000.0 - below), unreal.Vector(x, y, -6000.0 - below),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
        if not hit:
            return 0.0, 0.0, 0.0
        parts = hit.to_tuple()      # blocking, overlap, time, distance, location, impact point, normal, impact normal, ...
        spot, normal = parts[5], parts[7]
        down = min(-normal.z, -0.05)
        return spot.z + below, normal.x / down, normal.y / down

    @soft(False)
    def touches(self, x, y, below):
        return bool(unreal.SystemLibrary.line_trace_single(self.world, unreal.Vector(x, y, 6000.0 - below), unreal.Vector(x, y, -6000.0 - below),
                                                           unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True))

    @soft(340.0)
    def way_back(self, what, x, y, z, ax, ay, az, far, radius):
        start, end = unreal.Vector(x, y, z), unreal.Vector(x - ax * far, y - ay * far, z - az * far)
        rest = (False, [self.pawn], unreal.DrawDebugTrace.NONE, True)
        if what == "ground":
            hit = unreal.SystemLibrary.sphere_trace_single(self.world, start, end, radius, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, *rest)
        else:
            hit = unreal.SystemLibrary.sphere_trace_single_by_profile(self.world, start, end, radius, "Pawn", *rest)
        return hit.to_tuple()[3] if hit else far

    def optional(self, title, make): make()

    @soft((1e9, 0.0, 0.0, 0.0))
    def nearest_spot(self, tag):
        away, _, v = self.nearest(tag)
        return (away, v.x, v.y, v.z) if v else (1e9, 0.0, 0.0, 0.0)

    def nearest(self, tag):
        """Distance, actor and its place."""
        here, best = self.pawn.get_actor_location(), (1e9, None, None)
        for actor in GS.get_all_actors_with_tag(self.world, tag):
            v = actor.get_actor_location()
            away = math.sqrt((v.x - here.x) ** 2 + (v.y - here.y) ** 2 + (v.z - here.z) ** 2)
            if away < best[0]:
                best = (away, actor, v)
        return best

    def mushroom(self): return self.nearest_spot(self.assets["tag"])

    # ---- for the parts in psyche_parts.py

    @soft((1e9, None))
    def thing(self): return self.nearest("Interactable")[:2]
    def tagged(self, actor, tag): return bool(actor) and actor.actor_has_tag(tag)

    @soft()
    def view(self, name, seconds): self.look_through(self.nearest("View" + name)[1], seconds)
    @soft()
    def view_by(self, name, seconds): self.look_through(self.nearest(name)[1], seconds)
    @soft()
    def view_player(self, seconds): self.look_through(self.pawn, seconds)

    def look_through(self, actor, seconds):
        if actor:
            self.player.set_view_target_with_blend(actor, seconds, unreal.ViewTargetBlendFunction.VT_BLEND_CUBIC, 0.0, False)

    @soft()
    def set_view_near(self, name, x, y, z):
        px, py, _ = self.place()
        dx, dy = px - x, py - y
        k = psyche_logic.CLOSE_UP / max(1.0, math.hypot(dx, dy))
        eye = unreal.Vector(x + (dx * 0.62 - dy * 0.78) * k, y + (dy * 0.62 + dx * 0.78) * k, z + 46.0 - psyche_logic.FEET)
        actor = self.nearest("View" + name)[1]
        if actor:
            actor.set_actor_location_and_rotation(eye, MATH.find_look_at_rotation(eye, unreal.Vector(x, y, z + 30.0 - psyche_logic.FEET)), False, True)

    @soft()
    def put_player(self, x, y, z, yaw):
        self.pawn.set_actor_location_and_rotation(unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, True)

    @soft()
    def look_along(self, yaw, pitch): self.player.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))

    @soft()
    def face(self, x, y):
        px, py, _ = self.place()
        self.pawn.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=math.degrees(math.atan2(y - py, x - px))), True)

    @soft()
    def solid(self, tag, on):
        actor = self.nearest(tag)[1]
        if actor:
            actor.set_actor_enable_collision(on)

    @soft()
    def fade(self, amount): GS.get_player_camera_manager(self.world, 0).set_manual_camera_fade(amount, unreal.LinearColor(0.0, 0.0, 0.0, 1.0), False)

    @soft()
    def load(self, names):
        for name, value in read_progress(self.assets["progress_file"]).items():
            if name in names:
                self.set(name, value)
        self.set("SavesItself", 1.0)

    @soft()
    def save(self, names): write_progress(self.assets["progress_file"], {n: self.get(n) for n in names})

    @soft()
    def sound(self, name, volume, pitch):
        GS.play_sound_at_location(self.world, self.asset(self.assets["sounds"][name]), self.pawn.get_actor_location(), unreal.Rotator(0, 0, 0), volume, pitch)

    @soft()
    def open_sound_mix(self): GS.push_sound_mix_modifier(self.world, self.asset(self.assets["mix"]))

    @soft()
    def loudness(self, name, volume, pitch):
        GS.set_sound_mix_class_override(self.world, self.asset(self.assets["mix"]), self.asset(self.assets["classes"][name]), max(volume, 0.0001), pitch, 0.1, True)

    @soft()
    def camera_place(self):
        v = GS.get_player_camera_manager(self.world, 0).get_camera_location()
        self.set4("CameraPos", v.x, v.y, v.z, 0.0)

    @soft()
    def raise_camera(self, height):
        boom = self.pawn.get_component_by_class(unreal.SpringArmComponent)
        if boom:
            x, y, z = self.place()
            boom.set_world_location(unreal.Vector(x, y, z + height), False, False)

    @soft()
    def lens(self, closer, view):
        camera = self.pawn.get_component_by_class(unreal.CameraComponent)
        if camera:
            camera.set_relative_location(unreal.Vector(closer, 0.0, 0.0), False, False)
            camera.set_field_of_view(view)

    @soft()
    def restart(self): GS.open_level(self.world, self.assets["map"])
    def start_timeline(self): pass


def read_progress(path):
    """What the editor script has kept. A file that cannot be read counts as a new game."""
    try:
        with open(path, encoding="utf-8") as f:
            return {k: float(v) for k, v in json.load(f).items()}
    except (OSError, ValueError, AttributeError):
        return {}


def write_progress(path, values):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w", encoding="utf-8") as f:
        json.dump(values, f, indent=1)
    os.replace(path + ".new", path)


def kind_of(thing):
    return thing.get_class().get_name() if thing else "nothing"


class Watch:
    def __init__(self, assets, info, note, witch_class):
        self.assets, self.info, self.note, self.witch_class = assets, info, note, witch_class
        self.parts = [(part, psyche_parts.data(part)) for part in psyche_parts.modules()]
        self.told, self.refused, self.broken = set(), {}, False
        self.forget()

    def forget(self):
        self.frames, self.mine, self.time, self.helped, self.parts_mine, self.kept = 0, None, 0.0, False, None, None

    def tell(self, text, ok=True):
        if text not in self.told:
            self.told.add(text)
            self.note(ok, text)

    def __call__(self, _delta):
        if self.broken:
            return
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if not world:
            self.forget()
            return
        try:
            self.look(Runner(world, self.assets, self.refused))
        except Exception:
            self.broken = True
            self.tell("Play: the editor script stopped:\n" + traceback.format_exc(), False)

    def look(self, runner):
        time = GS.get_time_seconds(runner.world)
        if time < self.time:        # started over
            self.forget()
        self.time = time
        self.frames += 1
        if self.frames == 5:
            place = runner.world.get_path_name().split(".")[0]
            if place.rsplit("_", 1)[-1] != "Forest":
                self.tell("Play: this is the level %s, not the Forest map" % place)
                self.say(runner.world, "This is not the forest. Open the map Content > MushroomForest > Maps > Forest and press Play.")
                self.frames = -10 ** 9      # somebody plays another level, so stay out of it
        if self.frames < 5:
            return
        if not runner.ready() or not kind_of(runner.pawn).startswith("BP_Witch"):
            if not self.helped:
                self.helped = True
                self.put_witch_in(runner)
            return
        if self.mine is None and self.frames > 20:
            self.mine = runner.get("Heartbeat") < 0.5
            self.tell("Play: %s is the player, and %s" % (kind_of(runner.pawn), "the editor script moves her" if self.mine else "her Blueprint runs the game"))
        if self.parts_mine is None and self.frames > 20:
            self.parts_mine = [part.NAME for part, _ in self.parts if runner.get(psyche_parts.beat(part)) < 0.5]
            for part, _ in self.parts:
                self.tell("Play: %s runs the part %s" % ("the editor script" if part.NAME in self.parts_mine else "its Blueprint", part.NAME))
            if "Home" not in self.parts_mine and runner.get("SavesItself") < 0.5:
                self.keep_for_it(runner)
        for part, data in self.parts:
            if part.NAME in (self.parts_mine or ()):
                part.tick(runner, *data)
        if self.kept is not None:
            now = {n: runner.get(n) for n in psyche_parts.progress()}
            if now != self.kept:
                self.kept = now
                write_progress(self.assets["progress_file"], now)
        if self.mine:
            psyche_logic.tick(runner, self.info)
        if self.mine or self.parts_mine:
            for name, why in runner.refused.items():
                self.tell("Play: Unreal refused the step %s:\n%s" % (name, why), False)
        if self.mine is not None:
            self.follow(runner)

    def keep_for_it(self, runner):
        """BP_Home plays but could not get the nodes for saving. Then its progress is kept from here."""
        saved = read_progress(self.assets["progress_file"])
        # The start menu is still there. If New game was quicker than this, what was saved is not wanted any more.
        if abs(runner.get("Mode") - psyche_moves.MENU) < 0.5 and runner.get("MenuGo") < 0.5:
            for name in psyche_parts.progress():
                if name in saved:
                    runner.set(name, saved[name])
        self.kept = {n: runner.get(n) for n in psyche_parts.progress()}
        self.tell("Play: the editor script keeps the progress, in Saved/PsycheProgress.json")

    def say(self, world, text):
        unreal.SystemLibrary.print_string(world, text, True, True, unreal.LinearColor(1.0, 0.75, 0.2, 1.0), 15.0)

    def put_witch_in(self, runner):
        """The game runs with somebody else, or nobody, as the player."""
        mode, old = GS.get_game_mode(runner.world), GS.get_player_pawn(runner.world, 0)
        found = "the game mode %s started with %s" % (kind_of(mode), kind_of(old))
        if mode:
            found += " and asks for " + str(mode.get_editor_property("default_pawn_class"))
        self.tell("Play: the witch is missing: " + found, False)
        why = ""
        try:
            witch = self.witch_class()
            mode.set_editor_property("default_pawn_class", witch)
            runner.player.un_possess()
            if old:
                old.destroy_actor()
            mode.restart_player(runner.player)
        except Exception:
            why = "\n" + traceback.format_exc()
        now = GS.get_player_pawn(runner.world, 0)
        if kind_of(now).startswith("BP_Witch"):
            self.tell("Play: the editor script put her in")
            self.frames = 5
        else:
            self.tell("Play: she could not be put in, the player is %s%s" % (kind_of(now), why), False)
            self.say(runner.world, "The witch is missing. Stop, close Unreal and open the project again: the setup then repairs her. "
                     "If she is still missing, the file Saved/PsycheSetup.txt says why.")

    def follow(self, runner):
        """A few lines in the log that show how far the game got."""
        for name, text in (("OpeningPlayed", "she got out of bed"), ("JournalOwned", "the journal was picked up"), ("Choice1", "a decision about the first mushroom")):
            if runner.get(name) > 0.5:
                self.tell("Play: " + text)
        seconds = runner.get("Seconds")
        if runner.get("Started") > 0.5:
            self.tell("Play: the mushroom was eaten")
            for stage, at in ((2, 4), (3, 9), (4, 15)):
                if seconds >= at:
                    self.tell("Play: stage %d began" % stage)
            if seconds >= psyche_logic.LENGTH:
                self.tell("Play: the transformation finished")
