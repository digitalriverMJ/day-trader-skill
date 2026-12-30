"""The holes that stopped the first evening: midnight, prices with holes, a time as an answer, days of a rehearsal, a picture before the first save.
  AI4_PRICES=folder python3 ai4/check/ready.py"""
import datetime as D, json, os, sys, tempfile
sys.path[:0] = ["ai4", "trader-desk"]
import record as R, chart as C, exam as E, practice as P, lock as L, tests as T
bad = []
def ok(n, x): print("%-78s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def stops(f, *a):
    try: f(*a)
    except SystemExit as e: return str(e)
U = lambda s: D.datetime.fromisoformat(s + "+00:00")
ok("23:50 and 00:30 in New York are one school day, 06:30 is the next", [R.day(U(x)).day for x in ("2026-12-30T04:50", "2026-12-30T05:30", "2026-12-30T11:30")] == [29, 29, 30])
B = [((D.datetime(2026, 12, 29, 14, 30) + D.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M"), 1, 1, 1, 1, 1) for m in range(390)]
C.close_of = lambda d: 390
ok("a whole day passes, and one with three single minutes missing", C.whole("QQQ", "2026-12-29", B, 389) == B and C.whole("QQQ", "x", B[:50] + B[51:90] + B[92:], 389))
ok("ten minutes missing in the middle: refused, with the place", "10 minutes are missing, the first at 11:10" in (stops(C.whole, "QQQ", "x", B[:100] + B[110:], 389) or ""))
ok("the end missing: refused", "missing" in (stops(C.whole, "QQQ", "x", B[:300], 389) or "") and stops(C.whole, "QQQ", "x", B[:300], 299) is None)
C.close_of = lambda d: 210
ok("a short day: whole until 13:00, the few prices after it are cut off", len(C.whole("QQQ", "x", B[:215] + B[300:302], 389)) == 210)
q = dict(kind="time", key="05:30"); ok("a time as an answer", [E.by_program(q, x) for x in ("05:30", "at 5:30", "06:30", "05:30 to 14:00", "530")] == [True, True, False, False, False])
R.PRIVATE = tempfile.mkdtemp(); R.FOLDER = R.PRIVATE + "/ai4/record"; os.makedirs(R.PRIVATE + "/ai4/rehearsal_1/record"); E.of_manager = lambda p, b=False: "[]" if "sealed" in p else None
open(R.PRIVATE + "/ai4/rehearsal_1/record/practice.jsonl", "w").write('{"what": "day", "day": "2024-03-05"}\n')
ok("a day of the rehearsal never comes back in the real lessons", P.used() == {"2024-03-05"})
os.environ.pop("AI4_RECORD", None); C.day = lambda s: (B, "9"); ok("no picture before the first save, and no folder left behind", "save.py first" in (stops(C.look, "QQQ") or "") and not os.path.exists(R.FOLDER))
L.listed = lambda k, old=L.listed: {} if k == "passed" else old(k)
import contextlib, io, ready as Y, save as V, gate as G, facts as F, calls as K
NY = lambda s: D.datetime.fromisoformat(s + "-05:00")
ok("09:00 to 09:50 on a weekday is the morning, nothing else", [Y.morning(NY(x)) for x in ("2026-12-31T08:59", "2026-12-31T09:00", "2026-12-31T09:49", "2026-12-31T09:50", "2026-12-31T19:30", "2027-01-02T09:10")] == [False, True, True, False, False, False])
def says(early, broken=()):
    ran = []
    def step(n):
        def f(who):
            ran.append(n)
            if n in broken: raise SystemExit(n + " is gone")
        return f
    keep = Y.TRADING, Y.TEACHING, Y.ONLY_AI4, Y.morning, V.role
    Y.TRADING, Y.TEACHING, Y.ONLY_AI4 = [tuple((n, step(n)) for n, _ in x) for x in keep[:3]]; Y.morning, V.role = lambda: early, lambda: "ai4"
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: Y.main()
        except SystemExit as e: code = e.code
    (Y.TRADING, Y.TEACHING, Y.ONLY_AI4, Y.morning, V.role) = keep
    return ran, code, o.getvalue()
r, c, o = says(True, ("the consultant's clock", "the lesson and its tests")); ok("before the open the teaching clock isn't even asked", len(r) == 7 and c == 0 and "READY TO TRADE" in o and "NOT" not in o and L.HELLO not in o)
r, c, o = says(True, ("the package that draws",)); ok("no drawing package before the open: named as trading", c == 1 and "MISSING  (trading) the package that draws" in o and "NOT READY FOR TRADING: 1" in o)
r, c, o = says(False, ("the consultant's clock",)); ok("in the evening a teaching fault says that it is none for trading", len(r) == 13 and c == 1 and "MISSING  (teaching)" in o and "nothing against trading" in o)
r, c, o = says(False, ("the clock",)); ok("a trading fault in the evening is marked as one", "(trading) the clock" in o and "Trading needs them too" in o)
r, c, o = says(False); ok("all there in the evening: the line for the other window", c == 0 and L.HELLO in o)
R.FOLDER = tempfile.mkdtemp() + "/record"; os.environ["AI4_RECORD"] = R.FOLDER; os.makedirs(R.FOLDER + "/pictures")
import hashlib
def look(k, ago=0):
    open(R.FOLDER + "/pictures/%s.png" % k, "wb").write(k.encode()); R.add("looks", symbol="QQQ", price=1., picture=k + ".png", fingerprint=hashlib.sha256(k.encode()).hexdigest())
sys.argv = ["ai4/eyes.py", "name", "3", "QQQ"]
w = stops(C.fresh, "QQQ") or ""; x = R.read("refused"); ok("no look yet: refused, and one line with time, what and why", w.startswith("REFUSED: look first") and len(x) == 1 and x[0]["what"] == "eyes.py name 3 QQQ" and x[0]["why"] in w and x[0]["t"] and x[0]["gate"] == "picture")
look("a"); w = stops(C.fresh, "QQQ") or ""; x = R.read("refused"); ok("a picture that was not opened: refused, a second line", "have not opened" in w and len(x) == 2 and x[1]["why"] in w)
R.add("views", picture="a.png"); ok("the picture opened: allowed, and no line", stops(C.fresh, "QQQ") is None and len(R.read("refused")) == 2)
open(R.FOLDER + "/pictures/a.png", "wb").write(b"z"); ok("another picture under the same name: refused, a third line", "not the one" in (stops(C.fresh, "QQQ") or "") and len(R.read("refused")) == 3)
old = R.add; R.add = lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")); w = stops(C.fresh, "QQQ") or ""; R.add = old; ok("the line can't be written: refused all the same", w.startswith("REFUSED"))
print("ALL OK" if not bad else "WRONG: %s" % bad)
