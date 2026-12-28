#!/usr/bin/env python3
"""THE COUNT of Jose's own trade (28 Dec 2026: "so clear easy trades simple" / "loom at all that profit on the way down"). Written and committed before the run. A count, no card.
SHAPE: exactly cards/w4_peak.py turn(): a climb, first peak, dip, a LOWER second peak, the turn. On 1-, 3- and 5-minute candles (all lengths in candles). Every second peak counts, also those that
never complete an M. Sell at the next minute's open; the buy is the mirror. STOP one cent past the first peak (worse of its price and the minute's open; a minute that touches both is the stop).
WAYS OUT: A one height below the dip. B the first minute that closes over the 20-minute middle line, once it has closed under it. C the 1R bank (what may trade live). 15:54 at the latest.
3 charts x 2 sides x 3 ways out = 18 combinations. Days before July 2020 only. R = the distance to the stop. COSTS as a share of price: 1 and 3 cents a share for the round trip at 675.
RANDOM: the same side, minute, way out and distances (scaled to the usual range) on five other random days, B with that day's own middle line. Errors by day. A real one beats random by 3 errors or more
AND earns after 3 cents."""
import collections
import multiprocessing as mp
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "cards")]
import lab  # noqa: E402
import patterns as P  # noqa: E402
from w4_peak import turn  # noqa: E402

Q, U, MID = [], [], []


def middle(D):
    c = np.concatenate([[0.0], np.cumsum(D.c[:390], dtype=float)])
    m = np.full(len(D.c[:390]), np.nan)
    m[19:] = (c[20:] - c[:-20]) / 20
    return m


def race(j, k, s, stop, take):
    """In at the open of minute k on day j. -> (R of A, B, C before costs, risk as a share of price) or None."""
    D = Q[j]
    px = float(D.o[k])
    risk = s * (px - stop)
    if risk < 2e-5 * px or s * (take - px) <= 0:
        return None
    o, h, l, c = (np.asarray(x[k:384], float) for x in (D.o, D.h, D.l, D.c))
    first = lambda x: int(x.argmax()) if x.any() else 999
    b = first((l <= stop) if s > 0 else (h >= stop))
    lost = s * (min(s * stop, s * o[b]) * s - px) if b < 999 else 0
    end = s * (float(D.o[384]) - px)
    out = []
    for goal in (take, None, px + s * risk):
        if goal is None:
            on = s * (c - MID[j][k:384])
            on[np.isnan(on)] = 0
            i = np.flatnonzero((on < 0) & (np.cumsum(on > 0) > 0))
            g = int(i[0]) if len(i) else 999
            won = s * (c[g] - px) if g < 999 else 0
            out.append(lost if b <= g and b < 999 else won if g < 999 else end)
        else:
            g = first((h >= goal) if s > 0 else (l <= goal))
            out.append(lost if b <= g and b < 999 else s * (goal - px) if g < 999 else end)
    return [x / risk for x in out], risk / px


def part(r):
    out = []
    for i in range(*r):
        D, rng = Q[i], random.Random(i)
        for n in (1, 3, 5):
            m = 384 // n
            h, l, c = np.asarray(D.h[:m * n], float).reshape(m, n).max(1), np.asarray(D.l[:m * n], float).reshape(m, n).min(1), np.asarray(D.c[:m * n], float)[n - 1::n]
            for s, X in ((-1, (h, l, c)), (1, (-l, -h, -c))):
                seen = set()
                for a in range(20, m):
                    k = (a + 1) * n
                    if not 30 <= k <= 359:
                        continue
                    t = turn(*X, a)
                    if not t or t[3:] in seen:
                        continue
                    seen.add(t[3:])
                    top, dip = -s * t[0], -s * t[1]
                    stop, take, px = top - s * .01, dip + s * abs(top - dip), float(D.o[k])
                    x = race(i, k, s, stop, take)
                    if not x:
                        continue
                    Z = []
                    for _ in range(5):
                        j = rng.randrange(20, len(Q))
                        p = float(Q[j].o[k])
                        u = U[j] / U[i] * p / px
                        Z.append(race(j, k, s, p + (stop - px) * u, p + (take - px) * u))
                    Z = [z for z in Z if z]
                    if Z:
                        done = bool((s * (np.asarray(D.c[k:384]) - dip) > 0).any())
                        out.append((n, s, i, x[0], x[1], np.mean([z[0] for z in Z], 0), float(np.mean([1 / z[1] for z in Z])), done))
    return out


if __name__ == "__main__":
    Q = [d for d in lab.load() if d.date < lab.HALF]
    U = [None] * 20 + [P.usual(Q[i - 20:i]) for i in range(20, len(Q))]
    MID = [middle(d) for d in Q]
    with mp.get_context("fork").Pool(3) as p:
        A = [x for r in p.map(part, [(a, min(len(Q), a + 40)) for a in range(20, len(Q), 40)], chunksize=1) for x in r]
    S = collections.defaultdict(list)
    for a in A:
        S[a[0], a[1]].append(a[2:])
    print("%d days before July 2020 | 18 combinations" % (len(Q) - 20))
    for (n, s), v in sorted(S.items()):
        day, risk, inv = np.array([x[0] for x in v]), np.array([x[2] for x in v]), np.array([x[4] for x in v])
        print("%d min %s: %d second %s, %.0f%% later closed past the dip, usual risk %.2f%%" % (n, "SELL" if s < 0 else "BUY ", len(v), "peaks" if s < 0 else "lows", 100 * np.mean([x[5] for x in v]), 100 * np.median(risk)))
        for e, name in enumerate(("A full ride  ", "B middle line", "C 1R bank    ")):
            r, q = np.array([x[1][e] for x in v]), np.array([x[3][e] for x in v])
            c1, c3 = .01 / 675, .03 / 675
            d = r - c3 / risk - (q - c3 * inv)
            sums = np.bincount(day, d - d.mean())
            z = d.mean() * len(d) / (sums ** 2).sum() ** .5
            print("   %s won %2.0f%% | R no costs %+.3f, 1 cent %+.3f, 3 cents %+.3f | random no costs %+.3f, 3 cents %+.3f | better than random by %+.1f errors" % (
                name, 100 * np.mean(r > 0), r.mean(), (r - c1 / risk).mean(), (r - c3 / risk).mean(), q.mean(), (q - c3 * inv).mean(), z))
