"""Sea take (Jose's pick I-20261218-1, -2 and -4, "do both at the same time"): switch the +$100 take on the PATH
read of the sea instead of the range read of the chop-exit test. Pre-registered in research/sea_take_prereg.md
(commit ebe8f3b) before this code existed; 6 trials (S1, S2, S3 x W1, W2) registered in trader-desk/trial_ledger.py
(batch and family sea-take, origin human) before the first result run.

Research only, shadow: no orders, no broker calls, no downloads (cached data only), no change to a card,
trader-desk/, research/run_desk_chop_exit.py or research/run_sea_gauge.py (both imported, not edited), a live runner
or a scheduled task, and no write to the sea gauge's own files. Windows 1-3 stay frozen; a PASS is only a candidate
for a shadow card Jose and Major decide (Major first).

READS: m1030_eff (day_cards.py's definition, bars 09:30..10:29, cuts analyst.py CUTS (0.0704, 0.1631): ROUGH <= q1,
  SMOOTH > q2); rolling ER (run_sea_gauge.gauge_day's straightness, t = 10:00..15:50, L = min(60, t - 09:30)), here
  computed vectorised and checked equal to gauge_day on sample days. E_STAR (bottom third, the sea gauge's frozen cut)
  and E_HAT (the 66.67th percentile of the same dev minutes) frozen below from SEA_SMOKE=calibrate (no $ read).
VARIANTS: S1 = run_desk_chop_exit SW {"T": 630, "days": SMOOTH, "on": True} in P100 (Form A at 10:30).
  S2 = SW {"T": 630, "days": ROUGH, "on": False} in PNONE (Form B at 10:30).
  S3 = the chop-exit engine rebuilt by its own builder, SW set and TAKE_ON replaced by the per-minute S3 state
  (armed before 10:00; ER <= E_STAR armed; ER > E_HAT disarmed; else kept; after 15:50 kept), P100.
CONTROLS: S1/S2 random-flag (per period, as many fired days as the real read, composed from per-day results);
  S3 path control on the hold days (each day gets another hold day's ER path), 200 runs, seed 20261218 per trial.

Usage (RESEARCH_DATA defaults to the desk scratchpad nas folder, as the imported engines do):
  SEA_SMOKE=calibrate python3 -I research/run_sea_take.py     cut points and read counts, no $
  SEA_SMOKE=1 python3 -I research/run_sea_take.py             small date ranges, trade counts only, no $
  nice -n 10 python3 -I research/run_sea_take.py > trader/research/sea_take_out.txt
AMENDMENTS: A1 (prereg): the day_cards.csv value check allows its 4-decimal rounding; bins use the full
  value; CSV-rounding bin differences are listed, not a stop. E_HAT frozen.
"""
import csv
import datetime as dt
import json
import multiprocessing as mp
import os
import pickle
import sys
import time
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import run_desk_chop_exit as dce  # noqa: E402
import run_sea_gauge as sg  # noqa: E402

PREREG = "ebe8f3b"
SEED = 20261218
NCTRL = 200
PROCS = int(os.environ.get("ST_PROCS", "3"))
OUTDIR = os.path.join(REPO, "trader", "research", "sea_take")
CARDS_CSV = os.path.join(REPO, "trader", "research", "day_cards.csv")
EFF_LO, EFF_HI = 0.0704, 0.1631          # trader-desk/analyst.py CUTS["m1030_eff"] (frozen, day-cond prereg)
# frozen from SEA_SMOKE=calibrate (dev minutes 10:00-15:50 of dev full sessions only; no $ read)
E_STAR = 0.072653                         # = run_sea_gauge.E_STAR (33.33rd percentile); recomputed and checked
E_HAT = 0.161165                          # 66.67th percentile of the same dev ER values (share above 0.3333)
T0, T1 = sg.T0, sg.T1
PN = ("dev", "check", "hold")
WINDOWS = ("W1", "W2")
VARS = ("S1", "S2", "S3")
OWN = {"S1": "TAKE", "S2": "NOTAKE", "S3": "TAKE"}
MODE = {"TAKE": "P100", "NOTAKE": "PNONE"}
G = {}


# ---------------------------------------------------------------- reads

