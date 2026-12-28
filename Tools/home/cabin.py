"""The cabin and everything in it. Its own space: floor at z = 0, door towards +X, desk window towards +Y."""
import math

import numpy as np

import sheet
from kit import Kit, rgb, turn, unit

HX, HY, WALL = 290.0, 340.0, 14.0           # half the room, thickness of the walls
EAVES, PITCH = 236.0, 40.0
RISE = math.tan(math.radians(PITCH))
RIDGE = EAVES + HX * RISE
PORCH, PORCH_HALF = 182.0, 292.0            # depth and half width of the porch
DOOR = (-62.0, 50.0, 0.0, 214.0)            # y0, y1, z0, z1 in the front wall
STEPS = 62.0                                # how far the steps reach out

FRONT = [DOOR, (-262.0, -148.0, 92.0, 196.0), (152.0, 246.0, 150.0, 206.0)]     # the last one is over the shelves
BACK = [(-196.0, -96.0, 118.0, 196.0), (126.0, 246.0, 100.0, 204.0)]
SIDE = [(-96.0, 76.0, 98.0, 214.0), (-34.0, 34.0, 298.0, 372.0)]                # +Y: over the desk, and a small one under the gable
HEARTH = [(-34.0, 34.0, 330.0, 372.0)]

OUT = ["#85664a", "#7a5e45", "#8f7152", "#7f6a55", "#8b7560", "#745a44", "#93775a"]
IN = ["#a88560", "#b28e66", "#9d7a55", "#ab8a68", "#a27f5a"]
FLOOR = ["#8d6846", "#9a7350", "#80603f", "#94704f", "#876344"]
FRAME, DARK, BEAM = "#6d5038", "#4b382b", "#7d5c40"
STONE = ["#8c877b", "#7d796f", "#99938a", "#87806f", "#74726b"]
IRON, BRASS = "#3b363a", "#b98d43"
CREAM, PAPER = "#e6dabd", "#eadfc3"


def cut(length, height, holes, rows, slope=None):
    """Splits a wall into boards around its openings. Yields row, left at the bottom, right, left at the top, right, bottom, top."""
    marks = sorted({0.0, *rows, *(h for o in holes for h in o[2:] if 0 < h < height)})
    marks = [m for m in marks if m <= height]
    for z0, z1 in zip(marks, marks[1:]):
        if z1 - z0 < 0.5:
            continue
        row = sum(z0 >= r - 0.01 for r in rows)
        spans = [(-length, length)]
        for y0, y1, h0, h1 in holes:
            if h0 < (z0 + z1) / 2 < h1:
                spans = [s for a, b in spans for s in ((a, min(b, y0)), (max(a, y1), b)) if s[1] - s[0] > 0.5]
        for a, b in spans:
            a0 = a1 = a
            b0 = b1 = b
            if slope:
                l0, l1 = slope(z0), slope(z1)
                a0, a1, b0, b1 = max(a, -l0), max(a, -l1), min(b, l0), min(b, l1)
                if b0 - a0 < 1:
                    continue
                if b1 < a1:
                    a1 = b1 = (a1 + b1) / 2
            yield row, a0, b0, a1, b1, z0, z1


def rows_to(height, k, mean):
    z, out = 0.0, [0.0]
    while z < height - 6:
        z += mean * k.rng.uniform(0.82, 1.2)
        out.append(min(z, height))
    out[-1] = height
    return out


def wall(k, way, half, holes, gable, mean=22.0):
    """One wall, outside and inside. way(y, z, d): a point d cm behind the inner face."""
    top = RIDGE if gable else EAVES
    slope = (lambda z: half if z <= EAVES else max(0.0, (RIDGE - z) / RISE)) if gable else None
    outward = unit(way(0, 0, 1) - way(0, 0, 0))
    along = unit(way(1, 0, 0) - way(0, 0, 0))
    for inside in (False, True):
        k.into("HomeRoom" if inside else "HomeShell", 0.0)
        names = IN if inside else OUT
        rows = rows_to(top, k, mean * (1.15 if inside else 1.0))
        reach = half if inside else half + WALL
        tone = {}
        limit = slope if inside or not gable else (lambda z: reach if z <= EAVES + WALL * RISE else max(0.0, (RIDGE + WALL * RISE - z) / RISE))
        for row, a0, b0, a1, b1, z0, z1 in cut(reach, top if inside else top + (WALL * RISE if gable else 0) - 0.01, holes, rows, limit):
            # Long rows are made of two or three boards.
            joints = [0.0, 1.0]
            if b0 - a0 > 240:
                joints = [0.0, 0.3 + 0.4 * ((row * 0.37 + (0.2 if inside else 0)) % 1), 1.0]
            for j, (s0, s1) in enumerate(zip(joints, joints[1:])):
                key = (row, j, a0 < 0)
                if key not in tone:
                    tone[key] = (k.vary(names[int(k.rng.integers(len(names)))], 0.05), k.rng.uniform(0, 1.6), k.rng.uniform(-1.2, 1.2))
                c, push, sag = tone[key]
                # Damp climbs up the outside from the ground.
                if not inside:
                    damp = max(0.0, 1 - (z0 + 40) / 110.0)
                    c = c * (1 - 0.18 * damp) + rgb("#5d6b3c") * 0.18 * damp
                d = -push if inside else WALL + push
                lip = min(1.5, (z1 - z0) * 0.3)
                p0, q0, p1, q1 = a0 + (b0 - a0) * s0, a0 + (b0 - a0) * s1, a1 + (b1 - a1) * s0, a1 + (b1 - a1) * s1
                gap = 0.5 if j + 1 < len(joints) - 1 else 0.0
                tilt = sag if z0 > 1 and z1 < top - 30 else 0.0
                n = -outward if inside else outward
                m = lip / (z1 - z0)
                pm, qm = p0 + (p1 - p0) * m, q0 + (q1 - q0) * m
                k.poly([way(p0, z0, d), way(q0, z0, d), way(qm, z0 + lip + tilt * 0.2, d), way(pm, z0 + lip, d)], c * 0.42, out=n, grain=along)
                k.poly([way(pm, z0 + lip, d), way(qm, z0 + lip + tilt * 0.2, d), way(q1 - gap, z1, d), way(p1, z1, d)], c, out=n, grain=along)
    # Openings: the depth of the wall, then frames on both sides.
    for y0, y1, z0, z1 in holes:
        k.into("HomeRoom", 0.0)
        for p, q in (((y0, z0), (y0, z1)), ((y1, z0), (y1, z1)), ((y0, z1), (y1, z1)), ((y0, z0), (y1, z0))):
            mid = way((y0 + y1) / 2, (z0 + z1) / 2, 0) - way((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0)
            k.poly([way(*p, -1), way(*q, -1), way(*q, WALL + 2), way(*p, WALL + 2)], k.vary(FRAME, 0.04), out=mid, grain=way(*q, 0) - way(*p, 0))
        window = z0 > 1
        for side in (-1, 1):
            k.into("HomeThings" if side < 0 else "HomePorch", 0.35)
            d = -1.2 if side < 0 else WALL + 1.6
            w = 9.0
            c = k.vary(FRAME if side < 0 else "#634932", 0.05)
            up = outward * side
            k.board(way(y0 - w / 2, z0 - (w if window else 0), d), way(y0 - w / 2, z1 + w * 0.9, d), w, 3.4, c, up)
            k.board(way(y1 + w / 2, z0 - (w if window else 0), d), way(y1 + w / 2, z1 + w * 0.8, d), w, 3.4, k.vary(c, 0.04), up)
            k.board(way(y0 - w - 3, z1 + w / 2, d + side * 0.8), way(y1 + w + 3, z1 + w / 2 + 0.8, d + side * 0.8), w + 1.5, 4.2, k.vary(c, 0.05), up)
            if window:
                k.board(way(y0 - w - 2, z0 - 3, d + side * 3), way(y1 + w + 2, z0 - 3, d + side * 3), 13.0, 4.0, k.vary(c, 0.05), (0, 0, 1))
        if window:
            k.into("HomeThings", 0.3)
            m = (y0 + y1) / 2
            k.board(way(m, z0, WALL * 0.6), way(m + 0.6, z1, WALL * 0.6), 4.2, 3.4, FRAME, outward)
            for f in ((0.5,) if z1 - z0 < 90 else (0.36, 0.7)):
                z = z0 + (z1 - z0) * f
                k.board(way(y0, z, WALL * 0.6), way(y1, z + 0.5, WALL * 0.6), 3.6, 3.0, k.vary(FRAME, 0.05), outward)


def roof(k):
    moss = ["#59612f", "#50592e", "#636a34"]
    greens = ["#40452f", "#3b402d", "#464a34", "#3e4330", "#4a4c36"]
    over, side = 34.0, 40.0
    slope_len = (HX + over) / math.cos(math.radians(PITCH))
    n_rows = 9
    for s in (1, -1):
        down = np.array([s * math.cos(math.radians(PITCH)), 0, -math.sin(math.radians(PITCH))])
        out = np.array([s * math.sin(math.radians(PITCH)), 0, math.cos(math.radians(PITCH))])
        top = np.array([0, 0, RIDGE + 15.0])
        k.into("HomeShell", 0.55)
        for r in range(n_rows):
            y = -HY - side + k.rng.uniform(-6, 0)
            while y < HY + side - 6:
                w = min(k.rng.uniform(38, 66), HY + side - y)
                a, b = slope_len * r / n_rows - 3, slope_len * (r + 1) / n_rows + k.rng.uniform(2, 9)
                c = k.vary(greens[int(k.rng.integers(len(greens)))], 0.035)
                # Moss keeps to the side away from the sun and to the lower rows.
                wet = (0.42 if s < 0 else 0.2) + 0.04 * r
                if k.rng.random() < wet:
                    c = c * 0.5 + rgb(moss[int(k.rng.integers(3))]) * 0.5
                p = [top + down * a + out * (2.0 + r * 0.05), top + down * b + out * (6.0 + k.rng.uniform(0, 2.4))]
                q = [np.array([p[i][0], yy, p[i][2]]) for i in (0, 1) for yy in (y + 0.6, y + w)]
                low = [v - out * 4.0 for v in q]
                k.body([*low, *q], [(4, 5, 7, 6), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)], c, down)
                y += w
        for _ in range(16 if s < 0 else 9):       # cushions of moss
            a, y = slope_len * k.rng.uniform(0.15, 0.97), k.rng.uniform(-HY - 20, HY + 20)
            c = top + down * a + out * 6.5
            k.blob((c[0], y, c[2]), (k.rng.uniform(7, 20), k.rng.uniform(9, 26), k.rng.uniform(3.5, 7)), k.vary(moss[int(k.rng.integers(3))], 0.06), detail=0, ink=0.4)
        # Inside: boards under the shingles, then the edge that shows from below.
        k.into("HomeRoom", 0.0)
        z0, n = RIDGE + 0.5, 15
        for r in range(n):
            a, b = (HX + over) * r / n, (HX + over) * (r + 1) / n
            c = k.vary(IN[int(k.rng.integers(len(IN)))], 0.05) * 0.86
            for lo, hi, f in ((a, a + 1.6, 0.42), (a + 1.6, b, 1.0)):
                k.poly([(s * lo, -HY - side + 4, z0 - lo * RISE), (s * lo, HY + side - 4, z0 - lo * RISE), (s * hi, HY + side - 4, z0 - hi * RISE), (s * hi, -HY - side + 4, z0 - hi * RISE)],
                       c * f, out=-out, grain=(0, 1, 0))
        # Rafters, and the barge boards under the gables.
        for i, y in enumerate((-HY + 12, -204, -68, 68, 204, HY - 12)):
            k.into("HomeBeams", 0.45)
            k.board((s * 4, y, RIDGE - 7), (s * (HX + 2), y + k.rng.uniform(-2, 2), RIDGE - 7 - HX * RISE), 11, 12, k.vary(BEAM, 0.05), (0, 1, 0), rough=0.6)
        k.into("HomeShell", 0.6)
        for y in (-HY - side - 2, HY + side + 2):
            k.board((0, y, RIDGE + 14), (s * (HX + over + 6), y, RIDGE + 14 - (HX + over + 6) * RISE), 17, 4, k.vary("#5f4733", 0.05), (0, 1, 0), rough=0.8)
    k.into("HomeShell", 0.6)
    y = -HY - side - 2
    while y < HY + side:
        w = min(k.rng.uniform(70, 110), HY + side + 3 - y)
        for s in (1, -1):
            k.board((s * 7, y, RIDGE + 21), (s * 7, y + w, RIDGE + 21 + k.rng.uniform(-1, 1)), 18, 4, k.vary("#4d5a3c", 0.06), (s * 0.6, 0, 1), rough=0.6)
        y += w
    k.into("HomeBeams", 0.45)
    k.board((0, -HY - 34, RIDGE - 14), (0, HY + 34, RIDGE - 12), 14, 16, BEAM, (1, 0, 0), rough=0.5)
    for y in (-204, 68):
        k.board((-HX * 0.66, y, EAVES + HX * 0.32), (HX * 0.66, y + 1, EAVES + HX * 0.32 + 2), 12, 11, k.vary(BEAM, 0.05), (0, 1, 0), rough=0.6)
    for s in (1, -1):       # wall plates
        k.board((s * (HX - 5), -HY, EAVES - 4), (s * (HX - 5), HY, EAVES - 3), 12, 11, k.vary(BEAM, 0.05), (0, 0, 1), rough=0.4)


