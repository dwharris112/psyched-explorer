"""Writes and paints the field journal.   python Tools/home/pages.py

The maps are painted by maps.py. Every page is one cell of the picture sheets T_JournalA and T_JournalB, four across and three down. A page that changes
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
import sketch  # noqa: E402
import maps  # noqa: E402
from ink import BROWN, GRAPHITE, INK, Paper, noise, oval  # noqa: E402
from maps import PURPLE, VIOLET  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(ROOT, "SourceArt", "Textures")
W, H, ACROSS, DOWN = 1024, 1365, 4, 3
RED = (0.66, 0.24, 0.2)
SPECIES = json.load(open(os.path.join(ROOT, "SourceArt", "Journal", "species.json")))


AFTERNOON = maps.worlds()[1]


def page(seed, left, color=maps.CREAM):
    p = Paper(W, H, seed, color)
    p.seed, p.left, p.color = seed, left, color
    return p


def done(p, bare=False):
    if not bare:
        maps.frame(p, VIOLET if p.color == PURPLE else GRAPHITE, 38)
    r = np.random.default_rng(p.seed + 900)
    sketch.stain(p, r, 3, 9)
    p.edges(left=p.left, right=not p.left, seed=p.seed)
    return p.image()


def dog_ear(p, size=92):
    """A corner that has been folded over, at the bottom away from the fold of the book."""
    x = 0 if p.left else p.w
    k = 1 if p.left else -1
    yy, xx = np.mgrid[0:p.h, 0:p.w].astype(float)
    away = (xx if p.left else p.w - 1 - xx) + (p.h - 1 - yy)
    p.a[away < size] = np.array((0.66, 0.6, 0.5))
    flap = (away >= size) & ((xx if p.left else p.w - 1 - xx) < size) & ((p.h - 1 - yy) < size)
    p.a[flap] *= 0.93
    p.line([(x, p.h - size), (x + k * size, p.h)], 2.2, 190)
    p.line([(x, p.h - size), (x + k * size, p.h - size), (x + k * size, p.h)], 2.0, 150)
    return p.soak(BROWN, 0.7)


def tape(p, x, y, w=90, h=30, a=0.0):
    c, s = math.cos(a), math.sin(a)
    q = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    return p.wash(q, (0.86, 0.76, 0.52), 0.65, 0.8, 0.2, 0.6, 0.2)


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
    return done(p, bare=True)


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
        p.write(112, 890, "So far I am calling it:", 46, "body", INK)
        p.write(112, 940, s["dimension"], 84, "head", (0.42, 0.18, 0.48))
        for k in range(7):      # trees that will not hold still
            x = 190 + k * 104
            pts = [(x + 26 * math.sin(v * 0.05 + k) * (v / 160), 1262 - v) for v in range(0, 170, 12)]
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


def discoveries_left():
    p = page(30, True)
    p.write(120, 120, "Discoveries", 128, "head", (0.42, 0.14, 0.3))
    p.line([(120, 262), (600, 254)], 3)
    p.soak((0.42, 0.14, 0.3), 0.9)
    p.write(122, 310, "What I would not have found on my own. Things people gave me, told me, or left lying around on purpose.", 46, "body", INK, width=770)
    p.write(122, 620, "House rule: whoever wants to write in here may write in here.", 46, "body", INK, width=770)
    p.write(122, 790, "Bring your own pencil, though.", 46, "body", GRAPHITE)
    for k in range(3):
        q = oval(620, 1090, 90 + k * 46, 60 + k * 34, 14, 0.4 * k, np.random.default_rng(k), 0.07)
        p.curve(q + [q[0]], width=2.4, value=180 - 30 * k)
    p.soak((0.42, 0.14, 0.3), 0.8)
    dog_ear(p)
    return done(p)


def discoveries_right():
    p = page(33, False)
    p.write(120, 118, "From around here", 72, "head", GRAPHITE)
    p.write(122, 226, "The stones past the creek are stacked differently every time I come by. I have started leaving one next to them. It gets used.", 44, "body", INK, width=780)
    sketch.feather(p, 700, 700, 1.25, 0.5)
    tape(p, 716, 560, 110, 32, 0.5)
    p.write(122, 520, "Not a crow. Not an owl.\nI asked an owl.", 44, "body", INK)
    sketch.pine_cone(p, 240, 960, 1.7)
    p.write(360, 860, "In my left boot this morning.\nBoth boots were inside.", 44, "body", INK)
    p.write(122, 1090, "Nobody has written in here yet except me. That is all right. It is early.", 44, "body", GRAPHITE, width=780)
    return done(p)


def afternoon_left():
    """The first page of the purple section."""
    p = page(40, True, PURPLE)
    p.write(110, 116, "The Eternal\nAfternoon", 128, "head", VIOLET, leading=0.92)
    p.line([(112, 372), (640, 362)], 3.4)
    p.soak(VIOLET, 0.9)
    p.write(112, 420, "It is always about half past four. The light comes in low and stays there, like a guest who has already said goodbye twice.", 46, "body", VIOLET, width=780)
    x, y = 500, 960
    p.wash([(60, y + 60), (960, y + 40), (960, y + 170), (60, y + 180)], (0.46, 0.26, 0.56), 0.5, 5, 0.3, 6)
    p.wash(oval(x, y - 40, 96, 92, 14), (0.96, 0.66, 0.36), 0.8, 3, 0.5, 3)
    q = oval(x, y - 40, 96, 92, 14, rng=np.random.default_rng(5), rough=0.04)
    p.curve(q + [q[0]], width=2.6)
    p.curve([(70, y + 62), (300, y + 36), (520, y + 58), (760, y + 30), (950, y + 48)], width=3)
    for u, h in ((180, 150), (236, 104), (792, 170), (850, 120)):      # those who watch from far away
        c = [(u - 13, y + 60), (u - 11, y + 60 - h * 0.7), (u, y + 60 - h), (u + 11, y + 60 - h * 0.7), (u + 13, y + 60)]
        p.wash(c, (0.24, 0.1, 0.3), 0.75, 1.4, 0.3, 0.6)
        p.curve(c, width=2.4)
        p.line([(u, y + 62), (u + 52, y + 150)], 9, 90)
    p.soak(VIOLET, 0.9)
    p.write(112, 1180, "They only look when I am not looking. I waved anyway.", 42, "body", VIOLET, width=780)
    dog_ear(p)
    return done(p)


def afternoon_room():
    """The page that is kept free for whoever lives there. Morrow's own page takes its place."""
    p = page(41, False, PURPLE)
    p.write(112, 100, "Somebody lives here.", 96, "head", VIOLET)
    x0, y0, x1, y1 = 118, 262, 906, 1006
    for a, b in (((x0, y0), (x1, y0 - 6)), ((x1, y0 - 6), (x1 + 4, y1)), ((x1 + 4, y1), (x0 + 3, y1 + 6)), ((x0 + 3, y1 + 6), (x0, y0))):
        n = max(2, int(math.dist(a, b) / 26))
        for i in range(0, n, 2):
            f = lambda t: (a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n)      # noqa: E731
            p.line([f(i), f(i + 1)], 2.8, 190)
    p.soak(VIOLET, 0.8)
    for x, y, a in ((x0, y0, 0), (x1, y0 - 6, 1), (x1 + 4, y1, 2), (x0 + 3, y1 + 6, 3)):        # corners to hold a picture
        d = 54
        q = [[(0, 0), (d, 0), (0, d)], [(0, 0), (0, d), (-d, 0)], [(0, 0), (-d, 0), (0, -d)], [(0, 0), (0, -d), (d, 0)]][a]
        p.wash([(x + u, y + v) for u, v in q], (0.36, 0.2, 0.42), 0.6, 1.0, 0.4, 0.4)
    p.write(512, 590, "(leaving some room)", 50, "body", VIOLET, 0.55, anchor="ma")
    p.write(116, 1074, "There is smoke behind the trees, and somebody is hammering. I would like them to draw this page. Whoever it is.", 44, "body", VIOLET, width=780)
    return done(p)


