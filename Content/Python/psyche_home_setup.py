"""The part of the setup that belongs to the cabin, the field journal and the first mushroom.
psyche_setup.py calls it, and its rules hold here too: what exists is left alone, and one failure does not stop the rest.
"""
import unreal

import psyche_blueprint
import psyche_home
import psyche_logic
import psyche_setup as s

THING, MUSHROOM, PROGRESS, LIFE, SPECIES = "BP_InteractiveObject", "BP_MushroomBase", "SG_PlayerProgress", "BP_Home", "BP_MushroomSpecies"
BLUEPRINTS = (THING, MUSHROOM, PROGRESS, LIFE, SPECIES)
LABEL = "Home"      # of BP_Home in the map

# ---------------------------------------------------------------- materials


def offset_of(g, hull):
    shown = g.custom("Is it there", "return ShowsShelf > 0.5 ? Shelf1 : Taken;", {"ShowsShelf": g.scalar("ShowsShelf", 0), **g.values("Shelf1", "Taken")}, 1, 1)
    grey = unreal.LinearColor(0.0, 0.0, 0.0, 0.0)
    inputs = {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Normal": g.simple(unreal.MaterialExpressionPreSkinnedNormal),
        "Part": g.custom("Part", "return UV3.y;", {"UV3": g.uv(3)}, 1, 1), "Line": g.custom("Line", "return UV4.x;", {"UV4": g.uv(4)}, 1, 1),
        "Kind": g.scalar("Kind", 0), "Pivot": g.vector("Pivot", grey), "Facing": g.vector("Facing", grey), "HullWidth": g.scalar("HullWidth", hull), "Shown": shown,
        **g.values("DoorOpen", "Rock", "HomeTime", "Clock", "Fire", "Inside", "Eaten", "Undulate", "Stretch", "CameraPos"),
    }
    return g.custom("Home moves", s.shader("HomeOffset.hlsl"), inputs)


def mask_of(g):
    return g.custom("Makes room for the camera", s.shader("HomeMask.hlsl"), {
        "CamRel": g.camera_relative(True), "UV0": g.uv(0), "Normal": g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedNormal)), "HatchTex": g.texture("HatchTex", "T_InkWood"),
        "Hide": g.scalar("Hide", 0), "OneSided": g.scalar("OneSided", 0), "Opening": g.scalar("Opening", 0), **g.values("PlayerPos", "CameraPos", "Inside")}, 5, 1)


def in_view(g, title, file):
    """For things that are held in front of the camera: a place as the camera sees it becomes one in the world."""
    seen = g.custom(title, s.shader(file), {
        "Pos": g.simple(unreal.MaterialExpressionPreSkinnedPosition), "Where": g.uv(1),
        **g.values(*(("BookUp", "BookOpen", "Turn", "Zoom", "ZoomX", "ZoomY", "CursorX", "CursorY", "Marked", "Hover", "Stage1", "Clock") if file.startswith("Journal") else ("TagUp", "ThoughtUp", "Clock")))})
    turned = g.node(unreal.MaterialExpressionTransform, 3, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_VIEW,
                    transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    g.link(seen, "", turned, "")
    return g.custom("From where it rests", "return Seen - CamRel;", {"Seen": turned, "CamRel": g.camera_relative(False)}, 4)


def masked(material):
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)


