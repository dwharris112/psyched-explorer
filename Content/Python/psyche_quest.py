"""The first quest: Morrow, his neighbours and the evening that never came. Written once like psyche_home.py; Blueprint nodes
or the editor script run it.

What is said and done stands in SourceArt/Quest/afternoon.story, not here. Tools/quest/story.py turns it into rows of numbers,
and this file only knows how to carry out a row. Three stories can be read side by side:

    T   what the player is part of. It waits for her answers
    S   what happens meanwhile, like Morrow walking up the hill
    R   what is said in passing

A new dimension brings a story, places (Tools/quest/where.py) and models of its own. Nothing in the player knows about them.
"""
import psyche_journal as journal
import psyche_moves as moves
import psyche_parts as parts
from psyche_moves import GUEST, LOOKING, PLAY

NAME = "Quest"
DATA = ("Quest/quest.json",)
FOLDERS = ("Quest",)
SETUP = "psyche_quest_setup"
REPLACES = ("CollisionGroundOtherb", "HomeSouvenir1", "HomeSouvenir1Ink")       # the ground of the dimension has a hill now, and the shelf something of his

STORY = parts.read(DATA[0])
OPS, SLOTS, SPOTS = STORY["ops"], STORY["slots"], STORY["spots"]
THREADS = ("T", "S", "R")
MOST = 7                                    # answers to one question
AFTERNOON = 1.0

PROGRESS = list(STORY["saved"])
STATE = {
    **{n: 0.0 for n in (*STORY["names"], *STORY["saved"])},
    "QuestBeat": 0.0, "Homeward": 0.0, "MushroomBack": 0.0, "WasLent": 0.0, "HasBook": 0.0, "TagRead": 0.0, "Woken": 0.0, "Still": 0.0, "Here": -1.0, "WasHere": -1.0, "HereTime": 0.0, "Idle": 0.0, "GearAngle": 0.0, "QuestX": 0.0, "QuestY": 0.0, "Stage": 0.0,
    # the three stories: the row they are at (below zero: none), how long they wait, and how long they have waited for a number
    **{t + n: v for t in THREADS for n, v in (("At", -1.0), ("Wait", 0.0), ("For", 0.0))}, "SNext": -1.0, "RNext": -1.0,
    "TStop": 0.0, "Held": 0.0,              # TStop: 1 a line waits for the player, 2 a question does
    # the row that is being carried out
    "Now": 0.0, "Row": 0.0, "Go": -1.0, "Rest": 0.0, "WaitedFor": 0.0, "Op": 0.0, "OpA": 0.0, "OpB": 0.0, "OpV": 0.0, "OpW": 0.0,
    # what the slips of paper show
    "Line": 0.0, "LineBy": 0.0, "LineRows": 1.0, "LineTime": 9.0, "LineLong": 1.0, "LineUp": 0.0, "LineFor": 0.0, "Sound": 0.0,
    **{n + str(k + 1): 0.0 for n in ("Opt", "Goal") for k in range(MOST)}, "OptN": 0.0, "OptUp": 0.0, "OptPick": 0.0, "AskLeft": 0.0, "AskTime": 0.0, "AskGoal": 0.0, "Flick": 0.0, "Hail": 0.0, "HailUp": 0.0,
    "LineWait": 0.0,                        # 1 while a line waits for a key, which then stands in its corner
    # what to do next, and for how long she has not got on. MapHint 1: shows the key of the map for a moment
    "NextStep": 0.0, "WasStep": 0.0, "StepTime": 0.0, "MapHint": 0.0,
    # looking for places where something can be done
    "SpotAt": 0.0, "SpotBest": -1.0, "SpotAway": 1e9, "SpotNear": -1.0, "SpotKind": 0.0,
    # numbers on their way somewhere: which row asked for it, and how far it is
    **{"G%d%s" % (k, n): v for k in range(SLOTS) for n, v in (("Row", -1.0), ("From", 0.0), ("At", 0.0))},
    "MTalk": 0.0, "FTalk": 0.0, "LookOn": 0.0, "ShownA": 0.0, "ShownB": 0.0, "ShownC": 0.0, "Tilt": 0.0,
    "MorrowUp": 1.0, "MSit": 1.0, "MMug": 1.0, "MorrowIs": 0.0,
    # worked out in every frame from what has been done
    **{n: 0.0 for n in ("Found", "Whole", "AskGuests", "FarPrism", "FarWeight", "OnLeft", "OnRight", "Balance", "BeamAt", "Company", "AtRock")},
    # the creatures. ShyAt: how near she may come before they go. The friend by the water comes nearer step by step
    "ShyAt": 950.0, "FriendStep": 0.0, "FriendUp": 0.0, "FriendWant": 0.0, "FriendCalm": 0.0, "FriendSit": 0.0,
}


def number_of(name): return float(STORY["mark_names"].index(name))


HOME_MARK = number_of("m_rock")


def mark(name):
    """x, y, z, yaw, height of the seat, how far it is behind her."""
    k = STORY["mark_names"].index(name)
    return [float(STORY["marks"][n][k * 9:k * 9 + 9]) for n in ("x", "y", "z", "yaw", "high", "back")]


STATE4 = {"MorrowAt": tuple(mark("m_rock")[:4]), "FriendAt": tuple(mark("friend")[:4]), "TalkTo": (0, 0, 0, 0), **{"%s%s" % (who, n): (0, 0, 0, 0) for who in ("Morrow", "Friend") for n in "ABC"},
          **{"Drive%d" % k: (0, 0, 0, 0) for k in range(8)}}

DRIVES = ("Idle", "GearAngle", "MLever", "MirrorsUp", "Loose", "Fallen", "ShownA", "ShownB", "ShownC", "CrystalOpen", "Lever", "OddTurn", "Bread", "WeightDown", "Tilt", "BeamUp",
          "BeamAt", "Prism", "Weight", "Guest", "Quest", "MachineShake", "OddShake", "Invite", "StoneA", "StoneB", "StoneC", "CarryStone", "Gather", "Keepsake", "Evening", "Always")      # as in Tools/quest/where.py

SOUNDS = {
    **{"S_Mumble%d" % k: (None, False, 1.0, 0, 0) for k in range(1, 6)},
    **{n: (None, False, 1.0, 0, 0) for n in STORY["sounds"] if n not in ("S_Pencil", "S_Creak", "S_Bite")},
    "S_CallsA": ("OtherAir", True, 0.75, 700, 5200), "S_CallsB": ("OtherAir", True, 0.75, 700, 5200), "S_Workshop": ("OtherAir", True, 0.6, 260, 1500),
    "S_Evening": ("Evening", True, 0.8, 0, 0),
}
LOUD = {"S_Scrape": 0.6, "S_Gears": 0.7, "S_Rattle": 0.7, "S_Clank": 0.6}

