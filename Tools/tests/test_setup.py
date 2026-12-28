"""Runs the whole editor setup against a stand-in for Unreal's Python module.

It checks that the setup runs from start to end, goes on after a crash, and lets go of the level it fills, that every material input it wires is one the shader
text uses and the other way round, and that the HLSL of every Custom node compiles (needs
glslangValidator). It does not prove that Unreal accepts the result.
"""
import gc
import os
import re
import subprocess
import sys
import tempfile

import fake_unreal

saved = tempfile.mkdtemp()
world = fake_unreal.install(saved)
psyche_setup, customs = world.setup, world.customs

# The first start stops halfway through the models, as if Unreal had crashed. Python's own tidying is off, so that
# anything that would hold on to a level shows.
gc.disable()
gc.collect = lambda *a: 0


class Crash(BaseException):
    pass


real, count = psyche_setup.build_model, [0]


def fragile(*a):
    count[0] += 1
    if count[0] == 90:
        raise Crash
    return real(*a)


psyche_setup.build_model = fragile
psyche_setup.ensure()
try:
    world.tick(20)
    raise AssertionError("it was meant to stop")
except Crash:
    pass
psyche_setup.build_model = real
assert not psyche_setup.complete() and "Models: started" in open(psyche_setup.REPORT).read().splitlines()[-1]
half = len(world.disk)
world.crash_and_restart()

# The second start goes on from there.
psyche_setup.ensure()
world.tick(20)
problems = [n for n in world.notes if "PROBLEM" in n or "problem" in n or "stopped" in n or "wrong" in n]
assert not problems, psyche_setup.report
assert psyche_setup.complete()
assert half > 100 and set(world.store) == world.disk, "something was made and not saved: %s" % sorted(set(world.store) - world.disk)
assert not world.level.held(), "the setup still holds " + str(world.level.held())
assert sum(f is not None for f in world.callbacks.values()) == 1, "only the one that watches Play may stay"
assert sum("DIALOG" in n for n in world.notes) == 1

# The third start has nothing to do, and leaves the open map alone.
world.crash_and_restart()
before = (len(world.placed), len(world.store), world.level.path)
psyche_setup.ensure()
world.tick(20)
assert before == (len(world.placed), len(world.store), world.level.path)
print("setup ran: %d assets, %d of them models with %d triangles, %d things placed, %d custom nodes, %d Blueprint nodes" % (
    len(world.store), len(world.models), sum(m[1] for m in world.models.values()), len(world.placed), len(customs), len(world.unreal.BlueprintEditorLibrary.nodes)))


busiest = 0
for f in psyche_setup.model_files():
    for m in psyche_setup.psyche_files.read(f):
        c, edges = m.corners(), {}
        for i in range(0, len(c), 3):
            for a, b in ((c[i], c[i + 1]), (c[i + 1], c[i + 2]), (c[i + 2], c[i])):
                assert a != b, m.name
                key = (a, b) if a < b else (b, a)
                edges[key] = edges.get(key, 0) + 1
        busiest = max(busiest, max(edges.values()))
assert busiest <= 2, "Unreal's mesh tools would drop triangles: %d share one edge" % busiest


def kind(node, out):
    c = node.cls
    if c in ("MaterialExpressionTextureObjectParameter",):
        return "tex"
    if c == "MaterialExpressionTextureCoordinate":
        return "float2"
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
        if m.name + n.props["description"] == "M_PsycheWitchWitch pose":
            print("longest shader text: %d characters" % len(shared))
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
