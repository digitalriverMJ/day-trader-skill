"""Batch 102: Watcher v3 (big turn armed, flip on the VWAP reclaim). Research only: no orders, no broker calls
(free market-data reads only), nothing here changes trader-desk/, a card, a trigger or a running line.
Jose asked to keep dialling the Watcher in. Batch 100 (research/run_batch100.py) found that on a big-leg turn
the price is almost never on the new side of VWAP at the CONFIRMED bar, so a VWAP hold checked only at that bar
almost never fires, while the reclaim often comes later the same day. Batch 100's FAILED exit could never fire
(the intrabar stop always comes first), so it is dropped. This batch arms the big turn and waits for the reclaim.
THESE RULES, PARAMETERS, PERIODS, COSTS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

DATA, PERIODS, COSTS, TRADE MECHANICS, ADR20: exactly as batch 100 / batch 99 (functions imported from
run_batch100 and run_batch99). QQQ 1-minute SIP, regular session, 2016-01-04 .. 2026-12-02; trade days: not a
1:00 p.m. early close, >= 385 bars, a bar at or after 15:55. Periods: development 2016-01-04..2021-12-31, check
2022-01-01..2023-12-31, hold-out 2024-01-01..2026-12-02 (all run once, in the same run). No look-ahead: a
signal at 1-minute bar j uses bars 0..j only; entry at the OPEN of bar j + 1. Flat at the OPEN of the 15:55 bar.
$100 risk: shares = floor(100 / |entry - stop|); no trade when the entry is at or beyond the stop or
|entry - stop| < $0.05. Intrabar stop as batch 99. Costs per trade: 0.02 x shares + 2 x max(0.35, 0.0035 x
shares). ADR20 = mean session range of the previous 20 trade days; a day without 20 prior trade days is skipped.

ARM. A W0 CONFIRMED event (run_batch99.watcher_events, read() imported unchanged, once per (direction,
  extreme_time)) at bar i, side s, extreme X at bar k, ARMS a turn if batch 100's (a) and (b) hold at bar i
  (run_batch100.check_event): (a) minute of bar i is 10:30..15:00; (b) the old leg (UP: highest high of bars
  0..k-1, at the LATEST bar holding it, down to X; DOWN mirror) is >= 0.6 x ADR20 and lasts >= 60 minutes.
CANCEL. An armed turn is cancelled at the first later bar that breaks its extreme (UP: a 1-minute low strictly
  below X; DOWN: a high strictly above X). A later CONFIRMED event for a new extreme can arm again.
FLIP (B102 flip). Walking bars j = the arming bar .. the last bar with minute <= 15:00: at each bar, cancels are
  applied first, then each live armed turn (UP before DOWN) is checked for the VWAP hold at bar j: the close of
  bar j and the closes of the last TWO completed 5-minute bars (buckets (minute - 570) // 5, completed when the
  bucket end <= minute(j) + 1) all strictly on the new side of session VWAP (above for UP, below for DOWN; bar j
  uses the VWAP through bar j, each 5-minute close the VWAP through its bucket's last 1-minute bar). The arming
  bar itself is checked too. The FIRST such bar of the day is the flip (at most 1 flip per day, batch 100's (d));
  nothing after it that day.
TRADE at the flip: side s, entry = open of bar j + 1, intrabar stop = read()'s stop idea as read() reports it
  when called on bars 0..j for side s at the flip bar (the current stop idea of the same extreme). If the
  stop check fails there is no trade that day (the flip still counts for the flip test).
  B102A exit: the intrabar stop or the 15:55 open. No target.
  B102B exit: as A plus a VWAP exit: a completed 5-minute close strictly back across session VWAP (below it for a
    long, above for a short; VWAP through that bucket's last 1-minute bar), for buckets whose last bar is at or
    after the entry bar, exits at the next 1-minute open, checked after the intrabar stop on each bar.

FLIP TEST for B102 flip: as batch 100 (run_batch99.turn_stats; move in the turn direction from the open of bar
  j + 1 to the 15:55 open, +30, +60 min, in %, ATR and ADR20; failed share = the armed extreme broken later
  that session; median delay = entry minute - extreme minute; share of the extreme-to-15:55 move done; turns per
  day = flips / eligible days; random-time comparison 10:00..15:30).
RANDOM-TIME BASELINE for B102A and B102B: batch 99's Baseline unchanged (same day, side, stop distance, shares;
  entry minute uniform 10:00..15:30; exit at that stop intrabar or the 15:55 open). For B102B the VWAP exit is
  not simulated in the baseline (an approximation, as batch 99's W2). 1,000 draws, seed 102.
PASS TESTS (pre-registered, as batch 100). B102A and B102B pass only if ALL hold: avg $ > 0 in all 3 periods;
  full-sample t >= 2; full-sample total > 0 without the best 10 days; beats random with p < 0.05. B102 flip
  passes only if ALL hold: mean move to 15:55 > 0 in all 3 periods; failed share < 40% (full sample); <= 1.0
  turns a day (full sample). Tests counted: B102A, B102B, B102 flip = 3.

INFORMATION ONLY (no pass test). DT-split: flips and both trade rules split by batch 100's 11:00 DT call
  (CHOP, trend day with the flip, trend day against the flip; plus the subset of flips at or after 11:01).
  DT2: batch 100's DT day-type call made at the close of the 12:00 bar instead of 11:00: TREND UP if (close -
  open of the day) >= 0.35 x ADR20 and the close was strictly above VWAP on >= 80% of the 1-minute bars with
  minute 11:00..12:00 (the hour ending at the call, as 10:00..11:00 for the 11:00 call); TREND DOWN mirror;
  else CHOP. Reported: how often each call happens and the move in the called direction from the 12:01 open to
  the 15:55 open (%, ADR20, t), per period and year; also DT2 traded exactly like batch 100's DT trade (entry
  12:01 open, stop at the session low / high through the 12:00 bar, out 15:55) with the usual table, info only.
  14 Dec 2026 replay: QQQ IEX 1-minute bars from Alpaca saved before the run ($B102_TODAY, default
  scratchpad/b102/qqq_iex_1m_1214.json); only bars closed by the file time; an open trade is marked at the last
  close; ADR20 = last 20 trade days of the research data up to 2026-12-02.
Usage: python3 -I research/run_batch102.py > trader/research/batch102_out.txt
"""
import datetime as dt
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch100 as r100  # noqa: E402

