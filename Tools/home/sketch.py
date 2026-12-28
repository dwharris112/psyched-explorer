"""Things somebody would draw in a notebook: leaves, ferns, a beetle, a mushroom, a bad raccoon."""
import math

import numpy as np

from ink import BROWN, GRAPHITE, INK, oval, smooth

GREEN, OCHRE, ROSE, BLUE = (0.45, 0.55, 0.28), (0.78, 0.6, 0.28), (0.72, 0.36, 0.3), (0.42, 0.55, 0.62)


def turned(pts, x, y, s, a):
    c, d = math.cos(a) * s, math.sin(a) * s
    return [(x + p[0] * c - p[1] * d, y + p[0] * d + p[1] * c) for p in pts]


def fern(p, x, y, s=1.0, a=0.0, color=GREEN, pencil=True):
    """A frond that grows upwards from x, y. About 200 tall at s = 1."""
    spine = [(0, 0), (6, -50), (4, -110), (-8, -165), (-22, -200)]
    leaves = []
    for i in range(13):
        t = 0.12 + 0.82 * i / 13
        m = smooth(spine)
        q = m[int(t * (len(m) - 1))]
        L = 58 * math.sin(math.pi * min(1, 0.22 + t * 0.8)) ** 0.8
        for side in (-1, 1):
            tip = (q[0] + side * L, q[1] - L * 0.42)
            leaves.append([q, (q[0] + side * L * 0.4, q[1] - L * 0.36), tip, (q[0] + side * L * 0.5, q[1] - L * 0.06)])
    p.wash([turned(q, x, y, s, a) for q in leaves], color, 0.62, 1.4, 0.4, 1.2 * s)
    if pencil:
        p.curve(turned(spine, x, y, s, a), width=2.2)
        for q in leaves:
            p.line(turned([q[0], q[2]], x, y, s, a), 1.2, 170)
            p.line(turned([q[0], q[1], q[2], q[3], q[0]], x, y, s, a), 1.3, 190, 0.5)
        p.soak(GRAPHITE, 0.85)


def oak_leaf(p, x, y, s=1.0, a=0.0, color=OCHRE):
    side = [(0, 0), (9, -14), (24, -22), (14, -36), (34, -52), (18, -66), (32, -88), (14, -98), (12, -118), (0, -128)]
    pts = side + [(-u, v) for u, v in side[::-1][1:]]
    q = turned(pts, x, y, s, a)
    p.wash(q, color, 0.7, 1.4, 0.55, 1.0)
    p.curve(q + [q[0]], width=1.8)
    p.line(turned([(0, 22), (0, -122)], x, y, s, a), 2.0)
    for v in (-24, -50, -78):
        for k in (-1, 1):
            p.line(turned([(0, v), (k * 22, v - 14)], x, y, s, a), 1.2, 170)
    p.soak(GRAPHITE if color != OCHRE else BROWN, 0.85)


def beetle(p, x, y, s=1.0):
    body = turned(oval(0, 0, 26, 38), x, y, s, 0)
    head = turned(oval(0, -46, 14, 11), x, y, s, 0)
    p.wash([body, head], (0.25, 0.36, 0.33), 0.75, 1.2, 0.5, 0.8)
    p.curve(body + [body[0]], width=2)
    p.curve(head + [head[0]], width=2)
    p.line(turned([(0, -36), (0, 38)], x, y, s, 0), 1.6)
    for k in (-1, 1):
        for a, b, c in (((20, -24), (40, -36), (48, -56)), ((26, 0), (50, 0), (62, 14)), ((20, 22), (42, 34), (48, 58)), ((6, -54), (18, -72), (34, -76))):
            p.line(turned([(k * a[0], a[1]), (k * b[0], b[1]), (k * c[0], c[1])], x, y, s, 0), 1.8)
    p.hatch(turned(oval(9, 6, 14, 28), x, y, s, 0), 70, 5, 1.1, 140)
    p.soak(GRAPHITE, 0.95)


