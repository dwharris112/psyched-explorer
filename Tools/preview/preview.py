"""Draws the forest outside Unreal, from the same meshes, textures, keyframes and shader text.

These pictures are previews: Unreal has not drawn them. Needs numpy, Pillow, moderngl and g++.
  python Tools/preview/preview.py shot OUT.png --t 0 --pos 0,0 --yaw 20 ...
"""
import argparse
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile

import moderngl
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
CORE = os.path.join(ROOT, "Source", "PsychedExplorer", "Core")
SHADERS = os.path.join(ROOT, "SourceArt", "Shaders")
CHAN = ["WorldSpeed", "Breath", "ShadowDrift", "Warm", "Morph", "Undulate", "GrassWave", "LeafLift", "Stretch", "Flow", "SkyPink",
        "SkyOrange", "SunSize", "Palette", "Faces", "Fog", "Watchers", "Spores", "Birds", "AudioPitch", "OtherAmbience", "Rumble"]

GLSL_HEAD = """#version 330
#define float2 vec2
#define float3 vec3
#define float4 vec4
#define lerp mix
#define frac fract
#define saturate(x) clamp(x, 0.0, 1.0)
#define ddx dFdx
#define ddy dFdy
#define Texture2DSample(T, S, uv) texture(T, uv)
"""


def build(work):
    exe = os.path.join(work, "dump")
    srcs = [os.path.join(CORE, f) for f in ("PsyMesh.cpp", "PsyForest.cpp", "PsyPuppet.cpp")] + [os.path.join(HERE, "dump.cpp")]
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Wshadow", "-Werror", *srcs, "-o", exe], check=True)
    return exe


def load(path):
    b = open(path, "rb").read()
    o, out = 0, []
    while o < len(b):
        name = b[o:o + 32].split(b"\0")[0].decode()
        nv, ni = struct.unpack_from("II", b, o + 32)
        o += 40
        v = np.frombuffer(b, np.float32, nv * 21, o).reshape(nv, 21)
        o += nv * 84
        i = np.frombuffer(b, np.uint32, ni, o)
        o += ni * 4
        out.append((name, v, i))
    return out


def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def src(name):
    return open(os.path.join(SHADERS, name)).read()


