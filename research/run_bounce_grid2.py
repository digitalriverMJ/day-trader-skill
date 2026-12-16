"""Bounce grid round 2: 144 variants of Bounce (fade a close beyond a Bollinger band), search then hold-out.
Research only, a backtest; not a card in force.

Jose, Wed 16 Dec 2026 ~14:30 ET, after round 1 (research/run_bounce_grid.py, 24 variants, all negative in the
search, no candidate): "do another version and test it and carry on until you see which versions are working
better, and then home in and dial into those versions and try and perfect them."

RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Nothing here changes a card, a running line or an account.
Round 1 used only the 2016-2023 search sample, so the 2024-2026 hold-out is still unseen.

Data and day rules as run_bounce_grid.py (QQQ 1-min SIP, adjusted, 09:30-15:59; session VWAP; $100 risk:
floor(100 / |entry - stop|) shares, capped at $200,000; one position at a time; no daily cap; costs 1 cent a share
each side, 2 cents stress). Signal on a bar's close, entry at the next bar's open.

Grid (2 x 3 x 2 x 2 x 2 x 3 = 144), turn confirmation always on (round 1's C1):
  BARS    1: 1-minute bars. 5: 5-minute bars built from the 1-minute bars (09:30, 09:35, ...; o = first open,
          h = max, l = min, c = last close, v = sum). Signal bars from 09:49 (1-min) / the 09:45 bar (5-min,
          closes 09:50); the entry bar starts before 15:30; flat at the open of the 15:54 (1-min) / 15:55 (5-min) bar.
  K       Band width 2.0, 2.5 or 3.0 population std over 20 closes of the bar size used.
  SLOPE   R: the middle band must slope with the trigger (as JB-1: UP needs mid[i] > mid[i-1]). N: no slope test.
  STRETCH S0: none. S5: the trigger close is at least 0.5% beyond the session VWAP on the trigger side.
  Trigger UP = close > upper band (and slope/stretch); DOWN = close < lower band. Bounce SHORTS after UP and
          BUYS after DOWN, after confirmation: wait up to 5 bars after the trigger bar for the first bar that
          closes back inside the band; enter at the bar after it; none within 5 bars = no trade.
  STOP    W5: entry +/- 0.5%. W10: entry +/- 1.0%.
  EXIT    M: the middle band (a bar touching the previous bar's middle band; out at that level, or the open if
          the bar opens beyond it). X: time exit at the open of the 15th 1-min bar / 3rd 5-min bar after entry.
          D2: +$200 (entry +/- 200 / shares). The stop is always checked first; a bar reaching both is the stop.
Variant name: B2-{1,5}m-K{20,25,30}-{R,N}-S{0,5}-{W5,W10}-{M,X,D2}.

SELECTION (search 2016-01-04 to 2023-12-29, 1 cent): among variants with a positive search total and at least
300 trades, the highest t statistic of per-trade P&L is THE CHOSEN VARIANT. All 144 are printed, sorted by t.
HOLD-OUT (2024-01-02 to 2026-12-15, run once, the chosen variant only): H1 total > 0 at 1c and t >= 2; H2 each
year 2024, 2025, 2026 positive at 1c; H3 total > 0 at 2c. PASS only if all three hold. 168 variants have now been
searched (24 + 144), so a single search t near 3 can come by luck; only the hold-out decides. Printed: $ per
trading day and trades per day. A pass is PROPOSED to Jose for Account 2, never approved. No search winner =
NO CANDIDATE. Output: trader/research/bounce_grid2_out.txt (outside git).
"""
import datetime as dt
import itertools
import os
import statistics as st
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_batch87 import load, vwap_line  # noqa: E402

SEARCH = (dt.date(2016, 1, 4), dt.date(2023, 12, 29))
HOLD = (dt.date(2024, 1, 2), dt.date(2026, 12, 15))
GRID = list(itertools.product((1, 5), (2.0, 2.5, 3.0), ("R", "N"), (0, 5), (5, 10), ("M", "X", "D2")))


def name(v):
    bs, k, sl, sx, w, ex = v
    return "B2-%dm-K%d-%s-S%d-W%d-%s" % (bs, int(k * 10), sl, sx, w, ex)


def five(b):
    out, cur = [], None
    for x in b:
        m5 = x["m"] - (x["m"] - 570) % 5
        if cur is None or cur["m"] != m5:
            cur = {"m": m5, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x["v"]}
            out.append(cur)
        else:
            cur["h"], cur["l"], cur["c"], cur["v"] = max(cur["h"], x["h"]), min(cur["l"], x["l"]), x["c"], cur["v"] + x["v"]
    return out