b99 = r100.b99
START, END, PERIODS, ALL = b99.START, b99.END, b99.PERIODS, b99.ALL
FLAT, ADR_N, SIG_LAST = b99.FLAT, r100.ADR_N, r100.SIG_LAST
DT2_MIN, DT2_FROM, DT2_ENTRY = 720, 660, 721
SEED = 102
TODAY = b99.TODAY
TODAY_FILE = os.environ.get("B102_TODAY", os.path.join(b99.SCRATCH, "b102", "qqq_iex_1m_1214.json"))
RULES = ("B102A", "B102B")
NAMES = {"B102A": "armed big turn, flip on the VWAP reclaim, out at the stop or 15:55",
         "B102B": "B102A + exit on a 5-minute close back across VWAP",
         "DT2": "DT call at 12:00 traded (12:01 open, stop at the session extreme, out 15:55), information only"}
b99.RULE_NAMES.update(NAMES)


# ---------------------------------------------------------------- per day

def vwap_hold(bars, B, vw, j, side):
    f5 = r100.completed_fives(bars, B, j)[-2:]
    return (len(f5) == 2 and side * (bars[j]["c"] - vw[j]) > 0
            and all(side * (B[q]["c"] - vw[B[q]["last"]]) > 0 for q in f5))


def find_flip(bars, B, vw, adr, last_i):
    """Arms, cancels and the day's flip. Returns (flip or None, arm log)."""
    idx_of = {x["hm"]: q for q, x in enumerate(bars)}
    ev = b99.watcher_events(bars, last_i)
    conf = sorted([(i, side, r) for i, side, flag, r in ev if flag == "confirmed"], key=lambda z: (z[0], -z[1]))
    arms_at, log = {}, []
    for i, side, r in conf:
        ck = r100.check_event(bars, B, vw, i, side, r, adr, idx_of)
        rec = {"i": i, "side": side, "r": r, "ck": ck, "armed": ck["a"] and ck["b"], "end": None, "end_i": None}
        log.append(rec)
        if rec["armed"]:
            arms_at.setdefault(i, []).append(rec)
    if not arms_at:
        return None, log
    live = []
    for j in range(min(arms_at), last_i + 1):
        x = bars[j]
        for a in list(live):
            X = a["r"]["extreme"]
            if (x["l"] < X) if a["side"] > 0 else (x["h"] > X):
                a["end"], a["end_i"] = "cancelled (extreme broken)", j
                live.remove(a)
        live.extend(arms_at.get(j, []))
        live.sort(key=lambda a: -a["side"])
        for a in live:
            if vwap_hold(bars, B, vw, j, a["side"]):
                a["end"], a["end_i"] = "FLIP", j
                rr = b99.tt.read(bars[:j + 1], a["side"])
                stop = rr["stop_idea"] if rr else a["r"]["stop_idea"]
                return {"j": j, "side": a["side"], "arm": a, "stop": stop, "read": rr,
                        "extreme": a["r"]["extreme"], "k": a["ck"]["k"]}, log
    return None, log


