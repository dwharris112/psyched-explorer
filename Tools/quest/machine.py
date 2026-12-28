"""The Tomorrow Machine on its hill. It is made in groups, because each group comes down in its own way when it is over."""
import math

import numpy as np

import where
from build import moving
from kit import rgb, unit
from props import METAL, WOOD, X, Y, Z, gear, mug, on, wooden_chair


def mirror(k, at, way, r, drive=None, turns=0.0, axis=Z):
    """A round mirror in a brass ring on a fork."""
    at, way = np.asarray(at, float), unit(way)

    def draw():
        k.lathe([(r, -3), (r * 1.1, 0), (r, 3)], 14, k.vary(METAL["brass"], 0.04), at, way, ink=0.6, caps=(False, False))
        k.lathe([(r * 0.98, -1.5), (r * 0.98, 1.5)], 14, "#e9d7e6", at, way, ink=0, glow=0.55)
        k.lathe([(r * 0.62, 1.6), (r * 0.62, 2.2)], 14, "#fff1dc", at + way * 0.2, way, ink=0, glow=0.8)
    if drive:
        with moving(k, drive, at, axis, turns=turns):
            draw()
    else:
        draw()


def crystal(k, at, high, r, color="#c79af0", glow=0.45, tilt=(0, 0, 1)):
    k.lathe([(r * 0.3, 0), (r, high * 0.3), (r * 0.86, high * 0.66), (r * 0.06, high)], 6, [k.vary(color, 0.07) for _ in range(3)], at, unit(tilt), ink=0.5, glow=glow)


def board_of_words(k, at, yaw, w, h, seed):
    """Instructions painted by hand: rows of strokes that look like writing from a few steps away, and an arrow."""
    from kit import turn
    r = turn(Z, yaw)
    o = np.asarray(at, float)
    k.box(o, (4, w, h), "#cdb893", 0.6, rot=r, ink=0.5)
    rng = np.random.default_rng(seed)
    y0, z = -w / 2 + 6, h / 2 - 9
    p = lambda y, z, d=2.6: o + r @ np.array([d, y, z])  # noqa: E731
    while z > -h / 2 + 7:
        y = y0
        while y < w / 2 - 9:
            long = rng.uniform(5, 13)
            if y + long < w / 2 - 5:
                k.board(p(y, z + rng.uniform(-0.6, 0.6)), p(y + long, z + rng.uniform(-0.6, 0.6)), 2.6, 0.5, ("#7d2f3b", "#2f4f63", "#4a3346")[int(rng.integers(3))], r @ X, rough=0.2, ink=0)
            y += long + 3.4
        z -= 7.2
    k.board(p(-w * 0.2, -h * 0.36, 3), p(w * 0.26, -h * 0.30, 3), 3.2, 0.5, METAL["red"], r @ X, ink=0)
    for a in (-1, 1):
        k.board(p(w * 0.26, -h * 0.30, 3), p(w * 0.26 - 8, -h * 0.30 + a * 7, 3), 3.2, 0.5, METAL["red"], r @ X, ink=0)


