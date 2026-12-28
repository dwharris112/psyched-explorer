"""Draws the forest outside Unreal, from the same model files, textures, curves and shader text.

These pictures are previews: Unreal has not drawn them. Needs numpy, Pillow and moderngl.
  python Tools/preview/preview.py OUT.png --t 0 --pos 0,0 --yaw 20 ...
"""
import argparse
import glob
import json
import math
import os
import sys

import moderngl
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
SHADERS = os.path.join(ROOT, "SourceArt", "Shaders")
sys.path.insert(0, os.path.join(ROOT, "Content", "Python"))
sys.dont_write_bytecode = True
import psyche_files  # noqa: E402
import psyche_shadow  # noqa: E402
import psyche_evening  # noqa: E402

GLSL_HEAD = """#version 330
#define float2 vec2
#define float3 vec3
#define float4 vec4
#define lerp mix
#define frac fract
#define atan2 atan
#define saturate(x) clamp(x, 0.0, 1.0)
#define ddx dFdx
#define ddy dFdy
#define Texture2DSample(T, S, uv) texture(T, uv)
#define Texture2DSampleLevel(T, S, uv, l) textureLod(T, uv, l)
"""


def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def src(name):
    return open(os.path.join(SHADERS, name)).read()


def matrix(model):
    m = np.array([model.column(k) for k in range(psyche_files.CHANNELS)], np.float32).T
    return m, np.array(model.corners(), np.uint32).reshape(-1, 3)


class Ground:
    """What a downward line trace against one of the ground meshes would hit."""

    def __init__(self, model):
        m, t = matrix(model)
        self.p, self.cells, self.size = m[:, :3].astype(float), {}, 250.0
        for k, tri in enumerate(t):
            q = self.p[tri]
            lo, hi = np.floor(q.min(0)[:2] / self.size).astype(int), np.floor(q.max(0)[:2] / self.size).astype(int)
            for i in range(lo[0], hi[0] + 1):
                for j in range(lo[1], hi[1] + 1):
                    self.cells.setdefault((i, j), []).append(tri)

    def hit(self, x, y):
        for tri in self.cells.get((math.floor(x / self.size), math.floor(y / self.size)), ()):
            a, b, c = self.p[tri]
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / den
            v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / den
            if min(u, v, 1 - u - v) > -1e-6:
                n = np.cross(b - a, c - a)
                n = n / np.linalg.norm(n) * (1 if n[2] > 0 else -1)
                return a[2] * u + b[2] * v + c[2] * (1 - u - v), n
        return 0.0, np.array([0.0, 0.0, 1.0])


class World:
    """Everything about the game that can be known without drawing it."""

    def __init__(self):
        self.info = json.load(open(os.path.join(ROOT, "SourceArt", "forest.json")))
        packs = {m.name: m for m in psyche_files.read(os.path.join(ROOT, "SourceArt", "Forest", "Collision.mesh"))}
        self.rest, self.middle, self.other = (Ground(packs["Collision" + n]) for n in ("Ground", "GroundMiddle", "GroundOther"))

    def curve(self, name, t):
        k = self.info["curves"][name]
        return float(np.interp(t, [a for a, _ in k], [b for _, b in k]))

    def look(self, t):
        a, b = self.info["looks"]
        fog, sun = self.curve("Fog", t), self.curve("SunSize", t)
        out = {n: (1 - fog) * np.array(a[n]) + fog * np.array(b[n]) for n in ("SunTint", "ShadeTint", "FogColor", "FogDist")}
        d = (1 - sun) * np.array(a["SunDir"]) + sun * np.array(b["SunDir"])
        out["SunDir"] = d / np.linalg.norm(d)
        return out

    def under(self, x, y, morph, undulate, origin, clock):
        """Ground at rest, its drawn slope, its rise from the morph, and the whole rise."""
        (z0, n0), (z1, n1), (z2, n2) = self.rest.hit(x, y), self.middle.hit(x, y), self.other.hit(x, y)
        m = min(1.0, max(0.0, morph * 1.3 - 0.3 * min(1.0, math.hypot(x - origin[0], y - origin[1]) / 12000)))
        m = m * m * (3 - 2 * m)
        a, b = 4 * m * (1 - m), m * (2 * m - 1)
        g = [-n[:2] / n[2] for n in (n0, n1, n2)]
        slope = g[0] + a * (g[1] - g[0]) + b * (g[2] - g[0])
        rise = a * (z1 - z0) + b * (z2 - z0)
        swell = math.sin(x * 0.0038 + clock * 0.9) * math.cos(y * 0.0032 - clock * 0.7) + 0.45 * math.sin((x + y) * 0.0044 + clock * 1.35)
        return z0, slope, rise, rise + undulate * 38 * swell


