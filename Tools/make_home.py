"""Builds the cabin, bakes its light and fits it into the forest. Everything lands in SourceArt/Home.

    python Tools/make_home.py [--keep-light | --rough]

Needs g++ and numpy, Pillow, scipy. The forest itself stays as it is: pieces of it that touch the clearing are written again
under a name ending in b (Ground_05 -> Ground_05b), and the setup uses those instead.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path[:0] = [os.path.join(HERE, "home"), HERE, os.path.join(ROOT, "Content", "Python")]
sys.dont_write_bytecode = True
import air  # noqa: E402
import cabin  # noqa: E402
import clearing  # noqa: E402
import kit  # noqa: E402
import make_forest  # noqa: E402
import places as spots  # noqa: E402
import psyche_files  # noqa: E402
import solid  # noqa: E402
import things  # noqa: E402
import trail  # noqa: E402

OUT = os.path.join(ROOT, "SourceArt", "Home")
TEXTURES = os.path.join(ROOT, "SourceArt", "Textures")
SITE, YAW = spots.HOME, spots.HOME_YAW      # middle of the room in the forest, and the way the door looks
ROUGH = "--rough" in sys.argv         # a grainy light for looking at things while modelling
SHEET = 1024 if ROUGH else 2048
LOOSE = ("HomeFlame", "HomeEmbers", "HomeSmoke", "HomeDust", "HomeRays")
C, S = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
FOREST = json.load(open(os.path.join(ROOT, "SourceArt", "forest.json")))


def outside(x, y):
    """From the home's space to the forest's, without the height."""
    return SITE[0] + x * C - y * S, SITE[1] + x * S + y * C


def inside(x, y):
    dx, dy = x - SITE[0], y - SITE[1]
    return dx * C + dy * S, -dx * S + dy * C


class Soil:
    """The forest's floor, from its collision model."""

    def __init__(self):
        from scipy.interpolate import LinearNDInterpolator
        packs = {m.name: m for m in psyche_files.read(os.path.join(ROOT, "SourceArt", "Forest", "Collision.mesh"))}
        m = packs["CollisionGround"]
        p = np.array([m.column(k) for k in range(3)]).T
        t = np.array(m.corners()).reshape(-1, 3)
        import scipy.spatial
        self.p, self.t = p, t
        near = np.zeros(len(p), bool)
        for (x, y), r in ((SITE, 2600), (spots.TREE, 1400), (spots.POST, 700), (spots.BRIDGE[1], 900), (spots.BRIDGE[2], 900)):
            near |= np.hypot(p[:, 0] - x, p[:, 1] - y) < r
        keep = near[t].all(1)
        used, back = np.unique(t[keep], return_inverse=True)
        self.q, self.f = p[used], back.reshape(-1, 3)
        self.tree = scipy.spatial.cKDTree(self.q[self.f].mean(1)[:, :2])
        del LinearNDInterpolator

    def height(self, x, y):
        _, near = self.tree.query((x, y), 14)
        for i in near:
            a, b, c = self.q[self.f[i]]
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / den
            v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / den
            if min(u, v, 1 - u - v) > -1e-6:
                return a[2] * u + b[2] * v + c[2] * (1 - u - v)
        raise ValueError("no ground known at %d, %d" % (x, y))


def write_scene(path, k, faces, places, sun, floor, trees):
    solid = [f for n, fs in k.models.items() for f in fs if f.solid and n not in ("HomeDoor", "HomeCurtains", "HomeDeskJournal", "HomeGrowth", "HomeRocker", "TrailFirst", "TrailYoung", *LOOSE)]
    tris = []
    for f in solid:
        bright = float(np.clip((f.color ** 2.2) @ (0.3, 0.59, 0.11) * 1.5 + 0.06, 0.05, 0.72))
        for i in range(1, len(f.p) - 1):
            tris.append([*f.p[0], *f.p[i], *f.p[i + 1], bright])
    charts, spots = [], []
    for f, (x, y, w, h) in zip(faces, places):
        a, b = kit.frame_of(f)
        u, v = f.p @ a, f.p @ b
        o = f.p[0] + a * (u.min() - u[0]) + b * (v.min() - v[0])
        charts.append([*o, *(a * np.ptp(u) / max(1, w - 1)), *(b * np.ptp(v) / max(1, h - 1)), *f.n])
        spots.append([x, y, w, h])
    with open(path, "wb") as out:
        np.array([len(tris), len(charts), SHEET, len(trees)], "<i4").tofile(out)
        np.array([*sun, 4.0, -340.0 + 66 + 24, 40.0, FOREST["map_half"], *SITE, floor, math.radians(YAW)], "<f4").tofile(out)
        np.array(tris, "<f4").tofile(out)
        for c, s in zip(np.array(charts, "<f4"), np.array(spots, "<i4")):
            c.tofile(out)
            s.tofile(out)
        trees.tofile(out)


