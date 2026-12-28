"""What happens every frame of the game, written once.

psyche_blueprint.py draws this as nodes in BP_PsycheExplorer. psyche_play.py can also run it directly in
the editor, as an understudy, if the Blueprint could not be made. `b` is one of the two: it offers sums
and comparisons on values, and the few things the engine has to do.

Everything that has to be remembered from frame to frame lives in the Material Parameter Collection
MPC_Transformation, together with the numbers the materials read.
"""
HALF_HEIGHT = 62.0          # of the witch's capsule
FEET = HALF_HEIGHT + 1.5    # Unreal keeps a walking capsule a little above the floor
CAMERA = 120.0              # height of the camera's aim above her feet
WALK, RUN = 0.46, 1.0       # share of the Blueprint's Max Walk Speed
MOUSE, STICK = 0.8, 55.0
REACH, EAT_TIME, BITE = 170.0, 2.2, 0.92
DRAWINGS = 12.0             # drawings per second
LENGTH = 20.0
PI = 3.14159265
MIDDLE, OTHER = 20000.0, 40000.0    # how far below the map the two unseen copies of the ground lie
SOUND_CLASSES = ("Air", "Birds", "TreeBreath", "OtherAir", "Rumble")

# Starting values. Anything here can be read and set by name.
STATE = {
    "Seconds": 0.0, "Started": 0.0, "EatClock": -1.0, "Clock": 0.0, "FlowPhase": 0.0, "AnimTime": 0.0, "PoseFrame": -1.0, "Stride": 0.0, "LastStep": 0.0,
    "ShownSpeed": 0.0, "Lift": 0.0, "Prompt": 0.0, "Heartbeat": 0.0, "Blend": 0.0, "BlendMiddle": 0.0, "BlendOther": 0.0,
}
STATE4 = {"PoseA": (0, 0, 0, 0), "PoseB": (-1, 0, 0, 0), "GroundInfo": (0, 0, 0, 0), "Eaten": (0, 0, 0, 0), "PlayerPos": (0, 0, 0, 0)}


def curve(b, keys, t):
    """Straight lines between the keys, as a sum of clamped ramps."""
    total = keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if v1 != v0:
            ramp = b.remap(t, t0, t1, 0.0, v1 - v0)
            total = ramp if total == 0 else b.add(ramp, total)
    return total


def advance(b):
    """The Timeline's Update: moves the transformation on."""
    b.set("Seconds", b.minimum(b.add(b.get("Seconds"), b.delta()), LENGTH))


def controls(b):
    def held(*names):
        on = b.key(names[0])
        for n in names[1:]:
            on = b.either(on, b.key(n))
        return b.pick(on, 1.0, 0.0)
    sx, sy = b.stick(True)
    ahead = b.clamp(b.add(b.sub(held("W", "Up"), held("S", "Down")), sy), -1.0, 1.0)
    aside = b.clamp(b.add(b.sub(held("D", "Right"), held("A", "Left")), sx), -1.0, 1.0)
    pace = b.add(b.mul(held("LeftShift", "Gamepad_LeftThumbstick"), RUN - WALK), WALK)
    # Walking slantwise is not faster than walking straight.
    pace = b.mul(pace, b.lerp(1.0, 0.7071, b.absolute(b.mul(ahead, aside))))
    b.walk(b.look_yaw(), b.mul(ahead, pace), b.mul(aside, pace))
    mx, my = b.mouse()
    rx, ry = b.stick(False)
    turn = b.mul(b.delta(), STICK)
    b.turn(b.add(b.mul(mx, MOUSE), b.mul(rx, turn)), b.mul(b.add(b.mul(my, MOUSE), b.mul(ry, turn)), -1.0))
    b.jump(b.either(b.key("SpaceBar"), b.key("Gamepad_FaceButton_Bottom")))
    b.when(b.pressed("R"), b.restart)


