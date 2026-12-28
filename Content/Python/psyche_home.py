"""Life at home, written once like psyche_logic.py: waking up, everything that can be used, the field journal, the
first mushroom and what is remembered. psyche_blueprint.py draws it as nodes in BP_Home. psyche_play.py runs it in the
editor if that did not work. `b` is one of the two.

All numbers live in the Material Parameter Collection MPC_Home, because the materials of the home, the journal and
the paper slips read the same ones. The names in PROGRESS are kept on disk.
"""
import math

PLAY, WAKING, READING, EXAMINING, SITTING, LOOKING = 0.0, 1.0, 2.0, 3.0, 4.0, 5.0

# What is remembered between sessions. New names may be added at the end, nothing has to be deleted for that.
PROGRESS = ["OpeningPlayed", "JournalOwned", "Entries", "Stage1", "Choice1", "Dimension1", "Shelf1", "CabinStage", "MapSeen"]
# Stage1: 0 nothing, 1 written down, 2 eaten, 3 its dimension is complete. Choice1: 1 documented, 2 consumed, 3 left alone.

STATE = {
    **{n: 0.0 for n in PROGRESS},
    "HomeBeat": 0.0, "Mode": 0.0, "ModeTime": 0.0, "Hold": 0.0, "Pause": 0.0, "Dark": -1.0, "WakeCut": 0.0, "Pad": 0.0, "Near": 0.0, "SaveNow": 0.0, "SavesItself": 0.0, "Hint": 0.0,
    "Inside": 0.0, "OnWood": 0.0, "HomeTime": 0.0, "DoorOpen": 0.0, "DoorWant": 0.0, "Fire": 1.0, "FireWant": 1.0, "Rock": 0.0, "RockWant": 0.0, "Taken": 0.0,
    "LieDown": 0.0, "SitDown": 0.0, "StretchUp": 0.0, "Crouch": 0.0, "LieWant": 0.0, "SitWant": 0.0, "CrouchWant": 0.0, "SeatHigh": 46.0, "SeatBack": 46.0,
    "Consume": 0.0,
    "Tag": 0.0, "TagUp": 0.0, "Thought": 0.0, "ThoughtUp": 0.0, "ThoughtWant": 0.0,
    "BookUp": 0.0, "BookOpen": 0.0, "BookWant": 0.0, "Page": 0.0, "PageFrom": 0.0, "PageTo": 0.0, "Turn": 0.0, "TurnDir": 0.0, "Jump": -1.0, "Marked": 0.0, "Hover": -1.0,
    "Zoom": 0.0, "ZoomWant": 0.0, "ZoomX": 0.0, "ZoomY": 0.0, "CursorX": 5.0, "CursorY": -6.0,
}
STATE4 = {"MushroomAt": (0, 0, 0, 0), "PoseC": (0, 0, 0, 0)}

REACH, MUSHROOM_REACH = 112.0, 150.0
USE = ("E", "Gamepad_FaceButton_Left")
OPEN_JOURNAL = ("J", "Gamepad_Special_Left")
BACK = ("Q", "Gamepad_FaceButton_Right")
EAT = ("F", "Gamepad_FaceButton_Top")
CLICK = ("LeftMouseButton", "Gamepad_FaceButton_Bottom")
NEXT_PAGE = ("D", "Right", "MouseScrollDown", "Gamepad_RightShoulder")
LAST_PAGE = ("A", "Left", "MouseScrollUp", "Gamepad_LeftShoulder")
ANY_PAD = ("Gamepad_FaceButton_Bottom", "Gamepad_FaceButton_Left", "Gamepad_FaceButton_Right", "Gamepad_FaceButton_Top", "Gamepad_Special_Left", "Gamepad_RightShoulder", "Gamepad_LeftShoulder")
KINDS = ("Door", "Desk", "Stove", "Chair", "Rocker", "Bed", "Books", "Board", "Shelf", "Window")    # number 1 and so on
MUSHROOM = float(len(KINDS) + 1)
RIBBON_PAGES = (0.0, 2.0, 3.0, 5.0, 6.0)        # where each cloth mark leads
FIRST_ENTRY, MUSHROOM_ENTRY = 0.0, 4.0
WAKE_UP = dict(fade_from=2.4, fade=3.4, sit=(8.0, 10.2), stretch=(11.4, 12.6, 13.7, 14.8), stand=(15.0, 16.3), close=14.6, end=16.6)


