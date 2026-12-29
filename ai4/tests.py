"""AI4's test runner. It counts every idea, hides the last half year, always takes costs, and writes the result itself.

  python3 ai4/tests.py idea FILE.py "name" "my guess, before the test" "own"      saves the rules; every version is a new idea.
                                      Instead of "own": "copy of W2 card name" for a yardstick, never traded,
                                      or "from N: what I changed and why that is better", N = the yardstick
  python3 ai4/tests.py run N          practice: 2016-2018 and 2021 to June 2026
  python3 ai4/tests.py final N        the hidden half year (from July 2026): one look, only after practice passed.
                                      It answers yes or no. It can only catch a disaster. It proves nothing
  python3 ai4/tests.py drop N "why"   a dropped idea still counts
  python3 ai4/tests.py show

FILE.py holds decide(bars, position, before). It is called once a minute with what is known at that minute:
  bars      today's finished minutes [(minute, open, high, low, close, volume)]; minute 0 is 09:30
  position  None, or {"side", "entry", "minutes", "r"} (r = gain now, in risks)
  before    the day before: {"open", "high", "low", "close", "weekday"} (weekday is today's), or None
Prices are scaled so that yesterday's close is 100, and no date is given: a test must not run on memory of the news.
It answers None, "exit", or {"side": 1 or -1, "stop": percent, "take": percent or None}. The stop is 0.30 to 2 and the
take at least twice the stop, as in real trades. Only a yardstick, which is never traded, may keep its own. The order is filled at the next
minute's first price. The stop is assumed to come before the take in the same minute. No entry after 15:30, flat 15:54.

What a practice pass needs, all of it:
  trades on 100 different days; $1.20 won for each $1 lost; still a gain without its five best days
  more than buying each of those days at the open and holding to 15:54 (a day with two trades counts their average)
  a total gain larger than its worst fall
  more than the same tickets on other days: every trade is repeated at the same minute, side, stop and take on 20 other
  days nearby. A rule that only rides a rising market, or one that always does the same thing, beats nothing here
  and a chance of luck under 5 percent divided by the number of ideas so far. The chance is counted by redrawing whole
  days from the idea's own trades 20,000 times, not from a formula.
A rule built on round prices can fail here for the wrong reason, because the prices are scaled.
A pass is a filter, not proof. Only live paper trades decide."""
import datetime as D
import hashlib
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402
from box import Box  # noqa: E402

PRICES = os.environ.get("AI4_PRICES") or os.path.join(os.path.dirname(os.path.dirname(HERE)), "ai4-prices")
BLIND = D.date(2026, 7, 1)                                 # a model may know older markets by heart; 2019-2020 stay closed
PRACTICE = [(y, None, BLIND) for y in (2016, 2017, 2018, 2021, 2022, 2023, 2024, 2025, 2026)]
HIDDEN = [(2026, BLIND, None)]
COST = .01                                                 # percent, each way: about 7 cents a share at 675
SYMBOL = "QQQ"                                             # the only one tested here so far. A TQQQ test sets this first
FLOOR, WIDEST = dict(QQQ=.30, TQQQ=.90), dict(QQQ=2, TQQQ=3)  # percent: the smallest and the widest stop, the same as in gate.py
LAST_IN, FLAT = 360, 384                                   # 15:30 and 15:54
DAYS, PER_DOLLAR, LUCK, BEST = 100, 1.20, .05, 5           # what a practice pass needs
FEW = 30                                                   # trades in the hidden half year: enough to see a disaster only
COPIES, NEAR, DRAWS = 20, 120, 20000                       # the same tickets on other days; days either side; redraws
MONTH = 8                                                  # new ideas a month


def days(years):
    ny, out = ZoneInfo("America/New_York"), {}
    for y, since, until in years:
        for b in json.load(open(os.path.join(PRICES, "%s-1min-%d.json" % (SYMBOL, y)))):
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


