"""Makes every Unreal asset of the project from the files in SourceArt/.

It runs by itself when the editor opens and the forest is not there yet, when anything in Content/Python or
SourceArt has changed since it last ran, or when the game would start without the witch. Assets that exist are
left alone, apart from those whose own files have changed. To start again from the files, close Unreal, delete
the folder Content/MushroomForest and open the project.

Two rules keep Unreal from crashing or keeping half a forest:
- The setup never closes or reopens a level after it has touched it. Unreal stops the whole editor when
  Python, or anything Python made, still holds on to a level that is being closed.
- Every asset is saved when it is finished, and the map last of all. After a crash the next start finds
  the finished ones and goes on from there.

A plain-text report goes to Saved/PsycheSetup.txt.
"""
import gc
import importlib
import inspect
import json
import os
import re
import traceback

import unreal

import psyche_body
import psyche_files
import psyche_home
import psyche_logic
import psyche_moves
import psyche_parts

ROOT = "/Game/MushroomForest"
MATERIALS, TEXTURES, AUDIO, MODELS, BLUEPRINTS, MAPS = (ROOT + "/" + n for n in ("Materials", "Textures", "Audio", "Models", "Blueprints", "Maps"))
MAP = MAPS + "/Forest"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SOURCE = os.path.join(PROJECT, "SourceArt")
REPORT = os.path.join(PROJECT, "Saved", "PsycheSetup.txt")
STAMP = os.path.join(PROJECT, "Saved", "PsycheForest.txt")
MAP_FILE = os.path.join(PROJECT, "Content", *MAP.split("/")[2:]) + ".umap"

MADE = os.path.join(PROJECT, "Saved", "PsycheMade.json")    # what each textured, painted or drawn thing was made from
VERSION = psyche_parts.everything()     # changes with every file, and then everything is looked over once more on the next start
# A Blueprint's nodes cannot be drawn again in place. So its name ends in a mark of what it was drawn from, and a new version
# is a new Blueprint. What an earlier version made under another name stays where it is, and nothing uses it any more.
WITCH = "BP_Witch_" + psyche_parts.mark(psyche_logic, inspect.getsourcefile(psyche_parts).replace("psyche_parts", "psyche_blueprint"), os.path.join(SOURCE, "forest.json"))
SIMPLE_WITCH, RULES = "BP_WitchExplorerSimple", "BP_ForestGameMode"
OLD_MODELS = ("Spore_",)    # models of earlier versions that may still stand in the map

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary

# Defaults are the ordinary forest, so the editor view looks right before Play is pressed.
SHADE = psyche_parts.read("Quest/places.json")["shade"]      # where the map of the shadows of the dimension's own things lies: its middle, and half its width
SCALARS = {
    "Morph": 0.0, "Undulate": 0.0, "ShadowDrift": 0.0, "Breath": 0.0, "GrassWave": 0.0, "LeafLift": 0.0, "Stretch": 0.0, "Faces": 0.0, "Spores": 0.0, "Warm": 0.0,
    "Palette": 0.0, "Fog": 0.0, "SkyPink": 0.0, "SkyOrange": 0.0, "SunSize": 0.0, "Watchers": 0.0, "FogDist": 13000.0, **psyche_logic.STATE, **psyche_moves.STATE,
}
VECTORS = {
    "SunTint": (1.10, 1.02, 0.84, 0), "ShadeTint": (0.72, 0.84, 0.92, 0), "FogColor": (0.60, 0.68, 0.60, 0), "SunDir": (0.612, 0.537, 0.581, 0),
    "ShadowDir": (0.612, 0.537, 0.581, 0), "Origin": (0, 0, 0, 0), "CameraPos": (0, 0, 200, 0), **psyche_logic.STATE4, **psyche_moves.STATE4,
}
PARTS = psyche_parts.modules()
# Sound -> (sound class, loops, volume, how near it is at full loudness, how far it carries). No distance: heard everywhere.
SOUNDS = {
    "S_Wind": ("Air", True, 0.45, 0, 0), "S_Leaves": ("Air", True, 0.4, 540, 3600), "S_Creek": ("Air", True, 0.7, 390, 2600),
    "S_BirdsA": ("Birds", True, 0.6, 700, 6500), "S_BirdsB": ("Birds", True, 0.6, 700, 6500), "S_BirdsC": ("Birds", True, 0.6, 700, 6500),
    "S_TreeBreath": ("TreeBreath", True, 0.55, 285, 1900), "S_OtherAir": ("OtherAir", True, 0.6, 0, 0), "S_Rumble": ("Rumble", True, 0.8, 0, 0),
    "S_Fire": ("Hearth", True, 0.7, 120, 620), "S_Clock": (None, True, 0.32, 60, 420), "S_Indoors": ("Indoors", True, 0.6, 0, 0),
    **{n: (None, False, 1.0, 0, 0) for n in ("S_Bite", "S_StepWood", "S_StepGrass", "S_StepDirt", "S_DoorOpen", "S_DoorClose", "S_Creak", "S_PageTurn", "S_BookOpen", "S_BookClose", "S_Pencil")},
}
for _part in PARTS:
    SOUNDS.update(psyche_parts.of(_part, "SOUNDS", {}))
PICTURES = ("T_HomeArt", "T_HomeLight", "T_JournalA", "T_JournalB")      # kept in full colour depth

report, earlier, thrown_away = [], [], set()
made_from = {}          # name of an asset -> mark of the files it was made from


def note(ok, text):
    report.append(("ok      " if ok else "PROBLEM ") + text)
    (unreal.log if ok else unreal.log_warning)("Psyche setup: " + text)


def attempt(title, job, *values):
    """One failure is written down and the rest goes on, so that a single start shows everything that is wrong."""
    try:
        return job(*values)
    except Exception:
        note(False, title + " stopped:\n" + traceback.format_exc())


def remember_report():
    """Keeps what the report said before, so that nothing gets lost when the setup runs again."""
    if os.path.isfile(REPORT):
        with open(REPORT, encoding="utf-8", errors="replace") as f:
            earlier[:] = ["\n\n======== before that ========\n" + f.read()[:60000]]


def write_report():
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("Unreal %s, setup %s\n%s\n%s" % (unreal.SystemLibrary.get_engine_version(), VERSION, "\n".join(report), "".join(earlier)))


def note_later(ok, text):
    """For lines that come after the setup, while playing."""
    note(ok, text)
    write_report()


def load_marks():
    try:
        with open(MADE, encoding="utf-8") as f:
            made_from.update(json.load(f))
    except (OSError, ValueError):
        pass


def remember(name, mark):
    made_from[name] = mark
    os.makedirs(os.path.dirname(MADE), exist_ok=True)
    with open(MADE, "w", encoding="utf-8") as f:
        json.dump(made_from, f, indent=1, sort_keys=True)


def read(*parts):
    with open(os.path.join(SOURCE, *parts), encoding="utf-8") as f:
        return f.read()


INFO = json.loads(read("forest.json"))
HOME = json.loads(read("home.json"))
WORDS = json.loads(read("Journal", "words.json"))


def linear(hex_color):
    def one(i):
        c = int(hex_color[i:i + 2], 16) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(one(1), one(3), one(5), 1.0)


def keep(asset):
    """Saves a finished asset, whether or not Unreal thinks it has changed."""
    if not asset or not EAL.save_loaded_asset(asset, False):
        note(False, "could not save " + (asset.get_name() if asset else "an asset that was not made"))


def create(name, folder, cls, factory):
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), False
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory), True


# ---------------------------------------------------------------- textures and sounds


def import_file(path, folder, again=False):
    """again: brings a changed file into the asset that is already there."""
    name = os.path.splitext(os.path.basename(path))[0]
    asset = folder + "/" + name
    if EAL.does_asset_exist(asset) and not again:
        return unreal.load_asset(asset), False
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", folder)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    made = unreal.load_asset(asset)
    note(made is not None, "imported " + name)
    return made, made is not None