def any_of(b, names):
    on = b.pressed(names[0])
    for n in names[1:]:
        on = b.either(on, b.pressed(n))
    return on


def is_(b, value, number):
    """Whether a number that is kept as a decimal is this one."""
    return b.lt(b.absolute(b.sub(value, number)), 0.5)


def pose_time(b, t, a, z, v0, v1):
    """From v0 to v1 between two moments, starting and ending softly."""
    k = b.remap(t, a, z, 0.0, 1.0)
    return b.lerp(v0, v1, b.mul(b.mul(k, k), b.sub(3.0, b.mul(k, 2.0))))


def glide(b, name, goal, dt, seconds):
    """Moves a kept number towards a goal at an even pace. The goal is 0 to 1."""
    now, step = b.get(name), b.div(dt, seconds)
    b.set(name, b.pick(b.gt(goal, now), b.minimum(b.add(now, step), goal), b.maximum(b.sub(now, step), goal)))


def tick(b, home, words):
    """home is SourceArt/home.json, words is SourceArt/Journal/words.json."""
    dt = b.minimum(b.delta(), 0.1)
    b.when(b.lt(b.get("HomeBeat"), 0.5), lambda: begin(b, home))
    b.set("HomeBeat", b.add(b.get("HomeBeat"), 1.0))
    b.set("HomeTime", b.add(b.get("HomeTime"), dt))
    b.set("ModeTime", b.add(b.get("ModeTime"), dt))
    which_hand(b)
    where(b, home, dt)

    b.when(is_(b, b.get("Mode"), PLAY), lambda: playing(b, home, words, dt), lambda: b.when(
        is_(b, b.get("Mode"), READING), lambda: reading(b, home, dt), lambda: b.when(
            is_(b, b.get("Mode"), WAKING), lambda: waking(b, dt), lambda: busy(b, home, words, dt))))
    settle(b, dt)
    remember(b)


# ---------------------------------------------------------------- beginning


def begin(b, home):
    b.load(PROGRESS)
    x, y, z, yaw = home["start"]
    b.put_player(x, y, z, yaw)
    b.look_along(yaw + 24.0, -9.0)
    b.set("Dark", 1.0)
    b.set("Taken", b.get("JournalOwned"))
    b.set("ModeTime", 0.0)
    b.set("SeatHigh", home["seats"]["Bed"][4])
    b.set("SeatBack", home["seats"]["Bed"][5])

    def first_morning():
        b.set("Mode", WAKING)
        b.set("LieDown", 1.0)
        b.set("SitDown", 1.0)
        b.set("Hold", 1.0)
        b.view("WakeA", 0.0)
    b.when(b.lt(b.get("OpeningPlayed"), 0.5), first_morning)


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
    """Inside or outside, on wood or on the ground, and which landmarks have been reached."""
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
    for k, (_, (lx, ly), near) in enumerate(home["landmarks"]):
        bit = float(2 ** k)
        ex, ey = b.sub(x, lx), b.sub(y, ly)
        close = b.lt(b.add(b.mul(ex, ex), b.mul(ey, ey)), near * near)

        def look(bit=bit):
            seen = b.floor(b.div(b.get("MapSeen"), bit))
            fresh = b.lt(b.sub(seen, b.mul(b.floor(b.mul(seen, 0.5)), 2.0)), 0.5)

            def draw():
                b.set("MapSeen", b.add(b.get("MapSeen"), bit))
                b.set("SaveNow", 1.0)
                b.when(b.gt(b.get("JournalOwned"), 0.5), lambda: b.sound("S_Pencil", 0.35, 1.0))
            b.when(fresh, draw)
        b.when(close, look)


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
        rate = b.pick(waiting, 0.0, b.pick(opening, 1.0 / WAKE_UP["fade"], 0.8))
        dark = b.keep("Dark", b.sub(b.get("Dark"), b.mul(dt, rate)))
        b.fade(b.clamp(soft(b, b.clamp(dark, 0.0, 1.0)), 0.0, 1.0))
    b.when(b.gt(b.get("Dark"), -0.3), fade)
    b.set("Pause", b.pick(is_(b, b.get("Mode"), READING), 1.0, 0.0))


