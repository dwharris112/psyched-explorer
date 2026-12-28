"""Where everything of the first quest is, and what can be done there. Centimetres and degrees in the forest's own space.

The purple dimension is the same ground as the forest, bent into another shape. The player walks on the ground at rest,
things of the quest stand on the bent one, and the materials lift the player up to it.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "Content", "Python"))
sys.dont_write_bytecode = True
import psyche_files  # noqa: E402

FEET = 63.5                     # from her soles to the middle of her capsule, as in psyche_logic.py
SUN = (0.698034, 0.612223, 0.371391)    # the sun that never moves (looks[1].SunDir in forest.json)
SUN_YAW = math.degrees(math.atan2(SUN[1], SUN[0]))

WORKSHOP = (-2200.0, 3800.0)
CRYSTALS = (-4450.0, 3280.0)
INVENTION = (-760.0, 7330.0)
BENCH = (-2330.0, 2330.0)       # by the water, where a friend sits
MUSHROOM = (2684.0, 4188.0)     # the way in, and the way out
with open(os.path.join(ROOT, "SourceArt", "home.json"), encoding="utf-8") as _f:
    _first = json.load(_f)["first"]
EATEN = [_first[0], _first[1], _first[2] + FEET]

# The hill only exists in the dimension. The same numbers are in PsycheCommon.hlsl (psy_hill).
HILL, HILL_HIGH, HILL_TOP, HILL_FOOT = (-2800.0, 6150.0), 470.0, 420.0, 1450.0


def hill(x, y):
    d = np.clip((HILL_FOOT - np.hypot(np.asarray(x) - HILL[0], np.asarray(y) - HILL[1])) / (HILL_FOOT - HILL_TOP), 0, 1)
    return HILL_HIGH * d * d * (3 - 2 * d)


class Ground:
    """Height of the ground on its grid of 230 cm, as triangles."""

    def __init__(self):
        packs = {m.name: m for f in ("Forest/Collision.mesh", "Home/Solid.mesh") for m in psyche_files.read(os.path.join(ROOT, "SourceArt", f))}
        self.packs = packs
        self.rest, self.middle, self.other = (np.array(packs[n].column(2)).reshape(101, 101) for n in ("CollisionGround", "CollisionGroundMiddleb", "CollisionGroundOtherb"))
        t = np.array(packs["CollisionGround"].corners()[:3])
        self.falling = {int(v) for v in t} == {0, 1, 101}      # which way the squares are cut in two

    def height(self, x, y, grid=None):
        z = self.rest if grid is None else grid
        i, j = (y + 11500.0) / 230.0, (x + 11500.0) / 230.0
        a, b = int(math.floor(i)), int(math.floor(j))
        f, e = i - a, j - b
        p, q, r, s = z[a, b], z[a, b + 1], z[a + 1, b], z[a + 1, b + 1]
        if self.falling:
            return p + (q - p) * e + (r - p) * f if e + f <= 1 else s + (r - s) * (1 - e) + (q - s) * (1 - f)
        return p + (s - r) * e + (r - p) * f if f >= e else p + (q - p) * e + (s - q) * f

    def drawn(self, x, y):
        """The ground of the dimension as it is seen, with the hill."""
        axis = -11500.0 + 230.0 * np.arange(101)
        if not hasattr(self, "raised"):
            self.raised = self.other + hill(axis[None, :], axis[:, None])
        return self.height(x, y, self.raised)


GROUND = Ground()


def ahead(at, yaw, far, aside=0.0):
    """A point in front of another, and to the right of it."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return at[0] + c * far - s * aside, at[1] + s * far + c * aside


# ---------------------------------------------------------------- things

CHAIR, CHAIR_YAW = (-2340.0, 3780.0), 12.0                      # his folding chair in front of the rock
ROCK = ahead(CHAIR, CHAIR_YAW, 190.0)
TOP = HILL
WATCH = SUN_YAW                                                 # everybody on the hill looks at the sun
MACHINE = ahead(TOP, WATCH + 90.0, -40.0 + 0.0, 0.0)
MACHINE = (TOP[0] + 300.0 * math.cos(math.radians(WATCH + 118)), TOP[1] + 300.0 * math.sin(math.radians(WATCH + 118)))
SEAT_M = ahead(TOP, WATCH, -60.0, 30.0)                         # on the hill: his chair, the empty one to the right, and his friend's to the left
SEAT_W = ahead(TOP, WATCH, -72.0, 165.0)
SEAT_F = ahead(TOP, WATCH, -72.0, -105.0)

