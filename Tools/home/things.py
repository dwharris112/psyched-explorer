"""What can be done in and around the home, and where the camera stands for it. The home's own space, centimetres.
make_home.py turns this into the forest's space and writes it to SourceArt/home.json, where the setup and the game read it.
"""
import math

import cabin

# tag -> where one has to stand near
THINGS = {"Door": (312, -6), "Desk": (0, 236), "Stove": (4, -216), "Chair": (96, -190), "Rocker": (cabin.ROCKER[0] + 14, cabin.ROCKER[1] - 6), "Bed": (-168, 172), "Books": (-140, 262),
          "Board": (192, 306), "Shelf": (236, 196), "Window": (-206, -146)}
_x, _y, _a = cabin.ROCKER
_c, _s = math.cos(math.radians(_a)), math.sin(math.radians(_a))
# tag -> where she stands before she sits down: x, y, the way she looks, height of the seat, how far behind her it is
SEATS = {"Bed": (-150, 190, 0, 47, 46), "Chair": (60, -190, -8, 46, -49), "Rocker": (_x + 46 * _c, _y + 46 * _s, _a, 43, 50)}
# name -> eye, what it looks at
VIEWS = {"WakeA": ((-62, 118, 152), (-232, 238, 58)), "WakeB": ((-18, 92, 122), (-184, 206, 76)), "Desk": ((-6, 186, 166), (2, 292, 78)), "Board": ((192, 208, 164), (192, 338, 157)),
         "Shelf": ((112, 186, 128), (274, 204, 74)), "Window": ((-176, -146, 164), (-420, -146, 150)), "Out": ((-8, 238, 154), (-8, 430, 148)), "Books": ((-92, 200, 104), (-160, 262, 12)),
         "Stove": ((44, -146, 92), (2, -262, 44)), "Mushroom": ((0, 0, 200), (100, 0, 200)),
         "Menu": ((1290, -90, 190), (110, 330, 205))}
START = (-150, 190, 0)
WAITS = (700, 60, 22)      # where she stands while the start menu is there, in the open between its camera and the house
