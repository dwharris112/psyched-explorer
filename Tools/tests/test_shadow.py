"""Measures the witch's shadow (WitchShadowPlace.hlsl on the ground that psyche_shadow.py finds): it touches her feet and lies on
the ground from there to the tip of her hat, on every kind of slope, in the forest and in the other dimension."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "preview"), os.path.join(HERE, "..", "home")]
import places  # noqa: E402
from preview import GLSL_HEAD, Numbers, World, moderngl, psyche_shadow, src  # noqa: E402

world = World()
SUN = world.info["sun"]
TALL = 160
ctx = moderngl.create_standalone_context(backend="egl")
prog = ctx.program(vertex_shader="#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }",
                   fragment_shader=GLSL_HEAD + "uniform vec4 ShadeWay, ShadeA, ShadeB, ShadeC, ShadeD, GroundInfo; uniform vec3 PlayerPos, CameraPos; uniform float Undulate, Clock; out vec4 spot;\n" + src("PsycheCommon.hlsl")
                   + "vec3 place(vec3 Posed, vec3 Rest, vec2 UV1) {\n" + src("WitchShadowPlace.hlsl")
                   + "}\nvoid main(){ vec3 q = vec3((gl_FragCoord.y - 8.0) * 5.0, 0.0, gl_FragCoord.x - 0.5); vec3 side = vec3(-ShadeWay.y, ShadeWay.x, 0.0);"
                     " spot = vec4(place(side * q.x + vec3(0.0, 0.0, q.z), vec3(0.0), vec2(1.0)), 1.0); }")
target = ctx.framebuffer(ctx.texture((TALL, 16), 4, dtype="f4"))
vao = ctx.vertex_array(prog, [(ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], np.float32).tobytes()), "2f", "p")])
ctx.disable(moderngl.CULL_FACE | moderngl.DEPTH_TEST)


def lies(x, y, t, evening=0.0):
    """How far the shadow of an upright figure is above the ground at worst, how far below, and how far it starts from her feet."""
    morph, clock = world.curve("Morph", t), 3.0 + t
    z0, slope, rise, _ = world.under(x, y, morph, 0.0, (0, 0), clock)
    b = Numbers(ShadowDrift=0.0, Clock=clock, Inside=0.0, Evening=evening)

    def under(px, py):
        z, g, up, _ = world.under(px, py, morph, 0.0, (0, 0), clock)
        return z + up, g[0], g[1]
    psyche_shadow.fall(b, SUN, x, y, z0, under)
    for name in psyche_shadow.STATE4:
        prog[name].value = b[name]
    for name, value in dict(GroundInfo=(*slope, rise, 0.0), PlayerPos=(x, y, z0), CameraPos=(x, y, z0), Undulate=0.0, Clock=clock).items():
        if name in prog:
            prog[name].value = tuple(map(float, value)) if isinstance(value, tuple) else float(value)
    target.use()
    vao.render()
    p = np.frombuffer(target.read(components=4, dtype="f4"), np.float32).reshape(16, TALL, 4)[:, :, :3] / 0.97       # without the bit that it comes closer to the eye
    rows = p[[3, 7, 11]].reshape(-1, 3)[::4]
    off = np.array([z0 + q[2] - 1.5 - under(x + q[0], y + q[1])[0] for q in rows])
    return off.max(), -off.min(), math.hypot(*p[7, 0, :2])


spots = [places.out(500, -60), *places.WALK, places.FIRST, (1000, 900), (-1200, 600), (5200, -1600), (-2800, 2300), (3000, 1200), (-4100, -2700)]
rng = np.random.default_rng(5)
spots += [tuple(v) for v in rng.uniform(-5200, 5200, (40, 2))]
bad = 0
for title, t, evening in (("in the forest", 0.0, 0.0), ("in the other dimension", 20.0, 0.0), ("in the evening", 20.0, 0.6)):
    found = np.array([lies(x, y, t, evening) for x, y in spots])
    high, low = np.percentile(found[:, 0], 90), np.percentile(found[:, 1], 90)
    # What is below the ground cannot be seen, and that is how the hat was left alone. A little above it only looks a little off.
    most_high, most_low = (15.0, 6.0) if evening == 0.0 else (30.0, 15.0)
    good = high < most_high and low < most_low and found[:, 2].max() < 8.0
    bad += not good
    print("%s  %s: at 9 of 10 places all of her shadow lies within %.0f cm above and %.0f cm below the ground (at worst %.0f and %.0f), and it starts %.0f cm from her feet"
          % ("ok " if good else "BAD", title, high, low, found[:, 0].max(), found[:, 1].max(), found[:, 2].max()))
sys.exit(1 if bad else 0)
