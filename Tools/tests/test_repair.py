"""Starts the editor setup in projects that are not in order, and with an Unreal that hands out other nodes.

The cases come from a real first run in Unreal 5.9: the search for "Branch" gave "Break Branch", the complete
witch was thrown away, the game started with the default pawn, and the spores had no triangles left.
"""
import gc
import tempfile

import fake_unreal

gc.disable()
SIMPLE, FULL = "BP_WitchSimple_C", "BP_Witch_C"


def start(world):
    before = len(world.notes)
    world.setup.ensure()
    world.tick(20)
    assert not world.level.held(), world.level.held()
    return world.notes[before:]


def problems(world):
    return [n for n in world.setup.report if n.startswith("PROBLEM")]


def player(world):
    """Who Play would start with: the map's game mode and its pawn."""
    rules = world.level.rules
    return rules.__name__, rules.defaults.get_editor_property("default_pawn_class").__name__


def fresh(**library):
    world = fake_unreal.install(tempfile.mkdtemp())
    for key, value in library.items():
        setattr(world.unreal.BlueprintEditorLibrary, key, value)
    return world


# ---- the ways to a Branch node
w = fresh()
said = start(w)
assert not problems(w), problems(w)
assert player(w) == ("BP_ForestGameMode_C", FULL) and said[-1] == "PLAY"
assert not any(n.ref == "Break Branch" for n in w.unreal.BlueprintEditorLibrary.nodes), "the wrong nodes stay in the graph"
nodes = len(w.unreal.BlueprintEditorLibrary.nodes)

w = fresh(branch="")        # no reference works, so its text is pasted
start(w)
assert not problems(w) and player(w)[1] == FULL and len(w.unreal.BlueprintEditorLibrary.nodes) == nodes

w = fresh(refuses=("GameplayStatics.PlaySoundAtLocation", "KismetMathLibrary.Lerp", "SpringArm", "self.Boom"))      # these too
start(w)
assert not problems(w) and player(w)[1] == FULL

w = fresh(refuses=("GameplayStatics.PlaySoundAtLocation",), can_paste=False)       # a game without steps is still a game
start(w)
assert player(w)[1] == FULL and problems(w) and all("without the sound" in p or "2 thing(s)" in p for p in problems(w)), problems(w)

w = fresh(branch="", can_paste=False)       # no Branch at all: the witch without nodes plays
start(w)
assert player(w) == ("BP_ForestGameMode_C", SIMPLE) and w.setup.WITCH not in str(sorted(w.disk)).replace(w.setup.SIMPLE_WITCH, "")
assert any("Unreal has no node that works as branch. Refused: Break Branch" in p for p in problems(w)), problems(w)
assert open(w.setup.STAMP).read() == w.setup.VERSION

# ---- a forest from the version before this one, as it was after the real run
w = fresh()
start(w)
s = w.setup
for path in [p for p in w.store if "/Blueprints/" in p or "Mote" in p]:
    del w.store[path]
    w.disk.discard(path)
for name in ("BP_PsycheExplorerPlain", "BP_PsycheGameMode", "BP_PsycheHUD"):
    old = w.unreal.BlueprintEditorLibrary.create_blueprint_asset_with_parent(s.BLUEPRINTS + "/" + name, None)
    w.disk.add(s.BLUEPRINTS + "/" + name)
actors = [dict(a, label=a["label"].replace("Mote_", "Spore_")) for a in w.level.saved[0]]
w.level.saved = (actors, w.store[s.BLUEPRINTS + "/BP_PsycheGameMode"].made_class)
gc.collect()
import os  # noqa: E402
os.remove(s.STAMP)
with open(s.REPORT, "w") as f:
    f.write("what went wrong the first time")
w.crash_and_restart()
number = len(actors)
start(w)
labels = [a["label"] for a in w.level.actors]
assert not problems(w), problems(w)
assert player(w) == ("BP_ForestGameMode_C", FULL)
assert len(labels) == number and sum(x.startswith("Mote_") for x in labels) == 12 and not any(x.startswith("Spore_") for x in labels)
assert w.level.saved[1] is w.level.rules, "the mended map was not saved"
assert "what went wrong the first time" in open(s.REPORT).read()
assert all(w.models["SM_" + x][1] > 0 for x in labels if x.startswith("Mote_"))

# ---- the next start has nothing to do
w.crash_and_restart()
assert not [n for n in start(w) if "DIALOG" in n]

# ---- a game mode that forgot the witch is mended on the next start
w.store[s.BLUEPRINTS + "/" + s.RULES].made_class.defaults.props["default_pawn_class"] = None
assert not s.rules_are_right()
w.crash_and_restart()
start(w)
assert player(w)[1] == FULL and not problems(w)

# ---- the editor opened another level: the map is opened first, and never again if that crashed
os.remove(s.STAMP)
w.crash_and_restart()
w.level.path = "/Game/Somewhere/Town.Town"
start(w)
assert w.level.path == s.MAP + ".Forest" and not problems(w), problems(w)
os.remove(s.STAMP)
open(s.STAMP + ".opening", "w").close()
w.crash_and_restart()
w.level.path = "/Game/Somewhere/Town.Town"
start(w)
assert w.level.path == "/Game/Somewhere/Town.Town" and any("was left out" in p for p in problems(w))
print("the setup finds the right nodes, plays with the simple witch if it cannot, and mends an unfinished forest by itself")
