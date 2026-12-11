"""Batch 90: the four MP lines with a fixed $100 risk and a $100 trailing stop.
Jose, 10 Dec 2026 23:4x ET: "instead of risking 3%, I want you to risk a fixed dollar amount of $100 per
trade ... $100 or above, do a trail stop. So we are risking $100. We're not risking percentages anymore,
but still execute on your own with the bracket." Research only. RULES WRITTEN AND COMMITTED BEFORE THE RUN.

SIGNALS: unchanged, exactly batch 89 (Card 2 MP and O1 MP on QQQ, Major's weekly and monthly PP filter).
SHARES: unchanged, 74 QQQ and 300 TQQQ a line.
EXIT (all four lines):
  - Initial stop $100 from the fill: $100 / shares per share (74 QQQ: $1.35; 300 TQQQ: $0.33).
  - Trailing: the stop follows the best price since the fill, always $100 / shares behind it, and only moves
    in the trade's favour. So after +$100 the trade is at breakeven, after +$200 it locks +$100.
  - Take-profit leg (the bracket needs one): +$300 (3 x the risk), a ceiling.
  - Card 2 MP lines keep their check exits (flat or flip at a later check) and re-entry at a later check.
    O1 MP lines exit only at the stop, the target or the close; no new entry after 4 losers.
  - Walk on 1-minute bars: first the minute's open through the stop (exit at the open), then its low/high
    against the stop as it stood at the start of the minute, then the take-profit; only after that does the
    minute's best price move the stop (no credit for a move and a reversal inside one minute). Flat at close.
SCALING TO THE PAST: QQQ cost about $100 in 2016, so a fixed $1.35 a share meant a much wider stop then.
The test keeps today's proportions instead: stop distance = $100 / (shares x price on 10 Dec 2026) of the
entry price, i.e. QQQ 100 / (74 x 632.60) = 0.2136 %, TQQQ 100 / (300 x 44.26) = 0.7531 %; target 3x that.
Sizes, costs, statistic, samples and data exactly as batch 89 (QQQ 1x $100,000; TQQQ $33,333; 1 cent a
side plus commission; 2 cents for the cost check).
DECISION RULE (fixed now): Jose ordered this for Fri 11 Dec, so the $100-trail versions trade on paper from
11 Dec whatever this shows. The result is for information. Any line whose total or t is below 0 at 1 cent is
reported to Jose as "losing in the test" with the batch 89 version beside it, and Jose is asked whether to
keep it. No rule is changed because of this run.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch88 as b88  # noqa: E402
import run_batch89 as b89  # noqa: E402

dix = b88.dix
TR_Q = 100.0 / (74 * 632.60)
TR_T = 100.0 / (300 * 44.26)
CAP_R = 3.0


def walk_trail(ib, k0, side, entry, tr, end_k, check_exit=None):
    """Walk a trailing-stop trade from fill minute k0. tr = stop distance as a fraction of entry.
    check_exit(k) -> True if a signal exit happens at ib[k+1]'s open. Returns (exit, exit_t, why, k)."""
    d = entry * tr
    stop, tgt, best = entry - side * d, entry + side * CAP_R * d, entry
    for k in range(k0, end_k + 1):
        x = ib[k]
        if x is None:
            continue
        if k > k0 and ((side > 0 and x["o"] <= stop) or (side < 0 and x["o"] >= stop)):
            return x["o"], x["t"], "stop", k
        if (side > 0 and x["l"] <= stop) or (side < 0 and x["h"] >= stop):
            return stop, x["t"], "stop", k
        if (side > 0 and x["h"] >= tgt) or (side < 0 and x["l"] <= tgt):
            return (max(tgt, x["o"]) if side > 0 else min(tgt, x["o"])), x["t"], "target", k
        best = max(best, x["h"]) if side > 0 else min(best, x["l"])
        stop = max(stop, best - d) if side > 0 else min(stop, best + d)
        if k == end_k:
            return x["c"], x["t"], "close", k
        if check_exit and check_exit(k):
            nb = ib[k + 1]
            if nb is not None:
                return nb["o"], nb["t"], "signal", k + 1
    return None


def card2_trail(qbars, ib, wants, tr):
    n = len(qbars)
    trades, k = [], 0
    while k < n - 1:
        if k in wants and wants[k] and ib[k + 1] is not None:
            side, k0 = wants[k], k + 1
            entry = ib[k0]["o"]
            r = walk_trail(ib, k0, side, entry, tr, n - 1,
                           lambda j, s=side: j in wants and wants[j] != s and j < n - 1)
            if r is None:
                break
            trades.append({"side": side, "entry": entry, "entry_t": ib[k0]["t"], "exit": r[0], "exit_t": r[1],
                           "why_exit": r[2]})
            # a signal exit fills at minute r[3]; the check that caused it was r[3] - 1 and may flip
            k = r[3] - 1 if r[2] == "signal" else r[3] + 1
            if r[2] == "signal":
                if wants.get(k) and ib[k + 1] is not None:
                    continue  # flip: enter the other side at the same open
                k += 1
            continue
        k += 1
    return trades


