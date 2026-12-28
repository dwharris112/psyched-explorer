"""Life at home, written once like psyche_logic.py: the start menu, waking up, everything that can be used, the
first mushroom and what is remembered. The field journal is in psyche_journal.py. psyche_blueprint.py draws it as nodes in BP_Home. psyche_play.py runs it in the
editor if that did not work. `b` is one of the two.

All numbers live in the Material Parameter Collection MPC_Home, because the materials of the home, the journal and
the paper slips read the same ones. The names in PROGRESS are kept on disk, together with those of the other parts of
the game (psyche_parts.py).
"""
import math

import psyche_journal as journal
import psyche_moves as moves
import psyche_parts as parts
from psyche_moves import EXAMINING, GUEST, LOOKING, MENU, PLAY, READING, SITTING, WAKING
from psyche_tools import any_of, glide, is_, pose_time, soft

NAME = "Home"
DATA = ("home.json", "Journal/words.json")

# What is remembered between sessions. New names may be added at the end, nothing has to be deleted for that.
PROGRESS = ["OpeningPlayed", "JournalOwned", "Entries", "Stage1", "Choice1", "Dimension1", "Shelf1", "CabinStage", "MapSeen", "Straight"]
# Stage1: 0 nothing, 1 written down, 2 eaten, 3 its dimension is complete. Choice1: 1 documented, 2 consumed, 3 left alone.
# Straight: R was pressed, so the game that opens next goes on without the menu.

STATE = {
    **{n: 0.0 for n in PROGRESS},
    "HomeBeat": 0.0, "Mode": 0.0, "ModeTime": 0.0, "Hold": 0.0, "Pause": 0.0, "Dark": -1.0, "WakeCut": 0.0, "Pad": 0.0, "Near": 0.0, "SaveNow": 0.0, "SavesItself": 0.0, "Hint": 0.0,
    "Inside": 0.0, "OnWood": 0.0, "HomeTime": 0.0, "DoorOpen": 0.0, "DoorWant": 0.0, "Fire": 1.0, "FireWant": 1.0, "Rock": 0.0, "RockWant": 0.0, "Taken": 0.0,
    "LieDown": 0.0, "SitDown": 0.0, "StretchUp": 0.0, "Crouch": 0.0, "LieWant": 0.0, "SitWant": 0.0, "CrouchWant": 0.0, "SeatHigh": 46.0, "SeatBack": 46.0,
    "Consume": 0.0,
    "MenuUp": 0.0, "MenuPick": 0.0, "MenuWant": 0.0, "MenuGo": 0.0, "MenuSaved": 0.0, "MenuHand": 0.0, "MenuX": 0.0, "MenuY": 0.0,
    "Tag": 0.0, "TagUp": 0.0, "Thought": 0.0, "ThoughtUp": 0.0, "ThoughtWant": 0.0,
}
STATE4 = {"MushroomAt": (0, 0, 0, 0), "PoseC": (0, 0, 0, 0)}

REACH, MUSHROOM_REACH = 112.0, 150.0
USE = ("E", "Gamepad_FaceButton_Left")
BACK = ("Q", "Escape", "Gamepad_FaceButton_Right")
EAT = ("F", "Gamepad_FaceButton_Top")
ANY_PAD = ("Gamepad_FaceButton_Bottom", "Gamepad_FaceButton_Left", "Gamepad_FaceButton_Right", "Gamepad_FaceButton_Top", "Gamepad_Special_Left", "Gamepad_RightShoulder", "Gamepad_LeftShoulder")
KINDS = ("Door", "Desk", "Stove", "Chair", "Rocker", "Bed", "Books", "Board", "Shelf", "Window")    # number 1 and so on
MUSHROOM = float(len(KINDS) + 1)
WAKE_UP = dict(fade_from=2.4, fade=3.4, sit=(8.0, 10.2), stretch=(11.4, 12.6, 13.7, 14.8), stand=(15.0, 16.3), close=14.6, end=16.6)
# The start menu. MenuOffset.hlsl has the same places: the middle of the slips, half their width and half their height.
SLIPS = dict(x=-0.42, y=(-0.142, -0.244), wide=0.205, high=0.047)
UP, DOWN = ("Up", "W", "MouseScrollUp", "Gamepad_DPad_Up"), ("Down", "S", "MouseScrollDown", "Gamepad_DPad_Down")
START = ("Enter", "E", "SpaceBar", "Gamepad_FaceButton_Bottom", "Gamepad_FaceButton_Left", "Gamepad_Special_Right")


