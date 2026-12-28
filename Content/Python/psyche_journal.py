"""The journal's memory of worlds, places and people. What it knows of each world is a file in SourceArt/Journal/worlds.
The book itself is still opened and turned by psyche_home.py.

Other parts may ask for two things:
    reveal(b, "workshop")       a landmark appears on its map, although she has not walked there
    open_at(b, "morrow")        opens the journal at a page, a world or a section
"""
import psyche_moves as moves
import psyche_parts as parts

NAME = "Journal"
DATA = ("Journal/worlds/forest.json", "Journal/worlds/eternal_afternoon.json")
WORLDS = [parts.read(name) for name in DATA]
SECTIONS = ("atlas", "specimens", "notes", "discoveries")

PROGRESS = [n for w in WORLDS for n in ("Been%d" % w["number"], "Seen%d" % w["number"]) if w["number"]] + [p["state"] for w in WORLDS for p in w["pages"] if p["state"].startswith("Page")]
STATE = {**{n: 0.0 for n in PROGRESS}, "JournalBeat": 0.0, "World": 0.0, "JournalLent": 0.0, "BookAsk": -1.0}
STATE4 = {}
ASK = {}        # what open_at understands -> its number


def seen_by(world):
    """The number that holds a world's landmarks, one bit for each."""
    return "Seen%d" % world["number"] if world["number"] else "MapSeen"


def is_set(b, value, bit):
    half = b.floor(b.div(value, float(2 ** bit)))
    return b.gt(b.sub(half, b.mul(b.floor(b.mul(half, 0.5)), 2.0)), 0.5)


def mark_seen(b, world, bit):
    name = seen_by(world)

    def draw():
        b.set(name, b.add(b.get(name), float(2 ** bit)))
        b.set("SaveNow", 1.0)
        b.when(b.gt(b.get("JournalOwned"), 0.5), lambda: b.sound("S_Pencil", 0.35, 1.0))
    b.when(is_set(b, b.get(name), bit), lambda: None, draw)


def reveal(b, landmark):
    for world in WORLDS:
        for bit, place in enumerate(world["landmarks"]):
            if place["id"] == landmark:
                return mark_seen(b, world, bit)
    raise KeyError("no world has the landmark " + landmark)


for _name in (*SECTIONS, *(w["id"] for w in WORLDS), *(p["id"] for w in WORLDS for p in w["pages"])):
    ASK[_name] = float(len(ASK))


def open_at(b, name):
    b.set("BookAsk", ASK[name])


def tick(b, *_):
    b.set("JournalBeat", b.add(b.get("JournalBeat"), 1.0))
    if not parts.has("psyche_quest"):
        # Until somebody else looks after the worlds, the transformation says where she is.
        b.set("World", b.pick(b.gt(b.get("Seconds"), 12.0), 1.0, 0.0))
    b.when(b.gt(b.get("HomeBeat"), 1.5), lambda: worlds(b))


def worlds(b):
    x, y, _ = b.place()
    for world in WORLDS:
        n = float(world["number"])

        def here(world=world):
            if world["been"]:
                def arrive():
                    b.set(world["been"], 1.0)
                    b.set("SaveNow", 1.0)
                b.when(b.lt(b.get(world["been"]), 0.5), arrive)
            for bit, place in enumerate(world["landmarks"]):
                if "near" in place:
                    dx, dy = b.sub(x, place["at"][0]), b.sub(y, place["at"][1])
                    b.when(b.lt(b.add(b.mul(dx, dx), b.mul(dy, dy)), place["near"] ** 2), lambda bit=bit: mark_seen(b, world, bit))
        b.when(b.lt(b.absolute(b.sub(b.get("World"), n)), 0.5), here)
        for bit, place in enumerate(world["landmarks"]):
            if "when" in place:
                b.when(b.gt(b.get(place["when"][0]), place["when"][1] - 0.5), lambda bit=bit, world=world: mark_seen(b, world, bit))
