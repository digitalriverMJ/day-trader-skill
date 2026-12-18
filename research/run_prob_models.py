"""Probability models (Jose, Fri 18 Dec 2026: "test the probability models"; ideas I-20261218-P1 and -P2).
Pre-registered in research/prob_models_prereg.md (commit 280b99c) before this code existed; 10 trials registered in
trader-desk/trial_ledger.py (families prob-hmm and prob-bayes, origin human, window DESK) before the first result run.

Research only, shadow: no orders, no broker calls, no downloads (cached data only), no change to a card, trader-desk/,
research/run_desk_chop_exit.py, research/run_ema_chop_exit.py, research/run_sea_gauge.py or research/day_lenses.py
(all imported or read, not edited), a live runner or a scheduled task. Windows 1-3 stay frozen; a PASS is only a
candidate for a shadow card Jose and Major decide (Major first).

PART A (prob-hmm): 3-state Gaussian HMM, numpy forward-backward and Baum-Welch (hmmlearn not used), on QQQ 5-minute
  log returns standardised by M20 / open; fit on DEV full sessions only, 5 seeds, best log-likelihood kept, frozen in
  trader/research/prob_models/hmm_params.json (sha256 in HMM_SHA below, checked before any result). Labels by mean:
  UP highest, DOWN lowest, CHOP middle. Forward filter only, reset to the stationary distribution each morning.
  Stage 1: A1 (P(CHOP) at 10:30..14:30 vs next-hour ER), A2 (P(CHOP) at 10:30 vs rest-of-day ER and CHOP/TREND AUC),
  each against the 8 lenses of research/day_lenses.py. Stage 2 (W1/W2 NOTAKE, no new entries 10:30..15:53 while
  P(CHOP) >= 0.70, rotated-flag control) runs only if A1 or A2 passes.
PART B (prob-bayes): each line / card trades on day D only if the weighted sum of its past shadow trade $ (half-life
  60 trades) is >= 0, i.e. posterior P(mean > 0) >= 0.50 under the N(0, sigma^2 / 20) prior; always on before 20
  trades. Desk W1/W2 TAKE/NOTAKE in the rebuilt chop-exit engine (OFF days refused at the open_ call); EMA OWN/T100
  composed from batch 148's per-card daily $. Random-day control with the same off days per line and period.

Usage (RESEARCH_DATA defaults to the desk scratchpad nas folder, as the imported engines do):
  PM_SMOKE=fit python3 -I research/run_prob_models.py        dev-only HMM fit, writes hmm_params.json (no outcome)
  PM_SMOKE=1 python3 -I research/run_prob_models.py          small date ranges, counts only, no $
  nice -n 10 python3 -I research/run_prob_models.py stage1 > trader/research/prob_models_stage1.txt
  nice -n 10 python3 -I research/run_prob_models.py desk   > trader/research/prob_models_desk.txt
  nice -n 10 python3 -I research/run_prob_models.py ema    > trader/research/prob_models_ema.txt
  python3 -I research/run_prob_models.py summary           > trader/research/prob_models_out.txt
AMENDMENTS: none.
"""
import csv
import datetime as dt
import hashlib
import inspect
import json
import math
import multiprocessing as mp
import os
import sys
import time
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import run_sea_gauge as sg  # noqa: E402

PREREG = "280b99c"
SEED = 20261218
NCTRL = 200
PROCS = int(os.environ.get("PM_PROCS", "4"))
START, END = dt.date(2016, 4, 1), dt.date(2026, 12, 10)
PER = sg.PER
PN = ("dev", "check", "hold")
TYPES = ("CHOP", "TREND", "OTHER")
OUTDIR = os.path.join(REPO, "trader", "research", "prob_models")
PARAMS = os.path.join(OUTDIR, "hmm_params.json")
HOUR_CSV = os.path.join(REPO, "trader", "research", "hour_lenses.csv")
DAY_CSV = os.path.join(REPO, "trader", "research", "day_lenses.csv")
LENSES = ("er", "chop", "hurst", "wave_fast", "wave_swell", "four_fast", "four_swell", "pent")
SLOTS = (630, 690, 750, 810, 870)
BLK0, BLK1 = 630, 953                     # stage 2 decision minutes 10:30..15:53
NB = BLK1 - BLK0 + 1
PCUT = 0.70
HALF = 60.0
PRIOR_N = 20.0
MIN_TR = 20
NSEEDS = 5
MAXIT = 500
TOL = 0.01
HMM_SHA = "c21479972c6d6f901f42ee12803c7c7004bd17bd52f8ebef0fd745fc26e775ce"  # PM_SMOKE=fit, dev only, seed 20261218
LINES_DESK = None


def per_idx(d):
    for i, p in enumerate(PER):
        if p[1] <= d <= p[2]:
            return i
    return None


# ================================================================ PART A: the HMM

def m20_open(days):
    srt = sorted(days)
    rng_ = {d: max(b["h"] for b in days[d]) - min(b["l"] for b in days[d]) for d in srt}
    pos = {d: i for i, d in enumerate(srt)}
    out = {}
    for d in srt:
        if START <= d <= END and pos[d] >= 20:
            out[d] = float(np.median([rng_[x] for x in srt[pos[d] - 20:pos[d]]])) / days[d][0]["o"]
    return out


def returns_day(bars, scale):
    """z(k) for the 5-minute grid; z[k] is known at minute 575 + 5k."""
    last_m = bars[-1]["m"]
    o = bars[0]["o"]
    cl = []
    bi, last = 0, o
    k = 0
    while 574 + 5 * k <= min(last_m, 959):
        lim = 574 + 5 * k
        while bi < len(bars) and bars[bi]["m"] <= lim:
            last = bars[bi]["c"]
            bi += 1
        cl.append(last)
        k += 1
    c = np.array([o] + cl)
    return np.log(c[1:] / c[:-1]) / scale