def walk_b(bars, e, i_end, side, stop, B, lastmap, vw):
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
        if q is not None and side * (B[q]["c"] - vw[B[q]["last"]]) < 0:
            if j + 1 < len(bars):
                return bars[j + 1]["o"], j + 1, "vwap"
            return x["c"], j, "vwap"
    if i_end < len(bars):
        return bars[i_end]["o"], i_end, "15:55"
    return bars[-1]["c"], len(bars) - 1, "open (marked at last close)"


def dt2_call(bars, vw, adr):
    i12 = None
    for q, x in enumerate(bars):
        if x["m"] <= DT2_MIN:
            i12 = q
    if i12 is None:
        return {"call": "CHOP", "i12": None}
    win = [q for q in range(i12 + 1) if bars[q]["m"] >= DT2_FROM]
    if not win:
        return {"call": "CHOP", "i12": i12}
    o, c = bars[0]["o"], bars[i12]["c"]
    above = sum(1 for q in win if bars[q]["c"] > vw[q]) / float(len(win))
    below = sum(1 for q in win if bars[q]["c"] < vw[q]) / float(len(win))
    call = "CHOP"
    if c - o >= r100.DT_MOVE * adr and above >= r100.DT_VW_SHARE:
        call = "UP"
    elif o - c >= r100.DT_MOVE * adr and below >= r100.DT_VW_SHARE:
        call = "DOWN"
    return {"call": call, "i12": i12, "chg": c - o, "chg_adr": (c - o) / adr, "above": above, "below": below,
            "lo": min(x["l"] for x in bars[:i12 + 1]), "hi": max(x["h"] for x in bars[:i12 + 1])}


def run_day(bars, i_end, atr_min, B, adr, with_base=True):
    out = {"trades": {r: [] for r in RULES + ("DT2",)}, "flip": None, "flips": [], "log": [],
           "skips": {r: {} for r in RULES + ("DT2",)}, "dt": None, "dt2": None, "dt2move": None}
    vw = b99.vwap_list(bars)
    last_i = -1
    for q in range(len(bars) - 1):
        if bars[q]["m"] <= SIG_LAST:
            last_i = q
    full = i_end < len(bars)
    lastmap = {b["last"]: q for q, b in enumerate(B)}
    fl, log = find_flip(bars, B, vw, adr, last_i) if last_i >= 0 else (None, [])
    out["flip"], out["log"] = fl, log
    if fl:
        j, side, stop = fl["j"], fl["side"], fl["stop"]
        e = j + 1
        info = {"arm_m": bars[fl["arm"]["i"]]["m"], "flip_m": bars[j]["m"]}
        ta = r100.make_trade(bars, e, i_end, side, stop, out["skips"]["B102A"], info,
                             lambda entry, qty: b99.walk(bars, e, i_end, side, entry, stop, qty))
        tb = r100.make_trade(bars, e, i_end, side, stop, out["skips"]["B102B"], info,
                             lambda entry, qty: walk_b(bars, e, i_end, side, stop, B, lastmap, vw))
        if ta:
            out["trades"]["B102A"].append(ta)
        if tb:
            out["trades"]["B102B"].append(tb)
        if full:
            rec = b99.turn_stats(bars, i_end, j, side, fl["extreme"], bars[fl["k"]]["m"], atr_min[j])
            rec["close_adr"] = side * (bars[i_end]["o"] - bars[e]["o"]) / adr
            rec["m"] = bars[j]["m"]
            out["flips"].append(rec)
    out["dt"] = r100.dt_call(bars, vw, adr)
    d2 = dt2_call(bars, vw, adr)
    out["dt2"] = d2
    if d2["call"] != "CHOP":
        side = 1 if d2["call"] == "UP" else -1
        e = next((q for q, x in enumerate(bars) if x["m"] >= DT2_ENTRY), None)
        if e is not None and e < i_end:
            if full:
                P, C = bars[e]["o"], bars[i_end]["o"]
                out["dt2move"] = {"side": side, "pct": side * (C - P) / P * 100.0, "adr": side * (C - P) / adr}
            stop = d2["lo"] if side > 0 else d2["hi"]
            t = r100.make_trade(bars, e, i_end, side, stop, out["skips"]["DT2"], d2,
                                lambda entry, qty: b99.walk(bars, e, i_end, side, entry, stop, qty))
            if t:
                out["trades"]["DT2"].append(t)
    if with_base and full and (any(out["trades"][r] for r in out["trades"]) or out["flips"]):
        bl = b99.Baseline(bars, i_end)
        for rule in out["trades"]:
            for t in out["trades"][rule]:
                vals = bl.pnl(t["side"], t["dist"])
                t["base"] = vals.astype(np.float32)
                k = np.searchsorted(bl.E, t["e"])
                t["base_match"] = t["why"] == "vwap" or (k < len(bl.E) and bl.E[k] == t["e"]
                                                         and abs(float(vals[k]) - t["pnl"]) < 0.01)
        for rec in out["flips"]:
            rec["base"] = bl.move(rec["side"]).astype(np.float32)
    return out


