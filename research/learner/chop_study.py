#!/usr/bin/env python3
"""WHAT IS A CHOPPY MARKET? (Jose, 27 Dec 2026.) Two claims by the idea-makers, checked on days before 1 July 2020 only, no trade rule. Written before any look.
A. INSIDE THE MARKET. Claim: chop is money changing seats: the funds move apart while QQQ stands still. At 11:00: spread = standard deviation of
   the 09:30-11:00 moves of QQQ, IWM, DIA, SMH and SPY, each over its own usual size at 11:00 (60 days). If true, on high-spread days with a small QQQ move
   (|move| under its median) the following 30-minute moves of QQQ turn back: the sum of (last 30 minutes x next 30 minutes), over its usual size, is below zero,
   below the low-spread days, and the day ends choppy more often.
B. THE PULL LASTS. Claim: a pull to the day's running average comes in spells of weeks. Daily score = paper profit of always holding towards the running
   average, sized by the distance, 10:00-15:54, over the root of its squared minute profits. If true: blocks of 10 days are positively correlated with the next block.
COIN WORLD: the same days with every minute's direction tossed (common to all funds, so their togetherness stays); 200 worlds for B, 200 shuffles of the label for A.
Looks counted: 2 questions, 3 numbers each."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import xbars  # noqa: E402

FUNDS = ("SPY", "IWM", "DIA", "SMH")


def score(R, U):
    """R: days x 390 log returns of closes; U: usual size of each minute. -> one pull score a day."""
    P = np.cumsum(R, 1)
    A = np.cumsum(P, 1) / np.arange(1, P.shape[1] + 1)
    hold = (A - P)[:, 29:383]                                                # known at the close of minute k
    g = hold * R[:, 30:384] / U[:, 30:384] ** 2
    return g.sum(1) / np.sqrt((g ** 2).sum(1))


def main():
    D = [d for d in lab.load() if d.date < lab.HALF]
    C = np.log(np.array([np.concatenate([[d.o[0]], d.c]) for d in D]))
    R = np.diff(C, axis=1)
    n = len(D)
    U = np.array([np.abs(R[max(0, i - 60):max(i, 1)]).mean(0) for i in range(n)])
    U = np.maximum(U, np.median(U) * .2)
    r = np.random.default_rng(11)
    # ---- B
    s = score(R, U)[60:]
    blk = lambda s: s[:len(s) // 10 * 10].reshape(-1, 10).mean(1)
    ac = lambda b: np.corrcoef(b[:-1], b[1:])[0, 1]
    W = [score(R * r.choice((-1, 1), R.shape), U)[60:] for _ in range(200)]
    print("B. pull score a day: real %+.3f, coin world %+.3f +/- %.3f" % (s.mean(), np.mean([w.mean() for w in W]), np.std([w.mean() for w in W])))
    print("   next ten days follow the last ten: correlation real %+.2f, coin world %+.2f +/- %.2f | one day to the next %+.3f" % (
        ac(blk(s)), np.mean([ac(blk(w)) for w in W]), np.std([ac(blk(w)) for w in W]), ac(s)))
    print("   spread of the ten-day scores: real %.3f, coin world %.3f +/- %.3f (bigger = real spells)" % (
        blk(s).std(), np.mean([blk(w).std() for w in W]), np.std([blk(w).std() for w in W])))
    # ---- A
    M = {"QQQ": np.exp(C[:, 90] - C[:, 0]) - 1}
    for f in FUNDS:
        v = []
        for d in D:
            b = xbars.cut(f, d.date, 89)
            v.append(np.nan if b is None else float(b["c"][89] / b["o"][0]) - 1)
        M[f] = np.array(v)
    z = np.full((n, 5), np.nan)
    for j, f in enumerate(M):
        for i in range(60, n):
            z[i, j] = M[f][i] / np.nanmean(np.abs(M[f][i - 60:i]))
    ok = ~np.isnan(z).any(1)
    sp, q = z.std(1), np.abs(z[:, 0])
    half = R[:, 90:390].reshape(n, 10, 30).sum(2)
    turn = (half[:, :-1] * half[:, 1:]).sum(1) / (half ** 2).sum(1)            # below zero = turns back
    hi, lo = np.array([d.h.max() for d in D]), np.array([d.l.min() for d in D])
    end = np.abs(np.array([d.c[-1] - d.o[0] for d in D])) / (hi - lo)
    small = ok & (q < np.median(q[ok]))
    a, b = small & (sp >= np.quantile(sp[small], 2 / 3)), small & (sp <= np.quantile(sp[small], 1 / 3))
    for nm, x in (("turn-back number (below 0 = turns back)", turn), ("share of days ending under a third of their range", (end < 1 / 3).astype(float))):
        i = np.where(a | b)[0]
        dif, S = x[a].mean() - x[b].mean(), []
        for _ in range(200):
            j = r.permutation(i)
            S.append(x[j[:a.sum()]].mean() - x[j[a.sum():]].mean())
        print("A. %s: seats changing %.3f (%d days), quiet inside %.3f (%d), all days %.3f | difference %+.3f, luck +/- %.3f" % (
            nm, x[a].mean(), a.sum(), x[b].mean(), b.sum(), x[ok].mean(), dif, np.std(S)))


if __name__ == "__main__":
    main()
