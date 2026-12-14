"""Batch 100: Watcher v2 (big turns, VWAP hold) and a day-type call. Research only: no orders, no broker calls
(free market-data reads only), nothing here changes trader-desk/, a card, a trigger or a running line.
Jose, 14 Dec 2026, asked to tweak the Watcher so it can tell the trading desk when the day trend has really
changed. Batch 99 (research/run_batch99.py) found the Watcher reports too many small turns, that its turns fail
often and come late, that the candle count and candle size witnesses are almost always yes, and that the VWAP and
DAY read witnesses were the informative ones. The design below was proposed to Jose and he said "Run it."
THESE RULES, PARAMETERS, PERIODS, COSTS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

DATA, PERIODS, COSTS, TRADE MECHANICS: exactly as batch 99 (its functions are imported from run_batch99).
QQQ 1-minute SIP research files via run_batch88.load, regular session 09:30-15:59 New York, 2016-01-04 ..
2026-12-02. Trade days: not a 1:00 p.m. early close, at least 385 bars, a bar at or after 15:55. Periods:
development 2016-01-04..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..2026-12-02 (all run once,
in the same run). No look-ahead: a signal at 1-minute bar i uses bars 0..i only; entry at the OPEN of bar i + 1.
Flat at the OPEN of the 15:55 bar (first bar with minute >= 15:55). $100 risk a trade: shares =
floor(100 / |entry - stop|); not taken when the entry is at or beyond the stop or |entry - stop| < $0.05.
Intrabar stop: walking 1-minute bars from the entry bar, a bar opening through the stop exits at its open, else a
bar touching the stop exits at the stop. Costs per trade: 0.02 x shares + 2 x max(0.35, 0.0035 x shares).

ADR20 = mean of (session high - session low) over the previous 20 trade days (trade days as defined above,
regular-session 1-minute bars). Prior days only; a day without 20 prior trade days is skipped by every rule here
(so January 2016 is not traded) and is not counted in turns per day.

W0 EVENTS (input to V1..V3). Batch 99's W0 CONFIRMED events, unchanged: trend_turn_watch.read IMPORTED and called
bar by bar on bars 0..i (from i = 39) for side +1 and -1, reported once per (direction, extreme_time, stage),
CONFIRMED when read() says confirmed and steps >= 3 (run_batch99.watcher_events). Events are generated through
the last bar with minute <= 15:00 (later events cannot pass (a)).

V1 BIG TURN. A W0 CONFIRMED event at bar i (side s; +1 = UP turn after the day low, -1 = DOWN turn after the day
  high; extreme X at bar k = read()'s extreme_time) is a V1 flip only if ALL of these hold at bar i:
  (a) the signal minute (minute of bar i) is 10:30..15:00 inclusive;
  (b) the reversed leg is big. UP: H = highest high of bars 0..k-1 (strictly before the day-low bar), tH = the
      LATEST bar before k holding H; need H - X >= 0.6 x ADR20 and minute(k) - minute(tH) >= 60. DOWN mirror:
      Lp = lowest low of bars 0..k-1, tLp = the latest bar before k holding Lp; need X - Lp >= 0.6 x ADR20 and
      minute(k) - minute(tLp) >= 60. No bars before k: fails;
  (c) VWAP hold: the close of bar i and the closes of the last TWO completed 5-minute bars (buckets
      (minute - 570) // 5, completed when the bucket end <= minute(i) + 1, so a bucket that bar i completes
      counts) are all strictly on the new side of session VWAP (above for UP, below for DOWN). VWAP = session
      VWAP of typical price x volume (run_batch99.vwap_list); bar i uses the VWAP through bar i, each 5-minute
      close uses the VWAP through that bucket's last 1-minute bar. Fewer than two completed buckets: fails;
  (d) at most 1 flip per day: the day's FIRST event (lowest i; an UP before a DOWN on the same bar) passing the
      variant's own filters is its flip; later events that day are ignored.
  Trade: at the flip, side s, entry = open of bar i + 1, stop = read()'s stop idea as an intrabar stop.
  FAILED exit: a completed 5-minute close strictly past the stop idea (below it for a long, above for a short)
  exits at the next 1-minute open, if the intrabar stop has not already been hit (checked after the intrabar
  stop on each bar). Otherwise flat at 15:55. No target. If the flip's stop distance fails the $0.05 / entry
  beyond stop check, there is no trade that day for that variant (not carried to a later event).
V2 = V1 plus: the DAY read at bar i (run_batch99.day_read, batch 99's rebuilt desk DAY read with the 14 Dec
  11:51 fix) equals the new direction (UP for an UP turn, DOWN for a DOWN turn).
V3 = V1 plus relative volume: mean 1-minute volume of bars k..i (the extreme bar through the signal bar) >= mean
  1-minute volume of bars max(0, k - 30)..k - 1 (the 30 bars before the extreme, or all bars before it if fewer).
  No bars before k: fails.
V2 and V3 apply (d) to their own filters (first event of the day passing V1's (a)..(c) plus their extra test).

DT DAY TYPE (job 1: what kind of day is it). At the close of the 11:00 bar (bar with minute 11:00; if missing,
  the last bar with minute <= 11:00): TREND UP if (close - open of the day's first bar) >= 0.35 x ADR20 AND the
  1-minute close was strictly above session VWAP (VWAP through that bar) on >= 80% of the bars with minute
  10:00..11:00 inclusive (bars present). TREND DOWN mirror ((open - close) >= 0.35 x ADR20, close below VWAP on
  >= 80%). Otherwise CHOP. A day with no bar at or before 11:00 or none from 10:00 is CHOP.
  Score: P = open of the first bar with minute >= 11:01, C = open of the 15:55 bar; move in the called direction
  side x (C - P) in % of P and in ADR20 units. Trade (DT trade): enter at P, side = the call, stop = session
  low through the 11:00 bar (TREND UP) / session high (TREND DOWN), $100 risk, intrabar stop, flat at 15:55, no
  target, same costs and $0.05 check. Also reported: how often each call happens, per period; and, as
  information only, V1's flip results split by the day's 11:00 DT call (CHOP, trend with the flip, trend against
  the flip; flips signalled before 11:01 use a call not yet known at the signal, so the subset signalled at or
  after 11:01 is shown too).

FLIP TEST for V1, V2, V3 (like batch 99's W3, run_batch99.turn_stats): for each flip P = open of bar i + 1;
  move in the turn direction to the 15:55 open, to +30 and +60 minutes (open of the first bar >= entry minute +
  30 / + 60, capped at the 15:55 bar), in %, in 5-minute ATR14 units (batch 99's ATR) and in ADR20 units; failed
  share = a 1-minute low below the day low (UP; high above the day high for DOWN) as read() reported it, from the
  entry bar to the session's last bar; median delay = entry minute - extreme minute; share of the
  extreme-to-15:55 move already done at the signal (median, over flips whose extreme-to-15:55 move is positive);
  turns per day = flips / eligible trade days of the period. Random-time comparison as batch 99: random entry
  minutes 10:00..15:30 on the same days and sides, move to the 15:55 open in %, bootstrap.

RANDOM-TIME BASELINE for trade rules: batch 99's Baseline unchanged (for each trade: same day, side, stop distance
  and shares, entry minute uniform over 10:00..15:30 of that day, exit at that stop intrabar or the 15:55 open;
  the FAILED exit is not simulated); 1,000 bootstrap draws; p = (1 + draws with mean >= the rule's mean) / 1001.
  Seed 100.

PASS TESTS (pre-registered).
  Trade rules V1, V2, V3, DT trade pass only if ALL hold: avg $ a trade > 0 after costs in all 3 periods;
  full-sample t >= 2; full-sample total still > 0 with the best 10 days removed; beats the random-time baseline
  with p < 0.05 (full sample).
  Flip signal (V1, V2, V3 judged separately) passes only if ALL hold: mean move to the 15:55 open in the turn
  direction > 0 in all 3 periods; failed share < 40% on the full sample; at most 1.0 turns a day on average
  (full sample).
  DT passes only if the mean move in the called direction (11:01 open to 15:55 open, %) is > 0 in all 3 periods
  and its full-sample t >= 2.
  Tests counted: V1, V2, V3, DT trade, V1-flip, V2-flip, V3-flip, DT = 8; one pass near the line can come by luck.

REPORT: per rule and period as batch 99 (trades, win %, avg $, total, t, worst day, max drawdown, best 10 days,
  without the best 10 days, long vs short, random baseline and p, exits by reason, signals not taken, by-year
  lines); how many W0 CONFIRMED events pass each filter; the flip tables; the DT tables.
  14 Dec 2026 replay: QQQ IEX 1-minute bars from the Alpaca data API saved before the run ($B100_TODAY, default
  scratchpad/b100/qqq_iex_1m_1214.json; only bars closed by the file time; the day is not over, so an open trade
  is marked at the last close). Today's ADR20 = mean range of the last 20 trade days of the research data up to
  2026-12-02 (stated in the output; the ADR20 including the 3-10 Dec extension days is printed as information).
  The replay's ATR starts from the 2026-12-02 ATR. Live volume is IEX, the research is SIP.
Usage: python3 -I research/run_batch100.py > trader/research/batch100_out.txt
"""
import datetime as dt
import math
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch99 as b99  # noqa: E402

