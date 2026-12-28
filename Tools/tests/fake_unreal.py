"""A stand-in for the parts of Unreal's Python module that the setup uses, strict where it matters:
Blueprint nodes only exist for the functions listed here, with exactly these pins, and connections only
work between pins that fit. The graph that comes out can be run (see test_blueprint.py)."""
import os
import re
import sys
import types
import weakref

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
N, B, V, R, C, O, K, S = "number", "bool", "vector", "rotator", "color", "object", "key", "name"

# function -> (inputs with their types, outputs with their types, has execution pins). Names as in Unreal's own headers.
FUNCTIONS = {}


def fn(name, inputs, outputs, runs=False):
    FUNCTIONS[name] = (inputs, outputs, runs)


for op in ("Add", "Subtract", "Multiply", "Divide"):
    fn("KismetMathLibrary.%s_DoubleDouble" % op, {"A": N, "B": N}, {"ReturnValue": N})
for op in ("Greater", "GreaterEqual", "Less"):
    fn("KismetMathLibrary.%s_DoubleDouble" % op, {"A": N, "B": N}, {"ReturnValue": B})
for op in ("FMin", "FMax"):
    fn("KismetMathLibrary." + op, {"A": N, "B": N}, {"ReturnValue": N})
for op in ("BooleanAND", "BooleanOR"):
    fn("KismetMathLibrary." + op, {"A": B, "B": B}, {"ReturnValue": B})
for op in ("Sin", "Cos", "Sqrt", "Abs"):
    fn("KismetMathLibrary." + op, {"A": N}, {"ReturnValue": N})
