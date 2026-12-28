"""Draws psyche_logic.py as nodes in a Blueprint's event graph, with Unreal 5.9's Blueprint Editor Library.

A node is asked for in three ways: by its reference, by searching Unreal's own node list, and by pasting its
text the way Ctrl+V does. Whatever comes back is only used if it is the right node with the right pins, because
a search for "Branch" also finds "Break Branch".
"""
import unreal

import psyche_logic
import psyche_parts

LIB = unreal.BlueprintEditorLibrary


class Wire:
    """An output pin of a node."""

    def __init__(self, node, name):
        self.node, self.name = node, name


def is_pin(pin):
    return pin is not None and pin.is_valid()


# Functions that do something and so have execution pins. The others only work something out.
RUNS = {"SetScalarParameterValue", "SetVectorParameterValue", "GetAllActorsWithTag", "PlaySoundAtLocation", "PushSoundMixModifier", "SetSoundMixClassOverride", "OpenLevel",
        "LineTraceSingle", "AddMovementInput", "AddControllerYawInput", "AddControllerPitchInput", "Jump", "StopJumping", "K2_SetWorldLocation", "K2_SetRelativeLocation", "SetFieldOfView", "SphereTraceSingle", "SphereTraceSingleByProfile", "SetViewTargetWithBlend", "K2_SetActorLocationAndRotation", "K2_SetActorRotation",
        "SetControlRotation", "SetActorEnableCollision", "SetManualCameraFade", "SaveGameToSlot", "LoadGameFromSlot", "DoesSaveGameExist", "CreateSaveGameObject"}


def is_branch(node):
    return node.get_class().get_name() == "K2Node_IfThenElse" and is_pin(LIB.find_input_pin(node, "Condition"))