START, END, PERIODS, ALL = b99.START, b99.END, b99.PERIODS, b99.ALL
RISK, MIN_DIST, FLAT = b99.RISK, b99.MIN_DIST, b99.FLAT
ADR_N, BIG, LEG_MIN = 20, 0.6, 60
SIG_FIRST, SIG_LAST = 630, 900            # 10:30 .. 15:00 signal minute
DT_MIN, DT_ENTRY, DT_VW_FROM = 660, 661, 600
DT_MOVE, DT_VW_SHARE = 0.35, 0.80
RV_BARS = 30
FLIP_FAIL_MAX, FLIP_TPD_MAX = 40.0, 1.0
SEED = 100
TODAY = b99.TODAY
TODAY_FILE = os.environ.get("B100_TODAY", os.path.join(b99.SCRATCH, "b100", "qqq_iex_1m_1214.json"))
VARS = ("V1", "V2", "V3")
RULES = VARS + ("DT",)
NAMES = {"V1": "big turn (10:30-15:00, leg >= 0.6 ADR20 over >= 60 min, VWAP hold, 1 a day)",
         "V2": "V1 + DAY read agrees",
         "V3": "V1 + relative volume (extreme..signal >= 30 min before the extreme)",
         "DT": "day-type call at 11:00 traded (11:01 open, stop at the session extreme, out 15:55)"}
