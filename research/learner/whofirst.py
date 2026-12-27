#!/usr/bin/env python3
"""WHO MOVES FIRST: which of the Nasdaq-100 stocks move before QQQ? (Jose, 26 Dec 2026 evening New York time: "this is true
invida , tesla check the 100 biggest stocks and there stock moves before qqq"). A measurement, not a card. Written and committed
before any result.

Every 5 minutes from 09:40 to 15:50 (75 looks a day), 96 stocks, minute bars that have closed:
  lead  = the stock's last h minutes minus QQQ's own last h minutes (h = 1 and 5), cut at 5 normal sizes
  next  = QQQ's move over the following 5 minutes, from the NEXT minute's open (what we could really trade)
  back  = the other way round: QQQ's last h minutes minus the stock's, against the stock's next 5 minutes (close to close)
The strength is the slope on standardised numbers with QQQ's own last h minutes also in the equation, so a stock gets no
credit for QQQ's own momentum. Its error is worked out day by day, as looks inside one day are not independent.
A stock LEADS only if t is above +3.5 (the bar for 96 tries at once) in 2016-21 AND above +2 in 2022-26, or the same with
minus signs (a REVERSER: QQQ goes against it). For those, and always for NVDA, TSLA, AAPL and MSFT: how far QQQ goes, in
hundredths of a percent, after the stock's strongest 5% of moves; our own cost is about 0.6 of one there and back.
Usage: LEARNER_DATA=folder STOCKS=folder whofirst.py"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leadlag  # noqa: E402

KS = np.arange(9, 380, 5)


def slope(x, z, y, day):
    """y on x with z held fixed, all standardised; error clustered by day. -> (slope, t)."""
    ok = ~(np.isnan(x) | np.isnan(y))
    x, z, y, day = x[ok], z[ok], y[ok], day[ok]
    x, z, y = x / x.std(), z / z.std(), y / y.std()
    x = x - z * (x @ z) / (z @ z)
    b = (x @ y) / (x @ x)
    e = np.bincount(day, x * (y - b * x))
    return b, b * (x @ x) / np.sqrt((e ** 2).sum())


def main():
    Z = np.load(os.path.join(os.environ["LEARNER_DATA"], "QQQ-days.npz"))
    ds, W = leadlag.stocks(list(Z["d"]))
    pos = {d: i for i, d in enumerate(Z["d"])}
    ii = [pos[d] for d in ds]
    O, Q = Z["o"][ii], Z["c"][ii]
    names = json.load(open(os.path.join(os.environ["STOCKS"], "symbols.json")))
    yr = np.array([int(d[:4]) for d in ds])
    day = np.repeat(np.arange(len(ds)), len(KS))
    nxt = (O[:, KS + 6] / O[:, KS + 1] - 1).ravel()
    halves = [np.repeat(yr <= 2021, len(KS)), np.repeat(yr > 2021, len(KS))]
    print("%d days, %s to %s, %d stocks" % (len(ds), ds[0], ds[-1], len(names)))
    for h in (1, 5):
        own = (Q[:, KS] / Q[:, KS - h] - 1).ravel()
        R = []
        for j, s in enumerate(names):
            P = W[:, :, j]
            a = (P[:, KS] / P[:, KS - h] - 1).ravel()
            x = a - own
            sd = np.nanstd(x)
            x = np.clip(x, -5 * sd, 5 * sd)
            back = (P[:, KS + 5] / P[:, KS] - 1).ravel()
            v = []
            for m in halves:
                g = m & ~np.isnan(x)
                if len(np.unique(day[g])) < 250:
                    v += [np.nan] * 5
                    continue
                b, t = slope(x[m], own[m], nxt[m], day[m])
                _, tb = slope(-x[m], a[m], back[m], day[m])
                lo, hi = np.nanquantile(x[m], [0.05, 0.95])
                up, dn = nxt[m][x[m] >= hi], nxt[m][x[m] <= lo]
                v += [b, t, tb, 1e4 * (np.mean(up) - np.mean(dn)) / 2, len(up) + len(dn)]
            R.append((s, v))
        T = np.array([r[1] for r in R])
        A = lambda s: T[names.index(s)]
        lead = [names[i] for i in range(len(names)) if T[i, 1] > 3.5 and T[i, 6] > 2]
        rev = [names[i] for i in range(len(names)) if T[i, 1] < -3.5 and T[i, 6] < -2]
        print("\nLAST %d MIN: stocks that lead QQQ in both halves: %s | reversers: %s" % (h, lead or "none", rev or "none"))
        for k, a in ((0, "2016-21"), (5, "2022-26")):
            q = ~np.isnan(T[:, k])
            print("  %s: %d stocks with enough days | t above +2: %d, below -2: %d (luck alone: about %.0f each) | QQQ leads the stock, t above 2: %d" % (
                a, q.sum(), (T[q, k + 1] > 2).sum(), (T[q, k + 1] < -2).sum(), 0.023 * q.sum(), (T[q, k + 2] > 2).sum()))
        both = ~np.isnan(T[:, 0]) & ~np.isnan(T[:, 5])
        print("  do the same stocks lead in both halves? link %+.2f over %d stocks" % (np.corrcoef(T[both, 0], T[both, 5])[0, 1], both.sum()))
        for s in dict.fromkeys(["NVDA", "TSLA", "AAPL", "MSFT"] + lead + rev):
            a = A(s)
            print("  %-5s 2016-21 t %+.1f, QQQ follows %+.2f | 2022-26 t %+.1f, QQQ follows %+.2f (hundredths of a percent)" % (s, a[1], a[3], a[6], a[8]))


if __name__ == "__main__":
    main()
