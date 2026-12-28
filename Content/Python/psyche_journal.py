"""The field journal: its pages, its maps and what it remembers. psyche_blueprint.py draws it as nodes in BP_Journal.

What it knows of each world is a file in SourceArt/Journal/worlds, what it knows of a mushroom is in species.json, and the
pages themselves are painted by Tools/home/pages.py and maps.py. A new world brings its own map, its own mushroom at the top
of the atlas, room for the people who live there and six short notes.

Other parts may ask for:
    reveal(b, "workshop")       a landmark appears on its map, although she has not walked there
    open_at(b, "morrow")        opens the journal at a page, a world or a section
    open_book(b)                opens it where it was
"""
import psyche_moves as moves
import psyche_parts as parts
from psyche_moves import GUEST, PLAY, READING
from psyche_tools import any_of, choose, glide, is_, is_set, odd

NAME = "Journal"
WORLD_FILES = ("Journal/worlds/forest.json", "Journal/worlds/eternal_afternoon.json")      # in the order of their numbers
DATA = (*WORLD_FILES, "Journal/species.json", "Journal/pages.json")
WORLDS, SPECIES, CELLS = [parts.read(name) for name in WORLD_FILES], parts.read("Journal/species.json"), parts.read("Journal/pages.json")["cells"]
SETUP = "psyche_journal_setup"
REPLACES = ("Journal",)
SECTIONS = ("atlas", "specimens", "notes", "discoveries")

# The ground that she has walked on is kept as a grid of 16 by 16 fields for each world, one number for a row.
GRID, FIELD, CORNER = 16, 1025.0, -8200.0
MARKS_ACROSS, MARKS_DOWN = 6, 8         # drawings of landmarks on T_JournalMarks

OPEN, MAP = ("J", "Gamepad_Special_Left"), ("M", "Gamepad_DPad_Up")
CLOSE = ("Q", "Escape", "Gamepad_FaceButton_Right")
CLICK = ("LeftMouseButton", "Gamepad_FaceButton_Bottom")
NEXT_PAGE, LAST_PAGE = ("D", "Right", "Gamepad_RightShoulder"), ("A", "Left", "Gamepad_LeftShoulder")
CLOSER, FURTHER = ("MouseScrollUp", "Gamepad_RightTrigger"), ("MouseScrollDown", "Gamepad_LeftTrigger")
RIBBON_TOP, RIBBON_NEXT, MUSHROOM_X, MUSHROOM_NEXT = 9.3, 3.8, 2.4, 2.7      # where the cloth marks and the paper mushrooms are, as in Tools/home/journal.py


def walk(world, row): return "Walk%d_%02d" % (world, row)


PROGRESS = [n for w in WORLDS for n in ("Been%d" % w["number"], "Seen%d" % w["number"]) if w["number"]] + [p["state"] for w in WORLDS for p in w["pages"] if p["state"].startswith("Page")]
PROGRESS += [walk(w["number"], row) for w in WORLDS for row in range(GRID)]
STATE = {
    **{n: 0.0 for n in PROGRESS}, "JournalBeat": 0.0, "World": 0.0, "JournalLent": 0.0, "BookAsk": -1.0,
    "BookUp": 0.0, "BookOpen": 0.0, "BookWant": 0.0, "Page": 0.0, "PageFrom": 0.0, "PageTo": 0.0, "Turn": 0.0, "TurnDir": 0.0, "Jump": -1.0, "Marked": 0.0, "Hover": -1.0,
    "Zoom": 0.0, "ZoomWant": 0.0, "ZoomX": 0.0, "ZoomY": 0.0, "CursorX": 5.0, "CursorY": -6.0,
    "FaceL": 0.0, "FaceR": 1.0, "FaceA": 1.0, "FaceB": 0.0,        # what the open pages and the two sides of the turning leaf show
    "Shown": -1.0, "AtlasUp": 0.0, "Unlocked": 1.0, "Mapped0": 0.0, **{"Notes%d" % w["number"]: 0.0 for w in WORLDS if w["number"]},
    "Step": -1.0, "StepX": 0.0, "StepY": 0.0, "ModeBack": 0.0, "HoldBack": 0.0, "LastField": -1.0, "WalkSave": 0.0,
}
STATE4 = {}


