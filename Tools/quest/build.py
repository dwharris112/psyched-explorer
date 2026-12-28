"""Builds everything of the first quest that can be seen or bumped into.   python Tools/quest/build.py

The things are made with the same kit as the cabin (Tools/home/kit.py), straight at their places in the forest's space.
What moves carries its own hinge: which number moves it (where.DRIVES), whether it turns or slides, how much, around what.

Channels of a vertex: UV0 ink, UV1 hinge x and y, UV2 hinge z and code, UV3 axis (folded onto a square), UV4 and UV5.x colour
(thickness of the line for ink), UV5.y light of its own. Code = number + 32 * (1 if it slides) + 64 * (amount * 8 + 256).
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "home"), os.path.join(HERE, "..")]
sys.dont_write_bytecode = True
import kit  # noqa: E402
import make_forest  # noqa: E402
import where  # noqa: E402

OUT = os.path.join(ROOT, "SourceArt", "Quest")
STILL = 31


class Hinge:
    """number: a name of where.DRIVES. turns: degrees for each 1 of the number, around axis; or slides: centimetres along it."""

    def __init__(self, number, at, axis, turns=None, slides=None):
        self.number, self.at, self.axis = where.DRIVES.index(number), np.asarray(at, float), kit.unit(axis)
        self.slide = slides is not None
        amount = slides / 10.0 if self.slide else turns / 45.0      # steps of 1.25 cm or 5.6 degrees
        self.amount = int(round(amount * 8))
        assert -256 <= self.amount < 256, (number, amount)

    def world(self, k):
        """The hinge given in the space the kit is working in, brought to the forest's."""
        h = Hinge.__new__(Hinge)
        h.number, h.slide, h.amount = self.number, self.slide, self.amount
        h.at, h.axis = k.rot @ self.at + k.at, k.rot @ self.axis
        return h

    def channels(self):
        a = self.axis / np.abs(self.axis).sum()
        x, y = a[0], a[1]
        if a[2] < 0:
            x, y = (1 - abs(a[1])) * (1 if a[0] >= 0 else -1), (1 - abs(a[0])) * (1 if a[1] >= 0 else -1)
        return [*self.at, self.number + 32 * self.slide + 64 * (self.amount + 256), x, y]


NOTHING = [0.0, 0.0, 0.0, float(STILL), 0.0, 0.0]


class Moving:
    """with moving(k, hinge): everything built inside hangs on the hinge."""

    def __init__(self, k, number, at, axis, **how): self.k, self.hinge = k, Hinge(number, at, axis, **how).world(k)

    def __enter__(self):
        self.was, self.k.part = self.k.part, self.hinge

    def __exit__(self, *a): self.k.part = self.was


moving = Moving


def assemble(faces, shade=None):
    v, t = [], []
    for n, f in enumerate(faces):
        a, b = kit.frame_of(f)
        u, w = f.p @ a, f.p @ b
        first, hinge = len(v), f.part.channels() if isinstance(f.part, Hinge) else NOTHING
        for i in range(len(u)):
            c = f.color * (1.0 if shade is None or f.glow > 0.5 else shade[n][i])
            v.append([*f.p[i], *f.n, w[i] * kit.INK + (f.p[0][0] * 0.013) % 1, u[i] * kit.INK + (f.p[0][1] * 0.017) % 1, *hinge, *np.clip(c, 0, 1), f.glow])
        t += [[first, first + i, first + i + 1] for i in range(1, len(u) - 1)]
    return np.array(v, np.float32), np.array(t, np.int64)


def shell(hulls):
    v, t = [], []
    for p, n, weight, part in hulls:
        first, hinge = len(v), part.channels() if isinstance(part, Hinge) else NOTHING
        for i in range(len(p)):
            v.append([*p[i], *n[i], 0, 0, *hinge, weight, 0, 0, 0])
        t += [[first, first + i + 1, first + i] for i in range(1, len(p) - 1)]
    return np.array(v, np.float32), np.array(t, np.int64)


def weld(v, t):
    """Corners that are the same in everything become one, which makes the files a good deal smaller."""
    q = np.round(v * 64).astype(np.int64)
    _, first, back = np.unique(q, axis=0, return_index=True, return_inverse=True)
    return v[first], back.reshape(-1)[t]


