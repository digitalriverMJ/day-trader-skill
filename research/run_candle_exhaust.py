"""Candle exhaustion (Jose, Fri 18 Dec 2026 ~10:45-11:00 ET, for window 4). Family `candle-exhaust`.

Jose's picture: a run of long green candles climbs like a wave; at the top the buyers fade; ONE red candle followed
by a green one is no signal (the wave carries on), but TWO red candles in a row at the top are the short, depending
on their strength; catch it quickly, hard stop above the top, take profit. Mirror at the bottom of a selling run.
Also from him: the anatomy of the top candle (long body / short wicks vs short body / long wicks) and buyer volume
coming off during the climb.

Research only, shadow: no orders, no broker or Alpaca calls, no change to any card, window, runner or scheduled
task. Windows 1, 2 and 3 stay FROZEN. A PASS is only a candidate for a draft card ("Major first, shadow only").

Reused, not edited: research/run_chop_cards.py (the QQQ 1-minute loader through run_batch88, the 2,664 trade days of
the batch 149 engine, N-minute candles aligned to 09:30, the minute-by-minute simulator with stop first, 1 cent
slippage + $0.0035 commission a share a side judged and 2 cents information, $100 risk sizing capped at
floor(200,000 / entry), one trade at a time, entry fill minute 10:00..15:00, the vector re-score and the 200-run
random-entry control) and research/run_desk_chop_exit.py (t-stat, 20-day block bootstrap t, periods). The only
addition to the data is the 1-minute volume, kept from the same run_batch88 rows.

Modes:
  CE_DESCRIBE=1  Step A: describes the pattern on DEV days only (2016-04-01..2021-12-31). Reads no check or hold day.
  CE_SMOKE=1     counts only (signals and trades per period), no $.
  (none)         the pre-registered scoring run (prereg trader/research/candle_exhaust/prereg.md, outside git;
                 its sha256 is PREREG_SHA256 below).

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_candle_exhaust.py > trader/research/candle_exhaust/out.txt

Definitions (Step A and the cards):
  Candles: N-minute candles (N = 2 or 5) aligned to 09:30, regular hours (run_chop_cards.candles); volume = the sum
  of the 1-minute volumes inside it. Body = |close - open|, range = high - low, body share = body / range (0 for a
  zero range). Wicks: upper = high - max(open, close), lower = min(open, close) - low, as shares of the range.
  LONG candle: body share >= 0.60 AND range >= the median range of the 20 previous candles (the candle series runs
  on across sessions, regular hours only). Green: close > open; red: close < open.
  RUN: a maximal string of consecutive LONG candles of one colour inside one session; its length L.
  TOP candle: the first candle after the run. Classes, in this order: SPIN (body share <= 0.30 and both wicks
  >= 0.25, or zero range); STAR (body share <= 0.30 and the run-side wick >= 0.50: shooting star / hammer); STRONG
  (body share >= 0.60); OTHER.
  TWO-OPPOSITE (Jose's 2-red rule): the top candle R1 and the candle after it R2 are both of the colour opposite to
  the run. One opposite then a run-colour candle is no signal.
  Extreme X: highest high (up-run) of the run candles and every candle (or 1-minute bar) up to the signal; base B:
  the lowest low of the run candles. 50% level = X - 0.5 x (X - B). Mirror for a down-run.
  Entry timings: CLOSE2 = the next 1-minute open after R2 closes; LATE = the next 1-minute open after the candle
  after R2 closes (any colour); FAST = R1 has closed opposite, then the first 1-minute close inside the next candle
  beyond R1's low (up-run: below R1's low) -> the next 1-minute open (R2 still forming; it may end any colour).
  SIZEm = the first 1-minute close inside R1 or R2 whose distance back from the extreme so far is at least m x the
  run's mean candle body (m in 1.0, 1.5, 2.0, 2.5) -> the next 1-minute open; no colour or candle-close condition.
  STALL = R1 and R2 opposite, then a small R3 (body <= 0.5 x mean body of R1 and R2, any colour) whose close stays
  beyond the midpoint of R1 open .. R2 close on the fall side -> the next 1-minute open after R3 closes; STALLBRK =
  the same R3, then the first 1-minute close inside R4 beyond R3's far end -> the next 1-minute open.
  Stop = X + 0.01 (short) / X - 0.01 (long). Targets: T50 = the 50% level; 1R and 1.5R from the entry.
  Outer band: Bollinger 20 / 2 (population sd) on N-minute closes, running across sessions; TOUCH when the last run
  candle or R1 reaches it (high >= upper band after an up-run, low <= lower band after a down-run).
  R1 retrace fraction rf1 = (X1 - close of R1) / (X1 - B), X1 = the extreme through R1 (mirror for a down-run):
  how much of the run R1 alone has given back.
  Volume fade: VR = volume of the last run candle / mean volume of the run candles; FADE when VR < 1.
"""
import csv
import datetime as dt
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import run_chop_cards as cc  # noqa: E402

dce = cc.dce
REPO = os.path.dirname(HERE)
OUTDIR = os.path.join(REPO, "trader", "research", "candle_exhaust")
LABELS_CSV = os.path.join(REPO, "trader", "research", "day_labels.csv")
PREREG = os.path.join(OUTDIR, "prereg.md")
SEED = 20261218
DEV_END = dt.date(2021, 12, 31)
LONG_BODY, MED_N = 0.60, 20
SPIN_BODY, SPIN_WICK, STAR_WICK, STRONG_BODY = 0.30, 0.25, 0.50, 0.60
BB_N, BB_K = 20, 2.0
HOLD = 10 ** 6  # no time exit: stop, target or the 15:54 flat
W0, W1E = cc.W0, cc.W1E  # fill minute 10:00..15:00 as WAVE
SIZE_M = (1.0, 1.5, 2.0, 2.5)
ENTRIES = ("CLOSE2", "LATE", "FAST") + tuple("SIZE%g" % m for m in SIZE_M) + ("STALL", "STALLBRK")
TARGETS = ("T50", "1R", "1.5R")