# ---------------------------------------------------------------- what is on which page


def spreads():
    """Every double page in the order of the book. left and right: what the material shows there, a number or b -> number.
    Below 100: a cell of the picture sheets. 100: maps. 200: pages that other people have made. 300: notes that turn up one by one.
    there: b -> whether the page is there yet. Pages that would give something away are not."""
    cell = lambda name: float(CELLS[name])      # noqa: E731
    more = lambda name, state, low, high: lambda b: b.add(cell(name), b.clamp(b.sub(b.get(state), low), 0.0, high))      # noqa: E731
    since = lambda state, least=0.5: (lambda b: b.gt(b.get(state), least)) if state else None      # noqa: E731
    book = [dict(id="front", section=0, left=cell("front_left"), right=cell("front_right"))]
    for w in WORLDS:
        n = w["number"]
        book.append(dict(id=w["id"], section=0, world=n, left=100.0 + 2 * n, right=101.0 + 2 * n, there=since(w["been"])))
    book.append(dict(id="specimens", section=1, left=cell("specimens_left"), right=cell("specimens_right")))
    for s in SPECIES:
        home = next((w for w in WORLDS if w.get("species") == s["id"]), WORLDS[0])
        book.append(dict(id=s["id"], section=1, left=cell(s["id"] + "_left"), right=more(s["id"] + "_right_0", s["state"], 1.0, 2.0), there=since(s["state"]), leads=home))
    book.append(dict(id="notes", section=2, left=more("after_left_1", "Choice1", 1.0, 2.0), right=cell("after_right"), there=since("Entries", 1.5)))
    book.append(dict(id="thoughts", section=2, left=cell("thoughts_left"), right=more("thoughts_right_0", "Choice1", 0.0, 3.0)))
    book.append(dict(id="discoveries", section=3, left=cell("discoveries_left"), right=cell("discoveries_right")))
    made = 0
    for w in WORLDS:
        if not w["number"]:
            continue
        faces, names = [], []
        for page in w["pages"]:
            faces.append(lambda b, page=page, made=made, w=w: b.pick(b.gt(b.get(page["state"]), 0.5), 200.0 + made, cell(w["id"] + "_blank")))
            names.append(page["id"])
            made += 1
        faces, names = [cell(w["id"] + "_left"), *faces], ["", *names]
        while len(faces) % 2:
            faces.append(cell(w["id"] + "_blank"))
        for k in range(0, len(faces), 2):
            book.append(dict(id=w["id"] + "_pages_%d" % (k // 2), names=names[k:k + 2], section=3, left=faces[k], right=faces[k + 1], there=since(w["been"]), **({"leads": w} if k == 0 else {})))
        first = 300.0 + 2 * (w["number"] - 1)
        book.append(dict(id=w["id"] + "_notes", section=3, left=first, right=first + 1, there=since(w["been"])))
    return book


BOOK = spreads()
LAST = float(len(BOOK) - 1)
CONTRIBUTIONS = [page["pictures"][1] for w in WORLDS if w["number"] for page in w["pages"]]


def index(name):
    return float(next(k for k, s in enumerate(BOOK) if name == s["id"] or name in s.get("names", ())))


def map_page(world): return index(world["id"])


ASK = {name: index(name) for name in ("front", "specimens", "notes", "thoughts", "discoveries", *(w["id"] for w in WORLDS), *(s["id"] for s in SPECIES), *(p["id"] for w in WORLDS for p in w["pages"]))}
ASK["atlas"] = map_page(WORLDS[0])
RIBBON = [ASK[name] for name in SECTIONS]


def value(b, v): return v(b) if callable(v) else v


def there_is(b, page):
    """Whether a double page is there already."""
    known = True
    for k, spread in enumerate(BOOK):
        if spread.get("there"):
            this = b.either(b.gt(b.absolute(b.sub(page, float(k))), 0.5), spread["there"](b))
            known = this if known is True else b.both(known, this)
    return known


def section_page(b, section):
    """Where a cloth mark leads. The first notes are not there on the first morning."""
    page = RIBBON[section]
    return b.pick(BOOK[int(page)]["there"](b), page, page + 1.0) if BOOK[int(page)].get("there") else page


def ribbon_page(b, ribbon): return choose(b, ribbon, [section_page(b, k) for k in range(len(RIBBON))])


# ---------------------------------------------------------------- for others


def open_at(b, name):
    b.set("BookAsk", ASK[name])


def seen_by(world):
    """The number that holds a world's landmarks, one bit for each."""
    return "Seen%d" % world["number"] if world["number"] else "MapSeen"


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


# ---------------------------------------------------------------- every frame


def tick(b, *_):
    dt = b.minimum(b.delta(), 0.1)
    b.set("JournalBeat", b.add(b.get("JournalBeat"), 1.0))
    if not parts.has("psyche_quest"):
        # Until somebody else looks after the worlds, the transformation says where she is.
        b.set("World", b.pick(b.gt(b.get("Seconds"), 12.0), 1.0, 0.0))

    def awake():
        worlds(b, dt)
        asked(b)
        b.when(is_(b, b.get("Mode"), READING), lambda: reading(b, dt))
    b.when(b.gt(b.get("HomeBeat"), 1.5), awake)


def worlds(b, dt):
    """Where she has been and what she has found there."""
    x, y, _ = b.place()
    fx, fy = b.floor(b.div(b.sub(x, CORNER), FIELD)), b.floor(b.div(b.sub(y, CORNER), FIELD))
    inside = b.both(b.both(b.gt(fx, -0.5), b.lt(fx, GRID - 0.5)), b.both(b.gt(fy, -0.5), b.lt(fy, GRID - 0.5)))
    for world in WORLDS:
        if world["been"]:
            # Whoever ate the mushroom in a version without an atlas has been there, too.
            ate = next(s["state"] for s in SPECIES if s["id"] == world["species"])
            b.when(b.both(b.lt(b.get(world["been"]), 0.5), b.gt(b.get(ate), 1.5)), lambda name=world["been"]: (b.set(name, 1.0), b.set("SaveNow", 1.0)))
    for world in WORLDS:
        n = float(world["number"])

        def here(world=world, n=n):
            if world["been"]:
                b.when(b.lt(b.get(world["been"]), 0.5), lambda: (b.set(world["been"], 1.0), b.set("SaveNow", 1.0)))
            for bit, place in enumerate(world["landmarks"]):
                if "near" in place:
                    dx, dy = b.sub(x, place["at"][0]), b.sub(y, place["at"][1])
                    b.when(b.lt(b.add(b.mul(dx, dx), b.mul(dy, dy)), float(place["near"]) ** 2), lambda bit=bit: mark_seen(b, world, bit))
            # The ground under her feet, once for each new field.
            now = b.add(b.add(b.mul(fy, float(GRID)), fx), 1000.0 * n)

            def step():
                b.set("LastField", now)
                power = choose(b, fx, [float(2 ** k) for k in range(GRID)])
                for row in range(GRID):
                    def tread(name=walk(world["number"], row)):
                        old = b.get(name)
                        b.when(odd(b, b.floor(b.div(old, power))), lambda: None, lambda: (b.set(name, b.add(old, power)), b.set("WalkSave", b.maximum(b.get("WalkSave"), 0.01))))
                    b.when(is_(b, fy, float(row)), tread)
            b.when(b.both(inside, b.gt(b.absolute(b.sub(now, b.get("LastField"))), 0.5)), step)
        b.when(is_(b, b.get("World"), n), here)
        for bit, place in enumerate(world["landmarks"]):
            if "when" in place:
                b.when(b.gt(b.get(place["when"][0]), place["when"][1] - 0.5), lambda bit=bit, world=world: mark_seen(b, world, bit))

    # A walk is written to disk every ten seconds, not at every step.
    def later():
        b.set("WalkSave", b.add(b.get("WalkSave"), dt))
        b.when(b.gt(b.get("WalkSave"), 10.0), lambda: (b.set("WalkSave", 0.0), b.set("SaveNow", 1.0)))
    b.when(b.gt(b.get("WalkSave"), 0.0), later)


def asked(b):
    """The keys that open it, and other parts that want to show a page."""
    ready = b.both(b.gt(b.get("JournalOwned"), 0.5), b.lt(b.get("JournalLent"), 0.5))
    playing = b.both(is_(b, b.get("Mode"), PLAY), b.both(b.lt(b.get("Hold"), 0.5), b.lt(b.get("EatClock"), 0.0)))

    def to_map():
        b.set("Page", here_page(b))
        open_book(b)
    b.when(b.both(ready, playing), lambda: b.when(any_of(b, OPEN), lambda: open_book(b), lambda: b.when(any_of(b, MAP), to_map)))

    def show():
        page = b.get("BookAsk")
        b.set("BookAsk", -1.0)
        b.when(there_is(b, page), lambda: b.when(is_(b, b.get("Mode"), READING), lambda: b.set("Jump", page), lambda: (b.set("Page", page), open_book(b))))
    may = b.either(b.either(is_(b, b.get("Mode"), PLAY), is_(b, b.get("Mode"), GUEST)), is_(b, b.get("Mode"), READING))
    b.when(b.both(b.gt(b.get("BookAsk"), -0.5), b.both(ready, may)), show)


def here_page(b):
    """The map of the world she is in."""
    return choose(b, b.get("World"), [map_page(w) for w in WORLDS])


# ---------------------------------------------------------------- the book


def open_book(b):
    """She takes it out and looks into it, and then the pages come close enough to read."""
    b.set("ModeBack", b.get("Mode"))
    b.set("HoldBack", b.get("Hold"))
    b.set("Mode", READING)
    b.set("ModeTime", 0.0)
    b.set("Hold", 1.0)
    page = b.get("Page")
    b.set("PageFrom", page)
    b.set("PageTo", page)
    for name in ("Turn", "TurnDir", "Zoom", "ZoomWant", "BookOpen", "AtlasUp"):
        b.set(name, 0.0)
    b.set("Jump", -1.0)
    b.set("BookWant", 1.0)
    moves.act(b, "read", hold=True)
    b.sound("S_BookOpen", 0.7, 1.0)


def reading(b, dt):
    b.set("Hold", 1.0)
    glide(b, "TagUp", 0.0, dt, 0.2)

    def opening():
        b.when(b.gt(b.get("ModeTime"), 0.55), lambda: glide(b, "BookUp", 1.0, dt, 0.6))
        b.when(b.gt(b.get("BookUp"), 0.6), lambda: glide(b, "BookOpen", 1.0, dt, 0.75))

    def closing():
        glide(b, "BookOpen", 0.0, dt, 0.5)
        b.when(b.lt(b.get("BookOpen"), 0.3), lambda: glide(b, "BookUp", 0.0, dt, 0.45))
        b.when(b.lt(b.get("BookUp"), 0.001), put_away)

    def put_away():
        def keep_it():
            b.set("JournalOwned", 1.0)
            b.set("Entries", b.maximum(b.get("Entries"), 1.0))
            b.set("Hint", 12.0)
            b.set("SaveNow", 1.0)
        b.when(b.lt(b.get("JournalOwned"), 0.5), keep_it)
        moves.rest(b)
        b.set("ModeTime", 0.0)

        def to_guest():
            b.set("Mode", GUEST)
            b.set("Hold", b.get("HoldBack"))

        def to_play():
            b.set("Mode", PLAY)
            b.view_player(1.1)
        b.when(is_(b, b.get("ModeBack"), GUEST), to_guest, to_play)
    b.when(b.gt(b.get("BookWant"), 0.5), opening, closing)
    glide(b, "Zoom", b.get("ZoomWant"), dt, 0.45)
    turning(b, dt)
    faces(b, dt)
    pointer(b, dt)
    b.when(b.both(b.gt(b.get("BookWant"), 0.5), b.gt(b.get("BookOpen"), 0.95)), lambda: hands(b))


def on_map(b): return b.gt(b.get("Shown"), -0.5)


def hands(b):
    def shut():
        b.set("BookWant", 0.0)
        b.set("ZoomWant", 0.0)
        b.sound("S_BookClose", 0.7, 1.0)
    b.when(b.either(any_of(b, OPEN), any_of(b, CLOSE)), shut)
    # M turns to the map of the world she is in, and closes the journal if that is what lies open.
    mine = here_page(b)
    b.when(b.pressed("M"), lambda: b.when(is_(b, b.get("Page"), mine), shut, lambda: b.set("Jump", mine)))
    for k, key in enumerate(("One", "Two", "Three", "Four")):
        b.when(b.pressed(key), lambda k=k: b.set("Jump", section_page(b, k)))
    b.when(b.pressed("Gamepad_DPad_Down"), lambda: b.set("Jump", ribbon_page(b, b.minimum(b.add(b.get("Marked"), 1.0), 3.0))))
    b.when(b.pressed("Gamepad_DPad_Up"), lambda: b.set("Jump", ribbon_page(b, b.maximum(b.sub(b.get("Marked"), 1.0), 0.0))))
    flat = b.lt(b.get("ZoomWant"), 0.05)
    b.when(b.both(flat, any_of(b, NEXT_PAGE)), lambda: leaf(b, 1.0))
    b.when(b.both(flat, any_of(b, LAST_PAGE)), lambda: leaf(b, -1.0))

    def wheel(way):
        """Closer and further on a map, on and back everywhere else."""
        def zoom():
            def aim():
                b.set("ZoomX", b.get("CursorX"))
                b.set("ZoomY", b.get("CursorY"))
            if way > 0:
                b.when(b.lt(b.get("ZoomWant"), 0.05), aim)
            b.set("ZoomWant", b.clamp(b.add(b.get("ZoomWant"), way * 0.34), 0.0, 1.0))
        return lambda: b.when(b.either(on_map(b), b.gt(b.get("ZoomWant"), 0.05)), zoom, lambda: leaf(b, -way))
    b.when(any_of(b, CLOSER), wheel(1.0))
    b.when(any_of(b, FURTHER), wheel(-1.0))
    b.when(any_of(b, CLICK), lambda: click(b))


def leaf(b, way):
    """One double page on or back. The ones that are not there yet are passed over."""
    def go():
        page = b.add(b.get("Page"), way)
        for _ in range(3):
            page = b.keep("Jump", b.pick(there_is(b, page), page, b.add(page, way)))
        b.set("Jump", b.clamp(page, 0.0, LAST))
    b.when(b.lt(b.absolute(b.get("TurnDir")), 0.5), go)


def turning(b, dt):
    """A leaf that is on its way, or the start of one."""
    def move():
        b.set("Turn", b.add(b.get("Turn"), b.mul(b.get("TurnDir"), b.div(dt, 0.68))))

        def lands_left():
            b.set("PageFrom", b.get("PageTo"))
            b.set("Turn", 0.0)
            b.set("TurnDir", 0.0)

        def lands_right():
            b.set("PageTo", b.get("PageFrom"))
            b.set("Turn", 0.0)
            b.set("TurnDir", 0.0)
        b.when(b.gt(b.get("Turn"), 0.999), lands_left, lambda: b.when(b.lt(b.get("Turn"), 0.004), lands_right))

    def start():
        goal, page = b.get("Jump"), b.get("Page")

        def on():
            b.set("PageFrom", page)
            b.set("PageTo", goal)
            b.set("Turn", 0.005)
            b.set("TurnDir", 1.0)

        def back():
            b.set("PageTo", page)
            b.set("PageFrom", goal)
            b.set("Turn", 0.995)
            b.set("TurnDir", -1.0)

        def turn():
            b.when(b.gt(goal, page), on, back)
            b.set("Page", goal)
            b.set("ZoomWant", 0.0)
            b.sound("S_PageTurn", 0.75, b.add(0.95, b.mul(b.sin(b.mul(b.get("HomeTime"), 7.0)), 0.07)))
        b.when(b.both(b.gt(b.absolute(b.sub(goal, page)), 0.5), there_is(b, goal)), turn)
        b.set("Jump", -1.0)
    b.when(b.gt(b.absolute(b.get("TurnDir")), 0.5), move, lambda: b.when(b.gt(b.get("Jump"), -0.5), start))


def faces(b, dt):
    """What the material has to show, as numbers."""
    left, right = [value(b, s["left"]) for s in BOOK], [value(b, s["right"]) for s in BOOK]
    before, after, page = b.get("PageFrom"), b.get("PageTo"), b.get("Page")
    # PageFrom lies open on the left, PageTo on the right, and the leaf between them has one of each on its sides.
    b.set("FaceL", choose(b, before, left))
    b.set("FaceR", choose(b, after, right))
    b.set("FaceA", choose(b, before, right))
    b.set("FaceB", choose(b, after, left))
    b.set("Marked", choose(b, page, [float(s["section"]) for s in BOOK]))
    b.set("Shown", choose(b, page, [float(s.get("world", -1)) for s in BOOK]))
    glide(b, "AtlasUp", b.pick(b.both(on_map(b), b.gt(b.get("BookOpen"), 0.9)), 1.0, 0.0), dt, 0.3)
    b.set("Mapped0", b.get("MapSeen"))
    unlocked = 1.0
    for w in WORLDS:
        if w["been"]:
            unlocked = b.add(b.pick(b.gt(b.get(w["been"]), 0.5), float(2 ** w["number"]), 0.0), unlocked)
        if w["number"]:
            notes = 0.0
            for k, note in enumerate(w["notes"][:6]):
                notes = b.add(b.pick(b.gt(b.get(note["when"][0]), note["when"][1] - 0.5), float(2 ** k), 0.0), notes)
            b.set("Notes%d" % w["number"], notes)
    b.set("Unlocked", unlocked)
    next_step(b)


def next_step(b):
    """What to do next in the world she is in: the first step in its file whose numbers fit. The map shows it."""
    number, x, y = -1.0, 0.0, 0.0
    steps = [(w, step) for w in WORLDS for step in w.get("steps", ())]
    for k, (w, step) in reversed(list(enumerate(steps))):
        fits = is_(b, b.get("World"), float(w["number"]))
        for name, low, high in step["when"]:
            fits = b.both(fits, b.both(b.gt(b.get(name), low - 0.5), b.lt(b.get(name), high + 0.5)))
        u, v = on_paper(w, step["at"])
        number, x, y = (b.keep(name, b.pick(fits, new, old)) for name, new, old in (("Step", float(k), number), ("StepX", u, x), ("StepY", v, y)))


def on_paper(world, at):
    """Where a place, or a landmark by its name, is on its map, 0 to 1 from the top left."""
    if isinstance(at, str):
        at = next(p["at"] for p in world["landmarks"] if p["id"] == at)
    x0, y0, x1, y1 = world["bounds"]
    return round((at[0] - x0) / (x1 - x0), 5), round((at[1] - y0) / (y1 - y0), 5)


def pointer(b, dt):
    """The pencil follows the mouse or the left stick. Close up, the page moves along when it comes to the rim, and with W, A, S, D."""
    mx, my = b.mouse()
    sx, sy = b.stick(True)
    rx, ry = b.stick(False)
    near = b.get("Zoom")
    speed = b.lerp(0.75, 0.42, near)
    x = b.clamp(b.add(b.get("CursorX"), b.add(b.mul(mx, speed), b.mul(sx, b.mul(dt, 17.0)))), -15.5, 19.0)
    y = b.clamp(b.add(b.get("CursorY"), b.add(b.mul(my, speed), b.mul(sy, b.mul(dt, 17.0)))), -10.0, 12.0)
    held = lambda *names: b.pick(either_key(b, names), 1.0, 0.0)       # noqa: E731
    pan = b.mul(b.mul(dt, 13.0), b.pick(b.gt(near, 0.05), 1.0, 0.0))
    ax = b.mul(b.add(b.sub(held("D", "Right"), held("A", "Left")), rx), pan)
    ay = b.mul(b.add(b.sub(held("W", "Up"), held("S", "Down")), ry), pan)
    x, y = b.keep("CursorX", b.clamp(b.add(x, ax), -15.5, 19.0)), b.keep("CursorY", b.clamp(b.add(y, ay), -10.0, 12.0))

    def follow(name, now, step, rim, low, high):
        moved = b.add(b.get(name), step)
        b.set(name, b.clamp(b.minimum(b.maximum(moved, b.sub(now, rim)), b.add(now, rim)), low, high))
    follow("ZoomX", x, ax, 6.0, -10.0, 10.0)
    follow("ZoomY", y, ay, 3.2, -7.5, 7.5)

    flat = b.lt(near, 0.1)
    ribbon = b.floor(b.div(b.sub(RIBBON_TOP, y), RIBBON_NEXT))
    mushroom = b.floor(b.div(b.sub(x, MUSHROOM_X - MUSHROOM_NEXT / 2), MUSHROOM_NEXT))
    known = None
    for w in WORLDS:
        this = b.both(is_(b, mushroom, float(w["number"])), b.gt(b.get(w["been"]), 0.5)) if w["been"] else is_(b, mushroom, float(w["number"]))
        known = this if known is None else b.either(known, this)
    over_ribbon = b.both(b.both(flat, b.gt(x, 14.6)), b.both(b.gt(ribbon, -0.5), b.lt(ribbon, len(RIBBON) - 0.5)))
    over_mushroom = b.both(b.both(flat, b.gt(y, 9.7)), b.both(on_map(b), known))
    b.set("Hover", b.pick(over_mushroom, b.add(mushroom, 10.0), b.pick(over_ribbon, ribbon, -1.0)))


def either_key(b, names):
    on = b.key(names[0])
    for n in names[1:]:
        on = b.either(on, b.key(n))
    return on


def click(b):
    def look_closer():
        def aim():
            b.set("ZoomX", b.clamp(b.get("CursorX"), -9.5, 9.5))
            b.set("ZoomY", b.clamp(b.get("CursorY"), -6.5, 6.5))
        b.when(b.lt(b.get("ZoomWant"), 0.05), lambda: (aim(), b.set("ZoomWant", 1.0)), lambda: b.set("ZoomWant", 0.0))

    def page_itself():
        """The drawing of a mushroom and the name of a dimension lead to its map."""
        x, y, page = b.get("CursorX"), b.get("CursorY"), b.get("Page")
        found = -1.0
        for k, spread in enumerate(BOOK):
            if "leads" in spread:
                world, species = spread["leads"], spread["id"] in [s["id"] for s in SPECIES]
                goal = map_page(world)
                if species:
                    goal = b.pick(b.gt(b.get(world["been"]), 0.5), goal, map_page(WORLDS[0]))
                    where = b.either(b.both(b.lt(x, -4.6), b.gt(y, -2.6)), b.both(b.gt(x, 0.5), b.gt(y, 6.6)))
                    where = b.both(where, b.lt(x, 14.6))
                else:
                    where = b.both(b.lt(x, -0.5), b.gt(y, 4.6))
                found = b.pick(b.both(is_(b, page, float(k)), where), goal, found)
        found = b.pick(b.lt(b.get("ZoomWant"), 0.05), found, -1.0)
        b.when(b.gt(found, -0.5), lambda: b.set("Jump", found), look_closer)
    hover = b.get("Hover")
    b.when(b.gt(hover, 9.5), lambda: b.set("Jump", b.add(b.sub(hover, 10.0), map_page(WORLDS[0]))), lambda: b.when(b.gt(hover, -0.5), lambda: b.set("Jump", ribbon_page(b, hover)), page_itself))


# ---------------------------------------------------------------- for the material


def shader_text(body):
    """Fills the worlds into JournalColor.hlsl, where a line says //@ and a name. The setup and the preview both use it."""
    walks = ["float walk[%d];" % (GRID * len(WORLDS))] + ["walk[%d] = %s;" % (w["number"] * GRID + r, walk(w["number"], r)) for w in WORLDS for r in range(GRID)]
    marks, n = [], 0
    for w in WORLDS:
        x0, y0, x1, y1 = w["bounds"]
        for bit, place in enumerate(w["landmarks"]):
            dx, dy = place.get("beside", (0, 0))
            u, v = (place["at"][0] + dx - x0) / (x1 - x0), (place["at"][1] + dy - y0) / (y1 - y0)
            marks.append("marks[%d] = float4(%.5f, %.5f, %.1f, %.1f);" % (n, u, v, w["number"] * 100.0 + bit, 1.0 if "near" in place else 0.0))
            n += 1
    marks = ["float4 marks[%d];" % n, *marks, "const int markCount = %d;" % n]
    maps = ["float4 bounds = float4(%.1f, %.1f, %.1f, %.1f);" % tuple(WORLDS[0]["bounds"]), "float drawn = Mapped0;"]
    for w in WORLDS:
        n = w["number"]
        maps.append("if (abs(world - %.1f) < 0.5) { ink = Texture2DSampleLevel(Map%d, Map%dSampler, spot, 0.0).xyz; bounds = float4(%.1f, %.1f, %.1f, %.1f); drawn = %s; }"
                    % (n, n, n, *w["bounds"], "Seen%d" % n if n else "Mapped0"))
    pages = ["if (abs(face - %.1f) < 0.5) { ink = Texture2DSampleLevel(Page%d, Page%dSampler, at, blur).xyz; }" % (200 + k, k, k) for k in range(len(CONTRIBUTIONS))]
    notes = ["float turnedUp = 0.0;"] + ["if (abs(floor((face - 300.0) / 2.0 + 0.01) - %.1f) < 0.5) { turnedUp = Notes%d; cell = %.1f + left; }" % (w["number"] - 1, w["number"], CELLS[w["id"] + "_notes_left"])
                                         for w in WORLDS if w["number"]]
    notes = [line.replace("+ left", "+ (left ? 0.0 : 1.0)") for line in notes]
    for name, lines in (("walks", walks), ("marks", marks), ("maps", maps), ("pages", pages), ("notes", notes)):
        assert "//@" + name in body, name
        body = body.replace("//@" + name, "\n".join(lines))
    return body


def shader_values():
    """The numbers that JournalColor.hlsl reads."""
    return ["FaceL", "FaceR", "FaceA", "FaceB", "Turn", "Zoom", "Marked", "Hover", "Shown", "World", "Step", "StepX", "StepY", "Mapped0", *("Seen%d" % w["number"] for w in WORLDS if w["number"]), *("Notes%d" % w["number"] for w in WORLDS if w["number"]),
            *(walk(w["number"], r) for w in WORLDS for r in range(GRID))]


def pictures():
    """Name in the shader -> texture."""
    return {"PagesA": "T_JournalA", "PagesB": "T_JournalB", "MarksTex": "T_JournalMarks", "StepsTex": "T_JournalSteps", **{"Map%d" % w["number"]: "T_Map_" + w["id"] for w in WORLDS}, **{"Page%d" % k: name for k, name in enumerate(CONTRIBUTIONS)}}
