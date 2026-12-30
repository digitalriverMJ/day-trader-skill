"""The morning list: the first trade of a day waits for it and for 10:00, and nothing waits after that. A made-up day, made-up prices."""
import contextlib, datetime as D, io, json, os, shutil, sys, tempfile
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
import record as R, chart as C, gate as G, eyes as E, facts as F, save as V, lock as L, live_chart as LC
bad = []; NY = C.NY; RD = D.datetime
def ok(name, x): print("%-88s %s" % (name, "ok" if x else "WRONG")); bad.extend([] if x else [name])
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
clock = [RD(2027, 3, 3, 9, 20, tzinfo=NY)]
class T(RD):
    @classmethod
    def now(cls, tz=None): return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)
class Mod:
    def __getattr__(self, k): return T if k == "datetime" else getattr(D, k)
R.D = Mod(); G.now = lambda: clock[0].astimezone(D.timezone.utc); G.minutes_left = lambda: 300
tempfile.tempdir = tempfile.mkdtemp(); ASK = []
def get(sym, what, **k):
    ASK.append(k["timeframe"])
    if k["timeframe"] == "1Day": return [dict(t="2027-03-01T05:00:00Z"), dict(t="2027-03-02T05:00:00Z")]
    return [dict(h=101. + (i == 7), l=99. - (i == 9), c=100.) for i in range(390)]
LC.get = get; Z = lambda h, m, *b: (RD(2027, 3, 3, h, m, tzinfo=NY).astimezone(D.timezone.utc).replace(tzinfo=None).isoformat(), *b)
DAY = [Z(9, 30 + i, 101., 101.2, 100.8, 101., 1000) for i in range(30)]; DAY[5] = Z(9, 35, 101., 103., 100.7, 101., 1000); DAY[8] = Z(9, 38, 101., 101.2, 99.8, 101., 1000)
day, C.day = C.day, lambda sym: (_ for _ in ()).throw(SystemExit("too early")) if clock[0].strftime("%H:%M") < "09:50" else ([b for b in DAY if b[0] <= clock[0].astimezone(D.timezone.utc).replace(tzinfo=None).isoformat()], "x")
F.checked = lambda *a: dict(facts=[], opinions=1); E.looked = lambda sym: dict(n=1)
o = said(E.ready); ok("before the first picture: yesterday's prices, nine items missing", "high 102.00, low 98.00, close 100.00" in o and "9 missing" in o)
said(E.ready); ok("yesterday is asked for once a day", len(ASK) == 2)
ok("yesterday can be answered before the open", "yesterday done" in said(E.ready, "yesterday", "price starts above the close and well inside the range of yesterday"))
clock[0] = RD(2027, 3, 3, 9, 52, tzinfo=NY); o = said(E.ready); ok("the gap, and that it was filled", "+1.00%" in o and "filled at 09:38" in o); ok("the first half hour isn't over", "not over yet" in o)
ok("before 10:00: no first trade", "10:00 at the earliest" in E.too_early())
DAY += [Z(10, i, 101., 101.1, 100.9, 101., 1000) for i in range(3)]; clock[0] = RD(2027, 3, 3, 10, 2, tzinfo=NY)
ok("high and low of the first half hour, with their minutes", "high 103.00 at 09:35, low 99.80 at 09:38" in said(E.ready)); ok("after 10:00: what is missing is named", "Missing: gap, morning, market" in E.too_early())
ok("a word that is too short", "REFUSED" in said(E.ready, "gap", "it is filled")); ok("not an item", "REFUSED" in said(E.ready, "news", "nothing that I know of came out today at all"))
ok("a line in words only doesn't count", "REFUSED" in said(E.ready, "levels", "there is a support a little under the price of this moment"))
for k in ("gap", "morning", "averages", "band"): said(E.ready, k, "none yet, because the candles for it are not there")
for k in ("market", "levels", "plan"): said(E.ready, k, "none yet, because the chart shows me nothing clear")
ok("only the line is missing", E.missing() == ["line"]); R.add("lines", kind="none", symbol="QQQ", why="x"); ok("a line in the record counts by itself: the list is complete", E.missing() == [] and E.too_early() is None and "complete" in said(E.ready))
import coach as O; R.FOLDER = REC; O.mine = lambda f: []; O.check.get = lambda **k: []; m = O.setup(19); ok("the check at 09:42 names what still stands on none yet", "whole list" in m and "none yet" in m and "market" in m)
ok("no number and no side in the messages", not any(c.isdigit() for c in O.MORNING + m) and not O.SIDES.search(O.MORNING))
clock[0] = RD(2027, 3, 4, 11, 0, tzinfo=NY); ok("the next day starts with an empty list", len(E.missing()) == 9 and "Missing" in E.too_early())
R.add("trades", what="in", symbol="QQQ", side="up", shape=None); ok("after the first trade there is no lock", E.too_early() is None)
clock[0] = RD(2026, 12, 30, 11, 0, tzinfo=NY); ok("it doesn't count on 30 December 2026", E.too_early() is None)
Q = lambda s: L.refuse(dict(tool_name="Bash", tool_input=dict(command="python3 ai4/eyes.py ready" + s), cwd=L.PROJECT), RD(2027, 3, 4, 11, 0, tzinfo=NY), "ai4")
ok("the lock lets the list through, and nothing more", Q("") is None and Q(' gap "none yet, because the candles are not there"') is None and Q(' gap "a word" more') and Q(" ../x"))
print("WRONG: %d" % len(bad) if bad else "ALL OK"); sys.exit(bool(bad))
