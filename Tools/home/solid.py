"""Unseen models that stop the player. Boxes in the home's own space, turned into the forest's."""
import math

import numpy as np

import cabin

FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def boxes(items):
    v, t = [], []
    for low, high in items:
        p = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])], float)
        mid = p.mean(0)
        for f in FACES:
            q = p[list(f)]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            n /= np.linalg.norm(n)
            if n @ (q.mean(0) - mid) < 0:
                q, n = q[::-1], -n
            at = len(v)
            v += [[*c, *n] for c in q]
            t += [[at, at + 1, at + 2], [at, at + 2, at + 3]]
    return np.array(v, np.float32), np.array(t, np.int64)


def surface(quads):
    """Floors to walk on, seen from above."""
    v, t = [], []
    for q in quads:
        q = np.array(q, float)
        n = np.cross(q[1] - q[0], q[2] - q[0])
        n /= np.linalg.norm(n)
        if n[2] < 0:
            q, n = q[::-1], -n
        at = len(v)
        v += [[*c, *n] for c in q]
        t += [[at, at + 1, at + 2], [at, at + 2, at + 3]]
    return np.array(v, np.float32), np.array(t, np.int64)


def floor(ground, line, half):
    """Room, doorway, porch, and a slope instead of the two steps, so that walking stays smooth."""
    X, Y, W = cabin.HX, cabin.HY, cabin.WALL
    x1, h = X + W + cabin.PORCH, cabin.PORCH_HALF
    mid = (cabin.DOOR[0] + cabin.DOOR[1]) / 2
    a, b = mid - 86, mid + 86
    out = x1 + cabin.STEPS + 14
    low = min(ground(out, a), ground(out, mid), ground(out, b)) - 2
    planks = []         # and the planks over the creek
    for p, q in zip(line, line[1:]):
        s = np.cross((0, 0, 1), q - p) / np.hypot(*(q - p)[:2]) * half
        planks.append([p - s, q - s, q + s, p + s])
    return surface([*planks, [(-X, -Y, 0), (X + W, -Y, 0), (X + W, Y, 0), (-X, Y, 0)], [(X + W, -h, -2), (x1, -h, -2), (x1, h, -2), (X + W, h, -2)],
                    [(x1, a, -2), (out, a, low), (out, b, low), (x1, b, -2)]])


def log(pts, rad, n=8):
    """The fallen tree as one smooth trunk."""
    v, t, rings = [], [], []
    for i, (p, r) in enumerate(zip(pts, rad)):
        d = np.asarray(pts[min(i + 1, len(pts) - 1)]) - np.asarray(pts[max(i - 1, 0)])
        d /= np.linalg.norm(d)
        a = np.cross((0, 0, 1), d)
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        rings.append(range(len(v), len(v) + n))
        for k in range(n):
            o = a * math.cos(math.tau * k / n) + b * math.sin(math.tau * k / n)
            v.append([*(p + o * r), *o])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            t += [[r0[k], r1[j], r0[j]], [r0[k], r1[k], r1[j]]]
    return np.array(v, np.float32), np.array(t, np.int64)


def merge(parts):
    v, t, at = [], [], 0
    for a, b in parts:
        v.append(a)
        t.append(b + at)
        at += len(a)
    return np.concatenate(v), np.concatenate(t)
