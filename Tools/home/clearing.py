"""Makes room for the home in the forest: a worn trail to the door, no grass where people walk, and ground that keeps
still under the walls while the forest changes. Pieces of the forest that differ are written under a name ending in b.
"""
import math

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import places

# centre, still up to here, moving again from here
CALM = [(places.HOME, 640.0, 1350.0), (places.TREE, 520.0, 1050.0), (places.POST, 60.0, 320.0), ((2339.0, 2048.0), 680.0, 1150.0)]
FURNITURE = ("Grass", "Fern", "RedFern", "MushroomCap", "MushroomStem", "MushroomEdible", "Rock", "Mote", "LooseLeaf", "Outline")     # small things that can be taken away
GRID, STEP = 101, 230.0
LEFT = -11500.0
STONE = (2416.0, 3592.0)          # a boulder that hid the fallen tree from the trail


def matrix(m):
    return np.array([m.column(k) for k in range(18)], np.float32).T, np.array(m.corners(), np.int64).reshape(-1, 3)


def calm(x, y):
    w = np.zeros_like(x, float)
    for (cx, cy), r0, r1 in CALM:
        d = np.clip((r1 - np.hypot(x - cx, y - cy)) / (r1 - r0), 0, 1)
        w = np.maximum(w, d * d * (3 - 2 * d))
    return w


def along(points, x, y):
    """Distance to a line of points."""
    best = np.full(np.shape(x), 1e9)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
    return best