def eff_of(bars):
    o = bars[0]["o"]
    mb = [b for b in bars if b["m"] < 630]
    if not mb:
        return None
    path, last = 0.0, o
    for b in mb:
        path += abs(b["c"] - last)
        last = b["c"]
    return abs(mb[-1]["c"] - o) / path if path > 0 else 0.0


def eff_bin(v):
    return "ROUGH" if v <= EFF_LO else ("SMOOTH" if v > EFF_HI else "MID")


def er_day(bars):
    """The sea gauge's ER for t = 10:00..15:50 (vectorised; same grid and formula as run_sea_gauge.gauge_day)."""
    K = 390
    cl = np.empty(K)
    bi = 0
    last = bars[0]["o"]
    for k in range(K):
        m = 570 + k
        while bi < len(bars) and bars[bi]["m"] <= m:
            last = bars[bi]["c"]
            bi += 1
        cl[k] = last
    C = np.cumsum(np.concatenate([[0.0], np.abs(np.diff(cl))]))
    t = np.arange(T0, T1 + 1)
    L = np.minimum(sg.LMAX, t - 570)
    a, b = t - L - 570, t - 1 - 570
    path = C[b] - C[a]
    net = np.abs(cl[b] - cl[a])
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(path > 0, net / np.where(path > 0, path, 1.0), 1.0)


def load_er(days):
    srt = [d for d in sorted(days) if sg.START <= d <= sg.END]
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, "er_cache.pkl")
    key = (len(srt), str(srt[0]), str(srt[-1]))
    if os.path.exists(p):
        with open(p, "rb") as fh:
            obj = pickle.load(fh)
        if obj.get("key") == key:
            return obj["er"]
    er = {d: er_day(days[d]) for d in srt}
    with open(p, "wb") as fh:
        pickle.dump({"key": key, "er": er}, fh)
    return er


def check_er(days, er, n=40):
    """ER here = run_sea_gauge.gauge_day's ER on n days spread over the sample."""
    srt = sorted(er)
    pick = [srt[i] for i in np.linspace(0, len(srt) - 1, n).astype(int)]
    worst = 0.0
    for d in pick:
        ER, _S, _B = sg.gauge_day(days[d], 1.0)
        worst = max(worst, float(np.max(np.abs(ER - er[d]))))
    return worst


def s3_state(ER, e_star, e_hat):
    """Take state for minutes 570..960 (index m - 570): armed before 10:00, rolling from 10:00 to 15:50, then kept."""
    st = np.ones(391, bool)
    cur = True
    for i, x in enumerate(ER):
        if x <= e_star:
            cur = True
        elif x > e_hat:
            cur = False
        st[T0 - 570 + i] = cur
    st[T1 - 570 + 1:] = cur
    return st


def check_eff(days, dates):
    """Computed m1030_eff vs trader/research/day_cards.csv on every trade day (value and bin)."""
    rows = {r["date"]: r for r in csv.DictReader(open(CARDS_CSV))}
    bad_v, bad_b, miss, eq = 0, 0, 0, 0
    eff = {}
    for d in dates:
        v = eff_of(days[d])
        eff[d] = v
        if v is not None and (abs(v - EFF_HI) < 1e-12 or abs(v - EFF_LO) < 1e-12):
            eq += 1
        r = rows.get(d.isoformat())
        if r is None or r["m1030_eff"] in ("", None) or v is None:
            miss += 1
            continue
        c = float(r["m1030_eff"])
        if abs(v - c) > 0.00005 + 1e-9:           # the CSV keeps 4 decimals (amendment A1)
            bad_v += 1
        if eff_bin(v) != eff_bin(c):
            bad_b += 1
    return eff, bad_v, bad_b, miss, eq


# ---------------------------------------------------------------- engines

def build_s3():
    ns = dce._build_engine()
    ns["TAKE_ON"] = lambda D, jj: G["S3CUR"][D["d"]][min(390, max(0, D["B"][jj]["m"] - 570))]
    return ns


def run_s3(w, cost, cur, days=None, mode="P100"):
    NS3 = G["NS3"]
    cards, gate, lim = dce.window_setup(w)
    G["S3CUR"] = cur
    NS3.update(COST=dce.b107.COST * cost, SW={"S3": True}, TK2=None, STOPDAY=False, DAY_LIMIT=lim, DMAX={})
    rows = NS3["sim_dce"](cards, gate, dce.STATE["DAYS"] if days is None else days, mode)
    NS3.update(SW=None, DAY_LIMIT=dce.DAY_LIMIT0)
    return rows


