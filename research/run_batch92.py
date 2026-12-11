"""Batch 92: the QQQ MP lines with a $200 risk and $200 trail (the TQQQ lines go back to $100, batch 90).
Jose, 11 Dec 2026 ~00:00 ET: "I got it wrong. It's the other way around. TQQ keeps $100 loss and makes sure
that triple Q's goes up to $200 stop loss." Research only. RULES WRITTEN AND COMMITTED BEFORE THE RUN.

Exactly batch 90 (run_batch90.py: signals, walk, take-profit = 3 x the risk, sizes, costs, samples, statistic)
for the QQQ lines, with the stop distance doubled: 200 / (74 x 632.60) = 0.4272 % of the entry.
DECISION RULE (fixed now): Jose ordered it for Fri 11 Dec, so the $200 QQQ versions trade on paper whatever
this shows. Information only; a line with total or t below 0 at 1 cent is reported to Jose as losing in the test.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch88 as b88  # noqa: E402
import run_batch89 as b89  # noqa: E402
import run_batch90 as b90  # noqa: E402

dix = b88.dix
TR_Q2 = 200.0 / (74 * 632.60)


def main():
    days = b88.load()
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    hist, prev_last = [], None
    R = {k: [] for k in ("C2-MP-BR", "C2-MP-100", "C2-MP-200", "O1-MP", "O1-MP-100", "O1-MP-200")}
    for d in sorted(days):
        bars = days[d]
        ok = b88.START <= d <= b88.END and not dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14:
            pc, div = dv.get(d, (prev_last, 0.0))
            pv, h14 = pvt[d], hist[-14:]
            wants = b89.card2_wants(bars, h14, pc, div, pv)
            if wants is not None:
                res = {"C2-MP-BR": b89.card2_exec(bars, bars, wants, 0.01, 0.02),
                       "C2-MP-100": b90.card2_trail(bars, bars, wants, b90.TR_Q),
                       "C2-MP-200": b90.card2_trail(bars, bars, wants, TR_Q2),
                       "O1-MP": b89.o1_exec(bars, bars, h14, pc, div, pv, 1),
                       "O1-MP-100": b90.o1_trail(bars, bars, h14, pc, div, pv, b90.TR_Q),
                       "O1-MP-200": b90.o1_trail(bars, bars, h14, pc, div, pv, TR_Q2)}
                for k, v in res.items():
                    if v:
                        R[k].append((d, v))
        hist.append(dix.moves(bars))
        prev_last = bars[-1]["c"]
    print("Batch 92: QQQ MP lines with a $200 risk and $200 trail (stop 0.4272%, take-profit 3x).\n")
    print("QQQ 2016-01-04..2026-12-10, 1x $100,000 a trade:")
    out = {}
    for k in R:
        out[k] = b89.report(k, R[k], 100000.0)
    l2 = {}
    for k in R:
        l2[k] = b88.summary([(d, sum(b89.pnl(t, 0.01, 100000.0) for t in ts)) for d, ts in R[k]], b88.LAST2)["total"]
    print("\nLast 2 years (from 2024-12-11): " + "  ".join(f"{k} {v:+,.0f}" for k, v in l2.items()))
    print()
    for k in ("C2-MP-200", "O1-MP-200"):
        r = out[k]
        print(f"{k}: {'losing in the test' if r['total'] < 0 or r['t'] < 0 else 'positive in the test'}"
              f" (total ${r['total']:,.0f}, t {r['t']:.2f}); trades on paper from 11 Dec as Jose ordered")


if __name__ == "__main__":
    main()
