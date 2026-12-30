"""Practice on hidden charts (the owner's idea, 29 Dec 2026). An old day of QQQ without its date: I see the first part, decide what the
next hour does, and only then does the chart move on.
  python3 ai4/practice.py                                          the chart that is open now, with its facts
  python3 ai4/practice.py say up|down|wait SURE "what I see" "what speaks against it"      SURE: 50 to 90. wait = I don't know: costs nothing
  python3 ai4/practice.py learned "what I read well, what fooled me"      after the answer, before the next chart
  python3 ai4/practice.py scores                                   how it went so far

Every lesson: three days to practise, three stops each, with the answer after each stop. Then one new day beside each of its three tests,
without answers until that test is scored. Lessons 12, 13 and 14 have none. No day comes back. Prices start at 100, the volume of the first
half hour is 100000 a minute, the gap from the day before isn't shown. Some charts are easy, some hard: nobody tells me which.
A few calls say nothing about skill. The questions decide whether a lesson is passed; these calls stand beside it."""
import datetime as D
import glob
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402

NONE = (12, 13, 14)                                        # news needs headlines, risk and a whole day aren't a reading of one chart
DAYS, NEXT, FIRST, LAST = 3, 60, 1, 16
STOPS = ((45, 90), (150, 210), (270, 320))                 # minutes after 09:30; an hour later is always before the next stop
GRADES = ("easy", "medium", "hard")
STRAIGHT = (.36, .17)                                      # how straight the visible part went: over the first is easy, under the second hard (a third of the days each)
WILD = .97                                                 # days above this share of their year in gap, size, body or volume are famous
NAMED = """2016-06-24 2016-06-27 2016-11-09 2018-02-05 2018-02-06 2018-02-09 2018-10-10 2018-10-24 2018-12-24 2018-12-26 2021-01-06 2021-01-27
2021-11-26 2022-01-24 2022-02-24 2022-05-05 2022-06-13 2022-09-13 2022-10-13 2022-11-10 2023-03-13 2023-05-25 2024-08-05 2024-11-06
2024-12-18 2025-01-27 2025-04-03 2025-04-04 2025-04-07 2025-04-08 2025-04-09 2025-04-10 2025-05-12""".split()
MANY, LUCK = 30, .05
if record.REHEARSAL:                                       # each step once: it tests the evening, not the reading of charts
    DAYS, STOPS = 1, STOPS[:1]


def plain_days(year):
    """[(date, bars)] of one practice year without the famous days."""
    import tests
    A = tests.days([y for y in tests.PRACTICE if y[0] == year])
    size = (lambda b, p: abs(b[0][0] / p[-1][3] - 1), lambda b, p: max(x[1] for x in b) / min(x[2] for x in b), lambda b, p: abs(b[-1][3] / b[0][0] - 1),
            lambda b, p: sum(x[4] for x in b))
    out = {d for d, _, _ in A if d.isoformat() in NAMED}
    for f in size:
        S = sorted(A, key=lambda x: f(x[1], x[2]))
        out |= {x[0] for x in S[int(WILD * len(S)):]}
    return [(d.isoformat(), b) for d, b, _ in A if d not in out]


def grade(bars, cut):
    """Easy, medium or hard, from the visible part only."""
    c = [bars[0][0]] + [bars[m][3] for m in range(4, cut, 5)]
    way = sum(abs(a - b) for a, b in zip(c, c[1:]))
    e = abs(c[-1] - c[0]) / way if way else 0
    return GRADES[0 if e > STRAIGHT[0] else 1 if e > STRAIGHT[1] else 2]


def used():
    """Days nobody may show again: practice, tests, the mirror, and the sealed days of the final exam."""
    import exam
    sealed = exam.of_manager("exams/sealed.json")
    if not sealed:
        raise SystemExit("NOT NOW: the list of the sealed days can't be read. Tell my manager.")
    rows = {n: record.read(n) for n in ("practice", "mirror")}
    for n in rows:                                         # a day of a rehearsal never comes back in the real lessons, and the other way round
        for p in glob.glob(os.path.join(record.PRIVATE, "ai4", "**", "record", n + ".jsonl"), recursive=True):
            rows[n] += [json.loads(x) for x in open(p)]
    return set(json.loads(sealed)) | {r["day"] for r in rows["practice"] if r["what"] == "day"} | {
        x[0] for r in rows["mirror"] if r["what"] == "charts" for x in r["charts"]}


def draw(want):
    import tests
    out = used()
    for _ in range(40):
        P = [x for x in plain_days(random.choice(tests.PRACTICE)[0]) if x[0] not in out]
        random.shuffle(P)
        for d, bars in P:
            cuts = [random.randint(*s) for s in STOPS]
            if grade(bars, cuts[0]) == want:
                return d, cuts
    raise SystemExit("NOT NOW: no new day is left. Tell my manager.")