# ---------------------------------------------------------------- frozen from Step A (dev only), see the prereg
# Picked by select() on dev only (pooled mean $/trade over the 4 cells, every cell >= 10 dev trades), grid with the
# SIZE and STALL entries added (Jose 11:05 and 11:13 ET); filter 2 = BAND over VFADE (higher pooled dev mean).
# Frozen before any check or hold day was scored. (An earlier freeze, k 3 / BODY50 / FAST / 1.5R / VFADE, was
# superseded before any commit, registration or scoring; kept in trader/research/candle_exhaust/prereg_v1_superseded.md.)
K_RUN = 2             # run length at least K_RUN long candles
STRENGTH = "VSRUN50"  # mean body of R1 and R2 >= 0.5 x the run's mean candle body
ENTRY = "STALLBRK"    # R1, R2 opposite; small R3 holding below the reds' midpoint; first 1-min close beyond R3's far end
TARGET = "1.5R"       # 1.5 x the stop distance from the fill
FILTER2 = "BAND"      # the last run candle or R1 reaches the outer Bollinger band (20, 2)
PREREG_SHA256 = "56f4fff1d5e897cc857f0248b59502f6a29971f02025824e3efca037b92d0228"
TRIALS = tuple("%s-%s-%s" % (tf, sd, f) for tf in ("2m", "5m") for sd in ("SHORT", "LONG") for f in ("BASE", "F2"))
# trial name -> (N, trade side, filter 2 on/off); F2 = FILTER2


def trial_spec(name):
    tf, sd, f = name.split("-")
    return int(tf[:-1]), (-1 if sd == "SHORT" else 1), (FILTER2 if f == "F2" else None)

CAND = {}  # N -> {d: [candle dicts]}
RAW = {}


# ---------------------------------------------------------------- data: keep the 1-minute volume

def _load_keep():
    if "raw" not in RAW:
        RAW["raw"] = _orig_load()
    return RAW["raw"]


_orig_load = cc.b88.load


def setup():
    cc.b88.load = _load_keep
    try:
        cc.setup()
    finally:
        cc.b88.load = _orig_load
    raw = RAW["raw"]
    for d in cc.SESS:
        cc.X[d]["v"] = np.array([b["v"] or 0 for b in raw[d]], float)
    for N in (2, 5):
        build(N)


def build(N):
    allc = []
    for d in cc.SESS:
        x = cc.X[d]
        for c in cc.candles(x, N):
            c["d"] = d
            c["v"] = float(x["v"][c["a"]:c["b"] + 1].sum())
            allc.append(c)
    h = np.array([c["h"] for c in allc])
    lo = np.array([c["l"] for c in allc])
    cl = np.array([c["c"] for c in allc])
    rg = h - lo
    n = len(allc)
    med = np.full(n, np.nan)
    for i in range(MED_N, n):
        med[i] = np.median(rg[i - MED_N:i])
    up = np.full(n, np.nan)
    dn = np.full(n, np.nan)
    for i in range(BB_N - 1, n):
        w = cl[i + 1 - BB_N:i + 1]
        mu, sd = w.mean(), w.std()
        up[i], dn[i] = mu + BB_K * sd, mu - BB_K * sd
    ab = np.abs(cl - np.array([c["o"] for c in allc]))
    vv = np.array([c["v"] for c in allc])
    cab = np.concatenate([[0.0], np.cumsum(ab)])
    cvv = np.concatenate([[0.0], np.cumsum(vv)])
    by_day = defaultdict(list)
    for i, c in enumerate(allc):
        c["mb20"] = (cab[i] - cab[i - 20]) / 20.0 if i >= 20 else float("nan")
        c["mv20"] = (cvv[i] - cvv[i - 20]) / 20.0 if i >= 20 else float("nan")
        r = rg[i]
        c["rg"] = r
        c["body"] = abs(c["c"] - c["o"])
        c["bs"] = c["body"] / r if r > 0 else 0.0
        c["uw"] = (c["h"] - max(c["o"], c["c"])) / r if r > 0 else 0.0
        c["lw"] = (min(c["o"], c["c"]) - c["l"]) / r if r > 0 else 0.0
        c["col"] = 1 if c["c"] > c["o"] else (-1 if c["c"] < c["o"] else 0)
        c["long"] = bool(not np.isnan(med[i]) and c["bs"] >= LONG_BODY and r >= med[i] and c["col"] != 0)
        c["up"], c["dn"] = up[i], dn[i]
        by_day[c["d"]].append(c)
    CAND[N] = dict(by_day)


def top_class(c, s):
    if c["rg"] <= 0:
        return "SPIN"
    if c["bs"] <= SPIN_BODY and c["uw"] >= SPIN_WICK and c["lw"] >= SPIN_WICK:
        return "SPIN"
    if c["bs"] <= SPIN_BODY and (c["uw"] if s > 0 else c["lw"]) >= STAR_WICK:
        return "STAR"
    if c["bs"] >= STRONG_BODY:
        return "STRONG"
    return "OTHER"


def runs_of(C):
    out = []
    i = 0
    while i < len(C):
        if C[i]["long"]:
            s = C[i]["col"]
            j = i
            while j + 1 < len(C) and C[j + 1]["long"] and C[j + 1]["col"] == s:
                j += 1
            out.append((i, j, s))
            i = j + 1
        else:
            i += 1
    return out


def touch(c, s):
    if s > 0:
        return bool(not np.isnan(c["up"]) and c["h"] >= c["up"])
    return bool(not np.isnan(c["dn"]) and c["l"] <= c["dn"])


def extreme(s, *vals):
    return max(vals) if s > 0 else min(vals)


# ---------------------------------------------------------------- events

