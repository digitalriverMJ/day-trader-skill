"""Sea gauge (Jose's rough-sea idea): no NEW entries while the rolling 60-minute QQQ path reads ROUGH; open trades
unchanged. Pre-registered in research/sea_gauge_prereg.md (commit c53ba91) before this code existed; 12 trials
(G1..G3 x W1 TAKE, W2 TAKE, EMA T100, EMA OWN) registered in trader-desk/trial_ledger.py (batch and family sea-gauge,
origin human) before the first result run.

Research only, shadow: no orders, no broker calls, no downloads (cached data only), no change to a card, trader-desk/,
research/run_desk_chop_exit.py or research/run_ema_chop_exit.py (both imported, not edited), a live runner or a
scheduled task. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card Jose and Major decide (Major
first). Window 3 (Original Cards) runs in window 3's container only: out of scope.

THE GAUGE (prereg, fixed): decision minutes t = 10:00..15:50; L = min(60, t - 09:30); closes on a minute grid;
  ER = |close(t-1) - close(t-L)| / path; S = zig-zag turns of h = 0.25 x M20 on the window's grid closes;
  B = neither the window's high nor its low set or equalled in the last 15 minutes.
  G1 = ER <= E_STAR; G2 = G1 and S >= S_STAR; G3 = G2 and B. E_STAR / S_STAR frozen below from dev minutes only.
THE BLOCK: inside each engine, as the last check before a position opens (so it refuses only an entry the engine
  would make, prereg "An entry the engine would make at minute m ... is refused"); a refused signal is dropped like
  a daily-loss-limit refusal (no other state: a 46C side is not marked blocked by the gauge; an EMA resting stop entry
  is cancelled as for any refused entry). Minute m = the QQQ minute of the entry bar; the gauge at m reads bars < m.
RANDOM-FLAG CONTROL: each day's 351 flags rotated by an offset uniform on 1..350, 200 runs, fresh generator seeded
  20261218 per trial. Days with no ROUGH minute rotate to themselves and keep the base result (days are independent
  in both engines).

Usage (RESEARCH_DATA defaults to the desk scratchpad nas folder, as the imported engines do):
  SG_SMOKE=calibrate python3 -I research/run_sea_gauge.py    gauge on every session, dev cut points, counts only
  SG_SMOKE=desk|ema python3 -I research/run_sea_gauge.py     small date ranges, trades and refusals counts, no $
  nice -n 10 python3 -I research/run_sea_gauge.py desk > trader/research/sea_gauge_desk.txt
  nice -n 10 python3 -I research/run_sea_gauge.py ema > trader/research/sea_gauge_ema.txt
  python3 -I research/run_sea_gauge.py summary > trader/research/sea_gauge_summary.txt
AMENDMENTS: none.
"""
import csv
import datetime as dt
import inspect
import json
import multiprocessing as mp
import os
import pickle
import sys
import time
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))

PREREG = "c53ba91"
SEED = 20261218
NCTRL = 200
NBOOT = 2000
BLOCK = 20
T0, T1 = 600, 950
NT = T1 - T0 + 1
LMAX = 60
HFRAC = 0.25
BOX = 15
START, END = dt.date(2016, 4, 1), dt.date(2026, 12, 10)
PER = (("dev", dt.date(2016, 4, 1), dt.date(2021, 12, 31)), ("check", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
       ("hold", dt.date(2024, 1, 1), dt.date(2026, 12, 10)))
PN = ("dev", "check", "hold")
TYPES = ("CHOP", "TREND", "OTHER")
GAUGES = ("G1", "G2", "G3")
OUTDIR = os.path.join(REPO, "trader", "research", "sea_gauge")
LABELS = os.path.join(REPO, "trader", "research", "day_labels.csv")
PROCS = int(os.environ.get("SG_PROCS", "4"))
# frozen from SG_SMOKE=calibrate (dev minutes 10:00-15:50 of dev full sessions only; no $ read)
E_STAR = 0.072653   # 33.33rd percentile of 503,334 dev ER values (share at or under it 0.3333)
S_STAR = 1          # share of dev minutes with S >= 1 is 0.222 (S >= 0 would be all of them)


# ---------------------------------------------------------------- the gauge

def zigzag(xs, h):
    hi = lo = xs[0]
    d = 0
    ext = 0.0
    s = 0
    eps = 1e-9
    for c in xs[1:]:
        if d == 0:
            if c > hi:
                hi = c
            if c < lo:
                lo = c
            if hi - lo >= h - eps:
                d = 1 if c == hi else -1
                ext = c
        elif d > 0:
            if c > ext:
                ext = c
            elif ext - c >= h - eps:
                s += 1
                d = -1
                ext = c
        else:
            if c < ext:
                ext = c
            elif c - ext >= h - eps:
                s += 1
                d = 1
                ext = c
    return s


def gauge_day(bars, M20):
    """ER (351 floats), S (351 ints), B (351 bools) for t = 10:00..15:50."""
    K = 390
    cl = np.empty(K)
    hi = np.full(K, np.nan)
    lo = np.full(K, np.nan)
    bi = 0
    last = bars[0]["o"]
    for k in range(K):
        m = 570 + k
        while bi < len(bars) and bars[bi]["m"] <= m:
            if bars[bi]["m"] == m:
                hi[k], lo[k] = bars[bi]["h"], bars[bi]["l"]
            last = bars[bi]["c"]
            bi += 1
        cl[k] = last
    dif = np.concatenate([[0.0], np.abs(np.diff(cl))])
    C = np.cumsum(dif)
    cll = cl.tolist()
    h = HFRAC * M20
    ER = np.empty(NT)
    S = np.zeros(NT, np.int16)
    B = np.zeros(NT, bool)
    for i, t in enumerate(range(T0, T1 + 1)):
        L = min(LMAX, t - 570)
        a, b = t - L - 570, t - 1 - 570
        path = C[b] - C[a]
        ER[i] = abs(cl[b] - cl[a]) / path if path > 0 else 1.0
        S[i] = zigzag(cll[a:b + 1], h)
        wh, wl = hi[a:b + 1], lo[a:b + 1]
        if np.all(np.isnan(wh)):
            B[i] = False
            continue
        HI, LO = np.nanmax(wh), np.nanmin(wl)
        rh, rl = hi[b - BOX + 1:b + 1], lo[b - BOX + 1:b + 1]
        h15 = -np.inf if np.all(np.isnan(rh)) else np.nanmax(rh)
        l15 = np.inf if np.all(np.isnan(rl)) else np.nanmin(rl)
        B[i] = bool(h15 < HI and l15 > LO)
    return ER, S, B


def _gjob(args):
    out = {}
    for d, bars, M20 in args:
        out[d] = gauge_day(bars, M20)
    return out


def load_gauge(days):
    """{date: (ER, S, B)} for every cached session 2016-04-01..2026-12-10 (cached to trader/research/sea_gauge/)."""
    srt = sorted(days)
    want = [d for d in srt if START <= d <= END]
    key = (len(srt), str(srt[0]), str(srt[-1]), len(want), HFRAC, LMAX, BOX)
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, "gauge_cache.pkl")
    if os.path.exists(p):
        with open(p, "rb") as fh:
            obj = pickle.load(fh)
        if obj.get("key") == key:
            return obj["g"], obj["M20"]
    rng_ = {d: max(b["h"] for b in days[d]) - min(b["l"] for b in days[d]) for d in srt}
    pos = {d: i for i, d in enumerate(srt)}
    M20 = {d: float(np.median([rng_[x] for x in srt[pos[d] - 20:pos[d]]])) for d in want}
    args = [(d, days[d], M20[d]) for d in want]
    chunks = [args[i::PROCS * 4] for i in range(PROCS * 4)]
    g = {}
    with mp.get_context("fork").Pool(PROCS) as pool:
        for part in pool.imap_unordered(_gjob, chunks):
            g.update(part)
    with open(p, "wb") as fh:
        pickle.dump({"key": key, "g": g, "M20": M20}, fh)
    return g, M20