def o1_trail(qbars, ib, history, pc, div, pv, tr):
    sig = dix.sigma_from(history, 14, 10)
    if not qbars or not sig or pc is None or len(history) < 14:
        return []
    o = qbars[0]["o"]
    up, lo = max(o, pc - div), min(o, pc - div)
    p = b88.O1P
    t0, n = qbars[0]["t"], len(qbars)
    day = b89.dt.datetime.fromtimestamp(t0, b89.NY).date()
    end_ts = dix.core.ts_at(day, "15:59")
    end = max([k for k in range(n) if qbars[k]["t"] < end_ts] or [0])
    trades, losses, i = [], 0, 0
    while i < end:
        b = qbars[i]
        m = dix.minute_of(b, t0)
        s = sig.get(m)
        if losses < p["max_losses"] and 30 <= m <= p["last_check_min"] and m % 30 == 0 and s:
            ub, lb = up * (1 + s), lo * (1 - s)
            side = 1 if b["c"] > ub else -1 if b["c"] < lb else 0
            if side and not b88.mp_ok(side, b["c"], pv):
                side = 0
            if side and ib[i + 1] is not None:
                ke = i + 1
                te = ib[ke]["o"]
                r = walk_trail(ib, ke, side, te, tr, end)
                if r is not None:
                    trades.append({"side": side, "entry_t": ib[ke]["t"], "entry": te, "exit_t": r[1],
                                   "exit": r[0], "why_exit": r[2]})
                    if (r[0] - te) * side < 0:
                        losses += 1
                    i = r[3] + 1
                    continue
        i += 1
    return trades


def main():
    days = b88.load()
    tq = b89.load_tqqq()
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    hist, prev_last = [], None
    R = {k: [] for k in ("C2-MP-BR", "O1-MP", "C2-MP-100", "O1-MP-100", "C2-MP-T", "O1-MP-T",
                         "C2-MP-T100", "O1-MP-T100")}
    for d in sorted(days):
        bars = days[d]
        ok = b88.START <= d <= b88.END and not dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14:
            pc, div = dv.get(d, (prev_last, 0.0))
            pv, h14 = pvt[d], hist[-14:]
            wants = b89.card2_wants(bars, h14, pc, div, pv)
            if wants is not None:
                res = {"C2-MP-BR": b89.card2_exec(bars, bars, wants, 0.01, 0.02),
                       "O1-MP": b89.o1_exec(bars, bars, h14, pc, div, pv, 1),
                       "C2-MP-100": card2_trail(bars, bars, wants, TR_Q),
                       "O1-MP-100": o1_trail(bars, bars, h14, pc, div, pv, TR_Q)}
                if b89.T0 <= d <= b89.T1 and d in tq:
                    ib = b89.align(bars, tq[d])
                    res.update({"C2-MP-T": b89.card2_exec(bars, ib, wants, 0.03, 0.06),
                                "O1-MP-T": b89.o1_exec(bars, ib, h14, pc, div, pv, 3),
                                "C2-MP-T100": card2_trail(bars, ib, wants, TR_T),
                                "O1-MP-T100": o1_trail(bars, ib, h14, pc, div, pv, TR_T)})
                for k, v in res.items():
                    if v:
                        R[k].append((d, v))
        hist.append(dix.moves(bars))
        prev_last = bars[-1]["c"]
    print("Batch 90: $100 risk with a $100 trailing stop (QQQ stop 0.2136%%, TQQQ 0.7531%%, take-profit 3x).\n")
    print("QQQ 2016-01-04..2026-12-10, 1x $100,000 a trade (batch 89 version above, $100 trail below):")
    out = {}
    for k in ("C2-MP-BR", "C2-MP-100", "O1-MP", "O1-MP-100"):
        out[k] = b89.report(k, R[k], 100000.0, gates88=True)
    print("\nTQQQ 2024-12-03..2026-12-10, $33,333 a trade:")
    for k in ("C2-MP-T", "C2-MP-T100", "O1-MP-T", "O1-MP-T100"):
        out[k] = b89.report(k, R[k], b89.TQ_NOTIONAL)
    print()
    for k in ("C2-MP-100", "O1-MP-100", "C2-MP-T100", "O1-MP-T100"):
        r = out[k]
        print(f"{k}: {'losing in the test: ask Jose whether to keep it' if r['total'] < 0 or r['t'] < 0 else 'positive in the test'}"
              f" (total ${r['total']:,.0f}, t {r['t']:.2f}); trades on paper from 11 Dec as Jose ordered")


if __name__ == "__main__":
    main()
