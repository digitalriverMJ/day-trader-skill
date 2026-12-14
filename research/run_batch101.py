"""Batch 101: the RISING-LINE RETEST entry (and its mirror, the falling-line rejection) on QQQ. Research only: no
orders, no broker calls except free market-data reads, nothing here changes trader-desk/, a card, a trigger or a
running line. 14 Dec 2026: the owner drew a rising trend line through the day low (634.38 at 12:30) and the higher
lows (about 635.62 at 13:05, 635.97 at 13:20); price broke the ceiling (about 637.9) at 13:30, made an M top
(639.69 / 639.62 at 13:40-13:45), fell back, touched the rising line twice (637.58 at 14:06, 637.51 at 14:11) and
bounced: "it hit it and bounced off that line again". Question: does buying the bounce off the rising line of
higher lows (and shorting the rejection from a falling line of lower highs) have an edge?
THESE RULES, PARAMETERS, PERIODS, COSTS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

REUSED FROM BATCH 99 (research/run_batch99.py, commit 802c5db, imported): data loading, five_min, ATR, vwap_list,
walk (intrabar stop), Baseline, stats, boot, period_block, print_rule (PASS test and per-year lines), cost.
DATA. QQQ 1-minute SIP research files loaded with run_batch88.load (regular session 09:30-15:59 New York),
2016-01-04 .. 2026-12-02 only (the 3-10 Dec 2026 extension is not used in the backtest). Trade days: not a
1:00 p.m. early-close day (desk_index.is_early_close), at least 385 bars, and a bar at or after 15:55 (the "15:55
bar" = the first bar with minute >= 15:55). The ATR and ADR20 history run over every loaded day (filtered or not).
PERIODS. Development 2016-01-04..2021-12-31; check 2022-01-01..2023-12-31; hold-out 2024-01-01..2026-12-02 (run
once, in the same run as the others).

BUILDING BLOCKS (as batch 99 W2). 5-minute bars = buckets (m - 570) // 5 of 1-minute bars; a 5-minute bar is
completed at the close of its last 1-minute bar. ATR = simple mean of the last 14 true ranges of 5-minute bars,
carried across days (the first 5-minute bar of a day uses its own high - low); "ATR at a 5-minute bar" includes
that bar; "ATR at a 1-minute bar i" = the ATR of the last 5-minute bar completed by the close of bar i. Swing low
at 5-minute bar s, confirmed at the close of bar s + 2: low[s] < the lows of bars s - 1 and s - 2 (bars before the
open ignored) and low[s] <= the lows of bars s + 1 and s + 2. VWAP = session VWAP of typical price x volume.
ADR20 = mean of (session high - session low) over the 20 loaded days before the day (none: R3 not eligible).

THE LINE (up side; the down side is the exact mirror: a falling line through the day high and a confirmed lower
swing high, every high <-> low and every inequality reversed; both sides run every day).
  L = the day low over completed 5-minute bars, at 5-minute bar sL; tL = the minute of the 1-minute bar that made
  that low (the first 1-minute bar in sL holding it). A new strictly lower 5-minute low (seen at the close of the
  5-minute bar that makes it) resets everything: the old line is dead and a new line can form from the new L.
  L2 = the FIRST swing low confirmed after sL (s2 > sL) with L2 >= L + 0.1 x ATR (ATR at the confirming 5-minute
  bar s2 + 2); swing lows confirmed earlier that miss the 0.1 x ATR test are skipped. t2 = the minute of the
  1-minute bar that made L2. Slope = (L2 - L) / (t2 - tL) in $ per minute; line(t) = L + slope x (t - tL), t in
  minutes. The line is DEFINED at the close of the confirming 5-minute bar (its last 1-minute bar = def bar).
  The line never changes after that (later higher swing lows, at or above the line or not, are ignored).
  DEAD: after a completed 5-minute close < line(t) - 0.2 x ATR (t = the minute of that 5-minute bar's last
  1-minute bar, ATR at that 5-minute bar), or after a new day low. After a death by close no new line forms until
  a new day low. H1 = the highest high of 5-minute bars sL..s2.
  Order at the close of a 5-minute bar: new-low reset, then line definition, then the death test, then the
  breakout test; the Touch test of the 1-minute bar that closes it comes after all of these.
TOUCH. A completed 1-minute bar i after the def bar, with the line alive after the 5-minute updates at bar i:
  low[i] <= line(m_i) + 0.1 x ATR(i) and close[i] > line(m_i). Every such bar counts as a touch of the line.
BREAKOUT. A completed 5-minute close > H1 + 0.05 x ATR (ATR at that 5-minute bar) while the line is alive (the
  first one per line).

R1 RETEST AFTER BREAKOUT. The first Touch at a 1-minute bar strictly after the breakout bar is the signal; long at
  the next 1-minute open. One R1 signal per line: if that signal is not taken it is consumed and the line gives
  no further R1 signal.
R2 BOUNCE BEFORE BREAKOUT (the earliest entry). The first Touch after the line is defined, with no breakout at or
  before that bar; long at the next 1-minute open. One R2 signal per line (consumed if not taken); if the
  breakout comes before any touch, the line gives no R2 signal.
R3 = R1, only when the old leg is big: HH = the highest 1-minute high of the session before the tL bar (the latest
  bar holding it; none if tL is the first bar: not eligible); HH - L >= 0.6 x ADR20 and tL - (minute of HH) >= 60.
  R3 is its own trade sequence (filtered R1 signals).

TRADE RULES (R1, R2, R3, each its own sequence). Signal at 1-minute bar i uses bars 0..i only; entry at the OPEN
  of bar i + 1; entry minute 10:30..15:30 inclusive. Stop = min(touch-bar low, line(m_i)) - 0.1 x ATR(i) (short:
  max(touch-bar high, line) + 0.1 x ATR), used as an intrabar stop as batch 99 (walking 1-minute bars from the
  entry bar: a bar opening through the stop exits at its open, else a bar touching the stop exits at the stop).
  $100 risk: shares = floor(100 / |entry - stop|); not taken if |entry - stop| < $0.05 or the entry is at or
  beyond the stop. Flat at the OPEN of the 15:55 bar. No target. One position at a time per rule (a signal whose
  entry bar is not after the previous trade's exit bar is not taken), at most 2 trades a day per rule, at most 1
  per line (by construction). A signal that is not taken is consumed.
COSTS per trade: 1 cent a share each side (slippage) plus commission $0.0035 a share each side with a $0.35
  minimum per side: cost = 0.02 x shares + 2 x max(0.35, 0.0035 x shares).

INFORMATION SPLITS (not tests), per rule and period: by VWAP side at the signal (touch-bar close above session
  VWAP for a long / below for a short = "with VWAP", else "against"); by the number of earlier touches of the same
  line before the signal touch (0 = first touch, 1, 2+); long vs short.
BASELINE (random time, bootstrap 1,000 draws, seed 101): for each trade the same day, side, stop distance in $
  and shares, entry minute drawn uniformly from 10:30..15:30 of that day, exit at that intrabar stop or the 15:55
  open; per draw the mean $ per trade over all trades; p = (1 + draws with mean >= the rule's mean) / 1001.
REPORT per rule and period (dev, check, hold-out, all): trades, win %, avg $, total $, t of per-trade $ (mean /
  (sample sd / sqrt n)), worst day, max drawdown of daily P&L, best-10-days share, results without the best 10
  days, long vs short, the random baseline and p, per-year lines, exits, signals not taken; line counts.

PASS TEST (pre-registered), each rule separately, ALL of: avg $ a trade > 0 after costs in all 3 periods; t >= 2
  over the full sample; total still > 0 with the best 10 days (full sample) removed; beats the random baseline
  over the full sample with p < 0.05. Variants counted: R1, R2, R3 = 3 (batch 101 alone).

14 DEC 2026 REPLAY (information, not a test). QQQ IEX 1-minute bars from the Alpaca data API (free market-data
  read), saved before the run to scratchpad/b101/qqq_iex_1m_1214.json ($B101_TODAY); the day is not over: only
  bars closed by the file time are used and an open trade is marked at the last close. ATR and ADR20 are warmed
  through 2026-12-02 by the backtest, then 2026-12-03..10 from the SIP extension file and 2026-12-11 from
  Alpaca IEX 1-minute bars (scratchpad/b101/qqq_iex_1m_1211.json, $B101_1211) when present. Printed: every line
  the rules draw today (L, L2, slope, definition, H1, breakout, death, touches), the line value at 14:06 and
  14:11, every R1/R2/R3 signal and its result so far, and the owner's chart points against the rule line.
Usage: python3 -I research/run_batch101.py > trader/research/batch101_out.txt
"""
import datetime as dt
import json
import math
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch99 as b99  # noqa: E402