def tick(b, home, words):
    """home is SourceArt/home.json, words is SourceArt/Journal/words.json."""
    dt = b.minimum(b.delta(), 0.1)
    b.when(b.lt(b.get("HomeBeat"), 0.5), lambda: begin(b, home))
    # The other parts wait until HomeBeat goes on, so nothing begins while the menu is there.
    b.when(is_(b, b.get("Mode"), MENU), lambda: b.set("HomeBeat", 1.0), lambda: b.set("HomeBeat", b.add(b.get("HomeBeat"), 1.0)))
    b.set("HomeTime", b.add(b.get("HomeTime"), dt))
    b.set("ModeTime", b.add(b.get("ModeTime"), dt))
    which_hand(b)
    where(b, home, dt)

    b.when(is_(b, b.get("Mode"), PLAY), lambda: playing(b, home, words, dt), lambda: b.when(
        is_(b, b.get("Mode"), READING), lambda: None, lambda: b.when(
            is_(b, b.get("Mode"), WAKING), lambda: waking(b, dt), lambda: b.when(
                b.lt(b.get("Mode"), GUEST - 0.5), lambda: busy(b, home, words, dt), lambda: b.when(
                    is_(b, b.get("Mode"), MENU), lambda: menu(b, home, dt))))))
    settle(b, dt)
    remember(b)


# ---------------------------------------------------------------- beginning


def begin(b, home):
    b.load(parts.progress())
    b.put_player(*home["waits"])
    b.set("Dark", 1.0)
    b.set("SeatHigh", home["seats"]["Bed"][4])
    b.set("SeatBack", home["seats"]["Bed"][5])
    enter(b, MENU)
    b.set("Hold", 1.0)
    b.view("Menu", 0.0)


def menu(b, home, dt):
    """New game or Continue, on paper in front of the cabin, where she stands and waits. New game is first, and the only one if nothing has been saved."""
    b.set("Hold", 1.0)
    b.set("Inside", 0.0)
    b.set("MenuSaved", b.pick(b.either(b.gt(b.get("OpeningPlayed"), 0.5), b.either(b.gt(b.get("JournalOwned"), 0.5), b.gt(b.get("Stage1"), 0.5))), 1.0, 0.0))
    saved = b.gt(b.get("MenuSaved"), 0.5)
    glide(b, "MenuUp", b.pick(b.gt(b.get("MenuGo"), 0.5), 0.0, 1.0), dt, 0.55)
    b.set("MenuPick", b.interp(b.get("MenuPick"), b.get("MenuWant"), dt, 14.0))

    def on(k):
        s = SLIPS
        return b.both(b.lt(b.absolute(b.sub(b.get("MenuX"), s["x"])), s["wide"]), b.lt(b.absolute(b.sub(b.get("MenuY"), s["y"][k])), s["high"]))

    def choosing():
        mx, my = b.mouse()
        _, sy = b.stick(True)
        want = b.pick(b.either(any_of(b, UP), b.gt(sy, 0.5)), 0.0, b.pick(b.both(saved, b.either(any_of(b, DOWN), b.lt(sy, -0.5))), 1.0, b.get("MenuWant")))
        choice(b, want)

        def point():
            b.set("MenuHand", 1.0)
            b.set("MenuX", b.clamp(b.add(b.get("MenuX"), b.mul(mx, 0.03)), -0.8, 0.8))
            b.set("MenuY", b.clamp(b.add(b.get("MenuY"), b.mul(my, 0.03)), -0.42, 0.42))
            choice(b, b.pick(on(0), 0.0, b.pick(b.both(saved, on(1)), 1.0, b.get("MenuWant"))))
        b.when(b.gt(b.add(b.absolute(mx), b.absolute(my)), 0.01), point)
        # A click counts on a slip only, because the first click into Unreal's window belongs to Unreal.
        click = b.both(b.both(b.pressed("LeftMouseButton"), b.gt(b.get("MenuHand"), 0.5)), b.either(on(0), b.both(saved, on(1))))

        def go():
            b.set("MenuGo", b.add(b.get("MenuWant"), 1.0))
            b.set("Dark", b.maximum(b.get("Dark"), 0.0))
            b.sound("S_PageTurn", 0.7, 1.0)
        b.when(b.either(click, any_of(b, START)), go)

    def straight():
        b.set("Straight", 0.0)
        b.set("SaveNow", 1.0)
        b.set("Dark", 1.0)
        b.set("MenuUp", 0.0)
        wake_up(b, home)

    def leaving():
        def new_game():
            wipe(b)
            wake_up(b, home)
        b.when(b.gt(b.get("Dark"), 0.999), lambda: b.when(is_(b, b.get("MenuGo"), 1.0), new_game, lambda: wake_up(b, home)))
    b.when(b.gt(b.get("Straight"), 0.5), straight, lambda: b.when(b.gt(b.get("MenuGo"), 0.5), leaving, choosing))


