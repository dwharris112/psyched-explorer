"""Pencil, ink and watercolour on paper, with numpy and Pillow. Everything is drawn darker onto what is there,
the way pigment works, so layers can go on in any order."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
GRAPHITE, INK, BROWN = (0.24, 0.23, 0.25), (0.13, 0.12, 0.2), (0.36, 0.22, 0.13)
_fonts = {}


def font(name, size):
    key = (name, int(size))
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(os.path.join(FONTS, {"head": "ReenieBeanie", "body": "PatrickHand", "quick": "NothingYouCouldDo"}[name] + ".woff2"), int(size))
    return _fonts[key]


def noise(h, w, cell, rng, octaves=3):
    out, amp, total = np.zeros((h, w)), 1.0, 0.0
    for _ in range(octaves):
        g = rng.random((max(2, int(h / cell) + 3), max(2, int(w / cell) + 3)))
        y, x = np.linspace(0, g.shape[0] - 2.001, h), np.linspace(0, g.shape[1] - 2.001, w)
        i, j = y.astype(int), x.astype(int)
        fy, fx = (y - i)[:, None], (x - j)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        out += amp * ((g[np.ix_(i, j)] * (1 - fx) + g[np.ix_(i, j + 1)] * fx) * (1 - fy) + (g[np.ix_(i + 1, j)] * (1 - fx) + g[np.ix_(i + 1, j + 1)] * fx) * fy)
        total += amp
        amp *= 0.5
        cell = max(2, cell / 2)
    return out / total


class Paper:
    SS = 2

    def __init__(self, w, h, seed=1, color=(0.925, 0.875, 0.765), plain=False):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        self.a = np.ones((h, w, 3)) * color
        self.grain = noise(h, w, 5, self.rng, 2)
        if not plain:
            big = noise(h, w, 260, self.rng, 3)
            self.a *= (0.955 + 0.075 * big)[:, :, None]
            self.a *= (0.985 + 0.03 * self.grain)[:, :, None]
        self.clear()

    def clear(self):
        self.layer = Image.new("L", (self.w * self.SS, self.h * self.SS), 0)
        self.d = ImageDraw.Draw(self.layer)

    # ---- laying a layer down

    def soak(self, color=GRAPHITE, strength=1.0, grainy=0.35, blur=0.45):
        """Puts what was drawn so far onto the paper."""
        m = np.asarray(self.layer.resize((self.w, self.h), Image.LANCZOS), float) / 255
        if blur:
            m = ndimage.gaussian_filter(m, blur)
        m = np.clip(m * strength * (1 - grainy + 2 * grainy * self.grain), 0, 1)[:, :, None]
        self.a *= 1 - m * (1 - np.array(color))
        self.clear()
        return self

    def line(self, pts, width=2.0, value=230, wobble=0.6, taper=True, passes=1):
        """A stroke of the hand through points."""
        r, s = self.rng, self.SS
        p = np.asarray(pts, float)
        for _ in range(passes):
            seg = np.hypot(*np.diff(p, axis=0).T) if len(p) > 1 else np.array([0.0])
            run = np.concatenate([[0], np.cumsum(seg)])
            n = max(3, int(run[-1] / 5))
            t = np.linspace(0, run[-1], n)
            x, y = np.interp(t, run, p[:, 0]), np.interp(t, run, p[:, 1])
            k = max(2, int(n / 9))
            jx = np.interp(np.arange(n), np.linspace(0, n - 1, k + 1), r.normal(0, wobble, k + 1))
            jy = np.interp(np.arange(n), np.linspace(0, n - 1, k + 1), r.normal(0, wobble, k + 1))
            x, y = (x + jx) * s, (y + jy) * s
            press = width * s * (0.72 + 0.28 * np.sin(np.linspace(0, math.pi, n))) if taper else np.full(n, width * s)
            press = press * r.uniform(0.85, 1.12, n)
            for i in range(n - 1):
                w = max(1, int(round(press[i])))
                v = int(np.clip(value * r.uniform(0.86, 1.06), 0, 255))
                self.d.line([x[i], y[i], x[i + 1], y[i + 1]], fill=v, width=w)
                if w > 3:
                    q = w / 2 - 0.5
                    self.d.ellipse([x[i + 1] - q, y[i + 1] - q, x[i + 1] + q, y[i + 1] + q], fill=v)
        return self

    def curve(self, pts, **k):
        """A smooth line through points."""
        return self.line(smooth(pts), **k)

    def hatch(self, poly, angle, gap=6.0, width=1.3, value=150, wobble=0.7):
        """Fills a shape with strokes."""
        p = np.asarray(poly, float)
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        q = np.stack([p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c], 1)
        v = q[:, 1].min() + gap * 0.5
        while v < q[:, 1].max():
            xs = []
            for a, b in zip(q, np.roll(q, -1, 0)):
                if (a[1] <= v) != (b[1] <= v):
                    xs.append(a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                if b - a > 3:
                    a, b = a + self.rng.uniform(0, 3), b - self.rng.uniform(0, 5)
                    self.line([(a * c - v * s, a * s + v * c), (b * c - v * s, b * s + v * c)], width, value, wobble)
            v += gap * self.rng.uniform(0.75, 1.3)
        return self

    def dots(self, poly, count, size=1.4, value=170):
        p = np.asarray(poly, float)
        lo, hi = p.min(0), p.max(0)
        for _ in range(count):
            x, y = self.rng.uniform(lo, hi)
            if within(p, x, y):
                r = size * self.rng.uniform(0.5, 1.2) * self.SS
                self.d.ellipse([x * self.SS - r, y * self.SS - r, x * self.SS + r, y * self.SS + r], fill=value)
        return self

    # ---- watercolour

    def wash(self, poly, color, strength=0.6, soft=2.0, edge=0.35, bleed=3.0, mottle=0.5):
        """A pool of colour. It is darker where it dried last, at the edge. A list of shapes makes one pool of them."""
        polys = poly if np.ndim(poly[0][0]) else [poly]
        m = Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(m)
        for q in polys:
            q = smooth([(x + self.rng.normal(0, bleed), y + self.rng.normal(0, bleed)) for x, y in q], closed=True) if len(q) > 3 else [tuple(v) for v in q]
            d.polygon([tuple(v) for v in q], fill=255)
        box = m.getbbox()
        if not box:
            return self
        pad = 24
        x0, y0, x1, y1 = max(0, box[0] - pad), max(0, box[1] - pad), min(self.w, box[2] + pad), min(self.h, box[3] + pad)
        f = ndimage.gaussian_filter(np.asarray(m, float)[y0:y1, x0:x1] / 255, soft)
        inner = ndimage.gaussian_filter(f, 5)
        k = f * (1 + edge * np.clip((f - inner) * 4, 0, 1))
        blot = noise(y1 - y0, x1 - x0, 46, self.rng, 3)
        k = np.clip(k * strength * (1 - mottle + 2 * mottle * blot) * (0.85 + 0.3 * self.grain[y0:y1, x0:x1]), 0, 1)[:, :, None]
        c = np.array(color if not isinstance(color, str) else [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)])
        self.a[y0:y1, x0:x1] *= 1 - k * (1 - c)
        return self

    def ring(self, x, y, r, color=(0.62, 0.45, 0.3), strength=0.4):
        """The foot of a cup."""
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        a = np.arctan2(yy - y, xx - x)
        d = np.hypot(xx - x, yy - y) + 2.4 * np.sin(a * 3 + 1) + 1.2 * np.sin(a * 7)
        k = np.exp(-((d - r) / 3.2) ** 2) * (0.45 + 0.55 * np.sin(a * 0.5 + 0.8) ** 2) + 0.12 * (d < r)
        self.a *= 1 - (k * strength * (0.7 + 0.6 * self.grain))[:, :, None] * (1 - np.array(color))
        return self

    def drop(self, x, y, r, color=INK, strength=0.8):
        pts = [(x + r * math.cos(t) * self.rng.uniform(0.75, 1.2), y + r * math.sin(t) * self.rng.uniform(0.75, 1.2)) for t in np.linspace(0, math.tau, 10)[:-1]]
        return self.wash(pts, color, strength, 0.8, 0.5, 0.2, 0.2)

    # ---- words

    def write(self, x, y, text, size=40, face="body", color=INK, strength=0.95, slope=0.0, leading=1.18, width=None, anchor="la"):
        """Writes line by line with a hand that is never quite level. Returns the y below the last line."""
        f, s = font(face, size * self.SS), self.SS
        lines = []
        for part in text.split("\n"):
            if width is None:
                lines.append(part)
                continue
            now = ""
            for word in part.split(" "):
                if now and f.getlength(now + " " + word) > width * s:
                    lines.append(now)
                    now = word
                else:
                    now = now + " " + word if now else word
            lines.append(now)
        for line in lines:
            if line:
                left = x - (f.getlength(line) / s * (0.5 if anchor[0] == "m" else 0.0))
                at = left
                for word in line.split(" "):
                    dy = self.rng.normal(0, size * 0.018) + (at - left) * slope
                    self.d.text((at * s, (y + dy) * s), word, font=f, fill=int(self.rng.uniform(222, 250)))
                    at += f.getlength(word + " ") / s
            y += size * leading
        self.soak(color, strength, 0.16, 0.0)
        return y

    def cross_out(self, x0, x1, y, color=INK):
        for k in range(2):
            self.line([(x0, y + k * 5 + self.rng.normal(0, 2)), (x1, y + k * 4 - 3 + self.rng.normal(0, 3))], 2.2, 225, 1.4)
        return self.soak(color, 0.9, 0.2)

    def arrow(self, a, b, bend=20.0, color=GRAPHITE, width=1.9):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = (b - a) / max(1e-6, np.hypot(*(b - a)))
        n = np.array([-d[1], d[0]])
        self.curve([a, (a + b) / 2 + n * bend, b], width=width)
        e = b - (a + b) / 2 - n * bend
        e = e / np.hypot(*e)
        m = np.array([-e[1], e[0]])
        for s in (-1, 1):
            self.line([b, b - e * 12 + m * 7 * s], width)
        return self.soak(color, 0.9)

    # ---- the sheet itself

    def edges(self, left=False, right=False, seed=5):
        """Uneven, darker rims and the shade of the fold."""
        r = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(float)
        far = np.minimum(yy, self.h - 1 - yy)
        if left:
            far = np.minimum(far, xx)
            fold = self.w - 1 - xx
        else:
            far = np.minimum(far, self.w - 1 - xx)
            fold = xx
        far = far + 16 * (noise(self.h, self.w, 60, r, 3) - 0.5)
        self.a *= (1 - 0.2 * np.exp(-np.clip(far, 0, None) / 16))[:, :, None] * np.array([1.0, 1.0, 1.0])
        self.a *= 1 - np.exp(-np.clip(far, 0, None) / 30)[:, :, None] * 0.10 * np.array([0.2, 0.6, 1.0])
        if left or right:
            self.a *= (1 - 0.34 * np.exp(-fold / 26) - 0.10 * np.exp(-fold / 120))[:, :, None]
        return self

    def image(self):
        return Image.fromarray((np.clip(self.a, 0, 1) * 255 + 0.5).astype(np.uint8))

    def paste(self, picture, x, y, turn=0.0, shade=0.25):
        """Glues another sheet on, with a little shade under it."""
        im = picture.convert("RGBA").rotate(turn, Image.BICUBIC, expand=True)
        m = np.asarray(im)[:, :, 3].astype(float) / 255
        h, w = m.shape
        x, y = int(x - w / 2), int(y - h / 2)
        big = np.zeros((self.h, self.w))
        ax, ay, bx, by = max(0, x), max(0, y), min(self.w, x + w), min(self.h, y + h)
        big[ay:by, ax:bx] = m[ay - y:by - y, ax - x:bx - x]
        under = ndimage.shift(ndimage.gaussian_filter(big, 4), (4, 4))
        self.a *= (1 - shade * under)[:, :, None]
        rgb = np.asarray(im)[:, :, :3].astype(float) / 255
        k = big[ay:by, ax:bx][:, :, None]
        self.a[ay:by, ax:bx] = self.a[ay:by, ax:bx] * (1 - k) + rgb[ay - y:by - y, ax - x:bx - x] * k
        return self


def within(p, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def smooth(pts, closed=False, n=8):
    """Catmull-Rom through the points."""
    p = [np.asarray(q, float) for q in pts]
    if len(p) < 3:
        return [tuple(q) for q in p]
    ext = [p[-1], *p, p[0], p[1]] if closed else [p[0], *p, p[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        a, b, c, d = ext[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)))
    if not closed:
        out.append(tuple(p[-1]))
    return out


def oval(x, y, rx, ry, n=16, turn=0.0, rng=None, rough=0.0):
    c, s = math.cos(turn), math.sin(turn)
    out = []
    for t in np.linspace(0, math.tau, n, endpoint=False):
        k = 1 + (rng.uniform(-rough, rough) if rng is not None else 0)
        a, b = math.cos(t) * rx * k, math.sin(t) * ry * k
        out.append((x + a * c - b * s, y + a * s + b * c))
    return out
