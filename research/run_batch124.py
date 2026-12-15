"""Batch 124: EARLIER JB-1 ENTRIES (touch entry, narrower and faster bands).
Jose, Tue 15 Dec 2026 about 13:50 ET: JB-1 gets in too late. Today every JB-1 entry came after a run of 1.6 to 4.3
points, with a stop only 1.0 to 1.8 points away. He wants JB-1 to get into the moves EARLIER. Already tested and
not repeated here: batch 117 (pullback entries, run cap, tight stop), batch 118 (30-second bars), batch 120
(big-move override). Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py,
jb1_bb.py, a card file or a trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED
BEFORE THE FIRST RUN. Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS: batch 120's BASE exactly (research/run_batch120.py, run_batch117.py, run_batch115.py):
batch 108's sim_desk with the P400 exit (each line its own take at +$400; keeper at +$200, lock +$100, then trail
0.5%; $100 risk at the line's stop, shares = floor(100 / |entry - stop|), stop rounded to the cent as live; 1 cent a
share a side; flat at the open of the 15:54 minute); the $750 daily loss limit on new entries, shared by every
line. DESK = batch 108's ten lines with no daily trade limits (batch 119's no_limit) + JB-1 v6 (batch 109's rule,
no daily cap). GATE = batch 115's live_gate (desk.card_filter as live, JB-1 on F2, plus F2 against the side blocks
a new entry on every line; DAY on every line; OPEN before 10:30). Data: run_batch88.load (RESEARCH_DATA cache, no
new download), trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
REPRODUCTION CHECK (printed first): BASE must equal batch 120's BASE row (trades, total, max drawdown, read from
trader/research/batch120_out.txt). If it does not, the script prints FAILED CHECK and stops. A second check: this
script's own JB-1 signal builder in close mode with 20 bars / 2.0 std must give exactly batch 109's events on every
day (else FAILED CHECK and stop).

THE ONE ENGINE CHANGE: a JB-1 event may carry its own fill price. batch 108's sim_desk is used unchanged; only its
module-level entry_px is wrapped: when the event's stop field is a pair (stop, fill price), the entry price is that
fill price instead of the bar's open (the stop is cents-rounded and the shares sized from it exactly as live). For
every other event the original entry_px runs, so BASE goes through the same code. On the fill minute the engine
then checks the stop on that minute's low / high (the stop is assumed hit after the fill when the minute reaches
both), then the take on the high / low, then the best price (for a buy stop the minute's high comes at or after
the fill, and the low for a sell stop). The gate is read at the start of the fill minute (bars closed by then).

JB-1 SIGNALS (only JB-1 changes; every other line, the gate, the exits and the limits are as live). Bollinger band
of n closes with k population standard deviations on the day's 1-minute bars from 09:30; middle M, upper U, lower L.
The middle band must slope the side's way (as live). No order when the entry bar starts at or after 15:30 or at or
after the 15:54 flat minute. One JB-1 position at a time (the engine), re-entry from the minute after an exit.
  CLOSE entry (as live): signal bar i: close[i] > U[i] and M[i] > M[i-1] (long), close[i] < L[i] and M[i] < M[i-1]
    (short), the band including bar i. Market entry at the open of bar i+1. Stop M[i] - 0.10 (long) / + 0.10
    (short), at most 0.25% from the entry. Skipped when the risk is <= 0.02 or the stop is on the wrong side.
  TOUCH entry: on bar j the band is the one computed from the closes up to bar j-1 (U[j-1], M[j-1], L[j-1]), with
    M[j-1] > M[j-2] for a long (< for a short). A buy stop sits at U[j-1] rounded up to the cent and a sell stop at
    L[j-1] rounded down to the cent. The touch is detected with bar j's high (buy) / low (sell): high[j] >= the buy
    stop price fills a long at that price, or at open[j] if open[j] is already at or above it (a gap through);
    low[j] <= the sell stop price fills a short likewise. If both touch on the same bar, no trade (cannot tell
    which came first). Stop M[j-1] - 0.10 (long) / + 0.10 (short), at most 0.25% from the fill. Skipped when the
    risk is <= 0.02 or the stop is on the wrong side. The event is recorded on signal bar j-1 so the engine enters
    on bar j.
VARIANTS:
  BASE            20 / 2.0, close entry (live).
  TOUCH           20 / 2.0, touch entry.
  K15             20 / 1.5, close entry.
  K15-TOUCH       20 / 1.5, touch entry.
  BB10            10 / 2.0, close entry.
  BB10-K15-TOUCH  10 / 1.5, touch entry.
  TOUCH-CHOPFREE  TOUCH, and while batch 116's CHOP XONLY read is on at the entry minute (from 10:30, 4 or more VWAP
                  crosses in the last 60 closed 1-minute bars; run_batch116.prep_chop unchanged) JB-1 has no trend
                  gate at all (F1, F2, F4, DAY and OPEN do not apply to it), as the live chop rule (commit 629187e).
                  Other lines keep the gate of BASE.
INFORMATION ROW (no pass rule): CHOPFREE = BASE's close entry with TOUCH-CHOPFREE's gate (to separate the gate
  effect from the touch effect).
PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats BASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  BASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs
  BASE, blocks of 20 trade days, 1,000 draws, seed 124; share of draws ahead, full sample and hold-out; a pass under
  0.90 full sample is flagged "could be luck".
REPORTED per variant: trades, won %, desk total, max drawdown, dev / check / hold-out and the difference vs BASE,
  bootstrap, PASS / fail; JB-1's own trades (line_stats: count, won %, total, per period); for the JB-1 trades taken
  inside the desk, the average run before entry = points from the 30-minute extreme to the entry price (long: fill
  minus the lowest low of the 30 closed 1-minute bars before the entry minute, from 09:30 that day; short: the
  highest high minus the fill), also in % of price, and the average risk per share (entry to stop), vs BASE.
TODAY (15 Dec 2026): QQQ 1-minute bars from Yahoo's chart JSON, one request saved as scratchpad/b124/
  qqq_yahoo_1m_5d.json ($B124_TODAY overrides; never data.alpaca.markets), loaded as batch 116 (regular session,
  bars with a missing value skipped, the last bar dropped), missing minutes filled flat as batch 107. JB-1 ALONE
  under each variant (one position at a time, no trend gate: 15 Dec is a CHOP day on the live desk, so the live
  gate blocks nothing today; the rest of the desk is not modelled; a trade still open at the last bar is marked at
  its close): every entry with time, side, fill, stop, run before entry and exit; and, for each live JB-1 entry
  (09:56 short 634.39, 10:51 long 633.21, 11:08 long 634.64, 11:55 long 635.03, 13:06 long 634.33, 13:35 short
  631.43), the variant's first same-side entry in the 30 minutes up to and including the live entry minute.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch124.py > trader/research/batch124_out.txt

AMENDMENTS:
  A1 (before any of its variants was run, Tue 15 Dec 2026 about 14:10 ET; the seven variants above were already
     running). Jose's further earlier-entry idea: enter when the price crosses the Bollinger MIDDLE line (the
     20-minute average). Three extra variants with the pass rule, vs the same BASE:
       MIDX           20 / 2.0 band. Signal bar i: close[i] < M[i] after close[i-1] >= M[i-1] is a short, close[i] >
                      M[i] after close[i-1] <= M[i-1] is a long (each M is that bar's own 20-close middle line).
                      The middle line must slope the trade's way over 3 bars: M[i] < M[i-3] for a short, M[i] >
                      M[i-3] for a long. Market entry at the open of bar i+1 (as live). Stop = the opposite band
                      (L[i] for a long, U[i] for a short), its distance from the entry held between 0.05% (floor)
                      and 0.25% (cap) of the entry price; no trade when the entry open is already at or beyond the
                      opposite band, or the risk is <= 0.02. Everything else as live (15:30 / 15:54 cut-offs, one
                      at a time, gate of BASE).
       MIDX-NOSLOPE   MIDX without the slope condition.
       MIDX-CHOPFREE  MIDX, with no trend gate for JB-1 while CHOP XONLY is on (as TOUCH-CHOPFREE).
     Reported like the others (desk, periods, bootstrap, PASS / fail, JB-1's own trades, run before entry, today).
     Run: with B124_ONLY=A1 the script runs BASE (and its checks) and only these three variants, bootstrap seed 124
     drawn in this order, and the output is appended to batch124_out.txt; a full run gives every variant.
  A2 (before any of its variants was run, Tue 15 Dec 2026 about 14:20 ET; A1 was running). Jose: "When there's a
     huge breakout, a strong, powerful candle that breaks that blue line [the BB20 middle line], if it be a red
     candle or a green candle, backtest that position to do a buy or a sell." Three extra variants with the pass
     rule, vs the same BASE:
       MIDX-STRONG    Signal bar i (a 1-minute candle; M[i] = the 20-close middle line including bar i, as drawn on
                      the chart): a green candle (close > open) with open[i] < M[i] < close[i] is a long; a red
                      candle (close < open) with open[i] > M[i] > close[i] is a short. Strong: body = |close - open|
                      >= 1.5 x the mean body of the 20 previous candles i-20..i-1 (from 09:30 that day; mean > 0)
                      AND body >= 60% of the candle's own high - low range. No slope condition. Market entry at the
                      open of bar i+1 (as live). Stop = low[i] - 0.02 (long) / high[i] + 0.02 (short), its distance
                      from the entry held between 0.05% (floor) and 0.25% (cap) of the entry price; no trade when the
                      entry open is already at or beyond that raw stop, or the risk is <= 0.02. Everything else as
                      live (15:30 / 15:54 cut-offs, one at a time, gate of BASE).
       MIDX-STRONG2   as MIDX-STRONG with body >= 2.0 x the mean body.
       MIDX-STRONG-CHOPFREE  MIDX-STRONG, with no trend gate for JB-1 while CHOP XONLY is on (as TOUCH-CHOPFREE).
     Reported like the others. Run: B124_ONLY=A2 runs BASE (and its checks) and only these three, bootstrap seed
     124 drawn in this order, output appended to batch124_out.txt.
"""
import datetime as dt
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch120 as b120  # noqa: E402