# The path of the light: from the sun to the first mirror, to the second, to the third, into the big crystal.
MIRRORS = {"A": ahead(CRYSTALS, 40.0, 330.0), "B": ahead(CRYSTALS, 175.0, 330.0), "C": ahead(CRYSTALS, 285.0, 340.0)}
CRYSTAL = ahead(CRYSTALS, 95.0, 300.0)


TURNS = (2, 3, 2)               # how often each mirror has to be turned until it looks where it should
INVENTION_YAW = 210.0           # the front of the contraption
STONES = {"A": (215.0, -190.0), "B": (260.0, 90.0), "C": (190.0, 250.0)}        # where the stones lie: in front of it, and to its left


def yaw_to(a, b): return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def on_foot(at, yaw):
    """A place for the witch: the middle of her capsule on the ground at rest."""
    return (at[0], at[1], GROUND.height(*at) + FEET, yaw, 46.0, 46.0)


def stands(at, yaw):
    """A place for somebody who belongs to the dimension: on the ground as it is drawn."""
    return (at[0], at[1], GROUND.drawn(*at), yaw, 0.0, 0.0)


m_hill = ahead(MACHINE, WATCH - 62.0, 235.0)
MARKS = {
    # for Morrow
    "m_rock": stands(CHAIR, CHAIR_YAW), "m_hill": stands(m_hill, yaw_to(m_hill, ahead(TOP, WATCH + 180, 400))), "m_prism": stands(ahead(CRYSTALS, -14.0, 262.0), 62.0),
    "m_weight": stands(ahead(INVENTION, INVENTION_YAW, 130.0, -318.0), INVENTION_YAW + 40.0), "m_machine": stands(ahead(MACHINE, WATCH - 62.0, 150.0), WATCH + 118.0), "m_seat": stands(SEAT_M, WATCH),
    # for the witch
    "bench_friend": on_foot(ahead(BENCH, -90.0, 46.0, -62.0), -90.0), "bench_hill": on_foot(ahead(SEAT_W, WATCH, 40.0), WATCH), "bench_rock": on_foot(ahead(CHAIR, CHAIR_YAW, 40.0, 130.0), CHAIR_YAW),
    "porch_step": on_foot((-3100.0, -835.0), -15.0),
    # where the test keys put her
    "try_start": on_foot((2450.0, 4180.0), 178.0)[:4] + (0.0, 0.0), "try_rock": on_foot(ahead(ROCK, CHAIR_YAW, 420.0, 90.0), CHAIR_YAW + 192.0)[:4] + (0.0, 0.0),
    "try_crystals": on_foot(ahead(CRYSTALS, 35.0, 900.0), 215.0)[:4] + (0.0, 0.0), "try_odd": on_foot(ahead(INVENTION, INVENTION_YAW, 900.0), INVENTION_YAW - 180.0)[:4] + (0.0, 0.0),
    "try_bench": on_foot(ahead(BENCH, 80.0, 900.0), -100.0)[:4] + (0.0, 0.0),
    # where a friend stands before it dares to sit down
    "f_far": stands(ahead(BENCH, 160.0, 620.0), -40.0), "f_tree": stands(ahead(BENCH, 140.0, 360.0), -50.0), "f_near": stands(ahead(BENCH, 75.0, 170.0, 60.0), -90.0),
    "try_hill": on_foot(ahead(TOP, 230.0, 700.0), 50.0)[:4] + (0.0, 0.0),
    # to look at
    "crystal": stands(CRYSTAL, 0.0), "friend": stands(ahead(BENCH, -90.0, 0.0, 62.0), -90.0), "machine": stands(MACHINE, WATCH), "friend_hill": stands(SEAT_F, WATCH), "friend_rock": stands(ahead(CHAIR, CHAIR_YAW, -8.0, -125.0), CHAIR_YAW + 4.0),
}
MARKS_IN_ORDER = list(MARKS)
MOVERS = ["Morrow"]

# The numbers that move or show things. The material gets them in this order, four to a vector (Drive0 and so on). There is room for 31.
DRIVES = ["Idle", "GearAngle", "MLever", "MirrorsUp", "Loose", "Fallen", "ShownA", "ShownB", "ShownC", "CrystalOpen", "Lever", "OddTurn", "Bread", "WeightDown", "Tilt", "BeamUp",
          "BeamAt", "Prism", "Weight", "Guest", "Quest", "MachineShake", "OddShake", "Invite", "StoneA", "StoneB", "StoneC", "CarryStone", "Gather", "Keepsake", "Evening"]