def ground_floor(k, ground):
    """ground(x, y): height of the soil below, so that nothing hangs in the air."""
    k.into("HomeRoom", 0.0)
    k.poly([(-HX - 9, -HY - 9, -1.2), (HX + WALL, -HY - 9, -1.2), (HX + WALL, HY + 9, -1.2), (-HX - 9, HY + 9, -1.2)], "#2e241d", out=(0, 0, 1), grain=(1, 0, 0))
    y = -HY
    while y < HY - 1:
        w = min(k.rng.uniform(19, 28), HY - y)
        w = HY - y if HY - y - w < 8 else w
        x, cuts = -HX, sorted(k.rng.uniform(-HX + 90, HX - 90, 2))
        for e in (*cuts, HX):
            if e - x < 30:
                continue
            c = k.vary(FLOOR[int(k.rng.integers(len(FLOOR)))], 0.06)
            # Worn paler where one walks: from the door to the desk, the stove and the bed.
            mx, my = (x + e) / 2, y + w / 2
            c = c * (1 + 0.14 * math.exp(-((mx - 120) ** 2 + my ** 2) / 160 ** 2))
            k.poly([(x, y, -0.4), (e, y, -0.4), (e, y + 1.2, -0.4), (x, y + 1.2, -0.4)], c * 0.36, out=(0, 0, 1), grain=(1, 0, 0))
            k.poly([(x + 0.8, y + 1.2, 0), (e, y + 1.2, 0), (e, y + w, 0), (x + 0.8, y + w, 0)], c, out=(0, 0, 1), grain=(1, 0, 0))
            x = e
        y += w
    k.into("HomeShell", 0.55)
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        a, b = np.array(a) * (HX + WALL, HY + WALL), np.array(b) * (HX + WALL, HY + WALL)
        d, n, s = unit(np.append(b - a, 0)), np.linalg.norm(b - a), 0.0
        while s < n:
            w = k.rng.uniform(30, 58)
            p = a + (b - a) * min(1, (s + w / 2) / n)
            z = ground(*p)
            for q in range(int(max(1, math.ceil((6 - z) / 30)))):
                k.blob((p[0] + d[1] * -2, p[1] + d[0] * 2, z + 6 + q * 27), (w * 0.58 if abs(d[0]) > 0.5 else 13, w * 0.58 if abs(d[1]) > 0.5 else 13, 18), k.vary(STONE[int(k.rng.integers(5))], 0.06) if q else
                       k.vary("#707a55", 0.08), detail=0, rough=0.16)
            s += w * 0.92
    k.into("HomeShell", 0.0)
    for a, b, n in (((HX, -HY), (HX, HY), (1, 0, 0)), ((-HX, -HY), (-HX, HY), (-1, 0, 0)), ((-HX, HY), (HX, HY), (0, 1, 0)), ((-HX, -HY), (HX, -HY), (0, -1, 0))):
        o = np.array(n) * WALL
        k.poly([(a[0] + o[0], a[1] + o[1], 0), (b[0] + o[0], b[1] + o[1], 0), (b[0] + o[0], b[1] + o[1], -70), (a[0] + o[0], a[1] + o[1], -70)], "#3f352d", out=n)


def chair(k, back=True, color="#8d6a48"):
    """A plain chair around the origin, facing +X. Seat at 44."""
    c = k.vary(color, 0.05)
    for x, y in ((-17, -17), (-17, 17), (17, -16), (17, 16)):
        tall = 92 if back and x < 0 else 43
        k.tube([(x * 1.12, y * 1.12, 0), (x, y, 43), (x - (tall - 43) * 0.16, y, tall)][:3 if tall > 50 else 2], [2.4, 2.8, 2.2][:3 if tall > 50 else 2], k.vary(c, 0.04), 5)
    k.board((-20, 0, 44), (21, 0, 44.5), 40, 4, c, (0, 0, 1), rough=0.7)
    for y in (-17, 17):
        k.tube([(-17.5, y, 22), (17.5, y, 20)], 1.6, k.vary(c, 0.05), 4)
    if back:
        for z in (62, 76, 88):
            k.board((-19.5 - (z - 43) * 0.16, -17, z), (-19.5 - (z - 43) * 0.16, 17, z + 0.7), 8, 2, k.vary(c, 0.05), (1, 0, 0.16), rough=0.4)


def book(k, x, y, z, yaw, size, color, flat=True):
    w, d, h = size
    k.place(x, y, z, yaw)
    c = k.vary(color, 0.05)
    if flat:
        k.box((0, 0, h / 2), (w - 1.4, d - 1.4, h - 1.0), PAPER, 0.1, ink=0)
        k.box((0, 0, 0.35), (w, d, 0.7), c, 0.15, ink=0.3)
        k.box((0, 0, h - 0.35), (w, d, 0.7), c, 0.15, ink=0.3)
        k.box((-w / 2 + 0.4, 0, h / 2), (0.9, d, h), c * 0.9, 0.1, ink=0.3)
    else:
        k.box((0, 0, d / 2), (w, h, d), c, 0.2, ink=0.3)
    k.place()


def bed(k):
    x0, x1, y0, y1 = -284.0, -188.0, 92.0, 322.0
    mx = (x0 + x1) / 2
    k.into("HomeThings", 0.5).place()
    for x in (x0 + 4, x1 - 4):
        k.box((x, y1 - 2, 52), (9, 9, 104), k.vary("#7f5d3f", 0.05), 0.6, shrink=(0.86, 0.86))
        k.lathe([(5, 0), (6.4, 4), (4.6, 9), (0.6, 11)], 7, k.vary("#8a6646", 0.05), (x, y1 - 2, 103))
        k.box((x, y0 + 4, 33), (9, 9, 66), k.vary("#7f5d3f", 0.05), 0.6)
        k.lathe([(4.6, 0), (6, 4), (0.6, 9)], 7, k.vary("#8a6646", 0.05), (x, y0 + 4, 65))
    for i in range(4):
        k.board((x0 + 6, y1 - 2, 42 + i * 15), (x1 - 6, y1 - 2, 42.5 + i * 15), 13.5, 4, k.vary("#94714e", 0.06), (0, 1, 0), rough=0.5)
    for i in range(2):
        k.board((x0 + 6, y0 + 4, 30 + i * 14), (x1 - 6, y0 + 4, 30.5 + i * 14), 13, 4, k.vary("#94714e", 0.06), (0, 1, 0), rough=0.5)
    k.board((x1 - 3, y0 + 6, 26), (x1 - 3, y1 - 6, 26), 17, 5, k.vary("#87633f", 0.04), (1, 0, 0), rough=0.5)
    k.box((mx, (y0 + y1) / 2, 36), (x1 - x0 - 9, y1 - y0 - 14, 14), "#d9ccab", 1.0, ink=0.4)
    rng = np.random.default_rng(3)
    bumps = rng.uniform(-1, 1, (5, 3))

    def crumple(u, v, amount):
        return amount * sum(b[2] * math.sin(b[0] * 9 * u + b[1] * 11 * v + 3 * b[2] + 1.7 * i) for i, b in enumerate(bumps)) / 3

    # The sheet, thrown back, then the blanket over the lower half.
    def linen(u, v):
        x = x0 + 5 + u * (x1 - x0 + 4)
        drop = max(0.0, u - 0.93) / 0.07
        return x - drop * 3, y0 + 16 + v * (y1 - y0 - 34), 44.6 + crumple(u, v, 1.1) - drop * 13
    k.sheet(linen, 9, 14, CREAM, sheet.at("linen"), both=False)

    def cover(u, v):
        x = x0 + 4 + u * (x1 - x0 + 11)
        drop = max(0.0, u - 0.87) / 0.13
        edge = 1 if v < 0.9 else 1 + (v - 0.9) * 14 * (0.6 + 0.4 * math.sin(u * 5))
        return x - drop * 5, y0 + 12 + v * 132 + 9 * math.sin(u * 4.2) * v, 47.8 * 1.0 + crumple(u * 1.3, v, 1.7) * edge + 1.5 * (v > 0.9) - drop * (24 + 3 * math.sin(v * 9))
    k.sheet(cover, 10, 12, "#a8795a", sheet.at("blanket"), thick=1.0)
    # A pillow with a dent in it.
    k.blob((mx + 2, y1 - 38, 51), (33, 21, 8.5), "#ece2c8", rough=0.05, detail=2, ink=0.35, flat=44)
    k.block((x0, y0, 0), (x1 + 4, y1, 60))


