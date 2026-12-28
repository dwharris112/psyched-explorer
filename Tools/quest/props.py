"""The things of the first quest: Morrow's workshop, his hill, and what he left lying around. Built with Tools/home/kit.py."""
import math
import os

import numpy as np

import where
from build import ROOT, moving
from kit import rgb, unit

WOOD = ("#7d6260", "#8b6d66", "#6f5659", "#94786c", "#836a72")
METAL = {"brass": "#b0873c", "copper": "#a8603c", "green": "#5d8b7d", "tin": "#8d879b", "iron": "#4f4658", "red": "#a03d47", "cream": "#d3bf9f", "teal": "#3f7d86", "blue": "#4c5f93"}
X, Y, Z = np.eye(3)


def on(k, x, y, yaw=0.0, sink=0.0, tilt=None):
    """Puts the origin of the kit on the drawn ground."""
    z = where.GROUND.drawn(x, y)
    k.place(x, y, z - sink, yaw, tilt)
    return z


def lean(k, amount):
    return __import__("kit").turn((k.rng.normal(), k.rng.normal(), 0.01), k.rng.uniform(0, amount))


# ---------------------------------------------------------------- parts

def gear(k, at, axis, r, color, teeth=12, thick=6.0, spokes=4, drive=None, turns=45.0, bore=0.24):
    """A toothed wheel, with holes between its spokes when it is a big one."""
    def draw():
        z = unit(axis)
        x = unit(np.cross((0, 1, 0), z)) if abs(z[1]) < 0.9 else X.copy()
        y = np.cross(z, x)
        o = np.asarray(at, float)
        n = teeth * 4
        out = []
        for i in range(n):
            q = math.tau * (i + 0.5) / n
            out.append(o + (x * math.cos(q) + y * math.sin(q)) * (r if i % 4 < 2 else r * 0.86))
        inner = [o + (x * math.cos(math.tau * (i + 0.5) / n) + y * math.sin(math.tau * (i + 0.5) / n)) * r * (0.66 if r > 26 else 0.02) for i in range(n)]
        h = z * thick / 2
        pts = [p + h for p in out] + [p - h for p in out] + [p + h for p in inner] + [p - h for p in inner]
        c = k.vary(color, 0.05)
        weight = k.ink
        smooth = [unit((p - o) / r + s * z * 0.8) for s in (1, -1) for p in out] + [unit(-(p - o) + s * z * 8) for s in (1, -1) for p in inner]
        w = lambda p: k.rot @ p + k.at  # noqa: E731
        for i in range(n):
            j = (i + 1) % n
            for f, way in (((i, j, j + 2 * n, i + 2 * n), z), ((i + n, j + n, j + 3 * n, i + 3 * n), -z), ((i, j, j + n, i + n), pts[i] - o), ((i + 2 * n, j + 2 * n, j + 3 * n, i + 3 * n), o - pts[i])):
                q = [pts[a] for a in f]
                m = np.cross(q[1] - q[0], q[2] - q[0])
                if m @ way < 0:
                    f, q = f[::-1], q[::-1]
                if np.linalg.norm(m) < 1e-4:
                    continue
                k.poly(q, c, grain=q[1] - q[0])
                if weight and r > 9:
                    k.hulls[k.model].append((np.array([w(p) for p in q]), np.array([k.rot @ smooth[a] for a in f]), weight, k.part))
        if r > 26:
            for i in range(spokes):
                q = math.tau * i / spokes + 0.3
                d = x * math.cos(q) + y * math.sin(q)
                k.board(o + d * r * 0.1, o + d * r * 0.7, r * 0.15, thick * 0.7, k.vary(color, 0.06), z, rough=0.1, ink=weight * 0.7)
        k.lathe([(r * bore, -thick * 0.9), (r * bore * 0.9, thick * 0.9)], 8, k.vary(METAL["iron"], 0.06), o, z, ink=weight * 0.6)
    if drive:
        with moving(k, drive, at, axis, turns=turns):
            draw()
    else:
        draw()


def crate(k, x, y, z, w, d, h, color=None, yaw=0.0):
    from kit import turn
    r = turn(Z, yaw)
    c = color or k.vary(WOOD[int(k.rng.integers(5))], 0.06)
    k.box((x, y, z + h / 2), (w, d, h), c, 0.6, rot=r)
    for s in (-1, 1):
        k.box(np.array([x, y, z + h * 0.5]) + r @ np.array([0, s * (d / 2 + 0.8), 0]), (w * 1.02, 1.8, h * 0.18), k.vary(c, 0.09), 0.3, rot=r, ink=0.25)


def legs(k, w, d, h, color, t=3.4):
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((sx * (w / 2 - t), sy * (d / 2 - t), h / 2), (t, t, h), k.vary(color, 0.06), 0.3)


def folding_chair(k, stripes=("#b8515a", "#d9c7a6"), slack=3.0, worn=0.0):
    """A lawn chair of bent pipe and woven bands. Its seat is 44 high, it looks along +X."""
    pipe = k.vary("#a9a3b4", 0.03)
    for s in (-1, 1):
        y = s * 27.0
        k.tube([(26, y, 0), (4, y, 24), (-14, y, 45), (-31, y, 96)], 1.7, pipe, 6, rough=0.01, ink=0.4)
        k.tube([(-24, y * 0.94, 0), (6, y * 0.94, 33), (25, y * 0.94, 46), (-15, y * 0.94, 45)], 1.6, pipe, 6, rough=0.01, ink=0.4)
        k.tube([(25, y * 1.05, 46), (24, y * 1.05, 63), (-18, y * 1.05, 64), (-22, y * 1.0, 62)], 1.7, pipe, 6, rough=0.01, ink=0.4)
        k.board((25, y * 1.05, 65), (-16, y * 1.05, 66), 5.5, 2.4, k.vary(WOOD[1], 0.05), ink=0.35)
    k.tube([(-31, -27, 96), (-32, 0, 98), (-31, 27, 96)], 1.7, pipe, 6, rough=0.01, ink=0.4)
    k.tube([(25, -26, 45), (25, 26, 45)], 1.6, pipe, 5, rough=0.01, ink=0.3)
    for i in range(6):          # bands from side to side, sagging where he sits
        x = 21 - i * 6.6
        if worn and k.rng.random() < worn:
            continue
        sag = slack * math.sin((i + 0.5) / 6 * math.pi)
        c = k.vary(stripes[i % 2], 0.05)
        for a, b in ((-26, -9), (-9, 9), (9, 26)):
            k.box((x, (a + b) / 2, 45.4 - sag * (1.0 if a == -9 else 0.45)), (5.6, b - a + 0.6, 0.9), c, 0.15, ink=0.15)
    for i in range(6):
        t = (i + 0.7) / 6.6
        c = k.vary(stripes[i % 2], 0.05)
        if worn and k.rng.random() < worn:
            continue
        p = np.array([-15 - 16.5 * t, 0, 47 + 47 * t])
        for a, b in ((-26, -9), (-9, 9), (9, 26)):
            k.box(p + (-slack * (0.8 if a == -9 else 0.3), (a + b) / 2, 0), (1.0, b - a + 0.6, 5.8), c, 0.15, ink=0.15)


