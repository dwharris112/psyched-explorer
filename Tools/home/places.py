"""Where things are in the forest, for the map in the journal, the trail and the game's logic. Centimetres."""
import math

HOME, HOME_YAW = (-3600.0, -700.0), -15.0
TREE, TREE_YAW = (2590.0, 4262.0), 41.0         # the fallen tree
FIRST = (2684.0, 4188.0)                        # the first mushroom, in front of it
POST = (190.0, -20.0)                           # a post where the trail forks

# The same points as in Tools/forest/PsyForest.cpp.
TRAILS = [[(-9000, -2600), (-6200, -1500), (-3600, -1700), (-1400, -500), (300, 150), (1700, 900), (2350, 2050), (2500, 3300), (3900, 5200), (4600, 9000)],
          [(300, 150), (1500, -900), (3200, -1500), (4700, -3400), (6900, -4100), (9200, -5600)]]

# The planks on the log over the creek: where the ramp starts, the two ends of the log, where the ramp ends. Half its width.
BRIDGE, BRIDGE_HALF = [(2292.0, 1436.0), (2304.0, 1590.0), (2374.0, 2492.0), (2387.0, 2662.0)], 54.0
BRIDGE_TOP = (-64.0, -44.0)                     # how high the planks lie at the two ends of the log
WALK = [*TRAILS[0][3:6], *BRIDGE]               # the way from the new trail to the far side of the creek


def out(x, y):
    c, s = math.cos(math.radians(HOME_YAW)), math.sin(math.radians(HOME_YAW))
    return HOME[0] + x * c - y * s, HOME[1] + x * s + y * c


# From the door around the end of the big log to the old trail.
DOOR_TRAIL = [out(540, -6), (-2974, -960), (-2810, -1200), (-2630, -1325), (-2430, -1270), (-2220, -1060)]


def creek(x):
    return 1950 + 520 * math.sin(x * 0.00115 + 0.6) + 240 * math.sin(x * 0.0031 + 2) + x * 0.05


# name, place, how near one has to come. The order is the order of the game's memory, so new ones go to the end.
LANDMARKS = [("Home", HOME, 900), ("The fork", (300, 150), 520), ("Log bridge", (2330, creek(2330)), 520), ("Fallen tree", TREE, 620), ("The old oak", (5200, -2100), 950),
             ("The gate", (3190, -1500), 520), ("Split stone", (-1830, 845), 620), ("Stacked stones", (-4100, -3100), 750), ("The bend", (-3300, creek(-3300)), 560)]