def bedside(k):
    k.into("HomeThings", 0.45).place(-158, 312, 0)
    c = "#8a6748"
    for x in (-19, 19):
        for y in (-16, 16):
            k.box((x, y, 24), (5, 5, 48), k.vary(c, 0.05), 0.4)
    k.box((0, 0, 50), (48, 42, 4), k.vary("#97734f", 0.05), 0.6)
    k.box((0, 0, 38), (40, 34, 16), k.vary(c, 0.05), 0.4)
    k.lathe([(1.2, 0), (2.2, 1.5), (2, 3), (0.4, 3.6)], 6, BRASS, (0, -17, 38), (0, -1, 0), ink=0.2)
    k.box((0, 0, 12), (40, 34, 2.5), k.vary(c, 0.05), 0.4)
    # The alarm clock: two bells, a face from the picture sheet, hands that run.
    k.place(-161, 310, 52, -98)
    k.lathe([(9.2, -4.4), (10, -3.4), (10, 3.4), (9.2, 4.4)], 12, "#6f8a80", (0, 0, 11.6), (1, 0, 0), rough=0.01, ink=0.3)
    u0, v0, u1, v1 = sheet.at("clock")
    um, vm, ur, vr = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2, (v1 - v0) / 2
    ring = [(math.sin(math.tau * i / 12), math.cos(math.tau * i / 12)) for i in range(12)]
    k.poly([(4.6, 8.6 * a, 11.6 + 8.6 * b) for a, b in ring], CREAM, out=(1, 0, 0), art=[(um + ur * a, vm - vr * b) for a, b in ring])
    for part, size, wide, d in ((1.0, 5.0, 0.95, 4.9), (2.0, 7.2, 0.75, 5.05), (3.0, 7.6, 0.35, 5.2)):
        k.part = part
        k.poly([(d, -wide / 2, 10.6), (d, wide / 2, 10.6), (d, 0.1, 11.6 + size)], DARK if part < 3 else "#a4402c", out=(1, 0, 0))
    k.part = 0.0
    for y in (-5.2, 5.2):
        k.lathe([(4.2, 0), (4, 1.6), (2.4, 3.4), (0.5, 4)], 8, BRASS, (0, y, 21), (0, y * 0.05, 1), ink=0.25)
        k.tube([(0, y * 0.9, 3.4), (0, y * 1.35, 0)], 0.9, IRON, 4, ink=0.2)
    k.tube([(0, -2.4, 24), (0, 0, 27.4), (0, 2.4, 24)], 0.6, BRASS, 4, ink=0.2)
    k.place()
    k.lathe([(1, 0), (5.4, 0.4), (5.2, 1.5)], 8, "#7f8b7a", (-172, 304, 52), ink=0.25)
    k.lathe([(1.7, 0), (1.6, 6.5)], 6, "#efe6cd", (-172, 304, 53), ink=0.2)
    k.block((-184, 290, 0), (-132, 338, 56))
    for i, (w, d, h, c, a) in enumerate(((24, 17, 5, "#6a4a3c", 8), (22, 16, 4, "#5f7068", -6), (20, 15, 5.5, "#a07a44", 14), (18, 13, 3.4, "#7f4438", 2))):
        book(k, -160, 262, sum((5, 4, 5.5, 3.4)[:i]), 90 + a, (w, d, h), c)
    book(k, -138, 258, 0, 40, (21, 15, 4.4), "#54607a")


def hooks(k):
    k.into("HomeThings", 0.45).place()
    k.board((-287, 2, 168), (-287, 74, 169), 11, 3, k.vary("#8a6646", 0.05), (1, 0, 0))
    for y in (10, 30, 50, 68):
        k.tube([(-286, y, 170), (-279, y, 168), (-277, y, 173)], [1.6, 1.4, 1.0], "#6f4f36", 5, ink=0.25)
    # A coat, a scarf and a satchel.
    coat = [(-278, 14, 170), (-276, 1, 158), (-272, -4, 92), (-268, 12, 86), (-271, 30, 90), (-276, 27, 158), (-268, 14, 160), (-262, 12, 96)]
    k.body(coat, [(0, 1, 6), (0, 6, 5), (1, 2, 7, 6), (6, 7, 4, 5), (2, 3, 7), (3, 4, 7)], "#4e5f4d", (0, 0, 1), colors=[k.vary("#4e5f4d", 0.05) for _ in range(6)])
    k.tube([(-275, -1, 156), (-268, -5, 128), (-266, -3, 106)], [5.6, 4.6, 3.8], "#4a5a49", 6)
    k.sheet(lambda u, v: (-276 + 3 * math.sin(v * 5) + 2 * u, 46 + u * 9 + 1.6 * math.sin(v * 7), 170 - v * 66), 2, 7, lambda i, j: ("#b0563f", "#d0b98a")[j % 2], both=True, out=(1, 0, 0))
    k.sheet(lambda u, v: (-273 + 2 * math.sin(v * 4 + 1) + 2 * u, 52 + u * 8 + 2 * math.sin(v * 5), 171 - v * 48), 2, 5, lambda i, j: ("#a34f3a", "#c9b182")[j % 2], both=True, out=(1, 0, 0))
    k.box((-272, 68, 112), (10, 24, 20), "#7a5434", 1.0)
    k.box((-266.4, 68, 117), (1.6, 25, 11), "#6b4a2e", 0.5)
    k.tube([(-274, 58, 122), (-279, 67, 171), (-274, 78, 122)], 1.1, "#6b4a2e", 4, ink=0.2)
    # Indoor shoes, one fallen over.
    for x, y, a in ((-268, 22, 12), (-262, 44, -30)):
        k.place(x, y, 0, a)
        k.blob((0, 0, 4), (12, 5, 5), "#6b5a7a", 0.06, flat=0)
        k.place()


def desk(k):
    """The heart of the room: 196 wide, right under the window, in the morning sun."""
    top, y0, y1, x0, x1 = 77.0, 258.0, 336.0, -106.0, 88.0
    k.into("HomeThings", 0.5).place()
    n = 4
    for i in range(n):
        a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        k.board((x0 - k.rng.uniform(0, 1.5), (a + b) / 2, top - 2.6), (x1 + k.rng.uniform(0, 1.5), (a + b) / 2, top - 2.6 + k.rng.uniform(-0.2, 0.2)), b - a - 0.5, 5.2, k.vary("#86613f", 0.07), (0, 0, 1), rough=0.3)
    for x in (x0 + 9, x1 - 9):
        for y in (y0 + 8, y1 - 8):
            k.box((x, y, 36), (9, 9, 72), k.vary("#74533a", 0.05), 0.7, shrink=(1.1, 1.1))
    k.board((x0 + 10, y0 + 5, 65), (x1 - 10, y0 + 5, 65), 14, 3, k.vary("#7c5a3d", 0.04), (0, 1, 0))
    for x0d, x1d in ((x0 + 14, x0 + 64), (x1 - 64, x1 - 14)):       # drawers on both sides, room for knees between
        k.box(((x0d + x1d) / 2, (y0 + y1) / 2 + 2, 46), (x1d - x0d + 6, y1 - y0 - 10, 50), k.vary("#775539", 0.04), 0.5)
        for i in range(3):
            z = 30 + i * 16.4
            out = 3.4 if (i == 2 and x0d < -40) else 0
            k.box(((x0d + x1d) / 2, y0 + 4 - out, z), (x1d - x0d, 4, 14), k.vary("#8f6a47", 0.06), 0.4)
            k.lathe([(1.4, 0), (2.5, 1.6), (2.2, 3.4), (0.5, 4)], 7, BRASS, ((x0d + x1d) / 2, y0 + 2 - out, z), (0, -1, 0), ink=0.25)
    z = top
    k.into("HomeThings", 0.3)

    def paper(name, x, y, w, h, yaw, lift=0.0, color=PAPER):
        k.place(x, y, z + lift, yaw)
        # Pictures lie so that somebody sitting at the desk can read them.
        u0, v0, u1, v1 = sheet.at(name)
        curl = k.rng.uniform(0.2, 1.4)
        k.sheet(lambda u, v: ((u - 0.5) * w, (0.5 - v) * h, 0.25 + curl * (abs(u - 0.5) * 2) ** 3), 4, 1, color, (u0, v0, u1, v1), both=False)
        k.place()
    k.sheet(lambda u, v: (-34 + (u - 0.5) * 78, 303 + (0.5 - v) * 56, z + 0.12 + 1.6 * max(0, abs(u - 0.5) * 2 - 0.86) * 7), 8, 2, PAPER, sheet.at("map"), both=False)
    paper("sketch1", -79, 282, 21, 27, 14, 0.3)
    paper("sketch2", -88, 311, 21, 27, -9, 0.5)
    paper("note1", 62, 273, 14, 18, -16, 0.2)
    paper("note2", 70, 286, 14, 18, 8, 0.5)
    paper("leaf1", 28, 277, 15, 12, -12, 0.3)
    paper("leaf2", -56, 268, 9, 12, 24, 0.7)
    for i in range(9):      # pencil shavings
        x, y = 36 + k.rng.normal(0, 5), 268 + k.rng.normal(0, 2.6)
        k.place(x, y, z + 0.3, k.rng.uniform(0, 360))
        k.poly([(0, 0, 0), (2.4, 0.3, 0.9), (2.0, 1.7, 0.3), (0.3, 1.3, 0)], "#d8b98a", out=(0, 0, 1))
        k.place()
    for x, y, a, c in ((20, 268, 25, "#c08a3a"), (47, 262, -32, "#7d3b34"), (-62, 292, 70, "#3f4a56")):
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0])
        p = np.array([x, y, z + 0.75])
        k.tube([p, p + d * 13], 0.62, c, 5, ink=0.22)
        k.tube([p + d * 13, p + d * 15.4], [0.6, 0.08], "#dcbf90", 5, ink=0.2)
    # Magnifying glass on the map.
    k.tube([(-22, 280, z + 1.2), (-9, 272, z + 1)], [1.2, 1.5], "#5d3b28", 6)
    ring = [(-28 + 6.4 * math.cos(math.tau * i / 10), 283.5 + 6.4 * math.sin(math.tau * i / 10), z + 1.3) for i in range(11)]
    k.tube(ring, 0.8, BRASS, 5, ink=0.25, caps=False)
    # Empty jars for whatever turns up.
    for i, (x, y, r, h) in enumerate(((66, 326, 5, 12), (78, 323, 4, 9), (54, 328, 4.4, 14), (79, 311, 3.6, 8))):
        jar(k, x, y, z, r, h, None, cork=i != 1)
    # Coffee.
    k.lathe([(4.2, 0), (4.9, 1), (5.2, 9.4), (4.5, 9.4), (4.2, 7.2)], 10, ["#8f5a44", "#a8705a", "#a8705a", "#7a4c3b"], (76, 268, z), caps=(True, False), ink=0.35)
    k.lathe([(4.25, 0), (4.2, 0.1)], 10, "#38241b", (76, 268, z + 7.2), ink=0)
    k.tube([(81, 268, z + 7.8), (84.5, 267.4, z + 6), (81, 267.6, z + 2.6)], 0.9, "#a8705a", 5, ink=0.25)
    # The brass lamp: foot, two arms, a bent shade.
    k.lathe([(9.4, 0), (9, 1.6), (3, 3), (1.6, 4.6)], 10, BRASS, (-92, 327, z))
    k.tube([(-92, 327, z + 4), (-95, 326, z + 28)], 1.1, BRASS, 5)
    k.tube([(-95, 326, z + 28), (-72, 315, z + 43)], 1.0, BRASS, 5)
    k.blob((-95, 326, z + 28), (2.2, 2.2, 2.2), "#9c7434", 0.03, detail=1)
    k.lathe([(2.2, 0), (4, 2), (10.4, 13), (9.6, 13), (3, 3)], 10, ["#c79a4c", "#b98d43", "#8f6a2e", "#e6cf93"], (-72, 315, z + 45), (0.55, -0.35, -0.8), caps=(True, False))
    # Books standing at the window end, and an ink bottle.
    k.lathe([(3.2, 0), (3.6, 0.6), (3.6, 3.6), (1.6, 4.8), (1.6, 6.2)], 8, "#2f3646", (44, 320, z))
    k.block((x0, y0, 0), (x1, y1, 84))
    stool(k, -6, 226)