b99.RULE_NAMES.update(NAMES)


# ---------------------------------------------------------------- per-day pieces

def completed_fives(bars, B, i):
    """Indexes into B of the 5-minute buckets completed by the close of bar i."""
    now = bars[i]["m"] + 1
    return [j for j, b in enumerate(B) if b["last"] <= i and 570 + 5 * (b["k"] + 1) <= now]


def leg_info(bars, k, side, X):
    if k == 0:
        return None
    prior = bars[:k]
    if side > 0:
        H = max(x["h"] for x in prior)
        tH = max(q for q in range(k) if prior[q]["h"] == H)
        return {"far": H, "t_far": tH, "size": H - X, "mins": bars[k]["m"] - bars[tH]["m"]}
    Lp = min(x["l"] for x in prior)
    tL = max(q for q in range(k) if prior[q]["l"] == Lp)
    return {"far": Lp, "t_far": tL, "size": X - Lp, "mins": bars[k]["m"] - bars[tL]["m"]}


def check_event(bars, B, vw, i, side, r, adr, idx_of):
    k = idx_of[r["extreme_time"]]
    m = bars[i]["m"]
    a = SIG_FIRST <= m <= SIG_LAST
    leg = leg_info(bars, k, side, r["extreme"])
    b = bool(leg) and leg["size"] >= BIG * adr and leg["mins"] >= LEG_MIN
    f5 = completed_fives(bars, B, i)[-2:]
    c = (len(f5) == 2 and side * (bars[i]["c"] - vw[i]) > 0
         and all(side * (B[j]["c"] - vw[B[j]["last"]]) > 0 for j in f5))
    dread = b99.day_read(bars, i)
    dy = dread == ("UP" if side > 0 else "DOWN")
    before = bars[max(0, k - RV_BARS):k]
    after = bars[k:i + 1]
    va = sum(x["v"] for x in after) / len(after)
    vb = (sum(x["v"] for x in before) / len(before)) if before else None
    rv = vb is not None and va >= vb
    v1 = a and b and c
    return {"i": i, "side": side, "r": r, "k": k, "a": a, "b": b, "c": c, "day": dy, "dread": dread, "rv": rv,
            "leg": leg, "va": va, "vb": vb, "V1": v1, "V2": v1 and dy, "V3": v1 and rv}


def walk_v1(bars, e, i_end, side, entry, stop, B, lastmap):
    for j in range(e, i_end):
        x = bars[j]
        if side > 0:
            if x["o"] <= stop:
                return x["o"], j, "stop"
            if x["l"] <= stop:
                return stop, j, "stop"
        else:
            if x["o"] >= stop:
                return x["o"], j, "stop"
            if x["h"] >= stop:
                return stop, j, "stop"
        q = lastmap.get(j)
        if q is not None and side * (B[q]["c"] - stop) < 0:
            if j + 1 < len(bars):
                return bars[j + 1]["o"], j + 1, "failed"
            return x["c"], j, "failed"
    if i_end < len(bars):
        return bars[i_end]["o"], i_end, "15:55"
    return bars[-1]["c"], len(bars) - 1, "open (marked at last close)"


def make_trade(bars, e, i_end, side, stop, skips, info, walker):
    entry = bars[e]["o"]
    dist = side * (entry - stop)
    if dist < MIN_DIST:
        why = "entry beyond the stop or stop < $0.05 away"
        skips[why] = skips.get(why, 0) + 1
        return None
    qty = int(math.floor(RISK / dist + 1e-9))
    px, xj, xwhy = walker(entry, qty)
    pnl = side * (px - entry) * qty - b99.cost(qty)
    return {"i": e - 1, "e": e, "m": bars[e]["m"], "side": side, "entry": entry, "stop": stop, "qty": qty,
            "dist": dist, "exit": px, "xm": bars[xj]["m"], "why": xwhy, "pnl": pnl, "info": info}


