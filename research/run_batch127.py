"""Batch 127: BOUNCE AT THE END OF THE RUN, WITH EXTRA FILTERS (Jose's bounce strategy for choppy markets).
Jose, Tue 15 Dec 2026 about 15:10 ET: "catch the bounces in a choppy market": buy when the sellers are finished at
the bottom of a down run, short the mirror at the top. Batch 126 (run_batch126.py) tested the plain version (a run of
red 1-minute candles reaching the lower BB20 band, then a green candle closing above the previous high): all ten
variants failed and the move after entry was about zero. Batch 93 found the same for a lower-band bounce. Batch 127
asks whether EXTRA FILTERS separate a real end of the run from a pause.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card
file or a scheduled task. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE
FIRST RUN. Any later change is added below as a labelled AMENDMENT, committed before the re-run.

ENGINE, DATA, PERIODS: batch 126's (run_batch126.py, imported): engine sim_desk120 (P400: each line its own take at
+$400 open profit; keeper arm at +$200, lock +$100, then trail 0.5%; $100 risk at the line's own stop, shares =
floor(100 / |entry - stop|), stop rounded to the cent toward the entry; 1 cent a share a side; flat at the open of
the 15:54 minute; the $750 daily loss limit on new entries, shared by every line). Data: run_batch88.load (cached
RESEARCH_DATA, no new download), trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

COMPARISON DESK: NEWBASE = batch 126's NEWBASE: batch 120's BASE (batch 108's ten lines with no daily trade limits +
JB-1 v6, P400, batch 115's live_gate) with JB-1 taking no new entry while the CHOP read is on (run_batch116.make_gate,
block "XONLY", scope JB-1). REPRODUCTION CHECK (printed first): NEWBASE must give batch 126's NEWBASE row exactly
(trades equal; total, max drawdown, dev, check and hold-out each within $1), read from
trader/research/batch126_out.txt. If it does not, the script prints FAILED CHECK and stops; no variant is run.

THE NEW LINE (card id r-qqq-bounce127), added to NEWBASE one variant at a time, not gated by Rule One (batch 120's
chopline_gate around NEWBASE's gate), as batch 126.
  Bars: QQQ regular-session 1-minute bars (filled minutes as batch 107; a filled minute is a doji). Candle colour:
    green close > open, red close < open, doji close == open.
  BB20: 20 / 2 on 1-minute closes (population std), carried across days (batch 126's prep, unchanged).
  BASE SIGNAL = batch 126's R3 rule. Long: a maximal block of 3 or more consecutive red candles inside today's
    session, where a candle of the run whose low equals the run's lowest low has that low at or below the BB20 lower
    band at that candle; after the run, doji candles are skipped; the first non-doji candle k is the bounce candle
    only if it is green and closes above the previous candle's high. Short: the mirror (green run, highest high at or
    above the upper band, red candle closing below the previous candle's low). Extreme = the run's lowest low (short:
    highest high). EXTREME CANDLES = the run's candles whose low equals the lowest low (short: high equals the
    highest high); a filter read "at the extreme" holds when it holds at any extreme candle, except WDIV, which uses
    the latest extreme candle.
  CHOP GATE (every variant): XONLY at the entry minute (the live CHOP read: 4 or more VWAP crosses in the previous 60
    closed 1-minute bars, false before 10:30; run_batch116.prep_chop unchanged).
  Entry: the open of the next 1-minute bar after the bounce candle; entry minute 10:30..15:29 and before 15:54
    (run_batch123.entry_ok).
  Stop: extreme - 0.02 (long) / + 0.02 (short), its distance from the entry open held between 0.05% and 0.25% of the
    entry open (M5: between 0.05% and 0.40%); rounded to the cent by the engine.
  Exit: KEEP = the live keeper only (card kind "enter"), unless stated. Size $100 risk. One position at a time, a
    signal while in a position is ignored, re-entry after an exit allowed, no daily cap, the desk's $750 limit applies.
  INDICATORS (all on 1-minute closes unless stated, carried across days, the research history starting on the first
    research day; Yahoo TODAY uses the 80 research sessions before it as history, as batch 126):
    RSI(n): Wilder: the first average gain / loss = simple mean of the first n changes, then avg = (avg x (n - 1) +
      x) / n; RSI = 100 - 100 / (1 + avg gain / avg loss); avg loss 0 gives 100 (both 0 give 50).
    BB100: 100 / 2 on 1-minute closes, population std (as batch 123's slow band).
    ADX(14) on 5-minute bars: 5-minute candles built from today's 1-minute bars anchored at 09:30 (only complete
      groups of five, as batch 123); Wilder: TR, +DM, -DM against the previous 5-minute bar (yesterday's last bar for
      today's first); first smoothed sums = sums of the first 14, then S = S - S / 14 + x; DI = 100 x DM14 / TR14;
      DX = 100 x |+DI - -DI| / (+DI + -DI) (0 when the sum is 0); first ADX = mean of the first 14 DX, then ADX =
      (ADX x 13 + DX) / 14. The value read at the bounce candle k = the ADX of the latest COMPLETED 5-minute bar
      whose last minute is at or before k's minute (yesterday's last one if none today).
    Session VWAP and its volume-weighted std of the typical price (h + l + c) / 3 since 09:30, at each candle:
      VWAP = sum(v tp) / sum(v), sd = sqrt(max(sum(v tp^2) / sum(v) - VWAP^2, 0)); no value while sum(v) = 0.
VARIANTS (exactly these ten; all XONLY; KEEP exit unless stated):
   1. R3-LONG    base signal, longs only.
   2. RSI2       base signal AND RSI(2) at the extreme <= 5 (long) / >= 95 (short).
   3. SLOW       base signal AND the extreme reached BB100: an extreme candle's low <= BB100 lower at that candle
                 (short: high >= BB100 upper). Jose's "green line" confluence.
   4. RANGE      base signal AND at the bounce candle k: ADX(14) on 5-minute bars < 20 AND BB20 width (upper - lower)
                 at k <= BB20 width 10 one-minute bars earlier (bands not widening).
   5. VWAP2      base signal AND an extreme candle's low <= VWAP - 2 sd at that candle (short: high >= VWAP + 2 sd).
   6. WDIV       base signal AND divergence: with j = the latest extreme candle, the earlier window = the 30
                 one-minute bars j-35 .. j-6 of today's session (the last 5 before j left out; no signal when today
                 has fewer); L0 = the lowest low in the window, e0 = the latest bar in the window with that low; the
                 run's low < L0 AND RSI(14) at j > RSI(14) at e0 (short: run's high > the window's highest high H0
                 and RSI(14) at j < RSI(14) at e0).
   7. SLOW-RSI2  SLOW and RSI2 together.
   8. RANGE-SLOW RANGE and SLOW together.
   9. M5         the base signal on 5-minute candles (09:30-anchored, complete groups only; BB20 2SD on 5-minute
                 closes carried across days; 3+ red 5-minute candles in a row, inside today's session, an extreme one
                 at or below the 5-minute lower band at that candle; doji 5-minute candles skipped; the first
                 non-doji 5-minute candle green and closing above the previous 5-minute candle's high; mirror for
                 shorts); entry at the next 1-minute open after that 5-minute bar completes; stop under the 5-minute
                 run low (- 0.02), held between 0.05% and 0.40%.
  10. SLOW-MID   SLOW, plus exit at market (the next 1-minute open) when a 1-minute close reaches the BB20 middle
                 line (long: close >= middle; short: close <= middle), batch 126's MID mechanics (card kind "want",
                 the check read from the entry bar's close on; a signal is skipped when the bounce candle's close is
                 already at or past the middle line); else keeper / stop / 15:54.

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats NEWBASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  NEWBASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference
  vs NEWBASE, blocks of 20 trade days, 1,000 draws, seed 127, one generator drawn in variant order (full then hold
  per variant); share of draws ahead, full sample and hold-out; a pass under 0.90 full sample is flagged "could be
  luck".
REPORTED per variant: the line's own trades inside the desk (count, won %, total, longs / shorts), desk total, max
  drawdown, dev / check / hold-out vs NEWBASE, bootstrap full / hold, PASS / fail, exits, the move after entry at
  +15 and +30 minutes (mean QQQ points in the trade direction from the entry open, share > 0). BEST VARIANT = the
  highest desk total: year by year line $ and desk vs NEWBASE. DEV-ONLY RANKING: the variants ranked by the desk's
  dev (2016-2021) total alone, with the line's own dev $ and dev move after entry, so a choice can be made on dev.
TODAY (15 Dec 2026): if 15 Dec is not in the research data, the Yahoo 1-minute file batch 126 used
  (scratchpad/b125/qqq_yahoo_1m_5d.json; $B127_TODAY overrides; no new download) is loaded as batch 126 does, and
  the report says how far it reaches (PARTIAL DAY). Per variant: every signal (entry minute, side, entry open, stop,
  XONLY, move after) and the line alone on the day, ungated.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch127.py > trader/research/batch127_out.txt

AMENDMENTS:
  A1 (after the first run, which stopped before any result): ref_newbase read batch 126's line "NEWBASE vs batch 116
     ..." instead of the NEWBASE results row and crashed. Fix: skip a NEWBASE line whose second word is not a
     number. Reading the reference only; no rule, variant, period or pass rule changed.
"""
import datetime as dt
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch126 as b126  # noqa: E402

