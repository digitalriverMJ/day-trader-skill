"""Strategy batch 28: QQQ on the morning after a Nasdaq giant reports (Jose, 4 Dec 2026: "keep looking for
strategies for QQQ"). Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Idea and mechanism (Judgment, with the literature on slow information transfer between linked firms,
e.g. Cohen and Frazzini 2008, "Economic Links and Predictable Returns" (Reported)): when one of the
index's giants reports, its own price jumps at once, but the news about the rest of the index (peers,
suppliers, customers) spreads more slowly. QQQ's open then carries only part of the news, and QQQ keeps
moving the same way during the day. Plain gap-and-go and gap fades on QQQ already failed (batch 1);
this tests only the gaps caused by a giant's earnings.

Giants: each year, the 5 biggest of today's Nasdaq-100 by the PREVIOUS year's average dollar volume
  (batch 27's fame weights: no hindsight in the ranking; today's list, so firms that left are missing).
Reports: SEC 8-K Item 2.02 in New York time (earnings_ndx.json). Accepted 16:00-23:59 -> the next
  session reacts; before 09:30 -> that session; during the session -> skipped.
Reaction: the giant's own gap g = its open / its previous close - 1 (Yahoo daily; dividends ignored).
G1  On a reaction session with |g| >= 2%: trade QQQ in g's direction from the 09:30 open to the close.
    If two giants react the same morning in opposite directions, no trade. 1x. Yahoo daily open/close,
    Jan 2005 - Nov 2026.
Sensitivity (all must be positive for a pass): G1-top3 / G1-top10 giants; G1-1% / G1-3% thresholds;
    G1-09:31 (1-minute bars 2016-2026, entry at the 09:31 bar's open).
Information: G1 held only to 12:00 (1-minute bars); the fade (opposite side) is G1's mirror and is not run
    separately (its result is minus G1, minus costs twice).
Travel: G1 on SPY.
Controls: C-own (QQQ follows its OWN gap of at least 0.5% on every other day: plain gap-and-go);
    C-coin (same sessions as G1, random side, seed 28); C-long (same sessions, always long).
Power check, written before the run: about 5 giants x 4 reports x 22 years = 440 reports, perhaps 250-300
    with |g| >= 2%; with QQQ's open-to-close spread of about 1.3% on such days, a true 15 bps edge gives
    an expected t of about 2.0, 25 bps about 3.3. 2023+ has perhaps 45 trades: expected t under 1.5.
    A fail only on the 2023+ gate is recorded as an underpowered near miss, not proposed.
Gates (unchanged): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over the full sample;
    2016-2026 positive; 2023+ positive with t >= 2; beats C-own, C-coin and C-long; positive on SPY.
"""
import bisect
import collections
import datetime
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch26 as b26  # noqa: E402
import run_batch27 as b27  # noqa: E402
import run_qqq_more as rq  # noqa: E402

ROOT = ie.ROOT
START, END = b27.START, b27.END


def reaction_sessions(earn, cal_sorted):
    """{(sym, session date)} for every earnings release: after 16:00 -> the first session AFTER that date;
    before 09:30 -> the first session ON or after that date; during the session -> skipped."""
    out = set()
    for s, rows in earn.items():
        for ds, t in rows:
            d = datetime.date.fromisoformat(ds)
            if t >= "16:00:00":
                k = bisect.bisect_right(cal_sorted, d)
            elif t < "09:30:00":
                k = bisect.bisect_left(cal_sorted, d)
            else:
                continue
            if k < len(cal_sorted):
                out.add((s, cal_sorted[k]))
    return out


