"""The training ground: locked answers, no look ahead, right marks, the trade played as live.   AI4_PRICES=folder AI4_RECORD=folder python3 ai4/check/ground.py [picture.png]"""
import base64, contextlib, io, json, os, random, shutil, sys, zlib
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
import record as R, exam as E, gate as G, chart as C, steps as X, ground as Y, practice as P, eyes
bad, LEFT, FILES, LAST, DRAW = [], [None], {}, [], C.picture; G.minutes_left = lambda: LEFT[0]; E.of_manager = lambda p, b=False: '["2001-01-01"]' if "sealed" in p else FILES.get(p)
def fake(path, sym, M, first, **k): LAST[:] = [M, k["line"]]; open(path, "wb").write(b"p")
C.picture = fake
def ok(n, x): print("%-88s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
random.seed(5); days = random.sample(P.plain_days(2024), 40); full, keys, A = {}, {}, []
for d, b in days:                                          # three charts: one with a shape that is open at the first step, one with none
    if len(b) < 390 or len(A) == 3: continue
    M = P.candles(d, 390); want = len(A) != 1
    f = next((f for f in range(80, 300, 5) if bool(Y.shapes(M, f)[0]) == want), None)
    if not f: continue
    n = len(A) + 1; k = bytes([n]) * 32; full[n], keys[n] = M, k.hex()
    A.append(dict(n=n, level="hard", first=f, seen=base64.b64encode(zlib.compress(json.dumps(M[:f + 15]).encode())).decode(), rest=Y.shut(dict(kind="x", day_kind="choppy", words="a test", candles=M), k), print="0"))
for i in range(6):                                         # the six first charts are done
    c = R.add("steps", what="chart", day="2000-01-0%d" % (i + 1), first=60, shape=X.DECK[i])
    for s in range(5): R.add("steps", what="said", chart=c["n"], step=s + 1, kind="none", go=None, dead=None, text="-", mark="right")
ok("no pack yet: the scores of the six, as before", "6 of 6" in said(X.show)); FILES["ground/pack.json"] = json.dumps(dict(charts=A))
LEFT[0] = 100; ok("shut while the market is open", all("NOT NOW" in said(f) for f in (X.show, X.numbers)) and "NOT NOW" in said(X.answer, "none", None, None, "x")); LEFT[0] = None
T5 = "I see two peaks and it turns. "; W = T5 + "I wait. Helped: VWAP."
o = said(X.show); ok("the first chart, with the form of the answer", "chart 1 of 3" in o and "Helped" in o)
ok("no answer and no numbers before the picture is opened", "REFUSED" in said(X.answer, "none", None, None, W) and "REFUSED" in said(X.numbers))
over = len(LAST[0]) == A[0]["first"] and all(t[0] <= 570 + A[0]["first"] for t in LAST[1]); see = lambda: R.add("views", picture=Y.file(*Y.now())); see()
ok("the numbers with RSI", "RSI: 5 minutes" in said(X.numbers))
for n, t in (("no trade and no wait", T5 + "Helped: VWAP."), ("both", T5 + "I wait. Trade down. Stop 0.40. Take 0.80. Helped: VWAP."), ("no help named", T5 + "I wait."), ("too few words", "Two peaks. I wait. Helped: band."), ("a stop too near", T5 + "Trade down. Stop 0.20. Take 0.80. Helped: band."), ("a take nearer than the stop", T5 + "Trade down. Stop 0.60. Take 0.40. Helped: band.")):
    ok("refused: " + n, "REFUSED" in said(X.answer, "none", None, None, t))
ok("refused: an M bought", "REFUSED" in said(X.answer, "M", 99.5, 100.1, T5 + "Trade up. Stop 0.40. Take 0.80. Helped: band.")); ok("refused: an M dead below", "REFUSED" in said(X.answer, "M", 99.5, 99.1, W))
pr = full[1][A[0]["first"] - 1][4]; TR = "Trade up. Stop 0.40. Take 0.80. Helped: band."; count = lambda: sum(r["what"] == "ground said" for r in R.read("steps")); before = count()
ok("refused: a trade without a named plan, up and down", all("without a named plan" in said(X.answer, "none", None, None, T5 + "Trade %s. Stop 0.40. Take 0.80. Helped: band." % w) for w in ("up", "down")))
for n, a, b in (("the go price is passed already", pr - .1, pr - .4), ("the go price is where price stands", pr, pr - .4), ("the dead price on the wrong side", pr + .2, pr + .1)):
    ok("refused: a plan where " + n, "It must stand between" in said(X.answer, "none", None, None, T5 + "Go %.2f. Dead %.2f. " % (a, b) + TR))
ok("refused: a plan without a trade", "belong to a trade" in said(X.answer, "none", None, None, T5 + "Go %.2f. Dead %.2f. I wait. Helped: band." % (pr + .2, pr - .3))); ok("none of it counts as an answer, and each try stands in the record", count() == before and [r["why"] for r in R.read("steps") if r["what"] == "ground refused"] == ["no plan"] * 2 + ["price is not between"] * 3)
now, _ = Y.shapes(full[1], A[0]["first"]); g = now[-1]; way = dict(M="down", W="up")[g[0]]
o = said(X.answer, *g, T5 + "Trade %s. Stop 0.40. Take 0.80. Helped: VWAP." % way); ok("the answer isn't told", "Next step" in o and "right" not in o)
said(X.show); see(); ok("one trade a chart", "one trade" in said(X.answer, "none", None, None, T5 + "Trade up. Stop 0.40. Take 0.80. Helped: VWAP."))
for s in range(3):
    said(X.show); over &= len(LAST[0]) == A[0]["first"] + 5 * (s + 1); see(); o = said(X.answer, "none", None, None, W)
ok("nothing from after the step is on a picture", over); ok("after the last step: save, then the next", "ai4/save.py" in o)
o = said(X.show); ok("without the key no result, and the next chart comes", "RESULT" not in o and "chart 2 of 3" in o)
raw = json.dumps(R.read("steps")) + FILES["ground/pack.json"]; tail = json.dumps(full[1][-1])[1:-1]
ok("neither the record nor the pack shows the end, the day or the kind", tail not in raw and '"kind": "x"' not in raw and not any(d in raw for d, _ in days))
v = json.loads(zlib.decompress(base64.b64decode(A[0]["seen"]))); ok("the open part ends with the last step", len(v) == A[0]["first"] + 15)
try: Y.opened(A[0]["rest"], bytes(32)); ok("a wrong key opens nothing", False)
except ValueError: ok("a wrong key opens nothing", True)
FILES["ground/keys.json"] = json.dumps({"1": keys[1], "2": keys[2]}); o = said(X.show); print("   " + o.splitlines()[0], "|", o.splitlines()[1])
ok("with the key: the result, once; a chart still running stays shut", "RESULT of chart 1" in o and "RESULT of chart 2" not in o and "RESULT" not in said(X.show))
r = next(r for r in R.read("steps") if r["what"] == "ground result"); ok("the shape I named is marked right, and what 3 to 1 brings is counted in silence", r["marks"][0] == "right" and "three" in r and "three" not in o)
B = lambda *L: [("t", 100., 100., 100., 100., 1)] * 60 + [("t",) + x + (1,) for x in L] + [("t", 100., 100., 100., 100., 1)] * 330
row = lambda **k: dict(dict(step=1, side="down", go=99.5, dead=100.5, stop=.4, take=.8), **k); f = lambda L, **k: Y.play(B(*L), row(**k), 60)
ok("play: broke, take", f([(99.6, 99.6, 99.4, 99.45), (99.4, 99.4, 98.6, 98.7)]) == dict(end="take", r=1.95)); ok("play: both in one minute is the stop", f([(99.6, 99.6, 99.4, 99.45), (99.4, 99.95, 98.6, 98.7)]) == dict(end="stop", r=-1.05))
ok("play: dead before it broke, no trade", f([(100., 100.6, 100., 100.6)])["r"] is None and "died" in f([(100., 100.6, 100., 100.6)])["end"]); ok("play: opened beyond the go price, the worse fill counts", f([(99.2, 99.2, 98.0, 98.0)])["r"] == 1.95 and f([(99.2, 99.2, 98.5, 98.5)], take=.75)["end"] != "take")
ok("play: no shape, in at once, flat at 15:54", Y.play(B(), row(go=None, dead=None), 60) == dict(end="flat at 15:54", r=-.05)); ok("play: after 15:30 nothing new", Y.play([("t", 100., 100., 100., 100., 1)] * 362 + [("t", 99., 99., 99., 99., 1)] * 28, row(), 100)["end"] == "never broke")
o = said(X.scores); ok("the scores, with the warning under them", Y.BARE in o and "hard, 1 charts" in o)
said(X.show); see(); q = Y.seen_of(A[1], 0)[-1][4]; said(X.answer, "none", None, None, T5 + "Go %.2f. Dead %.2f. " % (q + .1, q - .3) + TR); r = R.read("steps")[-1]
ok("a trade without a shape but with its plan is taken, and waits for its go price", r["what"] == "ground said" and r["side"] == "up" and (r["go"], r["dead"]) == (round(q + .1, 2), round(q - .3, 2)) and Y.play([("t", q, q, q, q, 1)] * 390, r, A[1]["first"])["end"] == "never broke")
if len(sys.argv) > 1: M = full[1][:A[0]["first"]]; Q, T = Y.walk(M); DRAW(sys.argv[1], "OLD CHART", M, "2001-01-03", line=[(t[3], t[2]) for t in T] + [Q[-1]])
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
