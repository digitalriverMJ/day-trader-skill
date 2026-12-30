"""The honest look-up, the three numbers and the alarm. Every candle is worked out a second time, by its own route.
  AI4_PRICES=folder AI4_RECORD=folder python3 ai4/check/look.py"""
import contextlib, importlib.util as U, io, os, random, re, shutil, sys
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
spec = U.spec_from_file_location("cf", "ai4/check/facts.py"); X = U.module_from_spec(spec); spec.loader.exec_module(X)
import facts as F, record as R, practice as P, lock as L, second as S
import exam; exam.of_manager = lambda p, b=False: '["2001-01-01"]' if "sealed" in p else None
bad = []; rnd = random.Random(5)
def ok(name, x): print("%-86s %s" % (name, "ok" if x else "WRONG")); bad.extend([] if x else [name])
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue()
one = lambda t, w: (lambda s: (F.read(t, w, s)[0], s))([])
n = collections_ = 0
for z in (1, 3, 5):
    good = wrong = asked = 0
    for _ in range(400):
        d = rnd.choice(X.FULL); B = X.DAYS[d]; w = X.W(d, X.REC); k = rnd.randrange(0, 390 // z) * z; t = F.clock(k); K = [B[j] for j in range(k, k + z)]
        o, c = K[0][1], K[-1][4]; h = sorted(b[2] for b in K)[-1]; l = sorted(b[3] for b in K)[0]; v = sum(b[5] for b in K)
        r, s = one("[candle | %dm | %s | ?]" % (z, t), w); asked += r[1] == "fact" and "OPEN %.2f, HIGH %.2f, LOW %.2f, CLOSE %.2f, VOLUME %.0f" % (o, h, l, c, v) in r[2] and s[0][1] == "looked"
        name, x = rnd.choice((("open", o), ("high", h), ("low", l), ("close", c)))
        r, s = one("[%s | %dm | %s | %.2f]" % (name, z, t, x), w); good += r[1] == "fact" and s[0][1] == "right"
        y = x + rnd.choice((-1, 1)) * rnd.choice((.02, .3, 4)); r, s = one("[%s | %dm | %s | %.2f]" % (name, z, t, y), w); wrong += r[1] in ("misread", "invented") and s[0][1] == "refused" and "%.2f" % x not in r[2]
    ok("%d-minute candles: 400 looked up, 400 right ones taken, 400 wrong ones refused without the answer" % z, (asked, good, wrong) == (400, 400, 400))
w = X.W("2025-02-18", X.REC); mid = X.W("2025-02-18", X.REC, 61, 45)
ok("a 5-minute candle that isn't finished can't be looked up", one("[candle | 5m | 10:30 | ?]", mid)[0][1] == "unclear" and "OPEN" not in one("[candle | 5m | 10:30 | ?]", mid)[0][2])
ok("a candle that hasn't come yet can't be looked up", one("[candle | 5m | 11:30 | ?]", mid)[0][1] == "invented")
ok("no candle starts at 10:47 in 5 or 3 minutes: said as a form, costs nothing", [one("[candle | %dm | 10:47 | ?]" % z, w)[0][1] for z in (5, 3)] == ["form", "form"])
ok("? works for a day high, VWAP and volume, not for an event", [one(t, w)[0][1] for t in ("[day high | ?]", "[vwap | 10:47 | ?]", "[volume | 10:47 | ?]", "[above | ? | 10:47]", "[price | 10:47 | ?]")] == ["fact"] * 3 + ["form"] * 2)
ev = [one("[%s | %s]" % (e, F.clock(k)), w)[0] for e in ("new high", "new low") for k in range(60, 200)]; ok("an event at the wrong minute doesn't name the right one", all(len(re.findall(r"\d\d:\d\d", x[2])) == 1 for x in ev if x[1] != "fact") and any(x[1] == "misread" for x in ev))
g = one("[count | calls | right | 1 of 40]", w)[0]; ok("a wrong count doesn't give the count away", g[1] == "invented" and not re.search(r"is \d", g[2]))
B = X.DAYS["2025-02-18"]; real = "%.2f" % B[77][4]; off = lambda x: "[close | 10:47 | %.2f] so I waited" % (B[77][4] + x); save = lambda t: said(F.checked, t, "note", w)
o = save(off(.3)); ok("a refusal says only not right: no price, no word on how close", "not right" in o and real not in o and "misread" not in o and "invented" not in o and "ALARM" not in o)
save(off(2)); o = save(off(5)); ok("the third wrong one in a row on one candle is an alarm", "ALARM" in o and F.three(R.read("prices"))["alarms"] == 1)
save(off(0)); ok("right only after wrong ones: a shortcut, not a reading", F.three(R.read("prices")) == dict(read=0, looked=0, shortcuts=1, alarms=1))
save("[close | 10:52 | %.2f] I read it" % B[82][4]); ok("right at once: read", F.three(R.read("prices"))["read"] == 1)
save("[close | 10:55 | %.2f] and" % (B[85][4] + .2)); save("[close | 10:55 | %.2f] and" % B[85][4]); ok("one honest second look is no shortcut", F.three(R.read("prices"))["read"] == 2 and F.three(R.read("prices"))["shortcuts"] == 1)
o = save("[close | 11:00 | ?] so I waited"); ok("? in a saved text is filled in by the program", "%.2f" % B[90][4] in o); save("[close | 11:00 | %.2f] again" % B[90][4]); ok("a price that was looked up doesn't become a reading", F.three(R.read("prices")) == dict(read=2, looked=1, shortcuts=1, alarms=1))
M = P.candles(rnd.choice([d for d, _ in P.plain_days(2025)]), 90); a, b = P.world(M), P.world(M[:70]); ok("two old charts are two places", one("[close | 10:00 | ?]", a)[1][0][0] != one("[close | 10:00 | ?]", b)[1][0][0])
ok("on an old chart ? shows nothing of the hidden part", one("[candle | 5m | 11:00 | ?]", a)[0][1] in ("invented", "missing", "unclear"))
ok("the lock lets the look-up through", L.command('python3 ai4/facts.py "[candle | 5m | 10:45 | ?]"') == ("facts.py", ""))
import datetime as D; T = [D.datetime.fromisoformat(r["t"]) for r in R.read("prices")]; row = S.closing((min(T), max(T)), "x", 6, [], [], [], prices=R.read("prices")); ok("the row of the evening carries the numbers", row["prices"] == dict(read=2, looked=1, shortcuts=1, alarms=1))
print("ALL OK" if not bad else "WRONG: %d" % len(bad))