def task(t):
    """One engine run in a worker (forked after prepare). Returns (t, rows)."""
    kind = t[0]
    if kind == "base":
        _k, w, bn, cost = t
        return t, dce.run(w, MODE[bn], cost)
    if kind == "b149":
        _k, w, bn = t
        return t, dce.run(w, MODE[bn], engine="b149")
    if kind == "ref149":
        return t, dce.b149.run_job(("TP100", 1))[1][0]
    if kind == "sw":
        _k, w, var, cost, which = t
        days = {"real": G["fired"][var], "all": set(G["dates"]), "none": set()}[which]
        if var == "S1":
            return t, dce.run(w, "P100", cost, sw={"T": 630, "days": days, "on": True})
        return t, dce.run(w, "PNONE", cost, sw={"T": 630, "days": days, "on": False})
    if kind == "s3":
        _k, w, cost, which = t
        if which == "real":
            return t, run_s3(w, cost, G["S3"])
        if which == "hold":
            return t, run_s3(w, cost, G["S3"], G["HOLDDAYS"])
        allst = {d: np.full(391, which == "armed") for d in G["dates"]}
        return t, run_s3(w, cost, allst)
    if kind == "ctrl":
        _k, w, r = t
        donors = G["donors"][w][r]
        hd = G["hold_dates"]
        cur = {d: G["S3"][hd[j]] for d, j in zip(hd, donors)}
        rows = run_s3(w, 1, cur, G["HOLDDAYS"])
        return t, dce.b108.daily(rows, hd)
    raise ValueError(kind)


def pool_map(tasks):
    out = {}
    with mp.get_context("fork").Pool(PROCS) as pool:
        for t, res in pool.imap_unordered(task, tasks, chunksize=1):
            out[t] = res
    return out


# ---------------------------------------------------------------- setup

def setup(lo=None, hi=None, extra=None):
    DAYS, cards = dce.b144.prepare(lo, hi)
    if extra:
        DAYS2, _ = dce.b144.prepare(*extra)
        DAYS = DAYS + DAYS2
        dce.b144.STATE["DAYS"] = DAYS
    dates = [D["d"] for D in DAYS]
    dce.STATE.update(DAYS=DAYS, cards=cards, dates=dates)
    dce.build_reads(DAYS)
    days = dce.b88.load()
    G.update(DAYS=DAYS, dates=dates, days=days)
    return DAYS, dates, days


def calibrate():
    import desk_index as dix
    t0 = time.time()
    _DAYS, dates, days = setup()
    er = load_er(days)
    worst = check_er(days, er)
    print("SMOKE calibrate (reads only, no $). Sessions with an ER path %d (%.0f s). ER vs run_sea_gauge.gauge_day on 40"
          " days: max abs difference %.2e -> %s" % (len(er), time.time() - t0, worst,
                                                   "same" if worst < 1e-12 else "DIFFERENT"))
    dev = [d for d in sorted(er) if sg.PER[0][1] <= d <= sg.PER[0][2] and sg.full_session(days, d, dix)]
    E = np.concatenate([er[d] for d in dev])
    e1 = float(np.percentile(E, 100.0 / 3))
    e2 = float(np.percentile(E, 200.0 / 3))
    print("   dev full sessions %d, dev minutes %d" % (len(dev), len(E)))
    print("   e* (33.33rd pct) = %.6f (sea gauge E_STAR %.6f, diff %.1e -> %s); share ER <= e* %.4f" % (
        e1, sg.E_STAR, abs(e1 - sg.E_STAR), "same" if abs(e1 - sg.E_STAR) <= 1e-6 else "DIFFERENT",
        np.mean(E <= e1)))
    print("   e^ (66.67th pct) = %.6f; share ER > e^ %.4f" % (e2, np.mean(E > e2)))
    eff, bv, bb, miss, eq = check_eff(days, dates)
    print("   m1030_eff vs day_cards.csv on %d trade days: value mismatches %d, bin mismatches %d, missing %d, "
          "exactly at a cut %d" % (len(dates), bv, bb, miss, eq))
    for i in range(3):
        ds = [d for d in dates if sg.PER[i][1] <= d <= sg.PER[i][2]]
        c = Counter(eff_bin(eff[d]) for d in ds)
        print("   %s days %d: ROUGH %d MID %d SMOOTH %d" % (PN[i], len(ds), c["ROUGH"], c["MID"], c["SMOOTH"]))
        st = np.array([s3_state(er[d], sg.E_STAR, e2) for d in ds])
        ch = np.array([np.sum(s[1:] != s[:-1]) for s in st])
        print("      S3 at these cuts: share of minutes 10:00-15:50 armed %.3f, state changes per day mean %.2f" % (
            st[:, T0 - 570:T1 - 570 + 1].mean(), ch.mean()))