GO_ON = ("E", "SpaceBar", "LeftMouseButton", "Gamepad_FaceButton_Bottom", "Gamepad_FaceButton_Left")
DOWN = ("S", "Down", "MouseScrollDown", "Gamepad_DPad_Down")
UP = ("W", "Up", "MouseScrollUp", "Gamepad_DPad_Up")
USE = ("E", "Gamepad_FaceButton_Left")
DIGITS = ("One", "Two", "Three", "Four", "Five", "Six", "Seven")


def any_of(b, names):
    on = b.pressed(names[0])
    for n in names[1:]:
        on = b.either(on, b.pressed(n))
    return on


def is_(b, value, number): return b.lt(b.absolute(b.sub(value, number)), 0.5)


def between(b, value, low, high): return b.both(b.gt(value, b.sub(low, 0.01)), b.lt(value, b.add(high, 0.01)))


def near_to(b, name, goal, dt, seconds):
    """Moves a kept number towards 0 or 1 at an even pace."""
    now, step = b.get(name), b.div(dt, seconds)
    b.set(name, b.pick(b.gt(goal, now), b.minimum(b.add(now, step), goal), b.maximum(b.sub(now, step), goal)))


def soft(b, k): return b.mul(b.mul(k, k), b.sub(3.0, b.mul(k, 2.0)))


# ---- the tables of the story. Each column is one long text with rows of the same width.

def cell(b, column, row): return b.digits(STORY["story"][column], row, STORY["widths"][column])
def name_in(b, row): return b.word(STORY["story"]["name"], row, STORY["widths"]["name"])
def spot(b, column, row): return b.digits(SPOTS[column], row, STORY["spot_widths"][column])
def spot_name(b, column, row): return b.word(SPOTS[column], row, STORY["spot_widths"][column])
def of_mark(b, column, row): return b.digits(STORY["marks"][column], row, 9)


def nth(b, name, k):
    """The name of the k-th of some numbers, counted from 0: Opt1, Opt2 and so on."""
    return b.word("".join("%s%d" % (name, i + 1) for i in range(MOST)), k, len(name) + 1)


# ---------------------------------------------------------------- every frame


def tick(b, *_):
    b.set("QuestBeat", b.add(b.get("QuestBeat"), 1.0))
    b.when(b.gt(b.get("HomeBeat"), 1.5), lambda: live(b))


def live(b):
    dt = b.keep("QuestTime", b.mul(b.minimum(b.delta(), 0.1), b.sub(1.0, b.get("Pause"))))
    b.when(b.lt(b.get("Woken"), 0.5), lambda: wake(b))
    worlds(b, dt)
    try_out(b)
    glides(b, dt)
    homeward(b, dt)
    waits(b, dt)
    answers(b)
    step(b)
    places(b)
    sums(b, dt)
    next_step(b, dt)
    hand_over(b)
    friend(b, dt)
    paper(b, dt)
    people(b, dt)
    things(b, dt)


STATE["QuestTime"] = 0.0


def wake(b):
    """Once, after the saved numbers are back."""
    b.set("Woken", 1.0)
    # Nobody can come back into the middle of a sunset. The lever waits again.
    b.when(is_(b, b.get("Quest"), 6.0), lambda: b.set("Quest", 5.0))
    settle_morrow(b)


def worlds(b, dt):
    """World: where the journal thinks she is. Here: the same, but only once everything has stopped changing."""
    t = b.get("Seconds")
    b.set("World", b.pick(b.gt(t, 12.0), AFTERNOON, 0.0))
    b.set("Here", b.pick(b.gt(t, 19.9), AFTERNOON, b.pick(b.lt(t, 0.1), 0.0, -1.0)))

    def changed():
        b.set("WasHere", b.get("Here"))
        b.set("HereTime", 0.0)
        there = b.gt(b.get("Here"), 0.5)
        b.solid("QuestSolid", there)
        b.when(b.gt(b.get("Here"), 0.5), lambda: settle_morrow(b))
    b.when(b.gt(b.absolute(b.sub(b.get("Here"), b.get("WasHere"))), 0.5), changed)
    b.set("HereTime", b.add(b.get("HereTime"), dt))
    near_to(b, "Still", b.pick(b.gt(b.get("Here"), 0.5), 1.0, 0.0), dt, 4.0)


def homeward(b, dt):
    """The way back: the transformation runs the other way round, and at the end of it nothing has been eaten."""
    def going():
        left = b.keep("Seconds", b.maximum(b.sub(b.get("Seconds"), b.mul(dt, 1.15)), 0.0))

        def there():
            b.set("Homeward", 0.0)
            b.set("Started", 0.0)
            b.set("EatClock", -1.0)
            b.set4("Eaten", 0.0, 0.0, 0.0, 0.0)
            b.set("SaveNow", 1.0)
        # At home it is evening, on this one day.
        b.when(b.gt(b.get("HomeEvening"), 0.5), lambda: b.set("Evening", b.mul(b.clamp(b.sub(1.0, b.mul(left, 0.08)), 0.0, 1.0), 0.5)))
        b.when(b.lt(left, 0.0001), there)
    b.when(b.gt(b.get("Homeward"), 0.5), going)
    b.when(b.both(b.gt(b.get("HomeEvening"), 0.5), is_(b, b.get("Here"), 0.0)), lambda: b.set("Evening", b.minimum(b.add(b.get("Evening"), b.mul(dt, 0.0021)), 0.9)))

    # Where she came in, it grows again once she has turned her back on it.
    x, y, _ = b.place()
    ex, ey, ez, gone = b.get4("Eaten")
    away = b.maximum(b.absolute(b.sub(x, ex)), b.absolute(b.sub(y, ey)))
    b.when(b.both(b.gt(gone, 0.5), b.both(is_(b, b.get("Here"), AFTERNOON), b.gt(away, 900.0))), lambda: b.set4("Eaten", ex, ey, ez, 0.0))
    b.set("MushroomBack", b.pick(b.both(b.lt(gone, 0.5), b.lt(b.get("Homeward"), 0.5)), 1.0, 0.0))


