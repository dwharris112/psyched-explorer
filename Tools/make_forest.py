"""Builds the forest generator, runs it and packs the result into SourceArt/Forest.

    python Tools/make_forest.py [seed]

Needs g++ and numpy, Pillow. Afterwards close Unreal, delete Content/MushroomForest and open the project,
because Unreal's assets are made from these files.
"""
import glob
import json
import os
import struct
import subprocess
import sys
import tempfile
import zlib

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "SourceArt", "Forest")
FIELDS = 18
WITCH_NO_OUTLINE = 6     # d1.x carries the "no ink" mark on puppet parts


def build(work):
    exe = os.path.join(work, "export")
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Wshadow", "-Werror", *sorted(glob.glob(os.path.join(ROOT, "Tools", "forest", "*.cpp"))), "-o", exe], check=True)
    return exe


def load(path):
    b, o, out = open(path, "rb").read(), 0, []
    while o < len(b):
        name = b[o:o + 32].split(b"\0")[0].decode()
        chunk, nv, ni = struct.unpack_from("<III", b, o + 32)
        o += 44
        v = np.frombuffer(b, "<f4", nv * FIELDS, o).reshape(nv, FIELDS).copy()
        o += nv * FIELDS * 4
        i = np.frombuffer(b, "<u4", ni, o).reshape(-1, 3).copy()
        o += ni * 4
        out.append((name, chunk, v, i))
    return out


def layout(v):
    """Position, normal and the eight channels that travel in UV sets, in the order the materials read them.

    UV0 texture; UV1 = half-way offset x, y; UV2 = half-way offset z, final offset x; UV3 = final offset y, z;
    UV4 = tint, sway (or red, green); UV5 = phase, aux (or blue, painted light)
    """
    return np.concatenate([v[:, 0:6], v[:, 12:14], v[:, 6:12], v[:, 14:18]], 1)


def shuffled(a):
    """Bytes sorted by significance: they compress much better that way."""
    raw = np.ascontiguousarray(a)
    return raw.view(np.uint8).reshape(-1, raw.itemsize).T.tobytes()


def open_up(m, t):
    """Unreal's mesh tools allow two triangles at an edge at most, and drop the others. Triangles that share a
    busier edge get corners of their own, which changes nothing about how they look."""
    e = np.sort(np.stack([t, np.roll(t, -1, 1)], 2).reshape(-1, 2), 1).astype(np.int64)
    key = e[:, 0] * len(m) + e[:, 1]
    _, back, count = np.unique(key, return_inverse=True, return_counts=True)
    busy = (count[back].reshape(-1, 3) > 2).any(1)
    flat = (t[:, 0] == t[:, 1]) | (t[:, 1] == t[:, 2]) | (t[:, 0] == t[:, 2])
    t, busy = t[~flat].copy(), busy[~flat]
    loose = t[busy].reshape(-1)
    t[busy] = np.arange(len(m), len(m) + len(loose)).reshape(-1, 3)
    used, back = np.unique(t, return_inverse=True)
    return np.concatenate([m, m[loose]])[used], back.reshape(-1, 3)


def without_flat(m, t):
    """Unreal leaves out triangles that have two corners in one place, so they are not packed. Every model in the
    editor can then be checked against the exact number of triangles in its file."""
    p = np.round(m[:, :3] * 16) / 16
    flat = np.zeros(len(t), bool)
    for a, b in ((0, 1), (1, 2), (0, 2)):
        flat |= (p[t[:, a]] == p[t[:, b]]).all(1)
    used, back = np.unique(t[~flat], return_inverse=True)
    return m[used], back.reshape(-1, 3)


def pack(path, items, exact=()):
    """items: (name, material, channel matrix, triangles). One text line of JSON, then the packed columns.
    exact: columns that need more than the eleven bits of a half float."""
    head, blobs, at = [], [], 0
    for name, material, m, tris in items:
        m, tris = open_up(m, tris)
        m, tris = without_flat(m, tris)
        entry = {"name": name, "material": material, "vertices": len(m), "triangles": len(tris), "columns": []}
        for c in range(m.shape[1]):
            col = m[:, c]
            if len(col) and np.all(col == col[0]):
                entry["columns"].append({"value": round(float(col[0]), 5)})
                continue
            if c < 3:
                data, kind = (np.round(col * 16) / 16).astype("<f4"), "f"      # a sixteenth of a centimetre
            elif c < 6:
                data, kind = np.round(np.clip(col, -1, 1) * 127).astype("i1"), "b"
            elif c in exact:
                data, kind = col.astype("<f4"), "f"
            else:
                data, kind = col.astype("<f2"), "e"
            blob = zlib.compress(shuffled(data), 9)
            entry["columns"].append({"kind": kind, "at": at, "size": len(blob)})
            blobs.append(blob)
            at += len(blob)
        # Unreal's front faces wind the other way round than the generator's.
        t = tris[:, [0, 2, 1]].reshape(-1).astype("<i4")
        blob = zlib.compress(shuffled(np.diff(t, prepend=np.int32(0)).astype("<i4")), 9)
        entry["index"] = {"at": at, "size": len(blob)}
        blobs.append(blob)
        at += len(blob)
        head.append(entry)
    with open(path, "wb") as f:
        f.write(json.dumps(head, separators=(",", ":")).encode() + b"\n")
        f.write(b"".join(blobs))
    return os.path.getsize(path)


