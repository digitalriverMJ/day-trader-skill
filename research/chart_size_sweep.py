#!/usr/bin/env python3
"""CHART-SIZE SWEEP (desk, 27 Dec 2026). Jose: "All tests have to be done in all the different type of windows, minute windows, because they
might work in different, so you need to do all the variations to make sure we haven't missed an opportunity."
WRITTEN AND COMMITTED BEFORE ANY RESULT. Research only: no orders, no card or live rule changes, windows 1, 2 and 3 stay frozen.
WHY: of about 160 numbered test scripts only a few compared chart sizes (66, 66b, 71, 118); most read one size. Clock rules (gaps, calendar days, "at noon")
do not depend on a chart size and are not repeated. Rules that read candles or indicators do, so each signal family below runs on every size.
CHARTS: 1, 3, 5 and 15 minutes, clock aligned from 09:30, a bar counts only once closed. Indicators run on regular-session bars, carried over from the days before.
FAMILIES, 12, textbook settings, the same number of bars on every chart, long and short:
  BB-BREAK  close outside Bollinger 20/2, middle band moving that way (the JB-1 signal)
  BB-BACK   close back inside after a close outside: trade towards the middle
  EMA-CROSS EMA 9 crosses EMA 21              EMA-VWAP  EMA 9 crosses the session VWAP
  VWAP-X    close crosses the session VWAP    PULLBACK  EMA 20 above 50 and rising, bar dips to EMA 20 and closes above it (mirror short)
  SQUEEZE   Bollinger inside Keltner 20/1.5 for 5 bars, then out: trade the side of the close against the 20 average
  THREE     three candles in a row one way, each body above the 20-bar average body: follow
  RSI       RSI 14 comes back up through 30 (long) or down through 70 (short)
  NEW20     close above the 20-bar high before it (long) or below the low (short)
  MACD      MACD 12/26 crosses its 9 signal   OPEN1     first close beyond the day's first bar, once a side a day
M and W shapes are not here: window 4's study 2 does them on the same chart sizes.
TRADE, the same for all, so that only the chart differs: fill at the next minute's open, signals from 09:35 to 15:29, one open at a time, $100 at a stop of 1.5 x ATR14
of that chart, take at +1R (Major's bank), out at the 15:54 open, at most $200,000 of stock. A minute touching both counts as the stop.
COSTS: 1 cent a share each side plus $20.65 per $1M sold.
CONTROL: 20 copies of each trade, same day, side and distances, at random minutes from the trade's own minute to 15:30.
STEP 1, workshop, 2016-04 to 2020-12, all 48 (12 x 4). A cell ADVANCES only if net > 0, day t >= 2.0, at least 100 trades, and it beats its copies with day t >= 1.65.
At most the best 3 by t advance. By luck alone about 1 of 48 reaches t 2.
STEP 2, 2021-01 to 24 Dec 2024, opened once and only for cells that advanced: PASS = net > 0 and t >= 1.65 / 2.0 / 2.13 for 1 / 2 / 3 cells, beats its copies, net > 0 at 2 cents.
A PASS becomes a card proposal for window 4's lab and its own gates, not a live rule. If nothing advances, step 2 stays shut.
KNOWN LIMITS: the desk has studied these years before with other rules, so nothing here is fully fresh. One shared exit is used, not each old card's own exit:
this asks "does the chart size rescue the signal", not "is the old card's result right".
Usage: chart_size_sweep.py test | step1 | step2 CELL [CELL ...]   (LEARNER_DATA = folder with QQQ-1min-YYYY.json)"""
import datetime as dt
import math
import multiprocessing as mp
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "learner"))
import lab  # noqa: E402

CHARTS = (1, 3, 5, 15)
FAMS = ("BB-BREAK", "BB-BACK", "EMA-CROSS", "EMA-VWAP", "VWAP-X", "PULLBACK", "SQUEEZE", "THREE", "RSI", "NEW20", "MACD", "OPEN1")
SPLIT = dt.date(2021, 1, 1)
W = {}


def sma(x, n):
    c = np.cumsum(np.r_[0.0, x])
    out = np.full(len(x), np.nan)
    out[n - 1:] = (c[n:] - c[:-n]) / n
    return out


def ema(x, n):
    out, a, v = np.empty(len(x)), 2.0 / (n + 1), x[0]
    for i, y in enumerate(x):
        v += a * (y - v)
        out[i] = v
    return out


def wilder(x, n):
    out, v = np.empty(len(x)), x[0]
    for i, y in enumerate(x):
        v += (y - v) / n
        out[i] = v
    return out


def lagged(x, k=1):
    return np.r_[np.full(k, np.nan), x[:-k]]


def roll(x, n, f):
    out = np.full(len(x), np.nan)
    out[n - 1:] = f(np.lib.stride_tricks.sliding_window_view(x, n), axis=1)
    return out