def texture_files():
    """Name -> file. The map of shadows and trails has the home on it since version 5, so the one in Home counts."""
    files = {}
    for folder in filter(os.path.isdir, (os.path.join(SOURCE, "Textures"), os.path.join(SOURCE, "Journal", "contributions"), os.path.join(SOURCE, "Home"))):
        for f in sorted(os.listdir(folder)):
            name, kind = os.path.splitext(f)
            if kind.lower() in (".png", ".jpg") and (name in files or not folder.endswith("Home")):
                files[name] = os.path.join(folder, f)
    return files


def make_textures():
    for name, path in texture_files().items():
        attempt(name, make_texture, name, path)


def make_texture(name, path):
    """Brings a picture in, and brings it in again when its file has changed."""
    mark = psyche_parts.digest(path)
    tex, new = import_file(path, TEXTURES, made_from.get(name) != mark)
    if not tex or not new:
        return
    # Layers packed as plain numbers, not as a colour picture.
    tex.set_editor_property("srgb", False)
    if name in PICTURES:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_BC7)
        tex.set_editor_property("never_stream", True)
    else:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    if name in ("T_ForestMap", "T_HomeLight", "T_JournalA", "T_JournalB", "T_JournalMap", "T_Words", "T_QuestWords", "T_QuestShade"):
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    if name in ("T_JournalMap", "T_Words", "T_QuestWords", "T_HomeLight"):
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    if name == "T_JournalMap":
        tex.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)       # its red layer holds numbers
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
    keep(tex)
    remember(name, mark)


def factory(*names):
    for n in names:
        if hasattr(unreal, n):
            return getattr(unreal, n)()
    return None


def make_sounds():
    for name in psyche_logic.SOUND_CLASSES:
        sound_class, new = create("SC_" + name, AUDIO, unreal.SoundClass, factory("SoundClassFactory", "SoundClassFactoryNew"))
        if new:
            note(sound_class is not None, "made sound class SC_" + name)
            keep(sound_class)
    mix, new = create("Mix_Psyche", AUDIO, unreal.SoundMix, factory("SoundMixFactory", "SoundMixFactoryNew"))
    if new:
        note(mix is not None, "made the sound mix")
        keep(mix)
    for name in SOUNDS:
        attempt(name, make_sound, name)


