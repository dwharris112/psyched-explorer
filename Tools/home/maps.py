"""Draws the journal's maps.   python Tools/home/maps.py [name of a world ...]

T_Map_<world>.jpg       one double page: the ground, the creek, the trails and every tree where it really stands. The
                        material leaves out what has not been walked yet
T_JournalMarks.png      a small drawing with a name for every landmark of every world. The material puts it at the place that
                        the world's file says, so a landmark can move without drawing anything again

What a world is comes from SourceArt/Journal/worlds. A new world needs a file there and its colours in STYLES.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(ROOT, "Content", "Python"), os.path.join(HERE, "..", "preview")]
sys.dont_write_bytecode = True
import places  # noqa: E402
import psyche_files  # noqa: E402
import sketch  # noqa: E402
from ink import BROWN, GRAPHITE, INK, Paper, noise, oval, smooth  # noqa: E402

TEXTURES, WORLDS = os.path.join(ROOT, "SourceArt", "Textures"), os.path.join(ROOT, "SourceArt", "Journal", "worlds")
W, H = 3072, 2048
STEP = (512, 128)
MARK, ACROSS, DOWN = (320, 256), 6, 8       # one drawing, and how many are on the sheet
VALLEY = 8200.0
CREAM, PURPLE = (0.925, 0.875, 0.765), (0.735, 0.655, 0.80)
VIOLET = (0.30, 0.13, 0.36)
STYLES = {
    "forest": dict(paper=CREAM, ground="CollisionGround", low=(0.50, 0.62, 0.50), high=(0.80, 0.70, 0.48), water=(0.42, 0.58, 0.62), leaves=((0.46, 0.55, 0.28), (0.36, 0.48, 0.32), (0.62, 0.56, 0.28)), pen=GRAPHITE,
                   title="The woods around the house", under="(as far as I have walked)"),
    "eternal_afternoon": dict(paper=PURPLE, ground="CollisionGroundOtherb", low=(0.52, 0.36, 0.66), high=(0.86, 0.60, 0.66), water=(0.40, 0.42, 0.72), leaves=((0.52, 0.28, 0.58), (0.70, 0.34, 0.52), (0.42, 0.30, 0.66)),
                              pen=VIOLET, title="The Eternal Afternoon", under="(same woods. different idea)"),
}


def worlds():
    """All worlds in the order of their numbers."""
    found = [json.load(open(os.path.join(WORLDS, f), encoding="utf-8")) for f in sorted(os.listdir(WORLDS)) if f.endswith(".json")]
    return sorted(found, key=lambda w: w["number"])


def solids():
    """Where the trunks and the big rocks stand: x, y, height, width."""
    from preview import Ground
    ground = Ground(next(m for m in psyche_files.read(os.path.join(ROOT, "SourceArt", "Forest", "Collision.mesh")) if m.name == "CollisionGround"))
    model = next(m for m in psyche_files.read(os.path.join(ROOT, "SourceArt", "Home", "Solid.mesh")) if m.name == "CollisionSolidb")
    p = np.array([model.column(k) for k in range(3)]).T
    t = np.array(model.corners()).reshape(-1, 3)
    _, same = np.unique(np.round(p, 1), axis=0, return_inverse=True)
    same = same.ravel()
    boss = list(range(same.max() + 1))

    def find(a):
        while boss[a] != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a
    for tri in same[t]:
        a, b, c = (find(i) for i in tri)
        boss[b] = boss[c] = a
    root = np.array([find(i) for i in same])
    trees, rocks = [], []
    for r in np.unique(root):
        v = p[root == r]
        x, y = v[:, :2].mean(0)
        high, wide = v[:, 2].max() - ground.hit(x, y)[0], np.ptp(v[:, :2], axis=0).max()
        if math.hypot(x, y) < VALLEY + 300:
            (trees if high > 200 and wide < 0.6 * high else rocks).append((x, y, high, wide))
    return trees, [r for r in rocks if r[3] > 90]


def heights(name, bounds, nx=150, ny=100):
    from preview import Ground
    for file in ("Home/Solid.mesh", "Forest/Collision.mesh"):
        for m in psyche_files.read(os.path.join(ROOT, "SourceArt", *file.split("/"))):
            if m.name == name:
                g = Ground(m)
                xs, ys = np.linspace(bounds[0], bounds[2], nx), np.linspace(bounds[1], bounds[3], ny)
                return np.array([[g.hit(x, y)[0] if math.hypot(x, y) < VALLEY + 900 else np.nan for x in xs] for y in ys])
    raise KeyError(name)


def contour(p, z, level, to):
    """Short strokes where the ground has a certain height."""
    h, w = z.shape
    for j in range(h - 1):
        for i in range(w - 1):
            c = [z[j, i], z[j, i + 1], z[j + 1, i + 1], z[j + 1, i]]
            if np.isnan(c).any():
                continue
            spots = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            q = []
            for a in range(4):
                b = (a + 1) % 4
                if (c[a] < level) != (c[b] < level):
                    k = (level - c[a]) / (c[b] - c[a])
                    q.append((spots[a][0] + (spots[b][0] - spots[a][0]) * k, spots[a][1] + (spots[b][1] - spots[a][1]) * k))
            if len(q) == 2:
                p.d.line([(u * to[0] * p.SS, v * to[1] * p.SS) for u, v in q], fill=120, width=3)


def tree(p, x, y, z, kind, r, style, dream):
    """One small tree. Its foot is at x, y."""
    if dream:
        # The trees there have forgotten what trees look like.
        lean = 5 * math.sin(x * 0.01)
        p.curve([(x, y), (x + lean, y - 9 * z), (x + lean * 0.4, y - 17 * z)], width=2.4)
        c = (x + lean * 0.4, y - 24 * z)
        if kind == 0:
            q = oval(c[0], c[1], 10 * z, 13 * z, 9, rng=r, rough=0.1)
            p.curve(q + [q[0]], width=2.4)
        elif kind == 1:
            p.curve([(c[0] + (1.5 + a * 1.25) * z * math.cos(a), c[1] + (1.5 + a * 1.25) * z * math.sin(a)) for a in np.linspace(0, 8.6, 22)], width=2.2)
        else:
            for k in (-1, 0, 1):
                q = oval(c[0] + k * 8 * z, c[1] + abs(k) * 6 * z, 5 * z, 6 * z, 7, rng=r, rough=0.1)
                p.curve(q + [q[0]], width=2.0)
        return
    if kind == 0:
        p.line([(x, y), (x, y - 6 * z)], 3)
        for i in range(3):
            p.line([(x - (10 - i * 2.4) * z, y - (4 + i * 8) * z), (x, y - (14 + i * 8) * z), (x + (10 - i * 2.4) * z, y - (4 + i * 8) * z)], 2.6, 215)
    else:
        p.line([(x, y), (x, y - 11 * z)], 3)
        q = oval(x, y - 19 * z, (12 if kind == 1 else 9) * z, 10 * z, 8, rng=r, rough=0.12)
        p.curve(q + [q[0]], width=2.6, value=210)


def draw_map(world):
    """The ground of a world without its landmarks."""
    style, b, dream = STYLES[world["id"]], world["bounds"], world["number"] > 0
    p, r, pen = Paper(W, H, 31 + world["number"], style["paper"]), np.random.default_rng(4), style["pen"]
    k = W / (b[2] - b[0])
    at = lambda x, y: ((x - b[0]) * k, (y - b[1]) * k)      # noqa: E731
    T = lambda q: [at(*v) for v in q]       # noqa: E731

    # ---- low and high ground in thin colour
    z = heights(style["ground"], b)
    ok = ~np.isnan(z)
    lo, hi = np.percentile(z[ok], (8, 92))
    v = np.clip((np.where(ok, z, lo) - lo) / (hi - lo), 0, 1)
    v = np.asarray(Image.fromarray(ndimage.gaussian_filter(v, 1.6).astype(np.float32)).resize((W, H), Image.BICUBIC), float)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    cx, cy = at(0, 0)
    ragged = 90 * (noise(H, W, 260, r, 3) - 0.5)
    inside = np.clip((VALLEY * k + 40 - np.hypot(xx - cx, yy - cy) + ragged) / 60, 0, 1)
    blot = 0.55 + 0.9 * noise(H, W, 150, r, 3)
    for amount, color in ((np.clip(1 - v * 2.2, 0, 1) * 0.42, style["low"]), (np.clip(v * 2.0 - 0.9, 0, 1) * 0.44, style["high"])):
        p.a *= 1 - (amount * inside * blot)[:, :, None] * (1 - np.array(color))
    for level in np.linspace(lo, hi, 7)[1:-1]:
        contour(p, z, level, (W / (z.shape[1] - 1), H / (z.shape[0] - 1)))
    p.soak(pen, 0.34, 0.5, 0.8)

    # ---- the hills all around, which nobody has climbed
    for ring, count, size in ((8900, 38, 1.0), (10300, 40, 1.35), (11800, 46, 1.6)):
        for i in range(count):
            a = math.tau * (i + r.uniform(-0.25, 0.25)) / count
            x, y = at(ring * math.cos(a), ring * math.sin(a) * 0.98)
            w_, h_ = r.uniform(60, 96) * size, r.uniform(26, 46) * size
            # Not where something is written.
            written = (x < 1300 and y < 330) or (x > W - 420 and y < 420) or (x > W - 700 and y > H - 220) or (x < 520 and (300 < y < 960 if dream else y > H - 260 or 1450 < y < 1760))
            if -60 < x < W + 60 and -20 < y < H + 60 and not written:
                p.curve([(x - w_, y + 6), (x - w_ * 0.45, y - h_ * 0.8), (x, y - h_), (x + w_ * 0.5, y - h_ * 0.7), (x + w_, y + 8)], width=3, value=170)
                for s in range(5):
                    u = x + w_ * (0.12 + s * 0.14)
                    p.line([(u, y - h_ * (0.8 - s * 0.13)), (u + 10, y - h_ * (0.35 - s * 0.05))], 1.8, 120)
    p.soak(pen, 0.55)

    # ---- the creek
    reach = 8800
    xs = np.linspace(-reach, reach, 80)
    bank = [T([(x, places.creek(x) + d) for x in xs]) for d in (-190, 190)]
    p.wash(bank[0] + bank[1][::-1], style["water"], 0.62, 3.5, 0.5, 2.0)
    for q in bank:
        p.curve(q, width=3.4, wobble=2.0)
    for _ in range(34):
        x = r.uniform(-reach, reach - 400)
        p.line(T([(x, places.creek(x) + r.uniform(-90, 90)), (x + 330, places.creek(x + 330) + r.uniform(-90, 90))]), 2.0, 150)
    p.soak(pen if dream else (0.2, 0.3, 0.36), 0.85)

    # ---- the trails, dotted by many feet
    for line in [*places.TRAILS, places.DOOR_TRAIL]:
        q, run = smooth(T(line), n=40), 0.0
        for a, c in zip(q, q[1:]):
            if math.hypot(a[0] - cx, a[1] - cy) > 9000 * k:
                continue
            run += math.dist(a, c)
            if run > 24:
                run = 0.0
                d = math.dist(a, c) or 1
                p.line([a, (a[0] + (c[0] - a[0]) / d * 13, a[1] + (c[1] - a[1]) / d * 13)], 4.6, 225, 0.5)
    p.soak(VIOLET if dream else BROWN, 0.9)

    # ---- every tree and every big rock, where it stands
    trees, rocks = SOLIDS or solids()
    spots = np.array(T([m["at"] for m in world["landmarks"]]) or [(-999, -999)])
    sun = np.array((-0.752, -0.659))         # long shadows that never move, away from the sun
    for n, (x, y, high, wide) in enumerate(sorted(trees, key=lambda e: e[1])):
        u, w_ = at(x, y)
        near = spots - (u, w_)
        if ((np.abs(near[:, 0]) < 58) & (near[:, 1] < 92) & (near[:, 1] > -62)).any():
            continue        # room for the drawing of a landmark
        if u < 1290 and w_ < 270:
            continue        # and for the name of the map
        kind, size = int(noise_at(x, y) * 3) % 3, 1.15 + 0.5 * min(1.0, high / 1200) + r.uniform(-0.12, 0.12)
        leaf = style["leaves"][kind]
        p.wash(oval(u + r.uniform(-3, 3), w_ - 19 * size, 12 * size, 12 * size, 7, rng=r, rough=0.15), leaf, 0.42, 2.0, 0.4, 1.6)
        if dream:
            p.line([(u, w_), (u + sun[0] * -66, w_ + sun[1] * -58 + 12)], 5, 90, 1.0)
        tree(p, u, w_, size, kind, r, style, dream)
    p.soak(pen, 0.85)
    for x, y, high, wide in rocks:
        u, w_ = at(x, y)
        near = spots - (u, w_)
        if (np.hypot(*near.T) < 60).any():
            continue
        s = max(9.0, wide * k * 0.55)
        q = [(u - s, w_), (u - s * 0.7, w_ - s * 0.7), (u, w_ - s), (u + s * 0.8, w_ - s * 0.6), (u + s, w_)]
        p.wash(q, (0.5, 0.48, 0.52), 0.4, 1.4, 0.4, 0.6)
        p.line(q + [q[0]], 2.4)
    p.soak(pen, 0.85)

    # ---- around it: a name, north, how far a walk is
    head = VIOLET if dream else INK
    p.write(120, 92, style["title"], 112, "head", head)
    p.write(126, 214, style["under"], 48, "body", pen)
    u, v = W - 240, 230
    p.line([(u, v + 86), (u, v - 86)], 4.4)
    p.line([(u - 20, v - 48), (u, v - 90), (u + 20, v - 48)], 4.4)
    p.line([(u - 52, v), (u + 52, v)], 3)
    p.soak(head, 0.95)
    p.write(u - 16, v - 160, "N", 66, "head", head)
    if dream:
        # The sun has its place on this map, because it never leaves it.
        x, y = 300, 560
        p.wash(oval(x, y, 104, 100, 14, rng=r, rough=0.05), (0.93, 0.62, 0.36), 0.75, 3, 0.5, 3)
        q = oval(x, y, 104, 100, 14, rng=r, rough=0.04)
        p.curve(q + [q[0]], width=4)
        for i in range(16):
            a = math.tau * i / 16
            p.line([(x + 128 * math.cos(a), y + 124 * math.sin(a)), (x + (152 + i % 2 * 20) * math.cos(a), y + (148 + i % 2 * 20) * math.sin(a))], 3.4)
        p.soak(VIOLET, 0.9)
        p.write(x, y + 190, "the sun.\nstill there.", 48, "body", VIOLET, anchor="ma")
    far = 1000 * k
    x, y = W - 560, H - 150
    p.line([(x, y - 12), (x, y + 12)], 3)
    p.line([(x + far * 3, y - 12), (x + far * 3, y + 12)], 3)
    p.line([(x, y), (x + far * 3, y)], 3)
    p.soak(head, 0.9)
    p.write(x - 8, y + 18, "half a cup of tea, on foot" if not dream else "still half a cup of tea", 44, "body", pen)
    if world["number"] == 0:
        p.write(110, H - 190, "hills. (tomorrow)", 46, "body", GRAPHITE)
        sketch.oak_leaf(p, 250, 1620, 1.5, 0.5, (0.6, 0.44, 0.2))
    frame(p, pen)
    # The fold runs through the middle.
    d = np.abs(xx - W / 2)
    p.a *= (1 - 0.30 * np.exp(-d / 36) - 0.10 * np.exp(-d / 170))[:, :, None]
    far = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) + 22 * (noise(H, W, 90, r, 3) - 0.5)
    p.a *= (1 - 0.2 * np.exp(-np.clip(far, 0, None) / 24))[:, :, None]
    return p.image()


def noise_at(x, y): return 0.5 + 0.5 * math.sin(x * 0.00071 + 1.3 * math.sin(y * 0.00093)) * math.cos(y * 0.00083 + 0.7)


def frame(p, color, inset=40):
    """A border drawn without a ruler."""
    for d, value in ((0, 190), (13, 110)):
        a = inset + d
        for line in ([(a, a + 6), (p.w / 2, a - 4), (p.w - a, a + 5)], [(a, p.h - a), (p.w / 2, p.h - a + 6), (p.w - a, p.h - a - 4)], [(a, a - 10), (a + 5, p.h / 2), (a - 3, p.h - a + 12)], [(p.w - a, a - 8), (p.w - a - 5, p.h / 2), (p.w - a + 3, p.h - a + 10)]):
            p.curve(line, width=2.6, value=value, wobble=1.6)
    p.soak(color, 0.8)


# ---------------------------------------------------------------- landmarks


def drawing(p, mark, z=1.7):
    """The small picture of a landmark, around the middle of its field. y goes down."""
    x, y = p.w / 2, 104
    q = lambda pts: [(x + a * z, y + b * z) for a, b in pts]        # noqa: E731
    g = dict(width=3.6, wobble=1.2)
    wash = lambda pts, c, s=0.6: p.wash(q(pts), c, s, 1.6, 0.4, 1.0)     # noqa: E731
    rng = np.random.default_rng(3)
    if mark == "home":
        wash([(-26, -4), (0, -28), (26, -4), (20, 24), (-20, 24)], (0.62, 0.4, 0.26))
        p.line(q([(-20, -8), (-20, 24), (20, 24), (20, -8)]), **g)
        p.line(q([(-30, -4), (0, -30), (30, -4)]), **g)
        p.line(q([(-5, 24), (-5, 7), (6, 7), (6, 24)]), **g)
        p.line(q([(12, -22), (12, -34), (18, -34), (18, -16)]), **g)
        p.curve(q([(15, -38), (20, -45), (13, -51), (19, -58)]), width=2.6)
    elif mark == "fork":
        p.line(q([(0, 24), (0, -26)]), **g)
        p.line(q([(-2, -24), (24, -20), (30, -15), (24, -10), (-2, -13), (-2, -24)]), **g)
        p.line(q([(2, -8), (-22, -5), (-28, 0), (-22, 5), (2, 3)]), **g)
    elif mark == "bridge":
        for d in (-7, 7):
            p.line(q([(d - 4, -34), (d + 4, 34)]), **g)
        for k in range(7):
            p.line(q([(-10 + k * 1.2, -28 + k * 9), (6 + k * 1.2, -29 + k * 9)]), 2.6)
    elif mark == "tree":
        wash([(-46, 14), (38, -20), (44, -8), (-40, 28)], (0.5, 0.38, 0.26))
        p.line(q([(-46, 14), (38, -20), (44, -8), (-40, 28), (-46, 14)]), **g)
        for a in ((-58, 4), (-62, 20), (-54, 36), (-46, 40)):
            p.line(q([(-43, 21), a]), 3)
        p.line(q([(6, -8), (14, -30), (24, -36)]), 3)
    elif mark == "oak":
        c = oval(0, -20, 36, 27, 11, rng=rng, rough=0.1)
        wash(c, (0.46, 0.55, 0.28))
        p.curve(q(c + [c[0]]), width=3.6)
        p.line(q([(-7, 28), (-5, 2)]), **g)
        p.line(q([(9, 28), (6, 2)]), **g)
    elif mark == "gate":
        p.curve(q([(-26, 28), (-22, -4), (-2, -30)]), width=4.4)
        p.curve(q([(26, 28), (20, -6), (-4, -32)]), width=4.4)
        for a, b in (((-22, -2), (-38, -16)), ((21, -4), (36, -22)), ((-10, -22), (-20, -38))):
            p.line(q([a, b]), 2.8)
    elif mark == "stone":
        for c in ([(-34, 22), (-32, -6), (-12, -20), (-4, 2), (-8, 22)], [(4, 24), (6, -6), (20, -22), (36, -2), (34, 22)]):
            wash(c, (0.5, 0.5, 0.5), 0.5)
            p.line(q(c + [c[0]]), **g)
    elif mark == "stones":
        for yy, r in ((20, 26), (0, 19), (-15, 12), (-26, 7)):
            c = oval(0, yy, r, 9, 9, rng=np.random.default_rng(int(r)), rough=0.08)
            wash(c, (0.52, 0.52, 0.5), 0.5)
            p.curve(q(c + [c[0]]), width=3.2)
    elif mark == "bend":
        for k in range(5):
            p.line(q([(-20 + k * 8, 22), (-22 + k * 9, -4 - k % 2 * 8)]), 2.8)
        p.line(q([(-30, 24), (24, 24)]), 2.6)
    elif mark == "mushroom":
        sketch.lantern(p, x, y + 44, 0.42, 0.04, detail=False)
    elif mark == "workshop":
        wash([(-34, 6), (-6, -20), (30, -6), (30, 24), (-34, 24)], (0.72, 0.5, 0.34))
        p.line(q([(-36, 8), (-6, -22), (34, -8)]), **g)
        p.line(q([(-30, 4), (-30, 26), (28, 26), (28, -8)]), **g)
        p.line(q([(28, 26), (28, 2), (8, 0), (8, 26)]), **g)
        c = oval(-14, 10, 8, 8, 9)
        p.curve(q(c + [c[0]]), width=3)
        for k in range(6):
            a = math.tau * k / 6
            p.line(q([(-14 + 8 * math.cos(a), 10 + 8 * math.sin(a)), (-14 + 12 * math.cos(a), 10 + 12 * math.sin(a))]), 3)
        p.line(q([(18, -12), (18, -34), (26, -38)]), 3)
    elif mark == "machine":
        wash(oval(-8, -2, 20, 20, 12), (0.84, 0.58, 0.3))
        for cx, cy, r, teeth in ((-8, -2, 18, 10), (18, 14, 10, 7)):
            c = oval(cx, cy, r, r, 14)
            p.curve(q(c + [c[0]]), width=3.4)
            for k in range(teeth):
                a = math.tau * k / teeth
                p.line(q([(cx + r * math.cos(a), cy + r * math.sin(a)), (cx + (r + 5) * math.cos(a), cy + (r + 5) * math.sin(a))]), 3.4)
        p.line(q([(-2, -20), (30, -42)]), 4.4)
        p.line(q([(2, -13), (35, -34)]), 4.4)
        p.line(q([(30, -44), (38, -32)]), 4.4)
        p.line(q([(-26, 30), (-10, 14), (30, 30)]), **g)
    elif mark == "crystals":
        for u, h, w_ in ((-22, 34, 8), (-4, 56, 11), (18, 40, 9), (32, 22, 6)):
            c = [(u - w_, 24), (u - w_ * 0.8, 24 - h * 0.7), (u, 24 - h), (u + w_ * 0.9, 24 - h * 0.66), (u + w_, 24)]
            wash(c, (0.55, 0.32, 0.72), 0.6)
            p.line(q(c), **g)
            p.line(q([(u, 24 - h), (u + w_ * 0.1, 24)]), 2.2, 150)
    elif mark == "invention":
        p.line(q([(-40, 22), (40, 6)]), 4.4)
        p.line(q([(-6, 26), (0, 14), (6, 26), (-6, 26)]), **g)
        wash([(-38, 18), (-38, 0), (-20, -4), (-20, 14)], (0.6, 0.46, 0.34))
        p.line(q([(-38, 20), (-38, 0), (-20, -4), (-20, 16)]), **g)
        p.line(q([(30, 6), (30, -30), (14, -36)]), **g)
        c = oval(14, -26, 7, 9, 8)
        p.curve(q(c + [c[0]]), width=3)
    elif mark == "hill":
        wash([(-46, 24), (-20, -8), (6, -18), (28, -4), (48, 24)], (0.7, 0.44, 0.5), 0.45)
        p.curve(q([(-50, 26), (-22, -8), (6, -20), (30, -4), (52, 26)]), width=4)
        for u in (-24, -8, 10, 26):
            v = -20 + abs(u - 4) * 0.62
            c = oval(u, v - 9, 4, 6, 7)
            p.curve(q(c + [c[0]]), width=2.8)
    elif mark == "morrow":
        # Round belly, long arms, tired eyes.
        body = [(-13, 26), (-19, 4), (-12, -16), (6, -18), (18, 0), (15, 26)]
        head = oval(-2, -31, 13, 12, 10, rng=rng, rough=0.08)
        wash(body, (0.44, 0.52, 0.5))
        wash(head, (0.66, 0.5, 0.62), 0.5)
        p.curve(q(body + [body[0]]), width=3.4)
        p.curve(q(head + [head[0]]), width=3.4)
        for u in (-7, 3):
            p.line(q([(u - 3, -33), (u + 3, -32)]), 3.4)
        p.curve(q([(-16, -8), (-30, 8), (-26, 28)]), width=3.4)
        p.curve(q([(15, -8), (28, 10), (23, 28)]), width=3.4)
    elif mark == "creature":
        for u, h in ((-20, 40), (2, 56), (22, 36)):
            c = [(u - 7, 26), (u - 6, 26 - h * 0.7), (u, 26 - h), (u + 6, 26 - h * 0.7), (u + 7, 26)]
            wash(c, (0.3, 0.16, 0.36), 0.7)
            p.curve(q(c), width=3)
            for k in (-1, 1):
                p.line(q([(u + k * 2.4, 26 - h * 0.74), (u + k * 2.4 + 0.6, 26 - h * 0.72)]), 5, 0)
    elif mark == "chair":
        p.line(q([(-18, -28), (-10, 8), (18, 6)]), **g)
        p.line(q([(-10, 8), (16, 28)]), **g)
        p.line(q([(18, 6), (-14, 28)]), **g)
        for k in range(4):
            p.line(q([(-17 + k * 1.8, -24 + k * 8), (-7 + k * 1.8, -27 + k * 8)]), 2.6)
    elif mark == "rock":
        c = [(-22, 22), (-20, 2), (-4, -10), (16, -4), (24, 22)]
        wash(c, (0.5, 0.46, 0.5), 0.55)
        p.line(q(c + [c[0]]), **g)
        p.hatch(q([(4, -4), (16, -2), (22, 20), (8, 20)]), 60, 9, 2.0, 140)
    elif mark == "note":
        p.line(q([(-18, 24), (-20, -20), (14, -24), (18, 20), (-18, 24)]), **g)
        for k in range(4):
            p.line(q([(-12, -10 + k * 8), (10 - k % 2 * 6, -12 + k * 8)]), 2.4, 170)


def draw_marks(all_worlds):
    """One sheet with every landmark of every world, in the order of the files."""
    sheet, n = Image.new("RGB", (MARK[0] * ACROSS, MARK[1] * DOWN), (255, 255, 255)), 0
    for world in all_worlds:
        for place in world["landmarks"]:
            assert n < ACROSS * DOWN, "the sheet is full: make DOWN larger, here and in psyche_journal.py"
            p = Paper(*MARK, 60 + n, (1.0, 1.0, 1.0), plain=True)
            drawing(p, place["mark"])
            color = VIOLET if world["number"] else INK
            p.soak(color, 0.95)
            words = place.get("text", place["name"])
            p.write(MARK[0] / 2, 164, words, 38, "body", color, anchor="ma", leading=0.95)
            sheet.paste(p.image(), (n % ACROSS * MARK[0], n // ACROSS * MARK[1]))
            n += 1
    return sheet


def draw_steps(all_worlds):
    """What to do next, a slip for each step of each world, in the order of the files."""
    sheet, n = Image.new("RGB", (STEP[0] * 2, STEP[1] * 8), (255, 255, 255)), 0
    for world in all_worlds:
        for step in world.get("steps", ()):
            assert n < 16, "the sheet is full"
            lines = step["text"].count("\n") + 1
            p = Paper(*STEP, 90 + n, (1.0, 1.0, 1.0), plain=True)
            p.write(STEP[0] / 2, 18 if lines == 2 else 40, step["text"], 36, "body", INK, anchor="ma", leading=1.05)
            assert lines < 3, step["text"]
            sheet.paste(p.image(), (n % 2 * STEP[0], n // 2 * STEP[1]))
            n += 1
    return sheet


SOLIDS = None


def main():
    global SOLIDS
    every = worlds()
    chosen = sys.argv[1:] or [w["id"] for w in every] + ["marks", "steps"]
    if set(chosen) - {"marks", "steps"}:
        SOLIDS = solids()
    for world in every:
        if world["id"] in chosen:
            draw_map(world).save(os.path.join(TEXTURES, "T_Map_%s.jpg" % world["id"]), quality=88, optimize=True)
    if "steps" in chosen:
        draw_steps(every).save(os.path.join(TEXTURES, "T_JournalSteps.png"), optimize=True)
    if "marks" in chosen:
        draw_marks(every).save(os.path.join(TEXTURES, "T_JournalMarks.png"), optimize=True)


if __name__ == "__main__":
    main()
