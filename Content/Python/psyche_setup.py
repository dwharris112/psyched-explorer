"""Makes every Unreal asset of the project from the files in SourceArt/.

It runs by itself when the editor opens and something is missing. Assets that exist are left alone,
so changes made in the editor are safe. To start again from the files, run this in the editor's
Output Log with the box set to Python:

    import psyche_setup; psyche_setup.rebuild()

A plain-text report goes to Saved/PsycheSetup.txt.
"""
import json
import os
import re
import traceback

import unreal

ROOT = "/Game/Psyche"
MATERIALS, TEXTURES, AUDIO, BLUEPRINTS, MAPS = (ROOT + "/" + n for n in ("Materials", "Textures", "Audio", "Blueprints", "Maps"))
MAP = MAPS + "/Forest"
PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SOURCE = os.path.join(PROJECT, "SourceArt")

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary

# Defaults are the ordinary forest, so the editor view looks right before Play is pressed.
SCALARS = {
    "Clock": 0.0, "FlowPhase": 0.0, "Morph": 0.0, "Undulate": 0.0, "ShadowDrift": 0.0, "Breath": 0.0, "GrassWave": 0.0, "LeafLift": 0.0,
    "Stretch": 0.0, "Faces": 0.0, "Spores": 0.0, "Warm": 0.0, "Palette": 0.0, "SkyPink": 0.0, "SkyOrange": 0.0, "SunSize": 0.0, "FogDist": 13000.0,
}
VECTORS = {
    "SunTint": (1.10, 1.02, 0.84), "ShadeTint": (0.72, 0.84, 0.92), "FogColor": (0.60, 0.68, 0.60), "SunDir": (0.612, 0.537, 0.581),
    "ShadowDir": (0.612, 0.537, 0.581), "Origin": (0.0, 0.0, 0.0), "CameraPos": (0.0, 0.0, 200.0),
}
SHADOW_HALF = 11000.0
LOOPS = ("S_Wind", "S_Leaves", "S_Creek", "S_OtherAir", "S_Rumble", "S_TreeBreath")

report = []


def note(ok, text):
    report.append(("ok      " if ok else "PROBLEM ") + text)
    (unreal.log if ok else unreal.log_warning)("Psyche setup: " + text)


def read(*parts):
    with open(os.path.join(SOURCE, *parts), encoding="utf-8") as f:
        return f.read()


def linear(hex_color):
    def one(i):
        c = int(hex_color[i:i + 2], 16) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(one(1), one(3), one(5), 1.0)


def create(name, folder, cls, factory):
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), False
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, cls, factory), True


# ---------------------------------------------------------------- textures and sounds


def import_file(path, folder):
    name = os.path.splitext(os.path.basename(path))[0]
    asset = folder + "/" + name
    if EAL.does_asset_exist(asset):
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


def make_textures():
    folder = os.path.join(SOURCE, "Textures")
    for f in sorted(os.listdir(folder)):
        if f.lower().endswith(".png"):
            tex, new = import_file(os.path.join(folder, f), TEXTURES)
            if tex and new:
                # Three ink layers packed as plain numbers, not as a colour picture.
                tex.set_editor_property("srgb", False)
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                EAL.save_loaded_asset(tex)


def make_sounds():
    folder = os.path.join(SOURCE, "Audio")
    for f in sorted(os.listdir(folder)):
        if f.lower().endswith(".wav"):
            wave, new = import_file(os.path.join(folder, f), AUDIO)
            if wave and new:
                wave.set_editor_property("looping", wave.get_name() in LOOPS)
                EAL.save_loaded_asset(wave)


# ---------------------------------------------------------------- materials