b88 = b99.b88
START, END, PERIODS, ALL = b99.START, b99.END, b99.PERIODS, b99.ALL
FIRST_ENTRY, LAST_ENTRY, FLAT = 630, 930, 955
b99.FIRST_ENTRY = FIRST_ENTRY       # the batch 99 Baseline draws entry minutes FIRST_ENTRY..LAST_ENTRY
RISK, MIN_DIST, MAX_TRADES, SEED = 100.0, 0.05, 2, 101
TODAY = dt.date(2026, 12, 14)
B101 = os.path.join(b99.SCRATCH, "b101")
TODAY_FILE = os.environ.get("B101_TODAY", os.path.join(B101, "qqq_iex_1m_1214.json"))
PREV_FILE = os.environ.get("B101_1211", os.path.join(B101, "qqq_iex_1m_1211.json"))
b99.TODAY_FILE = TODAY_FILE
RULES = ("R1", "R2", "R3")
RULE_NAMES = {"R1": "retest of the rising (falling) line after the breakout",
              "R2": "bounce off the line before the breakout (earliest entry)",
              "R3": "R1 only after a big old leg (>= 0.6 ADR20, extreme >= 60 min after it)"}
b99.RULE_NAMES = RULE_NAMES
hm = b99.hm


# ---------------------------------------------------------------- the line machine

