"""Light that a story brings: an afternoon whose shadows stand still, and an evening. psyche_logic.py works out the light of the
transformation and then calls tint, which bends it. `Evening` belongs to psyche_quest.py and goes from 0, the light of the world as
it is, to 1, when the sun is behind the hills. Any part may use it, in the forest as well as in another dimension.
"""
# What the light is on the way: at 0.36 pink, at 0.72 gold, at 1 the last of it. First for the forest, then for the dimension.
AT = (0.0, 0.36, 0.72, 1.0)
LIGHT = {
    "SunTint": (((1.34, 0.93, 0.58), (1.55, 0.80, 0.40), (0.98, 0.52, 0.38)), ((1.34, 0.62, 0.68), (1.62, 0.78, 0.36), (1.02, 0.40, 0.26))),
    "ShadeTint": (((0.68, 0.66, 0.86), (0.48, 0.44, 0.72), (0.28, 0.31, 0.56)), ((0.62, 0.35, 0.74), (0.44, 0.22, 0.52), (0.25, 0.14, 0.40))),
    "FogColor": (((0.78, 0.58, 0.40), (0.90, 0.46, 0.20), (0.46, 0.26, 0.26)), ((0.62, 0.15, 0.22), (0.98, 0.31, 0.09), (0.40, 0.11, 0.14))),
}
SUNK = 0.045                # how high the middle of the sun is at the end, above a horizon that is mostly hills
SUN = 0.8                   # how large it gets in the forest. In the dimension it is that large already


def tint(b):
    # In the eternal afternoon the shadows come to rest at their trees and stay there.
    b.set("ShadowDrift", b.mul(b.get("ShadowDrift"), b.sub(1.0, b.get("Still"))))
    b.when(b.gt(b.get("Evening"), 0.0001), lambda: evening(b))


def evening(b):
    e, there = b.get("Evening"), b.get("Palette")
    steps = [b.remap(e, t0, t1, 0.0, 1.0) for t0, t1 in zip(AT, AT[1:])]
    for name, (here, other) in LIGHT.items():
        now = list(b.get4(name)[:3])
        for step, p, q in zip(steps, here, other):
            now = [b.lerp(v, b.lerp(x, y, there), step) for v, x, y in zip(now, p, q)]
        b.set4(name, *now, 0.0)
    x, y, z, _ = b.get4("SunDir")
    b.set4("SunDir", x, y, b.lerp(z, SUNK, b.mul(e, b.sub(1.2, b.mul(e, 0.2)))), 0.0)
    b.set("SunSize", b.maximum(b.get("SunSize"), b.mul(steps[0], SUN)))
    # What grows gets restless, the way it does before the night.
    b.set("GrassWave", b.maximum(b.get("GrassWave"), b.mul(steps[0], b.lerp(0.3, 0.85, there))))


def sounds(b):
    """After the loudness of everything has been set: the animals stop, and something that is nearly music begins."""
    b.loudness("OtherAir", b.mul(b.get("OtherSound"), b.sub(1.0, b.mul(b.clamp(b.mul(b.get("Evening"), 3.0), 0.0, 1.0), 0.82))), 1.0)
    b.loudness("Evening", b.mul(b.get("Evening"), b.get("Palette")), 1.0)


def looks(e, there, light):
    """The same for the preview tools. light: SunTint, ShadeTint, FogColor, SunDir and SunSize before."""
    if e < 0.0001:
        return light
    part = [min(1.0, max(0.0, (e - t0) / (t1 - t0))) for t0, t1 in zip(AT, AT[1:])]
    mix = lambda p, q, k: [a + (c - a) * k for a, c in zip(p, q)]      # noqa: E731
    out = dict(light)
    for name, (here, other) in LIGHT.items():
        for step, p, q in zip(part, here, other):
            out[name] = mix(out[name], mix(p, q, there), step)
    x, y, z = light["SunDir"]
    out["SunDir"] = (x, y, z + (SUNK - z) * e * (1.2 - 0.2 * e))
    out["SunSize"] = max(light["SunSize"], part[0] * SUN)
    return out
