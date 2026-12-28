"""Draws T_InkWood, the grain of all the timber, and T_HomeArt, the sheet of small pictures. python Tools/home/draw_sheet.py"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import make_textures as strokes  # noqa: E402
import sheet  # noqa: E402
import sketch  # noqa: E402
from ink import BROWN, GRAPHITE, INK, Paper, noise, oval, smooth  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "SourceArt", "Textures")


def wood():
    """Grain along V: long strokes, a few knots that the grain flows around."""
    def knots(rng):
        img, d = strokes.canvas()
        full = strokes.SIZE * strokes.SS
        for _ in range(70):
            strokes.stroke(d, rng.uniform(0, full), rng.uniform(0, full), math.pi / 2 + rng.gauss(0, 0.012), rng.uniform(500, 1000) * strokes.SS, rng.uniform(1.6, 3.2) * strokes.SS, rng, rng.randint(150, 230))
        for _ in range(7):
            cx, cy = rng.uniform(90, 930) * strokes.SS, rng.uniform(120, 900) * strokes.SS
            for k in range(5):
                rx, ry = (3 + 5.5 * k) * strokes.SS, (6 + 15 * k) * strokes.SS
                d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=230 - k * 22, width=int(rng.uniform(1.6, 3) * strokes.SS))
        return np.asarray(img.resize((strokes.SIZE, strokes.SIZE), Image.LANCZOS), dtype=np.float32) / 255.0
    strokes.hatch("T_InkWood", 71, math.pi / 2, 0.018, 420, (120, 420), (1.4, 3.6), math.pi / 2 + 0.09, extra=knots)


def cloth(w, h, seed, base, thread=0.06):
    p = Paper(w, h, seed, base, plain=True)
    r = np.random.default_rng(seed)
    weave = 1 + thread * (r.normal(0, 0.5, (h, 1)) + r.normal(0, 0.5, (1, w)) + r.normal(0, 0.35, (h, w)))
    p.a *= np.clip(weave, 0.7, 1.2)[:, :, None]
    p.a *= (0.86 + 0.26 * noise(h, w, 90, r))[:, :, None]
    return p


def rug(w, h, seed, ground, tones, border):
    p = cloth(w, h, seed, ground, 0.14)
    a, r = p.a, np.random.default_rng(seed + 1)
    yy, xx = np.mgrid[0:h, 0:w]
    wob = 5 * (noise(h, w, 40, r) - 0.5)

    def put(mask, c):
        k = ndimage.gaussian_filter(mask.astype(float), 0.8)[:, :, None] * (0.62 + 0.4 * noise(h, w, 24, r))[:, :, None]
        a[:] = a * (1 - k) + a * np.array(c) / np.array(ground) * k
    far = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) + wob
    for i, c in enumerate(border):
        put((far > 12 + i * 20) & (far < 24 + i * 20), c)
    step = 64 if w > 500 else 48
    u, v = xx + wob - w / 2, yy + wob - h / 2
    inner = far > 12 + len(border) * 20 + 8
    d = np.abs((u + step / 2) % step - step / 2) + np.abs((v + step / 2) % step - step / 2)
    which = (np.floor((u + step / 2) / step) + np.floor((v + step / 2) / step)).astype(int) % len(tones)
    for i, c in enumerate(tones):
        put(inner & (which == i) & (d < step * 0.42), c)
        put(inner & (which == i) & (d < step * 0.16), ground)
    # Worn through where one walks.
    wear = np.exp(-(((xx - w * 0.52) / (w * 0.22)) ** 2 + ((yy - h * 0.5) / (h * 0.5)) ** 2))[:, :, None]
    a[:] = a * (1 - 0.3 * wear) + np.array(ground) * 0.3 * wear
    return p.image()


def blanket(w, h):
    colors = [(0.62, 0.36, 0.28), (0.36, 0.47, 0.46), (0.76, 0.62, 0.38), (0.55, 0.42, 0.5), (0.8, 0.72, 0.56), (0.45, 0.5, 0.34)]
    out, r = Image.new("RGB", (w, h)), np.random.default_rng(5)
    n = 64
    for j in range(0, h, n):
        for i in range(0, w, n):
            c = np.array(colors[int(r.integers(6))]) * r.uniform(0.92, 1.06)
            p = cloth(n, n, int(r.integers(1 << 30)), c, 0.1)
            kind = int(r.integers(5))
            if kind == 1:
                for y in range(6, n, 14):
                    p.line([(0, y), (n, y + 2)], 3, 160, 0.5)
            elif kind == 2:
                for y in range(8, n, 16):
                    for x in range(8, n, 16):
                        p.dots(oval(x, y, 5, 5), 3, 2.4, 190)
            elif kind == 3:
                for x in range(4, n, 12):
                    p.line([(x, 0), (x, n)], 2, 130, 0.4)
                    p.line([(0, x), (n, x)], 2, 130, 0.4)
            p.soak(tuple(np.array(colors[int(r.integers(6))]) * 0.8), 0.7, 0.2)
            p.line([(1, 1), (n - 1, 1), (n - 1, n - 1), (1, n - 1), (1, 1)], 2, 150, 0.4)
            p.soak((0.3, 0.24, 0.2), 0.6)
            for x in range(6, n, 8):
                p.line([(x, 5), (x + 4, 5)], 1.4, 220, 0.1)
                p.line([(5, x), (5, x + 4)], 1.4, 220, 0.1)
            p.soak((0.95, 0.9, 0.78), 0.0)
            out.paste(p.image(), (i, j))
    a = np.asarray(out, float) / 255
    a = a * 0.86 + np.array([0.72, 0.64, 0.52]) * 0.14        # faded
    return Image.fromarray((a * 255).astype(np.uint8))


def clock(w):
    p = Paper(w, w, 9, (0.93, 0.9, 0.82))
    m = w / 2
    for i in range(12):
        a = math.tau * i / 12
        r0 = m * (0.8 if i % 3 else 0.74)
        p.line([(m + r0 * math.sin(a), m - r0 * math.cos(a)), (m + m * 0.9 * math.sin(a), m - m * 0.9 * math.cos(a))], 3 if i % 3 else 5, 245, 0.2)
    q = oval(m, m, m * 0.95, m * 0.95, 40)
    p.curve(q + [q[0]], width=5)
    p.soak((0.16, 0.14, 0.14), 1.0, 0.1)
    for t, i in (("12", 0), ("3", 3), ("6", 6), ("9", 9)):
        a = math.tau * i / 12
        p.write(m + m * 0.56 * math.sin(a), m - m * 0.56 * math.cos(a) - 17, t, 34, "body", (0.2, 0.16, 0.15), anchor="ma")
    return p.image()


def journal_cover(w, h):
    r = np.random.default_rng(12)
    p = Paper(w, h, 12, (0.42, 0.265, 0.18), plain=True)
    p.a *= (0.66 + 0.62 * noise(h, w, 120, r, 4))[:, :, None]
    p.a *= (0.88 + 0.24 * noise(h, w, 7, r, 2))[:, :, None]
    for _ in range(50):         # scratches
        x, y, a = r.uniform(0, w), r.uniform(0, h), r.uniform(0, math.pi)
        L = r.uniform(10, 70)
        p.line([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L)], 1.2, int(r.uniform(60, 170)), 1)
    m = np.asarray(p.layer.resize((w, h), Image.LANCZOS), float)[:, :, None] / 255
    p.clear()
    p.a = p.a * (1 - m * 0.5) + np.array([0.72, 0.52, 0.36]) * m * 0.5
    yy, xx = np.mgrid[0:h, 0:w]
    far = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) + 14 * (noise(h, w, 50, r) - 0.5)
    rub = np.exp(-np.clip(far, 0, None) / 9)[:, :, None]
    p.a = p.a * (1 - rub * 0.55) + np.array([0.66, 0.48, 0.33]) * rub * 0.55
    inset = 26
    p.line([(inset, inset), (w - inset, inset), (w - inset, h - inset), (inset, h - inset), (inset, inset)], 3, 200, 0.8)
    p.soak((0.2, 0.12, 0.08), 0.8, 0.1)
    # A fern pressed into the leather.
    sketch.fern(p, w / 2 + 12, h * 0.66, w / 260, 0.1, (0.3, 0.18, 0.12))
    return p.image()


def map_picture(w, h):
    from pages import forest_map        # the same map as in the journal, as it was drawn years ago
    return forest_map(w * 2, h * 2, old=True).resize((w, h), Image.LANCZOS)


def small_paper(name, w, h, seed):
    p = Paper(w, h, seed, (0.93, 0.885, 0.78))
    g = GRAPHITE
    if name == "sketch1":
        sketch.fern(p, w * 0.5, h * 0.82, 1.05)
        p.write(20, h - 48, "lady fern, by the creek", 21, "body", g)
    elif name == "sketch2":
        sketch.oak_leaf(p, w * 0.36, h * 0.58, 1.05, -0.2)
        sketch.acorn(p, w * 0.72, h * 0.62, 1.2)
        p.write(20, 14, "Oak, on the knoll", 24, "head", g)
        p.write(20, h - 46, "older than the path?", 20, "body", g)
    elif name == "sketch3":
        sketch.beetle(p, w * 0.5, h * 0.44, 1.35)
        p.write(20, h - 74, "ground beetle\nunder the woodpile", 21, "body", g)
    elif name == "sketch4":
        sketch.pine_cone(p, w * 0.33, h * 0.6, 1.3)
        sketch.feather(p, w * 0.7, h * 0.66, 0.92)
        p.write(20, h - 46, "jay. third one in July", 20, "body", g)
    elif name == "note1":
        p.write(14, 14, "flour\nlamp oil\nstring!!\nnails", 27, "quick", INK)
        p.cross_out(12, 74, 36)
    elif name == "note2":
        p.write(14, 12, "creek 4 cm\nlower than\nlast week.\n\nstill cold.", 24, "body", g)
    elif name == "note3":
        p.write(12, 14, "roof: the\nnorth side\nneeds new\nshakes\nbefore\nOctober", 23, "quick", INK)
    elif name == "note4":
        p.write(12, 14, "heard an owl\nat 3 again", 24, "body", g)
    elif name == "note5":
        p.write(14, 14, "Fallen tree\npast the\nbridge.\nGo and look\nin August.", 25, "body", g)
        p.line([(12, 172), (120, 168)], 2.4)
        p.soak((0.65, 0.25, 0.2), 0.9)
    elif name == "note6":
        p.write(12, 12, "raccoon:\n  bins   IIII\n  porch  II\n  me     0", 22, "body", g)
    p.edges(seed=seed)
    return p.image()


def calendar(w, h):
    p = Paper(w, h, 41, (0.93, 0.9, 0.82))
    p.write(w / 2, 10, "August", 46, "head", (0.55, 0.22, 0.18), anchor="ma")
    first, x0, y0, dx, dy = 4, 20, 82, 23, 30       # the first of August is a Friday
    for i, t in enumerate("SMTWTFS"):
        p.write(x0 + i * dx + 6, 60, t, 17, "body", GRAPHITE, anchor="ma")
    for day in range(1, 32):
        i = first + day
        c, r = i % 7, i // 7
        x, y = x0 + c * dx + 6, y0 + r * dy
        p.write(x, y, str(day), 18, "body", INK, anchor="ma")
        if day < 14:
            p.line([(x - 9, y + 16), (x + 9, y + 3)], 1.6, 200)
            p.soak(GRAPHITE, 0.8)
    p.edges(seed=3)
    return p.image()


def cork(w, h):
    r = np.random.default_rng(3)
    p = Paper(w, h, 3, (0.72, 0.54, 0.36), plain=True)
    p.a *= (0.8 + 0.36 * noise(h, w, 9, r, 3))[:, :, None]
    p.dots([(0, 0), (w, 0), (w, h), (0, h)], 2600, 2.2, 150)
    p.soak((0.36, 0.22, 0.13), 0.8)
    p.dots([(0, 0), (w, 0), (w, h), (0, h)], 260, 1.2, 230)      # old pin holes
    p.soak((0.12, 0.08, 0.06), 1.0)
    for x, y in ((w * 0.78, h * 0.74), (w * 0.9, h * 0.2)):       # paler where something hung for years
        yy, xx = np.mgrid[0:h, 0:w]
        k = ((np.abs(xx - x) < 46) & (np.abs(yy - y) < 58)).astype(float)
        p.a *= (1 + 0.14 * ndimage.gaussian_filter(k, 2))[:, :, None]
    return p.image()


def pressed_leaf(w, h, kind):
    p = Paper(w, h, 20 + kind, (0.93, 0.89, 0.79))
    if kind == 1:
        sketch.oak_leaf(p, w * 0.42, h * 0.86, 0.72, 0.5, (0.62, 0.42, 0.2))
        sketch.oak_leaf(p, w * 0.72, h * 0.8, 0.5, 0.9, (0.55, 0.5, 0.24))
    else:
        sketch.fern(p, w * 0.5, h * 0.9, 0.52, 0.1, (0.42, 0.46, 0.22), pencil=False)
    return p.image()


def main():
    wood()
    out = Image.new("RGB", (sheet.SIZE, sheet.SIZE), (150, 130, 110))

    def put(name, im):
        x, y, w, h = sheet.PLACES[name]
        out.paste(im.resize((w, h), Image.LANCZOS) if im.size != (w, h) else im, (x, y))
    size = {n: q[2:] for n, q in sheet.PLACES.items()}
    put("rug", rug(*size["rug"], 1, (0.78, 0.68, 0.52), [(0.56, 0.27, 0.22), (0.3, 0.38, 0.38), (0.7, 0.5, 0.26)], [(0.56, 0.27, 0.22), (0.3, 0.38, 0.38)]))
    put("rug_small", rug(*size["rug_small"], 2, (0.74, 0.68, 0.56), [(0.33, 0.45, 0.45), (0.62, 0.42, 0.28)], [(0.33, 0.45, 0.45)]))
    put("quilt_back", rug(*size["quilt_back"], 4, (0.76, 0.66, 0.52), [(0.55, 0.33, 0.3), (0.42, 0.47, 0.34)], [(0.55, 0.33, 0.3)]))
    put("blanket", blanket(*size["blanket"]))
    put("linen", cloth(*size["linen"], 6, (0.9, 0.85, 0.74), 0.04).image())
    c = cloth(*size["curtain"], 7, (0.84, 0.76, 0.6), 0.1)
    for y in (440, 456, 484):
        c.line([(0, y), (256, y)], 5, 170, 0.6)
    c.soak((0.6, 0.32, 0.26), 0.8, 0.1)
    put("curtain", c.image())
    t = cloth(*size["towel"], 8, (0.88, 0.82, 0.7), 0.08)
    for x in (12, 20, 76, 84):
        t.line([(x, 0), (x, 64)], 3, 190, 0.3)
    t.soak((0.62, 0.3, 0.26), 0.8, 0.1)
    put("towel", t.image())
    put("clock", clock(size["clock"][0]))
    put("journal", journal_cover(*size["journal"]))
    put("cork", cork(*size["cork"]))
    put("calendar", calendar(*size["calendar"]))
    for i, n in enumerate(["sketch1", "sketch2", "sketch3", "sketch4", "note1", "note2", "note3", "note4", "note5", "note6"]):
        put(n, small_paper(n, *size[n], 50 + i))
    put("leaf1", pressed_leaf(*size["leaf1"], 1))
    put("leaf2", pressed_leaf(*size["leaf2"], 2))
    b = Paper(*size["sign"], 77, (0.62, 0.47, 0.33))
    b.hatch([(0, 0), (256, 0), (256, 96), (0, 96)], 1, 7, 1.6, 150)
    b.soak((0.35, 0.24, 0.16), 0.6)
    b.write(34, 20, "bridge", 58, "body", (0.2, 0.13, 0.1))
    put("sign", b.image())
    put("map", map_picture(*size["map"]))
    out.save(os.path.join(OUT, "T_HomeArt.png"), optimize=True)


if __name__ == "__main__":
    main()