def make_sound(name):
    group, loops, _, near, far = SOUNDS[name]
    wave, new = import_file(os.path.join(SOURCE, "Audio", name + ".wav"), AUDIO)
    if wave and new:
        wave.set_editor_property("looping", loops)
        if group:
            wave.set_editor_property("sound_class_object", unreal.load_asset(AUDIO + "/SC_" + group))
        if loops:
            # A silent loop keeps running, so it is in step when it comes back.
            wave.set_editor_property("virtualization_mode", unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        keep(wave)
    if far:
        reach, new = create("SA_" + name[2:], AUDIO, unreal.SoundAttenuation, factory("SoundAttenuationFactory", "SoundAttenuationFactoryNew"))
        if new:
            settings = reach.get_editor_property("attenuation")
            settings.set_editor_property("attenuation_shape_extents", unreal.Vector(near, 0, 0))
            settings.set_editor_property("falloff_distance", float(far))
            reach.set_editor_property("attenuation", settings)
            keep(reach)


# ---------------------------------------------------------------- materials


def make_collection(title, scalar_values, vector_values):
    """Makes a collection of numbers, or adds the ones that an older one does not have yet."""
    mpc, new = create(title, MATERIALS, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    added = 0
    for kind, make, values in (("scalar_parameters", unreal.CollectionScalarParameter, scalar_values), ("vector_parameters", unreal.CollectionVectorParameter, vector_values)):
        there = [] if new else list(mpc.get_editor_property(kind))
        known = {str(p.get_editor_property("parameter_name")).lower() for p in there}
        missing = [n for n in values if n.lower() not in known]
        for name in missing:
            p = make()
            p.set_editor_property("parameter_name", name)
            p.set_editor_property("default_value", unreal.LinearColor(*values[name]) if kind.startswith("vector") else values[name])
            there.append(p)
        if missing:
            mpc.set_editor_property(kind, there)
            added += len(missing)
    if added:
        keep(mpc)
        note(True, "made %s" % title if new else "added %d numbers to %s" % (added, title))
    return mpc


class Books:
    """The collections: what the forest and the witch need, and one for each part of the game. A material can read two of them."""

    def __init__(self):
        self.where = {}
        for title, scalars, vectors in collections():
            mpc = make_collection(title, scalars, vectors)
            self.where.update({n: mpc for n in (*scalars, *vectors)})

    def of(self, name):
        return self.where[name]


def collections():
    """Name of the asset, numbers, vectors."""
    found = [("MPC_Transformation", SCALARS, VECTORS)] + [("MPC_" + p.NAME, p.STATE, psyche_parts.of(p, "STATE4", {})) for p in PARTS]
    names = [n.lower() for _, a, b in found for n in (*a, *b)]
    twice = {n for n in names if names.count(n) > 1}
    if twice:
        raise RuntimeError("two parts use the same name: " + ", ".join(sorted(twice)))
    return found


class Graph:
    """A small helper for building one material graph."""

    def __init__(self, material, mpc):
        self.m, self.mpc, self.cache, self.row = material, mpc, {}, 0

    def node(self, cls, column, **props):
        self.row += 1
        n = MEL.create_material_expression(self.m, cls, -1500 + column * 480, -900 + (self.row % 26) * 90)
        for key, value in props.items():
            n.set_editor_property(key, value)
        return n

    def once(self, key, make):
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]

    def mpc_value(self, name):
        return self.once("mpc" + name, lambda: self.node(unreal.MaterialExpressionCollectionParameter, 0, collection=self.mpc.of(name), parameter_name=name))

    def scalar(self, name, default):
        return self.once("s" + name, lambda: self.node(unreal.MaterialExpressionScalarParameter, 0, parameter_name=name, default_value=float(default), group="Look"))

    def vector(self, name, color):
        return self.once("v" + name, lambda: self.node(unreal.MaterialExpressionVectorParameter, 0, parameter_name=name, default_value=color, group="Look"))

    def texture(self, name, asset):
        return self.once("t" + name, lambda: self.node(
            unreal.MaterialExpressionTextureObjectParameter, 0, parameter_name=name, texture=unreal.load_asset(TEXTURES + "/" + asset),
            sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_LINEAR_COLOR" if asset in (*PICTURES, "T_JournalMap") else "SAMPLERTYPE_MASKS"), group="Look"))

    def uv(self, index):
        return self.once("uv%d" % index, lambda: self.node(unreal.MaterialExpressionTextureCoordinate, 0, coordinate_index=index))

    def simple(self, cls):
        return self.once(cls.__name__, lambda: self.node(cls, 0))

    def camera_relative(self, with_offsets):
        which = unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE if with_offsets else unreal.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS
        return self.once("rel%s" % with_offsets, lambda: self.node(unreal.MaterialExpressionWorldPosition, 0, world_position_shader_offset=which))

    def link(self, source, output, target, pin):
        if not MEL.connect_material_expressions(source, output, target, pin):
            note(False, "%s: could not connect input '%s'" % (self.m.get_name(), pin))

    def custom(self, title, code, inputs, column=2, size=3):
        """Custom HLSL node. inputs: name -> node, or name -> (node, output name)."""
        pins = []
        for name in inputs:
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", name)
            pins.append(pin)
        kind = {1: unreal.CustomMaterialOutputType.CMOT_FLOAT1, 3: unreal.CustomMaterialOutputType.CMOT_FLOAT3}[size]
        n = self.node(unreal.MaterialExpressionCustom, column, code=code, output_type=kind, description=title, inputs=pins)
        for name, source in inputs.items():
            node, output = source if isinstance(source, tuple) else (source, "")
            self.link(node, output, n, name)
        return n

    def pair(self, title, code):
        """Colour and painted light of a vertex travel in UV sets 4 and 5, where nothing converts them."""
        return self.once(title, lambda: self.custom(title, code, {"A": self.uv(4), "B": self.uv(5)}, 1, 3 if "float3" in code else 1))

    def tint(self):
        return self.pair("Vertex colour", "return float3(A.x, A.y, B.x);")

    def aux(self):
        return self.pair("Vertex aux", "return B.y + A.x * 0.0;")

    def to_world(self, source):
        """Turns a direction from the model's own space into the world."""
        n = self.node(unreal.MaterialExpressionTransform, 3, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                      transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        self.link(source, "", n, "")
        return n

    def values(self, *names):
        return {n: self.mpc_value(n) for n in names}

    def interpolate(self, source):
        n = self.node(unreal.MaterialExpressionVertexInterpolator, 3)
        self.link(source, "", n, "")
        return n


def shader(name, rig=False):
    """Shared functions become methods of a struct, because a Custom node is the inside of a function."""
    body = read("Shaders", name)
    shared = "\n".join(read("Shaders", f) for f in ["PsycheCommon.hlsl"] + (["PsycheRigTable.hlsl", "PsycheRig.hlsl"] if rig else []))
    return "struct PsycheLib\n{\n%s\n};\nPsycheLib Lib;\n%s" % (shared, re.sub(r"\bpsy_", "Lib.psy_", body))


def recipe(wiring, *files):
    """A mark of what a material is made from: the function that wires it and its shader texts."""
    return psyche_parts.digest(inspect.getsource(wiring), *(os.path.join(SOURCE, "Shaders", f) for f in files))


def new_material(name, mpc, two_sided, recipe=None):
    """A material to be wired. One that exists is only emptied and wired again if a recipe is given and has changed."""
    material, new = create(name, MATERIALS, unreal.Material, unreal.MaterialFactoryNew())
    if not new:
        if recipe is None or made_from.get(name) == recipe:
            return material, None
        MEL.delete_all_material_expressions(material)
        note(True, name + " is made again from its new files")
    recipes[name] = recipe
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", two_sided)
    return material, Graph(material, mpc)


recipes = {}


def finish(material, color, offset=None, mask=None):
    name = material.get_name()
    if mask and not MEL.connect_material_property(mask, "", unreal.MaterialProperty.MP_OPACITY_MASK):
        note(False, name + ": could not connect the mask")
    if not MEL.connect_material_property(color, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        note(False, name + ": could not connect the colour")
    if offset and not MEL.connect_material_property(offset, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        note(False, name + ": could not connect the movement")
    errors = MEL.recompile_material(material) or []
    note(not errors, "made " + name + ("" if not errors else ", with errors: " + " | ".join(str(e) for e in errors)))
    keep(material)
    if recipes.get(name):
        remember(name, recipes[name])


def world_offset(g, hull):
    spores = g.node(unreal.MaterialExpressionMultiply, 1)
    g.link(g.scalar("SporeAmount", 0), "", spores, "A")
    g.link(g.mpc_value("Spores"), "", spores, "B")
    inputs = {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal),
        "UV0": g.uv(0), "D1xy": g.uv(1), "D1zD2x": g.uv(2), "D2yz": g.uv(3), "VColor": g.tint(), "VAlpha": g.aux(),
        "BreathAmount": g.scalar("BreathAmount", 1 if hull else 0), "GrassAmount": g.scalar("GrassAmount", 0), "LooseAmount": g.scalar("LooseAmount", 0),
        "SporeAmount": spores, "EatAmount": g.scalar("EatAmount", 0), "HullWidth": g.scalar("HullWidth", 1 if hull else 0),
        **g.values("Morph", "Breath", "Clock", "GrassWave", "Undulate", "LeafLift", "Stretch", "Origin", "CameraPos", "Eaten"),
    }
    return g.custom("Forest movement", shader("WorldOffset.hlsl"), inputs)


def fog_depth(g, rest):
    return g.custom("Distance at rest", "return length(RestPos - CameraPos.xyz);", {"RestPos": rest, "CameraPos": g.mpc_value("CameraPos")}, 4, 1)


def forest_inputs(g, offset):
    """Inputs shared by the forest and the creek."""
    rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
    grey = linear("#808080")
    return {
        "RestPos": rest, "Offset": g.interpolate(offset), "UV0": g.uv(0), "FogDepth": fog_depth(g, rest),
        "ColorA": g.vector("ColorA", grey), "ColorB": g.vector("ColorB", grey), "PathColorA": g.vector("PathColorA", grey), "PathColorB": g.vector("PathColorB", grey),
        "ShadowTex": g.texture("ShadowTex", "T_ForestMap"), "ShadowHalf": g.scalar("ShadowHalf", INFO["map_half"]),
        **g.values("Palette", "Warm", "Clock", "ShadowDrift", "ShadowDir", "SunTint", "ShadeTint", "FogColor", "FogDist"),
    }


WORLD = ("PsycheCommon.hlsl", "WorldOffset.hlsl")       # what the ground, the trees and the creek move with


def make_world_materials(mpc, look):
    world, g = new_material("M_PsycheWorld", mpc, True, recipe(make_world_materials, *WORLD, "WorldColor.hlsl") + recipe(world_offset))
    if g:
        offset = world_offset(g, False)
        inputs = forest_inputs(g, offset)
        inputs.update({
            "VColor": g.tint(), "VAlpha": g.aux(),
            "CamRel": g.camera_relative(True), "HatchTex": g.texture("HatchTex", "T_InkBark"), "FaceTex": g.texture("FaceTex", "T_BarkFaces"),
            "HatchTile": g.scalar("HatchTile", 1), "InkAmount": g.scalar("InkAmount", 0.8), "ShadowAmount": g.scalar("ShadowAmount", 0),
            "FaceAmount": g.scalar("FaceAmount", 0), "PathAmount": g.scalar("PathAmount", 0), "FogScale": g.scalar("FogScale", 1),
            "ShadeTex": g.texture("ShadeTex", "T_QuestShade"), "ShadeAt": g.vector("ShadeAt", unreal.LinearColor(*SHADE, 0.0)), **g.values("Origin", "Faces", "SunDir", "Evening"),
        })
        finish(world, g.custom("Forest colour", shader("WorldColor.hlsl"), inputs, 5), offset)

    outline, g = new_material("M_PsycheOutline", mpc, False, recipe(make_world_materials, *WORLD, "WorldOutline.hlsl") + recipe(world_offset))
    if g:
        offset = world_offset(g, True)
        rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
        inputs = {"InkColor": g.vector("InkColor", linear(look["ink"]["a"])), "InkColorOther": g.vector("InkColorOther", linear(look["ink"]["b"])),
                  "FogDepth": fog_depth(g, rest), **g.values("Palette", "FogColor", "FogDist")}
        finish(outline, g.custom("Forest ink", shader("WorldOutline.hlsl"), inputs, 5), offset)

    water, g = new_material("M_PsycheWater", mpc, True, recipe(make_world_materials, *WORLD, "WaterColor.hlsl") + recipe(world_offset))
    if g:
        offset = world_offset(g, False)
        inputs = {**forest_inputs(g, offset), **g.values("FlowPhase")}
        finish(water, g.custom("Creek colour", shader("WaterColor.hlsl"), inputs, 5), offset)

    sky, g = new_material("M_PsycheSky", mpc, True, recipe(make_world_materials, "PsycheCommon.hlsl", "SkyColor.hlsl"))
    if g:
        inputs = {"RestPos": g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition)), **g.values("SkyPink", "SkyOrange", "SunSize", "SunDir", "Clock", "Warm", "FogColor")}
        finish(sky, g.custom("Painted sky", shader("SkyColor.hlsl"), inputs, 5))
    return world, outline, water


POSES = ["Pose" + c for c in "ABCDEFG"]        # what PsycheRig.hlsl poses her from


def witch_offset(g, hull):
    """Her pose, worked out in her own space, turned the way she faces and lifted with the drawn ground."""
    posed = g.custom("Witch pose", shader("WitchOffset.hlsl", rig=True), {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal), "UV1": g.uv(1),
        "HullWidth": g.scalar("HullWidth", hull), "CamRel": g.camera_relative(False), **g.values(*POSES)})
    return g.custom("Rides the ground", "return float3(Move.x, Move.y, Move.z + Lift);", {"Move": g.to_world(posed), "Lift": g.mpc_value("Lift")}, 4)


def watcher_offset(g, hull):
    return g.custom("Watcher moves", shader("WatcherOffset.hlsl", rig=True), {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal),
        "UV1": g.uv(1), "UV2": g.uv(2), "UV3": g.uv(3), "HullWidth": g.scalar("HullWidth", hull),
        **g.values("Clock", "Morph", "Undulate", "Watchers", "Origin", "PlayerPos", "CameraPos")})


def make_figure_materials(mpc, look):
    """The witch, her shadow and the watchers."""
    for name, title, move, hull, rim in (("Witch", "Wanderer", witch_offset, 0.9, 1.0), ("Watchers", "Watchers", watcher_offset, 0.35, 0.7)):
        moved = recipe(move, "PsycheCommon.hlsl", "PsycheRigTable.hlsl", "PsycheRig.hlsl", "WitchOffset.hlsl" if name == "Witch" else "WatcherOffset.hlsl")
        paint, g = new_material("M_Psyche" + title, mpc, True, recipe(make_figure_materials, "CharacterColor.hlsl", "ShadeHere.hlsl") + moved)
        if g:
            offset = move(g, 0.0)
            rel = g.camera_relative(True)
            if name == "Witch":
                shade = g.custom("Shade where she stands", shader("ShadeHere.hlsl"), {
                    "ShadowTex": g.texture("ShadowTex", "T_ForestMap"), "ShadowHalf": g.scalar("ShadowHalf", INFO["map_half"]), **g.values("PlayerPos", "ShadowDir", "ShadowDrift", "Clock")}, 4, 1)
                dark = g.scalar("Silhouette", 0)
            else:
                shade = g.scalar("ShadeHere", 0)
                dark = g.custom("Only a shape at first", "return clamp((1.0 - Watchers) * 3.0, 0.0, 1.0);", {"Watchers": g.mpc_value("Watchers")}, 4, 1)
            inputs = {
                "CamRel": rel, "UV0": g.uv(0), "VColor": g.tint(), "VAlpha": g.aux(), "HatchTex": g.texture("HatchTex", "T_InkCloth"), "InkAmount": g.scalar("InkAmount", 0.95),
                "ShadeHere": shade, "ShadeAmount": g.scalar("ShadeAmount", 1), "Silhouette": dark, "FogDepth": g.custom("Distance", "return length(CamRel);", {"CamRel": rel}, 3, 1),
                **g.values("SunDir", "SunTint", "ShadeTint", "FogColor", "FogDist"),
            }
            finish(paint, g.custom("Figure colour", shader("CharacterColor.hlsl"), inputs, 5), offset)

        ink, g = new_material("M_Psyche" + title + "Ink", mpc, False, recipe(make_figure_materials, "CharacterOutline.hlsl") + moved)
        if g:
            offset = move(g, hull)
            dark = g.scalar("Silhouette", 0) if name == "Witch" else g.custom("Only a shape at first", "return clamp((1.0 - Watchers) * 3.0, 0.0, 1.0);", {"Watchers": g.mpc_value("Watchers")}, 4, 1)
            inputs = {
                "Normal": g.simple(unreal.MaterialExpressionVertexNormalWS), "InkColor": g.vector("InkColor", linear(look["ink"]["a"])), "RimColor": g.vector("RimColor", linear(look["ink"]["rim"])),
                "RimAmount": g.scalar("RimAmount", rim), "Silhouette": dark, "FogDepth": g.custom("Distance", "return length(CamRel);", {"CamRel": g.camera_relative(True)}, 3, 1),
                **g.values("SunDir", "FogColor", "FogDist"),
            }
            finish(ink, g.custom("Figure ink", shader("CharacterOutline.hlsl"), inputs, 5), offset)

    shadow, g = new_material("M_PsycheWandererShadow", mpc, True, recipe(make_figure_materials, "PsycheCommon.hlsl", "PsycheRigTable.hlsl", "PsycheRig.hlsl", "WitchShadowOffset.hlsl", "WitchShadowPlace.hlsl",
                                                                         "WitchShadowColor.hlsl"))
    if g:
        pos = g.simple(unreal.MaterialExpressionPreSkinnedPosition)
        posed = g.custom("Shadow pose", shader("WitchShadowOffset.hlsl", rig=True), {"Pos": pos, "UV1": g.uv(1), **g.values(*POSES, "ShadowDrift", "Clock")})
        rest = g.to_world(pos)
        offset = g.custom("Lay it on the ground", shader("WitchShadowPlace.hlsl"), {
            "Posed": g.to_world(posed), "Rest": rest, "UV1": g.uv(1), **g.values("ShadowDrift", "Clock", "ShadowDir", "GroundInfo", "Undulate", "PlayerPos", "CameraPos")}, 4)
        spot = g.interpolate(g.custom("Place on the ground", "return Rest + Move;", {"Rest": rest, "Move": offset}, 4))
        ground = look["materials"]["Ground"]
        inputs = {
            "Spot": spot, "CamRel": g.camera_relative(True), "HatchTex": g.texture("HatchTex", ground["tex"]), "ShadowTex": g.texture("ShadowTex", "T_ForestMap"),
            "ShadowHalf": g.scalar("ShadowHalf", INFO["map_half"]), "InkAmount": g.scalar("InkAmount", ground["ink"]),
            "ColorA": g.vector("ColorA", linear(ground["a"])), "ColorB": g.vector("ColorB", linear(ground["b"])),
            "PathColorA": g.vector("PathColorA", linear(ground["path_a"])), "PathColorB": g.vector("PathColorB", linear(ground["path_b"])),
            **g.values("OnWood", "PlayerPos", "Origin", "Palette", "Warm", "GroundInfo", "SunDir", "SunTint", "ShadeTint", "FogColor", "FogDist"),
        }
        finish(shadow, g.custom("Shadow colour", shader("WitchShadowColor.hlsl"), inputs, 5), offset)


def make_instance(name, parent, scalars=None, vectors=None, textures=None):
    mi, new = create("MI_" + name, MATERIALS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if not new:
        return
    MEL.set_material_instance_parent(mi, parent)
    for key, value in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, key, float(value))
    for key, value in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, key, linear(value) if isinstance(value, str) else unreal.LinearColor(*value, 0.0))
    for key, value in (textures or {}).items():
        MEL.set_material_instance_texture_parameter_value(mi, key, unreal.load_asset(TEXTURES + "/" + value))
    MEL.update_material_instance(mi)
    keep(mi)
    note(True, "made MI_" + name)


