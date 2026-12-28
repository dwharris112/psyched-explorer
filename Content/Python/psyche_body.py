"""How the player moves: her keys, her camera and the numbers that PsycheRig.hlsl poses her from. psyche_logic.py runs
it once a frame, written the same way: `b` draws nodes or does it directly.

She is not a skeleton. Her material works out where every part of her is, so there are no animation files to blend.
What a movement looks like is in the shader; when it happens, how much and how fast is here.
"""
import math

import psyche_moves as moves
from psyche_moves import PLAY

PI = 3.14159265
TRAIL = 60000.0         # how far below the map the bare ground of the trails lies, for the sound of her steps
WALK, NORMAL, RUN = 160.0, 340.0, 550.0         # cm/s
MOUSE, STICK = 0.8, 55.0
ARM, SPRINT_ARM, INDOORS, CLOSER = 340.0, 30.0, 115.0, 150.0      # the camera: how far behind her, how much further when she runs, how much closer in the house, and when somebody wants to look closely
ARM_LEAST = 62.0
VIEW, SPRINT_VIEW, CLOSE_VIEW = 80.0, 7.0, 24.0  # its angle, how much wider when she runs, how much narrower when somebody looks closely
CURIOUS, CURIOUS_THERE = 1400.0, 2600.0         # how far away something may be that she glances at, here and in the other dimension
# What there is to glance at in the forest, at the height of her eyes. Other parts of the game add things with the tag Curious.
THINGS = {"Bridge": (2330.0, 2043.0, -110.0), "FallenTree": (2590.0, 4262.0, 0.0), "Oak": (5200.0, -2100.0, 330.0), "Gate": (3190.0, -1500.0, 90.0), "SplitStone": (-1830.0, 845.0, 60.0),
          "StackedStones": (-4100.0, -3100.0, 180.0), "Rocker": (-3159.0, -609.0, 330.0)}

# Settings of Unreal's own character movement.
MOVEMENT = {
    "orient_rotation_to_movement": True, "max_walk_speed": RUN, "max_acceleration": 2300.0, "braking_deceleration_walking": 1300.0, "jump_z_velocity": 520.0, "air_control": 0.42, "max_step_height": 45.0,
    "use_separate_braking_friction": True, "braking_friction": 3.0, "ground_friction": 9.0, "gravity_scale": 1.5, "falling_lateral_friction": 0.4,
}
TURNS = 640.0           # degrees in a second

STATE = {
    "Stroll": 0.0, "JumpWant": 0.0, "TurnRate": 0.0, "LastSpeed": 0.0, "LeanAhead": 0.0, "LeanRight": 0.0, "GazeRight": 0.0, "GazeDown": 0.0, "SlopeAhead": 0.0, "SlopeRight": 0.0,
    "InAir": 0.0, "AirTime": 0.0, "FallSpeed": 0.0, "Falling": 0.0, "Landing": 0.0, "LandWant": 0.0, "Bump": 0.0, "LastFeet": -99999.0, "Sink": 0.0, "SmallStep": 0.0, "SmallAmount": 0.0,
    "ActCut": 0.0, "NextIdle": 7.0, "IdleCount": 0.0, "WasSat": 0.0, "Reacted": 0.0, "RunView": 0.0, "Closely": 0.0, "CamFar": ARM, "GroundFeet": 0.0, "CamStay": 0.0,
    "Drift": 0.0, "Lead": 0.0, "WantYaw": 0.0, "Wants": 0.0, "ReachOn": 0.0, "ReachAhead": 0.0, "ReachRight": 0.0, "ReachHigh": 0.0,
}
STATE4 = {"Gaze": (0, 0, 0, 0), "PoseD": (0, 0, 0, 0), "PoseE": (0, 0, 0, 0), "PoseF": (0, 0, 0, 0), "PoseG": (0, 0, 0, 0), "PoseH": (0, 0, 0, 0)}

# How long each gesture takes, in seconds. The same order as psyche_moves.GESTURES.
SECONDS = dict(look_around=4.4, shift=3.6, shade_eyes=3.4, dust_off=1.9, pick_up=1.0, operate=2.4, read=3.0, hand_over=1.6, take_back=1.4, talk=2.6, startle=0.9, examine_thing=3.0, wave=1.7, hat=1.5, point=1.8,
               shrug=1.1, think=3.4, touch=0.75)
