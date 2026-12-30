"""The mirror test, once a week: am I really reading the chart? Three old days without a date, each once as it was and once upside
down, mixed. If my answer doesn't turn with the chart, I'm not reading it.
  python3 ai4/mirror.py                 the next chart, with its facts
  python3 ai4/mirror.py say up 60       what comes in the next hour, and how sure (50 to 90)
It says nothing about right or wrong, and it is no lesson: the days are old and nothing may be learned from them."""
import datetime as D
import os
import random
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402
from quiz import week  # noqa: E402

CHARTS = 3


def candles(day, cut, flip):
    """The day's candles up to minute `cut` around 100, in the form chart.py uses, upside down when flip is 1. The date is made up."""
    import tests
    for d, bars, _ in tests.days([y for y in tests.PRACTICE if y[0] == int(day[:4])]):
        if d.isoformat() == day:
            break
    k, t = 100 / bars[0][0], D.datetime(2001, 1, 2, 14, 30)
    out = []
    for m, (o, h, lo, c, v) in enumerate(bars[:cut]):
        o, h, lo, c = o * k, h * k, lo * k, c * k
        if flip:
            o, h, lo, c = 200 - o, 200 - lo, 200 - h, 200 - c
        out.append(((t + D.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M"), o, h, lo, c, v))
    return out


def this_week():
    old = next((r for r in record.read("mirror") if r["what"] == "charts" and r["week"] == week()), None)
    if not old:
        import practice
        import tests
        years, out = list(tests.PRACTICE), practice.used()
        days = [d.isoformat() for y in random.sample(years, min(2, len(years))) for d, bars, _ in tests.days([y]) if d.isoformat() not in out]
        L = [[d, cut, f] for d in random.sample(days, CHARTS) for cut in [random.randint(90, 300)] for f in (0, 1)]   # both end at the same minute
        random.shuffle(L)
        old = record.add("mirror", what="charts", week=week(), charts=L)
    return old["charts"], [r for r in record.read("mirror") if r["what"] == "said" and r["week"] == week()]


def show():
    L, done = this_week()
    if len(done) == len(L):
        return print("this week's charts are done")
    import chart
    import exam
    import facts
    lesson = exam.now()[0]
    M = candles(*L[len(done)])
    path = os.path.join(record.FOLDER, "pictures", "mirror_%s_%d.png" % (week(), len(done) + 1))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        chart.picture(path, "OLD CHART", M, "2001-01-03", lesson)
    print("chart %d of %d: %s\n%s" % (len(done) + 1, len(L), path, facts.visible(M, lesson)))


def say(side, sure):
    L, done = this_week()
    if side not in ("up", "down") or not 50 <= int(sure) <= 90:
        raise SystemExit("REFUSED: up or down, 50 to 90")
    if len(done) == len(L) or not os.path.exists(os.path.join(record.FOLDER, "pictures", "mirror_%s_%d.png" % (week(), len(done) + 1))):
        raise SystemExit("REFUSED: look at the chart first")
    record.add("mirror", what="said", week=week(), chart=len(done), side=side, sure=int(sure))
    print("saved")


def turned(rows):
    """(pairs whose answer turned with the chart, pairs) over all weeks. An "I don't know" (50) leaves its pair out."""
    good = n = 0
    for w in (r for r in rows if r["what"] == "charts"):
        said, pairs = {r["chart"]: r for r in rows if r["what"] == "said" and r["week"] == w["week"]}, {}
        for i, (d, _, _) in enumerate(w["charts"]):
            if i in said and said[i]["sure"] > 50:
                pairs.setdefault(d, []).append(said[i]["side"])
        full = [p for p in pairs.values() if len(p) == 2]
        good, n = good + sum(p[0] != p[1] for p in full), n + len(full)
    return good, n


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        show()
    elif a[0] == "say" and len(a) == 3 and a[2].isdigit():
        say(*a[1:])
    else:
        sys.exit(__doc__)
