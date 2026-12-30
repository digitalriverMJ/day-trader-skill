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
words = []; GET, O.check.get = O.check.get, lambda **k: []
clock[0] -= D.timedelta(minutes=18)                  # 09:43: the list is checked before the first order can go out
for i in range(11):
    o = said(O.push, "clock"); words.append(O.mine("pushed")[-1]["word"]); again = said(O.push, "clock"); clock[0] += D.timedelta(minutes=30)
    if i == 0: ok("one question each half hour, not two", "Send exactly" in o and "had its question" in again)
clock[0] += D.timedelta(minutes=18); O.check.get = GET; fixed, tried_ = [w for w in words if w.isupper()], [w for w in words if w.islower()]; ok("a day: the check of the list at 09:42 and 11:31, then fixed ones and things to try by turns, none twice", words[0] == words[4] == "setup" and set(fixed) <= {w for w, _ in O.PUSH} and len(set(fixed)) == len(fixed) and len(set(tried_) - {"setup"}) == len(tried_) - 2 and all(a.isupper() != b.isupper() for a, b in zip(words[5:], words[6:])))
ok("no direction, no trade and no number in any question", not any(O.VIEW.search(t.replace("the band", "")) or any(ch.isdigit() for ch in t) for t in [x for _, x in O.PUSH] + [O.AFTER, O.UNSEEN]))
LEFT[0] = 30; ok("not in the last 30 minutes", "NOT NOW" in said(O.push, "clock")); LEFT[0] = None; ok("not when the market is shut", "NOT NOW" in said(O.push, "clock")); LEFT[0] = 300
clock[0] = D.datetime(2027, 3, 3, 12, 0, tzinfo=G.NY)
def look(seen=True):
    n = "p%d.png" % clock[0].timestamp(); open(REC + "/pictures/" + n, "w").write("x"); R.add("looks", symbol="QQQ", picture=n, price=1., fingerprint="x")
    if seen: R.add("views", picture=n)