def smoke():
    assert E_HAT is not None, "E_HAT not frozen"
    setup(dt.date(2016, 4, 1), dt.date(2016, 6, 30), (dt.date(2025, 1, 2), dt.date(2025, 2, 28)))
    prep_reads()
    G["NS3"] = build_s3()
    print("SMOKE (counts only, no $): days %d" % len(G["dates"]))
    for w in WINDOWS:
        for bn in ("TAKE", "NOTAKE"):
            print("   %s %s trades %d" % (w, bn, len(dce.run(w, MODE[bn]))))
        for var in ("S1", "S2"):
            rows = task(("sw", w, var, 1, "real"))[1]
            print("   %s %s fired %d trades %d exits %s" % (w, var, len(G["fired"][var]), len(rows),
                                                          dict(Counter(r[5] for r in rows))))
        rows = run_s3(w, 1, G["S3"])
        print("   %s S3 trades %d exits %s" % (w, len(rows), dict(Counter(r[5] for r in rows))))


def prep_reads():
    days, dates = G["days"], G["dates"]
    eff = {d: eff_of(days[d]) for d in dates}
    G["eff"] = eff
    G["fired"] = {"S1": {d for d in dates if eff_bin(eff[d]) == "SMOOTH"},
                  "S2": {d for d in dates if eff_bin(eff[d]) == "ROUGH"}}
    er = load_er(days)
    G["S3"] = {d: s3_state(er[d], E_STAR, E_HAT) for d in dates}


# ---------------------------------------------------------------- stats

def pm(i):
    return dce.pmask(i)


def p95_compose(base_d, forced_d, fired, rng):
    """Random-flag control: per period as many fired days as the real read; hold means of 200 composed runs."""
    dates = G["dates"]
    pidx = np.array([dce.pidx(d) for d in dates])
    nf = [sum(1 for d in fired if dce.pidx(d) == i) for i in range(3)]
    gain = forced_d - base_d
    hm = pidx == 2
    out = []
    for _ in range(NCTRL):
        x = base_d.copy()
        for i in range(3):
            idx = np.flatnonzero(pidx == i)
            pick = rng.choice(idx, size=nf[i], replace=False)
            x[pick] += gain[pick]
        out.append(x[hm].mean())
    return np.array(out), nf


def judge(vd, bd, ctrl_hold):
    dvt, dvn = vd - bd["TAKE"], vd - bd["NOTAKE"]
    pt = [float(dvt[pm(i)].mean()) for i in range(3)]
    pn = [float(dvn[pm(i)].mean()) for i in range(3)]
    tt, tn = dce.tstat(dvt), dce.tstat(dvn)
    hmean = float(vd[pm(2)].mean())
    p95 = float(np.percentile(ctrl_hold, 95))
    fails = []
    if not all(x > 0 for x in pt):
        fails.append("vs TAKE not > 0 in every period")
    if not all(x > 0 for x in pn):
        fails.append("vs NOTAKE not > 0 in every period")
    if not (tt >= 3 and tn >= 3):
        fails.append("t < 3")
    if not hmean > p95:
        fails.append("hold <= control p95")
    return dict(verdict="FAIL" if fails else "PASS", fails=fails, pt=pt, pn=pn, tt=tt, tn=tn, hmean=hmean, p95=p95,
                prank=float(100.0 * np.mean(ctrl_hold < hmean)), cmean=float(np.mean(ctrl_hold)), dvt=dvt, dvn=dvn)


# ---------------------------------------------------------------- the full run

