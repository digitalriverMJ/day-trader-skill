"""The eyes on one replayed day: do they wake AI4 at every turn, at go and dead, at a dead line, and is every rule kept?
  AI4_RECORD=folder [AI4_DAY=candles.json] python3 ai4/check/eyes.py [picture.png]      without AI4_DAY: a made-up day"""
import contextlib, datetime as D, io, json, os, shutil, sys
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures")
sys.path[:0] = ["ai4", "trader-desk"]
import record as R, chart as C, calls, gate as G, eyes as E, facts as F, lock as L, save as V
bad = []; NY = C.NY; RD = D.datetime; E.SINCE = D.date(2099, 1, 1)      # the morning list has its own test, ready.py
def ok(name, x): print("%-88s %s" % (name, "ok" if x else "WRONG")); bad.extend([] if x else [name])
DAY = D.date(2027, 3, 3)
def made_up():
    """Falls, makes a W whose break fails, then an M that breaks. One price a minute, little noise."""
    P = [(0, 678), (15, 676), (30, 677.3), (67, 671.7), (72, 673.6), (77, 671.9), (85, 673.9), (92, 672.4), (95, 673.2), (110, 670), (118, 671.6), (140, 668)]
    out = []; last = P[0][1]
    for (a, p), (b, q) in zip(P, P[1:]):
        for m in range(a, b):
            c = p + (q - p) * (m + 1 - a) / (b - a); out.append([m, last, max(last, c) + .02, min(last, c) - .02, c, 1000]); last = c
    return out
SRC = json.load(open(os.environ["AI4_DAY"])) if os.environ.get("AI4_DAY") else made_up()
base = D.datetime(DAY.year, DAY.month, DAY.day, 9, 30, tzinfo=NY)
M = [((base + D.timedelta(minutes=b[0])).astimezone(D.timezone.utc).replace(tzinfo=None).isoformat(), *b[1:]) for b in SRC]
clock = [base + D.timedelta(minutes=50)]
class T(RD):
    @classmethod
    def now(cls, tz=None): return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)
class Mod:
    def __getattr__(self, k): return T if k == "datetime" else getattr(D, k)
