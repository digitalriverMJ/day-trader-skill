"""Bounce grid: 24 variants of Bounce (JBL; JB-1's Bollinger signal turned around), search then hold-out.
Research only, a backtest; not a card in force.

Jose, Wed 16 Dec 2026 ~14:20 ET (after JBL v2 failed, research/run_jbl_v2.py): "Is there any way you could do a
few variations to try and make it work? ... we need to be making $200 a day ... see different iterations of the
same trade strategy and try and find the correct adjustment to make it work." He named the card "Bounce".

RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Nothing here changes a card, a running line or an account.

Data, bands and day rules as research/run_jbl_v2.py (QQQ 1-min SIP, adjusted, 09:30-15:59, BB 20/2 population
std, signal on a bar's close, entry at the next bar's open, signal bars from 09:49, entry bar before 15:30, one
position at a time, no daily cap, flat at the 15:54 bar's open, $100 risk: floor(100 / |entry - stop|) shares,
capped at $200,000; costs 1 cent a share each side, 2 cents as the stress check). VWAP: session VWAP through
the signal bar (typical price x volume).

Raw trigger (JB-1's signal): UP = a bar closes above the upper band with the middle band rising; DOWN = a bar
closes below the lower band with the middle band falling. Bounce SHORTS after UP and BUYS after DOWN.

The grid (3 x 2 x 2 x 2 = 24):
  STRETCH  S0: none. S3: the signal close is at least 0.3% beyond the session VWAP on the trigger side (UP: close
           >= VWAP x 1.003; DOWN: close <= VWAP x 0.997). S6: the same with 0.6%.
  CONFIRM  C0: enter at the next bar's open. C1: wait up to 5 bars after the trigger bar for the first bar that
           closes back inside the band (UP: close < upper band; DOWN: close > lower band) and enter at the bar
           after it; no such bar within 5 bars = no trade. While waiting no other trigger is taken.
  STOP     T: the extreme from the trigger bar to the entry signal bar (highest high for a short, lowest low for a
           long) + / - 0.10, never more than 0.25% from that bar's close. W: entry +/- 0.5%.
  TARGET   D: +$100 (entry +/- 100 / shares). M: the middle band: exit when a bar touches the previous bar's
           middle band (a short: low <= mid[j-1]; a long: high >= mid[j-1]); out at that level, or at the open if
           the bar opens beyond it. Stop checked first; a bar reaching both counts as the stop.
Variant name: B-S{0,3,6}-C{0,1}-{T,W}-{D,M}.

SELECTION (search sample 2016-01-04 to 2023-12-29, 1 cent): among variants with a positive search total and at
least 300 trades, the one with the highest t statistic of per-trade P&L is THE CHOSEN VARIANT. All 24 search
results are printed. No other choice is allowed after the run.
HOLD-OUT (2024-01-02 to 2026-12-15, run once, only the chosen variant is judged):
  H1 hold-out total > 0 at 1 cent and t >= 2; H2 each calendar year 2024, 2025, 2026 positive at 1 cent;
  H3 hold-out total > 0 at 2 cents. PASS only if all three hold. Also printed: $ per trading day (the $200 a
  day goal) and trades per day. A pass is PROPOSED to Jose as a candidate for Account 2, never approved.
  If no variant qualifies in the search, the batch ends with NO CANDIDATE.
Output: trader/research/bounce_grid_out.txt (outside git; no performance numbers in git).
"""
import datetime as dt
import itertools
import os
import statistics as st
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_batch85 import prep  # noqa: E402
from run_batch87 import load, vwap_line  # noqa: E402

SEARCH = (dt.date(2016, 1, 4), dt.date(2023, 12, 29))
HOLD = (dt.date(2024, 1, 2), dt.date(2026, 12, 15))
GRID = [(s, c, t, g) for s, c, t, g in itertools.product((0, 3, 6), (0, 1), ("T", "W"), ("D", "M"))]


def name(v):
    return "B-S%d-C%d-%s-%s" % v


def trigger(b, i, up, mid, lo):
    if i < 20 or mid[i - 1] is None:
        return None
    x = b[i]
    if x["c"] > up[i] and mid[i] > mid[i - 1]:
        return 1
    if x["c"] < lo[i] and mid[i] < mid[i - 1]:
        return -1
    return None