def base(k):
    """The platform, the steps, the lever and what stays standing."""
    k.into("QuestMachineBase", 0.6)
    for i in range(12):
        k.board((-165 + i * 30, -150 + k.rng.uniform(-10, 6), 34), (-165 + i * 30, 150 + k.rng.uniform(-6, 10), 34), 28, 7, k.vary(WOOD[i % 5], 0.06), ink=0.45)
    for x in (-150, 0, 150):
        for y in (-128, 128):
            k.tube([(x, y, -40), (x, y, 32)], 8.5, k.vary(WOOD[2], 0.05), 7, ink=0.5)
        k.board((x, -150, 25), (x, 150, 25), 12, 10, k.vary(WOOD[0], 0.05), ink=0.4)
    for i in range(3):
        k.board((-60, -170 - i * 22, 26 - i * 11), (60, -170 - i * 22, 26 - i * 11), 22, 5, k.vary(WOOD[i], 0.06), Z, ink=0.4)
    k.block((-180, -160, 0), (180, 160, 38))
    # the lever, much larger than it has to be
    k.box((60, -118, 60), (40, 24, 46), k.vary(METAL["green"], 0.04), 0.8)
    gear(k, (60, -104, 74), Y, 15, METAL["brass"], 11, 4, drive="MLever", turns=90.0)
    with moving(k, "MLever", (60, -118, 78), Y, turns=78.0):
        k.tube([(60, -118, 78), (34, -118, 150)], 3.0, METAL["iron"], 7, ink=0.55)
        k.blob((32, -118, 156), (8, 8, 9), METAL["red"], 0.05, ink=0.5)
    # the two empty places, painted the way a child would mark them
    k.lathe([(20, 0), (22, 6), (14, 10)], 9, k.vary(METAL["copper"], 0.04), (118, 40, 38), ink=0.5)
    for i in range(3):
        q = math.tau * i / 3 + 0.4
        k.tube([(118 + math.cos(q) * 15, 40 + math.sin(q) * 15, 48), (118 + math.cos(q) * 19, 40 + math.sin(q) * 19, 70), (118 + math.cos(q) * 12, 40 + math.sin(q) * 12, 82)], 1.8, METAL["brass"], 5, ink=0.4)
    board_of_words(k, (150, -84, 104), -38, 62, 78, 5)
    k.tube([(148, -86, 30), (149, -85, 72)], 3, WOOD[2], 6, ink=0.4)
    board_of_words(k, (-150, -172, 60), -90, 54, 46, 8)
    k.tube([(-150, -170, -20), (-150, -170, 46)], 3, WOOD[1], 6, ink=0.4)
    for i in range(3):
        mug(k, -110 + i * 13, 122 - i % 2 * 9, 38, ("#4f8d8f", "#d3bf9f", "#b8515a")[i], 0.95)
    # a small bird that pecks at a bell, needed for nothing
    k.tube([(-140, -110, 36), (-140, -110, 86)], 2.0, METAL["tin"], 6, ink=0.35)
    k.lathe([(12, 0), (11, 6), (6, 13), (2, 15)], 10, METAL["brass"], (-122, -110, 78), ink=0.4)
    with moving(k, "GearAngle", (-140, -110, 90), Y, turns=0.0):
        k.blob((-140, -110, 94), (9, 6, 7), METAL["blue"], 0.05, ink=0.4)
        k.lathe([(2.4, 0), (0.2, 9)], 5, METAL["cream"], (-131, -110, 95), X, ink=0.25)


def tower(k):
    """Two crooked A-frames and what hangs between them."""
    k.into("QuestMachineTower", 0.7)
    for y in (-104, 104):
        for x in (-120, 96):
            k.tube([(x, y, 30), (x * 0.52 + 3, y * 0.95, 240), (x * 0.12, y * 0.9, 452)], [11, 10, 8], k.vary(WOOD[2], 0.05), 8, rough=0.07, ink=0.8)
        k.board((-84, y * 0.98, 168), (68, y * 0.98, 172), 15, 7, k.vary(WOOD[3], 0.05), ink=0.5)
        k.board((-46, y * 0.95, 316), (40, y * 0.95, 312), 13, 7, k.vary(WOOD[1], 0.05), ink=0.5)
    k.tube([(4, -140, 446), (0, 0, 456), (-3, 142, 444)], 10, k.vary(WOOD[0], 0.05), 8, ink=0.8)
    k.tube([(-120, -104, 60), (-20, 96, 330)], 4, k.vary(WOOD[1], 0.05), 6, ink=0.5)
    # crystals on strings
    for i, (y, z, h, r) in enumerate(((-70, 372, 52, 13), (-36, 344, 66, 15), (2, 362, 44, 11), (38, 336, 70, 16), (72, 370, 48, 12))):
        k.tube([(0, y, 450), (0, y, z + h * 0.9)], 0.9, METAL["cream"], 4, ink=0.25)
        with moving(k, "Idle", (0, y, z), Z, turns=(11.25, -22.5, 16.875, -11.25, 22.5)[i]):
            crystal(k, (0, y, z), h, r, ("#d6a5ff", "#a9b9ff", "#ffb3cf", "#b8a0ff", "#9fd6ea")[i])
    k.tube([(-6, -126, 440), (-6, -126, 236)], 1.8, METAL["cream"], 5, ink=0.35)      # where the counterweight will hang
    # a cord with small flags, from a day that did not happen
    for i in range(9):
        a = np.array([-10 + i * 1.5, -132 + i * 33, 430 - 24 * math.sin(i / 8 * math.pi)])
        k.poly([a, a + (0, 15, -1), a + (0, 7, -22)], k.vary(METAL[("red", "cream", "teal")[i % 3]], 0.05), out=X)
        k.poly([a, a + (0, 15, -1), a + (0, 7, -22)], k.vary(METAL[("red", "cream", "teal")[i % 3]], 0.05), out=-X)


