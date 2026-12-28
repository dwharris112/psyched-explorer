"""The parts the game's logic is made of. Every part is a file like psyche_home.py, and runs as a Blueprint of its own:

NAME        "Home" makes the collection MPC_Home, and the Blueprint BP_Home_... that stands in the map
STATE       numbers, name -> value at the start. No two parts may use the same name. <NAME>Beat has to be one of them,
            and tick has to count it up: that shows whether the Blueprint runs
STATE4      vectors
PROGRESS    the numbers that are kept on disk. New ones go to the end, and none is ever renamed
DATA        files under SourceArt that tick gets as Python objects
SOUNDS      like psyche_setup.SOUNDS
FOLDERS     folders under SourceArt with models
REPLACES    names of older models that the part has made again under a new name
SETUP       a module with make_materials(books, look), make_assets() and put_what_is_missing(labels), as far as needed
tick(b, *data)

To add a part, write the file and put its name here.
"""
import hashlib
import importlib
import json
import os

PARTS = ("psyche_home", "psyche_journal", "psyche_quest")
SOURCE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "SourceArt"))


def modules():
    return [importlib.import_module(name) for name in PARTS]


def has(name):
    return name in PARTS


def of(part, what, plain=()):
    return getattr(part, what, plain)


def read(name):
    with open(os.path.join(SOURCE, *name.split("/")), encoding="utf-8") as f:
        return json.load(f)


def data(part):
    return [read(name) for name in of(part, "DATA")]


def progress():
    """Everything that is remembered, whichever part it belongs to."""
    names = [n for part in modules() for n in of(part, "PROGRESS")]
    assert len(names) == len(set(names)), "two parts remember something under the same name"
    return names


def beat(part):
    return part.NAME + "Beat"


def digest(*things):
    """A short mark that changes when any of the texts or files does."""
    h = hashlib.sha1()
    for thing in things:
        if isinstance(thing, str) and os.path.isfile(thing):
            with open(thing, "rb") as f:
                h.update(f.read().replace(b"\r\n", b"\n") if thing.endswith((".py", ".json", ".hlsl")) else f.read())
        else:
            h.update(str(thing).encode())
        h.update(b"|")
    return h.hexdigest()[:8]


def needs(module, found=None):
    """A module and every other file of the game that it uses."""
    found = {} if found is None else found
    if module.__name__ not in found:
        found[module.__name__] = module
        for other in list(vars(module).values()):
            if type(other) is type(json) and other.__name__.startswith("psyche_"):
                needs(other, found)
    return found


def mark(module, *more):
    """Changes with everything that a Blueprint drawn from this module depends on."""
    used = needs(module)
    files = [used[n].__file__ for n in sorted(used)]
    files += [os.path.join(SOURCE, *f.split("/")) for n in sorted(used) for f in of(used[n], "DATA")]
    return digest(*files, *more, progress())


def everything():
    """A mark of all the files that the setup works from."""
    files = []
    for top in (os.path.dirname(os.path.abspath(__file__)), SOURCE):
        for folder, folders, names in os.walk(top):
            folders[:] = [f for f in folders if f != "__pycache__"]
            files += [os.path.join(folder, n) for n in names if not n.endswith((".pyc", ".md"))]
    return digest(*sorted(files))