def wooden_chair(k):
    """An old kitchen chair. Its seat is 45 high."""
    c = WOOD[int(k.rng.integers(5))]
    for sx, sy, h in ((18, 17, 44), (18, -17, 44), (-18, 17, 96), (-18, -17, 96)):
        k.tube([(sx * 1.08, sy * 1.06, 0), (sx, sy, 44), (sx - (4 if h > 50 else 0), sy, h)][:3 if h > 50 else 2], 2.0, k.vary(c, 0.05), 6, ink=0.4)
    k.box((0, 0, 45), (42, 40, 3), k.vary(c, 0.05), 0.4)
    for z in (62, 76, 90):
        k.board((-20.5, -17, z), (-20.5, 17, z), 7, 1.6, k.vary(c, 0.07), X, ink=0.35)


def mug(k, x, y, z, color="#4f8d8f", s=1.0):
    k.lathe([(4.2 * s, 0), (5 * s, 1 * s), (5.2 * s, 10 * s), (4.4 * s, 10 * s), (4.1 * s, 2 * s)], 9, k.vary(color, 0.04), (x, y, z), ink=0.3, caps=(True, True))
    k.tube([(x + 5 * s, y, z + 8.4 * s), (x + 8.6 * s, y, z + 7.4 * s), (x + 8.4 * s, y, z + 3.4 * s), (x + 5 * s, y, z + 2.4 * s)], 0.9 * s, color, 5, ink=0.2)


# ---------------------------------------------------------------- what Morrow invented

def toast_machine(k):
    """Two arms: one butters the bread, the other takes it off again."""
    k.box((0, 0, 32), (70, 44, 4), k.vary(WOOD[1], 0.05), 0.6)
    legs(k, 66, 40, 31, WOOD[0])
    k.box((0, 0, 40), (24, 18, 3), "#c79a5f", 0.8, shrink=(0.9, 0.9), ink=0.3)
    for s in (-1, 1):
        k.box((s * 26, 0, 44), (13, 16, 20), k.vary(METAL["green" if s > 0 else "red"], 0.05), 0.5)
        with moving(k, "Idle", (s * 26, 0, 58), Y, turns=0.0 if s > 0 else 11.25):
            k.tube([(s * 26, 0, 56), (s * 22, 0, 74), (s * 6, 0, 50)], 1.7, METAL["tin"], 5, ink=0.35)
            k.box((s * 5, 0, 45), (2, 10, 9), METAL["brass"], 0.2, ink=0.3)
    gear(k, (26, 10, 60), Y, 9, METAL["brass"], 8, 3)


def hummer(k):
    """It hums."""
    k.lathe([(17, 0), (19, 4), (19, 30), (14, 38), (6, 42)], 10, [METAL["teal"], METAL["teal"], METAL["brass"], METAL["brass"]], ink=0.5)
    k.lathe([(3, 0), (4, 14), (9, 26), (21, 36), (20, 34), (8, 24)], 10, k.vary(METAL["copper"], 0.04), (4, 0, 40), unit((0.5, 0, 1)), ink=0.5, caps=(False, False))
    for i in range(3):
        k.lathe([(2.4, 0), (2.4, 2.4)], 8, METAL["cream"], (18.6, -7 + i * 7, 22), X, ink=0.2)
    gear(k, (-20, 0, 18), X, 8, METAL["brass"], 9, 3)


def clock_tower(k):
    """A clock with too many hands."""
    c = k.vary(WOOD[2], 0.05)
    k.box((0, 0, 52), (34, 26, 104), c, 1.2, shrink=(0.86, 0.9))
    k.lathe([(19, 0), (19, 4)], 14, METAL["cream"], (15.5, 0, 82), X, ink=0.5)
    for i in range(7):
        q = i * 0.9 + 0.4
        with moving(k, "Idle", (21, 0, 82), X, turns=(5.625, 0, 0, -5.625, 0, 11.25, 0)[i]):
            k.board((20.4, 0, 82), (20.4 + i * 0.12, math.cos(q) * (8 + i), 82 + math.sin(q) * (8 + i)), 1.6, 0.6, METAL["iron"], X, rough=0, ink=0)
    k.box((0, 0, 107), (42, 34, 6), k.vary(c, 0.05), 0.8)
    k.lathe([(13, 0), (9, 10), (1, 24)], 4, k.vary(METAL["red"], 0.05), (0, 0, 110), spin=0.785, ink=0.4)


def walking_pot(k):
    """A teapot that was meant to come when called."""
    k.lathe([(6, 30), (19, 34), (24, 46), (20, 58), (9, 64), (3, 66), (4, 70)], 10, [METAL["blue"], METAL["blue"], METAL["cream"], METAL["blue"]], ink=0.5)
    k.tube([(20, 0, 44), (34, 0, 50), (40, 0, 62)], [5, 3.4, 2.6], METAL["blue"], 6, ink=0.4)
    k.tube([(-20, 0, 56), (-34, 0, 54), (-33, 0, 40), (-21, 0, 38)], 1.8, METAL["blue"], 5, ink=0.3)
    for i in range(5):
        q = math.tau * i / 5
        d = np.array([math.cos(q), math.sin(q), 0])
        k.tube([d * 12 + (0, 0, 34), d * 30 + (0, 0, 27), d * (32 + i % 2 * 6)], 1.5, METAL["brass"], 5, ink=0.35)
        k.box(d * (34 + i % 2 * 6) + (0, 0, 2), (9, 6, 4), "#6b4038", 0.3, ink=0.35)