def bake(k, faces, places, floor, trees):
    sx, sy, sz = FOREST["sun"]
    sun = (sx * C + sy * S, -sx * S + sy * C, sz)
    with tempfile.TemporaryDirectory() as work:
        exe = os.path.join(work, "bake")
        subprocess.run(["g++", "-std=c++17", "-O3", "-march=native", "-Wall", "-pthread", os.path.join(HERE, "home", "bake.cpp"), "-o", exe], check=True)
        write_scene(os.path.join(work, "scene.bin"), k, faces, places, sun, floor, trees)
        subprocess.run([exe, os.path.join(work, "scene.bin"), os.path.join(work, "light.bin"), "6" if ROUGH else "16"], check=True)
        light = np.fromfile(os.path.join(work, "light.bin"), "<f4").reshape(SHEET, SHEET, 3)
    return light


def finish(light, places):
    """Smooths the grain within each piece, brings the values to 0..1 and lets the pieces bleed over their edges."""
    out = light.copy()
    for x, y, w, h in places:
        part = light[y:y + h, x:x + w]
        if min(w, h) > 4:
            out[y:y + h, x:x + w, 1:] = ndimage.gaussian_filter(part[:, :, 1:], (1.5, 1.5, 0), mode="nearest")
            out[y:y + h, x:x + w, 0] = ndimage.gaussian_filter(part[:, :, 0], 0.6, mode="nearest")
        else:       # small faces get one even tone
            out[y:y + h, x:x + w] = part.mean((0, 1))
    empty = light[:, :, 0] < 0
    near = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
    out = out[near[0], near[1]]
    out[:, :, 1] = out[:, :, 1] / (1 + out[:, :, 1])
    out[:, :, 2] = 1 - np.exp(-1.7 * out[:, :, 2])
    return (np.sqrt(np.clip(out, 0, 1)) * 255 + 0.5).astype(np.uint8)


def to_world(v, floor):
    """Positions and directions into the forest's space."""
    w = v.copy()
    w[:, 0], w[:, 1] = outside(v[:, 0], v[:, 1])
    w[:, 2] = v[:, 2] + floor
    w[:, 3], w[:, 4] = v[:, 3] * C - v[:, 4] * S, v[:, 3] * S + v[:, 4] * C
    return w


def floor_height(soil):
    return max(soil.height(*outside(x, y)) for x in np.linspace(-310, 310, 9) for y in np.linspace(-360, 360, 9)) + 13.0


def looks(floor, chimney):
    """What each model's material needs to know. The setup turns these into material instances."""
    def spot(x, y, z, yaw=0.0):
        a = math.radians(YAW + yaw)
        return {"Pivot": [*outside(x, y), z + floor], "Facing": [math.cos(a), math.sin(a), 0.0]}
    rx, ry, ra = cabin.ROCKER
    return {
        "site": {"at": [*SITE, floor], "yaw": YAW, "half": [cabin.HX, cabin.HY], "porch": [cabin.HX + cabin.WALL, cabin.HX + cabin.WALL + cabin.PORCH, cabin.PORCH_HALF]},
        "looks": {
            "HomeShell": {"Hide": 1, "Opening": 150}, "HomeRoom": {"OneSided": 1, "Dapple": 0.8}, "HomeThings": {"Opening": 62, "Kind": 5, "Dapple": 0.8, **spot(-161, 310, 63.6, -98)},
            "HomeBeams": {"Opening": 90}, "HomePorch": {"Opening": 70, "Hide": 2}, "HomePorchRoof": {"Opening": 170, "Hide": 2}, "HomeGrowth": {"Kind": 4},
            "HomeDoor": {"Kind": 1, "Opening": 60, **spot(cabin.HX + 7, cabin.DOOR[0] + 1, 0)}, "HomeCurtains": {"Kind": 2, "Opening": 70}, "HomeRocker": {"Kind": 3, "Opening": 50, "Hide": 2, **spot(rx, ry, 1, ra)},
            "HomeDeskJournal": {"Kind": 7, "Dapple": 0.4},
            "HomeFlame": {"Kind": 9, **spot(*air.FIRE)}, "HomeEmbers": {"Kind": 10}, "HomeSmoke": {"Kind": 11, **spot(*chimney)}, "HomeDust": {"Kind": 12}, "TrailFirst": {"Kind": 8, "Dapple": 0.2}, "TrailYoung": {"Dapple": 0.2},
        },
    }


