"""Draws psyche_logic.py as nodes in a Blueprint's event graph, with Unreal 5.9's Blueprint Editor Library.

A node is asked for in three ways: by its reference, by searching Unreal's own node list, and by pasting its
text the way Ctrl+V does. Whatever comes back is only used if it is the right node with the right pins, because
a search for "Branch" also finds "Break Branch".
"""
import unreal

import psyche_logic

LIB = unreal.BlueprintEditorLibrary


class Wire:
    """An output pin of a node."""

    def __init__(self, node, name):
        self.node, self.name = node, name


def is_pin(pin):
    return pin is not None and pin.is_valid()


# Functions that do something and so have execution pins. The others only work something out.
RUNS = {"SetScalarParameterValue", "SetVectorParameterValue", "GetAllActorsWithTag", "PlaySoundAtLocation", "PushSoundMixModifier", "SetSoundMixClassOverride", "OpenLevel",
        "LineTraceSingle", "AddMovementInput", "AddControllerYawInput", "AddControllerPitchInput", "Jump", "StopJumping", "K2_SetRelativeLocation", "DrawText"}


def is_branch(node):
    return node.get_class().get_name() == "K2Node_IfThenElse" and is_pin(LIB.find_input_pin(node, "Condition"))


class Drawer:
    has_timeline = True

    def __init__(self, blueprint, graph, assets, start):
        """assets: collection, mix, map, tag, sounds {name: path}, classes {name: path}. start: position of this row of nodes."""
        self.blueprint, self.graph, self.assets = blueprint, graph, assets
        self.x, self.y, self.count = start[0], start[1], 0
        self.flow = []          # execution pins waiting for the next node
        self.spelling = {}      # function name -> the way this engine spells a reference to it
        self.replay = None
        self.refused, self.skipped = 0, []

    # ---- nodes and pins

    def place_next(self, tall=True):
        self.count += 1
        column, row = divmod(self.count, 7)
        return unreal.Vector2D(self.x + column * 330, self.y + row * 170)

    def spell(self, names, fits, paste):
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
        wanted = names[-1].split(".")[-1]
        for match in list(LIB.find_node_references(self.graph, wanted))[:12]:
            name = str(match.get_editor_property("reference"))
            seen.append(name)
            node = LIB.create_node_from_reference(self.graph, name, self.place_next())
            if node and fits(node):
                self.spelling[key] = name
                return node
            if node:
                refused.append(LIB.get_node_title(node))
        self.refused += len(refused)
        for node in self.paste(paste):
            if fits(node):
                return node
            refused.append(LIB.get_node_title(node))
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
        return self.call("KismetMathLibrary.FInterpTo", Current=now, Target=goal, DeltaTime=dt, InterpSpeed=float(speed))

    def pick(self, choice, a, b):
        return self.call("KismetMathLibrary.SelectFloat", A=a, B=b, bPickA=choice)

    # ---- memory

    def get(self, name):
        return self.call("KismetMaterialLibrary.GetScalarParameterValue", Collection=self.assets["collection"], ParameterName=name)

    def set(self, name, value):
        self.call("KismetMaterialLibrary.SetScalarParameterValue", Collection=self.assets["collection"], ParameterName=name, ParameterValue=value)

    def keep(self, name, value):
        """Works a value out once and reads it back, so later nodes do not repeat the sum."""
        self.set(name, value)
        return self.get(name)

    def set4(self, name, x, y, z, w):
        color = self.call("KismetMathLibrary.MakeColor", R=x, G=y, B=z, A=w)
        self.call("KismetMaterialLibrary.SetVectorParameterValue", Collection=self.assets["collection"], ParameterName=name, ParameterValue=color)

    def get4(self, name):
        color = self.call("KismetMaterialLibrary.GetVectorParameterValue", Collection=self.assets["collection"], ParameterName=name)
        return self.call("KismetMathLibrary.BreakColor", out=("R", "G", "B", "A"), InColor=color)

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

    def place(self): return self._split(self.call("Actor.K2_GetActorLocation"))
    def speed(self): return self.call("KismetMathLibrary.VSizeXY", A=self.call("Actor.GetVelocity"))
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

    def mushroom(self):
        found = self.call("GameplayStatics.GetAllActorsWithTag", out="OutActors", Tag=self.assets["tag"])
        actor, away = self.call("GameplayStatics.FindNearestActor", out=("ReturnValue", "Distance"), Origin=self.call("Actor.K2_GetActorLocation"), ActorsToCheck=found)
        return (away, *self._split(self.call("Actor.K2_GetActorLocation", target=actor)))

    def sound(self, name, volume, pitch):
        self.optional("the sound " + name, lambda: self.call(
            "GameplayStatics.PlaySoundAtLocation", Sound=self.assets["sounds"][name], Location=self.call("Actor.K2_GetActorLocation"), VolumeMultiplier=volume, PitchMultiplier=pitch))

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
        spot = self.call("KismetMathLibrary.MakeVector", X=0.0, Y=0.0, Z=height)
        problems = []
        for find in (self._boom_variable, self._boom_component, self._boom_cast):
            before = list(self.flow)
            try:
                boom = find()
                self.call("SceneComponent.K2_SetRelativeLocation", target=boom, NewLocation=spot)
                return
            except RuntimeError as problem:
                problems.append(str(problem))
                self.flow = before
        raise RuntimeError("the camera arm could not be reached: " + "; ".join(problems))

    def _boom_variable(self):
        return Wire(self.spell(("self.Boom", "get self.Boom", "Get Boom"), lambda n: is_pin(LIB.find_output_pin(n, "Boom")),
                               ("K2Node_VariableGet", ['VariableReference=(MemberName="Boom",bSelfContext=True)'])), "Boom")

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


def tidy(blueprint, *drawers):
    """Takes away the wrong nodes that Unreal handed out on the way."""
    if any(d.refused or d.skipped for d in drawers):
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
    tidy(blueprint, b, update)
    compile_it(blueprint)
    return b.count + update.count, update.skipped + b.skipped


def draw_prompt(blueprint, collection):
    """The one line of text on the screen: how to eat the mushroom."""
    LIB.remove_unused_nodes(blueprint)
    graph = LIB.find_event_graph(blueprint)
    event = LIB.add_event_override(blueprint, "ReceiveDrawHUD", unreal.IntPoint(0, 0))
    b = Drawer(blueprint, graph, {"collection": collection}, (400, 0))
    b.flow = [LIB.find_then_pin(event)]
    seen = b.get("Prompt")
    text = "E   eat the mushroom"
    left = b.sub(b.mul(b.call("KismetMathLibrary.Conv_IntToDouble", InInt=Wire(event, "SizeX")), 0.5), 115.0)
    top = b.mul(b.call("KismetMathLibrary.Conv_IntToDouble", InInt=Wire(event, "SizeY")), 0.8)
    for shift, (r, g, bl) in ((2.0, (0.02, 0.006, 0.016)), (0.0, (0.93, 0.88, 0.66))):
        color = b.call("KismetMathLibrary.MakeColor", R=r, G=g, B=bl, A=seen)
        b.call("HUD.DrawText", Text=text, TextColor=color, ScreenX=b.add(left, shift), ScreenY=b.add(top, shift), Scale=1.4)
    tidy(blueprint, b)
    compile_it(blueprint)
