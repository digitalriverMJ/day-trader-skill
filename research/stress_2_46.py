"""Stress tests for Cards 2 and 46 on QQQ, 2016-2026, plus the QQQ breakout cards on volatile days.
Prompted by the Algovibes video Jose sent on 3 Dec 2026 (VWAP strategy: paid only on wild days and died
with a 1-minute-late fill). Research only.

1. Wild vs calm days: every day sorted into five groups by QQQ's high-low range that day (hindsight:
   this explains where the money comes from; it cannot be traded).
2. Late fills: Card 2 fills at the open 1 minute after the check (as tested), then 2 and 3 minutes after.
   Card 46 fills at the band (as tested), then at the open 1 and 2 minutes after the touch minute.
3. Volatile mornings, known before the open: a day counts as volatile when QQQ's average daily range
   over the previous 10 days is above the 80th percentile of all EARLIER days (no hindsight).
   Cards 37 and 38 (QQQ range breakouts, failed overall) and Cards 2 and 46 on those days vs the rest.
Costs: $0.0035 a share + 1 cent slippage per side.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_qqq_more as rq  # noqa: E402

COMM, SLIP = 0.0035, 0.01


def run_positions_late(bars, target, delay):
    """Like ie.run_positions, but each change fills at the open `delay` extra minutes later."""
    trades, pos, entry = [], 0.0, None
    n = len(bars)
    for i in range(n):
        want = 0.0 if i == n - 1 else target[i]
        if want == pos:
            continue
        j = i + 1 + delay
        px = bars[-1][4] if (i == n - 1 or j >= n) else bars[j][1]
        if pos != 0:
            trades.append((entry, px, pos))
        pos, entry = want, (px if want != 0 else None)
        if j >= n:
            break
    return trades


def card2_days(days, prev, delay):
    hist, out = [], {}
    for d, bars in days:
        o, t0 = bars[0][1], bars[0][0]
        moves = {(b[0] - t0) // 60 + 1: abs(b[4] / o - 1) for b in bars}
        ds = d.isoformat()
        if len(hist) >= 14 and ds in prev:
            sig = {}
            for m in moves:
                vals = [h[m] for h in hist[-14:] if m in h]
                if len(vals) >= 10:
                    sig[m] = sum(vals) / len(vals)
            pc, div = prev[ds]
            tr = run_positions_late(bars, ie.card2_targets(bars, sig, pc, div), delay)
            if tr:
                out[d] = ie.day_return(tr, COMM, SLIP)
        hist.append(moves)
    return out


def card46_late(days, daily, delay):
    """Card 46 as in run_card36_46, but filled at the open `delay` minutes after the touch minute's next bar."""
    base = rc.card46_days(days, daily)
    if delay is None:
        return base
    bars_of = dict(days)
    out = {}
    for d, (side, entry, stop, px, how) in base.items():
        bars = bars_of[d]
        band = entry
        k = next(i for i, b in enumerate(bars) if (side > 0 and b[2] >= band) or (side < 0 and b[3] <= band))
        j = k + 1 + delay
        if j >= len(bars):
            continue
        e = bars[j][1]
        if (side > 0 and e <= stop) or (side < 0 and e >= stop):
            out[d] = (side, e, stop, stop, "gap")
            continue
        last = len(bars) - 1
        t1559 = cm.ts_at(d, "15:59") if d not in cm.EARLY else cm.ts_at(d, "12:59")
        while last > 0 and bars[last][0] >= t1559:
            last -= 1
        # the stop distance stays the bands' (1R = 2 x stretch); the trail uses the same R
        p2, h2 = rc.sim(bars, j, side, e, stop, trail_r=True, end_i=last)
        out[d] = (side, e, stop, p2, h2)
    return out


def acct46(res):
    r, dts, rs = rc.account(res, COMM, SLIP)
    return dict(zip(dts, r))


def show(name, per_day, alld):
    rq.line(name, "", alld, per_day)


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))

    print("== 2. Late fills")
    for dl, label in ((0, "Card 2 as tested (open +1 min)"), (1, "Card 2 open +2 min"), (2, "Card 2 open +3 min")):
        show(label, card2_days(days, prev, dl), alld)
    for dl, label in ((None, "Card 46 as tested (at the band)"), (0, "Card 46 open +1 min"), (1, "Card 46 open +2 min")):
        show(label, acct46(card46_late(days, daily, dl)), alld)

    c2 = card2_days(days, prev, 0)
    c46 = acct46(card46_late(days, daily, None))

    print("\n== 1. Wild vs calm days (QQQ high-low range that day; hindsight, explains only)")
    rng = {d: (max(b[2] for b in bars) - min(b[3] for b in bars)) / bars[0][1] for d, bars in days}
    cuts = sorted(rng.values())
    q = [cuts[int(len(cuts) * k / 5)] for k in range(1, 5)]
    grp = {d: sum(1 for c in q if v >= c) for d, v in rng.items()}
    print("  range cut points: %s" % ", ".join("%.2f%%" % (100 * c) for c in q))
    for name, per in (("Card 2", c2), ("Card 46", c46)):
        tot = sum(per.values())
        for g in range(5):
            xs = [per[d] for d in per if grp[d] == g]
            n_days = sum(1 for d in alld if grp[d] == g)
            print("  %-8s group %d (%s): days %4d trades-days %4d avg/traded day %+.3f%%  share of total profit %+5.0f%%" % (
                name, g + 1, ["calmest", "calm", "middle", "wild", "wildest"][g], n_days, len(xs),
                100 * sum(xs) / max(1, len(xs)), 100 * sum(xs) / tot if tot else 0))
    for per_name, lo, hi in (("2016-2022", "2016", "2022-12-31"), ("2023-2026", "2023", "2026-12-31")):
        ds = [d for d in alld if lo <= d.isoformat() <= hi]
        print("  %s: wildest-fifth days are %.0f%% of days" % (per_name, 100.0 * sum(1 for d in ds if grp[d] == 4) / len(ds)))

    print("\n== 3. Volatile mornings known before the open (10-day average range above the 80th percentile of earlier days)")
    drange = [(r[0], (r[2] - r[3]) / r[4]) for r in daily]
    vol = {}
    seen = []
    for i in range(10, len(drange)):
        v = sum(x[1] for x in drange[i - 10:i]) / 10
        if len(seen) >= 250:
            s = sorted(seen)
            vol[drange[i][0]] = v >= s[int(0.8 * len(s))]
        seen.append(v)
    hot = {d for d in alld if vol.get(d.isoformat())}
    cool = {d for d in alld if d.isoformat() in vol and not vol[d.isoformat()]}
    print("  volatile mornings: %d of %d days" % (len(hot), len(hot) + len(cool)))
    c37 = acct46(rq.range_breakout(days, 15, "09:45"))
    c38 = acct46(rq.range_breakout(days, 60, "10:30"))
    for name, per in (("Card 37 15-min ORB", c37), ("Card 38 first-hour", c38), ("Card 2", c2), ("Card 46", c46)):
        for lab, sel in (("volatile", hot), ("other", cool)):
            sub = {d: v for d, v in per.items() if d in sel}
            show("%s, %s mornings" % (name, lab), sub, sorted(sel))


if __name__ == "__main__":
    main()