def scraps(world, left):
    """Short notes that turn up one after the other, three on a page. The material leaves out those whose time has not come."""
    p = page(42 + (not left), left, PURPLE)
    notes = world["notes"][0 if left else 3:3 if left else 6]
    for k, note in enumerate(notes):
        y = 84 + k * 420
        p.write(112, y, note["text"], 46, "body", VIOLET, width=780)
        p.line([(400 + k * 30, y + 352), (600 - k * 20, y + 346)], 2, 140)
        p.soak(VIOLET, 0.7)
    return done(p)


def morrow_stand_in():
    """Keeps the place of Morrow's own page until it is drawn: SourceArt/Journal/contributions/T_PageMorrow.png."""
    p = page(50, False, (0.93, 0.66, 0.38))
    red, dark = (0.80, 0.33, 0.18), (0.26, 0.13, 0.16)
    p.wash([(80, 130), (944, 130), (944, 560), (80, 560)], (0.95, 0.62, 0.30), 0.55, 10, 0.2, 10)
    p.wash([(80, 420), (944, 400), (944, 640), (80, 640)], red, 0.6, 14, 0.2, 10)
    p.wash(oval(512, 560, 120, 116, 14), (0.99, 0.80, 0.36), 0.35, 4, 0.7, 4)
    p.curve([(70, 700), (300, 640), (540, 622), (780, 650), (960, 710)], width=4)
    r = np.random.default_rng(2)
    for u in (150, 214, 270, 700, 752, 820, 880):
        h = r.uniform(80, 150)
        v = 690 - 60 * math.sin((u - 70) / 890 * math.pi)
        c = [(u - 12, v), (u - 10, v - h * 0.7), (u, v - h), (u + 10, v - h * 0.7), (u + 12, v)]
        p.wash(c, dark, 0.8, 1.2, 0.3, 0.6)
    for u, big in ((474, 1.25), (556, 0.8)):          # the two of them, from behind
        c = oval(u, 612, 25 * big, 40 * big, 11)
        p.wash(c, dark, 0.8, 1.2, 0.3, 0.6)
        p.wash(oval(u, 612 - 52 * big, 16 * big, 15 * big, 10), dark, 0.8, 1.2, 0.3, 0.6)
    p.soak(dark, 0.9)
    p.write(120, 830, "Apparently, this happens\nevery day somewhere.", 68, "quick", dark, leading=1.35)
    p.write(620, 1080, "Morrow", 70, "quick", dark, slope=-0.05)
    q = [(210, 1216), (218, 1160), (262, 1128), (322, 1142), (350, 1216)]
    p.line(q + [q[0]], 4)
    p.soak(dark, 0.95)
    p.write(372, 1160, "(still here)", 40, "quick", dark)
    return done(p, bare=True)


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
    """name of a page or of one state of it -> how it is made. psyche_journal.py finds them by these names."""
    s = SPECIES[0]
    return {
        "front_left": first_left, "front_right": first_right,
        "specimens_left": specimens_left, "specimens_right": specimens_right, "Lantern_left": lambda: species_left(s),
        "Lantern_right_0": lambda: species_right(s, 0), "Lantern_right_1": lambda: species_right(s, 1), "Lantern_right_2": lambda: species_right(s, 2),
        "after_left_1": lambda: after_left(0), "after_left_2": lambda: after_left(1), "after_left_3": lambda: after_left(2), "after_right": after_right,
        "thoughts_left": thoughts_left, "thoughts_right_0": lambda: thoughts_right(0), "thoughts_right_1": lambda: thoughts_right(1), "thoughts_right_2": lambda: thoughts_right(2), "thoughts_right_3": lambda: thoughts_right(3),
        "discoveries_left": discoveries_left, "discoveries_right": discoveries_right,
        "eternal_afternoon_left": afternoon_left, "eternal_afternoon_blank": afternoon_room,
        "eternal_afternoon_notes_left": lambda: scraps(AFTERNOON, True), "eternal_afternoon_notes_right": lambda: scraps(AFTERNOON, False),
    }


def main():
    made = all_pages()
    names, per = list(made), ACROSS * DOWN
    sheets = sys.argv[1:] or ["A", "B", "Morrow"]
    for k, sheet in enumerate("AB"):
        if sheet not in sheets:
            continue
        im = Image.new("RGB", (W * ACROSS, H * DOWN + 1), (200, 185, 150))
        for i, n in enumerate(names[k * per:(k + 1) * per]):
            im.paste(made[n](), (i % ACROSS * W, i // ACROSS * H))
        im.save(os.path.join(OUT, "T_Journal%s.jpg" % sheet), quality=86, optimize=True)
    if "Morrow" in sheets:
        folder = os.path.join(ROOT, "SourceArt", "Journal", "contributions")
        os.makedirs(folder, exist_ok=True)
        morrow_stand_in().save(os.path.join(folder, "T_PageMorrow.png"), optimize=True)
    with open(os.path.join(ROOT, "SourceArt", "Journal", "pages.json"), "w") as f:
        json.dump({"cells": {n: i for i, n in enumerate(names)}, "across": ACROSS, "down": DOWN}, f, indent=1)


if __name__ == "__main__":
    main()