def umbrella(k):
    """For catching rain. There has not been any."""
    k.tube([(0, 0, 0), (2, 0, 60), (0, 1, 118)], 1.6, WOOD[0], 6, ink=0.4)
    n = 8
    rim = [(math.cos(math.tau * i / n) * 52, math.sin(math.tau * i / n) * 52, 140 + (i % 2) * 5) for i in range(n)]
    col = (METAL["red"], METAL["cream"])
    for i in range(n):
        if i == 5:
            continue
        a, b = rim[i], rim[(i + 1) % n]
        for s in (0, 1):
            k.poly([(0, 0, 116 + s * 0.8), a, b], np.asarray(rgb(col[i % 2])) * (1 - 0.2 * s), out=(0, 0, 1 - 2 * s))
        k.tube([(0, 0, 114), a], 0.8, METAL["iron"], 4, ink=0.3)


def ladder(k):
    """It goes up. Then it stops."""
    for s in (-1, 1):
        k.tube([(s * 15, 0, -6), (s * 14, 3, 120), (s * 12, 5, 232)], 2.6, k.vary(WOOD[3], 0.05), 6, ink=0.5)
    for i in range(9):
        k.tube([(-14, 1 + i * 0.4, 18 + i * 25), (14, 1 + i * 0.4, 18 + i * 25 + k.rng.uniform(-2, 2))], 1.8, k.vary(WOOD[1], 0.07), 5, ink=0.4)
    k.tube([(18, 0, -6), (15, -52, 60), (0, -4, 170)], 2.2, WOOD[2], 5, ink=0.4)


def crank_box(k):
    c = METAL[("green", "red", "teal", "blue")[int(k.rng.integers(4))]]
    k.box((0, 0, 24), (40, 34, 40), k.vary(c, 0.06), 0.8)
    k.box((0, 0, 46), (44, 38, 4), k.vary(WOOD[1], 0.05), 0.5)
    with moving(k, "Idle", (22, 0, 28), X, turns=float(k.rng.choice((-22.5, 0, 0, 11.25)))):
        k.tube([(20, 0, 28), (30, 0, 28), (30, 0, 42), (40, 0, 42)], 1.7, METAL["iron"], 5, ink=0.35)
        k.lathe([(3, 0), (3.4, 9)], 7, WOOD[3], (38, 0, 42), X, ink=0.3)
    gear(k, (-8, 18, 28), Y, 12, METAL["brass"], 10, 3)
    gear(k, (10, 18.5, 20), Y, 8, METAL["copper"], 8, 3)


def horn(k):
    """A thing for listening to the sun."""
    k.box((0, 0, 14), (40, 40, 28), k.vary(WOOD[0], 0.06), 0.8)
    k.lathe([(3, 0), (5, 26), (12, 52), (30, 74), (48, 84), (46, 82), (28, 70), (8, 46)], 12, [METAL["brass"]] * 4 + ["#7c5a2e"] * 3, (0, 0, 28), unit((0.75, 0.2, 0.62)), ink=0.6, caps=(False, False))


def cage(k):
    """A cog in a birdcage. It never sang."""
    k.lathe([(22, 0), (22, 4)], 12, METAL["brass"], ink=0.4)
    for i in range(10):
        q = math.tau * i / 10
        c, s = math.cos(q) * 20, math.sin(q) * 20
        k.tube([(c, s, 3), (c, s, 44), (c * 0.6, s * 0.6, 58), (0, 0, 64)], 0.8, METAL["brass"], 4, ink=0.25)
    gear(k, (0, 0, 24), unit((0.3, 0.2, 1)), 11, METAL["copper"], 9, 3, drive="Idle", turns=22.5)


def wheel_stack(k):
    z = 0
    for i in range(int(k.rng.integers(3, 6))):
        r = k.rng.uniform(17, 34)
        gear(k, (k.rng.normal(0, 3), k.rng.normal(0, 3), z + 4), unit((k.rng.normal(0, 0.06), k.rng.normal(0, 0.06), 1)), r, METAL[("brass", "copper", "tin", "green", "iron")[int(k.rng.integers(5))]], int(r / 2.4) + 3, 6)
        z += 7.5


def crates(k):
    crate(k, 0, 0, 0, 44, 38, 34, yaw=k.rng.uniform(-8, 8))
    if k.rng.random() < 0.7:
        crate(k, k.rng.uniform(-5, 5), k.rng.uniform(-4, 4), 34, 34, 30, 26, yaw=k.rng.uniform(-30, 30))
    crate(k, k.rng.uniform(40, 50), k.rng.uniform(-12, 12), 0, 32, 30, 26, yaw=k.rng.uniform(-30, 30))


def barrel(k):
    k.lathe([(17, 0), (21, 14), (22, 26), (21, 40), (17, 54)], 11, [k.vary(WOOD[i % 5], 0.05) for i in range(4)], ink=0.5)
    for z, r in ((10, 20.4), (44, 20.4)):
        k.lathe([(r, z), (r + 0.4, z + 4)], 11, METAL["iron"], ink=0.2, caps=(False, False))
    for i in range(int(k.rng.integers(2, 6))):
        q = k.rng.uniform(0, 6)
        d = np.array([math.cos(q), math.sin(q), 0])
        k.tube([d * 6 + (0, 0, 20), d * 14 + (0, 0, k.rng.uniform(78, 124))], 1.5, k.vary(METAL[("tin", "brass", "iron")[i % 3]], 0.05), 5, ink=0.35)


def wheel_barrow(k):
    k.box((0, 0, 34), (62, 40, 22), k.vary(METAL["green"], 0.06), 1.0, shrink=(1.25, 1.2))
    gear(k, (46, 0, 16), Y, 16, WOOD[3], 12, 6, bore=0.18)
    for s in (-1, 1):
        k.tube([(48, s * 7, 16), (0, s * 17, 26), (-62, s * 22, 44)], 2.2, WOOD[1], 6, ink=0.4)
        k.tube([(-18, s * 18, 26), (-22, s * 19, 0)], 2.0, METAL["iron"], 5, ink=0.35)
    for _ in range(5):
        k.blob((k.rng.uniform(-22, 22), k.rng.uniform(-12, 12), 46), k.rng.uniform(6, 11, 3), METAL[("brass", "copper", "tin")[int(k.rng.integers(3))]], 0.25, detail=0, ink=0.3)


