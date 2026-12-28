"""The whole first quest in one go, from the arrival to the step in front of the house: nobody jumps ahead, every step follows
from the one before, and there are three questions in all of it, with two answers each."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

asked, steps, pressed = [], [], 0


def on(most=200, till=lambda: now("TAt") < -0.5 and now("Held") < 0.5):
    """Goes on until nobody talks any more. Takes the first answer to every question."""
    global pressed
    start = clock
    while not till():
        listen()
        if now("NextStep") and (not steps or steps[-1] != step()):
            steps.append(step())
        key = ()
        if now("TStop") == 1.0 and now("LineTime") > max(0.2, now("LineLong")):
            key = ("E",)
            pressed += 1
        elif now("TStop") == 2.0 and now("OptUp") > 0.9:
            asked.append([TEXTS[round(now("Opt%d" % (k + 1)))][1] for k in range(round(now("OptN")))])
            key = ("E",)
        frame((), key)
        assert clock - start < most, (heard[-3:], step())


def there(scene, aside=60.0):
    """Stands where the story lets her do something, as if she had walked."""
    x, y = place(scene)
    for e in (one, two):
        e.at[:] = [x + aside, y, e.at[2]]


def does(scene, near=80.0):
    there(scene, near)
    start = clock
    on(till=lambda: clock - start > 1.0)
    assert now("HailUp") > 0.5 or now("TAt") > -0.5, (scene, step(), now("HailUp"))
    if now("TAt") < -0.5:
        frame((), ("E",))
        frame()
    on()


begin(1)
does("meet", 150)
does("hill", 150)
there("prism_find", 300)
on(till=lambda: now("Prism") == 1.0 and now("TAt") < -0.5)
for n, times in zip("ABC", quest.STORY["turns"]):
    for _ in range(times):
        does("turn_" + n.lower())
there("weight_find", 300)
on(till=lambda: now("Weight") == 1.0 and now("TAt") < -0.5)
for stone, side in (("stone_a", "put_left"), ("stone_b", "put_left"), ("stone_c", "put_right")):
    does(stone, 50)
    does(side, 70)
does("lever")
wait(5)
does("guests_ask", 150)
there("friend_sit", 80)
does("friend_sit")
does("put_prism")
does("put_weight")
does("machine_start")
until("SeatFree", lambda v: v == 1.0, 20)
does("sit_with_him")
wait(3)
does("go_home", 100)
until("Homeward", lambda v: v < 0.5, 25)
wait(2)
use("home_seat", 100)
wait(3)
assert now("Mode") == 4.0 and progress()["Quest"] == 9.0 and progress()["PageMorrow"] == 1.0
assert len(asked) == 3 and all(len(a) == 2 for a in asked), asked
assert len(steps) == 12 == len(set(steps)), steps
print("\n".join(steps))
report("the whole story, %d questions, %d key presses to go on" % (len(asked), pressed))