def stool(k, x, y):
    k.into("HomeThings", 0.45).place(x, y, 0, 78)
    chair(k)
    k.place()


def jar(k, x, y, z, r, h, fill=None, cork=True, label=None):
    k.lathe([(r * 0.92, 0), (r, 0.6), (r, h * 0.78), (r * 0.7, h * 0.9), (r * 0.74, h)], 8, "#a9b7a6" if fill is None else fill, (x, y, z), ink=0.25)
    if cork:
        k.lathe([(r * 0.66, 0), (r * 0.74, h * 0.13)], 7, "#b48c5a", (x, y, z + h * 0.99), ink=0.2)
    if label:
        k.poly([(x + r * 1.03, y - r * 0.6, z + h * 0.24), (x + r * 1.03, y + r * 0.6, z + h * 0.24), (x + r * 1.03, y + r * 0.6, z + h * 0.6), (x + r * 1.03, y - r * 0.6, z + h * 0.6)], PAPER, out=(1, 0, 0))


def corkboard(k):
    k.into("HomeThings", 0.45).place(192, 339, 0, -90)
    # Seen from the room: x runs left to right along the wall.
    w, h, z = 128, 84, 158
    u0, v0, u1, v1 = sheet.at("cork")
    k.poly([(2, -w / 2, z - h / 2), (2, w / 2, z - h / 2), (2, w / 2, z + h / 2), (2, -w / 2, z + h / 2)], "#b98d5c", out=(1, 0, 0), art=[(u1, v1), (u0, v1), (u0, v0), (u1, v0)])
    for a, b, up in (((-w / 2, z - h / 2), (w / 2, z - h / 2), 0), ((-w / 2, z + h / 2), (w / 2, z + h / 2), 0), ((-w / 2, z - h / 2), (-w / 2, z + h / 2), 1), ((w / 2, z - h / 2), (w / 2, z + h / 2), 1)):
        k.board((2.5, *a), (2.5, *b), 6, 4, k.vary("#76563a", 0.06), (1, 0, 0))
    pins = [("sketch3", 44, 12, 27, 34, 5), ("note3", 12, 21, 18, 23, -7), ("sketch4", -16, 9, 27, 34, -3), ("note5", -47, 20, 18, 23, 8), ("note6", -44, -21, 19, 24, -5), ("leaf1", 12, -20, 24, 19, 3)]
    for name, y, dz, pw, ph, a in pins:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        a0, b0, a1, b1 = sheet.at(name)

        def spot(u, v, y=y, dz=dz, pw=pw, ph=ph, c=c, s=s):
            p, q = (0.5 - u) * pw, (0.5 - v) * ph
            return 3.1 + 1.6 * v * v, y + p * c - q * s, z + dz + p * s + q * c
        k.sheet(spot, 1, 3, PAPER, (a0, b0, a1, b1), both=False, out=(1, 0, 0))
        k.lathe([(1.2, 0), (0.9, 1.1), (0.1, 1.4)], 6, ("#b0463a", "#3f6a72", "#c29a3a")[int(abs(y)) % 3], (3.4, y - ph * 0.44 * s, z + dz + ph * 0.44 * c), (1, 0, 0), ink=0.2)
    a0, b0, a1, b1 = sheet.at("calendar")
    k.poly([(1.4, -76 - 9, z - 24), (1.4, -76 + 9, z - 24), (1.4, -76 + 9, z + 1), (1.4, -76 - 9, z + 1)], PAPER, out=(1, 0, 0), art=[(a1, b1), (a0, b1), (a0, b0), (a1, b0)])
    k.place()


def stove(k):
    """A stone chimney with a small iron stove in front of it. Its door stands open."""
    k.into("HomeThings", 0.5).place()
    y0 = -340.0
    z, row = 0.0, 0
    while z < RIDGE - 66:
        h = k.rng.uniform(20, 29)
        half = 74 if z < 150 else max(40.0, 74 - (z - 150) * 0.5)
        depth = 34 if z < 150 else 24
        x = -half + (row % 2) * -9
        while x < half - 8:
            w = min(k.rng.uniform(24, 44), half - x + 4)
            w = half - x if half - x - w < 12 else w
            c = k.vary(STONE[int(k.rng.integers(5))], 0.07) * (0.94 if z < 170 else 1.0)
            if abs(x + w / 2 - 6) < 34 and 60 < z < 170:       # soot above the stove
                c = c * 0.72
            k.box((x + w / 2, y0 + depth / 2, z + h / 2), (w - 1.4, depth + k.rng.uniform(-2, 3), h - 1.2), c, 1.7, ink=0.35, grain=(1, 0, 0))
            x += w
        z += h
        row += 1
    k.board((-86, y0 + 25, 152), (86, y0 + 25, 153), 46, 8, k.vary("#6d4e35", 0.03), (0, 0, 1), rough=0.8)       # the mantel
    for x in range(-68, 76, 34):       # hearth stones
        for y in (y0 + 52, y0 + 84):
            k.box((x + k.rng.uniform(-1, 1), y, 2.2), (32.6, 30.6, 4.4 + k.rng.uniform(-0.6, 0.8)), k.vary(STONE[int(k.rng.integers(5))], 0.06) * 0.92, 0.8, ink=0.3)
    # The stove: legs, body with an open front, plate, pipe.
    cx, cy = 4.0, y0 + 66
    k.place(cx, cy, 4, 90)      # the front looks into the room
    for x in (-18, 18):
        for y in (-21, 21):
            k.tube([(x * 1.16, y * 1.16, 0), (x, y, 13)], [3.2, 2.4], IRON, 5)
    k.box((0, 0, 14.5), (44, 52, 4), IRON, 0.4)
    for p, s in (((-21, 0, 38), (4, 52, 46)), ((0, -25, 38), (44, 4, 46)), ((0, 25, 38), (44, 4, 46)), ((21, 0, 56), (4, 52, 11)), ((21, 0, 19.5), (4, 52, 9)), ((21, -21, 38), (4, 10, 46)), ((21, 21, 38), (4, 10, 46))):
        k.box(p, s, k.vary("#403a3e", 0.05), 0.35)
    k.box((1, 0, 63), (52, 60, 4), "#4a4448", 0.5)
    for y in (-13, 13):
        k.lathe([(10, 0), (10, 0.7)], 10, "#353035", (0, y, 65), ink=0.2)
    k.place(cx, cy, 4, 90)
    # The little door, swung open to the side.
    k.box((36, 27.5, 36), (31, 3, 29), "#453f43", 0.3)
    k.lathe([(1.2, 0), (2, 2), (0.6, 5)], 6, BRASS, (47, 26, 38), (0, -1, 0), ink=0.2)
    for i, (x, y, a) in enumerate(((2, -5, 12), (4, 7, -9), (0, 1, 78))):       # what burns
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]) * 14
        p = np.array([x, y, 21 + 5 * (i == 2)])
        k.tube([p - d, p + d], 3.6, "#4a332a", 6, ink=0.2)
    k.tube([(-8, 0, 65), (-8, 0, 118), (-24, 0, 134), (-40, 0, 136)], [7.4, 7.2, 7.2, 7.2], "#3f3a3e", 8)
    for z in (90, 116):
        k.lathe([(8.4, 0), (8.4, 2.6)], 8, "#4b454a", (-8, 0, z), ink=0.25)
    k.place()
    # The kettle.
    k.place(cx + 13, cy + 2, 69, 40)
    k.lathe([(7, 0), (9.6, 2), (9.8, 6), (7, 11), (3.4, 12.6)], 10, ["#6e8288", "#7b9096", "#7b9096", "#6e8288"], ink=0.4)
    k.lathe([(1.2, 0), (1.8, 1.6), (0.4, 2.6)], 6, IRON, (0, 0, 12.6), ink=0.2)
    k.tube([(8, 0, 5), (13, 0, 9), (15, 0, 12)], [2.2, 1.5, 1.2], "#7b9096", 6)
    k.tube([(-6, 0, 11), (-5, 0, 19), (5, 0, 19), (6, 0, 11)], 0.9, IRON, 5, ink=0.25)
    k.place()
    # On the mantel: candles, a clay fox, a jug.
    for x, h, r in ((-62, 12, 2.4), (-55, 8, 2.6)):
        k.lathe([(r * 1.7, 0), (r * 1.7, 0.8)], 8, "#7a7f73", (x, y0 + 30, 157), ink=0.2)
        k.lathe([(r, 0), (r * 0.94, h)], 7, "#efe5cb", (x, y0 + 30, 157.6), ink=0.25)
    k.lathe([(5, 0), (7.6, 4), (7.4, 10), (4, 15), (4.6, 18)], 9, ["#b9835c", "#c7946b", "#b9835c", "#a87450"], (58, y0 + 28, 157))
    for i in range(5):
        a = math.tau * i / 5
        k.tube([(58, y0 + 28, 174), (58 + 5 * math.cos(a), y0 + 28 + 4 * math.sin(a), 190), (58 + 10 * math.cos(a), y0 + 30 + 7 * math.sin(a), 199 + 3 * math.sin(3 * a))], [0.7, 0.5, 0.3], "#8b8a4c", 4, ink=0.15)
        k.blob((58 + 10 * math.cos(a), y0 + 30 + 7 * math.sin(a), 200 + 3 * math.sin(3 * a)), (2.4, 2.4, 3), k.vary("#c9a55a", 0.1), 0.1, detail=0, ink=0.2)
    k.blob((22, y0 + 29, 161), (7, 4, 4.4), "#b3653c", 0.05, flat=157)
    k.blob((30, y0 + 30, 165), (4, 3.4, 3.6), "#bb6d42", 0.05)
    for s in (-1, 1):
        k.lathe([(1.4, 0), (0.1, 3.4)], 4, "#a45a34", (30, y0 + 30 + s * 1.9, 167.6), ink=0.2)
    k.block((-78, -340, 0), (78, -303, 200))
    k.block((-28, -303, 0), (36, -238, 80))
    # Firewood in a basket.
    bx, by = 118.0, -296.0
    k.lathe([(20, 0), (24, 6), (26, 26), (24.4, 26), (22, 8)], 12, ["#a07a4c", "#b08a58", "#8b6a42", "#6d5234"], (bx, by, 0), caps=(True, False), rough=0.02)
    for h in (8, 15, 22):
        ring = [(bx + (23.6 + h * 0.1) * math.cos(math.tau * i / 12), by + (23.6 + h * 0.1) * math.sin(math.tau * i / 12), h) for i in range(13)]
        k.tube(ring, 1.1, k.vary("#8d6b43", 0.05), 4, ink=0.2, caps=False)
    for i in range(7):
        a = k.rng.uniform(0, math.tau)
        x, y = bx + math.cos(a) * 11 * (i > 0), by + math.sin(a) * 11 * (i > 0)
        log(k, (x, y, 8), (x + k.rng.uniform(-9, 9), y + k.rng.uniform(-9, 9), 44 + k.rng.uniform(-4, 8)), 5.0)
    k.block((bx - 26, by - 26, 0), (bx + 26, by + 26, 45))