def run_end_events(d, N):
    """Every run end on day d (run length >= 2) with features and the three entry timings.
    Entry tuples: (jf fill 1-minute index, X extreme known at the signal)."""
    x = cc.X[d]
    C = CAND[N][d]
    out = []
    for a, b, s in runs_of(C):
        L = b - a + 1
        t = b + 1
        if L < 2 or t >= len(C):
            continue
        run = C[a:b + 1]
        R1 = C[t]
        base = min(c["l"] for c in run) if s > 0 else max(c["h"] for c in run)
        Xr = extreme(s, *[c["h"] if s > 0 else c["l"] for c in run])
        gbody = np.mean([c["body"] for c in run])
        vols = [c["v"] for c in run]
        ev = {"d": d, "s": s, "L": L, "a": a, "b": b, "t": t, "base": base, "cls": top_class(R1, s),
              "r1opp": R1["col"] == -s, "band": touch(C[b], s) or touch(R1, s),
              "vr": (vols[-1] / np.mean(vols)) if np.mean(vols) > 0 else 1.0, "vdecl": vols[-1] < vols[-2],
              "bs1": R1["bs"], "rb1": R1["body"] / gbody if gbody > 0 else 0.0, "ent": {}}
        X1 = extreme(s, Xr, R1["h"] if s > 0 else R1["l"])
        ev["X1"] = X1
        # how far R1 alone has retraced the run (fraction of X1 - base) at its close
        ev["rf1"] = (X1 - R1["c"]) / (X1 - base) if s > 0 else (R1["c"] - X1) / (base - X1)
        ev["r1_close"] = R1["c"]
        if t + 1 < len(C):
            R2 = C[t + 1]
            ev["two"] = bool(ev["r1opp"] and R2["col"] == -s)
            ev["r2col"] = R2["col"]
            ev["bs2"] = R2["bs"]
            ev["rb2"] = R2["body"] / gbody if gbody > 0 else 0.0
            ev["brk"] = bool(s * (R2["c"] - (R1["l"] if s > 0 else R1["h"])) < 0)
            X2 = extreme(s, X1, R2["h"] if s > 0 else R2["l"])
            ev["X2"] = X2
            ev["r2_close"] = R2["c"]
            if ev["two"]:
                ev["ent"]["CLOSE2"] = (R2["b"] + 1, X2)
                if t + 2 < len(C):
                    R3 = C[t + 2]
                    X3 = extreme(s, X2, R3["h"] if s > 0 else R3["l"])
                    ev["ent"]["LATE"] = (R3["b"] + 1, X3)
                    # STALL (Jose 11:13 ET): a small third candle (body <= 0.5 x the mean body of R1 and R2, any
                    # colour) that does not win back the reds (its close stays beyond the midpoint of R1 open ..
                    # R2 close, on the fall side)
                    mid = 0.5 * (R1["o"] + R2["c"])
                    if R3["body"] <= 0.5 * 0.5 * (R1["body"] + R2["body"]) and s * (R3["c"] - mid) < 0:
                        ev["ent"]["STALL"] = (R3["b"] + 1, X3)
                        if t + 3 < len(C):
                            R4 = C[t + 3]
                            edge3 = R3["l"] if s > 0 else R3["h"]
                            Xb = X3
                            for j in range(R4["a"], R4["b"] + 1):
                                Xb = extreme(s, Xb, x["h"][j] if s > 0 else x["l"][j])
                                if s * (x["c"][j] - edge3) < 0:
                                    ev["ent"]["STALLBRK"] = (j + 1, Xb)
                                    break
            # FAST: R1 closed opposite; first 1-minute close inside R2 beyond R1's far end
            if ev["r1opp"]:
                edge = R1["l"] if s > 0 else R1["h"]
                Xf = X1
                for j in range(R2["a"], R2["b"] + 1):
                    Xf = extreme(s, Xf, x["h"][j] if s > 0 else x["l"][j])
                    if s * (x["c"][j] - edge) < 0:
                        ev["ent"]["FAST"] = (j + 1, Xf)
                        ev["fast_r2col"] = R2["col"]
                        break
        else:
            ev["two"] = False
        # SIZE trigger (Jose 11:05 ET): the first 1-minute close, inside R1 or R2, whose distance back from the
        # extreme so far is at least m x the run's mean candle body; no colour or candle-close condition
        jend = C[t + 1]["b"] if t + 1 < len(C) else R1["b"]
        Xs = Xr
        todo = list(SIZE_M)
        for j in range(R1["a"], jend + 1):
            if not todo:
                break
            Xs = extreme(s, Xs, x["h"][j] if s > 0 else x["l"][j])
            drop = s * (Xs - x["c"][j])
            for m in list(todo):
                if gbody > 0 and drop >= m * gbody:
                    ev["ent"]["SIZE%g" % m] = (j + 1, Xs)
                    todo.remove(m)
        out.append(ev)
    return out


def strength(ev, rule, entry):
    """Strength rules on the two opposite candles (CLOSE2 / LATE), or on R1 only for FAST (R2 is still forming)."""
    if rule == "NONE":
        return True
    if rule == "BODY50":      # both opposite candles body share >= 0.50 (FAST: R1 only)
        return ev["bs1"] >= 0.5 and (entry == "FAST" or ev.get("bs2", 0) >= 0.5)
    if rule == "VSRUN50":     # mean opposite body >= 0.5 x the run's mean body (FAST: R1 body only)
        if entry == "FAST":
            return ev["rb1"] >= 0.5
        return 0.5 * (ev["rb1"] + ev.get("rb2", 0)) >= 0.5
    if rule == "BREAK":       # R2 closes beyond R1's far end (FAST: the trigger itself is that break)
        return entry == "FAST" or ev.get("brk", False)
    raise ValueError(rule)


def filter2(ev, rule):
    if rule is None:
        return True
    if rule == "BAND":
        return ev["band"]
    if rule == "VFADE":
        return ev["vr"] < 1
    raise ValueError(rule)


def qualifies(ev, k, rule, entry, f2=None):
    if ev["L"] < k:
        return False
    if entry in ("CLOSE2", "LATE", "STALL", "STALLBRK") and not ev["two"]:
        return False
    return strength(ev, rule, entry) and filter2(ev, f2)


def trade_of(d, ev, entry, target):
    """(jf, s_trade, P, S, T, info) or None."""
    x = cc.X[d]
    e = ev["ent"].get(entry)
    if e is None:
        return None
    jf, X = e
    if jf >= x["n"]:
        return None
    fm = x["m"][jf]
    if not (W0 <= fm <= W1E and fm < x["F"]):
        return None
    s = -ev["s"]
    P = x["o"][jf]
    S = X + 0.01 if s < 0 else X - 0.01
    if s * (P - S) <= 0:
        return None
    if target == "T50":
        T = X - 0.5 * (X - ev["base"])
    else:
        T = P + s * (1.0 if target == "1R" else 1.5) * abs(P - S)
    if s * (T - P) <= 0:
        return None
    return jf, s, P, S, T, {"L": ev["L"], "X": round(X, 4), "base": round(ev["base"], 4), "entry": entry,
                            "target": target}


def usd_of(d, tr):
    x = cc.X[d]
    jf, s, P, S, T, _i = tr
    q = cc.shares(P, S)
    if q < 1:
        return None
    k, xp, why = cc.sim_trade(x, jf, s, P, S, T, HOLD)
    return cc.pnl(q, s, P, xp, cc.SLIP1)


def race(x, j, s, X, lvl):
    """Run colour s. From 1-minute bar j to the flat: 'retr' (50% level first), 'ext' (new extreme first; a bar with
    both counts as 'ext'), 'none'."""
    jF = int(np.searchsorted(x["m"], x["F"]))
    if j >= jF:
        return None
    h, lo = x["h"][j:jF], x["l"][j:jF]
    ne, rt = (h > X, lo <= lvl) if s > 0 else (lo < X, h >= lvl)
    ie = int(ne.argmax()) if ne.any() else 10 ** 9
    ir = int(rt.argmax()) if rt.any() else 10 ** 9
    if ie == ir == 10 ** 9:
        return "none"
    return "ext" if ie <= ir else "retr"


# ---------------------------------------------------------------- Step A: describe (dev only)

