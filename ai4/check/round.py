"""The learning round's one question: only after a finished block, once, in its fixed words, also at the weekend. No network."""
import datetime as D
import os
import sys
import tempfile
os.environ["AI4_RECORD"] = os.path.join(tempfile.mkdtemp(), "record")
HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import coach, ground, lock as L, quiz, record  # noqa: E401,E402
import contextlib, io  # noqa: E401,E402
quiz.own = contextlib.nullcontext
record.FOLDER = os.path.join(tempfile.mkdtemp(), "record")      # coach.py points at the copy of AI4's record: never there from a test
bad, P = [], dict(charts=[dict(n=7), dict(n=8)])
ground.pack = lambda name="pack": P


def ok(what, yes):
    print("%-80s %s" % (what, "ok" if yes else "WRONG"))
    bad.extend([] if yes else [what])


def ask():
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            coach.round_asked()
    except SystemExit as e:
        return str(e)
    return out.getvalue()


ok("no block opened: refused", "REFUSED" in ask())
record.add("steps", what="ground day", chart=7)
ok("one day of the block without its result: refused", "REFUSED" in ask())
record.add("steps", what="ground day", chart=8)
x = ask()
ok("block finished: exactly the fixed question, without an idea of the day", x.endswith("The learning round: " + coach.ROUND + "\n"))
ok("a second time for the same block: refused", "has had its question" in ask())
P["charts"] = [dict(n=9)]
ok("a new block that is not finished: refused again", "not finished" in ask())
NY = L.ZoneInfo("America/New_York")
can = lambda who, c, t: L.refuse(dict(tool_name="Bash", tool_input=dict(command="python3 ai4/" + c), cwd=L.PROJECT), t, who) is None
DAY = {"Friday": (D.datetime(2027, 1, 1, 11, tzinfo=NY), True), "Saturday": (D.datetime(2027, 1, 2, 11, tzinfo=NY), True), "Sunday": (D.datetime(2027, 1, 3, 18, tzinfo=NY), True),
       "Sunday night": (D.datetime(2027, 1, 3, 20, tzinfo=NY), False), "the Saturday after": (D.datetime(2027, 1, 9, 11, tzinfo=NY), False)}
for name, (t, want) in DAY.items():
    ok("%s: the manager %s ask it, AI4 never" % (name, "may" if want else "may not"), can("manager", "coach.py round", t) == want and not can("ai4", "coach.py round", t))
ok("words behind it, a second command, another question: refused", not any(can("manager", c, DAY["Saturday"][0]) for c in ("coach.py round 'buy now'", "coach.py round && ls", "coach.py think new 'After everything: what have you learned?'")))
ok("no way to a trade for anybody on Saturday", not any(can(w, "gate.py in QQQ up 0.5 0.5 1 'a reason in words'", DAY["Saturday"][0]) for w in ("ai4", "manager")))
print("ALL OK" if not bad else "WRONG: %d" % len(bad))
sys.exit(bool(bad))
