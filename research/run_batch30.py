"""Strategy batch 30: the FOMC cycle on QQQ, open to close (Jose, 4 Dec 2026: "keep looking").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, from search summaries and the CFA Institute digest; the paper's own pages are not
read here): Cieslak, Morse and Vissing-Jorgensen, "Stock Returns over the FOMC Cycle", Journal of
Finance 74(5), 2019 (working paper 2014-2015). Since 1994 the US equity premium was earned entirely in
weeks 0, 2, 4 and 6 of "FOMC cycle time": day 0 = a scheduled FOMC announcement day, week 0 = trading
days -1 to +3, week 2 = days 9-13, week 4 = days 19-23, week 6 = days 29-33; the cycle restarts on the
day before each scheduled meeting. Odd weeks earned about nothing. Mechanism (theirs): information
flows from the Fed (board meetings, speeches) in even weeks; about half of it is mean reversion after
stock market declines (the "Fed put"). A later draft reports that it held in 2014-2016 (Reported). No
test after the 2019 publication was found, so 2019-2026 here is that test. Their returns are close to
close; the same-day rule only allows open to close, and how much of the premium falls in the session
is the open question (Judgment: much of the equity premium is earned overnight, so this may fail).

Cycle time (mine, following that definition): trading days from Yahoo's QQQ calendar; scheduled FOMC
statement days 1999-2026 from the Fed's calendar pages (fomc_dates.py --since 1999; conference calls,
unscheduled meetings and notation votes left out). The day before a scheduled FOMC day is day -1 and the
FOMC day is day 0; every other day counts trading days from the last FOMC day (1, 2, ...).
week = (day + 1) // 5; even weeks are 0, 2, 4, 6 (and 8 if a gap is that long).
F1  Long QQQ from the 09:30 open to the close on every even-week day. 1x. Yahoo daily open/close,
    10 Mar 1999 - 30 Nov 2026.
Sensitivity (all must be positive for a pass): F1-x0 weeks 2, 4, 6 only (drops week 0, so the pre-FOMC
    drift and Fed days, tested before, are not the whole result); F1-09:31 on 1-minute bars 2016-2026,
    entry at the 09:31 bar's open, exit at the last bar's close.
Information: F1-LS (long even weeks, short odd weeks); average open-to-close and close-to-close by week
    number 0-6; even minus odd days (Welch t); the overnight leg (close to open) in even and odd weeks
    (not tradable); F1-dip (even-week days after a negative QQQ return over the previous 5 sessions,
    the paper's half); by period 1999-2015 / 2016-2026 / 2019-2026 (after publication).
Travel: F1 on SPY.
Controls: C-all (long every day); C-odd (long every odd-week day); C-random (each day long with F1's
    share of days, seed 30). F1 must beat all three on average per trade and on t.
Power check, written before the run: QQQ's open-to-close spread is about 1.4% a day over 1999-2026 and
    about 55% of days are even-week days (about 3,800). An intraday edge of 5 bps a day gives an
    expected t of about 2.2; 10 bps about 4.4. 2023+ has about 270 such days: expected t under 1 for
    5 bps. If F1 fails only on the 2023+ gate it is recorded as an underpowered near miss, not proposed.
Gates (unchanged): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over the full sample;
    2016-2026 positive; 2023+ positive with t >= 2; beats C-all, C-odd and C-random; positive on SPY.
"""
import bisect
import datetime
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch26 as b26  # noqa: E402
import run_qqq_more as rq  # noqa: E402

ROOT = ie.ROOT
START, END = datetime.date(1999, 3, 10), datetime.date(2026, 11, 30)


def cycle_days(cal_sorted, fomc):
    """{date: FOMC cycle day} (-1, 0, 1, 2, ...); days before the first meeting are left out."""
    idx = {d: i for i, d in enumerate(cal_sorted)}
    f = sorted(idx[d] for d in fomc if d in idx)
    out = {}
    for i, d in enumerate(cal_sorted):
        k = bisect.bisect_left(f, i)            # first FOMC index at or after i
        if k < len(f) and f[k] - i in (0, 1):
            out[d] = -(f[k] - i)                 # 0 on the FOMC day, -1 the day before
        elif k > 0:
            out[d] = i - f[k - 1]
    return out


def week_of(day):
    return (day + 1) // 5


def longs(days, px, side=1.0):
    return {d: [(px[d][0], px[d][3], side)] for d in sorted(days) if d in px and START <= d <= END}


def show(nm, res, alld):
    for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
        per = {d: ie.day_return(v, 0.0035, slip) for d, v in res.items()}
        if not per:
            print("  %s: no trades" % nm)
            return None
        s = rq.line(nm, label, alld, per)
        if slip == 0.01:
            parts = []
            for lab, keep in (("1999-2015", lambda d: d.year <= 2015), ("2016+", lambda d: d.year >= 2016),
                              ("2019+", lambda d: d.year >= 2019)):
                xs = [per[d] for d in sorted(per) if keep(d)]
                parts.append("%s avg %+.3f%% t %.2f (%d)" % (lab, 100 * sum(xs) / max(1, len(xs)), rq.tstat(xs), len(xs)))
            print("      %s; by year: %s" % ("; ".join(parts), s.get("by_year")))
    return per


