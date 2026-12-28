"""The part of the setup that belongs to the first quest: the materials of its things and people, its slips of paper, and what
has to be said about them in the map. The models themselves are made and placed by psyche_setup.py.
"""
import json

import unreal

import psyche_home_setup
import psyche_quest as quest
import psyche_setup as s

INFO = json.loads(s.read("Quest", "places.json"))
DRIVES = tuple("Drive%d" % k for k in range(8))
MAN = tuple(who + n for who in ("Morrow", "Friend") for n in ("A", "B", "C", "At"))
THING = ("PsycheCommon.hlsl", "PsycheRigTable.hlsl", "PsycheRig.hlsl", "QuestRig.hlsl")


def shader(name):
    """Like psyche_setup.shader, with the joints of the people and the hinges of the things."""
    shared = "\n".join(s.read("Shaders", f) for f in THING)
    return "struct PsycheLib\n{\n%s\n};\nPsycheLib Lib;\n%s" % (shared, s.re.sub(r"\bpsy_", "Lib.psy_", s.read("Shaders", name)))


def thing_offset(g, hull):
    none = unreal.LinearColor(0.0, 0.0, 0.0, 0.0)
    return g.custom("Hinges and wheels", shader("QuestOffset.hlsl"), {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal), "UV1": g.uv(1), "UV2": g.uv(2), "UV3": g.uv(3),
        "Line": g.custom("Line", "return UV4.x;", {"UV4": g.uv(4)}, 1, 1), "HullWidth": g.scalar("HullWidth", hull),
        **{n: g.scalar(n, v) for n, v in (("ShowAt", -1), ("ShowFrom", 0), ("ShowTo", 0), ("ShakeAt", -1), ("Floats", 0), ("Everywhere", 0), ("Falls", 0), ("FallLate", 0), ("Drifts", 0), ("Carried", 0))},
        **{n: g.vector(n, none) for n in ("Middle", "FallAt", "FallTurn", "FallMove")}, **g.values(*DRIVES, "Clock", "Morph", "Undulate", "Origin", "CameraPos", "PlayerPos", "Facing", "Lift")})


def man_offset(g, hull):
    return g.custom("Puppet", shader("QuestManOffset.hlsl"), {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal), "UV1": g.uv(1), "HullWidth": g.scalar("HullWidth", hull),
        "Who": g.scalar("Who", 0), **g.values(*MAN, "Clock", "Undulate", "CameraPos", "PlayerPos", "SunDir")})


def kin_offset(g, hull):
    return g.custom("Shy ones", s.shader("QuestKinOffset.hlsl", rig=True), {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal), "UV1": g.uv(1), "UV2": g.uv(2), "UV3": g.uv(3),
        "HullWidth": g.scalar("HullWidth", hull * 0.35), "Crowd": g.scalar("Crowd", 0), "Many": g.scalar("Many", 1),
        **g.values("Clock", "Morph", "Undulate", "Watchers", "Origin", "PlayerPos", "CameraPos", "SunDir", "Company", "ShyAt", "Gather", "Evening", "AtRock"), "RockAt": g.vector("RockAt", unreal.LinearColor(*INFO["rock"], 0.0, 0.0))})