def play(source, years, copy=False):
    """Every trade: day, gain in risks and in percent, and its ticket. With them, every day's prices for the comparison."""
    box, trades, table = Box(source), [], {}
    try:
        for d, bars, y in days(years):
            k = 100 / y[-1][3]
            bars = [[round(v * k, 4) for v in b[:4]] + [b[4]] for b in bars]
            table[d] = np.array([b[:4] for b in bars])
            before = dict(open=y[0][0] * k, high=max(b[1] for b in y) * k, low=min(b[2] for b in y) * k, close=100., weekday=d.weekday())
            box.ask(["day", before])
            pos, want = None, None
            for m, (o, h, lo, c, v) in enumerate(bars[:FLAT + 1]):
                if pos and (want == "exit" or m == FLAT):
                    trades.append(line(d, pos, o, m - pos["at"] if want == "exit" else None))
                    pos = None
                elif not pos and isinstance(want, dict) and m <= LAST_IN:
                    s, risk = want["side"], o * want["stop"] / 100
                    pos = dict(side=s, entry=o, at=m, risk=risk, pct=(want["stop"], want.get("take")), stop=o - s * risk, take=o + s * o * want["take"] / 100 if want.get("take") else None)
                if pos:
                    s = pos["side"]
                    out = None
                    if s * ((lo if s > 0 else h) - pos["stop"]) <= 0:
                        out = min(o, pos["stop"]) if s > 0 else max(o, pos["stop"])
                    elif pos["take"] and s * ((h if s > 0 else lo) - pos["take"]) >= 0:
                        out = pos["take"]
                    if out is not None:
                        trades.append(line(d, pos, out, None))
                        pos = None
                if m == FLAT:
                    break
                want = box.ask(["bar", [m, o, h, lo, c, v], pos and dict(side=pos["side"], entry=pos["entry"], minutes=m - pos["at"], r=pos["side"] * (c - pos["entry"]) / pos["risk"])])
                if want not in (None, "exit"):
                    ok = isinstance(want, dict) and want.get("side") in (1, -1) and isinstance(want.get("stop"), (int, float)) and (.05 if copy else FLOOR[SYMBOL]) <= want["stop"] <= WIDEST[SYMBOL]
                    ok = ok and (want.get("take") is None or isinstance(want["take"], (int, float)) and (0 if copy else 2 * want["stop"] - 1e-9) < want["take"] <= 10)
                    if not ok:
                        raise RuntimeError("answer not understood, or a stop not between %.2f and %d, or a take under twice the stop: %s" % (FLOOR[SYMBOL], WIDEST[SYMBOL], str(want)[:200]))
    finally:
        box.close()
    return trades, table


def gain(pos, price):
    return (pos["side"] * (price - pos["entry"]) - (pos["entry"] + price) * COST / 100) / pos["risk"]


def line(d, pos, price, held):
    return dict(day=d, r=gain(pos, price), pct=gain(pos, price) * pos["pct"][0], at=pos["at"], side=pos["side"], stop=pos["pct"][0],
                take=pos["pct"][1], held=held)


def ticket(p, t):
    """The gain in risks of one ticket on another day's prices (p: open, high, low, close by minute), same rules."""
    a, s, entry = t["at"], t["side"], p[t["at"], 0]
    end = min(a + t["held"], FLAT) if t["held"] else FLAT
    risk = entry * t["stop"] / 100
    stop, take = entry - s * risk, entry + s * entry * t["take"] / 100 if t["take"] else None
    o, bad, good = p[a:end, 0], p[a:end, 2 if s > 0 else 1], p[a:end, 1 if s > 0 else 2]
    hit = np.flatnonzero(s * (bad - stop) <= 0)
    won = np.flatnonzero(s * (good - take) >= 0) if take else hit[:0]
    if len(hit) and (not len(won) or hit[0] <= won[0]):
        out = min(o[hit[0]], stop) if s > 0 else max(o[hit[0]], stop)
    else:
        out = take if len(won) else p[end, 0]
    return gain(dict(side=s, entry=entry, risk=risk), out)


