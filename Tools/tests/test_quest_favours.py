"""The first quest, part two: the prism, the counterweight, the audience, and all of it into the machine."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

begin(4)
# ---- the prism: the ray has to go over all three mirrors
put("try_crystals")
go(*place("prism_find"), near=300, stop=lambda: now("TAt") > -0.5)
wait(0.6)
talk()
assert now("Prism") == 1.0 and said("I took the stairs.") and round(now("MorrowIs")) == quest.number_of("m_prism")
turns = quest.STORY["turns"]
assert step().startswith("Prism: turn")
for n, times in zip("ABC", turns):
    for k in range(times):
        assert use("turn_" + n.lower(), 90) == "Turn the mirror"
        wait(0.7 if (n, k) != ("C", times - 1) else 0.0)
assert now("BeamAt") == 4.0 and now("Lit") == 2.0
carry_on(1.0)
assert now("Prism") == 2.0 and now("CrystalOpen") == 1.0 and said("It's mostly yesterday.") and said("Million.") and step().startswith("Counterweight: walk") and progress()["Prism"] == 2.0

# ---- the counterweight: three stones that count for one, two and three
put("try_odd")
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
assert step().startswith("Counterweight: the pans are level") and now("Balance") == 0.0 and abs(now("Tilt")) < 0.05
use("lever")
carry_on(1.0)
assert now("Weight") == 2.0 and said("Now it's finished.") and now("WeightDown") == 1.0 and said("There was only the one.") and said("Come up the hill again.") and step().startswith("I have both")

# ---- the audience: running drives it away, patience brings it nearer
wait(16)
hill = quest.mark("m_hill")
put("try_hill")
go(*hill[:2], near=200)
wait(0.6)
frame((), ("E",))
frame()
talk()
assert now("Guest") == 1.0 and said("I ran at them once.") and step().startswith("Morrow's friend")
put("try_bench")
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
put("try_hill")
assert use("put_prism", 100) == "Put in the prism"
talk()
assert use("put_weight", 100) == "Hang up the counterweight"
talk()
assert now("Quest") == 5.0 and progress()["Weight"] == progress()["Prism"] == 3.0 and said("I've seen everything else.") and step().startswith("Pull the big lever")
report("three favours")