def lines_day(bars, B, atr_min, adr20, vw):
    """Lines, touches and R1/R2/R3 signals of one day. Returns (sigs {rule: [(i, side, stop, info)]}, log)."""
    n = len(bars)
    lastmap = {b["last"]: k for k, b in enumerate(B)}
    m = [x["m"] for x in bars]
    sigs = {r: [] for r in RULES}
    log = []
    for s in (1, -1):
        if s > 0:
            lo1, hi1, c1 = [x["l"] for x in bars], [x["h"] for x in bars], [x["c"] for x in bars]
            lo5, hi5, c5 = [b["l"] for b in B], [b["h"] for b in B], [b["c"] for b in B]
            ext = [b["lo_i"] for b in B]
        else:
            lo1, hi1, c1 = [-x["h"] for x in bars], [-x["l"] for x in bars], [-x["c"] for x in bars]
            lo5, hi5, c5 = [-b["h"] for b in B], [-b["l"] for b in B], [-b["c"] for b in B]
            ext = [b["hi_i"] for b in B]
        pmax, pidx = [], []          # highest 1-minute high (transformed) of bars 0..k-1, latest bar holding it
        cur, ci = -float("inf"), -1
        for k in range(n):
            pmax.append(cur)
            pidx.append(ci)
            if hi1[k] >= cur:
                cur, ci = hi1[k], k
        L, sL, tLi, ln, can_form, big = float("inf"), -1, -1, None, False, False
        for i in range(n):
            j = lastmap.get(i)
            if j is not None:
                a = B[j]["atr"]
                if lo5[j] < L:
                    if ln is not None and ln["dead"] is None:
                        ln["dead"] = (i, "new day low")
                    L, sL, tLi, ln, can_form = lo5[j], j, ext[j], None, True
                    big = (tLi > 0 and adr20 is not None and pmax[tLi] - L >= 0.6 * adr20
                           and m[tLi] - m[pidx[tLi]] >= 60)
                if ln is None and can_form:
                    sw = j - 2
                    if sw > sL:
                        left = all(lo5[sw] < lo5[q] for q in (sw - 1, sw - 2) if q >= 0)
                        right = lo5[sw] <= lo5[sw + 1] and lo5[sw] <= lo5[sw + 2]
                        if left and right and lo5[sw] >= L + 0.1 * a:
                            t2i = ext[sw]
                            ln = {"side": s, "L": L, "tLi": tLi, "L2": lo5[sw], "t2i": t2i,
                                  "slope": (lo5[sw] - L) / (m[t2i] - m[tLi]), "def_i": i,
                                  "H1": max(hi5[sL:sw + 1]), "brk": None, "dead": None, "touches": [],
                                  "big": big, "r1": False, "r2": False, "atr_def": a}
                            can_form = False
                            log.append(ln)
                if ln is not None and ln["dead"] is None:
                    lv = L + ln["slope"] * (m[i] - m[tLi])
                    if c5[j] < lv - 0.2 * a:
                        ln["dead"] = (i, "5-minute close below the line - 0.2 ATR")
                    elif ln["brk"] is None and c5[j] > ln["H1"] + 0.05 * a:
                        ln["brk"] = i
            if ln is None or ln["dead"] is not None or i <= ln["def_i"] or atr_min[i] is None:
                continue
            a = atr_min[i]
            lv = L + ln["slope"] * (m[i] - m[tLi])
            if not (lo1[i] <= lv + 0.1 * a and c1[i] > lv):
                continue
            stop = s * (min(lo1[i], lv) - 0.1 * a)
            info = {"prior": len(ln["touches"]), "vwap_with": s * (bars[i]["c"] - vw[i]) > 0, "line": s * lv,
                    "atr": a}
            if ln["brk"] is None and not ln["r2"]:
                ln["r2"] = True
                sigs["R2"].append((i, s, stop, info))
            if ln["brk"] is not None and ln["brk"] < i and not ln["r1"]:
                ln["r1"] = True
                sigs["R1"].append((i, s, stop, info))
                if ln["big"]:
                    sigs["R3"].append((i, s, stop, info))
            ln["touches"].append(i)
    return sigs, log


