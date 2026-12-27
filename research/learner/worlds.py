#!/usr/bin/env python3
"""PLANTED WORLDS, step 1: how honest are the lab's own gates? (desk, 27 Dec 2026, for Jose: "investigate everything to
improve our self learning model"). No real idea is tested, no try is used, nothing is written to the ledger, and the sealed
years are never loaded.

EMPTY WORLD: the older QQQ years with every minute's direction (and the overnight gap's) turned by a fair coin and whole days
put in a new order. Wild and calm days and hours stay; every direction pattern is gone. A rule can only earn by luck.
PLANTED WORLD: the same, plus a straight push after the rule's own signal, sized so that the rule earns +R a trade after costs.
"SEALED" part: 480 more days made the same way from the OLDER years with new coins.
RULES are drawn at random: decision minute, stop, hold, side (with or against the day so far, long, short), and a kind of day.
PEEK n: n rules are looked at first and only the best one goes to the gates, as a study before a try does.
Uses lab.py's own fills, costs, stop order and random-timing copies. Gates G1 to G4, then S1 and S2. Not covered: G5 (copy of a
card), the blind rebuild, and a study that looks only at 2016 to 2020.
CLEAN HALF (added after the first run, 27 Dec 2026): the looks use only the first half of the older days, and the gates
(net, stress, random copies) must hold on the second half alone, which nobody looked at.
Usage: worlds.py [N empty histories a cell; planted cells get a third] [half|strict]"""
import datetime as dt
import math
import multiprocessing as mp
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