def fmt_usd(u):
    if not u:
        return "      -      "
    return "%+7.2f(%5d)" % (np.mean(u), len(u))


def describe():
    setup()
    dev = [d for d in cc.DATES if d <= DEV_END]
    print("STEP A (dev days only: %d, %s..%s). No check or hold day is read." % (len(dev), dev[0], dev[-1]))
    print("Long candle: body share >= %.2f and range >= median range of the previous %d candles." % (LONG_BODY, MED_N))
    print("$/trade below: $100 risk, 1 cent + commission, fill minute 10:00..15:00, no time exit, flat 15:54, "
          "each event scored alone (no one-at-a-time).")
    for N in (2, 5):
        print("\n" + "=" * 30, "%d-minute candles" % N)
        rl = Counter()
        ncand = nlong = 0
        for d in dev:
            C = CAND[N][d]
            ncand += len(C)
            nlong += sum(c["long"] for c in C)
            for a, b, s in runs_of(C):
                rl[(s, min(b - a + 1, 8))] += 1
        print("A1 candles %d, long %d (%.1f%%). Run length of completed runs (8 = 8+):" % (
            ncand, nlong, 100.0 * nlong / ncand))
        for s, nm in ((1, "green"), (-1, "red")):
            tot = sum(rl[(s, L)] for L in range(1, 9))
            print("   %-5s n %6d | %s" % (nm, tot, "  ".join("%d:%5.1f%%" % (L, 100.0 * rl[(s, L)] / tot)
                                                          for L in range(1, 9))))
        print("A2 after the k-th long candle of a run (signal at its close; race on 1-minute bars to the flat):")
        print("   %-3s %-5s %6s %8s %10s %10s %8s" % ("k", "side", "n", "P(k+1)", "P(ext1st)", "P(retr1st)", "P(none)"))
        for k in range(2, 7):
            for s, nm in ((1, "up"), (-1, "down")):
                n = cont = 0
                res = Counter()
                for d in dev:
                    x = cc.X[d]
                    C = CAND[N][d]
                    for a, b, s2 in runs_of(C):
                        if s2 != s or b - a + 1 < k:
                            continue
                        seg = C[a:a + k]
                        X = extreme(s, *[c["h"] if s > 0 else c["l"] for c in seg])
                        B = min(c["l"] for c in seg) if s > 0 else max(c["h"] for c in seg)
                        r = race(x, seg[-1]["b"] + 1, s, X, X - 0.5 * (X - B))
                        if r is None:
                            continue
                        n += 1
                        cont += b - a + 1 > k
                        res[r] += 1
                print("   %-3d %-5s %6d %7.1f%% %9.1f%% %9.1f%% %7.1f%%" % (
                    k, nm, n, 100.0 * cont / max(n, 1), 100.0 * res["ext"] / max(n, 1),
                    100.0 * res["retr"] / max(n, 1), 100.0 * res["none"] / max(n, 1)))
        EV = {d: run_end_events(d, N) for d in dev}
        # A3 top-candle class x confirmations x band (Jose's first message), race from the signal
        print("A3 run ends (L >= 3): top class x confirmations c (good opposite = opposite colour, body share >= 0.50) "
              "x band; race from the close of the last confirmation; 'past' = close already beyond the 50% level")
        print("   %-5s %-7s %-2s %-5s %6s %6s %10s %9s" % ("side", "class", "c", "band", "n", "past", "P(retr1st)",
                                                          "P(ext1st)"))
        for s, nm in ((1, "up"), (-1, "down")):
            agg = defaultdict(lambda: {"n": 0, "past": 0, "res": Counter()})
            for d in dev:
                x = cc.X[d]
                C = CAND[N][d]
                for ev in EV[d]:
                    if ev["s"] != s or ev["L"] < 3:
                        continue
                    a, b, t = ev["a"], ev["b"], ev["t"]
                    for cn in (0, 1, 2):
                        e = t + cn
                        if e >= len(C):
                            break
                        if cn > 0 and not (C[e]["col"] == -s and C[e]["bs"] >= 0.5):
                            break
                        X = extreme(s, *[c["h"] if s > 0 else c["l"] for c in C[a:e + 1]])
                        lvl = X - 0.5 * (X - ev["base"])
                        keys = [(ev["cls"], cn, "any"), ("ALL", cn, "any")]
                        if ev["band"]:
                            keys += [(ev["cls"], cn, "touch"), ("ALL", cn, "touch")]
                        if s * (C[e]["c"] - lvl) <= 0:
                            for kk in keys:
                                agg[kk]["past"] += 1
                            continue
                        r = race(x, C[e]["b"] + 1, s, X, lvl)
                        if r is None:
                            continue
                        for kk in keys:
                            agg[kk]["n"] += 1
                            agg[kk]["res"][r] += 1
            for cls in ("ALL", "STRONG", "SPIN", "STAR", "OTHER"):
                for cn in (0, 1, 2):
                    for bd in ("any", "touch"):
                        g = agg[(cls, cn, bd)]
                        if g["n"] == 0:
                            continue
                        print("   %-5s %-7s %-2d %-5s %6d %6d %9.1f%% %8.1f%%" % (
                            nm, cls, cn, bd, g["n"], g["past"], 100.0 * g["res"]["retr"] / g["n"],
                            100.0 * g["res"]["ext"] / g["n"]))
        # A4 Jose's counter-example: one opposite then a run-colour candle vs two opposite
        print("A4 after the run (L >= 2): R1 opposite then R2 run-colour (no signal) vs R1 and R2 opposite; race from "
              "R2's close against the extreme so far")
        for s, nm in ((1, "up"), (-1, "down")):
            for lab, cond in (("1 opp + run-colour", lambda e: e["r1opp"] and e.get("r2col") == e["s"]),
                              ("2 opposite", lambda e: e["two"])):
                n, res = 0, Counter()
                for d in dev:
                    x = cc.X[d]
                    for ev in EV[d]:
                        if ev["s"] != s or "X2" not in ev or not cond(ev):
                            continue
                        lvl = ev["X2"] - 0.5 * (ev["X2"] - ev["base"])
                        if s * (ev["r2_close"] - lvl) <= 0:
                            continue
                        r = race(x, CAND[N][d][ev["t"] + 1]["b"] + 1, s, ev["X2"], lvl)
                        if r is None:
                            continue
                        n += 1
                        res[r] += 1
                print("   %-5s %-20s n %6d P(retr1st) %5.1f%% P(ext1st) %5.1f%%" % (
                    nm, lab, n, 100.0 * res["retr"] / max(n, 1), 100.0 * res["ext"] / max(n, 1)))
        # A5 the 2-opposite trade: entry timing x target, by run length, strength, band and volume fade
        print("A5 2-opposite fade: mean $/trade (n) by entry timing x target. FAST counts every trigger (R2 may end "
              "any colour); FAST&2 = FAST trades whose R2 did close opposite.")
        hdr = "   %-34s" % "split" + "".join(" %13s" % ("%s/%s" % (e, t)) for e in ("CLOSE2", "LATE", "FAST", "FAST&2")
                                                for t in TARGETS)
        print(hdr)

        def row(lab, sel):
            cells = []
            for e in ("CLOSE2", "LATE", "FAST", "FAST&2"):
                for tg in TARGETS:
                    u = []
                    for d in dev:
                        for ev in EV[d]:
                            if not sel(ev):
                                continue
                            if e == "FAST&2":
                                if not ev["two"]:
                                    continue
                                tr = trade_of(d, ev, "FAST", tg)
                            else:
                                if e != "FAST" and not ev["two"]:
                                    continue
                                tr = trade_of(d, ev, e, tg)
                            if tr is None:
                                continue
                            v = usd_of(d, tr)
                            if v is not None:
                                u.append(v)
                    cells.append(fmt_usd(u))
            print("   %-34s" % lab + "".join(" %13s" % c for c in cells))
            sys.stdout.flush()

        for s, nm in ((1, "SHORT after up-run"), (-1, "LONG after down-run")):
            print("  ", nm)
            for k in (2, 3, 4, 5):
                row("L>=%d" % k, lambda e, k=k, s=s: e["s"] == s and e["L"] >= k)
            for lab, f in (("L>=3 & BODY50 (both bs>=.5)", lambda e: e["bs1"] >= .5 and e.get("bs2", 0) >= .5),
                           ("L>=3 & not BODY50", lambda e: not (e["bs1"] >= .5 and e.get("bs2", 0) >= .5)),
                           ("L>=3 & VSRUN50 (opp body>=.5 run)", lambda e: .5 * (e["rb1"] + e.get("rb2", 0)) >= .5),
                           ("L>=3 & not VSRUN50", lambda e: not .5 * (e["rb1"] + e.get("rb2", 0)) >= .5),
                           ("L>=3 & BREAK (R2 close < R1 low)", lambda e: e.get("brk", False)),
                           ("L>=3 & not BREAK", lambda e: not e.get("brk", False)),
                           ("L>=3 & R1 body>=.5 run body", lambda e: e["rb1"] >= .5),
                           ("L>=3 & R1 bs>=.5", lambda e: e["bs1"] >= .5),
                           ("L>=3 & band touch", lambda e: e["band"]),
                           ("L>=3 & no band touch", lambda e: not e["band"]),
                           ("L>=3 & VFADE (VR<1)", lambda e: e["vr"] < 1),
                           ("L>=3 & no VFADE (VR>=1)", lambda e: e["vr"] >= 1),
                           ("L>=3 & vol declining last 2", lambda e: e["vdecl"]),
                           ("L>=3 & R1 retraced <0.20", lambda e: e["rf1"] < .2),
                           ("L>=3 & R1 retraced 0.20-0.35", lambda e: .2 <= e["rf1"] < .35),
                           ("L>=3 & R1 retraced 0.35-0.50", lambda e: .35 <= e["rf1"] < .5),
                           ("L>=3 & R1 retraced >=0.50", lambda e: e["rf1"] >= .5),
                           ("L>=3 & top SPIN", lambda e: e["cls"] == "SPIN"),
                           ("L>=3 & top STAR", lambda e: e["cls"] == "STAR"),
                           ("L>=3 & top STRONG", lambda e: e["cls"] == "STRONG"),
                           ("L>=3 & top OTHER", lambda e: e["cls"] == "OTHER")):
                row(lab, lambda e, f=f, s=s: e["s"] == s and e["L"] >= 3 and f(e))
        # A6 race odds of the 2-opposite events at CLOSE2 by volume fade and band
        print("A6 2-opposite events (L >= 3), race from the CLOSE2 fill bar against X2: P(50% retrace first)")
        for s, nm in ((1, "up"), (-1, "down")):
            for lab, f in (("all", lambda e: True), ("VFADE", lambda e: e["vr"] < 1), ("no VFADE", lambda e: e["vr"] >= 1),
                           ("band", lambda e: e["band"]), ("no band", lambda e: not e["band"]),
                           ("rf1<.20", lambda e: e["rf1"] < .2), ("rf1 .20-.35", lambda e: .2 <= e["rf1"] < .35),
                           ("rf1 .35-.50", lambda e: .35 <= e["rf1"] < .5), ("rf1>=.50", lambda e: e["rf1"] >= .5)):
                n, res = 0, Counter()
                for d in dev:
                    x = cc.X[d]
                    for ev in EV[d]:
                        if ev["s"] != s or ev["L"] < 3 or not ev["two"] or not f(ev):
                            continue
                        lvl = ev["X2"] - 0.5 * (ev["X2"] - ev["base"])
                        if s * (ev["r2_close"] - lvl) <= 0:
                            continue
                        r = race(x, ev["ent"]["CLOSE2"][0], s, ev["X2"], lvl)
                        if r is None:
                            continue
                        n += 1
                        res[r] += 1
                print("   %-5s %-11s n %6d P(retr1st) %5.1f%% P(ext1st) %5.1f%%" % (
                    nm, lab, n, 100.0 * res["retr"] / max(n, 1), 100.0 * res["ext"] / max(n, 1)))
        sys.stdout.flush()