def candles(day, upto):
    """The first `upto` minutes of a day around 100, in the form chart.py uses. The date is made up."""
    import tests
    bars = next(b for d, b, _ in tests.days([y for y in tests.PRACTICE if y[0] == int(day[:4])]) if d.isoformat() == day)
    k, v = 100 / bars[0][0], 100000 / (sum(b[4] for b in bars[:30]) / 30 or 1)
    t = D.datetime(2001, 1, 2, 14, 30)
    return [((t + D.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M"),) + tuple(round(x * k, 2) for x in b[:4]) + (round(b[4] * v),) for m, b in enumerate(bars[:upto])]


def world(M):
    """What can be looked up here: only the visible part of this chart."""
    import facts

    class Old(facts.World):
        def now(self):
            return "2001-01-02", len(M) - 1, 999

        def candles(self, sym, date):
            return dict(enumerate(M)) if (sym, date) == ("QQQ", "2001-01-02") else {}

    old = Old()
    old.chart = "old chart %d %.2f" % (len(M), sum(b[4] for b in M))      # two old charts have the same made-up date
    return old


def rows_of(R, lesson, part):
    return [r for r in R if r["what"] == "day" and (r["lesson"], r["part"]) == (lesson, part)]


def open_now(at, R=None):
    """(day row or None when it still has to be drawn, stop, said row that waits for "learned", part) or None: nothing to do."""
    R = record.read("practice") if R is None else R
    if at[0] in NONE or not FIRST <= at[0] <= LAST:
        return None
    said = lambda d: [r for r in R if r["what"] == "said" and r["d"] == d["n"]]
    learned = {r["said"] for r in R if r["what"] == "learned"}
    P = rows_of(R, at[0], "practice")
    for d in P:
        S = said(d)
        if S and S[-1]["n"] not in learned:
            return d, len(S), S[-1], "practice"
        if len(S) < len(STOPS):
            return d, len(S), None, "practice"
    if len(P) < DAYS:
        return None, 0, None, "practice"
    part = "%s %d" % at[1:]
    T = rows_of(R, at[0], part)
    if not T:
        return None, 0, None, part
    return (T[0], len(said(T[0])), None, part) if len(said(T[0])) < len(STOPS) else None


def where():
    import exam
    at = exam.now()
    return at, open_now(at)


def order(R, lesson):
    """Which grade each day gets: every lesson has one of each to practise and one of each beside its tests, in an order of chance that nobody sees."""
    r = next((r for r in R if r["what"] == "order" and r["lesson"] == lesson), None)
    if not r:
        mix = lambda: random.sample(GRADES, 3)
        r = record.add("practice", what="order", lesson=lesson, practice=mix(), tests=mix())
    return r


def show():
    at, w = where()
    if not w:
        return print("Nothing is open here. The questions: python3 ai4/exam.py")
    d, s, wait, part = w
    if wait:
        return print('First: python3 ai4/practice.py learned "what I read well, what fooled me"')
    if not d:
        R = record.read("practice")
        O = order(R, at[0])
        want = O["practice"][len(rows_of(R, at[0], "practice"))] if part == "practice" else O["tests"][GRADES.index(at[1])] if at[2] == 1 else random.choice(GRADES)
        day, cuts = draw(want)
        d = record.add("practice", what="day", lesson=at[0], part=part, day=day, cuts=cuts, grade=want)
    import chart
    import facts
    M = candles(d["day"], d["cuts"][s])
    path = os.path.join(record.FOLDER, "pictures", "old_%d_%d.png" % (d["n"], s + 1))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        chart.picture(path, "OLD CHART", M, "2001-01-03", at[0])
    print("LESSON %d, %s. Stop %d of %d: %s" % (at[0], "practice" if part == "practice" else "the chart beside the test, no answers until it is scored", s + 1, len(STOPS), path))
    print(facts.visible(M, at[0]))


def result(day, cut):
    """(move of the next hour in percent, the same way as the last hour?, the lowest and the highest on the way)."""
    M = candles(day, cut + NEXT)
    a, b, back = M[cut - 1][4], M[-1][4], M[max(0, cut - 1 - NEXT)][4]
    return round((b / a - 1) * 100, 3), 1 if a >= back else -1, [round((f(x[i] for x in M[cut:]) / a - 1) * 100, 2) for f, i in ((min, 3), (max, 2))]


def say(side, sure, see, against):
    import facts
    at, w = where()
    if not w or not w[0] or w[2]:
        raise SystemExit("REFUSED: no chart is waiting for an answer. python3 ai4/practice.py shows what is open.")
    d, s, _, part = w
    if not os.path.exists(os.path.join(record.FOLDER, "pictures", "old_%d_%d.png" % (d["n"], s + 1))):
        raise SystemExit("REFUSED: look at the chart first.")
    if side not in ("up", "down", "wait") or not 50 <= int(sure) <= 90 or (side == "wait") != (int(sure) == 50):
        raise SystemExit("REFUSED: up or down with 51 to 90, or wait with 50.")
    if len(see.split()) < 5 or len(against.split()) < 4:
        raise SystemExit("REFUSED: what I see in at least 5 words, what speaks against it in at least 4.")
    M = candles(d["day"], d["cuts"][s])
    for x in (see, against):
        facts.checked(x, "practice", world(M))
    move, last, path = result(d["day"], d["cuts"][s])
    way = (move > 0) - (move < 0)
    mine = {"up": 1, "down": -1}.get(side)
    record.add("practice", what="said", d=d["n"], lesson=at[0], part=part, stop=s + 1, grade=d["grade"], side=side, sure=int(sure), see=see, against=against,
               move=move, right=None if not way or not mine else mine == way, up=way > 0 if way else None, same=last == way if way else None)
    if part != "practice":
        return print("saved. %s" % ("The next stop: python3 ai4/practice.py" if s + 1 < len(STOPS) else "That was the last stop. Now the questions: python3 ai4/exam.py"))
    print("saved. What happened in the next hour: %+.2f%%, on the way %+.2f%% and %+.2f%%. My answer: %s." % (
        move, *path, "wait" if side == "wait" else "no move" if not way else "right" if mine == way else "wrong"))
    print('Now: python3 ai4/practice.py learned "what I read well, what fooled me"')


def learned(text):
    import facts
    at, w = where()
    if not w or not w[2]:
        raise SystemExit("REFUSED: nothing is waiting for this.")
    if len(text.split()) < 8:
        raise SystemExit("REFUSED: at least 8 words.")
    d, s = w[0], w[1]
    facts.checked(text, "practice", world(candles(d["day"], d["cuts"][s - 1] + NEXT)))
    record.add("practice", what="learned", said=w[2]["n"], text=text)
    print("saved. The next chart: python3 ai4/practice.py")


def left(at):
    """What must still be done here before the questions of this test may be answered, or None."""
    w = open_now(at)
    return None if not w else "first the practice of this lesson" if w[3] == "practice" else "first the chart beside this test"


def table(scored, R=None):
    """Lines for the scores. scored: the tests whose score is known, {(lesson, "easy 1")}; an open test stays silent."""
    from math import comb
    R = record.read("practice") if R is None else R
    S = [r for r in R if r["what"] == "said" and (r["part"] == "practice" or (r["lesson"], r["part"]) in scored)]
    if not S:
        return []
    L = ["", "| Hidden charts | Calls | Right | Always up | Same way as the last hour | I don't know |", "|---|---|---|---|---|---|"]
    share = lambda X, k: "%d of %d" % (sum(bool(r[k]) for r in X), len(X)) if X else "-"
    for name, X in [("practice", [r for r in S if r["part"] == "practice"]), ("beside the tests", [r for r in S if r["part"] != "practice"])] + [
            (g + " charts", [r for r in S if r["grade"] == g]) for g in GRADES]:
        C = [r for r in X if r["right"] is not None]
        L.append("| %s | %d | %s | %s | %s | %d of %d |" % (name, len(C), share(C, "right"), share(C, "up"), share(C, "same"), sum(r["side"] == "wait" for r in X), len(X)))
    C = [r for r in S if r["right"] is not None]
    k, n = sum(r["right"] for r in C), len(C)
    if n >= MANY and sum(comb(n, i) for i in range(k + 1)) / 2 ** n < LUCK:
        L.append("- FOR THE OWNER: %d of %d calls on hidden charts were right. That is clearly worse than a coin." % (k, n))
    elif n < MANY:
        L.append("- %d calls are too few to say anything about skill." % n)
    return L


if __name__ == "__main__":
    import save
    a = sys.argv[1:]
    try:
        if save.role() == "manager":
            sys.exit("The manager sees these in python3 ai4/exam.py scores.")
        if not a:
            show()
        elif a[0] == "say" and len(a) == 5 and a[2].isdigit():
            say(*a[1:])
        elif a[0] == "learned" and len(a) == 2:
            learned(a[1])
        elif a == ["scores"]:
            import exam
            print("\n".join(table(exam.scored())) or "nothing yet")
        else:
            sys.exit(__doc__)
    except save.Stop as e:
        sys.exit("NOT NOW: %s" % e)