# ---------------------------------------------------------------- reporting

def print_dt2(calls, moves):
    print("== DT2 day-type call at 12:00 (information only): how often")
    for p in PERIODS + (ALL,):
        sel = [c for d, c in calls if b99.in_p(d, p)]
        n = len(sel)
        cu = sum(1 for c in sel if c == "UP")
        cd = sum(1 for c in sel if c == "DOWN")
        print("   %-16s days %4d | TREND UP %4d (%.1f%%) | TREND DOWN %4d (%.1f%%) | CHOP %4d (%.1f%%)" % (
            p[0], n, cu, 100.0 * cu / max(1, n), cd, 100.0 * cd / max(1, n), n - cu - cd,
            100.0 * (n - cu - cd) / max(1, n)))
    print("== DT2 move in the called direction, 12:01 open to 15:55 open (information only)")
    for p in PERIODS + (ALL,):
        sel = [m for d, m in moves if b99.in_p(d, p)]
        s = b99.stats([m["pct"] for m in sel])
        sa = b99.stats([m["adr"] for m in sel])
        su = b99.stats([m["pct"] for m in sel if m["side"] > 0])
        sd = b99.stats([m["pct"] for m in sel if m["side"] < 0])
        print("   %-16s calls %4d | avg %+.3f%% (t %+.2f, positive %.0f%%) median %+.3f%% | avg %+.3f ADR (t %+.2f)"
              " | UP calls n %d avg %+.3f%% (t %+.2f) | DOWN calls n %d avg %+.3f%% (t %+.2f)" % (
                  p[0], s["n"], s["avg"], s["t"], s["win"],
                  st.median([m["pct"] for m in sel]) if sel else 0.0, sa["avg"], sa["t"], su["n"], su["avg"],
                  su["t"], sd["n"], sd["avg"], sd["t"]))
    for y in range(2016, 2027):
        sel = [m for d, m in moves if d.year == y]
        s = b99.stats([m["pct"] for m in sel])
        print("     %d calls %4d avg %+.3f%% positive %.0f%%" % (y, s["n"], s["avg"], s["win"]))
    print()


def print_split(flips, trades, calls_by_day):
    print("== B102 flips split by the day's 11:00 DT call (information only)")

    def grp(d, side):
        c = calls_by_day.get(d, "CHOP")
        if c == "CHOP":
            return "CHOP day"
        return "trend day, WITH the call" if (c == "UP") == (side > 0) else "trend day, AGAINST the call"
    groups = ("CHOP day", "trend day, WITH the call", "trend day, AGAINST the call")
    for subset, cond in (("all flips", lambda m: True), ("flips at or after 11:01", lambda m: m >= 661)):
        print("   %s" % subset)
        for g in groups:
            sel = [r for d, r in flips if cond(r["m"]) and grp(d, r["side"]) == g]
            if not sel:
                print("      %-30s none" % g)
                continue
            s = b99.stats([r["close_pct"] for r in sel])
            print("      %-30s flips %4d | to 15:55 avg %+.3f%% (t %+.2f) | failed %.1f%%" % (
                g, len(sel), s["avg"], s["t"], 100.0 * sum(1 for r in sel if r["failed"]) / len(sel)))
    for rule in RULES:
        for g in groups:
            s = b99.stats([t["pnl"] for d, t in trades[rule] if grp(d, t["side"]) == g])
            print("   %s trades, %-30s n %4d avg $%+7.2f t %+5.2f" % (rule, g, s["n"], s["avg"], s["t"]))
    print()