def choice(b, want):
    b.when(b.gt(b.absolute(b.sub(want, b.get("MenuWant"))), 0.5), lambda: (b.set("MenuWant", want), b.sound("S_Pencil", 0.35, 1.3)))


def wipe(b):
    """Forgets everything that was ever saved."""
    for name in parts.progress():
        b.set(name, 0.0)
    b.save(parts.progress())


def wake_up(b, home):
    """The first morning, or any other one."""
    x, y, z, yaw = home["start"]
    b.put_player(x, y, z, yaw)
    b.look_along(yaw + 24.0, -9.0)
    b.set("Taken", b.get("JournalOwned"))
    b.set("MenuGo", 0.0)

    def first_morning():
        b.set("Mode", WAKING)
        b.set("LieDown", 1.0)
        b.set("SitDown", 1.0)
        b.set("Hold", 1.0)
        b.view("WakeA", 0.0)

    def another():
        b.set("Mode", PLAY)
        b.set("Hold", 0.0)
        b.view_player(0.0)
    b.set("ModeTime", 0.0)
    b.when(b.lt(b.get("OpeningPlayed"), 0.5), first_morning, another)


def waking(b, dt):
    """Black, birds, morning light. She wakes up, sits on the edge of the bed, stretches and stands."""
    w = WAKE_UP
    b.set("Hold", 1.0)
    # Whoever does not want to lie in bed any longer gets up at once.
    b.when(b.both(b.both(b.gt(b.get("ModeTime"), 3.0), b.lt(b.get("ModeTime"), w["close"] - 0.1)), any_of(b, ("SpaceBar", "E", "Gamepad_FaceButton_Bottom"))), lambda: b.set("ModeTime", w["close"]))
    t = b.get("ModeTime")
    b.set("LieDown", pose_time(b, t, *w["sit"], 1.0, 0.0))
    b.set("SitDown", pose_time(b, t, *w["stand"], 1.0, 0.0))
    s = w["stretch"]
    b.set("StretchUp", b.minimum(pose_time(b, t, s[0], s[1], 0.0, 1.0), pose_time(b, t, s[2], s[3], 1.0, 0.0)))

    def cut(number, at, view):
        def go():
            b.set("WakeCut", number)
            view()
        b.when(b.both(b.gt(b.get("ModeTime"), at), b.lt(b.get("WakeCut"), number - 0.5)), go)
    cut(1.0, w["sit"][0] - 0.6, lambda: b.view("WakeB", 5.0))
    cut(2.0, w["close"], lambda: b.view_player(1.9))

    def up():
        b.set("OpeningPlayed", 1.0)
        b.set("LieWant", 0.0)
        b.set("SitWant", 0.0)
        b.set("SaveNow", 1.0)
        enter(b, PLAY)
    b.when(b.gt(b.get("ModeTime"), w["end"]), up)