def make_materials():
    look = json.loads(read("look.json"))
    mpc = Books()
    world, outline, water = make_world_materials(mpc, look)
    attempt("The witch and the creatures", make_figure_materials, mpc, look)
    for name, m in look["materials"].items():
        attempt("MI_" + name, make_instance, name, world, {
            "InkAmount": m["ink"], "ShadowAmount": m.get("shadow", 0), "GrassAmount": m.get("grass", 0), "LooseAmount": m.get("loose", 0), "BreathAmount": m.get("breath", 0),
            "SporeAmount": m.get("spore", 0), "FaceAmount": m.get("face", 0), "HatchTile": m.get("hatch_tile", 1), "PathAmount": m.get("path", 0), "FogScale": m.get("haze", 1), "EatAmount": m.get("eat", 0),
        }, {"ColorA": m["a"], "ColorB": m["b"], "PathColorA": m.get("path_a", m["a"]), "PathColorB": m.get("path_b", m["b"])}, {"HatchTex": m["tex"]})
    w = look["water"]
    attempt("MI_Water", make_instance, "Water", water, None, {"ColorA": w["a"], "ColorB": w["b"], "PathColorA": w["pale_a"], "PathColorB": w["pale_b"]})
    attempt("MI_Outline", make_instance, "Outline", outline)
    attempt("The materials of the home", psyche_home_setup.make_materials, mpc, look)
    for name, module in setups():
        if hasattr(module, "make_materials"):
            attempt("The materials of " + name, module.make_materials, mpc, look)


