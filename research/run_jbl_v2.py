"""JBL v2: JB-1 turned around (a fade of JB-1's signal). Research only, a backtest; not a card in force.

Jose, Wed 16 Dec 2026 ~14:00 ET, after the shadow account's JB-1 v7 long at 13:50 bought the top of a run:
"Every time the JB1 makes a buy or a sell, the position's already over and it goes against it. So why don't we
use that as the opposite signal? ... make a version 2 of JBL ... once it hits where it thinks it should do the
buy, actually do a short." Then: "yes lock it in and start the test".

RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Nothing here changes a card, a running line or an account.

Data and bands exactly as batches 85/87: QQQ 1-minute SIP (Alpaca, split/dividend adjusted), 09:30-15:59,
Bollinger 20 closes / 2 population std on the session's closes (run_batch85.prep). Days need >= 385 bars and a
bar at 15:54 or later. Signal on a bar's close; entry at the NEXT bar's open. Signal bars from 09:49; the entry
bar must be before 15:30. One position at a time, NO daily cap (as JB-1 v6/v7). Flat at the 15:54 bar's open.

JB-1's raw signal (v1 to v7, unchanged): LONG when a bar closes above the upper band and the middle band is
rising (mid[i] > mid[i-1]); SHORT when a bar closes below the lower band and the middle band is falling.

Variants
  JBL-V2   THE TEST. On JB-1's LONG signal: SHORT. On JB-1's SHORT signal: LONG.
           Stop: the signal bar's high + 0.10 (short) / low - 0.10 (long), never more than 0.25% from the
           signal bar's close. Take: +$100 for the trade.
  JB1-R    The comparison: JB-1's own direction with the same mechanics, its own stop (middle band -/+ 0.10,
           capped at 0.25% from the signal close). Take +$100.
Mechanics for both: shares = floor(100 / |entry - stop|) ($100 risk; entry = the next bar's open), capped so
the position is at most $200,000; if the entry opens at or beyond the stop, no trade. Take price = entry +/-
100 / shares. Each bar: opens through the stop -> out at the open; touches the stop -> out at the stop; opens
through the take -> out at the open; touches the take -> out at the take (a bar reaching both counts as the
stop). No keeper/trail (the take is +$100, below Major's +$200 arm, so the keeper never acts).
Costs: 1 cent a share each side (main), 2 cents as the stress check.

Samples: MAIN 2024-12-03 to 2026-12-02 (Y1 to 2025-12-02, Y2 after); LONG CHECK 2016-01-04 to 2024-12-02;
RECENT 2026-12-03 onwards (shown, not gated).
Gates (as batches 85/87): G1 2y total > 0 at 1c and t >= 2; G2 Y1 and Y2 both positive at 1c; G3 2y positive at
2c; G4 2016-2024 positive at 1c. JBL-V2 PASSES only if all four pass. Two variants are run, one tested; a pass
is PROPOSED to Jose as a candidate (paper or shadow), never approved. Longs and shorts are printed apart.
Output: trader/research/jbl_v2_out.txt (outside git; no performance numbers in git).
"""
import datetime as dt
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_batch85 import prep  # noqa: E402
from run_batch87 import load  # noqa: E402  (reads RESEARCH_DATA/qqq/QQQ-1min-YYYY.json)

MAIN = (dt.date(2024, 12, 3), dt.date(2026, 12, 2))
Y1_END = dt.date(2025, 12, 2)
LONG = (dt.date(2016, 1, 4), dt.date(2024, 12, 2))
RECENT = dt.date(2026, 12, 3)
VARS = ["JBL-V2", "JB1-R"]


def raw_side(b, i, up, mid, lo):
    if i < 20 or mid[i - 1] is None:
        return None
    x = b[i]
    if x["c"] > up[i] and mid[i] > mid[i - 1]:
        return 1
    if x["c"] < lo[i] and mid[i] < mid[i - 1]:
        return -1
    return None


