"""The map that lies on the desk, drawn years ago and never finished. The one in the journal is in maps.py."""
import math

import numpy as np

import places
from ink import BROWN, GRAPHITE, INK, Paper, oval, smooth

SPAN = 7900.0       # half of the forest that it covers from left to right


def at(x, y, w, h):
    k = w / (2 * SPAN)
    return x * k + w / 2, y * k + h / 2 - 0.02 * h


def forest_map(w, h, old=False):
    """The whole forest. old: the unfinished one on the desk."""
    p = Paper(w, h, 31, (0.915, 0.86, 0.745))
    s = w / 2048
    T = lambda q: [at(a, b, w, h) for a, b in q]        # noqa: E731
    r = np.random.default_rng(4)
    # The creek.
    xs = np.linspace(-SPAN - 300, SPAN + 300, 70)
    bank = [T([(x, places.creek(x) + d) for x in xs]) for d in (-190, 190)]
    p.wash(bank[0] + bank[1][::-1], (0.42, 0.58, 0.62), 0.6, 2.4 * s, 0.5, 1.4 * s)
    for b in bank:
        p.curve(b, width=2.4 * s, wobble=1.4 * s)
    for k in range(26):
        x = r.uniform(-SPAN, SPAN)
        p.line(T([(x, places.creek(x) + r.uniform(-90, 90)), (x + 330, places.creek(x + 330) + r.uniform(-90, 90))]), 1.4 * s, 150)
    p.soak((0.2, 0.3, 0.36), 0.9)
    # Trails, dotted by many feet.
    for line in [*places.TRAILS, places.DOOR_TRAIL]:
        q = smooth(T(line), n=30)
        run = 0.0
        for a, b in zip(q, q[1:]):
            run += math.dist(a, b)
            if run > 17 * s:
                run = 0.0
                d = math.dist(a, b) or 1
                u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
                p.line([a, (a[0] + u[0] * 9 * s, a[1] + u[1] * 9 * s)], 3.4 * s, 225, 0.4)
    p.soak(BROWN, 0.95)
    # Trees as small marks, thicker where the wood is thick.
    taken = [q for line in [*places.TRAILS, places.DOOR_TRAIL] for q in smooth(T(line), n=12)] + bank[0] + bank[1] + T([m[1] for m in places.LANDMARKS] * 3)
    taken = np.array(taken)
    count = 0
    for _ in range(1500):
        x, y = r.uniform(20, w - 20), r.uniform(20, h - 20)
        if np.hypot(*(taken - (x, y)).T).min() < 42 * s or count > (150 if old else 300):
            continue
        near = np.array(T([m[1] for m in places.LANDMARKS])) - (x, y)
        u, v = x / s, y / s
        if ((np.abs(near[:, 0]) < 150 * s) & (np.abs(near[:, 1] + 24 * s) < 112 * s)).any() or (u < 880 and v < 205) or (u > 1830 and v < 260) or (u > 1390 and v > 1230) or (abs(u - 1024) < 26):
            continue
        taken = np.vstack([taken, (x, y)])
        count += 1
        z = r.uniform(0.8, 1.25) * s
        if r.random() < 0.45:
            p.line([(x, y + 9 * z), (x, y + 2 * z)], 2 * s)
            for i in range(3):
                p.line([(x - (9 - i * 2) * z, y + (3 - i * 8) * z), (x, y - (6 + i * 8) * z), (x + (9 - i * 2) * z, y + (3 - i * 8) * z)], 1.8 * s, 210)
        else:
            p.line([(x, y + 12 * z), (x, y)], 2.2 * s)
            q = oval(x, y - 8 * z, 11 * z, 9 * z, 8, rng=r, rough=0.12)
            p.curve(q + [q[0]], width=1.8 * s, value=205)
    p.soak(GRAPHITE, 0.85)
    for name, (x, y), _ in places.LANDMARKS:
        u, v = at(x, y, w, h)
        if old and name not in ("Home", "The fork", "Log bridge", "The bend"):
            continue
        landmark(p, name, u, v, s)
    # North, and how far a walk is.
    u, v = w * 0.925, h * 0.13
    p.line([(u, v + 60 * s), (u, v - 60 * s)], 3 * s)
    p.line([(u - 14 * s, v - 34 * s), (u, v - 62 * s), (u + 14 * s, v - 34 * s)], 3 * s)
    p.line([(u - 36 * s, v), (u + 36 * s, v)], 2 * s)
    p.soak(INK, 0.95)
    p.write(u - 12 * s, v - 112 * s, "N", 46 * s, "head", INK)
    if not old:
        p.write(w * 0.045, h * 0.045, "The woods around the house", 74 * s, "head", INK)
        p.write(w * 0.047, h * 0.105, "(as far as I have walked)", 34 * s, "body", GRAPHITE)
        p.write(w * 0.7, h * 0.92, "one thumb is a hundred steps, more or less", 32 * s, "body", GRAPHITE)
    return p.image()


