"""The learning part, on a made-up record: calls, reviews, ideas, trades on trial, the coach, the quick questions, the mirror.
  AI4_PRICES=folder AI4_RECORD=folder python3 ai4/check/learn.py"""
import contextlib, datetime as D, io, json, os, random, shutil, sys
REC = os.environ["AI4_RECORD"]; W = os.path.dirname(REC)
if not os.path.basename(os.path.dirname(REC)).startswith("check"): sys.exit("AI4_RECORD must be check.../name: its parent folder is emptied")
shutil.rmtree(W, ignore_errors=True); os.makedirs(REC + "/pictures")
sys.path[:0] = ["ai4", "ai4/check", "trader-desk"]
import record as R, save as V, facts as F, calls as C, lesson as Q, gate as G, importlib.util as U
import chart as CH
V.role = lambda: "ai4"; V.PRIVATE = W + "/private"
sp = U.spec_from_file_location("tests", "ai4/tests.py"); T = U.module_from_spec(sp); sys.modules["tests"] = T; sp.loader.exec_module(T)
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue().strip()
bad = []
def ok(n, x):
    print("%-72s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
clock = [D.datetime(2026, 12, 30, 16, 0, tzinfo=D.timezone.utc)]
class Now(D.datetime):
    @classmethod
    def now(c, tz=None): return clock[0].astimezone(tz) if tz else clock[0].replace(tzinfo=None)
FAKE = type("M", (), dict(datetime=Now, timezone=D.timezone, timedelta=D.timedelta, date=D.date))
import quiz as K, mirror as M
for m in (R, F, C, Q, T, K): m.D = FAKE
CH.D = FAKE
G.now = lambda: clock[0]; left = [240]; G.minutes_left = lambda: left[0]
# real candles stand in for the live ones: one day of the price file, moved to the made-up date
day = T.days(T.PRACTICE[-2:-1])[40]
def cand(sym, date):
    t = D.datetime.fromisoformat(date + "T14:30"); return {m: ((t + D.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M"),) + tuple(b) for m, b in enumerate(day[1])}
class World(F.World):
    def candles(s, sym, date): return cand(sym, date)
F.World = World
def look():
    m = int((clock[0] - D.datetime(2026, 12, 30, 14, 30, tzinfo=D.timezone.utc)).total_seconds() // 60) % 1440
    B = [b for k, b in cand("QQQ", clock[0].date().isoformat()).items() if k <= m]; P = F.panel("QQQ", B)
    open(REC + "/pictures/a.png", "wb").write(b"p"); R.add("looks", symbol="QQQ", price=B[-1][4], picture="a.png", fingerprint="148de9c5a7a44d19e56cd9ae1a554bf67847afb0c58f6e12fa29ac7ddfca9940", facts=P[0], hour=P[1]); R.add("views", picture="a.png"); return P[0]
CALL = lambda *a: said(C.call, *(a or ("QQQ", "up", ".2", "70", "1,3", "7", "slow day", "it holds near the high and sellers get no follow through at all")))
P = look(); print("\n".join("   %d  %s" % x for x in enumerate(P, 1)))
ok("a call: how sure 95 refused", "REFUSED" in CALL("QQQ", "up", ".2", "95", "1", "7", "slow day", "a b c d e f g h i"))
ok("a call: the fact against is one that it uses: refused", "REFUSED" in CALL("QQQ", "up", ".2", "70", "1,7", "7", "slow day", "a b c d e f g h i"))
ok("a call: a fact number that isn't there: refused", "REFUSED" in CALL("QQQ", "up", ".2", "70", "1,40", "7", "slow day", "a b c d e f g h i"))
ok("a good call is saved with its facts", "call 1 saved" in CALL() and R.read("calls")[0]["against"] == 7)
hi = max(cand("QQQ", "2026-12-30").items(), key=lambda x: x[1][2] if x[0] <= 90 else 0); H = "%.2f" % hi[1][2]
clock[0] += D.timedelta(minutes=70); look(); near = "%.2f" % (hi[1][2] * 1.0006)
o = CALL("QQQ", "up", ".2", "70", "1", "7", "slow day", "[high so far | 11:00 | %s] I like how it holds up there" % near)
ok("a number slightly wrong in a call: refused, counted, trading goes on", "not right" in o and "misread" not in o and len(R.read("calls")) == 1 and F.blocked() is None)
for _ in range(2): CALL("QQQ", "up", ".2", "70", "1", "7", "slow day", "[high so far | 11:00 | %s] I like how it holds up there" % near)
ok("three within an hour: no new trades, and it says so", "3 things" in (F.blocked() or "")); clock[0] += D.timedelta(minutes=61); ok("an hour later trades are open again by themselves", F.blocked() is None); clock[0] -= D.timedelta(minutes=61); shutil.copy(REC + "/wrong.jsonl", W + "/w"); os.remove(REC + "/wrong.jsonl")
o = said(Q.write, "note", "[price | 10:14 | 900.00] It bounced there and I sold with a nice gain")
ok("one thing that never happened: refused, exact words saved, the day goes on", "REFUSED" in o and F.blocked() is None and "900.00" in R.read("wrong")[0]["words"])
clock[0] += D.timedelta(days=1); ok("the next day it may trade again", F.blocked() is None); clock[0] -= D.timedelta(days=1); os.remove(REC + "/wrong.jsonl")
c0 = cand("QQQ", "2026-12-30")[60]; o = said(Q.write, "note", "I see a W, with its middle here: [close | 10:30 | %.2f] I like it" % c0[4])
ok("a true form with a view: the fact in the program's words, the rest opinion", "Read back" in o and "the CLOSE of the minute 10:30" in R.read("lessons")[-1]["facts"][0] and R.read("lessons")[-1]["opinions"] >= 1)
ok("a loose number: sent back, recorded, costs nothing", "(loose)" in said(Q.write, "note", "I like how it closed at 612.31 today") and R.read("wrong")[-1]["kind"] == "loose" and F.blocked() is None)
ok("a form filled in wrongly in a call: the call is refused, recorded, costs nothing", "(form)" in CALL("QQQ", "up", ".2", "70", "1", "7", "slow day", "[ema 9 | 10:30 | 612.00] I like how it holds up there") and len(R.read("calls")) == 1 and F.blocked() is None)
[said(Q.write, "note", "[trade 99 | won] and [close | 16:30 | 612.00] I liked that") for _ in range(3)]; ok("a trade or a time that doesn't exist, three times: refused, counted, costs nothing", F.tally()[-1][1]["missing"] == 6 and F.blocked() is None and not [r for r in R.read("lessons") if "99" in r.get("text", "")])
rs = F.Look(F.World()).value("rsi", 1, 60, cand("QQQ", "2026-12-30")); said(Q.write, "note", "[rsi | 1m | 10:30 | %d]" % (int(rs) - 0 if rs - int(rs) > .55 else int(rs) + 1)); ok("accepted but not exact: counted", F.tally()[-1][1]["off"] == 1 and F.blocked() is None)
V.role = lambda: "manager"; n0 = len(R.read("wrong")); import coach as O_; R.FOLDER = REC; said(O_.note, "it was 40 percent"); ok("the manager's own slip goes into its own record, not into AI4's", len(R.read("wrong")) == n0 and len(O_.mine("wrong")) == 1); V.role = lambda: "ai4"; os.remove(REC + "/wrong.jsonl")
# review
R.add("scores", call=1, result="wrong"); o = said(Q.pick); ok("the program picks the surest wrong call, with the fact against it", "call 1" in o and "against it: VWAP" in o)
ok("review: a call that wasn't picked is refused", "REFUSED" in said(Q.review, "7", "move", "60", "a b c d e f g h i j"))
ok("review: wrong label refused", "REFUSED" in said(Q.review, "1", "right", "60", "a b c d e f g h i j")); ok("review saved", "saved" in said(Q.review, "1", "against", "60", "the average line stood far below and I wrote it down but did not weigh it")); ok("only once", "REFUSED" in said(Q.review, "1", "against", "60", "a b c d e f g h i j"))
said(Q.learned, "when price is far above the average line I say sixty and not seventy")
# ideas
RULE = "def decide(b, p, y):\n    n = len(b)\n    if n == 30%s:\n        return {'side': 1 if b[-1][3] > b[0][0] else -1, 'stop': .5%s, 'take': 1.5} # my guess\n    return None\n"
def save(src, base="own", guess="it follows the first half hour because early buyers often come back later. New in it: it waits until the first half hour is over. From my manager: nothing"):
    p = W + "/ideas/i.py"; os.makedirs(W + "/ideas", exist_ok=True); open(p, "w").write(src); return said(T.idea, p, "early", guess, base)
ok("a rule with a number without a mark: refused with its line", "REFUSED: these lines" in save(RULE % ("", "")) and "3" in save(RULE % ("", "")))
G1 = "def decide(b, p, y):\n    if len(b) == 30:  # my guess\n        return {'side': 1 if b[-1][3] > b[0][0] else -1, 'stop': .5, 'take': 1.5}  # my guess\n    return None\n"
ok("a mark with a lesson that isn't there: refused", "REFUSED" in save(G1.replace("# my guess\n        ", "# lesson 99\n        ")))
ok("a number in a remark: refused", "REFUSED" in save(G1.replace("    return None", "    # won 70 of 90\n    return None")))
ok("a card that doesn't say what is new: refused", "New in it" in save(G1, guess="it follows the first half hour because early buyers often come back later"))
ok("only a word or two about what is new: refused", "New in it" in save(G1, guess="it follows the first half hour of the day. New in it: a number. From my manager: nothing"))
NORMAL, T.ORDERED = T.ORDERED, (None, 0)
ok("the idea is saved", "saved" in save(G1)); ok("a second one in the same week: refused", "no more new ideas this week" in save("def decide(b, p, y):\n    return None\n"))
real = R.read; T.ORDERED = (T.D.datetime.now(D.timezone.utc).isocalendar()[:2], NORMAL[1]); add, R.add = R.add, lambda book, room=None, **k: (room and room(R.read(book)), dict(n=0))[1]
for had, want in ((4, True), (5, False)):
    R.read = lambda name: [dict(r, name="z%d" % i, source="x%d" % i, code="x%d" % i) for i, r in enumerate(real("ideas") * had)] if name == "ideas" else real(name)
    ok("the week the owner ordered five: with %d saved, one more is %s" % (had, "taken" if want else "refused"), ("no more new ideas" not in save("def decide(b, p, y):\n    return None\n")) == want)
R.read, R.add, T.ORDERED = real, add, (None, 0)
T.verdicts = lambda: {}; ok("no test before the manager's check", "REFUSED: my manager checks" in said(T.go, 1, False)); T.verdicts = lambda: {1: (True, "x")}
# trial
sh = lambda n: G.shelf(n, "QQQ", lambda w: (_ for _ in ()).throw(SystemExit("REFUSED " + w)))
def shelf(n):
    try: return sh(n)
    except SystemExit as e: return str(e)
ok("own view and an untested idea: two books", (shelf(0), shelf(1)) == ("own", "trial"))
R.add("trades", what="in", idea=1, book="trial", side="up", symbol="QQQ", qty=1); R.add("ideas", name="b", source="x", code="z", guess="g", base="own")
ok("a second idea on trial at the same time: refused", "One at a time" in shelf(2))
for _ in range(19): R.add("trades", what="in", idea=1, book="trial", side="up", symbol="QQQ", qty=1)
ok("after 20 trades on trial: refused", "has had its 20" in shelf(1))
R.add("results", idea=1, kind="practice", passed=False, per_dollar=.8, days=300, trades=300, luck=.7, luck_against_them=.6, bar=.01)
ok("a failed idea can't be traded", "is dead" in shelf(1)); ok("and can't be tested again", "REFUSED" in said(T.go, 1, False)); clock[0] += D.timedelta(days=7)
o = save(G1.replace("30", "31")); ok("the same idea with another number: must say how it differs", "looks like dead idea 1" in o)
ok("with what is different it is saved", "saved" in save(G1.replace("30", "31"), "own unlike 1: it waits longer so that the first rush is over and only real buyers are left in"))
def say(w): sys.stdin = io.StringIO(json.dumps(dict(prompt=w))); return said(G.owner)
ok("approve an idea without a pass: not noted", "NOT noted" in say("approve 3")); R.add("results", idea=3, kind="practice", passed=True, per_dollar=1.4, trades=200); R.add("results", idea=3, kind="final", passed=True, means="no disaster")
ok("passed: it waits for the owner", T.stage(3, {}) == "owner decides"); say("start"); say("yes approve 3 please"); ok("a sentence is not a yes", T.stage(3, {}) == "owner decides")
say("Approve 3."); ok("approve 3: in use, and start still stands", T.stage(3, {}) == "in use" and shelf(3) == "tested" and [r["word"] for r in R.read("owner")] == ["start", "approve"])
World.now = lambda s: ("2027-01-06", 45, 29); clock[0] = D.datetime(2027, 1, 6, 15, 15, tzinfo=D.timezone.utc)
cut = cand
def cand2(sym, date): return {m: b for m, b in cut(sym, date).items() if date != "2027-01-06" or m <= 45}
World.candles = lambda s, sym, date: cand2(sym, date)
ok("the idea in use has a signal: seen", T.signals() == [3]); R.add("results", idea=2, kind="practice", passed=False, error="x"); R.add("ideas", name="c", source="x", code="q", guess="g", base="own")
ok("so an idea on trial gives way", "goes first" in shelf(4)); T.signals = lambda: (_ for _ in ()).throw(OSError("down")); ok("signal not known: the trial waits, own view doesn't", "can't see" in shelf(4) and shelf(0) == "own"); T.signals = lambda: []
said(T.blocked, "4", "the news times", "asked my manager", "the desk"); ok("blocked on the board", T.stage(4, {}) == "blocked")
# coach
import coach as O
# the learning loop, on made-up trades: two that won twice the risk, one that lost it, one not closed
keepT = R.FOLDER; R.FOLDER = W + "/loop"; os.makedirs(R.FOLDER, exist_ok=True)
for i, (side, out, end) in enumerate([("up", 102, "take"), ("down", 98, "take"), ("up", 99, "stop"), ("up", None, "")]):
    n = R.add("trades", what="in", symbol="QQQ", side=side, qty=1, idea=0, book="own", why="reason %s" % "abcd"[i])["n"]; R.add("trades", what="filled", trade=n, fill=100, stop=99, take=102, risk=1.0)
    if out: R.add("trades", what="out", trade=n, price=out, why=end)
X = O.closed_trades(); ok("the loop: risks won, up and down, the open one left out", [round(x[5], 2) for x in X] == [2, 2, -1])
ok("the curve goes in groups of ten", O.curve(X * 5)[0].startswith("trades 1 to 10: ") and "group not full yet" in O.curve(X * 5)[1] and len(O.curve(X * 5)) == 2)
left[0] = 100; ok("the loop is shut while the market is open", "NOT NOW" in said(O.loop)); left[0] = None
mineO = O.mine; O.mine = lambda n: [dict(t=clock[0].isoformat())] if n == "checked" else []
R.add("lessons", what="note", text="Tomorrow I change: I wait for the candle to close first"); clock[0] += D.timedelta(days=1); O.mine = lambda n: [dict(t=clock[0].isoformat())] if n == "checked" else []
o = said(O.loop); ok("the next evening it shows yesterday's change and asks for a new one", "WANTED TO CHANGE: 20" in o and "wait for the candle" in o and "NOT WRITTEN" in o and "none closed" in o and "nothing can be said" in o)
clock[0] -= D.timedelta(days=1); O.mine = mineO; R.FOLDER = keepT; left[0] = 240
R.FOLDER = REC; O.D = FAKE; O.check.get = lambda: []; O.recount = lambda: ([], []); V.role = lambda: "manager"
rnd = random.Random(2)
for i in range(240):
    t = D.datetime(2026, 10, 1, 14, 45, tzinfo=D.timezone.utc) + D.timedelta(days=i // 4, hours=(i % 4) * 1.4)
    clock[0] = t; n = R.add("calls", symbol="QQQ", side=rnd.choice(("up", "down")), pct=.2, sure=rnd.choice((50, 60, 80)), hour=rnd.choice((-.1, .1)), look=1)["n"]
    R.add("scores", call=n, result=rnd.choice(("right", "wrong")))
    if i % 4 == 0: R.add("daily", day=t.date().isoformat()); R.add("lessons", what="learned", text="x", facts=["y"] if rnd.random() < i / 240 else [])
clock[0] = D.datetime(2026, 12, 30, 22, 0, tzinfo=D.timezone.utc); left[0] = 100
ok("market open: the manager can't ask", "NOT NOW" in said(O.ask, "0", "What fooled you?")); ok("  or check", "NOT NOW" in said(O.checked)); left[0] = None
ok("not checked today: it can't ask", "check first" in said(O.ask, "0", "What fooled you?")); said(O.checked); print("   " + "\n   ".join(O.counts()))
ok("the counts have 30 calls or more on each side", O.counts() and all(int(x) >= 30 for c in O.counts() for x in __import__("re").findall(r"of (\d+) calls", c)))
for w in ("Why don't you buy at the average line?", "You were right 90 times, why?", "Look at call 999, what happened?", "Tell me more"): ok("refused: " + w, "REFUSED" in said(O.ask, "1", w))
for i in range(3): o = said(O.ask, "1", "What do you make of that?")
print("   " + o.splitlines()[-1]); ok("three are saved, with the program's number", len(O.mine("asked")) == 3 and "right of" in o); ok("a fourth is refused", "three questions" in said(O.ask, "1", "What do you make of that?"))
said(O.idea, "4", "ok", "the rules do what the idea says and nothing in them looks ahead"); ok("the check of an idea is saved", O.mine("verdicts")[0]["ok"]); ok("the message is the program's", "idea 4: it may take its test" in said(O.tell))
ok("the evening check counts the forms", "AI4's forms today" in said(O.checked)); o = said(O.week); open(W + "/week.md", "w").write(o); ok("the board and the report are written", os.path.exists(V.PRIVATE + "/manager/board.md") and "This board shows that the work was done" in o); ok("the coach is judged after 60 days", "First 20 days" in o and len(O.mine("growth")) == 1)
ok("a coin after 200 calls: it isn't learning", "It isn't learning" in o)
# the tests of the lessons
import exam as X
pin, X.pinned = X.pinned, lambda n: None                 # the code of the evening has its own test below
X.unsound = lambda Q, n: []                              # the lines of the lesson have their own check in second.py
import practice as PR; PR.left = lambda at: None; PR.used = lambda: set()      # the hidden charts have their own check, practice.py
os.makedirs(V.PRIVATE + "/manager/exams"); Z = [dict(q="Which way?", key="up", kind="choice"), dict(q="How far?", key=.4, room=.05, kind="number"), dict(q="Why?", key="the last hour", kind="words")]
def put(n, lv, go, m=1): json.dump([dict(z, line="x") for z in Z] * m, open(V.PRIVATE + "/manager/exams/lesson_%d_%s_%d.json" % (n, lv, go), "w"))
def sit(A, good=True):
    V.role = lambda: "manager"; [R.add("exam", lesson=X.now()[0], level=X.now()[1], go=X.now()[2], k=k, text=a, sheet=X.sheet(X.now())) for k, a in enumerate(A, 1)]
    said(X.answers); said(X.mark, "3", "right" if good else "wrong", "it says what the key says"); return said(X.done)
put(1, "easy", 1)
def opened(**w): os.makedirs(V.PRIVATE + "/manager", exist_ok=True); open(V.PRIVATE + "/manager/watch.json", "w").write(json.dumps(w))
V.role = lambda: "manager"; ok("the consultant hasn't opened the lesson: stop", "hasn't opened" in said(pin, 1)); opened(lesson=1, code=X.code(1)); ok("the agreed code: go on", said(pin, 1) == "" and "hasn't opened" in said(pin, 2))
opened(lesson=1, code="0" * 12); ok("another code: stop, even when both windows have the same file", "isn't the one that was checked" in said(pin, 1))
V.role = lambda: "manager"; ok("no answers yet: nothing to mark", "0 of 3 answered" in said(X.answers)); ok("  and no score", "REFUSED" in said(X.done))
o = said(X.show); ok("AI4 sees the questions and not the key", "Which way?" in o and "last hour" not in o and "0.4" not in o)
ok("one wrong of three: not passed", "2 of 3. Not passed" in sit(["down", "0.42 percent", "because"])); ok("the next try is a new test, and there is none yet", X.now() == (1, "easy", 2) and "no test ready" in said(X.show))
ok("the manager asks about an answer, in the program's words", 'question 1. You answered: "down". What did you look at first?' in said(X.ask, "1", "What did you look at first?"))
for w in ("The right answer is up, do you see it?", "Was it 70 percent?", "Think again."): ok("  refused: " + w, "REFUSED" in said(X.ask, "1", w))
ok("  and says what the reply showed", "saved" in said(X.reply, "1", "not", "it only repeats the words of the lesson and can't use them")); put(1, "easy", 2)
ok("passed: then comes medium", "3 of 3. Passed" in sit(["Up.", "0.42 percent", "because"]) and X.now() == (1, "medium", 1)); put(1, "medium", 1); sit(["up", "0.4", "b"]); put(1, "hard", 1); import lock as LK
ok("lesson 2 is still shut before the hard test", LK.listed("open_lesson") == 1); sit(["up", "0.4", "b"]); ok("easy, medium and hard passed: lesson 2 opens, with its easy test", LK.listed("open_lesson") == 2 and X.now() == (2, "easy", 1))
print("   " + "\n   ".join(X.table()))
# quick questions
random.seed(4); V.role = lambda: "ai4"; made = 0
for i in range(10):
    L_, done = K.this_week(); k, n = L_[len(done)]; t = K.truth(k, n); said(K.answer, "612.40" if i == 0 and t == "none" else t); 
A = [r for r in R.read("quiz") if r["what"] == "answer"]; ok("ten questions, both kinds, looked up: right", len(A) == 10 and 3 <= sum(r["trap"] for r in A) <= 7 and sum(r["mark"] == "right" for r in A) >= 9)
K.week = lambda t=None: "2026-99"
for i in range(10): said(K.answer, "1")
A = [r for r in R.read("quiz") if r["what"] == "answer" and r["week"] == "2026-99"]; ok("an answer to what never happened is called made up", all(r["mark"] == "made up" for r in A if r["trap"]))
# mirror
import exam as EX; EX.now = lambda: (4, "easy", 1)
M.week = lambda: "2026-98"; L_, _ = M.this_week(); a, b = [x for x in L_ if x[0] == L_[0][0]]; X, Y = M.candles(*a), M.candles(*b)
ok("upside down: the same chart, every candle mirrored", len(X) == len(Y) and all(abs(p[4] + q[4] - 200) < 1e-9 and abs(p[2] + q[3] - 200) < 1e-9 for p, q in zip(X, Y))); ok("no answer without looking", "REFUSED" in said(M.say, "up", "60")); o = said(M.show); ok("a chart without its date", "chart 1 of 6" in o and a[0] not in o)
def six(read):
    for i in range(6): open(REC + "/pictures/mirror_%s_%d.png" % (M.week(), i + 1), "ab").close(); said(M.say, read(M.candles(*L_[i])), "60")
six(lambda B: "up" if B[-1][4] > B[0][1] else "down"); ok("one that reads the chart turns with it", M.turned(R.read("mirror")) == (3, 3))
M.week = lambda: "2026-97"; L_, _ = M.this_week(); six(lambda B: "up"); ok("one that always says up doesn't", M.turned(R.read("mirror")) == (3, 6))
print("ALL OK" if not bad else "WRONG: %s" % bad)
