"""The manager's push: fixed words, fixed moments, never more than allowed, and the list of the lessons used."""
import contextlib, datetime as D, hashlib, io, os, shutil, sys, tempfile
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
import save as V; V.role = lambda: "manager"
import coach as O, record as R, gate as G, check as K, quiz as Q
R.FOLDER = REC; MINE = tempfile.mkdtemp(); bad = []
@contextlib.contextmanager
def own():
    old, R.FOLDER = R.FOLDER, MINE
    try: yield
    finally: R.FOLDER = old
Q.own = own; os.environ["AI4_RECORD"] = REC; FAULT = []; K.get = lambda broker=True: list(FAULT)
def ok(name, x): print("%-88s %s" % (name, "ok" if x else "WRONG")); bad.extend([] if x else [name])
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
clock = [D.datetime(2027, 3, 3, 10, 1, tzinfo=G.NY)]; RD = D.datetime
class T(RD):
    @classmethod
    def now(cls, tz=None): return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)
class Mod:
    def __getattr__(self, k): return T if k == "datetime" else getattr(D, k)
R.D = Mod(); G.now = lambda: clock[0].astimezone(D.timezone.utc); LEFT = [300]; G.minutes_left = lambda: LEFT[0]
words = []
for i in range(11):
    o = said(O.push, "clock"); words.append(O.mine("pushed")[-1]["word"]); again = said(O.push, "clock"); clock[0] += D.timedelta(minutes=30)
    if i == 0: ok("one question each half hour, not two", "Send exactly" in o and "had its question" in again)
ok("all five come in turn, twice a day", all(words.count(w) >= 2 for w, _ in O.PUSH) and [w for w in words[:5]] == [w for w in words[5:10]])
ok("no direction, no trade and no number in any question", not any(O.VIEW.search(t.replace("the band", "")) or any(ch.isdigit() for ch in t) for t in [x for _, x in O.PUSH] + [O.AFTER, O.UNSEEN]))
LEFT[0] = 30; ok("not in the last 30 minutes", "NOT NOW" in said(O.push, "clock")); LEFT[0] = None; ok("not when the market is shut", "NOT NOW" in said(O.push, "clock")); LEFT[0] = 300
clock[0] = D.datetime(2027, 3, 3, 12, 0, tzinfo=G.NY)
def look(seen=True):
    n = "p%d.png" % clock[0].timestamp(); open(REC + "/pictures/" + n, "w").write("x"); R.add("looks", symbol="QQQ", picture=n, price=1., fingerprint="x")
    if seen: R.add("views", picture=n)
look(); clock[0] += D.timedelta(minutes=5); ok("the last look is fresh and opened: no extra question", "REFUSED" in said(O.push, "picture"))
clock[0] += D.timedelta(minutes=11); ok("no look for 15 minutes: the extra question goes", "Send exactly" in said(O.push, "picture"))
look(False); ok("a look a moment old is not a fault yet", "REFUSED" in said(O.push, "picture")); clock[0] += D.timedelta(minutes=3); ok("a picture that stays shut: it goes", "Send exactly" in said(O.push, "picture"))
said(O.push, "picture"); ok("a new version goes through the manager", "git pull" in said(O.push, "new"))
ok("three a day, not four", "3 extra" in said(O.push, "picture")); FAULT.append("x is broken"); ok("a broken record is named", "x is broken" in said(O.used)); FAULT.clear()
o = said(O.used); ok("lessons that lie idle stand there as NOT USED", o.count("NOT USED") >= 6 and "1 of 2" in o)
R.add("lines", kind="falling", symbol="QQQ"); R.add("shapes", kind=1, symbol="QQQ", eye="two peaks at the upper band"); o = said(O.used); ok("and no more once they are used", all("NOT USED" not in x for x in o.splitlines() if "lines" in x or "Ms and Ws" in x or "the band" in x))
import eyes as Y, chart as C_, facts as F_
C_.fresh = Y.looked = lambda s: dict(n=1); F_.checked = lambda t, w, world=None: {}; WHY = "every push is given back at once and the averages lie flat, lesson nine helps, crossings fail"
clock[0] = D.datetime(2027, 3, 3, 13, 0, tzinfo=G.NY)
Y.holds = lambda k, s="QQQ": {"flat", "wide", "narrow", "vwap", "open"}
ok("a fact that isn't true is refused, and so is a type with one fact", "not true right now" in said(Y.market, "down", "vwap,turns", "1", WHY) and "two of its facts" in said(Y.market, "down", "vwap", "1", WHY))
SEE = "it swings both ways and no push holds at all"
ok("no side, price or trade in the manager's reading", all("REFUSED" in said(O.market, "choppy", "flat,wide", "11", x) for x in ("I would sell the next one when it comes back up", "price stands at 671 and that is the low of today")))
ok("nothing to agree on before both have read", "not an answer" in said(O.agree, "1"))
ok("the manager's own reading is saved first, then the questions go", "Send exactly" in said(O.market, "choppy", "flat,wide", "11", SEE) and O.mine("pushed")[-1]["why"] == SEE and SEE not in O.TALK)
ok("once an hour", "an hour" in said(O.market, "choppy", "flat,wide", "11", SEE)); clock[0] += D.timedelta(minutes=2)
ok("AI4 reads for itself: type, setups, reason", "saved" in said(Y.market, "sideways", "flat,narrow", "3,1", WHY) and "REFUSED" in said(Y.market, "wild", "flat,wide", "1", WHY) and "12 words" in said(Y.market, "up", "vwap,open", "1", "it goes up"))
ok("they differ: AI4 looks again and decides", "I read choppy, you read sideways" in said(O.agree, "1")); m = O.mine("pushed")[-1]["message"]; ok("one answer for each", "has its answer" in said(O.agree, "1"))
said(Y.market, "choppy", "flat,wide", "3", WHY); ok("and then: we both read choppy", "we both read choppy" in said(O.agree, "2"))
import lock as L; ok("the lock lets the talk through", L.unsaid(m, True) is None and L.unsaid(O.TALK, True) is None)
ok("the lock lets exactly that message through, and no other", L.unsaid(O.mine("pushed")[-1]["message"], True) is None and L.unsaid(O.mine("pushed")[-1]["message"] + " Go!", True))
ok("the lesson on shapes waits for the close", "NOT NOW" in said(O.shapes, "1")); LEFT[0] = None; O.keep("checked", day="x", faults=[], again=[]); o = [said(O.shapes, str(i)) for i in range(1, 12)]
ok("then its ten questions, one by one", all("Send exactly" in x for x in o[:10]) and "REFUSED" in o[10]); ok("none of them says M or W, awake or missed", not any(w in " ".join(O.LESSON).lower().split() for w in ("m", "w", "awake", "missed", "asleep")))
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