def signal(var, b, i, up, mid, lo):
    s = raw_side(b, i, up, mid, lo)
    if not s:
        return None
    x = b[i]
    cap = x["c"] * 0.0025
    if var == "JBL-V2":
        s = -s
        return (s, min(x["h"] + 0.10, x["c"] + cap)) if s == -1 else (s, max(x["l"] - 0.10, x["c"] - cap))
    raw = mid[i] - 0.10 if s == 1 else mid[i] + 0.10
    return (s, max(raw, x["c"] - cap)) if s == 1 else (s, min(raw, x["c"] + cap))


def run_day(var, b, pdc=None):
    up, mid, lo, _ = prep(b)
    trades, pos, n = [], None, len(b)
    for i in range(19, n):
        x, m = b[i], b[i]["m"]
        if pos:
            s, e, stop, tp = pos["s"], pos["e"], pos["stop"], pos["tp"]
            out = None
            if m >= 954:
                out = x["o"]
            elif s == 1:
                out = x["o"] if x["o"] <= stop else stop if x["l"] <= stop else x["o"] if x["o"] >= tp else tp if x["h"] >= tp else None
            else:
                out = x["o"] if x["o"] >= stop else stop if x["h"] >= stop else x["o"] if x["o"] <= tp else tp if x["l"] <= tp else None
            if out is not None:
                trades.append((s, pos["q"], (out - e) * s))
                pos = None
            continue
        if m < 589 or i + 1 >= n or b[i + 1]["m"] >= 930:
            continue
        sig = signal(var, b, i, up, mid, lo)
        if not sig:
            continue
        s, stop = sig
        e = b[i + 1]["o"]
        risk = (e - stop) * s
        if risk <= 0:
            continue
        q = min(int(100 // risk), int(200000 // e))
        if q < 1:
            continue
        pos = {"s": s, "e": e, "stop": stop, "tp": e + s * 100.0 / q, "q": q}
    return trades


def summarize(rows, cost):
    pnl = [r[3] * r[2] - 2 * cost * r[2] for r in rows]
    if not pnl:
        return "n     0", 0.0, 0.0
    mu = st.mean(pnl)
    sd = st.pstdev(pnl) if len(pnl) > 1 else 0
    t = mu / (sd / len(pnl) ** 0.5) if sd else 0
    won = sum(1 for p in pnl if p > 0)
    return f"n {len(pnl):5d}  won {won / len(pnl):5.1%}  avg ${mu:7.2f}  total ${sum(pnl):10.2f}  t {t:5.2f}", sum(pnl), t


def main():
    days = load()
    out = []
    for v in VARS:
        rows = [(d, s, q, p) for d in sorted(days) for s, q, p in run_day(v, days[d][0])]
        mr = [r for r in rows if MAIN[0] <= r[0] <= MAIN[1]]
        y1 = [r for r in mr if r[0] <= Y1_END]
        y2 = [r for r in mr if r[0] > Y1_END]
        lg = [r for r in rows if LONG[0] <= r[0] <= LONG[1]]
        rc = [r for r in rows if r[0] >= RECENT]
        s1, tot1, t1 = summarize(mr, 0.01)
        _, tot2, _ = summarize(mr, 0.02)
        _, ty1, _ = summarize(y1, 0.01)
        _, ty2, _ = summarize(y2, 0.01)
        sl, tl, _ = summarize(lg, 0.01)
        g = [tot1 > 0 and t1 >= 2, ty1 > 0 and ty2 > 0, tot2 > 0, tl > 0]
        out += [f"== {v}", f"   2y 1c      {s1}", f"   Y1 {ty1:+.0f} | Y2 {ty2:+.0f} | 2y at 2c {tot2:+.0f}",
                f"   long side  {summarize([r for r in mr if r[1] == 1], 0.01)[0]}",
                f"   short side {summarize([r for r in mr if r[1] == -1], 0.01)[0]}",
                f"   2016-2024  {sl}",
                f"   since 3 Dec 2026 {summarize(rc, 0.01)[0]}",
                "   gates " + " ".join(f"G{k + 1} {'pass' if x else 'fail'}" for k, x in enumerate(g)) + (" -> PASS" if all(g) else " -> NO PASS")]
        print("\n".join(out[-8:]), flush=True)
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trader", "research", "jbl_v2_out.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