class Drawer:
    has_timeline = True

    def __init__(self, blueprint, graph, assets, start, hers=True):
        """assets: collections {name of a number: path}, mix, map, tag, sounds {name: path}, classes {name: path}, progress (what is saved).
        start: position of this row of nodes. hers: the Blueprint is the player herself, not something else in the map."""
        self.blueprint, self.graph, self.assets = blueprint, graph, assets
        self.x, self.y, self.count, self.hers = start[0], start[1], 0, hers
        self.flow = []          # execution pins waiting for the next node
        self.spelling = {}      # function name -> the way this engine spells a reference to it
        self.replay = None
        self.refused, self.skipped = 0, []

    # ---- nodes and pins

    def place_next(self, tall=True):
        self.count += 1
        column, row = divmod(self.count, 7)
        return unreal.Vector2D(self.x + column * 330, self.y + row * 170)

    def spell(self, names, fits, paste, search=None):
        """The first node that fits, whichever way Unreal hands it out. names: references to try, the plain one last."""
        key, refused, seen = names[0], [], []
        tries = ([self.spelling[key]] if key in self.spelling else []) + list(names)
        for name in tries:
            node = LIB.create_node_from_reference(self.graph, name, self.place_next())
            if node and fits(node):
                self.spelling[key] = name
                return node
            if node:
                refused.append(LIB.get_node_title(node))
                self.refused += 1
        wanted = search or names[-1].split(".")[-1]
        for match in list(LIB.find_node_references(self.graph, wanted))[:12]:
            name = str(match.get_editor_property("reference"))
            seen.append(name)
            node = LIB.create_node_from_reference(self.graph, name, self.place_next())
            if node and fits(node):
                self.spelling[key] = name
                return node
            if node:
                refused.append(LIB.get_node_title(node))
                self.refused += 1
        for node in self.paste(paste):
            if fits(node):
                return node
            refused.append(LIB.get_node_title(node))
            self.refused += 1
        raise RuntimeError("Unreal has no node that works as %s. Refused: %s. Its own list: %s" % (key, ", ".join(refused) or "nothing", "; ".join(seen) or "empty"))

    def paste(self, body):
        kind, rest = body
        at = self.place_next()
        text = 'Begin Object Class=/Script/BlueprintGraph.%s Name="%s_0"\n%s   NodePosX=%d\n   NodePosY=%d\nEnd Object\n' % (
            kind, kind, "".join("   %s\n" % line for line in rest), int(at.x), int(at.y))
        try:
            return list(unreal.EditorAssetLibrary.import_nodes_from_text(self.graph, text))
        except Exception:
            return []

    def optional(self, title, make):
        """For things the game can do without, like a sound."""
        flow = list(self.flow)
        try:
            make()
        except RuntimeError as problem:
            self.flow = flow
            self.skipped.append("%s: %s" % (title, problem))

    def run_through(self, node, then=None):
        """Puts a node with execution pins next in line."""
        pin = LIB.find_execute_pin(node)
        for source in self.flow:
            if not source.try_create_connection(pin):
                raise RuntimeError("could not connect the order of " + LIB.get_node_title(node))
        self.flow = [then or LIB.find_then_pin(node)]

    def feed(self, node, name, value):
        pin = LIB.find_self_pin(node) if name == "self" else LIB.find_input_pin(node, name)
        if not is_pin(pin):
            raise RuntimeError("%s has no input %s" % (LIB.get_node_title(node), name))
        if isinstance(value, Wire):
            out = LIB.find_output_pin(value.node, value.name)
            if not is_pin(out) or not out.try_create_connection(pin):
                raise RuntimeError("could not connect %s to %s of %s" % (value.name, name, LIB.get_node_title(node)))
        else:
            text = {True: "true", False: "false"}.get(value, value) if isinstance(value, bool) else ("%.7g" % value if isinstance(value, float) else str(value))
            if not pin.set_pin_value(text):
                raise RuntimeError("%s of %s does not take %s" % (name, LIB.get_node_title(node), text))

    def call(self, function, out="ReturnValue", **inputs):
        """A function call. Values that come from other nodes go in first, so that flexible inputs know their type."""
        owner, name = function.split(".")
        pins = ["self" if n == "target" else n for n in inputs]
        outs = out if isinstance(out, tuple) else ((out,) if name not in RUNS or out != "ReturnValue" else ())

        def fits(node):
            return (all(is_pin(LIB.find_self_pin(node) if n == "self" else LIB.find_input_pin(node, n)) for n in pins)
                    and all(is_pin(LIB.find_output_pin(node, n)) for n in outs))
        kind = "K2Node_CallMaterialParameterCollectionFunction" if owner == "KismetMaterialLibrary" else "K2Node_CallFunction"
        paste = ['FunctionReference=(MemberParent="/Script/CoreUObject.Class\'/Script/Engine.%s\'",MemberName="%s")' % (owner, name)] + ([] if name in RUNS else ["bDefaultsToPureFunc=True"])
        node = self.spell((function, "/Script/Engine." + function), fits, (kind, paste))
        for name in sorted(inputs, key=lambda n: not isinstance(inputs[n], Wire)):
            self.feed(node, "self" if name == "target" else name, inputs[name])
        if is_pin(LIB.find_execute_pin(node)):
            self.run_through(node)
        return tuple(Wire(node, n) for n in out) if isinstance(out, tuple) else Wire(node, out)

    # ---- sums

    def _two(self, name, a, b, plain):
        if not isinstance(a, Wire) and not isinstance(b, Wire):
            return plain(a, b)
        return self.call("KismetMathLibrary." + name, A=a if isinstance(a, Wire) else float(a), B=b if isinstance(b, Wire) else float(b))

    def add(self, a, b): return self._two("Add_DoubleDouble", a, b, lambda p, q: p + q)
    def sub(self, a, b): return self._two("Subtract_DoubleDouble", a, b, lambda p, q: p - q)
    def mul(self, a, b): return self._two("Multiply_DoubleDouble", a, b, lambda p, q: p * q)
    def div(self, a, b): return self._two("Divide_DoubleDouble", a, b, lambda p, q: p / q)
    def minimum(self, a, b): return self._two("FMin", a, b, min)
    def maximum(self, a, b): return self._two("FMax", a, b, max)
    def gt(self, a, b): return self._two("Greater_DoubleDouble", a, b, None)
    def ge(self, a, b): return self._two("GreaterEqual_DoubleDouble", a, b, None)
    def lt(self, a, b): return self._two("Less_DoubleDouble", a, b, None)
    def both(self, a, b): return self.call("KismetMathLibrary.BooleanAND", A=a, B=b)
    def either(self, a, b): return self.call("KismetMathLibrary.BooleanOR", A=a, B=b)
    def sin(self, a): return self.call("KismetMathLibrary.Sin", A=a)
    def cos(self, a): return self.call("KismetMathLibrary.Cos", A=a)
    def root(self, a): return self.call("KismetMathLibrary.Sqrt", A=a)
    def absolute(self, a): return self.call("KismetMathLibrary.Abs", A=a)

    def floor(self, a):
        return self.call("KismetMathLibrary.Conv_IntToDouble", InInt=self.call("KismetMathLibrary.FFloor", A=a))

    def clamp(self, v, low, high): return self.call("KismetMathLibrary.FClamp", Value=v, Min=float(low), Max=float(high))

    def lerp(self, a, b, amount):
        if not isinstance(a, Wire) and a == b:
            return a
        return self.call("KismetMathLibrary.Lerp", A=a, B=b, Alpha=amount)

    def remap(self, v, a, b, c, d):
        return self.call("KismetMathLibrary.MapRangeClamped", Value=v, InRangeA=float(a), InRangeB=float(b), OutRangeA=float(c), OutRangeB=float(d))

    def interp(self, now, goal, dt, speed):
        return self.call("KismetMathLibrary.FInterpTo", Current=now, Target=goal, DeltaTime=dt, InterpSpeed=speed if isinstance(speed, Wire) else float(speed))

    def pick(self, choice, a, b):
        return self.call("KismetMathLibrary.SelectFloat", A=a, B=b, bPickA=choice)

    # ---- memory

    def get(self, name):
        return self.call("KismetMaterialLibrary.GetScalarParameterValue", Collection=self.assets["collections"][name], ParameterName=name)

    def set(self, name, value):
        self.call("KismetMaterialLibrary.SetScalarParameterValue", Collection=self.assets["collections"][name], ParameterName=name, ParameterValue=value)

    def keep(self, name, value):
        """Works a value out once and reads it back, so later nodes do not repeat the sum."""
        self.set(name, value)
        return self.get(name)

    def set4(self, name, x, y, z, w):
        color = self.call("KismetMathLibrary.MakeColor", R=x, G=y, B=z, A=w)
        self.call("KismetMaterialLibrary.SetVectorParameterValue", Collection=self.assets["collections"][name], ParameterName=name, ParameterValue=color)

    def get4(self, name):
        color = self.call("KismetMaterialLibrary.GetVectorParameterValue", Collection=self.assets["collections"][name], ParameterName=name)
        return self.call("KismetMathLibrary.BreakColor", out=("R", "G", "B", "A"), InColor=color)

    # ---- tables. A column is one long text in which every row takes the same number of letters.

    def _piece(self, column, row, width):
        start = self.call("KismetMathLibrary.FFloor", A=self.add(self.mul(row, float(width)), 0.5))
        return self.call("KismetStringLibrary.GetSubstring", SourceString=column, StartIndex=start, Length=width)

    def digits(self, column, row, width): return self.call("KismetStringLibrary.Conv_StringToDouble", InString=self._piece(column, row, width))

    def word(self, column, row, width):
        """The name of a number, for get_by and set_by."""
        return self.call("KismetStringLibrary.Conv_StringToName", InString=self.call("KismetStringLibrary.TrimTrailing", SourceString=self._piece(column, row, width)))

    def get_by(self, name): return self.call("KismetMaterialLibrary.GetScalarParameterValue", Collection=self.assets["collections"]["QuestBeat"], ParameterName=name)

    def set_by(self, name, value):
        self.call("KismetMaterialLibrary.SetScalarParameterValue", Collection=self.assets["collections"]["QuestBeat"], ParameterName=name, ParameterValue=value)

    # ---- order

    def when(self, choice, then, otherwise=None):
        node = self.spell(("branch", "|Branch", "Branch"), is_branch, ("K2Node_IfThenElse", []))
        self.feed(node, "Condition", choice)
        self.run_through(node)
        no = LIB.find_else_pin(node)
        self.flow = [LIB.find_then_pin(node)]
        then()
        ends = self.flow
        self.flow = [no]
        if otherwise:
            otherwise()
        self.flow = ends + self.flow

    # ---- the engine

    def delta(self): return self.call("GameplayStatics.GetWorldDeltaSeconds")

    def _split(self, vector): return self.call("KismetMathLibrary.BreakVector", out=("X", "Y", "Z"), InVec=vector)

    def _her(self):
        """Fills the target of a function that is meant for the player."""
        return {} if self.hers else {"target": self.call("GameplayStatics.GetPlayerPawn", PlayerIndex=0)}

    def _spot(self): return self.call("Actor.K2_GetActorLocation", **self._her())
    def place(self): return self._split(self._spot())
    def speed(self): return self.call("KismetMathLibrary.VSizeXY", A=self.call("Actor.GetVelocity"))
    def velocity(self): return self._split(self.call("Actor.GetVelocity"))
    def facing(self): return self._turned(self.call("Actor.K2_GetActorRotation"))[2]
    def turn_her(self, yaw): self.call("Actor.K2_SetActorRotation", NewRotation=self.call("KismetMathLibrary.MakeRotator", Roll=0.0, Pitch=0.0, Yaw=yaw), bTeleportPhysics=True)
    def _turned(self, rotation): return self.call("KismetMathLibrary.BreakRotator", out=("Roll", "Pitch", "Yaw"), InRot=rotation)
    def look_pitch(self): return self._turned(self.call("KismetMathLibrary.NormalizedDeltaRotator", A=self.call("Pawn.GetControlRotation"), B=self.call("KismetMathLibrary.MakeRotator", Roll=0.0, Pitch=0.0, Yaw=0.0)))[1]
    def look_way(self): return self._split(self.call("KismetMathLibrary.GetForwardVector", InRot=self.call("Pawn.GetControlRotation")))

    def aim(self, x, y, z, tx, ty, tz):
        """Yaw and pitch from one place to another."""
        _, pitch, yaw = self._turned(self._turn_to(x, y, z, tx, ty, tz))
        return yaw, pitch

    def on_ground(self): return self.call("Character.CanJump")

    def look_yaw(self):
        return self.call("KismetMathLibrary.BreakRotator", out=("Roll", "Pitch", "Yaw"), InRot=self.call("Pawn.GetControlRotation"))[2]

    def _player(self): return self.call("GameplayStatics.GetPlayerController", PlayerIndex=0)
    def key(self, name): return self.call("PlayerController.IsInputKeyDown", target=self._player(), Key=name)
    def pressed(self, name): return self.call("PlayerController.WasInputKeyJustPressed", target=self._player(), Key=name)
    def mouse(self): return self.call("PlayerController.GetInputMouseDelta", out=("DeltaX", "DeltaY"), target=self._player())

    def stick(self, left):
        return self.call("PlayerController.GetInputAnalogStickState", out=("StickX", "StickY"), target=self._player(), WhichStick="CAS_LeftStick" if left else "CAS_RightStick")

    def walk(self, yaw, ahead, aside):
        way = self.call("KismetMathLibrary.MakeRotator", Roll=0.0, Pitch=0.0, Yaw=yaw)
        self.call("Pawn.AddMovementInput", WorldDirection=self.call("KismetMathLibrary.GetForwardVector", InRot=way), ScaleValue=ahead)
        self.call("Pawn.AddMovementInput", WorldDirection=self.call("KismetMathLibrary.GetRightVector", InRot=way), ScaleValue=aside)

    def turn(self, yaw, pitch):
        self.call("Pawn.AddControllerYawInput", Val=yaw)
        self.call("Pawn.AddControllerPitchInput", Val=pitch)

    def jump(self, on):
        self.when(on, lambda: self.call("Character.Jump"), lambda: self.call("Character.StopJumping"))

    def ground(self, x, y, below):
        """Height and slope of one of the three ground meshes, seen from above."""
        top = self.call("KismetMathLibrary.MakeVector", X=x, Y=y, Z=6000.0 - below)
        end = self.call("KismetMathLibrary.MakeVector", X=x, Y=y, Z=-6000.0 - below)
        hit = self.call("KismetSystemLibrary.LineTraceSingle", out="OutHit", Start=top, End=end, bTraceComplex=True)
        spot, normal = self.call("GameplayStatics.BreakHitResult", out=("ImpactPoint", "ImpactNormal"), Hit=hit)
        nx, ny, nz = self._split(normal)
        down = self.minimum(self.mul(nz, -1.0), -0.05)
        return self.add(self._split(spot)[2], below), self.div(nx, down), self.div(ny, down)

    def touches(self, x, y, below):
        """Whether there is anything of an unseen copy of the ground at this place."""
        top = self.call("KismetMathLibrary.MakeVector", X=x, Y=y, Z=6000.0 - below)
        end = self.call("KismetMathLibrary.MakeVector", X=x, Y=y, Z=-6000.0 - below)
        return self.call("KismetSystemLibrary.LineTraceSingle", out=("ReturnValue",), Start=top, End=end, bTraceComplex=True)[0]

    def way_back(self, what, x, y, z, ax, ay, az, far, radius):
        """How far a ball gets from a place, against a direction. what: the ground, or the things that stop her."""
        back = self.mul(far, -1.0)
        start = self.call("KismetMathLibrary.MakeVector", X=x, Y=y, Z=z)
        end = self.call("KismetMathLibrary.MakeVector", X=self.add(x, self.mul(ax, back)), Y=self.add(y, self.mul(ay, back)), Z=self.add(z, self.mul(az, back)))
        rest = dict(out=("OutHit", "ReturnValue"), Start=start, End=end, Radius=float(radius), bTraceComplex=False)
        hit, met = self.call("KismetSystemLibrary.SphereTraceSingle", **rest) if what == "ground" else self.call("KismetSystemLibrary.SphereTraceSingleByProfile", ProfileName="Pawn", **rest)
        return self.pick(met, self.call("GameplayStatics.BreakHitResult", out=("Distance",), Hit=hit)[0], far)

    def nearest_spot(self, tag):
        actor, away = self._nearest(tag)
        return (away, *self._split(self.call("Actor.K2_GetActorLocation", target=actor)))

    def _nearest(self, tag):
        found = self.call("GameplayStatics.GetAllActorsWithTag", out="OutActors", Tag=tag)
        return self.call("GameplayStatics.FindNearestActor", out=("ReturnValue", "Distance"), Origin=self._spot(), ActorsToCheck=found)

    def mushroom(self):
        return self.nearest_spot(self.assets["tag"])

    # ---- for the parts in psyche_parts.py

    def thing(self):
        """How far the nearest thing is that can be used, and the thing."""
        actor, away = self._nearest("Interactable")
        return away, actor

    def tagged(self, actor, tag): return self.call("Actor.ActorHasTag", target=actor, Tag=tag)

    def _turn_to(self, x, y, z, tx, ty, tz):
        vector = lambda *v: self.call("KismetMathLibrary.MakeVector", X=v[0], Y=v[1], Z=v[2])       # noqa: E731
        return self.call("KismetMathLibrary.FindLookAtRotation", Start=vector(x, y, z), Target=vector(tx, ty, tz))

    def _look_through(self, actor, seconds):
        self.call("PlayerController.SetViewTargetWithBlend", target=self._player(), NewViewTarget=actor, BlendTime=seconds if isinstance(seconds, Wire) else float(seconds), BlendFunc="VTBlend_Cubic")

    def view(self, name, seconds): self._look_through(self._nearest("View" + name)[0], seconds)

    def view_by(self, name, seconds):
        """Like view, but the name is only known in the game, and has the word View in it."""
        self._look_through(self._nearest(name)[0], seconds)

    def view_player(self, seconds): self._look_through(self.call("GameplayStatics.GetPlayerPawn", PlayerIndex=0), seconds)

    def set_view_near(self, name, x, y, z):
        """Puts a camera beside something small, on the side she comes from."""
        px, py, _ = self.place()
        dx, dy = self.sub(px, x), self.sub(py, y)
        k = self.div(psyche_logic.CLOSE_UP, self.maximum(self.root(self.add(self.mul(dx, dx), self.mul(dy, dy))), 1.0))
        ex = self.add(x, self.mul(self.sub(self.mul(dx, 0.62), self.mul(dy, 0.78)), k))
        ey = self.add(y, self.mul(self.add(self.mul(dy, 0.62), self.mul(dx, 0.78)), k))
        ez, tz = self.add(z, 46.0 - psyche_logic.FEET), self.add(z, 30.0 - psyche_logic.FEET)
        self.call("Actor.K2_SetActorLocationAndRotation", target=self._nearest("View" + name)[0], NewLocation=self.call("KismetMathLibrary.MakeVector", X=ex, Y=ey, Z=ez),
                  NewRotation=self._turn_to(ex, ey, ez, x, y, tz), bTeleport=True)

    def put_player(self, x, y, z, yaw):
        self.call("Actor.K2_SetActorLocationAndRotation", **self._her(), NewLocation=self.call("KismetMathLibrary.MakeVector", X=float(x), Y=float(y), Z=float(z)),
                  NewRotation=self.call("KismetMathLibrary.MakeRotator", Roll=0.0, Pitch=0.0, Yaw=float(yaw)), bTeleport=True)

    def look_along(self, yaw, pitch):
        self.call("Controller.SetControlRotation", target=self._player(), NewRotation=self.call("KismetMathLibrary.MakeRotator", Roll=0.0, Pitch=float(pitch), Yaw=float(yaw)))

    def face(self, x, y):
        px, py, pz = self.place()
        self.call("Actor.K2_SetActorRotation", **self._her(), NewRotation=self._turn_to(px, py, pz, x, y, pz), bTeleportPhysics=True)

    def solid(self, tag, on): self.call("Actor.SetActorEnableCollision", target=self._nearest(tag)[0], bNewActorEnableCollision=on)

    def fade(self, amount):
        black = self.call("KismetMathLibrary.MakeColor", R=0.0, G=0.0, B=0.0, A=1.0)
        self.call("PlayerCameraManager.SetManualCameraFade", target=self.call("GameplayStatics.GetPlayerCameraManager", PlayerIndex=0), InFadeAmount=amount, Color=black, bInFadeAudio=False)

    # ---- saving. The saved game is a Blueprint of its own with one number for every name.

    def _cast_to_progress(self):
        path = self.assets["progress"]
        name = path.rsplit(".", 1)[1][:-2]
        outs = ("As" + name.replace("_", " "), "As" + name, "As" + name + "_C", "As" + name.replace("_", " ").replace("PlayerProgress", "Player Progress"))
        node = self.spell(("cast " + name, "cast %s_C" % name, "cast " + path), lambda n: is_pin(LIB.find_input_pin(n, "Object")) and any(is_pin(LIB.find_output_pin(n, o)) for o in outs),
                          ("K2Node_DynamicCast", ['TargetType="/Script/Engine.BlueprintGeneratedClass\'%s\'"' % path]), "Cast To " + name)
        return node, next(o for o in outs if is_pin(LIB.find_output_pin(node, o)))

    def _progress_node(self, way, name):
        path, kind = self.assets["progress"], {"get": "K2Node_VariableGet", "set": "K2Node_VariableSet"}[way]
        owner = path.rsplit(".", 1)[1]
        find = LIB.find_output_pin if way == "get" else LIB.find_input_pin
        return self.spell(("%s %s.%s" % (way, owner[:-2], name), "%s %s.%s" % (way, owner, name), "%s %s.%s" % (way, path, name)), lambda n: is_pin(find(n, name)) and is_pin(LIB.find_self_pin(n)),
                          (kind, ['VariableReference=(MemberParent="/Script/Engine.BlueprintGeneratedClass\'%s\'",MemberName="%s")' % (path, name)]), name)

    def can_save(self):
        """Tries the special nodes out before anything is connected to them."""
        if self.saves is None:
            try:
                self._cast_to_progress()
                self._progress_node("get", psyche_parts.progress()[0])
                self._progress_node("set", psyche_parts.progress()[0])
                self.saves = True
            except (RuntimeError, StopIteration) as problem:
                self.saves = False
                self.skipped.append("saving by itself, the editor script does it while you play in the editor: %s" % problem)
        return self.saves

    saves = None

    def _as_progress(self, thing):
        node, out = self._cast_to_progress()
        self.feed(node, "Object", thing)
        if is_pin(LIB.find_execute_pin(node)):
            self.run_through(node)
        return Wire(node, out)

    def load(self, names):
        if not self.can_save():
            return
        slot = dict(SlotName=self.assets["slot"], UserIndex=0)
        there = self.call("GameplayStatics.DoesSaveGameExist", out=("ReturnValue",), **slot)[0]

        def read():
            saved = self._as_progress(self.call("GameplayStatics.LoadGameFromSlot", out=("ReturnValue",), **slot)[0])
            for name in names:
                node = self._progress_node("get", name)
                self.feed(node, "self", saved)
                self.set(name, Wire(node, name))
        self.when(there, read)
        self.set("SavesItself", 1.0)

    def save(self, names):
        if not self.can_save():
            return
        book = self._as_progress(self.call("GameplayStatics.CreateSaveGameObject", out=("ReturnValue",), SaveGameClass=self.assets["progress"])[0])
        for name in names:
            node = self._progress_node("set", name)
            self.feed(node, "self", book)
            self.feed(node, name, self.get(name))
            self.run_through(node)
        self.call("GameplayStatics.SaveGameToSlot", SaveGameObject=book, SlotName=self.assets["slot"], UserIndex=0)

    def sound(self, name, volume, pitch):
        self.optional("the sound " + name, lambda: self.call(
            "GameplayStatics.PlaySoundAtLocation", Sound=self.assets["sounds"][name], Location=self._spot(), VolumeMultiplier=volume, PitchMultiplier=pitch))

    def open_sound_mix(self):
        self.optional("the sound mix", lambda: self.call("GameplayStatics.PushSoundMixModifier", InSoundMixModifier=self.assets["mix"]))

    def loudness(self, name, volume, pitch):
        self.optional("the loudness of " + name, lambda: self.call(
            "GameplayStatics.SetSoundMixClassOverride", InSoundMixModifier=self.assets["mix"], InSoundClass=self.assets["classes"][name],
            Volume=self.maximum(volume, 0.0001), Pitch=pitch, FadeInTime=0.1))

    def camera_place(self):
        eye = self.call("PlayerCameraManager.GetCameraLocation", target=self.call("GameplayStatics.GetPlayerCameraManager", PlayerIndex=0))
        self.set4("CameraPos", *self._split(eye), 0.0)

    def raise_camera(self, height):
        """Moves the point the camera looks at."""
        x, y, z = self.place()
        spot = self.call("KismetMathLibrary.MakeVector", X=x, Y=y, Z=self.add(z, height))
        self._first_that_works("the camera arm", (self._boom_variable, self._boom_component, self._boom_cast), lambda boom: self.call("SceneComponent.K2_SetWorldLocation", target=boom, NewLocation=spot))

    def lens(self, closer, view):
        """How much closer the camera is than its arm is long, and how wide it sees."""
        spot = self.call("KismetMathLibrary.MakeVector", X=closer, Y=0.0, Z=0.0)
        ways = (lambda: self._own("Camera"), lambda: self.call("Actor.GetComponentByClass", ComponentClass="/Script/Engine.CameraComponent"))
        self._first_that_works("the camera", ways, lambda camera: self.call("SceneComponent.K2_SetRelativeLocation", target=camera, NewLocation=spot))
        self._first_that_works("the camera", ways, lambda camera: self.call("CameraComponent.SetFieldOfView", target=camera, InFieldOfView=view))

    def _first_that_works(self, title, ways, job):
        problems = []
        for find in ways:
            before = list(self.flow)
            try:
                return job(find())
            except RuntimeError as problem:
                problems.append(str(problem))
                self.flow = before
        raise RuntimeError(title + " could not be reached: " + "; ".join(problems))

    def _own(self, name):
        """One of her own components."""
        return Wire(self.spell(("self." + name, "get self." + name, "Get " + name), lambda n: is_pin(LIB.find_output_pin(n, name)),
                               ("K2Node_VariableGet", ['VariableReference=(MemberName="%s",bSelfContext=True)' % name])), name)

    def _boom_variable(self): return self._own("Boom")

    def _boom_component(self):
        return self.call("Actor.GetComponentByClass", ComponentClass="/Script/Engine.SpringArmComponent")

    def _boom_cast(self):
        node = self.spell(("cast SceneComponent",), lambda n: is_pin(LIB.find_input_pin(n, "Object")),
                          ("K2Node_DynamicCast", ['TargetType="/Script/CoreUObject.Class\'/Script/Engine.SceneComponent\'"']))
        self.feed(node, "Object", self._boom_component())
        if is_pin(LIB.find_execute_pin(node)):
            self.run_through(node)
        return Wire(node, "AsScene Component")

    def restart(self):
        self.optional("starting over with R", lambda: self.call("GameplayStatics.OpenLevel", LevelName=self.assets["map"]))

    def start_timeline(self):
        for source in self.flow:
            if not source.try_create_connection(self.replay):
                raise RuntimeError("could not connect the start of the Timeline")
        self.flow = []


