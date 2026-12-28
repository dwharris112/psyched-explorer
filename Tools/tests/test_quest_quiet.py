"""The first quest, part three once more: he asks, and she says nothing. That is an answer, too, and nobody has to press a key for it."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

begin(8)
for e in (one, two):
    e.scalars.update(Quest=6.0, Greeted=1.0, SeatFree=1.0)
    e.at[:] = [*quest.mark("bench_hill")[:2], e.at[2]]
wait(0.8)
frame((), ("E",))
frame()
while now("TStop") != 2.0:
    listen()
    frame((), ("E",) if now("TStop") == 1.0 and now("LineTime") > 0.2 else ())
    assert clock < 60
until("OptUp", lambda v: v == 1.0, 2)
assert now("OptN") == 2.0
asked = clock
until("Said", lambda v: v == 4.0, 20)
assert 10 < clock - asked < 16 and now("OptUp") > 0.5
until("TStop", lambda v: v == 1.0, 6)
listen()
assert said("Yeah.") and now("OptUp") == 0.0
report("an answer without words")