def replay_today(atr_prev, adr_today):
    b99.TODAY_FILE = TODAY_FILE
    print("REPLAY 14 Dec 2026 (Alpaca IEX 1-minute QQQ, %s)" % TODAY_FILE)
    bars, asof = b99.load_today()
    if not bars:
        print("   no bars for 14 Dec 2026\n")
        return
    print("   %d regular-session bars closed by the file time %s New York (%s..%s)" % (
        len(bars), dt.datetime.fromtimestamp(asof, b99.NY).strftime("%H:%M:%S"), bars[0]["hm"], bars[-1]["hm"]))
    adr = adr_today[0]
    print("   ADR20 used: %.3f = mean range of the last 20 trade days of the research data up to %s" % adr_today)
    B = b99.five_min(bars)
    at = b99.ATR()
    if atr_prev is not None:
        at.trs = list(atr_prev)
    atr_min = at.day(bars, B)
    i_end = next((q for q, x in enumerate(bars) if x["m"] >= FLAT), len(bars))
    res = run_day(bars, i_end, atr_min, B, adr, with_base=False)
    print("   W0 CONFIRMED events and arming:")
    for a in res["log"]:
        ck, leg = a["ck"], a["ck"]["leg"]
        print("      %s %-4s extreme %.2f at %s | (a) %s | (b) leg %s %s | %s%s" % (
            bars[a["i"]]["hm"], "UP" if a["side"] > 0 else "DOWN", a["r"]["extreme"], a["r"]["extreme_time"],
            "yes" if ck["a"] else "no",
            ("%.2f (%.2f ADR) over %d min" % (leg["size"], leg["size"] / adr, leg["mins"])) if leg else "n/a",
            "yes" if ck["b"] else "no", "ARMED" if a["armed"] else "not armed",
            (" -> %s at %s" % (a["end"], bars[a["end_i"]]["hm"])) if a["end"] else
            (" -> still armed, no VWAP hold yet" if a["armed"] else "")))
    if not res["log"]:
        print("      none")
    vw = b99.vwap_list(bars)
    print("   last close %.2f vs VWAP %.2f at %s" % (bars[-1]["c"], vw[-1], bars[-1]["hm"]))
    fl = res["flip"]
    if fl:
        print("   B102 FLIP %s at %s (entry %s), stop idea %.3f" % (
            "UP" if fl["side"] > 0 else "DOWN", bars[fl["j"]]["hm"],
            bars[fl["j"] + 1]["hm"] if fl["j"] + 1 < len(bars) else "n/a", fl["stop"]))
    else:
        print("   B102: no flip so far")
    for rule in RULES + ("DT2",):
        for t in res["trades"][rule]:
            print("      %s %s %s entry %.2f stop %.3f shares %d -> %s %.2f (%s) $%+.2f" % (
                rule, b99.hm(t["m"]), "long" if t["side"] > 0 else "short", t["entry"], t["stop"], t["qty"],
                b99.hm(t["xm"]), t["exit"], t["why"], t["pnl"]))
    for tag, d, ik in (("DT (11:00)", res["dt"], "i11"), ("DT2 (12:00)", res["dt2"], "i12")):
        if d.get(ik) is not None and "chg" in d:
            print("   %s at %s: %s | close - open %+.2f (%+.3f ADR; need >= 0.35) | closes above VWAP %.0f%%, below"
                  " %.0f%% (need >= 80%%)" % (tag, bars[d[ik]]["hm"],
                                              "TREND " + d["call"] if d["call"] != "CHOP" else "CHOP",
                                              d["chg"], d["chg_adr"], 100 * d["above"], 100 * d["below"]))
        else:
            print("   %s: not available yet" % tag)
    print()


# ---------------------------------------------------------------- main