class Numbers(dict):
    """Does the sums of the game's logic with plain numbers."""
    get = dict.__getitem__
    get4 = dict.__getitem__
    def set4(self, name, *v): self[name] = tuple(float(x) for x in v)
    def add(self, a, b): return a + b
    def sub(self, a, b): return a - b
    def mul(self, a, b): return a * b
    def div(self, a, b): return a / b
    def sin(self, a): return math.sin(a)
    def cos(self, a): return math.cos(a)
    def clamp(self, v, a, b): return max(a, min(b, v))


class Preview(World):
    shade_at, evening, shy = (-2300.0, 5000.0, 5000.0), 0.0, 950.0
    extra_forest, replaced = [], ()        # models that other scripts put in the place of some of the forest

    def __init__(self, size=(1600, 900), ss=2):
        super().__init__()
        self.art = json.load(open(os.path.join(ROOT, "SourceArt", "look.json")))
        self.ctx = moderngl.create_standalone_context(backend="egl")
        self.size, self.ss = size, ss
        w, h = size[0] * ss, size[1] * ss
        self.fbo = self.ctx.framebuffer(self.ctx.texture((w, h), 3), self.ctx.depth_renderbuffer((w, h)))
        self.tex = {}
        for f in glob.glob(os.path.join(ROOT, "SourceArt", "Textures", "*.png")):
            im = Image.open(f).convert("RGB")
            n = os.path.splitext(os.path.basename(f))[0]
            t = self.ctx.texture(im.size, 3, im.tobytes())
            if n in ("T_ForestMap", "T_QuestShade"):
                t.repeat_x = t.repeat_y = False
            else:
                t.build_mipmaps()
                t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
                t.anisotropy = 8.0
            self.tex[n] = t
        self.make_programs()
        self.forest = []
        for f in sorted(glob.glob(os.path.join(ROOT, "SourceArt", "Forest", "*.mesh"))) + self.extra_forest:
            for m in psyche_files.read(f):
                if m.material and m.material != "Sky" and m.name not in self.replaced:
                    self.forest.append((m.material, self.vao(m)))
        g = np.array([[-1, -1], [3, -1], [-1, 3]], np.float32)
        self.skyvao = self.ctx.vertex_array(self.p["Sky"], [(self.ctx.buffer(g.tobytes()), "2f", "in_p")])

    def make_programs(self):
        common = src("PsycheCommon.hlsl") + src("PsycheRigTable.hlsl") + src("PsycheRig.hlsl")
        uni = """
uniform float Morph, Breath, Clock, GrassWave, Undulate, LeafLift, Stretch, Palette, Warm, Faces, ShadowDrift, FogDist, FlowPhase, SkyPink, SkyOrange, SunSize, Watchers, Lift;
uniform float Evening, ShyAt, BreathAmount, GrassAmount, LooseAmount, SporeAmount, HullWidth, HatchTile, InkAmount, ShadowAmount, FaceAmount, PathAmount, ShadowHalf, EatAmount;
uniform float FogScale, ShadeAmount, RimAmount, Yaw;
uniform vec3 CameraPos, SunDir, ShadowDir, SunTint, ShadeTint, FogColor, ColorA, ColorB, PathColorA, PathColorB, InkColor, InkColorOther, RimColor, PlayerPos;
uniform float OnWood;
uniform vec4 PoseA, PoseB, PoseC, PoseD, PoseE, PoseF, PoseG, PoseH, ShadeWay, ShadeA, ShadeB, ShadeC, ShadeD, GroundInfo, Eaten, Origin;
uniform sampler2D HatchTex, FaceTex, ShadowTex, ShadeTex;
uniform vec3 ShadeAt;
uniform mat4 VP;
"""
        vin = """
in vec3 in_pos, in_n; in vec2 in_uv0, in_uv1, in_uv2, in_uv3, in_uv4, in_uv5;
out vec3 RestPos, Offset, CamRel, VColor, Normal; out vec2 UV0; out float VAlpha, FogDepth;
vec3 turned(vec3 v) { return vec3(v.x * cos(Yaw) - v.y * sin(Yaw), v.x * sin(Yaw) + v.y * cos(Yaw), v.z); }
"""
        args = "vec3 Pos, vec3 Normal, vec2 UV0, vec2 UV1, vec2 UV2, vec2 UV3, vec3 VColor, float VAlpha"

        def fn(name, file, extra=""):
            return "vec3 %s(%s%s) {\n%s}\n" % (name, args, extra, src(file))
        call = "in_pos, in_n, in_uv0, in_uv1, in_uv2, in_uv3, vec3(in_uv4, in_uv5.x), in_uv5.y"
        out = " UV0=in_uv0; VColor=vec3(in_uv4, in_uv5.x); VAlpha=in_uv5.y; Normal=in_n; RestPos=in_pos;\n"
        world_offset = fn("offset", "WorldOffset.hlsl").replace("D1xy", "UV1").replace("D1zD2x", "UV2").replace("D2yz", "UV3")
        vs = {
            "World": world_offset + "void main(){" + out + " Offset=offset(" + call + "); vec3 w=in_pos+Offset; CamRel=w-CameraPos; FogDepth=length(in_pos-CameraPos); gl_Position=VP*vec4(w,1.0);}",
            "Watchers": fn("offset", "WatcherOffset.hlsl") + "void main(){" + out + " Offset=offset(" + call + "); vec3 w=in_pos+Offset; CamRel=w-CameraPos; FogDepth=length(CamRel); gl_Position=VP*vec4(w,1.0);}",
            "Witch": fn("offset", "WitchOffset.hlsl").replace("CamRel", "Away") + "void main(){" + out
                     + " vec3 w=PlayerPos+turned(in_pos+offset(" + call + "))+vec3(0.0,0.0,Lift); Normal=turned(in_n); CamRel=w-CameraPos; FogDepth=length(CamRel); gl_Position=VP*vec4(w,1.0);}",
            "WitchShadow": fn("pose", "WitchShadowOffset.hlsl") + "vec3 place(vec3 Posed, vec3 Rest, vec2 UV1) {\n" + src("WitchShadowPlace.hlsl") + "}\nvoid main(){" + out
                     + " vec3 r=turned(in_pos); vec3 o=place(turned(pose(" + call + ")), r, in_uv1); RestPos=r+o; vec3 w=PlayerPos+r+o; CamRel=w-CameraPos; FogDepth=length(CamRel); gl_Position=VP*vec4(w,1.0);}",
        }
        vs["Witch"] = vs["Witch"].replace("length(Away)", "length(PlayerPos-CameraPos)")

        def fs(body, extra=""):
            return (GLSL_HEAD + uni + common + "in vec3 RestPos, Offset, CamRel, VColor, Normal; in vec2 UV0; in float VAlpha, FogDepth;\nout vec3 frag;\n" + extra + "vec3 shade(){\n" + body
                    + "}\nvoid main(){ vec3 c=max(shade(),vec3(0.0)); frag=mix(1.055*pow(c,vec3(1.0/2.4))-0.055, c*12.92, vec3(lessThanEqual(c,vec3(0.0031308))));}\n")
        shade = "float shadeHere(){\n" + src("ShadeHere.hlsl") + "}\n"
        witch = "float ShadeHere=shadeHere(); float Silhouette=0.0;\n"
        watcher = "float ShadeHere=0.0; float Silhouette=clamp((1.0-Watchers)*3.0,0.0,1.0);\n"
        jobs = {"World": ("World", "WorldColor.hlsl", "", ""), "Water": ("World", "WaterColor.hlsl", "", ""), "Outline": ("World", "WorldOutline.hlsl", "", ""),
                "Witch": ("Witch", "CharacterColor.hlsl", witch, shade), "WitchInk": ("Witch", "CharacterOutline.hlsl", "float Silhouette=0.0;\n", ""),
                "Watchers": ("Watchers", "CharacterColor.hlsl", watcher, ""), "WatchersInk": ("Watchers", "CharacterOutline.hlsl", watcher, ""),
                "WitchShadow": ("WitchShadow", "WitchShadowColor.hlsl", "vec3 Spot=RestPos;\n", "")}
        self.p = {n: self.ctx.program(GLSL_HEAD + uni + common + vin + vs[v], fs(pre + src(f), extra)) for n, (v, f, pre, extra) in jobs.items()}
        sv = "#version 330\nin vec2 in_p; out vec2 q; void main(){q=in_p; gl_Position=vec4(in_p,0.99999,1.0);}"
        self.p["Sky"] = self.ctx.program(sv, GLSL_HEAD + uni + common + "uniform mat3 Basis; in vec2 q; out vec3 frag;\nvec3 shade(vec3 RestPos){\n" + src("SkyColor.hlsl") + """}
void main(){ vec3 c=max(shade(Basis*vec3(q,1.0)),vec3(0.0)); frag=mix(1.055*pow(c,vec3(1.0/2.4))-0.055, c*12.92, vec3(lessThanEqual(c,vec3(0.0031308))));}
""")

    def vao(self, model):
        m, t = matrix(model)
        vb, ib = self.ctx.buffer(m.tobytes()), self.ctx.buffer(t.tobytes())
        fmt = [("3f", "in_pos"), ("3f", "in_n")] + [("2f", "in_uv%d" % k) for k in range(6)]
        name = model.material

        def make(prog):
            layout, names = [], []
            for f, n in fmt:
                layout.append(f if n in prog else str(int(f[0]) * 4) + "x")
                names += [n] if n in prog else []
            return self.ctx.vertex_array(prog, [(vb, " ".join(layout), *names)], ib)
        made = {name: make(self.p.get(name, self.p["World"]))}
        if name == "Witch":
            made["WitchShadow"] = make(self.p["WitchShadow"])
        return made

    @staticmethod
    def setu(p, **kw):
        for k, v in kw.items():
            if k in p:
                p[k].value = tuple(float(x) for x in v) if isinstance(v, (list, tuple, np.ndarray)) else (v if isinstance(v, int) else float(v))

    def shadow(self, x, y, feet, look, origin, clock, inside):
        """The ground under her shadow, measured as in the game."""
        b = Numbers(ShadowDrift=look["ShadowDrift"], Clock=clock, Inside=inside, Evening=self.evening)

        def under(px, py):
            z, slope, rise, _ = self.under(px, py, look["Morph"], 0.0, origin, clock)
            return z + rise, slope[0], slope[1]
        psyche_shadow.fall(b, self.info["sun"], x, y, feet, under)
        return {n: b[n] for n in psyche_shadow.STATE4}

    def render(self, t, cam, look_at, clock=None, flow=0.0, fov=80, witch=None, origin=(0, 0, 0), eaten=None, only=None, bg=None, watched_from=None):
        """t: seconds into the transformation. witch: dict(pos, yaw, a, b, c ... h), a to h as PoseA to PoseH."""
        clock = 3.0 + t if clock is None else clock
        cam, look_at = np.array(cam, float), np.array(look_at, float)
        f = look_at - cam
        f /= np.linalg.norm(f)
        r = np.cross([0, 0, 1], f)      # +Y is right when looking along +X, as in Unreal
        r /= np.linalg.norm(r)
        u = np.cross(f, r)
        asp = self.size[0] / self.size[1]
        tx = math.tan(math.radians(fov) / 2)
        ty = tx / asp
        n, fa = 8.0, 200000.0
        V = np.eye(4)
        V[0, :3], V[1, :3], V[2, :3] = r, u, f
        V[:3, 3] = -V[:3, :3] @ cam
        P = np.zeros((4, 4))
        P[0, 0], P[1, 1], P[2, 2], P[2, 3], P[3, 2] = 1 / tx, 1 / ty, (fa + n) / (fa - n), -2 * fa * n / (fa - n), 1
        VP = (P @ V).T.astype("f4").tobytes()
        ink = self.art["ink"]
        ch = {k: self.curve(k, t) for k in self.info["curves"]}
        glob_ = {k: ch[k] for k in ("Morph", "Breath", "GrassWave", "Undulate", "LeafLift", "Stretch", "Palette", "Warm", "Faces", "ShadowDrift", "SkyPink", "SkyOrange", "SunSize", "Watchers")}
        w = witch or dict(pos=tuple(cam), yaw=0.0, a=(0, 0, 0, 0), b=(-1, 0))
        x, y = w["pos"][:2]
        z0, slope, rise, lift = self.under(x, y, ch["Morph"], ch["Undulate"], origin, clock)
        feet = (x, y, z0 + (w["pos"][2] if len(w["pos"]) > 2 and witch else 0.0))
        if watched_from:
            feet = (*watched_from, z0)
        glob_.update(self.look(t))
        glob_.update(psyche_evening.looks(self.evening, ch["Palette"], {n: glob_[n] for n in ("SunTint", "ShadeTint", "FogColor", "SunDir", "SunSize")}))
        glob_.update(Clock=clock, FlowPhase=flow, ShadowHalf=self.info["map_half"], Origin=(*origin[:2], 0, 0), CameraPos=cam, ShadowDir=self.info["sun"], InkColor=lin(ink["a"]),
                     InkColorOther=lin(ink["b"]), RimColor=lin(ink["rim"]), HatchTex=0, FaceTex=1, ShadowTex=2, ShadeTex=3, ShadeAt=self.shade_at, Evening=self.evening, ShyAt=self.shy, Lift=lift, PlayerPos=feet, Yaw=w["yaw"], PoseA=w["a"], PoseB=(*w["b"], 0, 0)[:4], PoseC=w.get("c", (0, 0, 0, 0)), PoseD=w.get("d", (0, 0, 0, 0)), PoseE=w.get("e", (0, 0, 0, 0)), PoseF=w.get("f", (0, 0, 0, 0)), PoseG=w.get("g", (0, 0, 0, 0)), PoseH=w.get("h", (0, 0, 0, 0)), OnWood=w.get("wood", 0.0),
                     **self.shadow(x, y, feet[2], ch, origin, clock, w.get("inside", 0.0)), GroundInfo=(*slope, rise, min(z0 - feet[2], 0.0)), Eaten=(*eaten[:3], 1.0) if eaten else (0, 0, 0, 0))
        for p in self.p.values():
            self.setu(p, **glob_)
            if "VP" in p:
                p["VP"].write(VP)
        self.fbo.use()
        self.ctx.clear(*(bg or (0, 0, 0)))
        self.ctx.disable(moderngl.CULL_FACE | moderngl.DEPTH_TEST)
        if bg is None:
            self.p["Sky"]["Basis"].write(np.stack([r * tx, u * ty, f]).astype("f4").tobytes())
            self.skyvao.render()
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.tex["T_BarkFaces"].use(1)
        self.tex["T_ForestMap"].use(2)
        self.tex["T_QuestShade"].use(3)
        zero = dict(BreathAmount=0, GrassAmount=0, LooseAmount=0, SporeAmount=0, HullWidth=0, HatchTile=1, InkAmount=0.8, ShadowAmount=0, FaceAmount=0, PathAmount=0, FogScale=1, EatAmount=0)
        g = self.art["materials"]["Ground"]
        ground = dict(ColorA=lin(g["a"]), ColorB=lin(g["b"]), PathColorA=lin(g["path_a"]), PathColorB=lin(g["path_b"]), InkAmount=g["ink"])
        for name, vaos in self.forest:
            figure = name in ("Witch", "WitchInk", "Watchers", "WatchersInk")
            if (only and name not in only) or (name.startswith("Witch") and not witch):
                continue
            for part, vao in vaos.items():
                p = vao.program
                cull = part in ("Outline", "WitchInk", "WatchersInk")
                (self.ctx.enable if cull else self.ctx.disable)(moderngl.CULL_FACE)
                self.ctx.front_face = "ccw"
                if part == "Outline":
                    self.setu(p, **{**zero, "HullWidth": 1.0, "BreathAmount": 1.0})
                elif part == "WitchShadow":
                    if only:
                        continue
                    self.tex[g["tex"]].use(0)
                    self.setu(p, **ground)
                elif figure:
                    self.tex["T_InkCloth"].use(0)
                    mine = name.startswith("Witch")
                    self.setu(p, InkAmount=0.95, ShadeAmount=1.0 if mine else 0.0, RimAmount=1.0 if mine else 0.7, HullWidth=(0.9 if mine else 0.35) if cull else 0.0)
                elif name == "Water":
                    c = self.art["water"]
                    self.setu(p, **zero, ColorA=lin(c["a"]), ColorB=lin(c["b"]), PathColorA=lin(c["pale_a"]), PathColorB=lin(c["pale_b"]))
                else:
                    m = self.art["materials"][name]
                    if name == "Mote" and ch["Spores"] <= 0:
                        continue
                    self.tex[m["tex"]].use(0)
                    self.setu(p, ColorA=lin(m["a"]), ColorB=lin(m["b"]), PathColorA=lin(m.get("path_a", m["a"])), PathColorB=lin(m.get("path_b", m["b"])),
                              PathAmount=m.get("path", 0), InkAmount=m["ink"], ShadowAmount=m.get("shadow", 0), GrassAmount=m.get("grass", 0), LooseAmount=m.get("loose", 0),
                              BreathAmount=m.get("breath", 0), SporeAmount=m.get("spore", 0) * ch["Spores"], FaceAmount=m.get("face", 0), HatchTile=m.get("hatch_tile", 1), HullWidth=0.0,
                              FogScale=m.get("haze", 1), EatAmount=m.get("eat", 0))
                vao.render()
        self.more(glob_, VP, dict(right=r, up=u, ahead=f, tx=tx, ty=ty))
        wd, h = self.size[0] * self.ss, self.size[1] * self.ss
        im = Image.frombytes("RGB", (wd, h), self.fbo.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM)
        return im.resize(self.size, Image.LANCZOS)

    def more(self, values, view, eye):
        """Room for what other scripts add to the picture."""

    def follow(self, t, pos, yaw, pitch=-8, dist=340, face=None, a=None, b=(-1, 0), clock=None, flow=0.0, origin=(0, 0, 0), jump=0.0, **kw):
        """The game's own camera: behind the witch, looking along yaw and pitch (degrees)."""
        clock = 3.0 + t if clock is None else clock
        x, y = pos
        z0, _, _, lift = self.under(x, y, self.curve("Morph", t), self.curve("Undulate", t), origin, clock)
        cy, cp = math.radians(yaw), math.radians(pitch)
        d = np.array([math.cos(cp) * math.cos(cy), math.cos(cp) * math.sin(cy), math.sin(cp)])
        eye = np.array([x, y, z0 + jump + lift + 120.0]) - d * dist
        low = self.under(eye[0], eye[1], self.curve("Morph", t), self.curve("Undulate", t), origin, clock)
        eye[2] = max(eye[2], low[0] + low[3] + 25)
        w = dict(pos=(x, y, jump), yaw=math.radians(yaw if face is None else face), a=a or (1, 0, 0, 0), b=b)
        return self.render(t, eye, eye + d, clock=clock, flow=flow, witch=w, origin=origin, **kw)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--t", type=float, default=0)
    ap.add_argument("--pos", default="0,0")
    ap.add_argument("--yaw", type=float, default=20)
    ap.add_argument("--pitch", type=float, default=-8)
    ap.add_argument("--size", default="1600x900")
    a = ap.parse_args()
    pv = Preview(size=tuple(int(x) for x in a.size.split("x")))
    pv.follow(a.t, [float(x) for x in a.pos.split(",")], a.yaw, a.pitch).save(a.out)
