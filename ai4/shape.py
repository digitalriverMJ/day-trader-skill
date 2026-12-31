"""Shapes for the testing machine (the owner, 30 Dec 2026). A shape is one file in ai4/shapes. The seal is its fingerprint: the file itself, and what
it finds on sixty made-up looks. Any change to it, or to a program it leans on, changes the seal. A pack carries the seal it was drawn with,
and no answer is marked with a definition that has another one: so a definition written after the answers can't mark them."""
import hashlib
import json
import os
import random
import re
import types

FOLDER = os.path.join(os.path.dirname(os.path.realpath(__file__)), "shapes")
KEPT = {}


def load(name, folder=None):
    if not re.fullmatch(r"[a-z]{2,12}", name):
        raise SystemExit("REFUSED: the name of a shape is 2 to 12 small letters.")
    path = os.path.join(folder or FOLDER, name + ".py")
    text = open(path, "rb").read()
    m = types.ModuleType("shape_" + name)                  # from the text itself: a saved .pyc of an older text would run while the seal shows the new one
    exec(compile(text, path, "exec"), m.__dict__)
    if not m.NAMES or not set(m.NAMES.values()) <= {"up", "down"} or len(m.WORDS.split()) < 10:
        raise SystemExit("REFUSED: a shape needs its names with up or down, and its definition in words.")
    m.text = text
    return m


def made_up(seed):
    """One day of a walk by chance, always the same one. No market day is needed to take the fingerprint."""
    r, p, out = random.Random(seed), 100.0, []
    for i in range(390):
        o = p
        c = round(o + r.gauss(0, .035), 4)
        out.append(("2001-01-03T%02d:%02d:00" % divmod(870 + i, 60), o, round(max(o, c) + abs(r.gauss(0, .012)), 4), round(min(o, c) - abs(r.gauss(0, .012)), 4), c, r.randint(500, 1500)))
        p = c
    return out


def seal(name, folder=None):
    key = (name, folder)
    if key not in KEPT:
        m = load(name, folder)
        seen = [[list(x) for x in m.found(D[:n])] for D in map(made_up, range(5)) for n in range(40, 385, 30)]
        KEPT[key] = hashlib.sha256(m.text + json.dumps(seen).encode()).hexdigest()
    return KEPT[key]


def of(c, folder=None):
    """The definition of this chart. The fifty charts of 30 December 2026 have none in the pack: they are M and W."""
    if "shape" in c and seal(c["shape"], folder) != c["seal"]:
        raise SystemExit("NOT NOW: the definition of %s is not the one these days were drawn with, so nothing is marked. Tell my manager." % c["shape"])
    return load(c.get("shape", "mw"), folder)
