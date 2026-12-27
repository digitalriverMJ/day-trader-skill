#!/usr/bin/env python3
"""BIG STOCKS FIRST: do the large Nasdaq stocks move minutes before QQQ? From the university search of 27 Dec 2026 UTC (two
readers named it): Huddleston, Liu and Stentoft, "Intraday Market Predictability: A Machine Learning Approach", Journal of
Financial Econometrics 2023: next 5-minute S&P return from its stocks, Sharpe 0.98 after costs, better when VIX is high
(REPORTED: the paper could not be opened, only its summary). Written and committed before any result. One try, no variants.

RULE (the US reader's design; the details the reader left open are settled here, plainly):
  Decide every 5 minutes from 11:00 to 14:00 (bars up to 10:59, 11:04 ... 13:59 have closed).
  Inputs, 42: for each of 13 stocks its return minus QQQ's over each of the last three 5-minute blocks, and QQQ's own three.
  Forecast: ridge on standardised inputs, no constant, of QQQ's move over the next 5 minutes measured from the next
  minute's open. Trained on the 12 months before, refitted on the first of each month. Penalty picked at each refit from
  0.1, 1, 10 and 100 times the number of rows, by fitting on the first 9 of the 12 months and scoring the last 3.
  Trade only if yesterday's VIX close is above its own 250-day median and |forecast| x price is above 4 cents a share.
  Enter at the next minute's open, $100 risk on a 1% stop, bank at +$100. Every 5 minutes: stay if the new forecast points
  the same way and is above 2 cents, else out at that minute's open. No new trade after 14:00; out by 14:05 at the latest
  (no forecasts exist after that). Costs: 1 cent a share a side + $20.65 per $1M sold.
CONTROLS: A the same model with the stocks' inputs taken from another random day (same time of day). B QQQ's own 3 inputs.
PASS needs all: net t (daily totals) >= 3; net above $0 when filled one minute late; net above both controls; the same method
trading SPY (stocks minus SPY) above $0; net above $0 in 2017-20, 2021-24 and 2025-26 each.
Limits: the 13 stocks were chosen knowing they are big today. Usage: LEARNER_DATA=folder leadlag.py VIX.csv QQQ|QQQ-A|QQQ-B|SPY"""
import csv
import datetime as dt
import math
import multiprocessing as mp
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import credibility as C  # noqa: E402
import lab  # noqa: E402

ST = ["AAPL", "AMD", "AMGN", "AMZN", "CMCSA", "CSCO", "GILD", "GOOGL", "INTC", "META", "MSFT", "NVDA", "TSLA"]
KS = np.arange(89, 270, 5)                              # last closed bar: 10:59 ... 13:59


def one(a):
    d = C.load(a, os.environ["LEARNER_DATA"])
    return [x.date for x in d], np.array([x.o for x in d]), np.array([x.h for x in d]), np.array([x.l for x in d]), np.array([x.c for x in d])


def main(vix, mode):
    sym = mode.split("-")[0]
    with mp.Pool(4) as p:
        B = dict(zip([sym] + ST, p.map(one, [sym] + ST)))
    dates = sorted(set.intersection(*(set(b[0]) for b in B.values())))
    ix = {s: [b[0].index(d) for d in dates] for s, b in B.items()}
    O, H, L, Cl = (B[sym][n][ix[sym]] for n in (1, 2, 3, 4))
    blk = lambda c: np.stack([c[:, KS - 5 * n] / c[:, KS - 5 * n - 5] - 1 for n in range(3)], 2)      # day, slot, block
    own = blk(Cl)
    oth = np.concatenate([blk(B[s][4][ix[s]]) - own for s in ST], 2)
    if mode.endswith("-A"):
        oth = oth[np.random.default_rng(11).permutation(len(dates))]
    X = own if mode.endswith("-B") else np.concatenate([oth, own], 2)
    y = O[:, KS + 6] / O[:, KS + 1] - 1
    n, m = len(dates), X.shape[2]
    ym = np.array([d.year * 12 + d.month for d in dates])
    F = np.full((n, len(KS)), np.nan)

    def fit(a, lam):
        A, b = X[a].reshape(-1, m), y[a].ravel()
        s = A.std(0) + 1e-12
        A = A / s
        return np.linalg.solve(A.T @ A + lam * len(A) * np.eye(m), A.T @ b) / s
    for M in range(ym.min() + 12, ym.max() + 1):
        now = ym == M
        if not now.any():
            continue
        a, v = (ym >= M - 12) & (ym < M - 3), (ym >= M - 3) & (ym < M)
        lam = min((0.1, 1, 10, 100), key=lambda q: ((y[v] - X[v] @ fit(a, q)) ** 2).mean())
        F[now] = X[now] @ fit((ym >= M - 12) & (ym < M), lam)
    V = [(dt.date.fromisoformat(r[0]), float(r[1])) for r in csv.reader(open(vix)) if r[0][:1] == "2" and r[1] not in ("", ".")]
    vd, vx = [r[0] for r in V], np.array([r[1] for r in V])
    hi = np.array([(lambda e: vx[e - 1] > np.median(vx[e - 250:e]))(int(np.searchsorted(vd, d))) for d in dates])

    def book(late):
        tot, cnt, gross = np.zeros(n), 0, 0.0
        for i in np.flatnonzero(hi & ~np.isnan(F[:, 0])):
            j = 0
            while j < len(KS):
                f, k = F[i, j], int(KS[j])
                if abs(f) * Cl[i, k] <= 0.04:
                    j += 1
                    continue
                s, e = 1 if f > 0 else -1, j + 1
                while e < len(KS) and s * F[i, e] * Cl[i, KS[e]] > 0.02:
                    e += 1
                a, z = k + 1 + late, int(KS[j] + 5 * (e - j)) + 1 + late
                px = O[i, a]
                q = math.floor(100 / (px * 0.01))
                x, why = O[i, z], None
                for b in range(a, z):
                    if (L[i, b] <= px * 0.99) if s > 0 else (H[i, b] >= px * 1.01):
                        x, why = (px * (1 - s * 0.01) if b == a else (min if s > 0 else max)(px * (1 - s * 0.01), O[i, b])), b
                        break
                    if (H[i, b] >= px + 100 / q) if s > 0 else (L[i, b] <= px - 100 / q):
                        x, why = px + s * 100 / q, b
                        break
                g = s * (x - px) * q
                tot[i] += g - 2 * lab.COST * q - lab.FEE * q * (x if s > 0 else px)
                cnt, gross = cnt + 1, gross + g
                j = e if why is None else max(e, 0)
        return tot, cnt, gross
    yr = np.array([d.year for d in dates])
    ok = ~np.isnan(F[:, 0])
    print("%s: %d days forecast, %d with high VIX | forecast error against 'no change': R2 %+.4f%% | link %+.4f" % (
        mode, ok.sum(), (ok & hi).sum(), 100 * (1 - ((y[ok] - F[ok]) ** 2).sum() / (y[ok] ** 2).sum()), np.corrcoef(F[ok].ravel(), y[ok].ravel())[0, 1]))
    for late in (0, 1):
        t, c, g = book(late)
        u = t[ok & hi]
        print("  %-15s %5d trades, before costs $%+.0f, after $%+.0f, t %.2f | 2017-20 $%+.0f, 2021-24 $%+.0f, 2025-26 $%+.0f" % (
            "one minute late" if late else "on time", c, g, t.sum(), u.mean() / (u.std(ddof=1) + 1e-12) * math.sqrt(len(u)),
            t[yr <= 2020].sum(), t[(yr > 2020) & (yr <= 2024)].sum(), t[yr > 2024].sum()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
