"""The first quest, part four: he draws his page, she eats the other side of the mushroom, and at home it is evening."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

begin(9)
one.scalars["JournalOwned"] = two.scalars["JournalOwned"] = 1.0
wait(0.5)
assert now("Quest") == 7.0 and now("PageMorrow") == 0.0
assert use("borrow_standing", 150) == "Talk to Morrow"
lent = 0.0
begin_ = clock
while now("TAt") > -0.5 or now("Held") > 0.5:
    listen()
    lent += one.dt * now("JournalLent")
    frame((), ("E",) if now("TStop") == 1.0 and now("LineTime") > 0.2 else ())
    assert clock - begin_ < 90
assert lent > 20, "he takes an unusually long time"
assert said("Can I borrow it?") and said("How do you spell \"every\"?") and now("JournalLent") == 0.0
wait(1)
assert progress()["PageMorrow"] == progress()["Dimension1"] == 1.0 and progress()["Quest"] == 8.0 and progress()["Keepsake"] == 1.0
for _ in range(240):
    frame()
    listen()
assert said("You just eat the other side.")

# ---- the way home: everything runs backwards
x, y = place("go_home")
for e in (one, two):
    e.at[:] = [x + 220, y, e.at[2]]
wait(0.5)
assert one.vectors["Eaten"][3] == 0.0 and now("MushroomBack") == 1.0, "it grows again where she came in"
assert use("go_home", 120) == "Eat the other side"
talk()
assert now("Homeward") == 1.0 and now("Quest") == 9.0
last = now("Seconds")
while now("Homeward") > 0.5:
    frame()
    assert now("Seconds") <= last and clock < 200
    last = now("Seconds")
wait(0.5)
assert now("Seconds") == now("Started") == now("World") == now("Here") == now("Morph") == 0.0 and not one.things
assert 0.4 < now("Evening") < 0.6 and one.vectors["SunDir"][2] < 0.4
assert one.vectors["MorrowB"][3] == 0.0 and progress()["Quest"] == 9.0
before = now("Evening")
for _ in range(round(8 / one.dt)):
    frame()
    listen()
assert said("It is getting dark.") and step().startswith("Sit on the step")
assert now("Evening") > before, "the shadows move"

# ---- the step in front of the cabin
use("home_seat", 100)
until("SitDown", lambda v: v > 0.95, 4)
assert step() == ""
wait(3)
assert now("Mode") == 4.0 and now("SitWant") == 1.0, "she stays until she wants to get up"
frame((), ("E",))
until("SitDown", lambda v: v < 0.05, 4)

# ---- the shelf
heard.clear()
shelf = next(at for at, name in THINGS.items() if name == "Shelf")
for e in (one, two):
    e.at[:] = [shelf[0], shelf[1], e.at[2]]
wait(0.6)
frame((), ("E",))
for _ in range(90):
    frame()
    listen()
assert said("Still works. Mostly.") and now("ThoughtUp") == 0.0 and now("LineFor") > 0.0
frame((), ("Q",))
wait(1.5)
assert now("Mode") == 0.0 and now("LineFor") == 0.0
report("the way home")