def shades(k, names, floor):
    """How much of the sky every corner sees, 0.5 to 1. Tools/quest/shade.cpp does the counting."""
    bright = [n for n in names if n.startswith("QuestRay")]
    names = [n for n in names if n not in bright]
    faces = [f for n in names for f in k.models[n]]
    tris, points = [], []
    for f in faces:
        for i in range(1, len(f.p) - 1):
            tris.append([*f.p[0], *f.p[i], *f.p[i + 1]])
        mid = f.p.mean(0)
        for p in f.p:
            q = p + (mid - p) * min(0.35, 4.0 / max(1.0, np.linalg.norm(mid - p))) + f.n * 0.6
            points.append([*q, *f.n, floor(q[0], q[1])])
    with tempfile.TemporaryDirectory() as work:
        exe, a, b = (os.path.join(work, n) for n in ("shade", "in.bin", "out.bin"))
        subprocess.run(["g++", "-std=c++17", "-O3", "-pthread", os.path.join(HERE, "shade.cpp"), "-o", exe], check=True)
        with open(a, "wb") as f:
            np.array([len(tris), len(points)], "<i4").tofile(f)
            np.array(tris, "<f4").tofile(f)
            np.array(points, "<f4").tofile(f)
        subprocess.run([exe, a, b], check=True)
        light = np.fromfile(b, "<f4")
    out, at = {n: [np.ones(len(f.p)) for f in k.models[n]] for n in bright}, 0
    for n in names:
        out[n] = []
        for f in k.models[n]:
            out[n].append(0.42 + 0.62 * light[at:at + len(f.p)])
            at += len(f.p)
    return out


def marked(item, looks):
    """A model keeps its name for as long as nothing about it changes. That way Unreal makes the ones that are new, and only those."""
    name, kind, v, t = item
    look = json.dumps(looks.get(name[:-3] if kind.endswith("Ink") else name, {}), sort_keys=True)
    h = hashlib.sha1(np.round(v * 32).astype("<i4").tobytes() + np.asarray(t, "<i4").tobytes() + look.encode()).hexdigest()[:4]
    return name + "_" + h, kind, v, t


def middle(v): return ((v[:, :3].min(0) + v[:, :3].max(0)) / 2).round(1).tolist()


def main():
    import fields
    import kin
    import props
    import people
    k = kit.Kit(41)
    looks = props.build(k)
    names = [n for n in k.models if k.models[n]]
    shade = shades(k, names, where.GROUND.drawn)
    items, models = [], []
    for n in names:
        v, t = weld(*assemble(k.models[n], shade[n]))
        items.append((n, "QuestLight" if n.startswith(fields.LIGHTS) else "Quest", v, t))
        if k.hulls[n]:
            items.append((n + "Ink", "QuestInk", *weld(*shell(k.hulls[n]))))
    people_items, people_info = people.build()
    kin_items, kin_looks = kin.build()
    people_items += kin_items
    looks.update(kin_looks)
    items, people_items, solid = ([marked(i, looks) for i in some] for some in (items, people_items, props.solids(k)))
    total = make_forest.pack(os.path.join(OUT, "Things.mesh"), [(n, n, v, t) for n, _, v, t in items], exact=(8, 9, 10, 11))
    total += make_forest.pack(os.path.join(OUT, "People.mesh"), [(n, n, v, t) for n, _, v, t in people_items], exact=(8, 9, 10, 11))
    total += make_forest.pack(os.path.join(OUT, "Solid.mesh"), [(n, "", v, t) for n, _, v, t in solid])
    from journal import Mesh, PAPER, everywhere
    m = Mesh()
    for part in range(9):       # the slips of paper: what is said, seven answers, what can be done here
        m.quad([(x * 10.0, y * 10.0, 0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float(part), PAPER, (0, 0, 1), art=[(0, 1), (1, 1), (1, 0), (0, 0)])
    name, _, v, t = marked(("QuestSlips", "QuestSlips", *everywhere(m)), looks)
    total += make_forest.pack(os.path.join(OUT, "Slips.mesh"), [(name, "QuestSlips", v, t)], exact=(10, 11))
    raised = where.GROUND.packs["CollisionGroundOtherb"]
    v = np.zeros((len(raised.column(0)), 6), np.float32)
    v[:, :3] = np.array([raised.column(i) for i in range(3)]).T
    v[:, 2] += where.hill(v[:, 0], v[:, 1])
    v[:, 3:6] = np.array([raised.column(i) for i in range(3, 6)]).T
    total += make_forest.pack(os.path.join(OUT, "Hill.mesh"), [("CollisionGroundOtherHill", "", v, np.array(raised.corners()).reshape(-1, 3))])
    info = {"comment": "Made by Tools/quest/build.py.", "drives": where.DRIVES, "rock": list(where.ROCK), "looks": looks, "models": [[i[0], i[1], middle(i[2])] for i in items + people_items], **people_info,
            "hill": [*where.HILL, where.HILL_HIGH, where.HILL_TOP, where.HILL_FOOT], "views": props.views(), "ambient": [[n, round(x), round(y), round(where.GROUND.height(x, y) + up)] for n, (x, y), up in where.AMBIENT], "shade": [*props.SHADE_AT, props.SHADE_HALF]}
    with open(os.path.join(OUT, "places.json"), "w") as f:
        json.dump(info, f, indent=1)
        f.write("\n")
    props.paint_shadows(k)
    print("%d models, %d triangles, %.1f MB, %d solid boxes" % (len(items) + len(people_items), sum(len(i[3]) for i in items + people_items), total / 1e6, len(k.blocks)))


if __name__ == "__main__":
    import build        # the same file under its own name, so that there is only one kind of Hinge
    build.main()