def make_collection():
    mpc, new = create("MPC_Transformation", MATERIALS, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    if new:
        scalars, vectors = [], []
        for name, value in SCALARS.items():
            p = unreal.CollectionScalarParameter()
            p.set_editor_property("parameter_name", name)
            p.set_editor_property("default_value", value)
            scalars.append(p)
        for name, value in VECTORS.items():
            p = unreal.CollectionVectorParameter()
            p.set_editor_property("parameter_name", name)
            p.set_editor_property("default_value", unreal.LinearColor(value[0], value[1], value[2], 0.0))
            vectors.append(p)
        mpc.set_editor_property("scalar_parameters", scalars)
        mpc.set_editor_property("vector_parameters", vectors)
        EAL.save_loaded_asset(mpc)
        note(True, "made MPC_Transformation")
    return mpc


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
        return self.once("mpc" + name, lambda: self.node(unreal.MaterialExpressionCollectionParameter, 0, collection=self.mpc, parameter_name=name))

    def scalar(self, name, default):
        return self.once("s" + name, lambda: self.node(unreal.MaterialExpressionScalarParameter, 0, parameter_name=name, default_value=float(default), group="Look"))

    def vector(self, name, color):
        return self.once("v" + name, lambda: self.node(unreal.MaterialExpressionVectorParameter, 0, parameter_name=name, default_value=color, group="Look"))

    def texture(self, name, asset):
        return self.once("t" + name, lambda: self.node(
            unreal.MaterialExpressionTextureObjectParameter, 0, parameter_name=name, texture=unreal.load_asset(TEXTURES + "/" + asset),
            sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, group="Look"))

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

    def interpolate(self, source):
        n = self.node(unreal.MaterialExpressionVertexInterpolator, 3)
        self.link(source, "", n, "")
        return n


def shader(name):
    """Shared functions become methods of a struct, because a Custom node is the inside of a function."""
    body = read("Shaders", name)
    return "struct PsycheLib\n{\n%s\n};\nPsycheLib Lib;\n%s" % (read("Shaders", "PsycheCommon.hlsl"), re.sub(r"\bpsy_", "Lib.psy_", body))


def new_material(name, mpc, two_sided):
    material, new = create(name, MATERIALS, unreal.Material, unreal.MaterialFactoryNew())
    if not new:
        return material, None
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", two_sided)
    return material, Graph(material, mpc)


def finish(material, color, offset=None):
    name = material.get_name()
    if not MEL.connect_material_property(color, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        note(False, name + ": could not connect the colour")
    if offset and not MEL.connect_material_property(offset, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        note(False, name + ": could not connect the movement")
    errors = MEL.recompile_material(material) or []
    note(not errors, "made " + name + ("" if not errors else ", with errors: " + " | ".join(str(e) for e in errors)))
    EAL.save_loaded_asset(material)


def world_offset(g, hull):
    color = g.simple(unreal.MaterialExpressionVertexColor)
    spores = g.node(unreal.MaterialExpressionMultiply, 1)
    g.link(g.scalar("SporeAmount", 0), "", spores, "A")
    g.link(g.mpc_value("Spores"), "", spores, "B")
    inputs = {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal),
        "UV0": g.uv(0), "D1xy": g.uv(1), "D1zD2x": g.uv(2), "D2yz": g.uv(3), "VColor": color, "VAlpha": (color, "A"),
        "BreathAmount": g.scalar("BreathAmount", 1 if hull else 0), "GrassAmount": g.scalar("GrassAmount", 0),
        "LooseAmount": g.scalar("LooseAmount", 0), "SporeAmount": spores, "HullWidth": g.scalar("HullWidth", 1 if hull else 0),
    }
    for name in ("Morph", "Breath", "Clock", "GrassWave", "Undulate", "LeafLift", "Stretch", "Origin", "CameraPos"):
        inputs[name] = g.mpc_value(name)
    return g.custom("Forest movement", shader("WorldOffset.hlsl"), inputs)


def fog_depth(g, rest):
    return g.custom("Distance at rest", "return length(RestPos - CameraPos.xyz);", {"RestPos": rest, "CameraPos": g.mpc_value("CameraPos")}, 4, 1)


def forest_inputs(g, offset):
    """Inputs shared by the forest and the creek."""
    color = g.simple(unreal.MaterialExpressionVertexColor)
    rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
    black = linear("#808080")
    inputs = {
        "RestPos": rest, "Offset": g.interpolate(offset), "UV0": g.uv(0), "VColor": color, "VAlpha": (color, "A"), "FogDepth": fog_depth(g, rest),
        "ColorA": g.vector("ColorA", black), "ColorB": g.vector("ColorB", black), "PathColorA": g.vector("PathColorA", black), "PathColorB": g.vector("PathColorB", black),
        "ShadowTex": g.texture("ShadowTex", "T_NoShadow"), "ShadowHalf": g.scalar("ShadowHalf", SHADOW_HALF),
    }
    for name in ("Palette", "Warm", "Clock", "ShadowDrift", "ShadowDir", "SunTint", "ShadeTint", "FogColor", "FogDist"):
        inputs[name] = g.mpc_value(name)
    return inputs


def make_world_materials(mpc, look):
    world, g = new_material("M_PsycheWorld", mpc, True)
    if g:
        offset = world_offset(g, False)
        inputs = forest_inputs(g, offset)
        inputs.update({
            "CamRel": g.camera_relative(True), "HatchTex": g.texture("HatchTex", "T_InkBark"), "FaceTex": g.texture("FaceTex", "T_BarkFaces"),
            "HatchTile": g.scalar("HatchTile", 1), "InkAmount": g.scalar("InkAmount", 0.8), "ShadowAmount": g.scalar("ShadowAmount", 0),
            "FaceAmount": g.scalar("FaceAmount", 0), "PathAmount": g.scalar("PathAmount", 0), "FogScale": g.scalar("FogScale", 1), "ForceShade": g.scalar("ForceShade", 0),
        })
        for name in ("Origin", "Faces", "SunDir"):
            inputs[name] = g.mpc_value(name)
        finish(world, g.custom("Forest colour", shader("WorldColor.hlsl"), inputs, 5), offset)

    outline, g = new_material("M_PsycheOutline", mpc, False)
    if g:
        offset = world_offset(g, True)
        rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
        inputs = {"InkColor": g.vector("InkColor", linear(look["ink"]["a"])), "InkColorOther": g.vector("InkColorOther", linear(look["ink"]["b"])), "FogDepth": fog_depth(g, rest)}
        for name in ("Palette", "FogColor", "FogDist"):
            inputs[name] = g.mpc_value(name)
        finish(outline, g.custom("Forest ink", shader("WorldOutline.hlsl"), inputs, 5), offset)

    water, g = new_material("M_PsycheWater", mpc, True)
    if g:
        offset = world_offset(g, False)
        inputs = forest_inputs(g, offset)
        inputs["FlowPhase"] = g.mpc_value("FlowPhase")
        del inputs["VColor"], inputs["VAlpha"]
        finish(water, g.custom("Creek colour", shader("WaterColor.hlsl"), inputs, 5), offset)

    sky, g = new_material("M_PsycheSky", mpc, True)
    if g:
        inputs = {"RestPos": g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))}
        for name in ("SkyPink", "SkyOrange", "SunSize", "SunDir", "Clock", "Warm", "FogColor"):
            inputs[name] = g.mpc_value(name)
        finish(sky, g.custom("Painted sky", shader("SkyColor.hlsl"), inputs, 5))
    return world, outline, water