REACH = 36.0            # how far to the side or ahead her hand is sent. Things further away give the direction
IDLE = ("look_around", "hat", "shade_eyes", "shift", "think")       # one after the other while she stands around


# ---------------------------------------------------------------- small sums


def soft(b, k): return b.mul(b.mul(k, k), b.sub(3.0, b.mul(k, 2.0)))
def yes(b, choice): return b.pick(choice, 1.0, 0.0)


def wrap(b, angle):
    """The short way round, -180 to 180 degrees."""
    return b.sub(angle, b.mul(b.floor(b.div(b.add(angle, 180.0), 360.0)), 360.0))


def ease(b, name, goal, dt, speed): return b.keep(name, b.interp(b.get(name), goal, dt, speed))


def glide(b, name, goal, step):
    now = b.get(name)
    return b.keep(name, b.pick(b.gt(goal, now), b.minimum(b.add(now, step), goal), b.maximum(b.sub(now, step), goal)))


def table(b, number, values):
    """The value for a whole number that counts from 1."""
    found = values[0]
    for k, v in enumerate(values[1:], 2):
        if v != values[k - 2]:
            found = b.pick(b.gt(number, k - 0.5), v, found)
    return found


def any_of(b, test, names):
    on = test(names[0])
    for n in names[1:]:
        on = b.either(on, test(n))
    return on


# ---------------------------------------------------------------- keys


def controls(b, dt):
    """Hold is set while she wakes up, sits, reads or looks at something. Sitting down, or when LookFree says so, she may still look around."""
    may_walk = b.lt(b.get("Hold"), 0.5)
    free = yes(b, may_walk)
    look = yes(b, b.either(b.either(may_walk, b.gt(b.get("LookFree"), 0.5)), b.lt(b.absolute(b.sub(b.get("Mode"), 4.0)), 0.5)))

    def held(*names): return yes(b, any_of(b, b.key, names))
    b.when(b.both(may_walk, b.pressed("LeftControl")), lambda: b.set("Stroll", b.sub(1.0, b.get("Stroll"))))
    sx, sy = b.stick(True)
    ahead = b.clamp(b.add(b.sub(held("W", "Up"), held("S", "Down")), sy), -1.0, 1.0)
    aside = b.clamp(b.add(b.sub(held("D", "Right"), held("A", "Left")), sx), -1.0, 1.0)
    runs = any_of(b, b.key, ("LeftShift", "Gamepad_LeftThumbstick", "Gamepad_RightTrigger"))
    pace = b.pick(runs, 1.0, b.pick(b.gt(b.get("Stroll"), 0.5), WALK / RUN, NORMAL / RUN))
    # Walking slantwise is not faster than walking straight.
    pace = b.mul(b.mul(pace, b.lerp(1.0, 0.7071, b.absolute(b.mul(ahead, aside)))), free)
    b.walk(b.look_yaw(), b.mul(ahead, pace), b.mul(aside, pace))
    # Where she wants to go, for the head and the shoulders, which are quicker than her feet.
    wants = b.both(may_walk, b.gt(b.add(b.absolute(ahead), b.absolute(aside)), 0.15))
    b.set("Wants", yes(b, wants))
    b.when(wants, lambda: b.set("WantYaw", b.add(b.look_yaw(), b.aim(0.0, 0.0, 0.0, ahead, aside, 0.0)[0])))

    mx, my = b.mouse()
    rx, ry = b.stick(False)
    turn = b.mul(b.delta(), STICK)
    # A stick that is pushed a little turns slowly, for looking at something small. So does the mouse then.
    gentle = b.sub(1.0, b.mul(b.get("Closely"), 0.45))
    b.turn(b.mul(b.mul(b.add(b.mul(mx, MOUSE), b.mul(b.mul(rx, b.absolute(rx)), turn)), look), gentle), b.mul(b.mul(b.add(b.mul(my, MOUSE), b.mul(b.mul(ry, b.absolute(ry)), turn)), b.mul(look, -1.0)), gentle))
    # A jump that is asked for a moment too early still happens when she lands.
    asked = any_of(b, b.pressed, ("SpaceBar", "Gamepad_FaceButton_Bottom"))
    b.set("JumpWant", b.mul(b.pick(asked, 0.13, b.maximum(b.sub(b.get("JumpWant"), dt), 0.0)), free))
    b.jump(b.gt(b.get("JumpWant"), 0.0))
    b.when(b.both(may_walk, b.either(b.pressed("R"), b.pressed("Gamepad_Special_Right"))), b.restart)
    closely = b.both(b.both(may_walk, any_of(b, b.key, ("RightMouseButton", "Gamepad_LeftTrigger"))), b.lt(b.absolute(b.get("Mode")), 0.5))
    ease(b, "Closely", yes(b, closely), dt, 5.0)


