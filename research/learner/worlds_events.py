#!/usr/bin/env python3
"""Made-up markets for cards that WAIT FOR AN EVENT (desk, 27 Dec 2026): how often does the random-timing gate (G4, 95%) pass a
rule with no edge, with copies from anywhere in the window (old) and from the trade's own minute on (new)? Markets as in worlds.py.
Rule: the first minute from 10:00 to 15:00 with QQQ x% away from its open; follow it or fade it. PLANT: a push after the event.
No real idea is tested, no try is used, the sealed years are not loaded. Usage: worlds_events.py [N markets a row]"""
import datetime as dt
import multiprocessing as mp
import sys

import numpy as np

import worlds as W
import lab


def one(a):
    seed, way, push = a
    r = np.random.default_rng(seed)
    x, stop, hold, s0 = float(r.choice([.003, .005, .008])), float(r.choice([.006, .01])), [None, 60][r.integers(2)], int(r.integers(2 ** 31))
    n = 700                                                                  # days a market: enough trades, and fast

    def make(p=None):
        return W.world(np.random.default_rng(s0), n, dt.date(2000, 1, 3), p)[0]

    def events(D):
        m = np.array([d.c[29:330] / d.o[0] - 1 for d in D])
        hit = abs(m) > x
        k = np.where(hit.any(1), hit.argmax(1), -1)
        return [(j, 29 + int(i), way * int(np.sign(m[j, i]))) for j, i in enumerate(k) if i >= 0]
    D = make()
    E = events(D)
    if push:
        P = np.zeros((n, 390))
        for j, k, s in E:
            P[j] = s * push * np.clip((np.arange(390) - k - 1) / 60, 0, 1)
        D = make(P)                                                          # the push starts after the signal, so the events stay the same
    T = [t for t in (lab.fill(D[j], k + 1, {"side": s, "stop": D[j].c[k] * (1 - s * stop), "take": None, "hold": hold}) for j, k, s in E) if t]
    net = sum(t["net"] for t in T)
    return (way, push), len(T), net / 100 / len(T), *[sum(c < net for c in lab.random_timing(T, D, range(29, 360), after=f)) / lab.N_RANDOM >= .95 for f in (False, True)]


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    W.A = W.base()
    jobs = [(c * 10000 + i, w, p) for c, (w, p) in enumerate(((1, 0), (-1, 0), (1, .0008), (-1, .0008))) for i in range(N if not p else N // 4)]
    with mp.get_context("fork").Pool(4) as P:
        R = P.map(one, jobs, 4)
    print("%-26s %5s %8s %10s %10s" % ("", "n", "mean R", "G4 old", "G4 new"))
    for c in dict.fromkeys(j[1:] for j in jobs):
        z = [q for q in R if q[0] == c]
        print("%-26s %5d %+8.3f %9.1f%% %9.1f%%" % (("follow" if c[0] > 0 else "fade") + (", no edge" if not c[1] else ", planted push"), len(z), np.mean([q[2] for q in z]),
              100 * np.mean([q[3] for q in z]), 100 * np.mean([q[4] for q in z])))