def landmark(p, name, x, y, s):
    z = s * 1.35
    q = lambda pts: [(x + a * z, y + b * z) for a, b in pts]        # noqa: E731
    g = dict(width=2.6 * s, wobble=0.9 * s)
    word, dx, dy = name, 0, 46
    if name == "Home":
        p.wash(q([(-26, -10), (0, -32), (26, -10), (20, 20), (-20, 20)]), (0.62, 0.4, 0.26), 0.6, 1.4, 0.4, 0.8)
        p.line(q([(-20, -12), (-20, 20), (20, 20), (20, -12)]), **g)
        p.line(q([(-30, -8), (0, -34), (30, -8)]), **g)
        p.line(q([(-5, 20), (-5, 3), (6, 3), (6, 20)]), **g)
        p.line(q([(12, -26), (12, -38), (18, -38), (18, -20)]), **g)
        p.curve(q([(15, -42), (20, -52), (12, -60), (20, -72)]), width=2 * s)
        word, dy = "home", 26
    elif name == "The fork":
        p.line(q([(0, 16), (0, -26)]), **g)
        p.line(q([(-2, -24), (24, -20), (30, -15), (24, -10), (-2, -13), (-2, -24)]), **g)
        word, dx, dy = "the fork", 26, 6
    elif name == "Log bridge":
        for d in (-7, 7):
            p.line(q([(d - 4, -34), (d + 4, 34)]), **g)
        p.hatch(q([(-10, -30), (4, -30), (12, 30), (-2, 30)]), 0, 9 * s, 1.6 * s)
        word, dx, dy = "bridge\n(don't look down)", 34, -8
    elif name == "Fallen tree":
        p.wash(q([(-46, 10), (38, -26), (44, -14), (-40, 24)]), (0.5, 0.38, 0.26), 0.6, 1.4, 0.4, 0.8)
        p.line(q([(-46, 10), (38, -26), (44, -14), (-40, 24), (-46, 10)]), **g)
        for a in ((-58, 0), (-62, 16), (-54, 32), (-46, 36)):
            p.line(q([(-43, 17), a]), 2.2 * s)
        p.line(q([(6, -12), (14, -34), (24, -40)]), 2.2 * s)
        word, dx, dy = "fallen tree", -74, -58
    elif name == "The old oak":
        c = q(oval(0, -26, 36, 27, 11, rng=np.random.default_rng(3), rough=0.1))
        p.wash(c, (0.46, 0.55, 0.28), 0.6, 1.4, 0.5, 1)
        p.curve(c + [c[0]], width=2.6 * s)
        p.line(q([(-7, 22), (-5, -4)]), **g)
        p.line(q([(9, 22), (6, -4)]), **g)
        word, dy = "the old oak", 28
    elif name == "The gate":
        p.curve(q([(-26, 24), (-22, -8), (-2, -34)]), width=3.2 * s)
        p.curve(q([(26, 24), (20, -10), (-4, -36)]), width=3.2 * s)
        for a, b in (((-22, -6), (-38, -20)), ((21, -8), (36, -26)), ((-10, -26), (-20, -42))):
            p.line(q([a, b]), 2 * s)
        word, dy = "the gate", 28
    elif name == "Split stone":
        a = q([(-34, 16), (-32, -12), (-12, -26), (-4, -4), (-8, 16)])
        b = q([(4, 18), (6, -12), (20, -28), (36, -8), (34, 16)])
        for c in (a, b):
            p.wash(c, (0.5, 0.5, 0.5), 0.5, 1.4, 0.4, 0.8)
            p.line(c + [c[0]], **g)
        word, dy = "split stone", 24
    elif name == "Stacked stones":
        for yy, r in ((14, 26), (-6, 19), (-21, 12), (-32, 7)):
            c = q(oval(0, yy, r, 9, 9, rng=np.random.default_rng(int(r)), rough=0.08))
            p.wash(c, (0.52, 0.52, 0.5), 0.5, 1.2, 0.4, 0.5)
            p.curve(c + [c[0]], width=2.4 * s)
        word, dy = "stacked stones\n(who?)", 30
    elif name == "The bend":
        for k in range(5):
            p.line(q([(-20 + k * 8, 16), (-22 + k * 9, -10 - k % 2 * 8)]), 2 * s)
        p.line(q([(-30, 18), (24, 18)]), 1.8 * s)
        word, dx, dy = "good for thinking", 0, 30
    p.soak(INK, 0.95)
    p.write(x + dx * z, y + dy * z, word, 33 * s, "body", INK, anchor="ma" if dx == 0 else "la", leading=1.0)