def hand_over(b):
    """What this part of the game tells the others: who has the journal, the page in it, and that the dimension is complete."""
    b.when(b.gt(b.absolute(b.sub(b.get("Lent"), b.get("WasLent"))), 0.5), lambda: (b.set("JournalLent", b.get("Lent")), b.set("WasLent", b.get("Lent"))))
    b.set("HasBook", b.get("JournalOwned"))
    done = b.gt(b.get("Quest"), 7.5)

    def told():
        b.set("PageMorrow", 1.0)
        b.set("Dimension1", 1.0)
        b.set("SaveNow", 1.0)
    b.when(b.both(done, b.either(b.lt(b.get("PageMorrow"), 0.5), b.lt(b.get("Dimension1"), 0.5))), told)
    b.when(b.gt(b.get("Dimension1"), 0.5), lambda: b.set("Keepsake", 1.0))

    # On the shelf she looks at it, and there is a tag tied to it.
    close = b.both(is_(b, b.get("Mode"), LOOKING), b.both(is_(b, b.get("Near"), 9.0), b.gt(b.get("Keepsake"), 0.5)))

    def read():
        b.set("TagRead", 1.0)
        b.view("Keepsake", 0.9)
        b.set("RAt", float(STORY["scenes"]["keepsake"]))
        b.set("RWait", 0.0)

    def put_down():
        b.set("TagRead", 0.0)
        b.set("LineFor", 0.0)
    b.when(b.both(close, b.lt(b.get("TagRead"), 0.5)), read)
    b.when(b.both(b.gt(b.get("TagRead"), 0.5), b.lt(b.absolute(b.sub(b.get("Mode"), PLAY)), 0.5)), put_down)


def settle_morrow(b):
    """Where he is when she comes, and how his things stand. Both follow from how far the story is."""
    q = b.get("Quest")
    b.set("MorrowIs", HOME_MARK)
    done = b.pick(b.gt(b.get("Weight"), 1.5), 1.0, 0.0)
    for name in ("WeightDown", "OddTurn", "Lever"):
        b.set(name, done)
    b.set("CrystalOpen", b.pick(b.gt(b.get("Prism"), 1.5), 1.0, 0.0))
    for name in ("CarryStone", "StoneA", "StoneB", "StoneC", "FriendStep", "FriendUp", "FriendCalm", "FriendLeaves", "Bread", "Invite", "Sitting",
                 "Evening", "BeamUp", "GearSpeed", "MachineShake", "MStrike", "SeatFree", "EveningSeat", "Greeted", "Ended", "MBook", "MWrite", "Lent", "Lit", "Turns", "Puts", "StepTime"):
        b.set(name, 0.0)
    # The evening happens once. After it the machine lies where it fell, and nobody goes home.
    over = b.pick(b.gt(q, 6.5), 1.0, 0.0)
    for name, value in (("Fallen", 1.0), ("Loose", 2.0), ("MirrorsUp", 1.0), ("MLever", 1.0), ("Gather", b.pick(b.gt(q, 8.5), 0.3, 1.0)), ("OldFriend", 1.0)):
        b.set(name, b.mul(over, value))
    b.set4("MorrowAt", *mark("m_rock")[:4])
    for name, value in (("MSit", 1.0), ("MMug", 1.0), ("MGaze", 0.0), ("MorrowUp", 1.0)):
        b.set(name, value)

    def hill():
        b.set4("MorrowAt", *mark("m_hill")[:4])
        b.set("MorrowIs", number_of("m_hill"))
        b.set("MSit", 0.0)
        b.set("MMug", 0.0)
    b.when(b.both(b.gt(q, 2.5), b.lt(q, 6.5)), hill)

    def seat():
        b.set4("MorrowAt", *mark("m_seat")[:4])
        b.set("MorrowIs", number_of("m_seat"))
        b.set("MGaze", 0.4)
        b.set("MMug", 0.0)
    b.when(b.both(b.gt(q, 6.5), b.lt(q, 8.5)), seat)     # and later he is back at his rock, with company


# ---------------------------------------------------------------- the story


def begin(b, row):
    """Starts what the player is part of."""
    b.set("TAt", row)
    b.set("TWait", 0.0)
    b.set("TStop", 0.0)


def waits(b, dt):
    for t in THREADS:
        b.set(t + "Wait", b.maximum(b.sub(b.get(t + "Wait"), dt), 0.0))
    b.set("LineFor", b.maximum(b.sub(b.get("LineFor"), dt), 0.0))
    b.set("LineTime", b.add(b.get("LineTime"), dt))


def step(b):
    """Carries out one row of whichever story is ready. What the player is part of comes first."""
    def ready(t): return b.both(b.gt(b.get(t + "At"), -0.5), b.lt(b.get(t + "Wait"), 0.0001))
    b.set("Now", b.pick(b.both(ready("T"), b.lt(b.get("TStop"), 0.5)), 1.0, b.pick(ready("S"), 2.0, b.pick(ready("R"), 3.0, 0.0))))

    def carry_out():
        first = b.lt(b.get("Now"), 1.5)
        second = b.lt(b.get("Now"), 2.5)
        b.set("Row", b.pick(first, b.get("TAt"), b.pick(second, b.get("SAt"), b.get("RAt"))))
        b.set("WaitedFor", b.pick(first, b.get("TFor"), b.pick(second, b.get("SFor"), b.get("RFor"))))
        for name, column in (("Op", "op"), ("OpA", "a"), ("OpB", "b"), ("OpV", "v"), ("OpW", "w")):
            b.set(name, cell(b, column, b.get("Row")))
        b.set("Go", b.add(b.get("Row"), 1.0))
        b.set("Rest", 0.0)
        for name, job in JOBS.items():
            b.when(is_(b, b.get("Op"), OPS[name]), lambda job=job: job(b))
        for k, t in enumerate(THREADS):
            def back(t=t):
                b.set(t + "At", b.get("Go"))
                b.set(t + "Wait", b.get("Rest"))
                b.set(t + "For", b.get("WaitedFor"))
            b.when(is_(b, b.get("Now"), k + 1.0), back)
    b.when(b.gt(b.get("Now"), 0.5), carry_out)


def its(b): return name_in(b, b.get("Row"))


def do_end(b):
    b.set("Go", -1.0)
    b.when(is_(b, b.get("Now"), 1.0), lambda: let_go(b))

    def next_one():
        b.set("Go", b.get("SNext"))
        b.set("SNext", -1.0)
    b.when(is_(b, b.get("Now"), 2.0), next_one)

    def next_word():
        b.set("Go", b.get("RNext"))
        b.set("RNext", -1.0)
    b.when(is_(b, b.get("Now"), 3.0), next_word)