class Preview:
    def __init__(self, seed=None, size=(1600, 900), ss=2):
        self.work = tempfile.mkdtemp(prefix="psy")
        exe = build(self.work)
        args = [exe, self.work] + ([str(seed)] if seed else [])
        self.proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.ask("g 0 0")
        self.look = json.load(open(os.path.join(ROOT, "SourceArt", "look.json")))
        self.ctx = moderngl.create_standalone_context(backend="egl")
        self.size, self.ss = size, ss
        w, h = size[0] * ss, size[1] * ss
        self.fbo = self.ctx.framebuffer(self.ctx.texture((w, h), 3), self.ctx.depth_renderbuffer((w, h)))
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.tex = {}
        for n in ("T_InkBark", "T_InkLeaf", "T_InkGround", "T_InkRock", "T_InkCloth", "T_BarkFaces"):
            im = Image.open(os.path.join(ROOT, "SourceArt", "Textures", n + ".png")).convert("RGB")
            t = self.ctx.texture(im.size, 3, im.tobytes())
            t.build_mipmaps()
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            t.anisotropy = 8.0
            self.tex[n] = t
        sh = np.fromfile(os.path.join(self.work, "shadow.bin"), np.uint8)
        r = int(len(sh) ** 0.5)
        self.tex["shadow"] = self.ctx.texture((r, r), 1, sh.tobytes())
        self.tex["shadow"].repeat_x = self.tex["shadow"].repeat_y = False
        self.info = [l.split() for l in open(os.path.join(self.work, "info.txt"))]
        self.make_programs()
        self.forest = [(n, self.vao(v, i, n)) for n, v, i in load(os.path.join(self.work, "forest.bin"))]
        self.witch = [(n, self.char_vao(v, i)) for n, v, i in load(os.path.join(self.work, "witch.bin"))]
        self.watch = [[(n, self.char_vao(v, i)) for n, v, i in load(os.path.join(self.work, f"watcher{k}.bin"))] for k in range(4)]
        g = np.array([[-1, -1], [3, -1], [-1, 3]], np.float32)
        self.skyvao = self.ctx.vertex_array(self.p_sky, [(self.ctx.buffer(g.tobytes()), "2f", "in_p")])

    def ask(self, q):
        self.proc.stdin.write(q + "\n")
        self.proc.stdin.flush()
        return [float(x) for x in self.proc.stdout.readline().split()]

    def make_programs(self):
        common = src("PsycheCommon.hlsl")
        uni = """
uniform float Morph, Breath, Clock, GrassWave, Undulate, LeafLift, Stretch, Palette, Warm, Faces, ShadowDrift, FogDist, FlowPhase, SkyPink, SkyOrange, SunSize;
uniform float BreathAmount, GrassAmount, LooseAmount, SporeAmount, HullWidth, HatchTile, InkAmount, ShadowAmount, FaceAmount, PathAmount, ShadowHalf;
uniform float ForceShade, FogScale, ShadeHere, ShadeAmount, Silhouette, RimAmount;
uniform vec3 Origin, CameraPos, SunDir, ShadowDir, SunTint, ShadeTint, FogColor, ColorA, ColorB, PathColorA, PathColorB, InkColor, InkColorOther, RimColor;
uniform sampler2D HatchTex, FaceTex, ShadowTex;
uniform mat4 VP;
"""
        vs = GLSL_HEAD + uni + common + """
in vec3 in_pos, in_n; in vec2 in_uv, in_d1, in_d2, in_d3; in vec4 in_c;
out vec3 RestPos, Offset, CamRel, VColor; out vec2 UV0; out float VAlpha, FogDepth;
vec3 worldOffset(vec3 Pos, vec3 Normal, vec2 UV0, vec2 D1xy, vec2 D1zD2x, vec2 D2yz, vec3 VColor, float VAlpha) {
""" + src("WorldOffset.hlsl") + """}
void main(){ vec3 o = worldOffset(in_pos, in_n, in_uv, in_d1, in_d2, in_d3, in_c.xyz, in_c.w);
 RestPos=in_pos; Offset=o; UV0=in_uv; VColor=in_c.xyz; VAlpha=in_c.w; vec3 w=in_pos+o; CamRel=w-CameraPos; FogDepth=length(in_pos-CameraPos);
 gl_Position=VP*vec4(w,1.0);}
"""

        def fs(body, decl="in vec3 RestPos, Offset, CamRel, VColor; in vec2 UV0; in float VAlpha, FogDepth;"):
            return GLSL_HEAD + uni + common + decl + "\nout vec3 frag;\nvec3 shade(){\n" + body + """}
void main(){ vec3 c=max(shade(),vec3(0.0)); frag=mix(1.055*pow(c,vec3(1.0/2.4))-0.055, c*12.92, vec3(lessThanEqual(c,vec3(0.0031308))));}
"""
        self.p_world = self.ctx.program(vs, fs(src("WorldColor.hlsl")))
        self.p_water = self.ctx.program(vs, fs(src("WaterColor.hlsl")))
        self.p_outline = self.ctx.program(vs, fs(src("WorldOutline.hlsl")))
        cv = GLSL_HEAD + uni + common + """
uniform mat4 M; uniform float Hull;
in vec3 in_pos, in_n; in vec2 in_uv; in vec4 in_c;
out vec3 CamRel, VColor, Normal; out vec2 UV0; out float VAlpha, FogDepth;
void main(){ vec3 n=normalize(mat3(M)*in_n); vec3 w=(M*vec4(in_pos,1.0)).xyz; w+=n*Hull*clamp(length(w-CameraPos)*0.0014,0.55,5.0);
 Normal=n; CamRel=w-CameraPos; UV0=in_uv; VColor=in_c.xyz; VAlpha=in_c.w; FogDepth=length(CamRel); gl_Position=VP*vec4(w,1.0);}
"""
        d = "in vec3 CamRel, VColor, Normal; in vec2 UV0; in float VAlpha, FogDepth;"
        self.p_char = self.ctx.program(cv, fs(src("CharacterColor.hlsl"), d))
        self.p_charline = self.ctx.program(cv, fs(src("CharacterOutline.hlsl"), d))
        sv = "#version 330\nin vec2 in_p; out vec2 q; void main(){q=in_p; gl_Position=vec4(in_p,0.99999,1.0);}"
        body = src("SkyColor.hlsl")
        self.p_sky = self.ctx.program(sv, GLSL_HEAD + uni + common + "uniform mat3 Basis; in vec2 q; out vec3 frag;\nvec3 shade(vec3 RestPos){\n" + body + """}
void main(){ vec3 c=max(shade(Basis*vec3(q,1.0)),vec3(0.0)); frag=mix(1.055*pow(c,vec3(1.0/2.4))-0.055, c*12.92, vec3(lessThanEqual(c,vec3(0.0031308))));}
""")

    def vao(self, v, i, name):
        # position, normal, uv, d1.xy, d1.z d2.x, d2.yz, colour. Offsets go through half floats and colour
        # through 8 bits, as they do in Unreal.
        half = lambda a: a.astype(np.float16).astype(np.float32)
        col = np.round(np.clip(v[:, 17:21], 0, 1) * 255) / 255
        data = np.concatenate([v[:, 0:6], half(v[:, 15:17]), half(v[:, 9:11]), half(v[:, 11:13]), half(v[:, 13:15]), col], 1).astype(np.float32)
        vb, ib = self.ctx.buffer(data.tobytes()), self.ctx.buffer(i.tobytes())
        prog = {"Water": self.p_water, "Outline": self.p_outline}.get(name, self.p_world)
        fmt = [("3f", "in_pos"), ("3f", "in_n"), ("2f", "in_uv"), ("2f", "in_d1"), ("2f", "in_d2"), ("2f", "in_d3"), ("4f", "in_c")]
        return self.vertex_array(prog, vb, fmt, ib)

    def vertex_array(self, prog, vb, fmt, ib):
        layout, names = [], []
        for f, n in fmt:
            if n in prog:
                layout.append(f)
                names.append(n)
            else:
                layout.append(str(int(f[0]) * 4) + "x")
        return self.ctx.vertex_array(prog, [(vb, " ".join(layout), *names)], ib)

    def char_vao(self, v, i):
        if not len(i):
            return None, None
        data = np.concatenate([v[:, 0:6], v[:, 15:21]], 1).astype(np.float32)
        vb, ib = self.ctx.buffer(data.tobytes()), self.ctx.buffer(i.tobytes())
        fmt = [("3f", "in_pos"), ("3f", "in_n"), ("2f", "in_uv"), ("4f", "in_c")]
        t = i.reshape(-1, 3)
        t = t[v[t[:, 0], 9] == 0]       # triangles that get no outline carry a mark
        return self.vertex_array(self.p_char, vb, fmt, ib), self.vertex_array(self.p_charline, vb, fmt, self.ctx.buffer(t.tobytes()))

    @staticmethod
    def setu(p, **kw):
        for k, v in kw.items():
            if k in p:
                p[k].value = tuple(float(x) for x in v) if isinstance(v, (list, tuple, np.ndarray)) else (v if isinstance(v, int) else float(v))

    def render(self, t, cam, look_at, clock=None, flow=0.0, fov=80, witch=None, origin=(0, 0, 0), only=None, bg=None):
        """t: seconds into the transformation. witch: dict(pos, yaw, pose)."""
        row = self.ask(f"c {t}")
        ch, lk = dict(zip(CHAN, row)), row[len(CHAN):]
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
        ink = self.look["ink"]
        glob = dict(Morph=ch["Morph"], Breath=ch["Breath"], Clock=clock, GrassWave=ch["GrassWave"], Undulate=ch["Undulate"], LeafLift=ch["LeafLift"],
                    Stretch=ch["Stretch"], Palette=ch["Palette"], Warm=ch["Warm"], Faces=ch["Faces"], ShadowDrift=ch["ShadowDrift"], FogDist=lk[12],
                    FlowPhase=flow, SkyPink=ch["SkyPink"], SkyOrange=ch["SkyOrange"], SunSize=ch["SunSize"], ShadowHalf=11000.0, Origin=origin, CameraPos=cam,
                    SunDir=lk[9:12], ShadowDir=[float(x) for x in self.info[0][1:4]], SunTint=lk[0:3], ShadeTint=lk[3:6], FogColor=lk[6:9],
                    InkColor=lin(ink["a"]), InkColorOther=lin(ink["b"]), RimColor=lin(ink["rim"]), HatchTex=0, FaceTex=1, ShadowTex=2)
        for p in (self.p_world, self.p_water, self.p_outline, self.p_char, self.p_charline, self.p_sky):
            self.setu(p, **glob)
            if "VP" in p:
                p["VP"].write(VP)
        self.fbo.use()
        self.ctx.clear(*(bg or (0, 0, 0)))
        self.ctx.disable(moderngl.CULL_FACE)
        if bg is None:
            self.ctx.disable(moderngl.DEPTH_TEST)
            self.p_sky["Basis"].write(np.stack([r * tx, u * ty, f]).astype("f4").tobytes())
            self.skyvao.render()
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.tex["T_BarkFaces"].use(1)
        self.tex["shadow"].use(2)
        zero = dict(BreathAmount=0, GrassAmount=0, LooseAmount=0, SporeAmount=0, HullWidth=0, HatchTile=1, InkAmount=0.8, ShadowAmount=0, FaceAmount=0, PathAmount=0, FogScale=1, ForceShade=0)
        alias = {"CapEdible": "MushroomEdible", "CapPlain": "MushroomCap", "MushStem": "MushroomStem"}
        for name, vao in (self.forest if only is None else []):
            p = vao.program
            if name == "Outline":
                self.ctx.enable(moderngl.CULL_FACE)
                self.setu(p, **{**zero, "HullWidth": 1.0, "BreathAmount": 1.0})
                # Forward faces wind the other way round on hulls, see Forest::add.
                self.ctx.front_face = "ccw" if self.hull_ccw else "cw"
                vao.render()
                self.ctx.disable(moderngl.CULL_FACE)
                continue
            if name == "Water":
                w = self.look["water"]
                self.setu(p, **zero, ColorA=lin(w["a"]), ColorB=lin(w["b"]), PathColorA=lin(w["pale_a"]), PathColorB=lin(w["pale_b"]))
            else:
                m = self.look["materials"][alias.get(name, name)]
                if name == "Spore" and ch["Spores"] <= 0:
                    continue
                self.tex[m["tex"]].use(0)
                self.setu(p, ColorA=lin(m["a"]), ColorB=lin(m["b"]), PathColorA=lin(m.get("path_a", m["a"])), PathColorB=lin(m.get("path_b", m["b"])),
                          PathAmount=m.get("path", 0), InkAmount=m["ink"], ShadowAmount=m.get("shadow", 0), GrassAmount=m.get("grass", 0), LooseAmount=m.get("loose", 0),
                          BreathAmount=m.get("breath", 0), SporeAmount=m.get("spore", 0) * ch["Spores"], FaceAmount=m.get("face", 0), HatchTile=m.get("hatch_tile", 1), HullWidth=0.0,
                          FogScale=m.get("haze", 1))
            vao.render()
        self.tex["T_InkCloth"].use(0)
        if only is None and ch["Watchers"] > 0.001:
            for l in self.info:
                if l[0] == "watcher":
                    x, y, z, k, d1, d2 = float(l[1]), float(l[2]), float(l[3]), int(l[4]), float(l[5]), float(l[6])
                    yaw = math.atan2(cam[1] - y, cam[0] - x)
                    pose = self.ask(f"w {k} {clock} 0 0.05 0")
                    self.puppet(self.watch[k], pose, (x, y, z + d2 - 320 * (1 - ch["Watchers"]) ** 2), yaw, max(0.0, min(1.0, (1 - ch["Watchers"]) * 3.0)), 0.7, 0.35)
        if witch and only is None:
            x, y = witch["pos"][:2]
            gz = self.ask(f"g {x} {y}")[0]
            drift = ch["ShadowDrift"]
            self.ask(f"s {x} {y} {gz} {witch['yaw']} {drift * 0.9 * math.sin(clock * 0.55)} {witch['pose']}")
            n, v, i = load(os.path.join(self.work, "patch.bin"))[0]
            m = self.look["materials"]["Ground"]
            self.tex[m["tex"]].use(0)
            self.setu(self.p_world, **{**zero, "ColorA": lin(m["a"]), "ColorB": lin(m["b"]), "PathColorA": lin(m["path_a"]), "PathColorB": lin(m["path_b"]),
                                       "PathAmount": 1, "InkAmount": m["ink"], "ShadowAmount": 1, "ForceShade": 1})
            self.vao(v, i, n).render()
            self.tex["T_InkCloth"].use(0)
        if witch:
            x, y = witch["pos"][:2]
            g = self.ask(f"g {x} {y}")
            self.puppet(self.witch, self.ask("p " + witch["pose"]), witch["pos"], witch["yaw"], 0.0, 1.0, 0.9, g[4])
        w, h = self.size[0] * self.ss, self.size[1] * self.ss
        im = Image.frombytes("RGB", (w, h), self.fbo.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM)
        return im.resize(self.size, Image.LANCZOS)

    hull_ccw = False

    def puppet(self, parts, pose, pos, yaw, silhouette, rim, hull, shade=0.0):
        R = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
        self.setu(self.p_char, InkAmount=0.95, ShadeHere=shade, ShadeAmount=1.0, Silhouette=silhouette)
        self.setu(self.p_charline, RimAmount=rim, Silhouette=silhouette)
        for k, (name, (vao, line)) in enumerate(parts):
            if vao is None:
                continue
            p = pose[k * 10:k * 10 + 10]
            x, y, z, w = p[3:7]
            q = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                          [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                          [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
            M = np.eye(4)
            M[:3, :3] = R @ q @ np.diag(p[7:10])
            M[:3, 3] = R @ np.array(p[0:3]) + np.array(pos)
            b = M.T.astype("f4").tobytes()
            self.p_char["M"].write(b)
            vao.render()
            if name == "Swirl":
                continue
            self.p_charline["M"].write(b)
            self.setu(self.p_charline, Hull=hull)
            self.ctx.enable(moderngl.CULL_FACE)
            self.ctx.cull_face = "back"
            self.ctx.front_face = "ccw" if not self.hull_ccw else "cw"
            line.render()
            self.ctx.disable(moderngl.CULL_FACE)

    def follow(self, t, xy, yaw_deg, pitch=-12, dist=330, pose="0 0 0 0 -1 0", face=None, clock=None, flow=0.0, **kw):
        """The gameplay camera behind the witch."""
        g = self.ask(f"g {xy[0]} {xy[1]}")
        ch = dict(zip(CHAN, self.ask(f"c {t}")))
        ck = 3.0 + t if clock is None else clock
        origin = kw.pop("origin", (xy[0], xy[1], g[0]))
        z = g[0] + self.ask(f"l {xy[0]} {xy[1]} {ch['Morph']} {ch['Undulate']} {origin[0]} {origin[1]} {ck}")[0]
        yaw, pi = math.radians(yaw_deg), math.radians(pitch)
        d = np.array([math.cos(pi) * math.cos(yaw), math.cos(pi) * math.sin(yaw), math.sin(pi)])
        target = np.array([xy[0], xy[1], z + 120])
        cam = target - d * dist
        w = dict(pos=(xy[0], xy[1], z), yaw=yaw if face is None else math.radians(face), pose=pose)
        return self.render(t, cam, cam + d, clock=clock, flow=flow, witch=w, origin=origin, **kw)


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
