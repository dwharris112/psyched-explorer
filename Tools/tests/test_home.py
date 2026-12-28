"""Walks through the house and along the trail with nothing but the unseen models that stop the player.

Everything that can be used has to be within reach, the door has to be the only way out, and the way to the first
mushroom has to be free. Also: the journal's pages, slips and saved numbers fit together.
"""
import json
import math
import os
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [os.path.join(ROOT, "Content", "Python"), os.path.join(HERE, "..", "home"), os.path.join(HERE, "..", "preview")]
sys.dont_write_bytecode = True
import places  # noqa: E402
import psyche_body  # noqa: E402
import psyche_files  # noqa: E402
import psyche_home
import psyche_journal
import psyche_parts  # noqa: E402

HOME = json.load(open(os.path.join(ROOT, "SourceArt", "home.json")))
SOLID = {m.name: m for m in psyche_files.read(os.path.join(ROOT, "SourceArt", "Home", "Solid.mesh"))}
FOREST = {m.name: m for m in psyche_files.read(os.path.join(ROOT, "SourceArt", "Forest", "Collision.mesh"))}
RADIUS, STEP, CELL = 26.0, 38.0, 6.0


def triangles(m):
    p = np.array([m.column(k) for k in range(3)]).T
    return p[np.array(m.corners()).reshape(-1, 3)]


def points_on(tri, gap=5.0):
    """Points all over some triangles, no further apart than the gap."""
    out = []
    for a, b, c in tri:
        n = max(1, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / gap)))
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        keep = i + j <= n
        i, j = i[keep][:, None] / n, j[keep][:, None] / n
        out.append(a + (b - a) * i + (c - a) * j)
    return np.concatenate(out)


class Plan:
    """A map of where the middle of her capsule may be. ground(x, y) is the height she stands on."""

    def __init__(self, x0, y0, x1, y1, ground, points):
        self.x0, self.y0 = x0, y0
        self.shape = int((x1 - x0) / CELL), int((y1 - y0) / CELL)
        blocked = np.zeros(self.shape, bool)
        p = points[(points[:, 0] > x0) & (points[:, 0] < x1) & (points[:, 1] > y0) & (points[:, 1] < y1)]
        cells = {}
        for i, j, z in zip(((p[:, 0] - x0) / CELL).astype(int), ((p[:, 1] - y0) / CELL).astype(int), p[:, 2]):
            if i < self.shape[0] and j < self.shape[1]:
                cells.setdefault((i, j), []).append(z)
        for (i, j), zs in cells.items():
            g = ground(x0 + (i + 0.5) * CELL, y0 + (j + 0.5) * CELL)
            blocked[i, j] = any(g + STEP < z < g + 122 for z in zs)
        self.free = ndimage.distance_transform_edt(~blocked) * CELL > RADIUS
        self.areas, _ = ndimage.label(self.free)

    def cell(self, x, y): return int((x - self.x0) / CELL), int((y - self.y0) / CELL)
    def area(self, x, y): return self.areas[self.cell(x, y)]

    def nearest(self, area, x, y):
        i, j = np.nonzero(self.areas == area)
        return float(np.hypot(self.x0 + (i + 0.5) * CELL - x, self.y0 + (j + 0.5) * CELL - y).min())


from preview import Ground  # noqa: E402

rest, floor = Ground(FOREST["CollisionGround"]), Ground(SOLID["CollisionGroundHome"])


def ground(x, y):
    return max(rest.hit(x, y)[0], floor.hit(x, y)[0] or -1e9)


sx, sy, sz, _ = HOME["start"]
walls, door = points_on(triangles(SOLID["CollisionHome"])), points_on(triangles(SOLID["CollisionDoor"]))
cx, cy, z = HOME["site"]["at"]
box = (cx - 750, cy - 750, cx + 1150, cy + 750)
solid = triangles(SOLID["CollisionSolidb"])
trees = points_on(solid[(np.abs(solid[:, :, 0].mean(1) - cx) < 1300) & (np.abs(solid[:, :, 1].mean(1) - cy) < 1000)], 12.0)
shut, way_out = Plan(*box, ground, np.concatenate([walls, door, trees])), Plan(*box, ground, np.concatenate([walls, trees]))
room, outside = shut.area(sx, sy), shut.area(*places.DOOR_TRAIL[2])
assert room and outside and room != outside, "with the door shut there is no way out"
assert way_out.area(sx, sy) == way_out.area(*places.DOOR_TRAIL[2]), "with the door open there is one"
for name, (x, y) in HOME["things"].items():
    plan = way_out if name in ("Door", "Rocker") else shut
    gap = plan.nearest(plan.area(sx, sy), x, y)
    assert gap < psyche_home.REACH - 45, "%s is %d cm out of the way" % (name, gap)
