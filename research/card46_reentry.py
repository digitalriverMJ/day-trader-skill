"""Card 46 with re-entries: after its trade closes, may it enter again on the next band touch?
Asked by Jose on 3 Dec 2026. Research only; the paper card keeps its one-trade rule.

Card 46 as tested (run_card36_46.card46_days): armed after an NR4, NR7 or inside day; bands = today's
open +/- stretch (mean of min(high - open, open - low) over the previous 10 days); the first touch of a
band before 10:30 enters (long upper, short lower; a minute touching both = no trade); stop at the other
band (1R), trailing 1R behind the best price once 1R in profit; flat at 15:59.
Re-entry versions (Judgment): after a trade closes (stop, trailing stop or gap), the next minute on,
the next band touch enters again under the same rules, same bands:
  B = one re-entry, before 10:30;  C = any number before 10:30;  D = any number until 15:00.
Each trade risks 1% of equity (at most 4x); a day's trades are summed. QQQ 1-minute SIP bars 2016-2026.
Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_fabio_bootcamp as fb  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def sim_i(bars, start_i, side, entry, stop, end_i):
    """rc.sim with trailing, also returning the exit minute's index."""
    r0, best = abs(entry - stop), entry
    for k in range(start_i, end_i + 1):
        o, h, l = bars[k][1], bars[k][2], bars[k][3]
        if k > start_i and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o, "gap", k
        if (side > 0 and l <= stop) or (side < 0 and h >= stop):
            return stop, "stop", k
        best = max(best, h) if side > 0 else min(best, l)
        if side > 0 and best - entry >= r0:
            stop = max(stop, best - r0)
        if side < 0 and entry - best >= r0:
            stop = min(stop, best + r0)
    return bars[end_i][4], "close", end_i


def card46_multi(days, daily, until="10:30", max_trades=1):
    drow = {r[0]: i for i, r in enumerate(daily)}
    out = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 12:
            continue
        y = daily[i - 1]
        rng = lambda r: r[2] - r[3]  # noqa: E731
        nr4 = rng(y) <= min(rng(daily[k]) for k in range(i - 4, i))
        nr7 = rng(y) <= min(rng(daily[k]) for k in range(i - 7, i))
        inside = y[2] <= daily[i - 2][2] and y[3] >= daily[i - 2][3]
        if not (nr4 or nr7 or inside):
            continue
        stretch = sum(min(daily[k][2] - daily[k][1], daily[k][1] - daily[k][3]) for k in range(i - 10, i)) / 10
        if stretch <= 0:
            continue
        o = bars[0][1]
        up, dn = o + stretch, o - stretch
        t_until = cm.ts_at(d, until)
        last = len(bars) - 1
        t1559 = cm.ts_at(d, "12:59" if d in cm.EARLY else "15:59")
        while last > 0 and bars[last][0] >= t1559:
            last -= 1
        trades, k = [], 0
        while k <= last and len(trades) < max_trades:
            b = bars[k]
            if b[0] >= t_until:
                break
            hu, hd = b[2] >= up, b[3] <= dn
            if hu and hd:
                break
            if not (hu or hd):
                k += 1
                continue
            side = 1 if hu else -1
            entry = max(up, b[1]) if side > 0 else min(dn, b[1])
            stop = dn if side > 0 else up
            px, how, kx = sim_i(bars, k, side, entry, stop, last)
            trades.append((side, entry, stop, px, how))
            if how == "close":
                break
            k = kx + 1
        if trades:
            out[d] = trades
    return out


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    base = rc.card46_days(days, daily)
    runs = [("A as is (one trade a day)", "10:30", 1), ("B one re-entry before 10:30", "10:30", 2),
            ("C any re-entries before 10:30", "10:30", 99), ("D any re-entries until 15:00", "15:00", 99)]
    for name, until, mx in runs:
        res = card46_multi(days, daily, until, mx)
        if mx == 1:
            same = sum(1 for d in base if d in res and abs(res[d][0][3] - base[d][3]) < 1e-9)
            print("check: version A matches the tested Card 46 on %d of %d days" % (same, len(base)))
        n = sum(len(v) for v in res.values())
        second = [t for v in res.values() for t in v[1:]]
        print("== %s: %d trades on %d days; re-entry trades %d (gross win %.0f%%)"
              % (name, n, len(res), len(second),
                 100.0 * sum(1 for t in second if (t[3] - t[1]) * t[0] > 0) / max(1, len(second))))
        for label, comm, slip in rq.COSTS:
            per, rs = fb.acct_multi(res, comm, slip, False)
            rq.line(name[:2], label, alld, per)
            if label == rq.COSTS[0][0]:
                print("      avg R a trade %+.3f" % (sum(rs) / max(1, len(rs))))
        if second:
            only2 = {d: v[1:] for d, v in res.items() if len(v) > 1}
            per, rs = fb.acct_multi(only2, 0.0035, 0.01, False)
            rq.line(name[:2] + " re-entries only", "$0.0035 + 1 cent", alld, per)


if __name__ == "__main__":
    main()