def enter(b, mode):
    b.set("Mode", mode)
    b.set("ModeTime", 0.0)


# ---------------------------------------------------------------- always


def which_hand(b):
    """The slips of paper show the keys of whatever was used last."""
    sx, sy = b.stick(True)
    b.when(b.either(any_of(b, ANY_PAD), b.gt(b.add(b.absolute(sx), b.absolute(sy)), 0.4)), lambda: b.set("Pad", 1.0))
    mx, my = b.mouse()
    b.when(b.either(b.gt(b.add(b.absolute(mx), b.absolute(my)), 0.4), b.either(b.pressed("W"), b.pressed("E"))), lambda: b.set("Pad", 0.0))


def where(b, home, dt):
    """Inside or outside, on wood or on the ground."""
    site = home["site"]
    c, s = math.cos(math.radians(site["yaw"])), math.sin(math.radians(site["yaw"]))
    x, y, z = b.place()
    dx, dy = b.sub(x, site["at"][0]), b.sub(y, site["at"][1])
    hx, hy = b.add(b.mul(dx, c), b.mul(dy, s)), b.sub(b.mul(dy, c), b.mul(dx, s))
    level = b.lt(b.absolute(b.sub(z, site["at"][2] + 64.0)), 120.0)
    in_room = b.both(level, b.both(b.lt(b.absolute(hx), site["half"][0] + 4.0), b.lt(b.absolute(hy), site["half"][1] + 4.0)))
    p0, p1, wide = site["porch"]
    on_porch = b.both(level, b.both(b.lt(b.absolute(b.sub(hx, (p0 + p1) / 2)), (p1 - p0) / 2 + 40.0), b.lt(b.absolute(hy), wide)))
    ax, ay, ex, ey, half = home["bridge"]
    long = math.hypot(ex - ax, ey - ay)
    ux, uy = (ex - ax) / long, (ey - ay) / long
    bx, by = b.sub(x, (ax + ex) / 2), b.sub(y, (ay + ey) / 2)
    on_bridge = b.both(b.lt(b.absolute(b.add(b.mul(bx, ux), b.mul(by, uy))), long / 2), b.lt(b.absolute(b.sub(b.mul(by, ux), b.mul(bx, uy))), half))
    b.set("OnWood", b.pick(b.either(b.either(in_room, on_porch), on_bridge), 1.0, 0.0))
    b.set("Inside", b.interp(b.get("Inside"), b.pick(in_room, 1.0, 0.0), dt, 7.0))


def settle(b, dt):
    """Doors, flames, poses and paper that are on their way somewhere."""
    b.set("DoorOpen", b.interp(b.get("DoorOpen"), b.get("DoorWant"), dt, 4.2))
    b.set("Fire", b.interp(b.get("Fire"), b.get("FireWant"), dt, 1.3))
    b.set("RockWant", b.interp(b.get("RockWant"), b.pick(b.both(is_(b, b.get("Near"), 5.0), b.gt(b.get("SitDown"), 0.5)), 1.0, 0.07), dt, 0.9))
    b.set("Rock", b.mul(b.sin(b.mul(b.get("HomeTime"), 1.9)), b.get("RockWant")))

    def poses():
        glide(b, "LieDown", b.get("LieWant"), dt, 1.5)
        glide(b, "SitDown", b.get("SitWant"), dt, 0.8)
        glide(b, "Crouch", b.get("CrouchWant"), dt, 0.55)
        b.set("StretchUp", 0.0)
    b.when(is_(b, b.get("Mode"), WAKING), lambda: b.set("Crouch", 0.0), poses)
    b.set4("PoseC", b.get("LieDown"), b.get("SitDown"), b.get("StretchUp"), soft(b, b.get("Crouch")))
    glide(b, "ThoughtUp", b.get("ThoughtWant"), dt, 0.3)

    def fade():
        opening = b.both(is_(b, b.get("Mode"), WAKING), b.lt(b.get("WakeCut"), 0.5))
        waiting = b.both(opening, b.lt(b.get("ModeTime"), WAKE_UP["fade_from"]))
        rate = b.pick(waiting, 0.0, b.pick(opening, 1.0 / WAKE_UP["fade"], b.pick(is_(b, b.get("Mode"), MENU), b.pick(b.gt(b.get("MenuGo"), 0.5), -2.2, 1.1), 0.8)))
        dark = b.keep("Dark", b.minimum(b.sub(b.get("Dark"), b.mul(dt, rate)), 1.0))
        b.fade(b.clamp(soft(b, b.clamp(dark, 0.0, 1.0)), 0.0, 1.0))
    b.when(b.gt(b.get("Dark"), -0.3), fade)
    b.set("Pause", b.pick(is_(b, b.get("Mode"), READING), 1.0, 0.0))


