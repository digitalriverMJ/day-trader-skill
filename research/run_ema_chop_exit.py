"""EMA cards choppy-day exit tests (three tests on the batch 148 EMA cards), research only, shadow.
Pre-registration: research/ema_chop_exit_prereg.md (commit ff32c8e, pushed before this code was written).
No orders, no broker calls, no downloads (cached data only), no change to a card, trader-desk/, a live runner or a
scheduled task. Results go to trader/research/ (outside git).

Engine: research/run_batch148.py imported, not edited (series, card events, the simulator's fill order). sim_x below
is batch 148's sim_day with three switches (take on/off from a bar, take distance, first stop ends the line's day);
with the switches neutral it must give batch 148's trades exactly (checked first).

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_ema_chop_exit.py > trader/research/ema_chop_exit_out.txt
       ECX_SMOKE=1 ... (2022-10..2023-03 only, checks and counts only, no $)
"""
import bisect
import csv
import datetime as dt
import math
import multiprocessing as mp
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import run_batch148 as b  # noqa: E402
import desk_index as dix  # noqa: E402

PREREG = "ff32c8e"
SEED = 20261218
NCTRL = 200
NBOOT = 2000
BLOCK = 20
START, END = dt.date(2016, 4, 1), dt.date(2026, 12, 10)
NDAYS148 = 2664
PER = (("dev", dt.date(2016, 4, 1), dt.date(2021, 12, 31)), ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
       ("hold", dt.date(2024, 1, 1), dt.date(2026, 12, 10)))
TS = (600, 630, 660)
COSTS = (0.01, 0.02, 0.03)
JC = 0.02
CARDS = b.CARDS
TYPES = ("CHOP", "TREND", "OTHER")
OUT = os.path.join(REPO, "trader", "research", "ema_chop_exit")
X = {}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


# ---------------------------------------------------------------- the generalised simulator (batch 148's sim_day)

def sim_x(card, d, bars, F, EV, cost, take0, sw_j=None, sw_on=None, dist=None, stop_ends=False):
    """batch 148 sim_day plus: take0 = the +$100 take on from the open; at bar sw_j the take is set to sw_on for
    open and new lines; dist(j) = the take distance for an entry at bar j instead of 100 / shares; stop_ends = no new
    entry after the line's first stop exit of the day."""
    rows = []
    pos = None
    work = None
    realised = 0.0
    ntr = 0
    maxtr = b.MAXTR.get(card, 10 ** 6)
    st = {"on": take0, "stopped": False}

    def settk():
        tk = pos["tko"]
        if st["on"]:
            t1 = pos["tkx"]
            tk = t1 if tk is None else (min(tk, t1) if pos["s"] > 0 else max(tk, t1))
        pos["tk"] = tk

    def close(x, why):
        nonlocal pos, realised
        p = pos["s"] * (x - pos["P"]) * pos["q"] - 2 * cost * pos["q"]
        realised += p
        rows.append((d, pos["j"], pos["s"], p, why, pos["P"], pos["q"], pos["S0"], x, pos["risk"], pos["tk"],
                     pos["cap"], pos["m"]))
        if why == "stop":
            st["stopped"] = True
        pos = None

    def enter(j, P, o, ref, by_stop):
        nonlocal pos, ntr
        if stop_ends and st["stopped"]:
            return False
        side, _k, _lv, S, _u, room, tgtR = o
        m = bars[j]["m"]
        if not b.in_win(card, m) or ntr >= maxtr:
            return False
        if max(0.0, -realised) + b.RISK > b.DAY_LIMIT:
            return False
        if not side * (P - S) > 0 or not side * (ref - S) > 0:
            return False
        q = int(math.floor(b.RISK / abs(ref - S) + 1e-9))
        qbp = int(math.floor(b.BP / P))
        cap = q > qbp
        q = min(q, qbp)
        if q < 1:
            return False
        R = abs(P - S)
        tko = None
        if tgtR:
            tgt = P + side * tgtR * R
            if any(side * (z - P) > 0 and side * (tgt - z) > 0 for z in room):
                return False
            tko = tgt
        tkx = P + side * (b.TAKE / q if dist is None else dist(j))
        pos = {"s": side, "P": P, "q": q, "S": S, "S0": S, "tko": tko, "tkx": tkx, "j": j, "m": m, "risk": q * R,
               "cap": cap, "bystop": by_stop}
        settk()
        ntr += 1
        return True

    for j in range(len(bars)):
        b_ = bars[j]
        m = b_["m"]
        if sw_j is not None and j == sw_j:
            st["on"] = sw_on
            if pos is not None:
                settk()
        evs = EV.get(j, ())
        if pos is not None and j == F:
            close(b_["o"], "flat")
        if j >= F:
            break
        if pos is not None:
            why = None
            for ev in evs:
                if pos["s"] in ev["x"] and why is None:
                    why = ev["x"][pos["s"]]
                sw = ev["sw"].get(pos["s"])
                if sw is not None and sw[1] > pos["m"] and pos["s"] * (sw[0] - pos["S"]) > 0:
                    pos["S"] = sw[0]
            if why is not None:
                close(b_["o"], "signal")
        if pos is not None:
            s = pos["s"]
            if s * (b_["o"] - pos["S"]) <= 0:
                close(b_["o"], "stop")
            elif pos["tk"] is not None and s * (b_["o"] - pos["tk"]) >= 0:
                close(b_["o"], "take")
        for ev in evs:
            o = ev["o"]
            if o is None:
                continue
            if o[1] == "mkt":
                work = None
                if pos is None:
                    enter(j, b_["o"], o, b_["o"], False)
            else:
                work = o if pos is None else None
        if pos is not None:
            work = None
        if pos is None and work is not None:
            if m >= work[4]:
                work = None
            else:
                side, lv = work[0], work[2]
                hit = (b_["h"] >= lv) if side > 0 else (b_["l"] <= lv)
                if hit:
                    P = max(lv, b_["o"]) if side > 0 else min(lv, b_["o"])
                    o = work
                    work = None
                    enter(j, P, o, lv, True)
        if pos is not None:
            s = pos["s"]
            if (s > 0 and b_["l"] <= pos["S"]) or (s < 0 and b_["h"] >= pos["S"]):
                close(pos["S"], "stop")
            elif not (pos["bystop"] and pos["j"] == j) and pos["tk"] is not None and \
                    ((s > 0 and b_["h"] >= pos["tk"]) or (s < 0 and b_["l"] <= pos["tk"])):
                close(pos["tk"], "take")
    if pos is not None:
        close(bars[-1]["c"], "end")
    return rows