def log(k, a, b, r):
    a, b = np.asarray(a, float), np.asarray(b, float)
    k.tube([a, (a + b) / 2, b], r, k.vary("#6b4f38", 0.08), 6, rough=0.12, ink=0.35)
    d = unit(b - a)
    k.tube([b, b + d * 0.5], r * 0.82, k.vary("#cda671", 0.06), 6, ink=0)
    k.tube([a, a - d * 0.5], r * 0.82, k.vary("#cda671", 0.06), 6, ink=0)


def kitchen(k):
    """Along the back wall: counter, shelves, hanging pans."""
    k.into("HomeThings", 0.5).place()
    x0, x1, y0, y1, top = -288.0, -228.0, -334.0, -58.0, 86.0
    k.box(((x0 + x1) / 2, (y0 + y1) / 2, 42), (x1 - x0 - 6, y1 - y0 - 6, 82), k.vary("#7d5b3f", 0.03), 0.3)
    n = 5
    for i in range(n):
        a = y0 + (y1 - y0) * i / n
        b = y0 + (y1 - y0) * (i + 1) / n
        k.box((x1 - 1.6, (a + b) / 2, 41), (3, b - a - 3, 68), k.vary("#8f6b49", 0.06), 0.5)
        for zz in (18, 63):
            k.board((x1 + 0.4, a + 3, zz), (x1 + 0.4, b - 3, zz), 7, 1.8, k.vary("#7f5e40", 0.05), (1, 0, 0))
        k.lathe([(1.2, 0), (2.1, 1.6), (0.5, 3)], 6, IRON, (x1 + 0.4, b - 8, 44), (1, 0, 0), ink=0.2)
    for i in range(3):
        x = x0 + 10 + i * 21
        k.board((x, y0, top - 2), (x, y1 + 3, top - 2 + k.rng.uniform(-0.3, 0.3)), 20.4, 5, k.vary("#a57d54", 0.05), (0, 0, 1), rough=0.3)
    k.block((x0, y0, 0), (x1 + 2, y1 + 3, 92))
    z = top + 0.6
    k.into("HomeThings", 0.35)
    # Bread on its board, a knife, apples, a bowl with eggs.
    k.box((-252, -100, z + 1), (30, 44, 2), "#b58b5c", 0.4)
    k.blob((-254, -106, z + 7), (9, 15, 7), "#b97a3e", 0.06, detail=2, flat=z + 2)
    for i in range(3):
        k.tube([(-261, -112 + i * 7, z + 12), (-254, -110 + i * 7, z + 14.4), (-247, -108 + i * 7, z + 12)], 0.8, "#e1b878", 4, ink=0)
    k.board((-240, -88, z + 2.4), (-243, -68, z + 2.4), 2.6, 0.5, "#b9bcb8", (0, 0, 1), rough=0.05)
    k.tube([(-243, -68, z + 2.6), (-244.4, -59, z + 2.6)], 1.1, "#5a3a28", 5)
    k.lathe([(5, 0), (12, 6), (14, 9), (12.8, 9), (6, 2)], 11, ["#8d9a8b", "#a3b0a0", "#8d9a8b", "#d8d6c4"], (-250, -150, z), caps=(True, False))
    for x, y, c in ((-254, -153, "#a8412f"), (-246, -146, "#b8622f"), (-250, -157, "#93402f"), (-251, -148, "#a89a3a")):
        k.blob((x, y, z + 8.4), (4.2, 4.2, 4), c, 0.04, ink=0.25)
        k.tube([(x, y, z + 11.6), (x + 0.8, y, z + 14)], 0.35, "#4a3524", 4, ink=0)
    # A stack of plates, two mugs, a crock with spoons.
    for i in range(4):
        k.lathe([(5, 0), (11, 1.4), (10.6, 1.9), (5, 0.7)], 12, k.vary(("#c9b795", "#9fae9c", "#c9b795", "#b7886a")[i], 0.03), (-262, -190, z + i * 1.7), ink=0.22)
    for y, c in ((-212, "#7f9690"), (-224, "#b98a62")):
        k.lathe([(3.6, 0), (4.4, 1), (4.6, 8.6), (4, 8.6), (3.8, 2)], 9, [c, c, c, "#5b463a"], (-258, y, z), caps=(True, False), ink=0.3)
    k.lathe([(6, 0), (7.4, 3), (7, 14), (6.2, 14), (6, 4)], 9, ["#a99a80", "#bcae92", "#a99a80", "#5f5444"], (-268, -248, z), caps=(True, False))
    for i, a in enumerate((0.3, 1.5, 2.8, 4.4)):
        k.tube([(-268, -248, z + 5), (-268 + 6 * math.cos(a), -248 + 6 * math.sin(a), z + 27 + i * 1.6)], 0.7, "#b48a58", 4, ink=0.2)
        k.blob((-268 + 6.6 * math.cos(a), -248 + 6.6 * math.sin(a), z + 29 + i * 1.6), (2.4, 2.4, 3.4), "#b48a58", 0.04, detail=0, ink=0.2)
    # A basin with a cloth over its edge.
    k.lathe([(12, 0), (19, 9), (21, 13), (19.6, 13), (13, 2)], 12, ["#8f9a9c", "#a5b0b0", "#8f9a9c", "#6d7a7c"], (-256, -300, z), caps=(True, False))
    k.sheet(lambda u, v: (-237 + 8 * (1 - v) * 0 + 3 * math.sin(v * 3), -306 + u * 16, z + 13.6 - 22 * v), 3, 4, "#d9c7a0", sheet.at("towel"), out=(1, 0, 0))
    # Two shelves with jars, and herbs hung to dry underneath.
    k.into("HomeThings", 0.45)
    for zz, lo, hi in ((214, -334, -204), (186, -334, -204), (214, -88, -20)):
        k.board((-277, lo, zz), (-277, hi, zz + 1), 26, 3.4, k.vary("#8a6545", 0.05), (0, 0, 1))
        for y in (lo + 12, hi - 12):
            k.board((-288, y, zz - 15), (-268, y, zz - 3), 4, 3, k.vary("#74553a", 0.05), (0, 1, 0))
    fills = ["#b7a067", "#8a5a3c", "#7d8a55", "#c9b27a", "#a4553c", "#94835f", "#6d7a63", "#d2c08c"]
    k.into("HomeThings", 0.3)
    for zz in (187.8, 215.8):
        y = -326.0
        while y < -214:
            r, h = k.rng.uniform(4, 6.4), k.rng.uniform(10, 17)
            jar(k, -276 + k.rng.uniform(-3, 3), y + r, zz, r, h, k.vary(fills[int(k.rng.integers(len(fills)))], 0.06), label=k.rng.random() < 0.6)
            y += r * 2 + k.rng.uniform(1, 5)
    for i, y in enumerate((-80, -66, -50, -34)):
        jar(k, -277, y, 215.8, 5, 12 + i % 2 * 3, k.vary(fills[i], 0.05), label=True)
    for y, c in ((-322, "#7e8a4a"), (-300, "#a08a4e"), (-276, "#8a6f7a"), (-250, "#74804a"), (-226, "#a3823f")):
        bunch(k, (-272, y, 183), c, 24)
    # Iron pans on a rail beside the window.
    k.tube([(-284, -90, 176), (-284, -14, 176)], 1.1, IRON, 5)
    for y, r, c in ((-78, 11, "#3a3538"), (-52, 8.6, "#403a3c"), (-32, 7, "#8a5a3a")):
        k.lathe([(r * 0.86, 0), (r, 3.4), (r * 0.9, 3.4), (r * 0.78, 0.8)], 11, [c, c, rgb(c) * 0.8], (-284, y, 176 - r - 17), (1, 0, 0), caps=(True, False))
        k.board((-282, y, 176 - 17.6), (-282.6, y, 175), 2.6, 1, c, (1, 0, 0))


def bunch(k, top, color, length):
    top = np.asarray(top, float)
    k.lathe([(1.2, -4), (1.6, 0)], 5, "#b89a68", top - (0, 0, 3), ink=0.15)
    for i in range(7):
        a = math.tau * i / 7 + k.rng.uniform(-0.3, 0.3)
        e = top + (math.cos(a) * 5, math.sin(a) * 5, -length * k.rng.uniform(0.75, 1.05))
        m = top + (math.cos(a) * 3.4, math.sin(a) * 3.4, -length * 0.45)
        s = np.array([-math.sin(a), math.cos(a), 0]) * 2.2
        c = k.vary(color, 0.1)
        k.poly([top - (0, 0, 4), m - s, e, m + s], c, out=(math.cos(a), math.sin(a), 0))
        k.poly([top - (0, 0, 4), m - s, e, m + s], c * 0.8, out=(-math.cos(a), -math.sin(a), 0))


