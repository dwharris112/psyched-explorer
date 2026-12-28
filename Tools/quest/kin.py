"""The shy ones: the four kinds of creatures that already watch from between the trees, more of them, around the workshop and on
the hill. They are the same models; only where they stand and what makes them come is different.

UV1: home x and y. UV2.x: home z on the ground at rest, UV2.y: part + 4 * kind + 16 * number. UV3.y: how much higher the ground of the
dimension is there, without the hill.
"""
import json
import math
import os

import numpy as np

import where
from fields import free, off

ROOT = where.ROOT


def kinds():
    """The four creatures, each around its own place, for paint and for ink."""
    found = {}
    models = {m.name: m for m in where.psyche_files.read(os.path.join(ROOT, "SourceArt", "Forest", "Figures.mesh"))}
    for name in ("Watchers", "WatchersInk"):
        m = models[name]
        v = np.array([m.column(i) for i in range(18)], np.float32).T
        t = np.array(m.corners()).reshape(-1, 3)[:, [0, 2, 1]]       # packed the other way round
        code = np.round(v[:, 11]).astype(int)
        for kind in range(4):
            homes = v[code // 4 == kind][:, 8:11]
            mine = (code // 4 == kind) & (np.abs(v[:, 8:10] - homes[0, :2]).max(1) < 1)
            keep = mine[t].all(1)
            used, back = np.unique(t[keep], return_inverse=True)
            w = v[used].copy()
            w[:, :3] -= homes[0]
            found[name, kind] = (w, back.reshape(-1, 3))
    return found


def crowd(places, name, models):
    out = []
    for source, kind_name in (("Watchers", "QuestKin"), ("WatchersInk", "QuestKinInk")):
        v, t, n = [], [], 0
        for number, ((x, y), kind) in enumerate(places):
            w, tri = models[source, kind]
            w = w.copy()
            z = where.GROUND.height(x, y)
            w[:, :3] += (x, y, z)
            w[:, 8], w[:, 9], w[:, 10] = x, y, z
            w[:, 11] = np.round(w[:, 11]).astype(int) % 4 + 4 * kind + 16 * number
            w[:, 12], w[:, 13] = 0, where.GROUND.height(x, y, where.GROUND.other) - z
            v.append(w)
            t.append(tri + n)
            n += len(w)
        out.append((name + ("Ink" if source.endswith("Ink") else ""), kind_name, np.concatenate(v), np.concatenate(t)))
    return out


def near_the_workshop():
    """They come closer from visit to visit, the nearest last."""
    r = np.random.default_rng(12)
    got = []
    ways = [(where.MUSHROOM, where.WORKSHOP), (where.TOP, where.WORKSHOP), (where.CRYSTALS, where.WORKSHOP), (where.INVENTION, where.WORKSHOP)]
    for far in (1500, 1350, 1250, 1100, 1000, 900, 800, 720, 650, 600):
        for _ in range(400):
            q = r.uniform(0, math.tau)
            p = (where.CHAIR[0] + math.cos(q) * far, where.CHAIR[1] + math.sin(q) * far)
            if free(p, 110) and min(off(p, a, b) for a, b in ways) > 140 and all(math.dist(p, o) > 420 for o, _ in got) and math.dist(p, where.TOP) > 900:
                got.append((p, len(got) % 4))
                break
    return got


def on_the_hill():
    """Behind the chairs and beside them, never in front of the sun."""
    r = np.random.default_rng(31)
    got = []
    seats = [where.SEAT_M, where.SEAT_W, where.SEAT_F]
    for _ in range(6000):
        if len(got) == 38:
            break
        d, a = 170 + 780 * r.random() ** 1.1, r.uniform(62, 298)
        p = where.ahead(where.TOP, where.WATCH + a, d)
        kind = int(r.choice(4, p=(0.3, 0.25, 0.15, 0.3)))
        if d < 330 and kind in (0, 2):        # the tall ones stand further back
            continue
        if math.dist(p, where.MACHINE) < 330 or any(math.dist(p, s) < 125 for s in seats) or not free(p, 80) or any(math.dist(p, o) < 135 for o, _ in got):
            continue
        got.append((p, kind))
    # Whoever has the longest way comes last.
    return sorted(got, key=lambda g: -math.dist(g[0], where.TOP) + 260 * r.random())


def at_the_rock():
    """Later: a few who sit down there with him and wait."""
    c, w = where.CHAIR, where.CHAIR_YAW
    return [(where.ahead(c, w, -70.0, 245.0), 3), (where.ahead(c, w, -120.0, -10.0), 0), (where.ahead(c, w, -20.0, -260.0), 3), (where.ahead(c, w, -170.0, -190.0), 1), (where.ahead(c, w, -120.0, 340.0), 2)]


def build():
    models = kinds()
    a, b, c = near_the_workshop(), on_the_hill(), at_the_rock()
    items = crowd(a, "QuestKinNear", models) + crowd(b, "QuestKinHill", models) + crowd(c, "QuestKinRock", models)
    return items, {"QuestKinNear": {"Crowd": 0, "Many": len(a)}, "QuestKinHill": {"Crowd": 1, "Many": len(b)}, "QuestKinRock": {"Crowd": 2, "Many": len(c)}}