MID = (dt.date(2000, 1, 3) + dt.timedelta(days=1090 * 7 // 5)).isoformat()      # half of the 2,181 made-up older days
A = None                                     # (open price, gap, minute gaps, up, down, close) of the older days, in logs


def base():
    D = [d for d in lab.load() if d.date < lab.SEALED_FROM]
    o, h, l, c = (np.array([getattr(d, f) for d in D]) for f in "ohlc")
    g = np.zeros_like(o)
    g[:, 1:] = np.log(o[:, 1:] / c[:, :-1])
    gap = np.r_[0, np.log(o[1:, 0] / c[:-1, -1])]
    return o[:, 0], gap, g, np.log(h / o), np.log(l / o), np.log(c / o)


def world(r, n, first, plant=None):
    """n days: list of lab.Day plus what a rule may know before the open (gap, day before)."""
    i = r.permutation(len(A[0]))[:n]
    op, gap, g, up, dn, cl = (x[i] for x in A)
    s, t = r.choice((-1, 1), up.shape), r.choice((-1, 1), up.shape)
    g, cl2 = g * t, cl * s
    up, dn = np.where(s > 0, up, -dn), np.where(s > 0, dn, -up)
    start = np.cumsum(g, 1) + np.cumsum(cl2, 1) - cl2                        # log open of each minute, from the day's open
    gap = gap * r.choice((-1, 1), n)
    prev = np.r_[0, (start[:, -1] + cl2[:, -1])[:-1]]
    if plant is not None:                                                    # log push per day and minute, added to the path
        start = start + plant
    O = op[:, None] * np.exp(start)
    H, L, C = O * np.exp(up), O * np.exp(dn), O * np.exp(cl2)
    days = []
    for j in range(n):
        d = lab.Day()
        d.date, d.k, d.prev = first + dt.timedelta(days=j * 7 // 5), 389, None
        d.o, d.h, d.l, d.c = O[j], H[j], L[j], C[j]
        days.append(d)
    return days, gap, prev


def rule(r):
    return dict(k=int(r.choice([4, 14, 29, 59, 89, 119, 179, 209, 239, 299, 329, 344])), stop=float(r.choice([.004, .006, .01])),
                hold=[None, 60][r.integers(2)], side=str(r.choice(["with", "against", "long", "short"])),
                when=str(r.choice(["all", "gap up", "gap down", "after up", "after down", "big", "small", "weekday", "calendar"])),
                x=int(r.integers(5)))


def signals(q, W):
    days, gap, prev = W
    k = q["k"]
    mv = np.array([d.c[k] / d.o[0] - 1 for d in days])
    av = np.array([np.abs(mv[max(0, j - 20):j]).mean() if j >= 20 else np.nan for j in range(len(days))])
    with np.errstate(invalid="ignore"):
        ok = {"all": mv == mv, "gap up": gap > .002, "gap down": gap < -.002, "after up": prev > 0, "after down": prev < 0, "big": abs(mv) > 1.5 * av,
              "small": abs(mv) < .4 * av, "weekday": np.arange(len(days)) % 5 == q["x"], "calendar": np.arange(len(days)) % 21 == q["x"]}[q["when"]]
    side = {"with": np.sign(mv), "against": -np.sign(mv), "long": np.ones(len(days)), "short": -np.ones(len(days))}[q["side"]]
    return np.where(ok, side, 0).astype(int)


def trades(q, W, sig):
    out = []
    for j in np.flatnonzero(sig):
        D, s = W[0][j], int(sig[j])
        t = lab.fill(D, q["k"] + 1, {"side": s, "stop": D.c[q["k"]] * (1 - s * q["stop"]), "take": None, "hold": q["hold"]})
        if t:
            out.append(t)
    return out


def total(T, key="net"):
    return sum(t[key] for t in T)


def one(a):
    """One history: -> (cell, trades, passed older gates, passed both, realised R)."""
    seed, peek, edge, half = a
    pk = peek
    r = np.random.default_rng(seed)
    n = len(A[0])
    s1, s2 = int(r.integers(2 ** 31)), int(r.integers(2 ** 31))
    make = lambda s, m, first, p=None: world(np.random.default_rng(s), m, first, p)
    W = make(s1, n, dt.date(2000, 1, 3))
    best = None
    for _ in range(200):
        q = rule(r)
        sig = signals(q, W)
        T = trades(q, W, sig)
        if len(T) < lab.MIN_TRADES:
            continue
        L = T if not half else [t for t in T if t["date"] < MID]
        if len(L) < 40:
            continue
        v = total(L) / math.sqrt(len(L))
        if best is None or v > best[0]:
            best = (v, q, sig, T)
        peek -= 1
        if peek <= 0:
            break
    _, q, sig, T = best
    V = make(s2, 480, dt.date(2012, 1, 2))
    if edge:
        h = q["hold"] or 60

        def push(W, sig, size):
            p = np.zeros((len(sig), 390))
            ramp = np.clip((np.arange(390) - q["k"] - 1) / h, 0, 1)
            return p + (sig * size)[:, None] * ramp
        lo, hi = 0.0, .02                                                    # size of the push that gives the wanted R, by halving
        for _ in range(9):
            m = (lo + hi) / 2
            P = make(s1, n, dt.date(2000, 1, 3), push(W, sig, m))
            T = trades(q, P, sig)
            lo, hi = (m, hi) if total(T) / 100 / len(T) < edge else (lo, m)
        # the same push with new coins, so that the rule's luck is not part of the plant
        s3 = int(r.integers(2 ** 31))
        W = make(s3, n, dt.date(2000, 1, 3))
        sig = signals(q, W)
        W = make(s3, n, dt.date(2000, 1, 3), push(W, sig, m))
        T = trades(q, W, sig)
        sv = signals(q, V)
        V = make(s2, 480, dt.date(2012, 1, 2), push(V, sv, m))
    else:
        sv = signals(q, V)
    parts = [T] if not half else [[t for t in T if t["date"] >= MID]]           # the trades that are judged
    if half == "strict":
        parts.append(T)                                                      # as lab.py does it: G1 to G4 on all days AND the clean half
    ok = len(T) >= lab.MIN_TRADES
    for J in parts:
        ok = ok and total(J) > 0 and total(J, "net2") > 0
        if ok:
            R = lab.random_timing(J, W[0], range(q["k"], 360))
            ok = sum(x < total(J) for x in R) / len(R) >= .95
    both = False
    if ok:
        B = trades(q, V, sv)
        wk = sorted({t["date"][:4] + str(dt.date.fromisoformat(t["date"]).isocalendar()[1]) for t in T + B})
        random.Random(11).shuffle(wk)
        part, cut = {w: i % 3 for i, w in enumerate(wk)}, [0.0] * 3
        for t in T + B:
            cut[part[t["date"][:4] + str(dt.date.fromisoformat(t["date"]).isocalendar()[1])]] += t["net"]
        both = total(B) > 0 and sum(c > 0 for c in cut) >= 2
    return (pk, edge), len(T), ok, both, total(T) / 100 / max(1, len(T))


def main(N, half=False):
    global A
    A = base()
    print("%d older days; %d empty histories a row, %d planted" % (len(A[0]), N, N // 3), flush=True)
    jobs = [(c * 100000 + i, *cell, half) for c, cell in enumerate([(20, 0), (1, .1), (1, .2)] if half else [(1, 0), (5, 0), (20, 0), (1, .1), (1, .2), (1, .3)]) for i in range(N if not cell[1] else N // 3)]
    with mp.get_context("fork").Pool(4) as p:
        res = list(p.imap_unordered(one, jobs, chunksize=4))
    print("%-28s %6s %14s %14s %8s" % ("", "n", "older gates", "both", "mean R"))
    for cell in dict.fromkeys((j[1], j[2]) for j in jobs):
        for lab_, lo, hi in (("all", 0, 1e9), ("100-199 trades", 100, 200), ("200-599", 200, 600), ("600+", 600, 1e9)):
            x = [z for z in res if z[0] == cell and lo <= z[1] < hi]
            if x:
                print("%-28s %6d %13.1f%% %13.1f%% %+8.3f" % ("%s peek %d, %s" % ("EMPTY" if not cell[1] else "+%.1fR" % cell[1], cell[0], lab_), len(x),
                      100 * np.mean([z[2] for z in x]), 100 * np.mean([z[3] for z in x]), np.mean([z[4] for z in x])))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200, next((x for x in sys.argv[2:] if x in ("half", "strict")), False))