# ---------------------------------------------------------------- Step A (dev only): mechanical selection

SEL_K, SEL_RULES = (2, 3, 4), ("NONE", "BODY50", "VSRUN50", "BREAK")
SEL_ENTRIES = ("CLOSE2", "FAST") + tuple("SIZE%g" % m for m in SIZE_M) + ("STALL", "STALLBRK")
SEL_MIN_N = 10


def select():
    """Criterion fixed before this ran: over the grid k x strength x entry (CLOSE2, FAST: Jose wants it quick, LATE
    is reported in A5 only) x target, the pooled mean $/trade over the 4 cells (2m, 5m) x (short, long) on dev,
    every cell with at least SEL_MIN_N trades; highest wins. Then, on the winner, filter 2 = BAND or VFADE, whichever
    gives the higher pooled mean (every cell at least 5 trades); if neither beats the base, the higher one still
    fills the F2 slot and that is written down."""
    setup()
    dev = [d for d in cc.DATES if d <= DEV_END]
    EV = {N: {d: run_end_events(d, N) for d in dev} for N in (2, 5)}

    def cells(k, rule, entry, tg, f2=None):
        out = {}
        for N in (2, 5):
            for s in (1, -1):
                u = []
                for d in dev:
                    for ev in EV[N][d]:
                        if ev["s"] != s or not qualifies(ev, k, rule, entry, f2):
                            continue
                        tr = trade_of(d, ev, entry, tg)
                        if tr is None:
                            continue
                        v = usd_of(d, tr)
                        if v is not None:
                            u.append(v)
                out[(N, s)] = u
        return out

    res = []
    for k in SEL_K:
        for rule in SEL_RULES:
            for entry in SEL_ENTRIES:
                if entry == "FAST" and rule == "BREAK":
                    continue  # identical to FAST / NONE
                if entry.startswith("SIZE") and rule != "NONE":
                    continue  # the size of the drop is the strength test; R1 may not have closed
                for tg in TARGETS:
                    c = cells(k, rule, entry, tg)
                    allu = sum(c.values(), [])
                    ok = all(len(v) >= SEL_MIN_N for v in c.values())
                    res.append((np.mean(allu) if allu else -1e9, ok, k, rule, entry, tg,
                                {kk: (np.mean(v) if v else float("nan"), len(v)) for kk, v in c.items()}))
    res.sort(key=lambda r: (-r[1], -r[0]))
    print("SELECT (dev only). Pooled mean $/trade over 2m/5m x short/long; cells (2m S, 2m L, 5m S, 5m L).")
    for r in res:
        print("   %s pooled %+7.2f | k %d %-7s %-6s %-4s | %s" % (
            "ok " if r[1] else "n<%d" % SEL_MIN_N, r[0], r[2], r[3], r[4], r[5], "  ".join(
                "%+7.2f(%4d)" % r[6][kk] for kk in ((2, 1), (2, -1), (5, 1), (5, -1)))))
    compare_entries(EV, dev)
    best = [r for r in res if r[1]][0]
    _, _, k, rule, entry, tg, _c = best
    print("PICK: k %d, strength %s, entry %s, target %s" % (k, rule, entry, tg))
    base = sum(cells(k, rule, entry, tg).values(), [])
    print("   base pooled %+.2f (n %d)" % (np.mean(base), len(base)))
    for f2 in ("BAND", "VFADE"):
        c = cells(k, rule, entry, tg, f2)
        allu = sum(c.values(), [])
        print("   + %-5s pooled %+7.2f (n %d) min cell n %d | %s" % (
            f2, np.mean(allu) if allu else float("nan"), len(allu), min(len(v) for v in c.values()), "  ".join(
                "%+7.2f(%4d)" % (np.mean(c[kk]) if c[kk] else float("nan"), len(c[kk]))
                for kk in ((2, 1), (2, -1), (5, 1), (5, -1)))))


