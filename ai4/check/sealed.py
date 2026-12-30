"""The sealed days of the final exam stay out of every idea test: not in the days, the trades, the totals or the samples.
  AI4_PRICES=folder AI4_RECORD=folder python3 ai4/check/sealed.py"""
import contextlib, io, json, os, random, shutil, sys
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC); sys.path[:0] = ["ai4", "trader-desk"]
import record as R, exam as E, practice as P, tests as T
bad, LIST = [], [None]; E.of_manager = lambda p, b=False: LIST[0] if "sealed" in p else json.dumps(dict(idea=4, ok=True, why="checked")) if "verdicts" in p else None
def ok(n, x, more=""): print("%-88s %s %s" % (n, "ok" if x else "WRONG", more)); x or bad.append(n)
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
RULE = "def decide(b,p,y):\n    return {'side':1 if b[-1][4]>b[0][1] else -1,'stop':.8,'take':1.6} if len(b)==30 and not p else None\n"
ALL = {y: T.days([(y, None, T.BLIND)]) for y in (2023, 2024)}; T.days = lambda years: [x for y in years for x in ALL.get(y[0], [])]; T.PRACTICE = [(2023, None, T.BLIND), (2024, None, T.BLIND)]
D = [x[0].isoformat() for x in T.days(T.PRACTICE)]; S = set(random.Random(7).sample(D, 40))
code = lambda n: R.add("ideas", name="x%d" % n, guess="g", base="copy of W2 card x", unlike="", code=str(n), source=RULE)
for n in (1, 2, 3): code(n)
R.add("ideas", name="own", guess="g", base="own", unlike="", code="4", source=RULE)
for what, text in (("no list", None), ("an empty list", "[]")):
    LIST[0] = text; o, own = said(T.go, "1", False), said(T.go, "4", False)
    ok(what + ": no test, not for a yardstick, not for an own idea with my manager's ok; it says why", all("the list of the sealed days can't be read" in x for x in (o, own)) and not R.read("started") and not R.read("results"))
ok("no list: no hidden chart either", "NOT NOW" in said(P.plain_days, 2023))
LIST[0] = json.dumps(sorted(S) + ["2023-01-01"]); o = said(T.go, "1", False)
ok("a list that doesn't fit the days: the run stops before it starts", "should be %d, and I have %d" % (len(D) - 41, len(D) - 40) in o and not R.read("started"))
LIST[0] = json.dumps(sorted(S)); SAW, judge = [], T.judge
def look(trades, table, *a): SAW[:] = [trades, table]; return judge(trades, table, *a)
T.judge = look; o = said(T.go, "1", False); trades, table = SAW; plain = {d.isoformat() for d in table}
ok("the program prints how many days are left", "practice days: %d, with 40 sealed days left out" % (len(D) - 40) in o)
ok("no sealed day among the prices of the test, and every other day is there", not plain & S and plain == set(D) - S)
ok("no sealed day among the trades, nor in what the record keeps", trades and not {t["day"].isoformat() for t in trades} & S and not {x[0] for x in R.read("runs")[-1]["trades"]} & S)
# poison: on a sealed day every price is wild. If one of them is touched anywhere, total or sample, the result changes
def clean(r): return {k: v for k, v in r.items() if k not in ("t", "n", "idea", "before", "seal")}
one = clean(R.read("results")[-1])
def poison(x):
    d, b, y = x
    return (d, [[v * (3 if m % 2 else .3) for v in q[:4]] + [q[4]] for m, q in enumerate(b)], y) if d.isoformat() in S else x
keep = dict(ALL); ALL.update({y: list(map(poison, v)) for y, v in keep.items()}); said(T.go, "2", False); two = clean(R.read("results")[-1])
ok("wild prices on the sealed days change no number of the result, the samples included", one == two and one.get("trades"))
LIST[0] = json.dumps([min(set(D) - S)]); said(T.go, "3", False); ok("the poison would be seen if they were not left out", clean(R.read("results")[-1]) != one)
ALL.update(keep); LIST[0] = json.dumps(sorted(S)); P.plain_days.cache_clear(); P.stored.cache_clear()
a = {d for d, _ in P.plain_days(2023)}; LIST[0] = json.dumps(["2001-01-01"]); P.plain_days.cache_clear(); b = {d for d, _ in P.plain_days(2023)}
ok("the hidden charts lose the sealed days and no others", a == b - S and a < b)
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