def dt_call(bars, vw, adr):
    i11 = None
    for q, x in enumerate(bars):
        if x["m"] <= DT_MIN:
            i11 = q
    if i11 is None:
        return {"call": "CHOP", "i11": None}
    win = [q for q in range(i11 + 1) if bars[q]["m"] >= DT_VW_FROM]
    if not win:
        return {"call": "CHOP", "i11": i11}
    o, c = bars[0]["o"], bars[i11]["c"]
    above = sum(1 for q in win if bars[q]["c"] > vw[q]) / float(len(win))
    below = sum(1 for q in win if bars[q]["c"] < vw[q]) / float(len(win))
    call = "CHOP"
    if c - o >= DT_MOVE * adr and above >= DT_VW_SHARE:
        call = "UP"
    elif o - c >= DT_MOVE * adr and below >= DT_VW_SHARE:
        call = "DOWN"
    return {"call": call, "i11": i11, "chg": c - o, "chg_adr": (c - o) / adr, "above": above, "below": below,
            "lo": min(x["l"] for x in bars[:i11 + 1]), "hi": max(x["h"] for x in bars[:i11 + 1])}


def run_day(bars, i_end, atr_min, B, adr, with_base=True):
    out = {"trades": {r: [] for r in RULES}, "flips": {v: [] for v in VARS}, "skips": {r: {} for r in RULES},
           "checks": [], "dt": None, "dtmove": None}
    vw = b99.vwap_list(bars)
    idx_of = {x["hm"]: q for q, x in enumerate(bars)}
    last_i = -1
    for q in range(len(bars) - 1):
        if bars[q]["m"] <= SIG_LAST:
            last_i = q
    ev = b99.watcher_events(bars, last_i)
    lastmap = {b["last"]: q for q, b in enumerate(B)}
    conf = sorted([(i, side, r) for i, side, flag, r in ev if flag == "confirmed"], key=lambda z: (z[0], -z[1]))
    checks = [check_event(bars, B, vw, i, side, r, adr, idx_of) for i, side, r in conf]
    out["checks"] = checks
    full = i_end < len(bars)
    for v in VARS:
        hit = next((ck for ck in checks if ck[v]), None)
        if hit is None:
            continue
        i, side, r = hit["i"], hit["side"], hit["r"]
        e = i + 1
        stop = r["stop_idea"]
        t = make_trade(bars, e, i_end, side, stop, out["skips"][v], hit,
                       lambda entry, qty: walk_v1(bars, e, i_end, side, entry, stop, B, lastmap))
        if t:
            out["trades"][v].append(t)
        if full:
            rec = b99.turn_stats(bars, i_end, i, side, r["extreme"], bars[hit["k"]]["m"], atr_min[i])
            rec["close_adr"] = side * (bars[i_end]["o"] - bars[e]["o"]) / adr
            rec["m"] = bars[i]["m"]
            out["flips"][v].append(rec)
    d = dt_call(bars, vw, adr)
    out["dt"] = d
    if d["call"] != "CHOP":
        side = 1 if d["call"] == "UP" else -1
        e = next((q for q, x in enumerate(bars) if x["m"] >= DT_ENTRY), None)
        if e is not None and e < i_end:
            if full:
                P, C = bars[e]["o"], bars[i_end]["o"]
                out["dtmove"] = {"side": side, "pct": side * (C - P) / P * 100.0, "adr": side * (C - P) / adr}
            stop = d["lo"] if side > 0 else d["hi"]
            t = make_trade(bars, e, i_end, side, stop, out["skips"]["DT"], d,
                           lambda entry, qty: b99.walk(bars, e, i_end, side, entry, stop, qty))
            if t:
                out["trades"]["DT"].append(t)
    if with_base and full and (any(out["trades"][r] for r in RULES) or any(out["flips"][v] for v in VARS)):
        bl = b99.Baseline(bars, i_end)
        for rule in RULES:
            for t in out["trades"][rule]:
                vals = bl.pnl(t["side"], t["dist"])
                t["base"] = vals.astype(np.float32)
                k = np.searchsorted(bl.E, t["e"])
                t["base_match"] = (k < len(bl.E) and bl.E[k] == t["e"] and t["why"] != "failed"
                                   and abs(float(vals[k]) - t["pnl"]) < 0.01) or t["why"] == "failed"
        moves = {1: bl.move(1).astype(np.float32), -1: bl.move(-1).astype(np.float32)}
        for v in VARS:
            for rec in out["flips"][v]:
                rec["base"] = moves[rec["side"]]
    return out


# ---------------------------------------------------------------- reporting

