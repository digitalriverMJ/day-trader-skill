"""A change of mind: any time, as often as wanted, scored apart, and a trade follows the latest view only."""
import sys, os, tempfile, datetime as D
os.environ["AI4_RECORD"] = tempfile.mkdtemp()
sys.path[:0] = ["ai4", "trader-desk"]
import calls, record
bad = []


def ok(name, yes):
    print("ok   " if yes else "WRONG", name)
    bad.extend([] if yes else [name])


def refused(f):
    try:
        f()
    except SystemExit as e:
        return str(e)
    return ""


import gate, facts, eyes
eyes.SINCE = D.date(2099, 1, 1)      # the morning list has its own test, ready.py
calls.minutes_left = gate.minutes_left = lambda: 200
facts.checked = lambda text, kind: {}
gate.account_lock.refuse = lambda *a, **k: None
NY = calls.NY if hasattr(calls, "NY") else __import__("zoneinfo").ZoneInfo("America/New_York")
clock = [D.datetime(2027, 3, 3, 11, 0, tzinfo=NY).astimezone(D.timezone.utc)]


class T(D.datetime):
    @classmethod
    def now(cls, tz=None):
        return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)


class Mod:
    def __getattr__(self, k):
        return T if k == "datetime" else getattr(D, k)


calls.D = record.D = calls.sys.modules["chart"].D = Mod()
import eyes
eyes.fit = lambda *a: (dict(n=1), "break")             # the shapes have their own test, eyes.py
gate.now = lambda: clock[0]


def look():
    p = os.path.join(record.FOLDER, "pictures")
    os.makedirs(p, exist_ok=True)
    open(os.path.join(p, "x"), "w").write("x")
    record.add("looks", symbol="QQQ", price=600.0, hour=0.0, facts=["a", "b", "c"], numbers=["a", "b", "c"], picture="x", fingerprint=__import__("hashlib").sha256(b"x").hexdigest())
    record.add("views", picture="x")


def say(book, side, sure="60"):
    look()
    calls.call("QQQ", side, "0.25", sure, "1", "2", "a narrow range", "price left the range and buyers keep coming back here", book)


ok("a call is saved", not refused(lambda: say("calls", "down")))
clock[0] += D.timedelta(minutes=5)
ok("a second call is still refused", "still running" in refused(lambda: say("calls", "up")))
ok("a change goes at once", not refused(lambda: say("changes", "up")))
clock[0] += D.timedelta(minutes=1)
ok("and again, no limit", not refused(lambda: say("changes", "down")) and not refused(lambda: say("changes", "up")))
gate.running = lambda: {1: dict(symbol="QQQ", side="up")}
ok("against an open trade without a fact: refused", "with its time" in refused(lambda: say("changes", "down")))
facts.checked = lambda text, kind: dict(facts=["x"])
ok("  with a fact: goes", not refused(lambda: say("changes", "down")) and not refused(lambda: say("changes", "up")))
gate.running = lambda: {}
facts.checked = lambda text, kind: {}
ok("the calls stay as they were", [r["side"] for r in record.read("calls")] == ["down"])
gate.guarding = lambda: True
gate.stopped = lambda: False
WHY = "price holds above the average and buyers keep coming back at this level"
record.add("owner", word="start")


class Passed(Exception):
    pass


def settled(**k):
    raise Passed                                           # everything about the call was fine; the order itself is tested in gate.py


gate.settle = settled
try:
    gate.enter("QQQ", "up", ".3", ".6", "0", WHY)
    ok("a trade may follow the change", False)
except Passed:
    ok("a trade may follow the change", True)
except SystemExit as e:
    ok("a trade may follow the change: " + str(e)[:150], False)
try:
    ok("not against the latest view", "must say down" in refused(lambda: gate.enter("QQQ", "down", ".3", ".6", "0", WHY)))
except Passed:
    ok("not against the latest view", False)
clock[0] += D.timedelta(minutes=90)
calls.after = lambda s, t: [(100, 100.1, 99.9, 100)] * 5 + [(100, 101, 100, 101)] * 55
calls.score()
ok("the change is scored apart", calls.changes() == {1: "right", 2: "wrong", 3: "right", 4: "wrong", 5: "right"})
ok("the marks hold the call only", len(calls.counted()) == 1)
print("WRONG: " + ", ".join(bad) if bad else "ALL OK")
sys.exit(bool(bad))