def setups():
    """The parts that bring a setup of their own."""
    return [(p.NAME, importlib.import_module(p.SETUP)) for p in PARTS if psyche_parts.of(p, "SETUP")]


# ---------------------------------------------------------------- models


def material_for(model):
    """Pieces of the home have a material each, because each moves in its own way."""
    return material_of(model.name if model.material in ("Home", "HomeInk") else model.material)


def material_of(name):
    for path in (MATERIALS + "/MI_" + name, MATERIALS + "/M_Psyche" + name):
        if EAL.does_asset_exist(path):
            return unreal.load_asset(path)
    return None


def check_model(mesh, model):
    if mesh.get_num_triangles(0) != model.triangles:
        note(False, "%s has %d triangles instead of %d" % (model.name, mesh.get_num_triangles(0), model.triangles))


def build_model(model, turned=False):
    """Turns one packed model into a Static Mesh asset, with the engine's Geometry Script."""
    path = MODELS + "/SM_" + model.name
    if EAL.does_asset_exist(path):
        mesh = unreal.load_asset(path)
        check_model(mesh, model)
        return mesh
    solid = model.name.startswith("Collision")
    c = model.corners()
    buffers = unreal.GeometryScriptSimpleMeshBuffers()
    buffers.set_editor_property("vertices", list(map(unreal.Vector, *(model.column(k) for k in (0, 1, 2)))))
    buffers.set_editor_property("normals", list(map(unreal.Vector, *(model.column(k) for k in (3, 4, 5)))))
    for uv in range(1 if solid else 6):
        buffers.set_editor_property("uv%d" % uv, list(map(unreal.Vector2D, model.column(6 + uv * 2), model.column(7 + uv * 2))))
    buffers.set_editor_property("triangles", list(map(unreal.IntVector, c[0::3], c[2::3] if turned else c[1::3], c[1::3] if turned else c[2::3])))
    shape = unreal.new_object(unreal.DynamicMesh)
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(shape, buffers, 0)

    options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.set_editor_property("enable_recompute_normals", False)
    options.set_editor_property("enable_recompute_tangents", False)
    options.set_editor_property("enable_nanite", False)
    options.set_editor_property("enable_collision", solid)
    options.set_editor_property("collision_mode", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(shape, path, options)
    mesh = unreal.load_asset(path)
    if not mesh:
        raise RuntimeError("Unreal made no asset for " + model.name)

    meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if not solid:
        # The spare UV sets carry shapes and colours. Nothing may be written over them.
        settings = meshes.get_lod_build_settings(mesh, 0)
        for key, value in {"generate_lightmap_u_vs": False, "recompute_normals": False, "remove_degenerates": False, "use_full_precision_u_vs": True}.items():
            settings.set_editor_property(key, value)
        meshes.set_lod_build_settings(mesh, 0, settings)
        if meshes.get_num_uv_channels(mesh, 0) < 6:
            note(False, "%s has only %d UV sets" % (model.name, meshes.get_num_uv_channels(mesh, 0)))
        check_model(mesh, model)
        material = material_for(model)
        if material:
            mesh.set_material(0, material)
    else:
        body = mesh.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            body.set_editor_property("double_sided_geometry", True)
    keep(mesh)
    return mesh


def model_files():
    return [os.path.join(SOURCE, folder, f) for folder in ("Forest", "Home", *(f for p in PARTS for f in psyche_parts.of(p, "FOLDERS"))) for f in sorted(os.listdir(os.path.join(SOURCE, folder))) if f.endswith(".mesh")]


def models_in(path):
    """The models of one file, without the pieces of the forest that were made again for the clearing."""
    return [m for m in psyche_files.read(path) if m.name not in replaced()]


def replaced():
    return {*HOME["replaces"], *(n for p in PARTS for n in psyche_parts.of(p, "REPLACES"))}


def front_faces_agree():
    """The files wind their triangles like Unreal's own box. If that ever changes, outlines would cover everything."""
    box = unreal.new_object(unreal.DynamicMesh)
    unreal.GeometryScript_Primitives.append_box(box, unreal.GeometryScriptPrimitiveOptions(), unreal.Transform(), 100.0, 100.0, 100.0, 0, 0, 0, unreal.GeometryScriptPrimitiveOriginMode.CENTER)
    found = [v for v in unreal.GeometryScript_MeshQueries.get_triangle_positions(box, 0) if isinstance(v, unreal.Vector)]
    a, b, c = found[:3]
    n = (b - a).cross(c - a)
    return n.dot(a + b + c) < 0


def make_models(step):
    turned = False
    try:
        turned = not front_faces_agree()
        note(True, "front faces wind %s" % ("the other way round, so the models are turned" if turned else "the way the models expect"))
    except Exception as problem:
        note(True, "front faces could not be checked: %s" % problem)
    count = 0
    for path in model_files():
        step("Models: " + os.path.splitext(os.path.basename(path))[0])
        for model in models_in(path):
            count += attempt("The model " + model.name, build_model, model, turned) is not None
        unreal.SystemLibrary.collect_garbage()
    note(True, "%d models are there" % count)


# ---------------------------------------------------------------- Blueprints


def asset_paths():
    def full(folder, name):
        return "%s/%s.%s" % (folder, name, name)
    return {
        "collections": {n: full(MATERIALS, title) for title, scalars, vectors in collections() for n in (*scalars, *vectors)},
        "mix": full(AUDIO, "Mix_Psyche"), "map": MAP, "tag": "EdibleMushroom",
        "sounds": {n: full(AUDIO, n) for n, kind in SOUNDS.items() if not kind[1]}, "classes": {n: full(AUDIO, "SC_" + n) for n in psyche_logic.SOUND_CLASSES},
        "progress": full(BLUEPRINTS, "SG_PlayerProgress") + "_C", "slot": "PsychedExplorer", "progress_file": os.path.join(PROJECT, "Saved", "PsycheProgress.json"),
    }


def new_blueprint(name, parent):
    path = BLUEPRINTS + "/" + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), False
    bp = unreal.BlueprintEditorLibrary.create_blueprint_asset_with_parent(path, parent)
    if not bp:
        raise RuntimeError("could not make " + name)
    return bp, True


def exists(name):
    return EAL.does_asset_exist(BLUEPRINTS + "/" + name)


def explorer():
    """The player's Blueprint: the complete witch, or the one without nodes that the editor script moves."""
    return next((name for name in (WITCH, SIMPLE_WITCH) if exists(name) and name not in thrown_away), None)


def same(a, b):
    return a == b or bool(a and b and a.get_path_name() == b.get_path_name())


def class_of(name):
    return unreal.BlueprintEditorLibrary.generated_class(unreal.load_asset(BLUEPRINTS + "/" + name))


def add_component(bp, cls, name, parent):
    """Adds a component to a Blueprint and returns its handle and its template."""
    system = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    params = unreal.AddNewSubobjectParams()
    params.set_editor_property("parent_handle", parent)
    params.set_editor_property("new_class", cls)
    params.set_editor_property("blueprint_context", bp)
    handle, why = system.add_new_subobject(params)
    template = template_of(handle, bp)
    if not template:
        raise RuntimeError("could not add %s: %s" % (name, why))
    system.rename_subobject(handle, unreal.Text(name))
    return handle, template


def template_of(handle, bp):
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    data = lib.get_data(handle)
    return lib.get_object_for_blueprint(data, bp) or lib.get_associated_object(data)


# Part of the witch -> its model and its material. Both get new names when they change, and dress() brings them to a witch that is already there.
LOOKS = {"Witch": ("SM_WitchReader", "M_PsycheWanderer"), "WitchInk": ("SM_WitchReaderInk", "M_PsycheWandererInk"), "WitchShadow": ("SM_WitchReader", "M_PsycheWandererShadow")}
OLD_LOOKS = {"M_PsycheExplorer": "Witch", "M_PsycheExplorerInk": "WitchInk", "M_PsycheExplorerShadow": "WitchShadow"}


def put_on(part, name):
    model, material = (unreal.load_asset(p) for p in (MODELS + "/" + LOOKS[name][0], MATERIALS + "/" + LOOKS[name][1]))
    if not model or not material:
        raise RuntimeError("the model or the material of %s is missing" % name)
    part.set_editor_property("static_mesh", model)
    part.set_editor_property("override_materials", [material])