def main():
    assert E_HAT is not None, "E_HAT not frozen"
    t00 = time.time()
    DAYS, dates, days = setup()
    eff, bv, bb, miss, eq = check_eff(days, dates)
    prep_reads()
    er = load_er(days)
    worst = check_er(days, er)
    G["NS3"] = build_s3()
    hold_idx = np.flatnonzero(pm(2))
    G["hold_dates"] = [dates[i] for i in hold_idx]
    G["HOLDDAYS"] = [DAYS[i] for i in hold_idx]
    SH = dce.SHORT
    print("Sea take (prereg research/sea_take_prereg.md, %s). Trade days %d (%s..%s). 1 cent a share a side judged; "
          "2 cents information. Seed %d. m1030_eff cuts ROUGH <= %.4f, SMOOTH > %.4f. Rolling ER cuts e* %.6f, "
          "e^ %.6f." % (PREREG, len(dates), dates[0], dates[-1], SEED, EFF_LO, EFF_HI, E_STAR, E_HAT))
    print("Lines: %s (prepare %.0f s, %d worker processes)" % (", ".join(SH.get(c["cid"], c["cid"])
                                                                         for c in dce.STATE["cards"]),
                                                                time.time() - t00, PROCS))
    ok_all = True
    ok = bv == 0 and miss == 0
    print("(0r) m1030_eff vs day_cards.csv (4 decimals): value mismatches %d, missing %d -> %s; days exactly at a cut "
          "%d; days whose rounded CSV value is in another bin (information, A1) %d" % (
              bv, miss, "same" if ok else "FAILED CHECK", eq, bb))
    ok_all &= ok
    ok = worst < 1e-12
    print("(0r) rolling ER vs run_sea_gauge.gauge_day on 40 days: max abs diff %.2e -> %s" % (
        worst, "same" if ok else "FAILED CHECK"))
    ok_all &= ok
    sys.stdout.flush()

    # all main engine runs, in parallel
    tasks = [("ref149",)]
    for w in WINDOWS:
        for bn in ("TAKE", "NOTAKE"):
            tasks += [("base", w, bn, 1), ("base", w, bn, 2)]
            if not (w == "W1" and bn == "TAKE"):
                tasks.append(("b149", w, bn))
        for var in ("S1", "S2"):
            tasks += [("sw", w, var, 1, "real"), ("sw", w, var, 2, "real"), ("sw", w, var, 1, "all"),
                      ("sw", w, var, 1, "none")]
        tasks += [("s3", w, 1, "real"), ("s3", w, 2, "real"), ("s3", w, 1, "armed"), ("s3", w, 1, "disarmed"),
                  ("s3", w, 1, "hold")]
    t0 = time.time()
    R = pool_map(tasks)
    print("(main runs: %d engine runs in %.0f s)" % (len(tasks), time.time() - t0))

    # (0) reproduction and neutral checks
    base = {(w, bn, c): R[("base", w, bn, c)] for w in WINDOWS for bn in ("TAKE", "NOTAKE") for c in (1, 2)}
    ok = dce.same_rows(base[("W1", "TAKE", 1)], R[("ref149",)])
    refrow = dce.b133.ref_row(dce.B149_OUT, "TP100")
    ok2, txt = dce.b131.same_as(refrow, base[("W1", "TAKE", 1)])
    print("(0a) W1 TAKE vs batch 149 engine TP100 trade for trade: %s; vs batch 149 TP100 row %s: %s -> %s" % (
        "same" if ok else "FAILED CHECK", refrow, txt, "same" if ok2 else "FAILED CHECK"))
    ok_all &= ok and ok2
    for w, bn in (("W1", "NOTAKE"), ("W2", "TAKE"), ("W2", "NOTAKE")):
        ok = dce.same_rows(base[(w, bn, 1)], R[("b149", w, bn)])
        print("(0b) %s %s vs batch 149 engine (%s, window settings) trade for trade: %d trades -> %s" % (
            w, bn, MODE[bn], len(base[(w, bn, 1)]), "same" if ok else "FAILED CHECK"))
        ok_all &= ok
    for w in WINDOWS:
        for lab, rows, bn in (("S1 no fired day", R[("sw", w, "S1", 1, "none")], "TAKE"),
                              ("S2 no fired day", R[("sw", w, "S2", 1, "none")], "NOTAKE"),
                              ("S3 every minute armed", R[("s3", w, 1, "armed")], "TAKE"),
                              ("S3 every minute disarmed", R[("s3", w, 1, "disarmed")], "NOTAKE")):
            ok = dce.same_rows(rows, base[(w, bn, 1)])
            print("(0c) %s %-24s = chop-exit %s base trade for trade (%d trades): %s" % (
                w, lab, bn, len(rows), "same" if ok else "FAILED CHECK"))
            ok_all &= ok
        for var in ("S1", "S2"):
            bn = OWN[var]
            comp = dce.compose(dce.daily(base[(w, bn, 1)]), dce.daily(R[("sw", w, var, 1, "all")]),
                               G["fired"][var])
            ok = bool(np.allclose(comp, dce.daily(R[("sw", w, var, 1, "real")]), atol=1e-6))
            print("(0d) %s %s composed from per-day results = engine run, day for day: %s" % (
                w, var, "same" if ok else "FAILED CHECK"))
            ok_all &= ok
        hd = dce.b108.daily(R[("s3", w, 1, "hold")], G["hold_dates"])
        full = dce.daily(R[("s3", w, 1, "real")])[hold_idx]
        ok = bool(np.allclose(hd, full, atol=1e-6))
        print("(0e) %s S3 engine on the hold days alone = full run's hold days, day for day: %s" % (
            w, "same" if ok else "FAILED CHECK"))
        ok_all &= ok
    if not ok_all:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    sys.stdout.flush()

    # (1) read rates
    print("(1) READS by period")
    for i in range(3):
        ds = [d for d in dates if dce.pidx(d) == i]
        c = Counter(eff_bin(G["eff"][d]) for d in ds)
        st = np.array([G["S3"][d] for d in ds])
        ch = np.array([np.sum(s[1:] != s[:-1]) for s in st])
        print("   %-5s days %4d: m1030_eff ROUGH %4d (%.1f%%) MID %4d SMOOTH %4d (%.1f%%) | S3 minutes 10:00-15:50 armed "
              "%.3f, state changes per day %.2f" % (PN[i], len(ds), c["ROUGH"], 100.0 * c["ROUGH"] / len(ds), c["MID"],
                                                    c["SMOOTH"], 100.0 * c["SMOOTH"] / len(ds),
                                                    st[:, T0 - 570:T1 - 570 + 1].mean(), ch.mean()))
    for ty in ("CHOP", "TREND", "OTHER"):
        ds = [d for d in dates if dce.READS[d]["type"] == ty]
        c = Counter(eff_bin(G["eff"][d]) for d in ds)
        st = np.array([G["S3"][d] for d in ds])
        print("   %-5s days %4d: ROUGH %.1f%% SMOOTH %.1f%% | S3 armed share %.3f" % (
            ty, len(ds), 100.0 * c["ROUGH"] / len(ds), 100.0 * c["SMOOTH"] / len(ds),
            st[:, T0 - 570:T1 - 570 + 1].mean()))
    print()
    sys.stdout.flush()

    # (2) S3 path controls
    rng_d = {}
    H = len(G["hold_dates"])
    for w in WINDOWS:
        rng = np.random.default_rng(SEED)
        dn = []
        for _ in range(NCTRL):
            k = rng.integers(0, H - 1, size=H)
            dn.append(np.where(k < np.arange(H), k, k + 1))
        rng_d[w] = dn
    G["donors"] = rng_d
    t0 = time.time()
    C = pool_map([("ctrl", w, r) for w in WINDOWS for r in range(NCTRL)])
    print("(2) S3 path controls: %d engine runs on the %d hold days in %.0f s" % (len(C), H, time.time() - t0))
    print()

    verdicts = {}
    os.makedirs(OUTDIR, exist_ok=True)
    for w in WINDOWS:
        print("=" * 30, "WINDOW", w, "=" * 30)
        bd = {bn: dce.daily(base[(w, bn, 1)]) for bn in ("TAKE", "NOTAKE")}
        print("(3) BASES (the chop-exit bases)")
        for bn in ("TAKE", "NOTAKE"):
            print("   " + dce.desk_line(bn, base[(w, bn, 1)]) + " | 2c $%+9.0f" % dce.tot(base[(w, bn, 2)]))
            for ty in ("CHOP", "TREND", "OTHER"):
                m = np.array([dce.READS[d]["type"] == ty for d in dates])
                print("      %s days %d $%+9.0f $/day %+7.2f" % (ty, m.sum(), bd[bn][m].sum(), bd[bn][m].mean()))
        print()
        for var in VARS:
            if var == "S3":
                rows, rows2 = R[("s3", w, 1, "real")], R[("s3", w, 2, "real")]
                ctrl = np.array([C[("ctrl", w, r)].mean() for r in range(NCTRL)])
                extra = "path control (hold days get another hold day's ER path)"
            else:
                rows, rows2 = R[("sw", w, var, 1, "real")], R[("sw", w, var, 2, "real")]
                ctrl, nf = p95_compose(bd[OWN[var]], dce.daily(R[("sw", w, var, 1, "all")]), G["fired"][var],
                                       np.random.default_rng(SEED))
                extra = "random-flag control, fired days dev/check/hold %s" % nf
            vd = dce.daily(rows)
            J = judge(vd, bd, ctrl)
            name = "%s-%s" % (w, var)
            p_own = dce.write_csv("%s_vs_%s" % (name, OWN[var]), J["dvt"] if OWN[var] == "TAKE" else J["dvn"])
            ob = "NOTAKE" if OWN[var] == "TAKE" else "TAKE"
            dce.write_csv("%s_vs_%s" % (name, ob), J["dvn"] if OWN[var] == "TAKE" else J["dvt"])
            verdicts[name] = {"verdict": J["verdict"], "fails": J["fails"], "csv": os.path.relpath(p_own, REPO),
                              "vs_TAKE_per_day": J["pt"], "vs_NOTAKE_per_day": J["pn"], "t_vs_TAKE": J["tt"],
                              "t_vs_NOTAKE": J["tn"], "hold_mean": J["hmean"], "ctrl_p95": J["p95"],
                              "total": dce.tot(rows), "total_2c": dce.tot(rows2)}
            print("-- %s %s: %s%s" % (w, var, J["verdict"], "" if not J["fails"] else " (" + "; ".join(J["fails"]) + ")"))
            print("   " + dce.desk_line(var, rows) + " | 2c $%+9.0f (TAKE 2c %+9.0f, NOTAKE 2c %+9.0f)" % (
                dce.tot(rows2), dce.tot(base[(w, "TAKE", 2)]), dce.tot(base[(w, "NOTAKE", 2)])))
            print("   vs TAKE   per day: dev %+6.2f check %+6.2f hold %+6.2f | all %s" % (
                J["pt"][0], J["pt"][1], J["pt"][2], dce.desc(J["dvt"])))
            print("   vs NOTAKE per day: dev %+6.2f check %+6.2f hold %+6.2f | all %s" % (
                J["pn"][0], J["pn"][1], J["pn"][2], dce.desc(J["dvn"])))
            for i in range(3):
                print("      %-5s vs TAKE %s | vs NOTAKE %s" % (PN[i], dce.desc(J["dvt"], pm(i)),
                                                              dce.desc(J["dvn"], pm(i))))
            print("   %s: control hold mean %+.2f, p95 %+.2f; variant hold mean %+.2f at percentile %.1f" % (
                extra, J["cmean"], J["p95"], J["hmean"], J["prank"]))
            print("   vs TAKE by day type / width: %s" % " | ".join(dce.by_type(J["dvt"], 630)))
            print("   vs NOTAKE by day type / width: %s" % " | ".join(dce.by_type(J["dvn"], 630)))
            for ty in ("CHOP", "TREND", "OTHER"):
                m = np.array([dce.READS[d]["type"] == ty for d in dates])
                print("      %s days: variant $%+9.0f TAKE $%+9.0f NOTAKE $%+9.0f" % (
                    ty, vd[m].sum(), bd["TAKE"][m].sum(), bd["NOTAKE"][m].sum()))
            print("   by line (vs own base %s):" % OWN[var])
            for s in dce.by_line(var, rows, base[(w, OWN[var], 1)]):
                print(s)
            sys.stdout.flush()
        print()
    print("(4) VERDICTS")
    for k, v in verdicts.items():
        print("   %-6s %s%s" % (k, v["verdict"], "" if not v["fails"] else " (" + "; ".join(v["fails"]) + ")"))
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as fh:
        json.dump(verdicts, fh, indent=1)
    print("   Research only. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card Jose and Major decide.")
    print("(total %.0f s)" % (time.time() - t00))


if __name__ == "__main__":
    dce.OUTDIR = OUTDIR      # dce.write_csv writes the daily difference CSVs here (the chop-exit folder is untouched)
    k = os.environ.get("SEA_SMOKE")
    if k == "calibrate":
        calibrate()
    elif k:
        smoke()
    else:
        main()
