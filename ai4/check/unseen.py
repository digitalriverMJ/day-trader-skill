"""The list of shapes that never stood: no answer before the key, no word of the mark, and what the chart did next. No network."""
import contextlib
import io
import os
import sys
import tempfile
os.environ["AI4_RECORD"] = os.path.join(tempfile.mkdtemp(), "record")
HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import ground as G, record  # noqa: E401,E402
bad = []


def ok(what, yes):
    print("%-80s %s" % (what, "ok" if yes else "WRONG"))
    bad.extend([] if yes else [what])


bar = lambda i, h, l: ["2001-01-03T15:%02d:00" % (i % 60), (h + l) / 2, h, l, (h + l) / 2, 900]
M = [bar(i, 100.1, 99.9) for i in range(40)] + [bar(40, 100.6, 100.0)] + [bar(41, 100.1, 98.9)]
ok("dead price first", G.fate(M, 30, 99.0, 100.5, 30) == "the dead price came first, by look 4")
ok("go price first", G.fate(M, 41, 99.0, 100.5, 30) == "the go price came first, by look 4")
ok("neither", G.fate(M, 30, 97.0, 103.0, 30).startswith("neither"))
ok("both in one minute: the dead price counts", "dead" in G.fate([bar(0, 101, 98)], 0, 99.0, 100.5, 0))
ok("a way up is the mirror", "dead" in G.fate(M, 41, 100.5, 99.0, 30) and "go" in G.fate(M, 30, 100.5, 99.0, 30))
KEY = {}
G.pack = lambda name="pack": KEY if name == "keys" else A
G.opened = lambda rest, key: dict(candles=M)
A = dict(charts=[dict(n=5, steps=3, first=30, rest="", level="replay"), dict(n=6, first=30, rest="", level="hard")])
for n in (5, 6):
    for k, (kind, go, dead) in enumerate((("m", 99.0, 100.5), ("m", 99.0, 100.5), ("w", 101.0, 99.5)), 1):
        record.add("steps", what="ground said", chart=n, step=k, kind=kind, go=go, dead=dead, side=None, text="x")


def out():
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        G.unseen(A)
    return b.getvalue()


ok("no result, no key: nothing is printed", out() == "")
record.add("steps", what="ground day", chart=5, marks=["no shape", "wrong prices", "right"], trades=[])
ok("the result is there but no key: nothing is printed", out() == "")
KEY["5"] = "00"
x = out()
ok("one line for one shape named twice, and none for the one that stood", x.count("day 5") == 1 and "looks 1 to 2, 2 times" in x and "I named W" not in x)
ok("no word of the mark in it, and no advice", not any(w in x.lower() for w in ("no shape", "wrong", "right", "missed", "should", "must")))
ok("the short charts stay out", "day 6" not in x)
print("ALL OK" if not bad else "WRONG: %d" % len(bad))
sys.exit(bool(bad))