fn("KismetMathLibrary.FFloor", {"A": N}, {"ReturnValue": "int"})
fn("KismetMathLibrary.Conv_IntToDouble", {"InInt": "int"}, {"ReturnValue": N})
fn("KismetMathLibrary.FClamp", {"Value": N, "Min": N, "Max": N}, {"ReturnValue": N})
fn("KismetMathLibrary.Lerp", {"A": N, "B": N, "Alpha": N}, {"ReturnValue": N})
fn("KismetMathLibrary.MapRangeClamped", {"Value": N, "InRangeA": N, "InRangeB": N, "OutRangeA": N, "OutRangeB": N}, {"ReturnValue": N})
fn("KismetMathLibrary.FInterpTo", {"Current": N, "Target": N, "DeltaTime": N, "InterpSpeed": N}, {"ReturnValue": N})
fn("KismetMathLibrary.SelectFloat", {"A": N, "B": N, "bPickA": B}, {"ReturnValue": N})
fn("KismetMathLibrary.MakeColor", {"R": N, "G": N, "B": N, "A": N}, {"ReturnValue": C})
fn("KismetMathLibrary.BreakColor", {"InColor": C}, {"R": N, "G": N, "B": N, "A": N})
fn("KismetMathLibrary.MakeVector", {"X": N, "Y": N, "Z": N}, {"ReturnValue": V})
fn("KismetMathLibrary.BreakVector", {"InVec": V}, {"X": N, "Y": N, "Z": N})
fn("KismetMathLibrary.MakeRotator", {"Roll": N, "Pitch": N, "Yaw": N}, {"ReturnValue": R})
fn("KismetMathLibrary.BreakRotator", {"InRot": R}, {"Roll": N, "Pitch": N, "Yaw": N})
fn("KismetMathLibrary.GetForwardVector", {"InRot": R}, {"ReturnValue": V})
fn("KismetMathLibrary.GetRightVector", {"InRot": R}, {"ReturnValue": V})
fn("KismetMathLibrary.VSizeXY", {"A": V}, {"ReturnValue": N})
fn("KismetMaterialLibrary.GetScalarParameterValue", {"Collection": O, "ParameterName": S}, {"ReturnValue": N}, True)
fn("KismetMaterialLibrary.SetScalarParameterValue", {"Collection": O, "ParameterName": S, "ParameterValue": N}, {}, True)
fn("KismetMaterialLibrary.GetVectorParameterValue", {"Collection": O, "ParameterName": S}, {"ReturnValue": C}, True)
fn("KismetMaterialLibrary.SetVectorParameterValue", {"Collection": O, "ParameterName": S, "ParameterValue": C}, {}, True)
fn("GameplayStatics.GetWorldDeltaSeconds", {}, {"ReturnValue": N})
fn("GameplayStatics.GetPlayerController", {"PlayerIndex": "int"}, {"ReturnValue": O})
fn("GameplayStatics.GetPlayerCameraManager", {"PlayerIndex": "int"}, {"ReturnValue": O})
fn("GameplayStatics.GetAllActorsWithTag", {"Tag": S}, {"OutActors": "actors"}, True)
fn("GameplayStatics.FindNearestActor", {"Origin": V, "ActorsToCheck": "actors"}, {"ReturnValue": O, "Distance": N})
fn("GameplayStatics.PlaySoundAtLocation", {"Sound": O, "Location": V, "VolumeMultiplier": N, "PitchMultiplier": N}, {}, True)
fn("GameplayStatics.PushSoundMixModifier", {"InSoundMixModifier": O}, {}, True)
fn("GameplayStatics.SetSoundMixClassOverride", {"InSoundMixModifier": O, "InSoundClass": O, "Volume": N, "Pitch": N, "FadeInTime": N}, {}, True)
fn("GameplayStatics.OpenLevel", {"LevelName": S}, {}, True)
fn("GameplayStatics.BreakHitResult", {"Hit": "hit"}, {"ImpactPoint": V, "ImpactNormal": V, "Distance": N})
fn("KismetSystemLibrary.LineTraceSingle", {"Start": V, "End": V, "bTraceComplex": B}, {"OutHit": "hit", "ReturnValue": B}, True)
fn("KismetSystemLibrary.SphereTraceSingle", {"Start": V, "End": V, "Radius": N, "bTraceComplex": B}, {"OutHit": "hit", "ReturnValue": B}, True)
fn("KismetSystemLibrary.SphereTraceSingleByProfile", {"Start": V, "End": V, "Radius": N, "ProfileName": S, "bTraceComplex": B}, {"OutHit": "hit", "ReturnValue": B}, True)
fn("SceneComponent.K2_SetRelativeLocation", {"self": O, "NewLocation": V, "bSweep": B, "bTeleport": B}, {"SweepHitResult": "hit"}, True)
fn("CameraComponent.SetFieldOfView", {"self": O, "InFieldOfView": N}, {}, True)
fn("Actor.K2_GetActorRotation", {"self": O}, {"ReturnValue": R})
fn("KismetMathLibrary.NormalizedDeltaRotator", {"A": R, "B": R}, {"ReturnValue": R})
fn("Actor.K2_GetActorLocation", {"self": O}, {"ReturnValue": V})
fn("Actor.GetVelocity", {"self": O}, {"ReturnValue": V})
fn("Pawn.GetControlRotation", {"self": O}, {"ReturnValue": R})
fn("Pawn.AddMovementInput", {"self": O, "WorldDirection": V, "ScaleValue": N}, {}, True)
fn("Pawn.AddControllerYawInput", {"self": O, "Val": N}, {}, True)
fn("Pawn.AddControllerPitchInput", {"self": O, "Val": N}, {}, True)
fn("Character.CanJump", {"self": O}, {"ReturnValue": B})
fn("Character.Jump", {"self": O}, {}, True)
fn("Character.StopJumping", {"self": O}, {}, True)
fn("PlayerController.IsInputKeyDown", {"self": O, "Key": K}, {"ReturnValue": B})
fn("PlayerController.WasInputKeyJustPressed", {"self": O, "Key": K}, {"ReturnValue": B})
fn("PlayerController.GetInputMouseDelta", {"self": O}, {"DeltaX": N, "DeltaY": N})
fn("PlayerController.GetInputAnalogStickState", {"self": O, "WhichStick": "stick"}, {"StickX": N, "StickY": N})
fn("PlayerCameraManager.GetCameraLocation", {"self": O}, {"ReturnValue": V})
fn("SceneComponent.K2_SetWorldLocation", {"self": O, "NewLocation": V}, {}, True)
fn("GameplayStatics.GetPlayerPawn", {"PlayerIndex": "int"}, {"ReturnValue": O})
fn("KismetMathLibrary.FindLookAtRotation", {"Start": V, "Target": V}, {"ReturnValue": R})
fn("Actor.ActorHasTag", {"self": O, "Tag": S}, {"ReturnValue": B})
fn("Actor.K2_SetActorLocationAndRotation", {"self": O, "NewLocation": V, "NewRotation": R, "bSweep": B, "bTeleport": B}, {"SweepHitResult": "hit", "ReturnValue": B}, True)
fn("Actor.K2_SetActorRotation", {"self": O, "NewRotation": R, "bTeleportPhysics": B}, {"ReturnValue": B}, True)
fn("Actor.SetActorEnableCollision", {"self": O, "bNewActorEnableCollision": B}, {}, True)
fn("Controller.SetControlRotation", {"self": O, "NewRotation": R}, {}, True)
fn("PlayerController.SetViewTargetWithBlend", {"self": O, "NewViewTarget": O, "BlendTime": N, "BlendFunc": "blend", "BlendExp": N, "bLockOutgoing": B}, {}, True)
fn("PlayerCameraManager.SetManualCameraFade", {"self": O, "InFadeAmount": N, "Color": C, "bInFadeAudio": B}, {}, True)
fn("GameplayStatics.DoesSaveGameExist", {"SlotName": "string", "UserIndex": "int"}, {"ReturnValue": B}, True)
fn("GameplayStatics.LoadGameFromSlot", {"SlotName": "string", "UserIndex": "int"}, {"ReturnValue": O}, True)
fn("GameplayStatics.CreateSaveGameObject", {"SaveGameClass": "class"}, {"ReturnValue": O}, True)
fn("GameplayStatics.SaveGameToSlot", {"SaveGameObject": O, "SlotName": "string", "UserIndex": "int"}, {"ReturnValue": B}, True)
fn("KismetStringLibrary.GetSubstring", {"SourceString": "string", "StartIndex": "int", "Length": "int"}, {"ReturnValue": "string"})
fn("KismetStringLibrary.TrimTrailing", {"SourceString": "string"}, {"ReturnValue": "string"})
fn("KismetStringLibrary.Conv_StringToName", {"InString": "string"}, {"ReturnValue": S})
fn("KismetStringLibrary.Conv_StringToDouble", {"InString": "string"}, {"ReturnValue": N})
fn("self.Boom", {}, {"Boom": O})
fn("self.Camera", {}, {"Camera": O})
fn("branch", {"Condition": B}, {}, True)
KEYS = {"W", "A", "S", "D", "E", "R", "F", "J", "Q", "One", "Two", "Three", "Four", "Five", "End", "Delete", "LeftControl", "Escape", "M", "RightMouseButton", "Gamepad_LeftTrigger", "Gamepad_RightTrigger", "Up", "Down", "Left", "Right", "LeftShift", "SpaceBar", "LeftMouseButton",
        "MouseScrollUp", "MouseScrollDown", "Gamepad_LeftThumbstick", "Gamepad_FaceButton_Bottom", "Gamepad_FaceButton_Left", "Gamepad_FaceButton_Right", "Gamepad_FaceButton_Top", "Gamepad_Special_Left",
        "Gamepad_Special_Right", "Gamepad_RightShoulder", "Gamepad_LeftShoulder", "Gamepad_DPad_Up", "Gamepad_DPad_Down", "Enter", "PageUp", "PageDown", "RightControl", "Six", "Seven"}