# ---------------------------------------------------------------- where she stands


def stand(b, dt, x, y, feet, z0):
    """On the ground or in the air, uphill or downhill, turning or landing. Returns whether she stands on something."""
    grounded = b.on_ground()
    vx, vy, vz = b.velocity()
    speed = b.root(b.add(b.mul(vx, vx), b.mul(vy, vy)))
    per = b.div(1.0, b.maximum(dt, 0.001))

    # ---- turning
    yaw = b.facing()
    rate = b.clamp(b.mul(wrap(b, b.sub(yaw, b.get("Facing"))), per), -720.0, 720.0)
    ease(b, "TurnRate", rate, dt, 12.0)
    b.set("Facing", yaw)

    def swing():
        """Somebody asked her to turn to something. She does it with small steps instead of all at once."""
        b.set("FaceTime", b.sub(b.get("FaceTime"), dt))
        way = wrap(b, b.sub(b.get("FaceYaw"), b.get("Facing")))
        most = b.mul(dt, 330.0)
        b.turn_her(b.add(b.get("Facing"), b.maximum(b.minimum(b.mul(way, b.minimum(b.mul(dt, 11.0), 1.0)), most), b.mul(most, -1.0))))
    b.when(b.gt(b.get("FaceTime"), 0.0), swing)

    # ---- leaning into a turn, and with the push of starting and stopping
    # While she turns, and along a wall, she does not move where she faces. Her steps go where she really goes.
    drift = b.keep("Drift", b.mul(b.pick(b.gt(speed, 12.0), wrap(b, b.sub(b.aim(0.0, 0.0, 0.0, vx, vy, 0.0)[0], yaw)), 0.0), PI / 180.0))
    lead = b.mul(b.clamp(b.mul(wrap(b, b.sub(b.get("WantYaw"), yaw)), PI / 180.0), -1.3, 1.3), b.get("Wants"))
    ease(b, "Lead", lead, dt, b.pick(b.gt(b.absolute(lead), b.absolute(b.get("Lead"))), 16.0, 6.0))
    pushed = b.mul(b.sub(speed, b.get("LastSpeed")), per)
    b.set("LastSpeed", speed)
    planted = yes(b, grounded)
    ease(b, "LeanAhead", b.mul(b.mul(b.clamp(b.div(pushed, 11000.0), -0.13, 0.15), b.cos(drift)), planted), dt, 7.0)
    ease(b, "LeanRight", b.mul(b.clamp(b.add(b.mul(b.get("TurnRate"), b.mul(speed, 1.0 / 260000.0)), b.mul(b.clamp(b.div(pushed, 16000.0), -0.08, 0.1), b.sin(drift))), -0.24, 0.24), planted), dt, 7.0)
    ease(b, "ShownSpeed", speed, dt, 22.0)
    # Small steps while she turns on the spot.
    turns = b.absolute(b.get("TurnRate"))
    ease(b, "SmallAmount", b.mul(b.remap(turns, 25.0, 130.0, 0.0, 1.0), b.remap(speed, 20.0, 110.0, 1.0, 0.0)), dt, 9.0)
    b.set("SmallStep", b.add(b.get("SmallStep"), b.mul(dt, b.add(7.0, b.mul(turns, 0.02)))))

    # ---- up in the air and down again
    def fly():
        b.set("AirTime", b.add(b.get("AirTime"), dt))
        b.set("FallSpeed", b.maximum(b.mul(vz, -1.0), 0.0))

    def come_down():
        def land():
            b.set("LandWant", b.remap(b.get("FallSpeed"), 120.0, 950.0, 0.25, 1.0))
            tread(b, x, y, b.remap(b.get("FallSpeed"), 120.0, 950.0, 0.55, 0.95), 0.78)
        b.when(b.gt(b.get("AirTime"), 0.16), land)
        b.set("AirTime", 0.0)
    b.when(grounded, come_down, fly)
    b.set("LandWant", b.maximum(b.sub(b.get("LandWant"), b.mul(dt, b.add(1.3, b.mul(b.get("LandWant"), 1.6)))), 0.0))
    ease(b, "Landing", b.get("LandWant"), dt, 24.0)
    # A step down is not a fall yet.
    ease(b, "InAir", yes(b, b.gt(b.get("AirTime"), 0.05)), dt, 13.0)
    ease(b, "Falling", b.clamp(b.div(vz, -420.0), -1.0, 1.0), dt, 10.0)

    # The camera goes only half as high as she jumps, so that one can see her jump.
    b.when(grounded, lambda: b.set("GroundFeet", feet))
    ease(b, "CamStay", b.pick(grounded, 0.0, b.mul(b.clamp(b.sub(feet, b.get("GroundFeet")), 0.0, 120.0), 0.5)), dt, 11.0)

    # ---- Unreal lifts her over a step all at once. What is drawn follows softly.
    rose = b.sub(feet, b.get("LastFeet"))
    b.set("LastFeet", feet)
    sudden = b.both(b.both(b.both(grounded, b.lt(b.get("InAir"), 0.05)), b.gt(b.absolute(rose), b.add(3.0, b.mul(b.mul(speed, dt), 0.9)))), b.lt(b.absolute(rose), 60.0))
    b.set("Bump", b.interp(b.sub(b.get("Bump"), b.pick(sudden, rose, 0.0)), 0.0, dt, 11.0))
    # On a slope the round end of Unreal's capsule keeps her a little above the ground. Her feet go down to it.
    above = b.sub(feet, z0)
    near = b.both(b.both(grounded, b.lt(b.get("OnWood"), 0.5)), b.both(b.gt(above, -2.0), b.lt(above, 16.0)))
    ease(b, "Sink", b.pick(near, above, 0.0), dt, 12.0)
    slope_x, slope_y, _, _ = b.get4("GroundInfo")
    turn = b.mul(yaw, PI / 180.0)
    c, s = b.cos(turn), b.sin(turn)
    ease(b, "SlopeAhead", b.pick(near, b.clamp(b.add(b.mul(slope_x, c), b.mul(slope_y, s)), -0.7, 0.7), 0.0), dt, 9.0)
    ease(b, "SlopeRight", b.pick(near, b.clamp(b.sub(b.mul(slope_y, c), b.mul(slope_x, s)), -0.6, 0.6), 0.0), dt, 9.0)
    still = b.both(b.both(grounded, b.lt(speed, 6.0)), b.both(b.lt(b.get("Hold"), 0.5), b.lt(b.absolute(b.get("Mode")), 0.5)))
    b.set("StillTime", b.pick(still, b.add(b.get("StillTime"), dt), 0.0))
    return grounded


