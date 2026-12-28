"""Runs the editor setup script against a stand-in for Unreal's Python module.

It checks that the script runs from start to end, that every material input it wires is one the
shader text uses and the other way round, and that the HLSL of every Custom node compiles
(needs glslangValidator). It does not prove that Unreal accepts the result.
"""
import os
import re
import subprocess
import sys
import tempfile
import types

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
store, customs, notes, saved = {}, [], [], tempfile.mkdtemp()


class Obj:
    def __init__(self, cls="Obj", name=""):
        self.__dict__["cls"], self.__dict__["name"], self.__dict__["props"], self.__dict__["wires"] = cls, name, {}, {}

    def set_editor_property(self, k, v):
        self.props[k] = v

    def get_editor_property(self, k):
        return self.props[k]

    def get_name(self):
        return self.name

    def __getattr__(self, n):
        return lambda *a, **k: True


class Enum:
    def __getattr__(self, n):
        return n


class Mel:
    def create_material_expression(self, m, cls, x=0, y=0):
        o = Obj(cls.__name__)
        if cls.__name__ == "MaterialExpressionCustom":
            customs.append((m, o))
        return o

    def connect_material_expressions(self, a, out, b, pin):
        assert isinstance(a, Obj) and isinstance(b, Obj)
        if b.cls == "MaterialExpressionCustom":
            assert pin in [i.props["input_name"] for i in b.props["inputs"]], pin
        b.wires[pin] = (a, out)
        return True

    def connect_material_property(self, a, out, prop):
        return isinstance(a, Obj)

    def recompile_material(self, m):
        return []

    def __getattr__(self, n):
        return lambda *a, **k: True


class Eal:
    does_asset_exist = staticmethod(lambda p: p in store)
    save_loaded_asset = staticmethod(lambda a: True)

    def __getattr__(self, n):
        return lambda *a, **k: True


class Tools:
    def create_asset(self, name, folder, cls, factory):
        store[folder + "/" + name] = Obj(getattr(cls, "__name__", "BP"), name)
        return store[folder + "/" + name]

    def import_asset_tasks(self, tasks):
        for t in tasks:
            assert os.path.isfile(t.props["filename"]), t.props["filename"]
            store[t.props["destination_path"] + "/" + t.props["destination_name"]] = Obj("Import", t.props["destination_name"])


class Pin:
    def try_create_connection(self, o):
        return isinstance(o, Pin)


class Bel:
    def create_blueprint_asset_with_parent(self, path, parent):
        store[path] = Obj("Blueprint", path.rsplit("/", 1)[1])
        return store[path]

    def __getattr__(self, n):
        if n.startswith("find_") and n.endswith("pin"):
            return lambda *a: Pin()
        return lambda *a, **k: Obj(n)


class Slow:
    def __init__(self, *a): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def make_dialog(self, c): pass
    def enter_progress_frame(self, *a): pass


class Unreal(types.ModuleType):
    def __getattr__(self, n):
        if n.startswith("__"):
            raise AttributeError(n)
        if n in ("CustomInput", "CollectionScalarParameter", "CollectionVectorParameter", "AssetImportTask"):
            return lambda: Obj(n)
        if n in ("MaterialExpressionCustom",) or n.startswith("MaterialExpression"):
            return type(n, (), {})
        cls = type(n, (Enum,), {"__init__": lambda self, *a, **k: None})
        return cls() if n[0].isupper() and n.endswith(("Type", "Settings", "Model", "Property", "Offsets")) else cls