def soft(b, k):
    return b.mul(b.mul(k, k), b.sub(3.0, b.mul(k, 2.0)))


def remember(b):
    """What the forest gives back, and the disk."""
    def finished():
        b.set("Shelf1", 1.0)
        b.set("CabinStage", 1.0)
        b.set("SaveNow", 1.0)
    b.when(b.both(b.lt(b.get("Shelf1"), 0.5), b.both(b.gt(b.get("Seconds"), 19.9), b.gt(b.get("Stage1"), 1.5))), finished)

    # A dimension reports that it is complete by setting Dimension1. Control and End do the same, for trying it out.
    b.when(b.both(b.key("LeftControl"), b.pressed("End")), lambda: b.set("Dimension1", 1.0))

    def complete():
        b.set("Stage1", 3.0)
        b.set("Shelf1", 1.0)
        b.set("CabinStage", 1.0)
        b.set("SaveNow", 1.0)
    b.when(b.both(b.gt(b.get("Dimension1"), 0.5), b.lt(b.get("Stage1"), 2.5)), complete)

    def forget():
        for name in PROGRESS:
            b.set(name, 0.0)
        b.save(PROGRESS)
        b.restart()
    b.when(b.both(b.key("LeftControl"), b.pressed("Delete")), forget)

    def write():
        b.set("SaveNow", 0.0)
        b.save(PROGRESS)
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
    say = b.pick(b.both(b.gt(b.get("Hint"), 0.0), owned), float(p["have_journal"]), -1.0)
    say = b.pick(b.gt(b.get("Seconds"), 19.9), float(p["home"]), say)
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
        when_near("Books", lambda: look_at(b, "Books", words["thoughts"]["books"]))
        when_near("Board", lambda: look_at(b, "Board", words["thoughts"]["board"]))
        when_near("Shelf", lambda: look_at(b, "Shelf", b.pick(b.gt(b.get("Shelf1"), 0.5), float(words["thoughts"]["shelf_1"]), float(words["thoughts"]["shelf"]))))
        when_near("Window", lambda: look_at(b, "Window", words["thoughts"]["window"]))
        b.when(is_(b, b.get("Near"), MUSHROOM), lambda: examine(b))
    free = b.lt(b.get("Hold"), 0.5)
    b.when(b.both(free, any_of(b, USE)), use)
    b.when(b.both(b.both(is_(b, b.get("Mode"), PLAY), b.gt(b.get("JournalOwned"), 0.5)), any_of(b, OPEN_JOURNAL)), lambda: open_journal(b))


def slip(b, words, say, dt):
    """Shows a slip, or lets the last one slide away when there is nothing to say (below zero)."""
    number = b.add(say, b.mul(b.get("Pad"), float(words["pad"])))
    b.when(b.gt(say, -0.5), lambda: b.set("Tag", number))
    glide(b, "TagUp", b.pick(b.gt(say, -0.5), 1.0, 0.0), dt, 0.22)


def door(b):
    b.set("DoorWant", b.sub(1.0, b.get("DoorWant")))
    b.when(b.gt(b.get("DoorWant"), 0.5), lambda: b.sound("S_DoorOpen", 0.7, 1.0), lambda: b.sound("S_DoorClose", 0.7, 1.0))
    b.solid("CabinDoor", b.lt(b.get("DoorWant"), 0.5))


def look_at(b, view, thought):
    enter(b, LOOKING)
    b.set("Hold", 1.0)
    b.set("Thought", thought if not isinstance(thought, int) else float(thought))
    b.set("ThoughtWant", 1.0)
    b.view(view, 1.0)


def stove(b, words):
    b.set("FireWant", b.pick(b.gt(b.get("FireWant"), 0.7), 0.4, 1.0))
    b.sound("S_Creak", 0.5, 1.2)
    look_at(b, "Stove", words["thoughts"]["stove"])