def parts_of(bp):
    system = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    return [template_of(handle, bp) for handle in system.k2_gather_subobject_data_for_blueprint(bp)]


def dress(bp, name):
    """A witch from an earlier version has an earlier model. Her nodes stay as they are, she only gets the new one."""
    names = {**OLD_LOOKS, **{material: n for n, (_, material) in LOOKS.items()}}
    changed = 0
    for part in parts_of(bp):
        if isinstance(part, unreal.StaticMeshComponent):
            worn = [m.get_name() for m in part.get_editor_property("override_materials") if m]
            model = part.get_editor_property("static_mesh")
            if worn and worn[0] in names and (worn[0] in OLD_LOOKS or not model or model.get_name() != LOOKS[names[worn[0]]][0]):
                put_on(part, names[worn[0]])
                changed += 1
    if changed:
        note(unreal.BlueprintEditorLibrary.compile_blueprint(bp), "%s has her new model" % name)
        keep(bp)


def build_witch(bp):
    """Camera arm, camera and the three models of the witch on an ordinary Unreal Character."""
    system = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    root = None
    for handle in system.k2_gather_subobject_data_for_blueprint(bp):
        if isinstance(template_of(handle, bp), unreal.CapsuleComponent):
            root = handle
            break
    if root is None:
        raise RuntimeError("the Character has no capsule")
    boom_handle, boom = add_component(bp, unreal.SpringArmComponent, "Boom", root)
    for key, value in {"relative_location": unreal.Vector(0, 0, psyche_logic.CAMERA - psyche_logic.FEET), "target_arm_length": psyche_body.ARM, "use_pawn_control_rotation": True,
                       "enable_camera_lag": True, "camera_lag_speed": 14.0, "camera_lag_max_distance": 60.0, "probe_size": 14.0, "do_collision_test": False}.items():
        boom.set_editor_property(key, value)
    _, camera = add_component(bp, unreal.CameraComponent, "Camera", boom_handle)
    camera.set_editor_property("field_of_view", psyche_body.VIEW)
    for name in LOOKS:
        _, part = add_component(bp, unreal.StaticMeshComponent, name, root)
        put_on(part, name)
        part.set_editor_property("relative_location", unreal.Vector(0, 0, -psyche_logic.FEET))
        part.set_editor_property("cast_shadow", False)
        part.set_editor_property("bounds_scale", 5.0)
        part.set_collision_profile_name("NoCollision")


def tune_witch(bp):
    """Size and movement. These live on the Blueprint's class defaults."""
    body = unreal.get_default_object(unreal.BlueprintEditorLibrary.generated_class(bp))
    capsule = body.get_editor_property("capsule_component")
    capsule.set_editor_property("capsule_half_height", psyche_logic.HALF_HEIGHT)
    capsule.set_editor_property("capsule_radius", 26.0)
    body.set_editor_property("use_controller_rotation_yaw", False)
    move = body.get_editor_property("character_movement")
    for key, value in {**psyche_body.MOVEMENT, "rotation_rate": unreal.Rotator(roll=0, pitch=0, yaw=psyche_body.TURNS)}.items():
        try:
            move.set_editor_property(key, value)
        except Exception as problem:
            note(False, "her movement goes without %s: %s" % (key, problem))
    move.set_walkable_floor_angle(52.0)


def arm_minds_walls(bp):
    """If the camera cannot be moved from her nodes, Unreal's own camera arm has to keep it out of the ground."""
    for part in parts_of(bp):
        if isinstance(part, unreal.SpringArmComponent):
            part.set_editor_property("do_collision_test", True)


def make_simple_witch():
    """The witch with her camera and her size, but without a single node. Nothing here can go wrong in a graph."""
    bp, new = new_blueprint(SIMPLE_WITCH, unreal.Character)
    mark = psyche_parts.digest(inspect.getsource(tune_witch), inspect.getsourcefile(psyche_body))
    if new:
        build_witch(bp)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    else:
        dress(bp, SIMPLE_WITCH)
        if made_from.get(SIMPLE_WITCH) == mark:
            return
        for part in parts_of(bp):
            if isinstance(part, unreal.SpringArmComponent):
                part.set_editor_property("do_collision_test", False)
    tune_witch(bp)
    keep(bp)
    remember(SIMPLE_WITCH, mark)
    note(True, ("made " if new else "tuned ") + SIMPLE_WITCH)


def make_witch():
    """The complete witch. If her nodes cannot be made she is thrown away, and the simple one plays."""
    import psyche_blueprint
    bp, new = new_blueprint(WITCH, unreal.Character)
    if not new:
        dress(bp, WITCH)
        return
    try:
        build_witch(bp)
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        nodes, skipped = psyche_blueprint.draw(bp, asset_paths(), INFO)
        tune_witch(bp)
        if any(text.startswith("the moving camera") for text in skipped):
            arm_minds_walls(bp)
        psyche_blueprint.compile_it(bp)
        keep(bp)
        note(True, "made %s with its Timeline and %d nodes" % (WITCH, nodes))
        for text in skipped:
            note(False, "%s goes without %s" % (WITCH, text))
    except Exception:
        note(False, "the nodes of %s could not all be made. Playing in the editor still works, the editor script moves %s:\n%s" % (WITCH, SIMPLE_WITCH, traceback.format_exc()))
        # A half-drawn graph would complain on every Play.
        thrown_away.add(WITCH)
        EAL.delete_asset(BLUEPRINTS + "/" + WITCH)


def blueprint_of(part):
    """The name of the Blueprint that runs a part."""
    return "BP_%s_%s" % (part.NAME, psyche_parts.mark(part, inspect.getsourcefile(psyche_parts).replace("psyche_parts", "psyche_blueprint")))


def make_parts():
    """The parts of the game as nodes. Without them the editor script does the same while you play in the editor."""
    import psyche_blueprint
    for part in PARTS:
        name = blueprint_of(part)
        bp, new = new_blueprint(name, unreal.Actor)
        if not new:
            continue
        try:
            unreal.BlueprintEditorLibrary.compile_blueprint(bp)
            nodes, skipped = psyche_blueprint.draw_part(bp, asset_paths(), part)
            keep(bp)
            note(True, "made %s with %d nodes" % (name, nodes))
            for text in skipped:
                note(False, "%s goes without %s" % (name, text))
        except Exception:
            note(False, "the nodes of %s could not all be made. Playing in the editor still works, the editor script takes over:\n%s" % (name, traceback.format_exc()))
            EAL.delete_asset(BLUEPRINTS + "/" + name)
    for name, module in setups():
        if hasattr(module, "make_assets"):
            attempt("The assets of " + name, module.make_assets)


def rules():
    """The game mode's settings, as Play will use them."""
    return unreal.get_default_object(class_of(RULES))


def wanted_rules():
    # An earlier version wrote its hint with a HUD. Now slips of paper do that.
    return {"default_pawn_class": class_of(explorer()), "hud_class": unreal.HUD.static_class()}


def make_rules():
    """The game mode says who the player is. It is written, saved and read back every time the setup runs."""
    mode, new = new_blueprint(RULES, unreal.GameModeBase)
    if new:
        unreal.BlueprintEditorLibrary.compile_blueprint(mode)
    for key, value in wanted_rules().items():
        if not same(rules().get_editor_property(key), value):
            rules().set_editor_property(key, value)
    keep(mode)
    good = rules_are_right()
    note(good, "%s starts the game with %s" % (RULES, explorer()) if good else "%s does not keep %s as the player. The editor script puts her in when Play starts" % (RULES, explorer()))


def rules_are_right():
    if not exists(RULES) or not explorer():
        return False
    return all(same(rules().get_editor_property(key), value) for key, value in wanted_rules().items())