# A model that changed after it was given out gets a new name. Projects that have the old one then take the new one.
RENAMED = {"TrailTree": "TrailTreeb"}
# What version 5 of the setup put into the map and nothing uses any more.
OLDER = ["TrailTree", "TrailTreeInk", "TrailYoung", "TrailYoungInk", "MushroomCap_00b", "MushroomEdible_00b", "MushroomStem_00b"]


def main():
    os.makedirs(OUT, exist_ok=True)
    soil = Soil()
    floor = floor_height(soil)
    ground = lambda x, y: soil.height(*outside(x, y)) - floor  # noqa: E731
    k, chimney = cabin.build(ground)
    blocks = list(k.blocks)
    trunk = trail.build(k, ground, floor)
    keep_out(k)
    sun = FOREST["sun"]
    air.build(k, chimney, (sun[0] * C + sun[1] * S, -sun[0] * S + sun[1] * C, sun[2]))
    order = [n for n in k.models if n != "HomeRays"]
    faces = [f for n in order for f in k.models[n]]
    fine = {"HomeRoom": 2.6, "HomeThings": 1.7, "HomeBeams": 1.4, "HomePorch": 1.1, "HomeDoor": 1.4, "HomeRocker": 1.4, "HomeDeskJournal": 2.0, "TrailFirst": 1.6, "TrailTree": 0.8, **{n: 0.2 for n in LOOSE}}
    finer = [fine.get(n, 0.7) for n in order for _ in k.models[n]]
    cell = 1.6
    places = None
    while places is None:
        cell *= 1.06
        places = kit.lay_out(faces, SHEET, cell, finer)
    print("%d faces, one light texel is %.2f cm, floor at %.1f" % (len(faces), cell, floor))
    before = np.array(Image.open(os.path.join(TEXTURES, "T_ForestMap.png")))       # the forest as it was, without the home
    if "--keep-light" not in sys.argv:
        light = finish(bake(k, faces, places, floor, np.ascontiguousarray(before[:, :, 0])), places)
        Image.fromarray(light).save(os.path.join(TEXTURES, "T_HomeLight.png"), optimize=True)
    items, at = [], 0
    for n in order:
        fs = k.models[n]
        use, hulls = k.shown(n)
        name = RENAMED.get(n, n)
        if use:
            v, t = kit.assemble([fs[i] for i in use], [places[at + i] for i in use], SHEET)
            items.append((name, "Home", to_world(v, floor), t))
        at += len(fs)
        if hulls:
            v, t = kit.shell(hulls)
            items.append((name + "Ink", "HomeInk", to_world(v, floor), t))
    v, t = kit.assemble(k.models["HomeRays"], None, SHEET)
    items.append(("HomeRays", "HomeRay", to_world(v, floor), t))
    total = make_forest.pack(os.path.join(OUT, "Cabin.mesh"), items, exact=(8, 9, 10, 11))
    print("cabin: %d triangles, %.1f MB" % (sum(len(t) for _, _, _, t in items), total / 1e6))
    lay_the_ground(k, blocks, trunk, ground, floor, before, chimney)


def keep_out(k):
    """Leaves that would reach through the walls or the floor into the room."""
    for m in ("HomeGrowth",):
        k.models[m] = [f for f in k.models[m] if not ((np.abs(f.p[:, 0]) < cabin.HX + 8) & (np.abs(f.p[:, 1]) < cabin.HY + 8) & (f.p[:, 2] > -8)).any()]


