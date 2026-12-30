"""The holes that stopped the first evening: midnight, prices with holes, a time as an answer, days of a rehearsal, a picture before the first save.
  AI4_PRICES=folder python3 ai4/check/ready.py"""
import datetime as D, json, os, sys, tempfile
sys.path[:0] = ["ai4", "trader-desk"]
import record as R, chart as C, cost, exam as E, practice as P, lock as L, tests as T
bad = []
def ok(n, x): print("%-78s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def stops(f, *a):
    try: f(*a)
    except SystemExit as e: return str(e)
U = lambda s: D.datetime.fromisoformat(s + "+00:00")
ok("23:50 and 00:30 in New York are one school day, 06:30 is the next", [R.day(U(x)).day for x in ("2026-12-30T04:50", "2026-12-30T05:30", "2026-12-30T11:30")] == [29, 29, 30])
f = tempfile.mkdtemp() + "/a.jsonl"; open(f, "w").write(json.dumps(dict(timestamp="2026-12-30T04:00:00Z", message=dict(id="1", model="claude-opus-5", usage=dict(output_tokens=100000)))) + "\n")
ok("the money of the evening still counts after midnight, and not in the morning", [cost.spent(f, U(x)) for x in ("2026-12-30T05:30", "2026-12-30T11:30")] == [2, 0])
B = [((D.datetime(2026, 12, 29, 14, 30) + D.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M"), 1, 1, 1, 1, 1) for m in range(390)]
C.close_of = lambda d: 390
ok("a whole day passes, and one with three single minutes missing", C.whole("QQQ", "2026-12-29", B, 389) == B and C.whole("QQQ", "x", B[:50] + B[51:90] + B[92:], 389))
ok("ten minutes missing in the middle: refused, with the place", "10 minutes are missing, the first at 11:10" in (stops(C.whole, "QQQ", "x", B[:100] + B[110:], 389) or ""))
ok("the end missing: refused", "missing" in (stops(C.whole, "QQQ", "x", B[:300], 389) or "") and stops(C.whole, "QQQ", "x", B[:300], 299) is None)
C.close_of = lambda d: 210
ok("a short day: whole until 13:00, the few prices after it are cut off", len(C.whole("QQQ", "x", B[:215] + B[300:302], 389)) == 210)
q = dict(kind="number", key="05:30"); ok("a time as an answer", [E.by_program(q, x) for x in ("05:30", "at 5:30", "06:30", "05:30 to 14:00", "530")] == [True, True, False, False, False])
R.PRIVATE = tempfile.mkdtemp(); R.FOLDER = R.PRIVATE + "/ai4/record"; os.makedirs(R.PRIVATE + "/ai4/rehearsal_1/record"); E.of_manager = lambda p, b=False: "[]" if "sealed" in p else None
open(R.PRIVATE + "/ai4/rehearsal_1/record/practice.jsonl", "w").write('{"what": "day", "day": "2024-03-05"}\n')
ok("a day of the rehearsal never comes back in the real lessons", P.used() == {"2024-03-05"})
os.environ.pop("AI4_RECORD", None); C.day = lambda s: (B, "9"); ok("no picture before the first save, and no folder left behind", "save.py first" in (stops(C.look, "QQQ") or "") and not os.path.exists(R.FOLDER))
L.listed = lambda k, old=L.listed: {} if k == "passed" else old(k)
A = lambda c, u: L.refuse(dict(tool_name="Bash", tool_input=dict(command=c), cwd=R.PROJECT), D.datetime(2026, 12, 30, 17, tzinfo=cost.NY), u) is None
ok("at the money limit no new answers, but saving works", not A("python3 ai4/exam.py answer 1 'a'", 6.6) and A("python3 ai4/save.py", 6.6) and A("python3 ai4/exam.py answer 1 'a'", 6.4))
print("ALL OK" if not bad else "WRONG: %s" % bad)