def compile_it(blueprint):
    if LIB.compile_blueprint(blueprint):
        return
    try:
        said = str(LIB.compile_blueprint_with_results(blueprint))[:1500]
    except Exception:
        said = "no details"
    raise RuntimeError("the Blueprint did not compile: " + said)


def tidy(blueprint):
    """Takes away the wrong nodes that Unreal handed out on the way, and the ones that were only tried out."""
    LIB.remove_unused_nodes(blueprint)


def draw(blueprint, assets, info):
    """Event Tick -> everything. The bite starts the Timeline, and the Timeline moves the transformation on.
    Returns the number of nodes and a list of small things that had to be left out."""
    LIB.remove_unused_nodes(blueprint)      # the greyed-out events of a new Blueprint
    graph = LIB.find_event_graph(blueprint)
    event = LIB.add_event_override(blueprint, "ReceiveTick", unreal.IntPoint(0, 0))
    timeline = LIB.add_timeline(graph, "Transformation", unreal.Vector2D(0, -900))
    if not event or not timeline:
        raise RuntimeError("the tick event or the Timeline could not be made")

    replay = LIB.find_input_pin(timeline, "PlayFromStart")
    update = Drawer(blueprint, graph, assets, (400, -1300))
    update.replay = replay
    update.flow = [LIB.find_output_pin(timeline, "Update")]
    psyche_logic.advance(update)
    # A new Timeline is five seconds long. It plays again until the twenty seconds are full.
    update.flow = [LIB.find_output_pin(timeline, "Finished")]
    update.when(update.lt(update.get("Seconds"), psyche_logic.LENGTH - 0.01), update.start_timeline)

    b = Drawer(blueprint, graph, assets, (400, 0))
    b.spelling, b.replay = update.spelling, replay
    b.flow = [LIB.find_then_pin(event)]
    psyche_logic.tick(b, info)
    tidy(blueprint)
    compile_it(blueprint)
    return b.count + update.count, update.skipped + b.skipped


def draw_part(blueprint, assets, part):
    """Event Tick -> one part of the game, such as life at home. Each is a Blueprint of its own, so that the witch walks
    even if something here should fail."""
    LIB.remove_unused_nodes(blueprint)
    graph = LIB.find_event_graph(blueprint)
    event = LIB.add_event_override(blueprint, "ReceiveTick", unreal.IntPoint(0, 0))
    if not event:
        raise RuntimeError("the tick event could not be made")
    b = Drawer(blueprint, graph, assets, (400, 0), hers=False)
    b.flow = [LIB.find_then_pin(event)]
    part.tick(b, *psyche_parts.data(part))
    tidy(blueprint)
    compile_it(blueprint)
    return b.count, b.skipped