def tick(b, info):
    """info is SourceArt/forest.json."""
    curves = info["curves"]
    dt = b.minimum(b.delta(), 0.1)
    b.when(b.lt(b.get("Heartbeat"), 0.5), b.open_sound_mix)
    b.set("Heartbeat", b.add(b.get("Heartbeat"), 1.0))
    controls(b)

    x, y, z = b.place()
    feet = b.sub(z, FEET)
    b.set4("PlayerPos", x, y, feet, 0.0)

    # ---- the mushroom
    fresh = b.lt(b.get("Started"), 0.5)
    hungry = b.both(fresh, b.lt(b.get("EatClock"), 0.0))

    def look_for_mushrooms():
        away, mx, my, mz = b.mushroom()
        near = b.lt(away, REACH)
        b.set("Prompt", b.interp(b.get("Prompt"), b.pick(near, 1.0, 0.0), dt, 6.0))

        def pick_it():
            b.set("EatClock", 0.0)
            b.set4("Eaten", mx, my, mz, 1.0)
        b.when(b.both(near, b.either(b.pressed("E"), b.pressed("Gamepad_FaceButton_Left"))), pick_it)

    b.when(hungry, look_for_mushrooms, lambda: b.set("Prompt", b.interp(b.get("Prompt"), 0.0, dt, 6.0)))

    def eating():
        now = b.keep("EatClock", b.add(b.get("EatClock"), dt))

        def bite():
            b.set("Started", 1.0)
            b.set("Seconds", 0.0)
            b.set4("Origin", x, y, 0.0, 0.0)
            b.sound("S_Bite", 0.9, 1.0)
            b.start_timeline()
        b.when(b.both(b.gt(now, BITE), b.lt(b.get("Started"), 0.5)), bite)
        b.when(b.gt(now, EAT_TIME), lambda: b.set("EatClock", -1.0))

    b.when(b.gt(b.get("EatClock"), -0.5), eating)
    if not b.has_timeline:
        b.when(b.gt(b.get("Started"), 0.5), lambda: advance(b))

    # ---- every effect of the transformation
    t = b.get("Seconds")
    b.set("Clock", b.add(b.get("Clock"), b.mul(curve(b, curves["WorldSpeed"], t), dt)))
    b.set("FlowPhase", b.add(b.get("FlowPhase"), b.mul(curve(b, curves["Flow"], t), b.mul(dt, 0.55))))
    for name in ("Breath", "ShadowDrift", "Warm", "GrassWave", "LeafLift", "Stretch", "SkyPink", "SkyOrange", "Palette", "Faces", "Watchers", "Spores"):
        b.set(name, curve(b, curves[name], t))
    morph = b.keep("Morph", curve(b, curves["Morph"], t))
    undulate = b.keep("Undulate", curve(b, curves["Undulate"], t))
    fog = b.keep("Fog", curve(b, curves["Fog"], t))
    sun = b.keep("SunSize", curve(b, curves["SunSize"], t))
    first, last = info["looks"]
    for name, mix in (("SunTint", fog), ("ShadeTint", fog), ("FogColor", fog), ("SunDir", sun)):
        b.set4(name, *(b.lerp(p, q, mix) for p, q in zip(first[name], last[name])), 0.0)
    b.set("FogDist", b.lerp(first["FogDist"], last["FogDist"], fog))

    # ---- the ground as it is drawn: the same sums as the materials
    ox, oy, _, _ = b.get4("Origin")
    dx, dy = b.sub(x, ox), b.sub(y, oy)
    far = b.clamp(b.div(b.root(b.add(b.mul(dx, dx), b.mul(dy, dy))), 12000.0), 0.0, 1.0)
    m = b.keep("Blend", b.clamp(b.sub(b.mul(morph, 1.3), b.mul(far, 0.3)), 0.0, 1.0))
    m = b.keep("Blend", b.mul(b.mul(m, m), b.sub(3.0, b.mul(m, 2.0))))
    middle = b.keep("BlendMiddle", b.mul(b.mul(m, 4.0), b.sub(1.0, m)))
    other = b.keep("BlendOther", b.mul(m, b.sub(b.mul(m, 2.0), 1.0)))
    z0, gx0, gy0 = b.ground(x, y, 0.0)
    z1, gx1, gy1 = b.ground(x, y, MIDDLE)
    z2, gx2, gy2 = b.ground(x, y, OTHER)

    def blended(rest, one, two):
        return b.add(b.mul(b.sub(one, rest), middle), b.mul(b.sub(two, rest), other))
    rise = blended(z0, z1, z2)
    b.set4("GroundInfo", b.add(gx0, blended(gx0, gx1, gx2)), b.add(gy0, blended(gy0, gy1, gy2)), rise, b.minimum(b.sub(z0, feet), 0.0))
    clock = b.get("Clock")
    swell = b.add(b.mul(b.sin(b.add(b.mul(x, 0.0038), b.mul(clock, 0.9))), b.cos(b.sub(b.mul(y, 0.0032), b.mul(clock, 0.7)))),
                  b.mul(b.sin(b.add(b.mul(b.add(x, y), 0.0044), b.mul(clock, 1.35))), 0.45))
    lift = b.keep("Lift", b.add(rise, b.mul(swell, b.mul(undulate, 38.0))))
    b.raise_camera(b.add(lift, CAMERA - FEET))

    # ---- the witch
    pace = b.keep("ShownSpeed", b.interp(b.get("ShownSpeed"), b.speed(), dt, 10.0))
    grounded = b.on_ground()

    def stride():
        # Longer strides when running, so feet do not whirl.
        length = b.remap(pace, 200.0, 520.0, 78.0, 128.0)
        s = b.keep("Stride", b.add(b.get("Stride"), b.div(b.mul(b.mul(pace, dt), PI), length)))
        step = b.floor(b.div(s, PI))

        def footfall():
            b.set("LastStep", step)
            b.when(b.gt(pace, 60.0), lambda: b.sound("S_Step", b.remap(pace, 60.0, 520.0, 0.25, 0.6), b.remap(b.sin(b.mul(step, 2.7)), -1.0, 1.0, 0.9, 1.1)))
        b.when(b.gt(step, b.add(b.get("LastStep"), 0.5)), footfall)
    b.when(grounded, stride)

    time = b.keep("AnimTime", b.add(b.get("AnimTime"), dt))
    drawing = b.floor(b.mul(time, DRAWINGS))

    def redraw():
        b.set("PoseFrame", drawing)
        b.set4("PoseA", time, pace, b.get("Stride"), b.pick(grounded, 0.0, 1.0))
        chewing = b.get("EatClock")
        b.set4("PoseB", b.pick(b.ge(chewing, 0.0), b.clamp(b.div(chewing, EAT_TIME), 0.0, 1.0), -1.0), b.maximum(morph, b.mul(b.get("Started"), 0.03)), 0.0, 0.0)
        # ---- sound follows at the same pace
        away = curve(b, curves["OtherAmbience"], t)
        pitch = curve(b, curves["AudioPitch"], t)
        b.loudness("Air", b.lerp(1.0, 0.45, away), pitch)
        b.loudness("Birds", curve(b, curves["Birds"], t), pitch)
        b.loudness("TreeBreath", b.get("Breath"), 1.0)
        b.loudness("OtherAir", away, 1.0)
        b.loudness("Rumble", curve(b, curves["Rumble"], t), 1.0)
    b.when(b.gt(drawing, b.add(b.get("PoseFrame"), 0.5)), redraw)
    b.camera_place()
