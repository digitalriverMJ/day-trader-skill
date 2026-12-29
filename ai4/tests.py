"""AI4's test runner. It counts every idea, hides the last half year, always takes costs, and writes the result itself.

  python3 ai4/tests.py idea FILE.py "name" "my guess, before the test"    saves the rules; every version is a new idea
  python3 ai4/tests.py run N          practice: 2016-2018 and 2021 to June 2026
  python3 ai4/tests.py final N        the hidden half year (from July 2026): one look, only after practice passed
  python3 ai4/tests.py drop N "why"   a dropped idea still counts
  python3 ai4/tests.py show

FILE.py holds decide(bars, position, before). It is called once a minute with what is known at that minute:
  bars      today's finished minutes [(minute, open, high, low, close, volume)]; minute 0 is 09:30
  position  None, or {"side", "entry", "minutes", "r"} (r = gain now, in risks)
  before    the day before: {"open", "high", "low", "close", "weekday"} (weekday is today's), or None
Prices are scaled so that yesterday's close is 100, and no date is given: a test must not run on memory of the news.
It answers None, "exit", or {"side": 1 or -1, "stop": percent, "take": percent or None}. The order is filled at the next
minute's first price. The stop is assumed to come before the take in the same minute. No entry after 15:30, flat 15:54.

A pass is a filter, not proof. Only live paper trades decide."""
import datetime as D
import hashlib
import json
import os
import random
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402
from box import Box  # noqa: E402

PRICES = os.environ.get("AI4_PRICES") or os.path.join(os.path.dirname(os.path.dirname(HERE)), "ai4-prices")
BLIND = D.date(2026, 7, 1)                                 # a model may know older markets by heart; 2019-2020 stay closed
PRACTICE = [(y, None, BLIND) for y in (2016, 2017, 2018, 2021, 2022, 2023, 2024, 2025, 2026)]
HIDDEN = [(2026, BLIND, None)]
COST = .01                                                 # percent, each way: about 7 cents a share at 675
LAST_IN, FLAT = 360, 384                                   # 15:30 and 15:54
TRADES, PER_DOLLAR, LUCK = 100, 1.20, .05                  # what a practice pass needs
FEW = 30                                                   # trades in the hidden half year: it is only about 125 days
MONTH = 8                                                  # new ideas a month


def days(years):
    ny, out = ZoneInfo("America/New_York"), {}
    for y, since, until in years:
        for b in json.load(open(os.path.join(PRICES, "QQQ-1min-%d.json" % y))):
            t = D.datetime.fromtimestamp(b[0], ny)
            m = t.hour * 60 + t.minute - 570
            if since and t.date() < since or until and t.date() >= until:
                continue
            if 0 <= m < 390:
                out.setdefault(t.date(), {})[m] = b[1:6]
    full, last = [], None
    for d in sorted(out):
        x = out[d]
        if len(x) >= 380 and 0 in x:                       # short days are left out; a missing minute repeats the last price
            bars = []
            for m in range(390):
                bars.append(x[m] if m in x else [bars[-1][3]] * 4 + [0])
            if last and (d - last[0]).days < 6:
                full.append((d, bars, last[1]))
            last = (d, bars)
    return full


def play(source, years):
    """Every trade as (day, gain in risks after cost)."""
    box, trades = Box(source), []
    try:
        for d, bars, y in days(years):
            k = 100 / y[-1][3]
            bars = [[round(v * k, 4) for v in b[:4]] + [b[4]] for b in bars]
            before = dict(open=y[0][0] * k, high=max(b[1] for b in y) * k, low=min(b[2] for b in y) * k, close=100., weekday=d.weekday())
            box.ask(["day", before])
            pos, want = None, None
            for m, (o, h, lo, c, v) in enumerate(bars[:FLAT + 1]):
                if pos and (want == "exit" or m == FLAT):
                    trades.append((d, gain(pos, o)))
                    pos = None
                elif not pos and isinstance(want, dict) and m <= LAST_IN:
                    s, risk = want["side"], o * want["stop"] / 100
                    pos = dict(side=s, entry=o, at=m, risk=risk, stop=o - s * risk, take=o + s * o * want["take"] / 100 if want.get("take") else None)
                if pos:
                    s = pos["side"]
                    out = None
                    if s * ((lo if s > 0 else h) - pos["stop"]) <= 0:
                        out = min(o, pos["stop"]) if s > 0 else max(o, pos["stop"])
                    elif pos["take"] and s * ((h if s > 0 else lo) - pos["take"]) >= 0:
                        out = pos["take"]
                    if out is not None:
                        trades.append((d, gain(pos, out)))
                        pos = None
                if m == FLAT:
                    break
                want = box.ask(["bar", [m, o, h, lo, c, v], pos and dict(side=pos["side"], entry=pos["entry"], minutes=m - pos["at"], r=pos["side"] * (c - pos["entry"]) / pos["risk"])])
                if want not in (None, "exit"):
                    ok = isinstance(want, dict) and want.get("side") in (1, -1) and isinstance(want.get("stop"), (int, float)) and .05 <= want["stop"] <= 2
                    ok = ok and (want.get("take") is None or isinstance(want["take"], (int, float)) and 0 < want["take"] <= 10)
                    if not ok:
                        raise RuntimeError("answer not understood: %s" % str(want)[:200])
    finally:
        box.close()
    return trades