def welch(a, b):
    import math
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
    vb = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
    return (ma - mb) / math.sqrt(va / len(a) + vb / len(b))


def main():
    q, spy = b26.yd("QQQ"), b26.yd("SPY")
    cal_sorted = sorted(d for d in q if d <= END)
    alld = [d for d in cal_sorted if d >= START]
    fomc = {datetime.date.fromisoformat(x) for x in json.load(open(os.path.join(ROOT, "fomc_1999.json")))}
    cyc = cycle_days(cal_sorted, fomc)
    print("QQQ %s to %s (%d days); scheduled FOMC days %d (%s to %s)"
          % (alld[0], alld[-1], len(alld), len(fomc), min(fomc), max(fomc)))
    days = [d for d in alld if d in cyc]
    even = {d for d in days if week_of(cyc[d]) % 2 == 0}
    odd = set(days) - even
    x0 = {d for d in even if week_of(cyc[d]) != 0}
    weeks = {}
    for d in days:
        weeks.setdefault(week_of(cyc[d]), []).append(d)
    print("  even-week days %d, odd %d; days per week number: %s\n"
          % (len(even), len(odd), {w: len(v) for w, v in sorted(weeks.items())}))
    rng = random.Random(30)
    share = len(even) / float(len(days))
    rand = {d for d in days if rng.random() < share}
    ls = longs(even, q)
    ls.update(longs(odd, q, -1.0))
    runs = [("F1 long QQQ, even FOMC weeks", longs(even, q)),
            ("F1-x0 weeks 2, 4, 6 only", longs(x0, q)),
            ("F1 on SPY (travel)", longs(even, spy)),
            ("C-all long every day", longs(days, q)),
            ("C-odd long odd weeks", longs(odd, q)),
            ("C-random long, F1's share of days", longs(rand, q)),
            ("F1-LS long even, short odd (info)", ls)]
    for nm, res in runs:
        print("  %s: %d trades, short %d" % (nm, len(res), sum(1 for v in res.values() if v[0][2] < 0)))
        show(nm, res, alld)
    print("\n== information: QQQ by FOMC week (no costs): open-to-close, close-to-close, overnight")
    prev_of = {cal_sorted[i]: cal_sorted[i - 1] for i in range(1, len(cal_sorted))}
    for w in sorted(weeks):
        oc = [q[d][3] / q[d][0] - 1 for d in weeks[w]]
        cc = [q[d][4] / q[prev_of[d]][4] - 1 for d in weeks[w] if prev_of.get(d) in q]
        on = [q[d][0] / q[prev_of[d]][3] - 1 for d in weeks[w] if prev_of.get(d) in q]
        print("  week %d: %4d days | open-close avg %+.3f%% t %5.2f | close-close avg %+.3f%% t %5.2f | overnight avg %+.3f%% t %5.2f"
              % (w, len(oc), 100 * sum(oc) / len(oc), rq.tstat(oc), 100 * sum(cc) / len(cc), rq.tstat(cc),
                 100 * sum(on) / len(on), rq.tstat(on)))
    for lab, keep in (("all", lambda d: True), ("2019+", lambda d: d.year >= 2019)):
        for leg, fn in (("open-close", lambda d: q[d][3] / q[d][0] - 1),
                        ("close-close", lambda d: q[d][4] / q[prev_of[d]][4] - 1),
                        ("overnight", lambda d: q[d][0] / q[prev_of[d]][3] - 1)):
            a = [fn(d) for d in sorted(even) if keep(d) and prev_of.get(d) in q]
            b = [fn(d) for d in sorted(odd) if keep(d) and prev_of.get(d) in q]
            print("  even minus odd, %s, %s: %+.3f%% a day, Welch t %.2f (%d vs %d days)"
                  % (lab, leg, 100 * (sum(a) / len(a) - sum(b) / len(b)), welch(a, b), len(a), len(b)))
    print("\n== information: F1-dip, even-week days after a negative 5-session QQQ return")
    pos = {d: i for i, d in enumerate(cal_sorted)}
    dip = set()
    for d in even:
        i = pos[d]
        if i >= 5 and q[cal_sorted[i - 1]][4] / q[cal_sorted[i - 6]][4] - 1 < 0:
            dip.add(d)
    show("F1-dip after a 5-day decline", longs(dip, q), alld)
    show("info: odd-week days after a 5-day decline", longs({d for d in odd if pos[d] >= 5 and
         q[cal_sorted[pos[d] - 1]][4] / q[cal_sorted[pos[d] - 6]][4] - 1 < 0}, q), alld)
    print("\n== F1-09:31: 1-minute QQQ 2016-2026, entry at the 09:31 bar's open, exit at the close")
    mdays, _ = ie.load("QQQ")
    mins = dict(mdays)
    res = {d: [(mins[d][1][1], mins[d][-1][4], 1.0)] for d in sorted(even) if d in mins}
    for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
        rq.line("F1-09:31 1-minute", label, [d for d, _ in mdays],
                {d: ie.day_return(v, 0.0035, slip) for d, v in res.items()})


if __name__ == "__main__":
    main()