b119, b116, b115, b112 = b120.b119, b120.b116, b120.b115, b120.b112
b108, b108d, b109 = b120.b108, b120.b108d, b120.b109
b107, b105, b106, b95, b88 = b120.b107, b120.b105, b120.b106, b120.b95, b120.b88
core = b120.core
PERIODS = b108.PERIODS
SEED = 124
MODE = "P400"
JB1 = b112.JB1
hm = b107.hm
LAST_ENTRY_M = b109.LAST_ENTRY_M
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b124", "qqq_yahoo_1m_5d.json")
REPO = os.path.dirname(HERE)
B120_OUT = os.path.join(REPO, "trader", "research", "batch120_out.txt")
RUN_BARS = 30
LIVE_TODAY = [(-1, "09:56", 634.39), (1, "10:51", 633.21), (1, "11:08", 634.64), (1, "11:55", 635.03),
              (1, "13:06", 634.33), (-1, "13:35", 631.43)]

VARIANTS = [  # name, n, k, mode, chopfree, information only
    ("TOUCH", 20, 2.0, "touch", False, False),
    ("K15", 20, 1.5, "close", False, False),
    ("K15-TOUCH", 20, 1.5, "touch", False, False),
    ("BB10", 10, 2.0, "close", False, False),
    ("BB10-K15-TOUCH", 10, 1.5, "touch", False, False),
    ("TOUCH-CHOPFREE", 20, 2.0, "touch", True, False),
    ("CHOPFREE", 20, 2.0, "close", True, True),
    ("MIDX", 20, 2.0, "midx", False, False),
    ("MIDX-NOSLOPE", 20, 2.0, "midx-noslope", False, False),
    ("MIDX-CHOPFREE", 20, 2.0, "midx", True, False),
    ("MIDX-STRONG", 20, 2.0, "strong15", False, False),
    ("MIDX-STRONG2", 20, 2.0, "strong20", False, False),
    ("MIDX-STRONG-CHOPFREE", 20, 2.0, "strong15", True, False),
]
A1 = ("MIDX", "MIDX-NOSLOPE", "MIDX-CHOPFREE")
A2 = ("MIDX-STRONG", "MIDX-STRONG2", "MIDX-STRONG-CHOPFREE")
AMEND = {"A1": A1, "A2": A2}
STRONG_N, STRONG_RANGE, STRONG_PAD = 20, 0.60, 0.02
STRONG_MULT = {"strong15": 1.5, "strong20": 2.0}
MIDX_SLOPE_BARS = 3
MIDX_MIN, MIDX_MAX = 0.0005, 0.0025