# ---------------------------------------------------------------- jobs (fork workers read module globals)

def cfg_args(cfg, d, bars, card):
    """(take0, sw_j, sw_on, dist, stop_ends) for a configuration name."""
    if cfg == "OWN":
        return False, None, None, None, False
    if cfg == "T100":
        return True, None, None, None, False
    if cfg[0] in "AB" and cfg[1:].isdigit():
        T = int(cfg[1:3]) * 60 + int(cfg[3:])
        jT = X["jT"][T][d]
        return (True, jT, False, None, False) if cfg[0] == "A" else (False, jT, True, None, False)
    if cfg in ("S-T100", "S-OWN"):
        return cfg == "S-T100", None, None, None, True
    if cfg in ("K0", "K15"):
        k = X["k0"][card] * (1.5 if cfg == "K15" else 1.0)
        M20, Wd, med = X["M20"][d], X["W"][d], X["RRmed"][d]

        def dist(j):
            mm = bars[j]["m"]
            if mm < 585:
                rr = 1.0
            else:
                i = mm - 570
                rr = Wd[i] / med[i] if med[i] > 0 else 1.0
            return k * M20 * min(2.0, max(0.5, rr))
        return True, None, None, dist, False
    raise ValueError(cfg)


def job(jb):
    card, cfg, cost = jb
    out = {}
    for d in b.G["dates"]:
        bars = b.G["days"][d]
        F = next((i for i, x in enumerate(bars) if x["m"] >= b.FLAT_M), len(bars))
        take0, sw_j, sw_on, dist, se = cfg_args(cfg, d, bars, card)
        out[d] = sim_x(card, d, bars, F, b.G["EV"][card].get(d, {}), cost, take0, sw_j, sw_on, dist, se)
    return jb, out


def job148(jb):
    card, mode, cost = jb
    out = {}
    for d in b.G["dates"]:
        bars = b.G["days"][d]
        F = next((i for i, x in enumerate(bars) if x["m"] >= b.FLAT_M), len(bars))
        out[d] = b.sim_day(card, d, bars, F, b.G["EV"][card].get(d, {}), cost, mode == "T100")
    return jb, out


# ---------------------------------------------------------------- day terms (data up to the decision minute)

