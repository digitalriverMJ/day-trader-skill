"""Strategy batch 26: month-end pension rebalancing on QQQ (Jose, 4 Dec 2026: "keep looking for strategies
for QQQ"). Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, from search summaries; the paper's own pages are blocked here): Harvey, Mazzoleni and
Melone, "The Unintended Consequences of Rebalancing" (NBER w33554, 2025; revised 2026). When stocks have
outperformed bonds during the month, pension and balanced funds sell stocks to rebalance; the "Calendar"
signal peaks in the last four days of the month; a one-standard-deviation signal moves next-day equity
returns by about 16-17 bps; stronger at quarter ends. The mechanism is a known, recurring flow. The
exact signal below is my reading of that description (Judgment): the paper's details could not be read.

M1  On each of the last 4 trading days of a month: D = SPY's total return month to date minus AGG's
    (aggregate bonds), from the previous month's last close to YESTERDAY's close (Yahoo adjusted closes,
    known before the open). D > 0 -> short QQQ at the 09:30 open, cover at the close; D < 0 -> long.
    1x. Daily open/close data (Yahoo, checked against our 1-minute data), Oct 2003 - Nov 2026.
Sensitivity (neighbours, not a choice; all must be positive for a pass): M1-IEF (7-10 year Treasuries
    instead of AGG); M1-2 (last 2 days only); M1-6 (last 6 days); M1-thr (only when |D| > 2%).
Information: M1-Q quarter-end months only; the overnight leg (yesterday's close to today's open, not
    tradable under the same-day rule); on 1-minute bars 2016-2026, the same signal from 09:30 to 15:00 and
    from 15:00 to the close (rebalancing trades are often done into the close); early-close days skipped
    in that split.
Travel: M1 on SPY (the paper's market).
Controls: C-long (same days, always long QQQ: the turn-of-month calendar effect); C-placebo (the same
    signal on trading days 6 to 9 before month end, where the paper says the effect is weak); C-coin (same
    days, random side, seed 26).
Power check, written before the run: with QQQ's daily open-to-close spread of about 1.3% and about 1,100
    trades, a true edge of 10 bps a trade gives an expected t of about 2.6 over 2003-2026, and about 1.0
    over 2023+ (about 190 trades). So an edge of the reported size will most likely fail the 2023+ gate
    even if it is real. If M1 fails only on that gate, it is recorded as an underpowered near miss and is
    NOT proposed; the gates are Jose's to change, not mine.
Gates (unchanged): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over the full sample;
    2016-2026 positive; 2023+ positive with t >= 2; beats C-long and C-placebo; positive on SPY.
"""
import datetime
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402

ROOT = ie.ROOT
START, END = datetime.date(2003, 10, 1), datetime.date(2026, 11, 30)


def yd(sym):
    raw = json.load(open(os.path.join(ROOT, "yahoo", sym + ".json")))
    return {datetime.date.fromisoformat(k): v for k, v in raw.items()}


def month_days(cal):
    by = {}
    for d in cal:
        by.setdefault((d.year, d.month), []).append(d)
    return by


def signal(eq, bd, cal, prev_of, mstart_close_day, d):
    """D for day d: equity minus bond total return from the previous month's last close to yesterday."""
    y, m0 = prev_of[d], mstart_close_day[(d.year, d.month)]
    if y is None or m0 is None or y < m0:
        return None
    if any(k not in eq or k not in bd for k in (y, m0)):
        return None
    if y == m0:
        return 0.0
    return (eq[y][4] / eq[m0][4] - 1) - (bd[y][4] / bd[m0][4] - 1)


def build(cal):
    prev_of = {cal[i]: (cal[i - 1] if i else None) for i in range(len(cal))}
    by = month_days(cal)
    keys = sorted(by)
    mstart = {}
    for i, k in enumerate(keys):
        mstart[k] = by[keys[i - 1]][-1] if i else None
    return prev_of, by, mstart


def rule(trade, sig_sym, bond, cal, prev_of, by, mstart, window, thr=0.0, quarter=False, side_fn=None):
    """{date: [(entry, exit, side)]} trading `trade` (yahoo rows) open->close on the chosen days."""
    eq, bd = yd(sig_sym), yd(bond)
    res = {}
    for (yy, mm), days in by.items():
        if quarter and mm not in (3, 6, 9, 12):
            continue
        if window == "placebo":
            pick = days[-9:-5]
        else:
            pick = days[-window:]
        for d in pick:
            if not (START <= d <= END) or d not in trade:
                continue
            D = signal(eq, bd, cal, prev_of, mstart, d)
            if D is None or D == 0.0 or abs(D) <= thr:
                continue
            side = side_fn(D) if side_fn else (-1.0 if D > 0 else 1.0)
            res[d] = [(trade[d][0], trade[d][3], side)]
    return res