def wheels(k):
    k.into("QuestMachineWheel", 0.85)
    gear(k, (-20, 86, 196), Y, 118, METAL["brass"], 26, 15, spokes=6, drive="GearAngle", turns=45.0, bore=0.12)
    k.tube([(-20, 60, 196), (-20, 128, 196)], 8, METAL["iron"], 8, ink=0.6)
    k.into("QuestMachineGears", 0.65)
    gear(k, (112, 86, 128), Y, 47, METAL["copper"], 11, 12, drive="GearAngle", turns=-106.875)
    gear(k, (-128, 70, 96), Y, 62, METAL["green"], 14, 12, drive="GearAngle", turns=-84.375)
    gear(k, (-70, -84, 140), Y, 72, METAL["copper"], 17, 11, spokes=5, drive="GearAngle", turns=50.625)
    for y, x, z in ((86, 112, 128), (70, -128, 96), (-84, -70, 140)):
        k.tube([(x, y - 14, z), (x, y + 22, z)], 5, METAL["iron"], 7, ink=0.45)
        k.tube([(x, y + 16, z), (x, y + 16, 34)], 4.4, k.vary(WOOD[1], 0.05), 6, ink=0.4)
    # the two that hang high up
    k.into("QuestMachineRed", 0.6)
    gear(k, (-44, 64, 366), Y, 40, METAL["red"], 10, 9, drive="GearAngle", turns=135.0)
    k.tube([(-44, 58, 366), (-44, 98, 366)], 3.4, METAL["iron"], 6, ink=0.4)
    k.into("QuestMachineTin", 0.6)
    gear(k, (52, -72, 262), unit((0.2, 1, 0)), 54, METAL["tin"], 14, 9, drive="GearAngle", turns=-61.875)
    k.tube([(52, -72, 262), (46, -102, 262)], 4, METAL["iron"], 6, ink=0.4)
    k.into("QuestMachineGears", 0.65)
    # an arm that goes up and down, and an umbrella that goes round, for show
    with moving(k, "GearAngle", (150, 100, 60), Z, turns=90.0):
        k.tube([(150, 100, 36), (150, 100, 178)], 2.4, METAL["iron"], 6, ink=0.4)
        n = 8
        rim = [(150 + math.cos(math.tau * i / n) * 38, 100 + math.sin(math.tau * i / n) * 38, 158) for i in range(n)]
        for i in range(n):
            for s in (0, 1):
                k.poly([(150, 100, 180 + s * 0.8), rim[i], rim[(i + 1) % n]], np.asarray(rgb((METAL["red"], METAL["cream"])[i % 2])) * (1 - 0.2 * s), out=(0, 0, 1 - 2 * s))


def mirrors(k):
    """Three mirrors on long arms. They look at the ground until the machine wakes up."""
    k.into("QuestMachineMirrors", 0.6)
    for y, z, r in ((-128, 330, 40), (0, 500, 54), (128, 318, 36)):
        root = np.array([10.0, y * 0.72, min(z, 440)])
        end = np.array([72.0, y, z])
        k.tube([root, (root + end) / 2 + (0, 0, 16), end], 4.4, METAL["iron"], 7, ink=0.55)
        k.tube([end + (0, -r * 1.14, 0), end + (-r * 0.6, 0, -4), end + (0, r * 1.14, 0)], 2.6, METAL["iron"], 6, ink=0.4)
        mirror(k, end, unit((0.55, -y * 0.0012, -0.84)), r, "MirrorsUp", -78.75, Y)