def let_go(b):
    b.set("LookOn", 0.0)

    def free():
        b.set("Held", 0.0)
        b.set("Mode", PLAY)
        b.set("ModeTime", 0.0)
        b.set("Hold", 0.0)
        b.set("LookFree", 0.0)
        b.set("SitWant", 0.0)
    b.when(b.gt(b.get("Held"), 0.5), free)


def do_hold(b):
    b.set("Held", 1.0)
    b.set("Mode", GUEST)
    b.set("ModeTime", 0.0)
    b.set("Hold", 1.0)
    b.set("LookFree", 1.0)


def new_line(b):
    rows = b.floor(b.mul(b.get("OpB"), 0.25))
    b.set("LineBy", b.sub(b.get("OpB"), b.mul(rows, 4.0)))
    b.set("LineRows", rows)
    b.set("Line", b.get("OpA"))
    b.set("LineTime", 0.0)
    b.set("LineLong", b.get("OpV"))
    b.set("Sound", -1.0)


def do_say(b):
    new_line(b)
    b.set("LineFor", 0.0)
    b.set("TStop", 1.0)


def do_pass(b):
    def show():
        new_line(b)
        b.set("LineFor", b.get("OpW"))
    b.when(b.lt(b.get("TStop"), 0.5), show)


def do_ask(b):
    b.set("AskLeft", b.get("OpA"))
    b.set("AskGoal", b.get("OpB"))
    b.set("AskTime", b.get("OpV"))
    b.set("OptN", 0.0)


def do_answer(b):
    def add():
        b.set_by(nth(b, "Opt", b.get("OptN")), b.get("OpA"))
        b.set_by(nth(b, "Goal", b.get("OptN")), b.get("OpB"))
        b.set("OptN", b.add(b.get("OptN"), 1.0))
    b.when(between(b, b.get_by(its(b)), b.get("OpV"), b.get("OpW")), add)
    b.set("AskLeft", b.sub(b.get("AskLeft"), 1.0))

    def ask():
        b.set("TStop", 2.0)
        b.set("OptPick", 0.0)
    b.when(b.lt(b.get("AskLeft"), 0.5), ask)


def do_set(b): b.set_by(its(b), b.get("OpV"))
def do_add(b): b.set_by(its(b), b.add(b.get_by(its(b)), b.get("OpV")))
def do_if(b): b.when(between(b, b.get_by(its(b)), b.get("OpV"), b.get("OpW")), lambda: b.set("Go", b.get("OpA")))
def do_go(b): b.set("Go", b.get("OpA"))
def do_wait(b): b.set("Rest", b.get("OpV"))
def do_save(b): b.set("SaveNow", 1.0)
def do_stand(b): b.set("SitWant", 0.0)


def do_until(b):
    def again():
        b.set("Go", b.get("Row"))
        b.set("Rest", 0.1)
        b.set("WaitedFor", b.add(b.get("WaitedFor"), 0.1))
    b.when(b.both(b.lt(b.get_by(its(b)), b.get("OpV")), b.lt(b.get("WaitedFor"), b.get("OpW"))), again, lambda: b.set("WaitedFor", 0.0))


def do_run(b):
    def now():
        b.set("SAt", b.get("OpA"))
        b.set("SWait", 0.0)
    b.when(b.gt(b.get("SAt"), -0.5), lambda: b.set("SNext", b.get("OpA")), now)


def do_chat(b):
    """Something said in passing. Whoever is still speaking may finish first."""
    def now():
        b.set("RAt", b.get("OpA"))
        b.set("RWait", 0.0)
    b.when(b.gt(b.get("RAt"), -0.5), lambda: b.set("RNext", b.get("OpA")), now)


def do_sound(b):
    for k, name in enumerate(STORY["sounds"]):
        b.when(is_(b, b.get("OpA"), float(k)), lambda name=name: b.sound(name, LOUD.get(name, 0.8), 1.0))


def do_act(b):
    for k, name in enumerate(STORY["acts"]):
        b.when(is_(b, b.get("OpA"), float(k)), lambda name=name: moves.act(b, name))


def do_move(b):
    b.set4("MorrowAt", *(of_mark(b, n, b.get("OpA")) for n in ("x", "y", "z", "yaw")))
    b.set("MorrowIs", b.get("OpA"))


def do_face(b):
    """She turns to somebody and looks at them until the scene is over."""
    x, y, z, _ = b.get4("MorrowAt")
    him = b.lt(b.get("OpA"), -0.5)
    row = b.maximum(b.get("OpA"), 0.0)
    b.set4("TalkTo", b.pick(him, x, of_mark(b, "x", row)), b.pick(him, y, of_mark(b, "y", row)), b.add(b.pick(him, b.sub(z, b.mul(b.get("MSit"), 55.0)), of_mark(b, "z", row)), 170.0), 0.0)
    tx, ty, _, _ = b.get4("TalkTo")
    moves.turn_to(b, tx, ty)
    b.set("LookOn", 1.0)


def do_camera(b):
    b.when(b.gt(b.get("OpA"), 0.5), lambda: b.view_by(its(b), b.get("OpV")), lambda: b.view_player(b.get("OpV")))


def do_sit(b): sit_down(b, True)
def do_rest(b): sit_down(b, False)


def sit_down(b, held):
    """held: she stays until the scene is over. Otherwise she gets up when she likes, as from any chair at home."""
    for k, name in enumerate(STORY["mark_names"]):
        x, y, z, yaw, high, back = mark(name)
        if high > 0:
            def down(place=(x, y, z, yaw, high, back)):
                moves.sit_at(b, *place)
                if held:
                    do_hold(b)
            b.when(is_(b, b.get("OpA"), float(k)), down)


def do_glide(b):
    """A number sets out for its goal. If something else is still on its way in that slot, it arrives at once."""
    for k in range(SLOTS):
        def start(k=k):
            g = "G%d" % k
            old = b.get(g + "Row")
            another = b.both(b.gt(old, -0.5), b.gt(b.absolute(b.sub(cell(b, "b", b.maximum(old, 0.0)), b.get("OpB"))), 0.5))
            b.when(another, lambda: b.set_by(name_in(b, b.get(g + "Row")), cell(b, "v", b.get(g + "Row"))))
            b.set(g + "From", b.get_by(its(b)))
            b.set(g + "At", 0.0)
            b.set(g + "Row", b.get("Row"))
        b.when(is_(b, b.get("OpA"), float(k)), start)