u = Unreal("unreal")
u.Paths = type("P", (), {"project_dir": staticmethod(lambda: ROOT), "convert_relative_path_to_full": staticmethod(os.path.abspath)})
u.MaterialEditingLibrary, u.EditorAssetLibrary, u.BlueprintEditorLibrary, u.ScopedSlowTask = Mel(), Eal(), Bel(), Slow
u.AssetToolsHelpers = type("A", (), {"get_asset_tools": staticmethod(Tools)})
u.load_asset = lambda p: store.get(p)
u.load_object = lambda o, p: Obj("Class")
u.get_editor_subsystem = lambda c: Obj("Subsystem")
u.log = u.log_warning = u.log_error = lambda t: notes.append(t)
u.SystemLibrary = type("S", (), {"get_engine_version": staticmethod(lambda: "test"), "get_command_line": staticmethod(lambda: "")})
u.EditorDialog = type("D", (), {"show_message": staticmethod(lambda *a: notes.append("DIALOG " + a[1]))})
u.AppMsgType = Enum()
sys.modules["unreal"] = u
sys.path.insert(0, os.path.join(ROOT, "Content", "Python"))
sys.dont_write_bytecode = True
import psyche_setup  # noqa: E402

psyche_setup.show_forest = lambda: None
psyche_setup.PROJECT = saved     # the report goes to a temporary folder
psyche_setup.run()
problems = [n for n in notes if "PROBLEM" in n or "problem" in n or "stopped" in n]
assert not problems, problems
assert psyche_setup.complete() or not any(k.endswith("Forest") for k in store)
print("setup script ran:", len(store), "assets,", len(customs), "custom nodes")


def kind(node, out):
    c = node.cls
    if c in ("MaterialExpressionTextureObjectParameter",):
        return "tex"
    if c == "MaterialExpressionTextureCoordinate":
        return "float2"
    if c == "MaterialExpressionVertexColor":
        return "float" if out == "A" else "float3"
    if c == "MaterialExpressionCollectionParameter":
        return "float4" if node.props["parameter_name"] in psyche_setup.VECTORS else "float"
    if c in ("MaterialExpressionScalarParameter", "MaterialExpressionMultiply"):
        return "float"
    if c == "MaterialExpressionCustom":
        return "float" if str(node.props["output_type"]).endswith("1") else "float3"
    return "float3"


bad = 0
for m, n in customs:
    code, names = n.props["code"], [i.props["input_name"] for i in n.props["inputs"]]
    body = re.sub(r"//[^\n]*", "", code.split("PsycheLib Lib;")[-1])
    unused = [x for x in names if not re.search(r"\b%s\b" % x, body)]
    unwired = [x for x in names if x not in n.wires]
    for x in unused + unwired:
        print("  input problem:", m.name, n.props["description"], x)
        bad += 1
    args, call = [], []
    glob = ""
    for x in names:
        k = kind(*n.wires[x])
        if k == "tex":
            glob += "Texture2D %s; SamplerState %sSampler;\n" % (x, x)
        else:
            glob += "%s g_%s;\n" % (k, x)
            args.append("%s %s" % (k, x))
            call.append("g_" + x)
    # glslang cannot handle methods of a struct declared inside a function (Unreal's compiler can),
    # so the shared functions are checked as plain functions.
    if "PsycheLib Lib;" in code:
        shared, code = code.split("PsycheLib Lib;")
        glob += shared.split("{", 1)[1].rsplit("};", 1)[0]
        code = code.replace("Lib.psy_", "psy_")
    ret = "float" if str(n.props["output_type"]).endswith("1") else "float3"
    src = ("#define Texture2DSample(T, S, uv) T.Sample(S, uv)\n" + glob + "%s Node(%s)\n{\n%s\n}\n" % (ret, ", ".join(args), code)
           + "float4 main() : SV_Target { return float4(Node(%s)%s, 1.0); }\n" % (", ".join(call), ".xxx" if ret == "float" else ""))
    f = os.path.join(saved, "%s_%s.hlsl" % (m.name, n.props["description"].replace(" ", "_")))
    open(f, "w").write(src)
    r = subprocess.run(["glslangValidator", "-D", "-V", "-S", "frag", "-e", "main", "-o", os.devnull, f], capture_output=True, text=True)
    if r.returncode:
        bad += 1
        print("  HLSL problem:", f, r.stdout[:1500])
print("custom nodes checked,", bad, "problems")
sys.exit(1 if bad else 0)
