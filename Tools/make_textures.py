"""Draws the ink textures used by the materials. Needs numpy and Pillow.

Each hatch texture packs three hand-drawn layers:
  R  painted value, mid grey on average    G  directional hatching    B  dense crosshatching
All of them tile. Run: python Tools/make_textures.py
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SourceArt", "Textures")
SIZE = 1024
SS = 2


def canvas():
    img = Image.new("L", (SIZE * SS, SIZE * SS), 0)
    return img, ImageDraw.Draw(img)


def stroke(draw, x, y, ang, length, width, rng, value=255, curve=0.0):
    """One tapered, slightly wobbly pen stroke, repeated across the borders so the image tiles."""
    n = max(4, int(length / 14))
    pts, a, px, py = [], ang, x, y
    for i in range(n + 1):
        t = i / n
        w = width * (0.25 + 0.75 * math.sin(math.pi * min(1.0, t * 0.92 + 0.08))) * rng.uniform(0.8, 1.2)
        pts.append((px, py, w, a))
        a += curve / n + rng.uniform(-0.035, 0.035)
        px += math.cos(a) * length / n
        py += math.sin(a) * length / n
    left = [(p[0] - math.sin(p[3]) * p[2] / 2, p[1] + math.cos(p[3]) * p[2] / 2) for p in pts]
    right = [(p[0] + math.sin(p[3]) * p[2] / 2, p[1] - math.cos(p[3]) * p[2] / 2) for p in reversed(pts)]
    poly = left + right
    full = SIZE * SS
    for ox in (-full, 0, full):
        for oy in (-full, 0, full):
            q = [(a + ox, b + oy) for a, b in poly]
            if max(a for a, _ in q) < 0 or min(a for a, _ in q) > full:
                continue
            if max(b for _, b in q) < 0 or min(b for _, b in q) > full:
                continue
            draw.polygon(q, fill=value)


def field(rng, n, ang, spread, length, width, value=(200, 255), curve=0.0):
    img, d = canvas()
    full = SIZE * SS
    for _ in range(n):
        stroke(d, rng.uniform(0, full), rng.uniform(0, full), ang + rng.gauss(0, spread),
               rng.uniform(*length) * SS, rng.uniform(*width) * SS, rng, rng.randint(*value), rng.uniform(-curve, curve))
    return np.asarray(img.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float32) / 255.0


def tile_noise(cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells, cells))
    idx = np.arange(SIZE) / SIZE * cells
    i0 = idx.astype(int) % cells
    i1 = (i0 + 1) % cells
    f = idx - np.floor(idx)
    f = f * f * (3 - 2 * f)
    a = g[np.ix_(i0, i0)] * (1 - f)[None, :] + g[np.ix_(i0, i1)] * f[None, :]
    b = g[np.ix_(i1, i0)] * (1 - f)[None, :] + g[np.ix_(i1, i1)] * f[None, :]
    return a * (1 - f)[:, None] + b * f[:, None]


def paint(seed, dabs):
    """Gouache-like value: soft blotches with visible brush dabs."""
    base = 0.5 + 0.5 * (tile_noise(5, seed) - 0.5) + 0.4 * (tile_noise(13, seed + 1) - 0.5)
    out = base + (dabs - dabs.mean()) * 0.35
    return np.clip(out - out.mean() + 0.5, 0, 1)


def save(name, r, g, b):
    arr = np.stack([r, g, b], -1)
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"), optimize=True)
    print(name, "mean", [round(float(c.mean()), 3) for c in (r, g, b)])


def hatch(name, seed, ang, spread, count, length, width, cross_ang, curve=0.0, extra=None):
    rng = random.Random(seed)
    lines = field(rng, count, ang, spread, length, width, curve=curve)
    if extra is not None:
        lines = np.maximum(lines, extra(rng))
    second = field(rng, int(count * 1.1), cross_ang, spread * 0.8, length, width)
    more = field(rng, count, ang, spread, length, width, curve=curve)
    dense = np.maximum(np.maximum(lines, second), more)
    dabs = field(rng, 260, ang, spread * 1.5, (60, 150), (12, 26), value=(90, 255))
    save(name, paint(seed, dabs), lines, dense)


def bark_extra(rng):
    # Long furrows and a few knots.
    img, d = canvas()
    full = SIZE * SS
    for _ in range(26):
        stroke(d, rng.uniform(0, full), rng.uniform(0, full), math.pi / 2 + rng.gauss(0, 0.05),
               rng.uniform(300, 620) * SS, rng.uniform(5, 9) * SS, rng)
    for _ in range(5):
        cx, cy = rng.uniform(120, SIZE - 120) * SS, rng.uniform(120, SIZE - 120) * SS
        for k in range(4):
            rx, ry = (9 + 9 * k) * SS, (15 + 16 * k) * SS
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=255, width=int(rng.uniform(2.5, 4.5) * SS))
    return np.asarray(img.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float32) / 255.0


def leaf_extra(rng):
    # Little curved leaf marks.
    img, d = canvas()
    full = SIZE * SS
    for _ in range(420):
        x, y, a = rng.uniform(0, full), rng.uniform(0, full), rng.uniform(0, math.tau)
        for s in (-1, 1):
            stroke(d, x, y, a, rng.uniform(26, 46) * SS, rng.uniform(2.6, 4.4) * SS, rng, 255, s * 1.5)
    return np.asarray(img.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float32) / 255.0


def bark_faces():
    """Eyes and sleepy faces drawn with the same strokes as the bark, as a soft reveal mask."""
    rng = random.Random(77)
    img, d = canvas()

    def eye(cx, cy, w, h):
        cx, cy, w, h = cx * SS, cy * SS, w * SS, h * SS
        for s in (-1, 1):
            pts = []
            for i in range(17):
                t = i / 16
                pts.append((cx - w + 2 * w * t, cy + s * h * math.sin(math.pi * t) ** 0.8 + rng.uniform(-1.5, 1.5)))
            d.line(pts, fill=255, width=int(7 * SS), joint="curve")
        d.ellipse([cx - h * 0.62, cy - h * 0.75, cx + h * 0.62, cy + h * 0.75], fill=235)
        d.ellipse([cx - h * 0.2, cy - h * 0.45, cx + h * 0.05, cy - h * 0.1], fill=0)
        for i in range(7):
            a = math.pi * (0.15 + 0.7 * i / 6)
            stroke(d, cx - math.cos(a) * w * 0.9, cy - math.sin(a) * h * 1.35, -math.pi / 2 - math.cos(a) * 0.9,
                   rng.uniform(14, 34) * SS, 5 * SS, rng, 200)

    def face(cx, cy, s):
        eye(cx - 62 * s, cy, 40 * s, 21 * s)
        eye(cx + 62 * s, cy + rng.uniform(-10, 10), 40 * s, 19 * s)
        stroke(d, (cx - 6 * s) * SS, (cy + 14 * s) * SS, math.pi / 2 + 0.1, 92 * s * SS, 9 * SS, rng, 230, 0.3)
        stroke(d, (cx - 58 * s) * SS, (cy + 148 * s) * SS, 0.25, 122 * s * SS, 12 * SS, rng, 250, -0.55)
        for k in (-1, 1):
            stroke(d, (cx + k * 92 * s) * SS, (cy + 40 * s) * SS, math.pi / 2, 120 * s * SS, 6 * SS, rng, 180, -k * 0.5)

    face(270, 230, 1.15)
    face(760, 640, 0.95)
    eye(740, 190, 62, 34)
    eye(230, 700, 54, 31)
    eye(420, 880, 38, 23)
    eye(905, 930, 34, 20)
    m = np.asarray(img.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float32) / 255.0
    soft = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255
    m = np.clip(np.maximum(m, soft) * (0.72 + 0.28 * tile_noise(9, 5)), 0, 1)
    save("T_BarkFaces", m, m, m)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    up = math.pi / 2
    hatch("T_InkBark", 1, up, 0.06, 420, (70, 230), (2.2, 5.0), up + 0.9, 0.2, bark_extra)
    hatch("T_InkLeaf", 2, 0.9, 0.35, 260, (30, 80), (2.0, 4.0), -0.7, 0.8, leaf_extra)
    hatch("T_InkGround", 3, 0.12, 0.22, 430, (24, 100), (1.8, 3.8), 0.95, 0.3)
    hatch("T_InkRock", 4, 0.85, 0.09, 460, (50, 190), (2.0, 4.6), -0.55, 0.12)
    hatch("T_InkCloth", 5, up + 0.16, 0.13, 560, (40, 170), (2.0, 4.4), 0.45, 0.15)
    bark_faces()
