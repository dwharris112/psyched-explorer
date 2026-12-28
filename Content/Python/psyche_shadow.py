"""The witch's own shadow: which way it falls, how long it is and how the ground lies under it. WitchShadowPlace.hlsl lays her
figure on that ground. psyche_logic.py calls it once a frame, written the same way: `b` draws nodes or does it directly.

The ground under a shadow is seldom flat. One slope for all of it leaves its middle under a rise and its end, the hat, lying
alone on the other side. So the ground is measured at eight places along the way.
"""
import math

STEPS = 8
TALL = 175.0            # how high the tip of her hat is, in cm
SUNSET = 2.8            # how much longer it grows in the evening
ROOM = 1.6              # how much shorter it is indoors, where the light comes from the windows and from above
STATE4 = {"ShadeWay": (-0.75, -0.66, 0.71, 245.0), "ShadeA": (0, 0, 0, 0), "ShadeB": (0, 0, 0, 0), "ShadeC": (0, 0, 0, 0), "ShadeD": (0, 0, 0, 0)}


def fall(b, sun, x, y, feet, under):
    """sun: the direction to it. under(x, y): height, slope along x and slope along y of the ground as it is drawn, but without its
    waves. ShadeWay: the way on the ground, how much lower the light is after a centimetre, how far the shadow reaches.
    ShadeA to D: for each step the height of the ground above her feet, and how much it rises to the right of the way."""
    flat = math.hypot(sun[0], sun[1])
    turn = b.mul(b.mul(b.get("ShadowDrift"), 0.9), b.sin(b.mul(b.get("Clock"), 0.55)))
    c, s = b.cos(turn), b.sin(turn)
    ux, uy = -sun[0] / flat, -sun[1] / flat
    way_x, way_y = b.sub(b.mul(c, ux), b.mul(s, uy)), b.add(b.mul(s, ux), b.mul(c, uy))
    drop = b.div(b.mul(b.add(1.0, b.mul(b.get("Inside"), ROOM)), sun[2] / flat), b.add(1.0, b.mul(b.get("Evening"), SUNSET)))
    b.set4("ShadeWay", way_x, way_y, drop, b.div(TALL, drop))
    way_x, way_y, _, reach = b.get4("ShadeWay")
    found = []
    for k in range(1, STEPS + 1):
        far = b.mul(reach, k / STEPS)
        z, gx, gy = under(b.add(x, b.mul(way_x, far)), b.add(y, b.mul(way_y, far)))
        found += [b.clamp(b.sub(z, feet), -260.0, 260.0), b.clamp(b.sub(b.mul(gy, way_x), b.mul(gx, way_y)), -0.9, 0.9)]
    for k, name in enumerate(("ShadeA", "ShadeB", "ShadeC", "ShadeD")):
        b.set4(name, *found[k * 4:k * 4 + 4])
