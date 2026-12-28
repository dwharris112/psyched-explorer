"""Starts the editor setup in projects that are not in order, and with an Unreal that hands out other nodes.

The cases come from a real first run in Unreal 5.9: the search for "Branch" gave "Break Branch", the complete
witch was thrown away, the game started with the default pawn, and the spores had no triangles left.
"""
import gc
import json
import tempfile

import fake_unreal

gc.disable()
SIMPLE, FULL = "BP_WitchExplorerSimple_C", "the witch with her nodes"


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
    pawn = rules.defaults.get_editor_property("default_pawn_class").__name__
    return rules.__name__, FULL if pawn == world.setup.WITCH + "_C" else pawn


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
assert player(w)[1] == FULL and problems(w) and all("without the sound" in p or "thing(s)" in p for p in problems(w)), problems(w)
w = fresh(saving=False)     # no way to a node of the saved game: the editor script keeps the progress then
start(w)
assert player(w)[1] == FULL and [p for p in problems(w) if "without saving by itself" in p] and len(problems(w)) == 2, problems(w)
assert any(a["label"] == "PartHome" and a["kind"].startswith("BP_Home_") for a in w.level.actors)

w = fresh(branch="", can_paste=False)       # no Branch at all: the witch without nodes plays
start(w)
assert not any(a["label"] == "PartHome" for a in w.level.actors), "without its nodes BP_Home has no place in the map"
assert player(w) == ("BP_ForestGameMode_C", SIMPLE) and w.setup.WITCH not in str(sorted(w.disk))
assert any("Unreal has no node that works as branch. Refused: Break Branch" in p for p in problems(w)), problems(w)
assert open(w.setup.STAMP).read() == w.setup.VERSION

# ---- a forest from version 4, before there was a home: without its assets and actors, with its own names for the rest
w = fresh()
start(w)
s = w.setup
finished = [dict(a) for a in w.level.saved[0]]
home = ("/SM_Home", "/SM_Trail", "/SM_FieldJournal", "/SM_Slips", "/SM_Menu", "/SM_CollisionHome", "/SM_CollisionDoor", "/SM_CollisionTrail", "/SM_CollisionGroundHome", "/MI_Home", "/MI_Trail", "MPC_Home", "/M_PsycheHome",
        "/M_PsycheJournal", "/M_PsycheSlips", "/M_PsycheMenu", "/T_Menu", "/M_PsycheExplorer", "/T_Home", "/T_Journal", "/T_Map_", "/T_PageMorrow", "/T_Words", "/T_InkWood", "/Blueprints/", "/Mushrooms/", "S_Step", "Indoors", "Hearth", "S_Fire", "S_Clock", "Creak", "Door", "Book", "Page", "Pencil")
again = {"SM_" + n + "b" for n in s.HOME["replaces"]}
for path in [p for p in w.store if any(h in p for h in home) or p.rsplit("/", 1)[1] in again]:
    del w.store[path]
    w.disk.discard(path)
models = {m.name: m for f in s.model_files() for m in s.psyche_files.read(f)}
for name in s.HOME["replaces"]:         # version 4 had these, and version 5 made them again
    path = s.MODELS + "/SM_" + name
    w.store[path] = fake_unreal.Obj("StaticMesh", "SM_" + name)
    w.store[path].__dict__["get_num_triangles"] = lambda lod, n=models[name].triangles: n
    w.disk.add(path)
for name in ("BP_Witch", "BP_WitchSimple", "BP_ForestHUD", s.RULES):
    w.unreal.BlueprintEditorLibrary.create_blueprint_asset_with_parent(s.BLUEPRINTS + "/" + name, None)
    w.disk.add(s.BLUEPRINTS + "/" + name)
rules = w.store[s.BLUEPRINTS + "/" + s.RULES].made_class
rules.defaults.set_editor_property("default_pawn_class", w.store[s.BLUEPRINTS + "/BP_Witch"].made_class)
rules.defaults.set_editor_property("hud_class", w.store[s.BLUEPRINTS + "/BP_ForestHUD"].made_class)
mine = lambda a: a["label"].startswith(("Home", "Part", "Trail", "Journal", "Slips", "Menu", "Use", "View", "MushroomFirst", "CollisionHome", "CollisionDoor", "CollisionTrail", "CollisionGroundHome")) or a["label"] in ("Fire", "Clock", "Indoors")     # noqa: E731
old = [dict(a, label=a["label"][:-1] if a["label"][:-1] in s.HOME["replaces"] else a["label"]) for a in finished if not mine(a)]
old += [{"kind": "TargetPoint", "label": "Mushroom%02d" % (k + 1), "where": fake_unreal.Vec(*p)} for k, p in enumerate(s.INFO["edible"])]
old += [{"kind": "StaticMeshActor", "label": n, "where": fake_unreal.Vec()} for n in s.HOME["replaces"] if n.startswith("Mushroom")]
old += [{"kind": "StaticMeshActor", "label": "Spore_03", "where": fake_unreal.Vec()}, {"kind": "PointLight", "label": "something of the player's own", "where": fake_unreal.Vec(1, 2, 3)}]
for a in old:
    if a["kind"] == "PlayerStart":
        a["where"] = fake_unreal.Vec(s.INFO["start"][0], s.INFO["start"][1], 80)
