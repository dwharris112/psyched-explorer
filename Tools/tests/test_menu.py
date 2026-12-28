"""The start menu, played without Unreal by the nodes and by the understudy, like test_blueprint.py, whose stand-in for Unreal it
borrows: New game starts clean whatever was saved, Continue goes on, and the keys, the mouse and a gamepad work.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "test_blueprint.py"), encoding="utf-8") as f:
    exec(compile(f.read().split("# ---- the first morning")[0], os.path.join(HERE, "test_blueprint.py"), "exec"))
from psyche_home import SLIPS  # noqa: E402

NAMES = psyche_parts.progress()
# Halfway through the quest, at the end, and two older versions that knew fewer numbers.
MIDDLE = {**{n: 0.0 for n in NAMES}, "OpeningPlayed": 1.0, "JournalOwned": 1.0, "Entries": 2.0, "Stage1": 2.0, "Choice1": 2.0, "CabinStage": 1.0, "MapSeen": 527.0, "Been1": 1.0, "Quest": 3.0, "MetMorrow": 1.0}
END = {**{n: 1.0 for n in NAMES}, "Stage1": 3.0, "Choice1": 2.0, "MapSeen": 1023.0, "Straight": 0.0}
OLDER = {n: END[n] for n in psyche_home.PROGRESS if n != "Straight"}
OLDEST = {"OpeningPlayed": 1.0, "JournalOwned": 1.0, "Entries": 2.0, "Stage1": 2.0, "Choice1": 2.0, "Dimension1": 1.0, "Shelf1": 1.0, "CabinStage": 1.0}
assert all(n in NAMES for n in MIDDLE)


def play(saved):
    """Presses Play with something on the disk."""
    global graphs
    for e in (one, two):
        e.disk = {} if saved is None else {"PsychedExplorer": dict(saved)}
        e.reload()
    if saved is not None:       # Unreal opens an older saved game with 0 for the numbers it does not know, the file of the editor script lacks them
        one.disk["PsychedExplorer"] = {n: saved.get(n, 0.0) for n in NAMES}
    graphs = [Graph(g.nodes, one) for g in graphs]
    frame()


def in_menu(): return now("Mode") == psyche_moves.MENU


def begins(most=1.0):
    """The first morning, with nothing left of any other game."""
    until("Mode", lambda v: v == psyche_moves.WAKING, most)
    assert one.dark == 1.0 and one.view == "WakeA" and now("LieDown") == 1.0 and now("Taken") == 0.0
    assert set(progress()) == set(NAMES) and set(progress().values()) == {0.0} and one.disk == two.disk
    wait(0.5)
    for e in (one, two):
        left = {n: (e.scalars[n], v) for n, v in FIRST.items() if abs(e.scalars[n] - v) > 0.2 and n not in CLOCKS}
        assert not left, left


# ---- nothing has been saved: only New game
CLOCKS = ("Clock", "HomeTime", "HomeBeat", "JournalBeat", "QuestBeat", "Heartbeat", "Idle", "MenuWant", "MenuPick", "MenuX", "MenuY", "MenuHand", "MenuSaved", "FlowPhase", "AnimTime", "PoseFrame", "SmallStep", "ActTime", "Pad")
play(None)
assert in_menu() and one.view == "Menu" and one.dark > 0.9 and now("MenuSaved") == 0.0
wait(1.5)
assert one.dark == 0.0 and now("MenuUp") == 1.0 and in_menu()
frame((), ("Down",))
wait(0.2, mouse=(-1.0, 0.0))
assert now("MenuHand") == 1.0
assert now("MenuWant") == 0.0, "there is nothing to continue"
at = list(one.at)
assert math.dist(at, HOME["waits"][:3]) < 2, "she stands in front of the house, on the ground"
wait(1.0, held={"W", "D"})
frame((), ("J",))
frame((), ("R",))
frame()
assert math.dist(at, one.at) < 1 and in_menu() and one.level is None and now("HomeBeat") == 1.0 and now("JournalBeat") > 0, "nobody walks about behind the menu"
frame((), ("LeftMouseButton",))
assert now("MenuGo") == 0.0, "a click beside the slips does nothing"
frame((), ("Enter",))
until("Mode", lambda v: v == psyche_moves.WAKING, 1.0)
wait(0.5)
# What a first morning looks like is what every New game has to look like.
FIRST = dict(one.scalars)
assert {n for n in NAMES if FIRST[n]} == {"MapSeen", "Walk0_07"}, "she is at home, and that is all"

# ---- New game, whatever was saved, and at once with any of the keys
for saved, key in ((MIDDLE, "Enter"), (END, "E"), (OLDER, "Gamepad_FaceButton_Bottom"), (OLDEST, "SpaceBar"), ({**END, "FromLater": 5.0}, "Gamepad_FaceButton_Left")):
    play(saved)
    frame((), (key,))
    assert now("MenuSaved") == 1.0 and now("MenuGo") == 1.0, "New game is chosen from the start"
    begins()
until("Mode", lambda v: v == psyche_home.PLAY, 20)
frame()
assert progress()["OpeningPlayed"] == 1.0 and now("JournalOwned") == 0.0

# ---- Continue, with the keys, a gamepad, the wheel and the mouse
for saved, way in ((MIDDLE, "Down"), (END, "S"), (OLDER, "Gamepad_DPad_Down"), (OLDEST, "MouseScrollDown")):
    play(saved)
    wait(0.4)
    frame((), (way,))
    assert now("MenuWant") == 1.0
    frame((), ("Up",))
    assert now("MenuWant") == 0.0
    frame((), (way,))
    frame((), ("Enter",))
    until("Mode", lambda v: v == psyche_home.PLAY, 1.0)
    assert one.view == "her" and one.dark > 0.9 and now("Taken") == 1.0 and now("Hold") == 0.0
    wait(1.5)
    assert one.dark == 0.0
    assert all(one.scalars[n] == two.scalars[n] >= v for n, v in saved.items()), [n for n, v in saved.items() if one.scalars[n] != v]
for k, mode in ((0, psyche_moves.WAKING), (1, psyche_moves.PLAY)):
    play(MIDDLE)
    wait(0.6)
    until("MenuX", lambda v: v < SLIPS["x"], 2, mouse=(-1.0, 0.0))
    until("MenuY", lambda v: abs(v - SLIPS["y"][1 - k]) < 0.03, 2, mouse=(0.0, 1.0 if now("MenuY") < SLIPS["y"][1 - k] else -1.0))
    assert now("MenuWant") == 1 - k
    until("MenuY", lambda v: abs(v - SLIPS["y"][k]) < 0.03, 2, mouse=(0.0, 1.0 if now("MenuY") < SLIPS["y"][k] else -1.0))
    assert now("MenuWant") == k and now("MenuHand") == 1.0
    frame((), ("LeftMouseButton",))
    until("Mode", lambda v: v == mode, 1.0)

# ---- R wakes her up at home and asks nothing. Control and Delete forget everything, and the menu has only New game then
play(MIDDLE)
frame((), ("Down",))
frame((), ("Enter",))
until("Mode", lambda v: v == psyche_home.PLAY, 1.0)
wait(0.5)
frame((), ("R",))
assert one.level == two.level == setup.MAP and progress()["Straight"] == 1.0
play(progress())
assert now("Mode") == psyche_home.PLAY and one.view == "her" and one.dark > 0.9 and progress()["Straight"] == 0.0 and now("Stage1") == 2.0
play(progress())
assert in_menu(), "the next Play has the menu again"
frame({"LeftControl"}, ("Delete",))
assert one.level == setup.MAP and set(progress().values()) == {0.0} and one.disk == two.disk
play(progress())
assert in_menu() and now("MenuSaved") == 0.0


# ---- a Blueprint without the nodes for saving: the editor script keeps the progress
class Stage(types.SimpleNamespace):
    def get(self, n): return self.numbers[n]
    def set(self, n, v): self.numbers[n] = float(v)


watch = psyche_play.Watch(setup.asset_paths(), INFO, lambda ok, text: None, lambda: "BP_WitchSimple_C")
psyche_play.write_progress(watch.assets["progress_file"], END)
for go in (0.0, 1.0):
    stage = Stage(numbers={**{n: 0.0 for n in NAMES}, "Mode": psyche_moves.MENU, "MenuGo": go})
    watch.keep_for_it(stage)
    assert stage.numbers["Stage1"] == (0.0 if go else 3.0) and watch.kept["Stage1"] == stage.numbers["Stage1"]
print("New game starts clean from %d kinds of saved games, Continue goes on, and the nodes and the understudy agree in %d frames (largest gap %.3f in %s)" % (6, checks, *worst))
