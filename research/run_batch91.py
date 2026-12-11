"""Batch 91: as batch 90, but the TQQQ lines risk $200 and trail $200 (QQQ lines stay at $100).
Jose, 10 Dec 2026 ~23:55 ET: "keep the $100 stop loss in [QQQ], but double it to $200 in the [TQQQ]. So keep
everything the same in the execution and the brackets." Research only. RULES WRITTEN AND COMMITTED BEFORE THE RUN.

Exactly batch 90 (run_batch90.py: signals, walk, take-profit = 3 x the risk, sizes, costs, samples, statistic),
with the TQQQ stop distance doubled: 200 / (300 x 44.26) = 1.5062 % of the entry (take-profit 4.5187 %).
The QQQ lines are not rerun (batch 90 stands for them).
DECISION RULE (fixed now): Jose ordered it for Fri 11 Dec, so the $200 TQQQ versions trade on paper whatever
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
TR_T2 = 200.0 / (300 * 44.26)


def main():
    days = b88.load()
    tq = b89.load_tqqq()
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    hist, prev_last = [], None
    R = {k: [] for k in ("C2-MP-T100", "C2-MP-T200", "O1-MP-T100", "O1-MP-T200", "C2-MP-T", "O1-MP-T")}
    for d in sorted(days):
        bars = days[d]
        ok = b88.START <= d <= b88.END and not dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14 and b89.T0 <= d <= b89.T1 and d in tq:
            pc, div = dv.get(d, (prev_last, 0.0))
            pv, h14 = pvt[d], hist[-14:]
            wants = b89.card2_wants(bars, h14, pc, div, pv)
            if wants is not None:
                ib = b89.align(bars, tq[d])
                res = {"C2-MP-T": b89.card2_exec(bars, ib, wants, 0.03, 0.06),
                       "O1-MP-T": b89.o1_exec(bars, ib, h14, pc, div, pv, 3),
                       "C2-MP-T100": b90.card2_trail(bars, ib, wants, b90.TR_T),
                       "C2-MP-T200": b90.card2_trail(bars, ib, wants, TR_T2),
                       "O1-MP-T100": b90.o1_trail(bars, ib, h14, pc, div, pv, b90.TR_T),
                       "O1-MP-T200": b90.o1_trail(bars, ib, h14, pc, div, pv, TR_T2)}
                for k, v in res.items():
                    if v:
                        R[k].append((d, v))
        hist.append(dix.moves(bars))
        prev_last = bars[-1]["c"]
    print("Batch 91: TQQQ lines with a $200 risk and $200 trail (stop 1.5062%, take-profit 3x).\n")
    print("TQQQ 2024-12-03..2026-12-10, $33,333 a trade:")
    out = {}
    for k in ("C2-MP-T", "C2-MP-T100", "C2-MP-T200", "O1-MP-T", "O1-MP-T100", "O1-MP-T200"):
        out[k] = b89.report(k, R[k], b89.TQ_NOTIONAL)
    print()
    for k in ("C2-MP-T200", "O1-MP-T200"):
        r = out[k]
        print(f"{k}: {'losing in the test' if r['total'] < 0 or r['t'] < 0 else 'positive in the test'}"
              f" (total ${r['total']:,.0f}, t {r['t']:.2f}); trades on paper from 11 Dec as Jose ordered")


if __name__ == "__main__":
    main()
