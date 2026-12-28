"""Morrow and his friend, as puppets. Every part is built around its own joint; the joints are in Shaders/QuestRig.hlsl.
They look along +X. Left is -Y."""
import math

import numpy as np

import kit
import where
from props import METAL, WOOD, gear, mug

SKIN, SKIN_DARK, SKIN_PALE = "#8c86ac", "#6f6992", "#b5abc4"
WOOL = ("#b98a34", "#a4762c", "#c79a48", "#8f3f4a")
EYE, LID = "#f1e6a2", "#756f98"
X, Y, Z = np.eye(3)


def part(k, n):
    k.part = float(n)
    k.place()


def ball(k, c, r, color, ink=0.4, rough=0.05, detail=1, glow=0.0):
    r = np.asarray(r, float) * np.ones(3)
    before = len(k.models[k.model])
    k.blob(c, r, color, rough, ink, detail)
    if glow:
        for f in k.models[k.model][before:]:
            f.glow = glow


def morrow(k):
    k.into("Morrow", 0.55)
    # hips and the seat of his trousers
    part(k, 0)
    k.lathe([(17, -13), (26, -8), (30, 2), (30, 12)], 11, ["#4d4a63", "#565270", "#565270"], (-1, 0, 0), ink=0.55)
    # trunk: a round stomach, a hump, a knitted vest that has been mended often
    part(k, 1)
    rings = [(28, -6, 0), (35, 4, 3), (39, 15, 6), (39, 27, 6), (35, 39, 3), (31, 50, -1), (28, 60, -4), (23, 69, -5), (14, 77, -1)]
    colors = [WOOL[3], WOOL[0], WOOL[2], WOOL[0], WOOL[1], WOOL[2], WOOL[3], WOOL[0]]
    n = 12
    pts, faces, tint = [], [], []
    for r, h, fwd in rings:
        for i in range(n):
            q = math.tau * (i + 0.5) / n
            back = 1.0 if math.cos(q) > 0 else (1.0 + 0.16 * math.sin(np.clip((h - 25) / 48, 0, 1) * math.pi))
            pts.append((fwd + math.cos(q) * r * 1.0 * back, math.sin(q) * r * 0.94, h + k.rng.uniform(-0.8, 0.8)))
    for j in range(len(rings) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
            front = i in (0, n - 1)
            tint.append(k.vary(SKIN_PALE if front and 0 < j < 7 else colors[j], 0.045))
    faces += [tuple(range(n)), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    tint += [WOOL[3], SKIN]
    k.body(pts, faces, None, colors=tint, ink=0.6)
    for z, r in ((10, 41.5), (24, 43.5), (38, 39)):        # three buttons, no two alike
        ball(k, (r + 1.2, 3.5, z), (1.8, 2.6, 2.6), (METAL["brass"], METAL["teal"], METAL["cream"])[int(z / 14)], 0.25, 0.02, 0)
    k.box((31, -21, 20), (3, 15, 13), k.vary("#5f8b8f", 0.03), 0.6, ink=0.3, rot=kit.turn(Z, -40))     # a pocket, with things in it
    for i in range(3):
        k.tube([(30, -24 + i * 4, 20), (31, -24 + i * 4.4, 33 + i * 2.4)], 0.9, (METAL["tin"], WOOD[3], METAL["red"])[i], 5, ink=0.25)
    k.box((-30, 8, 40), (4, 17, 15), k.vary("#8a5a77", 0.03), 0.8, ink=0.3)     # a patch on his back
    # A cog on a string around his neck
    k.tube([(6, -19, 71), (20, -13, 60), (30, 0, 52), (20, 13, 60), (6, 19, 71)], 0.7, "#5a3b3a", 4, ink=0.2, caps=False)
    gear(k, (32.5, 0, 47), kit.unit((1, 0, 0.45)), 6.4, METAL["brass"], 8, 2.0)
    # a scarf-like collar
    k.lathe([(22, 66), (25, 71), (21, 77)], 11, k.vary(WOOL[3], 0.03), (2, 0, 0), kit.unit((0.12, 0, 1)), rough=0.06, ink=0.5, caps=(False, False))

    # head: long, soft, hanging forward
    part(k, 2)
    k.tube([(-12, 0, -9), (-2, 0, 4)], [14, 15], SKIN, 9, ink=0.5)
    spine = [(-15, 0, 15), (-6, 0, 22), (8, 0, 22), (21, 0, 13), (31, 0, 1), (37, 0, -11), (39, 0, -20)]
    thick = [9, 19, 22.5, 20, 15.5, 11.5, 6]
    k.tube(spine, thick, SKIN, 10, rough=0.025, ink=0.6)
    k.tube([(24, -18.5, 0), (30, -16.5, -5), (37, -11.5, -13.5), (43.5, 0, -17), (37, 11.5, -13.5), (30, 16.5, -5), (24, 18.5, 0)], [0.6, 1.3, 1.5, 1.5, 1.5, 1.3, 0.6], "#4b3a62", 5, rough=0.02, ink=0.0)       # a wide, patient mouth
    ball(k, (42, 0, -8), (5.5, 6.8, 5.2), k.vary("#a77f9f", 0.03), 0.4, 0.05, 1)       # the end of his nose
    for s in (-1, 1):
        ball(k, (22.5, s * 12.5, 18), (9.6, 9.6, 9.6), "#5d5782", 0.4, 0.0, 1)
        ball(k, (24.2, s * 13.2, 18), (9.0, 9.0, 9.0), EYE, 0.0, 0.0, 2, glow=0.75)
        k.box((33.0, s * 13.8, 17.4), (1.6, 4.4, 7.2), "#2b1830", 0.1, ink=0.0)
        k.tube([(25, s * 6, 7.5), (30, s * 13, 6.0), (25, s * 21, 9)], 1.5, SKIN_DARK, 5, ink=0.25)        # bags under his eyes
        k.tube([(20, s * 5, 31), (27, s * 14, 32.5), (22, s * 23, 27)], [1.0, 2.3, 0.8], "#d8cfd6", 5, ink=0.3)      # eyebrows
    for i in range(4):
        q = -1.0 + i * 0.6
        k.tube([(-5 + i * 2, q * 6, 40), (-9 + i * 3, q * 9, 49 + i % 2 * 4), (-14 + i * 4, q * 14, 52 + i % 2 * 5)], [1.6, 1.1, 0.4], "#d8cfd6", 4, ink=0.25)
    # eyelids: caps that turn over the eyes. He never opens them all the way
    part(k, 3)
    for s in (-1, 1):
        n1, n2 = 9, 5
        pts, faces = [], []
        for j in range(n2 + 1):
            a = -0.62 + 1.75 * j / n2         # around Y, from the front edge up and over
            for i in range(n1 + 1):
                b = math.pi * (i / n1 - 0.5)
                pts.append((11.0 * math.cos(b) * math.cos(a), s * 13.2 + 11.0 * math.sin(b), 1 + 11.0 * math.cos(b) * math.sin(a + 0.95)))
        for j in range(n2):
            for i in range(n1):
                p = j * (n1 + 1) + i
                faces.append((p, p + 1, p + n1 + 2, p + n1 + 1))
        k.body(pts, faces, LID, ink=0.0, centre=(0, s * 13.2, 0))
    for n_, s in ((4, -1), (5, 1)):        # ears: long and tired
        part(k, n_)
        k.tube([(0, 0, 0), (-7, s * 14, 9), (-15, s * 27, 2), (-20, s * 33, -16), (-20, s * 34, -33)], [5, 5.8, 6.4, 7.2, 3.0], SKIN, 7, rough=0.04, ink=0.5)
        k.tube([(-4, s * 12, 5), (-10, s * 25, -2), (-14, s * 31, -16), (-15, s * 32, -28)], [1.6, 3.0, 3.8, 1.2], "#b98ba6", 5, ink=0.0)
        for i in range(3):
            k.tube([(-20, s * 34, -31), (-20 + i * 3 - 3, s * (35 + i), -46 - i % 2 * 5)], [1.5, 0.3], "#d8cfd6", 4, ink=0.2)
    limbs(k, SKIN, SKIN_DARK, WOOL)
    held(k)


def limbs(k, skin, dark, wool, thin=1.0, sleeve=True):
    for up, fore, hand, s in ((6, 7, 8, -1), (9, 10, 11, 1)):
        part(k, up)
        k.tube([(0, 0, 4), (0, s * 1.5, -18), (0, 0, -46)], [10.5 * thin, 8.6 * thin, 6.8 * thin], skin, 8, rough=0.04, ink=0.5)
        if sleeve:
            k.lathe([(12.5, 5), (12, -8), (11.2, -20)], 9, [wool[0], wool[3]], (0, 0, 0), ink=0.45, caps=(True, False))
        part(k, fore)
        k.tube([(0, 0, 2), (1.5, 0, -22), (0, 0, -46)], [7.2 * thin, 7.6 * thin, 5.0 * thin], skin, 8, rough=0.04, ink=0.5)
        if sleeve and s < 0:        # a watch without hands
            k.lathe([(6.2, -40), (6.2, -36)], 8, "#5a3b3a", ink=0.25, caps=(False, False))
            k.lathe([(4.4, 0), (4.4, 1.8)], 9, METAL["cream"], (-1, s * 5.4, -38), (0, s, 0), ink=0.3)
        part(k, hand)
        k.blob((1, 0, -7), (6.4 * thin, 7.6 * thin, 8.4), skin, 0.06, ink=0.45)
        for i in range(3):
            y = (i - 1) * 4.6
            k.tube([(2, y, -11), (4.5, y * 1.2, -18), (3.4, y * 1.25, -24.5)], [2.9 * thin, 2.5 * thin, 1.7 * thin], skin, 5, rough=0.04, ink=0.35)
        k.tube([(3, -s * 6, -5), (8.5, -s * 8.5, -10), (10.5, -s * 7, -15.5)], [2.9 * thin, 2.4 * thin, 1.7 * thin], skin, 5, rough=0.04, ink=0.35)
    for thigh, shin, s in ((12, 13, -1), (14, 15, 1)):
        cloth = "#565270" if sleeve else skin
        part(k, thigh)
        k.tube([(0, 0, 4), (0, 0, -20), (0, 0, -41)], [13.5 * thin, 11.5 * thin, 9 * thin], cloth, 8, rough=0.04, ink=0.5)
        part(k, shin)
        k.tube([(0, 0, 3), (-1, 0, -18), (0, 0, -30)], [9.2 * thin, 8.4 * thin, 8.8 * thin], cloth, 8, rough=0.04, ink=0.5)
        k.tube([(0, 0, -28), (0, 0, -39)], [5 * thin, 5.4 * thin], dark, 7, ink=0.35)
        k.blob((9, 0, -39.5), (17, 9.4 * thin + 1, 5.6), skin, 0.05, ink=0.45, flat=-43.5)
        for i in range(3):
            k.blob((23, (i - 1) * 6.2, -40.5), (5, 3.6, 3.6), dark, 0.05, ink=0.3, detail=0, flat=-43.5)


def held(k):
    part(k, 16)
    mug(k, 5, 0, -8, "#4f8d8f", 1.25)
    k.poly([(5 + math.cos(q) * 5.0, math.sin(q) * 5.0, 3.0) for q in np.linspace(0, math.tau, 9)[:-1]], "#5a2f24", out=Z)
    part(k, 17)
    k.tube([(4, 0, 4), (4, 0, -34)], 1.9, METAL["tin"], 6, ink=0.35)
    k.box((4, 0, -40), (5, 13, 10), METAL["tin"], 0.4, ink=0.4)
    k.box((4, 0, -46), (5.4, 5, 5), "#2b1830", 0.1, ink=0)
    part(k, 18)     # her journal, open on his knees
    for s in (-1, 1):
        k.box((0, s * 11, 0), (30, 21, 1.6), "#5d3b27", 0.2, ink=0.35)
        k.box((0, s * 10.5, 2), (28, 20, 2.4), "#e5d6b4", 0.2, ink=0.25)
    part(k, 19)
    k.tube([(6, 0, 6), (4, 0, -12)], [0.9, 0.9], "#c98a2c", 6, ink=0.25)
    k.tube([(4, 0, -12), (3.7, 0, -15)], [0.9, 0.15], "#e5d6b4", 5, ink=0.0)


def friend(k):
    """One of the creatures that watch from between the trees: dark, thin, under a hat that grew on it."""
    dark, red = ("#3a2038", "#4a2740", "#30192f"), ("#8e2f3c", "#7a2735", "#a13d44")
    k.into("Friend", 0.5)
    part(k, 0)
    k.lathe([(9, -9), (15, 0), (15, 10)], 8, dark[0], ink=0.5)
    part(k, 1)
    k.lathe([(15, 0), (17, 16), (14, 36), (12, 58), (7, 72)], 8, [dark[0], dark[1], dark[0], dark[2]], (0, 0, 0), rough=0.05, ink=0.5)
    k.tube([(8, -33, 57), (4, -20, 59), (1, 0, 58), (4, 20, 59), (8, 33, 57)], [6.2, 7.4, 9, 7.4, 6.2], dark[1], 7, ink=0.5)      # narrow shoulders
    k.tube([(-1, -13, 57), (6, -8, 60), (9, 0, 58), (6, 8, 60), (-1, 13, 57)], 4.2, k.vary("#5f8f9a", 0.04), 6, ink=0.4)       # a scarf, very old
    k.tube([(9, 4, 57), (15, 6, 42), (14, 8, 26)], [3.6, 3.8, 4.4], k.vary("#5f8f9a", 0.04), 6, ink=0.4)
    part(k, 2)
    k.tube([(-14, 0, -6), (-10, 0, 6)], [6.4, 7], dark[0], 7, ink=0.4)
    k.lathe([(9, 0), (15, 5), (17, 16), (15, 27), (9, 33)], 9, [dark[1], dark[0], dark[0], dark[2]], (-7, 0, 0), ink=0.5)
    for s in (-1, 1):
        ball(k, (8.4, s * 6.8, 17), (3.4, 5.2, 7.2), EYE, 0.0, 0.0, 1, glow=0.85)
        k.box((11.9, s * 6.9, 17), (1.0, 2.0, 8.4), "#2b1830", 0.05, ink=0)
    k.lathe([(12, 27), (50, 23), (52, 27), (39, 40), (22, 52), (5, 60)], 10, [red[1], red[0], red[2], red[0], red[1]], (-7, 0, 0), rough=0.04, ink=0.65)
    limbs(k, "#3a2038", "#2c1629", red, 0.55, sleeve=False)


def assemble(faces):
    v, t = [], []
    for f in faces:
        a, b = kit.frame_of(f)
        u, w = f.p @ a, f.p @ b
        first = len(v)
        for i in range(len(u)):
            v.append([*f.p[i], *f.n, w[i] * kit.INK * 1.5 + f.part * 0.17, u[i] * kit.INK * 1.5 + f.part * 0.29, f.part, 0, 0, 0, 0, 0, *np.clip(f.color, 0, 1), f.glow])
        t += [[first, first + i, first + i + 1] for i in range(1, len(u) - 1)]
    return np.array(v, np.float32), np.array(t, np.int64)


def shell(hulls):
    v, t = [], []
    for p, n, weight, number in hulls:
        first = len(v)
        v += [[*p[i], *n[i], 0, 0, number, weight, 0, 0, 0, 0, 0, 0, 0, 0] for i in range(len(p))]
        t += [[first, first + i + 1, first + i] for i in range(1, len(p) - 1)]
    return np.array(v, np.float32), np.array(t, np.int64)


def build():
    from build import weld
    k = kit.Kit(7)
    morrow(k)
    friend(k)
    items = []
    for n in ("Morrow", "Friend"):
        items.append((n, "QuestMan", *weld(*assemble(k.models[n]))))
        items.append((n + "Ink", "QuestManInk", *weld(*shell(k.hulls[n]))))
    return items, {"people": {"Morrow": list(where.MARKS["m_rock"][:4]), "Friend": list(where.MARKS["friend"][:4])}}