def take_trades(sigs, bars, i_end, skips):
    """Batch 99 take_trades with the 10:30 first entry minute; plain intrabar stop, out at the 15:55 open."""
    trades, last_exit, n = [], -1, 0
    for i, side, stop, info in sorted(sigs, key=lambda q: (q[0], -q[1])):
        e = i + 1
        why = None
        if e >= len(bars) or e >= i_end or not (FIRST_ENTRY <= bars[e]["m"] <= LAST_ENTRY):
            why = "entry minute outside 10:30-15:30"
        elif e <= last_exit:
            why = "position open"
        elif n >= MAX_TRADES:
            why = "2 trades already"
        else:
            entry = bars[e]["o"]
            dist = side * (entry - stop)
            if dist < MIN_DIST:
                why = "entry beyond the stop or stop < $0.05 away"
        if why:
            skips[why] = skips.get(why, 0) + 1
            continue
        qty = int(math.floor(RISK / dist + 1e-9))
        px, xj, xwhy = b99.walk(bars, e, i_end, side, entry, stop, qty, False)
        pnl = side * (px - entry) * qty - b99.cost(qty)
        trades.append({"i": i, "e": e, "m": bars[e]["m"], "side": side, "entry": entry, "stop": stop, "qty": qty,
                       "dist": dist, "exit": px, "xm": bars[xj]["m"], "why": xwhy, "pnl": pnl, "info": info})
        last_exit, n = xj, n + 1
    return trades