CAST = {"Object": O}, {"AsSG Player Progress": "progress"}, True


class Node:
    def __init__(self, ref, inputs, outputs, runs):
        self.ref, self.inputs, self.outputs, self.runs = ref, inputs, outputs, runs
        self.values, self.links, self.next = {}, {}, {}

    def __bool__(self):
        return True

    def get_class(self):
        return Obj("Class", {"branch": "K2Node_IfThenElse"}.get(self.ref, "K2Node_CallFunction"))


class Match:
    """One line of Unreal's node list."""

    def __init__(self, palette, reference): self.lines = {"palette_name": palette, "reference": reference, "owner": "", "category": ""}
    def get_editor_property(self, k): return self.lines[k]
    def to_tuple(self): return tuple(self.lines.values())


class Pin:
    """way: in, out, run (execution in) or then (execution out)."""

    def __init__(self, node=None, way="", name=""):
        self.node, self.way, self.name = node, way, name

    def is_valid(self):
        return self.node is not None

    def try_create_connection(self, other):
        if not self.node or not other.node:
            return False
        a, b = (self, other) if self.way in ("out", "then") else (other, self)
        if a.way == "then" and b.way == "run":
            assert a.name not in a.node.next, "an execution pin can only lead to one place: " + a.node.ref
            a.node.next[a.name] = (b.node, b.name)
            return True
        given, wanted = (x.node.outputs if x.way == "out" else x.node.inputs if x.way == "in" else {} for x in (a, b))
        if a.way != "out" or b.way != "in" or (given[a.name] != wanted[b.name] and (given[a.name], wanted[b.name]) != ("progress", O)):
            return False
        b.node.links[b.name] = (a.node, a.name)
        return True

    def set_pin_value(self, text):
        kind = self.node.inputs[self.name]
        assert isinstance(text, str)
        # Sums are flexible nodes in Unreal: they only know their type once something is connected.
        if self.node.ref.endswith("_DoubleDouble") and not self.node.links:
            return False
        try:
            value = {N: float, "int": int}.get(kind, str)(text)
        except ValueError:
            return False
        if kind == K and text not in KEYS:
            return False
        if kind == B:
            value = {"true": True, "false": False}[text]
        if kind in (O, "class") and not text.startswith("/Game/"):
            return False
        self.node.values[self.name] = value
        return True