def bars(O, H, L, C, V, n):
    """(days, 390) minute arrays -> flat arrays of n-minute bars, the session VWAP at each bar's close, and the bar's place in its day."""
    d, m = O.shape[0], 390 // n
    r = lambda A: A.reshape(d, m, n)
    vw = np.cumsum((H + L + C) / 3 * V, 1) / np.maximum(np.cumsum(V, 1), 1)
    return (r(O)[:, :, 0].ravel(), r(H).max(2).ravel(), r(L).min(2).ravel(), r(C)[:, :, -1].ravel(), r(vw)[:, :, -1].ravel(), np.tile(np.arange(m), d), m)


def signals(B):
    """-> ({family: array of +1 / -1 / 0 at each closed bar}, ATR14). Each value uses that bar and earlier ones only."""
    o, h, l, c, vw, j, m = B
    pc = lagged(c)
    pc[0] = o[0]
    tr = np.maximum(h, pc) - np.minimum(l, pc)
    atr = wilder(tr, 14)
    S = {}
    X = lambda up, dn: np.where(up, 1, 0) - np.where(dn, 1, 0)
    cross = lambda a, b: X((a > b) & (lagged(a) <= lagged(b)), (a < b) & (lagged(a) >= lagged(b)))
    mid = sma(c, 20)
    sd = np.sqrt(np.maximum(roll(c, 20, np.mean) * 0 + roll(c, 20, np.var), 0))
    up, lo = mid + 2 * sd, mid - 2 * sd
    S["BB-BREAK"] = X((c > up) & (mid > lagged(mid)), (c < lo) & (mid < lagged(mid)))
    S["BB-BACK"] = X((c > lo) & (lagged(c) < lagged(lo)), (c < up) & (lagged(c) > lagged(up)))
    e9, e20, e21, e50 = ema(c, 9), ema(c, 20), ema(c, 21), ema(c, 50)
    S["EMA-CROSS"] = cross(e9, e21)
    first = j == 0                                       # VWAP starts again each day, so no cross on the day's first bar
    S["EMA-VWAP"] = np.where(first, 0, cross(e9, vw))
    S["VWAP-X"] = np.where(first, 0, cross(c, vw))
    S["PULLBACK"] = X((e20 > e50) & (e20 > lagged(e20)) & (l <= e20) & (c > e20), (e20 < e50) & (e20 < lagged(e20)) & (h >= e20) & (c < e20))
    k = 1.5 * sma(tr, 20)
    on = (2 * sd < k).astype(float)
    fire = (on == 0) & (lagged(roll(on, 5, np.min)) == 1)
    S["SQUEEZE"] = X(fire & (c > mid), fire & (c < mid))
    body = np.abs(c - o)
    big = body > lagged(sma(body, 20))
    g, r = (big & (c > o)).astype(float), (big & (c < o)).astype(float)
    S["THREE"] = X((roll(g, 3, np.min) == 1) & (j >= 2), (roll(r, 3, np.min) == 1) & (j >= 2))
    ch = c - pc
    rs = wilder(np.maximum(ch, 0), 14), wilder(np.maximum(-ch, 0), 14)
    rsi = 100 * rs[0] / np.maximum(rs[0] + rs[1], 1e-12)
    S["RSI"] = X((rsi > 30) & (lagged(rsi) <= 30), (rsi < 70) & (lagged(rsi) >= 70))
    S["NEW20"] = X(c > lagged(roll(h, 20, np.max)), c < lagged(roll(l, 20, np.min)))
    mc = ema(c, 12) - ema(c, 26)
    S["MACD"] = cross(mc, ema(mc, 9))
    H0, L0 = np.repeat(h[::m], m), np.repeat(l[::m], m)
    a, b = ((c > H0) & (j > 0)).reshape(-1, m), ((c < L0) & (j > 0)).reshape(-1, m)
    S["OPEN1"] = X((a & (np.cumsum(a, 1) == 1)).ravel(), (b & (np.cumsum(b, 1) == 1)).ravel())
    for f in S:
        S[f] = S[f].astype(int)
        S[f][:60] = 0
    return S, atr


def money(D, k, side, dist, cost):
    """One trade filled at the open of minute k -> (dollars after costs, exit minute) or None."""
    px = float(D.o[k])
    q = int(min(100.0 / dist, lab.MAX_NOTIONAL / px))
    if q < 1 or dist < 0.02:
        return None
    j, x, _ = lab.walk(D, k, side, px - side * dist, px + side * dist, None)
    return q * (side * (x - px) - 2 * cost) - q * (px if side < 0 else x) * lab.FEE, j


def trades(fam, n, lo, hi, cost=lab.COST, copies=20):
    """-> list of (day number, dollars, mean dollars of its copies) for days lo <= date < hi."""
    days = W["days"]
    S, atr = W[n]
    m, out, rng = 390 // n, [], np.random.default_rng(FAMS.index(fam) * 100 + n)
    s = S[fam].reshape(-1, m)
    for i, D in enumerate(days):
        if not lo <= D.date < hi:
            continue
        free = 0
        for b in np.flatnonzero(s[i]):
            k = (b + 1) * n
            if k < 5 or k > lab.K_LAST_ENTRY - 1 or k < free:
                continue
            side, dist = int(s[i, b]), 1.5 * float(atr[i * m + b])
            r = money(D, k, side, dist, cost)
            if r is None:
                continue
            free = r[1] + 1
            z = [money(D, int(x), side, dist, cost) for x in rng.integers(k, lab.K_LAST_ENTRY + 1, copies)]
            z = [x[0] for x in z if x]
            out.append((i, r[0], float(np.mean(z)) if z else r[0]))
    return out


