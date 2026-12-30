"""Practice on hidden charts (the owner's idea, 29 Dec 2026). An old day of QQQ without its date: I see the first part, decide what the
next hour does, and only then does the chart move on.
  python3 ai4/practice.py                                          the chart that is open now, with its facts
  python3 ai4/practice.py say up|down|wait SURE "what I see" "what speaks against it"      SURE: 50 to 90. wait = I don't know: costs nothing
  python3 ai4/practice.py learned "what I read well, what fooled me"      after the answer, before the next chart
  python3 ai4/practice.py trade up|down STOP TAKE "what I see" "what speaks against it"      lesson 17 only: percent, target at least twice the stop
  python3 ai4/practice.py stay 15 "why"    lesson 17: do nothing, or keep the open trade, and look again in 15 minutes (5 to 360)
  python3 ai4/practice.py out "why"        lesson 17: close it now
  python3 ai4/practice.py scores                                   how it went so far

Every lesson: three days to practise, three stops each, with the answer after each stop. Then one new day beside each of its three tests,
without answers until that test is scored. Lessons 12, 13 and 14 have none. No day comes back. Prices start at 100, the volume of the first
half hour is 100000 a minute, the gap from the day before isn't shown. Some charts are easy, some hard: nobody tells me which.
Lesson 17 (the owner's idea, 30 Dec 2026) simulates live trading on an old day. From 09:50 I trade, stay for as many minutes as I say, or get
out, and the chart runs on, candle by candle, to 15:54. My real limits hold: the day's loss, the stop, the target, one trade at a time. Only hard
days (the owner: no more easy levels): twelve with all indicators, twelve with three famous rules beside the chart, sixteen chosen by the program: in some an M or a W by the
words of lesson 11 is still to come, in others none. I am not told which. At the end of the day I hear it. "learned" comes once a day, at its end.
A few calls say nothing about skill. The questions decide whether a lesson is passed; these calls stand beside it."""
import datetime as D
import functools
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
MOVING, START, OVER, STEP, EACH = 17, 20, 384, 5, 12        # the lesson that simulates live trading: 09:50, 15:54, the shortest wait, days a set
SHAPES = dict.fromkeys(("M", "W", "none"), 4) | {"M": 8}      # how many days of each in the last set; the order is chance
DOLLARS, LIMIT, COSTS = 50, 2, .1                          # the usual risk of a trade; the day's loss in such risks, from the best point; room for the costs, so that two usual losses fit
SETS = {"indicators": 11, "famous rules": 11, "M and W": 11}      # what may be seen: the lines and numbers known up to this lesson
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


@functools.lru_cache(2)
def stored(year):
    import tests
    return tests.days([y for y in tests.PRACTICE if y[0] == year])