b123 = b126.b123
b120 = b126.b120
b119, b116, b115, b112 = b126.b119, b126.b116, b126.b115, b126.b112
b108, b108d, b109 = b126.b108, b126.b108d, b126.b109
b107, b105, b106, b95, b88 = b126.b107, b126.b105, b126.b106, b126.b95, b126.b88
core = b126.core
sim = b126.sim
PERIODS = b108.PERIODS
SEED = 127
MODE = "P400"
hm = b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = b126.TODAY_FILE
B126_OUT = os.path.join(b123.REPO, "trader", "research", "batch126_out.txt")

CID = "r-qqq-bounce127"
R = 3
PAD = 0.02
MIN_PCT, MAX_PCT, MAX_PCT_M5 = 0.05, 0.25, 0.40
N100, KSD = 100, 2.0
RSI_LO, RSI_HI = 5.0, 95.0
ADX_N, ADX_MAX = 14, 20.0
WID_BACK = 10
VW_K = 2.0
W_WIN, W_SKIP = 30, 5

# name: (filters, exit)
VARIANTS = [
    ("R3-LONG", ("LONG",), "KEEP"),
    ("RSI2", ("RSI2",), "KEEP"),
    ("SLOW", ("SLOW",), "KEEP"),
    ("RANGE", ("RANGE",), "KEEP"),
    ("VWAP2", ("VWAP2",), "KEEP"),
    ("WDIV", ("WDIV",), "KEEP"),
    ("SLOW-RSI2", ("SLOW", "RSI2"), "KEEP"),
    ("RANGE-SLOW", ("RANGE", "SLOW"), "KEEP"),
    ("M5", ("M5",), "KEEP"),
    ("SLOW-MID", ("SLOW",), "MID"),
]


