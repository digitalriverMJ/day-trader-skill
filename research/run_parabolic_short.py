"""Parabolic top short back to VWAP (Jose, Fri 18 Dec 2026 ~12:00 ET: "test the parabolic top short"; window 4
"Shorts JM", the short-side lab, second candidate of the day). Family `parabolic-short`.

Rule source (Judgment, QQQ translation of Reported practitioner rules): research_notes/Intraday short strategies/
notes.md, section 5 "Parabolic / top-reversal short back to VWAP": 10:00-15:00 only; QQQ >= k x ATR(14, daily)
above VWAP after at least N consecutive higher-high 1-minute bars and a bar volume >= 3x its time-of-day average;
short on the first 1-minute close below the prior bar's low after a lower high; stop one cent above the high of day;
target VWAP; out at the flat; k and N fixed on dev only.
Related tests, not repeated here: batch 3 K2 (VWAP stretch fade at 0.5 ADR, one a day, fixed 0.25 ADR stop), S19-3
(stretch from yesterday's close), P4-5 (long mirror, capitulation buy), batch 44 (sharp first hours continue),
batch 63 S21-3 (5-minute VWAP rejection short, FAIL), batch 65 S23-1..S23-5 (short family), finding F5 (candle
fades), F21-F29 (candle exhaustion, today). What is new: the climax gate (N straight higher highs, stretch in daily
ATR units, a 3x time-of-day volume bar), the lower-high break trigger and the stop at the high of day.

Research only, shadow: no orders, no broker or Alpaca calls, no change to any card, window, runner or scheduled
task. Windows 1, 2 and 3 stay FROZEN. A PASS is only a candidate for a draft card for window 4 (Major first, shadow).

Reused, not edited: research/run_candle_exhaust.py (its setup: the QQQ 1-minute SIP loader through run_batch88 with
the 1-minute volume, the 2,664 trade days 2016-04-01..2026-12-10 of the batch 149 engine, the 2- and 5-minute candles
aligned to 09:30; its TREND / CHOP labels and its desk-level check) and through it research/run_chop_cards.py (the
minute-by-minute simulator, stop first, 1 cent slippage + $0.0035 commission a share a side judged, 2 cents
information, $100 risk sizing capped at floor(200,000 / entry), one trade at a time, flat 15:54 or 5 minutes before
an early close, the vector re-score, the random-entry control drawn at or after the real fill minute only, ATR14 =
mean true range of the 14 sessions before the day) and research/run_desk_chop_exit.py (t, 20-day block bootstrap t,
the periods dev 2016-04-01..2021-12-31, check 2022-2023, hold 2024-01-01..2026-12-10).

Definitions (bars of TF minutes: TF 1 = the 1-minute bars; TF 2 and 5 = the candle study's candles):
  VWAP: session VWAP from 09:30, (high + low + close) / 3 weighted by volume, through each 1-minute bar
  (trader-desk/desk_index.vwap_line); a candle's VWAP = the VWAP through its last 1-minute bar.
  Higher-high run at bar j: the number of bars in a row, ending at j, each with a high above the bar before it
  (same session). "At least N consecutive higher-high bars" = run >= N.
  Top: bar j with run >= 3 whose high is a new high of day (above every earlier bar of the session). X = its high.
  Stretch at the top: (X - VWAP at j) / ATR14. Volume test: the largest ratio, over the run's bars, of the bar's
  volume to its time-of-day average (mean volume of the same slot over the 20 previous sessions, missing slots
  skipped); VOL = that ratio >= 3.
  Armed: a top with run >= N, stretch >= k and (VOL if the volume rule is kept). A later bar above X cancels it.
  Trigger: after the top, once some bar has a high below X (a lower high; the trigger bar itself may be it) and no
  bar went above X, the first bar that closes below the prior bar's low -> short at the next 1-minute open. One
  trigger per top. Fill minute 10:00..15:00 and before the flat (the candle study's window).
  Stop: X + 0.01 (the high of day, unchanged since no bar went above X). No trade if the fill is at or above it.
  Exits: VWAP = a target at the VWAP through the trigger bar, fixed for the trade (as batch 3 K2); no trade if the
  fill is at or below it. 1R / 1.5R = 1 or 1.5 x (stop - fill) below the fill. Otherwise flat at 15:54.
  F4 (batch 95, the desk's opening direction): UP when the close of the 09:59 bar (the last bar before 10:00) is
  above yesterday's last regular-session close; a short is dropped on an UP day. Known at 10:00, before any fill.

Modes:
  PS_DESCRIBE=1  Step A: dev days only (2016-04-01..2021-12-31). Stretch frequency per year, armed tops and
                 triggers per year, race odds after the trigger (VWAP touch vs new high of day). No $.
  PS_SELECT=1    Step A selection on dev only, by the rule in select() (written before it ran).
  PS_SMOKE=1     counts only (trades per period), no $.
  (none)         the pre-registered scoring run (prereg trader/research/parabolic_short/prereg.md, outside git;
                 its sha256 is PREREG_SHA256 below).

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_parabolic_short.py > trader/research/parabolic_short/out.txt
"""
import csv
import datetime as dt
import hashlib
import json
import os
import sys
import warnings
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_candle_exhaust as ce  # noqa: E402