def make_materials(books, look):
    files = (*THING, "QuestOffset.hlsl", "QuestManOffset.hlsl", "QuestKinOffset.hlsl")
    parents = {}
    for kind, move, hull in (("Quest", thing_offset, 0), ("QuestInk", thing_offset, 1), ("QuestMan", man_offset, 0), ("QuestManInk", man_offset, 1), ("QuestKin", kin_offset, 0), ("QuestKinInk", kin_offset, 1)):
        paint = not hull
        material, g = s.new_material("M_Psyche" + kind, books, paint, s.recipe(make_materials, *files, "QuestColor.hlsl" if paint else "QuestInkColor.hlsl") + s.recipe(move))
        parents[kind] = material
        if not g:
            continue
        inputs = {"CamRel": g.camera_relative(True), "FogScale": g.scalar("FogScale", 1), **g.values("FogColor", "FogDist")}
        if paint:
            inputs.update({"UV0": g.uv(0), "VColor": g.tint(), "VAlpha": g.aux(), "HatchTex": g.texture("HatchTex", "T_InkWood"), "InkAmount": g.scalar("InkAmount", 0.8 if kind == "Quest" else 0.9),
                           **g.values("SunDir", "SunTint", "ShadeTint")})
        else:
            inputs["InkColor"] = g.vector("InkColor", s.linear(look["ink"]["b"]))
        s.finish(material, g.custom("Quest colour" if paint else "Quest ink", shader("QuestColor.hlsl" if paint else "QuestInkColor.hlsl"), inputs, 5), move(g, hull))

    rays, g = s.new_material("M_PsycheQuestLight", books, True, s.recipe(make_materials, *files, "QuestLightColor.hlsl") + s.recipe(thing_offset))
    parents["QuestLight"] = rays
    if g:
        rays.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        s.finish(rays, g.custom("Rays", shader("QuestLightColor.hlsl"), {"CamRel": g.camera_relative(True), "VColor": g.tint(), "ByBeam": g.scalar("ByBeam", 0), **g.values("Idle", "BeamUp")}, 5), thing_offset(g, 0))

    files = ("PsycheCommon.hlsl", "QuestSlipOffset.hlsl", "QuestSlipColor.hlsl", "QuestSlipMask.hlsl")
    slips, g = s.new_material("M_PsycheQuestSlips", books, True, s.recipe(make_materials, *files))
    if g:
        slips.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        place = {"Where": g.uv(1), **g.values("Line", "LineUp", "OptUp", "OptN", "OptPick", "HailUp", "Idle")}
        words = {"Where": g.uv(1), "Art": g.uv(2), "WordsTex": g.texture("WordsTex", "T_QuestWords"),
                 **g.values("Line", "LineBy", "LineRows", "LineTime", "LineLong", *("Opt%d" % (k + 1) for k in range(quest.MOST)), "OptPick", "Hail", "Pad", "LineWait")}
        s.finish(slips, g.custom("Slip of the story", s.shader("QuestSlipColor.hlsl"), words, 5), s.psyche_home_setup.held_up(g, "Slips of the story", s.shader("QuestSlipOffset.hlsl"), place),
                 g.custom("Torn", s.shader("QuestSlipMask.hlsl"), {"Where": g.uv(1), "Art": g.uv(2), **g.values("Line")}, 5, 1))

    for name, kind, middle in INFO["models"]:
        plain = name.split("_")[0]
        numbers, vectors = {}, {"Middle": middle}
        for key, value in INFO["looks"].get(plain[:-3] if kind.endswith("Ink") else plain, {}).items():
            if isinstance(value, list):
                vectors[key] = value
            else:
                numbers[key] = INFO["drives"].index(value) if isinstance(value, str) else value
        if kind.startswith("QuestMan"):
            numbers, vectors = {"Who": 1.0 if plain.startswith("Friend") else 0.0}, {}
        s.attempt("MI_" + name, s.make_instance, name, parents[kind], numbers, vectors)


def put_what_is_missing(labels):
    """Takes away models that have been made again under a new name, and tells the others what they need to know."""
    now = {m.name for path in s.model_files() for m in s.models_in(path)}
    kinds = ("Quest", "CollisionQuest", "Morrow", "Friend")
    for actor in s.actors().get_all_level_actors():
        label = str(actor.get_actor_label())
        if actor.get_class().get_name() != "StaticMeshActor" or not label.startswith(kinds):
            continue
        if label not in now:
            s.actors().destroy_actor(actor)
            s.note(True, "took the old %s out of the map" % label)
        elif label not in labels:
            if label.startswith("CollisionQuest"):
                # It only stops her while she is in the dimension. psyche_quest.py sees to that.
                actor.set_editor_property("tags", ["QuestSolid"])
                actor.set_actor_enable_collision(False)
            elif label.startswith(("Morrow", "Friend")):
                # People stay in the middle of the map, and their material carries them wherever they are.
                actor.static_mesh_component.set_editor_property("bounds_scale", 220.0)
            elif label.startswith("QuestSlips"):
                actor.static_mesh_component.set_editor_property("bounds_scale", 1.0)
    placed = 0
    for k, (name, x, y, z) in enumerate(INFO["ambient"]):
        label = "%s%d" % (name[2:], k + 1)
        if label not in labels:
            s.put_sound(name, x, y, z, label)
            placed += 1
    for name, place in INFO["views"].items():
        if "View" + name not in labels:
            psyche_home_setup.put_view(name, place)
            placed += 1
    return placed