def print_flips(tag, rows, ndays, rng):
    print("== %s" % tag)
    res = {}
    for p in PERIODS + (ALL,):
        sel = [r for d, r in rows if b99.in_p(d, p)]
        n = len(sel)
        nd = ndays.get(p[0], 0)
        tpd = n / float(nd) if nd else 0.0
        if not n:
            print("   %-16s no flips (eligible days %d)" % (p[0], nd))
            res[p[0]] = None
            continue
        cl = b99.stats([r["close_pct"] for r in sel])
        ca = [r["close_atr"] for r in sel if "close_atr" in r]
        cad = [r["close_adr"] for r in sel]
        m30 = sum(r["m30_pct"] for r in sel) / n
        m60 = sum(r["m60_pct"] for r in sel) / n
        fail = 100.0 * sum(1 for r in sel if r["failed"]) / n
        delays = [r["delay"] for r in sel]
        dn = [r["done"] for r in sel if r["done"] is not None]
        bmean, bp = b99.boot([r["base"] for r in sel if "base" in r], cl["avg"], rng)
        res[p[0]] = {"n": n, "close": cl["avg"], "t": cl["t"], "fail": fail, "delay": st.median(delays),
                     "done": st.median(dn) if dn else None, "tpd": tpd, "bp": bp, "bmean": bmean}
        print("   %-16s flips %5d (up %d, down %d) on %d eligible days = %.3f a day | to 15:55: avg %+.3f%% (t %+.2f,"
              " positive %.0f%%), median %+.3f%%, avg %+.2f ATR, avg %+.3f ADR | +30 min avg %+.3f%% | +60 min avg"
              " %+.3f%%" % (p[0], n, sum(1 for r in sel if r["side"] > 0), sum(1 for r in sel if r["side"] < 0), nd,
                            tpd, cl["avg"], cl["t"], cl["win"], st.median([r["close_pct"] for r in sel]),
                            sum(ca) / len(ca) if ca else 0.0, sum(cad) / len(cad), m30, m60))
        print("   %-16s failed (day extreme broken later) %.1f%% | delay from the extreme: median %.0f min (p25 %.0f,"
              " p75 %.0f) | share of the extreme-to-15:55 move done at the signal: median %s (n %d) | random time"
              " to 15:55 avg %+.3f%%, p %.3f" % (
                  "", fail, st.median(delays), np.percentile(delays, 25), np.percentile(delays, 75),
                  ("%.0f%%" % st.median(dn)) if dn else "n/a", len(dn), bmean, bp))
        lo = [r["close_pct"] for r in sel if r["side"] > 0]
        sh = [r["close_pct"] for r in sel if r["side"] < 0]
        sl, ss = b99.stats(lo), b99.stats(sh)
        print("   %-16s up flips avg %+.3f%% (t %+.2f, failed %.1f%%) | down flips avg %+.3f%% (t %+.2f, failed"
              " %.1f%%)" % ("", sl["avg"], sl["t"],
                            100.0 * sum(1 for r in sel if r["side"] > 0 and r["failed"]) / max(1, len(lo)),
                            ss["avg"], ss["t"],
                            100.0 * sum(1 for r in sel if r["side"] < 0 and r["failed"]) / max(1, len(sh))))
    for y in range(2016, 2027):
        sel = [r for d, r in rows if d.year == y]
        if sel:
            s = b99.stats([r["close_pct"] for r in sel])
            print("     %d flips %4d avg to 15:55 %+.3f%% failed %.1f%%" % (
                y, s["n"], s["avg"], 100.0 * sum(1 for r in sel if r["failed"]) / len(sel)))
    a = res[ALL[0]]
    up = all(res[p[0]] is not None and res[p[0]]["close"] > 0 for p in PERIODS)
    fl = a is not None and a["fail"] < FLIP_FAIL_MAX
    tp = a is not None and a["tpd"] <= FLIP_TPD_MAX
    ok = up and fl and tp
    print("   FLIP TEST: move to 15:55 > 0 in all 3 periods %s; failed < 40%% (full) %s (%.1f%%); <= 1.0 turns a day"
          " %s (%.3f) -> %s" % ("yes" if up else "NO", "yes" if fl else "NO", a["fail"] if a else 0,
                                "yes" if tp else "NO", a["tpd"] if a else 0, "PASS" if ok else "FAIL"))
    print()
    return res, ok