def run_day(bars, i_end, atr_min, B, adr20, bl=None):
    vw = b99.vwap_list(bars)
    sigs, log = lines_day(bars, B, atr_min, adr20, vw)
    res = {"trades": {}, "skips": {r: {} for r in RULES}, "sigs": sigs, "log": log}
    for r in RULES:
        res["trades"][r] = take_trades(sigs[r], bars, i_end, res["skips"][r])
        if bl is not None:
            for t in res["trades"][r]:
                v = bl.pnl(t["side"], t["dist"], False)
                t["base"] = v.astype(np.float32)
                k = np.searchsorted(bl.E, t["e"])
                t["base_match"] = k < len(bl.E) and bl.E[k] == t["e"] and abs(float(v[k]) - t["pnl"]) < 0.01
    return res


# ---------------------------------------------------------------- reporting

def splits(rule, rows):
    print("   information splits for %s (avg $ a trade; n)" % rule)
    groups = (("with VWAP (long above / short below)", lambda t: t["info"]["vwap_with"]),
              ("against VWAP", lambda t: not t["info"]["vwap_with"]),
              ("first touch of the line (0 earlier)", lambda t: t["info"]["prior"] == 0),
              ("1 earlier touch", lambda t: t["info"]["prior"] == 1),
              ("2+ earlier touches", lambda t: t["info"]["prior"] >= 2),
              ("long", lambda t: t["side"] > 0),
              ("short", lambda t: t["side"] < 0))
    for label, f in groups:
        parts = []
        for p in PERIODS + (ALL,):
            s = b99.stats([t["pnl"] for d, t in rows if b99.in_p(d, p) and f(t)])
            parts.append("%s n %4d avg $%+7.2f%s" % (p[0].split(" ")[0], s["n"], s["avg"],
                                                    (" t %+5.2f total $%+.0f" % (s["t"], s["total"]))
                                                    if p is ALL else ""))
        print("     %-38s %s" % (label, " | ".join(parts)))


def parse_alpaca(path, day, asof_cut=True):
    if not os.path.exists(path):
        return []
    j = json.load(open(path))
    asof = os.path.getmtime(path)
    out = []
    for x in j.get("bars") or []:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00"))
        ts = int(t.timestamp())
        n = t.astimezone(b99.NY)
        mm = n.hour * 60 + n.minute
        if n.date() != day or not 570 <= mm < 960 or (asof_cut and ts + 60 > asof):
            continue
        out.append({"t": ts, "m": mm, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x["v"] or 0,
                    "hm": hm(mm)})
    return out


