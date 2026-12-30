"""The question loop: its trial, its rounds, what it refuses, its marks, its counts. A made-up day, no network."""
import contextlib, datetime as D, io, os, shutil, sys, tempfile
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC); sys.path[:0] = ["ai4", "trader-desk"]
import save as V; V.role = lambda: "manager"
import coach as O, record as R, gate as G, check as K, quiz as Q, loop as P, lesson as N, facts as F, eyes as Y, chart as C, lock as L
R.FOLDER = REC; MINE = tempfile.mkdtemp(); bad = []
@contextlib.contextmanager
def own():
    old, R.FOLDER = R.FOLDER, MINE
    try: yield
    finally: R.FOLDER = old
Q.own = own; K.get = lambda broker=True: []
def ok(name, x): print("%-92s %s" % (name, "ok" if x else "WRONG")); bad.extend([] if x else [name])
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
clock = [D.datetime(2027, 3, 2, 16, 30, tzinfo=G.NY)]; RD = D.datetime; LEFT = [None]
class T(RD):
    @classmethod
    def now(cls, tz=None): return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)
class Mod:
    def __getattr__(self, k): return T if k == "datetime" else getattr(D, k)
R.D = Mod(); G.now = lambda: clock[0].astimezone(D.timezone.utc); G.minutes_left = lambda: LEFT[0]
def go(m): clock[0] += D.timedelta(minutes=m)
TURNS = [(0, "high", 677.9, 0), (0, "low", 673., 0), (0, "high", 675.5, 0), (0, "low", 670.5, 0)]
class Tt: all = TURNS
M = [((D.datetime(2027, 3, 3, 9, 30, tzinfo=G.NY) + D.timedelta(minutes=i)).astimezone(D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+00:00'), 676 - i * .02, 676.01 - i * .02, 675.9 - i * .02, 675.98 - i * .02, 1000) for i in range(390)]
C.day = lambda s="QQQ", now=None: ([b for b in M if C.local(b) <= clock[0]], None); Y.turns = lambda s, m: Tt
F.checked = lambda t, w, world=None: dict(facts=[], opinions=1); F.World = lambda *a: None; F.read = lambda t, w=None, s=None: []
WORD = ["trend"]
def text(nxt="shape 1, the break of the floor, none up, because nothing holds yet", push="the band is what I had not looked at", way="down"):
    return "Round. LAST PLAN: right by luck. DONE: a new ceiling through the last peaks. CHARTS: 5m: %s, %s, both highs and lows step that way. 3m: my plan rests on a box and it is there. 1m: not yet. INDICATORS: VWAP is far above, it makes me wait. LEARNED: lesson 9, this time the box is longer. NEXT: %s. PUSH: %s" % (way, WORD[0], nxt, push)
def answer(**k): return said(N.write, "answer", text(**k))
ok("a round has all its parts, an answer without the word is no round", list(P.parts(text())) == list(P.LABELS) and P.parts("Just an answer to a question") is None)
ok("the lock lets the answer through as one plain command", L.command('python3 ai4/lesson.py answer "%s"' % text()) == ("lesson.py", "answer"))
ok("before the check of the evening nothing goes", "check first" in said(O.push, "clock")); O.keep("checked", day="x", faults=[], again=[])
def trial(mins):
    for i in range(P.ROUNDS):
        o = said(O.push, "clock")
        if i == 0: ok("evening: the trial round goes first, and a second only after the answer", "Trial round 1 of 6" in o and "no answer" in said(O.push, "clock"))
        go(mins); answer(nxt="none, I wait for the box to end"); go(1)
trial(4); ok("four minutes a round: it doesn't go live", "does NOT go live" in said(O.push, "clock") and not P.on(O.mine("pushed"), R.read("lessons")))
LEFT[0] = 300; clock[0] = D.datetime(2027, 3, 3, 10, 31, tzinfo=G.NY); O.evidence = lambda: {w: 1 for w in P.USED} | {"band": 0}
ok("then the day keeps the questions it had", "Round." not in said(O.push, "clock") and O.mine("pushed")[-1]["kind"] == "clock")
ok("the heaviest question is measured apart", P.heavy(O.mine("pushed"), R.read("lessons")) == "4.0 minutes in the middle of 1"); P.TRIAL = 2; LEFT[0] = None; clock[0] = D.datetime(2027, 3, 3, 16, 30, tzinfo=G.NY); O.keep("checked", day="y", faults=[], again=[]); trial(2)
E_ = [said(O.push, "clock") for _ in range(5)]; ok("a second trial at two minutes passes", "It goes live" in E_[0] and P.on(O.mine("pushed"), R.read("lessons")))
ok("three evening questions, then always the same last one, then none", all("Evening question" in x for x in E_[:4]) and P.LAST[1] in E_[3] and "had its questions" in E_[4])
LEFT[0] = 300; clock[0] = D.datetime(2027, 3, 4, 10, 31, tzinfo=G.NY); M[:] = [(b[0].replace('-03T', '-04T'), *b[1:]) for b in M]
def shape(n_side="down", go_=674., dead=676., eye="the floor of the box", ahead=None): return R.add("shapes", kind=3, symbol="QQQ", side=n_side, go=go_, dead=dead, stop=.4, take=.8, eye=eye, ahead=ahead, look=1)
one = shape(); o = said(O.push, "clock"); ok("the day: the round, with what the record knows already", "Round. LAST PLAN: Your last plan, shape 1, is " in o and "used least today, by your record: the band" in o and "PUSH: " in o)
ok("the lock lets the manager send exactly that", L.unsaid(O.mine("pushed")[-1]["message"], True) is None and L.unsaid(O.mine("pushed")[-1]["message"] + " Sell!", True))
ok("no view before the answer is in the record", "isn't in the record yet" in said(O.back, "I like the way you used the picture here, but which candle shows you that?"))
ok("a part that is missing is named", "missing: PUSH" in said(N.write, "answer", text().split(" PUSH:")[0])); ok("all three charts, or it is refused", "needs all three" in said(N.write, "answer", text().replace("3m:", "then")))
ok("trend, tired or no trend must stand there", "tired or no trend" in said(N.write, "answer", text().replace("trend,", "falling,"))); ok("the next plan has its number, or none", "names my plan" in answer(nxt="something below"))
ok("a way without a plan needs a reason, and the question says which", "for the way up" in answer(nxt="shape 1, the break") and "no plan is open for the way up" in O.mine("pushed")[-1]["message"])
go(2); ok("a trend that the turns show is saved without a mark", "does not show" not in answer() and R.read("lessons")[-1]["trend"]["fits"])
two = shape("up", 676.5, 673., "the way back"); R.add("aims", shape=1, price=664., enough=True)
o = said(O.back, "I like the way you used the picture here, but which candle shows you that?"); m = O.mine("pushed")[-1]
ok("the better prepared plan is marked, by the program, and the choice stays AI4's", m.get("best") == 1 and "is yours" in o and "shape 2 lacks" in o.lower())
ok("one follow-up after a round", "first a question" in said(O.back, "I like the way you used the picture here, but what speaks against it?"))
ok("with the same marks it says nothing", P.best([(1, (1, 0, 1, 0, 0)), (2, (1, 1, 0, 0, 0))]) == (None, "") and P.best([(1, (1, 1, 1, 1, 1))]) == (None, ""))
ok("no second round in the half hour when nothing is new", "had its question" in said(O.push, "clock")); go(5); R.add("lines", kind="falling", symbol="QQQ"); ok("a new line within 15 minutes: still not", "had its question" in said(O.push, "clock"))
go(9); ok("a new line and 15 minutes: one more", "Round." in said(O.push, "clock")); go(1); WORD[0] = "tired"; o = answer(); ok("tired without the turns behind it is saved with that mark", "does not show \"tired\"" in o and not R.read("lessons")[-1]["trend"]["fits"])
clock[0] = D.datetime(2027, 3, 4, 13, 1, tzinfo=G.NY); ok("13:00 belongs to the market talk", "market talk" in said(O.push, "clock")); words = []
for h, mi in ((11, 1), (12, 1), (12, 31), (13, 31), (14, 1), (15, 1)): clock[0] = D.datetime(2027, 3, 4, h, mi, tzinfo=G.NY); said(O.push, "clock"); words.append(O.mine("pushed")[-1])
ok("the rest of the day: rounds, no push question twice", all(r["kind"] == "round" for r in words) and len({r["word"] for r in words}) == 6)
go(3); answer(nxt="none down, because it ran already, none up, because nothing holds"); R.add("trades", what="in", shape=1, symbol="QQQ", side="down", why="the 1m chart starts"); r = dict((a, (b, c)) for a, b, c in P.rows(O.on(O.mine("pushed")), O.on(R.read("lessons")), O.on(R.read("trades"))))
ok("counted: rounds, minutes, repeated words, the marked plan", "8 asked, 3 answered" in r["ROUNDS"][0] and not r["the same words twice in a row"][1] and "1 trades after it, 1 took" in r["THE MARKED PLAN"][0])
ok("the turns in words: down, then tired by a shorter leg", P.steps(TURNS)["down"] and P.steps(TURNS + [(0, "high", 673., 0), (0, "low", 670.4, 0)])["short_down"] and not P.steps(TURNS[:2])["down"])
old = lambda k, d, **x: dict(kind=k, t=(clock[0] + D.timedelta(days=d)).isoformat(), **x); Pp = [old("round", d, slot=1, word="blind") for d in (0, 7, 15)]; Aa = [dict(t=(clock[0] + D.timedelta(days=d, minutes=1)).isoformat(), new=dict(PUSH=0), round=dict(PUSH="nothing")) for d in (0, 7, 15)]
ok("two weeks without one new fact: the question goes; with one it stays", P.dull(Pp, Aa, (clock[0] + D.timedelta(days=15)).date()) == {"blind"} and not P.dull(Pp, Aa[:2] + [dict(Aa[2], new=dict(PUSH=1))], (clock[0] + D.timedelta(days=15)).date()))
LEFT[0] = None; clock[0] = D.datetime(2027, 3, 4, 16, 30, tzinfo=G.NY); o = said(P.score, M); ok("the words are scored half an hour later, beside any half hour", "50.6 percent" in o and len(R.read("trends")) >= 2 and "before 20" in o and len(R.read("trends")) == (said(P.score, M), len(R.read("trends")))[1])
ok("no question gives a side", not any(O.SIDES.search(x.replace("stop had", "")) for _, x in (*P.DAY, *P.CORE)) and not any(O.OPEN_ONE.search(x) for _, x in P.DAY[1:])); ok("a message fits, an answer fits into one command", all(len(P.message(w)) < 1900 for w, _ in P.DAY))
print("ALL OK" if not bad else "WRONG: %s" % bad); sys.exit(bool(bad))