def remember(b):
    """What the forest gives back, and the disk."""
    def finished():
        b.set("CabinStage", 1.0)
        b.set("SaveNow", 1.0)
    b.when(b.both(b.lt(b.get("CabinStage"), 0.5), b.both(b.gt(b.get("Seconds"), 19.9), b.gt(b.get("Stage1"), 1.5))), finished)
    # The shelf waits for what somebody gives her at the end. Older saves already have something there.
    b.set("Shelf1", b.pick(b.gt(b.get("Dimension1"), 0.5), 1.0, 0.0))

    # A dimension reports that it is complete by setting Dimension1. Control and End do the same, for trying it out.
    b.when(b.both(b.key("LeftControl"), b.pressed("End")), lambda: b.set("Dimension1", 1.0))

    def complete():
        b.set("Stage1", 3.0)
        b.set("Shelf1", 1.0)
        b.set("CabinStage", 1.0)
        b.set("SaveNow", 1.0)
    b.when(b.both(b.gt(b.get("Dimension1"), 0.5), b.lt(b.get("Stage1"), 2.5)), complete)

    def forget():
        wipe(b)
        b.restart()
    b.when(b.both(b.key("LeftControl"), b.pressed("Delete")), forget)

    def home_again():
        b.set("Straight", 1.0)
        b.save(parts.progress())
        b.restart()
    b.when(b.both(b.lt(b.get("Hold"), 0.5), any_of(b, ("R", "Gamepad_Special_Right"))), home_again)

    def write():
        b.set("SaveNow", 0.0)
        b.save(parts.progress())
    b.when(b.gt(b.get("SaveNow"), 0.5), write)


# ---------------------------------------------------------------- walking about


