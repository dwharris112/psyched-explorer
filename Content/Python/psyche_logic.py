"""What happens every frame of the game, written once.

psyche_blueprint.py draws this as nodes in BP_Witch. psyche_play.py can also run it directly in
the editor, as an understudy, if the Blueprint could not be made. `b` is one of the two: it offers sums
and comparisons on values, and the few things the engine has to do.

Everything that has to be remembered from frame to frame lives in the Material Parameter Collection
MPC_Transformation, together with the numbers the materials read.
"""
import psyche_body as body
import psyche_evening
import psyche_shadow

HALF_HEIGHT = 62.0          # of the witch's capsule
FEET = HALF_HEIGHT + 1.5    # Unreal keeps a walking capsule a little above the floor
CAMERA = 120.0              # height of the camera's aim above her feet
REACH, EAT_TIME, BITE = 170.0, 2.2, 0.92
DRAWINGS = 12.0             # how often in a second the sounds and her curiosity are looked after
LENGTH = 20.0
PI = 3.14159265
MIDDLE, OTHER = 20000.0, 40000.0    # how far below the map the two unseen copies of the ground lie
TRAIL = body.TRAIL
CLOSE_UP = 98.0            # from a mushroom to the camera that looks at it
SOUND_CLASSES = ("Air", "Birds", "TreeBreath", "OtherAir", "Rumble", "Indoors", "Hearth", "Evening")

# Starting values. Anything here can be read and set by name.
STATE = {
    "Seconds": 0.0, "Started": 0.0, "EatClock": -1.0, "Clock": 0.0, "FlowPhase": 0.0, "AnimTime": 0.0, "PoseFrame": -1.0, "Stride": 0.0, "LastStep": 0.0,
    "ShownSpeed": 0.0, "Lift": 0.0, "Prompt": 0.0, "Heartbeat": 0.0, "Blend": 0.0, "BlendMiddle": 0.0, "BlendOther": 0.0, "OtherSound": 0.0,
    **body.STATE, "UnderZ": 0.0, "UnderX": 0.0, "UnderY": 0.0,
}
STATE4 = {"PoseA": (0, 0, 0, 0), "PoseB": (-1, 0, 0, 0), "GroundInfo": (0, 0, 0, 0), "Eaten": (0, 0, 0, 0), "PlayerPos": (0, 0, 0, 0), **body.STATE4, **psyche_shadow.STATE4}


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
    b.set("Seconds", b.minimum(b.add(b.get("Seconds"), b.mul(b.delta(), b.sub(1.0, b.get("Pause")))), LENGTH))


def tick(b, info):
    """info is SourceArt/forest.json."""
    curves = info["curves"]
    dt = b.minimum(b.delta(), 0.1)
    b.when(b.lt(b.get("Heartbeat"), 0.5), b.open_sound_mix)
    b.set("Heartbeat", b.add(b.get("Heartbeat"), 1.0))
    body.controls(b, dt)

    x, y, z = b.place()
    feet = b.sub(z, FEET)
    b.set4("PlayerPos", x, y, feet, 0.0)

    # ---- the mushroom. psyche_home.py asks what to do with it, and sets Consume when she eats it.
    def swallow():
        mx, my, mz, _ = b.get4("MushroomAt")
        b.set("EatClock", 0.0)
        b.set4("Eaten", mx, my, mz, 1.0)
    b.when(b.both(b.gt(b.get("Consume"), 0.5), b.both(b.lt(b.get("Started"), 0.5), b.lt(b.get("EatClock"), 0.0))), swallow)
    b.set("Consume", 0.0)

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
        b.when(b.both(b.gt(b.get("Started"), 0.5), b.lt(b.get("Homeward"), 0.5)), lambda: advance(b))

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
    psyche_evening.tint(b)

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

    # ---- the ground under her shadow
    def under(px, py):
        rest, rx, ry = b.ground(px, py, 0.0)
        for name, value in (("UnderZ", rest), ("UnderX", rx), ("UnderY", ry)):
            b.set(name, value)

        def changed():
            one, ox1, oy1 = b.ground(px, py, MIDDLE)
            two, ox2, oy2 = b.ground(px, py, OTHER)
            for name, value in (("UnderZ", blended(rest, one, two)), ("UnderX", blended(rx, ox1, ox2)), ("UnderY", blended(ry, oy1, oy2))):
                b.set(name, b.add(b.get(name), value))
        b.when(b.gt(m, 0.0001), changed)
        return b.get("UnderZ"), b.get("UnderX"), b.get("UnderY")
    psyche_shadow.fall(b, info["sun"], x, y, feet, under)

    # ---- the witch
    grounded = body.stand(b, dt, x, y, feet, z0)
    body.gestures(b, dt, body.yaw_of(info["sun"]))
    body.reach(b, dt, feet)
    body.gaze(b, dt, x, y, b.add(feet, 92.0))
    b.when(grounded, lambda: body.stride(b, dt, x, y))
    body.camera(b, dt, x, y, z, CAMERA - FEET, lift)
    time = b.keep("AnimTime", b.add(b.get("AnimTime"), dt))
    body.poses(b)
    chewing = b.get("EatClock")
    b.set4("PoseB", b.pick(b.ge(chewing, 0.0), b.clamp(b.div(chewing, EAT_TIME), 0.0, 1.0), -1.0), b.maximum(morph, b.mul(b.get("Started"), 0.03)), b.get("SeatHigh"), b.get("SeatBack"))
    drawing = b.floor(b.mul(time, DRAWINGS))

    def redraw():
        b.set("PoseFrame", drawing)
        body.notice(b, x, y)
        # ---- sounds
        away = curve(b, curves["OtherAmbience"], t)
        pitch = curve(b, curves["AudioPitch"], t)
        walls = b.mul(b.get("Inside"), b.sub(1.0, b.mul(b.get("DoorOpen"), 0.55)))      # they keep most of the forest out
        b.loudness("Air", b.mul(b.lerp(1.0, 0.45, away), b.lerp(1.0, 0.25, walls)), pitch)
        b.loudness("Birds", b.mul(curve(b, curves["Birds"], t), b.lerp(1.0, 0.4, walls)), pitch)
        b.loudness("Indoors", b.mul(walls, b.sub(1.0, away)), pitch)
        b.loudness("Hearth", b.lerp(0.25, 1.0, b.get("Fire")), 1.0)
        b.loudness("TreeBreath", b.get("Breath"), 1.0)
        b.set("OtherSound", away)
        b.loudness("Rumble", curve(b, curves["Rumble"], t), 1.0)
        psyche_evening.sounds(b)
    b.when(b.gt(drawing, b.add(b.get("PoseFrame"), 0.5)), redraw)
    b.camera_place()