cc = ce.cc
dce = cc.dce
REPO = os.path.dirname(HERE)
OUTDIR = os.path.join(REPO, "trader", "research", "parabolic_short")
PREREG = os.path.join(OUTDIR, "prereg.md")
LABELS_CSV = ce.LABELS_CSV
SEED = 20261218
DEV_END = dt.date(2021, 12, 31)
HOLD = ce.HOLD
W0, W1E = cc.W0, cc.W1E
TFS, KS, NS, EXITS = (1, 2, 5), (0.25, 0.4, 0.6), (3, 5, 8), ("VWAP", "1R", "1.5R")
MIN_RUN, VOL_MULT, TOD_N = 3, 3.0, 20
SEL_MIN_N = 40

# ---------------------------------------------------------------- frozen from Step A (dev only), see the prereg
# Picked by select() on dev only (rule in select()'s docstring and trader/research/parabolic_short/stepA_plan.md,
# written before Step A ran): the highest dev t of daily $ among grid points with >= SEL_MIN_N dev trades. Frozen
# before any check or hold day was scored. The volume rule is kept because the pick has it (the same point without it
# ranks lower on dev).
TF = 2           # 2-minute candles
K = 0.6          # stretch: top >= VWAP + 0.6 x ATR14
NRUN = 3         # at least 3 candles in a row with a higher high
VOLRULE = True   # True = keep the 3x time-of-day volume bar, False = drop it
EXIT = "VWAP"    # target at the VWAP through the trigger candle, fixed
PREREG_SHA256 = "9372aa09804ffddaa762f34583409babfb5d749fda46096db63eb623164911fd"
TRIALS = ("PARA-ALL", "PARA-NOTF4UP")

VW = {}      # d -> VWAP through each 1-minute bar
TOD = {}     # (tf, d) -> time-of-day average volume per slot
F4UP = {}    # d -> True when the 09:59 close is above yesterday's close


# ---------------------------------------------------------------- data

def vwap_arr(x):
    tp = (x["h"] + x["l"] + x["c"]) / 3.0
    v = x["v"]
    cv = np.cumsum(v)
    cpv = np.cumsum(tp * v)
    out = np.where(cv > 0, cpv / np.where(cv > 0, cv, 1.0), x["c"])
    return out


def bars_tf(d, tf):
    if tf == 1:
        x = cc.X[d]
        return [{"a": j, "b": j, "o": x["o"][j], "h": x["h"][j], "l": x["l"][j], "c": x["c"][j], "v": x["v"][j]}
                for j in range(x["n"])]
    return ce.CAND[tf][d]


