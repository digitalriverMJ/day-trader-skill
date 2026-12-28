#!/usr/bin/env python3
"""THE COUNT Jose ordered (28 Dec 2026: "check all time frames" / "1min 3 min 5 min" / "test"): M and W on 1-, 3- and 5-minute charts, days before July 2020 only. A count, no card, no try.
Two moments: COMPLETE (a close through the dip; stop above the higher top, target one height beyond the dip, the usual rule) and FORMING (price a quarter of the height off the second top; same
stop, target the dip itself). Entry at the next minute's open, out at stop, target or 15:54; a minute that touches both counts as the stop. R = the distance to the stop; costs 1 cent a share a side.
RANDOM: the same side at the same minute of five OTHER random days, stop and target distances scaled to that day's usual range. (First version, 28 Dec 12:41: random minutes of the same day. Wrong:
minutes before the pattern know that the day will bring one; both sides came out at +0.1 R. Thrown away.) A stop is filled at the worse of its price and the minute's open. Fixed before the run: 12 combinations; a real one should beat random by 3 errors or more."""
import collections
import multiprocessing as mp
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import patterns as P  # noqa: E402

Q, U = [], []


def race(D, k, side, stop, take):
    """Entry at the open of minute k. -> (R after costs, 1 when the target came first)."""
    px = float(D.o[k])
    risk = side * (px - stop)
    if risk < .02 or side * (take - px) <= 0:
        return None
    h, l = D.h[k:384], D.l[k:384]
    bad, good = (l <= stop, h >= take) if side > 0 else (h >= stop, l <= take)
    b, g = int(bad.argmax()) if bad.any() else 999, int(good.argmax()) if good.any() else 999
    x = side * min(side * stop, side * float(D.o[k + b])) if b <= g and b < 999 else take if g < 999 else float(D.o[384])
    return (side * (x - px) - 2 * lab.COST) / risk, float(g < b), risk / px


def part(r):
    out = []
    for i in range(*r):
        D, rng = Q[i], random.Random(i)
        first = {}
        for e in P.one(D, Q[i - 20:i]):
            if e["pattern"] not in ("M", "W") or e["chart"] == "day":
                continue
            key = e["chart"], e["key"]
            if e["what"] == "FORMING":
                first[key] = e
            f, k, s = first.get(key), e["k"] + 1, e["side"]
            if f is None or e["what"] not in ("FORMING", "COMPLETE") or k > 359:
                continue
            tops = (max if s < 0 else min)(f["first"], f["second"])
            take = f["middle"] if e["what"] == "FORMING" else f["middle"] + s * abs(tops - f["middle"])
            t = race(D, k, s, tops + s * -.01, take)
            if not t:
                continue
            px, R = float(D.o[k]), []
            for _ in range(5):
                j = rng.randrange(20, len(Q))
                p = float(Q[j].o[k])
                u = U[j] / U[i] * p / px
                R.append(race(Q[j], k, s, p + (tops + s * -.01 - px) * u, p + (take - px) * u))
            R = [x for x in R if x]
            if not R:                                                                     # distances under 2 cents on every other day
                continue
            out.append((e["chart"], e["pattern"], e["what"], t[0], t[1], t[2], float(np.mean([x[0] for x in R])), float(np.mean([x[1] for x in R])),
                        [e["later"].get(n) for n in ("15", "30", "60")]))
    return out


if __name__ == "__main__":
    Q = [d for d in lab.load() if d.date < lab.HALF]
    U = [None] * 20 + [P.usual(Q[i - 20:i]) for i in range(20, len(Q))]
    with mp.get_context("fork").Pool(3) as p:
        A = [x for r in p.map(part, [(a, min(len(Q), a + 60)) for a in range(20, len(Q), 60)], chunksize=1) for x in r]
    S = collections.defaultdict(list)
    for a in A:
        S[a[:3]].append(a[3:])
    print("%d days before July 2020 | 12 combinations" % (len(Q) - 20))
    for k in sorted(S, key=lambda x: (x[2], x[1], x[0])):
        v = S[k]
        r, w, d, rr, rw = (np.array([x[i] for x in v]) for i in range(5))
        z = (r - rr).mean() / ((r - rr).std() / len(r) ** .5)
        L = [100 * np.mean([x[5][n] for x in v if x[5][n] is not None]) for n in range(3)]
        print("%s %s %-8s %5d | target first %2.0f%%, random %2.0f%% | R after costs %+.3f, random %+.3f, better by %+.1f errors | risk %.2f%% | next 15/30/60 min in its direction %+.1f %+.1f %+.1f bp" % (
            k[0], k[1], k[2], len(v), 100 * w.mean(), 100 * rw.mean(), r.mean(), rr.mean(), z, 100 * d.mean(), *L))