def print_dt(calls, moves, ndays):
    print("== DT day-type call at 11:00: how often")
    for p in PERIODS + (ALL,):
        sel = [c for d, c in calls if b99.in_p(d, p)]
        n = len(sel)
        cu = sum(1 for c in sel if c == "UP")
        cd = sum(1 for c in sel if c == "DOWN")
        print("   %-16s days %4d | TREND UP %4d (%.1f%%) | TREND DOWN %4d (%.1f%%) | CHOP %4d (%.1f%%)" % (
            p[0], n, cu, 100.0 * cu / max(1, n), cd, 100.0 * cd / max(1, n), n - cu - cd,
            100.0 * (n - cu - cd) / max(1, n)))
    print("== DT move in the called direction, 11:01 open to 15:55 open")
    res = {}
    for p in PERIODS + (ALL,):
        sel = [m for d, m in moves if b99.in_p(d, p)]
        s = b99.stats([m["pct"] for m in sel])
        sa = b99.stats([m["adr"] for m in sel])
        su = b99.stats([m["pct"] for m in sel if m["side"] > 0])
        sd = b99.stats([m["pct"] for m in sel if m["side"] < 0])
        res[p[0]] = s
        print("   %-16s calls %4d | avg %+.3f%% (t %+.2f, positive %.0f%%) median %+.3f%% | avg %+.3f ADR (t %+.2f)"
              " | UP calls n %d avg %+.3f%% (t %+.2f) | DOWN calls n %d avg %+.3f%% (t %+.2f)" % (
                  p[0], s["n"], s["avg"], s["t"], s["win"],
                  st.median([m["pct"] for m in sel]) if sel else 0.0, sa["avg"], sa["t"], su["n"], su["avg"],
                  su["t"], sd["n"], sd["avg"], sd["t"]))
    for y in range(2016, 2027):
        sel = [m for d, m in moves if d.year == y]
        s = b99.stats([m["pct"] for m in sel])
        print("     %d calls %4d avg %+.3f%% positive %.0f%%" % (y, s["n"], s["avg"], s["win"]))
    up = all(res[p[0]]["n"] > 0 and res[p[0]]["avg"] > 0 for p in PERIODS)
    tt = res[ALL[0]]["t"] >= 2
    ok = up and tt
    print("   DT TEST: move > 0 in all 3 periods %s; full t >= 2 %s (t %+.2f) -> %s" % (
        "yes" if up else "NO", "yes" if tt else "NO", res[ALL[0]]["t"], "PASS" if ok else "FAIL"))
    print()
    return res, ok


def print_split(flips, trades, calls_by_day):
    print("== V1 flips split by the day's 11:00 DT call (information only)")

    def grp(d, r):
        c = calls_by_day.get(d, "CHOP")
        if c == "CHOP":
            return "CHOP day"
        return "trend day, flip WITH the call" if (c == "UP") == (r["side"] > 0) else \
            "trend day, flip AGAINST the call"
    for subset, cond in (("all V1 flips", lambda r: True), ("V1 flips signalled at or after 11:01",
                                                            lambda r: r["m"] >= DT_ENTRY)):
        print("   %s" % subset)
        for g in ("CHOP day", "trend day, flip WITH the call", "trend day, flip AGAINST the call"):
            sel = [(d, r) for d, r in flips if cond(r) and grp(d, r) == g]
            if not sel:
                print("      %-34s none" % g)
                continue
            s = b99.stats([r["close_pct"] for _, r in sel])
            fail = 100.0 * sum(1 for _, r in sel if r["failed"]) / len(sel)
            print("      %-34s flips %4d | to 15:55 avg %+.3f%% (t %+.2f) | failed %.1f%%" % (
                g, len(sel), s["avg"], s["t"], fail))
    by = {}
    for d, t in trades:
        c = calls_by_day.get(d, "CHOP")
        g = "CHOP day" if c == "CHOP" else ("trend day, trade WITH the call" if (c == "UP") == (t["side"] > 0)
                                            else "trend day, trade AGAINST the call")
        by.setdefault(g, []).append(t["pnl"])
    for g in sorted(by):
        s = b99.stats(by[g])
        print("   V1 trades, %-34s n %4d avg $%+7.2f t %+5.2f" % (g, s["n"], s["avg"], s["t"]))
    print()


# ---------------------------------------------------------------- 14 Dec 2026 replay

