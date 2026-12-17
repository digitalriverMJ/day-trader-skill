"""Batch 147: THE THREE UNTESTED TRADER SETUPS on QQQ, same day only. Pre-registration: research/batch147_prereg.md
(commit 8297b6d, committed and pushed before this code was written). Jose, Thu 17 Dec 2026: "now the indicators".
A = Raschke Momentum Pinball (same-day version), B = Hougaard School Run (09:45-09:59 range), C = Williams %R(10)
failure swing on 5-minute bars, C2 = RSI(14) failure swing on 5-minute bars; each also without the +$100 take (-NT).
Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/, a card, a
scheduled task or a live runner. Results go to trader/research/ (outside git).
Baselines: JB1-V7 and JB1-NOGATE from batch 145's engine (run_batch145.run_job) unchanged, as batch 146.
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch147.py > trader/research/batch147_out.txt
       B147_SMOKE=1 ... (a few months, crash check only)
"""
import datetime as dt
import math
import os
import random
import statistics as st
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import run_batch88 as b88  # noqa: E402

_LOADED = {}
_orig_load = b88.load


def _cached_load():
    if "days" not in _LOADED:
        _LOADED["days"] = _orig_load()
    return _LOADED["days"]


b88.load = _cached_load
import run_batch145 as b145  # noqa: E402

b137, b108, b139, b115 = b145.b137, b145.b108, b145.b139, b145.b115
JB1 = b145.JB1
PREREG = "8297b6d"
SEED = 147
COST = 0.01                      # per share per side at 1x
RISK, DAY_LIMIT = 100.0, 750.0
TAKE = 100.0
MAXP, MINP = 0.004, 0.001        # stop distance cap (C, C2 only) / floor (all), share of entry
PAD_C = 0.05                     # beyond the 10-bar extreme (C, C2)
TICK = 0.01                      # stop-entry and range-stop offset (A, B)
NO_ENTRY_FROM = 930              # 15:30
FLAT_M = 954                     # 15:54
A_LIVE = 630                     # 10:30; first hour = bars before it
B_LO, B_HI, B_LIVE = 585, 599, 600
RSI_D, RSI_5, WR_N = 3, 14, 10
IS_P = b145.IS_P
OOS_P = b145.OOS_P
OOS_YEARS = (2023, 2024, 2025, 2026)
NCHK, NHIST = 40, 20
SETUPS = ("A", "B", "C", "C2")
LINES = ("A", "A-NT", "B", "B-NT", "C", "C-NT", "C2", "C2-NT")
BASES = ("JB1-V7", "JB1-NOGATE")


# ---------------------------------------------------------------- indicators

def rsi_series(v, n):
    """Wilder RSI(n) of the series v (Pine ta.rsi): out[i] uses v[0..i]; None until defined."""
    out = [None] * len(v)
    if len(v) < n + 1:
        return out
    up = [max(v[i] - v[i - 1], 0.0) for i in range(1, len(v))]
    dn = [max(v[i - 1] - v[i], 0.0) for i in range(1, len(v))]
    au, ad = sum(up[:n]) / n, sum(dn[:n]) / n

    def val(a, b):
        return 100.0 if b == 0 else 100.0 - 100.0 / (1.0 + a / b)

    out[n] = val(au, ad)
    for i in range(n + 1, len(v)):
        au = (au * (n - 1) + up[i - 1]) / n
        ad = (ad * (n - 1) + dn[i - 1]) / n
        out[i] = val(au, ad)
    return out


def lbr_last(closes):
    """LBR/RSI = RSI(3) of the 1-day change, through the last close given (None if not defined)."""
    x = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    r = rsi_series(x, RSI_D)
    return r[-1] if r else None


