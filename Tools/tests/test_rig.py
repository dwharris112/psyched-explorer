"""Measures the witch's poses (PsycheRig.hlsl): feet that stand on the ground stay on one spot of it at every pace,
nothing sinks in, and no pose jumps to the next one."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "preview"))
from preview import GLSL_HEAD, moderngl, src  # noqa: E402
import psyche_moves as moves  # noqa: E402

PARTS, FEET = 24, (16, 19)
HEEL, TOE, MIDDLE = (-9.6, 0, -18), (27, 0, -18), (4, -3, 7)
FAR = 1024
POSES = "ABCDEFG"
PLAIN = dict(A=(1, 0, 0, 0), B=(-1, 0, 46, 46), C=(0, 0, 0, 0), D=(0, 0, 0, 0), E=(0, 0, 0, 0), F=(0, 0, 0, 0), G=(0, 0, 0, 0))
ctx = moderngl.create_standalone_context(backend="egl")
# One column per pose, one row per part.
prog = ctx.program(vertex_shader="#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }",
                   fragment_shader=GLSL_HEAD + "uniform sampler2D Poses; uniform vec3 Spot; out vec4 place;\n" + src("PsycheCommon.hlsl") + src("PsycheRigTable.hlsl") + src("PsycheRig.hlsl")
                   + "void main(){ int c = int(gl_FragCoord.x); vec4 v[7]; for (int i = 0; i < 7; i++) v[i] = texelFetch(Poses, ivec2(c, i), 0);\n"
                     "psy_ready(v[0], v[1], v[2], v[3], v[4], v[5], v[6]); place = vec4(psy_witchPoint(int(gl_FragCoord.y), Spot, v[0], v[1], v[2], v[4]), 1.0); }")
target = ctx.framebuffer(ctx.texture((FAR, PARTS), 4, dtype="f4"))
vao = ctx.vertex_array(prog, [(ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes()), "2f", "p")])
bad = 0


def places(poses, spot):
    """poses: list of dicts like PLAIN. Returns [part, pose, xyz]."""
    table = np.zeros((7, FAR, 4), np.float32)
    for k, pose in enumerate(poses):
        for i, c in enumerate(POSES):
            table[i, k] = pose.get(c, PLAIN[c])
    tex = ctx.texture((FAR, 7), 4, table.tobytes(), dtype="f4")
    tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
    tex.use(0)
    prog["Poses"].value, prog["Spot"].value = 0, spot
    target.use()
    vao.render()
    return np.frombuffer(target.read(components=4, dtype="f4"), np.float32).reshape(PARTS, FAR, 4)[:, :len(poses), :3]


def check(good, text):
    global bad
    bad += not good
    print("%s  %s" % ("ok " if good else "BAD", text))


# ---- the ground stays under a standing foot. The body moves on by the length of a step in every half circle.
N = 720
for speed in (40, 80, 160, 250, 340, 450, 550):
    step = moves.step_length(speed)
    poses = [dict(PLAIN, A=(1, speed, k * 2 * math.pi / N, 0)) for k in range(N)]
    heel, toe = places(poses, HEEL), places(poses, TOE)
    travel = np.arange(N) * 2 * step / N
    slide, low, stands = 0.0, 0.0, []
    for foot in FEET:
        h, t = heel[foot], toe[foot]
        low = min(low, h[:, 2].min(), t[:, 2].min())
        for p in (h, t):
            down = p[:, 2] < 0.25
            on = down & np.roll(down, -1)
            moved = np.roll(p[:, 0] + travel, -1) - (p[:, 0] + travel)
            moved[-1] = 0
            slide = max(slide, abs(np.cumsum(np.where(on, moved, 0))).max())
        stands.append((np.minimum(h[:, 2], t[:, 2]) < 0.25).mean())
    if speed >= 80:
        check(slide < (4.0 if speed < 160 else 2.5), "at %3d cm/s a step is %3.0f cm, a standing foot slides %.1f cm, stands %.0f%% of the time" % (speed, step, slide, 100 * stands[0]))
    check(low > -1.2, "   and sinks %.1f cm" % -low)

# ---- slopes
for ahead, right in ((0.45, 0), (-0.45, 0), (0, 0.4), (0.3, -0.3)):
    gap = 0.0
    for spot in (HEEL, TOE):
        p = places([dict(PLAIN, E=(ahead, right, 0, 0))], spot)[list(FEET), 0]
        gap = max(gap, np.abs(p[:, 2] - p[:, 0] * ahead - p[:, 1] * right).max())
    check(gap < 3.5, "on a slope of %.2f ahead, %.2f to the right her feet miss the ground by %.1f cm" % (ahead, right, gap))


# ---- nothing jumps
def smooth(title, poses, most):
    p = np.delete(places(poses, MIDDLE), (6, 7, 20, 21, 22, 23), 0)        # eyes blink, and what she holds comes and goes
    check(np.isfinite(p).all(), title + ": every place is a number")
    jump = np.linalg.norm(np.diff(p, axis=1), axis=2)
    part, when = np.unravel_index(jump.argmax(), jump.shape)
    check(jump.max() < most, "%s: no part moves more than %.1f cm at once (part %d, at %d of %d)" % (title, jump.max(), part, when, len(poses)))


def ramp(n=600):
    return np.linspace(0, 1, n)


smooth("one circle of running", [dict(PLAIN, A=(1, 550, k * 2 * math.pi, 0)) for k in ramp()], 2.0)
smooth("from standing to running", [dict(PLAIN, A=(1, 550 * k, 1.0, 0)) for k in ramp()], 2.0)
smooth("sitting down on a chair", [dict(PLAIN, C=(0, k, 0, 0), B=(-1, 0, 46, 40)) for k in ramp()], 2.0)
smooth("lying down", [dict(PLAIN, C=(k, 1, 0, 0)) for k in ramp()], 2.0)
smooth("crouching", [dict(PLAIN, C=(0, 0, 0, k)) for k in ramp()], 1.0)
smooth("stretching", [dict(PLAIN, C=(0, 0, k, 0)) for k in ramp()], 2.0)
smooth("eating", [dict(PLAIN, B=(k, 0, 46, 46)) for k in ramp()], 3.0)
smooth("jumping", [dict(PLAIN, A=(1, 300, 1, k)) for k in ramp()], 1.0)
smooth("landing", [dict(PLAIN, E=(0, 0, k, 0)) for k in ramp()], 1.0)
smooth("leaning and looking", [dict(PLAIN, D=(0.2 * k, 0.3 * k, k, 0.4 * k)) for k in ramp()], 1.0)
for n, name in enumerate(moves.GESTURES):
    smooth("gesture " + name, [dict(PLAIN, F=(n + 1, k * k * (3 - 2 * k), k * 0.4, 0)) for k in ramp(300)] + [dict(PLAIN, F=(n + 1, 1, 0.4 + 3 * k, 0)) for k in ramp(600)], 2.0)
sys.exit(1 if bad else 0)
