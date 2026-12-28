"""Plays the first quest without Unreal, once with the nodes and once with the understudy, like test_blueprint.py, whose
stand-in for Unreal it borrows. Shows that every scene can be reached and ends, not how it looks.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "test_blueprint.py"), encoding="utf-8") as f:
    exec(compile(f.read().split("# ---- the first morning")[0], os.path.join(HERE, "test_blueprint.py"), "exec"))
import psyche_quest as quest  # noqa: E402

TEXTS = {unit: (who, words) for unit, who, words in quest.STORY["texts"]}
SCENES = quest.STORY["scenes"]
heard = []


def listen():
    line = (round(now("Line")), round(now("TStop")), now("LineFor") > 0)
    if (line[1] == 1 or line[2]) and (not heard or heard[-1] != TEXTS[line[0]]):
        heard.append(TEXTS[line[0]])


def talk(*picks, most=120):
    """Goes on through a conversation, and takes the answers that hold these words."""
    picks, begin = list(picks), clock
    while now("TAt") > -0.5 or now("Held") > 0.5:
        listen()
        if now("TStop") == 1.0 and now("LineTime") > 0.2:
            frame((), ("E",))
        elif now("TStop") == 2.0 and now("OptUp") > 0.9:
            offered = [TEXTS[round(now("Opt%d" % (k + 1)))][1] for k in range(round(now("OptN")))]
            want = picks.pop(0)
            k = next((i for i, words in enumerate(offered) if want in words), None)
            assert k is not None, (want, offered)
            while round(now("OptPick")) != k:
                frame((), ("Down",))
            frame((), ("E",))
        else:
            frame()
        assert clock - begin < most, ("this never ends", now("TAt"), now("TWait"), now("TStop"), heard[-3:])
    assert not picks, picks


def said(words): return any(words in w for _, w in heard)


def jump(times=1):
    for _ in range(times):
        frame({"LeftControl"}, ("PageDown",))
        frame()


# ---- the test key: over there, beside the mushroom
frame()
wait(0.2)
assert not one.things, "in the forest nothing of the dimension may stop her"
jump()
wait(0.5)
assert now("Seconds") == 20.0 and now("World") == 1.0 and now("Here") == 1.0 and one.things and now("Mode") == 0.0 and now("Hold") == 0.0 and one.dark == 0.0
wait(4)
assert now("ShadowDrift") < 0.01, "the shadows stand still"
for _ in range(400):
    frame()
    listen()
assert said("It got quiet") and said("Something is standing"), heard
jump()
wait(0.3)
rock = quest.mark("m_rock")
assert one.vectors["MorrowAt"][:2] == (rock[0], rock[1]) and now("MSit") == 1.0

# ---- the stranger
go(*rock[:2], near=230)
wait(0.6)
assert now("HailUp") == 1.0 and TEXTS[round(now("Hail"))][1] == "Say hello"
frame((), ("E",))
frame()
frame()
assert now("Held") == 1.0 and now("Mode") == 6.0
at = list(one.at)
talk("Where am I", "Who are the ones", "Forty thousand", "What is all this", "ever tried to leave", "Why doesn't the sun move")
assert math.dist(at, one.at) < 1 and now("Mode") == now("Hold") == 0.0
order = [w for _, w in heard]
i = order.index("Oh. You're new.")
assert order[i:i + 6] == ["Oh. You're new.", "What are you doing?", "Waiting for that rock to move.", "How long have you been waiting?", "About forty thousand years.", "Starting to think it's dead."], order[i:i + 7]
assert said("There was only the one.") and said("I've been building one of those.") and progress()["Quest"] == 3.0
assert any(n.startswith("S_Mumble") for n in one.sounds)
wait(4)
hill = quest.mark("m_hill")
assert one.vectors["MorrowAt"][:2] == (hill[0], hill[1]) and now("MorrowUp") == 1.0 and now("MSit") == 0.0

# ---- the invention
go(*hill[:2], near=200)
wait(0.6)
frame((), ("E",))
frame()
talk("Why do you want")
assert said("The Tomorrow Machine.") and said("I've seen everything else.") and progress()["HillTold"] == 1.0


# ---- the prism: the ray has to go over all three mirrors
P = quest.STORY["spots"]


def place(scene):
    """Where the story lets her do this."""
    w = quest.STORY["spot_widths"]
    for r in range(P["rows"]):
        if int(P["scene"][r * w["scene"]:(r + 1) * w["scene"]]) == SCENES[scene]:
            return [float(P[n][r * w[n]:(r + 1) * w[n]]) for n in "xy"]


def use(scene, near=70.0, most=1.0):
    go(*place(scene), near=near)
    wait(0.8)
    assert now("HailUp") > 0.9, (scene, now("SpotNear"))
    tag = TEXTS[round(now("Hail"))][1]
    frame((), ("E",))
    frame()
    return tag


def carry_on(seconds=2.0):
    wait(seconds)
    talk()


one.at[:] = [*quest.mark("try_crystals")[:2], one.at[2]]
two.at[:] = one.at
go(*place("prism_find"), near=300, stop=lambda: now("TAt") > -0.5)
wait(0.6)
talk()
assert now("Prism") == 1.0 and said("I took the stairs.") and round(now("MorrowIs")) == quest.number_of("m_prism")
turns = quest.STORY["turns"]
for n, times in zip("ABC", turns):
    for k in range(times):
        assert use("turn_" + n.lower(), 90) == "Turn the mirror"
        wait(0.7 if (n, k) != ("C", times - 1) else 0.0)
assert now("BeamAt") == 4.0
carry_on(1.0)
assert now("Prism") == 2.0 and now("CrystalOpen") == 1.0 and said("It's mostly yesterday.") and progress()["Prism"] == 2.0

# ---- the counterweight: three stones that count for one, two and three
one.at[:] = [*quest.mark("try_odd")[:2], one.at[2]]
two.at[:] = one.at
go(*place("weight_find"), near=300, stop=lambda: now("TAt") > -0.5)
wait(0.6)
talk()
assert now("Weight") == 1.0 and round(now("MorrowIs")) == quest.number_of("m_weight")
assert use("lever") == "Pull the lever"
carry_on(0.5)
assert now("Weight") == 1.0 and said("Was that bread?") and now("Bread") == 2.0
for stone, side in (("stone_a", "put_left"), ("stone_b", "put_right"), ("stone_c", "put_right")):
    use(stone, 60)
    wait(0.5)
    assert now("CarryStone") > 0.5
    use(side, 80)
    wait(0.5)
wait(2)
assert now("CarryStone") == 0.0 and now("Balance") == 4.0 and now("Tilt") > 0.9
assert use("clear_right", 80) == "Take a stone out"
wait(0.5)
assert now("CarryStone") == 2.0 and now("StoneB") == 3.0
use("put_left", 80)
wait(2)
assert now("Balance") == 0.0 and abs(now("Tilt")) < 0.05
use("lever")
carry_on(1.0)
assert now("Weight") == 2.0 and said("Now it's finished.") and now("WeightDown") == 1.0

# ---- the audience: running drives it away, patience brings it nearer
wait(16)
hill = quest.mark("m_hill")
one.at[:] = [*quest.mark("try_hill")[:2], one.at[2]]
two.at[:] = one.at
go(*hill[:2], near=200)
wait(0.6)
frame((), ("E",))
frame()
talk()
assert now("Guest") == 1.0 and said("I ran at them once.")
one.at[:] = [*quest.mark("try_bench")[:2], one.at[2]]
two.at[:] = one.at
wait(1)
far = quest.mark("f_far")
until("FriendUp", lambda v: v > 0.99, 6)
go(*far[:2], near=500, run=True)
assert now("FriendWant") == 0.0
wait(1.5)
listen()
assert now("FriendUp") == 0.0
wait(4)
assert use("friend_sit", 100) == "Sit down"
until("Sitting", lambda v: v == 1.0, 8)
until("FriendNear", lambda v: v == 1.0, 40)
seat = quest.mark("friend")
assert one.vectors["FriendAt"][:2] == (seat[0], seat[1]) and now("FriendSit") == 1.0
talk("He'd like you to see it")
assert now("Guest") == 3.0 and progress()["Quest"] == 4.0 and now("Mode") == 0.0, (now("Guest"), now("Quest"))
wait(3)
assert now("FriendUp") == 0.0

# ---- everything goes into the machine
one.at[:] = [*quest.mark("try_hill")[:2], one.at[2]]
two.at[:] = one.at
assert use("put_prism", 100) == "Put in the prism"
talk()
assert use("put_weight", 100) == "Hang up the counterweight"
talk()
assert now("Quest") == 5.0 and progress()["Weight"] == progress()["Prism"] == 3.0 and said("before we find out")

# ---- a question asked twice is gone, and one can come back later
jump()
wait(0.2)
while now("Quest") > 0.5:
    frame({"LeftControl"}, ("PageUp",))
    frame()
wait(0.3)
go(*rock[:2], near=230)
wait(0.6)
frame((), ("E",))
talk("Where am I", "look around")
wait(0.6)
assert now("AskWhere") == 1.0 and TEXTS[round(now("Hail"))][1] == "Talk"
frame((), ("E",))
until("TStop", lambda v: v == 1.0, 3)
wait(0.2)
frame((), ("E",))
frame((), ("E",))
until("TStop", lambda v: v == 2.0, 3)
until("OptUp", lambda v: v == 1.0, 3)
assert now("OptN") == 6.0
frame((), ("Six",))
talk()
# the next day he is where the story left him, and nothing bumps into her at home
frame((), ("R",))
for e in (one, two):
    e.reload()
graphs[:] = [Graph(g.nodes, one) for g in graphs]
wait(1)
assert now("Quest") == 1.0 and now("MetMorrow") == 1.0 and not one.things and one.vectors["MorrowB"][3] == 0.0
print("played %d seconds: %d lines were said, the nodes (%d) and the understudy agree in %d frames (largest gap %.3f in %s)" % (clock, len(set(heard)), count + more, checks, *worst))
