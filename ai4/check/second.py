"""The second marking and the clock, on made-up records.   python3 ai4/check/second.py"""
import contextlib, datetime as D, io, sys
sys.path[:0] = ["ai4", "trader-desk"]
import exam, second as S
bad = []
X, Y = dict(kind="words", key="k"), "The first move is not the day."
def ok(n, x): print("%-78s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def stops(f, *a):
    try: f(*a); return False
    except SystemExit: return True
T = lambda d, h, m=0: D.datetime(2027, 1, d, h, m, tzinfo=S.NY)          # 4 January 2027 is a Monday
def marks(lesson, level, wrong=(), go=1, t=T(4, 17)):
    s = dict(lesson=lesson, level=level, go=go, t=t.isoformat())
    return [dict(s, what="mark", k=k, right=k not in wrong, seal="m") for k in range(1, 9)] + [dict(s, what="score", right=8 - len(wrong), of=8, passed=len(wrong) < 2, seal="%d%s%d" % (lesson, level, go))]
def answered(lesson, level, t, n=8): return [dict(lesson=lesson, level=level, go=1, k=k, text="mine", t=t.isoformat()) for k in range(1, n + 1)]
one = marks(1, "easy") + marks(1, "medium", (3,)) + marks(1, "hard"); four = marks(4, "easy", (2,)) + marks(4, "medium") + marks(4, "hard", (5, 7), 1) + marks(4, "hard", (), 2)
ok("lesson 1: all 24 are marked again", len(S.picked(one, 1)) == 24)
P = S.picked(four, 4); W = {("easy", 1, 2), ("hard", 1, 5), ("hard", 1, 7)}
ok("lesson 4: every wrong one and at most three more", W <= set(P) and len(W) <= len(P) <= 6)
ok("lesson 4: the same ones each time", P == S.picked(four, 4))
ok("lesson 4: other scores, other three", len({str([x for x in S.picked([dict(r, seal=r["seal"] + str(i)) for r in marks(4, "easy")], 4)]) for i in range(20)}) > 5)
ok("a lesson without a score: nothing to mark", S.picked(one, 2) == [])
Q = [dict(q="q", key="key", kind="words", line="a line of the lesson")] * 8; o = io.StringIO()
with contextlib.redirect_stdout(o): S.sheet(one, sum((answered(1, l, T(4, 16)) for l in exam.LEVELS), []), 1, lambda at: Q)
ok("the sheet shows key and line, and not the manager's marks", o.getvalue().count("key: key") == 24 and not any(w in o.getvalue().lower() for w in ("right", "wrong", "true", "false")))
names = ["%s%d.%d" % x for x in S.picked(one, 1)]; allr = " ".join(n + "=right" for n in names)
ok("I agree except where the manager marked wrong", S.compare(one, 1, allr)[1] == ["medium1.3"])
ok("one missing: refused", stops(S.compare, one, 1, " ".join(allr.split()[1:]))); ok("one twice: refused", stops(S.compare, one, 1, allr + " " + allr.split()[0])); ok("another word: refused", stops(S.compare, one, 1, allr.replace("=right", "=maybe", 1)))
size = lambda t: 8; go = lambda now, ai4=(), man=(), a=(), r=(), m=(): S.silent(now, list(ai4), list(man), list(a), list(r), list(m), size)
ok("a good day: nobody is silent", go(T(4, 18, 40), [T(4, 9, 5), T(4, 16, 20)], [T(4, 16, 50)]) == [])
ok("AI4 saved nothing: seen", "AI4" in go(T(4, 18, 40), [T(1, 16)])[0]); ok("the weekend: quiet", go(T(9, 18, 40), [T(8, 16, 5)], [T(8, 16, 30)]) == [])
ok("the manager didn't come after the close: seen", "MANAGER" in go(T(4, 18, 40), [T(4, 16, 20)], [T(1, 17)])[0]); ok("44 minutes: not yet", go(T(4, 17, 4), [T(4, 16, 20)]) == [])
full = answered(1, "easy", T(4, 17, 30)); base = dict(ai4=[T(4, 16, 10)], man=[T(4, 16, 30)])
ok("a test answered and not scored: seen", "not scored" in go(T(4, 18, 40), a=full, **base)[0]); ok("scored: quiet", go(T(4, 18, 40), a=full, r=marks(1, "easy", t=T(4, 18)), **base) == [])
ok("half answered: quiet", go(T(4, 18, 40), a=full[:4], **base) == [])
ok("answered at 18:50, scored nowhere: the night doesn't count", go(T(4, 19, 40), a=answered(1, "easy", T(4, 18, 50)), **base) == []); ok("  the next morning it does", "not scored" in go(T(5, 9, 50), a=answered(1, "easy", T(4, 18, 50)))[0])
r = marks(1, "easy", t=T(4, 17)); ok("I didn't mark again for a day and more: seen", "CONSULTANT" in go(T(5, 18, 40), [T(5, 16, 10)], [T(5, 16, 30)], r=r)[0])
ok("I did: quiet", go(T(5, 18, 40), [T(5, 16, 10)], [T(5, 16, 30)], r=r, m=[dict(lesson=1, marks={"easy1.%d" % k: True for k in range(1, 9)})]) == [])
ok("a sheet without a line of the lesson is no test", exam.unsound([dict(X, line="this is not in the lesson"), X, dict(X, line=Y)], 1) == [1, 2])
ok("a key that isn't the kind it says is no test", exam.unsound([dict(line=Y, kind=k, key=v) for k, v in (("number", "05:30"), ("time", "530"), ("choice", "14"), ("sum", "1"), ("time", "05:30"), ("number", "-2.03"), ("choice", "calm"))], 1) == [1, 2, 3, 4])
Z = (T(4, 16, 10), T(4, 19)); run = lambda now, ai4=(), r=(): S.silent(now, list(ai4), [], [], list(r), [], size, Z)
ok("the evening never begins: seen after half an hour", run(T(4, 16, 39)) == [] and "NEVER BEGAN" in run(T(4, 16, 45))[0])
ok("it stops in the middle: seen", run(T(4, 17, 5), [T(4, 16, 40)]) == [] and "NOTHING MOVES" in run(T(4, 17, 15), [T(4, 16, 40)])[0])
ok("all three passed, or after the evening: quiet", not any("MOVES" in x for x in run(T(4, 18), [T(4, 16, 40)], [x for l in exam.LEVELS for x in marks(1, l, t=T(4, 17))]) + run(T(4, 19, 40), [T(4, 16, 40)])))
C = lambda a=(), r=(), s=(): S.closing(Z, "abc", 1, list(a), list(r), list(s))
three = [x for l in exam.LEVELS for x in marks(1, l, t=T(4, 17))]
ok("the evening in one line: whole, never begun, cut short with the place", [C(r=three, s=[T(4, 17)])["how"], C(s=[T(4, 9)])["how"]] == ["WHOLE", "NEVER BEGAN"]
   and (lambda x: x["how"] == "CUT SHORT" and x["passed"] == ["easy"] and x["unfinished"] == ["lesson 1, medium, try 1: 3 answers, no score"] and x["code"] == "abc" and x["alarms"] == [])(C(answered(1, "easy", T(4, 16, 20)) + answered(1, "medium", T(4, 17), 3), marks(1, "easy"), [T(4, 17, 5)])))
ok("the clock's alarm stands in the row", S.closing(Z, "abc", 1, [], [], [], [dict(t=T(4, 17).isoformat(), said=["x"]), dict(t=T(3, 17).isoformat(), said=["old"])])["alarms"] == [dict(t=T(4, 17).isoformat(), said=["x"])])
print("ALL OK" if not bad else "WRONG: %s" % bad)