def whirl(k, high=150.0):
    """A pole with something on it that turns, for no reason."""
    k.tube([(0, 0, -8), (2, 1, high * 0.5), (0, 0, high)], [3.4, 2.8, 2.2], k.vary(WOOD[2], 0.05), 6, ink=0.45)
    ax = unit((0.8, 0.6, 0))
    with moving(k, "Idle", ax * 8 + (0, 0, high), ax, turns=float(k.rng.choice((33.75, -22.5, 45, 16.875)))):
        n = int(k.rng.integers(4, 7))
        side = np.cross(ax, Z)
        for i in range(n):
            q = math.tau * i / n
            d = side * math.cos(q) + Z * math.sin(q)
            e = np.cross(ax, d)
            c = METAL[("red", "cream", "teal", "brass")[i % 4]]
            o = ax * 8 + (0, 0, high)
            for s in (-1, 1):
                k.poly([o + d * 4 + ax * s * 0.4, o + d * 27 + e * 3 + ax * (s * 0.4 + 2), o + d * 25 + e * 15 + ax * (s * 0.4 + 5), o + d * 7 + e * 8 + ax * (s * 0.4 + 2)], k.vary(c, 0.04), out=ax * s)
        k.lathe([(4, -4), (4, 6), (1, 10)], 7, METAL["iron"], ax * 8 + (0, 0, high), ax, ink=0.35)


def wheelless(k):
    """A bicycle for people who like where they are."""
    c = METAL["red"]
    k.tube([(-34, 0, 30), (-8, 0, 62), (30, 0, 66), (4, 0, 30), (-34, 0, 30)], 1.9, c, 6, ink=0.4)
    k.tube([(-8, 0, 62), (4, 0, 30)], 1.8, c, 6, ink=0.35)
    k.tube([(38, 0, 30), (30, 0, 66), (26, 0, 80), (34, -14, 82)], 1.8, METAL["tin"], 6, ink=0.35)
    k.tube([(26, 0, 80), (34, 14, 82)], 1.8, METAL["tin"], 6, ink=0.35)
    k.blob((-10, 0, 70), (14, 6, 4), "#5a3b3a", 0.08, ink=0.35)
    k.box((-34, 0, 14), (12, 12, 30), WOOD[1], 0.5)
    k.box((38, 0, 14), (12, 12, 30), WOOD[3], 0.5)
    gear(k, (4, 0, 30), Y, 11, METAL["brass"], 10, 2.5)


INVENTIONS = [toast_machine, hummer, clock_tower, walking_pot, umbrella, ladder, crank_box, horn, cage, wheel_stack, crates, barrel, wheel_barrow, whirl, wheelless]
SIZES = {toast_machine: 44, hummer: 26, clock_tower: 26, walking_pot: 44, umbrella: 40, ladder: 40, crank_box: 42, horn: 44, cage: 24, wheel_stack: 36, crates: 56, barrel: 24, wheel_barrow: 62, whirl: 18, wheelless: 46}


def scrap(k):
    """Small stuff that lies in the grass: a cog, a pipe, a spring, a plank."""
    kind = int(k.rng.integers(5))
    c = METAL[("brass", "copper", "tin", "green", "iron", "red", "cream")[int(k.rng.integers(7))]]
    if kind == 0:
        gear(k, (0, 0, 3), unit((k.rng.normal(0, 0.25), k.rng.normal(0, 0.25), 1)), k.rng.uniform(8, 20), c, int(k.rng.integers(8, 13)), 3.5)
    elif kind == 1:
        a = k.rng.uniform(18, 46)
        k.tube([(-a, 0, 3), (0, k.rng.uniform(-6, 6), 4), (a, 0, 3)], k.rng.uniform(1.6, 3.6), c, 6, ink=0.35)
    elif kind == 2:
        n = 26
        k.tube([(-14 + i * 1.1, math.cos(i * 0.9) * 5, 6 + math.sin(i * 0.9) * 5) for i in range(n)], 0.8, c, 4, ink=0.25)
    elif kind == 3:
        k.board((-34, 0, 2.5), (k.rng.uniform(16, 44), 6, 3.5), 11, 2.6, k.vary(WOOD[int(k.rng.integers(5))], 0.08), ink=0.35)
    else:
        k.lathe([(7, 0), (8, 2), (8, 13), (5, 15), (3, 20), (3.4, 22)], 9, c, unit((1, 0.2, 0.1)) * -8 + (0, 0, 7), unit((1, 0.2, 0.05)), ink=0.35)


# ---------------------------------------------------------------- places