class BlueprintLibrary:
    # What a real Unreal 5.9 did: "Branch" is no reference, and the search for it also finds "Break Branch".
    branch = "|Utilities|FlowControl|Branch"    # the reference that works, or "" if no reference does
    refuses, can_paste, saving = (), True, True

    def __init__(self, store):
        self.store, self.nodes, self.compiled = store, [], 0

    def make(self, *a):
        self.nodes.append(Node(*a))
        return self.nodes[-1]

    def create_blueprint_asset_with_parent(self, path, parent):
        self.store[path] = bp = Obj("Blueprint", path.rsplit("/", 1)[1])
        bp.__dict__.update(parts=[], variables={}, made_class=type(bp.name + "_C", (Obj,), {"defaults": Defaults(bp)}))
        bp.made_class.get_path_name = classmethod(lambda c: path + "." + c.__name__)
        return bp

    def find_event_graph(self, bp): return bp

    def remove_unused_nodes(self, bp):
        used = {id(source) for n in self.nodes for source, _ in n.links.values()} | {id(n) for m in self.nodes for n, _ in m.next.values()}
        self.nodes[:] = [n for n in self.nodes if n.links or n.next or id(n) in used]

    def find_node_references(self, graph, text):
        return [Match("Break Branch", "BreakBranch"), Match("Branch", self.branch)] if text == "Branch" else []
    def generated_class(self, bp): return bp and bp.made_class
    def get_node_title(self, node): return node.ref

    def create_node_from_reference(self, graph, ref, where):
        if ref == "BreakBranch":
            return self.make("Break Branch", {"Struct": O}, {"Value": N}, False)
        if ref and ref == self.branch:
            return self.make("branch", *FUNCTIONS["branch"])
        # Nodes for the saved game: which spelling works is not known, so the stand-in takes the plainest one.
        if ref == "cast SG_PlayerProgress" and self.saving:
            return self.make(ref, *CAST)
        way = re.match(r"(get|set) SG_PlayerProgress\.(\w+)$", ref or "")
        if way and self.saving and way.group(2) in self.store["/Game/MushroomForest/Blueprints/SG_PlayerProgress"].variables:
            return self.member(*way.groups())
        return self.make(ref, *FUNCTIONS[ref]) if ref in FUNCTIONS and ref != "branch" and ref not in self.refuses else None

    def member(self, way, name):
        if way == "get":
            return self.make("get " + name, {"self": "progress"}, {name: N}, False)
        return self.make("set " + name, {"self": "progress", name: N}, {"Output_Get": N}, True)

    def add_member_variable(self, bp, name, kind):
        bp.__dict__.setdefault("variables", {})[name] = kind
        return True

    def get_basic_type_by_name(self, name):
        assert name in ("int", "int64", "byte", "bool", "real", "float", "double", "name", "string", "text"), name
        return name

    def import_nodes_from_text(self, graph, text):
        assert text.startswith("Begin Object Class=/Script/BlueprintGraph.K2Node_") and text.endswith("End Object\n")
        if not self.can_paste:
            return []
        if "K2Node_IfThenElse" in text:
            return [self.make("branch", *FUNCTIONS["branch"])]
        if "PlayerProgress" in text:
            return []       # Unreal would, but the reference works first, or nothing does
        if "K2Node_VariableGet" in text:
            return [self.make("self.Boom", *FUNCTIONS["self.Boom"])]
        ref = "%s.%s" % re.search(r"Script/Engine\.(\w+)'\",MemberName=\"(\w+)\"", text).groups()
        assert ("bDefaultsToPureFunc=True" in text) != FUNCTIONS[ref][2] or ref.startswith("KismetMaterialLibrary.Get"), ref
        return [self.make(ref, *FUNCTIONS[ref])]

    def add_event_override(self, bp, name, where):
        return self.make("event " + name, {}, {"ReceiveTick": {"DeltaSeconds": N}}[name], False)

    def add_timeline(self, graph, name, where):
        return self.make("timeline", {}, {}, False)

    def find_execute_pin(self, node): return Pin(node, "run", "execute") if node.runs else Pin()
    def find_then_pin(self, node): return Pin(node, "then", "then") if node.runs or node.ref.startswith("event") else Pin()
    def find_else_pin(self, node): return Pin(node, "then", "else")
    def find_self_pin(self, node): return Pin(node, "in", "self") if "self" in node.inputs else Pin()

    def find_input_pin(self, node, name):
        if node.ref == "timeline" and name == "PlayFromStart":
            return Pin(node, "run", name)
        return Pin(node, "in", name) if name in node.inputs else Pin()

    def find_output_pin(self, node, name):
        if node.ref == "timeline" and name in ("Update", "Finished"):
            return Pin(node, "then", name)
        return Pin(node, "out", name) if name in node.outputs else Pin()

    def compile_blueprint(self, bp):
        self.compiled += 1
        return True


