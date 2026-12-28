"""The start menu: a title sheet, two slips to choose from, a mushroom that marks the one, and a pencil to point with.
python Tools/home/menu.py

T_Menu holds them as they look, on black. Whatever is black there is cut away. Menu.mesh has one flat piece for each, which
MenuOffset.hlsl holds in front of the camera. UV1 = which piece, UV2 = where on T_Menu.
"""
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import make_forest  # noqa: E402
import sketch  # noqa: E402
from ink import BROWN, GRAPHITE, INK, Paper, noise, oval  # noqa: E402
from journal import PAPER, Mesh, everywhere  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
W, H = 2048, 1024
SHEET, SLIP, MARK, PENCIL = (1104, 848), (896, 204), (240, 240), (240, 240)
AT = [(8, 8), (1136, 8), (1136, 224), (1136, 448), (1392, 448)]       # sheet, New game, Continue, mark, pencil


def torn(p, seed, rough=1.0):
    """Cuts a sheet out along a torn rim: black around it, and lighter fibres where it tore."""
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:p.h, 0:p.w].astype(float)
    far = np.minimum(np.minimum(xx, p.w - 1 - xx), np.minimum(yy, p.h - 1 - yy)) - 13
    far += rough * (15 * (noise(p.h, p.w, 70, r, 3) - 0.5) + 5 * (noise(p.h, p.w, 9, r, 2) - 0.5))
    a = np.clip(p.a, 0.0, 1.0)
    a *= (1 - 0.16 * np.exp(-np.clip(far - 5, 0, None) / 14))[:, :, None]
    rim = np.clip(1 - np.abs(far - 1.5) / 3.5, 0, 1)[:, :, None]
    return cut(a * (1 - rim) + rim * np.array([0.97, 0.94, 0.87]), np.clip(far / 1.5 + 0.5, 0, 1))


def cut(a, shape):
    """Black is what gets cut away, so ink stays a little lighter than that."""
    return np.maximum(a, 0.17) * shape[:, :, None]


def title():
    p = Paper(*SHEET, 71)
    p.ring(925, 150, 92, strength=0.22)
    sketch.fern(p, 86, 800, 1.35, 0.35)
    sketch.fern(p, 640, 806, 0.9, 0.9)
    p.wash(oval(862, 756, 176, 30), (0.55, 0.5, 0.28), 0.45, 6, 0.3)
    sketch.lantern(p, 872, 758, 1.62, 0.05)
    sketch.lantern(p, 976, 766, 0.74, 0.16)
    sketch.lantern(p, 768, 768, 0.6, -0.12)
    p.write(80, 118, "Psyched", 236, "head", INK, 1.0)
    p.write(104, 304, "Explorer", 236, "head", INK, 1.0)
    p.curve([(96, 548), (250, 534), (400, 544), (590, 526)], width=3.6).curve([(120, 562), (300, 552), (500, 550)], width=2.0).soak(BROWN, 0.85)
    return torn(p, 72)


def slip(words, seed):
    p = Paper(*SLIP, seed)
    p.write(448, 22, words, 148, "head", INK, 1.0, anchor="ma")
    return torn(p, seed + 1, 0.8)


def cut_out(draw, seed, size=MARK, room=9):
    """A drawing that somebody cut out of the paper with scissors, a little outside its lines."""
    p = Paper(*size, seed)
    bare = p.a.copy()
    draw(p)
    drawn = np.abs(p.a - bare).max(2) > 0.12
    shape = ndimage.gaussian_filter(ndimage.binary_fill_holes(ndimage.binary_dilation(drawn, iterations=room)).astype(float), 2.2)
    return cut(np.clip(p.a, 0, 1), np.clip((shape - 0.5) * 3 + 0.5, 0, 1))


def pencil(p):
    """Its point is in the upper left corner."""
    c = math.sqrt(0.5)
    T = lambda q: [(20 + (u + v) * c, 20 + (u - v) * c) for u, v in q]       # noqa: E731
    p.wash(T([(46, -15), (218, -15), (218, 15), (46, 15)]), (0.86, 0.6, 0.18), 0.95, 0.8, 0.3, 0.4, 0.2)
    p.wash(T([(46, 5), (218, 5), (218, 15), (46, 15)]), (0.7, 0.42, 0.14), 0.6, 0.8, 0.2, 0.3, 0.2)
    p.wash(T([(220, -15), (246, -15), (246, 15), (220, 15)]), (0.75, 0.35, 0.34), 0.9, 0.8, 0.3, 0.4, 0.2)
    p.line(T([(0, 0), (46, -15), (246, -15), (246, 15), (46, 15), (0, 0)]), 2.8, wobble=0.5)
    p.line(T([(46, -15), (52, -5), (46, 5), (46, 15)]), 1.8).line(T([(46, -5), (218, -5)]), 1.5).line(T([(46, 5), (218, 5)]), 1.5).line(T([(218, -15), (218, 15)]), 2.4)
    for k in range(5):
        p.line(T([(1, 0), (16, -4 + 2 * k)]), 3.0, taper=False)
    p.soak(GRAPHITE, 1.0)


def pieces():
    m = Mesh()
    for part, ((x, y), (w, h)) in enumerate(zip(AT, (SHEET, SLIP, SLIP, MARK, PENCIL))):
        art = [(u / W, v / H) for u, v in ((x, y + h), (x + w, y + h), (x + w, y), (x, y))]
        m.quad([(-10, -10, 0), (10, -10, 0), (10, 10, 0), (-10, 10, 0)], float(part), PAPER, (0, 0, 1), art=art)
    return m


def main():
    sheet = np.zeros((H, W, 3))
    pictures = (title(), slip("New game", 81), slip("Continue", 91), cut_out(lambda p: sketch.lantern(p, 122, 206, 0.8, 0.1), 95), cut_out(pencil, 97, room=4))
    for (x, y), a in zip(AT, pictures):
        sheet[y:y + a.shape[0], x:x + a.shape[1]] = a
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(ROOT, "SourceArt", "Textures", "T_Menu.png"), optimize=True)
    make_forest.pack(os.path.join(ROOT, "SourceArt", "Home", "Menu.mesh"), [("Menu", "Menu", *everywhere(pieces()))], exact=(10, 11))


if __name__ == "__main__":
    main()