def replay_today(atr_prev, adr_today, adr_alt):
    b99.TODAY_FILE = TODAY_FILE
    print("REPLAY 14 Dec 2026 (Alpaca IEX 1-minute QQQ, %s)" % TODAY_FILE)
    bars, asof = b99.load_today()
    if not bars:
        print("   no bars for 14 Dec 2026\n")
        return
    print("   %d regular-session bars closed by the file time %s New York (%s..%s); the day is not over unless"
          " 15:55 is shown" % (len(bars), dt.datetime.fromtimestamp(asof, b99.NY).strftime("%H:%M:%S"),
                               bars[0]["hm"], bars[-1]["hm"]))
    print("   ADR20 used: %.3f = mean range of the last 20 trade days of the research data up to %s (information:"
          " ADR20 with the 3-10 Dec extension days %s)" % (adr_today[0], adr_today[1],
                                                         ("%.3f, last day %s" % adr_alt) if adr_alt else "n/a"))
    adr = adr_today[0]
    lo = min(bars, key=lambda x: x["l"])
    hi = max(bars, key=lambda x: x["h"])
    print("   open %.2f; day high %.2f at %s, day low %.2f at %s, last close %.2f; 0.6 x ADR20 = %.2f" % (
        bars[0]["o"], hi["h"], hi["hm"], lo["l"], lo["hm"], bars[-1]["c"], BIG * adr))
    B = b99.five_min(bars)
    at = b99.ATR()
    if atr_prev is not None:
        at.trs = list(atr_prev)
    atr_min = at.day(bars, B)
    i_end = next((q for q, x in enumerate(bars) if x["m"] >= FLAT), len(bars))
    res = run_day(bars, i_end, atr_min, B, adr, with_base=False)
    print("   every W0 CONFIRMED event (time = signal bar) and the V filters:")
    for ck in res["checks"]:
        r, leg = ck["r"], ck["leg"]
        print("      %s %-4s extreme %.2f at %s | stop idea %.3f | (a) 10:30-15:00 %s | (b) leg %s %s | (c) VWAP hold"
              " %s | DAY %s (%s) | rel vol %s (%.0f vs %s) | V1 %s V2 %s V3 %s" % (
                  bars[ck["i"]]["hm"], "UP" if ck["side"] > 0 else "DOWN", r["extreme"], r["extreme_time"],
                  r["stop_idea"], "yes" if ck["a"] else "no",
                  ("%.2f (%.2f ADR) over %d min from %.2f at %s" % (leg["size"], leg["size"] / adr, leg["mins"],
                                                                    leg["far"], bars[leg["t_far"]]["hm"]))
                  if leg else "n/a", "yes" if ck["b"] else "no", "yes" if ck["c"] else "no",
                  "yes" if ck["day"] else "no", ck["dread"], "yes" if ck["rv"] else "no", ck["va"],
                  ("%.0f" % ck["vb"]) if ck["vb"] is not None else "n/a",
                  "YES" if ck["V1"] else "no", "YES" if ck["V2"] else "no", "YES" if ck["V3"] else "no"))
    if not res["checks"]:
        print("      none")
    for v in VARS:
        hit = next((ck for ck in res["checks"] if ck[v]), None)
        print("   %s: %s" % (v, ("FLIP %s at %s (entry %s)" % ("UP" if hit["side"] > 0 else "DOWN",
                                                              bars[hit["i"]]["hm"], bars[hit["i"] + 1]["hm"]
                                                              if hit["i"] + 1 < len(bars) else "n/a"))
                             if hit else "no flip so far"))
        for t in res["trades"][v]:
            print("      %s %s entry %.2f stop %.3f shares %d -> %s %.2f (%s) $%+.2f" % (
                b99.hm(t["m"]), "long" if t["side"] > 0 else "short", t["entry"], t["stop"], t["qty"],
                b99.hm(t["xm"]), t["exit"], t["why"], t["pnl"]))
    d = res["dt"]
    if d.get("i11") is not None and "chg" in d:
        print("   DT at %s: call %s | close - open %+.2f (%+.3f ADR; need >= 0.35) | closes above VWAP %.0f%%, below"
              " %.0f%% of 10:00-11:00 bars (need >= 80%%)" % (
                  bars[d["i11"]]["hm"], "TREND " + d["call"] if d["call"] != "CHOP" else "CHOP", d["chg"],
                  d["chg_adr"], 100 * d["above"], 100 * d["below"]))
    else:
        print("   DT: no 11:00 bar yet")
    for t in res["trades"]["DT"]:
        print("      DT trade %s %s entry %.2f stop %.3f shares %d -> %s %.2f (%s) $%+.2f" % (
            b99.hm(t["m"]), "long" if t["side"] > 0 else "short", t["entry"], t["stop"], t["qty"], b99.hm(t["xm"]),
            t["exit"], t["why"], t["pnl"]))
    print()


# ---------------------------------------------------------------- main