def lay_the_ground(k, blocks, trunk, ground, floor, before, chimney):
    """Changed pieces of the forest, what stops the player, and the painted map of shadows and trails."""
    packs = {}
    for f in sorted(os.listdir(os.path.join(ROOT, "SourceArt", "Forest"))):
        for m in psyche_files.read(os.path.join(ROOT, "SourceArt", "Forest", f)):
            packs[m.name] = m
    drawn, moved, dirt, gone = clearing.edit(packs, floor)
    total = make_forest.pack(os.path.join(OUT, "Clearing.mesh"), [d[:4] for d in drawn])
    print("clearing: %d pieces of the forest, %d triangles less, %.1f MB" % (len(drawn), sum(d[4] for d in drawn), total / 1e6))

    def solid_world(vt):
        v, t = vt
        full = np.zeros((len(v), 6), np.float32)
        full[:, :6] = v
        return to_world(full, floor), t
    tree = solid.log([p for p in trunk[0]], [r * 0.94 for r in trunk[1]])
    x, y = trail.home(*spots.POST)
    post = (np.array([x - 8, y - 8, ground(x, y) - 20]), np.array([x + 8, y + 8, ground(x, y) + 150]))
    walls = solid.merge([solid.boxes([*cabin.solids(), *blocks, post]), tree])
    d0, d1, _, top = cabin.DOOR
    door = solid.boxes([((cabin.HX, d0, -5), (cabin.HX + cabin.WALL, d1, top))])
    ways = solid.floor(ground, trail.deck(ground, floor), spots.BRIDGE_HALF)
    items = [("CollisionHome", "", *solid_world(walls)), ("CollisionDoor", "", *solid_world(door)), ("CollisionGroundHome", "", *solid_world(ways)), ("CollisionTrail", "", *dirt)]
    items += [(n + "b", "", v, t) for n, v, t in moved]
    make_forest.pack(os.path.join(OUT, "Solid.mesh"), items)
    paint_map(k, floor, before)
    info = looks(floor, chimney)
    stay(info, floor)
    x, y, yaw = things.WAITS
    info["waits"] = [*outside(x, y), ground(x, y) + floor + 63.5, YAW + yaw]
    info["models"] = [[RENAMED.get(n, n) + e, "Home" + e] for n in k.models for e in ("", "Ink") if n != "HomeRays" and k.shown(n)[1 if e else 0]]
    info["replaces"] = sorted([d[0][:-1] for d in drawn] + [n for n, _, _ in moved] + gone)
    info["older"] = OLDER
    fx, fy = spots.FIRST
    info["first"] = [fx, fy, ground(*trail.home(fx, fy)) + floor]
    json.dump(info, open(os.path.join(ROOT, "SourceArt", "home.json"), "w"), indent=1)


def stay(info, floor):
    """Where things can be used, where she sits, where the cameras stand, in the forest's space."""
    up = floor + 63.5       # the middle of her capsule
    def look(eye, to):  # noqa: E306
        a, b = np.array([*outside(*eye[:2]), eye[2] + floor]), np.array([*outside(*to[:2]), to[2] + floor])
        d = b - a
        return [*a.tolist(), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[1], d[0]))]
    x, y, yaw = things.START
    info["start"] = [*outside(x, y), up, YAW + yaw]
    info["things"] = {n: list(outside(x, y)) for n, (x, y) in things.THINGS.items()}
    info["seats"] = {n: [*outside(x, y), up, YAW + a, high, back] for n, (x, y, a, high, back) in things.SEATS.items()}
    info["views"] = {n: look(eye, to) for n, (eye, to) in things.VIEWS.items()}
    info["landmarks"] = [[n, list(at), float(near)] for n, at, near in spots.LANDMARKS]
    info["bridge"] = [*spots.BRIDGE[0], *spots.BRIDGE[3], spots.BRIDGE_HALF]
    info["sounds"] = {"S_Fire": [*outside(4, -262), floor + 40], "S_Clock": [*outside(-161, 310), floor + 62], "S_Indoors": [*outside(0, 0), floor + 150]}
    a = look((1080, -620, 330), (60, 0, 120))
    info["overlook"] = [a[:3], a[4]]


def paint_map(k, floor, before):
    """The home and the fallen tree throw their shadows onto the same map as the trees, and the trail is on it."""
    from PIL import ImageDraw
    n, half, over = before.shape[0], FOREST["map_half"], 2
    sheet = Image.new("L", (n * over, n * over))
    pen = ImageDraw.Draw(sheet)
    sx, sy, sz = FOREST["sun"]
    for name in ("HomeShell", "HomePorch", "HomePorchRoof", "TrailTree", "HomeRocker"):
        for f in k.models[name]:
            x, y = outside(f.p[:, 0], f.p[:, 1])
            z = f.p[:, 2] + floor
            u, v = ((x - sx / sz * z) / half + 1) * 0.5 * n * over, ((y - sy / sz * z) / half + 1) * 0.5 * n * over
            pen.polygon(list(zip(u.tolist(), v.tolist())), fill=235)
    shade = np.array(sheet.resize((n, n), Image.BOX))
    out = before.copy()
    out[:, :, 0] = np.maximum(out[:, :, 0], shade)
    axis = (np.arange(n) + 0.5) / n * 2 * half - half
    x, y = np.meshgrid(axis, axis)
    out[:, :, 1] = np.maximum(out[:, :, 1], (clearing.worn(x, y) * 255).astype(np.uint8))
    Image.fromarray(out).save(os.path.join(OUT, "T_ForestMap.png"), optimize=True)


if __name__ == "__main__":
    main()
