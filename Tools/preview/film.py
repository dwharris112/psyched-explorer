"""Preview film: walk to a mushroom, eat it, and keep walking through all twenty seconds.
Drawn by preview.py, not by Unreal.  python Tools/preview/film.py FOLDER [part/parts]"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preview import Preview  # noqa: E402

FPS, BEFORE, AFTER = 15, 5.0, 4.0
PATH = [(-5.0, -260, -30), (-1.6, 500, -200), (0.8, 520, -205), (6, 900, 60), (12, 1500, 560), (20, 2150, 1500), (24, 2330, 1900)]
LOOK = [(-5, -8, -7), (-1.5, -14, -12), (1.5, 6, -6), (5, 40, -2), (9, 46, 1), (15, 41, 4), (20, 41, 2), (24, 62, -3)]


def along(keys, t):
    ts = [k[0] for k in keys]
    return [float(np.interp(t, ts, [k[i] for k in keys])) for i in (1, 2)]


def smooth(keys, t, w=0.9):
    s = [along(keys, t + d) for d in np.linspace(-w, w, 9)]
    return np.mean(s, 0)


def main():
    out = sys.argv[1]
    part, parts = (int(x) for x in sys.argv[2].split("/")) if len(sys.argv) > 2 else (0, 1)
    os.makedirs(out, exist_ok=True)
    pv = Preview(size=(960, 540), ss=2)
    clock, flow, stride, yaw = 3.0, 0.0, 0.0, -0.2
    for k in range(int((BEFORE + 20 + AFTER) * FPS)):
        t = k / FPS - BEFORE
        now = max(0, t)
        clock += pv.curve("WorldSpeed", now) / FPS
        flow += pv.curve("Flow", now) * 0.55 / FPS
        a, b = smooth(PATH, t), smooth(PATH, t + 1 / FPS)
        speed = math.hypot(*(b - a)) * FPS
        stride += speed / FPS / 78 * math.pi
        if speed > 20:
            want = math.atan2(b[1] - a[1], b[0] - a[0])
            yaw += ((want - yaw + math.pi) % (2 * math.pi) - math.pi) * 0.2
        if k % parts != part:
            continue
        eat = (t + 0.92) / 2.2
        q = int(k * 12 / FPS) / 12
        doing = (eat if 0 <= eat <= 1 else -1, max(pv.curve("Morph", now), 0.03 if t > 0 else 0))
        look = smooth(LOOK, t)
        im = pv.follow(max(0, t), (a[0], a[1]), look[0], look[1], face=math.degrees(yaw), a=(q, speed, stride, 0), b=doing, clock=clock, flow=flow, origin=(520, -205, 0),
                       eaten=pv.info["edible"][0] if eat >= 0 else None)
        im.save(os.path.join(out, "f%04d.jpg" % k), quality=93)


main()
