"""The first quest, afterwards: she comes back, and he is waiting for the rock again. Not alone."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "quest_play.py"), encoding="utf-8") as f:
    exec(compile(f.read(), os.path.join(HERE, "quest_play.py"), "exec"))
# ruff: noqa: F821

begin(11)
assert now("Quest") == 9.0 and now("AtRock") == 1.0 and now("Fallen") == 1.0 and now("Evening") == 0.0
rock, beside = quest.mark("m_rock"), quest.mark("friend_rock")
assert one.vectors["MorrowAt"][:2] == tuple(rock[:2]) and one.vectors["FriendAt"][:2] == tuple(beside[:2]) and one.vectors["FriendB"][3] > 0.99
for words in ("Then it went.", "How was dinner?", "Can't find the wrench.", "did not tell them about the toast", "It just hums.", "I wouldn't build it, though.", "Sit down, if you like.", "Sit down, if you like."):
    heard.clear()
    assert use("rock_again", 160) == "Talk to Morrow"
    talk()
    assert said(words), (words, heard)
    if words == "Then it went.":
        assert said("You're not new.") and said("It did not move.")
use("friend_rock", 45)
talk()
assert said("I brought the chair.")
wait(0.5)
heard.clear()
use("back_sit", 45)
for _ in range(round(22 / one.dt)):
    frame()
    listen()
assert said("The rock does not move.") and said("We don't have wind.") and now("Mode") == 4.0
frame((), ("E",))
wait(2)
assert now("Mode") == 0.0
# the wreck stays on the hill
put("try_hill")
go(*place("wreck"), near=380)
for _ in range(30):
    frame()
    listen()
assert said("nobody has picked it up")
# and she can go home from here on an ordinary day
x, y = place("go_home")
for e in (one, two):
    e.at[:] = [x + 200, y, e.at[2]]
wait(0.5)
use("go_home", 120)
talk()
until("Homeward", lambda v: v < 0.5, 25)
wait(1)
assert now("World") == 0.0 and now("Evening") == 0.0 and now("Started") == 0.0
report("coming back")
