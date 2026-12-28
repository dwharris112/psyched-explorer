"""The three places Morrow sends the player to, and the land between them: crystals, a machine without a purpose, a bench by the
water, stones that float, plants from no season, and things that were begun and left."""
import math

import numpy as np

import where
from build import moving
from kit import turn, unit
from machine import crystal, prism_shape, weight_shape
from props import METAL, WOOD, X, Y, Z, crate, folding_chair, gear, lean, mug, on, sign, wooden_chair

VIOLET = ("#b58cf0", "#8e9cf2", "#e59ad0", "#a47be0", "#7fc3e6")
STONE = ("#6d4f7c", "#5f4672", "#7b5a86", "#574069")


def drawn(p, up=0.0): return np.array([p[0], p[1], where.GROUND.drawn(*p[:2]) + up])


def far_from_trees():
    """Middles of everything that stands in the forest."""
    m = where.GROUND.packs["CollisionSolidb"]
    v = np.array([m.column(i) for i in range(2)]).T
    return v[np.array(m.corners()).reshape(-1, 3)].mean(1)


TREES = far_from_trees()


def free(p, r): return np.hypot(TREES[:, 0] - p[0], TREES[:, 1] - p[1]).min() > r


# ---------------------------------------------------------------- the crystal fields

def light(k, a, b, r=4.5, colors=("#6a5130", "#f0c98a")):
    """A ray from one point to another, thin, made of two sheets that cross."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    s = unit(np.cross(d, Z))
    for w in (s, np.cross(s, d)):
        for z, c in ((r, colors[0]), (r * 0.36, colors[1])):
            k.poly([a - w * z, a + w * z, b + w * z, b - w * z], c, out=np.cross(w, d))


def crystals(k):
    at = {n: drawn(p, 132.0) for n, p in where.MIRRORS.items()}
    big = drawn(where.CRYSTAL, 150.0)
    goal = {"A": at["B"], "B": at["C"], "C": big}
    sun = np.array(where.SUN)
    looks = {}
    for i, n in enumerate("ABC"):
        p, to = at[n], goal[n]
        came = {"A": sun, "B": unit(at["A"] - at["B"]), "C": unit(at["B"] - at["C"])}[n]
        back = turn(Z, -45.0 * where.TURNS[i])      # built turned away: after so many turns it looks where it should
        way = unit(unit(to - p) + came)
        k.into("QuestMirrors", 0.6)
        k.place()
        base = drawn(where.MIRRORS[n])
        for q in (0.4, 2.5, 4.6):
            k.tube([base + (math.cos(q) * 40, math.sin(q) * 40, -6), base + (0, 0, 88)], 3.4, k.vary(WOOD[2], 0.05), 6, ink=0.45)
        k.lathe([(13, 0), (15, 5), (12, 12)], 10, METAL["brass"], base + (0, 0, 80), ink=0.45)
        gear(k, base + (0, 0, 76), Z, 24, METAL["copper"], 14, 5)
        with moving(k, "Shown" + n, p, Z, turns=45.0):
            for s in (-1, 1):
                w = back @ unit(np.cross(way, Z)) * s * 43
                k.tube([base + (0, 0, 88), p + w * 0.9 + (0, 0, -34), p + w], 2.6, METAL["iron"], 6, ink=0.4)
            f = back @ way
            k.lathe([(41, -3), (45, 0), (41, 3)], 14, k.vary(METAL["brass"], 0.04), p, f, ink=0.55, caps=(False, False))
            k.lathe([(40, -1.6), (40, 1.6)], 14, "#ecd9ea", p, f, ink=0, glow=0.55)
            k.tube([base + (0, 0, 84), base + back @ (np.array([to[0] - p[0], to[1] - p[1], 0]) / math.dist(to[:2], p[:2]) * 34) + (0, 0, 84)], 2.2, METAL["red"], 6, ink=0.35)     # a handle that points
        k.block(base - (30, 30, 0), base + (30, 30, 150))
        # the ray that leaves it
        k.into("QuestRay" + n, 0.0)
        with moving(k, "Shown" + n, p, Z, turns=45.0):
            light(k, p, p + back @ (to - p))
        looks["QuestRay" + n] = {"ShowAt": "BeamAt", "ShowFrom": i + 1, "ShowTo": 9}
        if n != "A":        # a crystal on a post in the way of the ray, which it passes through
            m = p + (to - p) * 0.46
            g = where.GROUND.drawn(*m[:2])
            k.into("QuestMirrors", 0.6)
            k.tube([(m[0], m[1], g - 5), (m[0], m[1], m[2] - 26)], 3.0, METAL["iron"], 6, ink=0.4)
            k.lathe([(9, 0), (12, 5)], 8, METAL["brass"], (m[0], m[1], m[2] - 28), ink=0.4)
            crystal(k, m - (0, 0, 25), 56, 13, VIOLET[i], 0.35)
            k.into("QuestGlow" + n, 0.0)
            for r, c in ((17, "#4a3a66"), (25, "#241c34")):
                k.lathe([(r * 0.2, -33), (r, -6), (r * 0.9, 8), (r * 0.1, 35)], 7, c, m, ink=0)
            looks["QuestGlow" + n] = {"ShowAt": "BeamAt", "ShowFrom": i + 1, "ShowTo": 9}
    k.into("QuestRaySun", 0.0)
    k.place()
    light(k, at["A"] + sun * 2600, at["A"], 6.0)
    # the big one: two halves that lean apart, and what it has kept
    b = drawn(where.CRYSTAL)
    toward = unit(np.array([where.CRYSTALS[0] - b[0], where.CRYSTALS[1] - b[1], 0.0]))
    side = np.cross(Z, toward)
    k.into("QuestBigCrystal", 0.8)
    for s in (-1, 1):
        with moving(k, "CrystalOpen", b + side * s * 50 + (0, 0, 6), toward, turns=-28.125 * s):
            half = [(-46, 0), (-66, 95), (-52, 205), (0, 292)]
            pts, faces = [], []
            for y, z in half:
                for d in (-1, 1):
                    pts.append(b + side * s * abs(y) + toward * d * (30 if z < 280 else 3) * (1 if z else 0.7) + (0, 0, z - 8))
            for d in (-1, 1):       # the flat inner side
                for y, z in half[:-1]:
                    pts.append(b + side * s * 2.0 + toward * d * (38 if z else 28) + (0, 0, z - 8))
            q = lambda i, j: 2 * i + j      # noqa: E731
            r = lambda i, j: 8 + 3 * j + i  # noqa: E731
            for i in range(3):
                faces.append((q(i, 0), q(i, 1), q(i + 1, 1), q(i + 1, 0)))
                for j in (0, 1):
                    faces.append((q(i, j), q(i + 1, j), r(min(i + 1, 2), j), r(i, j)) if i < 2 else (q(i, j), q(i + 1, j), r(2, j)))
                if i < 2:
                    faces.append((r(i, 0), r(i, 1), r(i + 1, 1), r(i + 1, 0)))
            faces.append((r(2, 0), r(2, 1), q(3, 1), q(3, 0)))
            k.body(pts, faces, None, colors=[k.vary(VIOLET[i % 4], 0.09) for i in range(len(faces))], glow=0.4, ink=0.75)
    for i in range(9):
        q = math.tau * i / 9 + 0.2
        if abs(math.sin(q - math.atan2(toward[1], toward[0]))) > 0.35 or i % 2:
            crystal(k, b + (math.cos(q) * 70, math.sin(q) * 70, -10), k.rng.uniform(40, 105), k.rng.uniform(9, 17), VIOLET[i % 5], 0.35, (math.cos(q) * 0.5, math.sin(q) * 0.5, 1))
    k.block(b - (62, 62, 0), b + (62, 62, 250))
    k.into("QuestPrismKept", 0.5)
    prism_shape(k, b + (0, 0, 132), 0.95)
    looks["QuestPrismKept"] = {"ShowAt": "Prism", "ShowFrom": 0, "ShowTo": 1, "Floats": 0.12}
    k.into("QuestPrismLit", 0.0)
    for r, c in ((60, "#3b2c50"), (95, "#1d1628")):
        k.lathe([(r * 0.3, -70), (r, 0), (r * 0.3, 90)], 9, c, b + (0, 0, 140), ink=0)
    looks["QuestPrismLit"] = {"ShowAt": "BeamAt", "ShowFrom": 4, "ShowTo": 9}
    # the field itself
    k.into("QuestCrystals", 0.45)
    cx, cy = where.CRYSTALS
    ways = [((cx, cy), where.WORKSHOP), ((cx, cy), where.TOP)]
    for i in range(150):
        q, d = k.rng.uniform(0, math.tau), 440 + 620 * k.rng.random() ** 1.3
        p = np.array([cx + math.cos(q) * d, cy + math.sin(q) * d])
        if any(off(p, a, e) < 130 for a, e in ways) or min(math.dist(p, m) for m in where.MIRRORS.values()) < 150 or not free(p, 60):
            continue
        many, tall = int(k.rng.integers(2, 6)), 210 * k.rng.random() ** 1.9 + 34
        for j in range(many):
            a = k.rng.uniform(0, math.tau)
            h = tall * (1 if j == 0 else k.rng.uniform(0.25, 0.7))
            crystal(k, drawn(p + np.array([math.cos(a), math.sin(a)]) * (0 if j == 0 else tall * 0.16 + 8), -8), h, h * 0.13 + 4, VIOLET[int(k.rng.integers(5))], 0.3, (math.cos(a) * 0.4 * (j > 0), math.sin(a) * 0.4 * (j > 0), 1))
        if tall > 110:
            k.block(drawn(p) - (22, 22, 0), drawn(p) + (22, 22, 100))
    return looks


def off(p, a, b):
    a, b, p = (np.array(v[:2], float) for v in (a, b, p))
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(a + (b - a) * t - p)


# ---------------------------------------------------------------- the abandoned invention

def stone(k, x, y, z, size):
    r = (15.0, 19.0, 24.0)[size]
    k.blob((x, y, z + r * 0.8), (r * 1.1, r, r * 0.86), ("#9a8fb0", "#8a6f96", "#6f5a86")[size], 0.1, ink=0.5, detail=1, flat=z)
    for i in range(size + 1):       # as many marks as it counts for
        k.box((x + r * 1.02, y + (i - size / 2) * 7, z + r * 0.9), (3.2, 3, 11), "#efe2c4", 0.3, ink=0.0)


def contraption(k):
    looks = {}
    at, yaw = where.INVENTION, where.INVENTION_YAW
    k.into("QuestOdd", 0.6)
    on(k, *at, yaw, sink=2)
    # a stage of planks, a tower behind it
    for i in range(9):
        k.board((-190 + i * 32, -150, 8), (-190 + i * 32, 150 + k.rng.uniform(-10, 12), 8), 29, 6, k.vary(WOOD[i % 5], 0.06), ink=0.4)
    k.block((-205, -155, 0), (85, 155, 14))
    for x, y in ((-170, -80), (-170, 80), (-70, -80), (-70, 80)):
        k.tube([(x, y, -6), (x * 0.96, y * 0.94, 240), (x * 0.94, y * 0.8, 470)], [8, 7, 6], k.vary(WOOD[2], 0.05), 7, ink=0.55)
        k.block((x - 9, y - 9, 0), (x + 9, y + 9, 200))
    for z in (150, 300, 455):
        for s in (-1, 1):
            k.board((-172, s * 74, z), (-68, s * 74, z + k.rng.uniform(-6, 6)), 10, 5, k.vary(WOOD[1], 0.06), ink=0.4)
        k.board((-172, -78, z), (-172, 78, z), 10, 5, k.vary(WOOD[3], 0.06), ink=0.4)
    for i in range(5):
        k.board((-176 + i * 26, -84, 466), (-176 + i * 26, 84, 466), 24, 5, k.vary(WOOD[i], 0.06), ink=0.4)
    k.lathe([(20, 0), (3, 34)], 4, METAL["red"], (-120, 0, 470), spin=0.785, ink=0.5)
    # the scales
    k.tube([(20, 0, 6), (18, 0, 130), (20, 0, 262)], [10, 9, 8], k.vary(METAL["green"], 0.04), 8, ink=0.6)
    k.block((8, -12, 0), (34, 12, 220))
    k.lathe([(13, 0), (15, 7), (6, 20)], 9, METAL["brass"], (20, 0, 258), ink=0.45)
    with moving(k, "Tilt", (20, 0, 262), X, turns=-11.25):
        k.board((20, -178, 262), (20, 178, 262), 13, 9, k.vary(WOOD[3], 0.04), ink=0.6)
        gear(k, (31, 0, 262), X, 24, METAL["brass"], 14, 5)
    for s in (-1, 1):
        with moving(k, "Tilt", (0, 0, 0), Z, slides=-34.0 * s):
            for q in (0.5, 2.6, 4.7):
                k.tube([(20, s * 170, 260), (20 + math.cos(q) * 36, s * 170 + math.sin(q) * 36, 78)], 0.9, METAL["cream"], 4, ink=0.25)
            k.lathe([(38, 0), (44, 7), (43, 10)], 12, k.vary(METAL["copper"], 0.04), (20, s * 170, 68), ink=0.55)
    # wheels that drive wheels
    for spot, axis, r, c, n, speed in (((-60, 96, 92), Y, 54, "copper", 15, 180.0), ((-60, 100, 190), Y, 40, "brass", 11, -240.0), ((-118, 98, 250), Y, 34, "tin", 10, 285.0), ((-60, -96, 120), Y, 62, "green", 17, 160.0),
                                       ((-126, -98, 214), Y, 38, "red", 11, -250.0), ((-60, 0, 400), X, 46, "brass", 13, 210.0)):
        gear(k, spot, axis, r, METAL[c], n, 8, drive="OddTurn", turns=speed)
    # an umbrella that opens nothing, a boot on a stick that kicks a bell
    with moving(k, "OddTurn", (-20, -110, 60), X, turns=-90.0):
        k.tube([(-20, -110, 60), (-20, -110, 128)], 2.4, METAL["iron"], 6, ink=0.4)
        k.box((-20, -118, 134), (13, 30, 12), "#6b4038", 0.8, ink=0.45)
        k.box((-20, -106, 144), (12, 12, 18), "#6b4038", 0.8, ink=0.45)
    k.lathe([(17, 0), (15, 9), (8, 19), (2, 22)], 11, METAL["brass"], (-20, -44, 78), ink=0.45)
    k.tube([(-20, -44, 10), (-20, -44, 80)], 2.2, METAL["iron"], 6, ink=0.35)
    # the toaster at the end of it all
    k.box((60, 60, 38), (26, 38, 28), METAL["teal"], 0.6, ink=0.5)
    k.box((60, 60, 20), (30, 42, 12), WOOD[0], 0.5)
    # the lever, on a box in front
    k.box((120, -60, 24), (30, 26, 48), k.vary(METAL["red"], 0.04), 0.7, ink=0.5)
    k.block((104, -74, 0), (136, -46, 60))
    with moving(k, "Lever", (120, -60, 46), Y, turns=67.5):
        k.tube([(120, -60, 46), (100, -60, 108)], 2.6, METAL["iron"], 7, ink=0.5)
        k.blob((99, -60, 112), (6.5, 6.5, 7), METAL["cream"], 0.05, ink=0.45)
    from machine import board_of_words
    k.tube([(96, 128, -6), (95, 128, 70)], 2.8, WOOD[2], 6, ink=0.4)
    board_of_words(k, (98, 128, 96), 0, 58, 54, 21)
    looks["QuestOdd"] = {"ShakeAt": "OddShake"}
    # the bread flies in an arc over her head
    k.into("QuestBread", 0.35)
    with moving(k, "Bread", (330, 60, 20), Y, turns=157.5):
        k.box((60, 60, 48), (5, 26, 24), "#c79a5f", 0.7, ink=0.35)
        k.box((63, 60, 48), (1, 21, 19), "#e8cf9a", 0.7, ink=0)
    looks["QuestBread"] = {"ShowAt": "Bread", "ShowFrom": 0.02, "ShowTo": 0.99}
    k.into("QuestCounter", 0.5)
    with moving(k, "WeightDown", (0, 0, 0), Z, slides=-250.0):
        weight_shape(k, (-40, 0, 316), 0.95)
        k.board((-66, 0, 312), (-14, 0, 312), 60, 5, k.vary(WOOD[4], 0.05), ink=0.45)
        for s in (-1, 1):
            k.tube([(-40, s * 28, 314), (-40, s * 20, 392)], 0.9, METAL["cream"], 4, ink=0.25)
    looks["QuestCounter"] = {"ShowAt": "Weight", "ShowFrom": 0, "ShowTo": 1, "ShakeAt": "OddShake"}
    # three stones: on the ground, and in either pan
    for i, n in enumerate("ABC"):
        name = "QuestStone" + n
        k.into(name, 0.45)
        x, y = where.STONES[n]
        on(k, *where.ahead(at, yaw, x, y), yaw + 20 * i)
        stone(k, 0, 0, 0, i)
        looks[name] = {"ShowAt": "Stone" + n, "ShowFrom": 0, "ShowTo": 0.4}
        on(k, *at, yaw, sink=2)
        for value, s in ((1, -1), (2, 1)):
            k.into(name + "LR"[value - 1], 0.45)
            with moving(k, "Tilt", (0, 0, 0), Z, slides=-34.0 * s):
                stone(k, 20 + (-13, 15, -2)[i], s * 170 + (-14, 6, 17)[i], 78, i)
            looks[name + "LR"[value - 1]] = {"ShowAt": "Stone" + n, "ShowFrom": value - 0.4, "ShowTo": value + 0.4}
        k.place()
        k.into(name + "Held", 0.45)
        stone(k, 0, 0, 0, i)
        looks[name + "Held"] = {"ShowAt": "CarryStone", "ShowFrom": i + 0.6, "ShowTo": i + 1.4, "Carried": 1}
    # what else he left there
    k.into("QuestOddYard", 0.45)
    for x, y, a, what in ((150, 330, 200, crates), (-60, 300, 30, wooden_chair), (260, 210, 215, lambda q: folding_chair(q, ("#8a6aa8", "#d9c7a6"), 6.0, 0.2)), (-90, -300, 0, crates)):
        on(k, *where.ahead(at, yaw, x, y), yaw + a, sink=3, tilt=lean(k, 5))
        what(k)
    return looks


def crates(k):
    crate(k, 0, 0, 0, 44, 38, 34, yaw=8)
    crate(k, 3, -3, 34, 34, 30, 26, yaw=-20)
    gear(k, (30, 10, 14), unit((1, 0.2, 0.3)), 16, METAL["brass"], 10, 4)


# ---------------------------------------------------------------- the bench by the water

def bench(k):
    k.into("QuestBench", 0.5)
    on(k, *where.BENCH, -90.0, sink=2)
    k.tube([(-4, -118, 34), (0, 0, 32), (-3, 122, 35)], [12, 13, 11.5], k.vary(WOOD[2], 0.04), 9, rough=0.07, ink=0.6)
    k.board((-2, -112, 45), (0, 112, 45), 30, 5, k.vary(WOOD[3], 0.05), ink=0.5)
    for y in (-82, 84):
        k.lathe([(17, -8), (14, 26)], 9, k.vary(WOOD[0], 0.05), (0, y, 0), ink=0.45)
    k.block((-15, -112, 0), (12, 112, 45))
    k.into("QuestInvite", 0.3)
    k.box((1, 4, 48.4), (17, 12, 0.9), "#efe2c4", 0.3, rot=turn(Z, 14), ink=0.4)
    k.box((1, 4, 49.0), (9, 1.4, 0.3), METAL["red"], 0.1, rot=turn(Z, 14), ink=0)
    k.box((-3, 4.5, 49.0), (1.4, 8, 0.3), METAL["red"], 0.1, rot=turn(Z, 14), ink=0)
    return {"QuestInvite": {"ShowAt": "Invite", "ShowFrom": 0.9, "ShowTo": 1.1}}


# ---------------------------------------------------------------- the land in between

def island(k, r, color=None):
    """A piece of ground that is on its way somewhere. Flat on top, with roots and crystals under it."""
    n = 10
    rings = [(r * 0.55, r * 0.16), (r, r * 0.05), (r * 0.94, -r * 0.18), (r * 0.62, -r * 0.55), (r * 0.26, -r * 0.95), (r * 0.05, -r * 1.25)]
    pts, faces, tint = [], [], []
    for j, (w, z) in enumerate(rings):
        for i in range(n):
            q = math.tau * i / n
            e = w * k.rng.uniform(0.84, 1.14)
            pts.append((math.cos(q) * e, math.sin(q) * e, z + k.rng.uniform(-0.05, 0.05) * r))
    for j in range(len(rings) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
            tint.append(k.vary("#7a4ea0" if j == 0 else STONE[int(k.rng.integers(4))], 0.07))
    faces += [tuple(range(n)), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    tint += ["#8355a8", STONE[1]]
    k.body(pts, faces, None, colors=tint, ink=1.5)
    for i in range(5):
        q = k.rng.uniform(0, math.tau)
        crystal(k, (math.cos(q) * r * 0.35, math.sin(q) * r * 0.35, -r * 0.62), r * k.rng.uniform(0.3, 0.6), r * 0.07, VIOLET[i], 0.4, (math.cos(q) * 0.5, math.sin(q) * 0.5, -1))
    for i in range(4):
        q = k.rng.uniform(0, math.tau)
        x, y = math.cos(q) * r * 0.8, math.sin(q) * r * 0.8
        k.tube([(x, y, -r * 0.1), (x * 1.1, y * 1.1, -r * 0.5), (x * 0.9, y * 0.9, -r * k.rng.uniform(0.7, 1.1))], [r * 0.025, r * 0.018, r * 0.004], "#5a2f50", 5, ink=0.6)


def floating(k):
    looks = {}
    r = k.rng
    spots = [((-3700, 2050), 900, 170), ((-900, 5300), 1250, 230), ((-5200, 4900), 1050, 260), ((-1500, 8300), 1400, 300), ((900, 3000), 1350, 210), ((-3300, 7600), 760, 150), ((-6100, 2600), 1500, 330), ((-1700, 2300), 1050, 120)]
    for i, (p, up, size) in enumerate(spots):
        name = "QuestFloat%d" % (i + 1)
        k.into(name, 1.3)
        k.place(*drawn(p, up), r.uniform(0, 360))
        island(k, size)
        if i in (0, 4):             # someone sat here
            k.place(*drawn(p, up + size * 0.12), where.WATCH)
            (folding_chair if i == 0 else wooden_chair)(k)
        elif i in (1, 3, 6):
            k.place(*drawn(p, up + size * 0.10), r.uniform(0, 360))
            tree(k, size * 1.2)
        elif i == 2:
            k.place(*drawn(p, up + size * 0.10), 20)
            arch(k, 0.8)
        looks[name] = {"Floats": float(0.8 + 0.25 * (i % 3)), "FogScale": 0.7}
    return looks


def tree(k, h):
    """A tree that has forgotten which way is up."""
    k.tube([(0, 0, -8), (h * 0.1, 0, h * 0.3), (-h * 0.08, h * 0.06, h * 0.62), (h * 0.14, 0, h)], [h * 0.06, h * 0.045, h * 0.03, h * 0.012], "#7a2f55", 7, ink=0.9)
    for i in range(6):
        q = i * 1.9
        z = h * (0.45 + i * 0.1)
        x, y = math.cos(q) * h * 0.26, math.sin(q) * h * 0.26
        k.tube([(0, 0, z), (x * 0.7, y * 0.7, z + h * 0.07), (x, y, z - h * 0.02)], [h * 0.018, h * 0.012, h * 0.006], "#7a2f55", 5, ink=0.6)
        k.lathe([(h * 0.02, 0), (h * 0.085, -h * 0.05), (h * 0.07, -h * 0.13), (h * 0.015, -h * 0.17)], 7, k.vary(("#a98be0", "#c9a3ea", "#8f7fd6")[i % 3], 0.06), (x, y, z), ink=0.6)


def arch(k, s=1.0):
    """Part of something large that was going to be a gate."""
    for side in (-1, 1):
        for i in range(5 if side < 0 else 3):
            w = 74 - i * 4
            k.box((k.rng.uniform(-3, 3) * s, side * 130 * s, (28 + i * 56) * s), (w * s, w * s, 55 * s), k.vary(STONE[i % 4], 0.05), 2.4, ink=0.9)
    for i in range(4):
        q = math.radians(200 - i * 24)
        k.box((0, math.cos(q) * 132 * s, (268 - math.sin(q) * -122) * s), (62 * s, 50 * s, 56 * s), k.vary(STONE[(i + 1) % 4], 0.05), 2.2, rot=turn(X, 110 - i * 24), ink=0.9)
    for i, (x, y) in enumerate(((90, 170), (-70, 210), (120, 90))):
        k.box((x * s, y * s, 20 * s), (58 * s, 52 * s, 50 * s), k.vary(STONE[i], 0.05), 3, rot=turn((0.4, 0.8, 0.3), 24 + i * 31), ink=0.8)
    k.tube([(26 * s, -90 * s, 0), (0, -92 * s, 150 * s), (6 * s, -90 * s, 330 * s)], 3 * s, WOOD[1], 6, ink=0.5)      # the ladder is still there
    k.tube([(56 * s, -90 * s, 0), (30 * s, -92 * s, 150 * s), (36 * s, -90 * s, 330 * s)], 3 * s, WOOD[1], 6, ink=0.5)
    for i in range(9):
        z = (22 + i * 34) * s
        k.tube([(26 * s - i * 2.2 * s, -91 * s, z), (56 * s - i * 2.2 * s, -91 * s, z)], 1.8 * s, WOOD[3], 5, ink=0.35)


def stairs(k):
    """They were going to lead somewhere."""
    for i in range(13):
        a = i * 0.16
        x, y = math.cos(a) * 260 - 260, math.sin(a) * 260
        k.box((x, y, 14 + i * 27), (128, 52, 27), k.vary(STONE[i % 4], 0.05), 1.8, rot=turn(Z, math.degrees(a)), ink=0.7)
        if i % 3 == 0 and i:
            k.box((x, y, i * 13.5 - 6), (70, 40, i * 27), k.vary(STONE[2], 0.05), 2.0, rot=turn(Z, math.degrees(a)), ink=0.7)
    k.block((-70, -30, 0), (70, 60, 40))
    k.block((-140, 90, 0), (40, 330, 200))
    a = 12 * 0.16
    k.place(*(k.rot @ np.array([math.cos(a) * 260 - 260, math.sin(a) * 260, 352]) + k.at), where.WATCH)
    folding_chair(k, ("#5f8f9a", "#d9c7a6"), 6.0, 0.2)


def wheel_in_the_ground(k):
    k.place(*(k.at - np.array([0, 0, 120])), 30, tilt=turn((0.3, 1, 0), 14))
    gear(k, (0, 0, 0), Y, 340, k.vary(METAL["green"], 0.03), 34, 44, spokes=8, bore=0.1)
    k.place(*k.at, 30)
    k.block((-330, -40, 0), (330, 40, 380))


def bathtub(k):
    """A tower for bathing near the clouds. The ladder was the last idea, and it ran out."""
    for x, y in ((-60, -40), (-60, 40), (60, -40), (60, 40)):
        k.tube([(x * 1.2, y * 1.2, -8), (x, y, 330)], 6.5, k.vary(WOOD[2], 0.05), 7, ink=0.6)
        k.block((x - 10, y - 10, 0), (x + 10, y + 10, 200))
    for z in (110, 220, 322):
        k.board((-66, -46, z), (66, -46, z), 9, 5, WOOD[1], ink=0.4)
        k.board((-66, 46, z), (66, 46, z), 9, 5, WOOD[1], ink=0.4)
    k.lathe([(28, 0), (48, 14), (54, 46), (58, 50)], 12, k.vary("#d9d2de", 0.03), (0, 0, 330), ink=0.7, squash=1.0, caps=(True, False))
    k.lathe([(52, 44), (52, 45)], 12, "#8fb7d6", (0, 0, 330), ink=0, glow=0.3)
    k.tube([(50, 0, 380), (50, 0, 412), (34, 0, 414), (30, 0, 402)], 2.6, METAL["brass"], 6, ink=0.45)


def chess(k):
    """A game somebody was about to win."""
    k.box((0, 0, 62), (52, 52, 4), WOOD[1], 0.4, ink=0.5)
    k.tube([(0, 0, 0), (0, 0, 60)], [9, 5], WOOD[2], 7, ink=0.45)
    for i in range(16):
        x, y = i % 4, i // 4
        if (x + y) % 2:
            k.box((-19.5 + x * 13, -19.5 + y * 13, 64.4), (13, 13, 0.6), "#3b2440", 0.0, ink=0)
    for x, y, c in ((-19, 6, "cream"), (6, -6, "iron"), (19, 19, "cream"), (-6, -19, "iron")):
        k.lathe([(3.6, 0), (2, 5), (2.6, 9), (0.8, 13)], 7, METAL[c], (x, y, 64.6), ink=0.3)
    base, rot = k.at.copy(), k.rot.copy()
    for a, far in ((0, -62), (180, 62)):
        k.at, k.rot = base + rot @ np.array([far, 0, 0]), rot @ turn(Z, a)
        wooden_chair(k)
    k.at, k.rot = base, rot


def painter(k):
    """An easel. The picture is of the same view, and very purple."""
    for x, y in ((0, -26), (0, 26), (-40, 0)):
        k.tube([(x, y, 0), (-6, y * 0.2, 158)], 2.4, WOOD[3], 6, ink=0.4)
    k.box((4, 0, 104), (3, 74, 54), "#e8dcc6", 0.4, ink=0.5)
    k.box((6, 0, 92), (0.8, 68, 22), "#6b3f8f", 0.6, ink=0)
    k.box((6, 0, 115), (0.8, 68, 22), "#b77fb8", 0.6, ink=0)
    k.lathe([(6, 0), (6, 0.6)], 10, "#f0b48a", (6.6, 16, 116), X, ink=0, glow=0.4)
    base, rot = k.at.copy(), k.rot.copy()
    k.at, k.rot = base + rot @ np.array([70, 0, 0]), rot @ turn(Z, 180)
    wooden_chair(k)
    mug(k, 0, 6, 47, "#b8515a")
    k.at, k.rot = base, rot


def kite(k):
    """It has been up there since the wind stopped."""
    top = np.array([90.0, 40.0, 640.0])
    k.poly([top, top + (0, 46, -52), top + (0, 0, -150), top + (0, -46, -52)], METAL["red"], out=X)
    k.poly([top, top + (0, 46, -52), top + (0, 0, -150), top + (0, -46, -52)], METAL["red"], out=-X)
    k.tube([top, top + (0, 0, -150)], 1.6, WOOD[3], 5, ink=0.5)
    k.tube([top + (0, -46, -52), top + (0, 46, -52)], 1.6, WOOD[3], 5, ink=0.5)
    for i in range(6):
        k.box(top + (0, 6 * math.sin(i), -172 - i * 26), (1, 14, 8), METAL[("cream", "teal")[i % 2]], 0.4, ink=0.3)
    k.tube([(0, 0, 60), (30, 12, 260), top + (0, 0, -60)], 0.7, METAL["cream"], 4, ink=0.4)
    k.tube([(0, 0, -6), (0, 0, 62)], 3.4, WOOD[2], 6, ink=0.45)
    k.lathe([(9, 0), (4, 3), (4, 15), (9, 18)], 8, WOOD[1], (0, 0, 44), ink=0.35)


def reeds(k, r):
    """Lavender, if lavender had been described over the telephone."""
    for i in range(int(r.integers(6, 11))):
        q, d = r.uniform(0, math.tau), r.uniform(0, 34)
        x, y, h = math.cos(q) * d, math.sin(q) * d, r.uniform(46, 118)
        bx, by = x + math.cos(q) * h * 0.2, y + math.sin(q) * h * 0.2
        k.tube([(x, y, -4), ((x + bx) / 2, (y + by) / 2, h * 0.55), (bx, by, h)], [1.5, 1.2, 0.9], "#5e6f86", 4, ink=0.22)
        c = ("#a77fe6", "#c49af0", "#8f86e2", "#d6a6e8")[int(r.integers(4))]
        k.lathe([(1.4, 0), (5.2, 7), (4.6, 20), (0.4, 34)], 5, [k.vary(c, 0.06) for _ in range(3)], (bx, by, h - 4), unit((bx - x, by - y, h)), ink=0.3, glow=0.12)


def bulbs(k, r):
    """Curled stalks with lanterns that never opened."""
    for i in range(int(r.integers(2, 5))):
        q, h = r.uniform(0, math.tau), r.uniform(90, 230)
        dx, dy = math.cos(q), math.sin(q)
        pts = [(dx * 8, dy * 8, -6), (dx * 14, dy * 14, h * 0.6), (dx * (18 + h * 0.10), dy * (18 + h * 0.10), h), (dx * (18 + h * 0.26), dy * (18 + h * 0.26), h * 0.97), (dx * (18 + h * 0.30), dy * (18 + h * 0.30), h * 0.84)]
        k.tube(pts, [4.4, 3.4, 2.6, 2.0, 1.4], k.vary("#6a3f86", 0.05), 5, ink=0.4)
        k.lathe([(2, 0), (13, -12), (15, -26), (6, -40), (1, -46)], 7, [k.vary(c, 0.05) for c in ("#5c4a9a", "#8d78dc", "#b9a2f2", "#8d78dc")], pts[-1], ink=0.45, glow=0.2)


def fans(k, r):
    """Leaves like hands held up."""
    n = int(r.integers(4, 7))
    for i in range(n):
        q = math.pi * (i / (n - 1) - 0.5) * 1.5
        a = r.uniform(0, 0.5)
        h = r.uniform(70, 140)
        d = np.array([math.sin(q) * math.cos(a), math.sin(q) * math.sin(a), math.cos(q) * 0.9 + 0.35])
        s = unit(np.cross(d, (0.2, 1, 0.1)))
        tip = unit(d) * h
        for z in (-1, 1):
            k.poly([(0, 0, 0), tip * 0.55 + s * h * 0.12, tip, tip * 0.55 - s * h * 0.12], k.vary(("#7f5fc0", "#6a58b4", "#9a6fc8")[i % 3], 0.07), out=np.cross(s, d) * z)
        k.tube([(0, 0, 0), tip * 0.55, tip * 0.98], [1.8, 1.4, 0.5], "#4d3a78", 4, ink=0.35)


def plants(k):
    r = np.random.default_rng(77)
    places = [(where.CHAIR, 260), (where.TOP, 520), (where.CRYSTALS, 420), (where.INVENTION, 420), (where.BENCH, 210), (where.ahead(where.CHAIR, where.CHAIR_YAW + 180, 360, 40), 250)]
    ways = [(where.MUSHROOM, where.WORKSHOP), (where.TOP, where.WORKSHOP), (where.CRYSTALS, where.WORKSHOP), (where.BENCH, where.WORKSHOP), (where.INVENTION, where.WORKSHOP), (where.INVENTION, where.TOP), (where.CRYSTALS, where.TOP)]
    got = 0
    for _ in range(6000):
        if got >= 250:
            break
        p = np.array([r.uniform(-6200, 3300), r.uniform(1300, 8300)])
        if any(math.dist(p, q) < d for q, d in places) or min(off(p, a, b) for a, b in ways) < 95 or not free(p, 45):
            continue
        # They grow in crowds, near the ways, where they are seen.
        crowd = math.sin(p[0] * 0.0031 + 1.0) * math.sin(p[1] * 0.0037) + 0.35 * math.sin(p[0] * 0.011) * math.sin(p[1] * 0.013)
        if crowd < r.uniform(-0.2, 0.6) or min(off(p, a, b) for a, b in ways) > r.uniform(200, 1700):
            continue
        k.into("QuestPlants%d" % (1 + (p[0] > -2300) + 2 * (p[1] > 4600)), 0.32)
        on(k, *p, r.uniform(0, 360), sink=3)
        kind = r.random()
        (reeds if kind < 0.6 else bulbs if kind < 0.82 else fans)(k, r)
        got += 1


def motes(k):
    """Dust that has all the time in the world. Each piece is its own hinge, so that the material can let it drift."""
    from build import Hinge
    r = np.random.default_rng(5)
    k.into("QuestMotes", 0.0)
    k.place()
    for _ in range(420):
        a = [(where.WORKSHOP, 1100), (where.TOP, 1200), (where.CRYSTALS, 900), (where.INVENTION, 900), (where.BENCH, 700), (where.MUSHROOM, 1000)][int(r.integers(6))]
        q, d = r.uniform(0, math.tau), a[1] * math.sqrt(r.random())
        p = drawn((a[0][0] + math.cos(q) * d, a[0][1] + math.sin(q) * d), r.uniform(30, 420))
        s = r.uniform(1.6, 4.2)
        c = ("#f3d9a0", "#e7b7e8", "#c9b8ff")[int(r.integers(3))]
        k.part = Hinge("Idle", p, Z, turns=0.0)
        u = unit(r.normal(size=3))
        w = unit(np.cross(u, r.normal(size=3)))
        for z in (-1, 1):
            k.poly([p + u * s, p + w * s * 0.6, p - u * s, p - w * s * 0.6], c, out=np.cross(u, w) * z, glow=0.8)
    k.part = 0.0


def scenery(k):
    looks = floating(k)
    for name, p, yaw, make in (("QuestArch", (-3780, 4980), 60, arch), ("QuestStairs", (-560, 2700), 150, stairs), ("QuestSunkWheel", (-5450, 4250), 0, wheel_in_the_ground), ("QuestBath", (650, 5350), 20, bathtub),
                               ("QuestArch2", (-1450, 5350), 130, lambda q: arch(q, 0.7))):
        k.into(name, 0.8)
        on(k, *p, yaw, sink=6)
        make(k)
        looks[name] = {"FogScale": 0.9}
    k.into("QuestLeft", 0.45)
    for p, yaw, make in (((-3350, 3120), 30, chess), ((-1500, 6250), where.WATCH, painter), ((300, 4550), 200, kite), ((-3050, 2500), 80, chess), ((-4100, 6350), where.WATCH, painter)):
        on(k, *p, yaw, sink=2, tilt=lean(k, 3))
        make(k)
        k.block((-30, -30, 0), (30, 30, 70))
    for p, yaw in (((-3500, 5350), where.WATCH), ((-1850, 5000), -20.0), ((-3950, 2700), 140.0), ((-1300, 6900), where.WATCH), ((-2900, 7350), where.WATCH + 180), ((1500, 3650), where.WATCH)):
        on(k, *p, yaw, sink=3, tilt=lean(k, 7))
        (wooden_chair if yaw < 0 else lambda q: folding_chair(q, ("#8a6aa8", "#d9c7a6"), 6.0, 0.35))(k)
        k.block((-22, -22, 0), (22, 22, 60))
    for (x, y), goal in (((-2950, 3650), where.CRYSTALS), ((-1650, 5250), where.INVENTION), ((-2350, 3000), where.BENCH), ((-2560, 4550), where.TOP)):
        on(k, x, y, 0, sink=3, tilt=lean(k, 6))
        sign(k, where.yaw_to((x, y), goal) + float(k.rng.uniform(-5, 5)), 2)
    plants(k)
    motes(k)
    looks["QuestMotes"] = {"Drifts": 1}
    return looks


LIGHTS = ("QuestRay", "QuestGlow", "QuestPrismLit")


def build(k):
    return {**crystals(k), **contraption(k), **bench(k), **scenery(k)}