def replay_today(at, ranges, ext_days):
    print("REPLAY 14 Dec 2026 (Alpaca IEX 1-minute QQQ, %s)" % TODAY_FILE)
    warm = []
    for d in sorted(ext_days):
        if END < d < TODAY:
            bb = ext_days[d]
            at.day(bb, b99.five_min(bb))
            ranges.append(max(x["h"] for x in bb) - min(x["l"] for x in bb))
            warm.append("%s SIP (%d bars)" % (d, len(bb)))
    p11 = parse_alpaca(PREV_FILE, dt.date(2026, 12, 11), False)
    if p11:
        at.day(p11, b99.five_min(p11))
        ranges.append(max(x["h"] for x in p11) - min(x["l"] for x in p11))
        warm.append("2026-12-11 IEX (%d bars)" % len(p11))
    print("   ATR / ADR20 warm-up after 2026-12-02: %s" % ("; ".join(warm) or "none"))
    bars, asof = b99.load_today()
    if not bars:
        print("   no bars for 14 Dec 2026\n")
        return
    adr20 = sum(ranges[-20:]) / 20.0 if len(ranges) >= 20 else None
    print("   %d regular-session bars closed by the file time %s New York (%s..%s); the day is not over" % (
        len(bars), dt.datetime.fromtimestamp(asof, b99.NY).strftime("%H:%M:%S"), bars[0]["hm"], bars[-1]["hm"]))
    lo = min(bars, key=lambda x: x["l"])
    hi = max(bars, key=lambda x: x["h"])
    print("   day high %.2f at %s, day low %.2f at %s, last close %.2f, ADR20 %.3f" % (
        hi["h"], hi["hm"], lo["l"], lo["hm"], bars[-1]["c"], adr20 or float("nan")))
    B = b99.five_min(bars)
    atr_min = at.day(bars, B)
    i_end = next((k for k, x in enumerate(bars) if x["m"] >= FLAT), len(bars))
    vw = b99.vwap_list(bars)
    res = run_day(bars, i_end, atr_min, B, adr20)
    idx = {x["hm"]: k for k, x in enumerate(bars)}
    print("   lines the rules draw today (prices real; 'line(t)' = L + slope x (t - tL)):")
    for ln in res["log"]:
        s = ln["side"]
        tL, t2 = bars[ln["tLi"]]["m"], bars[ln["t2i"]]["m"]

        def lv(mm, ln=ln, s=s, tL=tL):
            return s * (ln["L"] + ln["slope"] * (mm - tL))
        print("   %s line: L %.2f at %s, L2 %.2f at %s, slope %+.4f $/min, defined at %s (ATR %.3f), H1 %.2f,"
              " breakout %s, dead %s, old leg big (R3) %s" % (
                  "RISING" if s > 0 else "FALLING", s * ln["L"], hm(tL), s * ln["L2"], hm(t2), s * ln["slope"],
                  bars[ln["def_i"]]["hm"], ln["atr_def"], s * ln["H1"],
                  bars[ln["brk"]]["hm"] if ln["brk"] is not None else "no",
                  ("%s (%s)" % (bars[ln["dead"][0]]["hm"], ln["dead"][1])) if ln["dead"] else "no (alive)",
                  "yes" if ln["big"] else "no"))
        for t in ("14:06", "14:11"):
            if t in idx:
                x = bars[idx[t]]
                a = atr_min[idx[t]]
                v = lv(x["m"])
                print("      line at %s = %.3f | that bar low %.2f high %.2f close %.2f | ATR %.3f | touch zone "
                      "%s %.3f" % (t, v, x["l"], x["h"], x["c"], a, "<=" if s > 0 else ">=", v + s * 0.1 * a))
        print("      touches: " + (", ".join("%s (%s %.2f, close %.2f, line %.3f)" % (
            bars[k]["hm"], "low" if s > 0 else "high", bars[k]["l"] if s > 0 else bars[k]["h"], bars[k]["c"],
            lv(bars[k]["m"])) for k in ln["touches"]) or "none"))
    for r in RULES:
        print("   %s signals: %s" % (r, ", ".join("%s %s stop %.3f (earlier touches %d, %s VWAP)" % (
            bars[i]["hm"], "long" if side > 0 else "short", stop, info["prior"],
            "with" if info["vwap_with"] else "against") for i, side, stop, info in res["sigs"][r]) or "none"))
        T = res["trades"][r]
        print("   %s trades: %d, $%+.2f; not taken: %s" % (r, len(T), sum(t["pnl"] for t in T),
                                                         "; ".join("%s %d" % kv for kv in res["skips"][r].items())
                                                         or "none"))
        for t in T:
            print("      %s %s entry %.2f stop %.3f shares %d -> %s %.2f (%s) $%+.2f" % (
                hm(t["m"]), "long" if t["side"] > 0 else "short", t["entry"], t["stop"], t["qty"], hm(t["xm"]),
                t["exit"], t["why"], t["pnl"]))
    print("   the owner's chart points against the rule's rising line through the day low:")
    up = [ln for ln in res["log"] if ln["side"] > 0]
    up = [min(up, key=lambda q: q["L"])] if up else []
    for t, p in (("12:30", 634.38), ("13:05", 635.62), ("13:20", 635.97), ("14:06", 637.58), ("14:11", 637.51)):
        vals = []
        for ln in up:
            if t in idx:
                v = ln["L"] + ln["slope"] * (bars[idx[t]]["m"] - bars[ln["tLi"]]["m"])
                vals.append("line(L %.2f) %.3f, point %+.3f" % (ln["L"], v, p - v))
        bl = ("bar low %.2f close %.2f VWAP %.2f" % (bars[idx[t]]["l"], bars[idx[t]]["c"], vw[idx[t]])
              if t in idx else "no bar")
        print("      %s chart %.2f | %s | %s" % (t, p, bl, "; ".join(vals) or "no rising line"))
    print()


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    print("Batch 101: RISING-LINE RETEST (R1 retest after breakout, R2 bounce before breakout, R3 R1 after a big")
    print("old leg), both sides, QQQ 1-minute SIP %s..%s, $100 risk, 1 cent a side + $0.0035/share, entries"
          " 10:30-15:30, out 15:55. Rules committed before the run.\n" % (START, END))
    sys.stdout.flush()
    rows = {r: [] for r in RULES}
    skips = {r: {} for r in RULES}
    mism = {r: 0 for r in RULES}
    cnt = {"lines": 0, "lines_up": 0, "touches": 0, "breakouts": 0, "dead_close": 0, "dead_low": 0, "big": 0}
    at = b99.ATR()
    ranges = []
    ndays = 0
    yr = None
    ext_days = {}
    for d in sorted(days):
        bars = days[d]
        if d > END:
            ext_days[d] = bars
            continue
        for x in bars:
            x["hm"] = hm(x["m"])
        B = b99.five_min(bars)
        atr_min = at.day(bars, B)
        adr20 = sum(ranges[-20:]) / 20.0 if len(ranges) >= 20 else None
        ranges.append(max(x["h"] for x in bars) - min(x["l"] for x in bars))
        if d < START or b88.dix.is_early_close(d) or len(bars) < 385 or bars[-1]["m"] < FLAT:
            continue
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= FLAT)
        if d.year != yr:
            yr = d.year
            sys.stderr.write("year %d\n" % yr)
            sys.stderr.flush()
        ndays += 1
        res = run_day(bars, i_end, atr_min, B, adr20, b99.Baseline(bars, i_end))
        for ln in res["log"]:
            cnt["lines"] += 1
            cnt["lines_up"] += ln["side"] > 0
            cnt["touches"] += len(ln["touches"])
            cnt["breakouts"] += ln["brk"] is not None
            cnt["big"] += ln["big"]
            if ln["dead"]:
                cnt["dead_low" if ln["dead"][1] == "new day low" else "dead_close"] += 1
        for r in RULES:
            for t in res["trades"][r]:
                rows[r].append((d, t))
                if not t["base_match"]:
                    mism[r] += 1
            for k, v in res["skips"][r].items():
                skips[r][k] = skips[r].get(k, 0) + v
    rng = np.random.default_rng(SEED)
    print("%d trade days; lines drawn %d (rising %d, falling %d); touches %d; lines with a breakout %d; lines dead"
          " by a close %d, by a new extreme %d; lines after a big old leg %d" % (
              ndays, cnt["lines"], cnt["lines_up"], cnt["lines"] - cnt["lines_up"], cnt["touches"],
              cnt["breakouts"], cnt["dead_close"], cnt["dead_low"], cnt["big"]))
    print("check: random-baseline engine reproduces each actual trade at its own entry minute: "
          + ", ".join("%s %d mismatches" % (r, mism[r]) for r in RULES))
    print()
    print("TRADE RULES ($ per trade after costs)\n")
    V = {}
    for r in RULES:
        V[r] = b99.print_rule(r, rows[r], skips[r], rng)
        splits(r, rows[r])
        print()
        sys.stdout.flush()
    replay_today(at, ranges, ext_days)
    print("SUMMARY (pre-registered pass test)")
    for r in RULES:
        out, ok = V[r]
        a = out[ALL[0]]
        print("%-3s %s | full n %d avg $%+.2f t %+.2f | %s | w/o best10 $%+.0f | random avg $%+.2f p %.3f | %s" % (
            r, RULE_NAMES[r], a["s"]["n"], a["s"]["avg"], a["s"]["t"],
            " ".join("%s avg $%+.2f (n %d)" % (p[0].split(" ")[0], out[p[0]]["s"]["avg"], out[p[0]]["s"]["n"])
                     for p in PERIODS), a["rest"]["total"], a["bmean"], a["bp"], "PASS" if ok else "FAIL"))


if __name__ == "__main__":
    main()