def feather(p, x, y, s=1.0, a=0.3):
    out = [(0, 0), (12, -40), (18, -90), (12, -140), (0, -172), (-10, -136), (-15, -88), (-9, -40)]
    q = turned(out, x, y, s, a)
    p.wash(q, BLUE, 0.55, 1.4, 0.4, 1.0)
    p.curve(turned([(0, 44), (1, -60), (0, -170)], x, y, s, a), width=2)
    for i in range(20):
        v = -8 - i * 7.8
        w = 15 * math.sin(math.pi * min(1, (i + 2) / 22)) + 2
        for k in (-1, 1):
            p.line(turned([(0, v), (k * w, v - 13)], x, y, s, a), 1.0, 170, 0.3)
    p.soak(GRAPHITE, 0.85)


def lantern(p, x, y, s=1.0, a=0.0, detail=True, color=True, sliced=False):
    """The first mushroom of the game: a tall bell on a thin stem, with pale windows. Foot at x, y, 230 tall at s = 1."""
    stem = [(-9, 0), (-7, -60), (-4, -120), (-6, -160), (7, -160), (8, -118), (7, -58), (12, 0)]
    cap = [(-62, -146), (-60, -164), (-48, -194), (-26, -218), (0, -230), (26, -219), (47, -196), (60, -165), (63, -146), (40, -152), (18, -145), (0, -151), (-20, -145), (-42, -152)]
    skirt = [(-13, -104), (-19, -88), (-6, -92), (4, -86), (12, -92), (19, -90), (11, -105)]
    T = lambda q: turned(q, x, y, s, a)     # noqa: E731
    spots = [(-34, -176, 8, 10), (-12, -196, 9, 11), (14, -176, 11, 12), (38, -170, 7, 9), (20, -206, 6, 7), (-20, -160, 6, 6)]
    if color:
        p.wash(T(cap), (0.62, 0.72, 0.18), 0.85, 1.6, 0.5, 1.2)
        p.wash(T([(10, -226), (47, -196), (60, -165), (62, -148), (36, -152), (30, -190)]), (0.42, 0.55, 0.16), 0.5, 5, 0.1, 1.5)
        p.wash(T(stem), (0.84, 0.78, 0.58), 0.6, 1.2, 0.5, 0.6)
        p.wash(T(skirt), (0.8, 0.74, 0.5), 0.6, 1.2, 0.4, 0.6)
    if detail:
        p.hatch(T([(4, -150), (6, -100), (8, -2), (1, -2), (-1, -100)]), math.degrees(a) + 78, 5 * s, 1.1, 130)
        p.hatch(T([(20, -224), (47, -196), (60, -165), (60, -150), (34, -154)]), math.degrees(a) + 60, 5.4 * s, 1.2, 140)
        for u in range(-52, 56, 9):
            p.line(T([(u, -150), (u * 0.55, -158)]), 1.1, 150, 0.3)
    for u, v, rx, ry in spots:
        q = T(oval(u, v, rx, ry, 9))
        p.curve(q + [q[0]], width=1.5, value=200)
    p.curve(T(cap) + [T(cap)[0]], width=2.4)
    p.curve(T(stem[:4]), width=2.2)
    p.curve(T(stem[4:]), width=2.2)
    p.curve(T(skirt) + [T(skirt)[0]], width=1.6)
    if sliced:
        p.curve(T([(-50, -150), (-30, -196), (0, -214), (30, -196), (50, -150)]), width=1.4)
    for k in range(5):
        u = -14 + k * 8
        p.line(T([(u, 0), (u + (k - 2) * 7, 12 + k % 2 * 6)]), 1.3)
    p.soak(GRAPHITE, 1.0)
    return [T([q[:2]])[0] for q in spots]