def table(k):
    k.into("HomeThings", 0.5).place(172, -204, 0, 6)
    for i in range(3):
        k.board((-36, -23 + i * 23, 71), (37, -23 + i * 23, 71 + k.rng.uniform(-0.3, 0.3)), 22.6, 4.4, k.vary("#9b754f", 0.06), (0, 0, 1), rough=0.4)
    for x in (-29, 29):
        for y in (-27, 27):
            k.box((x, y, 34), (6.4, 6.4, 68), k.vary("#7f5e41", 0.05), 0.5, shrink=(1.15, 1.15))
    for y in (-27, 27):
        k.board((-28, y, 63), (28, y, 63), 9, 2.4, k.vary("#7f5e41", 0.05), (0, 1, 0))
    k.into("HomeThings", 0.32)
    k.lathe([(5.2, 0), (12, 1.6), (11.6, 2.2), (5, 0.9)], 12, "#a8b3a2", (-4, -2, 73.4))
    k.lathe([(4, 0), (8.2, 5), (9, 7), (8, 7), (4.6, 1.4)], 10, ["#b98a62", "#c79a72", "#b98a62", "#e0d2b0"], (-4, -2, 75), caps=(True, False))
    k.tube([(9, -12, 74), (13, 5, 74.2)], 0.5, "#a9aba4", 4, ink=0.15)
    k.lathe([(4, 0), (5.6, 3), (5, 9), (2.4, 13), (2.8, 15)], 9, "#6f8a8a", (20, 18, 73.4))
    for i, (dx, dy, h, c) in enumerate(((-3, 2, 33, "#c9a23a"), (3, 4, 29, "#d8c6a0"), (1, -5, 35, "#b8705a"), (5, -1, 26, "#c9a23a"))):
        p = np.array([20, 18, 86.0])
        e = np.array([20 + dx * 1.7, 18 + dy * 1.7, 73.4 + h])
        k.tube([p, (p + e) / 2 + (0, 0, 2), e], 0.4, "#6d7a42", 4, ink=0.1)
        for q in range(6):
            a = math.tau * q / 6
            u, w = np.array([math.cos(a), math.sin(a), 0.35]), np.array([-math.sin(a), math.cos(a), 0]) * 1.2
            k.poly([e, e + u * 1.8 - w, e + u * 4, e + u * 1.8 + w], c, out=(0, 0, 1))
            k.poly([e, e + u * 1.8 - w, e + u * 4, e + u * 1.8 + w], rgb(c) * 0.75, out=(0, 0, -1))
        k.blob(e, (1.3, 1.3, 1.2), "#7a4a2a", 0.05, detail=0, ink=0.15)
    k.place()
    k.block((134, -240, 0), (210, -168, 78))
    k.into("HomeThings", 0.45).place(108, -196, 0, -8)
    chair(k)
    k.place()
    k.block((92, -214, 0), (126, -178, 50))


SHELF = dict(x=274.0, y0=104.0, y1=304.0, top=142.0, levels=(12.0, 54.0, 96.0))


def shelves(k):
    """The collection. Empty for now, apart from what anybody has on a shelf."""
    s = SHELF
    k.into("HomeThings", 0.5).place()
    for y in (s["y0"], (s["y0"] + s["y1"]) / 2, s["y1"]):
        k.board((s["x"], y, 0), (s["x"], y, s["top"] + (3 if y != s["y0"] else 0)), 30, 4, k.vary("#7d5b3e", 0.05), (0, 1, 0), rough=0.6)
    for z in (*s["levels"], s["top"] - 4):
        k.board((s["x"], s["y0"] - 3, z), (s["x"], s["y1"] + 3, z + k.rng.uniform(-0.8, 0.8)), 31, 4, k.vary("#94704c", 0.06), (0, 0, 1), rough=0.5)
    k.board((s["x"] + 13, s["y0"], 70), (s["x"] + 13, s["y1"], 71), 130, 1.4, k.vary("#6d4f37", 0.03), (1, 0, 0))
    k.into("HomeThings", 0.32)
    # Dust marks where things used to stand would say too much. A feather, a stone and a snail shell say: there is room.
    z = s["levels"][2] + 2.4
    k.blob((s["x"] - 2, 126, z + 3), (6, 5, 3.4), "#8d8f8a", 0.1, flat=z)
    k.lathe([(4, 0), (3.6, 3), (1.6, 5.4), (0.2, 6)], 8, "#c4a27a", (s["x"] - 4, 280, z), ink=0.25)
    k.poly([(s["x"] - 8, 232, s["top"] - 1.6), (s["x"] - 6, 244, s["top"] - 1), (s["x"] - 5, 256, s["top"] - 1.4), (s["x"] - 9, 244, s["top"] - 1)], "#5f6a72", out=(0, 0, 1))
    k.block((s["x"] - 16, s["y0"] - 4, 0), (s["x"] + 16, s["y1"] + 4, s["top"]))


def rugs(k):
    k.into("HomeThings", 0.0).place(40, 6, 0, 4)
    u = sheet.at("rug")
    k.sheet(lambda a, b: ((b - 0.5) * 150, (a - 0.5) * 216, 0.7 + 0.5 * math.sin(a * 7) * math.sin(b * 5) + 1.6 * max(0, a - 0.94) * 16 * (b > 0.6)), 8, 6, "#9c6a4e", u, both=False)
    k.place(-158, 196, 0, 96)
    k.sheet(lambda a, b: ((a - 0.5) * 112, (b - 0.5) * 62, 0.7 + 0.4 * math.sin(a * 6 + b * 3)), 6, 3, "#6d7f78", sheet.at("rug_small"), both=False)
    k.place()


def curtains(k):
    """Cloth that hangs from a rod. UV3.y: how freely it may move, more towards the hem."""
    for way, holes in ((lambda y, d, z: (d * 0 + y, HY - d, z), SIDE[:1]), (lambda y, d, z: (-HX + d, y, z), BACK[1:]), (lambda y, d, z: (HX - d, y, z), FRONT[1:2])):
        for y0, y1, z0, z1 in holes:
            k.into("HomeThings", 0.3).place()
            k.tube([way(y0 - 18, 7, z1 + 12), way(y1 + 18, 7, z1 + 12.6)], 1.1, "#7a5a3e", 5)
            k.into("HomeCurtains", 0.0)
            span = (y1 - y0) * 0.24
            for a, b in ((y0 - 14, y0 - 14 + span + 10), (y1 + 14, y1 + 14 - span - 10)):
                def cloth(u, v, a=a, b=b):
                    y = a + (b - a) * u * (1 - 0.18 * math.sin(v * 3.1)) + (a - b) * 0
                    d = 7 + 3.0 * math.sin(u * 15 + 0.6) * (0.5 + 0.5 * v)
                    return way(y, d, z1 + 12 - v * (z1 - z0 + 24))
                k.sheet(cloth, 9, 7, "#cbb48a", sheet.at("curtain"), part=lambda u, v: v * v * (0.45 + 0.55 * u), out=np.array(way(0, 9, 0)) - np.array(way(0, 0, 0)))


def door(k):
    """Hinged on its -Y side. Built closed, the material swings it open."""
    y0, y1, _, z1 = DOOR
    k.into("HomeDoor", 0.45).place()
    n = 5
    for i in range(n):
        a, b = y0 + 2 + (y1 - y0 - 4) * i / n, y0 + 2 + (y1 - y0 - 4) * (i + 1) / n
        k.board((HX + 7, (a + b) / 2, 2), (HX + 7, (a + b) / 2, z1 - 2 - k.rng.uniform(0, 0.8)), b - a - 0.7, 5, k.vary("#7c5a3c", 0.07), (1, 0, 0), rough=0.3)
    for s in (-1, 1):
        for z in (32, 176):
            k.board((HX + 7 + s * 3.4, y0 + 5, z), (HX + 7 + s * 3.4, y1 - 5, z + 0.6), 15, 2.2, k.vary("#6b4d34", 0.05), (1, 0, 0))
        k.board((HX + 7 + s * 3.4, y0 + 10, 38), (HX + 7 + s * 3.4, y1 - 10, 170), 13, 2.0, k.vary("#6b4d34", 0.05), (1, 0, 0))
        k.lathe([(2.2, 0), (1.3, 1.5), (3, 4), (2.6, 6), (0.6, 6.6)], 8, BRASS, (HX + 7 + s * 3.6, y1 - 12, 104), (s, 0, 0), ink=0.3)
    for z in (32, 176):
        k.board((HX + 11.8, y0 + 3, z), (HX + 11.8, y0 + 46, z), 4.4, 1.0, IRON, (1, 0, 0), rough=0.1)


