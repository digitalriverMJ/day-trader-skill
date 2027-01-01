"""A set with a question of its own: its rule stands there at the start and after a shortening; its answers come once, only when everything is finished. No network."""
import base64, contextlib, datetime as D, io, json, os, sys, tempfile, time, zlib      # noqa: E401
os.environ["AI4_RECORD"] = os.path.join(tempfile.mkdtemp(), "record")
HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import coach, exam, ground as G, quiz, record      # noqa: E401,E402
quiz.own = contextlib.nullcontext
record.FOLDER = os.path.join(tempfile.mkdtemp(), "record")
bad, F = [], {}
exam.of_manager = lambda p, b=False: json.dumps(F[p]) if p in F else None
G.walk = lambda M: ([(0, 1.0)], [])
draw = lambda path, *a, **k: open(path, "wb").write(b"p")      # noqa: E731
RULE = "ONE QUESTION at every look: is the trend up, down, or not decided? And its rule."


def ok(what, yes):
    print("%-96s %s" % (what, "ok" if yes else "WRONG"))
    bad.extend([] if yes else [what])


def out(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try:
            f(*a)
        except SystemExit as e:
            print(e)
    return o.getvalue()


def chart(n):
    return dict(n=n, level="trend test", first=3, seen=base64.b64encode(zlib.compress(json.dumps([[i, 1, 1, 1, 1, 1] for i in range(40)]).encode())).decode(), rest="locked", print="0")


def say(n, *words):
    for i, w in enumerate(words):
        record.add("steps", what="ground said", chart=n, step=i + 1, kind="none", go=None, dead=None, side=None, stop=None, take=None, helped="nothing", text="Trend: %s. Low 99.06, peak 99.66. I wait. Helped: nothing." % w)


show = lambda: out(G.show, True, draw)      # noqa: E731
F["ground/pack.json"] = dict(charts=[chart(1), chart(2)], rule=RULE)
F["ground/keys.json"] = {"1": "00", "2": "00"}
F["ground/answers.json"] = {"1": ["up", "up", "not decided", "down"], "2": ["up"] * 4}
x = show()
ok("the first look: the rule stands there whole, before the chart", RULE in x and x.index(RULE) < x.index("chart 1 of 2"))
ok("  the second time it is not repeated", RULE not in show())
say(1, "up", "up", "up", "down")
ok("the set is open, the list lies there already: not a word of it", "Right by the rule" not in show() and not record.read("answers"))
time.sleep(1.1)
record.add("shortened", what="shortened")
time.sleep(1.1)
ok("shortened in the middle: the rule stands there again, and once", RULE in show() and RULE not in show())
say(2, "up", "up", "up")
ok("one look is missing: nothing", "Right by the rule" not in show())
record.add("steps", what="ground said", chart=2, step=4, kind="none", go=None, dead=None, side=None, stop=None, take=None, helped="nothing", text="Trend: up. Still. I wait. Helped: nothing.")
coach.newest_pack = lambda: F["ground/pack.json"]
ok("finished, the list not seen: the manager's question is refused", "REFUSED" in out(coach.round_asked))
L = F.pop("ground/answers.json")
ok("finished, no list there: it comes later, and no marks for M and W", "come later" in show() and not [r for r in record.read("steps") if r["what"] == "ground result"])
F["ground/answers.json"] = dict(L, **{"9": ["up"] * 4})
ok("a chart on the list that is not finished: refused whole, nothing written", "REFUSED" in show() and not record.read("answers"))
F["ground/answers.json"] = L
x = show()
ok("the line on top, word for word", x.startswith("These are the answers by the rule of this set, beside mine. They say nothing about whether a trade would have earned.\n"))
ok("one line a chart, right beside mine", x.splitlines()[1:] == ["Chart 1. Right by the rule: up, up, not decided, down. I said: up, up, up, down.", "Chart 2. Right by the rule: up, up, up, up. I said: up, up, up, up."])
ok("no total, no mark, no day", not any(w in x.split("\n", 1)[1].lower() for w in ("total", " of ", "percent", "passed", "20", "score")))
ok("nothing of it in the record of shapes and results", not [r for r in record.read("steps") if r["what"] in ("ground result", "ground day")] and not record.read("shapes"))
ok("once only; it can be read again in the record", "were shown already" in show() and "I said" not in show() and "not decided" in out(record.show, "answers", "1"))
ok("now the manager may ask, once, the fixed question", out(coach.round_asked).endswith(coach.ROUND + "\n") and "has had its question" in out(coach.round_asked))
F["ground/pack.json"] = dict(charts=[chart(3)])
ok("a set without its own rule: as before, no rule printed", "THE QUESTION AND THE RULE" not in show())
print("ALL OK" if not bad else "WRONG: %d" % len(bad))
sys.exit(bool(bad))
