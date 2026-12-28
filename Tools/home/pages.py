"""Writes and paints the field journal.   python Tools/home/pages.py

Every page is one cell of the picture sheets T_JournalA and T_JournalB, four across and three down. A page that changes
during the game has a cell for each state. What a mushroom's pages say comes from SourceArt/Journal/species.json.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import places  # noqa: E402
import sketch  # noqa: E402
from ink import BROWN, GRAPHITE, INK, Paper, noise, oval, smooth  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(ROOT, "SourceArt", "Textures")
W, H, ACROSS, DOWN = 1024, 1365, 4, 3
RED = (0.66, 0.24, 0.2)
SPAN = 7900.0       # half of the forest that the map covers from left to right
SPECIES = json.load(open(os.path.join(ROOT, "SourceArt", "Journal", "species.json")))


def page(seed, left):
    p = Paper(W, H, seed)
    p.seed, p.left = seed, left
    return p


def done(p):
    r = np.random.default_rng(p.seed + 900)
    sketch.stain(p, r, 3, 9)
    p.edges(left=p.left, right=not p.left, seed=p.seed)
    return p.image()


def tape(p, x, y, w=90, h=30, a=0.0):
    c, s = math.cos(a), math.sin(a)
    q = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    return p.wash(q, (0.86, 0.76, 0.52), 0.65, 0.8, 0.2, 0.6, 0.2)


# ---------------------------------------------------------------- the map


def at(x, y, w, h):
    k = w / (2 * SPAN)
    return x * k + w / 2, y * k + h / 2 - 0.02 * h


def forest_map(w, h, old=False):
    """The whole forest. old: the unfinished one on the desk."""
    p = Paper(w, h, 31, (0.915, 0.86, 0.745))
    s = w / 2048
    T = lambda q: [at(a, b, w, h) for a, b in q]        # noqa: E731
    r = np.random.default_rng(4)
    # The creek.
    xs = np.linspace(-SPAN - 300, SPAN + 300, 70)
    bank = [T([(x, places.creek(x) + d) for x in xs]) for d in (-190, 190)]
    p.wash(bank[0] + bank[1][::-1], (0.42, 0.58, 0.62), 0.6, 2.4 * s, 0.5, 1.4 * s)
    for b in bank:
        p.curve(b, width=2.4 * s, wobble=1.4 * s)
    for k in range(26):
        x = r.uniform(-SPAN, SPAN)
        p.line(T([(x, places.creek(x) + r.uniform(-90, 90)), (x + 330, places.creek(x + 330) + r.uniform(-90, 90))]), 1.4 * s, 150)
    p.soak((0.2, 0.3, 0.36), 0.9)
    # Trails, dotted by many feet.
    for line in [*places.TRAILS, places.DOOR_TRAIL]:
        q = smooth(T(line), n=30)
        run = 0.0
        for a, b in zip(q, q[1:]):
            run += math.dist(a, b)
            if run > 17 * s:
                run = 0.0
                d = math.dist(a, b) or 1
                u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
                p.line([a, (a[0] + u[0] * 9 * s, a[1] + u[1] * 9 * s)], 3.4 * s, 225, 0.4)
    p.soak(BROWN, 0.95)
    # Trees as small marks, thicker where the wood is thick.
    taken = [q for line in [*places.TRAILS, places.DOOR_TRAIL] for q in smooth(T(line), n=12)] + bank[0] + bank[1] + T([m[1] for m in places.LANDMARKS] * 3)
    taken = np.array(taken)
    count = 0
    for _ in range(1500):
        x, y = r.uniform(20, w - 20), r.uniform(20, h - 20)
        if np.hypot(*(taken - (x, y)).T).min() < 42 * s or count > (150 if old else 300):
            continue
        near = np.array(T([m[1] for m in places.LANDMARKS])) - (x, y)
        u, v = x / s, y / s
        if ((np.abs(near[:, 0]) < 150 * s) & (np.abs(near[:, 1] + 24 * s) < 112 * s)).any() or (u < 880 and v < 205) or (u > 1830 and v < 260) or (u > 1390 and v > 1230) or (abs(u - 1024) < 26):
            continue
        taken = np.vstack([taken, (x, y)])
        count += 1
        z = r.uniform(0.8, 1.25) * s
        if r.random() < 0.45:
            p.line([(x, y + 9 * z), (x, y + 2 * z)], 2 * s)
            for i in range(3):
                p.line([(x - (9 - i * 2) * z, y + (3 - i * 8) * z), (x, y - (6 + i * 8) * z), (x + (9 - i * 2) * z, y + (3 - i * 8) * z)], 1.8 * s, 210)
        else:
            p.line([(x, y + 12 * z), (x, y)], 2.2 * s)
            q = oval(x, y - 8 * z, 11 * z, 9 * z, 8, rng=r, rough=0.12)
            p.curve(q + [q[0]], width=1.8 * s, value=205)
    p.soak(GRAPHITE, 0.85)
    for name, (x, y), _ in places.LANDMARKS:
        u, v = at(x, y, w, h)
        if old and name not in ("Home", "The fork", "Log bridge", "The bend"):
            continue
        landmark(p, name, u, v, s)
    # North, and how far a walk is.
    u, v = w * 0.925, h * 0.13
    p.line([(u, v + 60 * s), (u, v - 60 * s)], 3 * s)
    p.line([(u - 14 * s, v - 34 * s), (u, v - 62 * s), (u + 14 * s, v - 34 * s)], 3 * s)
    p.line([(u - 36 * s, v), (u + 36 * s, v)], 2 * s)
    p.soak(INK, 0.95)
    p.write(u - 12 * s, v - 112 * s, "N", 46 * s, "head", INK)
    if not old:
        p.write(w * 0.045, h * 0.045, "The woods around the house", 74 * s, "head", INK)
        p.write(w * 0.047, h * 0.105, "(as far as I have walked)", 34 * s, "body", GRAPHITE)
        p.write(w * 0.7, h * 0.92, "one thumb is a hundred steps, more or less", 32 * s, "body", GRAPHITE)
    return p.image()


def landmark(p, name, x, y, s):
    z = s * 1.35
    q = lambda pts: [(x + a * z, y + b * z) for a, b in pts]        # noqa: E731
    g = dict(width=2.6 * s, wobble=0.9 * s)
    word, dx, dy = name, 0, 46
    if name == "Home":
        p.wash(q([(-26, -10), (0, -32), (26, -10), (20, 20), (-20, 20)]), (0.62, 0.4, 0.26), 0.6, 1.4, 0.4, 0.8)
        p.line(q([(-20, -12), (-20, 20), (20, 20), (20, -12)]), **g)
        p.line(q([(-30, -8), (0, -34), (30, -8)]), **g)
        p.line(q([(-5, 20), (-5, 3), (6, 3), (6, 20)]), **g)
        p.line(q([(12, -26), (12, -38), (18, -38), (18, -20)]), **g)
        p.curve(q([(15, -42), (20, -52), (12, -60), (20, -72)]), width=2 * s)
        word, dy = "home", 26
    elif name == "The fork":
        p.line(q([(0, 16), (0, -26)]), **g)
        p.line(q([(-2, -24), (24, -20), (30, -15), (24, -10), (-2, -13), (-2, -24)]), **g)
        word, dx, dy = "the fork", 26, 6
    elif name == "Log bridge":
        for d in (-7, 7):
            p.line(q([(d - 4, -34), (d + 4, 34)]), **g)
        p.hatch(q([(-10, -30), (4, -30), (12, 30), (-2, 30)]), 0, 9 * s, 1.6 * s)
        word, dx, dy = "bridge\n(don't look down)", 34, -8
    elif name == "Fallen tree":
        p.wash(q([(-46, 10), (38, -26), (44, -14), (-40, 24)]), (0.5, 0.38, 0.26), 0.6, 1.4, 0.4, 0.8)
        p.line(q([(-46, 10), (38, -26), (44, -14), (-40, 24), (-46, 10)]), **g)
        for a in ((-58, 0), (-62, 16), (-54, 32), (-46, 36)):
            p.line(q([(-43, 17), a]), 2.2 * s)
        p.line(q([(6, -12), (14, -34), (24, -40)]), 2.2 * s)
        word, dx, dy = "fallen tree", -74, -58
    elif name == "The old oak":
        c = q(oval(0, -26, 36, 27, 11, rng=np.random.default_rng(3), rough=0.1))
        p.wash(c, (0.46, 0.55, 0.28), 0.6, 1.4, 0.5, 1)
        p.curve(c + [c[0]], width=2.6 * s)
        p.line(q([(-7, 22), (-5, -4)]), **g)
        p.line(q([(9, 22), (6, -4)]), **g)
        word, dy = "the old oak", 28
    elif name == "The gate":
        p.curve(q([(-26, 24), (-22, -8), (-2, -34)]), width=3.2 * s)
        p.curve(q([(26, 24), (20, -10), (-4, -36)]), width=3.2 * s)
        for a, b in (((-22, -6), (-38, -20)), ((21, -8), (36, -26)), ((-10, -26), (-20, -42))):
            p.line(q([a, b]), 2 * s)
        word, dy = "the gate", 28
    elif name == "Split stone":
        a = q([(-34, 16), (-32, -12), (-12, -26), (-4, -4), (-8, 16)])
        b = q([(4, 18), (6, -12), (20, -28), (36, -8), (34, 16)])
        for c in (a, b):
            p.wash(c, (0.5, 0.5, 0.5), 0.5, 1.4, 0.4, 0.8)
            p.line(c + [c[0]], **g)
        word, dy = "split stone", 24
    elif name == "Stacked stones":
        for yy, r in ((14, 26), (-6, 19), (-21, 12), (-32, 7)):
            c = q(oval(0, yy, r, 9, 9, rng=np.random.default_rng(int(r)), rough=0.08))
            p.wash(c, (0.52, 0.52, 0.5), 0.5, 1.2, 0.4, 0.5)
            p.curve(c + [c[0]], width=2.4 * s)
        word, dy = "stacked stones\n(who?)", 30
    elif name == "The bend":
        for k in range(5):
            p.line(q([(-20 + k * 8, 16), (-22 + k * 9, -10 - k % 2 * 8)]), 2 * s)
        p.line(q([(-30, 18), (24, 18)]), 1.8 * s)
        word, dx, dy = "good for thinking", 0, 30
    p.soak(INK, 0.95)
    p.write(x + dx * z, y + dy * z, word, 33 * s, "body", INK, anchor="ma" if dx == 0 else "la", leading=1.0)


def map_masks():
    """T_JournalMap: which landmark a spot of the map belongs to (red), and how far out it lies (green, blue: always there)."""
    w, h = 1024, 682
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    pts = np.array([at(*m[1], w, h) for m in places.LANDMARKS])
    r = np.random.default_rng(8)
    wob = 34 * (noise(h, w, 60, r, 3) - 0.5)
    d = np.stack([np.hypot(xx - x, (yy - y) * 1.05) for x, y in pts]) + wob
    who = d.argmin(0)
    out = np.zeros((h, w, 3), np.uint8)
    out[:, :, 0] = who * 16 + 8
    out[:, :, 1] = np.clip(d.min(0) / 260 * 255, 0, 255)
    title = ((yy < h * 0.145) & (xx < w * 0.46)) | ((xx > w * 0.89) & (yy < h * 0.23)) | ((yy > h * 0.905) & (xx > w * 0.68))
    out[:, :, 2] = title * 255
    return Image.fromarray(out)


# ---------------------------------------------------------------- pictures made from the game's own view


def as_sketch(path, w, h, seed, tone=0.8, lines=1.0):
    """A picture of the game, drawn again: washes from its colours, pencil from its edges."""
    from scipy import ndimage
    im = Image.open(path).convert("RGB")
    k = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * k) + 1, int(im.height * k) + 1), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    im = im.crop((x, y, x + w, y + h))
    a = np.asarray(im, float) / 255
    p = Paper(w, h, seed)
    r = np.random.default_rng(seed)
    grey = a @ (0.3, 0.59, 0.11)
    soft = np.asarray(im.filter(ImageFilter.ModeFilter(13)).filter(ImageFilter.GaussianBlur(3)), float) / 255
    wob = np.stack([noise(h, w, 50, r) - 0.5, noise(h, w, 50, r) - 0.5]) * 14
    yy, xx = np.mgrid[0:h, 0:w]
    soft = np.stack([ndimage.map_coordinates(soft[:, :, c], [yy + wob[0], xx + wob[1]], order=1, mode="nearest") for c in range(3)], 2)
    soft = 1 - (1 - np.clip(soft * 1.25 + 0.12, 0, 1)) * tone * (0.75 + 0.5 * noise(h, w, 80, r))[:, :, None]
    e = np.hypot(ndimage.sobel(ndimage.gaussian_filter(grey, 1.1), 0), ndimage.sobel(ndimage.gaussian_filter(grey, 1.1), 1))
    e = np.clip(e * 3.4 - 0.25, 0, 1) * lines
    ang = (xx + yy * 1.1 + 6 * noise(h, w, 30, r)) % 7 < 1.8
    dark = np.clip(0.42 - ndimage.gaussian_filter(grey, 2), 0, 0.4) * 1.8 * ang
    far = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) + 60 * (noise(h, w, 70, r, 3) - 0.5)
    fade = np.clip(far / 26, 0, 1)
    p.a *= 1 - (1 - soft) * fade[:, :, None]
    m = (np.clip(e + dark, 0, 1) * fade * (0.65 + 0.7 * p.grain))[:, :, None]
    p.a *= 1 - np.clip(m, 0, 1) * (1 - np.array(GRAPHITE))
    return p


def lay(p, q, x, y):
    """Puts one drawing onto the paper of another."""
    base = np.array((0.925, 0.875, 0.765))
    p.a[y:y + q.h, x:x + q.w] *= np.clip(q.a / base, 0, 1.0)


# ---------------------------------------------------------------- pages


def first_left():
    p = page(1, True)
    p.wash([(-90, -90), (W + 90, -90), (W + 90, H + 90), (-90, H + 90), (-90, 600)], (0.52, 0.44, 0.34), 0.34, 5, 0.3, 6)
    for i in range(12):         # marbled endpaper
        y = 120 + i * 104
        p.curve([(80, y), (250, y + 40 * math.sin(i)), (480, y - 30), (700, y + 44 * math.cos(i * 1.3)), (944, y - 10)], width=3, value=110)
    p.soak((0.42, 0.3, 0.22), 0.7)
    label = Paper(560, 360, 5, (0.95, 0.91, 0.82))
    label.line([(26, 26), (534, 24), (536, 334), (24, 336), (26, 26)], 3)
    label.line([(36, 36), (524, 34), (526, 324), (34, 326), (36, 36)], 1.4, 160)
    label.soak(BROWN, 0.9)
    label.write(280, 78, "Field notes", 108, "head", INK, anchor="ma")
    label.write(280, 204, "walks, weather, whatever\nis growing out there", 34, "body", GRAPHITE, anchor="ma")
    label.edges(seed=2)
    p.paste(label.image(), 512, 520, 1.6)
    p.ring(742, 1010, 118)
    p.write(214, 1150, "if found: please do not read.\nor read it and bring it back.", 36, "body", INK)
    return done(p)


def first_right():
    p = page(2, False)
    p.write(120, 110, "Thursday, August 14", 92, "head", INK)
    p.line([(118, 206), (640, 200)], 2)
    p.soak(INK, 0.8)
    y = p.write(122, 268, "Another quiet morning.", 50, "body", INK)
    y = p.write(122, y + 34, "The rain finally stopped sometime last night. Should be a good day to take a walk and see what's growing out there.", 50, "body", INK, width=790)
    y = p.write(122, y + 34, "Something knocked over the bins again.", 50, "body", INK, width=790)
    p.write(122, y + 34, "Probably that damn raccoon.", 50, "body", INK, width=790)
    sketch.raccoon(p, 660, 1212, 1.28)
    return done(p)


def after_left(kind):
    """What she wrote down after the first find. kind: documented, eaten, left."""
    p = page(3 + kind, True)
    p.write(120, 110, "Later, same day", 84, "head", INK)
    text = [("Walked out past the bridge as far as the big fallen tree. It must have come down in the spring storms, the roots still have earth on them.\n\n"
             "Something was growing in front of it that I can't find in any of the books. Drew it from three sides. My knees are wet.\n\nI left it standing. It looked settled."),
            ("Walked out past the bridge as far as the big fallen tree.\n\nThere was a mushroom I had never seen before and I ate it.\n\n"
             "I have read enough books to know that this is how the chapter about the careless person starts."),
            ("Walked out past the bridge as far as the big fallen tree. Something odd was growing there, green like a lamp behind a leaf.\n\n"
             "I looked at it for a while and then I went on. Not everything has to be picked up.\n\nI keep thinking about it, though.")][kind]
    p.write(122, 236, text, 46, "body", INK, width=790)
    if kind == 0:
        p.write(122, 1160, "To do: dry the boots.", 40, "body", GRAPHITE)
    elif kind == 1:
        p.write(122, 1130, "It tasted like rain and pennies.", 46, "body", INK)
        p.cross_out(122, 700, 1156)
        p.write(122, 1196, "It tasted green.", 46, "body", INK)
    else:
        p.write(122, 1160, "It will still be there tomorrow. Probably.", 40, "body", GRAPHITE)
    return done(p)


def after_right():
    p = page(6, False)
    for d in ("walk.jpg",):
        f = os.path.join(HERE, "pictures", d)
        if os.path.exists(f):
            lay(p, as_sketch(f, 800, 560, 61, 0.62), 112, 110)
    p.write(150, 690, "the fallen tree, from the trail", 38, "body", GRAPHITE)
    sketch.fern(p, 270, 1190, 1.9, 0.12, (0.42, 0.46, 0.22), pencil=False)
    tape(p, 285, 1120, 120, 34, 0.1)
    p.write(480, 820, "from the edge of the trail.\nIt smells of pepper when\nyou press it.", 38, "body", INK)
    p.arrow((470, 880), (360, 930), 20)
    sketch.acorn(p, 640, 1130, 2.0, 0.5)
    sketch.acorn(p, 740, 1170, 1.7, -0.3)
    p.write(560, 1210, "(pocket contents)", 34, "body", GRAPHITE)
    return done(p)


def specimens_left():
    p = page(8, True)
    p.write(120, 120, "Specimens", 128, "head", INK)
    p.line([(120, 262), (560, 254)], 3)
    p.soak((0.35, 0.45, 0.25), 0.9)
    p.write(122, 310, "Things that grow here and that I could not find a name for in somebody else's book.", 46, "body", INK, width=760)
    p.write(122, 560, "How to do it properly:", 46, "body", GRAPHITE)
    p.write(150, 630, "- look before touching\n- draw before picking\n- write down where", 44, "body", INK)
    p.write(150, 800, "- wash hands", 44, "body", INK)
    p.arrow((420, 826), (520, 800), -14)
    p.write(530, 768, "!!", 60, "head", RED)
    p.wash(oval(690, 1080, 170, 120, 14), (0.7, 0.6, 0.42), 0.22, 14, 0.4, 6)
    sketch.feather(p, 560, 1190, 1.35, 0.9)
    return done(p)


def specimens_right():
    p = page(9, False)
    sketch.oak_leaf(p, 360, 640, 2.7, -0.35, (0.6, 0.44, 0.2))
    sketch.oak_leaf(p, 620, 760, 2.2, 0.5, (0.5, 0.5, 0.26))
    tape(p, 372, 520, 130, 36, 0.3)
    tape(p, 610, 640, 130, 36, -0.4)
    p.write(200, 860, "Oak. Everybody knows oak. Pressed it anyway.", 44, "body", INK, width=700)
    p.write(200, 1080, "Leave some room.", 60, "head", GRAPHITE)
    return done(p)


def species_left(s):
    p = page(20, True)
    p.write(92, 66, "No. %d" % s["number"], 58, "head", RED)
    p.write(770, 74, s["date"], 34, "body", GRAPHITE)
    p.write(92, 122, s["name"], 112, "head", INK)
    p.write(96, 240, s["science"], 42, "quick", GRAPHITE)
    p.wash(oval(420, 640, 260, 280, 16), (0.76, 0.74, 0.5), 0.3, 26, 0.2, 10)
    spots = sketch.lantern(p, 400, 836, 2.2, 0.03)
    p.arrow((676, 420), (spots[3][0] + 16, spots[3][1]), 16)
    p.write(684, 380, s["marks"][0], 34, "body", INK, width=262)
    p.arrow((700, 628), (452, 606), -18)
    p.write(706, 600, s["marks"][1], 34, "body", INK, width=250)
    p.arrow((676, 800), (426, 820), 12)
    p.write(684, 776, s["marks"][2], 34, "body", INK, width=260)
    sketch.lantern(p, 158, 838, 0.62, -0.2, detail=False)
    p.write(84, 846, "young", 28, "body", GRAPHITE)
    sketch.lantern(p, 800, 1310, 1.0, 0.05, color=False, sliced=True)
    p.write(850, 1196, "cut in\nhalf:\nhollow", 30, "body", GRAPHITE)
    y = 910
    for label, text in (("Found:", s["found"]), ("Grows:", s["habitat"]), ("Looks:", s["traits"])):
        p.write(92, y, label, 46, "head", BROWN)
        y = p.write(206, y + 2, text, 35, "body", INK, width=470) + 16
    return done(p)


def species_right(s, state):
    """state 0: only seen. 1: eaten, not understood. 2: the dimension is behind her."""
    p = page(23 + state, False)
    if state == 0:
        p.write(110, 110, "What does it do?", 84, "head", GRAPHITE)
        p.write(112, 250, "No idea. Nothing in the books.", 44, "body", INK)
        p.write(112, 330, "Does it always face away from the sun?\nWhy only there?\nWhy is nothing eating it?", 44, "body", INK)
        p.line([(112, 700), (900, 694)], 1.6, 120)
        p.soak(GRAPHITE, 0.6)
        p.write(112, 720, "(leave this half empty for now)", 38, "body", GRAPHITE)
        p.ring(690, 1080, 112, strength=0.3)
        return done(p)
    if state == 1:
        p.write(110, 110, "I ate it.", 104, "head", INK)
        p.write(112, 270, "The trees began to breathe about four seconds in. I counted. Then the shadows went for a walk without their owners.", 46, "body", INK, width=790)
        p.write(112, 540, "I don't think I was ill.\nI don't think I was asleep.", 46, "body", INK)
        p.write(112, 690, "I will write the rest down when I have understood it", 46, "body", INK, width=790)
        p.cross_out(112, 420, 772)
        p.write(112, 810, "when I am done with it. Or it with me.", 46, "body", INK, width=790)
        for k in range(7):      # trees that will not hold still
            x = 190 + k * 104
            pts = [(x + 26 * math.sin(v * 0.05 + k) * (v / 160), 1240 - v) for v in range(0, 190, 12)]
            p.curve(pts, width=4)
            p.curve([(a + 14, b) for a, b in pts], width=2, value=130)
        p.soak(GRAPHITE, 0.9)
        return done(p)
    p.write(92, 70, s["dimension"], 92, "head", (0.5, 0.16, 0.3))
    f = os.path.join(HERE, "pictures", s["picture"])
    if os.path.exists(f):
        lay(p, as_sketch(f, 840, 400, 77, 0.95), 92, 186)
    y = 606
    for label, text in (("The law there:", s["law"]), ("Who lives there:", s["inhabitants"]), ("What happened:", s["events"]), ("What I did:", s["decision"])):
        p.write(92, y, label, 44, "head", (0.5, 0.16, 0.3))
        y = p.write(108, y + 42, text, 34, "body", INK, width=820, leading=1.1) + 8
    y = p.write(92, y + 6, s["reflection"], 36, "quick", GRAPHITE, width=840, leading=1.25)
    p.write(92, min(y + 10, 1236), s["questions"], 34, "body", RED, width=840)
    return done(p)


def elsewhere_left(state):
    p = page(30 + state, True)
    p.write(120, 120, "Elsewhere", 128, "head", (0.42, 0.14, 0.3))
    p.line([(120, 262), (520, 254)], 3)
    p.soak((0.42, 0.14, 0.3), 0.9)
    p.write(122, 310, "I need a separate part for this. It does not belong with the weather.", 46, "body", INK, width=770)
    if state == 0:
        p.write(122, 560, "1.  behind the green one, by the fallen tree", 44, "body", INK, width=770)
        p.write(180, 680, "(not finished)", 40, "body", GRAPHITE)
    else:
        p.write(122, 560, "1.  The Unfastened Wood", 60, "head", (0.42, 0.14, 0.3))
        p.write(180, 650, "Shape is a habit there, not a rule. I came back with something. It is on the shelf.", 42, "body", INK, width=720)
    for k in range(3):
        q = oval(620, 1050, 90 + k * 46, 60 + k * 34, 14, 0.4 * k, np.random.default_rng(k), 0.07)
        p.curve(q + [q[0]], width=2.4, value=180 - 30 * k)
    p.soak((0.42, 0.14, 0.3), 0.8)
    return done(p)


def elsewhere_right():
    p = page(33, False)
    p.write(120, 150, "What I know so far:", 72, "head", GRAPHITE)
    p.write(122, 270, "- it begins with the light\n- the ground is polite about it\n- my hands stay my hands\n- the house stays the house", 46, "body", INK, leading=1.4)
    p.arrow((640, 520), (760, 640), 24)
    p.write(520, 660, "I looked back at it on purpose.\nIt was the only thing that\nhad not moved.", 42, "body", INK)
    x, y = 300, 1060
    for dx, dy, r in ((0, 0, 1.0), (18, -6, 0.5)):
        p.line([(x - 110 + dx, y + 80 + dy), (x - 110 + dx, y - 30 + dy), (x + 110 + dx, y - 30 + dy), (x + 110 + dx, y + 80 + dy)], 3, int(230 * r))
        p.line([(x - 140 + dx, y - 20 + dy), (x + dx, y - 120 + dy), (x + 140 + dx, y - 20 + dy)], 3, int(230 * r))
    p.line([(x - 22, y + 80), (x - 22, y + 14), (x + 24, y + 14), (x + 24, y + 80)], 3)
    p.soak(GRAPHITE, 0.95)
    return done(p)


def thoughts_left():
    p = page(35, True)
    p.write(120, 120, "Reflections", 128, "head", INK)
    p.line([(120, 262), (600, 254)], 3)
    p.soak((0.3, 0.38, 0.45), 0.9)
    p.write(122, 320, "The kettle takes as long as it takes. I have checked.", 48, "body", INK, width=760)
    p.write(122, 520, "If nobody hears me talking to the stove, is it still talking, or is it already thinking?", 48, "body", INK, width=760)
    p.write(122, 780, "I moved here to be alone with my thoughts.", 48, "body", INK, width=760)
    p.write(122, 910, "They brought luggage.", 48, "body", INK)
    p.wash(oval(700, 1130, 120, 40, 12), (0.42, 0.5, 0.56), 0.3, 6, 0.4, 4)
    p.curve([(640, 1128), (622, 1090), (640, 1050), (700, 1034), (760, 1050), (778, 1090), (760, 1128)], width=2.6)     # the kettle
    p.line([(636, 1128), (764, 1128)], 2.6)
    p.curve([(774, 1086), (806, 1066), (816, 1034)], width=2.6)
    p.curve([(768, 1110), (806, 1090), (830, 1040)], width=2.6)
    p.curve([(648, 1046), (650, 990), (700, 974), (750, 990), (752, 1046)], width=2.6)
    p.line([(690, 1034), (694, 1022), (706, 1022), (710, 1034)], 2.4)
    p.curve([(828, 1016), (840, 990), (826, 966), (842, 936)], width=1.8, value=150)
    p.soak(GRAPHITE, 0.9)
    return done(p)


def thoughts_right(kind):
    p = page(36 + kind, False)
    if kind == 0:
        p.write(120, 150, "(nothing today)", 46, "body", GRAPHITE)
        return done(p)
    text = ["", ("To name a thing is to put a small fence around it. I drew it very carefully and now I am fairly sure I know what it looks like, and nothing else about it.\n\nIt did not seem to mind."),
            ("I keep asking what I was thinking.\n\nI think I wanted to know whether the world is the way it is because it has to be, or because nobody has tried the other thing."),
            ("I walked past something today that might have changed everything, and had soup.\n\nIt was good soup. I am trying to work out whether that makes it better or worse.")][kind]
    p.write(120, 140, "On the green one", 80, "head", INK)
    p.write(122, 270, text, 48, "body", INK, width=780, leading=1.24)
    q = {1: "What is the fence for, then?", 2: "Would I have been the same person if I had been less hungry?", 3: "Is it still a choice if I can go back tomorrow?"}[kind]
    p.write(122, 1080, q, 60, "head", (0.3, 0.38, 0.45), width=790)
    return done(p)


def all_pages():
    """name of a page or of one state of it -> how it is made. The order is the order on the sheets."""
    s = SPECIES[0]
    whole = []

    def half(k):
        if not whole:
            whole.append(forest_map(W * 2, H))
        p = Paper(W, H, 12 + k, plain=True)
        p.a = np.asarray(whole[0].crop((k * W, 0, k * W + W, H)), float) / 255
        p.edges(left=k == 0, right=k == 1, seed=12 + k)
        return p.image()
    return {
        "first_left": first_left, "first_right": first_right,
        "after_left_1": lambda: after_left(0), "after_left_2": lambda: after_left(1), "after_left_3": lambda: after_left(2), "after_right": after_right,
        "map_left": lambda: half(0), "map_right": lambda: half(1),
        "specimens_left": specimens_left, "specimens_right": specimens_right, "species1_left": lambda: species_left(s),
        "species1_right_0": lambda: species_right(s, 0), "species1_right_1": lambda: species_right(s, 1), "species1_right_2": lambda: species_right(s, 2),
        "elsewhere_left_0": lambda: elsewhere_left(0), "elsewhere_left_1": lambda: elsewhere_left(1), "elsewhere_right": elsewhere_right,
        "thoughts_left": thoughts_left, "thoughts_right_0": lambda: thoughts_right(0), "thoughts_right_1": lambda: thoughts_right(1), "thoughts_right_2": lambda: thoughts_right(2), "thoughts_right_3": lambda: thoughts_right(3),
    }


def main():
    made = all_pages()
    names, per = list(made), ACROSS * DOWN
    for k, sheet in enumerate("AB"):
        im = Image.new("RGB", (W * ACROSS, H * DOWN + 1), (200, 185, 150))
        for i, n in enumerate(names[k * per:(k + 1) * per]):
            im.paste(made[n](), (i % ACROSS * W, i // ACROSS * H))
        im.save(os.path.join(OUT, "T_Journal%s.jpg" % sheet), quality=86, optimize=True)
    map_masks().save(os.path.join(OUT, "T_JournalMap.png"), optimize=True)
    with open(os.path.join(ROOT, "SourceArt", "Journal", "pages.json"), "w") as f:
        json.dump({"cells": {n: i for i, n in enumerate(names)}, "across": ACROSS, "down": DOWN}, f, indent=1)


if __name__ == "__main__":
    main()