def wpath(bars):
    """W[i] = high - low of the bars with minute < 570 + i (i = 0..390); 0 before the first bar."""
    W = np.zeros(391)
    hi, lo = -1e18, 1e18
    k = 0
    for i in range(391):
        m = 570 + i
        while k < len(bars) and bars[k]["m"] < m:
            hi = max(hi, bars[k]["h"])
            lo = min(lo, bars[k]["l"])
            k += 1
        W[i] = hi - lo if k else 0.0
    return W


def close_before(bars, T):
    """close of the bar stamped T-1 (or the last bar before T)."""
    ms = [x["m"] for x in bars]
    k = bisect.bisect_left(ms, T) - 1
    return bars[k]["c"] if k >= 0 else None


def day_terms(days, srt, dates):
    pos = {d: i for i, d in enumerate(srt)}
    rng_ = {d: max(x["h"] for x in days[d]) - min(x["l"] for x in days[d]) for d in srt}
    Wall = {}
    need = set()
    for d in dates:
        i = pos[d]
        need.update(srt[max(0, i - 20):i + 1])
    for d in need:
        Wall[d] = wpath(days[d])
    M20, RRmed, reads, wide = {}, {}, {}, {}
    for d in dates:
        i = pos[d]
        p20 = srt[i - 20:i]
        M20[d] = float(np.median([rng_[p] for p in p20]))
        RRmed[d] = np.median(np.array([Wall[p] for p in p20]), axis=0)
        p14 = srt[i - 14:i]
        p60 = srt[i - 60:i]
        med60 = float(np.median([rng_[p] for p in p60]))
        bars = days[d]
        op = bars[0]["o"]
        orb = [x for x in bars if x["m"] < 600]
        c959 = close_before(bars, 600)
        x_, y_ = 0.05 * M20[d], 0.20 * M20[d]
        odu = min(x["l"] for x in orb) >= op - x_ and c959 >= op + y_
        odd = max(x["h"] for x in orb) <= op + x_ and c959 <= op - y_
        od = odu or odd
        r = {}
        for T in TS:
            ii = T - 570
            W = Wall[d][ii]
            rr = W / RRmed[d][ii] if RRmed[d][ii] > 0 else 1.0
            sig = float(np.mean([abs(close_before(days[p], T) / days[p][0]["o"] - 1) for p in p14]))
            mv = abs(close_before(bars, T) / op - 1)
            calm = rr <= 0.8 and mv < sig
            hot = rr >= 1.25 or mv >= sig
            r[T] = {"calm": calm, "hot": hot, "od": od, "trend": hot or od, "calmr": calm and not od}
            wide[(d, T)] = W >= med60
        reads[d] = r
    return M20, RRmed, Wall, reads, wide


def day_labels(days):
    """The desk's reference scorer (scratchpad emachop_score.py): sessions 2016-04-01..2026-12-10."""
    keys = [d for d in sorted(days) if START <= d <= END]
    ohlc = {d: (days[d][0]["o"], max(x["h"] for x in days[d]), min(x["l"] for x in days[d]), days[d][-1]["c"])
            for d in keys}
    lab = {}
    for i, d in enumerate(keys):
        o, h, lo, c = ohlc[d]
        r = h - lo
        if r <= 0:
            lab[d] = "OTHER"
            continue
        chop = abs(c - o) / r <= 0.30 and lo + 0.2 * r <= c <= lo + 0.8 * r
        prev = [ohlc[k][1] - ohlc[k][2] for k in keys[max(0, i - 60):i]]
        med = float(np.median(prev)) if len(prev) >= 60 else None
        trend = med is not None and r >= med and (c >= lo + 0.9 * r or c <= lo + 0.1 * r)
        lab[d] = "CHOP" if chop else ("TREND" if trend else "OTHER")
    return lab


# ---------------------------------------------------------------- measures

def per_mask(dates, lo, hi):
    return np.array([lo <= d <= hi for d in dates])


def tstat(a):
    return b.tstat(a)


def daily_of(rows_by_day, dates):
    return np.array([sum(r[3] for r in rows_by_day.get(d, ())) for d in dates])


