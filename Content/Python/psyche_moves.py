"""The player: what other parts of the game may ask of her. psyche_body.py does it, once a frame.

    act(b, "hand_over")         one gesture. hold=True keeps it until rest(b)
    act(b, "touch", at=(x, y, high))    the same, and her hand goes to where the thing is. high: above her feet
    at_thing(b, x, y)           where the next pick_up or operate happens
    turn_to(b, x, y)            once
    look_at(b, x, y, z)         every frame while she should look there
    sit_at(b, x, y, z, yaw, high, back)
"""
PLAY, WAKING, READING, EXAMINING, SITTING, LOOKING = 0.0, 1.0, 2.0, 3.0, 4.0, 5.0
GUEST = 6.0         # the controls belong to another part of the game: a conversation, a lever, a scene
MENU = 7.0          # the start menu. Nothing else has begun

GESTURES = ("look_around", "shift", "shade_eyes", "dust_off", "pick_up", "operate", "read", "hand_over", "take_back", "talk", "startle", "examine_thing", "wave", "hat", "point", "shrug", "think", "touch")

STATE = {"Act": 0.0, "ActTime": 0.0, "ActAmount": 0.0, "ActWant": 0.0, "ActKeep": 0.0, "ActIdle": 0.0, "Facing": 0.0, "FaceYaw": 0.0, "FaceTime": 0.0, "StillTime": 0.0, "LookFree": 0.0, "ActAt": 0.0}
# Thing: a place, how high it is above her feet, and 1, or 2 if the height goes by the gesture.
STATE4 = {"LookAt": (0, 0, 0, 0), "Thing": (0, 0, 0, 0)}


def number(name):
    return float(GESTURES.index(name) + 1)


def act(b, name, hold=False, at=None):
    b.set("ActWant", number(name))
    b.set("ActAt", 1.0 if at else 0.0)
    if at:
        b.set4("Thing", *at, 1.0)
    b.set("ActKeep", 1.0 if hold else 0.0)
    b.set("ActIdle", 0.0)


def at_thing(b, x, y):
    """Says where something is that she is about to pick up or to use."""
    b.set4("Thing", x, y, 0.0, 2.0)


def rest(b):
    """Ends a gesture that was asked for with hold."""
    b.set("ActKeep", 0.0)


def look_at(b, x, y, z):
    b.set4("LookAt", x, y, z, 0.3)      # the last number is how much longer she looks there, in seconds


def turn_to(b, x, y):
    """She turns on the spot, with small steps."""
    px, py, pz = b.place()
    b.set("FaceYaw", b.aim(px, py, pz, x, y, pz)[0])
    b.set("FaceTime", 0.9)


def sit_at(b, x, y, z, yaw, high, back, lie=False):
    """x, y, z: where she stands before she sits down. high: of the seat, about 8 for the ground. back: how far behind her it is."""
    b.set("Mode", SITTING)
    b.set("ModeTime", 0.0)
    b.set("Hold", 1.0)
    b.put_player(x, y, z, yaw)
    b.set("SeatHigh", high)
    b.set("SeatBack", back)
    b.set("SitWant", 1.0)
    b.set("LieWant", 1.0 if lie else 0.0)


def step_length(speed):
    """How far one step reaches at a speed. The same as psy_stepLength in PsycheRig.hlsl."""
    part = lambda a, z: min(1.0, max(0.0, (speed - a) / (z - a)))       # noqa: E731
    return 20.0 + 30.0 * part(0.0, 160.0) + 38.0 * part(160.0, 340.0) + 40.0 * part(340.0, 550.0)