# ---------------------------------------------------------------- gestures


def gestures(b, dt, sun_yaw):
    """One at a time. What another part of the game asks for comes first, then small reactions, then habits."""
    def ask(name):
        """A gesture of her own accord. It ends as soon as she has something better to do."""
        b.set("ActWant", moves.number(name))
        b.set("ActKeep", 0.0)
        b.set("ActIdle", 1.0)

    def idly():
        idle_ = b.get("StillTime")
        b.when(b.lt(idle_, 1.0), lambda: b.set("NextIdle", 6.5))

        def next_one():
            k = b.keep("IdleCount", b.sub(b.add(b.get("IdleCount"), 1.0), b.mul(b.floor(b.div(b.add(b.get("IdleCount"), 1.0), float(len(IDLE)))), float(len(IDLE)))))
            b.set("NextIdle", b.add(idle_, b.add(9.5, b.mul(b.sin(b.mul(b.get("AnimTime"), 3.1)), 2.5))))
            b.set("ActKeep", 0.0)
            b.set("ActIdle", 1.0)
            chosen = b.keep("ActWant", table(b, b.add(k, 1.0), [moves.number(n) for n in IDLE]))
            # Against the sun only when she faces it, and is outside.
            to_sun = b.absolute(wrap(b, b.sub(sun_yaw, b.get("Facing"))))
            no_sun = b.both(b.lt(b.absolute(b.sub(chosen, moves.number("shade_eyes"))), 0.5), b.either(b.gt(to_sun, 60.0), b.either(b.gt(b.get("Inside"), 0.5), b.gt(b.get("Seconds"), 12.0))))
            b.when(no_sun, lambda: b.set("ActWant", moves.number("look_around")))
        b.when(b.gt(idle_, b.get("NextIdle")), next_one)
        # She gets up and brushes herself off.
        b.when(b.both(b.gt(b.get("WasSat"), 0.5), b.lt(b.get("SitDown"), 0.02)), lambda: (b.set("WasSat", 0.0), ask("dust_off")))
        # The forest changes around her, and then it is another place.
        b.when(b.both(b.lt(b.get("Reacted"), 0.5), b.gt(b.get("Seconds"), 4.6)), lambda: (b.set("Reacted", 1.0), ask("startle")))
        b.when(b.both(b.lt(b.get("Reacted"), 1.5), b.gt(b.get("Seconds"), 19.95)), lambda: (b.set("Reacted", 2.0), ask("look_around")))
    calm = b.both(b.both(b.lt(b.absolute(b.get("Mode")), 0.5), b.lt(b.get("EatClock"), 0.0)), b.both(b.lt(b.get("Act"), 0.5), b.lt(b.get("ActWant"), 0.5)))
    b.when(b.gt(b.get("SitDown"), 0.6), lambda: b.set("WasSat", 1.0))
    b.when(calm, idly)

    # Her own habits stop when she walks on, or when another part takes over.
    b.when(b.both(b.gt(b.get("ActIdle"), 0.5), b.either(b.gt(b.get("ShownSpeed"), 60.0), b.either(b.gt(b.absolute(b.get("Mode")), 0.5), b.gt(b.get("AirTime"), 0.1)))),
           lambda: (b.set("ActWant", 0.0), b.set("ActCut", 1.0), b.when(b.lt(b.get("Act"), 0.5), lambda: b.set("ActIdle", 0.0))))
    waiting = b.gt(b.get("ActWant"), 0.5)

    def begin():
        b.set("Act", b.get("ActWant"))
        b.set("ActWant", 0.0)
        b.set("ActTime", 0.0)
        b.set("ActCut", 0.0)
        starts(b)
    b.when(b.both(waiting, b.lt(b.get("ActAmount"), 0.04)), begin)
    b.set("ActTime", b.add(b.get("ActTime"), dt))
    lasts = table(b, b.get("Act"), [SECONDS[n] for n in moves.GESTURES])
    on = b.both(b.both(b.gt(b.get("Act"), 0.5), b.lt(b.get("ActCut"), 0.5)), b.both(b.lt(b.get("ActWant"), 0.5), b.either(b.lt(b.get("ActTime"), lasts), b.gt(b.get("ActKeep"), 0.5))))
    glide(b, "ActAmount", yes(b, on), b.mul(dt, b.pick(b.lt(b.absolute(b.sub(b.get("Act"), moves.number("startle"))), 0.5), 7.0, 3.4)))

    def over():
        b.set("Act", 0.0)
        b.set("ActIdle", 0.0)
    b.when(b.both(b.both(b.gt(b.get("Act"), 0.5), b.lt(b.get("ActAmount"), 0.01)), b.gt(b.get("ActTime"), 0.2)), over)