def playing(b, home, words, dt):
    b.set("Hold", b.pick(b.either(b.gt(b.get("SitDown"), 0.12), b.gt(b.get("Crouch"), 0.4)), 1.0, 0.0))
    b.set("CrouchWant", 0.0)
    b.set("ThoughtWant", 0.0)
    b.set("Near", 0.0)
    away, thing = b.thing()

    def which():
        for k, kind in enumerate(KINDS):
            b.when(b.tagged(thing, kind), lambda k=k: b.set("Near", k + 1.0))
    b.when(b.lt(away, REACH), which)

    def mushroom():
        far, mx, my, mz = b.mushroom()

        def close():
            b.set("Near", MUSHROOM)
            b.set4("MushroomAt", mx, my, mz, 1.0)
        b.when(b.lt(far, MUSHROOM_REACH), close)
    b.when(b.both(b.lt(b.get("Started"), 0.5), b.lt(b.get("EatClock"), 0.0)), mushroom)
    b.set("Hint", b.maximum(b.sub(b.get("Hint"), dt), 0.0))

    # ---- the slip of paper that says what can be done here
    p, near = words["prompts"], b.get("Near")
    owned = b.gt(b.get("JournalOwned"), 0.5)
    say = b.pick(b.both(b.gt(b.get("Hint"), 0.0), owned), b.pick(b.gt(b.get("Hint"), 5.0), float(p["have_journal"]), float(p["map"])), -1.0)
    # In the other dimension it says for a moment how to get home. psyche_quest.py counts how long she has been there.
    say = b.pick(b.both(b.gt(b.get("Seconds"), 19.9), b.lt(b.absolute(b.sub(b.get("HereTime"), 7.0)), 5.0)), float(p["home"]), say)
    lines = {"Door": b.pick(b.gt(b.get("DoorWant"), 0.5), float(p["door_close"]), float(p["door_open"])), "Desk": b.pick(owned, float(p["window"]), float(p["journal"])), "Stove": float(p["fire"]),
             "Chair": float(p["sit"]), "Rocker": float(p["sit"]), "Bed": float(p["lie"]), "Books": float(p["look"]), "Board": float(p["look"]), "Shelf": float(p["look"]), "Window": float(p["window"])}
    for k, kind in enumerate(KINDS):
        say = b.pick(is_(b, near, k + 1.0), lines[kind], say)
    slip(b, words, b.pick(is_(b, near, MUSHROOM), float(p["examine"]), say), dt)

    def use():
        def when_near(kind, job):
            b.when(is_(b, b.get("Near"), KINDS.index(kind) + 1.0), job)
        when_near("Door", lambda: door(b))
        when_near("Desk", lambda: b.when(b.gt(b.get("JournalOwned"), 0.5), lambda: look_at(b, "Out", words["thoughts"]["window"]), lambda: take_journal(b)))
        when_near("Stove", lambda: stove(b, words))
        for kind in ("Chair", "Rocker", "Bed"):
            when_near(kind, lambda kind=kind: sit(b, home, kind))
        when_near("Books", lambda: (touch(b, "Books"), look_at(b, "Books", words["thoughts"]["books"])))
        when_near("Board", lambda: look_at(b, "Board", words["thoughts"]["board"]))
        # What stands there speaks for itself: the part it came with says what is written on it.
        when_near("Shelf", lambda: (touch(b, "Shelf"), b.when(b.gt(b.get("Shelf1"), 0.5), lambda: look_at(b, "Shelf", None), lambda: look_at(b, "Shelf", words["thoughts"]["shelf"]))))
        when_near("Window", lambda: look_at(b, "Window", words["thoughts"]["window"]))
        b.when(is_(b, b.get("Near"), MUSHROOM), lambda: examine(b))
    free = b.lt(b.get("Hold"), 0.5)
    b.when(b.both(free, any_of(b, USE)), use)


def slip(b, words, say, dt):
    """Shows a slip, or lets the last one slide away when there is nothing to say (below zero)."""
    number = b.add(say, b.mul(b.get("Pad"), float(words["pad"])))
    b.when(b.gt(say, -0.5), lambda: b.set("Tag", number))
    glide(b, "TagUp", b.pick(b.gt(say, -0.5), 1.0, 0.0), dt, 0.22)


HIGH = {"Door": 62.0, "Desk": 52.0, "Stove": 44.0, "Books": 70.0, "Shelf": 78.0}       # where her hand goes, above the floor


PLACES = parts.read("home.json")["things"]


def touch(b, kind):
    x, y = PLACES[kind]
    moves.act(b, "touch", at=(x, y, HIGH[kind]))


def door(b):
    b.set("DoorWant", b.sub(1.0, b.get("DoorWant")))
    touch(b, "Door")
    b.when(b.gt(b.get("DoorWant"), 0.5), lambda: b.sound("S_DoorOpen", 0.7, 1.0), lambda: b.sound("S_DoorClose", 0.7, 1.0))
    b.solid("CabinDoor", b.lt(b.get("DoorWant"), 0.5))


def look_at(b, view, thought):
    enter(b, LOOKING)
    b.set("Hold", 1.0)
    if thought is not None:
        b.set("Thought", thought if not isinstance(thought, int) else float(thought))
        b.set("ThoughtWant", 1.0)
    b.view(view, 1.0)


def stove(b, words):
    b.set("FireWant", b.pick(b.gt(b.get("FireWant"), 0.7), 0.4, 1.0))
    b.sound("S_Creak", 0.5, 1.2)
    touch(b, "Stove")
    look_at(b, "Stove", words["thoughts"]["stove"])


def sit(b, home, kind):
    moves.sit_at(b, *home["seats"][kind], lie=kind == "Bed")
    b.sound("S_Creak", 0.5, 0.9)