def make_materials(books, look):
    paint, g = s.new_material("M_PsycheHome", books, True)
    if g:
        masked(paint)
        rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
        inputs = {
            "UV0": g.uv(0), "UV1": g.uv(1), "UV2": g.uv(2), "UV3": g.uv(3), "VColor": g.tint(), "VAlpha": g.aux(), "RestPos": rest, "FogDepth": s.fog_depth(g, rest),
            "LightTex": g.texture("LightTex", "T_HomeLight"), "ArtTex": g.texture("ArtTex", "T_HomeArt"), "HatchTex": g.texture("HatchTex", "T_InkWood"),
            "HatchTile": g.scalar("HatchTile", 1), "InkAmount": g.scalar("InkAmount", 0.75), "Dapple": g.scalar("Dapple", 0.35),
            **g.values("SunDir", "SunTint", "ShadeTint", "FogColor", "FogDist", "Palette", "Clock", "HomeTime", "Fire"),
        }
        s.finish(paint, g.custom("Home colour", s.shader("HomeColor.hlsl"), inputs, 5), offset_of(g, 0), mask_of(g))

    ink, g = s.new_material("M_PsycheHomeInk", books, False)
    if g:
        masked(ink)
        rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
        inputs = {"InkColor": g.vector("InkColor", s.linear(look["ink"]["a"])), "InkColorOther": g.vector("InkColorOther", s.linear(look["ink"]["b"])), "FogDepth": s.fog_depth(g, rest),
                  **g.values("Palette", "FogColor", "FogDist")}
        s.finish(ink, g.custom("Home ink", s.shader("HomeInkColor.hlsl"), inputs, 5), offset_of(g, 1), mask_of(g))

    ray, g = s.new_material("M_PsycheHomeRay", books, True)
    if g:
        ray.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
        inputs = {"CamRel": g.camera_relative(True), "UV2": g.uv(2), "RestPos": g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition)),
                  "Normal": g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedNormal)), **g.values("Clock", "Inside", "Palette")}
        s.finish(ray, g.custom("Sunbeams", s.shader("HomeRayColor.hlsl"), inputs, 5))

    journal, g = s.new_material("M_PsycheJournal", books, True)
    if g:
        rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
        inputs = {
            "UV0": g.uv(0), "Where": g.uv(1), "Art": g.uv(2), "Look": g.uv(3), "VColor": g.tint(), "Along": g.custom("Across the book", "return RestPos.x / 20.0;", {"RestPos": rest}, 4, 1),
            "HatchTex": g.texture("HatchTex", "T_InkCloth"), "PagesA": g.texture("PagesA", "T_JournalA"), "PagesB": g.texture("PagesB", "T_JournalB"), "MapTex": g.texture("MapTex", "T_JournalMap"),
            "ArtTex": g.texture("ArtTex", "T_HomeArt"), "WordsTex": g.texture("WordsTex", "T_Words"), "PageBlur": g.scalar("PageBlur", 0.5),
            **g.values("PageFrom", "PageTo", "Turn", "Stage1", "Choice1", "MapSeen", "Marked", "Hover", "SunTint"),
        }
        s.finish(journal, g.custom("Journal colour", s.shader("JournalColor.hlsl"), inputs, 5), in_view(g, "Journal in her hands", "JournalOffset.hlsl"))

    slips, g = s.new_material("M_PsycheSlips", books, True)
    if g:
        masked(slips)
        inputs = {"Where": g.uv(1), "Art": g.uv(2), "WordsTex": g.texture("WordsTex", "T_Words"), **g.values("Tag", "Thought")}
        s.finish(slips, g.custom("Slip colour", s.shader("SlipColor.hlsl"), inputs, 5), in_view(g, "Slips of paper", "SlipOffset.hlsl"), g.custom("Slip shape", s.shader("SlipMask.hlsl"), inputs, 5, 1))

    for name, kind in s.HOME["models"]:
        values = s.HOME["looks"].get(name[:-3] if kind == "HomeInk" else name, {})
        numbers = {k: v for k, v in values.items() if not isinstance(v, list)}
        if kind == "HomeInk":
            numbers["OneSided"] = 0
        s.attempt("MI_" + name, s.make_instance, name, ink if kind == "HomeInk" else paint, numbers, {k: v for k, v in values.items() if isinstance(v, list)})


# ---------------------------------------------------------------- Blueprints


def make_progress():
    """What is kept on disk: one number for every name in psyche_home.PROGRESS. New names are added to an old one."""
    lib = unreal.BlueprintEditorLibrary
    bp, new = s.new_blueprint(PROGRESS, unreal.SaveGame)
    if new:
        for name in psyche_home.PROGRESS:
            if not lib.add_member_variable(bp, name, lib.get_basic_type_by_name("double")):
                raise RuntimeError("%s does not take the number %s" % (PROGRESS, name))
        psyche_blueprint.compile_it(bp)
        s.keep(bp)
        s.note(True, "made " + PROGRESS)


def make_home():
    """Life at home as nodes. Without it the editor script does the same while you play in the editor."""
    bp, new = s.new_blueprint(LIFE, unreal.Actor)
    if not new:
        return
    try:
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        nodes, skipped = psyche_blueprint.draw_home(bp, s.asset_paths(), s.HOME, s.WORDS)
        s.keep(bp)
        s.note(True, "made %s with %d nodes" % (LIFE, nodes))
        for text in skipped:
            s.note(False, "%s goes without %s" % (LIFE, text))
    except Exception:
        s.note(False, "the nodes of %s could not all be made. Playing in the editor still works, the editor script takes over:\n%s" % (LIFE, s.traceback.format_exc()))
        s.EAL.delete_asset(s.BLUEPRINTS + "/" + LIFE)


FIELDS = {"SpecimenNumber": ("int", "number"), "CommonName": ("string", "name"), "ScientificName": ("string", "science"), "Location": ("string", "found"), "Habitat": ("string", "habitat"),
          "Characteristics": ("string", "traits"), "DateDiscovered": ("string", "date"), "DimensionName": ("string", "dimension"), "AlteredLaw": ("string", "law"), "Inhabitants": ("string", "inhabitants"),
          "Event": ("string", "event"), "Souvenir": ("string", "souvenir")}


