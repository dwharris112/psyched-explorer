"""The preview with the cabin, the journal and everything else from SourceArt/Home in it.

These pictures are previews: Unreal has not drawn them.
"""
import json
import os

import math

import moderngl
import numpy as np
from PIL import Image

from preview import GLSL_HEAD, ROOT, Ground, Preview, lin, psyche_files, src

HOME = os.path.join(ROOT, "SourceArt", "Home")
STATE = {"DoorOpen": 0.0, "Rock": 0.0, "Taken": 0.0, "Shelf1": 0.0, "Fire": 1.0, "Inside": 0.0, "HomeTime": 7.0}
BOOK = {"BookUp": 0.0, "BookOpen": 1.0, "Turn": 0.0, "PageFrom": 0.0, "PageTo": 0.0, "Marked": 0.0, "Hover": -1.0, "Zoom": 0.0, "ZoomX": 0.0, "ZoomY": 0.0, "CursorX": 5.0, "CursorY": -6.0,
        "Stage1": 0.0, "Choice1": 0.0, "MapSeen": 1.0, "Tag": 0.0, "TagUp": 0.0, "Thought": 0.0, "ThoughtUp": 0.0, "PageBlur": 0.5}

UNIFORMS = """
uniform float Morph, Undulate, Stretch, Clock, Palette, FogDist, HullWidth, HatchTile, InkAmount, Kind, DoorOpen, Rock, HomeTime, Shown, Fire, Inside, Hide, OneSided, Opening, Dapple;
uniform vec3 CameraPos, SunDir, SunTint, ShadeTint, FogColor, InkColor, InkColorOther, PlayerPos, Pivot, Facing;
uniform vec4 Eaten;
uniform sampler2D HatchTex, LightTex, ArtTex;
uniform mat4 VP;
"""
VARY = "vec3 RestPos, CamRel, VColor, Normal; %s vec2 UV0, UV1, UV2, UV3; %s float VAlpha, FogDepth;\n"
OUT = "void main(){ vec3 c=max(shade(),vec3(0.0)); frag=vec4(mix(1.055*pow(c,vec3(1.0/2.4))-0.055, c*12.92, vec3(lessThanEqual(c,vec3(0.0031308)))), 1.0);}\n"


BOOK_UNIFORMS = "uniform float Clock, %s;\nuniform vec3 SunTint, CameraPos, EyeRight, EyeUp, EyeAhead;\nuniform sampler2D HatchTex, PagesA, PagesB, MapTex, ArtTex, WordsTex;\nuniform mat4 VP;\n" % ", ".join(BOOK)


class Floors:
    """The ground with the floor of the house, the porch and the steps on it, as a line from above meets them."""

    def __init__(self, ground, packs, _):
        self.ground, self.floor = ground, Ground(packs["CollisionGroundHome"])

    def hit(self, x, y):
        a, b = self.ground.hit(x, y), self.floor.hit(x, y)
        return b if b[0] and b[0] > a[0] else a