def em_fit(X, seed, s2, m):
    """Baum-Welch on N equal-length sequences X (N, T). Returns params and log-likelihood."""
    rng = np.random.default_rng(seed)
    mu = m + math.sqrt(s2) * rng.normal(0.0, 1.0, 3)
    v = s2 * rng.uniform(0.5, 2.0, 3)
    A = 0.7 * np.eye(3) + 0.3 * rng.dirichlet(np.ones(3), size=3)
    pi = np.ones(3) / 3
    floor = 0.001 * s2
    N, T = X.shape
    prev = -np.inf
    ll = -np.inf
    it = 0
    for it in range(1, MAXIT + 1):
        lB = -0.5 * (X[:, :, None] - mu) ** 2 / v - 0.5 * np.log(2 * np.pi * v)
        mx = lB.max(2)
        Bm = np.exp(lB - mx[:, :, None])          # scaled per (n, t); gamma and xi do not change
        al = np.empty((N, T, 3))
        c = np.empty((N, T))
        a = pi * Bm[:, 0]
        c[:, 0] = a.sum(1)
        al[:, 0] = a / c[:, 0, None]
        for t in range(1, T):
            a = (al[:, t - 1] @ A) * Bm[:, t]
            c[:, t] = a.sum(1)
            al[:, t] = a / c[:, t, None]
        be = np.empty((N, T, 3))
        be[:, T - 1] = 1.0
        for t in range(T - 2, -1, -1):
            be[:, t] = ((Bm[:, t + 1] * be[:, t + 1]) @ A.T) / c[:, t + 1, None]
        ll = float(np.log(c).sum() + mx.sum())
        ga = al * be
        ga /= ga.sum(2, keepdims=True)
        xi = np.einsum("nti,ij,ntj->ij", al[:, :-1], A, Bm[:, 1:] * be[:, 1:] / c[:, 1:, None])
        pi = ga[:, 0].mean(0)
        A = xi / xi.sum(1, keepdims=True)
        w = ga.sum((0, 1))
        mu = (ga * X[:, :, None]).sum((0, 1)) / w
        v = np.maximum((ga * (X[:, :, None] - mu) ** 2).sum((0, 1)) / w, floor)
        if ll - prev < TOL:
            break
        prev = ll
    return {"pi": pi.tolist(), "A": A.tolist(), "mu": mu.tolist(), "var": v.tolist(), "loglik": ll, "iters": it}


def stationary(A):
    w, V = np.linalg.eig(np.asarray(A).T)
    k = int(np.argmin(np.abs(w - 1)))
    s = np.real(V[:, k])
    return s / s.sum()


def fit():
    import run_batch88 as b88
    import desk_index as dix
    days = b88.load()
    sc = m20_open(days)
    dev = [d for d in sorted(sc) if PER[0][1] <= d <= PER[0][2] and sg.full_session(days, d, dix)]
    X = np.array([returns_day(days[d], sc[d]) for d in dev])
    assert X.shape[1] == 78, X.shape
    s2, m = float(X.var()), float(X.mean())
    print("HMM FIT (dev full sessions only; no ER, no label, no $, no date after 2021-12-31)")
    print("   dev sessions %d, returns per session %d, observations %d; mean z %.5f, var z %.6f" % (
        len(dev), X.shape[1], X.size, m, s2))
    fits = []
    for k in range(NSEEDS):
        t0 = time.time()
        f = em_fit(X, SEED + k, s2, m)
        fits.append((f["loglik"], -k, k, f))
        print("   seed %d: loglik %.3f after %d iterations (%.0f s); mu %s var %s" % (
            SEED + k, f["loglik"], f["iters"], time.time() - t0, np.round(f["mu"], 5).tolist(),
            np.round(f["var"], 6).tolist()))
    best = max(fits)[3]
    kbest = max(fits)[2]
    order = np.argsort(best["mu"])
    lab = {"DOWN": int(order[0]), "CHOP": int(order[1]), "UP": int(order[2])}
    st = stationary(best["A"])
    out = dict(best, seed=SEED + kbest, stationary=st.tolist(), labels=lab, dev_sessions=len(dev), obs=int(X.size),
               all_seeds=[{"seed": SEED + k, "loglik": f["loglik"], "iters": f["iters"]} for _l, _n, k, f in fits],
               prereg=PREREG, written=dt.datetime.now().isoformat(timespec="seconds"))
    os.makedirs(OUTDIR, exist_ok=True)
    blob = json.dumps(out, indent=1, sort_keys=True)
    with open(PARAMS, "w") as fh:
        fh.write(blob)
    print("   kept seed %d (loglik %.3f). Labels %s. Stationary %s" % (SEED + kbest, best["loglik"], lab,
                                                                     np.round(st, 4).tolist()))
    print("   A = %s" % np.round(best["A"], 4).tolist())
    print("   frozen: %s sha256 %s" % (os.path.relpath(PARAMS, REPO), hashlib.sha256(blob.encode()).hexdigest()))


def load_params():
    blob = open(PARAMS).read()
    sha = hashlib.sha256(blob.encode()).hexdigest()
    if HMM_SHA is None or sha != HMM_SHA:
        raise SystemExit("FAILED CHECK: hmm_params.json sha256 %s differs from the frozen %s" % (sha, HMM_SHA))
    return json.loads(blob)


def filt(z, P):
    """P(CHOP) after each return (forward filter, stationary start)."""
    A = np.array(P["A"])
    mu, v = np.array(P["mu"]), np.array(P["var"])
    a = np.array(P["stationary"])
    out = np.empty(len(z))
    ci = P["labels"]["CHOP"]
    for k, x in enumerate(z):
        if k:
            a = a @ A
        lb = -0.5 * (x - mu) ** 2 / v - 0.5 * np.log(2 * np.pi * v)
        a = a * np.exp(lb - lb.max())
        a = a / a.sum()
        out[k] = a[ci]
    return out


def pchop_at(pc, t, P):
    if t < 575 or not len(pc):
        return float(P["stationary"][P["labels"]["CHOP"]])
    k = min((t - 575) // 5, len(pc) - 1)
    return float(pc[k])


def hmm_all(days, P):
    sc = m20_open(days)
    return {d: filt(returns_day(days[d], sc[d]), P) for d in sorted(sc)}


def block_flags(pcs, P):
    out = {}
    for d, pc in pcs.items():
        out[d] = np.array([pchop_at(pc, t, P) >= PCUT for t in range(BLK0, BLK1 + 1)])
    return out


# ---------------------------------------------------------------- stage 1 statistics

def rankavg(a):
    a = np.asarray(a, float)
    sorter = np.argsort(a, kind="mergesort")
    inv = np.empty(len(a), int)
    inv[sorter] = np.arange(len(a))
    s = a[sorter]
    obs = np.r_[True, s[1:] != s[:-1]]
    dense = obs.cumsum()[inv]
    cnt = np.r_[np.nonzero(obs)[0], len(a)]
    return 0.5 * (cnt[dense] + cnt[dense - 1] + 1)


def u_of(a):
    return (rankavg(a) - 0.5) / len(a)


def pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    x, y = x - x.mean(), y - y.mean()
    den = math.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / den) if den > 0 else float("nan")


