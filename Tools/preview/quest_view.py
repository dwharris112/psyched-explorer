"""The preview with the first quest in it: its things, its people and the slips of paper they speak on.

These pictures are previews: Unreal has not drawn them.
"""
import json
import os
import sys

import moderngl
import numpy as np
from PIL import Image

from home_view import BOOK_UNIFORMS, OUT, HomePreview
from preview import GLSL_HEAD, ROOT, lin, psyche_files, src

QUEST = os.path.join(ROOT, "SourceArt", "Quest")
sys.path.insert(0, os.path.join(ROOT, "Tools", "quest"))
import where  # noqa: E402

UNI = """
uniform float Morph, Undulate, Clock, FogDist, HullWidth, InkAmount, ShowAt, ShowFrom, ShowTo, ShakeAt, Floats, Everywhere, FogScale, Who, Falls, FallLate, Drifts, Carried, Facing, Lift, Idle, Crowd, Many, Company, ShyAt, Gather, Evening, Watchers, BeamUp, ByBeam, AtRock;
uniform vec3 CameraPos, SunDir, SunTint, ShadeTint, FogColor, InkColor, PlayerPos, Middle, FallAt, FallTurn, FallMove;
uniform vec2 RockAt;
uniform vec4 Origin, Drive0, Drive1, Drive2, Drive3, Drive4, Drive5, Drive6, Drive7, MorrowA, MorrowB, MorrowC, MorrowAt, FriendA, FriendB, FriendC, FriendAt;
uniform sampler2D HatchTex;
uniform mat4 VP;
"""
STATE = {n: 0.0 for n in where.DRIVES}
MAN = {"A": (1.0, 1.0, 0.0, 0.0), "B": (0.0, 0.0, 0.0, 1.0), "C": (4.0, 0.0, 0.0, 0.0)}