def card(v):
    name, _f, ex = v
    return {"cid": CID, "name": name, "kind": "enter" if ex == "KEEP" else "want",
            "src": "b127_%s" % name, "stop": ("index",), "sym": "QQQ", "chopline": True}


def stop_at(side, P, extreme, max_pct):
    raw = extreme - side * PAD
    dist = side * (P - raw)
    dist = min(max(dist, P * MIN_PCT / 100.0), P * max_pct / 100.0)
    return P - side * dist


# ---------------------------------------------------------------- indicators (state carried in st)

def rsi_feed(closes, n, s):
    """Wilder RSI(n) for each close, continuing state s (dict). None until seeded."""
    out = []
    for x in closes:
        if s.get("prev") is None:
            s["prev"] = x
            s["cnt"], s["sg"], s["sl"] = 0, 0.0, 0.0
            out.append(None)
            continue
        ch = x - s["prev"]
        s["prev"] = x
        g, l = max(ch, 0.0), max(-ch, 0.0)
        s["cnt"] += 1
        if s["cnt"] <= n:
            s["sg"] += g
            s["sl"] += l
            if s["cnt"] < n:
                out.append(None)
                continue
            s["ag"], s["al"] = s["sg"] / n, s["sl"] / n
        else:
            s["ag"] = (s["ag"] * (n - 1) + g) / n
            s["al"] = (s["al"] * (n - 1) + l) / n
        ag, al = s["ag"], s["al"]
        if al == 0:
            out.append(50.0 if ag == 0 else 100.0)
        else:
            out.append(100.0 - 100.0 / (1.0 + ag / al))
    return out