def make_species():
    """The places to use things, the mushrooms and their definitions, as Blueprints and data assets to build on. The game
    itself gets by without them, so a failure here is only written down."""
    try:
        make_definitions()
    except Exception:
        s.note(True, "some of the Blueprints and data assets to build on could not be made. The game does not need them:\n" + s.traceback.format_exc())


def make_definitions():
    lib = unreal.BlueprintEditorLibrary
    for name in (THING, MUSHROOM):
        bp, new = s.new_blueprint(name, unreal.TargetPoint)
        if new:
            if name == MUSHROOM:
                lib.add_member_variable(bp, "Species", lib.get_basic_type_by_name("name"))
            lib.compile_blueprint(bp)
            s.keep(bp)
            s.note(True, "made " + name)
    kind, new = s.new_blueprint(SPECIES, unreal.PrimaryDataAsset)
    if new:
        for name, (basic, _) in FIELDS.items():
            lib.add_member_variable(kind, name, lib.get_basic_type_by_name(basic))
        lib.compile_blueprint(kind)
        s.keep(kind)
        s.note(True, "made " + SPECIES)
    for entry in s.json.loads(s.read("Journal", "species.json")):
        name = "DA_" + entry["name"].replace(" ", "")
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("data_asset_class", s.class_of(SPECIES))
        asset, new = s.create(name, s.ROOT + "/Mushrooms", s.class_of(SPECIES), factory)
        if new:
            if not asset:
                raise RuntimeError("could not make " + name)
            for field, (_, key) in FIELDS.items():
                asset.set_editor_property(field, entry[key])
            s.keep(asset)
            s.note(True, "made " + name)


# ---------------------------------------------------------------- the map


def class_or(name, plain):
    return s.class_of(name) if s.exists(name) else plain


def tagged(actor, *tags):
    actor.set_editor_property("tags", list(tags))
    return actor


def put_view(name, place):
    x, y, z, pitch, yaw = place
    actor = s.actors().spawn_actor_from_class(unreal.CameraActor, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
    if not actor:
        raise RuntimeError("could not place the camera " + name)
    actor.set_actor_label("View" + name)
    actor.set_folder_path("Home/Cameras")
    tagged(actor, "View" + name)
    lens = actor.get_editor_property("camera_component")
    lens.set_editor_property("constrain_aspect_ratio", False)
    lens.set_editor_property("field_of_view", 80.0 if name in ("Desk", "Mushroom") else 68.0)


def put_what_is_missing(labels):
    """Places what is not in the map yet. Returns how many things that were."""
    jobs, z = {}, s.HOME["site"]["at"][2]
    for name, (x, y) in s.HOME["things"].items():
        jobs["Use" + name] = lambda label, name=name, x=x, y=y: tagged(s.put(class_or(THING, unreal.TargetPoint), label, "Home/Things", x, y, z + psyche_logic.FEET), "Interactable", name)
    for name, place in s.HOME["views"].items():
        jobs["View" + name] = lambda label, name=name, place=place: put_view(name, place)
    fx, fy, fz = s.HOME["first"]
    jobs["MushroomFirst"] = lambda label: tagged(s.put(class_or(MUSHROOM, unreal.TargetPoint), label, "Mushrooms", fx, fy, fz + psyche_logic.FEET), s.asset_paths()["tag"])
    for name, depth in (("Middle", psyche_logic.MIDDLE), ("Other", psyche_logic.OTHER)):
        jobs["CollisionGroundHome" + name] = lambda label, depth=depth: put_floor(label, depth)
    for name, place in s.HOME["sounds"].items():
        jobs[name[2:]] = lambda label, name=name, place=place: s.put_sound(name, *place)
    if s.exists(LIFE):
        jobs[LABEL] = lambda label: s.put(s.class_of(LIFE), label, "Home")
    placed = 0
    for label, job in jobs.items():
        if label not in labels:
            s.attempt("Placing " + label, job, label)
            placed += 1
    return placed


def put_floor(label, depth):
    """The floor of the house in the unseen copies of the ground, so that it stays where it is while the forest changes."""
    actor = s.put(unreal.StaticMeshActor, label, "Unseen", z=-depth)
    part = actor.static_mesh_component
    part.set_static_mesh(unreal.load_asset(s.MODELS + "/SM_CollisionGroundHome"))
    part.set_collision_profile_name("BlockAll")
    actor.set_actor_hidden_in_game(True)
    part.set_editor_property("visible", False)