def scope(k):
    """The part that looks at the sun: a telescope that was three telescopes before."""
    k.into("QuestMachineScope", 0.75)
    o, way = np.array([10.0, -8.0, 262.0]), unit(np.array([math.hypot(where.SUN[0], where.SUN[1]), 0.0, where.SUN[2]]))
    k.lathe([(17, -86), (18, -60), (22, -58), (23, 8), (29, 10), (31, 84), (38, 88), (39, 104)], 12, [METAL["copper"], METAL["iron"], METAL["teal"], METAL["iron"], METAL["brass"], METAL["iron"], METAL["brass"]], o, way, ink=0.75)
    k.lathe([(35, 104), (30, 108)], 12, "#f7d9c0", o, way, ink=0, glow=0.6)
    for z in (-40, 44):
        k.tube([o + way * z + (0, 0, -30), (o[0] + way[0] * z, 0, 150)], 3.6, METAL["iron"], 6, ink=0.45)
    k.box((0, 0, 146), (90, 60, 12), k.vary(WOOD[3], 0.05), 0.8)
    k.tube([(0, -96, 146), (0, 96, 146)], 6, k.vary(WOOD[1], 0.05), 7, ink=0.5)


def loose(k):
    """What gives way first. Loose 1: a bracket swings down. Loose 2: the rest of it lets go."""
    k.into("QuestMachineLoose", 0.55)
    with moving(k, "Loose", (60, 60, 288), Y, turns=39.375):
        k.board((60, 60, 288), (142, 60, 292), 13, 6, k.vary(METAL["tin"], 0.05), ink=0.5)
        k.tube([(138, 60, 290), (138, 60, 250)], 1.4, METAL["iron"], 5, ink=0.3)
        k.lathe([(12, 0), (11, 7), (5, 14)], 9, METAL["brass"], (138, 60, 236), ink=0.45)
    with moving(k, "Loose", (-96, -40, 300), X, turns=-33.75):
        k.board((-96, -40, 300), (-96, 30, 306), 16, 6, k.vary(WOOD[1], 0.05), ink=0.5)
        k.tube([(-96, 22, 304), (-96, 24, 352)], 2.2, METAL["copper"], 6, ink=0.35)
        gear(k, (-96, 24, 356), X, 15, METAL["copper"], 9, 4)


def prism_shape(k, at, s=1.0):
    k.lathe([(1.5 * s, -30 * s), (17 * s, -10 * s), (19 * s, 12 * s), (1.5 * s, 36 * s)], 5, ["#f3e4ff", "#ffd9ec", "#dfe8ff"], at, ink=0.6, glow=0.75)


def weight_shape(k, at, s=1.0):
    x, y, z = at
    k.lathe([(22 * s, 0), (26 * s, 5 * s), (24 * s, 30 * s), (12 * s, 42 * s), (6 * s, 44 * s)], 10, [METAL["iron"], METAL["red"], METAL["iron"], METAL["iron"]], (x, y, z), ink=0.65)
    k.tube([(x - 7 * s, y, z + 42 * s), (x - 7 * s, y, z + 56 * s), (x + 7 * s, y, z + 56 * s), (x + 7 * s, y, z + 42 * s)], 2.4 * s, METAL["tin"], 6, ink=0.4)


def missing(k):
    k.into("QuestMachinePrism", 0.5)
    with moving(k, "GearAngle", (118, 40, 90), Z, turns=22.5):
        prism_shape(k, (118, 40, 84), 0.95)
    k.into("QuestMachineWeight", 0.5)
    weight_shape(k, (-6, -126, 180), 1.0)


PRISM, SCOPE = np.array([118.0, 40.0, 90.0]), np.array([10.0, -8.0, 262.0])
STRINGS = ((-70, 372), (-36, 344), (2, 362), (38, 336), (72, 370))
COLORS = ("#c08cff", "#8ea6ff", "#ff9ac4", "#ffc27a", "#8fe0d8")