def slot(x, c, tf):
    return int((x["m"][c["a"]] - 570) // tf)


def setup():
    ce.setup()
    for d in cc.SESS:
        VW[d] = vwap_arr(cc.X[d])
    for tf in TFS:
        ns = 390 // tf + 1
        mat = np.full((len(cc.SESS), ns), np.nan)
        for i, d in enumerate(cc.SESS):
            x = cc.X[d]
            for c in bars_tf(d, tf):
                s = slot(x, c, tf)
                if 0 <= s < ns:
                    mat[i, s] = c["v"]
        for i, d in enumerate(cc.SESS):
            if i >= TOD_N:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")  # an all-missing slot gives NaN: no average, no volume test
                    TOD[(tf, d)] = np.nanmean(mat[i - TOD_N:i], axis=0)
    for i, d in enumerate(cc.SESS):
        if i == 0:
            continue
        x = cc.X[d]
        pc = cc.X[cc.SESS[i - 1]]["c"][-1]
        k = np.nonzero(x["m"] <= 599)[0]
        F4UP[d] = bool(len(k) and x["c"][k[-1]] > pc)


# ---------------------------------------------------------------- tops and triggers

def candidates(x, vw, tod, atr, C, tf):
    """Every top (run >= MIN_RUN, new high of day) of one session with its stretch, volume ratio and trigger.
    Pure function of the bars given (used for history and for the live sanity check)."""
    out = []
    hod = -np.inf
    run = 0
    for j, c in enumerate(C):
        prev_hod = hod
        run = run + 1 if (j > 0 and c["h"] > C[j - 1]["h"]) else 0
        hod = max(hod, c["h"])
        if run < MIN_RUN or not c["h"] > prev_hod:
            continue
        X = c["h"]
        stretch = (X - vw[c["b"]]) / atr
        vr = 0.0
        for i in range(j - run + 1, j + 1):
            s = slot(x, C[i], tf)
            a = tod[s] if (tod is not None and 0 <= s < len(tod)) else np.nan
            if a == a and a > 0:
                vr = max(vr, C[i]["v"] / a)
        lh = False
        trig = None
        for i in range(j + 1, len(C)):
            if C[i]["h"] > X:
                break
            if C[i]["h"] < X:
                lh = True
            if lh and C[i]["c"] < C[i - 1]["l"]:
                trig = i
                break
        ev = {"j": j, "run": run, "X": X, "stretch": stretch, "vr": vr, "top_m": int(x["m"][c["b"]]), "trig": trig}
        if trig is not None:
            ev["jf"] = C[trig]["b"] + 1
            ev["vw_sig"] = float(vw[C[trig]["b"]])
            ev["trig_m"] = int(x["m"][C[trig]["b"]])
        out.append(ev)
    return out


EVC = {}


def events(d, tf):
    key = (d, tf)
    if key not in EVC:
        EVC[key] = candidates(cc.X[d], VW[d], TOD.get((tf, d)), cc.X[d]["ATR14"], bars_tf(d, tf), tf)
    return EVC[key]


def armed(ev, k, n, vol):
    return ev["run"] >= n and ev["stretch"] >= k and (not vol or ev["vr"] >= VOL_MULT)


def trade_of(d, ev, exit_):
    """(jf, -1, P, S, T, info) or None."""
    if ev["trig"] is None:
        return None
    x = cc.X[d]
    jf = ev["jf"]
    if jf >= x["n"]:
        return None
    fm = x["m"][jf]
    if not (W0 <= fm <= W1E and fm < x["F"]):
        return None
    P = x["o"][jf]
    S = ev["X"] + 0.01
    if P >= S:
        return None
    if exit_ == "VWAP":
        T = ev["vw_sig"]
    else:
        T = P - (1.0 if exit_ == "1R" else 1.5) * (S - P)
    if T >= P:
        return None
    return jf, -1, P, S, T, {"X": round(ev["X"], 4), "run": ev["run"], "stretch": round(ev["stretch"], 4),
                             "vr": round(ev["vr"], 3), "top_m": ev["top_m"], "exit": exit_}


def sigs(days, tf, k, n, vol, exit_, f4=False):
    out = {}
    for d in days:
        if f4 and F4UP.get(d, False):
            continue
        L = []
        for ev in events(d, tf):
            if not armed(ev, k, n, vol):
                continue
            tr = trade_of(d, ev, exit_)
            if tr is None:
                continue
            jf, s, P, S, T, info = tr
            L.append((jf, s, P, S, T, False, jf - 1, info))
        if L:
            out[d] = sorted(L, key=lambda z: z[0])
    return out


def race(x, j, X, lvl=None, vw=None):
    """From 1-minute bar j to the flat: 'vwap' (low reaches the level first: the fixed lvl, or the live VWAP through
    each bar when vw is given), 'high' (a bar above X first; a bar with both counts as 'high'), 'none'."""
    jF = int(np.searchsorted(x["m"], x["F"]))
    for k in range(j, jF):
        if x["h"][k] > X:
            return "high"
        if x["l"][k] <= (vw[k] if vw is not None else lvl):
            return "vwap"
    return "none"


def race_r(x, j, P, S, r):
    """Short from bar j's open P with stop S: 'win' (P - r x (S - P) reached first), 'stop' (stop first, a bar with
    both counts as stop), 'none' by the flat."""
    T = P - r * (S - P)
    jF = int(np.searchsorted(x["m"], x["F"]))
    for k in range(j, jF):
        if x["h"][k] >= S:
            return "stop"
        if x["l"][k] <= T:
            return "win"
    return "none"


# ---------------------------------------------------------------- Step A: describe (dev only)

def dev_days():
    return [d for d in cc.DATES if d <= DEV_END]


def describe():
    setup()
    dev = dev_days()
    years = sorted({d.year for d in dev})
    print("STEP A (dev days only: %d, %s..%s). No check or hold day is read. No $." % (len(dev), dev[0], dev[-1]))
    print("ATR14 = mean true range of the 14 sessions before the day; VWAP from 09:30; window = 10:00..15:00.")
    # A1 how often the day's high runs k ATR above VWAP at all (1-minute bars, 10:00..15:00), any N, any volume
    print("\nA1 share of dev days whose 1-minute high reaches k x ATR14 above VWAP at least once, 10:00..15:00")
    mx = {}
    for d in dev:
        x = cc.X[d]
        w = (x["m"] >= 600) & (x["m"] <= 900)
        mx[d] = float(((x["h"] - VW[d]) / x["ATR14"])[w].max()) if w.any() else -9.0
    print("   %-6s %5s " % ("year", "days") + " ".join("  k>=%-5g" % k for k in KS) + "   median max stretch")
    for y in years + ["all"]:
        ds = [d for d in dev if y == "all" or d.year == y]
        print("   %-6s %5d " % (y, len(ds)) + " ".join("  %6.1f%%" % (100.0 * np.mean([mx[d] >= k for d in ds]))
                                                    for k in KS) + "   %+.3f" % np.median([mx[d] for d in ds]))
    for tf in TFS:
        print("\n" + "=" * 30, "TF %d-minute bars" % tf)
        print("A2 armed tops (top minute 10:00..15:00) per year: n (days with >= 1); vol = 3x time-of-day bar "
              "volume kept (V) or dropped (-)")
        hdr = "   %-10s" % "k / N / V" + "".join(" %10s" % y for y in years) + " %10s %8s" % ("all", "per yr")
        print(hdr)
        for k in KS:
            for n in NS:
                for vol in (False, True):
                    cnt, dd = Counter(), defaultdict(set)
                    for d in dev:
                        for ev in events(d, tf):
                            if armed(ev, k, n, vol) and 600 <= ev["top_m"] <= 900:
                                cnt[d.year] += 1
                                dd[d.year].add(d)
                    tot = sum(cnt.values())
                    print("   %-10s" % ("%g/%d/%s" % (k, n, "V" if vol else "-")) + "".join(
                        " %10s" % ("%d(%d)" % (cnt[y], len(dd[y]))) for y in years) + " %10s %8.1f" % (
                        "%d(%d)" % (tot, sum(len(v) for v in dd.values())), tot / 5.75))
        print("A3 after the trigger (first close below the prior bar's low after a lower high; fill at the next "
              "1-minute open inside 10:00..15:00), race from the fill bar to the flat")
        print("   VWAP live = the low reaches the VWAP through that bar; VWAP sig = the VWAP at the trigger, fixed; "
              "HOD = a bar above the top first (= the stop at top + 0.01 is hit). 1R / 1.5R vs the stop from the fill.")
        print("   %-10s %6s %8s | %-22s | %-22s | %-15s | %-15s | %6s %6s" % (
            "k / N / V", "trades", "per yr", "VWAP live: vwap/HOD/none", "VWAP sig: vwap/HOD/none", "1R: win/stop",
            "1.5R: win/stop", "stopc", "vwapc"))
        for k in KS:
            for n in NS:
                for vol in (False, True):
                    rl, rs, r1, r15 = Counter(), Counter(), Counter(), Counter()
                    sd, vd = [], []
                    for d in dev:
                        x = cc.X[d]
                        for ev in events(d, tf):
                            if not armed(ev, k, n, vol):
                                continue
                            tr = trade_of(d, ev, "1R")
                            if tr is None:
                                continue
                            jf, _s, P, S, _T, _i = tr
                            rl[race(x, jf, ev["X"], vw=VW[d])] += 1
                            rs[race(x, jf, ev["X"], lvl=ev["vw_sig"])] += 1
                            r1[race_r(x, jf, P, S, 1.0)] += 1
                            r15[race_r(x, jf, P, S, 1.5)] += 1
                            sd.append(100 * (S - P))
                            vd.append(100 * (P - ev["vw_sig"]))
                    nn = sum(rl.values())
                    if nn == 0:
                        print("   %-10s %6d" % ("%g/%d/%s" % (k, n, "V" if vol else "-"), 0))
                        continue

                    def pc(c, a, b, z="none"):
                        return "%4.0f%%/%4.0f%%/%4.0f%%" % (100.0 * c[a] / nn, 100.0 * c[b] / nn, 100.0 * c[z] / nn)
                    print("   %-10s %6d %8.1f | %-22s | %-22s | %-15s | %-15s | %6.0f %6.0f" % (
                        "%g/%d/%s" % (k, n, "V" if vol else "-"), nn, nn / 5.75, pc(rl, "vwap", "high"),
                        pc(rs, "vwap", "high"), "%4.0f%%/%4.0f%%" % (100.0 * r1["win"] / nn, 100.0 * r1["stop"] / nn),
                        "%4.0f%%/%4.0f%%" % (100.0 * r15["win"] / nn, 100.0 * r15["stop"] / nn),
                        np.median(sd), np.median(vd)))
        sys.stdout.flush()
    print("\n(stopc = median stop distance from the fill, cents; vwapc = median distance fill to signal VWAP, cents;"
          " per yr = over 5.75 dev years)")


# ---------------------------------------------------------------- Step A: mechanical selection (dev only)

def select():
    """Rule written before this ran (see the prereg): over the grid TF {1, 2, 5} x k {0.25, 0.4, 0.6} x N {3, 5, 8}
    x volume rule {kept, dropped} x exit {VWAP, 1R, 1.5R}, simulate the trades on DEV days only, one at a time, at
    1 cent + commission; daily $ over the dev trade days (0 on days without a trade). Keep the grid points with at
    least SEL_MIN_N dev trades. Pick the highest dev t of daily $ (the pass bar's own statistic). Ties: fewer
    trades lose (larger samples first), then the smaller k, smaller N, volume kept, VWAP before 1R before 1.5R.
    The pick is frozen whatever its sign; a negative dev t is written down as such."""
    setup()
    dev = dev_days()
    dm = np.array([d <= DEV_END for d in cc.DATES])
    res = []
    for tf in TFS:
        for k in KS:
            for n in NS:
                for vol in (True, False):
                    for ex in EXITS:
                        tr = cc.run_trades(sigs(dev, tf, k, n, vol, ex), HOLD)
                        a = cc.daily_of(tr)[dm]
                        t = dce.tstat(a) if len(tr) >= 2 else float("nan")
                        res.append({"tf": tf, "k": k, "n": n, "vol": vol, "exit": ex, "trades": len(tr),
                                    "mean": float(a.mean()), "t": t if t == t else -99.0,
                                    "won": 100.0 * sum(x["pnl"] > 0 for x in tr) / max(1, len(tr)),
                                    "pt": float(np.mean([x["pnl"] for x in tr])) if tr else 0.0})
        sys.stdout.flush()
    order = {"VWAP": 0, "1R": 1, "1.5R": 2}
    res.sort(key=lambda r: (r["trades"] < SEL_MIN_N, -r["t"], -r["trades"], r["k"], r["n"], not r["vol"],
                            order[r["exit"]]))
    print("SELECT (dev only, %d days). Ranked: eligible (>= %d dev trades) first, by dev t of daily $." % (
        len(dev), SEL_MIN_N))
    print("   %-4s %-3s %-5s %-2s %-2s %-5s %7s %7s %8s %9s %7s" % ("ok", "TF", "k", "N", "V", "exit", "trades",
                                                                 "won%", "$/trade", "$/devday", "t"))
    for r in res:
        print("   %-4s %-3d %-5g %-2d %-2s %-5s %7d %6.1f%% %+8.2f %+9.3f %+7.2f" % (
            "ok" if r["trades"] >= SEL_MIN_N else "n<%d" % SEL_MIN_N, r["tf"], r["k"], r["n"],
            "V" if r["vol"] else "-", r["exit"], r["trades"], r["won"], r["pt"], r["mean"], r["t"]))
    best = [r for r in res if r["trades"] >= SEL_MIN_N]
    if best:
        b = best[0]
        print("PICK: TF %d, k %g, N %d, volume rule %s, exit %s (dev trades %d, dev t %+.2f)" % (
            b["tf"], b["k"], b["n"], "KEPT" if b["vol"] else "DROPPED", b["exit"], b["trades"], b["t"]))
        # the volume rule decision on the pick: the same point with the other volume setting (information)
        o = [r for r in res if (r["tf"], r["k"], r["n"], r["exit"]) == (b["tf"], b["k"], b["n"], b["exit"])
             and r["vol"] != b["vol"]][0]
        print("   same point, volume rule %s: dev trades %d, dev t %+.2f" % (
            "KEPT" if o["vol"] else "DROPPED", o["trades"], o["t"]))
    else:
        print("PICK: none has >= %d dev trades" % SEL_MIN_N)


# ---------------------------------------------------------------- scoring (frozen rule)

def frozen_ok():
    assert None not in (TF, K, NRUN, VOLRULE, EXIT, PREREG_SHA256), "rules not frozen"
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    assert h == PREREG_SHA256, "prereg changed since the code froze it (%s)" % h


def all_trades():
    return {"PARA-ALL": cc.run_trades(sigs(cc.DATES, TF, K, NRUN, VOLRULE, EXIT), HOLD),
            "PARA-NOTF4UP": cc.run_trades(sigs(cc.DATES, TF, K, NRUN, VOLRULE, EXIT, f4=True), HOLD)}


def smoke():
    frozen_ok()
    setup()
    print("SMOKE (counts only, no $): trade days %d (%s..%s); rule TF %d k %g N %d volume %s exit %s" % (
        len(cc.DATES), cc.DATES[0], cc.DATES[-1], TF, K, NRUN, VOLRULE, EXIT))
    print("F4 UP days: %d of %d" % (sum(F4UP.get(d, False) for d in cc.DATES), len(cc.DATES)))
    for name, tr in all_trades().items():
        print("   %-14s trades %5d days %4d per period %s vector re-score %s" % (
            name, len(tr), len({t["d"] for t in tr}), [sum(1 for t in tr if cc.pidx(t["d"]) == i) for i in range(3)],
            "same" if cc.recheck(tr, HOLD, False) else "DIFF"))


def t1_labels():
    lab = {}
    for r in csv.DictReader(open(LABELS_CSV)):
        lab[dt.date.fromisoformat(r["date"])] = {"1": "TREND-UP", "-1": "TREND-DOWN"}.get(r["T1"], "no T1 trend")
    return np.array([lab.get(d, "NA") for d in cc.DATES])


def main():
    frozen_ok()
    setup()
    os.makedirs(OUTDIR, exist_ok=True)
    LAB = ce.day_labels()
    T1L = t1_labels()
    print("Parabolic top short (prereg trader/research/parabolic_short/prereg.md sha256 %s). Trade days %d (%s..%s). "
          "1 cent + $0.0035 a share a side judged; 2 cents information. Seed %d." % (
              PREREG_SHA256[:12], len(cc.DATES), cc.DATES[0], cc.DATES[-1], SEED))
    print("Frozen rule: TF %d-minute bars; run >= %d higher highs to a new high of day; stretch >= %g x ATR14 above "
          "VWAP; 3x time-of-day volume bar %s; trigger = first close below the prior bar's low after a lower high; "
          "stop high of day + 0.01; exit %s; flat 15:54; fills 10:00..15:00. NOTF4UP drops the short on F4 UP days." % (
              TF, NRUN, K, "KEPT" if VOLRULE else "DROPPED", EXIT))
    print("Day labels (day_labels.csv: CHOP if CHOP=1, TREND if T1=+-1, else OTHER): %s" % dict(Counter(LAB.tolist())))
    print("F4 UP days: %d of %d" % (sum(F4UP.get(d, False) for d in cc.DATES), len(cc.DATES)))
    T = all_trades()
    verdicts = {}
    for name in TRIALS:
        tr = T[name]
        a, a2 = cc.daily_of(tr), cc.daily_of(tr, "pnl2")
        line, per = cc.summary(name, a, a2, tr)
        p = os.path.join(OUTDIR, name + "_daily.csv")
        with open(p, "w") as f:
            f.write("date,pnl\n")
            for d, v in zip(cc.DATES, a):
                f.write("%s,%.6f\n" % (d.isoformat(), v))
        with open(os.path.join(OUTDIR, name + "_trades.csv"), "w") as f:
            f.write("date,top,entry_min,side,entry,stop,target,shares,exit_min,exit,why,pnl_1c,pnl_2c,run,stretch,vr\n")
            for t in tr:
                f.write("%s,%02d:%02d,%02d:%02d,%d,%.4f,%.4f,%.4f,%d,%02d:%02d,%.4f,%s,%.4f,%.4f,%d,%.3f,%.2f\n" % (
                    t["d"].isoformat(), t["info"]["top_m"] // 60, t["info"]["top_m"] % 60, t["m"] // 60, t["m"] % 60,
                    t["s"], t["P"], t["S"], t["T"], t["q"], t["xm"] // 60, t["xm"] % 60, t["x"], t["why"], t["pnl"],
                    t["pnl2"], t["info"]["run"], t["info"]["stretch"], t["info"]["vr"]))
        t = dce.tstat(a)
        bt = dce.boot_t(a, np.random.default_rng(SEED)) if a.std() > 0 else float("nan")
        if tr:
            cm, cf = cc.control(tr, HOLD, False, np.random.default_rng(SEED))
            p95 = float(np.percentile(cm, 95))
        else:
            cm, cf, p95 = np.zeros(1), np.zeros(1), 0.0
        hold_m = a[cc.pmask(2)].mean()
        prank = 100.0 * float(np.mean(cm < hold_m))
        fails = []
        if not all(x > 0 for x in per):
            fails.append("mean not > 0 in every period")
        if not (t >= 3):
            fails.append("t < 3")
        if not (bt >= 3):
            fails.append("bootstrap t < 3")
        if not hold_m > p95:
            fails.append("hold <= random-entry p95")
        v = "FAIL" if fails else "PASS"
        print("=" * 20, name, v, ("(" + "; ".join(fails) + ")") if fails else "")
        print("   " + line)
        print("   bootstrap t %.2f | random-entry control (200 runs, same count, side, stop and target distances, "
              "same exits, entries drawn at or after the real fill minute): hold mean avg %+.2f, p95 %+.2f; card hold "
              "%+.2f at percentile %.1f; control full-sample avg %+.2f" % (bt, cm.mean(), p95, hold_m, prank, cf.mean()))
        print("   exits %s | vector re-score %s" % (dict(Counter(x["why"] for x in tr)),
                                                    "same" if cc.recheck(tr, HOLD, False) else "DIFFERENT"))
        per_t = [dce.tstat(a[cc.pmask(i)]) for i in range(3)]
        print("   t by period: dev %+.2f check %+.2f hold %+.2f" % tuple(per_t))
        yrs = Counter(x["d"].year for x in tr)
        print("   trades per year: %s" % " ".join("%d:%d" % (y, yrs[y]) for y in sorted({d.year for d in cc.DATES})))
        bytype = {}
        for ty in ("TREND", "CHOP", "OTHER"):
            m = LAB == ty
            bytype[ty] = {"days": int(m.sum()), "trades": sum(1 for x in tr if LAB[cc.DIX[x["d"]]] == ty),
                          "mean": float(a[m].mean()) if m.any() else 0.0,
                          "t": dce.tstat(a[m]) if m.sum() > 2 else float("nan"),
                          "per": [float(a[m & cc.pmask(i)].mean()) if (m & cc.pmask(i)).any() else 0.0
                                  for i in range(3)]}
            b = bytype[ty]
            print("   %-5s days %4d trades %4d $/day %+7.2f t %+5.2f | dev %+7.2f check %+7.2f hold %+7.2f" % (
                ty, b["days"], b["trades"], b["mean"], b["t"], *b["per"]))
        for ty in ("TREND-UP", "TREND-DOWN"):
            m = T1L == ty
            ntr = [x for x in tr if T1L[cc.DIX[x["d"]]] == ty]
            print("   %-10s (info) days %4d trades %4d $ %+8.0f $/day %+7.2f" % (
                ty, m.sum(), len(ntr), sum(x["pnl"] for x in ntr), a[m].mean() if m.any() else 0.0))
        for i in range(3):
            pt = [x for x in tr if cc.pidx(x["d"]) == i]
            print("      %-5s trades %4d won %5.1f%% $%+8.0f" % (dce.PNAMES[i], len(pt), 100.0 * sum(
                x["pnl"] > 0 for x in pt) / max(1, len(pt)), sum(x["pnl"] for x in pt)))
        verdicts[name] = {"verdict": v, "fails": fails, "csv": os.path.relpath(p, REPO), "trades": len(tr),
                          "per_day": per, "t": t, "t_by_period": per_t, "boot_t": bt, "ctrl_p95": p95,
                          "ctrl_pct": prank, "by_type": bytype, "maxdd": cc.maxdd_daily(a),
                          "per_year": {str(y): yrs[y] for y in sorted(yrs)}}
        print()
        sys.stdout.flush()
    print("VERDICTS")
    for k in TRIALS:
        print("   %-14s %s%s" % (k, verdicts[k]["verdict"], "" if not verdicts[k]["fails"] else
                                 " (" + "; ".join(verdicts[k]["fails"]) + ")"))
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1, default=float)
    print()
    ce.desk_check({n: (T[n], cc.daily_of(T[n])) for n in TRIALS})
    print("Research only, shadow. Windows 1-3 stay frozen; a PASS is only a draft card for window 4, Major first.")