# ---------------------------------------------------------------- the one engine change: an event's own fill price

_entry_px0 = b108.entry_px


def entry_px124(card, D, e, side):
    st = D.get("_istop")
    if card["kind"] == "enter" and isinstance(st, tuple):
        stop, P = st
        B = D["B"]
        if B[e] is None:
            return None
        S = b107.cents_stop(stop, side)
        if (P - S) * side <= 0:
            return None
        q = int(np.floor(b108.RISK / abs(P - S) + 1e-9))
        if q < 1:
            return None
        return B, P, S, q
    return _entry_px0(card, D, e, side)


b108.entry_px = entry_px124


# ---------------------------------------------------------------- JB-1 signals

def bands(c, n, k):
    out = [None] * len(c)
    for i in range(n - 1, len(c)):
        out[i] = b115.band(c, i, n, k)
    return out


def jb_events124(D, n, k, mode, cache=None):
    """[(signal bar g, side, stop or (stop, fill))]; entry on g + 1. Also D['jbrun'][(g + 1)] = (run, P)."""
    B = D["B"]
    k0 = next((i for i, b in enumerate(B) if b is not None and b["m"] >= 570), None)
    ev = []
    if k0 is None:
        return ev
    sub = B[k0:]
    if not all(b is not None for b in sub):
        return ev
    c = [b["c"] for b in sub]
    key = (n, k)
    if cache is not None and key in cache:
        bd = cache[key]
    else:
        bd = bands(c, n, k)
        if cache is not None:
            cache[key] = bd
    if mode == "close":
        for i in range(n, len(sub) - 1):
            g = k0 + i
            if g + 1 >= D["F"]:
                break
            if sub[i + 1]["m"] >= LAST_ENTRY_M:
                break
            u, m, lo = bd[i]
            m0 = bd[i - 1][1]
            side = -1 if (c[i] < lo and m < m0) else (1 if (c[i] > u and m > m0) else 0)
            if not side:
                continue
            P = sub[i + 1]["o"]
            stop = min(m + 0.10, P * 1.0025) if side < 0 else max(m - 0.10, P * 0.9975)
            if abs(P - stop) <= 0.02 or side * (P - stop) <= 0:
                continue
            ev.append((g, side, stop))
        return ev
    if mode in ("midx", "midx-noslope"):
        for i in range(n - 1 + MIDX_SLOPE_BARS, len(sub) - 1):
            g = k0 + i
            if g + 1 >= D["F"]:
                break
            if sub[i + 1]["m"] >= LAST_ENTRY_M:
                break
            u, m, lo = bd[i]
            m1 = bd[i - 1][1]
            m3 = bd[i - MIDX_SLOPE_BARS][1]
            side = 0
            if c[i] < m and c[i - 1] >= m1 and (mode == "midx-noslope" or m < m3):
                side = -1
            elif c[i] > m and c[i - 1] <= m1 and (mode == "midx-noslope" or m > m3):
                side = 1
            if not side:
                continue
            P = sub[i + 1]["o"]
            opp = lo if side > 0 else u
            if side * (P - opp) <= 0:
                continue
            dist = min(max(side * (P - opp), P * MIDX_MIN), P * MIDX_MAX)
            stop = P - side * dist
            if abs(P - stop) <= 0.02:
                continue
            ev.append((g, side, stop))
        return ev
    if mode in STRONG_MULT:
        mult = STRONG_MULT[mode]
        body = [abs(b["c"] - b["o"]) for b in sub]
        for i in range(max(n - 1, STRONG_N), len(sub) - 1):
            g = k0 + i
            if g + 1 >= D["F"]:
                break
            if sub[i + 1]["m"] >= LAST_ENTRY_M:
                break
            b = sub[i]
            m = bd[i][1]
            avg = sum(body[i - STRONG_N:i]) / float(STRONG_N)
            bo, rg = body[i], b["h"] - b["l"]
            if avg <= 0 or bo < mult * avg - 1e-12 or bo < STRONG_RANGE * rg - 1e-12:
                continue
            side = 0
            if b["c"] > b["o"] and b["o"] < m < b["c"]:
                side = 1
            elif b["c"] < b["o"] and b["o"] > m > b["c"]:
                side = -1
            if not side:
                continue
            P = sub[i + 1]["o"]
            raw = b["l"] - STRONG_PAD if side > 0 else b["h"] + STRONG_PAD
            if side * (P - raw) <= 0:
                continue
            dist = min(max(side * (P - raw), P * MIDX_MIN), P * MIDX_MAX)
            stop = P - side * dist
            if abs(P - stop) <= 0.02:
                continue
            ev.append((g, side, stop))
        return ev
    for j in range(n + 1, len(sub)):
        g = k0 + j - 1
        if g + 1 >= D["F"]:
            break
        if sub[j]["m"] >= LAST_ENTRY_M:
            break
        u, m, lo = bd[j - 1]
        m0 = bd[j - 2][1]
        bj = sub[j]
        buy = np.ceil(u * 100 - 1e-6) / 100.0
        sell = np.floor(lo * 100 + 1e-6) / 100.0
        up = m > m0 and bj["h"] >= buy
        dn = m < m0 and bj["l"] <= sell
        if up and dn:
            continue
        if not (up or dn):
            continue
        side = 1 if up else -1
        P = max(buy, bj["o"]) if side > 0 else min(sell, bj["o"])
        P = float(P)
        stop = min(m + 0.10, P * 1.0025) if side < 0 else max(m - 0.10, P * 0.9975)
        if abs(P - stop) <= 0.02 or side * (P - stop) <= 0:
            continue
        ev.append((g, side, (stop, P)))
    return ev