def make_character_materials(mpc, look):
    paint, g = new_material("M_PsycheCharacter", mpc, True)
    if g:
        color = g.simple(unreal.MaterialExpressionVertexColor)
        rel = g.camera_relative(True)
        inputs = {
            "CamRel": rel, "UV0": g.uv(0), "VColor": color, "VAlpha": (color, "A"), "HatchTex": g.texture("HatchTex", "T_InkCloth"),
            "InkAmount": g.scalar("InkAmount", 0.95), "ShadeHere": g.scalar("ShadeHere", 0), "ShadeAmount": g.scalar("ShadeAmount", 1),
            "Silhouette": g.scalar("Silhouette", 0), "FogDepth": g.custom("Distance", "return length(CamRel);", {"CamRel": rel}, 3, 1),
        }
        for name in ("SunDir", "SunTint", "ShadeTint", "FogColor", "FogDist"):
            inputs[name] = g.mpc_value(name)
        finish(paint, g.custom("Character colour", shader("CharacterColor.hlsl"), inputs, 5))

    ink, g = new_material("M_PsycheCharacterInk", mpc, False)
    if g:
        normal = g.simple(unreal.MaterialExpressionVertexNormalWS)
        inputs = {
            "Normal": normal, "InkColor": g.vector("InkColor", linear(look["ink"]["a"])), "RimColor": g.vector("RimColor", linear(look["ink"]["rim"])),
            "RimAmount": g.scalar("RimAmount", 1), "Silhouette": g.scalar("Silhouette", 0),
            "FogDepth": g.custom("Distance", "return length(CamRel);", {"CamRel": g.camera_relative(True)}, 3, 1),
        }
        for name in ("SunDir", "FogColor", "FogDist"):
            inputs[name] = g.mpc_value(name)
        offset = g.custom("Ink shell", read("Shaders", "CharacterOffset.hlsl"), {"Normal": normal, "CamRel": g.camera_relative(False), "HullWidth": g.scalar("HullWidth", 0.9)})
        finish(ink, g.custom("Character ink", shader("CharacterOutline.hlsl"), inputs, 5), offset)