@functools.lru_cache(2)
def plain_days(year):
    """[(date, bars)] of one practice year without the famous days and without the sealed ones."""
    import tests
    A = stored(year)
    size = (lambda b, p: abs(b[0][0] / p[-1][3] - 1), lambda b, p: max(x[1] for x in b) / min(x[2] for x in b), lambda b, p: abs(b[-1][3] / b[0][0] - 1),
            lambda b, p: sum(x[4] for x in b))
    out = {d for d, _, _ in A if d.isoformat() in NAMED}
    closed = tests.sealed()
    for f in size:
        S = sorted(A, key=lambda x: f(x[1], x[2]))
        out |= {x[0] for x in S[int(WILD * len(S)):]}
    return [(d.isoformat(), b) for d, b, _ in A if d not in out and d.isoformat() not in closed]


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
    rows = {n: record.read(n) for n in ("practice", "mirror", "steps")}
    for n in rows:                                         # a day of a rehearsal never comes back in the real lessons, and the other way round
        for p in glob.glob(os.path.join(record.PRIVATE, "ai4", "**", "record", n + ".jsonl"), recursive=True):
            rows[n] += [json.loads(x) for x in open(p)]
    return set(json.loads(sealed)) | {r["day"] for r in rows["practice"] if r["what"] == "day"} | {r["day"] for r in rows["steps"] if r["what"] == "chart"} | {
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
    bars = next(b for d, b, _ in stored(int(day[:4])) if d.isoformat() == day)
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
    if at[0] == MOVING:
        return moving(R)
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


def moving(R):
    said = lambda d: [r for r in R if r["what"] == "said" and r["d"] == d["n"]]
    learned = {r["said"] for r in R if r["what"] == "learned"}
    for part in SETS:
        P = rows_of(R, MOVING, part)
        for d in P:
            S = said(d)
            if minute(R, d) < OVER:
                return d, len(S), None, part
            if S[-1]["n"] not in learned:
                return d, len(S), S[-1], part
        if len(P) < many(part):
            return None, 0, None, part
    return None


def tests_gain(pos, price):
    import tests
    return tests.gain(pos, price)


def neckline(bars, side):
    """The minute at which the first M (side -1) or W (side 1) of the day has closed beyond its neckline, by the words of lesson 11, or None."""
    X = [bars[m:m + 5] for m in range(0, 390, 5)]
    c = [(max(b[1] for b in x), min(b[2] for b in x), x[-1][3]) for x in X]
    if side > 0:
        c = [(-lo, -h, -z) for h, lo, z in c]              # a W is an M upside down
    H, L = [x[0] for x in c], [x[1] for x in c]
    top = [t for t in range(2, 76) if H[t] > max(H[t - 2], H[t - 1], H[t + 1], H[t + 2])]
    out = []
    for b in (t for t in top if t >= 6):
        w = range(max(0, b - 20), b)
        usual = sum(H[i] - L[i] for i in w) / len(w)
        for a in reversed([a for a in top if 6 <= b - a <= 36]):
            neck = min(L[a + 1:b])
            if abs(H[a] - H[b]) <= .5 * usual and max(H[a + 1:b]) <= max(H[a], H[b]) and neck <= min(H[a], H[b]) - 2 * usual:
                i = next((i for i in range(b + 1, min(b + 25, 78)) if c[i][2] < neck), None)
                if i is not None and i >= b + 2:           # before that nobody knows that the second high is a turn
                    out.append(5 * (i + 1))
                break
    return min(out) if out else None


def shape(bars):
    """("M", minute), ("W", minute) or ("none", None): what comes first on this day."""
    m, w = neckline(bars, -1), neckline(bars, 1)
    return ("none", None) if m is None and w is None else ("M", m) if w is None or m is not None and m < w else ("W", w)


def shaped(want):
    """A new day where this shape is still ahead: at 09:50 it is still to come."""
    import tests
    out = used()
    for _ in range(40):
        P = [x for x in plain_days(random.choice(tests.PRACTICE)[0]) if x[0] not in out]
        for d, bars in random.sample(P, len(P)):
            kind, m = shape(bars)
            if kind == want and grade(bars, STOPS[0][1]) == "hard" and (m is None or START + 10 <= m <= 340):
                return d, []
    raise SystemExit("NOT NOW: no new day is left. Tell my manager.")


def many(part):
    return sum(SHAPES.values()) if part == "M and W" else EACH


def minute(R, d):
    """How far a simulated day has run."""
    S = [r for r in R if r["what"] == "said" and r["d"] == d["n"]]
    return S[-1]["now"] if S else START


def visible_to(d, s):
    """The minute up to which stop s of a day is seen."""
    return minute(record.read("practice"), d) if d["part"] in SETS else d["cuts"][s]


def rules(M):
    """Where three famous rules stand now, by their words of lessons 11 and 16. A rule that has fired once has had its day."""
    out = {}
    for name, a, b, closes in (("the first quarter of an hour (a 5-minute close outside it)", 0, 15, True), ("School Run (the candle from 09:45 to 10:00)", 15, 30, False),
                               ("the first hour", 0, 60, False)):
        if len(M) < b:
            out[name] = "not known yet"
            continue
        top, low = max(x[2] for x in M[a:b]), min(x[3] for x in M[a:b])
        out[name] = "no signal yet, buy above %.2f, sell below %.2f" % (top, low)
        for m in range(b, len(M)):
            if closes and m % 5 != 4:
                continue
            up, down = (M[m][4] > top, M[m][4] < low) if closes else (M[m][2] > top, M[m][3] < low)
            if up or down:
                out[name] = "both sides in one minute, no trade" if up and down else "%s at %02d:%02d" % ("bought" if up else "sold", *divmod(570 + m, 60))
                break
    return out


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
        want = "hard" if part in SETS else O["practice"][len(rows_of(R, at[0], "practice"))] if part == "practice" else O["tests"][GRADES.index(at[1])] if at[2] == 1 else random.choice(GRADES)
        if part == "M and W":
            left = dict(SHAPES)
            for r in rows_of(R, MOVING, part):
                left[r["shape"]] -= 1
            kind = random.choice([k for k in left for _ in range(left[k])])
            day, cuts = shaped(kind)
        else:
            day, cuts = draw(want)
        if part in SETS:
            cuts = []
        d = record.add("practice", what="day", lesson=at[0], part=part, day=day, cuts=cuts, grade=want, **(dict(shape=kind) if part == "M and W" else {}))
    import chart
    import facts
    M = candles(d["day"], visible_to(d, s))
    path = os.path.join(record.FOLDER, "pictures", "old_%d_%d.png" % (d["n"], s + 1))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        chart.picture(path, "OLD CHART", M, "2001-01-03", SETS.get(part, at[0]))
    print("LESSON %d, %s. Look %d%s: %s" % (at[0], "practice" if part == "practice" else "live trading, %s" % part if part in SETS else "the chart beside the test, no answers until it is scored", s + 1, "" if part in SETS else " of %d" % len(d["cuts"]), path))
    print(facts.visible(M, SETS.get(part, at[0])))
    if part in SETS:
        p = book(record.read("practice"), d)
        q = p["pos"]
        print("The day so far: %+.0f dollars. %s" % (p["sum"] * DOLLARS, "Nothing is open: trade, or stay N minutes." if not q else "Open: %s from %.2f, stop %.2f, target %.2f, now %+.0f dollars: stay N minutes, or out." % (
            "up" if q["side"] > 0 else "down", q["entry"], q["stop"], q["take"], tests_gain(q, M[-1][4]) * DOLLARS)))
    if part == "famous rules":
        print("\n".join("The rule of %s: %s" % x for x in rules(M).items()))


def result(day, cut):
    """(move of the next hour in percent, the same way as the last hour?, the lowest and the highest on the way)."""
    M = candles(day, cut + NEXT)
    a, b, back = M[cut - 1][4], M[-1][4], M[max(0, cut - 1 - NEXT)][4]
    return round((b / a - 1) * 100, 3), 1 if a >= back else -1, [round((f(x[i] for x in M[cut:]) / a - 1) * 100, 2) for f, i in ((min, 3), (max, 2))]


def act(word, *a):
    """One step of the simulated day: trade up|down STOP TAKE, stay N, or out. The order fills at the first price of the next minute."""
    import facts
    import tests as T
    at, w = where()
    if at[0] != MOVING or not w or not w[0] or w[2]:
        raise SystemExit("REFUSED: no simulated day is waiting. python3 ai4/practice.py shows what is open.")
    d, s, _, part = w
    if not os.path.exists(os.path.join(record.FOLDER, "pictures", "old_%d_%d.png" % (d["n"], s + 1))):
        raise SystemExit("REFUSED: look at the chart first.")
    state = book(record.read("practice"), d)
    pos, cut, wait = state["pos"], visible_to(d, s), STEP
    words = a[3 if word == "trade" else 1 if word == "stay" else 0:]
    if word == "trade":
        side, stop, take = a[0], float(a[1]), float(a[2])
        if pos:
            raise SystemExit("REFUSED: a trade is open. stay, or out.")
        if side not in ("up", "down") or not T.FLOOR["QQQ"] <= stop <= T.WIDEST["QQQ"] or take < 2 * stop - 1e-9:
            raise SystemExit("REFUSED: up or down, a stop between 0.30 and 2, a target at least twice as far.")
        if state["best"] - state["sum"] + 1 > LIMIT + COSTS:
            raise SystemExit("REFUSED: the day's limit. A new trade could lose more than what is left. stay until the close.")
        if cut > T.LAST_IN:
            raise SystemExit("REFUSED: after 15:30 nothing new. stay until the close.")
    elif word == "stay":
        wait = int(a[0])
        if not 5 <= wait <= 360:
            raise SystemExit("REFUSED: stay 5 to 360 minutes.")
    elif word == "out" and not pos:
        raise SystemExit("REFUSED: nothing is open. trade or stay.")
    if any(len(x.split()) < 5 for x in words):
        raise SystemExit("REFUSED: at least 5 words each.")
    M = candles(d["day"], cut)
    for x in words:
        facts.checked(x, "practice", world(M))
    B, end, done = candles(d["day"], 390), min(cut + wait, T.FLAT), []

    def close(price, held, how):
        r = T.gain(pos, price)
        t = dict(at=pos["at"], side=pos["side"], stop=pos["pct"][0], take=pos["pct"][1], held=held)
        done.append(dict(t, r=round(r, 3), how=how, out=price, same=others(d["day"], t, part)))
        state["sum"] = round(state["sum"] + r, 3)
        state["best"] = max(state["best"], state["sum"])

    if word == "trade":
        o = B[cut][1]
        x = 1 if side == "up" else -1
        pos = dict(side=x, entry=o, at=cut, risk=o * stop / 100, pct=[stop, take], stop=round(o * (1 - x * stop / 100), 4), take=round(o * (1 + x * take / 100), 4))
    elif word == "out":
        close(B[cut][1], cut - pos["at"], "out by my word")
        pos = None
    had = pos
    for m in range(cut, end):
        if not pos:
            if had:                                        # a trade that ends wakes me at the next full 5 minutes
                end = min(T.FLAT, (m + 4) // 5 * 5)
            break
        x, (_, o, h, lo, c, _v) = pos["side"], B[m]
        if x * ((lo if x > 0 else h) - pos["stop"]) <= 0:     # stop and target in one minute: the stop counts
            close(min(o, pos["stop"]) if x > 0 else max(o, pos["stop"]), None, "stop")
            pos = None
        elif x * ((h if x > 0 else lo) - pos["take"]) >= 0:
            close(pos["take"], None, "target")
            pos = None
        else:
            state["best"] = max(state["best"], round(state["sum"] + T.gain(pos, c), 3))
    if pos and end == T.FLAT:
        close(B[T.FLAT][1], None, "15:54, everything closed")
        pos = None
    record.add("practice", what="said", d=d["n"], lesson=MOVING, part=part, stop=s + 1, now=end, grade=d["grade"], word=word, said=list(a), pos=pos, closed=done, sum=state["sum"], best=state["best"],
               **(dict(rules=rules(M)) if part == "famous rules" else {}))
    for x in done:
        print("closed at %.2f, %s: %+.0f dollars (as if %d were at risk, cost taken off)" % (x["out"], x["how"], x["r"] * DOLLARS, DOLLARS))
    if end < OVER:
        return print("saved. The chart runs on: python3 ai4/practice.py")
    print("saved. The day is over: %+.0f dollars." % (state["sum"] * DOLLARS))
    if part == "M and W":
        kind, m = shape(next(b for x, b, _ in stored(int(d["day"][:4])) if x.isoformat() == d["day"]))
        print("By the words of lesson 11 this day had no M and no W." if m is None else "By the words of lesson 11 the first shape was %s %s; it closed beyond its neckline at %02d:%02d." % (
            "an" if kind == "M" else "a", kind, *divmod(570 + m, 60)))
    print('Now: python3 ai4/practice.py learned "what I read well, what fooled me"')


def book(R, d):
    """The simulated account of one day: the open trade, the sum and the best point, in risks."""
    S = [r for r in R if r["what"] == "said" and r["d"] == d["n"]]
    return {k: S[-1][k] for k in ("pos", "sum", "best")} if S else dict(pos=None, sum=0, best=0)


@functools.lru_cache(maxsize=None)
def alike(year, kind):
    """The days of a year that are chosen like mine: hard ones, and for the shapes those where the same shape was still ahead at 09:50."""
    P = [(x, b) for x, b in plain_days(year) if grade(b, STOPS[0][1]) == "hard"]
    if kind:
        Z = [(x, b, *shape(b)) for x, b in P]
        P = [(x, b) for x, b, k, m in Z if k == kind and (m is None or START + 10 <= m <= 340)]
    return P


def others(day, t, part):
    """What the same ticket brought on 20 other days of that year chosen the same way, on average: what the reading of this chart must beat."""
    import numpy as np
    import tests as T
    year = int(day[:4])
    kind = shape(next(b for x, b in plain_days(year) if x == day))[0] if part == "M and W" else None
    P = [b for x, b in alike(year, kind) if x != day]
    P = random.Random(day + str(t["at"])).sample(P, min(len(P), T.COPIES))
    return round(sum(T.ticket(np.array([b[:4] for b in x]), t) for x in P) / len(P), 3)


def traded(R):
    """Lines for the scores of the simulated days."""
    L = []
    for part in SETS:
        X = [r for r in R if r["what"] == "said" and r["part"] == part]
        T = [c for r in X for c in r["closed"]]
        if X:
            L.append("| %s | %d | %d | %d | %+.0f | %+.0f |" % (part, len({r["d"] for r in X}), len(T), sum(t["r"] > 0 for t in T), sum(t["r"] for t in T) * DOLLARS, sum(t["same"] for t in T) * DOLLARS))
    return L and ["", "| Live trading, simulated | Days | Trades | Won | Dollars, as if %d at risk | The same tickets on other days |" % DOLLARS, "|---|---|---|---|---|---|"] + L + [
        "- A few days say nothing about skill. The last column is what the same tickets bring on other days that were chosen the same way, without reading the chart."]


def say(side, sure, see, against):
    import facts
    at, w = where()
    if at[0] == MOVING:
        raise SystemExit("REFUSED: here I trade. trade up|down STOP TAKE, stay N, or out.")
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
    facts.checked(text, "practice", world(candles(d["day"], 390 if w[3] in SETS else d["cuts"][s - 1] + NEXT)))
    record.add("practice", what="learned", said=w[2]["n"], text=text)
    print("saved. The next chart: python3 ai4/practice.py")


def left(at):
    """What must still be done here before the questions of this test may be answered, or None."""
    w = open_now(at)
    return None if not w else "first the practice of this lesson" if w[3] == "practice" or w[3] in SETS else "first the chart beside this test"


def table(scored, R=None):
    """Lines for the scores. scored: the tests whose score is known, {(lesson, "easy 1")}; an open test stays silent."""
    from math import comb
    R = record.read("practice") if R is None else R
    S = [r for r in R if r["what"] == "said" and (r["part"] == "practice" or (r["lesson"], r["part"]) in scored)]
    if not S:
        return traded(R)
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
    return L + traded(R)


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
        elif (a[0], len(a)) in (("trade", 6), ("stay", 3), ("out", 2)):
            act(*a)
        elif a[0] == "learned" and len(a) == 2:
            learned(a[1])
        elif a == ["scores"]:
            import exam
            print("\n".join(table(exam.scored())) or "nothing yet")
        else:
            sys.exit(__doc__)
    except save.Stop as e:
        sys.exit("NOT NOW: %s" % e)