def main():
    days = b99.b88.load()
    print("Batch 100: Watcher v2 (V1 big turn + VWAP hold, V2 + DAY read, V3 + relative volume) and DT day-type"
          " call at 11:00,")
    print("QQQ 1-minute SIP %s..%s, $100 risk, 1 cent a side + $0.0035/share. Rules committed before the run.\n" % (
        START, END))
    sys.stdout.flush()
    rows = {r: [] for r in RULES}
    flips = {v: [] for v in VARS}
    skips = {r: {} for r in RULES}
    calls, moves, calls_by_day = [], [], {}
    mism = {r: 0 for r in RULES}
    nconf = 0
    filt = {k: 0 for k in ("a", "b", "c", "day", "rv", "a&b", "a&c", "b&c", "V1", "V2", "V3")}
    ndays = {p[0]: 0 for p in PERIODS + (ALL,)}
    ranges = []
    at = b99.ATR()
    yr = None
    skipped_adr = 0
    for d in sorted(days):
        if d > END:
            break
        bars = days[d]
        for x in bars:
            x["hm"] = b99.hm(x["m"])
        B = b99.five_min(bars)
        atr_min = at.day(bars, B)
        if d < START or b99.b88.dix.is_early_close(d) or len(bars) < 385 or bars[-1]["m"] < FLAT:
            continue
        rng_d = max(x["h"] for x in bars) - min(x["l"] for x in bars)
        if len(ranges) < ADR_N:
            ranges.append(rng_d)
            skipped_adr += 1
            continue
        adr = sum(ranges[-ADR_N:]) / ADR_N
        ranges.append(rng_d)
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= FLAT)
        if d.year != yr:
            yr = d.year
            sys.stderr.write("year %d\n" % yr)
            sys.stderr.flush()
        for p in PERIODS + (ALL,):
            if b99.in_p(d, p):
                ndays[p[0]] += 1
        res = run_day(bars, i_end, atr_min, B, adr)
        nconf += len(res["checks"])
        for ck in res["checks"]:
            for key in ("a", "b", "c", "day", "rv", "V1", "V2", "V3"):
                filt[key] += 1 if ck[key] else 0
            filt["a&b"] += 1 if ck["a"] and ck["b"] else 0
            filt["a&c"] += 1 if ck["a"] and ck["c"] else 0
            filt["b&c"] += 1 if ck["b"] and ck["c"] else 0
        for r in RULES:
            for t in res["trades"][r]:
                rows[r].append((d, t))
                if not t.get("base_match", True):
                    mism[r] += 1
            for k, v in res["skips"][r].items():
                skips[r][k] = skips[r].get(k, 0) + v
        for v in VARS:
            flips[v] += [(d, x) for x in res["flips"][v]]
        calls.append((d, res["dt"]["call"]))
        calls_by_day[d] = res["dt"]["call"]
        if res["dtmove"]:
            moves.append((d, res["dtmove"]))
    atr_prev = list(at.trs)
    adr_today = (sum(ranges[-ADR_N:]) / ADR_N, max(d for d in calls_by_day))
    ext = [d for d in sorted(days) if END < d < TODAY and not b99.b88.dix.is_early_close(d)
           and len(days[d]) >= 385 and days[d][-1]["m"] >= FLAT]
    rr = list(ranges) + [max(x["h"] for x in days[d]) - min(x["l"] for x in days[d]) for d in ext]
    adr_alt = (sum(rr[-ADR_N:]) / ADR_N, ext[-1]) if ext else None
    del days
    rng = np.random.default_rng(SEED)
    print("%d eligible trade days (%d skipped while ADR20 had < 20 prior days); W0 CONFIRMED events with signal bar"
          " <= 15:00: %d" % (ndays[ALL[0]], skipped_adr, nconf))
    print("W0 CONFIRMED events passing each filter: " + "; ".join("%s %d (%.1f%%)" % (
        k, v, 100.0 * v / max(1, nconf)) for k, v in filt.items()))
    print("(V1..V3 counts above are events before the 1-a-day limit)")
    print("check: random-baseline engine reproduces each actual trade at its own entry minute (FAILED exits"
          " excluded): " + ", ".join("%s %d mismatches" % (r, mism[r]) for r in RULES))
    print()
    print("TRADE RULES ($ per trade after costs)\n")
    V = {}
    for r in RULES:
        V[r] = b99.print_rule(r, rows[r], skips[r], rng)
        sys.stdout.flush()
    print("FLIP TEST (move in the turn direction from the next-bar open)\n")
    F = {}
    for v in VARS:
        F[v] = print_flips("%s-flip %s" % (v, NAMES[v]), flips[v], ndays, rng)
    print("DT DAY TYPE\n")
    DT = print_dt(calls, moves, ndays)
    print_split(flips["V1"], rows["V1"], calls_by_day)
    sys.stdout.flush()
    replay_today(atr_prev, adr_today, adr_alt)
    print("SUMMARY (pre-registered pass tests)")
    for r in RULES:
        out, ok = V[r]
        a = out[ALL[0]]
        print("%-3s %s | full n %d avg $%+.2f t %+.2f | %s | w/o best10 $%+.0f | random avg $%+.2f p %.3f | %s" % (
            r, NAMES[r], a["s"]["n"], a["s"]["avg"], a["s"]["t"],
            " ".join("%s avg $%+.2f (n %d)" % (p[0].split(" ")[0], out[p[0]]["s"]["avg"], out[p[0]]["s"]["n"])
                     for p in PERIODS), a["rest"]["total"], a["bmean"], a["bp"], "PASS" if ok else "FAIL"))
    for v in VARS:
        res, ok = F[v]
        a = res[ALL[0]]
        print("%s-flip flips %d | to 15:55 avg %s | failed %.1f%% | %.3f a day | median delay %.0f min | done %s |"
              " random p %.3f | %s" % (
                  v, a["n"] if a else 0,
                  " ".join("%s %+.3f%%" % (p[0].split(" ")[0], res[p[0]]["close"]) if res[p[0]] else "n/a"
                           for p in PERIODS), a["fail"] if a else 0, a["tpd"] if a else 0,
                  a["delay"] if a else 0, ("%.0f%%" % a["done"]) if a and a["done"] is not None else "n/a",
                  a["bp"] if a else 1, "PASS" if ok else "FAIL"))
    res, ok = DT
    print("DT call move | %s | full n %d t %+.2f | %s" % (
        " ".join("%s %+.3f%%" % (p[0].split(" ")[0], res[p[0]]["avg"]) for p in PERIODS), res[ALL[0]]["n"],
        res[ALL[0]]["t"], "PASS" if ok else "FAIL"))


if __name__ == "__main__":
    main()
