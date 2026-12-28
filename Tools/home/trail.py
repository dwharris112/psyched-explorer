"""Things along the trail: the post at the fork, the fallen tree and what grows in front of it.
Built with the same kit as the cabin, in the home's own space, so the light is worked out in one go."""
import math

import numpy as np

import cabin
import places
import sheet
from kit import rgb, unit


def home(x, y):
    c, s = math.cos(math.radians(places.HOME_YAW)), math.sin(math.radians(places.HOME_YAW))
    dx, dy = x - places.HOME[0], y - places.HOME[1]
    return dx * c + dy * s, -dx * s + dy * c


def fallen_tree(k, ground):
    k.into("TrailTree", 0.8)
    k.place()
    cx, cy = home(*places.TREE)
    a = math.radians(places.TREE_YAW - places.HOME_YAW)
    d, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
    n, L = 13, 700.0
    pts, rad = [], []
    for i in range(n):
        t = i / (n - 1)
        p = np.array([cx, cy, 0]) + d * (t - 0.5) * L + side * 12 * math.sin(t * 5)
        r = 58 - 26 * t
        p[2] = ground(p[0], p[1]) + r * 0.72 + 5 * math.sin(t * 9)
        pts.append(p)
        rad.append(r)
    bark, wood = "#6a5140", "#b98f5f"
    k.tube(pts, rad, bark, 9, rough=0.07)
    # The broken end shows pale wood in splinters.
    e = pts[-1]
    for i in range(7):
        q = math.tau * i / 7
        o = side * math.cos(q) * 19 + np.array([0, 0, 1]) * math.sin(q) * 19
        k.tube([e + o - d * 6, e + o * 0.8 + d * k.rng.uniform(16, 52)], [12, 1.5], k.vary(wood, 0.07), 5, ink=0.6)
    # The root plate, with earth still in it.
    r0 = pts[0]
    k.lathe([(104, -20), (92, 4), (50, 24)], 11, [k.vary("#5a4636", 0.06), k.vary("#4c3a2d", 0.06)], r0 - d * 12 + (0, 0, 22), -d + (0, 0, 0.12), rough=0.16, ink=0.8)
    for i in range(13):
        q = math.tau * i / 13 + k.rng.uniform(-0.2, 0.2)
        o = side * math.cos(q) + np.array([0, 0, 1]) * math.sin(q)
        R = k.rng.uniform(95, 165)
        b = r0 - d * 16 + (0, 0, 22)
        k.tube([b + o * 40, b + o * R * 0.7 - d * k.rng.uniform(6, 30), b + o * R - d * k.rng.uniform(20, 66) + (0, 0, k.rng.uniform(-14, 16))], [11, 6.5, 1.2], k.vary(bark, 0.07), 5, ink=0.6)
    # Stubs of branches, one long bare limb that still points up.
    for t, turnby, long in ((0.42, 0.9, 210), (0.63, 2.5, 60), (0.78, 0.5, 120), (0.9, 1.8, 48)):
        i = t * (n - 1)
        p = pts[int(i)] + (pts[int(i) + 1] - pts[int(i)]) * (i % 1)
        o = side * math.cos(turnby) + np.array([0, 0, 1]) * math.sin(turnby)
        k.tube([p + o * 20, p + o * (30 + long * 0.45) + d * long * 0.25, p + o * (30 + long * 0.8) + d * long * 0.62], [12, 8, 2], k.vary(bark, 0.05), 6, ink=0.7)
    # Moss on top.
    for _ in range(26):
        i = k.rng.uniform(1, n - 2)
        p, r = pts[int(i)], rad[int(i)]
        q = k.rng.normal(1.6, 0.42)
        o = side * math.cos(q) + np.array([0, 0, 1]) * math.sin(q)
        c = p + d * k.rng.uniform(-20, 20) + o * r * 0.93
        k.blob(c, (k.rng.uniform(12, 30), k.rng.uniform(12, 28), k.rng.uniform(5, 10)), k.vary(("#6b783c", "#7c8844", "#5c6a36")[int(k.rng.integers(3))], 0.06), 0.14, detail=1, ink=0.4)
    for i in range(6):          # bracket fungi, until the forest had only one mushroom
        p = pts[3 + i] + side * -(rad[3 + i] * 0.9) + (0, 0, k.rng.uniform(-6, 18))
        with k.not_shown():
            k.lathe([(1, 0), (13, 2.5), (12, 5), (1, 7)], 8, ["#d8c39a", "#a8794e", "#8f6240"], p, (0, 0, 1), ink=0.4, squash=0.8)
    # A hollow behind the first mushroom: its colour stands out against the dark.
    f = np.array([*home(*places.FIRST), 0.0])
    i = min(range(n), key=lambda j: np.hypot(*(pts[j] - f)[:2]))
    way = unit(np.append((f - pts[i])[:2], 0.0))
    c = pts[i] + way * rad[i] * 0.955 + (0, 0, -6)
    u = np.cross((0, 0, 1), way)
    rim = [c + u * 44 * math.cos(q) * (1 + 0.14 * math.sin(3 * q)) + np.array([0, 0, 1]) * 25 * math.sin(q) + way * (1.5 + 2.5 * math.cos(q * 2)) - way * (max(0, math.sin(q)) * 9 + max(0, -math.sin(q)) * 9) for q in np.linspace(0, math.tau, 13)[:-1]]
    k.poly(rim, "#241a18", out=way, solid=False)
    k.tube([*rim, rim[0]], 5.5, k.vary("#7a5f49", 0.04), 5, ink=0.5, caps=False)
    return pts, rad


