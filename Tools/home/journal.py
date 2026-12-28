"""The field journal as a thing: covers, blocks of pages, a leaf that turns, four cloth marks, paper mushrooms for the maps and a pencil.
python Tools/home/journal.py

The material (JournalOffset.hlsl) holds it in front of the camera. Units are twentieths of a centimetre, because the packed
files keep positions to a sixteenth: x to the right from the spine, y up, z towards the reader.
UV0 ink texture, UV1 = which part, place across the page (0 at the spine), UV2 = place on a picture sheet,
UV3 = which sheet (1 = T_HomeArt, 2 = T_Words), brightness, UV4, UV5 = colour.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import make_forest  # noqa: E402
import sheet  # noqa: E402
from kit import rgb, unit  # noqa: E402

U = 20.0
WIDE, HIGH = 15.0, 20.0
RIBBONS = [(7.4, "#57727a"), (3.6, "#6f8350"), (-0.2, "#a5483a"), (-4.0, "#7b4a6e")]      # atlas, specimens, field notes, discoveries
# One for each world, in the order of their numbers. More worlds than this need more colours. psyche_journal.py knows where they are.
MUSHROOMS, FIRST_X, NEXT_X, TOP = ["#9c5b38", "#7f4c9c", "#4f8a86", "#c98a3a", "#b04a5c", "#5a6fa8"], 2.4, 2.7, 9.7
LEATHER, DARK, PAPER = "#6b4430", "#4f3021", "#e6dabb"


class Mesh:
    def __init__(self):
        self.v, self.t, self.rng = [], [], np.random.default_rng(12)

    def quad(self, p, part, color, out=None, across=None, art=None, which=0.0, light=1.0):
        p = np.array(p, float)
        n = unit(np.cross(p[1] - p[0], p[2] - p[0]))
        c = rgb(color) if isinstance(color, str) else color
        across = across if across is not None else [0.0] * len(p)
        art = art if art is not None else [(0.0, 0.0)] * len(p)
        if out is not None and n @ np.asarray(out, float) < 0:
            p, n, across, art = p[::-1], -n, across[::-1], art[::-1]
        at = len(self.v)
        axis = np.argsort(np.abs(n))[:2]
        for q, a, uv in zip(p, across, art):
            self.v.append([*(q * U), *n, q[axis[0]] * 0.05 + 0.13 * part, q[axis[1]] * 0.05, part, a, *uv, which, light, *c, 0.0])
        for i in range(1, len(p) - 1):
            self.t.append([at, at + i, at + i + 1])

    def slab(self, x0, x1, y0, y1, z0, z1, part, color, rough=0.0, art=None, side=None):
        r = self.rng
        c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        c = [(x + r.uniform(-rough, rough), y + r.uniform(-rough, rough)) for x, y in c]
        lo, hi = [(*q, z0) for q in c], [(*q, z1) for q in c]
        a = None if art is None else [(art[0], art[3]), (art[2], art[3]), (art[2], art[1]), (art[0], art[1])]
        self.quad(lo, part, color, (0, 0, -1), art=a, which=0.0 if art is None else 1.0)
        self.quad(hi, part, color, (0, 0, 1))
        for i in range(4):
            j = (i + 1) % 4
            m = np.array([(c[i][0] + c[j][0]) / 2 - (x0 + x1) / 2, (c[i][1] + c[j][1]) / 2 - (y0 + y1) / 2, 0])
            self.quad([lo[i], lo[j], hi[j], hi[i]], part, side or color, m, light=0.85)


def rounded(m, sign, part):
    """A cover board with worn, rounded corners. Its outside has the picture of the journal from the desk."""
    x1, y1, r = sign * (WIDE + 0.55), HIGH / 2 + 0.5, 0.9
    rim = [(0, -y1), (x1 - sign * r, -y1), (x1 - sign * r * 0.3, -y1 + r * 0.25), (x1, -y1 + r), (x1, y1 - r * 0.8), (x1 - sign * r * 0.35, y1 - r * 0.3), (x1 - sign * r * 1.1, y1), (0, y1)]
    u0, v0, u1, v1 = sheet.at("journal")
    art = [(u0 + abs(x / x1) * (u1 - u0), v1 - (y / y1 * 0.5 + 0.5) * (v1 - v0)) for x, y in rim]
    m.quad([(x, y, -1.45) for x, y in rim], part, LEATHER, (0, 0, -1), art=art, which=1.0)
    m.quad([(x, y, -1.15) for x, y in rim], part, LEATHER, (0, 0, 1))
    for (ax, ay), (bx, by) in zip(rim, rim[1:]):
        m.quad([(ax, ay, -1.45), (bx, by, -1.45), (bx, by, -1.15), (ax, ay, -1.15)], part, DARK, ((ax + bx) / 2 - x1 / 2, (ay + by) / 2, 0), light=0.9)


def page(m, part, sign, back=False):
    """A sheet of paper as a grid. The material bends it."""
    nx, ny = 14, 6
    r = np.random.default_rng(part)
    rough = r.uniform(-0.09, 0.09, ny + 1)
    for j in range(ny):
        for i in range(nx):
            p, a, uv = [], [], []
            for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                u, w = (i + di) / nx, (j + dj) / ny
                x = u * (WIDE + (rough[j + dj] if i + di == nx else 0))
                p.append((sign * x, (w - 0.5) * HIGH, 0))
                a.append(u)
                left = part in (3, 6)
                uv.append((1 - u if left else u, 1 - w))
            m.quad(p, part, PAPER, (0, 0, -1 if back else 1), a, uv)


def mushroom(m, part, x, color):
    """A mushroom cut out of paper that looks out over the top of the page and leads to a map."""
    r = np.random.default_rng(int(part))

    def shape(grow, wob):
        cap = [(x + (1.12 + grow) * math.cos(a) * (1 + r.uniform(-wob, wob)), TOP + 0.85 + (0.98 + grow) * math.sin(a) * (1 + r.uniform(-wob, wob))) for a in np.linspace(0.0, math.pi, 10)]
        return [(x + 1.12 + grow, TOP + 0.68 - grow), *cap, (x - 1.12 - grow, TOP + 0.68 - grow)]
    stem = lambda g: [(x - 0.3 - g, TOP - 1.0), (x + 0.3 + g, TOP - 1.0), (x + 0.24 + g, TOP + 0.75), (x - 0.24 - g, TOP + 0.75)]       # noqa: E731
    for z, g, cap, foot in ((-0.60, 0.09, "#33202c", "#33202c"), (-0.56, 0.0, color, "#e2d3ae")):
        for pts, c in ((shape(g, 0.0 if g else 0.02), cap), (stem(g), foot)):
            m.quad([(u, v, z + (0.01 if c != cap else 0.0)) for u, v in pts], part, c, (0, 0, 1))
    for u, v, s in ((-0.5, 1.15, 0.2), (0.12, 1.42, 0.24), (0.58, 1.05, 0.15)):
        m.quad([(x + u + s * math.cos(a), TOP + v + s * 0.8 * math.sin(a), -0.54) for a in np.linspace(0, math.tau, 8)[:-1]], part, "#efe2c0", (0, 0, 1))
    m.quad([(u, v, -0.63) for u, v in shape(0.09, 0.0)], part, "#33202c", (0, 0, -1))


def build():
    m = Mesh()
    rounded(m, -1, 1.0)
    rounded(m, 1, 2.0)
    m.quad([(-0.9, -HIGH / 2 - 0.5, -1.5), (0.9, -HIGH / 2 - 0.5, -1.5), (0.9, HIGH / 2 + 0.5, -1.5), (-0.9, HIGH / 2 + 0.5, -1.5)], 2.0, DARK, (0, 0, 1))
    # The blocks of pages, a little uneven, as if somebody had sewn them.
    for sign, part in ((-1, 1.0), (1, 2.0)):
        for k in range(7):
            z = -1.13 + k * 0.15
            out = WIDE + 0.02 - 0.1 * k + m.rng.uniform(-0.12, 0.1)
            y = HIGH / 2 + m.rng.uniform(-0.12, 0.06)
            c = rgb(PAPER) * m.rng.uniform(0.82, 0.97)
            a, b = sorted((0.0, sign * out))
            m.slab(a, b, -y, y, z, z + 0.13, part, c, 0.05)
    page(m, 3, -1)
    page(m, 4, 1)
    page(m, 5, 1)
    page(m, 6, 1, back=True)
    for k in range(9):      # stitches in the fold
        y = -8.4 + k * 2.1
        m.quad([(-0.16, y, 0.03), (0.16, y + 0.1, 0.03), (0.16, y + 0.75, 0.03), (-0.16, y + 0.65, 0.03)], 13.0, "#8a7a5a", (0, 0, 1))
    from words import PROMPTS, SMALL, TABS
    for k, (y, color) in enumerate(RIBBONS):
        n = 2 * len(PROMPTS) + k
        u0, v0 = (n % 4 * SMALL[0] + 60) / 2048, (n // 4 * SMALL[1] + 8) / 2048
        u1, v1 = u0 + (SMALL[0] - 120) / 2048, v0 + (SMALL[1] - 16) / 2048
        x0, x1, h = 13.6, 19.4, 1.06
        rim = [(x0, y - h), (x1 - 0.2, y - h), (x1 - 0.75, y), (x1, y + h), (x0, y + h)]
        lift = -0.55
        a = [(u0 + (u1 - u0) * (x - 15.2) / (x1 - 15.4), v1 - (v1 - v0) * ((yy - y) / h * 0.5 + 0.5)) for x, yy in rim]
        m.quad([(x, yy, lift) for x, yy in rim], 7.0 + k, color, (0, 0, 1), art=a, which=2.0)
        m.quad([(x, yy, lift - 0.06) for x, yy in rim], 7.0 + k, color, (0, 0, -1), light=0.8)
        assert TABS[k]
    for k, color in enumerate(MUSHROOMS):
        mushroom(m, 14.0 + k, FIRST_X + NEXT_X * k, color)
    # The pencil is the pointer. Its tip is at zero.
    d = unit((0.62, -0.7, 0.42))
    s = unit(np.cross(d, (0, 0, 1)))
    w = np.cross(s, d)
    ring = lambda at, r: [d * at + (s * math.cos(math.tau * i / 6) + w * math.sin(math.tau * i / 6)) * r for i in range(6)]     # noqa: E731
    parts = [(0.0, 0.03, "#2a2830"), (0.35, 0.09, "#d8b27c"), (1.15, 0.27, "#b0562f"), (7.6, 0.27, "#a7a294"), (8.0, 0.27, "#c98578"), (8.5, 0.25, "#c98578")]
    for (a, ra, c), (b, rb, _) in zip(parts, parts[1:]):
        p, q = ring(a, ra), ring(b, rb)
        for i in range(6):
            j = (i + 1) % 6
            m.quad([p[i], p[j], q[j], q[i]], 12.0, np.clip(rgb(c) * (0.8 + 0.07 * i), 0, 1), (p[i] + q[j]) / 2 - d * (a + b) / 2)
    m.quad(ring(8.5, 0.25), 12.0, "#c98578", d)
    return m


def slips():
    """Two slips of paper with words: 0 what can be done, 1 a thought or a choice."""
    m = Mesh()
    for part in (0, 1):
        p = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]
        m.quad([(x * 10, y * 10, 0) for x, y, _ in p], float(part), PAPER, (0, 0, 1), art=[(0, 1), (1, 1), (1, 0), (0, 0)])
    return m


def everywhere(m):
    """Two far corners that are never drawn, so that Unreal does not think the thing is out of sight."""
    for x, y, z in ((-12000, -12000, -2000), (12000, 12000, 3000)):
        at = len(m.v)
        for dx, dy in ((0, 0), (40, 0), (0, 40)):
            m.v.append([x + dx, y + dy, z, 0, 0, 1, 0, 0, 99.0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        m.t.append([at, at + 1, at + 2])
    return np.array(m.v, np.float32), np.array(m.t, np.int64)


def main():
    items = [("FieldJournal", "Journal", *everywhere(build())), ("Slips", "Slips", *everywhere(slips()))]
    make_forest.pack(os.path.join(HERE, "..", "..", "SourceArt", "Home", "Journal.mesh"), items, exact=(10, 11))
    print("journal: %d triangles" % len(items[0][3]))


if __name__ == "__main__":
    main()
