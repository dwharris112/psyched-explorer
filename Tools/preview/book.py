"""Pictures of the open journal.   python Tools/preview/book.py FOLDER [name ...]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "home"))
import places  # noqa: E402
from home_view import HomePreview, open_at, walked  # noqa: E402

WAY = [places.HOME, *places.DOOR_TRAIL, *places.WALK, places.FIRST]
AFTER = dict(Stage1=2.0, Choice1=2.0, Entries=2.0, Been1=1.0, World=1.0, MapSeen=2.0 ** 0 + 2 + 4 + 8 + 512, Seen1=1.0)
SHOTS = {
    "map-morning": lambda b: (walked(b, 0, WAY[:2]), open_at(b, "forest")),
    "map-forest": lambda b: (walked(b, 0, WAY), open_at(b, "forest", Stage1=1.0, Entries=2.0, Choice1=1.0, MapSeen=527.0)),
    "map-afternoon": lambda b: (walked(b, 0, WAY), walked(b, 1, [places.FIRST, (300, 3900), (-2200, 3800), (-4000, 3850), (-2800, 6150)]), open_at(b, "eternal_afternoon", **{**AFTER, "Seen1": 255.0})),
    "map-close": lambda b: (walked(b, 0, WAY), open_at(b, "forest", Stage1=1.0, Entries=2.0, Choice1=1.0, MapSeen=527.0), b.update(Zoom=1.0, ZoomX=3.0, ZoomY=-3.0, CursorX=5.0, CursorY=-4.0)),
    "specimen": lambda b: open_at(b, "Lantern", **AFTER),
    "discoveries": lambda b: open_at(b, "discoveries", **AFTER),
    "morrow-room": lambda b: open_at(b, "morrow", **AFTER),
    "morrow-page": lambda b: open_at(b, "morrow", **{**AFTER, "PageMorrow": 1.0}),
    "afternoon-notes": lambda b: open_at(b, "eternal_afternoon_notes", **AFTER),
    "step-crystals": lambda b: (walked(b, 1, [places.FIRST, (300, 3900), (-2200, 3800), (-2800, 6150)]), open_at(b, "eternal_afternoon", **{**AFTER, "Seen1": 71.0, "Quest": 3.0, "HillTold": 1.0, "MetMorrow": 1.0})),
    "front": lambda b: open_at(b, "front"),
    "specimens": lambda b: open_at(b, "specimens"),
    "field-notes": lambda b: open_at(b, "notes", **AFTER),
    "thoughts": lambda b: open_at(b, "thoughts", **AFTER),
    "turning": lambda b: (open_at(b, "morrow", **{**AFTER, "PageMorrow": 1.0}), b.update(PageFrom=b["Page"] - 1, Turn=0.55), open_faces(b)),
}
STANDS = {"map-morning": ((-3600, -700, 0), 20.0), "map-afternoon": ((-2500, 5300, 0), 100.0)}


def open_faces(b):
    import psyche_journal
    from home_view import Sums
    psyche_journal.faces(Sums(b), 1.0)


def main():
    folder, names = sys.argv[1], sys.argv[2:] or list(SHOTS)
    os.makedirs(folder, exist_ok=True)
    pv = HomePreview(size=(1600, 900), ss=1)
    fresh = dict(pv.book)
    for name in names:
        pv.book = dict(fresh)
        SHOTS[name](pv.book)
        pv.stands, pv.book["Facing"] = STANDS.get(name, ((*places.FIRST, 0), 220.0))
        pv.state["Taken"] = 1.0
        x, y, z = 60, 170, 172
        pv.shot((x, y, z), (x + 6, y + 60, z - 22), 80).save(os.path.join(folder, name + ".jpg"), quality=90)


if __name__ == "__main__":
    main()