class HomePreview(Preview):
    def __init__(self, *a, **k):
        self.home = json.load(open(os.path.join(ROOT, "SourceArt", "home.json")))
        self.replaced, self.extra_forest = set(self.home["replaces"]), [os.path.join(HOME, "Clearing.mesh")]
        super().__init__(*a, **k)
        im = Image.open(os.path.join(HOME, "T_ForestMap.png")).convert("RGB")
        self.tex["T_ForestMap"] = self.ctx.texture(im.size, 3, im.tobytes())
        self.tex["T_ForestMap"].repeat_x = self.tex["T_ForestMap"].repeat_y = False
        packs = {m.name: m for m in psyche_files.read(os.path.join(HOME, "Solid.mesh"))}
        self.rest, self.middle, self.other = Floors(self.rest, packs, 0), Floors(Ground(packs["CollisionGroundMiddleb"]), packs, 0), Floors(Ground(packs["CollisionGroundOtherb"]), packs, 0)
        self.state, self.someone = dict(STATE), True
        for n in ("T_HomeLight",):
            if n in self.tex:
                self.tex[n].filter = (moderngl.LINEAR, moderngl.LINEAR)
        common = src("PsycheCommon.hlsl")
        vs = (GLSL_HEAD + UNIFORMS + common + "in vec3 in_pos, in_n; in vec2 in_uv0, in_uv1, in_uv2, in_uv3, in_uv4, in_uv5;\nout " + VARY % ("out", "out")
              + "vec3 offset(vec3 Pos, vec3 Normal, float Part, float Line) {\n" + src("HomeOffset.hlsl") + "}\n"
              + "void main(){ RestPos=in_pos; Normal=in_n; VColor=vec3(in_uv4, in_uv5.x); VAlpha=in_uv5.y; UV0=in_uv0; UV1=in_uv1; UV2=in_uv2; UV3=in_uv3;"
              + " vec3 w=in_pos+offset(in_pos, in_n, in_uv3.y, in_uv4.x); CamRel=w-CameraPos; FogDepth=length(in_pos-CameraPos); gl_Position=VP*vec4(w,1.0);}")
        head = GLSL_HEAD + UNIFORMS + common + "in " + VARY % ("in", "in") + "out vec4 frag;\nfloat mask(){\n" + src("HomeMask.hlsl") + "}\nvec3 shade(){\nif (mask() < 0.5) discard;\n"
        self.hp = {n: self.ctx.program(vs, head + src(f) + "}\n" + OUT) for n, f in (("Home", "HomeColor.hlsl"), ("HomeInk", "HomeInkColor.hlsl"), ("HomeRay", "HomeRayColor.hlsl"))}
        self.rooms = []
        self.book = dict(BOOK)
        for f in ("T_JournalA.jpg", "T_JournalB.jpg"):
            im = Image.open(os.path.join(ROOT, "SourceArt", "Textures", f)).convert("RGB")
            t = self.ctx.texture(im.size, 3, im.tobytes())
            t.build_mipmaps()
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            self.tex[f[:-4]] = t
        for n in ("T_JournalMap", "T_Words"):
            self.tex[n].filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.tex["T_JournalMap"].filter = (moderngl.NEAREST, moderngl.NEAREST)
        vs = (GLSL_HEAD + BOOK_UNIFORMS + "in vec3 in_pos, in_n; in vec2 in_uv0, in_uv1, in_uv2, in_uv3, in_uv4, in_uv5;\nout vec3 VColor; out vec2 UV0, Where, Art, Look; out float Along;\nvec3 seen(vec3 Pos, vec2 Where) {\n%s}\n"
              + "void main(){ VColor=vec3(in_uv4, in_uv5.x); UV0=in_uv0; Where=in_uv1; Art=in_uv2; Look=in_uv3; Along=in_pos.x/20.0; vec3 e=seen(in_pos, in_uv1);"
              + " gl_Position=VP*vec4(CameraPos+EyeRight*e.x+EyeUp*e.y+EyeAhead*e.z,1.0);}")
        inn = GLSL_HEAD + BOOK_UNIFORMS + "in vec3 VColor; in vec2 UV0, Where, Art, Look; in float Along; out vec4 frag;\n"
        self.bp = {"Journal": self.ctx.program(vs % src("JournalOffset.hlsl"), inn + "vec3 shade(){\n" + src("JournalColor.hlsl") + "}\n" + OUT),
                   "Slips": self.ctx.program(vs % src("SlipOffset.hlsl"), inn + "float cut(){\n" + src("SlipMask.hlsl") + "}\nvec3 shade(){\nif (cut() < 0.5) discard;\n" + src("SlipColor.hlsl") + "}\n" + OUT)}
        self.pages = [(m.name, self.plain_vao(m, self.bp[m.name])) for m in psyche_files.read(os.path.join(HOME, "Journal.mesh"))]
        for m in psyche_files.read(os.path.join(HOME, "Cabin.mesh")):
            self.rooms.append((m.name, m.material, self.plain_vao(m, self.hp[m.material])))

    def plain_vao(self, model, prog):
        m = np.array([model.column(k) for k in range(psyche_files.CHANNELS)], np.float32).T
        t = np.array(model.corners(), np.uint32)
        fmt = [("3f", "in_pos"), ("3f", "in_n")] + [("2f", "in_uv%d" % k) for k in range(6)]
        layout = " ".join(f if n in prog else str(int(f[0]) * 4) + "x" for f, n in fmt)
        return self.ctx.vertex_array(prog, [(self.ctx.buffer(m.tobytes()), layout, *(n for _, n in fmt if n in prog))], self.ctx.buffer(t.tobytes()))

    def more(self, values, view, eye):
        st = self.state
        self.tex["T_InkWood"].use(0)
        self.tex["T_HomeLight"].use(1)
        self.tex["T_HomeArt"].use(2)
        for p in self.hp.values():
            self.setu(p, **values)
            self.setu(p, HatchTex=0, LightTex=1, ArtTex=2, **st)
            p["VP"].write(view)
        rays = []
        for name, material, vao in self.rooms:
            ink = material == "HomeInk"
            look = {"Kind": 0, "Hide": 0, "OneSided": 0, "Opening": 0, "Dapple": 0.35, "Pivot": (0, 0, 0), "Facing": (1, 0, 0), "HatchTile": 1.0, "InkAmount": 0.75, "HullWidth": 1.0 if ink else 0.0,
                    "Shown": st["Taken"] if name.startswith("HomeDeskJournal") else st["Shelf1"], **self.home["looks"].get(name[:-3] if ink else name, {})}
            if ink:
                look["OneSided"] = 0
            if not self.someone:
                look["Opening"] = 0
            (self.ctx.enable if ink else self.ctx.disable)(moderngl.CULL_FACE)
            self.setu(vao.program, **look)
            if material == "HomeRay":
                rays.append(vao)
                continue
            vao.render()
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.ONE, moderngl.ONE
        self.fbo.depth_mask = False
        for vao in rays:
            vao.render()
        self.fbo.depth_mask = True
        self.ctx.disable(moderngl.BLEND)

        for k, n in enumerate(("T_InkCloth", "T_JournalA", "T_JournalB", "T_JournalMap", "T_HomeArt", "T_Words")):
            self.tex[n].use(k)
        for name, vao in self.pages:
            p = vao.program
            self.setu(p, HatchTex=0, PagesA=1, PagesB=2, MapTex=3, ArtTex=4, WordsTex=5, EyeRight=eye["right"], EyeUp=eye["up"], EyeAhead=eye["ahead"],
                      **{k: values[k] for k in ("Clock", "SunTint", "CameraPos")}, **self.book)
            p["VP"].write(view)
            vao.render()

    def out(self, x, y, z=0.0):
        """From the home's own space to the forest."""

        s = self.home["site"]
        a = math.radians(s["yaw"])
        return s["at"][0] + x * math.cos(a) - y * math.sin(a), s["at"][1] + x * math.sin(a) + y * math.cos(a), s["at"][2] + z

    def shot(self, eye, to, fov=70, inside=None, witch=None, t=0.0, **k):
        """eye and to in the home's space."""
        self.state["Inside"] = float(inside if inside is not None else abs(eye[0]) < 290 and abs(eye[1]) < 340 and eye[2] < 420)
        self.someone = witch is not None
        return self.render(t, self.out(*eye), self.out(*to), fov=fov, witch=witch, **k)


if __name__ == "__main__":
    import sys
    pv = HomePreview(size=(960, 540), ss=2)
    shots = [((900, -560, 210), (120, 20, 150), 62), ((1000, 420, 330), (100, 0, 130), 60), ((250, -240, 190), (-120, 220, 80), 85), ((230, 280, 200), (-120, -240, 70), 85),
             ((-60, 60, 180), (-20, 330, 90), 70), ((-200, -160, 210), (280, 170, 60), 85)]
    ims = [pv.shot(a, b, f) for a, b, f in shots]
    o = Image.new("RGB", (1920, 1620))
    for i, im in enumerate(ims):
        o.paste(im, (i % 2 * 960, i // 2 * 540))
    o.save(sys.argv[1])