def raccoon(p, x, y, s=1.0):
    """As bad as it looks."""
    T = lambda q: turned(q, x, y, s, 0.04)      # noqa: E731
    body = [(-44, 0), (-52, -44), (-34, -78), (4, -84), (36, -70), (46, -30), (40, 0)]
    head = [(-30, -84), (-34, -112), (-16, -132), (10, -134), (30, -118), (32, -92), (10, -74), (-12, -74)]
    p.line(T(body + [body[0]]), 2.6, wobble=1.8)
    p.line(T(head + [head[0]]), 2.6, wobble=2.0)
    p.line(T([(-30, -118), (-36, -146), (-14, -132)]), 2.6, wobble=1.4)
    p.line(T([(12, -134), (30, -148), (31, -118)]), 2.6, wobble=1.4)
    for k, u in enumerate((-15, 14)):       # the mask, scribbled
        for i in range(9):
            r = 9 + (i % 3)
            p.line(T(oval(u, -106 + k * 2, r, r * 0.7, 7, 0.5 * i)), 2.0, 220, 1.6)
        p.line(T([(u - 2, -106), (u + 2, -106)]), 3, 0)
    p.line(T([(-2, -90), (3, -88), (0, -85), (-2, -90)]), 3.4, wobble=0.6)
    p.line(T([(-9, -81), (0, -79), (12, -83)]), 2, wobble=1.2)
    for v in (-94, -88):
        for k in (-1, 1):
            p.line(T([(k * 8, v), (k * 34 + 3, v - 4 + k)]), 1.4, 180, 1.4)
    tail = [(44, -12), (70, -20), (84, -44), (80, -72), (92, -80), (104, -46), (92, -10), (62, 6), (44, 4)]
    p.line(T(tail), 2.6, wobble=1.8)
    for a, b in (((60, -18), (64, 4)), ((76, -30), (94, -16)), ((84, -52), (104, -48))):
        for k in range(4):
            p.line(T([(a[0] + k * 2, a[1] - k * 2), (b[0] + k * 2, b[1] - k * 2)]), 2.4, 220, 1.4)
    for u in (-34, -14, 12, 32):
        p.line(T([(u, -2), (u - 2, 20), (u + 9, 21)]), 2.6, wobble=1.4)
    p.soak(GRAPHITE, 1.0)
    bin_ = [(128, 16), (122, -46), (170, -52), (174, 12), (128, 16)]
    p.line(T(bin_), 2.4, wobble=1.6)
    p.line(T([(118, -54), (176, -66)]), 3, wobble=1.4)
    p.line(T([(140, 20), (154, 24), (178, 18), (200, 22)]), 2, wobble=2.4)
    p.soak(GRAPHITE, 0.95)


def pine_cone(p, x, y, s=1.0):
    p.wash(turned(oval(0, -40, 27, 42), x, y, s, 0), (0.55, 0.38, 0.24), 0.65, 1.4, 0.5, 1)
    for r in range(8):
        v = -4 - r * 10
        w = 26 * math.sin(math.pi * (r + 1.4) / 10)
        n = 4 if r % 2 else 3
        for i in range(n):
            u = (i - (n - 1) / 2) * w * 2 / n
            p.line(turned([(u - w / n, v - 5), (u, v + 5), (u + w / n, v - 5)], x, y, s, 0), 1.9)
    p.line(turned([(0, -82), (2, -96)], x, y, s, 0), 3)
    p.soak(GRAPHITE, 0.95)


def stain(p, rng, count, reach=14):
    for _ in range(count):
        x, y = rng.uniform(30, p.w - 30), rng.uniform(30, p.h - 30)
        p.drop(x, y, rng.uniform(2, reach * 0.35), INK, 0.7)


def acorn(p, x, y, s=1.0, a=0.2):
    p.wash(turned([(-12, -18), (-11, 6), (0, 20), (11, 6), (12, -18)], x, y, s, a), OCHRE, 0.7, 1, 0.5, 0.6)
    p.curve(turned([(-12, -18), (-11, 6), (0, 21), (11, 6), (12, -18)], x, y, s, a), width=2)
    cap = [(-15, -17), (-10, -29), (0, -33), (10, -29), (15, -17), (-15, -17)]
    p.wash(turned(cap, x, y, s, a), (0.5, 0.36, 0.24), 0.7, 1, 0.5, 0.6)
    p.line(turned(cap, x, y, s, a), 2)
    p.hatch(turned(cap[:-1], x, y, s, a), 40, 5, 1.2)
    p.line(turned([(0, -33), (3, -44)], x, y, s, a), 2.6)
    p.soak(GRAPHITE, 0.95)