def tday(T, v):
    """t of the daily sums over the days that traded."""
    a = np.zeros(max(x[0] for x in T) + 1)
    seen = np.zeros(len(a), bool)
    for x, y in zip(T, v):
        a[x[0]] += y
        seen[x[0]] = True
    a = a[seen]
    return a.mean() / a.std(ddof=1) * math.sqrt(len(a)) if len(a) > 2 else 0.0


def cell(a):
    fam, n, lo, hi, cost = a
    T = trades(fam, n, lo, hi, cost)
    if len(T) < 3:
        return dict(fam=fam, n=n, trades=len(T), net=0, t=0, tc=0, each=0, gross=0, win=0)
    p = np.array([x[1] for x in T])
    return dict(fam=fam, n=n, trades=len(T), net=p.sum(), t=tday(T, p), tc=tday(T, [x[1] - x[2] for x in T]), each=p.mean(), win=(p > 0).mean())


def start(upto):
    days = [d for d in lab.load() if d.date < upto]      # step 1 never holds a day from 2021 on
    A = [np.array([getattr(d, f) for d in days], float) for f in "ohlcv"]
    W["days"], W["A"] = days, A
    for n in CHARTS:
        W[n] = signals(bars(*A, n))


def run(jobs):
    with mp.Pool(4) as p:                                # fork: the workers share the loaded days
        return p.map(cell, jobs, chunksize=1)


def test():
    start(dt.date(2017, 7, 1))
    rng, A = np.random.default_rng(1), W["A"]
    c = 0
    for n in CHARTS:
        S, atr = W[n]
        m = 390 // n
        for _ in range(12):
            i, b = int(rng.integers(40, len(W["days"]))), int(rng.integers(0, m))
            Z = [x[:i + 1].copy() for x in A]
            k = (b + 1) * n
            for x in Z:                                  # wreck everything after the bar's close
                x[i, k:] = rng.uniform(1, 1000, 390 - k)
            S2, a2 = signals(bars(*Z, n))
            e = i * m + b + 1
            for f in FAMS:
                assert (S[f][:e] == S2[f][:e]).all(), (n, f, i, b)
                c += 1
            assert np.allclose(atr[:e], a2[:e])
    print("1 ok: %d checks, wrecking every later minute never changed an earlier signal" % c)
    for n in CHARTS:
        print("%2d min signals a day: " % n + ", ".join("%s %.1f" % (f, np.abs(W[n][0][f]).sum() / len(W["days"])) for f in FAMS))
    D = lab.Day()
    D.o = D.h = D.l = D.c = np.full(390, 100.0)
    r = money(D, 10, 1, 0.5, 0.01)
    assert abs(r[0] - (-200 * 0.02 - 200 * 100 * lab.FEE)) < 1e-9 and r[1] == lab.K_FLAT
    print("2 ok: a flat day loses exactly the costs, out at 15:54")


def main(a):
    if a[0] == "test":
        return test()
    if a[0] == "step1":
        start(SPLIT)
        R = run([(f, n, lab.FIRST_DAY, SPLIT, lab.COST) for n in CHARTS for f in FAMS])
        G = {(r["fam"], r["n"]): r for r in run([(f, n, lab.FIRST_DAY, SPLIT, 0.0) for n in CHARTS for f in FAMS])}
        print("%-10s %5s %7s %10s %9s %9s %6s %7s %8s" % ("family", "chart", "trades", "net $", "$ each", "no-cost $", "win", "t", "t copies"))
        for r in sorted(R, key=lambda r: (FAMS.index(r["fam"]), r["n"])):
            print("%-10s %5d %7d %10.0f %9.2f %9.2f %5.0f%% %7.2f %8.2f" % (r["fam"], r["n"], r["trades"], r["net"], r["each"], G[r["fam"], r["n"]]["each"], 100 * r["win"], r["t"], r["tc"]))
        ok = sorted([r for r in R if r["net"] > 0 and r["t"] >= 2 and r["trades"] >= 100 and r["tc"] >= 1.65], key=lambda r: -r["t"])[:3]
        print("ADVANCE:", " ".join("%s/%d" % (r["fam"], r["n"]) for r in ok) or "nothing. Step 2 stays shut.")
    if a[0] == "step2":
        start(lab.SEALED_FROM)
        need = (1.65, 2.0, 2.13)[len(a[1:]) - 1]
        for x in a[1:]:
            f, n = x.split("/")
            r, s = run([(f, int(n), SPLIT, lab.SEALED_FROM, c) for c in (lab.COST, lab.STRESS)])
            print(x, r, "net at 2 cents %.0f" % s["net"], "PASS" if r["net"] > 0 and r["t"] >= need and r["tc"] > 0 and s["net"] > 0 else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1:] or ["test"])