def bands(b, k):
    c = [x["c"] for x in b]
    n = len(b)
    up, mid, lo = [None] * n, [None] * n, [None] * n
    for i in range(19, n):
        w = c[i - 19:i + 1]
        mu = sum(w) / 20
        sd = st.pstdev(w)
        up[i], mid[i], lo[i] = mu + k * sd, mu, mu - k * sd
    return up, mid, lo


def run_day(v, b1):
    bs, k, sl, sx, w, ex = v
    b = b1 if bs == 1 else five(b1)
    first, last_entry, flat, hold_n = (589, 930, 954, 15) if bs == 1 else (585, 930, 955, 3)
    up, mid, lo = bands(b, k)
    vw = vwap_line(b)
    n = len(b)
    trades, pos, wait = [], None, None
    for i in range(19, n):
        x, m = b[i], b[i]["m"]
        if pos:
            s, e, stop = pos["s"], pos["e"], pos["stop"]
            out = None
            if m >= flat or (ex == "X" and i >= pos["i"] + hold_n):
                out = x["o"]
            else:
                tp = mid[i - 1] if ex == "M" else (pos["tp"] if ex == "D2" else None)
                if s == 1:
                    if x["o"] <= stop:
                        out = x["o"]
                    elif x["l"] <= stop:
                        out = stop
                    elif tp is not None and x["o"] >= tp:
                        out = x["o"]
                    elif tp is not None and x["h"] >= tp:
                        out = tp
                else:
                    if x["o"] >= stop:
                        out = x["o"]
                    elif x["h"] >= stop:
                        out = stop
                    elif tp is not None and x["o"] <= tp:
                        out = x["o"]
                    elif tp is not None and x["l"] <= tp:
                        out = tp
            if out is not None:
                trades.append((s, pos["q"], (out - e) * s))
                pos = None
            continue
        go = None
        if wait:
            u = wait["u"]
            if (u == 1 and x["c"] < up[i]) or (u == -1 and x["c"] > lo[i]):
                go = -u
                wait = None
            elif i - wait["i"] >= 5:
                wait = None
                continue
            else:
                continue
        elif m >= first and i >= 20:
            u = 1 if x["c"] > up[i] else (-1 if x["c"] < lo[i] else None)
            if u and sl == "R" and not ((u == 1 and mid[i] > mid[i - 1]) or (u == -1 and mid[i] < mid[i - 1])):
                u = None
            if u and sx:
                lim = sx / 1000.0
                if (u == 1 and x["c"] < vw[i] * (1 + lim)) or (u == -1 and x["c"] > vw[i] * (1 - lim)):
                    u = None
            if u:
                wait = {"u": u, "i": i}
            continue
        if not go or i + 1 >= n or b[i + 1]["m"] >= last_entry:
            continue
        s = go
        e = b[i + 1]["o"]
        stop = e * (1 - s * w / 1000.0)
        q = min(int(100 // (e * w / 1000.0)), int(200000 // e))
        if q < 1:
            continue
        pos = {"s": s, "e": e, "stop": stop, "tp": e + s * 200.0 / q, "q": q, "i": i + 1}
    return trades


def stats(rows, cost):
    pnl = [r[3] * r[2] - 2 * cost * r[2] for r in rows]
    if len(pnl) < 2:
        return len(pnl), sum(pnl), 0.0, 0.0
    sd = st.pstdev(pnl)
    t = st.mean(pnl) / (sd / len(pnl) ** 0.5) if sd else 0.0
    return len(pnl), sum(pnl), t, sum(1 for p in pnl if p > 0) / len(pnl)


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
    sdays = len({d for d in DAYS if SEARCH[0] <= d <= SEARCH[1]})
    table, best = [], None
    for v in GRID:
        sr = [r for r in res[v] if SEARCH[0] <= r[0] <= SEARCH[1]]
        n, tot, t, won = stats(sr, 0.01)
        table.append((t, "  %-28s n %6d  won %5.1f%%  total $%10.0f  t %6.2f  $/day %7.2f" % (name(v), n, won * 100, tot, t, tot / sdays)))
        if tot > 0 and n >= 300 and (best is None or t > best[1]):
            best = (v, t)
    out = ["SEARCH 2016-01-04..2023-12-29, 1 cent (all 144, best t first)"] + [r[1] for r in sorted(table, reverse=True)]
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
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trader", "research", "bounce_grid2_out.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