def busy(b, home, words, dt):
    """Sitting, looking at something closely, or crouching in front of a mushroom."""
    b.set("Hold", 1.0)
    p = words["prompts"]
    kind = b.get("Mode")
    slip(b, words, b.pick(is_(b, kind, EXAMINING), -1.0, b.pick(is_(b, kind, SITTING), float(p["get_up"]), float(p["back"]))), dt)

    def leave():
        b.set("SitWant", 0.0)
        b.set("LieWant", 0.0)
        b.set("ThoughtWant", 0.0)
        b.when(is_(b, b.get("Mode"), LOOKING), lambda: b.view_player(0.8))
        enter(b, PLAY)
    b.when(is_(b, kind, EXAMINING), lambda: examining(b, words), lambda: b.when(
        b.both(b.gt(b.get("ModeTime"), 0.7), b.either(any_of(b, USE), any_of(b, (*BACK, "W", "S")))), leave))


# ---------------------------------------------------------------- the mushroom


def examine(b):
    enter(b, EXAMINING)
    b.set("Hold", 1.0)
    b.set("CrouchWant", 1.0)
    mx, my, mz, _ = b.get4("MushroomAt")
    moves.turn_to(b, mx, my)
    moves.act(b, "touch", at=(mx, my, 14.0))
    b.set_view_near("Mushroom", mx, my, mz)
    b.view("Mushroom", 1.2)


def examining(b, words):
    t = words["thoughts"]
    b.when(b.gt(b.get("ModeTime"), 0.9), lambda: b.set("ThoughtWant", 1.0))
    # Without the journal there is nothing to write in, and a line says so for a moment.
    b.when(b.lt(b.get("Hint"), 0.05), lambda: b.set("Thought", b.add(float(t["choices"]), b.get("Pad"))), lambda: b.set("Hint", b.maximum(b.sub(b.get("Hint"), b.delta()), 0.0)))

    def document():
        def write():
            b.set("Choice1", b.pick(is_(b, b.get("Choice1"), 2.0), 2.0, 1.0))
            b.set("Stage1", b.maximum(b.get("Stage1"), 1.0))
            b.set("Entries", b.maximum(b.get("Entries"), 2.0))
            b.set("SaveNow", 1.0)
            b.set("ThoughtWant", 0.0)
            b.set("Page", journal.index("Lantern"))
            b.sound("S_Pencil", 0.8, 1.0)
            journal.open_book(b)

        def without():
            b.set("Thought", float(t["no_journal"]))
            b.set("Hint", 3.2)
        b.when(b.gt(b.get("JournalOwned"), 0.5), write, without)

    def eat():
        b.set("Choice1", 2.0)
        b.set("Stage1", b.maximum(b.get("Stage1"), 2.0))
        b.set("Entries", b.maximum(b.get("Entries"), 2.0))
        b.set("SaveNow", 1.0)
        # Whoever listens to Consume decides what the mushroom does. For now that is psyche_logic.py, which starts the transformation.
        b.set("Consume", 1.0)
        away()

    def leave_it():
        b.set("Choice1", b.pick(b.gt(b.get("Choice1"), 0.5), b.get("Choice1"), 3.0))
        b.set("Entries", b.maximum(b.get("Entries"), 2.0))
        b.set("SaveNow", 1.0)
        away()

    def away():
        b.set("ThoughtWant", 0.0)
        b.set("Hint", 0.0)
        b.view_player(1.0)
        enter(b, PLAY)

    def choose():
        b.when(any_of(b, USE), document, lambda: b.when(any_of(b, EAT), eat, lambda: b.when(any_of(b, BACK), leave_it)))
    b.when(b.gt(b.get("ModeTime"), 1.0), choose)


# ---------------------------------------------------------------- the journal


def take_journal(b):
    """The first time: the camera comes close to the desk, the journal is lifted and opens on its first entry."""
    b.set("Taken", 1.0)
    b.set("Page", journal.index("front"))
    b.view("Desk", 1.5)
    journal.open_book(b)
    x, y = PLACES["Desk"]
    b.set4("Thing", x, y, HIGH["Desk"], 1.0)
    b.set("ActAt", 1.0)