JOBS = {"end": do_end, "hold": do_hold, "say": do_say, "pass": do_pass, "ask": do_ask, "answer": do_answer, "set": do_set, "add": do_add, "if": do_if, "go": do_go, "wait": do_wait, "until": do_until,
        "run": do_run, "chat": do_chat, "glide": do_glide, "sound": do_sound, "move": do_move, "face": do_face, "camera": do_camera, "sit": do_sit, "rest": do_rest, "stand": do_stand, "act": do_act, "save": do_save}


def glides(b, dt):
    for k in range(SLOTS):
        def on(k=k):
            g = "G%d" % k
            row = b.get(g + "Row")
            at = b.keep(g + "At", b.minimum(b.add(b.get(g + "At"), b.div(dt, b.maximum(cell(b, "w", row), 0.01))), 1.0))
            b.set_by(name_in(b, row), b.lerp(b.get(g + "From"), cell(b, "v", row), soft(b, at)))
            b.when(b.gt(b.get(g + "At"), 0.9999), lambda: b.set(g + "Row", -1.0))
        b.when(b.gt(b.get("G%dRow" % k), -0.5), on)


# ---------------------------------------------------------------- the player's part in it


def answers(b):
    def go_on():
        # The first press finishes the writing, the next one goes on.
        def press():
            b.when(b.lt(b.get("LineTime"), b.mul(b.get("LineLong"), 0.9)), lambda: b.set("LineTime", b.get("LineLong")), lambda: b.set("TStop", 0.0))
        b.when(b.both(b.gt(b.get("LineTime"), 0.12), any_of(b, GO_ON)), press)

    def choose():
        _, sy = b.stick(True)
        last = b.sub(b.get("OptN"), 1.0)
        b.when(b.either(any_of(b, DOWN), b.both(b.lt(sy, -0.6), b.lt(b.get("Flick"), 0.5))), lambda: b.set("OptPick", b.minimum(b.add(b.get("OptPick"), 1.0), last)))
        b.when(b.either(any_of(b, UP), b.both(b.gt(sy, 0.6), b.lt(b.get("Flick"), 0.5))), lambda: b.set("OptPick", b.maximum(b.sub(b.get("OptPick"), 1.0), 0.0)))
        b.set("Flick", b.pick(b.gt(b.absolute(sy), 0.6), 1.0, 0.0))

        def chosen():
            begin(b, b.get_by(nth(b, "Goal", b.get("OptPick"))))
            b.sound("S_Pencil", 0.35, 1.2)
        for k, key in enumerate(DIGITS):
            def pick(k=k):
                b.set("OptPick", float(k))
                chosen()
            b.when(b.both(b.pressed(key), b.both(is_(b, b.get("TStop"), 2.0), b.gt(b.get("OptN"), k + 0.5))), pick)
        b.when(b.both(is_(b, b.get("TStop"), 2.0), any_of(b, ("Enter", *GO_ON))), chosen)
    def left():
        """A question that does not wait for ever. Saying nothing is an answer."""
        b.set("AskTime", b.sub(b.get("AskTime"), b.get("QuestTime")))
        b.when(b.lt(b.get("AskTime"), 0.001), lambda: (b.set("AskTime", 0.0), begin(b, b.get("AskGoal"))))
    b.when(b.both(is_(b, b.get("TStop"), 2.0), b.gt(b.get("AskTime"), 0.0)), left)
    b.when(is_(b, b.get("TStop"), 1.0), go_on, lambda: b.when(b.both(is_(b, b.get("TStop"), 2.0), b.gt(b.get("OptUp"), 0.5)), choose))


def places(b):
    """Goes through the places of the story, four in every frame, and remembers the nearest where something can be done."""
    x, y, _ = b.place()
    b.set("QuestX", x)
    b.set("QuestY", y)
    for _ in range(4):
        def one():
            k = b.get("SpotAt")
            dx, dy = b.sub(spot(b, "x", k), b.get("QuestX")), b.sub(spot(b, "y", k), b.get("QuestY"))
            away = b.root(b.add(b.mul(dx, dx), b.mul(dy, dy)))

            def close():
                def open_():
                    b.set("SpotBest", b.get("SpotAt"))
                    b.set("SpotAway", away)
                fits = b.both(*(between(b, b.get_by(spot_name(b, "name" + n, k)), spot(b, "lo" + n, k), spot(b, "hi" + n, k)) for n in "12"))
                b.when(b.both(fits, b.lt(away, b.get("SpotAway"))), open_)
            b.when(b.both(b.lt(away, spot(b, "r", k)), is_(b, spot(b, "here", k), b.get("Here"))), close)
            b.set("SpotAt", b.add(b.get("SpotAt"), 1.0))
        b.when(b.lt(b.get("SpotAt"), SPOTS["rows"] - 0.5), one)

    def all_seen():
        b.set("SpotNear", b.get("SpotBest"))
        b.set("SpotKind", b.pick(b.gt(b.get("SpotBest"), -0.5), spot(b, "kind", b.maximum(b.get("SpotBest"), 0.0)), -1.0))
        b.set("SpotBest", -1.0)
        b.set("SpotAway", 1e9)
        b.set("SpotAt", 0.0)
    b.when(b.gt(b.get("SpotAt"), SPOTS["rows"] - 0.5), all_seen)

    free = b.both(is_(b, b.get("Mode"), PLAY), b.both(b.lt(b.get("TAt"), -0.5), b.gt(b.get("SpotNear"), -0.5)))

    def something():
        near = b.get("SpotNear")

        def by_hand():
            b.set("Hail", spot(b, "tag", near))

            def use():
                moves.at_thing(b, spot(b, "x", b.get("SpotNear")), spot(b, "y", b.get("SpotNear")))
                begin(b, spot(b, "scene", b.get("SpotNear")))
                b.set("SpotNear", -1.0)
            # The slip has to be there first. The press that ends a conversation must not begin the next one.
            b.when(b.both(b.gt(b.get("HailUp"), 0.3), any_of(b, USE)), use)

        def by_itself():
            # 1: a remark, only once. 2: a scene. 4: something that happens beside her
            def remark():
                b.set_by(spot_name(b, "name1", b.get("SpotNear")), 1.0)
                b.set("RAt", spot(b, "scene", b.get("SpotNear")))
                b.set("RWait", 0.0)

            def aside():
                def start():
                    b.set("SAt", spot(b, "scene", b.get("SpotNear")))
                    b.set("SWait", 0.0)
                b.when(b.lt(b.get("SAt"), -0.5), start)
            b.when(is_(b, b.get("SpotKind"), 1.0), remark, lambda: b.when(is_(b, b.get("SpotKind"), 4.0), aside, lambda: begin(b, spot(b, "scene", b.get("SpotNear")))))
            b.set("SpotNear", -1.0)
        b.when(is_(b, b.get("SpotKind"), 0.0), by_hand, by_itself)
    b.when(free, something)