def make_instance(name, parent, scalars=None, vectors=None, textures=None):
    mi, new = create("MI_" + name, MATERIALS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if not new:
        return
    MEL.set_material_instance_parent(mi, parent)
    for key, value in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, key, float(value))
    for key, value in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, key, linear(value))
    for key, value in (textures or {}).items():
        MEL.set_material_instance_texture_parameter_value(mi, key, unreal.load_asset(TEXTURES + "/" + value))
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    note(True, "made MI_" + name)


def make_materials():
    look = json.loads(read("look.json"))
    mpc = make_collection()
    world, outline, water = make_world_materials(mpc, look)
    make_character_materials(mpc, look)
    for name, m in look["materials"].items():
        make_instance(name, world, {
            "InkAmount": m["ink"], "ShadowAmount": m.get("shadow", 0), "GrassAmount": m.get("grass", 0), "LooseAmount": m.get("loose", 0), "BreathAmount": m.get("breath", 0),
            "SporeAmount": m.get("spore", 0), "FaceAmount": m.get("face", 0), "HatchTile": m.get("hatch_tile", 1), "PathAmount": m.get("path", 0), "FogScale": m.get("haze", 1),
        }, {"ColorA": m["a"], "ColorB": m["b"], "PathColorA": m.get("path_a", m["a"]), "PathColorB": m.get("path_b", m["b"])}, {"HatchTex": m["tex"]})
    w = look["water"]
    make_instance("Water", water, None, {"ColorA": w["a"], "ColorB": w["b"], "PathColorA": w["pale_a"], "PathColorB": w["pale_b"]})
    make_instance("Outline", outline)


# ---------------------------------------------------------------- Blueprints


def new_blueprint(name, parent):
    path = BLUEPRINTS + "/" + name
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), False
    lib = unreal.BlueprintEditorLibrary
    if hasattr(lib, "create_blueprint_asset_with_parent"):
        bp = lib.create_blueprint_asset_with_parent(path, parent)
    else:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", parent)
        bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, BLUEPRINTS, None, factory)
    return bp, bp is not None


def call_node(graph, function, where):
    """Places a call to one of the Blueprint's own functions. Tries each way the engine can name it."""
    lib = unreal.BlueprintEditorLibrary
    for reference in ("self." + function, "PsycheDirector." + function):
        node = lib.create_node_from_reference(graph, reference, where)
        if node:
            return node
    for match in lib.find_node_references(graph, function):
        for text in match.to_tuple():
            node = lib.create_node_from_reference(graph, text, where) if isinstance(text, str) and "AdvanceFromTimeline" in text else None
            if node:
                return node
    return None


def draw_timeline(bp):
    """On Mushroom Eaten -> Timeline (Play from Start), Timeline Update -> Advance From Timeline."""
    lib = unreal.BlueprintEditorLibrary
    graph = lib.find_event_graph(bp)
    eaten = lib.add_event_override(bp, "OnMushroomEaten", unreal.IntPoint(0, 0))
    timeline = lib.add_timeline(graph, "Transformation", unreal.Vector2D(360, -20))
    advance = call_node(graph, "AdvanceFromTimeline", unreal.Vector2D(760, 0))
    if not (eaten and timeline and advance):
        raise RuntimeError("a node could not be made (event %s, timeline %s, call %s)" % (bool(eaten), bool(timeline), bool(advance)))
    links = (
        (lib.find_then_pin(eaten), lib.find_input_pin(timeline, "PlayFromStart")),
        (lib.find_output_pin(timeline, "Update"), lib.find_execute_pin(advance)),
    )
    for a, b in links:
        if not a.try_create_connection(b):
            raise RuntimeError("two pins would not connect")
    if not lib.compile_blueprint(bp):
        raise RuntimeError("the Blueprint did not compile")