for m in (R, C, calls, E, G): m.D = Mod()
G.now = lambda: clock[0].astimezone(D.timezone.utc)
k = lambda: int((clock[0] - base).total_seconds() // 60)
C.day = lambda sym, now=None: ([b for b in M if (RD.fromisoformat(b[0]).replace(tzinfo=D.timezone.utc) - base).total_seconds() / 60 <= k()], "9")
def price(sym):
    b = next(x for x in reversed(M) if (RD.fromisoformat(x[0]).replace(tzinfo=D.timezone.utc) - base).total_seconds() / 60 <= k())
    o, h, lo, c = b[1:5]; return ((o, lo, h, c) if c >= o else (o, h, lo, c))[clock[0].second // 15]
G.last_price = price; HELD = {}; G.running = lambda: dict(HELD); G.minutes_left = lambda: 390 - k() if k() < 390 else None
F.checked = lambda text, where, world=None: dict(facts=[], opinions=1); F.blocked = lambda: None
G.account_lock.refuse = lambda *a, **q: None; G.guarding = lambda: True; G.stopped = lambda: False; V.role = lambda: None; E.backup = lambda: None; E.before = lambda sym="QQQ": dict(high=690., low=660., close=675.)
class Over(Exception): pass
END = base + D.timedelta(minutes=SRC[-1][0])
def sleep(s):
    clock[0] += D.timedelta(seconds=s)
    if clock[0] > END: raise Over
E.time = type("S", (), dict(sleep=staticmethod(sleep), time=staticmethod(lambda: clock[0].timestamp())))
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
        except Over: print("OVER")
    return o.getvalue()
DRAW = C.picture; C.picture = lambda p, *a, **q: open(p, "w").write(str(k()))
see = lambda: L.refuse(dict(tool_name="Read", tool_input=dict(file_path=os.path.join(L.PICTURES, R.read("looks")[-1]["picture"])), cwd=L.PROJECT), clock[0], "ai4")
L.PICTURES = REC + "/pictures"
def look(open_=True):
    o = said(C.look, "QQQ")
    if open_: see()
    return o
EYE = "%s, two peaks at nearly the same height and a rounder fall after the second one"
BASE = EYE
def say_(*a):
    """Tries the four places in the band; the program lets only true ones through."""
    a = list(a)
    for w in E.PLACES:
        try: E.name(*a[:-1], BASE % w); return
        except SystemExit as e:
            if "price isn't" not in str(e): raise
    raise SystemExit("no place fits")
hm = lambda: clock[0].strftime("%H:%M")
# ---- the picture first
o = look(False); ok("the look shows no number before the picture is opened", "Open it" in o and "VWAP" not in o)
ok("the numbers are refused until it is opened", "not opened the picture" in said(C.numbers)); see(); o = said(C.numbers); ok("then they come, with the turns", "VWAP" in o and "turns:" in o)
# ---- the eyes through the day: every wake is answered with a look
WAKES = []; named = {}
while True:
    o = said(E.on, "QQQ")
    if "OVER" in o: break
    why = R.read("wakes")[-1]["why"]; WAKES.append((hm(), why)); clock[0] += D.timedelta(seconds=20); look()
    t = E.turns("QQQ", C.day("QQQ")[0]).all
    if len(t) > 2 and why == "turn":
        s = 1 if t[-1][1] == "low" else -1; go = t[-2][2]; p = price("QQQ")
        dead = min(x * s for m, x in E.path(C.day("QQQ")[0]) if m >= t[-3][3]) * s
        said(E.noline, "QQQ", "no two highs make a line")
        o = said(lambda *a: say_(*a), "1" if s < 0 else "2", "QQQ", "up" if s > 0 else "down", str(round(go, 2)), str(round(dead, 2)), ".40", ".80", EYE)
        if "Go" in o: named[R.read("shapes")[-1]["n"]] = (hm(), s, go, dead)
    for x in E.owed("QQQ"):
        said(E.leave, str(x.r["n"]), "5", "the break did not hold at all"); said(E.leave, str(x.r["n"]), "6", "price is too far away now")
        if not E.answered(x.r["n"]): R.add("trades", what="in", shape=x.r["n"], entry="break", symbol="QQQ", side=x.r["side"])
print("   woken:", " ".join("%s %s" % x for x in WAKES)); print("   named:", named)
real = [x for x in E.turns("QQQ", M).all if x[0] >= 620]
gap = lambda x: min((((int(w[:2]) * 60 + int(w[3:])) - x[0]) for w, _ in WAKES if int(w[:2]) * 60 + int(w[3:]) >= x[0] - 1), default=99)
print("   turns, and minutes until awake:", [(E.clock(x[0]), x[1], round(x[2], 2), gap(x)) for x in real])
ok("awake within four minutes of every turn", all(gap(x) <= 4 for x in real)); ok("never more than ten minutes without waking", all(b - a <= 11 for a, b in zip([int(w[:2]) * 60 + int(w[3:]) for w, _ in WAKES], [int(w[:2]) * 60 + int(w[3:]) for w, _ in WAKES][1:])))
ok("woken at the go price of something it had named", any(w == "go" for _, w in WAKES)); ok("a W and an M were named while they grew", {x[1] for x in named.values()} == {1, -1})
if len(sys.argv) > 1: C.picture = DRAW; clock[0] = END - D.timedelta(minutes=5 if os.environ.get("AI4_DAY") else 25); said(C.look, "QQQ"); shutil.copy(REC + "/pictures/" + R.read("looks")[-1]["picture"], sys.argv[1])
# ---- the rules
for f in ("shapes", "passes", "trades", "wakes", "looks", "lines", "waits"): 
    if os.path.exists(REC + "/%s.jsonl" % f): os.remove(REC + "/%s.jsonl" % f)
def day2(cs):
    global M; M = [((base + D.timedelta(minutes=i)).astimezone(D.timezone.utc).replace(tzinfo=None).isoformat(), *b, 1000) for i, b in enumerate(cs)]
flat_ = [(100., 100.05, 99.95, 100.), (100., 100.05, 99.95, 100.02)] * 30; day2(flat_ + [(100, 100.5, 100, 100.5), (100.5, 100.9, 100.4, 100.9)] + [(100.9, 101, 100.8, 100.9)] * 30); clock[0] = base + D.timedelta(minutes=55); END = base + D.timedelta(minutes=89)
say = lambda *a: said(say_, *a, ".40", ".80", EYE)
look(False); ok("naming without the opened picture: refused", "not opened" in say("5", "QQQ", "up", "100.40", "99.50")); see()
ok("no line and no word about it: refused", "which line" in say("5", "QQQ", "up", "100.40", "99.50")); said(E.noline, "QQQ", "it only goes sideways so far")
ok("no word about the band: refused", "where does price stand" in said(E.name, "5", "QQQ", "up", "100.40", "99.50", ".40", ".80", "two peaks at nearly the same height and a rounder fall"))
ok("a place in the band that isn't true: refused", "isn't above the band" in said(E.name, "5", "QQQ", "up", "100.40", "99.50", ".40", ".80", BASE % "above the band"))
ok("an M that goes up: refused", "An M goes down" in say("1", "QQQ", "up", "100.40", "99.50")); ok("an M that isn't on the chart: refused", "not at a turn" in say("1", "QQQ", "down", "99.50", "100.40"))
T_ = lambda sh: E.grown("QQQ", W_, 1, 100.12, 100., 100.05, sh)
def small_(cs): return [((base + D.timedelta(minutes=i)).astimezone(D.timezone.utc).replace(tzinfo=None).isoformat(), *b, 1000) for i, b in enumerate(cs)]
W_ = small_([(100.3, 100.3, 100.2, 100.2), (100.2, 100.2, 100., 100.), (100., 100.12, 100., 100.12), (100.12, 100.12, 100.01, 100.01), (100.01, 100.05, 100.01, 100.05)])
ok("a small W: not in the big book, but in the small one", bool(T_(1)) and T_(E.SMALL) is None); ok("a small W with a wrong go price: in neither", bool(E.grown("QQQ", W_, 1, 100.25, 100., 100.05, E.SMALL)))
W_ = small_([(100.3, 100.3, 100.2, 100.2), (100.2, 100.2, 100., 100.), (100., 100.06, 100., 100.06), (100.06, 100.06, 100.01, 100.01)])
ok("noise is no small W either", bool(E.grown("QQQ", W_, 1, 100.06, 100., 100.03, E.SMALL)))
ok("a go price that is behind us: refused", "before the move" in say("5", "QQQ", "up", "99.80", "99.50")); ok("a setup that isn't on the list: refused", "number of a setup" in say("7", "QQQ", "up", "100.40", "99.50"))
no = lambda x: (_ for _ in ()).throw(SystemExit("REFUSED: " + x)); fit = lambda side, stop: said(lambda: print(E.fit("QQQ", side, no, price("QQQ"), stop)[1]))
ok("a trade with nothing named: refused", "named beforehand" in fit("up", .5)); ok("a true one is saved", "number 1" in say("5", "QQQ", "up", "100.40", "99.50"))
A_ = R.read("shapes")[-1]["ahead"]; ok("the program looks for the nearest place in front, or says there is none", "enough" in A_ and "fault" not in A_)
ok("the place I aim at: behind the go price refused, else saved, once", "behind" in said(E.aim, "1", "100.10", "the high of the morning") and "saved" in said(E.aim, "1", "101.90", "the high of the morning") and "once" in said(E.aim, "1", "none", "no place above it"))
ok("the other way: refused", "named beforehand" in fit("down", .5)); ok("in early with the stop at the dead price: allowed", fit("up", .5).strip() == "early"); ok("in early with another stop: refused", "dead price" in fit("up", .4))
ok("a pass before it breaks: refused", "not waiting" in said(E.leave, "1", "5", "I would rather wait for more"))
def until(word):
    """Looks again at every other wake, as AI4 has to, until the one with this word comes."""
    for _ in range(9):
        o = said(E.on, "QQQ")
        if word in o or "OVER" in o: return word in o
        look()
ok("the eyes wake at the go price", until("reached its go price") and price("QQQ") >= 100.4)
look(); ok("nothing new can be named before the answer", "no answer yet" in say("5", "QQQ", "up", "101.90", "99.50")); ok("at the break: allowed, as a break", fit("up", .4).strip() == "break")
ok("a rule that isn't in the way: refused", "not in the way" in said(E.leave, "1", "1", "it is too late in the day")); ok("\"I decided not to\": refused", "no answer" in said(E.leave, "1", "9", "I decided not to do it"))
clock[0] += D.timedelta(minutes=2); ok("run more than half of the way: too late to go in", "Too late" in fit("up", .4)); ok("  and that rule is true now", "saved" in said(E.leave, "1", "6", "it ran away from me quickly")); ok("  answered: no trade on it any more", "named beforehand" in fit("up", .4))
ok("a quiet chart: awake after ten minutes", until("10 minutes without a look")); look(); ok("\"nothing\" is an answer", "saved" in said(E.nothing, "a close outside of this narrow range, up or down, then I look again"))
HELD[1] = dict(symbol="QQQ", side="up", qty=1); ok("with a trade open the eyes stay on, and also at two prices of mine", "WAKE UP" in said(E.on, "QQQ", "100.85", "102")); look(); HELD.clear()
keep = (M, clock[0], END); day2(flat_ + [(100, 100.5, 100, 100.5)] * 9); clock[0] = base + D.timedelta(minutes=55)
def goes(side):
    global END
    for x in ("shapes", "passes", "wakes", "looks"): os.path.exists(REC + "/%s.jsonl" % x) and os.remove(REC + "/%s.jsonl" % x)
    clock[0], END = base + D.timedelta(minutes=55), base + D.timedelta(minutes=68); HELD[1] = dict(symbol="QQQ", side=side, qty=1); look(); say("5", "QQQ", "up", "100.40", "99.50")
    for _ in range(5):
        o = said(E.on, "QQQ")
        if "go price" in o: return o
        look()
    return o
ok("the go price while a trade stands the other way: told that it may turn round", "Two full answers" in goes("down")); ok("  a trade the same way: not", (o := goes("up")) and "go price" in o and "Two full" not in o)
def gap_(go, dead, side="up"):
    """The price passes between my look and the moment the eyes go on: what do they say, and what the second time without a new look?"""
    for x in ("shapes", "passes", "wakes", "looks"): os.path.exists(REC + "/%s.jsonl" % x) and os.remove(REC + "/%s.jsonl" % x)
    HELD.clear(); clock[0] = base + D.timedelta(minutes=55); look(); say("5", "QQQ", side, go, dead); clock[0] += D.timedelta(minutes=8); t0 = clock[0]
    one = said(E.on, "QQQ"); t1 = clock[0]; return one, (t1 - t0).total_seconds(), said(E.on, "QQQ")
END = base + D.timedelta(minutes=89); one, secs, two = gap_("100.40", "99.50"); ok("a go price passed before the eyes went on: woken at once", "reached its go price" in one and secs <= 15); ok("  with the time it happened and the price now", "It happened at 10:3" in one and "Price now: 10" in one); ok("  but only once per look", "reached its go price" not in two)
one, secs, _ = gap_("99.50", "100.40", "down"); ok("a plan that died before the eyes went on: woken at once", "is dead" in one and secs <= 15)
keep_p = G.last_price; G.last_price = lambda s: 100.2      # the questions never meet the tip of the candle
for x in ("shapes", "passes", "wakes", "looks"): os.path.exists(REC + "/%s.jsonl" % x) and os.remove(REC + "/%s.jsonl" % x)
clock[0] = base + D.timedelta(minutes=59); look(); say("5", "QQQ", "up", "100.40", "99.50"); o = said(E.on, "QQQ"); G.last_price = keep_p
ok("a go price touched between two questions: woken once the minute has ended", "reached its go price" in o and 60 <= k() <= 62)
one, secs, _ = gap_("101.90", "99.50"); ok("nothing happened in between: no wake at once", secs > 15)
HELD.clear(); M, clock[0], END = keep
for x in ("shapes", "passes", "wakes", "looks"): os.path.exists(REC + "/%s.jsonl" % x) and os.remove(REC + "/%s.jsonl" % x)
# ---- lines
def tri(lows): return [(p + .05, p + .12, p, p + .08) for p in lows]
five = [100, 99.5, 99, 99.4, 99.9, 100.3, 100.6, 100.4, 100.1, 100.5, 101, 101.4, 101.6, 101.8]; day2([c for p in five for c in tri([p] * 5)] + [c for p in (99, 98.9, 98.8, 98.7) for c in tri([p] * 5)]); clock[0] = base + D.timedelta(minutes=70); END = base + D.timedelta(minutes=89); look()
ln = lambda *a: said(E.line, "QQQ", *a); o = ln("rising", "09:40", "10:10"); LN = len(R.read("lines")) - 1; ok("a rising line through two turn lows: saved", "rising, through" in o); ok("two points that are no turns: refused", "no turn" in ln("rising", "10:00", "10:30")); ok("a line across the candles or too near: refused", "REFUSED" in ln("falling", "09:30", "09:55"))
ok("support through two lows that are not at one height: refused", "same height" in ln("support", "09:40", "10:10")); ok("\"there is no line\" is an answer", "saved" in said(E.noline, "QQQ", "no two highs make a falling line"))
keep = clock[0]; HELD.clear(); w = len(R.read("wakes")); until("OVER"); ok("without a plan my line wakes nobody", not any(x["why"] == "line" for x in R.read("wakes")[w:])); clock[0] = keep
os.remove(REC + "/looks.jsonl"); os.remove(REC + "/wakes.jsonl"); look(); HELD[1] = dict(symbol="QQQ", side="up", qty=1)
ok("a close beyond my line wakes me", until("beyond my line %d" % R.read("lines")[LN]["n"])); ok("  and it is gone from the next picture", not E.lines("QQQ", C.day("QQQ")[0]))
HELD.clear()
# ---- the alarm
real_hold = os.path.join(os.path.dirname(R.hold("x").name), "eyes"); clock[0] = base + D.timedelta(minutes=60); os.utime(real_hold, (clock[0].timestamp(),) * 2)
keep_ = R.read; R.read = lambda n: {"ends": [dict(shape=k, won=2. if k % 2 else -1.) for k in range(1, 21)], "passes": [dict(shape=k, rule=8 if k < 21 else 3, why="it is the same slide as before") for k in range(1, 22)]}.get(n) or keep_(n)
o_ = said(E.same_bet); ok("passed as the same bet: counted, and the mark written before is read out", "20 that reached" in o_ and "+0.50" in o_ and "the owner decides" in o_); R.read = keep_
ok("nobody watches: the alarm rings after four minutes", "eyes have been shut" in said(E.alarm) and 63 <= k() <= 66); ok("  it is in the record", R.read("wakes")[-1]["why"] == "nobody")
look()
R.add("markets", kind="down"); ok("a plan against its own reading without a reason: refused", "I read the market as down and this plan goes up" in say("5", "QQQ", "up", "100.40", "99.50"))
BASE = EYE + ". Against my reading: the low held three times and the last push down had no volume at all"; ok("  with a reason it comes past that point", "I read the market" not in say("5", "QQQ", "up", "100.40", "99.50")); BASE = EYE
R.add("markets", kind="choppy"); ok("  and a choppy market forbids no side", "I read the market" not in say("5", "QQQ", "up", "100.40", "99.50"))
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