look(); clock[0] += D.timedelta(minutes=5); ok("the last look is fresh and opened: no extra question", "REFUSED" in said(O.push, "picture"))
clock[0] += D.timedelta(minutes=11); ok("no look for 15 minutes: the extra question goes", "Send exactly" in said(O.push, "picture"))
look(False); ok("a look a moment old is not a fault yet", "REFUSED" in said(O.push, "picture")); clock[0] += D.timedelta(minutes=3); ok("a picture that stays shut: it goes", "Send exactly" in said(O.push, "picture"))
keep_h = O.hanging; O.hanging = lambda: True; keep_t = clock[0]
look(); clock[0] += D.timedelta(minutes=1); ok("a plan without an answer a minute after the look: not yet", "REFUSED" in said(O.push, "picture"))
clock[0] += D.timedelta(minutes=3); ok("a plan without an answer, minutes later: its own question goes", O.HANGING in said(O.push, "picture")); O.hanging = keep_h
ok("  and that question says nothing about side, price or trade", not O.SIDES.search(O.HANGING))
ok("no plan at all: nothing hangs", O.hanging() is False)
run_, O.gate.running = O.gate.running, lambda: {1: 1}; keep_c = clock[0]; clock[0] += D.timedelta(minutes=7)
ok("no trade and no plan: not while a trade is open", "REFUSED: there is an open trade" in said(O.push, "empty")); O.gate.running = lambda: {}
ok("  with neither it goes at once", O.EMPTY in said(O.push, "empty")); clock[0] += D.timedelta(minutes=2); ok("  no second one while AI4 still works on the first", "still works" in said(O.push, "empty"))
R.add("waits", why="x"); clock[0] += D.timedelta(minutes=1); ok("  AI4 has answered and still has none: again after two minutes", O.EMPTY in said(O.push, "empty"))
clock[0] += D.timedelta(minutes=6); ok("  no answer for six minutes: again", O.EMPTY in said(O.push, "empty"))
ok("  it names no side and has no number", not O.SIDES.search(O.EMPTY) and not any(c.isdigit() for c in O.EMPTY)); O.gate.running = run_; clock[0] = keep_c
e_, h_, r0 = O.empty, O.hanging, O.gate.running; O.empty = lambda: False; O.hanging = lambda: False; keep_c = clock[0]; clock[0] = D.datetime(2027, 3, 10, 12, 0, tzinfo=G.NY)
import eyes as Y_; look(); ok("the bell: a fresh look, a plan that waits: silent", O.rings() is None)
O.empty = lambda: True; clock[0] += D.timedelta(minutes=7); ok("  no trade and no plan: it rings and names the message", "push empty" in O.rings()[1])
said(O.push, "empty"); ok("  just asked: silent", O.rings() is None); clock[0] += D.timedelta(minutes=1); R.add("waits", why="x"); clock[0] += D.timedelta(minutes=1); ok("  answered, still none, two minutes on: again", "push empty" in O.rings()[1])
O.empty = lambda: False; clock[0] += D.timedelta(minutes=13); ok("  no look for twelve minutes: it rings", "no look" in O.rings()[0])
look(); R.add("passes", shape=9, rule=3, why="x"); ok("  left once by a rule: silent", O.rings() is None); R.add("passes", shape=9, rule=3, why="x"); ok("  twice by the same rule: rings once, not again", (lambda x: "by the same rule" in x and Y_.RULES[3] in x)(O.rings()[0]) and O.rings() is None)
R.add("passes", shape=9, rule=99, why="x"); R.add("passes", shape=9, rule=99, why="x")
try: O.rings(); ok("  a rule without a name: no sentence without it", False)
except ValueError: ok("  a rule without a name: no sentence without it", True)
keep_s, Y_.SINCE = Y_.SINCE, D.date(2027, 1, 1); clock[0] = D.datetime(2027, 3, 11, 9, 59, tzinfo=G.NY); ok("the set-up alarm: silent at 09:59", Y_.unfinished() is None)
clock[0] = D.datetime(2027, 3, 11, 10, 0, tzinfo=G.NY); first_ = G.now(); ok("  rings at 10:00 and names every open item", all(k in (Y_.unfinished() or "") for k in Y_.ITEMS))
clock[0] += D.timedelta(minutes=5); ok("  silent at 10:05", Y_.unfinished(first_, 1) is None); clock[0] += D.timedelta(minutes=5); ok("  rings again at 10:10", "still open" in (Y_.unfinished(first_, 1) or ""))
ok("  after three without an answer: the day does not start", "THE DAY DOES NOT START" in Y_.unfinished(first_, 3)); keep_m, Y_.missing = Y_.missing, lambda: []; ok("  list answered: silent", Y_.unfinished() is None); Y_.missing, Y_.SINCE = keep_m, keep_s
O.empty, O.hanging, O.gate.running = e_, h_, r0; clock[0] = keep_c
ok("a new version goes through the manager", "git pull" in said(O.push, "new"))
ok("three a day, not four", "3 extra" in said(O.push, "picture")); FAULT.append("x is broken"); ok("a broken record is named", "x is broken" in said(O.used)); FAULT.clear()
o = said(O.used); ok("lessons that lie idle stand there as NOT USED", o.count("NOT USED") >= 6 and "2 of 3" in o)
R.add("lines", kind="falling", symbol="QQQ"); R.add("shapes", kind=1, symbol="QQQ", side="down", go=600., dead=602., take=.6, eye="two peaks at the upper band"); o = said(O.used); ok("and no more once they are used", all("NOT USED" not in x for x in o.splitlines() if "lines" in x or "Ms and Ws" in x or "the band" in x))
R.add("passes", shape=1, rule=4, why="x"); o = said(O.used); ok("left once by a rule: no alarm yet", "LEFT TWICE BY THE SAME RULE" in o and "2 times" not in o)
R.add("passes", shape=1, rule=4, why="x"); o = said(O.used); ok("left twice by the same rule: the alarm names it", "rule 4, 2 times. Tell the consultant this minute" in o)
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
O.check.get = lambda **k: []; O.evidence_ = O.evidence; O.evidence = lambda: {w: 1 for w, _ in O.TRIED} | {"averages": 0}
clock[0] = D.datetime(2027, 3, 4, 12, 1, tzinfo=G.NY); ok("no answer before a question", "first a question" in said(O.back, "I like how you looked at it and I miss the slow average, what do you think?"))
o = said(O.push, "clock"); ok("on the full hour: have you tried this, what was used least first", "Have you tried this? Have you watched the fast" in o and "how you would know" in o)
ok("one question each half hour, not two", "has had its question" in said(O.push, "clock"))
ok("the manager says what it thinks and asks on", "What I think" in said(O.back, "I like how you looked at the picture and I miss the slow average in it, what did it do?"))
ok("never a side, a price, an order or the open trade", all("REFUSED" in said(O.back, "I looked at the picture for a while and I think that " + x + ", what do you think?") for x in ("you sell here", "price goes to 671", "you should do it", "your open trade is fine")))
said(O.back, "I see that differently, the last push looked weaker to me than you say, where do you see it?"); ok("two answers, then a new question", "first a question" in said(O.back, "I see that differently, the last push looked weaker to me than you say, where is it?"))
at = lambda k: dict(t=(clock[0] + D.timedelta(minutes=k)).isoformat()); ok("whose idea: within fifteen minutes after it, mine; later its own", O.led(at(5), O.mine("pushed")) and not O.led(at(16), O.mine("pushed")))
clock[0] += D.timedelta(minutes=30); ok("on the half hour one of the five fixed ones", "Have you tried" not in said(O.push, "clock")); clock[0] += D.timedelta(minutes=30); ok("the next hour asks about something else", "Have you watched the fast" not in said(O.push, "clock") and O.mine("pushed")[-1]["kind"] == "tried")
ok("the questions give no side and no number", not any(O.SIDES.search(t) or any(c.isdigit() for c in t) for _, t in O.TRIED)); ok("what AI4 used is counted", set(O.evidence_()) == {w for w, _ in O.TRIED})
import lock as L; last = [r["message"] for r in O.mine("pushed")][-4:]; ok("the lock lets the questions and the answers through, and nothing of yesterday", all(L.unsaid(x, True) is None for x in last) and L.unsaid(m, True) is not None)
ok("the lock lets exactly that message through, and no other", L.unsaid(O.mine("pushed")[-1]["message"], True) is None and L.unsaid(O.mine("pushed")[-1]["message"] + " Go!", True))
ok("the lesson on shapes waits for the close", "NOT NOW" in said(O.shapes, "1")); LEFT[0] = None; O.keep("checked", day="x", faults=[], again=[]); o = [said(O.shapes, str(i)) for i in range(1, 12)]
ok("then its ten questions, one by one", all("Send exactly" in x for x in o[:10]) and "REFUSED" in o[10]); ok("none of them says M or W, awake or missed", not any(w in " ".join(O.LESSON).lower().split() for w in ("m", "w", "awake", "missed", "asleep")))
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