SOUNDS = ["S_Scrape", "S_Chime", "S_Take", "S_Stone", "S_Lever", "S_Gears", "S_Clank", "S_Boing", "S_Rattle", "S_Break", "S_Whack", "S_Paper", "S_Pencil", "S_Creak", "S_Bite"]
ACTS = ["pick_up", "operate", "hand_over", "take_back"]
# Kept between sessions. New names go to the end.
SAVED = ["Quest", "MetMorrow", "AskWhere", "AskWho", "AskOld", "AskThings", "AskLeave", "AskSun", "HillTold", "Prism", "Weight", "Guest", "Said", "Fails", "Keepsake",
         "BackTold", "BackFix", "BackTalk", "BackSaw", "BackMore", "BackSaid", "FriendBack", "MirrorA", "MirrorB", "MirrorC", "FriendTold", "BackHum"]
# Numbers that glide at the same time need a slot each. Those in one row never move together.
SLOTS = [("Evening",), ("Gather", "Bread"), ("MorrowUp",), ("MGaze",), ("MSit", "WeightDown"), ("MachineShake", "OddShake"), ("GearSpeed", "OddTurn"),
         ("MirrorsUp", "Fallen", "MBook", "CrystalOpen"), ("BeamUp", "Lever", "MWrite"), ("MLever", "Loose", "MStrike", "OldFriend")]


def slot(name): return next(i for i, names in enumerate(SLOTS) if name in names)


# Sounds that stay in one place, and how high above the ground.
AMBIENT = [("S_Workshop", ahead(CHAIR, CHAIR_YAW + 180, 330), 90), ("S_CallsA", (-3900, 5000), 500), ("S_CallsB", (600, 5900), 500), ("S_CallsA", (900, 1900), 500), ("S_CallsB", (-5200, 1700), 500), ("S_Evening", TOP, 0)]

# ---------------------------------------------------------------- what can be done where
#
# at: a mark or a point. near: how close. say: the words of the slip; without it the scene starts by itself.
# if: up to two numbers that have to lie between two values. once: only the first time.
# here: 1 in the dimension, 0 in the forest.

LEVER_PLACE = ahead(MACHINE, WATCH, 58.0, -196.0)
PRISM_PLACE, WEIGHT_PLACE = ahead(MACHINE, WATCH, 178.0, 40.0), ahead(MACHINE, WATCH, -6.0, -185.0)
ODD = {n: ahead(INVENTION, INVENTION_YAW, *p) for n, p in {**STONES, "left": (92.0, -170.0), "right": (92.0, 170.0), "lever": (172.0, -60.0)}.items()}