def compare_entries(EV, dev):
    """Dev only. Per entry method (strength NONE; CLOSE2 and LATE need two opposite candles), k 2 and 3, each target:
    n, target hit %, mean R ($ / 100), gross cents a share captured (entry to exit, trade direction), and the entry
    price advantage over CLOSE2 in cents a share on the events where both fire (+ = better price)."""
    print("A7 entry methods (dev): n | hit% | mean R | gross cents/share | entry vs CLOSE2 cents/share (common n)")
    for k in (2, 3):
        for N in (2, 5):
            for s in (1, -1):
                print("  k>=%d %dm %s" % (k, N, "SHORT after up-run" if s > 0 else "LONG after down-run"))
                for entry in ENTRIES:
                    cells = []
                    for tg in TARGETS:
                        n = hit = 0
                        R, cents, adv = [], [], []
                        for d in dev:
                            x = cc.X[d]
                            for ev in EV[N][d]:
                                if ev["s"] != s or not qualifies(ev, k, "NONE", entry):
                                    continue
                                tr = trade_of(d, ev, entry, tg)
                                if tr is None:
                                    continue
                                jf, st, P, S, T, _i = tr
                                q = cc.shares(P, S)
                                if q < 1:
                                    continue
                                kx, xp, why = cc.sim_trade(x, jf, st, P, S, T, HOLD)
                                n += 1
                                hit += why == "target"
                                R.append(cc.pnl(q, st, P, xp, cc.SLIP1) / 100.0)
                                cents.append(100.0 * st * (xp - P))
                                c2 = trade_of(d, ev, "CLOSE2", tg) if ev["two"] else None
                                if c2 is not None:
                                    adv.append(100.0 * st * (c2[2] - P))
                        cells.append("%s n %4d hit %5.1f%% R %+5.2f gross %+6.1fc adv %+6.1fc(%d)" % (
                            tg, n, 100.0 * hit / max(n, 1), np.mean(R) if R else 0.0, np.mean(cents) if cents else 0.0,
                            np.mean(adv) if adv else 0.0, len(adv)))
                    print("     %-8s %s" % (entry, " | ".join(cells)))
        sys.stdout.flush()


# ---------------------------------------------------------------- the cards (frozen rule) and scoring

def card_sigs(N, side, f2):
    """side = trade side (-1 short after an up-run, +1 long after a down-run)."""
    sig = {}
    for d in cc.DATES:
        out = []
        for ev in run_end_events(d, N):
            if ev["s"] != -side or not qualifies(ev, K_RUN, STRENGTH, ENTRY, f2):
                continue
            tr = trade_of(d, ev, ENTRY, TARGET)
            if tr is None:
                continue
            jf, s, P, S, T, info = tr
            out.append((jf, s, P, S, T, False, jf - 1, info))
        if out:
            sig[d] = sorted(out, key=lambda z: z[0])
    return sig


def s21_2_sigs(N):
    """Reference (parent idea S21-2, batch 63, run_batch63.s21_2) on this engine: two consecutive big red N-minute
    candles (close < open, body >= 2 x the mean absolute body of the 20 previous candles, volume > their mean volume;
    the 20 run on across sessions here) -> short at the next 1-minute open; stop 0.01 over the second candle's high;
    target 2R from the fill; fill minute 10:00..15:00; flat 15:54; $100 risk; one at a time. Information only."""
    sig = {}
    for d in cc.DATES:
        x = cc.X[d]
        C = CAND[N][d]
        out = []

        def big(c):
            return c["c"] < c["o"] and c["mb20"] > 0 and c["body"] >= 2 * c["mb20"] and c["v"] > c["mv20"]
        for i in range(1, len(C)):
            if not (big(C[i]) and big(C[i - 1])):
                continue
            jf = C[i]["b"] + 1
            if jf >= x["n"]:
                continue
            fm = x["m"][jf]
            if not (W0 <= fm <= W1E and fm < x["F"]):
                continue
            P = x["o"][jf]
            S = C[i]["h"] + 0.01
            if P >= S:
                continue
            out.append((jf, -1, P, S, P - 2 * (S - P), False, jf - 1, {"ref": "S21-2"}))
        if out:
            sig[d] = out
    return sig