def check_blueprints():
    """Every Blueprint the game uses has to compile, and the witch has to have all her parts."""
    for name in (WITCH, SIMPLE_WITCH, RULES, *psyche_home_setup.BLUEPRINTS, *map(blueprint_of, PARTS)):
        if exists(name):
            fine = unreal.BlueprintEditorLibrary.compile_blueprint(unreal.load_asset(BLUEPRINTS + "/" + name))
            note(fine, name + (" compiles" if fine else " does not compile"))
    for name in (WITCH, SIMPLE_WITCH):
        if exists(name):
            parts = parts_of(unreal.load_asset(BLUEPRINTS + "/" + name))
            worn = [p.get_editor_property("static_mesh") for p in parts if isinstance(p, unreal.StaticMeshComponent)]
            models = sum(m is not None and m.get_name() in [model for model, _ in LOOKS.values()] for m in worn)
            whole = models == 3 and any(isinstance(p, unreal.CameraComponent) for p in parts) and any(isinstance(p, unreal.SpringArmComponent) for p in parts)
            note(whole, name + (" has its camera and its three models" if whole else " has only %d of its three models, or no camera" % models))


def make_blueprints():
    for job in (make_witch, make_simple_witch, psyche_home_setup.make_progress, make_parts, psyche_home_setup.make_species, make_rules, check_blueprints):
        attempt(job.__name__.replace("_", " "), job)
        gc.collect()


# ---------------------------------------------------------------- map


def actors():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def put(cls, label, folder, x=0.0, y=0.0, z=0.0, yaw=0.0):
    actor = actors().spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    if not actor:
        raise RuntimeError("could not place " + label)
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor


def put_model(model):
    solid = model.name.startswith("Collision")
    below = next((depth for name, depth in (("CollisionGroundMiddle", psyche_logic.MIDDLE), ("CollisionGroundOther", psyche_logic.OTHER), ("CollisionTrail", psyche_logic.TRAIL)) if model.name.startswith(name)), 0.0)
    folder = "Unseen" if solid else "Creatures" if model.name.startswith("Watchers") else "Home" if model.name.startswith(("Home", "Trail", "Journal", "Slips")) else "Forest"
    actor = put(unreal.StaticMeshActor, model.name, folder, z=-below)
    if model.name == "CollisionDoor":
        actor.set_editor_property("tags", ["CabinDoor"])
    part = actor.static_mesh_component
    part.set_static_mesh(unreal.load_asset(MODELS + "/SM_" + model.name))
    part.set_editor_property("cast_shadow", False)
    if solid:
        # The ground stops everything. Trees, rocks and the edge of the valley let the camera and the ground checks through.
        part.set_collision_profile_name("BlockAll" if "Ground" in model.name or model.name == "CollisionTrail" else "PsycheSolid")
        actor.set_actor_hidden_in_game(True)
        part.set_editor_property("visible", False)
    else:
        part.set_collision_profile_name("NoCollision")
        # The materials push the vertices far outside the resting shape during the transformation.
        part.set_editor_property("bounds_scale", 1.0 if model.name in ("Journal", "Slips") else 3.0)
        material = material_for(model)
        if material:
            part.set_material(0, material)


def put_sound(name, x=0.0, y=0.0, z=0.0, label=None):
    group, _, volume, _, far = SOUNDS[name]
    actor = put(unreal.AmbientSound, label or name[2:], "Sounds", x, y, z)
    part = actor.get_editor_property("audio_component")
    part.set_editor_property("sound", unreal.load_asset(AUDIO + "/" + name))
    part.set_editor_property("volume_multiplier", volume)
    if far:
        part.set_editor_property("attenuation_settings", unreal.load_asset(AUDIO + "/SA_" + name[2:]))
    else:
        part.set_editor_property("allow_spatialization", False)


def put_sounds():
    for name in ("S_Wind", "S_OtherAir", "S_Rumble"):
        put_sound(name)
    for x, y, z in INFO["creek"]:
        put_sound("S_Creek", x, y, z)
    for k, (x, y, z) in enumerate(INFO["perches"]):
        put_sound("S_Leaves", x, y, z)
        put_sound(("S_BirdsA", "S_BirdsB", "S_BirdsC")[k % 3], x, y, z)
        put_sound("S_TreeBreath", x, y, z * 0.3)


def fixed_picture(volume):
    """Shows painted colours as they are: fixed exposure, no film curve, no lens effects."""
    volume.set_editor_property("unbound", True)
    s = volume.get_editor_property("settings")
    values = {
        "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL, "auto_exposure_apply_physical_camera_exposure": False, "auto_exposure_bias": 0.0, "tone_curve_amount": 0.0,
        "expand_gamut": 0.0, "blue_correction": 0.0, "bloom_intensity": 0.0, "motion_blur_amount": 0.0, "vignette_intensity": 0.0, "scene_fringe_intensity": 0.0,
        "lens_flare_intensity": 0.0, "ambient_occlusion_intensity": 0.0,
    }
    for key, value in values.items():
        try:
            s.set_editor_property("override_" + key, True)
            s.set_editor_property(key, value)
        except Exception as problem:
            note(False, "picture setting %s: %s" % (key, problem))
    volume.set_editor_property("settings", s)


def editor():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)


def open_level_name():
    return editor().get_editor_world().get_path_name().split(".")[0]


def change_level(what, job):
    """Closing a level is the one thing that has crashed the editor. If it does, the next start leaves it alone."""
    mark = STAMP + ".opening"
    if os.path.isfile(mark):
        note(False, "%s did not work the last time, so it was left out" % what)
        return
    note(True, what)
    write_report()
    with open(mark, "w", encoding="utf-8") as f:
        f.write(what)
    gc.collect()
    job()
    os.remove(mark)


def open_right_level():
    """Runs first, before the setup has made or touched anything a level could be tied to. Without a map the forest
    is built in a new, empty level, which is what the editor starts with then. With a map that map has to be open."""
    if map_exists():
        if open_level_name() != MAP:
            change_level("opening the Forest map instead of " + open_level_name(), lambda: unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP))
        return
    kinds = {a.get_class().get_name() for a in actors().get_all_level_actors()}
    if open_level_name().startswith(("/Game/", "/Engine/")) or kinds - {"WorldSettings", "Brush", "DefaultPhysicsVolume"}:
        change_level("opening an empty level instead of %s with %s" % (open_level_name(), ", ".join(sorted(kinds)) or "nothing"), lambda: unreal.EditorLoadingAndSavingUtils.new_blank_map(False))


def put_start():
    x, y, z, yaw = HOME["start"]
    put(unreal.PlayerStart, "Start", "Unseen", x, y, z + 6.0, yaw)


def move_start():
    """The start of the first versions was out in the forest. If it is still there it goes to the bed."""
    x, y, z = INFO["start"]
    for actor in actors().get_all_level_actors():
        if actor.get_class().get_name() == "PlayerStart":
            v = actor.get_actor_location()
            if abs(v.x - x) + abs(v.y - y) < 60.0:
                hx, hy, hz, yaw = HOME["start"]
                actor.set_actor_location_and_rotation(unreal.Vector(hx, hy, hz + 6.0), unreal.Rotator(roll=0, pitch=0, yaw=yaw), False, True)
                note(True, "moved the start of the game to the bed")


def old_part(kind):
    """Whether this is a class of a part's Blueprint, but not the one that runs it now."""
    return any(kind.startswith("BP_%s_" % p.NAME) and kind != blueprint_of(p) + "_C" for p in PARTS)