def shed(k):
    """Half a house: a roof on posts, a back wall of doors and window frames, a workbench."""
    floor = 9.0
    for i in range(9):
        k.board((-120 + i * 30, -150, floor), (-120 + i * 30, 150 + k.rng.uniform(-8, 8), floor), 28, 5, k.vary(WOOD[i % 5], 0.05), ink=0.35)
    posts = [(128, -140, 236), (128, 140, 228), (-128, -140, 172), (-128, 140, 178), (128, 10, 240)]
    for x, y, h in posts:
        k.tube([(x, y, -12), (x + k.rng.uniform(-3, 3), y, h * 0.5), (x, y, h)], [7.5, 6.6, 6], k.vary(WOOD[2], 0.05), 7, rough=0.08, ink=0.6)
        k.block((x - 9, y - 9, -20), (x + 9, y + 9, h))
    k.board((128, -166, 238), (128, 170, 232), 13, 13, k.vary(WOOD[1], 0.05), ink=0.5)
    k.board((-128, -166, 176), (-128, 166, 180), 13, 13, k.vary(WOOD[1], 0.05), ink=0.5)
    for i in range(12):         # the roof: whatever was flat
        y = -168 + i * 30.5
        c = k.vary((METAL["green"], WOOD[0], METAL["tin"], WOOD[3], METAL["red"], WOOD[2], METAL["teal"])[(i * 3) % 7], 0.06)
        lift = k.rng.uniform(0, 5)
        k.board((168 + k.rng.uniform(-12, 14), y, 253 + lift), (-168 + k.rng.uniform(-10, 10), y + k.rng.uniform(-3, 3), 178 + lift), 34, 3.6, c, ink=0.45)
    # the back wall: two doors that lead nowhere, a window frame, boards
    x = -136
    for y0, w, h, c, kind in ((-142, 74, 158, METAL["teal"], "door"), (-62, 40, 150, WOOD[3], "boards"), (-18, 72, 156, METAL["red"], "door"), (58, 84, 150, WOOD[1], "window")):
        if kind == "window":
            for a, b, d, e in ((y0, y0 + w, 0, 62), (y0, y0 + w, 132, h), (y0, y0 + 10, 62, 132), (y0 + w - 10, y0 + w, 62, 132), (y0 + w / 2 - 3, y0 + w / 2 + 3, 62, 132)):
                k.box((x, (a + b) / 2, floor + (d + e) / 2), (7, b - a, e - d), k.vary(c, 0.06), 0.4)
        elif kind == "boards":
            for i in range(3):
                k.box((x, y0 + 7 + i * 13, floor + h / 2 + k.rng.uniform(-8, 8)), (5, 12, h), k.vary(c, 0.08), 0.6)
        else:
            k.box((x, y0 + w / 2, floor + h / 2), (6, w, h), k.vary(c, 0.03), 0.5)
            for z in (0.27, 0.73):
                k.box((x + 3.6, y0 + w / 2, floor + h * z), (2, w * 0.66, h * 0.34), k.vary(c, 0.1), 0.3, ink=0.3)
            k.lathe([(2.6, 0), (3.4, 4), (1, 6)], 7, METAL["brass"], (x + 4, y0 + w - 9, floor + h * 0.48), X, ink=0.25)
        k.block((x - 8, y0, 0), (x + 8, y0 + w, h))
    # the workbench
    k.box((-88, 10, floor + 82), (62, 208, 7), k.vary(WOOD[3], 0.03), 0.8, ink=0.55)
    for y in (-84, 104):
        k.box((-88, y, floor + 40), (52, 9, 80), k.vary(WOOD[2], 0.05), 0.6)
    k.board((-88, -84, floor + 22), (-88, 104, floor + 22), 40, 4, k.vary(WOOD[0], 0.05))
    k.block((-120, -96, 0), (-56, 116, 96))
    t = floor + 86
    k.box((-66, -72, t + 8), (18, 13, 16), METAL["iron"], 0.5)       # a vice
    k.tube([(-54, -72, t + 8), (-38, -72, t + 8)], 1.7, METAL["tin"], 6, ink=0.3)
    gear(k, (-84, -26, t + 22), unit((1, 0.15, 0)), 21, METAL["brass"], 14, 5, drive="Idle", turns=11.25)
    k.box((-84, -26, t + 6), (14, 9, 12), WOOD[0], 0.4)
    gear(k, (-86, 12, t + 17), unit((1, 0.15, 0)), 15, METAL["copper"], 10, 5, drive="Idle", turns=-16.875)
    k.box((-86, 12, t + 4), (12, 8, 8), WOOD[0], 0.4)
    for i, c in enumerate(("#4f8d8f", "#b8515a", "#d3bf9f")):
        mug(k, -74 + i * 3, 38 + i * 15, t, c, 0.9)
    k.box((-92, 92, t + 2), (30, 24, 4), "#e0cfae", 1.0, ink=0.3)      # a pile of drawings
    k.sheet(lambda u, v: (-60 + u * 34 + 3 * v, 60 + v * 40, t + 0.8 + 2.5 * u * v), 2, 2, "#e8d9bb")
    k.lathe([(5, 0), (5, 14)], 9, METAL["red"], (-104, 62, t), ink=0.3)
    for i in range(5):
        k.tube([(-104, 62, t + 6), (-104 + k.rng.uniform(-6, 6), 62 + k.rng.uniform(-6, 6), t + 26 + k.rng.uniform(0, 8))], 0.8, (METAL["brass"], WOOD[3], METAL["tin"])[i % 3], 4, ink=0.2)
    # tools on the wall, one shadow painted where a tool is missing
    for i in range(6):
        y = -128 + i * 11
        k.tube([(x + 6, y, floor + 150), (x + 6, y, floor + 128 - i % 3 * 5)], 1.2, WOOD[3], 5, ink=0.25)
        k.box((x + 6, y, floor + 126 - i % 3 * 5), (3, 7 - i % 2 * 3, 7), METAL["tin"], 0.3, ink=0.3)
    # a string of small lights, none of them on
    for i in range(9):
        y = -140 + i * 35
        k.blob((134, y, 216 - 14 * math.sin((i % 4) / 4 * math.pi)), (3, 3, 4.4), METAL[("cream", "red", "teal", "brass")[i % 4]], 0.05, ink=0.25, detail=0)


def mast(k):
    """High enough to be seen above the trees from far away."""
    k.tube([(0, 0, -20), (6, 4, 500), (0, -3, 1050), (4, 0, 1560)], [15, 12, 8, 4.5], k.vary(WOOD[2], 0.04), 8, rough=0.05, ink=1.1)
    k.block((-15, -15, -20), (15, 15, 300))
    for i in range(16):
        s = 1 if i % 2 else -1
        k.tube([(-22 * s, 0, 40 + i * 32), (22 * s, 3, 40 + i * 32)], 2.4, k.vary(WOOD[3], 0.06), 5, ink=0.5)
    ax = unit((1, 0.35, 0))
    for z, r, n, speed, colors in ((1540, 150, 6, 11.25, ("red", "cream")), (1240, 96, 5, -16.875, ("teal", "brass")), (980, 60, 7, 22.5, ("cream", "blue"))):
        o = ax * 26 + (0, 0, z)
        k.tube([(0, 0, z), o], 5, METAL["iron"], 6, ink=0.7)
        with moving(k, "Idle", o, ax, turns=speed):
            side = np.cross(ax, Z)
            for i in range(n):
                q = math.tau * i / n
                d = side * math.cos(q) + Z * math.sin(q)
                e = np.cross(ax, d)
                k.tube([o, o + d * r], 2.6, WOOD[1], 5, ink=0.8)
                for s in (-1, 1):
                    k.poly([o + d * r * 0.3 + ax * s, o + d * r + ax * s, o + d * r * 0.92 + e * r * 0.42 + ax * (s + 8), o + d * r * 0.36 + e * r * 0.22 + ax * (s + 4)], k.vary(METAL[colors[i % 2]], 0.04), out=ax * s)
            k.lathe([(9, -6), (9, 8), (2, 18)], 8, METAL["brass"], o, ax, ink=0.7)
    for q in (0.3, 2.4, 4.5):
        k.tube([(0, 0, 900), (math.cos(q) * 200, math.sin(q) * 200, 440), (math.cos(q) * 420, math.sin(q) * 420, 0)], 1.2, METAL["iron"], 4, ink=0.8)