def curved(points, n=8):
    p = np.array([points[0], *points, points[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return [*map(tuple, out), tuple(points[-1])]


WAY = curved([places.out(470, -6), *places.DOOR_TRAIL[1:], (-1980, -850)])
STUB = [(2560, 3830), (2640, 4020), (2684, 4150)]       # a few steps from the trail to the first mushroom


def worn(x, y):
    """How much of the ground is bare: 1 in the middle of the new trail."""
    wobble = 14 * np.sin(x * 0.013 + y * 0.021) + 9 * np.sin(x * 0.041 - y * 0.03)
    a = np.clip((104 + wobble - along(WAY, x, y)) / 62, 0, 1)
    hx, hy = home(x, y)
    yard = np.clip((150 + wobble - np.hypot((hx - 560) * 0.9, (hy + 6) * 0.72)) / 70, 0, 1)
    b = np.clip((58 + wobble * 0.6 - along(STUB, x, y)) / 56, 0, 1) * 0.55
    return np.maximum(np.maximum(a, yard), b)


def home(x, y):
    c, s = math.cos(math.radians(places.HOME_YAW)), math.sin(math.radians(places.HOME_YAW))
    dx, dy = x - places.HOME[0], y - places.HOME[1]
    return dx * c + dy * s, -dx * s + dy * c


def in_the_way(x, y, z, floor):
    """Where nothing may grow."""
    hx, hy = home(x, y)
    house = (np.abs(hx + 0) < 318) & (np.abs(hy) < 372) & (z < floor + 420)
    porch = (hx > 0) & (hx < 505) & (np.abs(hy) < 306) & (z < floor + 260)
    steps = (hx > 0) & (hx < 585) & (hy > -112) & (hy < 104)
    stack = (np.abs(hx) < 80) & (hy < 0) & (hy > -424)
    a = math.radians(places.TREE_YAW)
    tx, ty = x - places.TREE[0], y - places.TREE[1]
    u, v = tx * math.cos(a) + ty * math.sin(a), -tx * math.sin(a) + ty * math.cos(a)
    log = (np.abs(u) < 390) & (np.abs(v) < 64) | (np.hypot(u + 360, v) < 120)
    near = np.hypot(x - places.FIRST[0], y - places.FIRST[1]) < 62
    view = along(STUB, x, y) < 52
    post = np.hypot(x - places.POST[0], y - places.POST[1]) < 34
    return house | porch | steps | stack | log | near | view | post | (worn(x, y) > 0.42)


def pieces(v, t):
    """Number of the connected piece for every triangle, and the pieces' middles, lowest points and sizes."""
    key = np.round(v[:, :3] * 8).astype(np.int64)
    _, same = np.unique(key, axis=0, return_inverse=True)
    same = same.reshape(-1)
    s = same[t]
    n = same.max() + 1
    g = coo_matrix((np.ones(len(t) * 2), (np.r_[s[:, 0], s[:, 1]], np.r_[s[:, 1], s[:, 2]])), shape=(n, n))
    _, label = connected_components(g, directed=False)
    of = label[s[:, 0]]
    vert = label[same]
    k = label.max() + 1
    count = np.bincount(vert, minlength=k).clip(1)
    mid = np.array([np.bincount(vert, v[:, i], k) / count for i in range(3)]).T
    lo, hi = np.full((k, 3), 1e9), np.full((k, 3), -1e9)
    np.minimum.at(lo, vert, v[:, :3])
    np.maximum.at(hi, vert, v[:, :3])
    return of, mid, lo, hi


def finer(v, t, inside, times):
    """Splits triangles in four, without moving the surface."""
    for _ in range(times):
        pick = inside(v[t][:, :, 0].mean(1), v[t][:, :, 1].mean(1))
        a, rest = t[pick], t[~pick]
        e = np.stack([a, np.roll(a, -1, 1)], 2).reshape(-1, 2)
        lo, back = np.unique(np.sort(e, 1), axis=0, return_inverse=True)
        mid = (v[lo[:, 0]] + v[lo[:, 1]]) / 2
        m = back.reshape(-1, 3) + len(v)
        v = np.concatenate([v, mid])
        t = np.concatenate([rest, np.stack([a[:, 0], m[:, 0], m[:, 2]], 1), np.stack([m[:, 0], a[:, 1], m[:, 1]], 1), np.stack([m[:, 2], m[:, 1], a[:, 2]], 1), m])
    return v, t


def edit(packs, floor, edible):
    """packs: name -> model of the forest. Returns (changed drawn pieces, changed collision pieces, trail to walk on, mushrooms to leave out)."""
    rest = np.array([packs["CollisionGround"].column(k) for k in range(3)]).T
    axis = LEFT + STEP * np.arange(GRID)
    fields = {}
    solid = []
    for name in ("Middle", "Other"):
        model = packs["CollisionGround" + name]
        p = np.array([model.column(k) for k in range(6)], np.float32).T
        d = p[:, :3] - rest
        w = calm(rest[:, 0], rest[:, 1])
        fields[name] = RegularGridInterpolator((axis, axis), (-d * w[:, None]).reshape(GRID, GRID, 3), bounds_error=False, fill_value=0.0)
        p[:, :3] = rest + d * (1 - w[:, None])
        # New directions for the part that moved.
        t = np.array(model.corners(), np.int64).reshape(-1, 3)[:, [0, 2, 1]]
        solid.append((model.name, p, t))
    model = packs["CollisionSolid"]
    p = np.array([model.column(k) for k in range(6)], np.float32).T
    t = np.array(model.corners(), np.int64).reshape(-1, 3)[:, [0, 2, 1]]
    of, mid, _, _ = pieces(p, t)
    t = t[~(np.hypot(mid[:, 0] - STONE[0], mid[:, 1] - STONE[1]) < 45)[of]]
    used, back = np.unique(t, return_inverse=True)
    solid.append(("CollisionSolid", p[used], back.reshape(-1, 3)))
    gone = [k for k, (x, y, _) in enumerate(edible) if min(math.hypot(x - 640, y + 260), math.hypot(x - 3625.9, y - 4026.6)) < 60]
    drawn = []
    trail = []
    for name, model in packs.items():
        kind = name.rsplit("_", 1)[0]
        if not model.material or kind in ("Hill", "Sky", "Water") or name.startswith(("Witch", "Watchers", "Collision")):
            continue
        v, t = matrix(model)
        t = t[:, [0, 2, 1]]         # back to the generator's winding
        was, changed = len(t), False
        if kind == "Ground":
            near = worn(v[:, 0], v[:, 1]).max() > 0 or (along(WAY, v[:, 0], v[:, 1]) < 500).any() or (along(STUB, v[:, 0], v[:, 1]) < 300).any()
            shift = np.concatenate([fields["Middle"]((v[:, 1], v[:, 0])), fields["Other"]((v[:, 1], v[:, 0]))], 1).astype(np.float32)
            if np.abs(shift).max() > 0.02:
                v[:, 8:14] += shift
                changed = True
            if near:
                v, t = finer(v, t, lambda x, y: (along(WAY, x, y) < 330) | (along(STUB, x, y) < 240) | (np.hypot(*(np.array(home(x, y)) - np.array([[560], [0]]))) < 420), 3)
                v[:, 17] = np.maximum(v[:, 17], worn(v[:, 0], v[:, 1]))
                changed = True
            trail.append((v[:, :6], t[(v[t][:, :, 17].mean(1) > 0.5)]))
        else:
            box = calm(v[:, 0], v[:, 1])
            if box.max() > 0:
                shift = np.concatenate([fields["Middle"]((v[:, 1], v[:, 0])), fields["Other"]((v[:, 1], v[:, 0]))], 1).astype(np.float32)
                v[:, 8:14] += shift
                changed = np.abs(shift).max() > 0.02
            if kind in FURNITURE:
                of, mid, lo, hi = pieces(v, t)
                small = (hi - lo).max(1) < (260 if kind == "Outline" else 420)
                drop = small & in_the_way(mid[:, 0], mid[:, 1], lo[:, 2], floor)
                if kind in ("Rock", "Outline"):
                    drop |= np.hypot(mid[:, 0] - STONE[0], mid[:, 1] - STONE[1]) < 45
                if kind in ("MushroomEdible", "MushroomStem", "Outline"):
                    for k in gone:
                        drop |= small & (np.hypot(mid[:, 0] - edible[k][0], mid[:, 1] - edible[k][1]) < 26) & (np.abs(mid[:, 2] - edible[k][2]) < 60)
                hx, hy = home(v[:, 0], v[:, 1])
                inside = (np.abs(hx) < 300) & (np.abs(hy) < 350) & (v[:, 2] > floor - 8) & (v[:, 2] < floor + 400)
                np.logical_or.at(drop, of, inside[t].any(1) & small[of])
                t = t[~drop[of]]
        if changed or len(t) != was:
            used, back = np.unique(t, return_inverse=True)
            drawn.append((name + "b", model.material, v[used], back.reshape(-1, 3), was - len(t)))
    v = np.concatenate([p for p, _ in trail])
    at, ts = 0, []
    for p, t in trail:
        ts.append(t + at)
        at += len(p)
    t = np.concatenate(ts)
    used, back = np.unique(t, return_inverse=True)
    return drawn, solid, (v[used], back.reshape(-1, 3)), gone
