"""The charts that grow: no look ahead, right marks, the deck, no day twice.   AI4_PRICES=folder AI4_RECORD=folder python3 ai4/check/steps.py [picture.png]"""
import contextlib, io, os, shutil, sys
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
import record as R, exam as E, gate as G, chart as C, steps as X, eyes, practice as P
E.of_manager = lambda p, b=False: '["2001-01-01"]' if "sealed" in p else "[]"; LEFT = [None]; G.minutes_left = lambda: LEFT[0]; bad = []; DRAW, LAST = C.picture, []
def fake(path, sym, M, first, **k): LAST[:] = [M, k["line"]]; DRAWN.append(path); open(path, "wb").write(b"p")
DRAWN = []; C.picture = fake
def ok(n, x): print("%-78s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
SEE = "two peaks and the price comes back"
LEFT[0] = 100; ok("shut while the market is open", "NOT NOW" in said(X.show)); LEFT[0] = None
said(X.show); ok("no answer and no numbers before the picture is opened", "REFUSED" in said(X.answer, "none", None, None, SEE) and "REFUSED" in said(X.numbers))
kinds, early, late, over = [], 0, 0, True
for c in range(6):
    for s in range(5):
        o = said(X.show); d, k, _ = X.now(); upto = d["first"] + k * 5
        if s == 0: kinds.append(d["shape"])
        over &= len(LAST[0]) == upto and all(t[0] <= upto + 570 for t in LAST[1])
        R.add("views", picture=X.file(d, k)); n = said(X.numbers); over &= not any(int(x[:2]) * 60 + int(x[3:5]) >= 570 + upto for x in n.split(" at ")[1:])
        now, soon = X.there(d["day"], upto)
        if now: m = said(X.answer, *now[-1], SEE); late += 1
        elif soon: m = said(X.answer, soon[0][0], soon[0][1], 90., SEE); early += 1
        else: m = said(X.answer, "none", None, None, SEE)
        if s < 4: ok("  chart %d step %d: the answer isn't told yet" % (c + 1, s + 1), "Next step" in m and "right" not in m) if c == 0 else None
S = [r for r in R.read("steps") if r["what"] == "said"]
ok("nothing from after the step is on the picture or in the numbers", over); ok("the deck: two Ms, two Ws, two without", sorted(kinds) == ["M", "M", "W", "W", "none", "none"]); print("   order", kinds, "| named while it stood", late, "| while it grew", early)
ok("who names what is there gets all right", all(r["mark"].startswith("right") for r in S)); ok("and finds all four", "4 of 4" in said(X.scores)); ok("six days, none twice", len({r["day"] for r in R.read("steps") if r["what"] == "chart"}) == 6)
ok("those days never come back in the practice", all(r["day"] in P.used() for r in R.read("steps") if r["what"] == "chart")); ok("after six charts: the scores, no seventh", "6 of 6" in said(X.show))
d = next(r for r in R.read("steps") if r["what"] == "chart" and r["shape"] == "M"); k = next(k for k in range(5) if any(x[0] == "M" for x in X.there(d["day"], d["first"] + k * 5)[0])); g = next(x for x in X.there(d["day"], d["first"] + k * 5)[0] if x[0] == "M")
X.now = lambda: (d, k, []); mark = lambda *a: (said(X.answer, *a, SEE), R.read("steps")[-1]["mark"])[1]
ok("wrong prices, a missed one: marked so", mark("M", g[1] + 1, g[2]) == "wrong prices" and mark("none", None, None) == "missed")
d = next(r for r in R.read("steps") if r["what"] == "chart" and r["shape"] == "none"); k = 2; R.add("views", picture=X.file(d, k)); ok("a shape where none is: counted", mark("W", 100., 99.) == "no shape")
if len(sys.argv) > 1:
    d = next(r for r in R.read("steps") if r["what"] == "chart" and r["shape"] == "M"); M, Q, T = X.walk(d["day"], d["first"] + k * 5); DRAW(sys.argv[1], "OLD CHART", M, "2001-01-03", line=[(t[3], t[2]) for t in T] + [Q[-1]])
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