def sign(k, yaw, tries=3):
    """An arrow, painted more than once."""
    from kit import turn
    k.tube([(0, 0, -10), (2, 0, 60), (0, 0, 128)], [4.4, 4, 3.4], k.vary(WOOD[2], 0.06), 6, rough=0.08, ink=0.5)
    r = turn(Z, yaw)
    for i in range(tries):
        a = turn(X, (-9, 5, -3)[i])
        z = 112 - i * 25
        pts = [(-26, 0, -9), (30, 0, -9), (30, 0, -15), (47, 0, 0), (30, 0, 15), (30, 0, 9), (-26, 0, 9)]
        c = METAL[("cream", "red", "teal")[i]]
        for s in (-1, 1):
            q = [r @ (a @ np.array([x, s * 1.6 - 4.6, h])) + (0, 0, z) for x, _, h in pts]
            k.poly([q[0], q[1], q[5], q[6]], k.vary(c, 0.05), out=r @ np.array([0, s, 0]))
            k.poly([q[2], q[3], q[4]], k.vary(c, 0.05), out=r @ np.array([0, s, 0]))
        front, back = ([r @ (a @ np.array([x, s * 1.6 - 4.6, h])) + (0, 0, z) for x, _, h in pts] for s in (-1, 1))
        k.body(front + back, [(j, (j + 1) % 7, (j + 1) % 7 + 7, j + 7) for j in range(7)], k.vary(WOOD[1], 0.05), ink=0.4)


def signpost(k, boards):
    """Boards that can be read, from both sides. boards: words, where they point, colour."""
    import letters
    from kit import turn
    k.tube([(0, 0, -10), (3, 1, 90), (-1, 0, 172), (1, 0, 236)], [5.4, 5, 4.4, 3.6], k.vary(WOOD[2], 0.06), 7, rough=0.08, ink=0.5)
    for i, (words, yaw, color) in enumerate(boards):
        r = turn(Z, yaw) @ turn((0, 1, 0), float(k.rng.uniform(-4, 4)))
        z, high = 214 - i * 34, 13.0
        strokes, wide = letters.MORROW.strokes(words, 15.0, k.rng)
        long = wide + 26
        edge = [(-16, -high), (long, -high), (long, -high - 5), (long + 24, 0), (long, high + 5), (long, high), (-16, high)]
        put = lambda x, y, h: r @ np.array([x, y, h]) + (0, 0, z)      # noqa: E731,B023
        for s in (-1, 1):
            q = [put(x, s * 1.7 - 6.2, h) for x, h in edge]
            c, out = k.vary(METAL[color], 0.04), r @ np.array([0, s, 0])
            k.poly([q[0], q[1], q[5], q[6]], c, out=out)
            k.poly([q[2], q[3], q[4]], c, out=out)
            for line in strokes:
                pts = np.array([(4 + (x if s > 0 else wide - x), -y - 7.0) for x, y in line])
                for a, b in zip(pts, pts[1:]):
                    d = b - a
                    n = np.array([-d[1], d[0]]) / max(float(np.hypot(*d)), 1e-3) * 1.25
                    along = d / max(float(np.hypot(*d)), 1e-3) * 0.5
                    k.poly([put(x, s * 2.1 - 6.2, h) for x, h in (a - n - along, b - n + along, b + n + along, a + n - along)], rgb("#2a1a26"), out=out)
        front, back = ([put(x, s * 1.7 - 6.2, h) for x, h in edge] for s in (-1, 1))
        k.body(front + back, [(j, (j + 1) % 7, (j + 1) % 7 + 7, j + 7) for j in range(7)], k.vary(WOOD[1], 0.05), ink=0.45)


def workshop(k):
    cx, cy = where.WORKSHOP
    k.into("QuestShed", 0.5)
    shed_at = where.ahead(where.CHAIR, where.CHAIR_YAW + 180, 360, 40)
    on(k, *shed_at, where.CHAIR_YAW + 6, sink=4)
    shed(k)
    k.into("QuestChair", 0.45)
    on(k, *where.CHAIR, where.CHAIR_YAW)
    folding_chair(k)
    k.block((-26, -30, 0), (28, 30, 90))
    # The rock, in the middle of a neat ring of nothing.
    k.into("QuestRock", 0.6)
    on(k, *where.ROCK, 20)
    k.blob((0, 0, 11), (24, 19, 17), "#857f92", 0.13, detail=1, flat=-3)
    # An upturned bucket with the mug's friends
    k.into("QuestYard", 0.45)
    on(k, *where.ahead(where.CHAIR, where.CHAIR_YAW, 12, 62), 0)
    k.lathe([(13, 0), (16, 26)], 10, METAL["tin"], ink=0.45)
    k.lathe([(17, 26), (17, 28)], 10, k.vary(WOOD[3], 0.04), ink=0.3)
    # Everything else he has tried: nearer things stand upright, further ones have sunk in and leaned over.
    r = k.rng
    taken = [(where.CHAIR, 170.0), (where.ROCK, 130.0), (shed_at, 230.0), (where.ahead(where.WORKSHOP, 200, 620), 60.0), (where.ahead(where.CHAIR, where.CHAIR_YAW, 40, 130), 60)]
    paths = [((1200, 4080), where.ROCK), (where.HILL, where.ROCK), (where.CRYSTALS, where.ROCK), (where.BENCH, where.ROCK), (where.INVENTION, where.ROCK)]
    order = 0

    def free(p, s):
        if any(math.dist(p, q) < s + t for q, t in taken):
            return False
        for a, b in paths:
            a, b, q = np.array(a), np.array(b), np.array(p)
            t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            if np.linalg.norm(a + (b - a) * t - q) < s + 78:
                return False
        return True
    from kit import turn
    for ring, (near, far, count) in enumerate(((180, 430, 13), (400, 700, 26), (640, 940, 34))):
        got = 0
        for _ in range(2500):
            if got == count:
                break
            what = INVENTIONS[order % len(INVENTIONS)]
            q, d = r.uniform(0, math.tau), r.uniform(near, far)
            p = (cx - 60 + math.cos(q) * d, cy + math.sin(q) * d)
            if not free(p, SIZES[what]):
                continue
            tilt = turn((r.normal(), r.normal(), 0.01), r.uniform(0, (2, 7, 20)[ring]))
            on(k, *p, r.uniform(0, 360), sink=(0, 4, 14)[ring] * r.uniform(0.4, 1.4), tilt=tilt)
            k.into("QuestYard" if ring < 2 else "QuestHeap", (0.42, 0.42, 0.5)[ring])
            what(k)
            k.block((-SIZES[what] * 0.6,) * 2 + (0,), (SIZES[what] * 0.6,) * 2 + (70,))
            taken.append((p, SIZES[what] * 0.85))
            got += 1
            order += 1 + int(r.integers(3))
    k.into("QuestScrap", 0.35)
    for _ in range(170):
        q, d = r.uniform(0, math.tau), 150 + 860 * r.random() ** 0.8
        p = (cx - 60 + math.cos(q) * d, cy + math.sin(q) * d)
        if math.dist(p, where.CHAIR) > 90 and math.dist(p, where.ROCK) > 90 and math.dist(p, shed_at) > 190:
            on(k, *p, r.uniform(0, 360), sink=r.uniform(0, 3))
            scrap(k)
    k.into("QuestMast", 0.9)
    on(k, *where.ahead(where.WORKSHOP, 200, 620), 25)
    mast(k)