# ---------------------------------------------------------------- desk-level check (Jose ~11:18 ET; information only)

RES = os.path.join(REPO, "trader", "research")
DESK_FILES = {
    "W1 TAKE": os.path.join(RES, "chop_cards", "W1_TAKE_desk_daily.csv"),
    "W2 TAKE": (os.path.join(RES, "event_days", "E2-W2TAKE-ONLY_vs_W2TAKE.csv"),
                os.path.join(RES, "event_days", "E2-W2TAKE-SKIP_vs_W2TAKE.csv")),
    "W3 v3": os.path.join(os.path.dirname(REPO), "day-trader-desk-files", "trader", "research", "w3", "oc-take",
                          "take_series.csv"),
}
NEWBASE = os.path.join(RES, "newbase_trades.csv")


def _rd(path, col="pnl"):
    return {dt.date.fromisoformat(r["date"]): float(r[col]) for r in csv.DictReader(open(path))}


def desk_series():
    """Daily $ of the desk's lines on cc.DATES: W1 TAKE (batch 149 engine TP100, as chop-cards wrote it); W2 TAKE
    rebuilt as -(ONLY diff + SKIP diff) of the event-days E2 files (the same recipe rebuilds W1 TAKE exactly); W3
    Original Cards v3 from W3's oc-take take_series.csv (private repo). Missing day = 0."""
    out = {}
    w1 = _rd(DESK_FILES["W1 TAKE"])
    o, k = _rd(DESK_FILES["W2 TAKE"][0]), _rd(DESK_FILES["W2 TAKE"][1])
    w3 = _rd(DESK_FILES["W3 v3"], "v3") if os.path.exists(DESK_FILES["W3 v3"]) else {}
    out["W1 TAKE"] = np.array([w1.get(d, 0.0) for d in cc.DATES])
    out["W2 TAKE"] = np.array([-(o.get(d, 0.0) + k.get(d, 0.0)) for d in cc.DATES])
    out["W3 v3"] = np.array([w3.get(d, 0.0) for d in cc.DATES])
    out["DESK"] = out["W1 TAKE"] + out["W2 TAKE"] + out["W3 v3"]
    return out


def _stats(a):
    roll = np.convolve(a, np.ones(20), "valid") if len(a) >= 20 else np.array([a.sum()])
    return "total $%+9.0f | worst day $%+7.0f | worst 20-day $%+8.0f | maxDD $%7.0f | t %+5.2f" % (
        a.sum(), a.min(), roll.min(), cc.maxdd_daily(a), dce.tstat(a))


def top_minute(t):
    """The 1-minute stamp of the extreme X behind a fade trade: the last bar before the fill whose high (short) /
    low (long) equals X."""
    x = cc.X[t["d"]]
    X = t["info"]["X"]
    for j in range(t["j0"] - 1, -1, -1):
        v = x["h"][j] if t["s"] < 0 else x["l"][j]
        if abs(v - X) < 0.005:
            return int(x["m"][j])
    return None


def desk_check(shorts):
    """shorts: {name: (trades, daily array)}. Prints (a) correlation with the desk, (b) hold-period desk stats with
    and without the short, (c) days with a NEWBASE long entry within 10 minutes of the short's wave top."""
    D = desk_series()
    hm = cc.pmask(2)
    print("DESK CHECK (information only, not a trial). Files: %s; NEWBASE long entries from %s." % (
        "; ".join("%s = %s" % (k, v if isinstance(v, str) else " + ".join(v)) for k, v in DESK_FILES.items()),
        os.path.relpath(NEWBASE, REPO)))
    longs = defaultdict(list)
    for r in csv.DictReader(open(NEWBASE)):
        if r["side"] == "1":
            hh, mm = r["entry_time"].split(":")
            longs[dt.date.fromisoformat(r["date"])].append((int(hh) * 60 + int(mm), float(r["usd"]), r["line"]))
    for name, (tr, a) in shorts.items():
        print("  %s" % name)
        for k in ("W1 TAKE", "W2 TAKE", "W3 v3", "DESK"):
            b = D[k]
            on = a != 0
            print("   (a) corr with %-7s all days %+.3f | days the short traded %+.3f (n %d)" % (
                k, np.corrcoef(a, b)[0, 1] if a.std() > 0 else float("nan"),
                np.corrcoef(a[on], b[on])[0, 1] if on.sum() > 2 and a[on].std() > 0 else float("nan"), on.sum()))
        for per, m in (("hold", hm), ("all", np.ones(len(a), bool))):
            print("   (b) %-4s DESK          %s" % (per, _stats(D["DESK"][m])))
            print("   (b) %-4s DESK + short  %s" % (per, _stats(D["DESK"][m] + a[m])))
            print("   (b) %-4s short alone   %s" % (per, _stats(a[m])))
        n = 0
        lu = su = 0.0
        per_n = Counter()
        for t in tr:
            tm = top_minute(t)
            if tm is None:
                continue
            near = [z for z in longs.get(t["d"], []) if abs(z[0] - tm) <= 10 and z[0] <= t["m"]]
            if not near:
                continue
            n += 1
            per_n[dce.PNAMES[cc.pidx(t["d"])]] += 1
            lu += sum(z[1] for z in near)
            su += t["pnl"]
        print("   (c) short trades with a NEWBASE long entry within 10 min of the wave top (and before the short): %d %s"
              " | those longs $%+.0f | the shorts $%+.0f | net $%+.0f" % (n, dict(per_n), lu, su, lu + su))


def day_labels():
    lab = {}
    for r in csv.DictReader(open(LABELS_CSV)):
        lab[dt.date.fromisoformat(r["date"])] = "CHOP" if r["CHOP"] == "1" else (
            "TREND" if r["T1"] in ("1", "-1") else "OTHER")
    return np.array([lab.get(d, "NA") for d in cc.DATES])


def all_trades():
    return {name: cc.run_trades(card_sigs(*trial_spec(name)), HOLD) for name in TRIALS}


def frozen_ok():
    assert None not in (K_RUN, STRENGTH, ENTRY, TARGET, FILTER2, PREREG_SHA256), "rules not frozen"
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    assert h == PREREG_SHA256, "prereg changed since the code froze it (%s)" % h