def flags_of(g):
    """{gauge: {date: bool[351]}} with the frozen cut points."""
    out = {k: {} for k in GAUGES}
    for d, (ER, S, B) in g.items():
        g1 = ER <= E_STAR
        g2 = g1 & (S >= S_STAR)
        out["G1"][d] = g1
        out["G2"][d] = g2
        out["G3"][d] = g2 & B
    return out


def full_session(days, d, dix):
    bars = days[d]
    return not dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954


def labels():
    lab = {}
    for r in csv.DictReader(open(LABELS)):
        d = dt.date.fromisoformat(r["date"])
        lab[d] = "CHOP" if r["CHOP"] == "1" else ("TREND" if r["T1"] in ("1", "-1") else "OTHER")
    return lab


# ---------------------------------------------------------------- stats helpers

def pmask(dates, i):
    return np.array([PER[i][1] <= d <= PER[i][2] for d in dates])


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def boot_t(x):
    rng = np.random.default_rng(SEED)
    x = np.asarray(x, float)
    N = len(x)
    nb = -(-N // BLOCK)
    starts = rng.integers(0, N - BLOCK + 1, size=(NBOOT, nb))
    idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(NBOOT, -1)[:, :N]
    sd = x[idx].mean(axis=1).std(ddof=1)
    return float(x.mean() / sd) if sd > 0 else float("nan")


def desc(x, m=None):
    x = np.asarray(x, float)
    if m is not None:
        x = x[m]
    if not len(x):
        return "n 0"
    return "mean %+7.2f t %+5.2f pos %4.1f%% (n %d)" % (x.mean(), tstat(x), 100.0 * (x > 0).mean(), len(x))


def offsets(ndays):
    rng = np.random.default_rng(SEED)
    return rng.integers(1, NT, size=(NCTRL, ndays))


def rotated(fl, dates, off):
    return {d: np.roll(fl[d], int(o)) for d, o in zip(dates, off)}


def judge(dates, vd, bd, ctrl_hold, ctrl_full):
    """The prereg's four conditions on the daily difference vd - bd."""
    df = vd - bd
    pm = [pmask(dates, i) for i in range(3)]
    means = [float(df[m].mean()) for m in pm]
    t = tstat(df)
    bt = boot_t(df)
    hmean = float(vd[pm[2]].mean())
    p95 = float(np.percentile(ctrl_hold, 95))
    pct_h = float(np.mean(np.asarray(ctrl_hold) < hmean) * 100)
    fmean = float(vd.mean())
    pct_f = float(np.mean(np.asarray(ctrl_full) < fmean) * 100)
    fails = []
    if not all(x > 0 for x in means):
        fails.append("mean diff not > 0 in every period")
    if not t >= 3:
        fails.append("t < 3")
    if not bt >= 3:
        fails.append("bootstrap t < 3")
    if not hmean > p95:
        fails.append("hold mean <= control p95")
    return {"verdict": "FAIL" if fails else "PASS", "fails": fails, "dev": means[0], "check": means[1],
            "hold": means[2], "all": float(df.mean()), "t": t, "boot_t": bt, "hold_mean": hmean,
            "ctrl_p95": p95, "ctrl_pct_hold": pct_h, "ctrl_pct_full": pct_f,
            "ctrl_hold_mean": float(np.mean(ctrl_hold)), "total_diff": float(df.sum())}


def write_csv(name, dates, arr):
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, name + ".csv")
    with open(p, "w") as fh:
        fh.write("date,pnl\n")
        for d, v in zip(dates, arr):
            fh.write("%s,%.6f\n" % (d.isoformat(), v))
    return os.path.relpath(p, REPO)