def put_what_is_missing():
    """Fills an empty level, and mends one that an earlier or interrupted setup left behind."""
    labels, kinds, gone = set(), set(), {*replaced(), *HOME["older"]}
    # The only mushroom stands at the fallen tree. Older versions had sixteen more in the forest.
    no_mushroom = {"Mushroom%02d" % (k + 1) for k in range(len(INFO["edible"]))}
    for actor in actors().get_all_level_actors():
        label, kind = str(actor.get_actor_label()), actor.get_class().get_name()
        if (kind == "StaticMeshActor" and (label.startswith(OLD_MODELS) or label in gone)) or (kind == "TargetPoint" and label in no_mushroom) or old_part(kind):
            actors().destroy_actor(actor)
            note(True, "took the old %s out of the map" % label)
        else:
            labels.add(label)
            kinds.add(kind)
    placed = 0
    for path in model_files():
        for model in models_in(path):
            if model.name not in labels and not model.name.startswith("Witch") and EAL.does_asset_exist(MODELS + "/SM_" + model.name):
                attempt("Placing " + model.name, put_model, model)
                placed += 1
    for kind, title, job in (("PostProcessVolume", "The picture settings", lambda: fixed_picture(put(unreal.PostProcessVolume, "Picture", "Unseen"))),
                             ("PlayerStart", "The place to start", put_start), ("AmbientSound", "Placing the sounds", put_sounds)):
        if kind not in kinds:
            attempt(title, job)
            placed += 1
    if "PlayerStart" in kinds:
        attempt("Moving the start to the bed", move_start)
    placed += psyche_home_setup.put_what_is_missing(labels)
    # Unseen points for her to glance at. The creatures of the other dimension count only there.
    glances = {"Curious" + n: ("Curious", at) for n, at in psyche_body.THINGS.items()}
    for k, w in enumerate(INFO["watchers"]):
        x, y, z = w["at"]
        glances["CuriousWatcher%02d" % k] = ("CuriousThere", (x, y, z + w["other"] + INFO["heads"][w["kind"]][2]))
    for label, (tag, at) in glances.items():
        if label not in labels:
            attempt("Placing " + label, lambda label=label, tag=tag, at=at: psyche_home_setup.tagged(put(unreal.TargetPoint, label, "Unseen", *at), tag))
            placed += 1
    for part in PARTS:
        if exists(blueprint_of(part)) and "Part" + part.NAME not in labels:
            attempt("Placing the part " + part.NAME, lambda: put(class_of(blueprint_of(part)), "Part" + part.NAME, "Parts"))
            placed += 1
    for name, module in setups():
        if hasattr(module, "put_what_is_missing"):
            placed += attempt("The things of " + name, module.put_what_is_missing, labels) or 0
    note(True, "placed %d things or groups of things in the map" % placed)


def map_rules():
    return editor().get_editor_world().get_world_settings().get_editor_property("default_game_mode")


def make_map(step):
    """Builds or mends the map in the level that is open. It never closes it."""
    step("Map: placing the forest")
    new = not map_exists()
    if new == open_level_name().startswith(("/Game/", "/Engine/")) or (not new and open_level_name() != MAP):
        raise RuntimeError("the open level is %s, so the forest was not touched. Open the map MushroomForest/Maps/Forest and start the editor again" % open_level_name())
    put_what_is_missing()
    if not same(map_rules(), class_of(RULES)):
        attempt("The map's rules", lambda: editor().get_editor_world().get_world_settings().set_editor_property("default_game_mode", class_of(RULES)))
    good = same(map_rules(), class_of(RULES))
    note(good, ("the map uses " if good else "the map does not use ") + RULES)
    attempt("Clearing the selection", lambda: actors().set_selected_level_actors([]))
    if new:
        os.makedirs(os.path.dirname(MAP_FILE), exist_ok=True)
        saved = unreal.EditorLoadingAndSavingUtils.save_map(editor().get_editor_world(), MAP) and map_exists()
    else:
        saved = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    note(saved, "saved the Forest map" if saved else "the forest is placed, but Unreal could not save the map. Save it yourself with File > Save Current Level As: MushroomForest/Maps/Forest")


def look_from_start():
    (x, y, z), yaw = HOME["overlook"]
    editor().set_level_viewport_camera_info(unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=-8, yaw=yaw))


# ---------------------------------------------------------------- run


def map_exists():
    # EditorAssetLibrary only answers for assets that are not levels.
    return os.path.isfile(MAP_FILE)


def assets_exist():
    needed = [MATERIALS + "/MPC_Transformation", MATERIALS + "/MI_Outline", MATERIALS + "/M_PsycheWandererShadow", MATERIALS + "/MPC_Home", MATERIALS + "/M_PsycheJournal", MODELS + "/SM_HomeRoom", MODELS + "/SM_Journal", MODELS + "/SM_WitchReader", MODELS + "/SM_CollisionSolidb",
              BLUEPRINTS + "/" + SIMPLE_WITCH, BLUEPRINTS + "/" + RULES, *(MATERIALS + "/" + title for title, _, _ in collections())]
    return all(EAL.does_asset_exist(p) for p in needed)


def complete():
    return map_exists() and assets_exist()


def looked_over():
    """Whether this version of the setup has already been through everything once."""
    if not os.path.isfile(STAMP):
        return False
    with open(STAMP, encoding="utf-8") as f:
        return f.read().strip() == VERSION


def make_assets():
    steps = (("Ink textures", make_textures, 1), ("Sounds", make_sounds, 1), ("Materials", make_materials, 3), ("Models", make_models, len(model_files())),
             ("Blueprints", make_blueprints, 2), ("Map", make_map, 1))
    with unreal.ScopedSlowTask(sum(n for _, _, n in steps) + 1, "Making the mushroom forest. This happens once and takes a few minutes") as task:
        task.make_dialog(False)

        def step(title):
            task.enter_progress_frame(1, title)
        for title, job, amount in steps:
            note(True, title + ": started")
            write_report()      # if Unreal stops here, the last line says where
            try:
                if job is make_map and not assets_exist():
                    note(False, "the map was not made, because something it needs is missing. The next start of the editor tries again")
                elif job in (make_models, make_map):
                    job(step)
                else:
                    task.enter_progress_frame(amount, title)
                    job()
            except Exception:
                note(False, title + " stopped:\n" + traceback.format_exc())
            gc.collect()
            write_report()


def wrap_up():
    problems = [line for line in report if line.startswith("PROBLEM")]
    done = complete()
    if not done:
        text = "The forest could not be finished. The file Saved/PsycheSetup.txt in the project folder says where it stopped."
    elif problems:
        text = "The forest is there, but %d thing(s) went wrong. Saved/PsycheSetup.txt in the project folder has the details." % len(problems)
    else:
        text = "The forest is ready."
    note(done and not problems, text)
    write_report()
    if done:
        with open(STAMP, "w", encoding="utf-8") as f:
            f.write(VERSION)
    attempt("Turning the view", look_from_start)
    if not done:
        unreal.EditorDialog.show_message("Psyched Explorer", text, unreal.AppMsgType.OK)
        return
    text += "\n\nPlay now? It starts black, with birds. Then she wakes up in her cabin. Without Play you only fly over the map.\nClick into the picture so that the keys reach the game. It can look grey while Unreal prepares shaders."
    if unreal.EditorDialog.show_message("Psyched Explorer", text, unreal.AppMsgType.YES_NO) == unreal.AppReturnType.YES:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()


def watch():
    """Lets the understudy look on whenever Play is pressed."""
    import psyche_play
    unreal.register_slate_post_tick_callback(psyche_play.Watch(asset_paths(), INFO, note_later, lambda: class_of(explorer())))


class Queue:
    """Does one job per editor tick, so that Unreal can tidy up in between. Dialogs tick the editor too, hence `busy`."""

    def __init__(self, jobs):
        self.jobs, self.busy = list(jobs), False
        self.handle = unreal.register_slate_post_tick_callback(self)

    def __call__(self, _delta):
        if self.busy:
            return
        self.busy = True
        job = self.jobs.pop(0)
        if not self.jobs:
            unreal.unregister_slate_post_tick_callback(self.handle)
        try:
            job()
        except Exception:
            note(False, "%s stopped:\n%s" % (job.__name__, traceback.format_exc()))
            write_report()
        gc.collect()
        self.busy = False


def ensure():
    remember_report()
    load_marks()
    if looked_over() and complete() and rules_are_right():
        watch()
        return
    del report[:]
    if os.path.isdir(os.path.join(PROJECT, "Content", "Psyche")):
        note(True, "the folder Content/Psyche is left from the first version of this setup. Nothing uses it and it can be deleted")
    Queue([open_right_level, unreal.SystemLibrary.collect_garbage, make_assets, unreal.SystemLibrary.collect_garbage, watch, wrap_up])


import psyche_home_setup  # noqa: E402  (it uses the functions above)