w.level.saved = (old, rules)
gc.collect()
import os  # noqa: E402
with open(s.STAMP, "w") as f:
    f.write("4")
with open(s.REPORT, "w") as f:
    f.write("what went wrong the first time")
w.crash_and_restart()
start(w)
assert not problems(w), problems(w)
assert player(w) == ("BP_ForestGameMode_C", FULL)
labels = sorted(a["label"] for a in w.level.actors)
assert labels == sorted([a["label"] for a in finished] + ["something of the player's own"]), set(labels) ^ {a["label"] for a in finished}
begin = next(a["where"] for a in w.level.actors if a["kind"] == "PlayerStart")
assert abs(begin.x - s.HOME["start"][0]) < 1 and abs(begin.y - s.HOME["start"][1]) < 1, "the game would start in the forest"
assert rules.defaults.get_editor_property("hud_class") is w.unreal.HUD
assert s.BLUEPRINTS + "/BP_Witch" in w.store, "nothing of the older version is deleted"
assert w.level.saved[1] is w.level.rules, "the mended map was not saved"
assert "what went wrong the first time" in open(s.REPORT).read()
assert not [p for p in w.disk if "Progress.json" in p]

# ---- the next start has nothing to do
w.crash_and_restart()
assert not [n for n in start(w) if "DIALOG" in n]

# ---- a game mode that forgot the witch is mended on the next start
w.store[s.BLUEPRINTS + "/" + s.RULES].made_class.defaults.props["default_pawn_class"] = None
assert not s.rules_are_right()
w.crash_and_restart()
start(w)
assert player(w)[1] == FULL and not problems(w)

# ---- a project from version 5: the witch holds cards, and there are more mushrooms than the one at the fallen tree
w = fresh()
start(w)
s, store = w.setup, w.store
finished = sorted(a["label"] for a in w.level.saved[0])
for path in [p for p in store if "M_PsycheWanderer" in p or "SM_WitchReader" in p]:
    del store[path]
    w.disk.discard(path)
for folder, kind, names in ((s.MODELS, "StaticMesh", ("SM_Witch", "SM_WitchInk")), (s.MATERIALS, "Material", tuple(s.OLD_LOOKS))):
    for name in names:
        store[folder + "/" + name] = fake_unreal.Obj(kind, name)
        w.disk.add(folder + "/" + name)
bodies = [store[s.BLUEPRINTS + "/" + n] for n in (s.WITCH, s.SIMPLE_WITCH)]
for bp in bodies:
    models = [p for p in bp.parts if isinstance(p, w.unreal.StaticMeshComponent)]
    for part, (material, name) in zip(models, s.OLD_LOOKS.items()):
        part.set_editor_property("static_mesh", store[s.MODELS + ("/SM_WitchInk" if name == "WitchInk" else "/SM_Witch")])
        part.set_editor_property("override_materials", [store[s.MATERIALS + "/" + material]])
more = [{"kind": "StaticMeshActor", "label": n, "where": fake_unreal.Vec()} for n in s.HOME["older"]]
more += [{"kind": "TargetPoint", "label": "Mushroom%02d" % k, "where": fake_unreal.Vec()} for k in (2, 9, 16)]
w.level.saved = (w.level.saved[0] + more, w.level.saved[1])
with open(s.STAMP, "w") as f:
    f.write("5")
saved = os.path.join(os.path.dirname(s.STAMP), "PsycheProgress.json")
with open(saved, "w") as f:
    f.write("what the player has done")
drawn = len(w.unreal.BlueprintEditorLibrary.nodes)
w.crash_and_restart()
start(w)
assert not problems(w), problems(w)
assert sorted(a["label"] for a in w.level.actors) == finished, set(a["label"] for a in w.level.actors) ^ set(finished)
assert sum(a["label"].startswith("Mushroom") for a in w.level.actors) == 1
for bp in bodies:
    looks = [(p.get_editor_property("static_mesh").get_name(), p.get_editor_property("override_materials")[0].get_name()) for p in bp.parts if isinstance(p, w.unreal.StaticMeshComponent)]
    assert looks == list(s.LOOKS.values()), looks