def porch(k, ground):
    """Deck, two steps, posts, a roof of its own, and what collects beside a door."""
    x0, x1, h = HX + WALL, HX + WALL + PORCH, PORCH_HALF
    k.into("HomePorch", 0.5).place()
    x = x0
    while x < x1 - 2:
        w = min(k.rng.uniform(20, 27), x1 - x)
        w = x1 - x if x1 - x - w < 8 else w
        cuts = sorted(k.rng.uniform(-h + 80, h - 80, 1))
        y = -h
        for e in (*cuts, h):
            k.board((x + w / 2, y + 0.4, -5), (x + w / 2, e, -5 + k.rng.uniform(-0.3, 0.3)), w - 0.8, 6, k.vary(("#8c7257", "#7f6a54", "#957c61")[int(k.rng.integers(3))], 0.06), (0, 0, 1), rough=0.35)
            y = e
        x += w
    k.board((x1 - 2, -h, -15), (x1 - 2, h, -15), 15, 4, k.vary("#6d543e", 0.04), (1, 0, 0))
    for s in (-1, 1):
        k.board((x0, s * (h - 2), -15), (x1, s * (h - 2), -15), 15, 4, k.vary("#6d543e", 0.05), (0, 1, 0))
    mid = (DOOR[0] + DOOR[1]) / 2
    for i, z in enumerate((-19.0, -36.0)):
        c = x1 + 14 + i * 30
        for s in (-1, 1):
            k.board((c - 13 + s * 13.4, mid - 82 - i * 3, z), (c - 13 + s * 13.4, mid + 82 + i * 3, z + k.rng.uniform(-0.6, 0.6)), 26, 6, k.vary("#8a7259", 0.06), (0, 0, 1), rough=0.8)
        for y in (mid - 74, mid + 74):
            k.box((c, y, z - 22), (44, 9, 38), k.vary("#6a5340", 0.05), 0.8)
    posts = [(x1 - 9, y) for y in (-h + 8, -118, 112, h - 8)]
    for x, y in posts:
        z = ground(x, y)
        k.box((x, y, z / 2 - 8), (16, 16, max(6, -z + 6)), k.vary("#7d7a70", 0.06), 1.4)
        k.tube([(x, y, -4), (x + k.rng.uniform(-2, 2), y + k.rng.uniform(-2, 2), 104), (x, y, 214)], [8, 6.6, 7.4], k.vary("#6f543c", 0.05), 7, rough=0.09)
        for s in (-1, 1):
            if abs(y + s * 40) < h + 4:
                k.board((x, y + s * 4, 178), (x, y + s * 34, 211), 7, 6, k.vary("#64492f", 0.05), (1, 0, 0), rough=0.6)
    k.board((x1 - 9, -h - 14, 218), (x1 - 9, h + 14, 219), 15, 13, k.vary("#6b4e36", 0.04), (0, 0, 1), rough=0.7)
    # The rail, open where the steps are.
    for a, b in ((-h + 8, -118), (112, h - 8)):
        k.board((x1 - 9, a, 78), (x1 - 9, b, 79), 9, 5, k.vary("#7a5f46", 0.05), (0, 0, 1), rough=0.5)
        m = 6
        for i in range(1, m):
            y = a + (b - a) * i / m
            k.tube([(x1 - 9, y, 0), (x1 - 9 + k.rng.uniform(-1.5, 1.5), y + k.rng.uniform(-2, 2), 77)], 2.2, k.vary("#7a5f46", 0.07), 5, rough=0.1, ink=0.35)
    # Porch roof.
    z_in, z_out, reach = 246.0, 213.0, x1 + 24
    n_rows, greens = 6, ["#40452f", "#3b402d", "#464a34", "#4a4c36"]
    d = unit((reach - x0, 0, z_out - z_in))
    out = np.array([-d[2], 0, d[0]])
    L = math.hypot(reach - x0, z_out - z_in)
    k.into("HomePorchRoof", 0.5)
    for r in range(n_rows):
        y = -h - 26
        while y < h + 24:
            w = min(k.rng.uniform(38, 64), h + 26 - y)
            a, b = L * r / n_rows - 3, L * (r + 1) / n_rows + k.rng.uniform(2, 8)
            c = k.vary(greens[int(k.rng.integers(4))], 0.07)
            if k.rng.random() < 0.3:
                c = c * 0.55 + rgb("#59612f") * 0.45
            p = [np.array([x0, 0, z_in + 8]) + d * a + out * 2, np.array([x0, 0, z_in + 8]) + d * b + out * (5 + k.rng.uniform(0, 2))]
            q = [np.array([p[i][0], yy, p[i][2]]) for i in (0, 1) for yy in (y + 0.6, y + w)]
            k.body([*(v - out * 4 for v in q), *q], [(4, 5, 7, 6), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)], c, d)
            y += w
    for i in range(8):
        a, b = L * i / 8, L * (i + 1) / 8
        p, q = np.array([x0, 0, z_in + 4]) + d * a, np.array([x0, 0, z_in + 4]) + d * b
        k.poly([(p[0], -h - 24, p[2]), (p[0], h + 24, p[2]), (q[0], h + 24, q[2]), (q[0], -h - 24, q[2])], k.vary("#8a7055", 0.06), out=-out, grain=(0, 1, 0))
    for y in (-h + 8, -200, -118, -4, 112, 205, h - 8):
        k.board((x0, y, z_in - 3), (reach - 6, y, z_out + 1), 9, 7, k.vary("#6d5038", 0.05), (0, 1, 0), rough=0.5)
    # A lantern on a bracket, boots, a broom.
    k.into("HomePorch", 0.4)
    ly = DOOR[1] + 24
    k.tube([(x0 + 1, ly, 196), (x0 + 22, ly, 202), (x0 + 24, ly, 194)], [1.5, 1.2, 1.0], IRON, 5)
    k.board((x0 + 1.5, ly, 184), (x0 + 1.5, ly, 206), 6, 2, IRON, (1, 0, 0))
    k.lathe([(5.4, 0), (6, 1.6), (5.2, 2.4)], 6, IRON, (x0 + 24, ly, 170), rough=0.01)
    k.lathe([(4.4, 0), (5, 6), (4.2, 13)], 6, "#e8c77a", (x0 + 24, ly, 172), rough=0.01, ink=0, glow=0.55)
    for i in range(6):
        a = math.tau * i / 6
        k.tube([(x0 + 24 + 5 * math.cos(a), ly + 5 * math.sin(a), 172), (x0 + 24 + 4.6 * math.cos(a), ly + 4.6 * math.sin(a), 186)], 0.5, IRON, 4, ink=0.12)
    k.lathe([(6.4, 0), (4, 3.4), (1.2, 6)], 6, IRON, (x0 + 24, ly, 185), rough=0.01)
    k.tube([(x0 + 24, ly, 190), (x0 + 24, ly, 195)], 0.6, IRON, 4, ink=0.2)
    for i, (dx, dy, a) in enumerate(((16, -96, 6), (20, -78, -14))):
        k.place(x0 + dx, dy, -2, a)
        k.lathe([(5.6, 6), (5.4, 14), (6.4, 27), (5.4, 27), (4.6, 16)], 8, ["#5c4433", "#6b5040", "#6b5040", "#2b201a"], (-3, 0, 0), caps=(False, False))
        k.blob((4, 0, 4.6), (12.4, 5.4, 6), "#5c4433", 0.05, flat=0.6)
        k.blob((4, 0, 1.6), (13, 6, 2.6), "#8a6a48", 0.12, flat=0)
        k.place()
    k.tube([(x0 + 9, -HY + 90, 0), (x0 + 3, -HY + 84, 130)], 1.5, "#b08a5c", 5)
    k.lathe([(8, 0), (5, 14), (2.4, 24)], 7, ["#b99a56", "#a88746"], (x0 + 9.6, -HY + 90.6, 0), (-0.05, -0.05, 1), rough=0.12)
    # The rain barrel at the corner under the eaves.
    bx, by = x0 - 6.0, HY + WALL + 34
    z = ground(bx, by)
    k.lathe([(25, 0), (30, 20), (31.5, 40), (30, 60), (26, 80), (23.6, 80), (24, 70)], 12, [k.vary("#76583d", 0.05) for _ in range(5)] + ["#3c2e22"], (bx, by, z - 2), caps=(True, False), rough=0.015)
    k.lathe([(24.2, 0), (24.1, 0.2)], 12, "#5c7a78", (bx, by, z + 68), ink=0)
    for q, r in ((10, 28.6), (28, 31.6), (52, 31.4), (72, 28.4)):
        k.lathe([(r, 0), (r, 4)], 12, "#57504b", (bx, by, z + q - 2), rough=0.0, ink=0.2, caps=(False, False))
    k.block((bx - 26, by - 26, z - 20), (bx + 26, by + 26, z + 80))
    # Chopping block, axe, and the winter's wood along the wall by the stove.
    cx, cy = x0 + 74.0, -HY - 96
    z = ground(cx, cy)
    k.tube([(cx, cy, z - 8), (cx + 1, cy, z + 38)], [26, 22], "#6b4f38", 10, rough=0.07)
    k.tube([(cx + 1, cy, z + 38), (cx + 1, cy, z + 38.8)], 19.6, "#c9a16c", 10, ink=0)
    k.tube([(cx + 4, cy + 2, z + 43), (cx + 46, cy - 22, z + 76)], [1.7, 1.9], "#a37c50", 6)
    k.body([(cx - 6, cy + 0, z + 36), (cx - 4, cy + 1.6, z + 36), (cx + 10, cy - 3, z + 50), (cx + 12, cy - 1.6, z + 50), (cx + 3, cy - 6, z + 52), (cx + 5, cy - 4.4, z + 52)],
           [(0, 1, 3, 2), (0, 2, 4), (1, 3, 5), (2, 3, 5, 4), (0, 1, 5, 4)], "#777b7d")
    k.block((cx - 25, cy - 25, z - 20), (cx + 25, cy + 25, z + 40))
    for i in range(5):
        a = k.rng.uniform(0, math.tau)
        r = k.rng.uniform(38, 62)
        p = np.array([cx + r * math.cos(a), cy + r * math.sin(a), 0])
        b = p + (k.rng.uniform(-24, 24), k.rng.uniform(-24, 24), 0)
        p[2], b[2] = ground(p[0], p[1]) + 4, ground(b[0], b[1]) + 4
        log(k, p, b, 5.4)
    wy = -HY - WALL - 24
    x = -220.0
    while x < 176:
        z = ground(x, wy) + 5
        r = 8.6
        rows = 6 + int(k.rng.integers(-1, 2))
        for i in range(rows):
            log(k, (x + (i % 2) * 8 + k.rng.uniform(-1, 1), wy + 21, z + i * 14.6), (x + (i % 2) * 8 + k.rng.uniform(-1, 1), wy - 24 + k.rng.uniform(-4, 4), z + i * 14.6), r + k.rng.uniform(-1.4, 0.8))
        x += 17.6
    k.block((-232, wy - 24, -90), (190, wy + 24, 70))


ROCKER = (HX + WALL + 84.0, 208.0, -24.0)      # x, y, yaw on the porch


def rocker(k):
    """The rocking chair. The material rocks it around the point under its middle."""
    x, y, a = ROCKER
    k.into("HomeRocker", 0.45).place(x, y, -2, a)
    c = "#8a6544"
    for s in (-1, 1):
        k.tube([(-40 + 80 * i / 8, s * 21, 1.8 + 9.5 * ((i - 4) / 4) ** 2) for i in range(9)], 2.4, k.vary(c, 0.04), 5)
        k.tube([(19, s * 20, 4), (18, s * 20, 62)], [2.6, 2.3], k.vary(c, 0.05), 6)
        k.tube([(-17, s * 19, 5), (-18, s * 19, 42), (-36, s * 18, 112)], [2.6, 2.7, 2.1], k.vary(c, 0.05), 6)
        k.board((-24, s * 21, 62), (25, s * 22, 64), 7, 3, k.vary(c, 0.05), (0, 0, 1))
    for i in range(5):
        k.board((-17 + i * 8.8, -21, 41 + i * 0.7), (-17 + i * 8.8, 21, 41 + i * 0.7), 8, 2.6, k.vary("#97714c", 0.06), (0, 0, 1), rough=0.4)
    for i in range(5):
        yy = -13 + i * 6.5
        k.board((-18.4, yy, 44), (-35, yy, 106), 4.4, 1.6, k.vary("#97714c", 0.06), (1, 0, 0.25), rough=0.3)
    k.board((-36.5, -20, 109), (-36.5, 20, 110), 12, 3, k.vary(c, 0.04), (1, 0, 0.25))
    u = sheet.at("quilt_back")
    k.sheet(lambda p, q: (-31 - 7 * q * (q < 0.5) + 3.4 * math.sin(p * 9) * 0.3 + (-9 if q > 0.45 else 0) * min(1, (q - 0.45) * 6), -17 + p * 34, 112 + 5 * math.sin(math.pi * min(1, q * 2.2)) * 0.6 - max(0, q - 0.45) * 78 - (0.45 - min(q, 0.45)) * 40),
            5, 6, "#9a6a5a", u, both=True, out=(-1, 0, 0.3))
    k.place()