def beams(k):
    """What happens to the light on its way through it: from the sun into the telescope, down into the prism, up into the crystals
    on their strings, out over the hill in five colours, and all of it back to the sun from the mirror on top."""
    from fields import light
    sun = unit(np.array([math.hypot(where.SUN[0], where.SUN[1]), 0.0, where.SUN[2]]))
    dim = lambda c, m: "#%02x%02x%02x" % tuple(int(int(c[i:i + 2], 16) * m) for i in (1, 3, 5))     # noqa: E731
    k.into("QuestRayMachine", 0.0)
    light(k, SCOPE + sun * 2400, SCOPE + sun * 108, 9.0)
    light(k, SCOPE - sun * 80, PRISM, 4.0)
    for (y, z), c in zip(STRINGS, COLORS):
        at = np.array([0.0, y, z + 22.0])
        light(k, PRISM, at, 2.2, (dim(c, 0.3), dim(c, 0.75)))
        for turn_ in (-0.5, 0.0, 0.5):
            way = unit(np.array([math.cos(turn_ + y * 0.012), math.sin(turn_ + y * 0.012), 0.34 + 0.2 * abs(turn_)]))
            light(k, at, at + way * 1500, 7.0, (dim(c, 0.12), dim(c, 0.34)))
    top = np.array([72.0, 0.0, 500.0])
    light(k, np.array([0.0, 2.0, 384.0]), top, 5.0)
    k.into("QuestRaySky", 0.0)
    light(k, top, top + unit(np.array([sun[0], 0.0, 0.17])) * 8000, 26.0)


def hill_top(k):
    """A place to sit: his chair, one for a guest, one that has been empty for a long time."""
    from props import folding_chair
    k.into("QuestHill", 0.45)
    for at, colors, worn in ((where.SEAT_M, ("#b8515a", "#d9c7a6"), 0), (where.SEAT_W, ("#5f8f9a", "#d9c7a6"), 0), (where.SEAT_F, ("#8a6aa8", "#d9c7a6"), 0.0)):
        on(k, *at, where.WATCH + float(k.rng.uniform(-4, 4)))
        folding_chair(k, colors, 4.0, worn)
    for far, aside in ((-240, -190), (-320, 60), (-150, 330)):
        on(k, *where.ahead(where.TOP, where.WATCH, far, aside), where.WATCH + float(k.rng.uniform(-14, 14)), sink=2)
        wooden_chair(k)


FALLS = {       # when it goes, around what point, which way and how far it turns (degrees), and how far it drops. In the machine's own space.
    "QuestMachineTower": (0.0, (-90, 0, 34), (0.12, -1, 0), 71, (-6, 0, -12)), "QuestMachineWheel": (0.12, (-20, 96, 80), (1, 0, 0.15), -74, (40, 150, -58)),
    "QuestMachineGears": (0.3, (0, 60, 40), (1, 0.1, 0), -34, (0, 40, -30)), "QuestMachineMirrors": (0.05, (-90, 0, 34), (0.2, -1, 0), 78, (-20, -10, -20)),
    "QuestMachineRed": (0.1, (-44, 64, 366), (1, 0.15, 0), 84, (-190, 60, -346)), "QuestMachineTin": (0.18, (52, -72, 262), (1, -0.1, 0), 78, (96, -60, -214)),
    "QuestMachineScope": (0.2, (0, 0, 146), (0.5, 1, 0), 58, (60, -20, -112)), "QuestMachineLoose": (0.0, (0, 0, 250), (0.7, 1, 0.2), 80, (30, 60, -196)),
    "QuestMachinePrism": (0.4, (118, 40, 50), (1, 0.6, 0), 80, (30, 26, -34)), "QuestMachineWeight": (0.0, (0, -126, 200), (1, 0, 0), 12, (0, -12, -186)),
}


def build(k):
    on(k, *where.MACHINE, where.WATCH)
    turned, at = k.rot.copy(), k.at.copy()
    for part in (base, tower, wheels, mirrors, scope, loose, missing, beams):
        part(k)
    hill_top(k)
    looks = {}
    for name, (late, pivot, axis, degrees, move) in FALLS.items():
        axis = turned @ unit(axis) * math.radians(degrees)
        looks[name] = {"FallAt": (turned @ np.array(pivot, float) + at).round(1).tolist(), "FallTurn": axis.round(4).tolist(), "FallMove": (turned @ np.array(move, float)).round(1).tolist(), "FallLate": late, "Falls": 1}
        looks[name]["ShakeAt"] = "MachineShake"
    looks["QuestMachinePrism"].update(ShowAt="Prism", ShowFrom=3, ShowTo=9)
    looks["QuestMachineWeight"].update(ShowAt="Weight", ShowFrom=3, ShowTo=9)
    for name in ("QuestRayMachine", "QuestRaySky"):
        looks[name] = {"ShowAt": "BeamUp", "ShowFrom": 0.03, "ShowTo": 9, "ByBeam": 1}
    return looks