def lantern(k, x, y, z, s, lean=(0.0, 0.0)):
    """One Meadow Lantern, s times 46 cm tall."""
    lx, ly = lean
    axis = unit((lx, ly, 1.0))
    base = np.array([x, y, z])
    stem = [base + axis * h * s + np.array([math.sin(h * 0.12) * 0.9, 0, 0]) * s for h in (-3, 8, 20, 32)]
    k.tube(stem, [2.7 * s, 1.9 * s, 1.5 * s, 1.7 * s], "#ddd3ae", 7, ink=0.28 * s + 0.12)
    k.lathe([(1.6 * s, 0), (4.4 * s, -3.4 * s), (3.9 * s, -3.8 * s)], 9, "#cfc48e", stem[2] + axis * 3 * s, axis, rough=0.2, ink=0.2, caps=(False, False))
    top = stem[3]
    prof = [(11.6, -4), (13.2, -2.2), (12.9, 1.6), (11.2, 6.6), (8.2, 11), (4.2, 14.2), (0.4, 15.6)]
    greens = ["#7f9428", "#97ad34", "#93aa30", "#8ea42e", "#a2b63c", "#b4c34c"]
    k.lathe([(r * s, h * s) for r, h in prof], 12, greens, top, axis, rough=0.035, ink=0.3 * s + 0.14, glow=0.05, caps=(False, True))
    k.lathe([(1.4 * s, -1 * s), (11.8 * s, -3.8 * s)], 12, "#d9dc9a", top, axis, rough=0.02, ink=0, glow=0.08, caps=(False, False))
    u = unit(np.cross((0, 1, 0), axis))
    w = np.cross(axis, u)
    for i in range(15):       # pale windows in the skin, small ones towards the top
        h = 0.6 + 11.6 * ((i * 0.618) % 1.0)
        r = np.interp(h, [e[1] for e in prof], [e[0] for e in prof]) * 1.01
        size = (1.75 - 0.075 * h) * (0.75 + 0.5 * ((i * 0.37) % 1.0))
        q = i * 2.399 + 0.6
        o = u * math.cos(q) + w * math.sin(q)
        slope = unit(o + axis * (0.12 + (h / 11) ** 2 * 1.1))
        c = top + (o * r + axis * h) * s + slope * 0.25 * s
        t1 = unit(np.cross(axis, o))
        t2 = np.cross(slope, t1)
        k.poly([c + (t1 * math.cos(v) * 0.8 + t2 * math.sin(v) * 1.2) * size * s for v in np.linspace(0, math.tau, 8)[:-1]], "#d3d58a", out=slope, glow=0.2, solid=False)


def first_mushroom(k, ground):
    x, y = home(*places.FIRST)
    k.into("TrailFirst", 0.4).place()
    lantern(k, x, y, ground(x, y), 1.0, (0.05, -0.06))
    k.into("TrailYoung", 0.35)
    for dx, dy, s, l in ((-19, 13, 0.5, (-0.2, 0.1)), (15, 19, 0.36, (0.18, 0.12)), (-8, 24, 0.28, (0, 0.2))):
        with k.not_shown():     # small ones around it, until there was to be only one
            lantern(k, x + dx, y + dy, ground(x + dx, y + dy), s, l)
    # Ferns lean in from both sides and leave the way open towards the trail.
    tx, ty = home(*places.TREE)
    back = unit((tx - x, ty - y, 0))
    across = np.array([-back[1], back[0], 0])
    k.into("HomeGrowth", 0.0)
    for s, b, size in ((-92, 14, 62), (-128, -30, 50), (98, 22, 66), (140, -12, 52), (-64, 46, 44), (70, 52, 46), (190, 40, 58), (-196, 34, 60)):
        p = np.array([x, y, 0]) + across * s + back * b
        cabin.fern(k, p[0], p[1], ground(p[0], p[1]), size)
    for _ in range(16):
        s = k.rng.choice((-1, 1)) * k.rng.uniform(50, 240)
        p = np.array([x, y, 0]) + across * s + back * k.rng.uniform(-60, 50)
        cabin.tuft(k, p[0], p[1], ground(p[0], p[1]), k.rng.uniform(20, 40))


