"""Handwriting for people who are not the witch: letters made of pen strokes, all drawn for this game.

Every letter is a list of strokes on a grid that is 4 wide and 6 high, with 0 on the line. A stroke is a list of points;
one that starts with "~" is bent smoothly through them. A Hand decides how somebody uses them.
"""
import math

import numpy as np

S = "~"
CAPS = {
    "A": [[(0, 0), (1.9, 6), (3.8, 0)], [(.7, 2.2), (3.2, 2.3)]],
    "B": [[(.3, 0), (.2, 6)], [S, (.2, 6), (2.6, 5.7), (2.7, 3.6), (.4, 3.2)], [S, (.4, 3.2), (3.3, 2.9), (3.4, .5), (.3, 0)]],
    "C": [[S, (3.6, 5), (2.2, 6.1), (.4, 4.6), (.2, 2), (1.4, 0), (3.6, .8)]],
    "D": [[(.3, 0), (.3, 6)], [S, (.1, 6), (2.6, 5.4), (3.7, 3.2), (2.8, .7), (.2, 0)]],
    "E": [[(3.3, 6), (.4, 5.9), (.3, 0), (3.4, .1)], [(.4, 3.1), (2.6, 3.2)]],
    "F": [[(3.4, 6), (.4, 5.9), (.3, 0)], [(.4, 3), (2.6, 3.1)]],
    "G": [[S, (3.6, 5.1), (2.2, 6.1), (.4, 4.5), (.3, 1.8), (1.7, 0), (3.5, .9), (3.6, 2.6)], [(2.2, 2.6), (4, 2.6)]],
    "H": [[(.3, 0), (.3, 6)], [(3.6, 0), (3.5, 6)], [(.3, 3), (3.6, 3.1)]],
    "I": [[(.6, 0), (.6, 6)]],
    "J": [[S, (2.6, 6), (2.7, 1.5), (1.6, 0), (.1, 1)]],
    "K": [[(.3, 0), (.3, 6)], [(3.4, 6), (.4, 2.7)], [(1.3, 3.6), (3.7, 0)]],
    "L": [[(.4, 6), (.3, 0), (3.2, .1)]],
    "M": [[(.1, 0), (.5, 6), (2.3, 2), (4.1, 6), (4.5, 0)]],
    "N": [[(.3, 0), (.3, 6), (3.5, 0), (3.5, 6)]],
    "O": [[S, (2, 6), (.3, 4.4), (.3, 1.6), (2, 0), (3.8, 1.6), (3.7, 4.5), (1.9, 6)]],
    "P": [[(.3, 0), (.3, 6)], [S, (.1, 6), (3, 5.8), (3.3, 3.6), (.4, 2.9)]],
    "Q": [[S, (2, 6), (.3, 4.4), (.3, 1.6), (2, 0), (3.8, 1.6), (3.7, 4.5), (1.9, 6)], [(2.3, 1.6), (4, -.4)]],
    "R": [[(.3, 0), (.3, 6)], [S, (.1, 6), (3, 5.8), (3.2, 3.6), (.4, 3)], [(1.5, 3), (3.6, 0)]],
    "S": [[S, (3.3, 5.2), (1.8, 6.1), (.3, 4.8), (1.8, 3.2), (3.5, 1.6), (1.8, 0), (.1, .9)]],
    "T": [[(0, 5.9), (3.9, 6)], [(1.9, 6), (1.8, 0)]],
    "U": [[S, (.3, 6), (.3, 1.7), (1.8, 0), (3.4, 1.6), (3.5, 6)]],
    "V": [[(0, 6), (1.8, 0), (3.7, 6)]],
    "W": [[(0, 6), (1.1, 0), (2.4, 4.3), (3.7, 0), (4.9, 6)]],
    "X": [[(.1, 6), (3.6, 0)], [(3.5, 6), (0, 0)]],
    "Y": [[(0, 6), (1.8, 3)], [(3.6, 6), (1.3, 0)]],
    "Z": [[(.2, 5.9), (3.5, 6), (.1, 0), (3.6, .1)]],
    ".": [[(.4, 0), (.5, .15)]], ",": [[(.6, .3), (.2, -1)]], "'": [[(.5, 6.2), (.3, 4.8)]], '"': [[(.4, 6.2), (.3, 4.9)], [(1.3, 6.2), (1.2, 4.9)]],
    "!": [[(.5, 6), (.4, 1.8)], [(.4, 0), (.5, .15)]], "?": [[S, (.2, 4.9), (1.5, 6.1), (3, 4.9), (1.6, 3.2), (1.5, 1.8)], [(1.5, 0), (1.6, .15)]],
    "-": [[(.4, 2.8), (2.4, 2.9)]], ":": [[(.4, .4), (.5, .5)], [(.4, 3.4), (.5, 3.5)]], "(": [[S, (1.4, 6.6), (.3, 3), (1.4, -.8)]], ")": [[S, (.2, 6.6), (1.3, 3), (.2, -.8)]],
    "0": [[S, (1.8, 6), (.3, 3), (1.8, 0), (3.4, 3), (1.7, 6)]], "1": [[(.3, 4.8), (1.4, 6), (1.3, 0)]], "2": [[S, (.2, 4.8), (1.8, 6.1), (3, 4.4), (.2, 0)], [(.2, 0), (3.5, .1)]],
}
WIDTH = {k: max(x for s in v for x, _ in [p for p in s if p != S]) for k, v in CAPS.items()}


