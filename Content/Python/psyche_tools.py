"""Small helpers for the parts of the game's logic. `b` draws nodes or does it directly, as everywhere."""


def any_of(b, names):
    """Whether one of these keys was just pressed."""
    on = b.pressed(names[0])
    for n in names[1:]:
        on = b.either(on, b.pressed(n))
    return on


def is_(b, value, number):
    """Whether a number that is kept as a decimal is this one."""
    return b.lt(b.absolute(b.sub(value, number)), 0.5)


def soft(b, k):
    return b.mul(b.mul(k, k), b.sub(3.0, b.mul(k, 2.0)))


def pose_time(b, t, a, z, v0, v1):
    """From v0 to v1 between two moments, starting and ending softly."""
    return b.lerp(v0, v1, soft(b, b.remap(t, a, z, 0.0, 1.0)))


def glide(b, name, goal, dt, seconds):
    """Moves a kept number towards a goal at an even pace. The goal is 0 to 1."""
    now, step = b.get(name), b.div(dt, seconds)
    b.set(name, b.pick(b.gt(goal, now), b.minimum(b.add(now, step), goal), b.maximum(b.sub(now, step), goal)))


def choose(b, number, values):
    """The value for a whole number that counts from 0. The values may be numbers or worked out."""
    found = values[0]
    for k, v in enumerate(values[1:], 1):
        if not (isinstance(v, float) and isinstance(values[k - 1], float) and v == values[k - 1]):
            found = b.pick(b.gt(number, k - 0.5), v, found)
    return found


def is_set(b, value, bit):
    """Whether a number that is a sum of 1, 2, 4, 8 ... has the one with this place in it."""
    return odd(b, b.floor(b.div(value, float(2 ** bit))))


def odd(b, whole):
    return b.gt(b.sub(whole, b.mul(b.floor(b.mul(whole, 0.5)), 2.0)), 0.5)