def luck(by):
    """How often whole days, redrawn from these, add up to nothing or less."""
    v, rnd = np.array(list(by.values())), np.random.default_rng(1)
    if not len(v):
        return 1.0
    bad = sum(int((v[rnd.integers(0, len(v), (500, len(v)))].sum(1) <= 0).sum()) for _ in range(DRAWS // 500))
    return (bad + 1) / (DRAWS + 1)                         # never zero: 20,000 draws cannot show "impossible"


def judge(trades, table, ideas=1, hidden=False):
    r = [t["r"] for t in trades]
    won, lost = sum(x for x in r if x > 0), -sum(x for x in r if x <= 0)
    all_days, by, more = sorted(table), {}, {}
    where, rnd = {d: i for i, d in enumerate(all_days)}, np.random.default_rng(2)
    for t in trades:
        i = where[t["day"]]
        near = [k for k in range(max(0, i - NEAR), min(len(all_days), i + NEAR + 1)) if k != i]
        same = np.mean([ticket(table[all_days[k]], t) for k in rnd.choice(near, COPIES)]) if near else 0
        by[t["day"]] = by.get(t["day"], 0) + t["r"]
        more[t["day"]] = more.get(t["day"], 0) + t["r"] - same
    hold = sum((table[d][FLAT, 0] / table[d][0, 0] - 1) * 100 - 2 * COST for d in by)
    each = {}
    for t in trades:
        each.setdefault(t["day"], []).append(t["pct"])
    top = low = x = 0
    for g in r:
        x += g
        top = max(top, x)
        low = max(low, top - x)
    out = dict(trades=len(r), days=len(by), per_dollar=round(won / lost, 3) if lost else None, total_r=round(won - lost, 1),
               worst_fall_r=round(low, 1), without_best_days_r=round(sum(sorted(by.values())[:-BEST]), 1),
               percent_a_day_summed=round(float(sum(np.mean(v) for v in each.values())), 2), open_to_flat_percent=round(float(hold), 2))
    ratio = won / lost if lost else 99 if won else 0
    if hidden:                                             # too few trades to say more than this
        ok = bool(len(r) >= FEW and ratio >= 1)            # no numbers: they would tell AI4 about the hidden prices
        return dict(passed=ok, means="no disaster seen, and nothing proven" if ok else "it lost, or traded too little to say")
    out.update(luck=round(luck(by), 5), more_than_same_tickets_r=round(float(sum(more.values())), 1), luck_against_them=round(luck(more), 5),
               ideas=ideas, bar=round(LUCK / ideas, 5))
    out["passed"] = bool(len(by) >= DAYS and ratio >= PER_DOLLAR and out["without_best_days_r"] > 0 and out["percent_a_day_summed"] > out["open_to_flat_percent"]
                         and out["total_r"] > out["worst_fall_r"]
                         and max(out["luck"], out["luck_against_them"]) <= out["bar"])
    return out


def idea(path, name, guess, base):
    ideas = os.path.join(os.path.dirname(os.path.realpath(record.FOLDER)), "ideas")
    path = os.path.realpath(path)
    if not path.startswith(ideas + os.sep) or not path.endswith(".py") or os.path.getsize(path) > 50000:
        raise SystemExit("REFUSED: the rules must be a small .py file in the ideas folder.")   # not a price file or a key
    source = open(path).read()
    code = hashlib.sha256(source.encode()).hexdigest()
    if len(guess.split()) < 8:
        raise SystemExit("REFUSED: write your guess first, at least 8 words.")

    first = re.match(r"from (\d+): ", base)
    if not (base == "own" or re.match(r"copy of W[1236] .", base) or first and len(base.split()) >= 12):
        raise SystemExit('REFUSED: say where it comes from: "own"; "copy of W2 card name" for a yardstick; or "from N: what I '
                         'changed and why that should be better", at least 12 words. A card that is not changed is not mine.')
    if first and not any(r["idea"] == int(first[1]) for r in record.read("runs")):
        raise SystemExit("REFUSED: test idea %s first. A change is measured against the original's own trades." % first[1])

    def room(rows):
        if any(r["code"] == code for r in rows):
            raise SystemExit("REFUSED: these exact rules are already idea %d." % next(r["n"] for r in rows if r["code"] == code))
        month = D.datetime.now(D.timezone.utc).isoformat()[:7]
        if sum(r["t"][:7] == month and not yardstick(r) for r in rows) >= MONTH and not base.startswith("copy "):
            raise SystemExit("REFUSED: %d ideas this month already. Improve what you know, or wait." % MONTH)
    r = record.add("ideas", room, name=name, guess=guess, base=base, code=code, source=source)
    print("idea %d saved. Ideas since day one: %d" % (r["n"], r["n"]))


def yardstick(r):
    return r.get("base", "").startswith("copy ")


def compared(new, old, bar):
    """Is the change real, and is it better? By the trades, on the same days, never by the words."""
    was = {(d, at): (side, stop) for d, at, side, stop, _ in old}
    same = [(x, was[x[0], x[1]]) for x in new if (x[0], x[1]) in was]
    alike = sum(x[2] == o[0] and abs(x[3] - o[1]) <= .1 * o[1] for x, o in same)
    by = {}
    for rows, sign in ((new, 1), (old, -1)):
        for x in rows:
            by[x[0]] = by.get(x[0], 0) + sign * x[4]
    out = dict(entries_in_the_same_minute=round(len(same) / len(new), 3) if new else 1, of_those_alike=round(alike / len(same), 3) if same else 0,
               better_by_r=round(sum(by.values()), 1), better_luck=round(luck(by), 5))
    out["changed"] = bool(new and len(same) < len(new) / 2 and alike <= len(same) / 2)
    out["better"] = bool(out["better_by_r"] > 0 and out["better_luck"] <= bar)
    return out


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
    base, runs = ideas[n - 1].get("base", ""), []
    if hidden and yardstick(ideas[n - 1]):
        raise SystemExit("REFUSED: a yardstick is never taken further.")
    if hidden:                                             # the look is used up before it starts: a crash does not give it back
        record.add("opened", lambda rows: rows and any(r["idea"] == n for r in rows) and sys.exit("REFUSED: already opened."), idea=n)
    record.add("started", idea=n, kind=kind)               # a test that dies leaves this line without a result
    count = sum(not yardstick(x) for x in ideas) or 1
    try:
        trades, table = play(ideas[n - 1]["source"], HIDDEN if hidden else PRACTICE, yardstick(ideas[n - 1]))
        r = judge(trades, table, count, hidden)
        if not hidden:
            runs = [[t["day"].isoformat(), t["at"], t["side"], t["stop"], round(float(t["r"]), 4)] for t in trades]
            if base.startswith("from "):
                k = int(re.match(r"from (\d+)", base)[1])
                r.update(compared(runs, next(x["trades"] for x in record.read("runs") if x["idea"] == k), r["bar"]))
                r["passed"] = r["passed"] and r["changed"] and r["better"]
    except (Exception, SystemExit) as e:                   # whatever went wrong, the result is written
        r = dict(passed=False, error="the test stopped" if hidden else repr(e)[:600])      # no hidden prices in an error
    if not hidden and "error" not in r:
        record.add("runs", idea=n, trades=runs)            # a later change is measured against these
    record.add("results", idea=n, kind=kind, **r)
    print("idea %d, %s: %s" % (n, kind, json.dumps(r)))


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
    if a[:1] == ["idea"] and len(a) == 5:
        idea(*a[1:])
    elif a[:1] in (["run"], ["final"]) and len(a) == 2 and a[1].isdigit():
        go(a[1], a[0] == "final")
    elif a[:1] == ["drop"] and len(a) == 3 and a[1].isdigit():
        drop(*a[1:])
    elif a == ["show"]:
        show()
    else:
        sys.exit(__doc__)