def sit(b, home, kind):
    x, y, z, yaw, high, back = home["seats"][kind]
    enter(b, SITTING)
    b.set("Hold", 1.0)
    b.put_player(x, y, z, yaw)
    b.set("SeatHigh", high)
    b.set("SeatBack", back)
    b.set("SitWant", 1.0)
    b.set("LieWant", 1.0 if kind == "Bed" else 0.0)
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
    b.face(mx, my)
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
            b.set("Page", MUSHROOM_ENTRY)
            b.sound("S_Pencil", 0.8, 1.0)
            open_journal(b)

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
    b.set("Page", FIRST_ENTRY)
    b.view("Desk", 1.5)
    open_journal(b)


def open_journal(b):
    enter(b, READING)
    b.set("Hold", 1.0)
    page = b.get("Page")
    b.set("PageFrom", page)
    b.set("PageTo", page)
    for name in ("Turn", "TurnDir", "Zoom", "ZoomWant", "BookOpen"):
        b.set(name, 0.0)
    b.set("Jump", -1.0)
    b.set("BookWant", 1.0)
    b.sound("S_BookOpen", 0.7, 1.0)


def there_is(b, page):
    """Pages that would give something away are not there yet."""
    after = b.either(b.gt(b.absolute(b.sub(page, 1.0)), 0.5), b.gt(b.get("Entries"), 1.5))
    entry = b.either(b.gt(b.absolute(b.sub(page, MUSHROOM_ENTRY)), 0.5), b.gt(b.get("Stage1"), 0.5))
    beyond = b.either(b.gt(b.absolute(b.sub(page, 5.0)), 0.5), b.gt(b.get("Stage1"), 1.5))
    return b.both(after, b.both(entry, beyond))


def reading(b, home, dt):
    b.set("Hold", 1.0)
    glide(b, "TagUp", 0.0, dt, 0.2)

    def opening():
        glide(b, "BookUp", 1.0, dt, 0.6)
        b.when(b.gt(b.get("BookUp"), 0.6), lambda: glide(b, "BookOpen", 1.0, dt, 0.75))

    def closing():
        glide(b, "BookOpen", 0.0, dt, 0.5)
        b.when(b.lt(b.get("BookOpen"), 0.3), lambda: glide(b, "BookUp", 0.0, dt, 0.45))
        b.when(b.lt(b.get("BookUp"), 0.001), put_away)

    def put_away():
        def keep_it():
            b.set("JournalOwned", 1.0)
            b.set("Entries", b.maximum(b.get("Entries"), 1.0))
            b.set("Hint", 9.0)
            b.set("SaveNow", 1.0)
        b.when(b.lt(b.get("JournalOwned"), 0.5), keep_it)
        b.view_player(1.1)
        enter(b, PLAY)
    b.when(b.gt(b.get("BookWant"), 0.5), opening, closing)
    glide(b, "Zoom", b.get("ZoomWant"), dt, 0.45)
    turning(b, dt)
    pointer(b, dt)

    def hands():
        def shut():
            b.set("BookWant", 0.0)
            b.set("ZoomWant", 0.0)
            b.sound("S_BookClose", 0.7, 1.0)
        b.when(b.either(any_of(b, OPEN_JOURNAL), any_of(b, BACK)), shut)
        for k, key in enumerate(("One", "Two", "Three", "Four", "Five")):
            b.when(b.pressed(key), lambda k=k: b.set("Jump", RIBBON_PAGES[k]))
        b.when(b.pressed("Gamepad_DPad_Down"), lambda: next_ribbon(b, 1.0))
        b.when(b.pressed("Gamepad_DPad_Up"), lambda: next_ribbon(b, -1.0))
        b.when(any_of(b, NEXT_PAGE), lambda: leaf(b, 1.0))
        b.when(any_of(b, LAST_PAGE), lambda: leaf(b, -1.0))
        b.when(any_of(b, CLICK), lambda: click(b))
    b.when(b.both(b.gt(b.get("BookWant"), 0.5), b.gt(b.get("BookOpen"), 0.95)), hands)


def next_ribbon(b, way):
    goal = b.clamp(b.add(b.get("Marked"), way), 0.0, 4.0)
    goal = b.pick(b.both(is_(b, goal, 3.0), b.lt(b.get("Stage1"), 1.5)), b.add(goal, way), goal)
    b.set("Jump", ribbon_page(b, goal))