def smooth(p, n=7):
    e = [p[0], *p, p[-1]]
    out = []
    for i in range(1, len(e) - 2):
        a, b, c, d = (np.array(q, float) for q in e[i - 1:i + 3])
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)))
    return [*out, tuple(p[-1])]


class Hand:
    """small: height of the letters inside a word compared with its first. lean: to the right. shake: how old the hand is."""

    def __init__(self, small=0.82, lean=0.05, shake=0.16, gap=1.35, space=2.7, pen=0.62, narrow=1.0, drift=0.25, joined=False):
        self.small, self.lean, self.shake, self.gap, self.space, self.pen, self.narrow, self.drift = small, lean, shake, gap, space, pen, narrow, drift

    def strokes(self, text, size, rng):
        """Strokes of one line of text, with its start at 0,0 and y going down, and how wide it is. size: height of a capital."""
        k, x, out = size / 6.0, 0.0, []
        big = True
        for ch in text:
            if ch == " ":
                x += self.space * rng.uniform(0.85, 1.15)
                big = False if not big else big
                continue
            up = ch.upper()
            if up not in CAPS:
                raise ValueError("no letter for %r in %r" % (ch, text))
            h = 1.0 if ch.isupper() or not ch.isalpha() else self.small
            h *= rng.uniform(0.95, 1.05)
            w = h * self.narrow * rng.uniform(0.94, 1.06)
            lift, tilt = rng.normal(0, self.drift), rng.normal(0, 0.025)
            for s in CAPS[up]:
                pts = smooth(s[1:]) if s[0] == S else self.divide(s)
                n = len(pts)
                bend = np.array([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, 4), rng.normal(0, self.shake, 4)) for _ in "xy"])
                line = []
                for i, (px, py) in enumerate(pts):
                    qx, qy = px * w + bend[0][i], py * h + bend[1][i] + lift
                    line.append(((x + qx + qy * (self.lean + tilt)) * k, -qy * k))
                out.append(line)
            x += WIDTH[up] * w + self.gap
            big = False
        return out, max(0.0, x - self.gap) * k

    @staticmethod
    def divide(s):
        out = []
        for (ax, ay), (bx, by) in zip(s, s[1:]):
            m = max(2, int(math.hypot(bx - ax, by - ay) / 1.2))
            out += [(ax + (bx - ax) * i / m, ay + (by - ay) * i / m) for i in range(m)]
        return [*out, s[-1]]


MORROW = Hand()
# His friend writes and speaks thin, tall and careful, as somebody who has not done it for a while.
FRIEND = Hand(small=0.94, lean=0.16, shake=0.10, gap=1.7, space=3.4, pen=0.42, narrow=0.78, drift=0.12)


def write(draw, x, y, text, size, hand, rng, scale=1, fill=255):
    """Puts a line on a Pillow drawing. x, y: start of the line, in units of one scale-th of a pixel."""
    lines, wide = hand.strokes(text, size, rng)
    w = max(1, size / 6.0 * hand.pen * scale)
    for line in lines:
        q = [((x + a) * scale, (y + b) * scale) for a, b in line]
        thick = w * rng.uniform(0.85, 1.12)
        for i, (a, b) in enumerate(zip(q, q[1:])):
            t = thick * (1.0 - 0.28 * (i / max(1, len(q) - 2)))
            draw.line([a, b], fill=fill, width=max(1, round(t)))
            r = t / 2
            draw.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=fill)
        r = thick / 2
        draw.ellipse([q[0][0] - r, q[0][1] - r, q[0][0] + r, q[0][1] + r], fill=fill)
    return wide
