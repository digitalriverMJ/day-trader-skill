#!/usr/bin/env python3
"""DO THE M AND W MARKERS CARRY INFORMATION? One study, fixed before any result (W4, 27 Dec 2026; Jose's ask, the desk's design).
Not a strategy test: no stop, no cost, no trade. Older years only (2016-04 to 24 Dec 2024).
QUESTION. When a marker of mw_tracker.py appears, does price then move differently from the same minute on days that looked alike up to
that minute but have not shown that marker?
EVENTS. The first of each marker a day at 10:00 or later, for M and for W, on bars closing 10:00 to 14:54 (index 29 to 323).
PULLBACK is not judged: the counts (no prices after it) show it on 99% of days, so it can't tell days apart.
LOOK-ALIKES. The 10 nearest other days at the same minute, among days that have not shown that marker since 10:00. Nearest = plain distance on
five things known at that minute, each divided by its spread: move from the open, move from yesterday's close, last 30 minutes' move, the
day's range so far (all in ATR14), and the place inside that range (0 to 1).
MEASURE. The move from the next open to 60 minutes later (never past 15:54), in ATR14, signed so that + is the way the pattern
points (M down, W up), minus the average of the 10 look-alikes. ONE judged horizon; 30 minutes and 15:54 are printed for information.
CELLS JUDGED, 8: SECOND, BREAK and RETEST for M and for W, plus BREAK with the trend for each (M: below yesterday's close and below VWAP at the break;
W: above both; Brooks' bear flag and bull flag, the only untested idea in the desk's report).
A CELL CARRIES INFORMATION only if: t is at least 3.0 (day by day; Bonferroni for 8 cells is 2.7), the sign points the pattern's way, it holds in 2016-20
and in 2021-24, on at least 2 of SPY, IWM and DIA, and the difference is at least 2 basis points (about 4 times costs).
A strong result the WRONG way is reported and is not turned into a card from this data.
FAMILY COUNT: the desk's 154 M tries plus these 8 cells. PLACEBO: the same sums with each event moved to a random look-alike day must be about zero.
Usage: mw_study.py counts | mw_study.py run QQQ|SPY|IWM|DIA"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import lab  # noqa: E402
import mw_tracker as T  # noqa: E402

K0, K1, H, NEAR = 29, 323, 60, 10
JUDGED = T.MARKERS[1:]


def build(sym):
    days = [d for d in C.load(sym, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM]
    n = len(days)
    O, Hi, L, Cl, V = (np.array([getattr(d, f) for d in days], float) for f in "ohlcv")
    A = np.array([T.atr14(days[max(0, i - 20):i]) or np.nan for i in range(n)])
    pc = np.r_[np.nan, Cl[:-1, -1]]
    hi, lo = np.maximum.accumulate(Hi, 1), np.minimum.accumulate(L, 1)
    a = A[:, None]
    back = np.concatenate([np.repeat(O[:, :1], 30, 1), Cl[:, :-30]], 1)
    X = np.stack([(Cl - O[:, :1]) / a, (Cl - pc[:, None]) / a, (Cl - back) / a, (hi - lo) / a, (Cl - lo) / np.maximum(hi - lo, 1e-9)], 2)
    tp = (Hi + L + Cl) / 3 * V
    vw = tp.cumsum(1) / np.maximum(V.cumsum(1), 1)
    first = {(s, m): np.full(n, 9999) for s in (1, -1) for m in JUDGED}
    for i in range(n):
        if A[i] > 0:
            for s in (1, -1):
                for e in T.track(days[i], A[i], s):
                    if e["what"] in JUDGED and e["k"] >= K0 and first[s, e["what"]][i] == 9999:
                        first[s, e["what"]][i] = e["k"]
    return dict(days=days, O=O, C=Cl, A=A, pc=pc, X=X, vw=vw, first=first, yr=np.array([d.date.year for d in days]))


def cells(B):
    out = []
    for s in (1, -1):
        for m in JUDGED:
            F = B["first"][s, m]
            i = np.where((F <= K1) & (B["A"] > 0))[0]
            out.append((s, m, i, F[i]))
            if m == "BREAK":
                k = F[i]
                w = (s * (B["C"][i, k] - B["pc"][i]) < 0) & (s * (B["C"][i, k] - B["vw"][i, k]) < 0)
                out.append((s, "BREAK+TREND", i[w], k[w]))
    return out


def fwd(B, i, k, h):
    e = min(k + 1 + h, lab.K_FLAT)
    return (B["O"][i, e] - B["O"][i, k + 1]) / B["A"][i]


def measure(B, s, m, I, Kk, h, placebo=False):
    F, rng, out = B["first"][s, m.split("+")[0]], np.random.default_rng(1), []
    for i, k in zip(I, Kk):
        x = B["X"][:, k]
        ok = (F > k) & np.isfinite(x).all(1) & (B["A"] > 0)
        ok[i] = False
        p = np.where(ok)[0]
        if placebo:
            d = ((x[p] - x[i]) / x[p].std(0)) ** 2
            i = p[np.argsort(d.sum(1))[rng.integers(0, NEAR)]]
            p = p[p != i]
        d = (((x[p] - x[i]) / x[p].std(0)) ** 2).sum(1)
        q = p[np.argpartition(d, NEAR)[:NEAR]]
        out.append(-s * (fwd(B, i, k, h) - fwd(B, q, k, h).mean()))
    return np.array(out)


def t(v):
    return v.mean() / v.std(ddof=1) * math.sqrt(len(v)) if len(v) > 2 else 0.0


def main(a):
    B = build("QQQ" if a[0] == "counts" else a[1])
    bp = 1e4 * np.nanmedian(B["A"] / B["O"][:, 0])
    if a[0] == "counts":
        for s, m, i, k in cells(B):
            print("%s %-12s %4d days (2016-20 %d, 2021-24 %d), usual time %02d:%02d" % (("M" if s > 0 else "W", m, len(i), (B["yr"][i] < 2021).sum(), (B["yr"][i] > 2020).sum()) + divmod(571 + int(np.median(k)), 60)))
        return
    print(a[1], "one ATR14 is about %.0f basis points" % bp)
    for s, m, i, k in cells(B):
        v = measure(B, s, m, i, k, H)
        old = B["yr"][i] < 2021
        z = measure(B, s, m, i, k, H, True)
        line = "%s %-12s n %4d  60 min %+.4f ATR (%+5.1f bp) t %+.2f | 2016-20 %+.4f, 2021-24 %+.4f | placebo t %+.2f" % (
            "M" if s > 0 else "W", m, len(v), v.mean(), v.mean() * bp, t(v), v[old].mean(), v[~old].mean(), t(z))
        if a[1] == "QQQ":
            line += " | 30 min t %+.2f, to 15:54 t %+.2f" % (t(measure(B, s, m, i, k, 30)), t(measure(B, s, m, i, k, 999)))
        print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