def adx_feed(bar, s):
    """Feed one completed 5-minute bar (h, l, c); returns the ADX after it (None until seeded). Wilder."""
    h, l, c = bar
    pv = s.get("pv")
    s["pv"] = bar
    if pv is None:
        s.update(cnt=0, str_=0.0, sp=0.0, sm=0.0, dx=[], adx=None)
        return None
    ph, pl, pc = pv
    tr = max(h - l, abs(h - pc), abs(l - pc))
    up, dn = h - ph, pl - l
    pdm = up if (up > dn and up > 0) else 0.0
    mdm = dn if (dn > up and dn > 0) else 0.0
    s["cnt"] += 1
    n = ADX_N
    if s["cnt"] <= n:
        s["str_"] += tr
        s["sp"] += pdm
        s["sm"] += mdm
        if s["cnt"] < n:
            return None
    else:
        s["str_"] = s["str_"] - s["str_"] / n + tr
        s["sp"] = s["sp"] - s["sp"] / n + pdm
        s["sm"] = s["sm"] - s["sm"] / n + mdm
    if s["str_"] <= 0:
        pdi = mdi = 0.0
    else:
        pdi, mdi = 100.0 * s["sp"] / s["str_"], 100.0 * s["sm"] / s["str_"]
    dx = 0.0 if pdi + mdi == 0 else 100.0 * abs(pdi - mdi) / (pdi + mdi)
    if s["adx"] is None:
        s["dx"].append(dx)
        if len(s["dx"]) == n:
            s["adx"] = sum(s["dx"]) / n
    else:
        s["adx"] = (s["adx"] * (n - 1) + dx) / n
    return s["adx"]


