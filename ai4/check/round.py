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
NEW = coach.newest_pack
coach.newest_pack = lambda: P
ground.pack = lambda name="pack": dict(charts=[dict(n=1)])      # an older copy in the folder: nobody may look at it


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
ok("the block number of the newest block was written down, not the older one's", [r["block"] for r in record.read("thoughts")] == [8])
import json, save  # noqa: E401,E402
SAID = []
save.git = lambda where, *a: SAID.append(a[0]) or json.dumps(dict(charts=[dict(n=9)]))
ok("the newest block comes from the branch, fetched first", NEW()["charts"] == [dict(n=9)] and SAID == ["fetch", "show"])
def broken(where, *a): raise save.Stop("no net")
save.git = broken
try: NEW(); got = ""
except SystemExit as e: got = str(e)
ok("it can't be fetched: refused, never the old copy", got.startswith("REFUSED"))
coach.ready, coach.stopped = (lambda *a: None), (lambda *a: None)
def idea(word):
    try:
        with contextlib.redirect_stdout(io.StringIO()): coach.think(word, "I have something against this idea, and it is this: " + "a lone case is no proof of it and the older way had a good reason " * 4)
    except SystemExit as e: return str(e)
    return "sent"
record.add("lessons", what="note", text="My own idea is this one")
ok("after the round question the manager may argue against", idea("against") == "sent")
ok("  but never the same kind twice running without it", "another kind" in idea("against"))
P["charts"] = [dict(n=8)]; record.add("thoughts", word="round", block=9, message="x")
ok("  a round question in between, and it may argue again", idea("against") == "sent")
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