def ribbon_page(b, ribbon):
    page = RIBBON_PAGES[0]
    for k in range(1, 5):
        page = b.pick(b.gt(ribbon, k - 0.5), RIBBON_PAGES[k], page)
    return page


def leaf(b, way):
    """One spread on or back. Up to two spreads that are not there yet are passed over."""
    def go():
        page = b.add(b.get("Page"), way)
        for _ in range(2):
            page = b.pick(there_is(b, page), page, b.add(page, way))
        b.set("Jump", b.clamp(page, 0.0, 6.0))
    b.when(b.lt(b.absolute(b.get("TurnDir")), 0.5), go)


def turning(b, dt):
    """A leaf that is on its way, or the start of one."""
    def move():
        b.set("Turn", b.add(b.get("Turn"), b.mul(b.get("TurnDir"), b.div(dt, 0.68))))

        def lands_left():
            b.set("PageFrom", b.get("PageTo"))
            b.set("Turn", 0.0)
            b.set("TurnDir", 0.0)

        def lands_right():
            b.set("PageTo", b.get("PageFrom"))
            b.set("Turn", 0.0)
            b.set("TurnDir", 0.0)
        b.when(b.gt(b.get("Turn"), 0.999), lands_left, lambda: b.when(b.lt(b.get("Turn"), 0.004), lands_right))

    def start():
        goal, page = b.get("Jump"), b.get("Page")

        def on():
            b.set("PageFrom", page)
            b.set("PageTo", goal)
            b.set("Turn", 0.005)
            b.set("TurnDir", 1.0)

        def back():
            b.set("PageTo", page)
            b.set("PageFrom", goal)
            b.set("Turn", 0.995)
            b.set("TurnDir", -1.0)

        def turn():
            b.when(b.gt(goal, page), on, back)
            b.set("Page", goal)
            b.set("ZoomWant", 0.0)
            b.sound("S_PageTurn", 0.75, b.add(0.95, b.mul(b.sin(b.mul(b.get("HomeTime"), 7.0)), 0.07)))
        b.when(b.both(b.gt(b.absolute(b.sub(goal, page)), 0.5), there_is(b, goal)), turn)
        b.set("Jump", -1.0)
    b.when(b.gt(b.absolute(b.get("TurnDir")), 0.5), move, lambda: b.when(b.gt(b.get("Jump"), -0.5), start))
    page = b.get("Page")
    b.set("Marked", b.pick(b.gt(page, 5.5), 4.0, b.pick(b.gt(page, 4.5), 3.0, b.pick(b.gt(page, 2.5), 2.0, b.pick(b.gt(page, 1.5), 1.0, 0.0)))))


def pointer(b, dt):
    """The pencil follows the mouse or the left stick."""
    mx, my = b.mouse()
    sx, sy = b.stick(True)
    b.set("CursorX", b.clamp(b.add(b.get("CursorX"), b.add(b.mul(mx, 0.75), b.mul(sx, b.mul(dt, 17.0)))), -15.5, 19.0))
    b.set("CursorY", b.clamp(b.add(b.get("CursorY"), b.add(b.mul(my, 0.75), b.mul(sy, b.mul(dt, 17.0)))), -10.0, 10.0))
    over = b.both(b.gt(b.get("CursorX"), 14.6), b.lt(b.get("Zoom"), 0.1))
    b.set("Hover", b.pick(over, b.clamp(b.floor(b.div(b.sub(9.1, b.get("CursorY")), 3.4)), 0.0, 4.0), -1.0))


def click(b):
    def look_closer():
        b.set("ZoomWant", b.sub(1.0, b.get("ZoomWant")))

        def aim():
            b.set("ZoomX", b.clamp(b.get("CursorX"), -9.5, 9.5))
            b.set("ZoomY", b.clamp(b.get("CursorY"), -6.5, 6.5))
        b.when(b.gt(b.get("ZoomWant"), 0.5), aim)
    b.when(b.gt(b.get("Hover"), -0.5), lambda: b.set("Jump", ribbon_page(b, b.get("Hover"))), look_closer)