def giant_sessions(earn, w, cal_sorted, n_giants, thr):
    """{session: side} where a giant's own gap was at least thr (conflicting sides -> no trade)."""
    prices = {}
    prev_of = {cal_sorted[i]: cal_sorted[i - 1] for i in range(1, len(cal_sorted))}
    sides = collections.defaultdict(set)
    for s, d in reaction_sessions(earn, cal_sorted):
        giants = [g for g, _ in sorted(w.get(d.year, {}).items(), key=lambda kv: -kv[1])[:n_giants]]
        if s not in giants:
            continue
        if s not in prices:
            prices[s] = b26.yd(s)
        px, y = prices[s], prev_of.get(d)
        if d not in px or y not in px:
            continue
        g = px[d][0] / px[y][3] - 1
        if abs(g) >= thr:
            sides[d].add(1.0 if g > 0 else -1.0)
    return {d: next(iter(v)) for d, v in sides.items() if len(v) == 1}


def trades_on(sess, px, side_fn=None):
    return {d: [(px[d][0], px[d][3], side_fn(d, s) if side_fn else s)] for d, s in sorted(sess.items())
            if d in px and START <= d <= END}


def main():
    q, spy = b26.yd("QQQ"), b26.yd("SPY")
    cal_sorted = sorted(d for d in q if d <= END)
    alld = [d for d in cal_sorted if d >= START]
    earn = json.load(open(os.path.join(ROOT, "sec", "earnings_ndx.json")))
    w = b27.fame_weights(sorted(earn))
    g1 = giant_sessions(earn, w, cal_sorted, 5, 0.02)
    print("QQQ %s to %s (%d days); G1 sessions %d (up %d, down %d)\n"
          % (alld[0], alld[-1], len(alld), len(g1), sum(1 for v in g1.values() if v > 0),
             sum(1 for v in g1.values() if v < 0)))
    prev_of = {cal_sorted[i]: cal_sorted[i - 1] for i in range(1, len(cal_sorted))}
    own = {}
    for d in alld:
        y = prev_of.get(d)
        if d in g1 or y not in q:
            continue
        gap = q[d][0] / q[y][3] - 1
        if abs(gap) >= 0.005:
            own[d] = 1.0 if gap > 0 else -1.0
    rng = random.Random(28)
    runs = [("G1 follow a giant's gap, top 5, 2%", trades_on(g1, q)),
            ("G1-top3 giants", trades_on(giant_sessions(earn, w, cal_sorted, 3, 0.02), q)),
            ("G1-top10 giants", trades_on(giant_sessions(earn, w, cal_sorted, 10, 0.02), q)),
            ("G1-1% threshold", trades_on(giant_sessions(earn, w, cal_sorted, 5, 0.01), q)),
            ("G1-3% threshold", trades_on(giant_sessions(earn, w, cal_sorted, 5, 0.03), q)),
            ("G1 on SPY (travel)", trades_on(g1, spy)),
            ("C-own QQQ follows its own gap, other days", trades_on(own, q)),
            ("C-coin same sessions, random side", trades_on(g1, q, lambda d, s: rng.choice((-1.0, 1.0)))),
            ("C-long same sessions, always long", trades_on(g1, q, lambda d, s: 1.0))]
    for nm, res in runs:
        print("  %s: %d trades, short %d" % (nm, len(res), sum(1 for v in res.values() if v[0][2] < 0)))
        b27.show(nm, res, alld)
    print("\n== 1-minute QQQ 2016-2026: G1-09:31 (entry at the 09:31 bar's open) and G1 held to 12:00")
    days, _ = ie.load("QQQ")
    mins = dict(days)
    md = [d for d, _ in days]
    late, noon = {}, {}
    for d, s in g1.items():
        bars = mins.get(d)
        if not bars:
            continue
        late[d] = [(bars[1][1], bars[-1][4], s)]
        t12 = cm.ts_at(d, "12:00")
        k = next((i for i, b in enumerate(bars) if b[0] >= t12), None)
        if k is not None:
            noon[d] = [(bars[0][1], bars[k][1], s)]
    for nm, res in (("G1-09:31 to the close", late), ("G1 09:30 to 12:00 (info)", noon)):
        for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
            rq.line(nm, label, md, {d: ie.day_return(v, 0.0035, slip) for d, v in res.items()})


if __name__ == "__main__":
    main()