def five_min(D):
    """[(last 1-minute index, candle dict)] of today's complete 09:30-anchored 5-minute candles."""
    B = D["B"]
    groups = {}
    for i in D["idx"]:
        groups.setdefault((B[i]["m"] - 570) // 5, []).append(i)
    out = []
    for q in sorted(groups):
        g = groups[q]
        if len(g) != 5 or B[g[-1]]["m"] != 570 + 5 * q + 4:
            continue
        out.append((g[-1], {"o": B[g[0]]["o"], "h": max(B[i]["h"] for i in g), "l": min(B[i]["l"] for i in g),
                            "c": B[g[-1]]["c"], "m": B[g[-1]]["m"]}))
    return out


def prep127(D, st):
    """Batch 126's BB20 prep, then BB100, RSI(2), RSI(14), ADX(14) 5-min, session VWAP / sd, 5-min BB20 candles."""
    b126.prep(D, st)
    B, idx = D["B"], D["idx"]
    D["pos"] = {i: p for p, i in enumerate(idx)}
    cl_today = [B[i]["c"] for i in idx]
    h = st.get("c100", [])
    cl = h + cl_today
    D["bb100"] = {}
    if len(cl) >= N100:
        u, m, lo = b123.bb(cl, N100)
        off = len(h) - (N100 - 1)
        for p, i in enumerate(idx):
            q = p + off
            if q >= 0:
                D["bb100"][i] = (u[q], m[q], lo[q])
    st["c100"] = cl[-(N100 - 1):]
    r2 = rsi_feed(cl_today, 2, st.setdefault("rsi2", {}))
    r14 = rsi_feed(cl_today, 14, st.setdefault("rsi14", {}))
    D["rsi2"] = {i: r2[p] for p, i in enumerate(idx)}
    D["rsi14"] = {i: r14[p] for p, i in enumerate(idx)}
    # ADX on completed 5-minute bars
    c5 = five_min(D)
    ads = st.setdefault("adx", {})
    last = st.get("adx_last")
    ends = []
    for i, c in c5:
        a = adx_feed((c["h"], c["l"], c["c"]), ads)
        ends.append((i, a))
    D["adx"] = {}
    q = 0
    for i in idx:
        while q < len(ends) and ends[q][0] <= i:
            last = ends[q][1]
            q += 1
        D["adx"][i] = last
    st["adx_last"] = last
    # session VWAP and sd
    pv = vv = p2 = 0.0
    D["vw"] = {}
    for i in idx:
        b = B[i]
        tp = (b["h"] + b["l"] + b["c"]) / 3.0
        pv += tp * b["v"]
        p2 += tp * tp * b["v"]
        vv += b["v"]
        if vv > 0:
            vw = pv / vv
            D["vw"][i] = (vw, math.sqrt(max(p2 / vv - vw * vw, 0.0)))
    # 5-minute BB20 candles
    h5 = st.get("c5", [])
    cc = h5 + [c["c"] for _i, c in c5]
    D["c5"] = []
    for p, (i, c) in enumerate(c5):
        c = dict(c)
        q = len(h5) + p
        if q >= b126.NBB - 1:
            w = np.asarray(cc[q - b126.NBB + 1:q + 1], dtype=float)
            mm, sd = w.mean(), w.std()
            c["bb"] = (mm + KSD * sd, mm, mm - KSD * sd)
        else:
            c["bb"] = None
        D["c5"].append((i, c))
    st["c5"] = cc[-(b126.NBB - 1):]


# ---------------------------------------------------------------- signals

def colour(c):
    return b126.colour(c)


def runs(cands, bands, side):
    """Generic RUN rule on a candle list. cands [(key, candle)], bands(key, candle) -> (u, m, l) or None.
    Returns [(position of bounce candle, extreme, [positions of the extreme candles], run start, run end)]."""
    col = [colour(c) for _k, c in cands]
    runcol = -side
    out = []
    p, N = 0, len(cands)
    while p < N:
        if col[p] != runcol:
            p += 1
            continue
        q = p
        while q + 1 < N and col[q + 1] == runcol:
            q += 1
        if q - p + 1 >= R:
            rr = range(p, q + 1)
            if side > 0:
                ext = min(cands[t][1]["l"] for t in rr)
                xs = [t for t in rr if cands[t][1]["l"] == ext]
                hit = any(bands(*cands[t]) is not None and cands[t][1]["l"] <= bands(*cands[t])[2] + 1e-12
                          for t in xs)
            else:
                ext = max(cands[t][1]["h"] for t in rr)
                xs = [t for t in rr if cands[t][1]["h"] == ext]
                hit = any(bands(*cands[t]) is not None and cands[t][1]["h"] >= bands(*cands[t])[0] - 1e-12
                          for t in xs)
            if hit:
                r = q + 1
                while r < N and col[r] == 0:
                    r += 1
                if r < N and col[r] == side:
                    k, kp = cands[r][1], cands[r - 1][1]
                    if (side > 0 and k["c"] > kp["h"]) or (side < 0 and k["c"] < kp["l"]):
                        out.append((r, ext, xs, p, q))
        p = q + 1
    return out


def f_rsi2(D, side, xi):
    for i in xi:
        v = D["rsi2"].get(i)
        if v is not None and ((side > 0 and v <= RSI_LO) or (side < 0 and v >= RSI_HI)):
            return True
    return False


def f_slow(D, side, xi):
    B = D["B"]
    for i in xi:
        x = D["bb100"].get(i)
        if x is None:
            continue
        if (side > 0 and B[i]["l"] <= x[2] + 1e-12) or (side < 0 and B[i]["h"] >= x[0] - 1e-12):
            return True
    return False


def f_range(D, k):
    a = D["adx"].get(k)
    if a is None or not a < ADX_MAX:
        return False
    p = D["pos"][k]
    if p - WID_BACK < 0:
        return False
    kb = D["idx"][p - WID_BACK]
    if k not in D["bb"] or kb not in D["bb"]:
        return False
    w = D["bb"][k][0] - D["bb"][k][2]
    wb = D["bb"][kb][0] - D["bb"][kb][2]
    return w <= wb + 1e-12


def f_vwap2(D, side, xi):
    B = D["B"]
    for i in xi:
        x = D["vw"].get(i)
        if x is None:
            continue
        vw, sd = x
        if (side > 0 and B[i]["l"] <= vw - VW_K * sd + 1e-12) or (side < 0 and B[i]["h"] >= vw + VW_K * sd - 1e-12):
            return True
    return False


def f_wdiv(D, side, xi, ext):
    B, idx = D["B"], D["idx"]
    j = max(xi)
    pj = D["pos"][j]
    lo_p, hi_p = pj - W_SKIP - W_WIN, pj - W_SKIP - 1
    if lo_p < 0:
        return False
    win = idx[lo_p:hi_p + 1]
    if side > 0:
        L0 = min(B[i]["l"] for i in win)
        e0 = max(i for i in win if B[i]["l"] == L0)
        if not ext < L0:
            return False
    else:
        H0 = max(B[i]["h"] for i in win)
        e0 = max(i for i in win if B[i]["h"] == H0)
        if not ext > H0:
            return False
    rj, r0 = D["rsi14"].get(j), D["rsi14"].get(e0)
    if rj is None or r0 is None:
        return False
    return rj > r0 if side > 0 else rj < r0


def base_sigs(D):
    """[(k, side, ext, [extreme 1-minute indices])] for batch 126's R3 rule."""
    cands = [(i, D["B"][i]) for i in D["idx"]]
    bands = lambda i, _c: D["bb"].get(i)
    out = []
    for side in (1, -1):
        for r, ext, xs, _p, _q in runs(cands, bands, side):
            out.append((cands[r][0], side, ext, [cands[t][0] for t in xs]))
    return sorted(out)


def m5_sigs(D):
    """[(k = last 1-minute index of the 5-minute bounce candle, side, ext)]."""
    cands = D["c5"]
    bands = lambda _i, c: c["bb"]
    out = []
    for side in (1, -1):
        for r, ext, _xs, _p, _q in runs(cands, bands, side):
            out.append((cands[r][0], side, ext))
    return sorted(out)


def events(D):
    bs = base_sigs(D)
    m5 = m5_sigs(D)
    mid = None
    B = D["B"]
    for v in VARIANTS:
        name, filt, ex = v
        c = card(v)
        ev = []
        if "M5" in filt:
            for k, side, ext in m5:
                me = b123.entry_ok(D, k)
                if me is None or not b123.cond_ok(D, me, "chop"):
                    continue
                ev.append((k, side, stop_at(side, B[k + 1]["o"], ext, MAX_PCT_M5)))
        else:
            for k, side, ext, xi in bs:
                if k not in D["bb"]:
                    continue
                me = b123.entry_ok(D, k)
                if me is None or not b123.cond_ok(D, me, "chop"):
                    continue
                if "LONG" in filt and side < 0:
                    continue
                if "RSI2" in filt and not f_rsi2(D, side, xi):
                    continue
                if "SLOW" in filt and not f_slow(D, side, xi):
                    continue
                if "RANGE" in filt and not f_range(D, k):
                    continue
                if "VWAP2" in filt and not f_vwap2(D, side, xi):
                    continue
                if "WDIV" in filt and not f_wdiv(D, side, xi, ext):
                    continue
                if ex == "MID" and b126.past_line(D, k, side, "MID"):
                    continue
                ev.append((k, side, stop_at(side, B[k + 1]["o"], ext, MAX_PCT)))
        D["ev"][c["src"]] = ev
        if ex == "MID":
            if mid is None:
                mid = b126.chk_dict(D, "MID")
            D["chk"][c["src"]] = mid


def all_events(DAYS):
    st = {}
    for D in DAYS:
        prep127(D, st)
        events(D)


def ref_newbase():
    try:
        for ln in open(B126_OUT):
            if ln.startswith("NEWBASE "):
                x = re.split(r"\s+", ln.strip())
                if not x[1].isdigit():
                    continue
                return int(x[1]), float(x[3]), float(x[4]), float(x[6]), float(x[7]), float(x[8])
    except OSError:
        return None
    return None


# ---------------------------------------------------------------- today

def today_report(days):
    print("15 DEC 2026 (TODAY)")
    if TODAY in days:
        print("   the research data has 15 Dec (not expected); this report still uses the Yahoo file below")
    else:
        print("   15 Dec is NOT in the cached research data (it ends %s)." % max(days))
    path = os.environ.get("B127_TODAY") or TODAY_FILE
    print("   Using the Yahoo 1-minute file batch 126 used (no new download): %s" % path)
    if not os.path.exists(path):
        print("   no file: skipped")
        return
    yd = b116.load_yahoo(path)
    if TODAY not in yd:
        print("   the file has no bars for %s: skipped" % TODAY)
        return
    first = min(yd)
    comb = {d: [dict(x) for x in days[d]] for d in sorted(d for d in days if d < first)[-80:]}
    for d in sorted(yd):
        comb[d] = b107.fill_minutes(yd[d])
    trend = b95.Trend(comb)
    hist, Rs, A = [], {}, {}
    for d in sorted(comb):
        A[d] = b116.avg_range(hist)
        Rs[d] = b116.range_by_T(comb[d])
        hist.append(Rs[d])
        hist = hist[-b116.AVG_N:]
    Ds = []
    for d in sorted(comb):
        bars = comb[d]
        n = len(bars)
        F = next((i for i, b in enumerate(bars) if b["m"] >= 954), n)
        over = F < n
        D = {"d": d, "B": bars, "TQ": None, "F": F if over else n, "n": n, "ev": {}, "chk": {},
             "replay": not over, "t930": core.ts_at(d, "09:30")}
        D["chop"], _det = b116.chop_reads(bars, Rs[d], A[d], b116.f2_series(trend, d))
        Ds.append(D)
    all_events(Ds)
    D = next(x for x in Ds if x["d"] == TODAY)
    bars = D["B"]
    print("   %s: %d bars, last closed bar %s (close %.2f); the day is %s. PARTIAL DAY: nothing after %s is seen." % (
        TODAY, len(bars), hm(bars[-1]["m"]), bars[-1]["c"], "over" if not D["replay"] else "NOT over",
        hm(bars[-1]["m"])))
    print("   CHOP XONLY on: %s" % b116.intervals(D["chop"]["XONLY"]))
    raw = [(k, s) for k, s, _e, _x in base_sigs(D)]
    print("   base R3 run signals today (any minute, before the chop / time gate): %s" % (
        ", ".join("%s %s" % (hm(bars[k + 1]["m"]) if k + 1 < len(bars) else "end", "L" if s > 0 else "S")
                  for k, s in raw) or "none"))
    raw5 = [(k, s) for k, s, _e in m5_sigs(D)]
    print("   M5 run signals today (any minute, before the chop / time gate): %s" % (
        ", ".join("%s %s" % (hm(bars[k + 1]["m"]) if k + 1 < len(bars) else "end", "L" if s > 0 else "S")
                  for k, s in raw5) or "none"))
    ung = lambda *a: True
    for v in VARIANTS:
        c = card(v)
        ev = D["ev"][c["src"]]
        log = []
        rows = sim([c], ung, [D], MODE, log)
        taken = {x["e"] for x in log}
        print("   %s: %d signals; the line alone on the day %d trades, $%+.0f" % (
            c["name"], len(ev), len(rows), sum(x[3] for x in rows)))
        for k, side, stop in ev:
            e = k + 1
            P = bars[e]["o"]
            a = b123.move_after(D, e, side)
            print("      %s %s @%.2f stop %.2f | XONLY %s | RSI2 %s ADX %s | +15m %s +30m %s%s" % (
                hm(bars[e]["m"]), "L" if side > 0 else "S", P, stop, "Y" if b126.xonly_at(D, e) else "-",
                "%.1f" % D["rsi2"][k] if D["rsi2"].get(k) is not None else "n/a",
                "%.1f" % D["adx"][k] if D["adx"].get(k) is not None else "n/a",
                "%+.2f" % a[0] if a[0] is not None else "n/a", "%+.2f" % a[1] if a[1] is not None else "n/a",
                " TRADED" if e in taken else " (not taken)"))
        for x in log:
            print("         trade %s %s %3d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
                hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                hm(bars[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))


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
    all_events(DAYS)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == b126.JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    print("Batch 127: bounce at the end of the run with extra filters (Jose), new line r-qqq-bounce127, vs NEWBASE.")
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    nb = sim(base_cards, ngate, DAYS, MODE)
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    ref = ref_newbase()
    same = (ref is not None and len(nb) == ref[0] and abs(ntot - ref[1]) <= 1 and abs(ndd - ref[2]) <= 1
            and all(abs(np_[i] - ref[3 + i]) <= 1 for i in range(3)))
    print("REPRODUCTION CHECK vs batch 126 NEWBASE %s: NEWBASE %d trades, $%+.0f, maxDD %.0f, dev %+.0f check %+.0f "
          "hold %+.0f -> %s" % (ref, len(nb), ntot, ndd, np_[0], np_[1], np_[2], "same" if same else "FAILED CHECK"))
    if not same:
        print("STOP: NEWBASE does not reproduce; no variant run.")
        return
    print()
    sys.stdout.flush()
    cg = b120.chopline_gate(ngate)
    res, names = {}, []
    for v in VARIANTS:
        c = card(v)
        nsig = sum(len(D["ev"][c["src"]]) for D in DAYS)
        res[v[0]] = sim(base_cards + [c], cg, DAYS, MODE)
        names.append(v[0])
        print("   ran %s (signals %d)" % (v[0], nsig))
        sys.stdout.flush()
    print()
    dates = [D["d"] for D in DAYS]
    Dmap = {D["d"]: D for D in DAYS}
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    print("DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    passing, boots = [], {}
    for name in names:
        rows = res[name]
        p, ddv, head = b123.row(name, rows)
        ok = all(p[i] > np_[i] for i in range(3)) and ddv <= ndd
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        boots[name] = (bs, bh)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs NEWBASE per period ($ dev / check / hold), total, maxDD")
    for name in names:
        rows = res[name]
        p = b112.per(rows)
        t = sum(r[3] for r in rows)
        print("   %-12s %+8.0f %+8.0f %+8.0f | total %+8.0f | maxDD %+6.0f" % (
            name, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], t - ntot, b108d.maxdd([r[3] for r in rows]) - ndd))
    print()
    print("THE LINE'S OWN TRADES inside the desk, and the move after entry (QQQ points, trade direction)")
    for name in names:
        fr = [r for r in res[name] if r[6] == CID]
        print("   %-12s %s" % (name, b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-12s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-12s exits: %s | other lines vs NEWBASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in res[name] if r[6] != CID) - ntot))
        print("   %-12s move after: %s" % ("", b123.avg_moves([(Dmap[r[0]], r[4][2], r[2]) for r in fr])))
    print()
    print("SUMMARY TABLE (line = the new line's own trades inside the desk)")
    print("%-12s %6s %6s %9s %9s %9s | %9s %8s | %8s %8s %8s | %5s %5s | %-4s | %-24s %-24s" % (
        "variant", "line n", "won%", "line $", "longs $", "shorts $", "desk $", "maxDD", "dev vsNB", "chk vsNB",
        "hld vsNB", "boot", "b-hld", "pass", "+15m mean (%>0)", "+30m mean (%>0)"))
    for name in names:
        rows = res[name]
        fr = [r for r in rows if r[6] == CID]
        p = b112.per(rows)
        m15 = [b123.move_after(Dmap[r[0]], r[4][2], r[2])[0] for r in fr]
        m30 = [b123.move_after(Dmap[r[0]], r[4][2], r[2])[1] for r in fr]
        m15 = [x for x in m15 if x is not None]
        m30 = [x for x in m30 if x is not None]
        fm = lambda a: ("%+.3f (%4.1f%%)" % (sum(a) / len(a), 100.0 * sum(1 for x in a if x > 0) / len(a))
                        if a else "n/a")
        ok = name in passing
        print("%-12s %6d %6.1f %+9.0f %+9.0f %+9.0f | %+9.0f %8.0f | %+8.0f %+8.0f %+8.0f | %5.3f %5.3f | %-4s |"
              " %-24s %-24s" % (
                  name, len(fr), b120.won(fr), sum(r[3] for r in fr), sum(r[3] for r in fr if r[2] > 0),
                  sum(r[3] for r in fr if r[2] < 0), sum(r[3] for r in rows), b108d.maxdd([r[3] for r in rows]),
                  p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], boots[name][0], boots[name][1],
                  "PASS" if ok else "FAIL", fm(m15), fm(m30)))
    print()
    print("DEV-ONLY RANKING (2016-2021 only; desk dev $ vs NEWBASE dev %+.0f; line's own dev $; dev move after)" % np_[0])
    dev_p = PERIODS[0]
    order = sorted(names, key=lambda nm: -b112.per(res[nm])[0])
    for rk, name in enumerate(order, 1):
        rows = res[name]
        fr = [r for r in rows if r[6] == CID and b105.in_p(r[0], dev_p)]
        dv = b112.per(rows)[0]
        print("   %2d. %-12s desk dev %+9.0f (vs NEWBASE %+8.0f) | line dev n %5d won %5.1f%% $%+8.0f | %s" % (
            rk, name, dv, dv - np_[0], len(fr), b120.won(fr), sum(r[3] for r in fr),
            b123.avg_moves([(Dmap[r[0]], r[4][2], r[2]) for r in fr])))
    print()
    best = max(names, key=lambda nm: sum(r[3] for r in res[nm]))
    print("BEST VARIANT by desk total: %s. Year by year (line's own trades; desk difference vs NEWBASE)" % best)
    rows = res[best]
    fr = [r for r in rows if r[6] == CID]
    for y in sorted({d.year for d in dates}):
        ly = [r for r in fr if r[0].year == y]
        dy = sum(r[3] for r in rows if r[0].year == y) - sum(r[3] for r in nb if r[0].year == y)
        print("   %d  line trades %5d | won %5.1f%% | line $%+8.0f | desk vs NEWBASE $%+8.0f" % (
            y, len(ly), b120.won(ly), sum(r[3] for r in ly), dy))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days)


if __name__ == "__main__":
    main()
