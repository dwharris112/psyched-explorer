"""The page Morrow draws into the journal: the first sunset, everybody who came, the two of them, his machine, and a rock.
Drawn by somebody with large hands, plenty of time and one pen. Makes SourceArt/Journal/contributions/T_PageMorrow.png.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for folder in (HERE, os.path.join(HERE, "..", "home")):
    if folder not in sys.path:
        sys.path.insert(0, folder)
import letters  # noqa: E402
import pages  # noqa: E402
from ink import oval  # noqa: E402

DARK, PLUM = (0.20, 0.09, 0.13), (0.36, 0.13, 0.26)
ORANGE = (0.985, 0.735, 0.42)


def words(p, x, y, text, size, rng, hand=letters.MORROW, width=4.4):
    """Writes with his own letters. Returns where the line ends."""
    strokes, long = hand.strokes(text, size, rng)
    for s in strokes:
        p.line([(x + a, y + b) for a, b in s], width * rng.uniform(0.9, 1.1), 238, 0.35, passes=1)
    return x + long


def hill(u): return 604 - 74 * math.exp(-((u - 512) / 330) ** 2) + 5 * math.sin(u * 0.021)


def neighbor(p, kind, u, size, rng):
    """One of them from behind, as a blot with a hat, horns or legs."""
    v = hill(u) + 5
    h = 104 * size
    dark = dict(strength=0.95, soft=0.9, edge=0.2, bleed=0.5, mottle=0.12)
    at = lambda *q: [(u + a * h, v - b * h) for a, b in q]     # noqa: E731
    if kind == 0:       # a hat on two legs
        p.wash(at((-.07, 0), (-.02, 0), (-.01, .3), (.03, .3), (.05, 0), (.1, 0), (.12, .62), (-.1, .62)), DARK, **dark)
        p.wash(at((-.38, .66), (0, .60), (.38, .66), (.22, .86), (.02, .98), (-.2, .86)), DARK, **dark)
    elif kind == 1:     # a long neck with horns
        p.wash(at((-.12, 0), (.12, 0), (.08, .5), (.07, .96), (-.06, .96), (-.07, .5)), DARK, **dark)
        p.wash(at((-.11, .9), (.13, .92), (.12, 1.1), (-.1, 1.1)), DARK, **dark)
        p.line(at((-.08, 1.05), (-.17, 1.32)), 5).line(at((.09, 1.05), (.17, 1.3)), 5)
    elif kind == 2:     # knees higher than its head
        p.wash(oval(u, v - .82 * h, .15 * h, .19 * h, 9), DARK, **dark)
        for s in (-1, 1):
            p.line(at((s * .06, .78), (s * .34, .56), (s * .28, 0)), 5.5)
    else:               # a lump with a few thorns
        p.wash(at((-.42, 0), (.42, 0), (.38, .3), (.12, .44), (-.16, .42), (-.38, .26)), DARK, **dark)
        for a in (-.2, 0, .18):
            p.line(at((a, .38), (a - .03, .6)), 4.5)
    p.soak(DARK, 0.97, 0.12)


def sky(p, rng):
    # Gold where it goes down, orange over it, something like pink on top. He used what was in the box.
    p.wash([(64, 96), (300, 74), (960, 90), (972, 250), (700, 292), (60, 262)], (0.86, 0.45, 0.47), 0.62, 9, 0.35, 12)
    p.wash([(58, 210), (520, 188), (972, 220), (968, 430), (500, 452), (60, 420)], (0.97, 0.50, 0.24), 0.72, 11, 0.3, 12)
    p.wash([(56, 372), (500, 350), (970, 380), (972, 640), (56, 640)], (1.0, 0.66, 0.20), 0.75, 10, 0.3, 10)
    p.wash(oval(530, 470, 168, 160, 18), (0.99, 0.42, 0.14), 0.78, 2.4, 0.9, 5, 0.35)
    # The rays, one after the other, each with the ruler that he did not have.
    for i in range(23):
        q = math.radians(-172 + i * 7.45)
        a, b = 186 + 8 * rng.random(), rng.uniform(262, 420)
        p.line([(530 + math.cos(q) * a, 470 + math.sin(q) * a), (530 + math.cos(q) * b, 470 + math.sin(q) * b * 0.92)], 3.4, 190, 2.2)
    p.soak((0.72, 0.22, 0.12), 0.7)
    for x, y, w in ((190, 196, 150), (790, 150, 170), (820, 318, 110), (250, 330, 96)):
        p.wash([(x - w, y + 10), (x - w * 0.5, y - 20), (x + w * 0.2, y - 26), (x + w, y + 4), (x + w * 0.4, y + 22), (x - w * 0.4, y + 24)], PLUM, 0.42, 3, 0.8, 5)
        p.curve([(x - w * 0.9, y + 18), (x - w * 0.3, y + 32), (x + w * 0.3, y + 30), (x + w * 0.9, y + 12)], width=3.4)
    p.soak((0.80, 0.30, 0.10), 0.8)
    # hills far away
    p.wash([(56, 560), (170, 500), (260, 540), (370, 508), (470, 566), (620, 560), (720, 512), (820, 546), (900, 496), (972, 540), (972, 660), (56, 660)], (0.62, 0.22, 0.24), 0.66, 1.6, 0.5, 3)


def crowd(p, rng):
    ground = [(56, hill(56))] + [(u, hill(u)) for u in range(100, 972, 48)] + [(972, hill(972)), (972, 668), (700, 684), (400, 676), (56, 688)]
    p.wash(ground, DARK, 0.93, 1.6, 0.3, 1.2, 0.25)
    kinds = (1, 0, 3, 0, 2, 0, 1, 3)
    for i, u in enumerate((104, 160, 226, 288, 342, 392)):
        neighbor(p, kinds[i], u, rng.uniform(0.86, 1.1), rng)
    for i, u in enumerate((668, 716, 776, 834, 884, 938)):
        neighbor(p, kinds[(i + 3) % 8], u, rng.uniform(0.86, 1.1), rng)
    # a chair, a chair and a chair
    for u, who in ((468, "friend"), (530, "me"), (600, "you")):
        v = hill(u) + 3
        for a, b in (((-22, 0), (20, -42)), ((22, 0), (-20, -42)), ((-22, -40), (24, -40)), ((-24, -40), (-28, -88))):
            p.line([(u + a[0], v + a[1]), (u + b[0], v + b[1])], 4.2)
        big = {"friend": 0.92, "me": 1.12, "you": 0.78}[who]
        k = dict(strength=0.96, soft=0.8, edge=0.2, bleed=0.4, mottle=0.1)
        p.wash(oval(u, v - 40 - 30 * big, 21 * big, 33 * big, 11), DARK, **k)
        top = v - 40 - 62 * big
        if who == "me":
            p.wash(oval(u, top - 14, 17, 21, 10), DARK, **k)
            for s in (-1, 1):
                p.curve([(u + s * 8, top - 28), (u + s * 30, top - 42), (u + s * 39, top - 18), (u + s * 33, top + 12)], width=9)
        elif who == "you":
            p.wash(oval(u, top - 8, 13, 15, 10), DARK, **k)
            p.wash([(u - 30, top - 14), (u + 30, top - 18), (u + 12, top - 25), (u + 9, top - 50), (u + 20, top - 66), (u - 3, top - 54), (u - 12, top - 24)], DARK, **k)
        else:
            p.wash(oval(u, top - 6, 11, 15, 10), DARK, **k)
            p.wash([(u - 34, top - 10), (u + 34, top - 10), (u + 18, top - 28), (u, top - 38), (u - 20, top - 28)], DARK, **k)
        p.soak(DARK, 0.97, 0.12)


def machine(p, x, y, rng):
    """From memory. It had fallen over by then."""
    for a, b in (((-92, 0), (-20, -206)), ((60, 0), (4, -210)), ((-56, 0), (6, -204)), ((96, 2), (22, -206)), ((-66, -84), (68, -88))):
        p.line([(x + a[0], y + a[1]), (x + b[0], y + b[1])], 4.2, passes=2)
    for cx, cy, r, n in ((-44, -72, 42, 11), (50, -46, 28, 9), (-88, -28, 22, 8)):
        teeth = []
        for i in range(n * 4):
            q = math.tau * i / (n * 4)
            rr = r * (1.16 if i % 4 < 2 else 0.98)
            teeth.append((x + cx + math.cos(q) * rr, y + cy + math.sin(q) * rr))
        p.line([*teeth, teeth[0]], 3.2, wobble=0.9)
        p.line([*oval(x + cx, y + cy, r * 0.24, r * 0.24, 10), (x + cx + r * 0.24, y + cy)], 3)
    way = np.array([math.cos(-0.62), math.sin(-0.62)])
    side = np.array([-way[1], way[0]])
    o = np.array([x + 2, y - 126])
    p.line([tuple(o + way * a + side * b) for a, b in ((-56, -13), (52, -19), (52, 19), (-56, 13), (-56, -13))], 3.8, passes=2)
    p.line([tuple(o + way * 58 + side * b) for b in (-25, 25)], 4)
    for i in range(4):
        u = x - 30 + i * 22
        p.line([(u, y - 206), (u, y - 184)], 2)
        p.line([(u, y - 184), (u + 7, y - 172), (u, y - 154), (u - 7, y - 172), (u, y - 184)], 2.8)
    p.line([*oval(x + 6, y - 240, 27, 27, 14), (x + 33, y - 240)], 3.6)
    p.line([(x + 6, y - 212), (x + 8, y - 206)], 4)
    p.line([(x - 132, y + 2), (x + 130, y + 5)], 3.6)
    p.soak(DARK, 0.92)
    words(p, x + 72, y - 226, "it went", 23, rng, width=3)
    words(p, x + 84, y - 190, "like this", 23, rng, width=3)
    p.arrow((x + 96, y - 178), (x + 70, y - 160), 8, DARK, 2.6)
    words(p, x - 106, y + 42, "(before it went like that)", 19, rng, width=2.6)
    p.soak(DARK, 0.9)


def rock(p, x, y, rng):
    q = [(x - 62, y), (x - 54, y - 40), (x - 18, y - 62), (x + 34, y - 52), (x + 60, y - 4), (x - 62, y)]
    p.line(q, 4.2, passes=2)
    p.hatch([(x + 4, y - 4), (x + 30, y - 46), (x + 56, y - 4)], -52, 8, 2.2, 170)
    p.soak(DARK, 0.9)
    words(p, x + 78, y - 8, "no news.", 22, rng, width=3)
    p.soak(DARK, 0.9)


def draw():
    rng = np.random.default_rng(40000)
    p = pages.page(50, False, ORANGE)
    sky(p, rng)
    crowd(p, rng)
    words(p, 92, 804, "Apparently, this happens", 49, rng, width=5.6)
    words(p, 92, 892, "every day somewhere.", 49, rng, width=5.6)
    p.soak(DARK, 0.97, 0.15)
    machine(p, 734, 1226, rng)
    end = words(p, 118, 1034, "Morrow", 66, rng, width=6.4)
    p.curve([(112, 1056), (220, 1064), (end + 30, 1046), (end + 6, 1068), (150, 1078)], width=4.2)
    p.soak(DARK, 0.97, 0.15)
    rock(p, 176, 1226, rng)
    p.ring(884, 1010, 58, (0.62, 0.34, 0.18), 0.4)      # his mug stood here while he thought about it
    return pages.done(p, bare=True)


def main():
    out = os.path.join(pages.ROOT, "SourceArt", "Journal", "contributions")
    os.makedirs(out, exist_ok=True)
    draw().save(os.path.join(out, "T_PageMorrow.png"), optimize=True)


if __name__ == "__main__":
    main()