def run_day(v, b):
    S, C, T, G = v
    up, mid, lo, _ = prep(b)
    vw = vwap_line(b)
    n = len(b)
    trades, pos, wait = [], None, None
    for i in range(19, n):
        x, m = b[i], b[i]["m"]
        if pos:
            s, e, stop, tp = pos["s"], pos["e"], pos["stop"], pos["tp"]
            if G == "M":
                tp = mid[i - 1]
            out = None
            if m >= 954:
                out = x["o"]
            elif s == 1:
                if x["o"] <= stop:
                    out = x["o"]
                elif x["l"] <= stop:
                    out = stop
                elif x["o"] >= tp:
                    out = x["o"]
                elif x["h"] >= tp:
                    out = tp
            else:
                if x["o"] >= stop:
                    out = x["o"]
                elif x["h"] >= stop:
                    out = stop
                elif x["o"] <= tp:
                    out = x["o"]
                elif x["l"] <= tp:
                    out = tp
            if out is not None:
                trades.append((s, pos["q"], (out - e) * s))
                pos = None
            continue
        go = None
        if wait:
            up_t = wait["u"]
            wait["hi"] = max(wait["hi"], x["h"])
            wait["lo"] = min(wait["lo"], x["l"])
            if (up_t == 1 and x["c"] < up[i]) or (up_t == -1 and x["c"] > lo[i]):
                go = (-up_t, wait["hi"] if up_t == 1 else wait["lo"], x["c"])
                wait = None
            elif i - wait["i"] >= 5:
                wait = None
                continue
            else:
                continue
        elif m >= 589:
            u = trigger(b, i, up, mid, lo)
            if u and S:
                lim = S / 1000.0
                if (u == 1 and x["c"] < vw[i] * (1 + lim)) or (u == -1 and x["c"] > vw[i] * (1 - lim)):
                    u = None
            if u:
                if C:
                    wait = {"u": u, "i": i, "hi": x["h"], "lo": x["l"]}
                    continue
                go = (-u, x["h"] if u == 1 else x["l"], x["c"])
        if not go or i + 1 >= n or b[i + 1]["m"] >= 930:
            continue
        s, ext, ref = go
        e = b[i + 1]["o"]
        if T == "T":
            cap = ref * 0.0025
            stop = min(ext + 0.10, ref + cap) if s == -1 else max(ext - 0.10, ref - cap)
        else:
            stop = e * (1.005 if s == -1 else 0.995)
        risk = (e - stop) * s
        if risk <= 0:
            continue
        q = min(int(100 // risk), int(200000 // e))
        if q < 1:
            continue
        pos = {"s": s, "e": e, "stop": stop, "tp": e + s * 100.0 / q, "q": q}
    return trades


def stats(rows, cost):
    pnl = [r[3] * r[2] - 2 * cost * r[2] for r in rows]
    if len(pnl) < 2:
        return len(pnl), sum(pnl), 0.0, 0.0
    sd = st.pstdev(pnl)
    t = st.mean(pnl) / (sd / len(pnl) ** 0.5) if sd else 0.0
    won = sum(1 for p in pnl if p > 0) / len(pnl)
    return len(pnl), sum(pnl), t, won


DAYS = None


def work(v):
    rows = []
    for d in sorted(DAYS):
        if SEARCH[0] <= d <= HOLD[1]:
            rows += [(d, s, q, p) for s, q, p in run_day(v, DAYS[d][0])]
    return v, rows


def main():
    global DAYS
    DAYS = load()
    with Pool(min(8, os.cpu_count() or 2)) as pool:
        res = dict(pool.map(work, GRID))
    out = ["SEARCH 2016-01-04..2023-12-29, 1 cent (all 24)"]
    best = None
    for v in GRID:
        sr = [r for r in res[v] if SEARCH[0] <= r[0] <= SEARCH[1]]
        n, tot, t, won = stats(sr, 0.01)
        nd = len({r[0] for r in sr}) or 1
        out.append("  %-16s n %6d  won %5.1f%%  total $%11.0f  t %6.2f  trades/day %4.1f" % (name(v), n, won * 100, tot, t, n / nd))
        if tot > 0 and n >= 300 and (best is None or t > best[1]):
            best = (v, t)
    if best is None:
        out.append("NO CANDIDATE: no variant has a positive search total with >= 300 trades.")
    else:
        v = best[0]
        hr = [r for r in res[v] if HOLD[0] <= r[0] <= HOLD[1]]
        hdays = len({d for d in DAYS if HOLD[0] <= d <= HOLD[1]})
        n, tot, t, won = stats(hr, 0.01)
        _, tot2, _, _ = stats(hr, 0.02)
        yrs = {y: stats([r for r in hr if r[0].year == y], 0.01)[1] for y in (2024, 2025, 2026)}
        g = [tot > 0 and t >= 2, all(yrs[y] > 0 for y in yrs), tot2 > 0]
        out += ["CHOSEN: %s (search t %.2f)" % (name(v), best[1]),
                "HOLD-OUT 2024-01-02..2026-12-15: n %d  won %.1f%%  total $%.0f  t %.2f  at 2c $%.0f" % (n, won * 100, tot, t, tot2),
                "  by year: " + "  ".join("%d $%.0f" % (y, yrs[y]) for y in yrs),
                "  $ per trading day %.2f   trades per day %.1f" % (tot / hdays, n / hdays),
                "  long side $%.0f   short side $%.0f" % (stats([r for r in hr if r[1] == 1], 0.01)[1], stats([r for r in hr if r[1] == -1], 0.01)[1]),
                "  gates " + " ".join("H%d %s" % (k + 1, "pass" if x else "fail") for k, x in enumerate(g)) + (" -> PASS" if all(g) else " -> NO PASS")]
    print("\n".join(out), flush=True)
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trader", "research", "bounce_grid_out.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