class QuestPreview(HomePreview):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        g = where.GROUND
        raise_ = where.hill(np.array(g.packs["CollisionGround"].column(0)), np.array(g.packs["CollisionGround"].column(1)))

        class Raised:
            def __init__(self, under): self.under = under

            def hit(self, x, y):
                z, n = self.under.hit(x, y)
                e = 20.0
                slope = np.array([float(where.hill(x + e, y) - where.hill(x - e, y)), float(where.hill(x, y + e) - where.hill(x, y - e))]) / (2 * e)
                m = np.array([n[0] / n[2] - slope[0], n[1] / n[2] - slope[1], 1.0])
                return z + float(where.hill(x, y)), m / np.linalg.norm(m)
        del raise_
        self.other = Raised(self.other)
        self.drive, self.morrow, self.friend = dict(STATE), {k: list(v) for k, v in MAN.items()}, {k: list(v) for k, v in MAN.items()}
        self.morrow_at, self.friend_at = list(where.MARKS["m_rock"][:4]), list(where.MARKS["friend"][:4])
        self.friend["B"][3] = 0.0
        self.company = 1.0
        self.info_quest = json.load(open(os.path.join(QUEST, "places.json")))
        common = src("PsycheCommon.hlsl") + src("PsycheRigTable.hlsl") + src("PsycheRig.hlsl") + src("QuestRig.hlsl")
        inn = "in vec3 in_pos, in_n; in vec2 in_uv0, in_uv1, in_uv2, in_uv3, in_uv4, in_uv5;\nout vec3 CamRel, VColor; out vec2 UV0; out float VAlpha;\n"
        out = " UV0=in_uv0; VColor=vec3(in_uv4, in_uv5.x); VAlpha=in_uv5.y;"
        things = GLSL_HEAD + UNI + common + inn + "vec3 offset(vec3 Pos, vec3 Normal, vec2 UV1, vec2 UV2, vec2 UV3, float Line) {\n" + src("QuestOffset.hlsl") + "}\nvoid main(){" + out \
            + " vec3 w=in_pos+offset(in_pos, in_n, in_uv1, in_uv2, in_uv3, in_uv4.x); CamRel=w-CameraPos; gl_Position=VP*vec4(w,1.0);}"
        man = GLSL_HEAD + UNI + common + inn + "vec3 offset(vec3 Pos, vec3 Normal, vec2 UV1) {\n" \
            + src("QuestManOffset.hlsl") + "}\nvoid main(){" + out \
            + " vec3 w=in_pos+offset(in_pos, in_n, in_uv1); CamRel=w-CameraPos; gl_Position=VP*vec4(w,1.0);}"
        kin = GLSL_HEAD + UNI + common + inn + "vec3 offset(vec3 Pos, vec3 Normal, vec2 UV1, vec2 UV2, vec2 UV3) {\n" + src("QuestKinOffset.hlsl") + "}\nvoid main(){" + out \
            + " vec3 w=in_pos+offset(in_pos, in_n, in_uv1, in_uv2, in_uv3); CamRel=w-CameraPos; gl_Position=VP*vec4(w,1.0);}"
        head = GLSL_HEAD + UNI + common + "in vec3 CamRel, VColor; in vec2 UV0; in float VAlpha; out vec4 frag;\nvec3 shade(){\n"
        paint, ink = head + src("QuestColor.hlsl") + "}\n" + OUT, head + src("QuestInkColor.hlsl") + "}\n" + OUT
        self.qp = {"Quest": self.ctx.program(things, paint), "QuestLight": self.ctx.program(things, head + src("QuestLightColor.hlsl") + "}\n" + OUT), "QuestInk": self.ctx.program(things, ink), "QuestKin": self.ctx.program(kin, paint), "QuestKinInk": self.ctx.program(kin, ink), "QuestMan": self.ctx.program(man, paint), "QuestManInk": self.ctx.program(man, ink)}
        kinds = {n: kind for n, kind, _ in self.info_quest["models"]}
        self.quest = [(m, self.plain_vao(m, self.qp[kinds[m.name]])) for f in ("Things.mesh", "People.mesh") for m in psyche_files.read(os.path.join(QUEST, f))]
        import psyche_quest
        self.words = {n: 0.0 for n in ("Line", "LineBy", "LineUp", "OptUp", "OptN", "OptPick", "Hail", "HailUp", "LineWait", "Idle", "Pad", *("Opt%d" % (k + 1) for k in range(7)))}
        self.words.update(LineRows=1.0, LineTime=9.0, LineLong=1.0)
        self.texts = {words: (unit, who) for unit, who, words in psyche_quest.STORY["texts"]}
        t = Image.open(os.path.join(ROOT, "SourceArt", "Textures", "T_QuestWords.png")).convert("RGB")
        self.tex["T_QuestWords"] = self.ctx.texture(t.size, 3, t.tobytes())
        self.tex["T_QuestWords"].filter = (moderngl.LINEAR, moderngl.LINEAR)
        uni = "uniform float " + ", ".join(self.words) + ";\nuniform vec3 CameraPos, EyeRight, EyeUp, EyeAhead;\nuniform mat4 VP;\nuniform sampler2D WordsTex;\n" + src("PsycheCommon.hlsl")
        vs = GLSL_HEAD + uni + "in vec3 in_pos; in vec2 in_uv1, in_uv2;\nout vec2 Where, Art;\nvec3 seen(vec3 Pos, vec2 Where) {\n" + src("QuestSlipOffset.hlsl") + "}\nvoid main(){ Where=in_uv1; Art=in_uv2; vec3 e=seen(in_pos, in_uv1); gl_Position=VP*vec4(CameraPos+EyeRight*e.x+EyeUp*e.y+EyeAhead*e.z,1.0);}"
        fs = GLSL_HEAD + uni + "in vec2 Where, Art; out vec4 frag;\nfloat cut(){\n" + src("QuestSlipMask.hlsl") + "}\nvec3 shade(){\nif (cut() < 0.5) discard;\n" + src("QuestSlipColor.hlsl") + "}\n" + OUT
        self.slip_program = self.ctx.program(vs, fs)
        self.slips = self.plain_vao(psyche_files.read(os.path.join(QUEST, "Slips.mesh"))[0], self.slip_program)
        self.middles = {m.name: (np.array([m.column(i) for i in range(3)]).min(1) + np.array([m.column(i) for i in range(3)]).max(1)) / 2 for m, _ in self.quest}

    def more(self, values, view, eye):
        self.tex["T_InkWood"].use(0)
        v = [self.drive[n] for n in where.DRIVES] + [0.0]
        drives = {"Drive%d" % i: v[i * 4:i * 4 + 4] for i in range(8)}
        for p in self.qp.values():
            self.setu(p, **values)
            self.setu(p, HatchTex=0, InkAmount=0.8, InkColor=lin(self.art["ink"]["b"]), **drives, **{"Morrow" + n: x for n, x in self.morrow.items()}, **{"Friend" + n: x for n, x in self.friend.items()},
                      MorrowAt=self.morrow_at, FriendAt=self.friend_at)
            p["VP"].write(view)
        rays = [(m, v) for m, v in self.quest if v.program is self.qp["QuestLight"]]
        for m, vao in [q for q in self.quest if q not in rays] + rays:
            if (m, vao) in rays[:1]:
                self.ctx.enable(moderngl.BLEND)
                self.ctx.blend_func = moderngl.ONE, moderngl.ONE
                self.fbo.depth_mask = False
            p, name = vao.program, m.name.split("_")[0]
            ink = name.endswith("Ink")
            (self.ctx.enable if ink else self.ctx.disable)(4)
            name = name[:-3] if ink else name
            look = {"ShowAt": -1, "ShowFrom": 0, "ShowTo": 0, "ShakeAt": -1, "Floats": 0, "Everywhere": 0, "FogScale": 1, "Falls": 0, "FallLate": 0, "Drifts": 0, "Carried": 0, "ByBeam": 0, "BeamUp": self.drive["BeamUp"], "FallAt": (0, 0, 0), "FallTurn": (0, 0, 0), "FallMove": (0, 0, 0), "HullWidth": 1.0 if ink else 0.0, "Middle": self.middles[m.name], **self.info_quest["looks"].get(name, {})}
            for key in ("ShowAt", "ShakeAt"):
                if isinstance(look[key], str):
                    look[key] = where.DRIVES.index(look[key])
            if name in ("Morrow", "Friend"):
                look.update(Who=float(name == "Friend"), InkAmount=0.9)
            if name.startswith("QuestKin"):
                look.update(HullWidth=0.35 if ink else 0.0, Gather=self.drive["Gather"], Evening=self.evening, Company=self.company, ShyAt=self.shy, InkAmount=0.9, AtRock=float(self.drive["Quest"] > 8.5), RockAt=where.ROCK)
            self.setu(p, **look)
            vao.render()
        self.fbo.depth_mask = True
        self.ctx.disable(moderngl.BLEND)
        self.ctx.disable(4)
        super().more(values, view, eye)
        self.tex["T_QuestWords"].use(0)
        self.setu(self.slip_program, WordsTex=0, CameraPos=values["CameraPos"], EyeRight=eye["right"], EyeUp=eye["up"], EyeAhead=eye["ahead"], **self.words)
        self.slip_program["VP"].write(view)
        self.slips.render()

    def says(self, words, done=9.0):
        """Shows a line on its slip, as it is said in the game."""
        for r, column in enumerate(self.columns()):
            if column == self.texts[words][0]:
                self.words.update(Line=column, LineUp=1.0, LineTime=done, OptUp=0.0, **self.row_of(r))

    def asks(self, *answers, pick=0):
        self.words.update(LineUp=0.0, OptUp=1.0, OptN=len(answers), OptPick=pick, **{"Opt%d" % (k + 1): self.texts[a][0] for k, a in enumerate(answers)})

    def columns(self):
        import psyche_quest
        s = psyche_quest.STORY
        ops = (s["ops"]["say"], s["ops"]["pass"])
        table = {n: [float(s["story"][n][i:i + w].strip() or 0) for i in range(0, len(s["story"][n]), w)] for n, w in s["widths"].items() if n != "name"}
        self.table = table
        return [a if o in ops else -1 for a, o in zip(table["a"], table["op"])]

    def row_of(self, r):
        by = int(self.table["b"][r])
        return {"LineBy": by % 4, "LineRows": by // 4, "LineLong": self.table["v"][r]}

    def see(self, eye, to, fov=60, t=20.0, witch=None, **k):
        """eye and to: x, y and the height above the drawn ground."""
        up = lambda p: (p[0], p[1], p[2] + where.GROUND.drawn(p[0], p[1]))  # noqa: E731
        self.state["Inside"], self.someone = 0.0, witch is not None
        return self.render(t, up(eye), up(to), fov=fov, witch=witch, **k)