# The version after it had a model without the journal, with the same materials.
store[s.MODELS + "/SM_WitchBare"] = fake_unreal.Obj("StaticMesh", "SM_WitchBare")
w.disk.add(s.MODELS + "/SM_WitchBare")
for part in [p for p in bodies[1].parts if isinstance(p, w.unreal.StaticMeshComponent)]:
    part.set_editor_property("static_mesh", store[s.MODELS + "/SM_WitchBare"])
os.remove(s.STAMP)
w.crash_and_restart()
start(w)
looks = [(p.get_editor_property("static_mesh").get_name(), p.get_editor_property("override_materials")[0].get_name()) for p in bodies[1].parts if isinstance(p, w.unreal.StaticMeshComponent)]
assert looks == list(s.LOOKS.values()) and not problems(w), looks
assert len(w.unreal.BlueprintEditorLibrary.nodes) == drawn and open(saved).read() == "what the player has done"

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

# ---- a forest from version 5, which had one Blueprint for the home, fewer numbers, and kept no marks of its files
w = fresh()
start(w)
s, lib = w.setup, w.unreal.BlueprintEditorLibrary
parts = s.BLUEPRINTS + "/"
for path in [p for p in w.store if p.startswith((parts + "BP_Witch_", parts + "BP_Home_", parts + "BP_Journal_")) or p.endswith("/MPC_Journal")]:
    del w.store[path]
    w.disk.discard(path)
for name in ("BP_WitchExplorer", "BP_Home"):
    lib.create_blueprint_asset_with_parent(parts + name, None)
    w.disk.add(parts + name)
forest, saved = w.store[s.MATERIALS + "/MPC_Transformation"], w.store[parts + "SG_PlayerProgress"]
numbers = [p.props["parameter_name"] for p in forest.props["scalar_parameters"]]
new = set(s.psyche_moves.STATE)
forest.props["scalar_parameters"] = [p for p in forest.props["scalar_parameters"] if p.props["parameter_name"] not in new]
kept = forest.props["scalar_parameters"][3]
for name in [n for n in s.psyche_parts.progress() if n not in s.psyche_home.PROGRESS]:
    del saved.variables[name]
gone = {"PartHome", "PartJournal"}
w.level.saved = ([dict(a) for a in w.level.saved[0] if a["label"] not in gone] + [{"kind": "BP_Home_C", "label": "Home", "where": fake_unreal.Vec()}], w.level.saved[1])
w.store[parts + s.RULES].made_class.defaults.props["default_pawn_class"] = w.store[parts + "BP_WitchExplorer"].made_class
os.remove(s.MADE)
with open(s.STAMP, "w") as f:
    f.write("5")
w.crash_and_restart()
start(w)
assert not problems(w), problems(w)
assert player(w)[1] == FULL
assert [p.props["parameter_name"] for p in forest.props["scalar_parameters"]].count("Act") == 1 and forest.props["scalar_parameters"][3] is kept, "numbers are only added"
assert sorted(p.props["parameter_name"] for p in forest.props["scalar_parameters"]) == sorted(numbers)
assert set(saved.variables) == set(s.psyche_parts.progress()), "the saved game knows the new names, too"
kinds = [a["kind"] for a in w.level.actors]
assert "BP_Home_C" not in kinds and sum(k.startswith("BP_Home_") for k in kinds) == 1 and parts + "BP_Home" in w.store
assert os.path.isfile(s.MADE) and "T_InkBark" in open(s.MADE).read()

# ---- a changed file: only what was made from it is made again
imported = []
real_import = s.import_file
s.import_file = lambda path, folder, again=False: (imported.append(path) if again else None, real_import(path, folder, again))[1]
s.VERSION = "newer"
marks = json.load(open(s.MADE))
marks["T_InkRock"] = marks["M_PsycheWandererShadow"] = "older"
json.dump(marks, open(s.MADE, "w"))
w.crash_and_restart()
start(w)
assert [os.path.basename(p) for p in imported] == ["T_InkRock.png"] and not problems(w), imported
again = [n for n in w.setup.report if "is made again" in n]
assert len(again) == 1 and "M_PsycheWandererShadow" in again[0], again
print("the setup finds the right nodes, plays with the simple witch if it cannot, and mends an unfinished or older forest by itself")