# ---------------------------------------------------------------- what she reaches for


def seen_from_her(b, feet_yaw):
    """The thing, ahead of her and to her right."""
    x, y, _ = b.place()
    tx, ty, high, kind = b.get4("Thing")
    turn = b.mul(feet_yaw, PI / 180.0)
    c, s = b.cos(turn), b.sin(turn)
    dx, dy = b.sub(tx, x), b.sub(ty, y)
    return b.add(b.mul(dx, c), b.mul(dy, s)), b.sub(b.mul(dy, c), b.mul(dx, s)), high, kind, tx, ty


def starts(b):
    """A gesture begins: does it have a place, and which hand is nearer? 1 is the right one, -1 the left one, 0 none."""
    ahead, right, _, kind, _, _ = seen_from_her(b, b.get("Facing"))
    near = b.lt(b.root(b.add(b.mul(ahead, ahead), b.mul(right, right))), 300.0)
    by_itself = b.both(b.gt(kind, 1.5), b.either(*(b.lt(b.absolute(b.sub(b.get("Act"), moves.number(n))), 0.5) for n in ("pick_up", "operate"))))
    left = b.both(b.lt(right, -10.0), b.lt(b.get("Started"), 0.5))      # later there is a mushroom in it
    b.set("ReachOn", b.pick(b.both(near, b.either(b.gt(b.get("ActAt"), 0.5), by_itself)), b.pick(left, -1.0, 1.0), 0.0))
    b.set("ActAt", 0.0)