def smoke():
    frozen_ok()
    setup()
    print("SMOKE (counts only, no $): trade days %d (%s..%s); rule k>=%d %s %s %s, F2 %s" % (
        len(cc.DATES), cc.DATES[0], cc.DATES[-1], K_RUN, STRENGTH, ENTRY, TARGET, FILTER2))
    for name, tr in all_trades().items():
        print("   %-14s trades %5d days %4d per period %s vector re-score %s" % (
            name, len(tr), len({t["d"] for t in tr}),
            [sum(1 for t in tr if cc.pidx(t["d"]) == i) for i in range(3)],
            "same" if cc.recheck(tr, HOLD, False) else "DIFF"))
    for N in (5, 2):
        tr = cc.run_trades(s21_2_sigs(N), HOLD)
        print("   REF S21-2-%dm trades %5d per period %s" % (N, len(tr), [sum(1 for t in tr if cc.pidx(t["d"]) == i)
                                                                     for i in range(3)]))


def main():
    frozen_ok()
    setup()
    os.makedirs(OUTDIR, exist_ok=True)
    LAB = day_labels()
    print("Candle exhaustion (prereg trader/research/candle_exhaust/prereg.md sha256 %s). Trade days %d (%s..%s). "
          "1 cent + $0.0035 a share a side judged; 2 cents information. Seed %d." % (
              PREREG_SHA256[:12], len(cc.DATES), cc.DATES[0], cc.DATES[-1], SEED))
    print("Frozen rule: run of >= %d long candles; strength %s; entry %s; target %s; stop extreme +/- 0.01; flat "
          "15:54; F2 = %s." % (K_RUN, STRENGTH, ENTRY, TARGET, FILTER2))
    print("Day labels (day_labels.csv: CHOP if CHOP=1, TREND if T1=+-1, else OTHER): %s" % dict(Counter(LAB.tolist())))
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
            f.write("date,entry_min,side,entry,stop,target,shares,exit_min,exit,why,pnl_1c,pnl_2c\n")
            for t in tr:
                f.write("%s,%02d:%02d,%d,%.4f,%.4f,%.4f,%d,%02d:%02d,%.4f,%s,%.4f,%.4f\n" % (
                    t["d"].isoformat(), t["m"] // 60, t["m"] % 60, t["s"], t["P"], t["S"], t["T"], t["q"],
                    t["xm"] // 60, t["xm"] % 60, t["x"], t["why"], t["pnl"], t["pnl2"]))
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
              "same exits): hold mean avg %+.2f, p95 %+.2f; card hold %+.2f at percentile %.1f; control full-sample "
              "avg %+.2f" % (bt, cm.mean(), p95, hold_m, prank, cf.mean()))
        print("   exits %s | vector re-score %s" % (dict(Counter(x["why"] for x in tr)),
                                                    "same" if cc.recheck(tr, HOLD, False) else "DIFFERENT"))
        per_t = [dce.tstat(a[cc.pmask(i)]) for i in range(3)]
        print("   t by period: dev %+.2f check %+.2f hold %+.2f" % tuple(per_t))
        bytype = {}
        for ty in ("TREND", "CHOP", "OTHER"):
            m = LAB == ty
            bytype[ty] = {"days": int(m.sum()), "mean": float(a[m].mean()) if m.any() else 0.0,
                          "t": dce.tstat(a[m]) if m.sum() > 2 else float("nan"),
                          "per": [float(a[m & cc.pmask(i)].mean()) if (m & cc.pmask(i)).any() else 0.0
                                  for i in range(3)]}
            b = bytype[ty]
            print("   %-5s days %4d $/day %+7.2f t %+5.2f | dev %+7.2f check %+7.2f hold %+7.2f" % (
                ty, b["days"], b["mean"], b["t"], *b["per"]))
        for i in range(3):
            pt = [x for x in tr if cc.pidx(x["d"]) == i]
            print("      %-5s trades %4d won %5.1f%% $%+8.0f" % (dce.PNAMES[i], len(pt), 100.0 * sum(
                x["pnl"] > 0 for x in pt) / max(1, len(pt)), sum(x["pnl"] for x in pt)))
        verdicts[name] = {"verdict": v, "fails": fails, "csv": os.path.relpath(p, REPO), "trades": len(tr),
                          "per_day": per, "t": t, "t_by_period": per_t, "boot_t": bt, "ctrl_p95": p95,
                          "ctrl_pct": prank, "by_type": bytype, "maxdd": cc.maxdd_daily(a)}
        print()
        sys.stdout.flush()
    print("REFERENCE (not judged, not a trial): parent S21-2 two big red candles, short, re-run on this engine")
    REF = {}
    for N in (5, 2):
        tr = cc.run_trades(s21_2_sigs(N), HOLD)
        a, a2 = cc.daily_of(tr), cc.daily_of(tr, "pnl2")
        REF[N] = (tr, a)
        line, per = cc.summary("S21-2-%dm" % N, a, a2, tr)
        print("   " + line)
        print("   t by period: dev %+.2f check %+.2f hold %+.2f | exits %s" % (
            *[dce.tstat(a[cc.pmask(i)]) for i in range(3)], dict(Counter(x["why"] for x in tr))))
        for ty in ("TREND", "CHOP", "OTHER"):
            m = LAB == ty
            print("   %-5s days %4d $/day %+7.2f t %+5.2f" % (ty, m.sum(), a[m].mean(), dce.tstat(a[m])))
        p = os.path.join(OUTDIR, "REF-S21-2-%dm_daily.csv" % N)
        with open(p, "w") as f:
            f.write("date,pnl\n")
            for d, v in zip(cc.DATES, a):
                f.write("%s,%.6f\n" % (d.isoformat(), v))
    print()
    print("VERDICTS")
    for k in TRIALS:
        print("   %-14s %s%s" % (k, verdicts[k]["verdict"], "" if not verdicts[k]["fails"] else
                                 " (" + "; ".join(verdicts[k]["fails"]) + ")"))
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1, default=float)
    print()
    best = max((k for k in TRIALS if "SHORT" in k), key=lambda k: (verdicts[k]["t"] if verdicts[k]["t"] == verdicts[k]["t"]
                                                                  else -99))
    print("Best short trial by full-sample t (chosen after the results, information only): %s" % best)
    for tt in REF[5][0]:
        tt["info"]["X"] = tt["S"] - 0.01  # S21-2: the stop sits 1 cent over the second candle's high (its top)
    desk_check({best: (T[best], cc.daily_of(T[best])), "REF S21-2-5m": (REF[5][0], REF[5][1])})
    print("Research only, shadow. Windows 1-3 stay frozen; a PASS is only a draft card for window 4, Major first.")


if __name__ == "__main__":
    if os.environ.get("CE_DESCRIBE"):
        describe()
    elif os.environ.get("CE_SELECT"):
        select()
    elif os.environ.get("CE_SMOKE"):
        smoke()
    else:
        main()
