"""A small modelling kit for things made by hand: boards, turned legs, cloth, stones.

Every flat face knows its colour, how the wood grain runs, and optionally a piece of the picture sheet
T_HomeArt. Faces become triangles in the channel order that psyche_files reads:

  position, normal
  UV0  ink texture          UV1  place on the light sheet T_HomeLight (Tools/home/bake.cpp fills it)
  UV2  place on T_HomeArt   UV3  how much of T_HomeArt, which moving part it belongs to
  UV4  red, green           UV5  blue, light of its own

The home is built in its own space, centimetres, floor at zero, the door towards +X.
"""
import contextlib
import math

import numpy as np

INK = 0.0072        # repeats of the ink texture per cm, the same as on the witch


def rgb(text):
    return np.array([int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def unit(v):
    v = np.asarray(v, float)
    n = math.sqrt(v @ v)
    return v / n if n > 1e-9 else np.array([0.0, 0.0, 1.0])


def turn(axis, degrees):
    """Rotation matrix."""
    a, t = unit(axis), math.radians(degrees)
    c, s = math.cos(t), math.sin(t)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) * c + s * k + (1 - c) * np.outer(a, a)


class Face:
    __slots__ = ("p", "n", "color", "grain", "art", "glow", "part", "solid", "shade")

    def __init__(self, p, n, color, grain, art, glow, part, solid):
        self.p, self.n, self.color, self.grain, self.art, self.glow, self.part, self.solid = p, n, color, grain, art, glow, part, solid


class Kit:
    def __init__(self, seed=7):
        self.rng = np.random.default_rng(seed)
        self.models = {}            # name -> list of faces
        self.hulls = {}             # name -> list of (corners, outward directions, weight, part)
        self.model, self.at, self.rot = None, np.zeros(3), np.eye(3)
        self.part, self.ink, self.solid = 0.0, 0.45, True
        self.blocks = []            # simple boxes that stop the player
        self.unused = {}            # name -> numbers of the faces and of the outlines that keep their place on the light sheet but are not shown

    # ---- where things go

    def into(self, model, ink=0.45, solid=True):
        """solid: whether it throws shade in the light sheet."""
        self.model, self.ink, self.solid = model, ink, solid
        self.models.setdefault(model, [])
        self.hulls.setdefault(model, [])
        return self

    def place(self, x=0.0, y=0.0, z=0.0, yaw=0.0, tilt=None):
        """Origin and direction for what follows. tilt: a matrix applied first."""
        self.at = np.array([x, y, z], float)
        self.rot = turn((0, 0, 1), yaw) @ (np.eye(3) if tilt is None else tilt)
        return self

    def vary(self, color, amount=0.06):
        """A little lighter, darker, warmer or cooler, as no two boards are the same."""
        c = rgb(color) if isinstance(color, str) else np.asarray(color, float)
        r = self.rng
        return np.clip(c * (1 + r.normal(0, amount)) * (1 + r.normal(0, amount * 0.35, 3)), 0, 1)

    @contextlib.contextmanager
    def not_shown(self):
        """What is made in here is left out of the models. Without it the light sheet, and with it every model of the home, would change."""
        faces, hulls = self.models[self.model], self.hulls[self.model]
        a, b = len(faces), len(hulls)
        yield
        out = self.unused.setdefault(self.model, (set(), set()))
        out[0].update(range(a, len(faces)))
        out[1].update(range(b, len(hulls)))

    def shown(self, name):
        out = self.unused.get(name, ((), ()))
        return [k for k in range(len(self.models[name])) if k not in out[0]], [h for k, h in enumerate(self.hulls[name]) if k not in out[1]]

    # ---- faces

    def poly(self, points, color, out=None, grain=None, art=None, glow=0.0, solid=None, ready=False):
        """A flat face. out: a direction it has to look towards. art: one picture position per corner."""
        p = np.asarray(points, float)
        if not ready:
            p = p @ self.rot.T + self.at
        n = np.zeros(3)
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            n += np.cross(a, b)
        n = unit(n)
        if out is not None:
            o = np.asarray(out, float) if ready else self.rot @ np.asarray(out, float)
            if n @ o < 0:
                p, n = p[::-1], -n
                art = None if art is None else art[::-1]
        g = None if grain is None else (np.asarray(grain, float) if ready else self.rot @ np.asarray(grain, float))
        c = rgb(color) if isinstance(color, str) else np.asarray(color, float)
        self.models[self.model].append(Face(p, n, c, g, art, glow, self.part, self.solid if solid is None else solid))
        return n

    def body(self, points, faces, color, grain=None, art=None, glow=0.0, ink=None, colors=None, centre=None):
        """A closed or open shape from shared corners. Gets an ink shell from its smoothed directions."""
        q = np.asarray(points, float) @ self.rot.T + self.at
        mid = q.mean(0) if centre is None else self.rot @ np.asarray(centre, float) + self.at
        g = None if grain is None else self.rot @ np.asarray(grain, float)
        smooth, turned = np.zeros_like(q), []
        for k, f in enumerate(faces):
            f = list(f)
            pts = q[f]
            n = unit(sum(np.cross(pts[i], pts[(i + 1) % len(f)]) for i in range(len(f))))
            if n @ (pts.mean(0) - mid) < 0:
                f, n = f[::-1], -n
            turned.append(f)
            c = colors[k] if colors is not None else color
            self.poly(q[f], c, grain=g, art=None if art is None or k not in art else (art[k] if f == list(faces[k]) else art[k][::-1]), glow=glow, ready=True)
            for i in f:
                smooth[i] += n
        weight = self.ink if ink is None else ink
        if weight > 0:
            smooth = np.array([unit(s) for s in smooth])
            for f in turned:
                self.hulls[self.model].append((q[f], smooth[f], weight, self.part))

    def box(self, centre, size, color, rough=0.0, grain=None, art=None, ink=None, shrink=(1.0, 1.0), rot=None, glow=0.0, block=False):
        """rough: how far corners may be off, cm. shrink: size of the top compared with the bottom."""
        c, h = np.asarray(centre, float), np.asarray(size, float) / 2
        p = np.array([[sx, sy, sz] for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)], float)
        p[4:, 0] *= shrink[0]
        p[4:, 1] *= shrink[1]
        p = p * h + self.rng.uniform(-rough, rough, (8, 3))
        p = (p if rot is None else p @ np.asarray(rot).T) + c
        if grain is None:
            grain = np.eye(3)[int(np.argmax(h))]
            grain = grain if rot is None else np.asarray(rot) @ grain
        # bottom, top, back, front, left, right
        faces = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5), (0, 1, 5, 4), (2, 3, 7, 6)]
        self.body(p, faces, color, grain, art, glow, ink, centre=c)
        if block:
            q = p @ self.rot.T + self.at
            self.blocks.append((q.min(0), q.max(0)))

    def board(self, a, b, width, thick, color, up=(0, 0, 1), rough=0.25, ink=None, taper=1.0):
        """A board from a to b. up: the direction its broad side faces."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = unit(b - a)
        n = unit(np.asarray(up, float) - d * (np.asarray(up, float) @ d))
        s = np.cross(n, d)
        p = [e + s * sw * width / 2 * (taper if k else 1) + n * sn * thick / 2 for k, e in enumerate((a, b)) for sn in (-1, 1) for sw in (-1, 1)]
        p = np.array(p) + self.rng.uniform(-rough, rough, (8, 3))
        self.body(p, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)], color, d, ink=ink)

    def lathe(self, profile, sides, colors, at=(0, 0, 0), axis=(0, 0, 1), rough=0.03, ink=None, glow=0.0, caps=(True, True), spin=0.0, squash=1.0):
        """Turned shapes: profile is a list of (radius, height). colors: one, or one per band."""
        z = unit(axis)
        x = unit(np.cross((0, 1, 0), z)) if abs(z[1]) < 0.9 else np.array([1.0, 0, 0])
        y = np.cross(z, x)
        at = np.asarray(at, float)
        pts, faces, tint = [], [], []
        one = isinstance(colors, str) or np.ndim(colors[0]) == 0 and not isinstance(colors[0], str)
        for r, h in profile:
            for k in range(sides):
                a = math.tau * k / sides + spin
                j = r * (1 + self.rng.uniform(-rough, rough))
                pts.append(at + x * math.cos(a) * j + y * math.sin(a) * j * squash + z * h)
        for i in range(len(profile) - 1):
            for k in range(sides):
                a, b = i * sides + k, i * sides + (k + 1) % sides
                faces.append((a, b, b + sides, a + sides))
                tint.append(colors if one else colors[min(i, len(colors) - 1)])
        if caps[0]:
            faces.append(tuple(range(sides)))
            tint.append(colors if one else colors[0])
        if caps[1]:
            faces.append(tuple(range((len(profile) - 1) * sides, len(profile) * sides)))
            tint.append(colors if one else colors[-1])
        # Directions follow the band itself, so that bowls and rims come out right.
        self._bands(pts, faces, tint, at, z, sides, len(profile), ink, glow, caps)

    def _bands(self, pts, faces, tint, at, z, sides, rings, ink, glow, caps):
        q = np.asarray(pts) @ self.rot.T + self.at
        zz, o = self.rot @ z, self.rot @ at + self.at
        smooth, kept = np.zeros_like(q), []
        for k, f in enumerate(faces):
            f, pts = list(f), q[list(f)]
            n = unit(sum(np.cross(pts[i], pts[(i + 1) % len(f)]) for i in range(len(f))))
            m = pts.mean(0) - o
            radial = m - zz * (m @ zz)
            if len(f) == sides and k >= (rings - 1) * sides:
                way = -zz if k == (rings - 1) * sides and caps[0] else zz
                h0, h1 = q[:sides].mean(0) @ zz, q[-sides:].mean(0) @ zz
                way = way if h1 > h0 else -way
            else:
                r0, r1 = q[f[0]] - o, q[f[2]] - o
                along = r1 - r0
                a0 = math.hypot(*(np.array([(r0 - zz * (r0 @ zz)) @ e for e in np.eye(3)])[:2])) if False else np.linalg.norm(r0 - zz * (r0 @ zz))
                a1 = np.linalg.norm(r1 - zz * (r1 @ zz))
                dh = along @ zz
                # A band that goes up looks outwards, one that goes back down inside looks inwards.
                way = radial * np.sign(dh) if abs(dh) > 1e-3 else zz * (1 if a1 < a0 else -1)
                if abs(dh) > 1e-3 and abs(a1 - a0) > abs(dh) * 4:
                    way = unit(radial) * np.sign(dh) - zz * np.sign(a1 - a0) * np.sign(dh) * 3
            if n @ way < 0:
                f, n = f[::-1], -n
            kept.append(f)
            c = tint[k]
            grain = unit(np.cross(zz, unit(radial))) if np.linalg.norm(radial) > 1e-3 else None
            self.poly(q[f], c, grain=grain, glow=glow, ready=True)
            for i in f:
                smooth[i] += n
        weight = self.ink if ink is None else ink
        if weight > 0:
            smooth = np.array([unit(s) for s in smooth])
            for f in kept:
                self.hulls[self.model].append((q[f], smooth[f], weight, self.part))

    def tube(self, points, radii, color, sides=6, rough=0.04, ink=None, glow=0.0, caps=True):
        pts, rings, prev = np.asarray(points, float), [], None
        for i, p in enumerate(pts):
            t = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            if prev is None:
                prev = np.array([1.0, 0, 0]) if abs(t[0]) < 0.8 else np.array([0, 0, 1.0])
            a = unit(prev - t * (prev @ t))
            b, prev = np.cross(t, a), a
            r = radii[i] if np.ndim(radii) else radii
            rings.append([p + (a * math.cos(math.tau * k / sides) + b * math.sin(math.tau * k / sides)) * r * (1 + self.rng.uniform(-rough, rough)) for k in range(sides)])
        flat = np.array(rings).reshape(-1, 3)
        q = flat @ self.rot.T + self.at
        smooth, kept = np.zeros_like(q), []
        n_ring = len(rings)
        faces = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n_ring - 1) for k in range(sides)]
        ends = [tuple(range(sides)), tuple(range((n_ring - 1) * sides, n_ring * sides))] if caps else []
        w = pts @ self.rot.T + self.at
        for m, f in enumerate(faces + ends):
            f, c = list(f), q[list(f)].mean(0)
            if m < len(faces):
                i = m // sides
                way, along = c - (w[i] + w[i + 1]) / 2, unit(w[i + 1] - w[i])
            else:
                e = m - len(faces)
                way = w[0] - w[1] if e == 0 else w[-1] - w[-2]
                along = None
            n = unit(sum(np.cross(q[f[i]], q[f[(i + 1) % len(f)]]) for i in range(len(f))))
            if n @ way < 0:
                f, n = f[::-1], -n
            kept.append(f)
            self.poly(q[f], color, grain=along, glow=glow, ready=True)
            for i in f:
                smooth[i] += n
        weight = self.ink if ink is None else ink
        if weight > 0:
            smooth = np.array([unit(s) for s in smooth])
            for f in kept:
                self.hulls[self.model].append((q[f], smooth[f], weight, self.part))

    def blob(self, centre, radii, color, rough=0.12, ink=None, detail=1, flat=None):
        """A faceted stone or loaf. flat: cut off below this height."""
        t = 1.61803398875
        v = [unit(a) for a in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
        f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
             (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(detail):
            seen, more = {}, []

            def mid(a, b):
                key = (min(a, b), max(a, b))
                if key not in seen:
                    v.append(unit(v[a] + v[b]))
                    seen[key] = len(v) - 1
                return seen[key]
            for a, b, c in f:
                ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
                more += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            f = more
        c = np.asarray(centre, float)
        p = np.array(v) * (1 + self.rng.uniform(-rough, rough, (len(v), 1))) * np.asarray(radii, float) + c
        if flat is not None:
            p[:, 2] = np.maximum(p[:, 2], flat)
        self.body(p, f, color, ink=ink, centre=c)

    def sheet(self, make, nu, nv, color, art=None, thick=0.0, ink=0.0, part=None, both=True, out=(0, 0, 1)):
        """Cloth or paper: make(u, v) gives a point for 0..1. art: (u0, v0, u1, v1) on the picture sheet.
        part: a number or a function of (u, v)."""
        grid = [[np.asarray(make(i / nu, j / nv), float) for i in range(nu + 1)] for j in range(nv + 1)]
        was = self.part
        for j in range(nv):
            for i in range(nu):
                cs = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                p = [grid[b][a] for a, b in cs]
                uv = None if art is None else [(art[0] + (art[2] - art[0]) * a / nu, art[1] + (art[3] - art[1]) * b / nv) for a, b in cs]
                c = color(i, j) if callable(color) else color
                if callable(part):
                    self.part = [part(a / nu, b / nv) for a, b in cs]
                elif part is not None:
                    self.part = part
                n = self.poly(p, c, out=out, art=uv)
                if callable(part):      # poly may have turned the corners round
                    f = self.models[self.model][-1]
                    first = self.rot @ p[0] + self.at
                    if np.abs(f.p[0] - first).max() > 1e-6:
                        f.part = f.part[::-1]
                if both:
                    m = [q - (self.rot.T @ n) * max(thick, 0.35) for q in p]
                    self.poly(m, np.asarray(rgb(c) if isinstance(c, str) else c) * 0.82, out=-(self.rot.T @ n), art=uv)
                    if callable(part):
                        f = self.models[self.model][-1]
                        f.part = [part(a / nu, b / nv) for a, b in cs]
                        first = self.rot @ m[0] + self.at
                        if np.abs(f.p[0] - first).max() > 1e-6:
                            f.part = f.part[::-1]
        self.part = was

    def block(self, low, high):
        """An unseen box that stops the player."""
        p = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])], float) @ self.rot.T + self.at
        self.blocks.append((p.min(0), p.max(0)))


# ---------------------------------------------------------------- the light sheet


def frame_of(face):
    """Two directions in the plane of the face. The first follows the grain."""
    n = face.n
    a = face.grain if face.grain is not None else (np.array([0, 0, 1.0]) if abs(n[2]) < 0.72 else np.array([1.0, 0, 0]))
    a = a - n * (a @ n)
    if a @ a < 1e-6:
        a = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0))
    a = unit(a)
    return a, np.cross(n, a)


def lay_out(faces, size, cell, finer):
    """Gives every face its own rectangle on the light sheet. finer: how much finer than the rest, per face. Returns (x, y, w, h, texel in cm) per face, in pixels."""
    rects = []
    for f, fine in zip(faces, finer):
        a, b = frame_of(f)
        u, v = f.p @ a, f.p @ b
        w, h = np.ptp(u) * fine, np.ptp(v) * fine
        rects.append((max(2, min(400, int(math.ceil(w / cell)) + 1)), max(2, min(400, int(math.ceil(h / cell)) + 1))))
    order = sorted(range(len(faces)), key=lambda i: (-rects[i][1], -rects[i][0]))
    x = y = row = 0
    out = [None] * len(faces)
    for i in order:
        w, h = rects[i][0] + 2, rects[i][1] + 2
        if x + w > size:
            x, y, row = 0, y + row, 0
        row = max(row, h)
        if y + h > size:
            return None
        out[i] = (x + 1, y + 1, w - 2, h - 2)
        x += w
    return out


def assemble(faces, places, size):
    """Faces -> channel matrix and triangles."""
    v, t = [], []
    for f, place in zip(faces, places or [None] * len(faces)):
        a, b = frame_of(f)
        u, w = f.p @ a, f.p @ b
        first = len(v)
        if place:
            x, y, pw, ph = place
            lu = x + 0.5 + (u - u.min()) / max(np.ptp(u), 1e-6) * (pw - 1)
            lv = y + 0.5 + (w - w.min()) / max(np.ptp(w), 1e-6) * (ph - 1)
        else:
            lu = lv = np.zeros(len(u))
        for i in range(len(u)):
            art = f.art[i] if f.art is not None else (0.0, 0.0)
            part = f.part[i] if isinstance(f.part, list) else f.part
            # The strokes of the wood texture run along V.
            v.append([*f.p[i], *f.n, w[i] * INK + f.p[0][0] * 0.013, u[i] * INK + f.p[0][1] * 0.017, lu[i] / size, lv[i] / size, *art, 1.0 if f.art is not None else 0.0, part, *f.color, f.glow])
        for i in range(1, len(u) - 1):
            t.append([first, first + i, first + i + 1])
    return np.array(v, np.float32), np.array(t, np.int64)


def shell(hulls):
    """Ink shells, wound inside out. UV4.x: how thick the line is."""
    v, t = [], []
    for p, n, weight, part in hulls:
        first = len(v)
        for i in range(len(p)):
            v.append([*p[i], *n[i], 0, 0, 0, 0, 0, 0, 0, part if not isinstance(part, list) else part[i], weight, 0, 0, 0])
        for i in range(1, len(p) - 1):
            t.append([first, first + i + 1, first + i])
    return np.array(v, np.float32), np.array(t, np.int64)
