"""Batch 146: ENTRIES ON THE WATCHER'S V2 TREND TURNS vs JB-1. Pre-registration: research/batch146_prereg.md (committed
and pushed before this code ran). Jose, Wed 16 Dec 2026 after the close: "backtest the V2 trend turn entries first".
Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/ (the V2 code is
IMPORTED from trader-desk/trend_watcher.py, never edited), research/jb1_bb.py, a card or a scheduled task.
Results go to trader/research/ (outside git).

Variants (fixed in the pre-registration): V2I-M, V2I-P, V2D-M, V2I-M-G. Baselines: JB1-V7 and JB1-NOGATE from batch
145's engine (run_batch145.run_job) unchanged.
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch146.py > trader/research/batch146_out.txt
       B146_SMOKE=1 ... (a few months, crash check only)
"""
import datetime as dt
import math
import multiprocessing as mp
import os
import random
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
import trend_watcher as tw  # noqa: E402

b137, b108, b107, b139, b115 = b145.b137, b145.b108, b145.b107, b145.b139, b145.b115
JB1 = b145.JB1
SEED = 146
COST = 0.01                      # per share per side at 1x (batch 145)
RISK, DAY_LIMIT = 100.0, 750.0
TAKE = 100.0
MAXP, MINP = 0.004, 0.001        # stop distance cap / floor (share of entry)
PAD = 0.05                       # beyond the pivot
NO_ENTRY_FROM = 930              # 15:30
FLAT_M = 954                     # 15:54
PULL_WIN = 30
EMA_N = 20
IS_P = b145.IS_P
OOS_P = b145.OOS_P
OOS_YEARS = (2023, 2024, 2025, 2026)
NCHK, NCHK_GAP = 40, 10
VARIANTS = ("V2I-M", "V2I-P", "V2D-M", "V2I-M-G")
BASES = ("JB1-V7", "JB1-NOGATE")
TRUTH = {"INT": (0.25, 15), "DAY": (0.50, 45)}


# ---------------------------------------------------------------- V2 (the live code)

def v2_calls(bars, adr):
    """Exactly v2_read's computation on these bars: {INT: [+1/-1/0 per bar], DAY: [...]}."""
    c = [x["c"] for x in bars]
    st = tw.v2_supertrend(bars, *tw.V2_ST)
    A = tw.v2_atr5(bars)
    out = {}
    for lvl, (frac, k, b_, G) in tw.V2_ZZ.items():
        out[lvl] = tw.v2_hold(tw.v2_zz(c, A, frac * adr, k, b_, G), st)
    return out


def v2_brute(bars, adr):
    """Point in time by brute force: the call at bar i = last value of the computation on bars 0..i."""
    out = {"INT": [], "DAY": []}
    for i in range(len(bars)):
        v = v2_calls(bars[:i + 1], adr)
        for lvl in out:
            out[lvl].append(v[lvl][-1])
    return out