def post(k, ground):
    x, y = home(*places.POST)
    z = ground(x, y)
    k.into("TrailTree", 0.6).place()
    k.tube([(x, y, z - 10), (x + 1.5, y, z + 80), (x - 1, y + 1, z + 158)], [6.5, 5.4, 4.6], k.vary("#6d543d", 0.04), 7, rough=0.09)
    k.blob((x + 7, y - 4, z + 3), (15, 13, 9), "#87806f", 0.12)
    k.blob((x - 10, y + 6, z + 2), (12, 12, 7), "#7d796f", 0.12)
    a = math.atan2(places.TRAILS[0][5][1] - places.POST[1], places.TRAILS[0][5][0] - places.POST[0]) - math.radians(places.HOME_YAW)
    d, n = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
    c = np.array([x, y, z + 132.0])
    u0, v0, u1, v1 = sheet.at("sign")
    for s in (1, -1):       # a board with a point, painted on both sides
        p = [c + d * q + n * s * 6.4 + np.array([0, 0, h]) for q, h in ((-16, -11), (58, -10), (74, 1), (57, 12), (-15, 11))]
        art = [((u0 + (u1 - u0) * (0.0 + t)) if s < 0 else (u1 - (u1 - u0) * t), v) for t, v in ((0.0, v1), (0.82, v1), (1.0, (v0 + v1) / 2), (0.82, v0), (0.0, v0))]
        if s < 0:
            art = [(u0 + (u1 - u0) * t, v) for t, v in ((0.0, v1), (0.82, v1), (1.0, (v0 + v1) / 2), (0.82, v0), (0.0, v0))]
        k.poly(p, "#a08058", out=n * s, art=art)
    rim = [c + d * q + np.array([0, 0, h]) for q, h in ((-16, -11), (58, -10), (74, 1), (57, 12), (-15, 11))]
    k.body([r - n * 6.3 for r in rim] + [r + n * 6.3 for r in rim], [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)], "#7d6146")
    k.tube([c - n * 1 + (0, 0, 16), c + d * 7 + n * 8 + (0, 0, 8), c + d * 9 + n * 9 - (0, 0, 24)], [2.4, 1.8, 1.4], "#b0503c", 4, ink=0.3)      # a strip of red cloth


def deck(ground, floor):
    """The line the planks of the bridge follow, in the home's space."""
    p = [np.array([*home(*q), 0.0]) for q in places.BRIDGE]
    p[0][2], p[3][2] = ground(*p[0][:2]) - 2, ground(*p[3][:2]) - 2
    p[1][2], p[2][2] = (z - floor for z in places.BRIDGE_TOP)
    return p


def bridge(k, line):
    """Planks across the fallen log, with a ramp at each end, nailed together by someone who had to get over the creek."""
    k.into("TrailTree", 0.5).place()
    half = places.BRIDGE_HALF
    for a, b in zip(line, line[1:]):
        d = unit(b - a)
        s = unit(np.cross((0, 0, 1), d))
        n = np.cross(d, s)
        long = np.linalg.norm(b - a)
        for side in (-1, 1):        # two poles carry the planks
            o = s * side * (half - 15) - n * 11
            k.tube([a + o - d * 3, (a + b) / 2 + o + s * k.rng.uniform(-1, 1), b + o + d * 3], [5.4, 5.0, 5.2], k.vary("#5f4a37", 0.05), 6, rough=0.08)
        x = 0.0
        while x < long - 3:
            w = min(k.rng.uniform(15, 22), long - x)
            w = long - x if long - x - w < 9 else w
            c = a + d * (x + w / 2) - n * 2.8
            e0, e1 = half + k.rng.uniform(-3, 6), half + k.rng.uniform(-3, 6)
            skew = d * k.rng.uniform(-0.9, 0.9)
            k.board(c - s * e0 - skew, c + s * e1 + skew + n * k.rng.uniform(-0.5, 0.5), w - k.rng.uniform(1.2, 2.6), 5, k.vary(("#8c7257", "#7f6a54", "#957c61")[int(k.rng.integers(3))], 0.07), n, rough=0.6)
            x += w
    # A little moss where the planks meet the bank.
    for q in (line[0], line[3]):
        for side in (-1, 1, 1):
            k.blob(q + np.cross((0, 0, 1), unit(line[1] - line[0])) * side * k.rng.uniform(46, 74) + (0, 0, -1), (k.rng.uniform(9, 18), k.rng.uniform(9, 18), 4), k.vary("#6b783c", 0.08), 0.14, detail=1, ink=0.3)


def build(k, ground, floor):
    pts, rad = fallen_tree(k, ground)
    first_mushroom(k, ground)
    post(k, ground)
    bridge(k, deck(ground, floor))
    return pts, rad