def on_the_way(k):
    """Between the mushroom and the workshop: arrows that disagree a little, chairs that nobody has sat in for ages."""
    k.into("QuestWay", 0.45)
    goal = where.WORKSHOP
    for x, y, off in ((1880, 4230, 4), (520, 4080, -6), (-700, 4060, 3)):
        yaw = where.yaw_to((x, y), goal)
        on(k, x, y, 0, sink=3, tilt=lean(k, 6))
        sign(k, yaw + off)
    for (x, y), yaw in (((1250, 4420), 60.0), ((60, 3640), -80.0), ((-980, 4330), where.WATCH)):
        on(k, x, y, yaw, sink=2, tilt=lean(k, 5))
        (wooden_chair if x > 0 else lambda q: folding_chair(q, ("#5f8f9a", "#d9c7a6"), 7.0, 0.35))(k)
        k.block((-22, -22, 0), (22, 22, 60))


def build(k):
    import fields
    import machine
    workshop(k)
    on_the_way(k)
    looks = {"QuestMast": {"FogScale": 0.8}, **machine.build(k), **fields.build(k)}
    k.into("QuestPost", 0.5)
    post = where.ahead(where.TOP, -79.0, 330.0)
    on(k, *post, 0, sink=3)
    signpost(k, [(words, where.yaw_to(post, goal), color) for words, goal, color in (("CRYSTALS", where.CRYSTALS, "cream"), ("THE BIG ONE", where.INVENTION, "teal"), ("MY ROCK, WATER", where.BENCH, "cream"), ("TOMORROW", where.MACHINE, "red"))])
    k.block((-7, -7, 0), (7, 7, 200))
    company(k)
    keepsake(k)
    looks["QuestRockChairs"] = {"ShowAt": "Quest", "ShowFrom": 9, "ShowTo": 99}
    looks["QuestKeepsake"] = {"ShowAt": "Keepsake", "ShowFrom": 1, "ShowTo": 9, "Everywhere": 1}
    return looks


def company(k):
    """Later there are more chairs beside the rock. One of them is for her."""
    k.into("QuestRockChairs", 0.45)
    on(k, *where.MARKS["friend_rock"][:2], where.CHAIR_YAW + 4)
    folding_chair(k, ("#8a6aa8", "#d9c7a6"), 4.0, 0.0)
    on(k, *where.ahead(where.CHAIR, where.CHAIR_YAW, 0.0, 130.0), where.CHAIR_YAW - 3)
    folding_chair(k, ("#5f8f9a", "#d9c7a6"), 4.0, 0.0)
    on(k, *where.ahead(where.CHAIR, where.CHAIR_YAW, 30.0, -62.0), 0)
    for i, c in enumerate(("#b8515a", "#4f8d8f")):
        mug(k, i * 13, i * 9, 0, c, 0.9)


class Larger:
    """The kit, drawing everything a little larger."""

    def __init__(self, k, by): self.k, self.by, self.vary, self.rng = k, by, k.vary, k.rng
    def board(self, a, b, w, t, *more, **k): self.k.board(np.multiply(a, self.by), np.multiply(b, self.by), w * self.by, t * self.by, *more, **k)
    def tube(self, pts, r, *more, **k): self.k.tube([np.multiply(p, self.by) for p in pts], np.multiply(r, self.by).tolist(), *more, **k)
    def lathe(self, rings, n, color, at=(0, 0, 0), *more, **k): self.k.lathe([(r * self.by, h * self.by) for r, h in rings], n, color, np.multiply(at, self.by), *more, **k)
    def poly(self, pts, *more, **k): self.k.poly([np.multiply(p, self.by) for p in pts], *more, **k)


KEEPSAKE = (272.0, 158.0, 56.4)       # on the shelf, in the space of the cabin


def cabin():
    import json
    with open(os.path.join(where.ROOT, "SourceArt", "home.json")) as f:
        return json.load(f)["site"]


def at_home(site, x, y, z):
    c, s = math.cos(math.radians(site["yaw"])), math.sin(math.radians(site["yaw"]))
    return site["at"][0] + x * c - y * s, site["at"][1] + x * s + y * c, site["at"][2] + z