def reach(b, dt, feet):
    """Where the hand has to go, as she sees it."""
    ahead, right, high, kind, tx, ty = seen_from_her(b, b.get("Facing"))
    away = b.root(b.add(b.mul(ahead, ahead), b.mul(right, right)))
    near = b.div(REACH, b.maximum(away, REACH))
    low = b.lt(b.absolute(b.sub(b.get("Act"), moves.number("pick_up"))), 0.5)
    high = b.pick(b.gt(kind, 1.5), b.pick(low, 7.0, 60.0), high)
    fast = b.pick(b.lt(b.get("ActAmount"), 0.06), 60.0, 13.0)
    ease(b, "ReachAhead", b.maximum(b.mul(ahead, near), 9.0), dt, fast)
    ease(b, "ReachRight", b.mul(right, near), dt, fast)
    ease(b, "ReachHigh", b.clamp(high, 3.0, 108.0), dt, fast)
    on = b.both(b.gt(b.absolute(b.get("ReachOn")), 0.5), b.gt(b.get("Act"), 0.5))
    b.when(b.both(b.both(on, b.gt(away, 15.0)), b.lt(b.get("ActTime"), 0.9)), lambda: moves.look_at(b, tx, ty, b.add(feet, high)))
    # The mushroom is eaten where it grew.
    eats = b.both(b.gt(b.get("EatClock"), -0.5), b.both(b.gt(kind, 0.5), b.lt(away, 300.0)))
    b.set4("PoseH", b.get("ReachAhead"), b.get("ReachRight"), b.get("ReachHigh"), b.pick(on, b.get("ReachOn"), yes(b, eats)))


# ---------------------------------------------------------------- where she looks


def notice(b, x, y):
    """A few times a second: whether something near her is worth a glance."""
    b.set4("Gaze", 0.0, 0.0, 0.0, 0.0)

    def glance(tag, far):
        away, tx, ty, tz = b.nearest_spot(tag)
        b.when(b.both(b.lt(away, far), b.gt(away, 60.0)), lambda: b.set4("Gaze", tx, ty, tz, 1.0))
    b.when(b.lt(b.get("Watchers"), 0.5), lambda: glance("Curious", CURIOUS), lambda: (glance("CuriousThere", CURIOUS_THERE), glance("Curious", CURIOUS)))

    def mushroom():
        away, tx, ty, tz = b.mushroom()
        b.when(b.lt(away, 460.0), lambda: b.set4("Gaze", tx, ty, b.sub(tz, 40.0), 1.0))
    b.when(b.lt(b.get("Started"), 0.5), mushroom)


def gaze(b, dt, x, y, eyes):
    """Her head follows what another part of the game points out, something curious, or the camera."""
    lx, ly, lz, left = b.get4("LookAt")
    gx, gy, gz, seen = b.get4("Gaze")
    asked = b.gt(left, 0.0)
    # Every now and then she turns back to where she is going.
    notices = b.both(b.gt(seen, 0.5), b.gt(b.sin(b.mul(b.get("AnimTime"), 0.9)), -0.55))
    to_yaw, to_pitch = b.aim(x, y, eyes, b.pick(asked, lx, gx), b.pick(asked, ly, gy), b.pick(asked, lz, gz))
    right_to = wrap(b, b.sub(to_yaw, b.get("Facing")))
    pitch, yaw = b.look_pitch(), b.look_yaw()
    right_look = wrap(b, b.sub(yaw, b.get("Facing")))
    # Not over her shoulder: then she looks ahead.
    ahead = b.lt(b.absolute(right_to), 105.0)
    along = b.mul(right_look, b.remap(b.absolute(right_look), 85.0, 125.0, 0.62, 0.0))
    looks = b.both(ahead, b.either(asked, b.both(notices, b.lt(b.get("ShownSpeed"), 420.0))))
    busy = b.either(b.gt(b.get("SitDown"), 0.4), b.gt(b.get("LieDown"), 0.1))
    right = b.pick(looks, b.clamp(right_to, -72.0, 72.0), b.pick(busy, 0.0, along))
    down = b.pick(looks, b.clamp(b.mul(to_pitch, -0.8), -28.0, 34.0), b.clamp(b.mul(b.add(pitch, 12.0), -0.35), -16.0, 14.0))
    ease(b, "GazeRight", b.mul(right, PI / 180.0), dt, 4.6)
    ease(b, "GazeDown", b.mul(down, PI / 180.0), dt, 4.6)
    b.set4("LookAt", lx, ly, lz, b.maximum(b.sub(left, dt), 0.0))


