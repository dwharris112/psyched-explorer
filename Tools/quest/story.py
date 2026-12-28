"""Turns SourceArt/Quest/*.story into tables the game can read, and writes every line onto one sheet.

    python Tools/quest/story.py             the tables only (quick)
    python Tools/quest/story.py --words     the sheet as well

A Blueprint has no comfortable way to read files, so each column of a table is one long text in which every row takes the
same number of letters. The game cuts out what it needs. Row numbers and texts are counted here, never by hand.
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(HERE, "..", "home")]
sys.dont_write_bytecode = True
import letters  # noqa: E402
import where  # noqa: E402

QUEST = os.path.join(ROOT, "SourceArt", "Quest")
OPS = ("end", "say", "ask", "answer", "set", "add", "if", "go", "wait", "glide", "sound", "move", "save", "face", "run", "camera", "hold", "sit", "stand", "act", "until", "chat", "rest", "pass")
CODE = {n: k for k, n in enumerate(OPS)}
WHO = {"N": 0, "M": 1, "W": 2, "F": 3}
COLUMNS = {"op": 2, "a": 5, "b": 5, "v": 8, "w": 8, "name": 13}
# The sheet: three layers (red, green, blue), four columns, and rows of this height. A line of speech takes two rows, the rest one.
SHEET, ROW, DOWN, ACROSS = 4096, 80, 51, 4
SOUNDS = where.SOUNDS
ACTS = where.ACTS


def cells(values, width, word=False):
    out = []
    for v in values:
        t = v if word else ("%d" % v if float(v) == int(v) else "%.3f" % v)
        t = t.ljust(width) if word else t.rjust(width)
        assert len(t) == width, "%r does not fit into %d letters" % (v, width)
        out.append(t)
    return "".join(out)


class Story:
    def __init__(self):
        self.rows, self.scenes, self.texts, self.index, self.names = [], {}, [], {}, set()

    def text(self, words, who, tall):
        """Number of a text. The same words by the same hand are only written once."""
        key = (words, who, tall)
        if key not in self.index:
            self.index[key] = len(self.texts)
            self.texts.append(key)
        return self.index[key]

    def row(self, op, a=0, b=0, v=0.0, w=0.0, name=""):
        if name:
            assert re.fullmatch(r"[A-Z][A-Za-z0-9]{0,11}", name), "a name has to be short: " + name
            if op not in ("move", "camera"):
                self.names.add(name)
        self.rows.append([op, a, b, float(v), float(w), name])

    def read(self, path):
        said = 0.0
        for at, line in enumerate(open(path, encoding="utf-8"), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                if said and not line.startswith("wait"):
                    self.row("wait", v=said)
                said = self.line(line, said)
            except Exception as problem:
                raise SystemExit("%s, line %d: %s\n  %s" % (os.path.basename(path), at, problem, line))

    def line(self, line, said):
        """One line of a story. Returns how long something said in passing has to stay."""
        m = re.match(r"([NMWF])([:~]) (.+)", line)
        if m:
            who, way, words = m.groups()
            n = self.text(words, who, True)
            writing = round(0.25 + 0.032 * len(words), 2)
            lines = len(layout(words, who, True)[1])
            if way == ":":
                self.row("say", n, WHO[who] + 4 * lines, writing)
                return 0.0
            stays = round(1.5 + 0.052 * len(words), 2)
            self.row("pass", n, WHO[who] + 4 * lines, writing, stays)
            return stays
        if line.startswith("== "):
            name = line[3:].strip()
            assert name not in self.scenes, "there is a scene of this name already"
            self.scenes[name] = len(self.rows)
        elif re.fullmatch(r"\?( \d+ -> \w+)?", line):
            _, *left = line.split()     # how long it waits, and what happens then
            self.row("ask", b=left[2] if left else 0, v=float(left[0]) if left else 0.0)
            self.asking = len(self.rows) - 1
        elif line.startswith("* "):
            m = re.fullmatch(r"\* (.+?)\s*(?:\[(\w+) (\S+) (\S+)\])?\s*-> (\w+)", line)
            words, name, lo, hi, goal = m.groups()
            self.row("answer", self.text(words, "W", False), goal, float(lo or 0), float(hi or 0), name or "Always")
            self.rows[self.asking][1] += 1
        else:
            w = line.split()
            op = w[0]
            if op in ("set", "add"):
                self.row(op, v=float(w[2]), name=w[1])
            elif op == "if":
                assert w[4] == "->"
                self.row(op, w[5], v=float(w[2]), w=float(w[3]), name=w[1])
            elif op in ("go", "run", "chat"):
                self.row(op, w[1])
            elif op == "wait":
                self.row(op, v=max(float(w[1]), said * 0.92))
            elif op == "glide":
                self.row(op, where.slot(w[1]), where.SLOTS[where.slot(w[1])].index(w[1]), v=float(w[2]), w=float(w[4]), name=w[1])
            elif op == "until":
                self.row(op, v=float(w[2]), w=float(w[3]), name=w[1])
            elif op == "sound":
                self.row(op, SOUNDS.index(w[1]))
            elif op == "move":
                self.row(op, where.MARKS_IN_ORDER.index(w[2]), b=where.MOVERS.index(w[1]), name=w[1])
            elif op in ("face", "sit", "rest"):
                self.row(op, -1 if w[1] == "morrow" else where.MARKS_IN_ORDER.index(w[1]))
            elif op == "camera":
                self.row(op, 0 if w[1] == "her" else 1, v=float(w[2]), name="" if w[1] == "her" else "View" + w[1])
            elif op == "act":
                self.row(op, ACTS.index(w[1]))
            else:
                assert op in ("end", "hold", "stand", "save"), "unknown word"
                self.row(op)
        return 0.0

    def tables(self):
        for r in self.rows:
            for k in (1, 2):
                if isinstance(r[k], str):
                    assert r[k] in self.scenes, "there is no scene " + r[k]
                    r[k] = self.scenes[r[k]]
        units, at = [], 0
        for words, who, tall in self.texts:       # a line of speech must not be cut by the end of a column
            if tall and at % DOWN == DOWN - 1:
                at += 1
            units.append(at)
            at += 2 if tall else 1
        assert at <= 3 * ACROSS * DOWN, "too many words for one sheet: %d" % at
        for r in self.rows:
            if r[0] in ("say", "pass", "answer"):
                r[1] = units[r[1]]
        columns = {"op": [CODE[r[0]] for r in self.rows], "a": [r[1] for r in self.rows], "b": [r[2] for r in self.rows], "v": [r[3] for r in self.rows], "w": [r[4] for r in self.rows],
                   "name": [r[5] for r in self.rows]}
        return units, {k: cells(v, COLUMNS[k], k == "name") for k, v in columns.items()}


def wrap(words, wide, room):
    lines = [""]
    for w in words.split(" "):
        longer = (lines[-1] + " " + w).strip()
        if lines[-1] and wide(longer) > room:
            lines.append(w)
        else:
            lines[-1] = longer
    return lines


def layout(words, who, tall):
    """The size and the lines a text is written in, and how far apart they are. The size is the largest that fits."""
    from ink import font
    drawn, hand = who in "MF", {"M": letters.MORROW, "F": letters.FRIEND}.get(who)
    room, h = SHEET // ACROSS - 110, ROW * (2 if tall else 1)
    for size in ((37, 34, 31, 28, 25) if drawn else (56, 50, 45, 41, 37)) if tall else (46, 42, 38, 34, 30):
        if drawn:
            size = size * (0.86 if who == "M" else 1.0)
            wide = lambda t: sum(letters.WIDTH[c.upper()] * hand.narrow * (1 if c.isupper() else hand.small) + hand.gap if c != " " else hand.space for c in t) * size / 6  # noqa: E731,B023
            step = size * 1.52
        else:
            f = font("body", size * OVER)
            wide = lambda t: f.getlength(t) / OVER  # noqa: E731,B023
            step = size * 0.96
        lines = wrap(words, wide, room)
        if len(lines) * step <= h - (24 if tall else 10):
            return size, lines, step, wide
    raise SystemExit("too long for a slip: " + words)


OVER = 2
GLYPHS = ("1", "2", "3", "4", "5", "6", "7", "E", "X")      # a row of its own: numbers and keys, twelve to a cell


def write_sheet(story, units, glyphs):
    from ink import font
    layers = [Image.new("L", (SHEET, SHEET), 0) for _ in range(3)]

    def put(cell, unit, w, h):
        layer, column, row = unit // (ACROSS * DOWN), unit % (ACROSS * DOWN) // DOWN, unit % DOWN
        layers[layer].paste(cell.resize((w, h), Image.LANCZOS), (column * w, row * ROW))
    w = SHEET // ACROSS
    for (words, who, tall), unit in zip(story.texts, units):
        rng = np.random.default_rng(1000 + unit)
        h = ROW * (2 if tall else 1)
        cell = Image.new("L", (w * OVER, h * OVER), 0)
        d = ImageDraw.Draw(cell)
        size, lines, step, wide = layout(words, who, tall)
        y = (h - len(lines) * step) / 2
        for line in lines:
            x = (w - wide(line)) / 2 if tall else 96
            if who in "MF":
                letters.write(d, x, y + step * 0.80, line, size, {"M": letters.MORROW, "F": letters.FRIEND}[who], rng, OVER)
            else:
                d.text((x * OVER, (y + step * 0.5) * OVER), line, font=font("body", size * OVER), fill=235, anchor="lm")
            y += step
        put(cell, unit, w, h)
    cell = Image.new("L", (w * OVER, ROW * OVER), 0)
    d = ImageDraw.Draw(cell)
    for i, c in enumerate(GLYPHS):
        d.text(((i + 0.56) * w / 12 * OVER, ROW * 0.5 * OVER), c, font=font("body", 46 * OVER), fill=245, anchor="mm")
    put(cell, glyphs, w, ROW)
    Image.merge("RGB", layers).save(os.path.join(ROOT, "SourceArt", "Textures", "T_QuestWords.png"), optimize=True)


def spots(story):
    """Places where something happens, as columns of one table."""
    # name -> letters, value
    out = {k: [] for k in ("x", "y", "r", "kind", "tag", "scene", "here", "name1", "lo1", "hi1", "name2", "lo2", "hi2")}
    for s in where.SPOTS:
        x, y = where.MARKS[s["at"]][:2] if isinstance(s["at"], str) else s["at"]
        rules = [*s.get("if", ())]
        if s.get("once"):
            name = "Once" + str(sum(bool(q.get("once")) for q in where.SPOTS[:where.SPOTS.index(s)]))
            rules.insert(0, (name, 0, 0))
        assert len(rules) <= 2, s
        rules += [("Always", 0, 0)] * (2 - len(rules))
        for k, v in (("x", round(x)), ("y", round(y)), ("r", s["near"]), ("kind", 1 if s.get("once") else (2 if s.get("auto") else (4 if s.get("aside") else 0))), ("tag", story.text(s["say"], "W", False) if "say" in s else 0),
                     ("scene", story.scenes[s["scene"]]), ("here", s.get("here", 1))):
            out[k].append(v)
        for k, (name, lo, hi) in enumerate(rules, 1):
            out["name%d" % k].append(name)
            out["lo%d" % k].append(lo)
            out["hi%d" % k].append(hi)
            story.names.add(name)
    return out


SPOT_WIDTH = {"x": 6, "y": 6, "r": 5, "kind": 1, "tag": 4, "scene": 5, "here": 2, "name1": 13, "lo1": 3, "hi1": 3, "name2": 13, "lo2": 3, "hi2": 3}


def main():
    story = Story()
    story.read(os.path.join(QUEST, "afternoon.story"))
    found = spots(story)
    units, table = story.tables()
    glyphs = 3 * ACROSS * DOWN - 1
    assert glyphs > units[-1] + 1
    found["tag"] = [units[t] if t else 0 for t in found["tag"]]
    marks = [where.MARKS[n] for n in where.MARKS_IN_ORDER]
    data = {
        "comment": "Made by Tools/quest/story.py from afternoon.story and Tools/quest/where.py. Every column is a text with rows of the same width.",
        "rows": len(story.rows), "story": table, "widths": COLUMNS, "scenes": story.scenes, "ops": CODE,
        "spots": {"rows": len(where.SPOTS), **{k: cells(v, SPOT_WIDTH[k], k.startswith("name")) for k, v in found.items()}}, "spot_widths": SPOT_WIDTH,
        "steps": len(where.STEPS), "hints": cells([story.scenes[n] for n in where.STEPS], 5),
        "marks": {k: cells([round(m[i], 1) for m in marks], 9) for i, k in enumerate(("x", "y", "z", "yaw", "high", "back"))}, "mark_names": where.MARKS_IN_ORDER,
        "movers": where.MOVERS, "names": sorted(story.names), "saved": where.SAVED, "sounds": SOUNDS, "acts": ACTS, "glyphs": glyphs, "mushroom": where.EATEN, "slots": len(where.SLOTS), "turns": where.TURNS,
        "texts": [[u, who, words] for u, (words, who, _) in zip(units, story.texts)],
    }
    with open(os.path.join(QUEST, "quest.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("%d rows, %d scenes, %d texts, %d spots, %d numbers" % (len(story.rows), len(story.scenes), len(story.texts), len(where.SPOTS), len(story.names)))
    unused = set(story.scenes) - {k for k in story.scenes if any(r[1] == story.scenes[k] and r[0] in ("go", "run", "chat", "if") or r[2] == story.scenes[k] and r[0] in ("answer", "ask") for r in story.rows)} - {s["scene"] for s in where.SPOTS} - set(where.STEPS)
    if unused:
        print("scenes that nobody starts:", ", ".join(sorted(unused)))
    if "--words" in sys.argv:
        write_sheet(story, units, glyphs)


if __name__ == "__main__":
    main()
