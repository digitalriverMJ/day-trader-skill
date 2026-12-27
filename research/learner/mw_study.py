#!/usr/bin/env python3
"""DO THE M AND W MARKERS CARRY INFORMATION? Study 1, fixed before any result (W4, 27 Dec 2026; Jose's ask; design by the desk and W4;
three faults found by the desk from look-alike quality alone and fixed here before the run).
Not a strategy test: no stop, no cost, no trade. Older years only (2016-04 to 24 Dec 2024).
SCOPE. mw_tracker.py starts from the day's high or low SO FAR. So this is about M's at the day's high and W's at the day's low. It is NOT Brooks'
double-bottom bull flag or bear flag, and not M's and W's inside the day's range: those stay untested and are for study 2.
QUESTION. When a marker appears, does price then move differently from the same minute on days that looked alike up to that minute but have
not shown that marker?
EVENTS. The first of each marker a day at 10:00 or later, for M and for W, on bars closing 10:00 to 14:54 (index 29 to 323).
PULLBACK is not judged: the counts (no prices after it) show it on 99% of days, so it can't tell days apart.
LOOK-ALIKES. The 10 nearest other days at the same minute, among days that have not shown that marker since 10:00. Nearest = plain distance on
SIX things known at that minute, each divided by its spread: move from the open, from yesterday's close, over the last 30 minutes, over the
last 5 minutes, the day's range so far (all in ATR14), and the place inside that range (0 to 1).
MEASURE. The move from the next open to 60 minutes later (never past 15:54), in ATR14, signed so that + is the way the pattern
points (M down, W up), minus the average of the 10 look-alikes. ONE judged horizon; 30 minutes and 15:54 are printed for information.
CELLS JUDGED, 8: SECOND, BREAK and RETEST for M and for W, plus BREAK ON THE TREND SIDE for each (M: below yesterday's close and below VWAP at the
break; W: above both), whose look-alikes must be on the same side of both at that minute.
PLACEBO, 200 draws: every event is moved to a random day that has not shown the marker by that minute (same trend side for the trend cells) and
measured in the same way. The spread of those 200 t's shows how much sharing days between events flatters t; when it is above 1, the real t is
divided by it.
A CELL CARRIES INFORMATION only if: that corrected t is at least 3.0 (Bonferroni for 8 cells is 2.7); the average is above zero (the pattern's way) in
2016-20 AND in 2021-24; it is above zero on at least 2 of SPY, IWM and DIA; and it is at least 2 basis points (about 4 times costs).
SMALLEST VISIBLE EFFECT = 3.0 x spread x standard error: printed for each cell, because "nothing found" may only mean too few days.
A strong result the WRONG way is reported and is not turned into a card from this data. FAMILY COUNT: the desk's 154 M tries plus these 8 cells.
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

K0, K1, H, NEAR, DRAWS = 29, 323, 60, 10, 200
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
    b5 = np.concatenate([np.repeat(O[:, :1], 5, 1), Cl[:, :-5]], 1)
    X = np.stack([(Cl - O[:, :1]) / a, (Cl - pc[:, None]) / a, (Cl - back) / a, (Cl - b5) / a, (hi - lo) / a, (Cl - lo) / np.maximum(hi - lo, 1e-9)], 2)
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
                out.append((s, "BREAK+SIDE", i[w], k[w]))
    return out


def fwd(B, k, h):
    e = min(k + 1 + h, lab.K_FLAT)
    return (B["O"][:, e] - B["O"][:, k + 1]) / B["A"]


def side(B, s, k):
    return (s * (B["C"][:, k] - B["pc"]) < 0) & (s * (B["C"][:, k] - B["vw"][:, k]) < 0)


def measure(B, s, m, I, Kk, hs):
    """-> {h: value of each event}, and the placebo t's for the first horizon."""
    F, rng, trend = B["first"][s, m.split("+")[0]], np.random.default_rng(1), "+" in m
    val, null = {h: np.zeros(len(I)) for h in hs}, np.zeros((DRAWS, len(I)))
    for k in np.unique(Kk):
        ev = np.where(Kk == k)[0]
        x = B["X"][:, k]
        good = np.isfinite(x).all(1) & (B["A"] > 0)
        z = x / x[good].std(0)
        P = np.where(good & (F > k) & (side(B, s, k) if trend else True))[0]
        N = rng.choice(P, (DRAWS, len(ev)))
        rows = np.unique(np.r_[I[ev], N.ravel()])
        d = (z[rows] ** 2).sum(1)[:, None] + (z[P] ** 2).sum(1)[None] - 2 * z[rows] @ z[P].T
        d[rows[:, None] == P[None]] = np.inf
        q = P[np.argpartition(d, NEAR, 1)[:, :NEAR]]
        at = {r: j for j, r in enumerate(rows)}
        for h in hs:
            f = fwd(B, k, h)
            D = -s * (f[rows] - f[q].mean(1))
            val[h][ev] = D[[at[r] for r in I[ev]]]
            if h == hs[0]:
                null[:, ev] = D[np.searchsorted(rows, N)]
    T0 = null.mean(1) / null.std(1, ddof=1) * math.sqrt(len(I))
    return val, T0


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
        val, T0 = measure(B, s, m, i, k, (H, 30, 999) if a[1] == "QQQ" else (H,))
        v, old, w = val[H], B["yr"][i] < 2021, max(1.0, T0.std(ddof=1))
        line = "%s %-10s n %4d | 60 min %+.4f ATR %+5.1f bp | t %+.2f corrected %+.2f | 2016-20 %+.4f 2021-24 %+.4f | placebo t mean %+.2f spread %.2f | smallest visible %.1f bp" % (
            "M" if s > 0 else "W", m, len(v), v.mean(), v.mean() * bp, t(v), t(v) / w, v[old].mean(), v[~old].mean(), T0.mean(), T0.std(ddof=1),
            3 * w * v.std(ddof=1) / math.sqrt(len(v)) * bp)
        if a[1] == "QQQ":
            line += " | info: 30 min t %+.2f, to 15:54 t %+.2f" % (t(val[30]), t(val[999]))
        print(line, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
