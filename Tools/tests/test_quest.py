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
wait(1.0)
assert now("HailUp") == 1.0 and TEXTS[round(now("Hail"))][1] == "Say hello"
frame((), ("E",))
frame()
frame()
assert now("Held") == 1.0 and now("Mode") == 6.0
at = list(one.at)
talk()
assert math.dist(at, one.at) < 1 and now("Mode") == now("Hold") == 0.0
order = [w for _, w in heard]
i = order.index("Oh. You're new.")
assert order[i:i + 6] == ["Oh. You're new.", "What are you doing?", "Waiting for that rock to move.", "How long have you been waiting?", "About forty thousand years.", "Starting to think it's dead."], order[i:i + 7]
assert said("We never needed a second.") and said("I've been building one of those.") and progress()["Quest"] == 3.0
assert any(n.startswith("S_Mumble") for n in one.sounds)
print("the first conversation: %d lines, no question" % (len(order) - i))
for _ in range(240):
    frame()
    listen()
hill = quest.mark("m_hill")
assert one.vectors["MorrowAt"][:2] == (hill[0], hill[1]) and now("MorrowUp") == 1.0 and now("MSit") == 0.0
assert said("He has gone up the hill") and step().startswith("Follow Morrow up")

# ---- the slip on the map says the same
frame((), ("M",))
until("BookOpen", lambda v: v > 0.95, 5)
slips = [s["text"].replace("\n", " ") for w in quest.journal.WORLDS for s in w["steps"]]
assert slips[round(now("Step"))] == step()
frame((), ("Q",))
until("Mode", lambda v: v == 0.0, 5)

# ---- the invention
go(*hill[:2], near=200)
wait(0.6)
assert TEXTS[round(now("Hail"))][1] == "Talk to Morrow"
frame((), ("E",))
frame()
until("LineWait", lambda v: v == 1.0, 5)
talk("What happens if it works")
assert said("The Tomorrow Machine.") and said("Prism first.") and progress()["HillTold"] == 1.0 and step().startswith("Prism: to the crystal")
wait(1.7)
assert 3 < now("Hint") < 5, "the key for the map is shown for a moment"
seen = next(w for w in quest.journal.WORLDS if w["number"] == 1)["landmarks"]
assert int(now("Seen1")) >> [p["id"] for p in seen].index("crystals") & 1, "and the place is on it"

# ---- somebody who is lost is reminded, but not at once and not all the time
heard.clear()
start = clock
while not said("The prism first."):
    frame()
    listen()
    assert clock - start < 60, now("StepTime")
assert clock - start > 40
wait(8)
heard.clear()
for _ in range(round(60 / one.dt)):
    frame()
    listen()
assert not said("The prism first.")

# ---- an old game that stopped in the middle of the first conversation
for e in (one, two):
    e.scalars["Quest"], e.scalars["HillTold"] = 1.0, 0.0
    e.at[:] = [rock[0] + 170, rock[1] + 40, e.at[2]]
wait(0.8)
assert now("HailUp") > 0.9 and TEXTS[round(now("Hail"))][1] == "Talk to Morrow"
frame((), ("E",))
frame()
talk()
assert said("It leaned a little.") and now("Quest") == 3.0
# the next day he is where the story left him, and nothing bumps into her at home
frame((), ("R",))
for e in (one, two):
    e.reload()
graphs[:] = [Graph(g.nodes, one) for g in graphs]
wait(1)
assert now("Quest") == 3.0 and now("MetMorrow") == 1.0 and not one.things and one.vectors["MorrowB"][3] == 0.0 and now("NextStep") == 0.0
report("the stranger and his machine")