SPOTS = [
    {"at": MUSHROOM, "near": 700, "scene": "arrive", "once": True, "if": [("Quest", 0, 0)]},
    {"at": (1250, 4420), "near": 420, "scene": "first_chair", "once": True, "if": [("Quest", 0, 0)]},
    {"at": (520, 4080), "near": 380, "scene": "first_sign", "once": True, "if": [("Quest", 0, 0)]},
    {"at": "m_rock", "near": 250, "say": "Say hello", "scene": "meet", "if": [("Quest", 0, 0)]},
    {"at": "m_rock", "near": 250, "say": "Talk to Morrow", "scene": "again_early", "if": [("Quest", 1, 2)]},
    {"at": "m_hill", "near": 260, "say": "Talk to Morrow", "scene": "hill", "if": [("HillTold", 0, 0), ("Quest", 3, 3)]},
    {"at": "m_hill", "near": 260, "say": "Talk to Morrow", "scene": "guests_ask", "if": [("AskGuests", 1, 1)]},
    {"at": "m_hill", "near": 260, "say": "Talk to Morrow", "scene": "hill_again", "if": [("NextStep", 3, 4)]},
    {"at": "m_hill", "near": 260, "say": "Talk to Morrow", "scene": "hill_weight", "if": [("NextStep", 5, 7)]},
    {"at": "m_hill", "near": 420, "scene": "ready_hint", "once": True, "if": [("Quest", 4, 4)]},
    {"at": "m_hill", "near": 260, "say": "Talk to Morrow", "scene": "whole_again", "if": [("Quest", 5, 5)]},
    # the prism
    {"at": CRYSTALS, "near": 640, "scene": "prism_find", "auto": True, "if": [("Prism", 0, 0), ("Quest", 3, 3)]},
    {"at": CRYSTALS, "near": 640, "scene": "come_prism", "aside": True, "if": [("Prism", 1, 1), ("FarPrism", 1, 1)]},
    *({"at": MIRRORS[n], "near": 135, "say": "Turn the mirror", "scene": "turn_" + n.lower(), "if": [("Prism", 1, 1)]} for n in "ABC"),
    # the counterweight
    {"at": INVENTION, "near": 640, "scene": "weight_find", "auto": True, "if": [("Weight", 0, 0), ("Quest", 3, 3)]},
    {"at": INVENTION, "near": 640, "scene": "come_weight", "aside": True, "if": [("Weight", 1, 1), ("FarWeight", 1, 1)]},
    *({"at": ODD[n], "near": 95, "say": "Pick up the %s stone" % size, "scene": "stone_" + n.lower(), "if": [("Stone" + n, 0, 0), ("CarryStone", 0, 0)]} for n, size in (("A", "small"), ("B", "middle"), ("C", "big"))),
    {"at": ODD["left"], "near": 115, "say": "Put it in this pan", "scene": "put_left", "if": [("CarryStone", 1, 3)]},
    {"at": ODD["right"], "near": 115, "say": "Put it in this pan", "scene": "put_right", "if": [("CarryStone", 1, 3)]},
    {"at": ODD["left"], "near": 115, "say": "Take a stone out", "scene": "clear_left", "if": [("CarryStone", 0, 0), ("OnLeft", 1, 9)]},
    {"at": ODD["right"], "near": 115, "say": "Take a stone out", "scene": "clear_right", "if": [("CarryStone", 0, 0), ("OnRight", 1, 9)]},
    {"at": ODD["lever"], "near": 100, "say": "Pull the lever", "scene": "lever", "if": [("Weight", 1, 1), ("CarryStone", 0, 0)]},
    # the audience
    {"at": BENCH, "near": 1000, "scene": "friend_first", "once": True, "if": [("Guest", 1, 1)]},
    {"at": "bench_friend", "near": 125, "say": "Sit down", "scene": "friend_sit", "if": [("Guest", 1, 1)]},
    # the machine
    {"at": PRISM_PLACE, "near": 130, "say": "Put in the prism", "scene": "put_prism", "if": [("Prism", 2, 2), ("Quest", 4, 4)]},
    {"at": WEIGHT_PLACE, "near": 130, "say": "Hang up the counterweight", "scene": "put_weight", "if": [("Weight", 2, 2), ("Quest", 4, 4)]},
    {"at": LEVER_PLACE, "near": 130, "say": "Pull the big lever", "scene": "machine_start", "if": [("Quest", 5, 5)]},
    {"at": "bench_hill", "near": 150, "say": "Sit down", "scene": "sit_with_him", "if": [("SeatFree", 1, 1)]},
    {"at": "m_seat", "near": 230, "say": "Talk to Morrow", "scene": "borrow_standing", "if": [("Quest", 7, 7)]},
    {"at": "m_seat", "near": 230, "say": "Talk to Morrow", "scene": "after_evening", "if": [("Quest", 8, 8)]},
    # the way home, and what waits there
    {"at": MUSHROOM, "near": 150, "say": "Eat the other side", "scene": "go_home", "if": [("Quest", 1, 9), ("MushroomBack", 1, 1)]},
    {"at": "porch_step", "near": 170, "say": "Sit on the step", "scene": "home_seat", "here": 0, "if": [("HomeEvening", 1, 1)]},
    # coming back
    {"at": "m_rock", "near": 230, "say": "Talk to Morrow", "scene": "rock_again", "if": [("Quest", 9, 9)]},
    {"at": "friend_rock", "near": 130, "say": "Talk to his friend", "scene": "friend_rock", "if": [("Quest", 9, 9), ("BackTold", 1, 1)]},
    {"at": "bench_rock", "near": 110, "say": "Sit down with them", "scene": "back_sit", "if": [("Quest", 9, 9), ("BackTold", 1, 1)]},
    {"at": MACHINE, "near": 420, "scene": "wreck", "once": True, "if": [("Quest", 9, 9)]},
    # on the way home. Remarks count in this order, so new ones belong at the end
    {"at": MUSHROOM, "near": 520, "scene": "other_side", "once": True, "if": [("Quest", 8, 8)]},
    {"at": MUSHROOM, "near": 1500, "scene": "home_dusk", "once": True, "here": 0, "if": [("HomeEvening", 1, 1)]},
]

# What to do next, one step after the other: psyche_quest.next_step says which one it is, the first is number 1. This is what
# comes to her mind when she has walked around for a while without getting on. What the slip on her map says about the same step
# stands in SourceArt/Journal/worlds under "steps", which ask for the same number, NextStep.
STEPS = ["hint_meet", "hint_hill", "hint_crystals", "hint_mirrors", "hint_odd", "hint_stones", "hint_lever", "hint_ask",
         "hint_bench", "hint_put", "hint_pull", "hint_seat", "hint_book", "hint_mushroom", "hint_step"]

if __name__ == "__main__":
    for n, m in MARKS.items():
        print("%-13s %7.0f %7.0f %6.0f  yaw %5.0f" % (n, *m[:4]))
    print("machine", MACHINE, "crystal", CRYSTAL, MIRRORS)