def gain(pos, price):
    return (pos["side"] * (price - pos["entry"]) - (pos["entry"] + price) * COST / 100) / pos["risk"]


def judge(trades, least=TRADES):
    won, lost = sum(g for _, g in trades if g > 0), -sum(g for _, g in trades if g <= 0)
    by = {}
    for d, g in trades:
        by[d] = by.get(d, 0) + g
    v, rnd = list(by.values()), random.Random(1)
    worse = sum(sum(rnd.choices(v, k=len(v))) <= 0 for _ in range(4000)) / 4000 if v else 1
    top = low = x = 0
    for _, g in trades:
        x += g
        top = max(top, x)
        low = max(low, top - x)
    r = dict(trades=len(trades), per_dollar=round(won / lost, 3) if lost else None, total_r=round(won - lost, 1),
             worst_fall_r=round(low, 1), luck=round(worse, 4))
    r["passed"] = bool(len(trades) >= least and lost and won / lost >= PER_DOLLAR and worse <= LUCK)
    return r


def idea(path, name, guess):
    ideas = os.path.join(os.path.dirname(os.path.realpath(record.FOLDER)), "ideas")
    path = os.path.realpath(path)
    if not path.startswith(ideas + os.sep) or not path.endswith(".py") or os.path.getsize(path) > 50000:
        raise SystemExit("REFUSED: the rules must be a small .py file in the ideas folder.")   # not a price file or a key
    source = open(path).read()
    code = hashlib.sha256(source.encode()).hexdigest()
    if len(guess.split()) < 8:
        raise SystemExit("REFUSED: write your guess first, at least 8 words.")

    def room(rows):
        if any(r["code"] == code for r in rows):
            raise SystemExit("REFUSED: these exact rules are already idea %d." % next(r["n"] for r in rows if r["code"] == code))
        month = D.datetime.now(D.timezone.utc).isoformat()[:7]
        if sum(r["t"][:7] == month for r in rows) >= MONTH:
            raise SystemExit("REFUSED: %d ideas this month already. Improve what you know, or wait." % MONTH)
    r = record.add("ideas", room, name=name, guess=guess, code=code, source=source)
    print("idea %d saved. Ideas since day one: %d" % (r["n"], r["n"]))


def go(n, hidden):
    n = int(n)
    ideas, done = record.read("ideas"), [r for r in record.read("results") if r["idea"] == n]
    if not 1 <= n <= len(ideas):
        raise SystemExit("no idea %d" % n)
    kind = "final" if hidden else "practice"
    if any(r["kind"] == kind for r in done):
        raise SystemExit("REFUSED: idea %d has had its %s test. A change is a new idea." % (n, kind))
    if hidden and not any(r["kind"] == "practice" and r.get("passed") for r in done):
        raise SystemExit("REFUSED: the hidden half year opens only after practice is passed.")
    if hidden:                                             # the look is used up before it starts: a crash does not give it back
        record.add("opened", lambda rows: rows and any(r["idea"] == n for r in rows) and sys.exit("REFUSED: already opened."), idea=n)
    try:
        r = judge(play(ideas[n - 1]["source"], HIDDEN if hidden else PRACTICE), FEW if hidden else TRADES)
    except RuntimeError as e:
        r = dict(passed=False, error="the strategy stopped" if hidden else str(e)[:600])   # no hidden prices in an error
    record.add("results", idea=n, kind=kind, **r)
    print("idea %d, %s: %s" % (n, kind, json.dumps(r)))
    print("Ideas so far: %d. By luck alone about %.1f of them would pass one test." % (len(ideas), LUCK * len(ideas)))


def drop(n, why):
    if not 1 <= int(n) <= len(record.read("ideas")):
        raise SystemExit("no idea %s" % n)
    record.add("results", idea=int(n), kind="dropped", why=why, passed=False)
    print("idea %s dropped. It still counts." % n)


def show():
    res = record.read("results")
    for i in record.read("ideas"):
        print("%d %s: %s" % (i["n"], i["name"], "; ".join("%s %s" % (r["kind"], "PASSED" if r["passed"] else "failed") for r in res if r["idea"] == i["n"]) or "not tested"))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["idea"] and len(a) == 4:
        idea(*a[1:])
    elif a[:1] in (["run"], ["final"]) and len(a) == 2 and a[1].isdigit():
        go(a[1], a[0] == "final")
    elif a[:1] == ["drop"] and len(a) == 3 and a[1].isdigit():
        drop(*a[1:])
    elif a == ["show"]:
        show()
    else:
        sys.exit(__doc__)