class Obj:
    def __init__(self, cls="Obj", name="", **props):
        self.__dict__.update(cls=cls, name=name, props=props, wires={})

    def set_editor_property(self, k, v): self.props[k] = v
    def get_editor_property(self, k): return self.props.setdefault(k, [] if k in ("scalar_parameters", "vector_parameters") else Obj(k))
    def get_name(self): return self.name
    def __getattr__(self, n): return lambda *a, **k: Obj(n)


class Defaults(Obj):
    """The class defaults of a Blueprint. A variable that somebody added has to be there before it can be read."""

    def __init__(self, bp):
        super().__init__("Defaults")
        self.__dict__["bp"] = bp

    def get_editor_property(self, k):
        if k[0].isupper() and k not in self.bp.variables:
            raise Exception("Failed to find property '%s'" % k)
        return super().get_editor_property(k)


class Vec:
    def __init__(self, x=0.0, y=0.0, z=0.0): self.x, self.y, self.z = float(x), float(y), float(z)
    def __add__(self, o): return Vec(self.x + o.x, self.y + o.y, self.z + o.z)
    def __sub__(self, o): return Vec(self.x - o.x, self.y - o.y, self.z - o.z)
    def dot(self, o): return self.x * o.x + self.y * o.y + self.z * o.z
    def cross(self, o): return Vec(self.y * o.z - self.z * o.y, self.z * o.x - self.x * o.z, self.x * o.y - self.y * o.x)


class Enum:
    def __getattr__(self, n): return n


class Module(types.ModuleType):
    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        if n.startswith("MaterialExpression"):
            return type(n, (), {})
        if n.endswith(("Trace", "Settings", "Model", "Property", "Offsets", "OutputType", "SamplerType", "MsgType", "ReturnType", "Mode", "Flag", "Address", "Source", "Transform", "Method", "Query", "Stick", "Filter", "BlendMode", "Function")) and n != "Transform":
            return Enum()
        return type(n, (Obj,), {"__init__": lambda self, *a, **k: Obj.__init__(self, n)})