def journal_on_desk(k):
    """Closed, with its strap, where the sun falls. It goes when the player takes it."""
    k.into("HomeDeskJournal", 0.35).place(2, 283, 77.2, 97)
    w, h, t = 21.0, 27.0, 3.6
    k.box((0, 0, t / 2), (w - 1, h - 1.2, t - 0.9), "#e4d7b5", 0.15, ink=0)
    k.box((0, 0, 0.3), (w, h, 0.7), "#5a3826", 0.15, ink=0.35)
    u0, v0, u1, v1 = sheet.at("journal")
    r = 1.8         # rounded, damaged corners
    rim = [(-w / 2, -h / 2 + r), (-w / 2 + r * 0.6, -h / 2 + 0.4), (w / 2 - r, -h / 2), (w / 2, -h / 2 + r * 1.2), (w / 2, h / 2 - r), (w / 2 - r * 0.7, h / 2), (-w / 2 + r, h / 2), (-w / 2, h / 2 - r * 0.8)]
    art = [(u0 + (x / w + 0.5) * (u1 - u0), v1 - (y / h + 0.5) * (v1 - v0)) for x, y in rim]
    k.body([(x, y, t - 0.5) for x, y in rim] + [(x, y, t + 0.3) for x, y in rim], [tuple(range(8)), tuple(range(8, 16))] + [(i, (i + 1) % 8, (i + 1) % 8 + 8, i + 8) for i in range(8)], "#6b4430", art={1: art}, ink=0.35)
    k.box((-w / 2 - 0.1, 0, t / 2), (1.5, h, t + 0.5), "#4f3021", 0.12, ink=0.35)
    for i, (x, c) in enumerate(((3, "#a5483a"), (6, "#57727a"), (8.4, "#c09a44"))):       # ribbons
        k.poly([(x - 0.7, -h / 2 + 1, t * 0.6), (x + 0.7, -h / 2 + 1, t * 0.6), (x + 0.9, -h / 2 - 3.4 - i, 0.5), (x - 0.5, -h / 2 - 3 - i, 0.5)], c, out=(0, 0, 1))
    k.place()


def souvenirs(k):
    """What the first dimension leaves on the shelf: a knot of wood that never quite holds still."""
    s = SHELF
    x, y, z = s["x"] - 2, 154.0, s["levels"][1] + 2.4
    k.into("HomeSouvenir1", 0.35).place(x, y, z)
    k.lathe([(7.4, 0), (8, 1.4), (6.6, 2.6)], 9, "#6d4f37")
    pts = [(5.6 * math.cos(t) * (1 + 0.36 * math.cos(1.5 * t)), 6.4 * math.sin(t) * (1 + 0.36 * math.cos(1.5 * t)), 14.5 + 5.4 * math.sin(1.5 * t)) for t in np.linspace(0, 4 * math.pi, 26)]
    k.tube(pts, 1.75, "#8a2f4e", 6, rough=0.08, caps=False)
    for i in (3, 10, 18):
        k.blob(pts[i], (2.4, 2.4, 2.9), "#c09a34", 0.1, detail=0, ink=0.25)
    k.lathe([(0.9, 0), (0.7, 8)], 5, "#6d4f37", (0, 0, 2.4), ink=0.2)
    k.place()


def chimney(k, ground):
    """Outside, up the wall by the stove and through the roof's edge."""
    k.into("HomeShell", 0.5).place()
    y0 = -HY - WALL
    top, row, z = RIDGE + 86, 0, ground(0, y0 - 20) - 14
    while z < top:
        h = k.rng.uniform(22, 32)
        half = 66 if z < 120 else max(33.0, 66 - (z - 120) * 0.42)
        depth = 46 if z < 120 else max(38.0, 46 - (z - 120) * 0.1)
        above = z > EAVES + 120
        x = -half - (row % 2) * 7
        while x < half - 6:
            w = min(k.rng.uniform(24, 44), half - x + 5)
            w = half - x + 3 if half - x - w < 11 else w
            c = k.vary(STONE[int(k.rng.integers(5))], 0.07)
            if z < 90:
                c = c * 0.7 + rgb("#6b7749") * 0.3
            k.box((x + w / 2, y0 - depth / 2 + (8 if above else 0), z + h / 2), (w - 1, depth + k.rng.uniform(-3, 4) + (16 if above else 0), h - 1), c, 2.0, ink=0.45, grain=(1, 0, 0))
            x += w
        z += h
        row += 1
    k.box((0, y0 - 15, top + 6), (84, 68, 8), k.vary("#7d796f", 0.04), 1.6)
    k.lathe([(15, 0), (13, 22), (15.6, 25), (12, 25), (11, 12)], 9, ["#9a6148", "#9a6148", "#87533e", "#33261f"], (-2, y0 - 15, top + 9), caps=(False, False), rough=0.03)
    k.block((-66, y0 - 48, -90), (66, y0, 200))
    return np.array([-2.0, y0 - 15, top + 36])


def growth(k, ground):
    """Ferns and long grass around the foundation, and moss where water stands."""
    k.into("HomeGrowth", 0.0).place()
    for _ in range(150):
        side = int(k.rng.integers(4))
        t = k.rng.uniform(-1, 1)
        off = abs(k.rng.normal(0, 26)) + 9
        X, Y = HX + WALL, HY + WALL
        x, y = [(X + off, t * Y), (-X - off, t * Y), (t * X, Y + off), (t * X, -Y - off)][side]
        if side == 0:
            if abs(y) < PORCH_HALF + 14:
                x, y = X + PORCH + off * 0.7, t * PORCH_HALF
                if -112 < y < 104:
                    continue
        if side == 3 and -240 < x < 190:
            y -= 52
        z = ground(x, y)
        if k.rng.random() < 0.3:
            fern(k, x, y, z, k.rng.uniform(34, 58))
        else:
            tuft(k, x, y, z, k.rng.uniform(26, 58))


def tuft(k, x, y, z, tall):
    was = k.part
    for _ in range(int(k.rng.integers(5, 9))):
        a, h, w = k.rng.uniform(0, math.tau), tall * k.rng.uniform(0.6, 1.15), k.rng.uniform(1.6, 2.9)
        o, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        r = np.array([x, y, z - 5]) + o * k.rng.uniform(0, 10)
        m, t = r + o * h * 0.14 + (0, 0, h * 0.6), r + o * h * k.rng.uniform(0.3, 0.6) + (0, 0, h)
        c = k.vary(("#8a9048", "#7d8844", "#9a994c")[int(k.rng.integers(3))], 0.08)
        k.part = [0.0, 0.0, 0.5, 0.5]
        k.poly([r - s * w, r + s * w, m + s * w * 0.8, m - s * w * 0.8], c * 0.8, out=o + (0, 0, 0.3))
        fix_part(k, r - s * w)
        k.part = [0.5, 0.5, 1.0]
        k.poly([m - s * w * 0.8, m + s * w * 0.8, t], c, out=o + (0, 0, 0.3))
        fix_part(k, m - s * w * 0.8)
    k.part = was


def fix_part(k, first):
    f = k.models[k.model][-1]
    if np.abs(f.p[0] - first).max() > 1e-6:
        f.part = f.part[::-1]


def fern(k, x, y, z, size):
    was = k.part
    n, spin = int(k.rng.integers(6, 9)), k.rng.uniform(0, math.tau)
    for i in range(n):
        a = spin + math.tau * i / n + k.rng.uniform(-0.2, 0.2)
        o, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        L = size * k.rng.uniform(0.8, 1.15)
        c = k.vary(("#647a42", "#56703c")[i % 2], 0.08)
        hs, ws, zs = (0, 0.4, 0.75, 1.0), (0.06, 0.24, 0.18, 0.01), (0, 0.45, 0.55, 0.36)
        pts = [[np.array([x, y, z]) + o * h * L * 0.85 + s * e * w * L + (0, 0, (q + (-0.05 if e == 0 else 0.03)) * L) for e in (-1, 0, 1)] for h, w, q in zip(hs, ws, zs)]
        for j in range(3):
            for e in (0, 1):
                k.part = [hs[j] * 0.8, hs[j] * 0.8, hs[j + 1] * 0.8, hs[j + 1] * 0.8]
                k.poly([pts[j][e], pts[j][e + 1], pts[j + 1][e + 1], pts[j + 1][e]], c * (0.85 + 0.2 * hs[j + 1]) * (1.0 if e else 0.92), out=(0, 0, 1))
                fix_part(k, pts[j][e])
    k.part = was


def build(ground):
    """ground(x, y): height of the forest floor in the home's own space."""
    k = Kit(11)
    wall(k, lambda y, z, d: np.array([HX + d, y, z], float), HY, FRONT, False)
    wall(k, lambda y, z, d: np.array([-HX - d, y, z], float), HY, BACK, False)
    wall(k, lambda y, z, d: np.array([y, HY + d, z], float), HX, SIDE, True)
    wall(k, lambda y, z, d: np.array([y, -HY - d, z], float), HX, HEARTH, True)
    k.into("HomeShell", 0.55)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((sx * (HX + WALL), sy * (HY + WALL), EAVES / 2 - 10), (13, 13, EAVES + 26), k.vary("#5f4733", 0.05), 0.8)
    roof(k)
    ground_floor(k, ground)
    chim = chimney(k, ground)
    for part in (bed, bedside, hooks, desk, corkboard, stove, kitchen, table, shelves, rugs, curtains, door, rocker, journal_on_desk, souvenirs):
        part(k)
    porch(k, ground)
    growth(k, ground)
    return k, chim


def solids():
    """Walls that stop the player: boxes in the home's own space, with a gap for the door."""
    X, Y, W = HX, HY, WALL
    out = [((-X - W, -Y - W, -90), (-X, Y + W, 330)), ((-X - W, Y, -90), (X + W, Y + W, 330)), ((-X - W, -Y - W, -90), (X + W, -Y, 330)),
           ((X, DOOR[1], -90), (X + W, Y + W, 330)), ((X, -Y - W, -90), (X + W, DOOR[0], 330)), ((X, DOOR[0], DOOR[3]), (X + W, DOOR[1], 330))]
    x1 = X + W + PORCH
    for a, b in ((-PORCH_HALF, -118), (112, PORCH_HALF)):
        out.append(((x1 - 13, a, -60), (x1 - 4, b, 90)))
    for s in (-1, 1):       # the ends of the porch have no rail, only the posts' width of beam
        out.append(((X + W, s * PORCH_HALF - 4, -60), (x1, s * PORCH_HALF + 4, 4)))
    x, y, _ = ROCKER
    out.append(((x - 34, y - 26, -2), (x + 8, y + 26, 60)))      # short enough to stand between it and the rail
    return out
