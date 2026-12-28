"""The first quest, part one: she arrives, meets Morrow and hears what he is building."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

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
report("the stranger and his machine")
