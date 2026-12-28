"""Pictures of the witch's poses, for looking at them side by side.  python Tools/preview/poses.py OUT.jpg [walk|gestures|other] [side|front|both]"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from preview import ROOT, Preview

sys.path.insert(0, os.path.join(ROOT, "Content", "Python"))
import psyche_moves  # noqa: E402

FONT = ImageFont.load_default(15)
NONE = (-1, 0, 46, 46)


def walks():
    for name, v in (("walk", 160), ("normal", 340), ("run", 550)):
        for k in range(8):
            yield "%s %d/8" % (name, k), dict(a=(1, v, k * math.pi / 4, 0), b=NONE)


def gestures():
    for k, name in enumerate(psyche_moves.GESTURES):
        for s in (0.5, 1.3):
            yield "%s %.1f s" % (name, s), dict(a=(1, 0, 0, 0), b=NONE, f=(k + 1, 1, s, 0))


def others():
    still = dict(a=(1, 0, 0, 0), b=NONE)
    yield "still", still
    yield "still later", {**still, "a": (6, 0, 0, 0)}
    yield "crouching", {**still, "c": (0, 0, 0, 1)}
    yield "chair", {**still, "c": (0, 1, 0, 0), "b": (-1, 0, 46, 40)}
    yield "ground", {**still, "c": (0, 1, 0, 0), "b": (-1, 0, 8, 10)}
    yield "bed", {**still, "c": (1, 1, 0, 0), "b": (-1, 0, 50, 46)}
    yield "stretch", {**still, "c": (0, 0, 1, 0)}
    yield "rising", {**still, "a": (1, 340, 1, 1), "e": (0, 0, 0, -1)}
    yield "falling", {**still, "a": (1, 340, 1, 1), "e": (0, 0, 0, 1)}
    yield "landing", {**still, "e": (0, 0, 1, 0)}
    yield "uphill", {**still, "e": (0.5, 0, 0, 0)}
    yield "across a slope", {**still, "e": (0, 0.4, 0, 0)}
    yield "run, turning right", dict(a=(1, 550, 1, 0), b=NONE, d=(0.1, 0.22, 0.3, 0))
    yield "looking right", {**still, "d": (0, 0, 1, 0.2)}
    yield "small steps", {**still, "g": (1.5, 1, 0, 0)}
    yield "eating", {**still, "b": (0.4, 0.03, 46, 46)}


def main():
    out, what, side = (sys.argv + ["walk", "both"])[1:4]
    pv, pictures = Preview(size=(300, 400), ss=2), []
    for name, w in {"walk": walks, "gestures": gestures, "other": others}[what]():
        for view, eye in (("side", (0, -330, 80)), ("front", (300, 140, 95))):
            if side in (view, "both"):
                im = pv.render(0, eye, (0, 0, 52), fov=36, witch=dict(pos=(0, 0, 0), yaw=0.0, **w), only=("Witch", "WitchInk"), bg=(.62, .72, .6))
                d = ImageDraw.Draw(im)
                # Where the ground is: she stands at height 0.
                d.text((6, 4), name, font=FONT, fill=(20, 20, 20))
                pictures.append(im)
    across = 8
    sheet = Image.new("RGB", (300 * across, 400 * math.ceil(len(pictures) / across)))
    for k, im in enumerate(pictures):
        sheet.paste(im, (k % across * 300, k // across * 400))
    sheet.save(out, quality=88)


main()