def main():
    days = b99.b88.load()
    print("Batch 102: Watcher v3 (big turn armed, flip on the VWAP reclaim; A out at 15:55, B + VWAP exit), DT2"
          " information,")
    print("QQQ 1-minute SIP %s..%s, $100 risk, 1 cent a side + $0.0035/share. Rules committed before the run.\n" % (
        START, END))
    sys.stdout.flush()
    rows = {r: [] for r in RULES + ("DT2",)}
    skips = {r: {} for r in RULES + ("DT2",)}
    flips, calls2, moves2, calls_by_day = [], [], [], {}
    mism = {r: 0 for r in RULES + ("DT2",)}
    ndays = {p[0]: 0 for p in PERIODS + (ALL,)}
    narm = ncancel = nconf = 0
    ranges = []
    at = b99.ATR()
    yr = None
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
        rg = max(x["h"] for x in bars) - min(x["l"] for x in bars)
        if len(ranges) < ADR_N:
            ranges.append(rg)
            continue
        adr = sum(ranges[-ADR_N:]) / ADR_N
        ranges.append(rg)
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= FLAT)
        if d.year != yr:
            yr = d.year
            sys.stderr.write("year %d\n" % yr)
            sys.stderr.flush()
        for p in PERIODS + (ALL,):
            if b99.in_p(d, p):
                ndays[p[0]] += 1
        res = run_day(bars, i_end, atr_min, B, adr)
        nconf += len(res["log"])
        narm += sum(1 for a in res["log"] if a["armed"])
        ncancel += sum(1 for a in res["log"] if a["end"] and a["end"].startswith("cancelled"))
        for r in rows:
            for t in res["trades"][r]:
                rows[r].append((d, t))
                if not t.get("base_match", True):
                    mism[r] += 1
            for k, v in res["skips"][r].items():
                skips[r][k] = skips[r].get(k, 0) + v
        flips += [(d, x) for x in res["flips"]]
        calls_by_day[d] = res["dt"]["call"]
        calls2.append((d, res["dt2"]["call"]))
        if res["dt2move"]:
            moves2.append((d, res["dt2move"]))
    atr_prev = list(at.trs)
    adr_today = (sum(ranges[-ADR_N:]) / ADR_N, max(calls_by_day))
    del days
    rng = np.random.default_rng(SEED)
    print("%d eligible trade days; W0 CONFIRMED events (signal bar <= 15:00) %d; armed (a and b) %d; arms cancelled"
          " by a broken extreme before a flip %d; flip days %d" % (ndays[ALL[0]], nconf, narm, ncancel, len(flips)))
    print("check: random-baseline engine reproduces each actual trade at its own entry minute (VWAP exits"
          " excluded): " + ", ".join("%s %d mismatches" % (r, mism[r]) for r in rows))
    print()
    print("TRADE RULES ($ per trade after costs)\n")
    V = {}
    for r in RULES:
        V[r] = b99.print_rule(r, rows[r], skips[r], rng)
        sys.stdout.flush()
    print("FLIP TEST (move in the turn direction from the next-bar open)\n")
    F = r100.print_flips("B102 flip: armed big turn, first VWAP hold by 15:00, 1 a day", flips, ndays, rng)
    print_split(flips, rows, calls_by_day)
    print("INFORMATION ONLY: DT2\n")
    print_dt2(calls2, moves2)
    b99.print_rule("DT2", rows["DT2"], skips["DT2"], rng)
    sys.stdout.flush()
    replay_today(atr_prev, adr_today)
    print("SUMMARY (pre-registered pass tests)")
    for r in RULES:
        out, ok = V[r]
        a = out[ALL[0]]
        print("%-5s %s | full n %d avg $%+.2f t %+.2f | %s | w/o best10 $%+.0f | random avg $%+.2f p %.3f | %s" % (
            r, NAMES[r], a["s"]["n"], a["s"]["avg"], a["s"]["t"],
            " ".join("%s avg $%+.2f (n %d)" % (p[0].split(" ")[0], out[p[0]]["s"]["avg"], out[p[0]]["s"]["n"])
                     for p in PERIODS), a["rest"]["total"], a["bmean"], a["bp"], "PASS" if ok else "FAIL"))
    res, ok = F
    a = res[ALL[0]]
    print("B102 flip: flips %d | to 15:55 avg %s | failed %.1f%% | %.3f a day | median delay %.0f min | done %s |"
          " random p %.3f | %s" % (
              a["n"] if a else 0,
              " ".join("%s %+.3f%%" % (p[0].split(" ")[0], res[p[0]]["close"]) if res[p[0]] else "n/a"
                       for p in PERIODS), a["fail"] if a else 0, a["tpd"] if a else 0, a["delay"] if a else 0,
              ("%.0f%%" % a["done"]) if a and a["done"] is not None else "n/a", a["bp"] if a else 1,
              "PASS" if ok else "FAIL"))


if __name__ == "__main__":
    main()
