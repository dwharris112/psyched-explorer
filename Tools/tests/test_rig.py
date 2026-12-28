"""Compares the witch's poses in the shader text (PsycheRig.hlsl) with the ones in Tools/forest/PsyPuppet.cpp."""
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "preview"))
from preview import GLSL_HEAD, moderngl, src  # noqa: E402

forest = os.path.join(HERE, "..", "forest")
exe = os.path.join(tempfile.mkdtemp(), "poses")
subprocess.run(["g++", "-std=c++17", "-O2", os.path.join(HERE, "poses.cpp"), os.path.join(forest, "PsyPuppet.cpp"), os.path.join(forest, "PsyMesh.cpp"), "-o", exe], check=True)
rows = np.array([[float(x) for x in line.split()] for line in subprocess.run([exe], capture_output=True, text=True, check=True).stdout.splitlines()])
parts = (rows.shape[1] - 6) // 3
ctx = moderngl.create_standalone_context(backend="egl")
prog = ctx.program(vertex_shader="#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }",
                   fragment_shader=GLSL_HEAD + "uniform vec4 PoseA, PoseB; out vec4 place;\n" + src("PsycheCommon.hlsl") + src("PsycheRigTable.hlsl") + src("PsycheRig.hlsl")
                   + "void main(){ place = vec4(psy_witchPoint(int(gl_FragCoord.x), vec3(4.0, -3.0, 7.0), PoseA, PoseB, vec4(0.0)), 1.0); }")
# One pixel per part.
target = ctx.framebuffer(ctx.texture((parts, 1), 4, dtype="f4"))
vao, worst = ctx.vertex_array(prog, [(ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes()), "2f", "p")]), 0.0
target.use()
for row in rows:
    prog["PoseA"].value, prog["PoseB"].value = tuple(row[:4]), (row[4], row[5], 0, 0)
    vao.render()
    gap = np.abs(np.frombuffer(target.read(components=4, dtype="f4"), np.float32).reshape(parts, 4)[:, :3] - row[6:].reshape(parts, 3)).max()
    worst = max(worst, gap)
print("%d poses of %d parts, largest difference %.3f cm" % (len(rows), parts, worst))
sys.exit(1 if worst > 0.15 else 0)