def show(nm, res, alld):
    for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
        per = {d: ie.day_return(v, 0.0035, slip) for d, v in res.items()}
        s = rq.line(nm, label, alld, per)
        if slip == 0.01:
            xs = [per[d] for d in sorted(per) if d.year >= 2016]
            print("      2016+ t %.2f (%d); by year: %s" % (rq.tstat(xs), len(xs), s.get("by_year")))


def main():
    q, spy = yd("QQQ"), yd("SPY")
    cal = sorted(d for d in q if d <= END)
    prev_of, by, mstart = build(cal)
    alld = [d for d in cal if d >= START]
    oc = [q[d][3] / q[d][0] - 1 for d in alld]
    mu = sum(oc) / len(oc)
    print("QQQ daily %s to %s, %d days; open-to-close sd %.2f%%\n"
          % (alld[0], alld[-1], len(alld), 100 * (sum((x - mu) ** 2 for x in oc) / (len(oc) - 1)) ** 0.5))
    a = (cal, prev_of, by, mstart)
    rng = random.Random(26)
    runs = [("M1 rebalancing, last 4 days, AGG", rule(q, "SPY", "AGG", *a, 4)),
            ("M1-IEF bonds = IEF", rule(q, "SPY", "IEF", *a, 4)),
            ("M1-2 last 2 days", rule(q, "SPY", "AGG", *a, 2)),
            ("M1-6 last 6 days", rule(q, "SPY", "AGG", *a, 6)),
            ("M1-thr only |D| > 2%", rule(q, "SPY", "AGG", *a, 4, thr=0.02)),
            ("M1-Q quarter-end months (info)", rule(q, "SPY", "AGG", *a, 4, quarter=True)),
            ("M1 on SPY (travel)", rule(spy, "SPY", "AGG", *a, 4)),
            ("C-long always long, last 4 days", rule(q, "SPY", "AGG", *a, 4, side_fn=lambda D: 1.0)),
            ("C-placebo days 6-9 before month end", rule(q, "SPY", "AGG", *a, "placebo")),
            ("C-coin random side", rule(q, "SPY", "AGG", *a, 4, side_fn=lambda D: rng.choice((-1.0, 1.0))))]
    for nm, res in runs:
        print("  %s: %d trades, short %d" % (nm, len(res), sum(1 for v in res.values() if v[0][2] < 0)))
        show(nm, res, alld)
    m1 = runs[0][1]
    print("\n== information: the overnight leg before M1's days (not tradable under the same-day rule)")
    on = {}
    for d, v in m1.items():
        y = prev_of[d]
        if y in q:
            on[d] = v[0][2] * (q[d][0] / q[y][3] - 1)
    xs = [on[d] for d in sorted(on)]
    print("  overnight, signed by M1's side: avg %+.3f%% t %.2f (%d)" % (100 * sum(xs) / len(xs), rq.tstat(xs), len(xs)))
    print("\n== information: 1-minute QQQ 2016-2026, M1's signal, 09:30-15:00 and 15:00-close")
    days, _ = ie.load("QQQ")
    mins = dict(days)
    am, pm = {}, {}
    for d, v in m1.items():
        bars = mins.get(d)
        if not bars or d in cm.EARLY:
            continue
        t15 = cm.ts_at(d, "15:00")
        k = next((i for i, b in enumerate(bars) if b[0] >= t15), None)
        if k is None:
            continue
        side = v[0][2]
        am[d] = [(bars[0][1], bars[k][1], side)]
        pm[d] = [(bars[k][1], bars[-1][4], side)]
    md = [d for d, _ in days]
    rq.line("M1 09:30-15:00", "$0.0035 + 1 cent", md, {d: ie.day_return(v, 0.0035, 0.01) for d, v in am.items()})
    rq.line("M1 15:00-close", "$0.0035 + 1 cent", md, {d: ie.day_return(v, 0.0035, 0.01) for d, v in pm.items()})


if __name__ == "__main__":
    main()
