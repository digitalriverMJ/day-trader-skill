"""Strategy batch 24: robustness checks of batch 23's O1, which PASSED its pre-registered gates (4 Dec 2026).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. QQQ and SPY 1-minute SIP bars.

Batch 23 O1 (noise band with a stop 0.24 sigma beyond the line, capped at 0.3% of entry, target 1.5 sigma,
risk 1% a trade, at most 4x, re-entries at later checks, no new entry after 4 losing trades; no VWAP
condition): QQQ +4,040%, t 5.05, max drawdown 29.5%, 2023+ t 3.76; at 2 cents t 3.75 (drawdown 46.7%);
coin-flip control t 0.50; SPY t 2.73. Card 2 itself on QQQ: t 3.90, drawdown 11.5% (1x).
A result this large is checked for bugs and fragility before anything is proposed. O1 stays a research
variant; Card 2's rules and its paper test do not change.

R0  O1 re-implemented here with every setting as a parameter; must reproduce batch 23's O1 exactly.
R1  every entry one minute later (the open of the second minute after the check).
R2  stop fills 2 cents worse than the stop price (and gap fills 2 cents worse than the open), on top of the
    normal costs (stops are market orders once hit).
R3  leverage cap 2x (Alpaca's new intraday rules may give 2x, not 4x).   R4  cap 1x (Card 2's size).
R5  long trades only.
R6  Card 2's VWAP condition added to the entry (long only above VWAP, short only below).
R7  neighbours (sensitivity, not a choice): stop 0.20 / 0.30 sigma; target 1.25 / 2.0 sigma; cap 0.25% / 0.40%.
R8  before / after the noise-band paper's publication (Zarattini, Aziz & Barbon, May 2024): days before
    1 May 2024 and from 1 May 2024 on, separately.
R9  all of R1 + R2 + R3 together (the realistic case).
Pass conditions for O1 to be PROPOSED to Jose as a separate paper variant (not a replacement for Card 2):
R0 reproduces; R1, R2, R3 and R9 each keep t >= 3 over 2016-2026 and 2023+ positive with t >= 2 (1-cent
costs); every R7 neighbour stays positive; R8 after-publication part positive. Costs as always:
$0.0035/share + 1 cent each side (also 2 cents).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch23 as b23  # noqa: E402
import run_qqq_more as rq  # noqa: E402

PUB = __import__("datetime").date(2024, 5, 1)


def sim_k(bars, k, end, side, entry, stop, target, slip):
    for i in range(k, end + 1):
        o, h, lo = bars[i][1], bars[i][2], bars[i][3]
        if i > k and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o - side * slip, i
        if (side > 0 and lo <= stop) or (side < 0 and h >= stop):
            return stop - side * slip, i
        if (side > 0 and h >= target) or (side < 0 and lo <= target):
            return target, i
    return bars[end][4], end


def ob(days, prev, late=0, stop_slip=0.0, lev=4.0, long_only=False, vwap=False, sk=0.24, tk=1.5, cap=0.003):
    hist = []
    res = {}
    for d, bars in days:
        o = bars[0][1]
        t0 = bars[0][0]
        moves = {(b[0] - t0) // 60 + 1: abs(b[4] / o - 1) for b in bars}
        ds = d.isoformat()
        if len(hist) >= 14 and ds in prev:
            sig = {}
            for m in moves:
                vals = [h[m] for h in hist[-14:] if m in h]
                if len(vals) >= 10:
                    sig[m] = sum(vals) / len(vals)
            pc = prev[ds][0] - prev[ds][1]
            up, lo = max(o, pc), min(o, pc)
            vw = ie.vwap_line(bars) if vwap else None
            end = b3.last_i(d, bars)
            trades, losses, i = [], 0, 0
            while i < end:
                b = bars[i]
                m = (b[0] - t0) // 60 + 1
                s = sig.get(m)
                if losses < 4 and 30 <= m <= 360 and m % 30 == 0 and s and i + 1 + late <= end:
                    ub, lb = up * (1 + s), lo * (1 - s)
                    side = 1 if b[4] > ub else -1 if b[4] < lb else 0
                    if side and long_only and side < 0:
                        side = 0
                    if side and vwap and not ((side > 0 and b[4] > vw[i]) or (side < 0 and b[4] < vw[i])):
                        side = 0
                    if side:
                        ke = i + 1 + late
                        entry = bars[ke][1]
                        line = ub if side > 0 else lb
                        stop = line * (1 - side * sk * s)
                        if (entry - stop) * side > cap * entry:
                            stop = entry - side * cap * entry
                        if (entry - stop) * side > 0.01:
                            dist = abs(entry - stop)
                            target = entry * (1 + side * tk * s)
                            px, kx = sim_k(bars, ke, end, side, entry, stop, target, stop_slip)
                            size = min(lev, 0.01 / (dist / entry))
                            trades.append((entry, px, side * size))
                            if (px - entry) * side < 0:
                                losses += 1
                            i = kx + 1
                            continue
                i += 1
            if trades:
                res[d] = trades
        hist.append(moves)
    return res


def split(nm, res, alld):
    per = {d: ie.day_return(v, 0.0035, 0.01) for d, v in res.items()}
    for lab, keep in (("before May 2024", lambda d: d < PUB), ("from May 2024", lambda d: d >= PUB)):
        xs = [per[d] for d in sorted(per) if keep(d)]
        tot = 1.0
        for x in xs:
            tot *= 1 + x
        print("  %-34s %-16s days %4d avg %+.3f%% total %+7.1f%% t %5.2f"
              % (nm, lab, len(xs), 100 * sum(xs) / max(1, len(xs)), 100 * (tot - 1), rq.tstat(xs)))


def main():
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("==== %s %s to %s, %d days\n" % (sym, alld[0], alld[-1], len(alld)))
        r0 = ob(days, prev)
        orig = b23.orderblock(days, prev)
        print("  R0 reproduces batch 23 O1: %s (%d vs %d trade days)" % (r0 == orig, len(r0), len(orig)))
        runs = [("R0 O1 as in batch 23", r0),
                ("R1 one minute late", ob(days, prev, late=1)),
                ("R2 stops 2 cents worse", ob(days, prev, stop_slip=0.02)),
                ("R3 leverage cap 2x", ob(days, prev, lev=2.0)),
                ("R4 leverage cap 1x", ob(days, prev, lev=1.0)),
                ("R5 long only", ob(days, prev, long_only=True)),
                ("R6 with Card 2's VWAP rule", ob(days, prev, vwap=True)),
                ("R7 stop 0.20 sigma", ob(days, prev, sk=0.20)),
                ("R7 stop 0.30 sigma", ob(days, prev, sk=0.30)),
                ("R7 target 1.25 sigma", ob(days, prev, tk=1.25)),
                ("R7 target 2.0 sigma", ob(days, prev, tk=2.0)),
                ("R7 cap 0.25%", ob(days, prev, cap=0.0025)),
                ("R7 cap 0.40%", ob(days, prev, cap=0.004)),
                ("R9 late + stop slip + 2x", ob(days, prev, late=1, stop_slip=0.02, lev=2.0))]
        for nm, res in runs:
            b1.eq_line("%s %s" % (nm, sym), res, alld)
        print("== R8 before / after the paper's publication")
        split("R0 O1 %s" % sym, r0, alld)
        split("R9 realistic %s" % sym, runs[-1][1], alld)
        _, c2r, c2d = ie.card2_all(days, prev, 0.0035, 0.01)
        c2 = {d: r for d, r in zip(c2d, c2r) if r != 0.0}
        xs_b = [c2[d] for d in sorted(c2) if d < PUB]
        xs_a = [c2[d] for d in sorted(c2) if d >= PUB]
        print("  Card 2 %s for comparison: before May 2024 t %.2f (%d days), from May 2024 t %.2f (%d days)"
              % (sym, rq.tstat(xs_b), len(xs_b), rq.tstat(xs_a), len(xs_a)))
        print()


if __name__ == "__main__":
    main()