class Level:
    """The open level, and everything Python was ever given of it. Unreal stops the editor ("World Memory Leaks")
    when a level is closed while somebody still holds a part of it."""

    def __init__(self):
        self.path, self.handed_out, self.actors, self.rules, self.saved = "/Temp/Untitled_1", [], [], None, None
        self.made_by = {}

    def hand_out(self, thing):
        self.handed_out.append(weakref.ref(thing))
        return thing

    def held(self):
        return sorted({t().cls for t in self.handed_out if t() is not None})

    def leave(self, path, actors=(), rules=None):
        assert not self.held(), "World Memory Leaks: Python still holds %s" % self.held()
        self.path, self.handed_out, self.actors, self.rules = path, [], list(actors), rules

    def save(self):
        self.saved = ([dict(a) for a in self.actors], self.rules)


class Actor:
    """What Python holds of an actor: a wrapper around the engine's own record."""

    def __init__(self, level, record): self.level, self.record, self.cls = level, record, record["kind"]
    def get_class(self): return Obj("Class", self.record["kind"])
    def get_actor_label(self): return self.record["label"]
    def set_actor_label(self, label): self.record["label"] = label
    def set_editor_property(self, k, v): self.record[k] = v
    def get_actor_location(self): return self.record["where"]

    def set_actor_location_and_rotation(self, where, turn, sweep, teleport):
        self.record["where"] = where
        return True

    def get_editor_property(self, k):
        return self.level.hand_out(Obj(k)) if k == "audio_component" else self.record.setdefault(k, Obj(k))

    @property
    def static_mesh_component(self): return self.level.hand_out(Obj("StaticMeshComponent"))
    def __getattr__(self, n): return lambda *a, **k: None


