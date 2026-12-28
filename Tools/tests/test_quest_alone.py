"""The first quest, part three again: she never sits down. The evening goes on without her, and she can walk the whole time."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

begin(8)
use("machine_start")
while now("Quest") < 6.0:
    if now("TStop") == 1.0 and now("LineTime") > 0.2:
        frame((), ("E",))
    frame()
    assert clock < 60
x, y = one.at[:2]
go(x - 600, y - 300)
for _ in range(round(170 / one.dt)):
    frame()
    listen()
    if now("Quest") == 7.0:
        break
assert now("Quest") == 7.0 and now("Fallen") == 1.0 and said("If you like chairs.") and said("Well. That was nice.") and said("It did that too.")
wait(1)
assert now("Mode") == 0.0 and progress()["Quest"] == 7.0
report("the first sunset without her")