# ---------------------------------------------------------------- live sanity check (never used for fitting)

def live_check(bars, prev_closes_ranges, tod=None):
    """bars: today's 1-minute bars [{"m","o","h","l","c","v"}]; prev_closes_ranges: the 15 sessions before today as
    (high, low, close) to build ATR14 as the engine does. Returns the armed tops and triggers of the frozen rule
    (TF 1 only; TF 2 / 5 candles are built the same way as the engine's). tod: time-of-day volume per slot or None."""
    x = {k: np.array([b[k] for b in bars], float) for k in ("o", "h", "l", "c", "v")}
    x["m"] = np.array([b["m"] for b in bars], int)
    x["n"] = len(bars)
    x["F"] = min(954, int(x["m"][-1]) - 5) if x["m"][-1] < 959 else 954
    trs = []
    for (h0, l0, c0), (h1, l1, _c1) in zip(prev_closes_ranges[:-1], prev_closes_ranges[1:]):
        trs.append(max(h1, c0) - min(l1, c0))
    atr = float(np.mean(trs[-14:]))
    vw = vwap_arr(x)
    if TF == 1:
        C = [{"a": j, "b": j, "o": x["o"][j], "h": x["h"][j], "l": x["l"][j], "c": x["c"][j], "v": x["v"][j]}
             for j in range(x["n"])]
    else:
        C = cc.candles(x, TF)
        for c in C:
            c["v"] = float(x["v"][c["a"]:c["b"] + 1].sum())
    evs = candidates(x, vw, tod, atr, C, TF)
    return atr, x, vw, evs


if __name__ == "__main__":
    if os.environ.get("PS_DESCRIBE"):
        describe()
    elif os.environ.get("PS_SELECT"):
        select()
    elif os.environ.get("PS_SMOKE"):
        smoke()
    else:
        main()