def install(saved):
    """Puts the stand-in where `import unreal` finds it. Returns what the setup made."""
    u, store, customs, notes, placed, made = Module("unreal"), {}, [], [], [], {}
    disk, callbacks, level = set(), {}, Level()

    class Mel:
        def create_material_expression(self, m, cls, x=0, y=0):
            o = Obj(cls.__name__)
            if o.cls == "MaterialExpressionCustom":
                customs.append((m, o))
            return o

        def connect_material_expressions(self, a, out, b, pin):
            assert isinstance(a, Obj) and isinstance(b, Obj)
            if b.cls == "MaterialExpressionCustom":
                assert pin in [i.props["input_name"] for i in b.props["inputs"]], pin
            b.wires[pin] = (a, out)
            return True

        def connect_material_property(self, a, out, prop): return isinstance(a, Obj)
        def recompile_material(self, m): return []
        def __getattr__(self, n): return lambda *a, **k: True

    class Eal:
        import_nodes_from_text = staticmethod(lambda graph, text: u.BlueprintEditorLibrary.import_nodes_from_text(graph, text))
        does_asset_exist = staticmethod(lambda p: p in store)
        delete_asset = staticmethod(lambda p: (disk.discard(p), store.pop(p, None)))

        @staticmethod
        def save_loaded_asset(asset, only_if_is_dirty=True):
            disk.update(p for p, a in store.items() if a is asset)
            return asset is not None

    class Tools:
        def create_asset(self, name, folder, cls, factory):
            assert factory is not None, name
            store[folder + "/" + name] = Obj(cls.__name__, name)
            level.made_by[folder + "/" + name] = factory
            return store[folder + "/" + name]

        def import_asset_tasks(self, tasks):
            for t in tasks:
                assert os.path.isfile(t.props["filename"]), t.props["filename"]
                store[t.props["destination_path"] + "/" + t.props["destination_name"]] = Obj("Import", t.props["destination_name"])

    class Slow:
        done = 0.0

        def __init__(self, total, text): self.total = total
        def __enter__(self): return self

        def __exit__(self, *a):
            assert self.done <= self.total, "the progress bar runs over: %s of %s" % (self.done, self.total)
            return False

        def make_dialog(self, c): pass
        def enter_progress_frame(self, n, text=""): self.done += n

    class Edits:
        @staticmethod
        def append_buffers_to_mesh(shape, buffers, material):
            p = buffers.props
            n = len(p["vertices"])
            assert all(len(v) == n for k, v in p.items() if k != "triangles"), "every list needs one entry per vertex"
            assert all(0 <= i < n for t in p["triangles"][::97] for i in (t.x, t.y, t.z))
            # Unreal leaves out every triangle that has two corners in one place.
            v = [(round(c.x, 4), round(c.y, 4), round(c.z, 4)) for c in p["vertices"]]
            whole = sum(len({v[t.x], v[t.y], v[t.z]}) == 3 for t in p["triangles"])
            shape.props["mesh"] = (n, whole, sum(k.startswith("uv") for k in p))

    class Assets:
        @staticmethod
        def create_new_static_mesh_asset_from_mesh(shape, path, options):
            name = path.rsplit("/", 1)[1]
            made[name] = shape.props["mesh"]
            store[path] = Obj("StaticMesh", name)
            store[path].__dict__["get_num_triangles"] = lambda lod: made[name][1]

    class Actors:
        def spawn_actor_from_class(self, cls, where, turn):
            assert cls, "nothing to place"
            level.actors.append({"kind": cls.__name__, "label": "", "where": where})
            placed.append((cls.__name__, where))
            return level.hand_out(Actor(level, level.actors[-1]))

        def set_selected_level_actors(self, chosen): return None
        def get_all_level_actors(self): return [level.hand_out(Actor(level, r)) for r in [{"kind": "WorldSettings", "label": "WorldSettings"}] + level.actors]
        def destroy_actor(self, actor): level.actors[:] = [r for r in level.actors if r is not actor.record]

    class Levels:
        def new_level(self, path): raise AssertionError("this closes a level")

        def load_level(self, path):
            level.leave(path + ".Forest", *level.saved)
            return True

        def save_current_level(self):
            assert level.path.startswith("/Game/")
            level.save()
            return True

        def editor_request_begin_play(self): notes.append("PLAY")

    class Editor:
        def get_editor_world(self):
            w = Obj("World")
            w.__dict__["get_path_name"] = lambda: level.path
            w.__dict__["get_world_settings"] = lambda: types.SimpleNamespace(
                get_editor_property=lambda k: level.rules, set_editor_property=lambda k, v: setattr(level, "rules", v))
            return level.hand_out(w)

        def set_level_viewport_camera_info(self, where, turn): return None
        def get_game_world(self): return None

    class LoadingAndSaving:
        @staticmethod
        def new_blank_map(save_existing_map):
            level.leave("/Temp/Untitled_2")

        @staticmethod
        def save_map(w, path):
            assert w.cls == "World" and path.startswith("/Game/")
            level.path = path + "." + path.rsplit("/", 1)[1]
            open(setup().MAP_FILE, "w").close()
            level.save()
            return True

    def setup():
        return sys.modules["psyche_setup"]

    class Subobjects:
        def k2_gather_subobject_data_for_blueprint(self, bp): return [u.Object(), u.CapsuleComponent()] + bp.parts

        def add_new_subobject(self, params):
            part = params.props["new_class"]()
            params.props["blueprint_context"].parts.append(part)
            return part, ""

        def rename_subobject(self, handle, name): return True

    class SubobjectLibrary:
        get_data = staticmethod(lambda h: h)
        get_object_for_blueprint = staticmethod(lambda d, bp: d)
        get_associated_object = staticmethod(lambda d: d)

    class Meshes:
        def get_lod_build_settings(self, mesh, lod): return Obj("settings", generate_lightmap_u_vs=False, recompute_normals=False)
        def set_lod_build_settings(self, mesh, lod, settings): mesh.props["full"] = settings.props["use_full_precision_u_vs"]
        def get_num_uv_channels(self, mesh, lod): return made[mesh.name][2]

    u.Vector, u.IntVector = Vec, type("IntVector", (), {"__init__": lambda s, x, y, z: s.__dict__.update(x=x, y=y, z=z)})
    u.Vector2D = lambda x, y: types.SimpleNamespace(x=x, y=y)
    u.LinearColor = lambda r=0, g=0, b=0, a=1: (r, g, b, a)
    u.IntPoint, u.Text, u.Name = lambda x, y: (x, y), str, str
    u.CustomInput = lambda: Obj("CustomInput")
    u.CapsuleComponent = type("CapsuleComponent", (Obj,), {"__init__": lambda s: Obj.__init__(s, "Capsule")})
    u.Paths = type("P", (), {"project_dir": staticmethod(lambda: ROOT), "convert_relative_path_to_full": staticmethod(os.path.abspath)})
    u.MaterialEditingLibrary, u.EditorAssetLibrary, u.ScopedSlowTask, u.GeometryScript_MeshEdits, u.GeometryScript_NewAssetUtils = Mel(), Eal(), Slow, Edits, Assets
    u.BlueprintEditorLibrary = BlueprintLibrary(store)
    u.GeometryScript_Primitives = type("G", (), {"append_box": staticmethod(lambda *a: None)})
    u.GeometryScript_MeshQueries = type("Q", (), {"get_triangle_positions": staticmethod(lambda m, i: (True, Vec(1, 1, 1), Vec(1, -1, 1), Vec(-1, 1, 1)))})
    u.SubobjectDataBlueprintFunctionLibrary = SubobjectLibrary
    u.AssetToolsHelpers = type("A", (), {"get_asset_tools": staticmethod(Tools)})
    u.new_object = lambda cls: cls()
    u.load_asset = lambda p: store.get(p)
    u.load_object = lambda o, p: store.get(p.split(".")[0])
    u.get_default_object = lambda c: c.defaults
    u.get_engine_subsystem = lambda c: Subobjects()
    subsystems = {"EditorActorSubsystem": Actors, "LevelEditorSubsystem": Levels, "UnrealEditorSubsystem": Editor, "StaticMeshEditorSubsystem": Meshes}
    u.get_editor_subsystem = lambda c: subsystems.get(c.__name__, lambda: Obj("Subsystem"))()
    u.log = u.log_warning = u.log_error = notes.append
    u.SystemLibrary = type("S", (), {"get_engine_version": staticmethod(lambda: "test"), "get_command_line": staticmethod(lambda: ""), "collect_garbage": staticmethod(lambda: None)})
    u.EditorDialog = type("D", (), {"show_message": staticmethod(lambda *a: notes.append("DIALOG " + a[1]) or ("YES" if a[2] == "YES_NO" else "OK"))})
    u.Character = type("Character", (Obj,), {})
    u.HUD = type("HUD", (Obj,), {"static_class": classmethod(lambda c: c), "get_path_name": classmethod(lambda c: "/Script/Engine.HUD")})
    u.StaticMeshComponent, u.CameraComponent, u.SpringArmComponent = (type(n, (Obj,), {"__init__": lambda self, n=n: Obj.__init__(self, n)}) for n in ("StaticMeshComponent", "CameraComponent", "SpringArmComponent"))
    u.EditorLoadingAndSavingUtils = LoadingAndSaving

    def register(f):
        callbacks[len(callbacks) + 1] = f
        return len(callbacks)
    u.register_slate_post_tick_callback = register
    u.unregister_slate_post_tick_callback = lambda handle: callbacks.update({handle: None})

    def tick(times=1):
        for _ in range(times):
            for f in [f for f in callbacks.values() if f]:
                f(0.016)

    def crash_and_restart():
        """What Unreal had saved is still there, the rest is gone, and the editor opens with the map or an empty level."""
        for path in [p for p in store if p not in disk]:
            del store[path]
        callbacks.clear()
        setup().thrown_away.clear()
        setup().made_from.clear()
        level.handed_out = []
        level.leave("/Temp/Untitled_1")
        if setup().map_exists():
            level.leave(setup().MAP + ".Forest", *level.saved)
    sys.modules["unreal"] = u
    sys.path.insert(0, os.path.join(ROOT, "Content", "Python"))
    sys.dont_write_bytecode = True
    for name in [n for n in sys.modules if n.startswith("psyche_")]:
        del sys.modules[name]
    import psyche_setup
    psyche_setup.REPORT = os.path.join(saved, "PsycheSetup.txt")     # the report and the map go to a temporary folder
    psyche_setup.MADE = os.path.join(saved, "PsycheMade.json")
    psyche_setup.STAMP = os.path.join(saved, "PsycheForest.txt")
    psyche_setup.MAP_FILE = os.path.join(saved, "Maps", "Forest.umap")
    return types.SimpleNamespace(unreal=u, store=store, customs=customs, notes=notes, placed=placed, models=made, setup=psyche_setup, level=level, disk=disk, tick=tick,
                                 callbacks=callbacks, crash_and_restart=crash_and_restart)