# ---------------------------------------------------------------- what follows from what has been done


def sums(b, dt):
    def yes(test): return b.pick(test, 1.0, 0.0)
    def got(name, much): return b.gt(b.get(name), much - 0.5)
    prism, weight = got("Prism", 2.0), got("Weight", 2.0)
    b.set("Found", b.add(b.add(yes(prism), yes(weight)), yes(got("Guest", 3.0))))
    b.set("AtRock", yes(got("Quest", 9.0)))
    b.set("Whole", yes(b.both(got("Prism", 3.0), got("Weight", 3.0))))
    b.set("AskGuests", yes(b.both(b.both(prism, weight), b.lt(b.get("Guest"), 0.5))))
    b.set("FarPrism", yes(b.gt(b.absolute(b.sub(b.get("MorrowIs"), number_of("m_prism"))), 0.5)))
    b.set("FarWeight", yes(b.gt(b.absolute(b.sub(b.get("MorrowIs"), number_of("m_weight"))), 0.5)))

    # the ray goes on for as long as every mirror looks where it should
    ok = []
    for n, turns in zip("ABC", STORY["turns"]):
        m = b.get("Mirror" + n)
        ok.append(is_(b, b.sub(m, b.mul(b.floor(b.div(m, 8.0)), 8.0)), float(turns)))
        b.set("Shown" + n, b.interp(b.get("Shown" + n), m, dt, 5.0))
    first, second = yes(ok[0]), yes(b.both(ok[0], ok[1]))
    b.set("BeamAt", b.add(b.add(1.0, first), b.add(second, yes(b.both(b.both(ok[0], ok[1]), ok[2])))))

    # the scales: the stones count for one, two and three
    for side, where in (("OnLeft", 1.0), ("OnRight", 2.0)):
        b.set(side, b.add(b.add(yes(is_(b, b.get("StoneA"), where)), b.mul(yes(is_(b, b.get("StoneB"), where)), 2.0)), b.mul(yes(is_(b, b.get("StoneC"), where)), 3.0)))
    apart = b.sub(b.get("OnRight"), b.get("OnLeft"))
    b.set("Balance", b.add(b.absolute(apart), b.sub(6.0, b.add(b.get("OnLeft"), b.get("OnRight")))))
    b.set("Tilt", b.interp(b.get("Tilt"), b.clamp(b.mul(apart, 0.4), -1.0, 1.0), dt, 2.6))

    # Everybody keeps a distance. How much depends on how she comes, and gets less with every step of the story.
    b.set("Company", b.pick(got("Quest", 5.0), 1.0, b.mul(b.add(b.add(b.get("HillTold"), yes(got("MetMorrow", 1.0))), b.get("Found")), 0.18)))
    pace = b.get("ShownSpeed")
    calm = b.pick(b.gt(b.get("SitDown"), 0.5), 300.0, b.pick(b.lt(pace, 20.0), 520.0, b.pick(b.lt(pace, 240.0), 760.0, 1250.0)))
    trust = b.pick(got("Quest", 7.0), 0.3, b.pick(got("Guest", 3.0), 0.55, 1.0))
    b.set("ShyAt", b.interp(b.get("ShyAt"), b.mul(calm, trust), dt, b.pick(b.gt(pace, 240.0), 3.0, 0.35)))


PATIENCE, AGAIN = 50.0, 80.0             # seconds without getting on before something comes to her mind, and before it does so again


def next_step(b, dt):
    """What she should do next, from how far everything is. 0 is nothing.
    The slip on her map asks for the same number (steps in SourceArt/Journal/worlds), so there is one instruction and not two."""
    q = b.get("Quest")
    def got(name, much): return b.gt(b.get(name), much - 0.5)      # noqa: E306
    prism = b.pick(got("Prism", 1.0), 4.0, 3.0)
    weight = b.pick(got("Weight", 1.0), b.pick(is_(b, b.get("Balance"), 0.0), 7.0, 6.0), 5.0)
    # The prism comes first, unless she has begun with the other one.
    first = b.pick(b.either(got("Prism", 2.0), b.both(is_(b, b.get("Prism"), 0.0), is_(b, b.get("Weight"), 1.0))), weight, prism)
    looking = b.pick(b.both(got("Prism", 2.0), got("Weight", 2.0)), b.pick(got("Guest", 1.0), 9.0, 8.0), first)
    there = b.pick(b.lt(q, 2.5), 1.0, b.pick(b.lt(q, 3.5), b.pick(b.lt(b.get("HillTold"), 0.5), 2.0, looking), b.minimum(b.add(q, 6.0), 14.0)))
    home = b.pick(b.both(b.gt(b.get("HomeEvening"), 0.5), b.lt(b.get("SitDown"), 0.5)), 15.0, 0.0)
    b.set("NextStep", b.pick(b.gt(b.get("World"), 0.5), there, b.pick(b.gt(b.get("Here"), -0.5), home, 0.0)))

    some = b.both(b.gt(b.get("NextStep"), 0.5), b.either(b.lt(q, 8.5), b.lt(b.get("Here"), 0.5)))      # later nobody has to hurry home

    # Where it is stands on the map from the moment she is sent there.
    for step, place in ((3.0, "crystals"), (5.0, "invention")):
        b.when(b.both(is_(b, b.get("NextStep"), step), b.gt(b.get("HillTold"), 0.5)), lambda place=place: journal.reveal(b, place))
    b.when(b.gt(b.get("MapHint"), 0.5), lambda: (b.set("MapHint", 0.0), b.set("Hint", 4.9)))

    # Walking around for long without getting on brings it back to her mind.
    walks = b.both(b.both(some, is_(b, b.get("Mode"), PLAY)), b.both(b.lt(b.get("TAt"), -0.5), is_(b, b.get("NextStep"), b.get("WasStep"))))
    b.set("WasStep", b.get("NextStep"))

    def lost():
        b.set("StepTime", b.add(b.get("StepTime"), dt))

        def think():
            b.set("StepTime", PATIENCE - AGAIN)
            b.set("RAt", b.digits(STORY["hints"], b.sub(b.get("NextStep"), 1.0), 5))
            b.set("RWait", 0.0)
        b.when(b.both(b.gt(b.get("StepTime"), PATIENCE), b.both(b.lt(b.get("RAt"), -0.5), b.lt(b.get("SAt"), -0.5))), think)
    b.when(walks, lost, lambda: b.when(b.lt(b.get("Pause"), 0.5), lambda: b.set("StepTime", 0.0)))