def merge(meshes):
    vs, ts, n = [], [], 0
    for v, t in meshes:
        vs.append(v)
        ts.append(t + n)
        n += len(v)
    return np.concatenate(vs), np.concatenate(ts)


def wall(radius):
    """An unseen wall that keeps the player inside the valley."""
    n = 96
    a = np.arange(n) * 2 * np.pi / n
    ring = np.stack([np.cos(a) * radius, np.sin(a) * radius], 1)
    v = np.zeros((n * 2, FIELDS), np.float32)
    v[:n, :2] = v[n:, :2] = ring
    v[:n, 2], v[n:, 2] = -1500, 6000
    v[:, 5] = 1
    i = np.arange(n)
    j = (i + 1) % n
    # Both sides, so it holds from inside and outside.
    t = np.concatenate([np.stack([i, j, i + n], 1), np.stack([j, j + n, i + n], 1), np.stack([i, i + n, j], 1), np.stack([j, i + n, j + n], 1)])
    return v, t


def dome(radius=300000.0, around=40, up=20):
    v = []
    for j in range(up + 1):
        p = -0.35 + (0.35 + np.pi / 2) * j / up
        for i in range(around + 1):
            y = 2 * np.pi * i / around
            d = np.array([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), np.sin(p)])
            v.append(np.concatenate([d * radius, -d, np.zeros(FIELDS - 6)]))
    t = []
    for j in range(up):
        for i in range(around):
            a = j * (around + 1) + i
            t += [[a, a + 1, a + around + 1], [a + 1, a + around + 2, a + around + 1]]
    return np.array(v, np.float32), np.array(t)


def puppet(parts, info):
    """All parts of the witch in one mesh. UV1 = part number, outline width."""
    paint, ink = [], []
    for k, (name, _, v, t) in enumerate(parts):
        if not len(t):
            continue
        w = v.copy()
        marked = v[:, WITCH_NO_OUTLINE] != 0
        w[:, 6:12] = 0
        w[:, 6], w[:, 7] = k, info["witch"][k]["outline"]
        paint.append((w, t))
        lined = t[~marked[t[:, 0]]]
        if info["witch"][k]["outline"] > 0 and len(lined):
            ink.append((w, lined[:, [0, 2, 1]]))
    return compact(*merge(paint)), compact(*merge(ink))


def watchers(parts, info):
    """All watchers in one mesh, at their places. UV1 = home x, y; UV2 = home z, part + 4 * kind; UV3 = ground offsets there."""
    paint, ink = [], []
    for w in info["watchers"]:
        for name, code, v, t in parts:
            if code // 4 != w["kind"] or not len(t):
                continue
            q = v.copy()
            marked = v[:, WITCH_NO_OUTLINE] != 0
            q[:, 6:12] = [w["at"][0], w["at"][1], w["at"][2], code, w["middle"], w["other"]]
            q[:, 0:3] += np.array(w["at"], np.float32)
            paint.append((q, t))
            lined = t[~marked[t[:, 0]]]
            if len(lined):
                ink.append((q, lined[:, [0, 2, 1]]))
    return compact(*merge(paint)), compact(*merge(ink))


def compact(v, t):
    used = np.unique(t)
    remap = np.zeros(len(v), np.int64)
    remap[used] = np.arange(len(used))
    return v[used], remap[t]