for name, seat in HOME["seats"].items():
    assert way_out.area(*seat[:2]) == way_out.area(sx, sy), "she cannot stand in front of the seat %s" % name
print("the room has %.1f square metres to walk in, everything in it is within reach, and the door is the only way out" % ((shut.areas == room).sum() * CELL * CELL / 1e4))

# ---- slopes under her feet
for tri in triangles(SOLID["CollisionGroundHome"]):
    n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
    assert abs(n[2]) / np.linalg.norm(n) > math.cos(math.radians(40)), "too steep to walk"

# ---- the way to the first mushroom
way = np.array([places.out(430, -6), *places.DOOR_TRAIL[1:], *places.WALK, places.FIRST], float)
line = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 25)))[:, None] for a, b in zip(way, way[1:])])
steps = np.abs(np.diff([ground(x, y) for x, y in line]))
assert steps.max() < STEP - 6, "a step of %d cm on the way" % steps.max()
mid = solid.mean(1)
near = np.array([np.hypot(line[:, 0] - x, line[:, 1] - y).min() < 260 for x, y in mid[:, :2]])
stuff = np.concatenate([points_on(solid[near], 9.0), walls])
narrow = 1e9
for x, y in line[:-3]:
    g = ground(x, y)
    p = stuff[(np.abs(stuff[:, 0] - x) < 260) & (np.abs(stuff[:, 1] - y) < 260) & (stuff[:, 2] > g + STEP) & (stuff[:, 2] < g + 120)]
    if len(p):
        narrow = min(narrow, float(np.hypot(p[:, 0] - x, p[:, 1] - y).min()))
assert narrow > RADIUS + 12, "something stands %d cm from the middle of the way" % narrow
seconds = np.hypot(*np.diff(way, axis=0).T).sum() / psyche_body.NORMAL
print("the way to the first mushroom is free (%.0f cm to the nearest tree) and takes %.0f s without a stop" % (narrow, seconds))

# ---- the journal
pages = json.load(open(os.path.join(ROOT, "SourceArt", "Journal", "pages.json")))["cells"]
assert sorted(pages.values()) == list(range(len(pages))) and len(pages) <= 24, "two sheets hold twelve pages each"
for first, more in (("Lantern_right_0", 3), ("after_left_1", 3), ("thoughts_right_0", 4)):
    assert [pages[first[:-1] + str(int(first[-1]) + k)] - pages[first] for k in range(more)] == list(range(more)), "the logic counts on from " + first
assert [psyche_journal.BOOK[int(p)]["section"] for p in psyche_journal.RIBBON] == [0, 1, 2, 3] and [s["section"] for s in psyche_journal.BOOK] == sorted(s["section"] for s in psyche_journal.BOOK)
for w in psyche_journal.WORLDS:
    x0, y0, x1, y1 = w["bounds"]
    assert abs((x1 - x0) / (y1 - y0) - 1.5) < 0.001 and len(w["landmarks"]) <= 24, "a map is three wide and two high, and 24 landmarks are exact in one number"
    assert all(x0 < p["at"][0] < x1 and y0 < p["at"][1] < y1 for p in w["landmarks"]), w["id"]
    assert os.path.exists(os.path.join(ROOT, "SourceArt", "Textures", "T_Map_%s.jpg" % w["id"]))
    for step in w["steps"]:
        assert step["text"].count("\n") < 2 and all(any(name in getattr(p, "STATE", {}) for p in psyche_parts.modules()) for name, low, high in step["when"]), step
        assert all(0.0 < v < 1.0 for v in psyche_journal.on_paper(w, step["at"])), step
assert sum(len(w["steps"]) for w in psyche_journal.WORLDS) <= 16, "the sheet with the slips is full"
assert sum(len(w["landmarks"]) for w in psyche_journal.WORLDS) <= psyche_journal.MARKS_ACROSS * psyche_journal.MARKS_DOWN
words = json.load(open(os.path.join(ROOT, "SourceArt", "Journal", "words.json")))
assert all(words["prompts"][n + "_pad"] == k + words["pad"] for n, k in words["prompts"].items() if not n.endswith("_pad") and not n.startswith("tab_"))
assert words["thoughts"]["choices_pad"] == words["thoughts"]["choices"] + 1
assert all(n in psyche_home.STATE for n in psyche_home.PROGRESS) and len(HOME["landmarks"]) <= 20
text = open(os.path.join(HERE, "..", "home", "pages.py"), encoding="utf-8").read()
for said in ("Thursday, August 14", "Another quiet morning.", "The rain finally stopped sometime last night. Should be a good day to take a walk and see what's growing out there.",
             "Something knocked over the bins again.", "Probably that damn raccoon."):
    assert said in text, said
print("the journal's pages, slips and saved numbers fit together")