def run_before(D, e, side, P):
    B = D["B"]
    w = [b for b in B[max(0, e - RUN_BARS):e] if b is not None and b["m"] >= 570]
    if not w:
        return None
    x = min(b["l"] for b in w) if side > 0 else max(b["h"] for b in w)
    return side * (P - x)


def set_events(DAYS, n, k, mode):
    for D in DAYS:
        cache = D.setdefault("_bbc", {})
        D["ev"]["jb1"] = jb_events124(D, n, k, mode, cache)


def jb_entry_stats(rows, DAYS_by_d):
    """Average run before entry (points, % of price) and average risk per share, for JB-1 desk trades."""
    runs, pct, risk = [], [], []
    for r in rows:
        if r[6] != JB1:
            continue
        _cid, d, e, s = r[4]
        D = DAYS_by_d[d]
        st = None
        for g, side, x in D["ev"]["jb1"]:
            if g + 1 == e and side == s:
                st = x
                break
        if st is None:
            continue
        if isinstance(st, tuple):
            stop, P = st
        else:
            stop, P = st, D["B"][e]["o"]
        S = b107.cents_stop(stop, s)
        rb = run_before(D, e, s, P)
        if rb is None:
            continue
        runs.append(rb)
        pct.append(rb / P * 100.0)
        risk.append(abs(P - S))
    if not runs:
        return "no trades"
    return "run before entry avg %.3f pts (%.3f%%), median %.3f pts | risk/share avg %.3f pts | n %d" % (
        np.mean(runs), np.mean(pct), np.median(runs), np.mean(risk), len(runs))