FRIEND = ("f_far", "f_tree", "f_near", "friend")        # where it stands, one after the other. The last is the bench


def friend(b, dt):
    """The one by the water. Running drives it away. It comes nearer when she is slow, more so when she stands still, looks
    somewhere else or sits. It never comes while she looks at it, and it only sits down beside her when she sits."""
    b.set("FriendWant", 0.0)
    b.set("FriendNear", 0.0)

    def waits_for_her():
        fx, fy, _, _ = b.get4("FriendAt")
        x, y, _, _ = b.get4("PlayerPos")
        cx, cy, _, _ = b.get4("CameraPos")
        dx, dy = b.sub(fx, x), b.sub(fy, y)
        away = b.root(b.add(b.mul(dx, dx), b.mul(dy, dy)))
        ax, ay = b.sub(x, cx), b.sub(y, cy)
        straight = b.div(b.add(b.mul(ax, dx), b.mul(ay, dy)), b.maximum(b.mul(away, b.root(b.add(b.mul(ax, ax), b.mul(ay, ay)))), 1.0))
        seen = b.gt(straight, 0.86)
        pace, sits = b.get("ShownSpeed"), b.gt(b.get("Sitting"), 0.5)
        near = b.lt(away, 1500.0)
        scared = b.either(b.both(b.gt(pace, 240.0), b.lt(away, 950.0)), b.both(b.gt(pace, 30.0), b.lt(away, 170.0)))

        def gone():
            def told(name, k):
                def tell():
                    b.set("FriendTold", k + 1.0)
                    b.set("RAt", float(STORY["scenes"][name]))
                    b.set("RWait", 0.0)
                return tell
            up = b.gt(b.get("FriendUp"), 0.5)
            b.when(b.both(up, b.both(b.gt(b.get("FriendCalm"), -1.0), b.lt(b.get("RAt"), -0.5))), lambda: b.when(is_(b, b.get("FriendTold"), 0.0), told("friend_gone", 0.0), lambda: b.when(is_(b, b.get("FriendTold"), 1.0), told("friend_gone_2", 1.0))))
            b.set("FriendCalm", -3.5)
            b.set("FriendStep", 0.0)

        def settles():
            rate = b.pick(sits, 1.5, b.pick(b.lt(pace, 20.0), b.pick(seen, 0.35, 1.0), b.pick(b.lt(pace, 240.0), b.pick(seen, 0.12, 0.3), 0.0)))
            b.set("FriendCalm", b.add(b.get("FriendCalm"), b.mul(b.pick(near, rate, 0.2), dt)))
        b.when(scared, gone, settles)
        last = b.pick(sits, 3.0, 2.0)
        ready = b.both(b.gt(b.get("FriendCalm"), 2.2), b.lt(b.get("FriendStep"), b.sub(last, 0.5)))

        def comes():
            """It is down and nobody looks: up again, one place nearer."""
            b.set("FriendStep", b.add(b.get("FriendStep"), 1.0))
            b.set("FriendCalm", 0.0)
        b.when(b.both(ready, b.lt(b.get("FriendUp"), 0.02)), comes)
        b.set("FriendWant", b.pick(b.both(b.gt(b.get("FriendCalm"), 0.0), b.lt(b.get("FriendCalm"), 2.2001)), 1.0, b.pick(b.both(b.gt(b.get("FriendCalm"), 0.0), b.gt(b.get("FriendStep"), b.sub(last, 0.5))), 1.0, 0.0)))

        def down():
            for k, name in enumerate(FRIEND):
                b.when(is_(b, b.get("FriendStep"), float(k)), lambda name=name: b.set4("FriendAt", *mark(name)[:4]))
            b.set("FriendSit", b.pick(b.gt(b.get("FriendStep"), 2.5), 1.0, 0.0))
        b.when(b.lt(b.get("FriendUp"), 0.02), down)
        b.when(b.both(b.gt(b.get("FriendStep"), 2.5), b.gt(b.get("FriendUp"), 0.97)), lambda: b.set("FriendNear", 1.0))
        b.when(b.gt(b.get("FriendLeaves"), 0.5), lambda: b.set("FriendWant", 0.0))
    b.when(b.either(is_(b, b.get("Guest"), 1.0), b.gt(b.get("Sitting"), 0.5)), waits_for_her)

    def up_on_the_hill():
        later = b.gt(b.get("Quest"), 8.5)
        b.set4("FriendAt", *(b.pick(later, p, q) for p, q in zip(mark("friend_rock")[:4], mark("friend_hill")[:4])))
        b.set("FriendSit", 1.0)
        b.set("FriendWant", b.pick(b.gt(b.get("OldFriend"), 0.5), 1.0, 0.0))
    b.when(b.gt(b.get("Quest"), 5.5), up_on_the_hill)
    near_to(b, "FriendUp", b.get("FriendWant"), dt, 0.9)


# ---------------------------------------------------------------- what can be seen of it


def paper(b, dt):
    said = b.either(is_(b, b.get("TStop"), 1.0), b.gt(b.get("LineFor"), 0.0))
    reading = b.gt(b.get("Pause"), 0.5)
    b.set("LineWait", b.pick(b.both(is_(b, b.get("TStop"), 1.0), b.gt(b.get("LineTime"), b.get("LineLong"))), 1.0, 0.0))
    b.set("Speaking", b.pick(b.both(said, b.lt(b.get("LineTime"), b.get("LineLong"))), 1.0, 0.0))
    near_to(b, "LineUp", b.pick(reading, 0.0, b.pick(said, 1.0, 0.0)), b.delta(), 0.2)
    near_to(b, "OptUp", b.pick(is_(b, b.get("TStop"), 2.0), 1.0, 0.0), b.delta(), 0.22)
    hail = b.both(is_(b, b.get("Mode"), PLAY), b.both(b.lt(b.get("TAt"), -0.5), b.both(b.gt(b.get("SpotNear"), -0.5), is_(b, b.get("SpotKind"), 0.0))))
    near_to(b, "HailUp", b.pick(hail, 1.0, 0.0), b.delta(), 0.22)

    def syllable():
        k = b.floor(b.mul(b.get("LineTime"), 6.5))

        def speak():
            b.set("Sound", k)
            say = b.add(b.mul(b.get("Line"), 0.618), b.mul(b.get("Sound"), 0.387))
            which = b.floor(b.mul(b.sub(say, b.floor(say)), 5.0))
            high = b.add(b.pick(is_(b, b.get("LineBy"), 3.0), 0.72, b.pick(is_(b, b.get("LineBy"), 2.0), 1.75, 1.0)), b.mul(b.sin(b.mul(b.get("Sound"), 2.3)), 0.06))
            loud = b.pick(is_(b, b.get("LineBy"), 2.0), 0.14, 0.42)
            for n in range(5):
                b.when(is_(b, which, float(n)), lambda n=n: b.sound("S_Mumble%d" % (n + 1), loud, high))
        b.when(b.gt(k, b.add(b.get("Sound"), 0.5)), speak)
    b.when(b.both(b.gt(b.get("Speaking"), 0.5), b.gt(b.get("LineBy"), 0.5)), syllable)