def auc(score, pos):
    score, pos = np.asarray(score, float), np.asarray(pos, bool)
    n1, n0 = pos.sum(), (~pos).sum()
    if not n1 or not n0:
        return float("nan")
    r = rankavg(score)
    return float((r[pos].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def read_lenses():
    hour = {}
    for r in csv.DictReader(open(HOUR_CSV)):
        d = dt.date.fromisoformat(r["date"])
        vals = {}
        for k in LENSES:
            try:
                vals[k] = float(r[k])
            except (ValueError, TypeError):
                vals[k] = float("nan")
        hour[(d, int(r["win_idx"]))] = vals
    day = {}
    for r in csv.DictReader(open(DAY_CSV)):
        d = dt.date.fromisoformat(r["date"])
        vals = {}
        for k in LENSES + ("rod",):
            col = "rod_lens_er" if k == "rod" else "m1030_lens_" + k
            try:
                vals[k] = float(r.get(col, ""))
            except (ValueError, TypeError):
                vals[k] = float("nan")
        day[d] = vals
    return hour, day


def finite(*xs):
    return all(x is not None and math.isfinite(x) for x in xs)


def stage1():
    import run_batch88 as b88
    P = load_params()
    t00 = time.time()
    days = b88.load()
    pcs = hmm_all(days, P)
    hour, dayl = read_lenses()
    lab = sg.labels()
    os.makedirs(OUTDIR, exist_ok=True)
    print("PROBABILITY MODELS, PART A STAGE 1 (prereg research/prob_models_prereg.md, %s). HMM params sha256 %s "
          "(frozen, checked). Sessions with a P(CHOP) path %d (%.0f s)." % (PREREG, HMM_SHA[:16], len(pcs),
                                                                         time.time() - t00))
    print("   HMM: seed %d, dev loglik %.3f, labels %s, stationary %s" % (
        P["seed"], P["loglik"], P["labels"], np.round(P["stationary"], 4).tolist()))
    for nm in ("UP", "CHOP", "DOWN"):
        i = P["labels"][nm]
        print("      %-4s mu %+.5f sd %.5f (z units: 5-min return / (M20/open)); stay prob %.4f" % (
            nm, P["mu"][i], math.sqrt(P["var"][i]), P["A"][i][i]))
    print("   seeds: %s" % "; ".join("%d %.3f (%d it)" % (s["seed"], s["loglik"], s["iters"]) for s in P["all_seeds"]))
    print()
    res = {}

    # ---- A1
    pairs = defaultdict(list)       # period -> list of (date, slot, P, target, lenses...)
    for d, pc in pcs.items():
        pi = per_idx(d)
        if pi is None:
            continue
        for s, t in enumerate(SLOTS, start=1):
            tg = hour.get((d, s + 1), {}).get("er")
            ln = hour.get((d, s))
            if ln is None or not finite(tg) or not finite(*[ln[k] for k in LENSES]):
                continue
            pairs[pi].append((d, s, pchop_at(pc, t, P), tg, [ln[k] for k in LENSES]))
    print("A1: P(CHOP) at 10:30, 11:30, 12:30, 13:30, 14:30 vs the next hour's ER (pooled Spearman, ranks within "
          "period and slot). Expected rho <= -0.10.")
    a1 = {"rho": [], "lens_best": [], "lens_best_name": [], "pass_parts": []}
    series1 = {}
    for i in range(3):
        rows = pairs[i]
        uP, uY, uL = [], [], [[] for _ in LENSES]
        dd = []
        per_slot = []
        for s in range(1, 6):
            rs = [r for r in rows if r[1] == s]
            if len(rs) < 3:
                continue
            up, uy = u_of([r[2] for r in rs]), u_of([r[3] for r in rs])
            uP += up.tolist()
            uY += uy.tolist()
            dd += [r[0] for r in rs]
            for j in range(len(LENSES)):
                uL[j] += u_of([r[4][j] for r in rs]).tolist()
            per_slot.append("%s %+.3f" % ("%02d:30" % (9 + s), pearson(up, uy)))
        rho = pearson(uP, uY)
        lr = [pearson(uL[j], uY) for j in range(len(LENSES))]
        jb = int(np.nanargmax(np.abs(lr)))
        a1["rho"].append(rho)
        a1["lens_best"].append(abs(lr[jb]))
        a1["lens_best_name"].append(LENSES[jb])
        print("   %-5s pairs %5d: HMM rho %+.4f | lenses %s | best lens %s |rho| %.4f" % (
            PN[i], len(uP), rho, " ".join("%s %+.4f" % (k, x) for k, x in zip(LENSES, lr)), LENSES[jb], abs(lr[jb])))
        print("         HMM by slot: %s" % " ".join(per_slot))
        acc = defaultdict(list)
        for d, a, b in zip(dd, uP, uY):
            acc[d].append(-12.0 * (a - 0.5) * (b - 0.5))
        for d, v in acc.items():
            series1[d] = float(np.mean(v))
        if i == 0:
            print("         lens reproduction (dev, vs lenses_dev_out.txt pooled): er %+.4f (study -0.005), chop %+.4f "
                  "(study +0.014 raw, -0.014 oriented) -> %s" % (
                      lr[0], lr[1], "same within 0.005" if abs(lr[0] + 0.005) <= 0.005 and abs(lr[1] - 0.014) <= 0.005
                      else "DID NOT REPRODUCE within 0.005"))
    fails = []
    if not all(r <= -0.10 for r in a1["rho"]):
        fails.append("rho not <= -0.10 in every period")
    if not all(abs(r) > b for r, b in zip(a1["rho"], a1["lens_best"])):
        fails.append("does not beat the best lens in every period")
    a1["verdict"] = "FAIL" if fails else "PASS"
    a1["fails"] = fails
    print("   -> A1 %s%s" % (a1["verdict"], "" if not fails else " (" + "; ".join(fails) + ")"))
    print()

    # ---- A2
    print("A2: P(CHOP) at 10:30 vs the rest-of-day ER (rod_lens_er; Spearman, expected <= -0.10) and AUC CHOP vs TREND "
          "days (day_labels.csv; expected >= 0.60).")
    a2 = {"rho": [], "lens_best_rho": [], "auc": [], "lens_best_auc": [], "lens_rho_name": [], "lens_auc_name": []}
    series2 = {}
    for i in range(3):
        ds = [d for d in sorted(pcs) if per_idx(d) == i and d in dayl and finite(dayl[d]["rod"])
              and finite(*[dayl[d][k] for k in LENSES])]
        Pv = np.array([pchop_at(pcs[d], 630, P) for d in ds])
        Y = np.array([dayl[d]["rod"] for d in ds])
        Lm = np.array([[dayl[d][k] for k in LENSES] for d in ds])
        up, uy = u_of(Pv), u_of(Y)
        rho = pearson(up, uy)
        lr = [pearson(u_of(Lm[:, j]), uy) for j in range(len(LENSES))]
        jb = int(np.nanargmax(np.abs(lr)))
        for d, a, b in zip(ds, up, uy):
            series2[d] = float(-12.0 * (a - 0.5) * (b - 0.5))
        ct = [j for j, d in enumerate(ds) if lab.get(d) in ("CHOP", "TREND")]
        pos = np.array([lab[ds[j]] == "CHOP" for j in ct])
        A = auc(Pv[ct], pos)
        la = [auc(Lm[ct, j], pos) for j in range(len(LENSES))]
        lab_ = [max(x, 1 - x) for x in la]
        ja = int(np.nanargmax(lab_))
        a2["rho"].append(rho)
        a2["lens_best_rho"].append(abs(lr[jb]))
        a2["lens_rho_name"].append(LENSES[jb])
        a2["auc"].append(A)
        a2["lens_best_auc"].append(lab_[ja])
        a2["lens_auc_name"].append(LENSES[ja])
        print("   %-5s days %4d: HMM rho %+.4f | lenses %s | best lens %s |rho| %.4f" % (
            PN[i], len(ds), rho, " ".join("%s %+.4f" % (k, x) for k, x in zip(LENSES, lr)), LENSES[jb], abs(lr[jb])))
        print("         CHOP %d vs TREND %d days: HMM AUC %.4f | lenses %s | best lens %s %.4f" % (
            int(pos.sum()), int((~pos).sum()), A, " ".join("%s %.3f" % (k, x) for k, x in zip(LENSES, la)),
            LENSES[ja], lab_[ja]))
        if i == 0:
            print("         lens reproduction (dev, vs lenses_dev_out.txt): 10:30 er vs rod ER %+.4f (study +0.055) -> %s"
                  % (lr[0], "same within 0.005" if abs(lr[0] - 0.055) <= 0.005 else "DID NOT REPRODUCE within 0.005"))
    fails = []
    if not all(r <= -0.10 for r in a2["rho"]):
        fails.append("rho not <= -0.10 in every period")
    if not all(abs(r) > b for r, b in zip(a2["rho"], a2["lens_best_rho"])):
        fails.append("rho does not beat the best lens in every period")
    if not all(a >= 0.60 for a in a2["auc"]):
        fails.append("AUC not >= 0.60 in every period")
    if not all(a > b for a, b in zip(a2["auc"], a2["lens_best_auc"])):
        fails.append("AUC does not beat the best lens in every period")
    a2["verdict"] = "FAIL" if fails else "PASS"
    a2["fails"] = fails
    print("   -> A2 %s%s" % (a2["verdict"], "" if not fails else " (" + "; ".join(fails) + ")"))
    print()

    # ---- how often P(CHOP) >= 0.70 (the stage-2 flag)
    fl = block_flags(pcs, P)
    print("(R) share of minutes 10:30..15:53 with P(CHOP) >= %.2f (the stage-2 flag; share of days with any):" % PCUT)
    for i in range(3):
        ds = [d for d in fl if per_idx(d) == i]
        Am = np.array([fl[d] for d in ds])
        print("   %-5s %.3f (days %.3f)" % (PN[i], Am.mean(), Am.any(1).mean()))
    for ty in TYPES:
        ds = [d for d in fl if lab.get(d) == ty and per_idx(d) is not None]
        Am = np.array([fl[d] for d in ds])
        print("   %-5s %.3f (days %.3f, n %d)" % (ty, Am.mean(), Am.any(1).mean(), len(ds)))
    mp_ = {ty: float(np.mean([pchop_at(pcs[d], 630, P) for d in pcs if lab.get(d) == ty and per_idx(d) is not None]))
           for ty in TYPES}
    print("   mean P(CHOP) at 10:30 by day type: %s" % " ".join("%s %.3f" % (k, v) for k, v in mp_.items()))

    for nm, ser in (("A1", series1), ("A2", series2)):
        p = os.path.join(OUTDIR, "%s_score.csv" % nm)
        with open(p, "w") as fh:
            fh.write("date,score\n")
            for d in sorted(ser):
                fh.write("%s,%.8f\n" % (d.isoformat(), ser[d]))
        print("   ledger series (rank score, not $): %s, days %d, mean %+.4f" % (
            os.path.relpath(p, REPO), len(ser), np.mean(list(ser.values()))))
    res = {"A1": a1, "A2": a2, "stage2": "RUN" if "PASS" in (a1["verdict"], a2["verdict"]) else "NOT RUN"}
    with open(os.path.join(OUTDIR, "stage1.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    print()
    print("STAGE 1: A1 %s, A2 %s -> stage 2 %s" % (a1["verdict"], a2["verdict"], res["stage2"]))


# ================================================================ desk engine (windows 1 and 2)

PM_DESK_REP = ('            open_(l, jj, P, S, q, side, E)\n',
               '            if OFF is not None and (D["d"], c["cid"]) in OFF:\n'
               '                REFUSED[(D["d"], c["cid"])] = REFUSED.get((D["d"], c["cid"]), 0) + 1\n'
               '                return\n'
               '            if BLK is not None:\n'
               '                _m = D["B"][jj]["m"]\n'
               '                _f = BLK.get(D["d"])\n'
               '                if _f is not None and 630 <= _m <= 953 and _f[_m - 630]:\n'
               '                    REFUSED[(D["d"], c["cid"])] = REFUSED.get((D["d"], c["cid"]), 0) + 1\n'
               '                    return\n'
               '            open_(l, jj, P, S, q, side, E)\n')
DK = {}
MODE = {"TAKE": "P100", "NOTAKE": "PNONE"}


def build_desk_engine(dce):
    b144, b149, b108, b131 = dce.b144, dce.b149, dce.b108, dce.b131
    src = inspect.getsource(b108.sim_desk)
    for old, new in b144.B131_REPS + b144.STEP_REPS + b149.ACCT_REPS + dce.MY_REPS + [PM_DESK_REP]:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_pm(")
    ns = dict(vars(b108))
    ns["entry_px"] = b131.entry_px131
    ns.update(STEP=None, ACCT=None, ACCT_STOPDAY=False, DMAX={}, SW=None, TK2=None, STOPDAY=False, QLOG={},
              TAKE_ON=dce.take_on, DIST=dce.dist, OFF=None, BLK=None, REFUSED={})
    ns["MODES"] = dict(ns["MODES"], P100={"shared": False, "take": 100.0, "half": False})
    exec(compile(src, "<sim_pm>", "exec"), ns)
    return ns


def drun(w, bn, cost=1, off=None, blk=None, days=None):
    dce, NS = DK["dce"], DK["NS"]
    cards, gate, lim = dce.window_setup(w)
    NS.update(COST=dce.b107.COST * cost, SW=None, TK2=None, STOPDAY=False, DAY_LIMIT=lim, DMAX={}, OFF=off, BLK=blk,
              REFUSED={})
    rows = NS["sim_pm"](cards, gate, DK["DAYS"] if days is None else days, MODE[bn])
    ref = dict(NS["REFUSED"])
    NS.update(OFF=None, BLK=None, DAY_LIMIT=DK["DAY_LIMIT0"], REFUSED={})
    return rows, ref


# ================================================================ PART B: the Bayes schedule

def schedule(trades, dates, dev_hi=PER[0][2]):
    """trades: list of (date, order key, $) of ONE line, any order. Returns (on: bool array over dates, P array, sigma).
    On day D: n = trades before D; off iff n >= MIN_TR and sum(w x) < 0 (w = 0.5^((n - i) / HALF))."""
    tr = sorted(trades, key=lambda r: (r[0], r[1]))
    devx = [x for d, _k, x in tr if d <= dev_hi]
    sigma = float(np.std(devx, ddof=1)) if len(devx) >= 2 else float("nan")
    lam = 0.5 ** (1.0 / HALF)
    S = W = 0.0
    n = 0
    i = 0
    on = np.ones(len(dates), bool)
    Pp = np.full(len(dates), np.nan)
    for k, D in enumerate(dates):
        while i < len(tr) and tr[i][0] < D:
            S = S * lam + tr[i][2]
            W = W * lam + 1.0
            n += 1
            i += 1
        if n >= MIN_TR:
            on[k] = S >= 0.0
        if n and sigma > 0:
            Pp[k] = 0.5 * (1 + math.erf((S / (sigma * math.sqrt(PRIOR_N + W))) / math.sqrt(2)))
    return on, Pp, sigma


def rand_off(on_by_line, dates, rng):
    """Same number of off days per line and period, days drawn uniformly without replacement in the period."""
    pidx = np.array([per_idx(d) for d in dates])
    out = {}
    for ln in sorted(on_by_line):
        on = on_by_line[ln]
        new = np.ones(len(dates), bool)
        for i in range(3):
            idx = np.flatnonzero(pidx == i)
            k = int((~on[idx]).sum())
            if k:
                new[rng.choice(idx, size=k, replace=False)] = False
        out[ln] = new
    return out


def off_set(on_by_line, dates):
    return {(d, ln) for ln, on in on_by_line.items() for d, o in zip(dates, on) if not o}


def dctrl(task):
    key, r = task
    w, bn = key
    off = off_set(DK["ctrl_on"][key][r], DK["dates"])
    rows, _ = drun(w, bn, 1, off)
    return task, DK["dce"].b108.daily(rows, DK["dates"])


def d2ctrl(task):
    w, r = task
    fl = DK["blk"]
    dates = DK["dates"]
    off = DK["blk_off"][r]
    rot = {d: np.roll(fl[d], int(o)) for d, o in zip(dates, off)}
    rows, _ = drun(w, "NOTAKE", 1, None, rot)
    return task, DK["dce"].b108.daily(rows, dates)


def day_types(dates):
    lab = sg.labels()
    return {ty: np.array([lab.get(d) == ty for d in dates]) for ty in TYPES}


def print_trial(name, J, vd, bd, tm, dates, extra=""):
    pm = [sg.pmask(dates, i) for i in range(3)]
    df = vd - bd
    print("-- %s %s%s" % (name, J["verdict"], "" if not J["fails"] else ": " + "; ".join(J["fails"])))
    print("   variant $%+.0f (base %+.0f) $/day %+.2f (base %+.2f) | variant $ dev %+.0f check %+.0f hold %+.0f | base $ "
          "dev %+.0f check %+.0f hold %+.0f%s" % (vd.sum(), bd.sum(), vd.mean(), bd.mean(), *[vd[m].sum() for m in pm],
                                                  *[bd[m].sum() for m in pm], extra))
    print("   diff/day dev %+.2f check %+.2f hold %+.2f | all %s | boot t %+.2f" % (
        J["dev"], J["check"], J["hold"], sg.desc(df), J["boot_t"]))
    print("   control (200 runs): hold mean/day variant %+.2f vs control mean %+.2f, p95 %+.2f -> percentile %.1f; "
          "full-sample percentile %.1f" % (J["hold_mean"], J["ctrl_hold_mean"], J["ctrl_p95"], J["ctrl_pct_hold"],
                                           J["ctrl_pct_full"]))
    print("   by day type (hindsight, reporting only): %s" % " | ".join(
        "%s %s, variant $%+.0f base $%+.0f" % (ty, sg.desc(df, tm[ty]), vd[tm[ty]].sum(), bd[tm[ty]].sum())
        for ty in TYPES))


def write_csv(name, dates, arr):
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, name + ".csv")
    with open(p, "w") as fh:
        fh.write("date,pnl\n")
        for d, v in zip(dates, arr):
            fh.write("%s,%.6f\n" % (d.isoformat(), v))
    return os.path.relpath(p, REPO)


def off_report(on_by_line, dates, trades_by_line, short):
    pidx = np.array([per_idx(d) for d in dates])
    allon = np.array([on_by_line[ln] for ln in sorted(on_by_line)])
    parts = ["%s %.3f" % (PN[i], (~allon[:, pidx == i]).mean()) for i in range(3)]
    ntr = sum(len(v) for v in trades_by_line.values())
    noff = 0
    for ln, trs in trades_by_line.items():
        offd = {d for d, o in zip(dates, on_by_line[ln]) if not o}
        noff += sum(1 for d, _k, _x in trs if d in offd)
    print("   line-days switched off: all %.3f | %s | base trades on OFF days %d of %d (%.3f)" % (
        (~allon).mean(), " ".join(parts), noff, ntr, noff / max(ntr, 1)))
    print("   by line (share of trade days off; dev / check / hold): %s" % " | ".join(
        "%s %.2f/%.2f/%.2f" % (short.get(ln, ln), *[(~on_by_line[ln][pidx == i]).mean() for i in range(3)])
        for ln in sorted(on_by_line)))


# ---------------------------------------------------------------- desk part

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
    NS = build_desk_engine(dce)
    DK.update(dce=dce, NS=NS, DAYS=DAYS, dates=dates, DAY_LIMIT0=NS["DAY_LIMIT"])
    SH = b144.SHORT
    cids = [c["cid"] for c in cards]
    print("Probability models, desk cards (windows 1 and 2). Prereg research/prob_models_prereg.md (%s). Trade days %d "
          "(%s..%s). 1 cent a share a side judged; 2 cents information. Seed %d.%s" % (
              PREREG, len(dates), dates[0], dates[-1], SEED, " SMOKE (counts only, no $)." if smoke else ""))
    print("Lines: %s (prepare %.0f s)" % (", ".join(SH.get(c, c) for c in cids), time.time() - t00))
    sys.stdout.flush()

    if smoke:
        for w in ("W1", "W2"):
            for bn in ("TAKE", "NOTAKE"):
                rows, _ = drun(w, bn)
                off = {(d, cids[0]) for d in dates[::3]}
                r2, ref = drun(w, bn, 1, off)
                fl = {d: np.zeros(NB, bool) for d in dates}
                for d in dates[::2]:
                    fl[d][:60] = True
                r3, ref3 = drun(w, bn, 1, None, fl)
                print("   %s %s: base %d; dummy OFF (%s every 3rd day) trades %d refused %d; dummy block (10:30-11:29 "
                      "every 2nd day) trades %d refused %d" % (w, bn, len(rows), SH.get(cids[0]), len(r2),
                                                              sum(ref.values()), len(r3), sum(ref3.values())))
        return

    # (0) reproduction and neutral checks
    base = {}
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            for cost in (1, 2):
                base[(w, bn, cost)] = drun(w, bn, cost)[0]
    ref149 = b149.run_job(("TP100", 1))[1][0]
    ok = dce.same_rows(base[("W1", "TAKE", 1)], ref149)
    refrow = b133.ref_row(dce.B149_OUT, "TP100")
    ok2, txt = b131.same_as(refrow, base[("W1", "TAKE", 1)])
    print("(0a) W1 TAKE vs batch 149 engine TP100 trade for trade: %s; vs batch 149 TP100 row %s: %s -> %s" % (
        "same" if ok else "FAILED CHECK", refrow, txt, "same" if ok2 else "FAILED CHECK"))
    ok_all = ok and ok2
    for w, bn in (("W1", "NOTAKE"), ("W2", "TAKE"), ("W2", "NOTAKE")):
        okk = dce.same_rows(base[(w, bn, 1)], dce.run(w, MODE[bn], engine="b149"))
        print("(0b) %s %s vs batch 149 engine (%s, window settings) trade for trade: %d trades -> %s" % (
            w, bn, MODE[bn], len(base[(w, bn, 1)]), "same" if okk else "FAILED CHECK"))
        ok_all = ok_all and okk
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            r0, _ = drun(w, bn, 1, set())
            okk = dce.same_rows(r0, base[(w, bn, 1)])
            print("(0c) %s %s with no OFF day = base trade for trade: %s" % (w, bn, "same" if okk else "FAILED CHECK"))
            ok_all = ok_all and okk
        r0, _ = drun(w, "NOTAKE", 1, None, {d: np.zeros(NB, bool) for d in dates})
        okk = dce.same_rows(r0, base[(w, "NOTAKE", 1)])
        print("(0c) %s NOTAKE with every HMM flag off = base trade for trade: %s" % (w, "same" if okk else
                                                                                   "FAILED CHECK"))
        ok_all = ok_all and okk
    if not ok_all:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    sys.stdout.flush()

    tm = day_types(dates)
    bd = {k: b108.daily(v, dates) for k, v in base.items()}
    print("(B) BASES (1c; 2c beside)")
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            rows = base[(w, bn, 1)]
            d = bd[(w, bn, 1)]
            pm = [sg.pmask(dates, i) for i in range(3)]
            print("   %s %-6s n %6d $%+9.0f $/day %+6.2f maxDD %7.0f | dev %+8.0f check %+8.0f hold %+8.0f | 2c $%+9.0f"
                  % (w, bn, len(rows), d.sum(), d.mean(), b108d.maxdd([r[3] for r in rows]), d[pm[0]].sum(),
                     d[pm[1]].sum(), d[pm[2]].sum(), bd[(w, bn, 2)].sum()))
    print()

    # PART B schedules, variants, controls
    sched = {}
    trades = {}
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            for cost in (1, 2):
                tl = {c: [] for c in cids}
                for r in base[(w, bn, cost)]:
                    tl[r[6]].append((r[0], r[1], r[3]))
                trades[(w, bn, cost)] = tl
                sched[(w, bn, cost)] = {c: schedule(tl[c], dates) for c in cids}
    var = {}
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            for cost in (1, 2):
                on = {c: sched[(w, bn, cost)][c][0] for c in cids}
                rows, ref = drun(w, bn, cost, off_set(on, dates))
                var[(w, bn, cost)] = (rows, ref)
    ctrl_on = {}
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            rng = np.random.default_rng(SEED)
            on = {c: sched[(w, bn, 1)][c][0] for c in cids}
            ctrl_on[(w, bn)] = [rand_off(on, dates, rng) for _ in range(NCTRL)]
    DK["ctrl_on"] = ctrl_on
    tasks = [((w, bn), r) for w in ("W1", "W2") for bn in ("TAKE", "NOTAKE") for r in range(NCTRL)]
    t0 = time.time()
    ctrl = defaultdict(dict)
    with mp.get_context("fork").Pool(PROCS) as pool:
        for (key, r), dd in pool.imap_unordered(dctrl, tasks, chunksize=4):
            ctrl[key][r] = dd
    print("(C) Bayes random-day controls: %d engine runs in %.0f s" % (len(tasks), time.time() - t0))
    print()
    part = {"trials": {}, "stage2": {}}
    pm = [sg.pmask(dates, i) for i in range(3)]
    print("(V) PART B, BAYES CARD HEALTH (desk sum of 11 lines; diff = variant minus base, daily; judged at 1c)")
    for w in ("W1", "W2"):
        for bn in ("TAKE", "NOTAKE"):
            name = "%s%s-BAYES" % (w, bn)
            rows, ref = var[(w, bn, 1)]
            rows2, _ = var[(w, bn, 2)]
            vd, b1 = b108.daily(rows, dates), bd[(w, bn, 1)]
            vd2 = b108.daily(rows2, dates)
            C = np.array([ctrl[(w, bn)][r] for r in range(NCTRL)])
            J = sg.judge(dates, vd, b1, C[:, pm[2]].mean(axis=1), C.mean(axis=1))
            df2 = vd2 - bd[(w, bn, 2)]
            brows = base[(w, bn, 1)]
            J.update(trades=len(rows), trades_base=len(brows), total=float(vd.sum()), total_base=float(b1.sum()),
                     total_2c=float(vd2.sum()), total_2c_base=float(bd[(w, bn, 2)].sum()), diff_2c_t=sg.tstat(df2),
                     maxdd=b108d.maxdd([r[3] for r in rows]), maxdd_base=b108d.maxdd([r[3] for r in brows]),
                     refused=int(sum(ref.values())),
                     bytype={ty: {"mean": float((vd - b1)[tm[ty]].mean()), "t": sg.tstat((vd - b1)[tm[ty]]),
                                  "var_sum": float(vd[tm[ty]].sum()), "base_sum": float(b1[tm[ty]].sum())}
                             for ty in TYPES})
            on = {c: sched[(w, bn, 1)][c][0] for c in cids}
            J["off_share"] = float(np.mean([(~on[c]).mean() for c in cids]))
            J["csv"] = write_csv(name + "_vs_" + w + bn, dates, vd - b1)
            part["trials"][name] = J
            print_trial(name, J, vd, b1, tm, dates)
            print("   n %d (base %d) maxDD %.0f (base %.0f) | entries refused (OFF) %d | 2c $%+.0f (base 2c %+.0f; diff "
                  "2c t %+.2f; schedule from 2c trades)" % (len(rows), len(brows), J["maxdd"], J["maxdd_base"],
                                                           J["refused"], vd2.sum(), bd[(w, bn, 2)].sum(),
                                                           J["diff_2c_t"]))
            off_report(on, dates, trades[(w, bn, 1)], SH)
            print("   sigma (dev trade sd, $) by line: %s" % " ".join(
                "%s %.0f" % (SH.get(c, c), sched[(w, bn, 1)][c][2]) for c in cids))
            print("   by line (vs base):")
            for s in dce.by_line(name, rows, brows):
                print(s)
            sys.stdout.flush()
    print()

    # PART A stage 2 (only if stage 1 passed)
    st1p = os.path.join(OUTDIR, "stage1.json")
    st1 = json.load(open(st1p)) if os.path.exists(st1p) else None
    if st1 is None or st1.get("stage2") != "RUN":
        why = "stage1.json missing" if st1 is None else "A1 %s, A2 %s" % (st1["A1"]["verdict"], st1["A2"]["verdict"])
        print("(S2) PART A STAGE 2 (W1NOTAKE-HMM, W2NOTAKE-HMM): NOT RUN (%s). The two trials stay registered with no "
              "result." % why)
        part["stage2"] = {"W1NOTAKE-HMM": "NOT RUN", "W2NOTAKE-HMM": "NOT RUN", "why": why}
    else:
        import run_batch88 as b88
        P = load_params()
        pcs = hmm_all(b88.load(), P)
        fl = block_flags(pcs, P)
        DK["blk"] = fl
        rng = np.random.default_rng(SEED)
        DK["blk_off"] = [rng.integers(1, NB, size=len(dates)) for _ in range(NCTRL)]
        res2 = {}
        for w in ("W1", "W2"):
            r1, ref = drun(w, "NOTAKE", 1, None, fl)
            r2, _ = drun(w, "NOTAKE", 2, None, fl)
            res2[w] = (r1, r2, ref)
        t0 = time.time()
        c2 = defaultdict(dict)
        with mp.get_context("fork").Pool(PROCS) as pool:
            for (w, r), dd in pool.imap_unordered(d2ctrl, [(w, r) for w in ("W1", "W2") for r in range(NCTRL)],
                                                  chunksize=4):
                c2[w][r] = dd
        print("(S2) PART A STAGE 2: no new entries 10:30..15:53 while P(CHOP) >= %.2f; rotated-flag controls %d runs "
              "in %.0f s" % (PCUT, 2 * NCTRL, time.time() - t0))
        for w in ("W1", "W2"):
            name = "%sNOTAKE-HMM" % w
            r1, r2, ref = res2[w]
            vd, b1 = b108.daily(r1, dates), bd[(w, "NOTAKE", 1)]
            C = np.array([c2[w][r] for r in range(NCTRL)])
            J = sg.judge(dates, vd, b1, C[:, pm[2]].mean(axis=1), C.mean(axis=1))
            vd2 = b108.daily(r2, dates)
            J.update(trades=len(r1), total=float(vd.sum()), total_base=float(b1.sum()), total_2c=float(vd2.sum()),
                     total_2c_base=float(bd[(w, "NOTAKE", 2)].sum()), refused=int(sum(ref.values())))
            J["csv"] = write_csv(name + "_vs_" + w + "NOTAKE", dates, vd - b1)
            part["stage2"][name] = J
            print_trial(name, J, vd, b1, tm, dates, " | 2c $%+.0f (base %+.0f) | refused %d" % (
                vd2.sum(), bd[(w, "NOTAKE", 2)].sum(), J["refused"]))
            for s in dce.by_line(name, r1, base[(w, "NOTAKE", 1)]):
                print(s)
    with open(os.path.join(OUTDIR, "desk_part.json"), "w") as fh:
        json.dump(part, fh, indent=1, default=float)
    print("(done in %.0f s)" % (time.time() - t00))


# ---------------------------------------------------------------- EMA part

def ema_part(smoke=False):
    import run_ema_chop_exit as ecx
    b, dix = ecx.b, ecx.dix
    t00 = time.time()
    days = b._cached_load()
    srt = sorted(days)
    alld = [d for d in srt if START <= d <= END and sg.full_session(days, d, dix)]
    dates = [d for d in alld if dt.date(2022, 10, 1) <= d <= dt.date(2023, 3, 31)] if smoke else alld
    print("Probability models, EMA cards (window 6). Prereg research/prob_models_prereg.md (%s). Trade days %d (%s..%s);"
          " batch 148 had %d (%s). 2 cents a share a side judged; 1 cent information. Seed %d.%s" % (
              PREREG, len(dates), dates[0], dates[-1], ecx.NDAYS148, "SAME" if len(alld) == ecx.NDAYS148 else
              "DIFFERENT", SEED, " SMOKE (counts only, no $)." if smoke else ""))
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
    cards = list(ecx.CARDS)
    jobs = [(c, md, cost) for c in cards for md in ("OWN", "T100") for cost in (0.02, 0.01)]
    with ctx.Pool(PROCS) as pool:
        RB = dict(pool.imap_unordered(ecx.job148, jobs))
    print("   series, events and base runs (%.0f s)" % (time.time() - t00))
    if smoke:
        for c in cards:
            print("   %-6s %s" % (c, " ".join("%s %d" % (md, sum(len(RB[(c, md, 0.02)][d]) for d in dates))
                                            for md in ("OWN", "T100"))))
        return

    print("(0) CHECKS")
    csvp = os.path.join(REPO, "trader", "research", "batch148_trades.csv")
    ref = defaultdict(list)
    dset = set(str(d) for d in dates)
    for r in csv.DictReader(open(csvp)):
        if r["date"] in dset:
            ref[(r["card"], r["mode"])].append((r["date"], r["time"], r["direction"], r["entry"], r["exit"],
                                                r["pnl_2c"], r["reason"]))
    rbad = 0
    for c in cards:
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
    if rbad:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print("   -> batch 148's OWN and T100 trades per card reproduced exactly; trade days %d." % len(dates))
    print()
    tm = day_types(dates)
    pm = [sg.pmask(dates, i) for i in range(3)]
    cd = {k: np.array([sum(x[3] for x in RB[k][d]) for d in dates]) for k in RB}
    part = {"trials": {}}
    print("(V) PART B, BAYES CARD HEALTH (8-card sum; diff = variant minus base, daily; judged at 2c)")
    for md in ("OWN", "T100"):
        name = "EMA%s-BAYES" % md
        res = {}
        for cost in (0.02, 0.01):
            tl = {c: [(d, x[1], x[3]) for d in dates for x in RB[(c, md, cost)][d]] for c in cards}
            sc = {c: schedule(tl[c], dates) for c in cards}
            on = {c: sc[c][0] for c in cards}
            vd = sum(cd[(c, md, cost)] * on[c] for c in cards)
            bdd = sum(cd[(c, md, cost)] for c in cards)
            res[cost] = (vd, bdd, on, tl, sc)
        vd, b1, on, tl, sc = res[0.02]
        rng = np.random.default_rng(SEED)
        C = []
        for _ in range(NCTRL):
            ron = rand_off(on, dates, rng)
            C.append(sum(cd[(c, md, 0.02)] * ron[c] for c in cards))
        C = np.array(C)
        J = sg.judge(dates, vd, b1, C[:, pm[2]].mean(axis=1), C.mean(axis=1))
        v1, bb1 = res[0.01][0], res[0.01][1]
        ntr = sum(len(tl[c]) for c in cards)
        nv = sum(len(RB[(c, md, 0.02)][d]) for c in cards for d, o in zip(dates, on[c]) if o)
        J.update(trades=nv, trades_base=ntr, total=float(vd.sum()), total_base=float(b1.sum()), total_1c=float(v1.sum()),
                 total_1c_base=float(bb1.sum()), diff_1c_t=sg.tstat(v1 - bb1),
                 maxdd=b.maxdd_arr(vd), maxdd_base=b.maxdd_arr(b1),
                 bytype={ty: {"mean": float((vd - b1)[tm[ty]].mean()), "t": sg.tstat((vd - b1)[tm[ty]]),
                              "var_sum": float(vd[tm[ty]].sum()), "base_sum": float(b1[tm[ty]].sum())}
                         for ty in TYPES})
        J["off_share"] = float(np.mean([(~on[c]).mean() for c in cards]))
        J["csv"] = write_csv(name + "_vs_EMA" + md, dates, vd - b1)
        part["trials"][name] = J
        print_trial(name, J, vd, b1, tm, dates)
        print("   n %d (base %d) maxDD %.0f (base %.0f) | 1c $%+.0f (base 1c %+.0f; diff 1c t %+.2f; schedule from 1c "
              "trades)" % (nv, ntr, J["maxdd"], J["maxdd_base"], v1.sum(), bb1.sum(), J["diff_1c_t"]))
        off_report(on, dates, tl, {})
        print("   sigma (dev trade sd, $) by card: %s" % " ".join("%s %.0f" % (c, sc[c][2]) for c in cards))
        print("   per card (diff vs base, $/day dev / check / hold, total):")
        for c in cards:
            dc = cd[(c, md, 0.02)] * on[c] - cd[(c, md, 0.02)]
            print("      %-6s %+7.2f %+7.2f %+7.2f | total %+8.0f | base total %+8.0f" % (
                c, dc[pm[0]].mean(), dc[pm[1]].mean(), dc[pm[2]].mean(), dc.sum(), cd[(c, md, 0.02)].sum()))
        sys.stdout.flush()
    with open(os.path.join(OUTDIR, "ema_part.json"), "w") as fh:
        json.dump(part, fh, indent=1, default=float)
    print("(done in %.0f s)" % (time.time() - t00))


# ---------------------------------------------------------------- summary

def summary():
    st1 = json.load(open(os.path.join(OUTDIR, "stage1.json")))
    dk = json.load(open(os.path.join(OUTDIR, "desk_part.json")))
    em = json.load(open(os.path.join(OUTDIR, "ema_part.json")))
    led = {}
    lp = os.path.join(REPO, "trader", "research", "trial_ledger.jsonl")
    for line in open(lp):
        r = json.loads(line)
        if r["kind"] == "result" and r["trial_id"].startswith(("prob-hmm:", "prob-bayes:")):
            led[r["trial_id"]] = r
    print("PROBABILITY MODELS SUMMARY (prereg research/prob_models_prereg.md, %s). DSR = the ledger's, at the N of the "
          "result." % PREREG)
    print()
    print("PART A STAGE 1 (rho per period dev / check / hold; best lens beside)")
    a1, a2 = st1["A1"], st1["A2"]
    print("   A1 %s: HMM rho %s | best lens |rho| %s (%s)%s" % (
        a1["verdict"], " ".join("%+.3f" % x for x in a1["rho"]), " ".join("%.3f" % x for x in a1["lens_best"]),
        "/".join(a1["lens_best_name"]), "" if not a1["fails"] else " (" + "; ".join(a1["fails"]) + ")"))
    print("   A2 %s: HMM rho %s | best lens |rho| %s (%s); AUC %s | best lens AUC %s (%s)%s" % (
        a2["verdict"], " ".join("%+.3f" % x for x in a2["rho"]), " ".join("%.3f" % x for x in a2["lens_best_rho"]),
        "/".join(a2["lens_rho_name"]), " ".join("%.3f" % x for x in a2["auc"]),
        " ".join("%.3f" % x for x in a2["lens_best_auc"]), "/".join(a2["lens_auc_name"]),
        "" if not a2["fails"] else " (" + "; ".join(a2["fails"]) + ")"))
    for k in ("A1", "A2"):
        r = led.get("prob-hmm:" + k)
        if r:
            print("      ledger %s: series = rank score (not $), t %.2f, DSR %.3f" % (k, r["stats"]["t"],
                                                                                r["deflated"]["dsr"]))
    print("PART A STAGE 2: %s" % ("; ".join("%s %s" % (k, v if isinstance(v, str) else v["verdict"])
                                         for k, v in dk["stage2"].items() if k != "why")))
    if "why" in dk["stage2"]:
        print("   (%s)" % dk["stage2"]["why"])
    print()
    print("PART B BAYES CARD HEALTH (desk judged 1c, EMA judged 2c; other cost information)")
    print("%-16s %-4s %9s %9s %9s %9s %7s %7s %7s %6s %6s %6s %5s %6s" % (
        "trial", "", "total", "base", "other c", "base oc", "dev/d", "chk/d", "hold/d", "t", "boot", "ctrl%", "off",
        "DSR"))
    trials = dict(dk["trials"])
    trials.update(em["trials"])
    for name in ("W1TAKE-BAYES", "W1NOTAKE-BAYES", "W2TAKE-BAYES", "W2NOTAKE-BAYES", "EMAOWN-BAYES", "EMAT100-BAYES"):
        J = trials[name]
        oc = J.get("total_2c", J.get("total_1c"))
        ocb = J.get("total_2c_base", J.get("total_1c_base"))
        r = led.get("prob-bayes:" + name)
        print("%-16s %-4s %+9.0f %+9.0f %+9.0f %+9.0f %+7.2f %+7.2f %+7.2f %+6.2f %+6.2f %6.1f %5.3f %6s%s" % (
            name, J["verdict"], J["total"], J["total_base"], oc, ocb, J["dev"], J["check"], J["hold"], J["t"],
            J["boot_t"], J["ctrl_pct_hold"], J["off_share"], "%.3f" % r["deflated"]["dsr"] if r else "n/a",
            "" if not J["fails"] else "  (" + "; ".join(J["fails"]) + ")"))
    print()
    print("BY DAY TYPE (hindsight): diff $/day (t), variant vs base $")
    for name, J in trials.items():
        print("   %-16s %s" % (name, " | ".join("%s %+.2f (t %+.2f) %+.0f vs %+.0f" % (
            ty, J["bytype"][ty]["mean"], J["bytype"][ty]["t"], J["bytype"][ty]["var_sum"], J["bytype"][ty]["base_sum"])
            for ty in TYPES)))
    out = {"stage1": st1, "stage2": dk["stage2"], "bayes": {k: {kk: vv for kk, vv in v.items()} for k, v in
                                                            trials.items()}}
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=float)
    print()
    print("Research only. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card Jose and Major decide"
          " (Major first).")


if __name__ == "__main__":
    sm = os.environ.get("PM_SMOKE")
    if sm == "fit":
        fit()
    elif sm:
        desk_part(smoke=True)
        ema_part(smoke=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "stage1":
        stage1()
    elif len(sys.argv) > 1 and sys.argv[1] == "desk":
        desk_part()
    elif len(sys.argv) > 1 and sys.argv[1] == "ema":
        ema_part()
    elif len(sys.argv) > 1 and sys.argv[1] == "summary":
        summary()
    else:
        raise SystemExit(__doc__)