def boot_t(a, rng):
    """mean / its moving-block bootstrap standard error (blocks of BLOCK sessions, NBOOT resamples)."""
    N = len(a)
    nb = -(-N // BLOCK)
    starts = rng.integers(0, N - BLOCK + 1, size=(NBOOT, nb))
    idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(NBOOT, -1)[:, :N]
    se = float(a[idx].mean(axis=1).std(ddof=1))
    return float(a.mean() / se) if se > 0 else 0.0


def summ(a, rows):
    n = len(rows)
    won = 100.0 * sum(1 for r in rows if r[3] > 0) / n if n else 0.0
    return "n %5d won %4.1f%% total %+9.0f $/day %+7.2f worst day %+7.0f maxDD %7.0f" % (
        n, won, a.sum(), a.mean() if len(a) else 0.0, a.min() if len(a) else 0.0, b.maxdd_arr(a))


def tparse(cfg):
    """'A1030' -> 630."""
    return int(cfg[1:3]) * 60 + int(cfg[3:])


# ---------------------------------------------------------------- main

def main(smoke=False):
    procs = int(os.environ.get("ECX_PROCS", "4"))
    days = b._cached_load()
    srt = sorted(days)
    alld = [d for d in srt if START <= d <= END and not dix.is_early_close(d) and len(days[d]) >= 385
            and days[d][-1]["m"] >= b.FLAT_M]
    if smoke:
        dates = [d for d in alld if dt.date(2022, 10, 1) <= d <= dt.date(2023, 3, 31)]
    else:
        dates = alld
    print("EMA cards choppy-day exit tests (research only, shadow; our own backtest). Prereg"
          " research/ema_chop_exit_prereg.md (commit %s). Trade days %d (%s..%s); batch 148 had %d (%s). Seed %d.%s"
          % (PREREG, len(dates), dates[0], dates[-1], NDAYS148, "SAME" if len(alld) == NDAYS148 else "DIFFERENT",
             SEED, " SMOKE RUN (checks and counts only, no $)." if smoke else ""))
    if len(alld) != NDAYS148:
        print("FAILED CHECK: trade-day count differs from batch 148. STOP.")
        return
    sys.stdout.flush()

    # ---------------- batch 148's series and events (its own code)
    S5, S15, S60 = b.new_series()
    for d in srt:
        for S in (S5, S15, S60):
            S.add(d, days[d])
    prev = {}
    for i, d in enumerate(srt):
        p = srt[i - 1] if i else None
        prev[d] = (max(x["h"] for x in days[p]), min(x["l"] for x in days[p])) if p else (None, None)
    b.G.update(days=days, dates=dates, srt=srt, S=(S5, S15, S60), prev=prev)
    ctx = mp.get_context("fork")
    chunks = [dates[i::procs * 4] for i in range(procs * 4)]
    EVd = {}
    with ctx.Pool(procs) as pool:
        for part in pool.imap_unordered(b.events_job, chunks):
            EVd.update(part)
    b.G["EV"] = {c: {d: EVd[d][c] for d in dates} for c in CARDS}

    # ---------------- day terms, reads, labels
    M20, RRmed, Wall, reads, wide = day_terms(days, srt, dates)
    lab = day_labels(days)
    X.update(M20=M20, RRmed=RRmed, W=Wall, reads=reads)
    X["jT"] = {T: {d: next(i for i, x in enumerate(days[d]) if x["m"] >= T) for d in dates} for T in TS}
    pm = {nm: per_mask(dates, lo, hi) for nm, lo, hi in PER}
    tm = {t: np.array([lab.get(d) == t for d in dates]) for t in TYPES}

    # ---------------- (0) checks
    print("(0) CHECKS")
    jobs = [(c, md, cs) for c in CARDS for md in ("OWN", "T100") for cs in COSTS]
    with ctx.Pool(procs) as pool:
        R148 = dict(pool.imap_unordered(job148, jobs))
        RB = dict(pool.imap_unordered(job, jobs))

    def norm(rows):
        return [tuple(round(v, 9) if isinstance(v, float) else v for v in r) for r in rows]

    bad = sum(1 for jb in jobs for d in dates if norm(R148[jb][d]) != norm(RB[jb][d]))
    print("   Generalised simulator (switches neutral) vs batch 148's sim_day, 8 cards x OWN/T100 x 1/2/3c, every day:"
          " %s" % ("SAME on every trade" if bad == 0 else "FAILED CHECK (%d card-days differ)" % bad))
    csvp = os.path.join(REPO, "trader", "research", "batch148_trades.csv")
    ref = defaultdict(list)
    dset = set(str(d) for d in dates)
    for r in csv.DictReader(open(csvp)):
        if r["date"] in dset:
            ref[(r["card"], r["mode"])].append((r["date"], r["time"], r["direction"], r["entry"], r["exit"],
                                                r["pnl_2c"], r["reason"]))
    rbad = 0
    for c in CARDS:
        parts = []
        for md in ("OWN", "T100"):
            mine = []
            for d in dates:
                for r in RB[(c, md, 0.02)][d]:
                    mine.append((str(r[0]), hm(r[12]), "long" if r[2] > 0 else "short", "%.4f" % r[5],
                                 "%.4f" % r[8], "%.2f" % r[3], r[4]))
            okn = len(mine) == len(ref[(c, md)])
            same = sorted(mine) == sorted(ref[(c, md)])
            tot_m = sum(float(x[5]) for x in mine)
            tot_r = sum(float(x[5]) for x in ref[(c, md)])
            ok = okn and same and abs(tot_m - tot_r) < 0.005
            rbad += 0 if ok else 1
            parts.append("%s %d trades %s" % (md, len(mine), "MATCH" if ok else "MISMATCH (csv %d)" % len(ref[(c, md)])))
        print("   Reproduction vs trader/research/batch148_trades.csv (2c, trade by trade and total $): %-6s %s" % (
            c, "; ".join(parts)))
    if bad or rbad:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print("   -> batch 148's OWN and T100 trades and totals per card reproduced exactly.")
    sys.stdout.flush()

    # ---------------- variants (phase 1: Test 1 flag-every-day runs, Test 3)
    T1 = ["A1000", "A1030", "A1100", "B1000", "B1030", "B1100"]
    jobs2 = [(c, cfg, cs) for c in CARDS for cfg in T1 + ["S-T100", "S-OWN"] for cs in COSTS]
    with ctx.Pool(procs) as pool:
        RV = dict(pool.imap_unordered(job, jobs2))
    RV.update(RB)
    tb = 0
    for c in CARDS:
        for base in ("T100", "OWN"):
            for cs in COSTS:
                for d in dates:
                    rows = RB[(c, base, cs)][d]
                    k = next((i for i, r in enumerate(rows) if r[4] == "stop"), None)
                    tr = rows if k is None else rows[:k + 1]
                    if norm(tr) != norm(RV[(c, "S-" + base, cs)][d]):
                        tb += 1
    print("   Test 3: rule run inside the simulator vs the base's trades dropped after the first stop, every card,"
          " base, cost and day: %s" % ("SAME" if tb == 0 else "FAILED CHECK (%d card-days differ)" % tb))
    if tb:
        print("FAILED CHECK. STOP.")
        return

    # ---------------- k0 (dev days only, T100 trades at 2c), frozen before Test 2 scoring
    dev_lo, dev_hi = PER[0][1], PER[0][2]
    k0, kn = {}, {}
    pool_v = []
    for c in CARDS:
        v = [(b.TAKE / r[6]) / M20[d] for d in dates if dev_lo <= d <= dev_hi for r in RB[(c, "T100", 0.02)][d]]
        k0[c] = float(np.median(v)) if v else float("nan")
        kn[c] = len(v)
        pool_v += v
    X["k0"] = k0
    print("   k0 (Test 2), median over dev T100 trades (2c) of ($100 / shares) / M20(D), per card, frozen now: " +
          ", ".join("%s %.4f (n %d)" % (c, k0[c], kn[c]) for c in CARDS) +
          "; pooled (information) %s" % ("%.4f" % float(np.median(pool_v)) if pool_v else "n/a"))
    sys.stdout.flush()
    jobs3 = [(c, cfg, cs) for c in CARDS for cfg in ("K0", "K15") for cs in COSTS]
    with ctx.Pool(procs) as pool:
        RV.update(dict(pool.imap_unordered(job, jobs3)))

    # ---------------- (1) reads
    print()
    print("(1) HOW OFTEN EACH READ FIRES (share of trade days), by period and by day type")
    for T in TS:
        for key, nmr in (("trend", "TREND READ"), ("calmr", "CALM READ"), ("od", "OPEN-DRIVE"), ("hot", "HOT"),
                         ("calm", "CALM")):
            f = np.array([reads[d][T][key] for d in dates])
            parts = ["%s %.3f" % (nm, f[pm[nm]].mean()) for nm, _, _ in PER if pm[nm].any()]
            parts += ["%s %.3f" % (t, f[tm[t]].mean()) for t in TYPES if tm[t].any()]
            print("   %s %-10s: all %.3f | %s" % (hm(T), nmr, f.mean(), " ".join(parts)))
        wf = np.array([wide[(d, T)] for d in dates])
        print("   %s W(D,T) >= 60-day median range: all %.3f | %s" % (
            hm(T), wf.mean(), " ".join("%s %.3f" % (t, wf[tm[t]].mean()) for t in TYPES if tm[t].any())))
    print("   Day types (trade days): " + ", ".join("%s %d" % (t, int(tm[t].sum())) for t in TYPES) +
          "; by period (CHOP/TREND/OTHER): " + "; ".join(
              "%s %s" % (nm, "/".join(str(int((tm[t] & pm[nm]).sum())) for t in TYPES)) for nm, _, _ in PER))
    if smoke:
        print("SMOKE: counts only. Trades per card (2c) OWN/T100/A1000/B1000/S-T100/K0/K15: " + "; ".join(
            "%s %s" % (c, "/".join(str(sum(len(RV[(c, cfg, 0.02)][d]) for d in dates))
                                   for cfg in ("OWN", "T100", "A1000", "B1000", "S-T100", "K0", "K15")))
            for c in CARDS))
        return

    # ---------------- per-variant daily arrays and rows
    def flag(T, form):
        key = "trend" if form == "A" else "calmr"
        return np.array([reads[d][T][key] for d in dates])

    def comp(c, V, cs):
        if V.startswith("T1-"):
            cfg = V[3:]
            base = "T100" if cfg[0] == "A" else "OWN"
            fl = flag(tparse(cfg), cfg[0])
            rows = []
            a = np.zeros(len(dates))
            for i, d in enumerate(dates):
                rr = RV[(c, cfg, cs)][d] if fl[i] else RV[(c, base, cs)][d]
                rows += rr
                a[i] = sum(r[3] for r in rr)
            return a, rows
        cfg = {"T2-k0": "K0", "T2-k15": "K15", "T3-T100": "S-T100", "T3-OWN": "S-OWN"}.get(V, V)
        rows = [r for d in dates for r in RV[(c, cfg, cs)][d]]
        return daily_of(RV[(c, cfg, cs)], dates), rows

    VARS = ["T1-A1000", "T1-A1030", "T1-A1100", "T1-B1000", "T1-B1030", "T1-B1100", "T2-k0", "T2-k15", "T3-T100",
            "T3-OWN"]

    def bases_of(V):
        if V.startswith("T1-A") or V.startswith("T2-"):
            return ("T100", "OWN")
        if V.startswith("T1-B"):
            return ("OWN", "T100")
        return ("T100",) if V == "T3-T100" else ("OWN",)

    D = {}
    for cs in COSTS:
        for c in CARDS:
            for V in ["OWN", "T100"] + VARS:
                D[(c, V, cs)] = comp(c, V, cs)
        for V in ["OWN", "T100"] + VARS:
            D[("SUM", V, cs)] = (sum(D[(c, V, cs)][0] for c in CARDS), [r for c in CARDS for r in D[(c, V, cs)][1]])

    os.makedirs(OUT, exist_ok=True)

    def wcsv(path, a):
        with open(path, "w") as fh:
            fh.write("date,pnl\n" + "".join("%s,%.2f\n" % (d, v) for d, v in zip(dates, a)))

    for V in ["OWN", "T100"] + VARS:
        wcsv(os.path.join(OUT, "%s_sum_2c.csv" % V), D[("SUM", V, JC)][0])

    # ---------------- (2) bases
    print()
    print("(2) BASES (batch 148 lines, 2c unless said), by period and day type. $ = total; $/day over all trade days")
    for c in list(CARDS) + ["SUM"]:
        for md in ("OWN", "T100"):
            a, rows = D[(c, md, JC)]
            print("   %-6s %-4s %s | %s | %s | total 1c %+.0f 3c %+.0f" % (
                c, md, summ(a, rows), " ".join("%s %+.0f" % (nm, a[pm[nm]].sum()) for nm, _, _ in PER),
                " ".join("%s %+.0f (%+.2f/day)" % (t, a[tm[t]].sum(), a[tm[t]].mean()) for t in TYPES),
                D[(c, md, 0.01)][0].sum(), D[(c, md, 0.03)][0].sum()))
    print()
    print("   Test 3 information (base runs, 2c): mean $ of the next trade the same day after a losing / winning trade")
    for c in CARDS:
        parts = []
        for md in ("OWN", "T100"):
            al, aw = [], []
            for d in dates:
                rr = RV[(c, md, JC)][d]
                for x, y in zip(rr, rr[1:]):
                    (al if x[3] <= 0 else aw).append(y[3])
            parts.append("%s after loss %+.2f (n %d) after win %+.2f (n %d)" % (
                md, np.mean(al) if al else 0, len(al), np.mean(aw) if aw else 0, len(aw)))
        print("   %-6s %s" % (c, "; ".join(parts)))
    sys.stdout.flush()

    # ---------------- (3) variants
    def judge(c, V, ctrl=None):
        a = D[(c, V, JC)][0]
        f = []
        info = {}
        bs = bases_of(V)
        for bn in bs:
            df = a - D[(c, bn, JC)][0]
            info[bn] = {nm: (df[pm[nm]].mean(), tstat(df[pm[nm]])) for nm, _, _ in PER}
            info[bn]["all"] = (df.mean(), tstat(df))
            for nm, _, _ in PER:
                if not df[pm[nm]].mean() > 0:
                    f.append("vs %s %s mean <= 0" % (bn, nm))
        if V.startswith("T1-"):
            for bn in bs:
                if not info[bn]["all"][1] >= 3:
                    f.append("t vs %s < 3" % bn)
            hmean = a[pm["hold"]].mean()
            p95 = float(np.percentile(ctrl, 95))
            pct = float((np.asarray(ctrl) < hmean).mean() * 100)
            info["ctrl"] = (hmean, p95, pct)
            if not hmean > p95:
                f.append("hold mean <= control p95")
        elif V.startswith("T2-"):
            if not info["T100"]["all"][1] >= 3:
                f.append("t vs T100 < 3")
            dd, ddb = b.maxdd_arr(a), b.maxdd_arr(D[(c, "T100", JC)][0])
            info["dd"] = (dd, ddb)
            if not dd <= ddb + 1e-9:
                f.append("maxDD worse than T100")
        else:
            df = a - D[(c, bs[0], JC)][0]
            bt = boot_t(df, np.random.default_rng(SEED))
            info["boot"] = bt
            if not bt >= 3:
                f.append("bootstrap t < 3")
        return ("PASS" if not f else "FAIL"), f, info

    def controls(V):
        cfg = V[3:]
        base = "T100" if cfg[0] == "A" else "OWN"
        fl = flag(tparse(cfg), cfg[0])
        rng = np.random.default_rng(SEED)
        dlt = {c: daily_of(RV[(c, cfg, JC)], dates) - D[(c, base, JC)][0] for c in CARDS}
        hold = pm["hold"]
        out = {c: [] for c in list(CARDS) + ["SUM"]}
        for _ in range(NCTRL):
            mk = np.zeros(len(dates), bool)
            for nm, _, _ in PER:
                idx = np.flatnonzero(pm[nm])
                k = int(fl[pm[nm]].sum())
                mk[rng.choice(idx, size=k, replace=False)] = True
            tot = 0.0
            for c in CARDS:
                v = float((D[(c, base, JC)][0] + dlt[c] * mk)[hold].mean())
                out[c].append(v)
                tot += v
            out["SUM"].append(tot)
        return out

    print()
    print("(3) VARIANTS. Judged at 2c on the 8-card sum (per-card verdicts are information). diff = variant minus base,"
          " daily, every trade day counted; t of the daily differences.")
    verdicts = {}
    for V in VARS:
        ctrl = controls(V) if V.startswith("T1-") else None
        bs = bases_of(V)
        print()
        print("== %s (bases: %s)" % (V, ", ".join(bs)))
        for cs in COSTS:
            a, rows = D[("SUM", V, cs)]
            print("   SUM %dc: %s | %s" % (round(cs * 100), summ(a, rows), " ".join(
                "%s %+.0f" % (nm, a[pm[nm]].sum()) for nm, _, _ in PER)))
        a = D[("SUM", V, JC)][0]
        for bn in bs:
            for cs in COSTS:
                df = D[("SUM", V, cs)][0] - D[("SUM", bn, cs)][0]
                print("   SUM diff vs %-4s %dc: %s | all %+.2f/day t %+.2f | total %+.0f | days >0 %.3f <0 %.3f" % (
                    bn, round(cs * 100), " ".join("%s %+.2f (t %+.2f)" % (nm, df[pm[nm]].mean(), tstat(df[pm[nm]]))
                                                  for nm, _, _ in PER),
                    df.mean(), tstat(df), df.sum(), (df > 0).mean(), (df < 0).mean()))
            df = a - D[("SUM", bn, JC)][0]
            print("   SUM diff vs %-4s 2c by day type: %s" % (bn, " ".join(
                "%s %+.2f/day (t %+.2f, n %d, >0 %.2f)" % (t, df[tm[t]].mean(), tstat(df[tm[t]]), int(tm[t].sum()),
                                                          (df[tm[t]] > 0).mean()) for t in TYPES)))
            if V.startswith("T1-") or V.startswith("T2-"):
                T = tparse(V[3:]) if V.startswith("T1-") else 630
                wm = np.array([wide[(d, T)] for d in dates])
                print("   SUM diff vs %-4s 2c split W(D,%s) >= 60-day median range: yes %+.2f/day (t %+.2f, n %d);"
                      " no %+.2f/day (t %+.2f, n %d)" % (bn, hm(T), df[wm].mean(), tstat(df[wm]), int(wm.sum()),
                                                        df[~wm].mean(), tstat(df[~wm]), int((~wm).sum())))
            if V.startswith("T1-"):
                fl = flag(tparse(V[3:]), V[3])
                print("   SUM diff vs %-4s 2c on read days %+.2f/day (n %d), other days %+.2f/day (n %d)" % (
                    bn, df[fl].mean(), int(fl.sum()), df[~fl].mean(), int((~fl).sum())))
                print("   SUM diff vs %-4s 2c on read days by type: %s" % (bn, " ".join(
                    "%s %+.2f (n %d)" % (t, df[fl & tm[t]].mean() if (fl & tm[t]).any() else 0.0,
                                         int((fl & tm[t]).sum())) for t in TYPES)))
        vd, f, info = judge("SUM", V, ctrl["SUM"] if ctrl else None)
        verdicts[V] = (vd, f, info)
        extra = ""
        if "ctrl" in info:
            extra = " | hold mean %+.2f/day vs control p95 %+.2f (percentile %.1f)" % info["ctrl"]
        if "dd" in info:
            extra = " | maxDD %.0f vs T100 %.0f" % info["dd"]
        if "boot" in info:
            extra = " | block-bootstrap t %+.2f" % info["boot"]
        print("   VERDICT (8-card sum, 2c): %s%s%s" % (vd, extra, (" | fails: " + "; ".join(f)) if f else ""))
        print("   Per card (2c, information):")
        for c in CARDS:
            vdc, fc, ic = judge(c, V, ctrl[c] if ctrl else None)
            parts = []
            for bn in bs:
                parts.append("vs %s %s all %+.2f t %+.2f" % (bn, " ".join(
                    "%s %+.2f" % (nm, ic[bn][nm][0]) for nm, _, _ in PER), ic[bn]["all"][0], ic[bn]["all"][1]))
            ex = ""
            if "ctrl" in ic:
                ex = " | ctrl pct %.1f" % ic["ctrl"][2]
            if "dd" in ic:
                ex = " | DD %.0f vs %.0f" % ic["dd"]
            if "boot" in ic:
                ex = " | boot t %+.2f" % ic["boot"]
            dft = D[(c, V, JC)][0] - D[(c, bs[0], JC)][0]
            print("     %-6s %s | %s%s | vs %s by type %s" % (
                c, vdc, "; ".join(parts), ex, bs[0], " ".join("%s %+.2f" % (t, dft[tm[t]].mean()) for t in TYPES)))
        wcsv(os.path.join(OUT, "%s_diff_vs_%s_2c.csv" % (V, bs[0])), a - D[("SUM", bs[0], JC)][0])
        sys.stdout.flush()

    print()
    print("(4) SUMMARY (8-card sum, 2c, our own backtest)")
    for V in VARS:
        vd, f, info = verdicts[V]
        bs = bases_of(V)
        tail = ""
        if "ctrl" in info:
            tail = " | ctrl percentile %.1f" % info["ctrl"][2]
        elif "boot" in info:
            tail = " | boot t %+.2f" % info["boot"]
        elif "dd" in info:
            tail = " | maxDD %.0f vs T100 %.0f" % info["dd"]
        print("   %-9s %s | %s%s" % (V, vd, " | ".join(
            "vs %s: %s, all %+.2f t %+.2f" % (bn, " ".join("%s %+.2f (t %+.2f)" % (nm, info[bn][nm][0], info[bn][nm][1])
                                                         for nm, _, _ in PER), info[bn]["all"][0], info[bn]["all"][1])
            for bn in bs), tail))
    print("   A PASS is a candidate for a pre-registered shadow card that Jose and Major decide (Major first); nothing"
          " is approved and no card changes from this run.")


if __name__ == "__main__":
    main(smoke=bool(os.environ.get("ECX_SMOKE")))