def five_min(sessions):
    """[(d, bars)] -> list of 5-minute bars {d, k, o, h, l, c} (bucket k = (minute - 570) // 5)."""
    out = []
    for d, bars in sessions:
        cur = None
        for x in bars:
            k = (x["m"] - 570) // 5
            if cur is None or cur["k"] != k:
                cur = {"d": d, "k": k, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"]}
                out.append(cur)
            else:
                cur["h"] = max(cur["h"], x["h"])
                cur["l"] = min(cur["l"], x["l"])
                cur["c"] = x["c"]
    return out


def sig5(F5):
    """Per 5-minute bar i: (C side, C2 side, lowest low of 10, highest high of 10). Uses bars 0..i only."""
    n = len(F5)
    wr = [None] * n
    for i in range(WR_N - 1, n):
        w = F5[i - WR_N + 1:i + 1]
        hh, ll = max(x["h"] for x in w), min(x["l"] for x in w)
        wr[i] = -50.0 if hh == ll else -100.0 * (hh - F5[i]["c"]) / (hh - ll)
    rs = rsi_series([x["c"] for x in F5], RSI_5)
    out = [(0, 0, None, None)] * n
    for i in range(WR_N, n):
        sc = 0
        if wr[i - 1] is not None:
            if wr[i - 1] <= -80.0 < wr[i]:
                sc = 1
            elif wr[i - 1] >= -20.0 > wr[i]:
                sc = -1
        s2 = 0
        if rs[i - 1] is not None and rs[i] is not None:
            if rs[i - 1] <= 30.0 < rs[i]:
                s2 = 1
            elif rs[i - 1] >= 70.0 > rs[i]:
                s2 = -1
        w = F5[i - WR_N + 1:i + 1]
        out[i] = (sc, s2, min(x["l"] for x in w), max(x["h"] for x in w))
    return out


def c_events(bars, lookup):
    """{j: (side, raw stop)} per setup C / C2 for one day. lookup(j) -> the complete bucket's signal tuple acted on at
    the open of bar j (the previous session's last bucket at j = 0), or None."""
    ev = {"C": {}, "C2": {}}
    for j in range(len(bars)):
        if j > 0 and (bars[j]["m"] - 570) // 5 == (bars[j - 1]["m"] - 570) // 5:
            continue
        t = lookup(j)
        if t is None:
            continue
        sc, s2, lo, hi = t
        for name, s in (("C", sc), ("C2", s2)):
            if s:
                ev[name][j] = (s, lo - PAD_C if s > 0 else hi + PAD_C)
    return ev


# ---------------------------------------------------------------- simulator (batch 108's fill order, as batch 146)

def cents_stop(S, side):
    return math.floor(S * 100 + 1e-9) / 100.0 if side > 0 else math.ceil(S * 100 - 1e-9) / 100.0


def sim_day(d, bars, F, mult, take_on, cap, mkt=None, so=None):
    """mkt: {j: (side, raw stop)} market entries at bar j's open (an opposite one also exits at that open).
    so: stop orders {"up": T or None, "dn": T or None, "S_up": raw stop long, "S_dn": raw stop short, "from": minute},
    OCO, one fill a day. Returns rows (d, entry bar, side, pnl, why, P, q, S, x)."""
    rows = []
    pos = None
    realised = 0.0
    cost = COST * mult
    n = len(bars)
    done = False

    def close(x, why):
        nonlocal pos, realised
        s, P, q = pos["s"], pos["P"], pos["q"]
        p = s * (x - P) * q - 2 * cost * q
        realised += p
        rows.append((d, pos["e"], s, p, why, P, q, pos["S"], x))
        pos = None

    def open_(j, side, P, raw):
        nonlocal pos
        dist = side * (P - raw)
        dist = max(dist, MINP * P)
        if cap:
            dist = min(dist, MAXP * P)
        S = cents_stop(P - side * dist, side)
        q = int(math.floor(RISK / abs(P - S) + 1e-9))
        if q >= 1:
            pos = {"s": side, "P": P, "S": S, "q": q, "e": j, "tk": (P + side * TAKE / q) if take_on else None}

    for j in range(n):
        b = bars[j]
        if pos is not None:
            if j == F:
                close(b["o"], "flat")
            elif j > pos["e"]:
                if mkt is not None and j in mkt and mkt[j][0] != pos["s"]:
                    close(b["o"], "signal")
                elif pos["s"] * (b["o"] - pos["S"]) <= 0:
                    close(b["o"], "stop")
                elif pos["tk"] is not None and pos["s"] * (b["o"] - pos["tk"]) >= 0:
                    close(b["o"], "take")
        if j >= F:
            break
        if pos is None and b["m"] < NO_ENTRY_FROM and max(0.0, -realised) + RISK <= DAY_LIMIT:
            if mkt is not None and j in mkt:
                side, raw = mkt[j]
                open_(j, side, b["o"], raw)
            elif so is not None and not done and b["m"] >= so["from"]:
                up, dn, o = so["up"], so["dn"], b["o"]
                side = 0
                if up is not None and o >= up:
                    side, P = 1, o
                elif dn is not None and o <= dn:
                    side, P = -1, o
                else:
                    hu = up is not None and b["h"] >= up
                    hd = dn is not None and b["l"] <= dn
                    if hu and hd:
                        side = 1 if (up - o) <= (o - dn) else -1
                    elif hu:
                        side = 1
                    elif hd:
                        side = -1
                    if side:
                        P = up if side > 0 else dn
                if side:
                    done = True
                    open_(j, side, P, so["S_up"] if side > 0 else so["S_dn"])
        if pos is not None:
            s = pos["s"]
            if (s > 0 and b["l"] <= pos["S"]) or (s < 0 and b["h"] >= pos["S"]):
                close(pos["S"], "stop")
            elif pos["tk"] is not None and ((s > 0 and b["h"] >= pos["tk"]) or (s < 0 and b["l"] <= pos["tk"])):
                close(pos["tk"], "take")
    if pos is not None:
        close(bars[-1]["c"], "end")
    return rows


def a_orders(bars, v):
    """Setup A stop orders for a day with yesterday's LBR/RSI v (None = no trade)."""
    if v is None or 30.0 <= v <= 70.0:
        return None
    fh = [x for x in bars if x["m"] < A_LIVE]
    if not fh:
        return None
    H, L = max(x["h"] for x in fh), min(x["l"] for x in fh)
    up, dn = round(H + TICK, 2), round(L - TICK, 2)
    if v < 30.0:
        return {"up": up, "dn": None, "S_up": dn, "S_dn": None, "from": A_LIVE, "H": H, "L": L}
    return {"up": None, "dn": dn, "S_up": None, "S_dn": up, "from": A_LIVE, "H": H, "L": L}


def b_orders(bars):
    rg = [x for x in bars if B_LO <= x["m"] <= B_HI]
    if not rg:
        return None
    H, L = max(x["h"] for x in rg), min(x["l"] for x in rg)
    up, dn = round(H + TICK, 2), round(L - TICK, 2)
    return {"up": up, "dn": dn, "S_up": dn, "S_dn": up, "from": B_LIVE, "H": H, "L": L}


# ---------------------------------------------------------------- measures

def in_(d, p):
    return p[0] <= d <= p[1]


def tstat(xs):
    n = len(xs)
    if n < 2:
        return 0.0
    sd = st.stdev(xs)
    return (sum(xs) / n) / sd * math.sqrt(n) if sd > 0 else 0.0


def summ(rows, dates, mask):
    m = b145.measures(rows, dates, mask)
    sel = set(np.array(dates)[mask])
    rr = [r for r in rows if r[0] in sel]
    n = len(rr)
    m["n"] = n
    m["win"] = 100.0 * sum(1 for r in rr if r[3] > 0) / n if n else 0.0
    m["avg"] = sum(r[3] for r in rr) / n if n else 0.0
    m["t"] = tstat([r[3] for r in rr])
    m["nl"] = sum(1 for r in rr if r[2] > 0)
    m["ns"] = n - m["nl"]
    m["tl"] = sum(r[3] for r in rr if r[2] > 0)
    m["ts"] = sum(r[3] for r in rr if r[2] < 0)
    return m


HDR = "%-11s %-6s | %5s %6s %8s %6s %8s %6s %6s %7s %9s | %5s %8s %5s %8s" % (
    "", "", "n", "win%", "$/trade", "t", "$/day", ">=+200", "<=-200", "maxDD", "total $", "longs", "$", "shrts", "$")


def mline(name, tag, m):
    return "%-11s %-6s | %5d %5.1f%% %+8.2f %+6.2f %+8.2f %5.1f%% %5.1f%% %7.0f %+9.0f | %5d %+8.0f %5d %+8.0f" % (
        name, tag, m["n"], m["win"], m["avg"], m["t"], m["mean"], 100 * m["ge"], 100 * m["le"], m["dd"], m["tot"],
        m["nl"], m["tl"], m["ns"], m["ts"])


def years(rows):
    c = Counter()
    k = Counter()
    for r in rows:
        c[r[0].year] += r[3]
        k[r[0].year] += 1
    return c, k


# ---------------------------------------------------------------- main

def main(smoke=False):
    procs = int(os.environ.get("B147_PROCS", "3"))
    lo, hi = (dt.date(2022, 10, 1), dt.date(2023, 3, 31)) if smoke else (None, None)
    DAYS, cards, ngate, G, trend, DR = b137.prepare(lo, hi)
    rt = b137.RT(trend, DR)
    base = b115.live_gate(G)
    b145.STATE.update(DAYS=DAYS, cards=cards, live=b139.arm_gate(base, rt, "LIVE147", {JB1}, set()),
                      g144=b139.arm_gate(ngate, rt, "G4BASE147", {JB1}, set()))
    days = _LOADED["days"]
    srt = sorted(days)
    pos = {d: k for k, d in enumerate(srt)}
    dates = [D["d"] for D in DAYS]
    masks = {"FULL": np.ones(len(dates), bool), "IS": np.array([in_(d, IS_P) for d in dates]),
             "OOS": np.array([in_(d, OOS_P) for d in dates])}
    print("Batch 147: the three untested trader setups (A Raschke Momentum Pinball same day, B Hougaard School Run,"
          " C Williams %%R(10) and C2 RSI(14) failure swings on 5-minute bars) on QQQ, same day only. Trade days %d"
          " (%s..%s); IS %d days (2016-04-01..2022-12-31), OOS %d days (2023-01-01..2026-12-10). Pre-registered in"
          " research/batch147_prereg.md (commit %s). Seed %d. Indicator history from %s (%d sessions)." % (
              len(DAYS), dates[0], dates[-1], int(masks["IS"].sum()), int(masks["OOS"].sum()), PREREG, SEED, srt[0],
              len(srt)))
    sys.stdout.flush()

    # ---- A: LBR/RSI per session (continuous), value for trade day d = through the previous session's close
    closes = [days[s][-1]["c"] for s in srt]
    xs = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    rx = rsi_series(xs, RSI_D)
    lbr = {}
    for D in DAYS:
        k = pos[D["d"]]
        lbr[D["d"]] = rx[k - 2] if k >= 2 else None

    # ---- C / C2: continuous 5-minute series
    F5 = five_min([(s, days[s]) for s in srt])
    S5 = sig5(F5)
    idx5 = {(x["d"], x["k"]): i for i, x in enumerate(F5)}
    last5 = {}
    for i, x in enumerate(F5):
        last5[x["d"]] = i

    def lookup_full(d, bars):
        def f(j):
            if j == 0:
                k = pos[d]
                return S5[last5[srt[k - 1]]] if k >= 1 else None
            return S5[idx5[(d, (bars[j - 1]["m"] - 570) // 5)]]
        return f

    PLAN = {}
    for D in DAYS:
        d, bars = D["d"], D["B"]
        ev = c_events(bars, lookup_full(d, bars))
        PLAN[d] = {"A": a_orders(bars, lbr[d]), "B": b_orders(bars), "C": ev["C"], "C2": ev["C2"]}

    # ---------------- (0) causal check
    rng = random.Random(SEED)
    samp = sorted(rng.sample(dates, min(NCHK, len(dates))))
    Dby = {D["d"]: D for D in DAYS}
    bad = Counter()
    ncmp = Counter()
    for d in samp:
        bars = Dby[d]["B"]
        F = Dby[d]["F"]
        k = pos[d]
        # A: LBR/RSI from closes of sessions strictly before d; first hour from bars before 10:30
        v = lbr_last(closes[:k])
        ncmp["A value"] += 1
        if v != lbr[d]:
            bad["A value"] += 1
        a_chk = a_orders([x for x in bars if x["m"] < A_LIVE], v)
        pa = PLAN[d]["A"]
        if (a_chk is None) != (pa is None) or (a_chk is not None and any(a_chk[z] != pa[z] for z in a_chk)):
            bad["A orders"] += 1
        ncmp["A orders"] += 1
        # B: range from 09:45-09:59 only
        b_chk = b_orders([x for x in bars if x["m"] < B_LIVE])
        pb = PLAN[d]["B"]
        if (b_chk is None) != (pb is None) or (b_chk is not None and any(b_chk[z] != pb[z] for z in b_chk)):
            bad["B orders"] += 1
        ncmp["B orders"] += 1
        # entry minutes of the simulated A / B trades
        for nm, so in (("A", pa), ("B", pb)):
            if so is None:
                continue
            for r in sim_day(d, bars, F, 1, True, False, so=so):
                ncmp[nm + " entry time"] += 1
                if bars[r[1]]["m"] < so["from"]:
                    bad[nm + " entry time"] += 1
        # C / C2: brute force at every minute from the raw 1-minute bars of 20 previous sessions + today's bars < j
        hist = [(s, days[s]) for s in srt[max(0, k - NHIST):k]]
        for j in range(len(bars)):
            new = j == 0 or (bars[j]["m"] - 570) // 5 != (bars[j - 1]["m"] - 570) // 5
            ref = {"C": None, "C2": None}
            if new:
                f5 = five_min(hist + ([(d, bars[:j])] if j else []))
                s5 = sig5(f5)
                sc, s2, lo_, hi_ = s5[-1]
                for nm, s in (("C", sc), ("C2", s2)):
                    if s:
                        ref[nm] = (s, lo_ - PAD_C if s > 0 else hi_ + PAD_C)
            for nm in ("C", "C2"):
                ncmp[nm + " minutes"] += 1
                if PLAN[d][nm].get(j) != ref[nm]:
                    bad[nm + " minutes"] += 1
    print("(0) CAUSAL CHECK on %d random trade days (seed %d): A's LBR/RSI recomputed from the closes of earlier"
          " sessions only and its first-hour range from bars before 10:30 only; B's range from the 09:45-09:59 bars"
          " only; every A / B entry at or after its live minute; C / C2 signal and raw stop at every minute recomputed"
          " from the raw 1-minute bars of the %d previous sessions plus today's bars before that minute:" % (
              len(samp), SEED, NHIST))
    for key in sorted(ncmp):
        print("   %-16s compared %6d, mismatches %d" % (key, ncmp[key], bad[key]))
    nbad = sum(bad.values())
    print("   -> %s" % ("SAME everywhere" if nbad == 0 else "FAILED CHECK"))
    arm = Counter()
    for D in DAYS:
        p = PLAN[D["d"]]
        if p["A"] is not None:
            arm["A long armed" if p["A"]["up"] is not None else "A short armed"] += 1
        if lbr[D["d"]] is None:
            arm["A no value"] += 1
        if p["B"] is not None:
            arm["B armed"] += 1
        arm["C signal minutes"] += len(p["C"])
        arm["C2 signal minutes"] += len(p["C2"])
    print("   Setup counts over %d trade days: %s" % (len(DAYS), ", ".join("%s %d" % kv for kv in sorted(arm.items()))))
    if nbad:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    sys.stdout.flush()

    # ---------------- baselines (batch 145 engine)
    spec = ((JB1, 100.0),)
    bjobs = [("JB1-V7", m, spec, "live", None) for m in (1, 2)] + [("JB1-NOGATE", m, spec, "off", None) for m in (1, 2)]
    res = b145.run_all(bjobs, procs)

    # ---------------- the eight lines
    R = {}
    for ln in LINES:
        su = ln.split("-")[0]
        take_on = not ln.endswith("-NT")
        for mult in (1, 2):
            rows = []
            for D in DAYS:
                d, bars, F = D["d"], D["B"], D["F"]
                p = PLAN[d]
                if su in ("A", "B"):
                    if p[su] is None:
                        continue
                    rows += sim_day(d, bars, F, mult, take_on, False, so=p[su])
                else:
                    if not p[su]:
                        continue
                    rows += sim_day(d, bars, F, mult, take_on, True, mkt=p[su])
            R[(ln, mult)] = rows
    for bname in BASES:
        for mult in (1, 2):
            R[(bname, mult)] = res[(bname, mult)]
    names = list(BASES) + list(LINES)

    # ---------------- (1) results
    print("(1) RESULTS. $ a day counts every trade day (no-trade days $0). maxDD = max drawdown of the daily cumulative"
          " P&L. t = per-trade t (information). -NT = no +$100 take. JB-1: batch 145's engine (gate live / off).")
    print(HDR)
    for nm in names:
        for tag in ("FULL", "IS", "OOS"):
            print(mline(nm, tag, summ(R[(nm, 1)], dates, masks[tag])))
            print(mline("", tag + " 2x", summ(R[(nm, 2)], dates, masks[tag])))
        print()
    sys.stdout.flush()

    # ---------------- (2) years
    yrs = sorted(set(d.year for d in dates))
    print("(2) PER CALENDAR YEAR, total $ (trades) at 1x | at 2x")
    print("%-11s " % "" + " ".join("%17s" % y for y in yrs))
    for nm in names:
        c1, k1 = years(R[(nm, 1)])
        c2, _ = years(R[(nm, 2)])
        print("%-11s " % nm + " ".join("%+7.0f(%4d)" % (c1[y], k1[y]) + "     " for y in yrs))
        print("%-11s " % "  2x" + " ".join("%+7.0f      " % c2[y] + "     " for y in yrs))
    print()

    # ---------------- (3) exits
    print("(3) EXIT MIX (1x, full), median shares, worst and best trade")
    for nm in names:
        rr = R[(nm, 1)]
        if nm in BASES:
            mix = Counter(r[5] for r in rr)
            shs = ""
        else:
            mix = Counter(r[4] for r in rr)
            shs = " | median shares %d" % int(np.median([r[6] for r in rr])) if rr else ""
        print("   %-11s %s%s | worst trade $%+.2f | best $%+.2f" % (nm, dict(mix), shs,
                                                                   min((r[3] for r in rr), default=0),
                                                                   max((r[3] for r in rr), default=0)))
    print()
    sys.stdout.flush()

    # ---------------- (4) pass rule
    ref1 = summ(R[("JB1-V7", 2)], dates, masks["OOS"])
    rng2 = np.random.default_rng(SEED)
    refd = b108.daily(R[("JB1-V7", 2)], dates)
    print("(4) FROZEN PASS RULE (batch 146's) vs JB1-V7 (all at 2x costs, OOS): P1 $/day > JB1-V7's %+.2f; P2 total"
          " > 0; P3 maxDD <= JB1-V7's %.0f; P4 positive in >= 3 of the 4 OOS years; P5 >= 100 OOS trades. Boot = share"
          " of 1,000 block draws (20 days) of the OOS daily difference vs JB1-V7 with the line ahead (information)." % (
              ref1["mean"], ref1["dd"]))
    print("%-11s %6s %9s %9s %8s %6s %-28s | %-5s | %5s | %s" % ("", "OOS n", "$/day 2x", "total 2x", "DD 2x", "t 2x",
                                                                "years + (2023..2026)", "pass", "boot", "failing"))
    c2r, _ = years(R[("JB1-V7", 2)])
    print("%-11s %6d %+9.2f %+9.0f %8.0f %+6.2f %-28s | %-5s |" % (
        "JB1-V7", ref1["n"], ref1["mean"], ref1["tot"], ref1["dd"], ref1["t"],
        " ".join("%+.0f" % c2r[y] for y in OOS_YEARS), "base"))
    verdict = {}
    for nm in ["JB1-NOGATE"] + list(LINES):
        m2 = summ(R[(nm, 2)], dates, masks["OOS"])
        c2, _ = years(R[(nm, 2)])
        npos = sum(1 for y in OOS_YEARS if c2[y] > 0)
        bs = b108.boot_share((b108.daily(R[(nm, 2)], dates) - refd)[masks["OOS"]], rng2)
        fails = []
        if not m2["mean"] > ref1["mean"]:
            fails.append("P1")
        if not m2["tot"] > 0:
            fails.append("P2")
        if not m2["dd"] <= ref1["dd"] + 1e-9:
            fails.append("P3")
        if npos < 3:
            fails.append("P4")
        if m2["n"] < 100:
            fails.append("P5 (too few to judge)")
        verdict[nm] = fails
        print("%-11s %6d %+9.2f %+9.0f %8.0f %+6.2f %-28s | %-5s | %5.3f | %s" % (
            nm, m2["n"], m2["mean"], m2["tot"], m2["dd"], m2["t"], " ".join("%+.0f" % c2[y] for y in OOS_YEARS),
            ("PASS" if not fails else "FAIL") if nm in LINES else "info", bs, ", ".join(fails) or "-"))
    print("   IS at 2x, information: " + "; ".join("%s $/day %+.2f" % (nm, summ(R[(nm, 2)], dates, masks["IS"])["mean"])
                                                  for nm in names))
    print("   HANDOVER research gates, information only (not part of batch 146's rule): G1 full-period per-trade t >= 3"
          " at 1x; G2 OOS total > 0 with t >= 2 at 1x.")
    for nm in LINES:
        mf = summ(R[(nm, 1)], dates, masks["FULL"])
        mo = summ(R[(nm, 1)], dates, masks["OOS"])
        print("   %-11s G1 t %+5.2f %-9s | G2 OOS total %+8.0f t %+5.2f %s" % (
            nm, mf["t"], "would pass" if mf["t"] >= 3 else "would fail", mo["tot"], mo["t"],
            "would pass" if (mo["tot"] > 0 and mo["t"] >= 2) else "would fail"))
    print()

    # ---------------- (5) recent days, for eyeballing
    print("(5) Setups and 1x trades with the take on the last 3 trade days in the data")
    for D in DAYS[-3:]:
        d, bars = D["d"], D["B"]
        hm = lambda j: "%02d:%02d" % (bars[j]["m"] // 60, bars[j]["m"] % 60)  # noqa: E731
        pa, pb = PLAN[d]["A"], PLAN[d]["B"]
        print("   %s A: LBR/RSI %s -> %s | B: range %s" % (
            d, "%.1f" % lbr[d] if lbr[d] is not None else "none",
            "no setup" if pa is None else ("buy stop %.2f stop %.2f" % (pa["up"], pa["S_up"]) if pa["up"] is not None
                                           else "sell stop %.2f stop %.2f" % (pa["dn"], pa["S_dn"])),
            "none" if pb is None else "%.2f-%.2f" % (pb["L"], pb["H"])))
        for nm in ("A", "B", "C", "C2"):
            for r in [r for r in R[(nm, 1)] if r[0] == d]:
                print("      %-3s %s %s %d @%.2f stop %.2f -> %.2f %s $%+.2f" % (
                    nm, hm(r[1]), "long" if r[2] > 0 else "short", r[6], r[5], r[7], r[8], r[4], r[3]))
    print()
    passed = [v for v in LINES if not verdict[v]]
    print("(6) VERDICT: %s. Lines judged: %d (plus the programme's earlier tries on the same history)." % (
        ("PASS: " + ", ".join(passed)) if passed else "no line passes", len(LINES)))
    print("   Nothing is approved by this batch; any use in window 5 is a new card (shadow first) that Jose or Major"
          " decide.")


if __name__ == "__main__":
    main(smoke=bool(os.environ.get("B147_SMOKE")))
