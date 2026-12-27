#!/usr/bin/env python3
"""Builds the frozen model file of card w4-ridge-wf (walk-forward ridge), exactly as the card's WHY states.

Older years only (lab.load(sealed=False)); the sealed years are never read here.
Targets: for every older day and decision minute k, the lab's own trade (lab.fill at bar k+1) for a LONG and a SHORT with
stop 1% from the close of bar k; target = net $ / 100 (R after costs). Features: the card's features(lab.cut(D, k, prev)).

  python3 research/learner/ml_build.py build              fit and write cards/models/w4_ridge_wf.json (no results printed)
  python3 research/learner/ml_build.py [--card cards/X.py] build|shuffle|plant   (default card: w4_ridge_wf.py)
  python3 research/learner/ml_build.py shuffle            plumbing check: same pipeline on shuffled targets, prints the
                                                          out-of-sample result of the first-trade-per-day rule (must be ~0)
The model file holds only coefficients, means, scales and chosen alphas: no performance numbers.
"""
import datetime as dt
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab  # noqa: E402

CARD = os.path.join(HERE, "cards", "w4_ridge_wf.py")
if "--card" in sys.argv:                       # v2 and later cards: same pipeline, other inputs
    CARD = os.path.abspath(sys.argv[sys.argv.index("--card") + 1])
    del sys.argv[sys.argv.index("--card"):sys.argv.index("--card") + 2]
ALPHAS = (0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0)
EMBARGO = dt.timedelta(days=7)
YEARS = (2019, 2020, 2021, 2022, 2023, 2024)


def dataset(M):
    days = lab.load(sealed=False)
    assert max(d.date for d in days) < lab.SEALED_FROM
    X, YL, YS, D, K = [], [], [], [], []
    for i, Dy in enumerate(days):
        prev = days[max(0, i - 260):i]
        for k in M.DECISIONS:
            x = M.features(lab.cut(Dy, k, prev))
            if x is None:
                continue
            p = float(Dy.c[k])
            tl = lab.fill(Dy, k + 1, {"side": 1, "stop": p * (1 - M.STOP_PCT)})
            ts = lab.fill(Dy, k + 1, {"side": -1, "stop": p * (1 + M.STOP_PCT)})
            if not tl or not ts:
                continue
            X.append(x); YL.append(tl["net"] / 100.0); YS.append(ts["net"] / 100.0); D.append(Dy.date); K.append(k)
    return np.array(X), np.array(YL), np.array(YS), np.array(D), np.array(K)


def ridge(Z, y, a):
    n, p = Z.shape
    yb = y.mean()
    coef = np.linalg.solve(Z.T @ Z + a * np.eye(p), Z.T @ (y - yb))
    return coef, yb


def fit_window(X, YL, YS, D):
    """Standardise, choose alpha on the last 25% (after a 7-day gap), refit on the whole window."""
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    Z = (X - mu) / sd
    order = np.argsort(D, kind="stable")
    cut_i = int(len(order) * 0.75)
    d_cut = D[order[cut_i]]
    tr = D < d_cut - EMBARGO
    va = D >= d_cut
    best = None
    for a in ALPHAS:
        err = 0.0
        for y in (YL, YS):
            c, b = ridge(Z[tr], y[tr], a)
            err += float(((Z[va] @ c + b - y[va]) ** 2).mean())
        if best is None or err < best[0]:
            best = (err, a)
    a = best[1]
    cl, bl = ridge(Z, YL, a)
    cs, bs = ridge(Z, YS, a)
    return {"mean": mu.tolist(), "sd": sd.tolist(), "alpha": a, "n_train": int(len(D)),
            "long": {"coef": cl.tolist(), "b": float(bl)}, "short": {"coef": cs.tolist(), "b": float(bs)}}


def build_models(X, YL, YS, D, shuffle_seed=None):
    rng = np.random.default_rng(shuffle_seed) if shuffle_seed is not None else None
    out = {}
    for y in YEARS + (2025,):
        start = dt.date(y, 1, 1) if y < 2025 else lab.SEALED_FROM
        m = D < start - EMBARGO
        yl, ys = YL[m].copy(), YS[m].copy()
        if rng is not None:
            perm = rng.permutation(len(yl)); yl, ys = yl[perm], ys[perm]
        out[y] = fit_window(X[m], yl, ys, D[m])
    return out


def oos_check(models, X, YL, YS, D, K, margin):
    """Plumbing only: first qualifying decision per day, realised target of the chosen side."""
    import importlib.util
    res, seen = [], set()
    for i in np.lexsort((K, D)):
        y = D[i].year
        if y < 2019 or D[i] in seen:
            continue
        m = models[max(v for v in models if v <= y and v < 2025)]
        z = (X[i] - np.array(m["mean"])) / np.array(m["sd"])
        pl = z @ np.array(m["long"]["coef"]) + m["long"]["b"]
        ps = z @ np.array(m["short"]["coef"]) + m["short"]["b"]
        if max(pl, ps) <= margin:
            continue
        seen.add(D[i])
        res.append(YL[i] if pl >= ps else YS[i])
    r = np.array(res)
    t = r.mean() / r.std(ddof=1) * np.sqrt(len(r)) if len(r) > 2 else float("nan")
    return len(r), float(r.sum()), float(t)


def main():
    M = lab.load_card(CARD)
    X, YL, YS, D, K = dataset(M)
    print("dataset: %d decision rows, %d days, %d features" % (len(X), len(set(D)), X.shape[1]))
    if sys.argv[1:] == ["shuffle"]:
        for seed in (1, 2, 3):
            mods = build_models(X, YL, YS, D, shuffle_seed=seed)
            n, s, t = oos_check(mods, X, YL, YS, D, K, M.MARGIN)
            print("SHUFFLED targets seed %d: %d trades, sum %+.1f R, t %+.2f, alphas %s" % (
                seed, n, s, t, [mods[y]["alpha"] for y in sorted(mods)]))
        return
    if sys.argv[1:] == ["plant"]:
        rng = np.random.default_rng(5)
        plant = 0.15 * np.sign(X[:, 0]) + rng.normal(0, 0.6, len(X))
        mods = build_models(X, plant, -plant - 0.02, D)
        n, s_, t = oos_check(mods, X, plant, -plant - 0.02, D, K, M.MARGIN)
        print("PLANTED edge (0.15R on sign of feature 1, noise sd 0.6): %d trades, sum %+.1f R, t %+.2f" % (n, s_, t))
        return
    if sys.argv[1:] != ["build"]:
        raise SystemExit(__doc__)
    mods = build_models(X, YL, YS, D)
    OUT = M.MODEL_FILE
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    blob = json.dumps({"card": M.ID, "features": [f for f, _ in M.FEATURES], "decisions": list(M.DECISIONS),
                       "built_on_older_years_only": True, "models": {str(y): mods[y] for y in sorted(mods)}},
                      sort_keys=True).encode()
    open(OUT, "wb").write(blob)
    print("wrote %s, sha256 %s; alphas %s" % (OUT, hashlib.sha256(blob).hexdigest(),
                                             {y: mods[y]["alpha"] for y in sorted(mods)}))


if __name__ == "__main__":
    main()
