"""Everything in and around the home that moves by itself: flames, embers, smoke, dust and rays of light."""
import math

import numpy as np

import cabin
from kit import rgb

FIRE = np.array([4.0, -250.0, 29.0])


def flames(k):
    """Flat tongues of flame in three colours. Part: how high along the tongue, plus the tongue's number."""
    k.into("HomeFlame", 0.0, solid=False).place()
    n = 0
    for color, wide, tall, count, glow in (("#e4572a", 11, 27, 5, 1), ("#f59a33", 8, 20, 5, 1), ("#ffd766", 5, 12, 4, 1)):
        for i in range(count):
            n += 1
            yaw = math.pi * i / count + 0.3
            x, y = (i - (count - 1) / 2) * 6.4, k.rng.uniform(-4, 4) + (3 if tall < 25 else 0) + (3 if tall < 15 else 0)
            t, w = tall * k.rng.uniform(0.8, 1.12), wide * k.rng.uniform(0.85, 1.1)
            a = np.array([math.cos(yaw * 0.25 - 0.3), math.sin(yaw * 0.25 - 0.3), 0])
            rows = [(-0.42, 0.42, 0.0), (-0.5, 0.5, 0.26), (-0.36, 0.3, 0.55), (-0.13, 0.13, 0.82)]
            base = FIRE + (x, y, -3)
            pts = [[base + a * w * s + np.array([0, 0, h * t]) for s in (l, r)] for l, r, h in rows]
            for (p, q), (l, _, h0), (_, _, h1) in zip(zip(pts, pts[1:]), rows, rows[1:]):
                k.poly([p[0], p[1], q[1], q[0]], color, out=(0, 1, 0), glow=glow)
                k.models["HomeFlame"][-1].part = [n + min(h, 0.95) for h in ((h0, h0, h1, h1))]
                fix(k, pts, base, t, n)
            tip = base + a * w * 0.06 + np.array([0, 0, t])
            k.poly([pts[-1][0], pts[-1][1], tip], color, out=(0, 1, 0), glow=glow)
            fix(k, pts, base, t, n)


def fix(k, pts, base, t, n):
    f = k.models["HomeFlame"][-1]
    f.part = [n + min(0.95, max(0.0, (p[2] - base[2]) / t)) for p in f.p]


def specks(k, model, at, size, count, color, spread, glow):
    """Small squares that all start in one place. Part: which one it is, 0 to 1."""
    k.into(model, 0.0, solid=False).place()
    for i in range(count):
        c = np.asarray(at, float) + (k.rng.uniform(-1, 1, 3) * spread)
        s = size * k.rng.uniform(0.6, 1.3)
        a = k.rng.uniform(0, math.tau)
        k.part = (i + 0.5) / count
        for u, v in (((math.cos(a), math.sin(a), 0.2), (-0.1, 0.15, 1)), ((-math.sin(a), math.cos(a), 0.1), (0.1, 0.05, 1))):
            u, v = np.array(u) * s, np.array(v) * s
            k.poly([c - u - v, c + u - v, c + u + v, c - u + v], color, out=(1, 1, 0.2), glow=glow)
    k.part = 0.0


def smoke(k, chimney):
    """Puffs that leave the chimney one after another."""
    k.into("HomeSmoke", 0.0, solid=False).place()
    for i in range(9):
        k.part = (i + 0.5) / 9
        k.blob(chimney, (13, 13, 11), "#c9ccc2", 0.16, detail=1, ink=0)
    k.part = 0.0


RAYS = [(cabin.HY, *cabin.SIDE[0], 1), (cabin.HY, *cabin.SIDE[1], 1)]


def rays(k, sun):
    """Sheets of light from the panes along the sun down to the floor. UV2: across and along the ray."""
    k.into("HomeRays", 0.0, solid=False).place()
    way = -np.asarray(sun, float)
    for y, x0, x1, z0, z1, _ in RAYS:
        for i in range(4):          # upright sheets between the bars
            x = x0 + (x1 - x0) * (i + 0.5) / 4
            lo, hi = np.array([x, y - 4, z0 + 4]), np.array([x, y - 4, z1 - 4])
            f = min((lo[2]) / -way[2], 460)
            g = min((hi[2]) / -way[2], 460)
            k.poly([lo, hi, hi + way * g, lo + way * f], "#ffe7b0", out=(1, 0, 0), art=[(0, 0), (1, 0), (1, 1), (0, 1)])
        for i in range(3):          # and lying ones
            z = z0 + (z1 - z0) * (i + 0.5) / 3
            a, b = np.array([x0 + 4, y - 4, z]), np.array([x1 - 4, y - 4, z])
            g = z / -way[2]
            k.poly([a, b, b + way * g, a + way * g], "#ffe7b0", out=(0, 0, 1), art=[(0, 0), (1, 0), (1, 1), (0, 1)])


def build(k, chimney, sun):
    """sun: the direction towards the sun in the home's own space."""
    flames(k)
    specks(k, "HomeEmbers", FIRE, 0.5, 12, "#ffb347", (9, 6, 2), 1.0)
    smoke(k, chimney)
    x = (cabin.SIDE[0][0] + cabin.SIDE[0][1]) / 2
    mid = np.array([x, cabin.HY - 8, 150]) - np.asarray(sun) * 130
    specks(k, "HomeDust", mid, 0.2, 90, "#fff0c4", (95, 90, 70), 1.0)
    rays(k, sun)


COLOR = rgb
