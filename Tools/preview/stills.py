"""Makes the pictures in Docs/previews.  python Tools/preview/stills.py"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

from preview import ROOT, Preview

OUT = os.path.join(ROOT, "Docs", "previews")
FONT = ImageFont.load_default(22)


def tag(im, text):
    d = ImageDraw.Draw(im)
    w = d.textlength(text, font=FONT)
    d.rectangle([0, im.height - 38, w + 24, im.height], fill=(30, 12, 30))
    d.text((12, im.height - 32), text, font=FONT, fill=(236, 226, 170))
    return im


def sheet(name, pictures, across):
    w, h = pictures[0].size
    o = Image.new("RGB", (w * across, h * ((len(pictures) + across - 1) // across)))
    for i, im in enumerate(pictures):
        o.paste(im, (i % across * w, i // across * h))
    o.save(os.path.join(OUT, name), quality=90)


def main():
    pv, spot, yaw = Preview(size=(1280, 720)), (300, 100), 34
    sheet("before-after.jpg", [tag(pv.follow(0, spot, yaw), "The forest"), tag(pv.follow(20, spot, yaw, b=(-1, 1)), "The other dimension, same place")], 1)
    titles = {0: "Before", 3.5: "Stage 1: something feels wrong", 7.5: "Stage 2: unravelling", 12: "Stage 3: collapse", 15.5: "Stage 4: settling", 20: "The other dimension"}
    # Seen from a rise, with the creek, the log bridge and the hills.
    sheet("stages.jpg", [tag(pv.follow(t, (-700, 700), 40, -3, b=(-1, pv.curve("Morph", t))).resize((960, 540), Image.LANCZOS), s) for t, s in titles.items()], 2)
    front = pv.render(20, (330, 70, 112), (0, 0, 92), fov=62, witch=dict(pos=(0, 0, 0), yaw=0.12, a=(1, 0, 0, 0), b=(-1, 1)), only=("Witch", "WitchInk"), bg=(.62, .35, .5))
    back = pv.render(0, (-330, -70, 150), (0, 0, 92), fov=62, witch=dict(pos=(0, 0, 0), yaw=0.0, a=(1, 230, 2.2, 0), b=(-1, 0)), only=("Witch", "WitchInk"), bg=(.5, .6, .45))
    sheet("witch.jpg", [im.crop((280, 0, 1000, 720)) for im in (front, back)], 2)
    faces, height, reach = [], (270, 80, 190, 130), (560, 380, 540, 400)
    for k, turn in ((4, 6), (5, 5), (6, 6), (7, 4)):
        w = pv.info["watchers"][k]
        (x, y, z), kind = w["at"], w["kind"]
        z, a = z + w["other"], turn * math.pi / 4
        eye = (x + math.cos(a) * reach[kind], y + math.sin(a) * reach[kind], z + height[kind])
        # They hide when the player is close, so here the player stands further back on the same side.
        faces.append(pv.render(20, eye, (x, y, z + height[kind] * 0.8), fov=62, watched_from=(x + math.cos(a) * 1600, y + math.sin(a) * 1600)).resize((640, 360), Image.LANCZOS))
    sheet("watchers.jpg", faces, 2)


if __name__ == "__main__":
    main()