def gap_day(bars):
    """A 5-minute bucket (not the day's last) whose clock-last minute has no bar: v2_atr5 revises it later."""
    ms = set(x["m"] for x in bars)
    ks = sorted(set((x["m"] - 570) // 5 for x in bars))
    return any((570 + 5 * k + 4) not in ms for k in ks[:-1])


def day_work(args):
    """Per trade day: point-in-time calls, whole-day calls, truth legs."""
    d, bars, adr = args
    full = v2_calls(bars, adr)
    gap = gap_day(bars)
    if gap:
        br = v2_brute(bars, adr)
        pit = {"INT": full["INT"], "DAY": br["DAY"]}
    else:
        pit = full
    tb = [{"c": x["c"], "m": x["m"], "hm": "%02d:%02d" % (x["m"] // 60, x["m"] % 60)} for x in bars]
    legs = {}
    for lvl, (frac, dmin) in TRUTH.items():
        legs[lvl] = [(g["a"], g["b"], g["d"]) for g in tw.truth_legs(tb, frac * adr, dmin)]
    return d, {"pit": pit, "full": full, "gap": gap, "legs": legs}


def check_work(args):
    d, bars, adr, used = args
    br = v2_brute(bars, adr)
    bad = {lvl: sum(1 for a, b in zip(br[lvl], used[lvl]) if a != b) for lvl in ("INT", "DAY")}
    return d, len(bars), bad


# ---------------------------------------------------------------- the simulator (batch 108's fill order)

def cents_stop(S, side):
    return math.floor(S * 100 + 1e-9) / 100.0 if side > 0 else math.ceil(S * 100 - 1e-9) / 100.0


def turns_of(call):
    out, prev = [], 0
    for j, v in enumerate(call):
        if v != prev and v != 0:
            out.append((j, v))
        prev = v
    return out


def pivots(bars, turns):
    """{turn bar j: pivot price}: lowest low (UP) / highest high (DOWN) from the previous turn bar (or bar 0) to j."""
    out, k0 = {}, 0
    for j, s in turns:
        w = bars[k0:j + 1]
        out[j] = min(x["l"] for x in w) if s > 0 else max(x["h"] for x in w)
        k0 = j
    return out


def lateness(legs, bars, e, P, side):
    """('with', minutes from pivot, share done) | ('against',) | ('none',) for an entry at bar e, price P."""
    g = next((x for x in legs if x[0] < e <= x[1]), None) or next((x for x in legs if x[0] == e), None)
    if g is None:
        return ("none",)
    a, b, d = g
    if d != side:
        return ("against",)
    mv = abs(bars[b]["c"] - bars[a]["c"])
    done = d * (P - bars[a]["c"]) / mv if mv > 0 else float("nan")
    return ("with", bars[e]["m"] - bars[a]["m"], done)


def sim_day(d, bars, F, entries, exits, mult, gate=None):
    """entries: {entry bar: (side, pivot)}; exits: {bar: new call side} (signal exit at that bar's open).
    Returns rows (d, entry bar, side, pnl, why, P, q, S, x)."""
    rows = []
    pos = None
    realised = 0.0
    cost = COST * mult
    n = len(bars)

    def close(j, x, why):
        nonlocal pos, realised
        s, P, q = pos["s"], pos["P"], pos["q"]
        p = s * (x - P) * q - 2 * cost * q
        realised += p
        rows.append((d, pos["e"], s, p, why, P, q, pos["S"], x))
        pos = None

    for j in range(n):
        b = bars[j]
        if pos is not None:
            if j == F:
                close(j, b["o"], "flat")
            elif j > pos["e"]:
                if j in exits and exits[j] != pos["s"]:
                    close(j, b["o"], "signal")
                elif pos["s"] * (b["o"] - pos["S"]) <= 0:
                    close(j, b["o"], "stop")
                elif pos["s"] * (b["o"] - pos["tk"]) >= 0:
                    close(j, b["o"], "take")
        if j >= F:
            break
        if pos is None and j in entries and b["m"] < NO_ENTRY_FROM:
            side, piv = entries[j]
            if max(0.0, -realised) + RISK <= DAY_LIMIT and (gate is None or gate(j, side)):
                P = b["o"]
                dist = side * (P - (piv - side * PAD))
                dist = min(max(dist, MINP * P), MAXP * P)
                S = cents_stop(P - side * dist, side)
                q = int(math.floor(RISK / abs(P - S) + 1e-9))
                if q >= 1:
                    pos = {"s": side, "P": P, "S": S, "q": q, "e": j, "tk": P + side * TAKE / q}
        if pos is not None:
            s = pos["s"]
            if (s > 0 and b["l"] <= pos["S"]) or (s < 0 and b["h"] >= pos["S"]):
                close(j, pos["S"], "stop")
            elif (s > 0 and b["h"] >= pos["tk"]) or (s < 0 and b["l"] <= pos["tk"]):
                close(j, pos["tk"], "take")
    if pos is not None:
        close(n - 1, bars[-1]["c"], "end")
    return rows


def plan_day(variant, bars, W, ema, rt=None, D=None):
    """(entries, exits, gate) for one variant on one day."""
    lvl = "DAY" if variant == "V2D-M" else "INT"
    call = W["pit"][lvl]
    turns = turns_of(call)
    piv = pivots(bars, turns)
    n = len(bars)
    exits = {j + 1: s for j, s in turns if j + 1 < n}
    entries = {}
    if variant in ("V2I-M", "V2D-M", "V2I-M-G"):
        for j, s in turns:
            if j + 1 < n:
                entries[j + 1] = (s, piv[j])
    elif variant == "V2I-P":
        for j, s in turns:
            for q in range(j + 1, n - 1):
                if bars[q]["m"] > bars[j]["m"] + PULL_WIN or call[q] != s:
                    break
                e = ema[q]
                if (s > 0 and bars[q]["l"] <= e and bars[q]["c"] > e) or (s < 0 and bars[q]["h"] >= e and bars[q]["c"] < e):
                    entries.setdefault(q + 1, (s, piv[j]))
                    break
    gate = None
    if variant == "V2I-M-G":
        def gate(j, side):
            return bool(rt.day_dir(D, bars[j]["t"], side))
    return entries, exits, gate


# ---------------------------------------------------------------- measures

def in_(d, p):
    return p[0] <= d <= p[1]


def summ(rows, dates, mask):
    m = b145.measures(rows, dates, mask)
    sel = set(np.array(dates)[mask])
    rr = [r for r in rows if r[0] in sel]
    n = len(rr)
    m["n"] = n
    m["win"] = 100.0 * sum(1 for r in rr if r[3] > 0) / n if n else 0.0
    m["avg"] = sum(r[3] for r in rr) / n if n else 0.0
    m["nl"] = sum(1 for r in rr if r[2] > 0)
    m["ns"] = n - m["nl"]
    m["tl"] = sum(r[3] for r in rr if r[2] > 0)
    m["ts"] = sum(r[3] for r in rr if r[2] < 0)
    return m


HDR = "%-11s %-6s | %5s %6s %8s %8s %6s %6s %7s %9s | %5s %8s %5s %8s" % (
    "", "", "n", "win%", "$/trade", "$/day", ">=+200", "<=-200", "maxDD", "total $", "longs", "$", "shrts", "$")


def mline(name, tag, m):
    return "%-11s %-6s | %5d %5.1f%% %+8.2f %+8.2f %5.1f%% %5.1f%% %7.0f %+9.0f | %5d %+8.0f %5d %+8.0f" % (
        name, tag, m["n"], m["win"], m["avg"], m["mean"], 100 * m["ge"], 100 * m["le"], m["dd"], m["tot"],
        m["nl"], m["tl"], m["ns"], m["ts"])


def years(rows):
    c = Counter()
    k = Counter()
    for r in rows:
        c[r[0].year] += r[3]
        k[r[0].year] += 1
    return c, k


def med(xs):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    h = len(xs) // 2
    return xs[h] if len(xs) % 2 else (xs[h - 1] + xs[h]) / 2.0


def late_line(name, L):
    w = [x for x in L if x[0] == "with"]
    a = sum(1 for x in L if x[0] == "against")
    no = sum(1 for x in L if x[0] == "none")
    n = len(L) or 1
    return "%-11s entries %5d | with the true leg %5.1f%% (median %5.1f min from the pivot, median %5.1f%% of the leg" \
           " done, quartiles %5.1f%%..%5.1f%%) | against %5.1f%% | no leg %5.1f%%" % (
               name, len(L), 100.0 * len(w) / n, med([x[1] for x in w]), 100 * med([x[2] for x in w]),
               100 * (np.percentile([x[2] for x in w], 25) if w else float("nan")),
               100 * (np.percentile([x[2] for x in w], 75) if w else float("nan")), 100.0 * a / n, 100.0 * no / n)


# ---------------------------------------------------------------- main

def main(smoke=False):
    procs = int(os.environ.get("B146_PROCS", "3"))
    lo, hi = (dt.date(2022, 10, 1), dt.date(2023, 3, 31)) if smoke else (None, None)
    DAYS, cards, ngate, G, trend, DR = b137.prepare(lo, hi)
    rt = b137.RT(trend, DR)
    base = b115.live_gate(G)
    b145.STATE.update(DAYS=DAYS, cards=cards, live=b139.arm_gate(base, rt, "LIVE146", {JB1}, set()),
                      g144=b139.arm_gate(ngate, rt, "G4BASE146", {JB1}, set()))
    days = _LOADED["days"]
    srt = sorted(days)
    dates = [D["d"] for D in DAYS]
    masks = {"FULL": np.ones(len(dates), bool), "IS": np.array([in_(d, IS_P) for d in dates]),
             "OOS": np.array([in_(d, OOS_P) for d in dates])}
    print("Batch 146: entries on the Watcher's V2 trend turns vs JB-1. Trade days %d (%s..%s); IS %d days"
          " (2016-04-01..2022-12-31), OOS %d days (2023-01-01..2026-12-10). Pre-registered in"
          " research/batch146_prereg.md (commit b7ba4de). Seed %d. V2 code imported from trader-desk/trend_watcher.py"
          " (V2_ST %s, V2_ZZ %s)." % (len(DAYS), dates[0], dates[-1], int(masks["IS"].sum()), int(masks["OOS"].sum()),
                                     SEED, tw.V2_ST, tw.V2_ZZ))
    sys.stdout.flush()

    # ADR20 and EMA20 (continuous)
    rngs = {d: max(x["h"] for x in days[d]) - min(x["l"] for x in days[d]) for d in srt}
    pos = {d: k for k, d in enumerate(srt)}
    adr = {}
    for d in dates:
        k = pos[d]
        prev = [rngs[srt[i]] for i in range(max(0, k - 20), k)]
        adr[d] = sum(prev) / len(prev) if len(prev) == 20 else None
    want = set(dates)
    ema, e = {}, None
    al = 2.0 / (EMA_N + 1)
    for d in srt:
        arr = []
        for x in days[d]:
            e = x["c"] if e is None else e + al * (x["c"] - e)
            arr.append(e)
        if d in want:
            ema[d] = arr
    noadr = [d for d in dates if adr[d] is None]
    if noadr:
        print("days without ADR20 (left out of the V2 variants): %s" % noadr)

    # per-day V2 work
    jobs = [(D["d"], D["B"], adr[D["d"]]) for D in DAYS if adr[D["d"]] is not None]
    ctx = mp.get_context("fork")
    with ctx.Pool(procs) as pool:
        W = dict(pool.imap_unordered(day_work, jobs, chunksize=8))

    # ---------------- (0) causal check
    gd = sorted(d for d in W if W[d]["gap"])
    ng = sorted(d for d in W if not W[d]["gap"])
    rng = random.Random(SEED)
    samp = rng.sample(gd, min(NCHK_GAP, len(gd)))
    samp += rng.sample(ng, min(NCHK - len(samp), len(ng)))
    Dby = {D["d"]: D for D in DAYS}
    cj = [(d, Dby[d]["B"], adr[d], W[d]["pit"]) for d in sorted(samp)]
    with ctx.Pool(procs) as pool:
        chk = sorted(pool.imap_unordered(check_work, cj))
    bad_tot = sum(b["INT"] + b["DAY"] for _, _, b in chk)
    print("(0) CAUSAL CHECK: %d sessions (%d with a gap bucket), every minute, the calls used by the simulation vs a"
          " brute-force recomputation on the bars closed by then (bars 0..i):" % (len(chk), sum(1 for d, _, _ in chk
                                                                                             if W[d]["gap"])))
    for d, n, b in chk:
        print("   %s %s %3d bars: INT mismatches %d, DAY mismatches %d" % (d, "gap" if W[d]["gap"] else "   ", n,
                                                                         b["INT"], b["DAY"]))
    print("   -> %s (%d minutes compared, %d mismatches)" % ("SAME at every minute" if bad_tot == 0 else "FAILED CHECK",
                                                             sum(n for _, n, _ in chk) * 2, bad_tot))
    # repainting size
    rp = {lvl: [0, 0, 0] for lvl in ("INT", "DAY")}
    for d, w in W.items():
        for lvl in rp:
            dif = sum(1 for a, b in zip(w["full"][lvl], w["pit"][lvl]) if a != b)
            if dif:
                rp[lvl][0] += 1
                rp[lvl][1] += dif
            if turns_of(w["full"][lvl]) != turns_of(w["pit"][lvl]):
                rp[lvl][2] += 1
    print("   Repainting of the whole-day replay vs point in time, over %d days (%d gap days): INT %d days / %d minutes"
          " differ (turns differ on %d days); DAY %d days / %d minutes differ (turns differ on %d days)." % (
              len(W), len(gd), rp["INT"][0], rp["INT"][1], rp["INT"][2], rp["DAY"][0], rp["DAY"][1], rp["DAY"][2]))
    if bad_tot:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    sys.stdout.flush()

    # ---------------- baselines (batch 145 engine)
    spec = ((JB1, 100.0),)
    bjobs = [("JB1-V7", m, spec, "live", None) for m in (1, 2)] + [("JB1-NOGATE", m, spec, "off", None) for m in (1, 2)]
    res = b145.run_all(bjobs, procs)

    # ---------------- V2 variants
    R = {}
    LATE = {}
    for v in VARIANTS:
        for mult in (1, 2):
            rows, late = [], []
            for D in DAYS:
                d = D["d"]
                if d not in W:
                    continue
                bars = D["B"]
                F = next((i for i, b in enumerate(bars) if b["m"] >= FLAT_M), len(bars))
                ent, ex, gate = plan_day(v, bars, W[d], ema[d], rt, D)
                rr = sim_day(d, bars, F, ent, ex, mult, gate)
                rows += rr
                if mult == 1:
                    for r in rr:
                        late.append((d, r[1], r[2],
                                     lateness(W[d]["legs"]["INT"], bars, r[1], r[5], r[2]),
                                     lateness(W[d]["legs"]["DAY"], bars, r[1], r[5], r[2])))
            R[(v, mult)] = rows
            if mult == 1:
                LATE[v] = late
    for bname in BASES:
        for mult in (1, 2):
            R[(bname, mult)] = res[(bname, mult)]
        late = []
        for r in res[(bname, 1)]:
            d, e, s = r[0], r[4][2], r[2]
            if d not in W:
                continue
            bars = Dby[d]["B"]
            P = bars[e]["o"]
            late.append((d, e, s, lateness(W[d]["legs"]["INT"], bars, e, P, s),
                         lateness(W[d]["legs"]["DAY"], bars, e, P, s)))
        LATE[bname] = late
    names = list(BASES) + list(VARIANTS)

    # ---------------- (1) results
    print("(1) RESULTS. $ a day counts every trade day (no-trade days $0). maxDD = max drawdown of the daily cumulative"
          " P&L. V2 variants: this batch's simulator; JB-1: batch 145's engine (run_batch145.run_job, gate live / off).")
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
    print("(3) EXIT MIX (1x, full) and worst trade")
    for nm in names:
        rr = R[(nm, 1)]
        if nm in BASES:
            mix = Counter(r[5] for r in rr)
        else:
            mix = Counter(r[4] for r in rr)
        print("   %-11s %s | worst trade $%+.2f | best $%+.2f" % (nm, dict(mix), min((r[3] for r in rr), default=0),
                                                                max((r[3] for r in rr), default=0)))
    print()

    # ---------------- (4) lateness
    print("(4) LATENESS vs the Watcher diary's TRUE legs (hindsight answer key; INT R 0.25 x ADR20, legs 15+ min). 'Done'"
          " = share of the leg's pivot-to-pivot move already made at the entry price. JB-1 entry price = entry bar open.")
    for per, pm in (("OOS", OOS_P), ("FULL", (dt.date(2000, 1, 1), dt.date(2099, 1, 1)))):
        print("  %s, INT legs:" % per)
        for nm in names:
            print("   " + late_line(nm, [x[3] for x in LATE[nm] if in_(x[0], pm)]))
        print("  %s, DAY legs (R 0.50 x ADR20, 45+ min), information:" % per)
        for nm in names:
            print("   " + late_line(nm, [x[4] for x in LATE[nm] if in_(x[0], pm)]))
    # $ by lateness bucket (INT, OOS, 1x)
    print("  OOS $ per trade by INT lateness bucket (1x):")
    for nm in names:
        rr = R[(nm, 1)]
        key = (lambda r: (r[0], r[4][2])) if nm in BASES else (lambda r: (r[0], r[1]))
        pnl = {key(r): r[3] for r in rr}
        bk = {"with <50% done": [], "with 50-80%": [], "with >=80%": [], "against": [], "no leg": []}
        for d, e, s, li, _ld in LATE[nm]:
            if not in_(d, OOS_P):
                continue
            p = pnl.get((d, e))
            if p is None:
                continue
            if li[0] == "with":
                k = "with <50% done" if li[2] < 0.5 else ("with 50-80%" if li[2] < 0.8 else "with >=80%")
            elif li[0] == "against":
                k = "against"
            else:
                k = "no leg"
            bk[k].append(p)
        print("   %-11s " % nm + " | ".join("%s n %d $%+.2f" % (k, len(v), (sum(v) / len(v)) if v else 0.0)
                                            for k, v in bk.items()))
    print()
    sys.stdout.flush()

    # ---------------- (5) pass rule
    ref1 = summ(R[("JB1-V7", 2)], dates, masks["OOS"])
    rng2 = np.random.default_rng(SEED)
    refd = b108.daily(R[("JB1-V7", 2)], dates)
    print("(5) FROZEN PASS RULE vs JB1-V7 (all at 2x costs, OOS): P1 $/day > JB1-V7's %+.2f; P2 total > 0; P3 maxDD <="
          " JB1-V7's %.0f; P4 positive in >= 3 of the 4 OOS years; P5 >= 100 OOS trades. Boot = share of 1,000 block"
          " draws (20 days) of the OOS daily difference vs JB1-V7 with the variant ahead (information)." % (
              ref1["mean"], ref1["dd"]))
    print("%-11s %6s %9s %9s %8s %-24s | %-5s | %5s | %s" % ("", "OOS n", "$/day 2x", "total 2x", "DD 2x",
                                                            "years + (2023..2026)", "pass", "boot", "failing"))
    c2r, _ = years(R[("JB1-V7", 2)])
    print("%-11s %6d %+9.2f %+9.0f %8.0f %-24s | %-5s |" % ("JB1-V7", ref1["n"], ref1["mean"], ref1["tot"], ref1["dd"],
                                                           " ".join("%+.0f" % c2r[y] for y in OOS_YEARS), "base"))
    verdict = {}
    for nm in ["JB1-NOGATE"] + list(VARIANTS):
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
        print("%-11s %6d %+9.2f %+9.0f %8.0f %-24s | %-5s | %5.3f | %s" % (
            nm, m2["n"], m2["mean"], m2["tot"], m2["dd"], " ".join("%+.0f" % c2[y] for y in OOS_YEARS),
            ("PASS" if not fails else "FAIL") if nm in VARIANTS else "info", bs, ", ".join(fails) or "-"))
    print("   IS at 2x, information: " + "; ".join("%s $/day %+.2f" % (nm, summ(R[(nm, 2)], dates, masks["IS"])["mean"])
                                                  for nm in names))
    print()

    # ---------------- (6) recent days, for eyeballing
    print("(6) V2 INT / DAY point-in-time turns and V2I-M trades on the last 3 trade days in the data")
    for D in DAYS[-3:]:
        d = D["d"]
        if d not in W:
            continue
        bars = D["B"]
        hm = lambda j: "%02d:%02d" % (bars[j]["m"] // 60, bars[j]["m"] % 60)  # noqa: E731
        for lvl in ("INT", "DAY"):
            print("   %s %s turns: %s" % (d, lvl, ", ".join("%s %s" % (hm(j), "UP" if s > 0 else "DOWN")
                                                          for j, s in turns_of(W[d]["pit"][lvl])) or "none"))
        for r in [r for r in R[("V2I-M", 1)] if r[0] == d]:
            print("      V2I-M %s %s %d @%.2f stop %.2f -> %.2f %s $%+.2f" % (hm(r[1]), "long" if r[2] > 0 else "short",
                                                                         r[6], r[5], r[7], r[8], r[4], r[3]))
    print()
    passed = [v for v in VARIANTS if not verdict[v]]
    print("(7) VERDICT: %s. Variants judged: %d (plus the programme's earlier tries on the same history)." % (
        ("PASS: " + ", ".join(passed)) if passed else "no V2 variant passes", len(VARIANTS)))
    print("   Nothing is approved by this batch; any live use is a new card (shadow first) that Jose or Major decide.")


if __name__ == "__main__":
    main(smoke=bool(os.environ.get("B146_SMOKE")))