def places(work):
    out = {"edible": [], "watchers": [], "creek": [], "perches": [], "witch": [], "heads": [], "curves": {}, "looks": []}
    for line in open(os.path.join(work, "info.txt")):
        w = line.split()
        key, n = w[0], w[1:]
        if key == "sun":
            out["sun"] = [float(x) for x in n]
        elif key == "map":
            out["map_half"] = float(n[1])
        elif key == "radius":
            out["radius"] = float(n[0])
        elif key == "start":
            out["start"] = [float(x) for x in n]
        elif key == "edible":
            out["edible"].append([float(x) for x in n])
        elif key == "watcher":
            out["watchers"].append({"at": [float(x) for x in n[:3]], "kind": int(n[3]), "middle": float(n[4]), "other": float(n[5])})
        elif key == "creek":
            out["creek"].append([float(x) for x in n])
        elif key == "perch":
            out["perches"].append([float(x) for x in n])
        elif key == "witch":
            out["witch"].append({"name": n[0], "parent": int(n[1]), "pivot": [float(x) for x in n[2:5]], "outline": float(n[5])})
        elif key == "watcherhead":
            out["heads"].append([float(x) for x in n[1:]])
        elif key == "curve":
            f = [float(x) for x in n[1:]]
            out["curves"][n[0]] = [[f[i], f[i + 1]] for i in range(0, len(f), 2)]
        elif key == "look":
            f = [float(x) for x in n]
            out["looks"].append({"SunTint": f[0:3], "ShadeTint": f[3:6], "FogColor": f[6:9], "SunDir": f[9:12], "FogDist": f[12]})
    return out


def rig_table(info):
    """Joint positions and parents of the witch, as shader text."""
    rows = ["// Made by Tools/make_forest.py. Joints of the witch: place inside the parent, and the parent's number."]
    rows += ["float3 psy_pivot(int part)", "{"]
    for k, w in enumerate(info["witch"]):
        if any(w["pivot"]):
            rows.append("\tif (part == %d) { return float3(%s); }" % (k, ", ".join("%.1f" % x for x in w["pivot"])))
    rows += ["\treturn float3(0.0, 0.0, 0.0);", "}", "", "int psy_parent(int part)", "{"]
    for parent in sorted({w["parent"] for w in info["witch"]}):
        kids = [k for k, w in enumerate(info["witch"]) if w["parent"] == parent]
        rows.append("\tif (%s) { return %d; }" % (" || ".join("part == %d" % k for k in kids), parent))
    return "\n".join(rows + ["\treturn -1;", "}", ""])


def main():
    seed = sys.argv[1:2]
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        subprocess.run([build(work), work, *seed], check=True)
        info = places(work)
        # Unreal imports a picture with its first row at V = 0, which is how the generator counts too.
        res = int((os.path.getsize(os.path.join(work, "map.bin")) / 3) ** 0.5)
        m = np.fromfile(os.path.join(work, "map.bin"), np.uint8).reshape(res, res, 3)
        Image.fromarray(m).save(os.path.join(ROOT, "SourceArt", "Textures", "T_ForestMap.png"), optimize=True)

        for old in glob.glob(os.path.join(OUT, "*.mesh")):
            os.remove(old)
        groups = {}
        for name, chunk, v, t in load(os.path.join(work, "forest.bin")):
            v, t = compact(v, t)
            groups.setdefault(name, []).append(("%s_%02d" % (name, chunk), name, layout(v), t))
        total = 0
        for name, items in groups.items():
            total += pack(os.path.join(OUT, name + ".mesh"), items)
        # Collision and the two unseen copies of the ground that tell where the drawn ground is.
        solid = [("Collision" + n, "", layout(v), t) for n, _, v, t in load(os.path.join(work, "collision.bin"))]
        v, t = wall(info["radius"])
        solid.append(("CollisionWall", "", layout(v), t))
        total += pack(os.path.join(OUT, "Collision.mesh"), [(n, mat, m[:, :6], t) for n, mat, m, t in solid])
        v, t = dome()
        total += pack(os.path.join(OUT, "Sky.mesh"), [("Sky", "Sky", layout(v)[:, :6], t)])
        figures = []
        for label, make, src in (("Witch", puppet, "witch.bin"), ("Watchers", watchers, "watchers.bin")):
            for suffix, (v, t) in zip(("", "Ink"), make(load(os.path.join(work, src)), info)):
                # A changed witch needs a new name, because older projects still have the one before. psyche_setup.LOOKS knows it.
                figures.append(("WitchReader" + suffix if label == "Witch" else label + suffix, label + suffix, layout(v), t))
        total += pack(os.path.join(OUT, "Figures.mesh"), figures)
    with open(os.path.join(ROOT, "SourceArt", "Shaders", "PsycheRigTable.hlsl"), "w") as f:
        f.write(rig_table(info))
    with open(os.path.join(ROOT, "SourceArt", "forest.json"), "w") as f:
        json.dump(info, f, indent=1)
        f.write("\n")
    print("packed %d files, %.1f MB" % (len(groups) + 3, total / 1e6))


if __name__ == "__main__":
    main()