def make_blueprints():
    bp, new = new_blueprint("BP_PsycheDirector", unreal.PsycheDirector)
    if new:
        try:
            draw_timeline(bp)
            note(True, "made BP_PsycheDirector with its Timeline")
        except Exception as problem:
            # A Blueprint with a broken graph would complain on every Play, so start it again empty.
            # The transformation then keeps its own time in C++ and still runs.
            EAL.delete_asset(BLUEPRINTS + "/BP_PsycheDirector")
            bp, _ = new_blueprint("BP_PsycheDirector", unreal.PsycheDirector)
            note(False, "BP_PsycheDirector has no Timeline, the built-in clock is used instead: %s" % problem)
        EAL.save_loaded_asset(bp)
    bp, new = new_blueprint("BP_PsycheExplorer", unreal.PsycheExplorer)
    if new:
        EAL.save_loaded_asset(bp)
        note(True, "made BP_PsycheExplorer")


# ---------------------------------------------------------------- map


def make_map():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if EAL.does_asset_exist(MAP):
        return
    if not levels.new_level(MAP):
        note(False, "the Forest map could not be made. Play still works on an empty map")
        return
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    director = unreal.load_object(None, BLUEPRINTS + "/BP_PsycheDirector.BP_PsycheDirector_C") or unreal.PsycheDirector
    actors.spawn_actor_from_class(unreal.PsycheForest, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    actors.spawn_actor_from_class(director, unreal.Vector(0, 0, 200), unreal.Rotator(0, 0, 0))
    actors.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(-250, -40, 160), unreal.Rotator(roll=0, pitch=0, yaw=10))
    note(levels.save_current_level(), "made the Forest map")


def show_forest():
    """Grows the forest in the editor view and looks at it from the start."""
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actors.get_all_level_actors():
        if isinstance(actor, unreal.PsycheForest):
            actor.show_forest()
            unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
                unreal.Vector(-700, -200, 260), unreal.Rotator(roll=0, pitch=-4, yaw=14))


# ---------------------------------------------------------------- run


def complete():
    needed = [MATERIALS + "/MPC_Transformation", MATERIALS + "/MI_Outline", MATERIALS + "/M_PsycheCharacterInk", BLUEPRINTS + "/BP_PsycheDirector",
              BLUEPRINTS + "/BP_PsycheExplorer", MAP]
    return all(EAL.does_asset_exist(p) for p in needed)


def run():
    del report[:]
    steps = (("Ink textures", make_textures), ("Sounds", make_sounds), ("Materials", make_materials), ("Blueprints", make_blueprints), ("Map", make_map))
    with unreal.ScopedSlowTask(len(steps), "Making the mushroom forest's assets") as task:
        task.make_dialog(False)
        for title, step in steps:
            task.enter_progress_frame(1, title)
            try:
                step()
            except Exception:
                note(False, title + " stopped:\n" + traceback.format_exc())
    path = os.path.join(PROJECT, "Saved", "PsycheSetup.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("Unreal " + unreal.SystemLibrary.get_engine_version() + "\n" + "\n".join(report) + "\n")
    problems = [line for line in report if line.startswith("PROBLEM")]
    if problems:
        text = "The setup finished with %d problem(s). Details are in Saved/PsycheSetup.txt." % len(problems)
    else:
        text = "The forest is ready. Unreal still compiles shaders for a few minutes, then press Play."
    unreal.EditorDialog.show_message("Psyched Explorer", text, unreal.AppMsgType.OK)


def ensure():
    if not hasattr(unreal, "PsycheForest"):
        unreal.log_error("Psyche setup: the game's C++ code is not built yet. Close the editor and run Build-And-Open.bat.")
        return
    if not complete():
        run()
    show_forest()


def rebuild():
    """Deletes everything under /Game/Psyche and makes it again. Changes made there are lost."""
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).new_level("/Game/PsycheRebuild")
    EAL.delete_directory(ROOT)
    run()
    EAL.delete_asset("/Game/PsycheRebuild")
    show_forest()