def rough_rates(fl, dates, lab, title):
    """How often each gauge reads ROUGH (share of decision minutes; share of days with any ROUGH minute)."""
    out = {}
    print("(R) HOW OFTEN THE GAUGE READS ROUGH (%s; share of the 351 decision minutes 10:00-15:50; days = share of"
          " days with any ROUGH minute)" % title)
    for g in GAUGES:
        A = np.array([fl[g][d] for d in dates])
        row = {}
        parts = []
        for i in range(3):
            m = pmask(dates, i)
            row[PN[i]] = float(A[m].mean())
            parts.append("%s %.3f" % (PN[i], A[m].mean()))
        for ty in TYPES:
            m = np.array([lab.get(d) == ty for d in dates])
            row[ty] = float(A[m].mean())
            row[ty + "_days"] = float(A[m].any(axis=1).mean())
            parts.append("%s %.3f (days %.3f)" % (ty, A[m].mean(), A[m].any(axis=1).mean()))
        hrs = []
        for h0 in range(600, 951, 60):
            k0, k1 = h0 - T0, min(h0 + 60, T1 + 1) - T0
            hrs.append("%02d:%02d %.3f" % (h0 // 60, h0 % 60, A[:, k0:k1].mean()))
        row["all"] = float(A.mean())
        print("   %s all %.3f | %s" % (g, A.mean(), " ".join(parts)))
        print("      by hour: %s" % " ".join(hrs))
        out[g] = row
    return out


# ---------------------------------------------------------------- calibration (no $)

def calibrate():
    import run_batch88 as b88
    import desk_index as dix
    days = b88.load()
    t0 = time.time()
    g, M20 = load_gauge(days)
    print("SMOKE calibrate (gauge values only, no $): sessions with a gauge %d (%.0f s)" % (len(g), time.time() - t0))
    dev = [d for d in sorted(g) if PER[0][1] <= d <= PER[0][2] and full_session(days, d, dix)]
    allf = [d for d in sorted(g) if full_session(days, d, dix)]
    print("   dev full sessions %d; all full sessions 2016-04-01..2026-12-10 %d" % (len(dev), len(allf)))
    ER = np.concatenate([g[d][0] for d in dev])
    S = np.concatenate([g[d][1] for d in dev])
    B = np.concatenate([g[d][2] for d in dev])
    e = float(np.percentile(ER, 100.0 / 3))
    s = 1
    while np.mean(S >= s) > 1.0 / 3:
        s += 1
    print("   dev minutes %d" % len(ER))
    print("   ER quantiles 10/25/33.3/50/75/90: %s" % " ".join("%.4f" % np.percentile(ER, q) for q in
                                                             (10, 25, 100.0 / 3, 50, 75, 90)))
    print("   S distribution: %s" % " ".join("%d:%.3f" % (k, np.mean(S == k)) for k in range(0, int(S.max()) + 1)))
    print("   S >= s shares: %s" % " ".join("%d:%.3f" % (k, np.mean(S >= k)) for k in range(1, 6)))
    print("   B share %.3f" % B.mean())
    print("   E_STAR = %.6f (share ER <= E_STAR %.4f); S_STAR = %d (share S >= S_STAR %.4f)" % (
        e, np.mean(ER <= e), s, np.mean(S >= s)))
    g1 = ER <= e
    g2 = g1 & (S >= s)
    print("   dev shares at these cuts: G1 %.4f G2 %.4f G3 %.4f" % (g1.mean(), g2.mean(), (g2 & B).mean()))
    print("   M20 median over dev days %.3f; h median %.3f" % (np.median([M20[d] for d in dev]),
                                                            HFRAC * np.median([M20[d] for d in dev])))


# ---------------------------------------------------------------- desk engine (windows 1 and 2)

SG_DESK_REP = ('            open_(l, jj, P, S, q, side, E)\n',
               '            if ROUGH is not None:\n'
               '                _m = D["B"][jj]["m"]\n'
               '                if 600 <= _m <= 950 and ROUGH[D["d"]][_m - 600]:\n'
               '                    REFUSED[(D["d"], c["cid"])] = REFUSED.get((D["d"], c["cid"]), 0) + 1\n'
               '                    return\n'
               '            open_(l, jj, P, S, q, side, E)\n')
DK = {}


def build_desk_engine(dce):
    b144, b149, b108, b131 = dce.b144, dce.b149, dce.b108, dce.b131
    src = inspect.getsource(b108.sim_desk)
    for old, new in b144.B131_REPS + b144.STEP_REPS + b149.ACCT_REPS + dce.MY_REPS + [SG_DESK_REP]:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_sg(")
    ns = dict(vars(b108))
    ns["entry_px"] = b131.entry_px131
    ns.update(STEP=None, ACCT=None, ACCT_STOPDAY=False, DMAX={}, SW=None, TK2=None, STOPDAY=False, QLOG={},
              TAKE_ON=dce.take_on, DIST=dce.dist, ROUGH=None, REFUSED={})
    ns["MODES"] = dict(ns["MODES"], P100={"shared": False, "take": 100.0, "half": False})
    exec(compile(src, "<sim_sg>", "exec"), ns)
    return ns


def drun(w, mode, cost=1, rough=None, days=None):
    dce, NS = DK["dce"], DK["NS"]
    cards, gate, lim = dce.window_setup(w)
    NS.update(COST=dce.b107.COST * cost, SW=None, TK2=None, STOPDAY=False, DAY_LIMIT=lim, DMAX={}, ROUGH=rough,
              REFUSED={})
    rows = NS["sim_sg"](cards, gate, DK["DAYS"] if days is None else days, mode)
    ref = dict(NS["REFUSED"])
    NS.update(ROUGH=None, DAY_LIMIT=DK["DAY_LIMIT0"], REFUSED={})
    return rows, ref


def dctrl(task):
    w, mode, g, r = task
    sub = DK["sub"][g]
    fl = rotated(DK["flags"][g], [D["d"] for D in sub], DK["off"][r][DK["subidx"][g]])
    rows, _ = drun(w, mode, 1, fl, sub)
    return task, DK["dce"].b108.daily(rows, DK["dates"])


def desk_part(smoke=False):
    import run_desk_chop_exit as dce
    b144, b149, b108, b108d, b131, b133 = dce.b144, dce.b149, dce.b108, dce.b108d, dce.b131, dce.b133
    t00 = time.time()
    if smoke:
        DAYS, cards = b144.prepare(dt.date(2016, 4, 1), dt.date(2016, 6, 30))
        DAYS2, _ = b144.prepare(dt.date(2025, 1, 2), dt.date(2025, 2, 28))
        DAYS = DAYS + DAYS2
        b144.STATE["DAYS"] = DAYS
    else:
        DAYS, cards = b144.prepare()
    dates = [D["d"] for D in DAYS]
    dce.STATE.update(DAYS=DAYS, cards=cards, dates=dates)
    g, _M20 = load_gauge(dce.b88.load())
    fl = flags_of(g)
    lab = labels()
    NS = build_desk_engine(dce)
    DK.update(dce=dce, NS=NS, DAYS=DAYS, dates=dates, DAY_LIMIT0=NS["DAY_LIMIT"], flags=fl)
    tm = {ty: np.array([lab.get(d) == ty for d in dates]) for ty in TYPES}
    pm = [pmask(dates, i) for i in range(3)]
    SH = b144.SHORT
    print("Sea gauge, desk cards (windows 1 and 2). Prereg research/sea_gauge_prereg.md (%s). Trade days %d (%s..%s). "
          "1 cent a share a side judged; 2 cents information. Seed %d. E_STAR %.6f S_STAR %d.%s" % (
              PREREG, len(dates), dates[0], dates[-1], SEED, E_STAR, S_STAR,
              " SMOKE (counts only, no $)." if smoke else ""))
    print("Lines: %s (prepare %.0f s)" % (", ".join(SH.get(c["cid"], c["cid"]) for c in cards), time.time() - t00))
    sys.stdout.flush()

    if smoke:
        for w in ("W1", "W2"):
            for mode in ("P100", "PNONE"):
                rows, _ = drun(w, mode)
                parts = ["base %d" % len(rows)]
                for gg in GAUGES:
                    t0 = time.time()
                    rr, ref = drun(w, mode, 1, fl[gg])
                    parts.append("%s trades %d refused %d (%.1f s)" % (gg, len(rr), sum(ref.values()),
                                                                       time.time() - t0))
                print("   %s %s: %s" % (w, mode, "; ".join(parts)))
        return

    # (0) reproduction
    base = {}
    for w in ("W1", "W2"):
        for mode, bn in (("P100", "TAKE"), ("PNONE", "NOTAKE")):
            for cost in (1, 2):
                base[(w, bn, cost)] = drun(w, mode, cost)[0]
    ref149 = b149.run_job(("TP100", 1))[1][0]
    ok = dce.same_rows(base[("W1", "TAKE", 1)], ref149)
    refrow = b133.ref_row(dce.B149_OUT, "TP100")
    ok2, txt = b131.same_as(refrow, base[("W1", "TAKE", 1)])
    print("(0a) W1 TAKE (gauge off) vs batch 149 engine TP100 trade for trade: %s; vs batch 149 TP100 row %s: %s -> %s"
          % ("same" if ok else "FAILED CHECK", refrow, txt, "same" if ok2 else "FAILED CHECK"))
    ok_all = ok and ok2
    for w, bn, mode, lb in (("W1", "NOTAKE", "PNONE", "0b"), ("W2", "TAKE", "P100", "0c"),
                            ("W2", "NOTAKE", "PNONE", "0c")):
        okk = dce.same_rows(base[(w, bn, 1)], dce.run(w, mode, engine="b149"))
        print("(%s) %s %s (gauge off) vs batch 149 engine (%s, window settings) trade for trade: %d trades -> %s" % (
            lb, w, bn, mode, len(base[(w, bn, 1)]), "same" if okk else "FAILED CHECK"))
        ok_all = ok_all and okk
    if not ok_all:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    rr = rough_rates(fl, dates, lab, "desk trade days")
    print()
    sys.stdout.flush()

    bd = {k: b108.daily(v, dates) for k, v in base.items()}
    print("(B) BASES (1c; 2c beside)")
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            rows = base[(w, bn, 1)]
            d = bd[(w, bn, 1)]
            print("   %s %-6s n %6d $%+9.0f $/day %+6.2f maxDD %7.0f | dev %+8.0f check %+8.0f hold %+8.0f | 2c $%+9.0f"
                  " | %s" % (w, bn, len(rows), d.sum(), d.mean(), b108d.maxdd([r[3] for r in rows]),
                             d[pm[0]].sum(), d[pm[1]].sum(), d[pm[2]].sum(), bd[(w, bn, 2)].sum(), " ".join(
                                 "%s %+.0f" % (ty, d[tm[ty]].sum()) for ty in TYPES)))
    print()
    sys.stdout.flush()

    # variants (real flags)
    var = {}
    for w in ("W1", "W2"):
        for mode, bn in (("P100", "TAKE"), ("PNONE", "NOTAKE")):
            for gg in GAUGES:
                r1, ref = drun(w, mode, 1, fl[gg])
                r2, _ = drun(w, mode, 2, fl[gg])
                var[(w, bn, gg)] = {"rows": r1, "rows2": r2, "ref": ref, "d": b108.daily(r1, dates),
                                    "d2": b108.daily(r2, dates)}
    # controls (TAKE bases, the trials)
    off = offsets(len(dates))
    sub, subidx = {}, {}
    for gg in GAUGES:
        idx = [i for i, d in enumerate(dates) if fl[gg][d].any()]
        subidx[gg] = np.array(idx, int)
        sub[gg] = [DAYS[i] for i in idx]
    DK.update(off=off, sub=sub, subidx=subidx)
    tasks = [(w, "P100", gg, r) for w in ("W1", "W2") for gg in GAUGES for r in range(NCTRL)]
    t0 = time.time()
    ctrl = defaultdict(dict)
    with mp.get_context("fork").Pool(PROCS) as pool:
        for (w, _m, gg, r), dd in pool.imap_unordered(dctrl, tasks, chunksize=4):
            full = bd[(w, "TAKE", 1)].copy()
            full[subidx[gg]] = dd[subidx[gg]]
            ctrl[(w, gg)][r] = full
    print("(C) random-flag controls: %d engine runs in %.0f s" % (len(tasks), time.time() - t0))
    print()

    part = {"rough": rr, "trials": {}, "info": {}}
    print("(V) VARIANTS (desk sum of 11 lines; diff = variant minus base, daily, every trade day; judged at 1c)")
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            for gg in GAUGES:
                V = var[(w, bn, gg)]
                b1 = bd[(w, bn, 1)]
                df = V["d"] - b1
                df2 = V["d2"] - bd[(w, bn, 2)]
                trial = bn == "TAKE"
                name = "%s%s-%s" % (w, bn, gg)
                rows, brows = V["rows"], base[(w, bn, 1)]
                dd_v, dd_b = b108d.maxdd([r[3] for r in rows]), b108d.maxdd([r[3] for r in brows])
                if trial:
                    C = np.array([ctrl[(w, gg)][r] for r in range(NCTRL)])
                    J = judge(dates, V["d"], b1, C[:, pm[2]].mean(axis=1), C.mean(axis=1))
                else:
                    J = {"verdict": "info", "fails": [], "dev": float(df[pm[0]].mean()),
                         "check": float(df[pm[1]].mean()), "hold": float(df[pm[2]].mean()), "all": float(df.mean()),
                         "t": tstat(df), "boot_t": boot_t(df), "total_diff": float(df.sum())}
                J.update(maxdd=dd_v, maxdd_base=dd_b, trades=len(rows), trades_base=len(brows),
                         total=float(V["d"].sum()), total_base=float(b1.sum()), total_2c=float(V["d2"].sum()),
                         total_2c_base=float(bd[(w, bn, 2)].sum()), diff_2c_all=float(df2.mean()),
                         diff_2c_t=tstat(df2), refused=int(sum(V["ref"].values())))
                bytype = {}
                for ty in TYPES:
                    m = tm[ty]
                    dset = set(np.array(dates)[m])
                    bytype[ty] = {"n": int(m.sum()), "mean": float(df[m].mean()), "t": tstat(df[m]),
                                  "sum": float(df[m].sum()),
                                  "trades": sum(1 for r in rows if r[0] in dset),
                                  "trades_base": sum(1 for r in brows if r[0] in dset),
                                  "refused": int(sum(v for (d, _c), v in V["ref"].items() if d in dset)),
                                  "base_sum": float(b1[m].sum()), "var_sum": float(V["d"][m].sum())}
                J["bytype"] = bytype
                if trial:
                    J["csv"] = write_csv(name + "_vs_" + bn, dates, df)
                    part["trials"][name] = J
                else:
                    J["csv"] = write_csv(name + "_vs_" + bn + "_info", dates, df)
                    part["info"][name] = J
                won = 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)
                print("-- %s %s (base %s %s)%s" % (name, J["verdict"], w, bn,
                                                   "" if not J["fails"] else ": " + "; ".join(J["fails"])))
                print("   n %d (base %d) won %.1f%% $%+.0f (base %+.0f) $/day %+.2f worst day %+.0f maxDD %.0f (base %.0f)"
                      " | 2c $%+.0f (base 2c %+.0f; diff 2c %+.2f/day t %+.2f) | entries refused by the gauge %d" % (
                          len(rows), len(brows), won, V["d"].sum(), b1.sum(), V["d"].mean(), V["d"].min(), dd_v,
                          dd_b, V["d2"].sum(), bd[(w, bn, 2)].sum(), df2.mean(), tstat(df2), J["refused"]))
                print("   variant $ dev %+.0f check %+.0f hold %+.0f" % tuple(V["d"][m].sum() for m in pm))
                print("   diff/day dev %+.2f check %+.2f hold %+.2f | all %s | boot t %+.2f" % (
                    J["dev"], J["check"], J["hold"], desc(df), J["boot_t"]))
                if trial:
                    print("   random-flag control (200 rotations): hold mean/day variant %+.2f vs control mean %+.2f, "
                          "p95 %+.2f -> percentile %.1f; full-sample percentile %.1f" % (
                              J["hold_mean"], J["ctrl_hold_mean"], J["ctrl_p95"], J["ctrl_pct_hold"],
                              J["ctrl_pct_full"]))
                print("   by day type: %s" % " | ".join(
                    "%s %s; trades %d -> %d, refused %d" % (ty, desc(df, tm[ty]), bytype[ty]["trades_base"],
                                                           bytype[ty]["trades"], bytype[ty]["refused"])
                    for ty in TYPES))
                print("   by line (vs base):")
                for s in dce.by_line(name, rows, brows):
                    print(s)
                sys.stdout.flush()
    with open(os.path.join(OUTDIR, "desk_part.json"), "w") as fh:
        json.dump(part, fh, indent=1)
    print("(done in %.0f s)" % (time.time() - t00))


# ---------------------------------------------------------------- EMA engine (window 6)

SG_EMA_OLD = '        pos = {"s": side, "P": P, "q": q,'
SG_EMA_NEW = ('        if ROUGH is not None and 600 <= m <= 950 and ROUGH[d][m - 600]:\n'
              '            REFUSED[(d, card)] = REFUSED.get((d, card), 0) + 1\n'
              '            return False\n'
              '        pos = {"s": side, "P": P, "q": q,')
EM = {}


def build_ema_sim(ecx):
    src = inspect.getsource(ecx.sim_x)
    assert src.count(SG_EMA_OLD) == 1
    src = src.replace(SG_EMA_OLD, SG_EMA_NEW).replace("def sim_x(", "def sim_sg(")
    ns = dict(vars(ecx))
    ns.update(ROUGH=None, REFUSED={})
    exec(compile(src, "<sim_sg_ema>", "exec"), ns)
    return ns


def ema_card(card, mode, cost, rough, dates):
    b, ns = EM["b"], EM["ns"]
    ns.update(ROUGH=rough, REFUSED={})
    out = {}
    for d in dates:
        bars = b.G["days"][d]
        F = EM["F"][d]
        out[d] = ns["sim_sg"](card, d, bars, F, b.G["EV"][card].get(d, {}), cost, mode == "T100")
    ref = dict(ns["REFUSED"])
    ns.update(ROUGH=None, REFUSED={})
    return out, ref


def ejob(jb):
    card, mode, cost, gg = jb
    rough = None if gg is None else EM["flags"][gg]
    out, ref = ema_card(card, mode, cost, rough, EM["dates"])
    return jb, out, ref


def ectrl(task):
    mode, gg, r = task
    idx = EM["subidx"][gg]
    sd = [EM["dates"][i] for i in idx]
    fl = rotated(EM["flags"][gg], sd, EM["off"][r][idx])
    tot = EM["base_sum"][mode].copy()
    for c in EM["cards"]:
        out, _ = ema_card(c, mode, 0.02, fl, sd)
        for i, d in zip(idx, sd):
            tot[i] += sum(x[3] for x in out[d]) - EM["base_card"][(c, mode)][i]
    return task, tot


def ema_part(smoke=False):
    import run_ema_chop_exit as ecx
    b, dix = ecx.b, ecx.dix
    t00 = time.time()
    days = b._cached_load()
    srt = sorted(days)
    alld = [d for d in srt if START <= d <= END and full_session(days, d, dix)]
    dates = [d for d in alld if dt.date(2022, 10, 1) <= d <= dt.date(2023, 3, 31)] if smoke else alld
    print("Sea gauge, EMA cards (window 6). Prereg research/sea_gauge_prereg.md (%s). Trade days %d (%s..%s); batch "
          "148 had %d (%s). 2 cents a share a side judged (batch 148's). Seed %d. E_STAR %.6f S_STAR %d.%s" % (
              PREREG, len(dates), dates[0], dates[-1], ecx.NDAYS148, "SAME" if len(alld) == ecx.NDAYS148 else
              "DIFFERENT", SEED, E_STAR, S_STAR, " SMOKE (counts only, no $)." if smoke else ""))
    if len(alld) != ecx.NDAYS148:
        print("FAILED CHECK: trade-day count differs from batch 148. STOP.")
        return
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
    chunks = [dates[i::PROCS * 4] for i in range(PROCS * 4)]
    EVd = {}
    with ctx.Pool(PROCS) as pool:
        for part in pool.imap_unordered(b.events_job, chunks):
            EVd.update(part)
    b.G["EV"] = {c: {d: EVd[d][c] for d in dates} for c in ecx.CARDS}
    g, _M20 = load_gauge(days)
    fl = flags_of(g)
    lab = labels()
    EM.update(b=b, ns=build_ema_sim(ecx), dates=dates, flags=fl, cards=list(ecx.CARDS),
              F={d: next((i for i, x in enumerate(days[d]) if x["m"] >= b.FLAT_M), len(days[d])) for d in dates})
    tm = {ty: np.array([lab.get(d) == ty for d in dates]) for ty in TYPES}
    pm = [pmask(dates, i) for i in range(3)]
    print("   series and events built (%.0f s)" % (time.time() - t00))
    sys.stdout.flush()

    jobs = [(c, md, 0.02, None) for c in ecx.CARDS for md in ("OWN", "T100")]
    with ctx.Pool(PROCS) as pool:
        RB = {jb[:3]: out for jb, out, _ in pool.imap_unordered(ejob, jobs)}
        R148 = dict(pool.imap_unordered(ecx.job148, [jb[:3] for jb in jobs]))

    def norm(rows):
        return [tuple(round(v, 9) if isinstance(v, float) else v for v in r) for r in rows]

    if smoke:
        t0 = time.time()
        with ctx.Pool(PROCS) as pool:
            RV = {jb: (out, ref) for jb, out, ref in pool.imap_unordered(
                ejob, [(c, md, 0.02, gg) for c in ecx.CARDS for md in ("OWN", "T100") for gg in GAUGES])}
        print("   variant runs %.1f s (48 card-runs over %d days)" % (time.time() - t0, len(dates)))
        bad = sum(1 for jb in RB for d in dates if norm(RB[jb][d]) != norm(R148[jb][d]))
        print("   gauge-off simulator vs batch 148 sim_day: %s" % ("SAME" if bad == 0 else "DIFFERENT %d" % bad))
        for c in ecx.CARDS:
            print("   %-6s %s" % (c, "; ".join("%s base %d %s" % (md, sum(len(RB[(c, md, 0.02)][d]) for d in dates),
                                                                 " ".join("%s %d (ref %d)" % (
                                                                     gg, sum(len(RV[(c, md, 0.02, gg)][0][d])
                                                                             for d in dates),
                                                                     sum(RV[(c, md, 0.02, gg)][1].values()))
                                                                          for gg in GAUGES))
                                             for md in ("OWN", "T100"))))
        return

    # (0) reproduction
    print("(0) CHECKS")
    bad = sum(1 for jb in RB for d in dates if norm(RB[jb][d]) != norm(R148[jb][d]))
    print("   Gauge-off simulator vs batch 148's sim_day, 8 cards x OWN/T100 at 2c, every day: %s" % (
        "SAME on every trade" if bad == 0 else "FAILED CHECK (%d card-days differ)" % bad))
    csvp = os.path.join(REPO, "trader", "research", "batch148_trades.csv")
    ref = defaultdict(list)
    dset = set(str(d) for d in dates)
    for r in csv.DictReader(open(csvp)):
        if r["date"] in dset:
            ref[(r["card"], r["mode"])].append((r["date"], r["time"], r["direction"], r["entry"], r["exit"],
                                                r["pnl_2c"], r["reason"]))
    rbad = 0
    for c in ecx.CARDS:
        parts = []
        for md in ("OWN", "T100"):
            mine = []
            for d in dates:
                for r in RB[(c, md, 0.02)][d]:
                    mine.append((str(r[0]), ecx.hm(r[12]), "long" if r[2] > 0 else "short", "%.4f" % r[5],
                                 "%.4f" % r[8], "%.2f" % r[3], r[4]))
            okk = len(mine) == len(ref[(c, md)]) and sorted(mine) == sorted(ref[(c, md)]) and abs(
                sum(float(x[5]) for x in mine) - sum(float(x[5]) for x in ref[(c, md)])) < 0.005
            rbad += 0 if okk else 1
            parts.append("%s %d trades %s" % (md, len(mine), "MATCH" if okk else "MISMATCH"))
        print("   Reproduction vs trader/research/batch148_trades.csv (2c): %-6s %s" % (c, "; ".join(parts)))
    if bad or rbad:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print("   -> batch 148's OWN and T100 trades per card reproduced exactly.")
    print()
    rr = rough_rates(fl, dates, lab, "EMA trade days")
    print()
    sys.stdout.flush()

    base_card = {(c, md): np.array([sum(x[3] for x in RB[(c, md, 0.02)][d]) for d in dates])
                 for c in ecx.CARDS for md in ("OWN", "T100")}
    base_sum = {md: sum(base_card[(c, md)] for c in ecx.CARDS) for md in ("OWN", "T100")}
    print("(B) BASES (8-card sum, 2c)")
    for md in ("T100", "OWN"):
        a = base_sum[md]
        n = sum(len(RB[(c, md, 0.02)][d]) for c in ecx.CARDS for d in dates)
        print("   EMA %-4s n %d $%+.0f $/day %+.2f maxDD %.0f | dev %+.0f check %+.0f hold %+.0f | %s" % (
            md, n, a.sum(), a.mean(), b.maxdd_arr(a), a[pm[0]].sum(), a[pm[1]].sum(), a[pm[2]].sum(),
            " ".join("%s %+.0f" % (ty, a[tm[ty]].sum()) for ty in TYPES)))
    print()

    with ctx.Pool(PROCS) as pool:
        RV = {jb: (out, rf) for jb, out, rf in pool.imap_unordered(
            ejob, [(c, md, 0.02, gg) for c in ecx.CARDS for md in ("OWN", "T100") for gg in GAUGES])}
    off = offsets(len(dates))
    subidx = {gg: np.array([i for i, d in enumerate(dates) if fl[gg][d].any()], int) for gg in GAUGES}
    EM.update(off=off, subidx=subidx, base_card=base_card, base_sum=base_sum)
    tasks = [(md, gg, r) for md in ("T100", "OWN") for gg in GAUGES for r in range(NCTRL)]
    t0 = time.time()
    ctrl = defaultdict(dict)
    with ctx.Pool(PROCS) as pool:
        for (md, gg, r), tot in pool.imap_unordered(ectrl, tasks, chunksize=2):
            ctrl[(md, gg)][r] = tot
    print("(C) random-flag controls: %d runs (8 cards each) in %.0f s" % (len(tasks), time.time() - t0))
    print()

    part = {"rough": rr, "trials": {}, "info": {}}
    print("(V) VARIANTS (8-card sum; diff = variant minus base, daily, every trade day; judged at 2c)")
    for md in ("T100", "OWN"):
        for gg in GAUGES:
            name = "EMA%s-%s" % (md, gg)
            vcard = {c: np.array([sum(x[3] for x in RV[(c, md, 0.02, gg)][0][d]) for d in dates])
                     for c in ecx.CARDS}
            vd = sum(vcard.values())
            b1 = base_sum[md]
            df = vd - b1
            C = np.array([ctrl[(md, gg)][r] for r in range(NCTRL)])
            J = judge(dates, vd, b1, C[:, pm[2]].mean(axis=1), C.mean(axis=1))
            nrows = sum(len(RV[(c, md, 0.02, gg)][0][d]) for c in ecx.CARDS for d in dates)
            nbase = sum(len(RB[(c, md, 0.02)][d]) for c in ecx.CARDS for d in dates)
            refd = Counter()
            for c in ecx.CARDS:
                for (d, _c), v in RV[(c, md, 0.02, gg)][1].items():
                    refd[d] += v
            J.update(maxdd=b.maxdd_arr(vd), maxdd_base=b.maxdd_arr(b1), trades=nrows, trades_base=nbase,
                     total=float(vd.sum()), total_base=float(b1.sum()), refused=int(sum(refd.values())))
            bytype = {}
            for ty in TYPES:
                m = tm[ty]
                ds = [d for d, k in zip(dates, m) if k]
                bytype[ty] = {"n": int(m.sum()), "mean": float(df[m].mean()), "t": tstat(df[m]),
                              "sum": float(df[m].sum()),
                              "trades": sum(len(RV[(c, md, 0.02, gg)][0][d]) for c in ecx.CARDS for d in ds),
                              "trades_base": sum(len(RB[(c, md, 0.02)][d]) for c in ecx.CARDS for d in ds),
                              "refused": int(sum(refd[d] for d in ds)), "base_sum": float(b1[m].sum()),
                              "var_sum": float(vd[m].sum())}
            J["bytype"] = bytype
            J["csv"] = write_csv(name + "_vs_" + md, dates, df)
            part["trials"][name] = J
            print("-- %s %s (base EMA %s)%s" % (name, J["verdict"], md, "" if not J["fails"] else ": " +
                                                "; ".join(J["fails"])))
            print("   n %d (base %d) $%+.0f (base %+.0f) $/day %+.2f worst day %+.0f maxDD %.0f (base %.0f) | entries"
                  " refused by the gauge %d" % (nrows, nbase, vd.sum(), b1.sum(), vd.mean(), vd.min(), J["maxdd"],
                                                J["maxdd_base"], J["refused"]))
            print("   variant $ dev %+.0f check %+.0f hold %+.0f" % tuple(vd[m].sum() for m in pm))
            print("   diff/day dev %+.2f check %+.2f hold %+.2f | all %s | boot t %+.2f" % (
                J["dev"], J["check"], J["hold"], desc(df), J["boot_t"]))
            print("   random-flag control (200 rotations): hold mean/day variant %+.2f vs control mean %+.2f, p95 %+.2f"
                  " -> percentile %.1f; full-sample percentile %.1f" % (
                      J["hold_mean"], J["ctrl_hold_mean"], J["ctrl_p95"], J["ctrl_pct_hold"], J["ctrl_pct_full"]))
            print("   by day type: %s" % " | ".join(
                "%s %s; trades %d -> %d, refused %d" % (ty, desc(df, tm[ty]), bytype[ty]["trades_base"],
                                                       bytype[ty]["trades"], bytype[ty]["refused"]) for ty in TYPES))
            print("   per card (diff vs base, $/day dev / check / hold, all t):")
            for c in ecx.CARDS:
                dc = vcard[c] - base_card[(c, md)]
                print("      %-6s %+7.2f %+7.2f %+7.2f | total %+7.0f t %+5.2f" % (
                    c, dc[pm[0]].mean(), dc[pm[1]].mean(), dc[pm[2]].mean(), dc.sum(), tstat(dc)))
            sys.stdout.flush()
    with open(os.path.join(OUTDIR, "ema_part.json"), "w") as fh:
        json.dump(part, fh, indent=1)
    print("(done in %.0f s)" % (time.time() - t00))


# ---------------------------------------------------------------- summary

def summary():
    P = {}
    for k in ("desk", "ema"):
        with open(os.path.join(OUTDIR, "%s_part.json" % k)) as fh:
            P[k] = json.load(fh)
    trials = dict(P["desk"]["trials"])
    trials.update(P["ema"]["trials"])
    print("SEA GAUGE SUMMARY (prereg %s). Desk judged at 1c (11 lines), EMA at 2c (8 cards). diff = variant minus base,"
          " $ per trade day." % PREREG)
    print("%-12s %-4s %8s %8s %8s %6s %6s %7s %6s %9s %9s %8s" % (
        "trial", "", "dev", "check", "hold", "t", "boot", "ctrl%", "full%", "maxDD", "base DD", "refused"))
    for name in ["%s-%s" % (bb, gg) for bb in ("W1TAKE", "W2TAKE", "EMAT100", "EMAOWN") for gg in GAUGES]:
        J = trials[name]
        print("%-12s %-4s %+8.2f %+8.2f %+8.2f %+6.2f %+6.2f %7.1f %6.1f %9.0f %9.0f %8d%s" % (
            name, J["verdict"], J["dev"], J["check"], J["hold"], J["t"], J["boot_t"], J["ctrl_pct_hold"],
            J["ctrl_pct_full"], J["maxdd"], J["maxdd_base"], J["refused"],
            "" if not J["fails"] else "  (" + "; ".join(J["fails"]) + ")"))
    print()
    print("Information (not trials): the same gauges on the NOTAKE desks (1c)")
    for name, J in P["desk"]["info"].items():
        print("%-12s diff/day dev %+.2f check %+.2f hold %+.2f all %+.2f t %+.2f boot %+.2f | maxDD %.0f vs %.0f" % (
            name, J["dev"], J["check"], J["hold"], J["all"], J["t"], J["boot_t"], J["maxdd"], J["maxdd_base"]))
    print()
    print("BY DAY TYPE (day_labels.csv, hindsight): diff $/day (t) and trades base -> variant, entries refused")
    for name in ["%s-%s" % (bb, gg) for bb in ("W1TAKE", "W2TAKE", "EMAT100", "EMAOWN") for gg in GAUGES]:
        bt = trials[name]["bytype"]
        print("%-12s %s" % (name, " | ".join("%s %+7.2f (t %+5.2f) %d->%d ref %d" % (
            ty, bt[ty]["mean"], bt[ty]["t"], bt[ty]["trades_base"], bt[ty]["trades"], bt[ty]["refused"])
            for ty in TYPES)))
    print()
    print("ROUGH RATES (share of decision minutes; days = share of days with any ROUGH minute), desk trade days")
    for gg in GAUGES:
        r = P["desk"]["rough"][gg]
        print("   %s all %.3f | CHOP %.3f (days %.3f) TREND %.3f (days %.3f) OTHER %.3f (days %.3f) | dev %.3f check "
              "%.3f hold %.3f" % (gg, r["all"], r["CHOP"], r["CHOP_days"], r["TREND"], r["TREND_days"], r["OTHER"],
                                  r["OTHER_days"], r["dev"], r["check"], r["hold"]))
    out = {k: {kk: vv for kk, vv in v.items() if kk != "bytype"} for k, v in trials.items()}
    for k in out:
        out[k]["bytype"] = trials[k]["bytype"]
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print()
    print("Research only. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card Jose and Major decide"
          " (Major first). Window 3 Original Cards: out of scope (its own container).")


if __name__ == "__main__":
    sm = os.environ.get("SG_SMOKE")
    if sm == "calibrate":
        calibrate()
        sys.exit(0)
    if E_STAR is None or S_STAR is None:
        raise SystemExit("cut points not frozen: run SG_SMOKE=calibrate and freeze E_STAR / S_STAR first")
    if sm == "desk":
        desk_part(smoke=True)
    elif sm == "ema":
        ema_part(smoke=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "desk":
        desk_part()
    elif len(sys.argv) > 1 and sys.argv[1] == "ema":
        ema_part()
    elif len(sys.argv) > 1 and sys.argv[1] == "summary":
        summary()
    else:
        raise SystemExit(__doc__)
