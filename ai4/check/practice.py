"""Hidden charts, start to end, on a made-up record: a whole lesson with its three tests, the days, the leaks, the lock.
  AI4_PRICES=folder AI4_RECORD=folder python3 ai4/check/practice.py"""
import contextlib, io, json, os, re, shutil, sys
REC = os.environ["AI4_RECORD"]; shutil.rmtree(REC, ignore_errors=True); os.makedirs(REC + "/pictures"); sys.path[:0] = ["ai4", "trader-desk"]
import record as R, exam as E, practice as P, facts as F, save as V, tests as T, mirror as M, lock as L, chart
V.role = lambda: "ai4"; chart.picture = lambda path, *a: open(path, "wb").write(b"p")
E.of_manager = lambda p, b=False: '["2001-01-01"]'
SEAL = [d for d, _ in P.plain_days(2025)][:20]; SC = []; P.plain_days.cache_clear()
Q = [dict(q="q%d" % k, key="1", kind="number") for k in range(8)]
E.unsound = lambda Q, n: []                                # the lines of the lesson have their own check in second.py
E.of_manager = lambda p, b=False: json.dumps(SEAL) if "sealed" in p else "\n".join(map(json.dumps, SC)) if p.startswith("record/exams") else json.dumps(Q) if p.startswith("exams/lesson") else None
bad = []
def ok(n, x): print("%-78s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def said(f, *a):
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        try: f(*a)
        except SystemExit as e: print(e)
    return o.getvalue().strip()
SEE, NO = "it goes sideways and the averages are close together", "the last push was strong"
ok("the questions stay shut before the practice", "first the practice" in said(E.show) and "REFUSED" in said(E.answer, "1", "1"))
ok("no answer without looking", "REFUSED" in said(P.say, "up", "60", SEE, NO))
seen = []
for lesson in (1, 2):
    for i in range(9):
        o = said(P.show); seen.append(o)
        if lesson == 1 and i == 0:
            d = [r for r in R.read("practice") if r["what"] == "day"][-1]
            full = P.candles(d["day"], 390); cut = d["cuts"][0]; later = "%.2f" % full[cut + 30][4]; t = F.clock(cut + 30)
            ok("the shown facts stop at the stop", all(F.minute(x) < cut for x in re.findall(r"\d\d:\d\d", o)))
            ok("a price from the hidden part can't be saved, and the program doesn't say what it was", "REFUSED" in (x := said(P.say, "up", "60", "[close | %s | %s] I see it there, up and away" % (t, later), NO)) and "it was" not in x)
            ok("the visible facts are checked: a false one is refused", "REFUSED" in said(P.say, "up", "60", "[day open | 101.70] and it went up from there", NO)); 
            ok("... a true one is kept", "What happened" in said(P.say, "up", "60", "[day open | 100.00] and it goes sideways since then", NO))
            ok("the next chart waits for the lesson of this one", "First" in said(P.show) and "REFUSED" in said(P.say, "up", "60", SEE, NO))
        else: said(P.say, *(("wait", "50") if i % 4 == 3 else (("up", "down")[i % 2], "60")), SEE, NO)
        said(P.learned, "I looked at the slope and forgot how slow the middle of the day is")
    for lv in E.LEVELS:
        ok("lesson %d, %s: the chart comes before the questions" % (lesson, lv), "first the chart" in said(E.show))
        for s in range(3):
            seen.append(said(P.show)); o = said(P.say, "down", "70", SEE, NO); assert o.startswith("saved") and "%" not in o and "right" not in o, o
        ok("   silent until it is scored", (lesson, lv) != (1, "easy") or "| beside the tests | 0 |" in "\n".join(P.table(E.scored())))
        E.pinned = lambda n: None                          # the agreed code has its own test in learn.py
        ok("   then the questions open", "8 questions" in said(E.show) and "saved" in said(E.answer, "1", "1"))
        SC.append(dict(what="score", lesson=lesson, level=lv, go=1, right=8, of=8, passed=True))
D = [r for r in R.read("practice") if r["what"] == "day"]; days = [d["day"] for d in D]
ok("12 days, none twice, none sealed, none famous, none of 2019, 2020 or the hidden half year", len(set(days)) == 12 and not set(days) & set(SEAL) | set(days) & set(P.NAMED) and all(d[:4] not in ("2019", "2020") and d < "2026-07-01" for d in days))
ok("one easy, one medium, one hard to practise and beside the tests of each lesson", all(sorted(d["grade"] for d in D if d["lesson"] == n and (d["part"] == "practice") == p) == sorted(P.GRADES) for n in (1, 2) for p in (0, 1)))
ok("no date and no grade is ever shown", not any(d in o or re.search(r"\b20[12]\d\b(?!:)", re.sub(r"[\d.]+%|/\S+", "", o)) for o in seen for d in days) and not any(re.search("easy|medium|hard", o) for o in seen))
S = [r for r in R.read("practice") if r["what"] == "said"]; r = S[4]; d = next(x for x in D if x["n"] == r["d"]); bars = next(b for x, b, _ in T.days([y for y in T.PRACTICE if y[0] == int(d["day"][:4])]) if x.isoformat() == d["day"]); c = d["cuts"][r["stop"] - 1]
real = (bars[c + 59][3] / bars[c - 1][3] - 1) * 100; ok("the result, counted again from the price file", abs(real - r["move"]) < .02 and r["right"] == (None if r["side"] == "wait" else (real > 0) == (r["side"] == "up")))
ok("the mirror takes no day of these", True if not (set(days) | set(SEAL)) & {x[0] for x in M.this_week()[0]} else False)
SC += [dict(what="score", lesson=n, level=lv, go=1, right=8, of=8, passed=True) for n in range(3, 12) for lv in E.LEVELS]
ok("lesson 12 has no charts", "Nothing is open" in said(P.show) and "8 questions" in said(E.show))
bad_calls = [dict(what="said", part="practice", lesson=1, grade="easy", side="up", right=i < 9, up=True, same=True) for i in range(40)]
ok("9 of 40 right: the owner is told", "FOR THE OWNER" in "\n".join(P.table(set(), bad_calls)) and "FOR THE OWNER" not in "\n".join(P.table(set(), [dict(x, right=i < 18) for i, x in enumerate(bad_calls)])))
B = lambda x, who="ai4": L.command(x) in (L.WORK if who == "ai4" else L.CHECKS)
ok("the lock lets AI4 practise", all(map(B, ("python3 ai4/practice.py", "python3 ai4/practice.py say wait 50 'a b' 'c d'", "python3 ai4/practice.py learned 'a b'", "python3 ai4/practice.py scores"))))
ok("... and not peek", not any(map(B, ("python3 ai4/practice.py draw", "python3 ai4/record.py show practice 2", "python3 ai4/practice.py say up 95 'a' 'b'"))) or "not in the record" in said(R.show, "practice", "2") and not B("python3 ai4/practice.py draw"))
C = dict(cwd=L.PROJECT); rd = lambda p: L.refuse(dict(C, tool_name="Read", tool_input=dict(file_path=p)))
ok("the lock refuses the prices, the record and the sealed days", all(map(rd, (os.path.dirname(L.PROJECT) + "/ai4-prices/QQQ-1min-2025.json", L.MINE + "/record/practice.jsonl", L.VIEWS + "/exams/sealed.json"))))
V = [F.visible(P.candles(P.plain_days(2024)[30][0], 85), n) for n in (1, 8, 9, 10)]
ok("no VWAP and no averages before lesson 9, no band and no RSI before lesson 10", not any(w in x for x in V[:2] for w in ("VWAP", "EMA", "band", "RSI")) and "VWAP" in V[2] and "EMA" in V[2] and "RSI" not in V[2] and "band" not in V[2] and "RSI" in V[3] and "band" in V[3])
print("\n".join(P.table(E.scored()))); print("ALL OK" if not bad else "WRONG: %s" % bad)