# ---------------------------------------------------------------- the camera


def camera(b, dt, x, y, z, height, lift):
    """height: of what the camera looks at, above her middle. lift: how much higher the drawn ground is than the real one."""
    b.raise_camera(b.add(b.add(lift, height), b.sub(b.get("Bump"), b.add(b.mul(b.get("Landing"), 5.0), b.add(b.mul(b.get("RunView"), 6.0), b.get("CamStay"))))))
    fast = b.mul(b.remap(b.get("ShownSpeed"), NORMAL + 40.0, RUN - 30.0, 0.0, 1.0), b.sub(1.0, b.get("Inside")))
    ease(b, "RunView", fast, dt, 3.2)
    closely = soft(b, b.get("Closely"))
    far = b.sub(b.add(ARM, b.mul(b.get("RunView"), SPRINT_ARM)), b.minimum(b.add(b.mul(b.get("Inside"), INDOORS), b.mul(closely, CLOSER)), 205.0))

    def look():
        # Nothing may stand between her and the camera: first the ground, then trunks, rocks and, seen from outside, the house.
        # Inside, the walls behind the camera are not drawn, so it does not have to squeeze into a corner.
        ax, ay, az = b.look_way()
        things = b.way_back("things", x, y, b.add(z, height), ax, ay, az, far, 11.0)
        free = b.minimum(b.way_back("ground", x, y, b.add(z, height), ax, ay, az, far, 14.0), b.lerp(things, far, b.get("Inside")))
        free = b.maximum(free, ARM_LEAST)
        now = b.get("CamFar")
        # Quickly out of the way, slowly back.
        b.set("CamFar", b.interp(now, free, dt, b.pick(b.lt(free, now), 16.0, 2.8)))
        b.lens(b.sub(ARM, b.get("CamFar")), b.sub(b.add(VIEW, b.mul(b.get("RunView"), SPRINT_VIEW)), b.mul(closely, CLOSE_VIEW)))
    b.optional("the moving camera", look)


# ---------------------------------------------------------------- together


def step_length(b, speed):
    """How far one step reaches. The same as moves.step_length and psy_stepLength in PsycheRig.hlsl."""
    return b.add(b.add(20.0, b.remap(speed, 0.0, 160.0, 0.0, 30.0)), b.add(b.remap(speed, 160.0, 340.0, 0.0, 38.0), b.remap(speed, 340.0, 550.0, 0.0, 40.0)))


def tread(b, x, y, volume, pitch):
    def step(name): b.sound(name, volume, pitch)
    b.when(b.gt(b.get("OnWood"), 0.5), lambda: step("S_StepWood"), lambda: b.when(b.touches(x, y, TRAIL), lambda: step("S_StepDirt"), lambda: step("S_StepGrass")))


def stride(b, dt, x, y):
    """A full circle is two steps. A foot comes down at every half."""
    pace = b.get("ShownSpeed")
    s = b.keep("Stride", b.add(b.get("Stride"), b.div(b.mul(b.mul(pace, dt), PI), step_length(b, pace))))
    step = b.floor(b.div(s, PI))

    def footfall():
        b.set("LastStep", step)
        b.when(b.gt(pace, 45.0), lambda: tread(b, x, y, b.remap(pace, 60.0, 520.0, 0.22, 0.6), b.remap(b.sin(b.mul(step, 2.7)), -1.0, 1.0, 0.9, 1.1)))
    b.when(b.gt(step, b.add(b.get("LastStep"), 0.5)), footfall)


def poses(b):
    """Hands everything to the shader."""
    b.set4("PoseA", b.get("AnimTime"), b.get("ShownSpeed"), b.get("Stride"), b.get("InAir"))
    b.set4("PoseD", b.get("LeanAhead"), b.get("LeanRight"), b.get("GazeRight"), b.get("GazeDown"))
    b.set4("PoseE", b.get("SlopeAhead"), b.get("SlopeRight"), b.get("Landing"), b.get("Falling"))
    b.set4("PoseF", b.get("Act"), soft(b, b.get("ActAmount")), b.get("ActTime"), b.get("Drift"))
    b.set4("PoseG", b.get("SmallStep"), b.get("SmallAmount"), b.sub(b.get("Bump"), b.get("Sink")), b.get("Lead"))


def yaw_of(direction): return math.degrees(math.atan2(direction[1], direction[0]))