STATE["Speaking"] = 0.0


def people(b, dt):
    for who, talk in ((1.0, "MTalk"), (3.0, "FTalk")):
        b.set(talk, b.interp(b.get(talk), b.pick(b.both(b.gt(b.get("Speaking"), 0.5), is_(b, b.get("LineBy"), who)), 1.0, 0.0), dt, 6.0))
    arrived = b.clamp(b.mul(b.sub(b.get("Morph"), 0.8), 5.0), 0.0, 1.0)
    b.set4("MorrowA", b.get("MSit"), b.get("MMug"), b.get("MTalk"), b.get("MGaze"))
    b.set4("MorrowB", b.get("MStrike"), b.get("MWrite"), b.get("MBook"), b.mul(b.get("MorrowUp"), arrived))
    b.set4("MorrowC", b.get("Idle"), 0.0, 0.0, 0.0)
    b.set4("FriendA", b.get("FriendSit"), 0.0, b.get("FTalk"), 0.0)
    b.set4("FriendB", 0.0, 0.0, 0.0, b.mul(b.get("FriendUp"), arrived))
    b.set4("FriendC", b.get("Idle"), 0.0, 0.0, 0.0)

    def look():
        x, y, z, _ = b.get4("TalkTo")
        moves.look_at(b, x, y, b.sub(z, b.get("Lift")))
    b.when(b.gt(b.get("LookOn"), 0.5), look)


def things(b, dt):
    b.set("Idle", b.add(b.get("Idle"), dt))
    angle = b.add(b.get("GearAngle"), b.mul(b.get("GearSpeed"), dt))
    b.set("GearAngle", b.sub(angle, b.mul(b.floor(b.div(angle, 64.0)), 64.0)))     # after 64 every wheel has come round
    for k in range(8):
        b.set4("Drive%d" % k, *(b.get(n) for n in DRIVES[k * 4:k * 4 + 4]))


# ---------------------------------------------------------------- for trying it out

# Control and Page Down go one stage on, Control and Page Up one back: what the numbers are then, and where she stands.
STAGES = (
    ({"Quest": 0, "MetMorrow": 0}, "try_start"),
    ({"Quest": 0, "MetMorrow": 0}, "try_rock"),
    ({"Quest": 3, "MetMorrow": 1, "AskSun": 1}, "try_hill"),
    ({"Quest": 3, "MetMorrow": 1, "AskSun": 1, "HillTold": 1}, "try_crystals"),
    ({"Quest": 3, "MetMorrow": 1, "AskSun": 1, "HillTold": 1, "Prism": 2}, "try_odd"),
    ({"Quest": 3, "MetMorrow": 1, "AskSun": 1, "HillTold": 1, "Prism": 2, "Weight": 2, "Guest": 1}, "try_bench"),
    ({"Quest": 4, "MetMorrow": 1, "AskSun": 1, "HillTold": 1, "Prism": 2, "Weight": 2, "Guest": 3}, "try_hill"),
    ({"Quest": 5, "MetMorrow": 1, "AskSun": 1, "HillTold": 1, "Prism": 3, "Weight": 3, "Guest": 3}, "try_hill"),
    ({"Quest": 7, "MetMorrow": 1, "AskSun": 1, "HillTold": 1, "Prism": 3, "Weight": 3, "Guest": 3, "Said": 1}, "try_hill"),
    ({"Quest": 8, "MetMorrow": 1, "AskSun": 1, "HillTold": 1, "Prism": 3, "Weight": 3, "Guest": 3, "Said": 1}, "try_start"),
    ({"Quest": 9, "MetMorrow": 1, "AskSun": 1, "HillTold": 1, "Prism": 3, "Weight": 3, "Guest": 3, "Said": 1}, "try_rock"),
)


def try_out(b):
    held = b.either(b.key("LeftControl"), b.key("RightControl"))
    way = b.pick(b.pressed("PageDown"), 1.0, b.pick(b.pressed("PageUp"), -1.0, 0.0))

    def jump():
        b.set("Stage", b.clamp(b.add(b.get("Stage"), way), 1.0, float(len(STAGES))))
        for name in STORY["saved"]:
            b.set(name, 0.0)
        for name in ("SNext", "RNext", "TAt", "SAt", "RAt", "SpotNear", *("G%dRow" % k for k in range(SLOTS))):
            b.set(name, -1.0)
        for name, value in (("TStop", 0.0), ("LineFor", 0.0), ("Held", 0.0), ("LookOn", 0.0), ("SitWant", 0.0), ("LieWant", 0.0), ("Mode", PLAY), ("Hold", 0.0), ("LookFree", 0.0), ("Dark", 0.02), ("OpeningPlayed", 1.0),
                            ("JournalOwned", 1.0), ("Taken", 1.0), ("Started", 1.0), ("EatClock", -1.0), ("Seconds", 20.0), ("LieDown", 0.0), ("SitDown", 0.0),
                            ("Homeward", 0.0), ("HomeEvening", 0.0), ("PageMorrow", 0.0), ("Dimension1", 0.0), ("Stage1", 2.0)):
            b.set(name, value)
        b.set4("Eaten", *STORY["mushroom"], 1.0)
        b.view_player(0.0)
        for k, (numbers, place) in enumerate(STAGES):
            def go(numbers=numbers, place=place):
                for name, value in numbers.items():
                    b.set(name, float(value))
                x, y, z, yaw, _, _ = mark(place)
                b.put_player(x, y, z + 4.0, yaw)
                b.look_along(yaw, -6.0)
            b.when(is_(b, b.get("Stage"), k + 1.0), go)
        settle_morrow(b)
    b.when(b.both(held, b.either(b.pressed("PageDown"), b.pressed("PageUp"))), jump)