def keepsake(k):
    """The first Tomorrow Machine, made to see whether it could be made. It stands on her shelf at home, and one gear still turns."""
    site = cabin()
    k.into("QuestKeepsake", 0.22)
    k.place(*at_home(site, *KEEPSAKE), site["yaw"] + 214.0)
    k_ = Larger(k, 1.24)
    k_.board((-9, 0, 0.9), (9, 0, 0.9), 12, 1.8, WOOD[1], ink=0.3)
    for a in (-1, 1):
        for b in (-1, 1):
            k_.tube([(b * 6.4, a * 4.6, 1.5), (b * 0.7, a * 4.0, 25)], [0.62, 0.5], WOOD[2], 6, ink=0.3)
    k_.tube([(0, -6.4, 25.2), (0, 6.4, 25.0)], 0.6, WOOD[0], 6, ink=0.3)
    gear(k, np.multiply((0.4, 2.6, 11.5), k_.by), Y, 6.2 * k_.by, METAL["brass"], 13, 1.4 * k_.by, spokes=5, drive="Idle", turns=22.5, bore=0.16)
    gear(k, np.multiply((6.4, 2.6, 5.0), k_.by), Y, 2.9 * k_.by, METAL["copper"], 8, 1.2 * k_.by)
    k_.tube([(0.4, 0.6, 11.5), (0.4, 5.0, 11.5)], 0.45, METAL["iron"], 6, ink=0.2)
    way = np.array([0.80, 0.0, 0.60])
    k_.lathe([(1.0, -4.6), (1.2, -1), (1.5, -0.8), (1.7, 4.4), (2.3, 4.8), (2.3, 6.0)], 10, [METAL["copper"], METAL["teal"], METAL["teal"], METAL["brass"], METAL["brass"]], (0.4, -2.0, 16.4), way, ink=0.3)
    k_.lathe([(2.0, 6.0), (1.6, 6.2)], 10, "#f7d9c0", (0.4, -2.0, 16.4), way, ink=0, glow=0.5)
    for i, (at, color) in enumerate(((-4.2, "#d6a5ff"), (-1.4, "#ffb3cf"), (1.4, "#a9b9ff"), (4.2, "#9fd6ea"))):
        k_.tube([(0, at, 25), (0, at, 22.2 - i % 2)], 0.12, METAL["cream"], 4, ink=0.1)
        k_.lathe([(0.2, 0), (0.75, 1.0), (0.6, 2.2), (0.1, 3.2)], 6, color, (0, at, 19.2 - i % 2), ink=0.2, glow=0.4)
    k_.lathe([(2.6, -0.2), (2.9, 0), (2.6, 0.2)], 12, METAL["brass"], (1.4, 0, 28.0), unit((0.8, 0.1, 0.5)), ink=0.3, caps=(False, False))
    k_.lathe([(2.55, -0.1), (2.55, 0.1)], 12, "#fff1dc", (1.4, 0, 28.0), unit((0.8, 0.1, 0.5)), ink=0, glow=0.7)
    k_.tube([(0, 0, 25.2), (1.2, 0, 27)], 0.3, METAL["iron"], 5, ink=0.2)
    k_.tube([(5.5, -4.2, 2), (7.2, -6.2, 3.4), (9.6, -6.8, 1.2)], 0.12, METAL["cream"], 4, ink=0.1)      # the tag
    k_.poly([(9.0, -9.6, 1.0), (13.4, -8.4, 0.4), (12.6, -5.4, 0.6), (8.4, -6.4, 1.3)], "#ead9b6", out=Z)


def solids(k):
    """What stops the player. It lies on the ground at rest, where she really walks."""
    from solid import boxes
    out = []
    for low, high in k.blocks:
        x, y = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
        drop = where.GROUND.drawn(x, y) - where.GROUND.height(x, y)
        out.append((low - (0, 0, drop), high - (0, 0, drop)))
    v, t = boxes(out)
    m = np.zeros((len(v), 6), np.float32)
    m[:, :v.shape[1]] = v[:, :6]
    return [("CollisionQuest", "", m, t)]


def views():
    """Where the camera goes for a moment: place, pitch and yaw, as in SourceArt/Home/home.json."""
    toward = where.yaw_to(where.CRYSTAL, where.CRYSTALS)

    def seen(p, up, at, high):
        z, tz = where.GROUND.drawn(*p) + up, where.GROUND.drawn(*at[:2]) + high
        return [round(float(v), 1) for v in (*p, z, math.degrees(math.atan2(tz - z, math.dist(p, at[:2]))), where.yaw_to(p, at))]
    x, y, z = KEEPSAKE
    site = cabin()
    eye, to = at_home(site, x - 78.0, y - 12.0, z + 34.0), at_home(site, x, y + 1.0, z + 15.0)
    shelf = [round(float(v), 1) for v in (*eye, math.degrees(math.atan2(to[2] - eye[2], math.dist(eye[:2], to[:2]))), where.yaw_to(eye, to))]
    return {"Keepsake": shelf, "Machine": seen(where.ahead(where.MACHINE, where.WATCH + 152.0, 700.0), 185.0, where.MACHINE, 250.0),
            "Crystal": seen(where.ahead(where.CRYSTAL, toward - 18.0, 440.0), 190.0, where.CRYSTAL, 120.0)}


def paint_shadows(k):
    """The shadows of the new things, on a map of their own: the forest's map is also used by the forest at home."""
    from PIL import Image, ImageDraw
    n, over = 2048, 2
    (x0, y0), half = SHADE_AT, SHADE_HALF
    sheet = Image.new("L", (n * over, n * over))
    pen = ImageDraw.Draw(sheet)
    sx, sy, sz = where.SUN
    for name, faces in k.models.items():
        if name.startswith(("QuestFloat", "QuestRay", "QuestGlow", "QuestPrism", "QuestMotes", "QuestBread", "QuestStone", "QuestInvite")):
            continue
        for f in faces:
            x = f.p[:, 0] - sx / sz * f.p[:, 2]
            y = f.p[:, 1] - sy / sz * f.p[:, 2]
            u, v = ((x - x0) / half + 1) * 0.5 * n * over, ((y - y0) / half + 1) * 0.5 * n * over
            pen.polygon(list(zip(u.tolist(), v.tolist())), fill=235)
    sheet.resize((n, n), Image.BOX).save(os.path.join(ROOT, "SourceArt", "Textures", "T_QuestShade.png"), optimize=True)


SHADE_AT, SHADE_HALF = (-2300.0, 5000.0), 5000.0
