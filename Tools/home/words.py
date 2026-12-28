"""The paper slips with words on them that show up in the game, all on one sheet.   python Tools/home/words.py

T_Words: red = ink, green = shape of the slip, blue = shade of the paper. SourceArt/Journal/words.json says where each one is.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ink import Paper, noise  # noqa: E402

ROOT = os.path.join(HERE, "..", "..")
SIZE = 2048
SMALL, LARGE = (512, 128), (1024, 192)          # 4 across and 8 down, then 2 across and 5 down

# name -> key on the keyboard, button on a gamepad, words. Each gets one slip for the keyboard and one for the gamepad.
PROMPTS = {
    "examine": ("E", "X", "Examine"), "journal": ("E", "X", "open the journal"), "door_open": ("E", "X", "open the door"), "door_close": ("E", "X", "close the door"),
    "sit": ("E", "X", "sit down"), "get_up": ("E", "X", "get up"), "look": ("E", "X", "look closer"), "back": ("E", "X", "step back"),
    "fire": ("E", "X", "see to the fire"), "window": ("E", "X", "look outside"), "have_journal": ("J", "View", "journal"), "home": ("R", "Menu", "wake up at home"),
    "lie": ("E", "X", "lie down a moment"), "map": ("M", "Up", "map"),
}
TABS = ["atlas", "specimens", "field notes", "discoveries"]
CHOICES = (("E", "Document"), ("F", "Consume"), ("Q", "Leave")), (("X", "Document"), ("Y", "Consume"), ("B", "Leave"))
THOUGHTS = {
    "books": "Three field guides and a cookbook.\nThe cookbook looks the least read.",
    "board": "Rain on the 3rd, the 4th, the 5th and the 6th.\nRaccoon on the 7th.",
    "shelf": "Empty. It is a good shelf, though.\nSomething should live on it.",
    "shelf_1": "I do not remember putting that there.\nI remember having it in my hand.",
    "window": "The creek is loud today.\nIt carries on without anybody.",
    "no_journal": "I should write this down.\nThe journal is still on the desk.",
    "stove": "The fire and I have an arrangement.\nI bring wood. It stays in there.",
}


def slip(size, seed):
    """An empty slip of torn paper: shape and shade."""
    w, h = size
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    ragged = 7 * (noise(h, w, 40, r, 3) - 0.5) + 3 * (noise(h, w, 9, r, 2) - 0.5)
    far = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) - 12 + ragged
    shape = np.clip(far / 2 + 0.5, 0, 1)
    shade = 0.86 + 0.1 * noise(h, w, 50, r, 3) - 0.22 * np.exp(-np.clip(far, 0, None) / 6)
    return shape, shade


def key(p, x, y, name, size):
    """The key, in a hand-drawn frame. Returns where the words may begin."""
    wide = max(size * 1.15, p_width(name, size) + size * 0.6)
    t = [(x, y + 4), (x + 3, y), (x + wide - 3, y + 2), (x + wide, y + size * 1.1), (x + wide - 4, y + size * 1.16), (x + 2, y + size * 1.12), (x, y + 4)]
    p.line(t, 3.0, 235, 0.8, taper=False)
    p.write(x + wide / 2, y + size * 0.0, name, size, "body", (0, 0, 0), 1.0, anchor="ma")
    return x + wide + size * 0.42


def p_width(text, size):
    from ink import font
    return font("body", int(size)).getlength(text)


def ink_of(p):
    p.soak((0, 0, 0), 1.0, 0.1, 0.0)
    return 1 - p.a.mean(2)


def blank(size, seed):
    p = Paper(*size, seed, (1.0, 1.0, 1.0), plain=True)
    p.a[:] = 1.0
    return p


def main():
    sheet = np.zeros((SIZE, SIZE, 3))
    prompts, thoughts, n = {}, {}, 0

    def put(ink, shape, shade, x, y):
        h, w = ink.shape
        sheet[y:y + h, x:x + w] = np.stack([ink, shape, shade], 2)

    def small(name, draw, seed):
        nonlocal n
        p = blank(SMALL, seed)
        draw(p)
        shape, shade = slip(SMALL, seed)
        put(ink_of(p), shape, shade, n % 4 * SMALL[0], n // 4 * SMALL[1])
        prompts[name] = n
        n += 1
    for pad in (0, 1):
        for name, (a, b, words) in PROMPTS.items():
            def draw(p, k=(a, b)[pad], words=words):
                size = 52
                total = max(size * 1.15, p_width(k, size) + size * 0.6) + size * 0.42 + p_width(words, size)
                size *= min(1, 440 / total)
                total *= size / 52
                x = key(p, 256 - total / 2, 64 - size * 0.62, k, size)
                p.write(x, 64 - size * 0.62, words, size, "body", (0, 0, 0), 1.0)
            small(name + ("_pad" if pad else ""), draw, 40 + n)
    for name in TABS:
        small("tab_" + name, lambda p, name=name: p.write(256, 14, name, 84 if len(name) < 10 else 74, "head", (0, 0, 0), 1.0, anchor="ma"), 40 + n)
    assert n <= 32, n
    k = 0
    for name, words in [("choices", None), ("choices_pad", None), *THOUGHTS.items()]:
        p = blank(LARGE, 90 + k)
        if words is None:
            size, total = 58, 0
            entries = CHOICES[name.endswith("pad")]
            widths = [max(size * 1.15, p_width(a, size) + size * 0.6) + size * 0.42 + p_width(b, size) for a, b in entries]
            x = 512 - (sum(widths) + 2 * 74) / 2
            for (a, b), w in zip(entries, widths):
                at = key(p, x, 62, a, size)
                p.write(at, 62, b, size, "body", (0, 0, 0), 1.0)
                x += w + 74
        else:
            p.write(512, 34, words, 50, "body", (0, 0, 0), 1.0, anchor="ma")
        shape, shade = slip(LARGE, 90 + k)
        put(ink_of(p), shape, shade, k % 2 * LARGE[0], 1024 + k // 2 * LARGE[1])
        thoughts[name] = k
        k += 1
    assert k <= 10
    sheet[:, :, 2] = np.where(sheet[:, :, 2] == 0, 0.8, sheet[:, :, 2])
    sheet[:, :, 0] = np.clip(sheet[:, :, 0], 0, 1)
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(ROOT, "SourceArt", "Textures", "T_Words.png"), optimize=True)
    with open(os.path.join(ROOT, "SourceArt", "Journal", "words.json"), "w") as f:
        json.dump({"pad": len(PROMPTS), "prompts": prompts, "thoughts": thoughts}, f, indent=1)


if __name__ == "__main__":
    main()
