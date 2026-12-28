"""The first quest, part three: the machine runs, breaks and runs, and there is an evening. She sits down and says what she thinks."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

begin(8)
one.scalars["JournalOwned"] = two.scalars["JournalOwned"] = 0.0        # the book is still on her desk
noon = one.vectors["SunDir"][2]
assert now("Quest") == 5.0 and now("Evening") == 0.0
assert use("machine_start") == "Pull the big lever"
until("BeamUp", lambda v: v > 0.95, 14)
until("GearSpeed", lambda v: v == 0.0, 8)
seen = set()
while now("Quest") < 6.0:
    listen()
    if now("TStop") == 1.0 and now("LineTime") > 0.2:
        frame((), ("E",))
    frame()
    seen.add(now("MStrike") > 0.5)
    assert clock < 60
assert seen == {False, True} and said("Hm.") and said("There.")
start = clock
wait(1)
assert now("Held") == now("Hold") == 0.0 and one.view == "her", "she can walk and look while the sun goes down"
until("SeatFree", lambda v: v == 1.0, 20)
wait(1.5)
assert one.vectors["MorrowAt"][:2] == tuple(quest.mark("m_seat")[:2]) and now("MorrowUp") == 1.0 and now("MSit") == 1.0
assert use("sit_with_him", 90) == "Sit down"
until("SitDown", lambda v: v > 0.95, 6)
while now("Evening") < 1.0:
    frame()
    listen()
assert 45 <= clock - start <= 60, "the sunset takes 45 to 60 seconds"
assert one.vectors["SunDir"][2] < 0.06 < noon and now("Gather") == 1.0 and now("OldFriend") == 1.0
for _ in range(900):
    if now("TStop") == 1.0:
        break
    frame()
    listen()
talk("barely notice", most=200)
assert said("Sometimes is a lot.")
order = [w for _, w in heard]
for words in ("Been a while.", "Yeah.", "How've you been?", "Pretty much the same.", "So how often does this happen where you're from?", "Every day.", "Every day?", "You must spend a lot of time watching them.", "It's going behind the hill.",
              "Well. That was nice.", "Can you fix it?"):
    assert words in order, (words, order)
assert now("Fallen") == 1.0 and now("Evening") < 0.4
assert said("I'll use the back of the instructions, then."), "the journal is still on her desk in this test"
assert progress()["Quest"] == 8.0 and progress()["Said"] == 2.0 and now("Mode") == 0.0
wait(12)
assert now("Evening") == 0.0 and abs(one.vectors["SunDir"][2] - noon) < 1e-6 and now("SitDown") < 0.05
assert one.vectors["FriendB"][3] > 0.999
said_there = use("after_evening", 180)
assert said_there == "Talk to Morrow", said_there
talk()
assert said("Eat the other side this time.") and step().startswith("Home:")
# the next day the machine lies where it fell
for e in (one, two):
    e.reload()
graphs[:] = [Graph(g.nodes, one) for g in graphs]
wait(1)
assert now("Quest") == 8.0 and now("Fallen") == 1.0 and now("Gather") == 1.0
report("the first sunset")