# ---------------------------------------------------------------- gates

def chopfree_gate(base):
    def g(card, D, E, side):
        if card["cid"] == JB1 and bool(D["chop"]["XONLY"][b116.T_of(D, E) - 570]):
            return True
        return base(card, D, E, side)
    return g


def ref_b120():
    """(n, total, maxDD) of batch 120's BASE row, or None."""
    try:
        for ln in open(B120_OUT):
            if ln.startswith("BASE "):
                x = re.split(r"\s+", ln.strip())
                return int(x[1]), float(x[3]), float(x[4])
    except OSError:
        return None
    return None


# ---------------------------------------------------------------- today

def today_report(names=None):
    path = os.environ.get("B124_TODAY") or TODAY_FILE
    print("15 DEC 2026 (Yahoo 1-minute, %s)" % path)
    if not os.path.exists(path):
        print("   no file: skipped")
        return
    yd = b116.load_yahoo(path)
    if TODAY not in yd:
        print("   the file has no bars for %s: skipped" % TODAY)
        return
    bars = b107.fill_minutes(yd[TODAY])
    n = len(bars)
    F = next((i for i, b in enumerate(bars) if b["m"] >= 954), n)
    over = F < n
    D = {"d": TODAY, "B": bars, "TQ": None, "F": F if over else n, "n": n, "ev": {}, "chk": {},
         "replay": not over, "t930": core.ts_at(TODAY, "09:30")}
    print("   %d bars, last %s; the day is %s. JB-1 alone, no trend gate (CHOP day live), one at a time."
          % (n, hm(bars[-1]["m"]), "over" if over else "NOT over (open trades marked at the last close)"))
    jb = [c for c in b109.JB if c["cid"] == JB1]
    allv = [("BASE", 20, 2.0, "close")] + [(v[0], v[1], v[2], v[3]) for v in VARIANTS if v[0] != "CHOPFREE"]
    if names:
        allv = [v for v in allv if v[0] in names]
    m2i = {b["m"]: i for i, b in enumerate(bars)}
    for name, nn, kk, mode in allv:
        D["ev"] = {"jb1": jb_events124(D, nn, kk, mode)}
        D.pop("_istop", None)
        log = []
        rows = b108.sim_desk(jb, lambda *a: True, [D], MODE, log)
        print("   %-15s signals %3d, trades %2d, $%+.0f" % (name, len(D["ev"]["jb1"]), len(rows),
                                                          sum(x[3] for x in rows)))
        ents = []
        for x in log:
            rb = run_before(D, x["e"], x["side"], x["P"])
            ents.append((x["e"], x["side"], x["P"]))
            print("      %s %s %3d @%.2f stop %.2f (risk %.2f, run before %.2f) -> %s %.2f %s $%+.0f" % (
                hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                abs(x["P"] - x["S0"]), rb if rb is not None else float("nan"), hm(bars[x["j"]]["m"]), x["x"],
                x["why"], x["pnl"]))
        parts = []
        for side, t, px in LIVE_TODAY:
            hh, mm = map(int, t.split(":"))
            me = hh * 60 + mm
            le = m2i.get(me)
            hit = None
            if le is not None:
                for e, s, P in ents:
                    if s == side and le - 30 <= e <= le:
                        hit = (e, P)
                        break
            if hit is None:
                parts.append("%s %s %.2f: none" % (t, "L" if side > 0 else "S", px))
            else:
                parts.append("%s %s %.2f: %s @%.2f (%+d min, %+.2f pts better)" % (
                    t, "L" if side > 0 else "S", px, hm(bars[hit[0]]["m"]), hit[1], hit[0] - le,
                    side * (px - hit[1])))
        print("      vs live: " + "; ".join(parts))


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    b116.prep_chop(days, DAYS, trend)
    by_d = {D["d"]: D for D in DAYS}
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    cards = ten + jb1
    print("Batch 124: earlier JB-1 entries (touch, narrower and faster bands). Gate as live (batch 120 BASE), P400.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    live_ev = {D["d"]: list(D["ev"]["jb1"]) for D in DAYS}
    nd = 0
    for D in DAYS:
        mine = jb_events124(D, 20, 2.0, "close", D.setdefault("_bbc", {}))
        nd += mine != live_ev[D["d"]]
    print("SIGNAL CHECK: own close-mode 20 / 2.0 builder vs batch 109's jb_events: %d days differ%s" % (
        nd, "" if nd == 0 else " (FAILED CHECK)"))
    base = b108.sim_desk(cards, gate, DAYS, MODE)
    r120 = ref_b120()
    tot, dd = sum(r[3] for r in base), b108d.maxdd([r[3] for r in base])
    same = r120 is not None and r120[0] == len(base) and abs(r120[1] - round(tot)) <= 1 and abs(
        r120[2] - round(dd)) <= 1
    print("REPRODUCTION CHECK vs batch 120 BASE %s: BASE %d trades, $%+.0f, maxDD %.0f -> %s" % (
        r120, len(base), tot, dd, "same" if same else "FAILED CHECK"))
    if not same or nd:
        print("STOP: BASE does not reproduce; no variant run.")
        return
    print()
    sys.stdout.flush()
    only = AMEND.get(os.environ.get("B124_ONLY", ""))
    run_v = [v for v in VARIANTS if not only or v[0] in only]
    if only:
        print("AMENDMENT %s RUN (B124_ONLY=%s): BASE and %s only." % (
            os.environ["B124_ONLY"], os.environ["B124_ONLY"], ", ".join(only)))
    res = {"BASE": base}
    stats = {"BASE": jb_entry_stats(base, by_d)}
    for name, n, k, mode, chopfree, _info in run_v:
        set_events(DAYS, n, k, mode)
        g = chopfree_gate(gate) if chopfree else gate
        res[name] = b108.sim_desk(cards, g, DAYS, MODE)
        stats[name] = jb_entry_stats(res[name], by_d)
        print("   ran %s (JB-1 signals %d)" % (name, sum(len(D["ev"]["jb1"]) for D in DAYS)))
        sys.stdout.flush()
    for D in DAYS:
        D["ev"]["jb1"] = live_ev[D["d"]]
    print()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    bp = b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    bd = b108.daily(base, dates)
    order = [v[0] for v in run_v]
    info = set(v[0] for v in VARIANTS if v[5])
    print("DESK RESULTS vs BASE (pass = beats BASE in dev, check and hold AND maxDD <= BASE's)")
    print("%-14s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b120.row_line("BASE", base)[2] + " base  |")
    passing = []
    for name in order:
        rows = res[name]
        p, dd, head = b120.row_line(name, rows)
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok and name not in info:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("info" if name in info else ("PASS" if ok else "fail"), bs, bh,
                                               "  could be luck" if ok and name not in info and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs BASE per period ($ dev / check / hold), and maxDD")
    for name in order:
        p = b112.per(res[name])
        print("   %-14s %+8.0f %+8.0f %+8.0f | maxDD %+6.0f" % (
            name, p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], b108d.maxdd([r[3] for r in res[name]]) - bdd))
    print()
    print("JB-1's OWN TRADES per variant")
    for name in ["BASE"] + order:
        print("   %-14s %s" % (name, b112.line_stats([r for r in res[name] if r[6] == JB1])))
    print()
    print("JB-1 ENTRIES: run before entry (30-minute extreme to the fill) and risk per share")
    for name in ["BASE"] + order:
        print("   %-14s %s" % (name, stats[name]))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(None if not only else ["BASE"] + list(only))


if __name__ == "__main__":
    main()
