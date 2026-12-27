"""JOSE'S RANGE ANGLES (desk study, 27 Dec 2026: "catching a peak, and then once the sale starts going down, we catch it going down ... a certain level they
respect, they keep touching, and it works with like EMA lines ... The crossing of EMA lines ... usually happen on choppy days. And when the EMA cross, then we
go into a short, or vice versa. Check all those out."). Written and committed before any result. A study: no card, no order.
EMA cards were tested here before (E1 to E8, all failed on choppy days); new here: plain crosses and touches on four chart sizes, his peak-then-cross
sequence, the respected level counted touch by touch, and every number set beside a coin-tossed market.
DAYS before 1 July 2020 (20 days to warm up). Signals on finished candles, in at the next minute's open, 09:45 to 15:30, flat 15:54, 1 bp a round trip.
rg = usual daily range (20 days). Highs and lows are of minute closes. Down side shown; the up side is the mirror; both are pooled.
  CROSS f/s, chart c: EMA f crosses under EMA s: short until they cross back. 5/13, 9/21, 20/50 on 1, 3, 5, 15 minutes (12)
  TOUCH n, chart c: three closes under the EMA, then a candle that comes within 0.02 rg of it and closes under it: short for 30 minutes. EMA 20, 50 (8)
  LEVEL: the day's high, made at least 20 minutes ago, price since then down 0.25 rg, now back within 0.05 rg of it: short at the touch, or after a 1-minute
     close 0.05 rg back down. Second touch, or third and later. Stop and target both 0.20 rg from the entry, so 50% wins is luck (4)
  PEAK: a rise of 0.35 rg to the day's high, then a fall of 0.10 or 0.20 rg from it: short, stop and target 0.20 rg (2)
  PEAK + CROSS: 9/21 crosses under within 30 minutes after a new high of the day: short until they cross back. Charts 1, 3, 5 (3)
29 numbers. Coin markets: each minute's direction tossed, 24 of them. LUCK LINE: best of 29 with each day's result given a coin-tossed sign, 2,000 times, 95%.
FOUND = over the luck line and over 1 bp. LEAD = t over 2 and over 1 bp. Only these get one look at July 2020 to 25 Dec 2024 (--later). Sealed days stay shut.
"On choppy days" is known only afterwards, so it is shown ONLY beside the coin markets' own choppy days. Also: do crosses gather on choppy days?
usage: range_angles.py [--later]"""
import datetime as dt
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

LAST, FLAT = 360, 384


def ema(x, n):
    a, out, e = 2 / (n + 1), [], float(x[0])
    for v in x.tolist():
        e += a * (v - e)
        out.append(e)
    return np.array(out)


def bracket(c, o, k, side, w):
    """In at the open of minute k, out at the first close w away either way, or flat."""
    p = o[k]
    for t in range(k, FLAT):
        if abs(c[t] - p) >= w:
            return side * (o[t + 1] - p)
    return side * (o[FLAT] - p)


def world(a):
    lo, lc, seed = a
    n = len(lc)
    if seed:
        g = np.random.default_rng(seed)
        r = np.diff(np.c_[lo[:, 0], lc], axis=1) * g.choice([-1, 1], lc.shape)
        gap = np.r_[0, lo[1:, 0] - lc[:-1, -1]] * g.choice([-1, 1], n)
        z = np.cumsum(np.c_[gap, r].reshape(-1)).reshape(n, 391)
        lo, lc = z[:, :-1], z[:, 1:]
    D = lc.max(1) - lc.min(1)
    rg = np.array([D[max(0, i - 20):i].mean() if i >= 20 else np.nan for i in range(n)])
    x = np.c_[lo[:, 5], lc[:, 9:380:5]]
    hi, lw = x.max(1), x.min(1)
    s = np.where(x >= ((hi + lw) / 2)[:, None], 1, -1)
    chop = (np.abs(x[:, -1] - x[:, 0]) / (hi - lw) < 1 / 3) & ((np.diff(s, axis=1) != 0).sum(1) >= 8)
    out, crosses = {}, {}
    add = lambda k, i, v: out.setdefault(k, []).append((i, v * 1e4))
    newhi = np.maximum.accumulate(lc, 1)
    isH = np.c_[np.zeros(n, bool), lc[:, 1:] > newhi[:, :-1]]
    newlo = np.minimum.accumulate(lc, 1)
    isL = np.c_[np.zeros(n, bool), lc[:, 1:] < newlo[:, :-1]]
    for c in (1, 3, 5, 15):
        m = 390 // c
        B = lc[:, c - 1::c][:, :m]
        H = lc.reshape(n, m, c).max(2)
        L = lc.reshape(n, m, c).min(2)
        E = {f: ema(B.reshape(-1), f).reshape(n, m) for f in (5, 9, 13, 20, 21, 50)}
        for f, w in ((5, 13), (9, 21), (20, 50)):
            sg = np.sign(E[f] - E[w])
            cnt = np.zeros(n)
            for i in range(20, n):
                j = np.flatnonzero(sg[i, 1:] != sg[i, :-1]) + 1
                t = (j + 1) * c
                cnt[i] = ((t >= 15) & (t <= LAST)).sum()
                for q, k in enumerate(t):
                    if 15 <= k <= LAST:
                        e = min(FLAT, t[q + 1]) if q + 1 < len(t) else FLAT
                        v = sg[i, j[q]] * (lo[i, e] - lo[i, k])
                        add("CROSS %d/%d %dm" % (f, w, c), i, v)
                        if f == 9 and c < 15:
                            y = (isL if sg[i, j[q]] > 0 else isH)[i, max(5, k - 30):k]
                            if y.any():
                                add("PEAK+CROSS 9/21 %dm" % c, i, v)
            crosses["%d/%d %dm" % (f, w, c)] = cnt
        for f in (20, 50):
            u = np.sign(B - E[f])
            same = np.zeros_like(u, bool)
            same[:, 3:] = (u[:, 3:] == u[:, 2:-1]) & (u[:, 3:] == u[:, 1:-2]) & (u[:, 3:] == u[:, :-3]) & (u[:, 3:] != 0)
            hit = same & np.where(u < 0, H >= E[f] - .02 * rg[:, None], L <= E[f] + .02 * rg[:, None])
            for i, j in zip(*np.nonzero(hit)):
                k = (j + 1) * c
                if i >= 20 and 15 <= k <= LAST:
                    add("TOUCH %d %dm" % (f, c), i, u[i, j] * (lo[i, min(FLAT, k + 30)] - lo[i, k]))
    for i in range(20, n):
        for sd in (1, -1):                               # 1: the high and shorts; -1: the low and longs, on the mirrored day
            C, O, R = (sd * lc[i]).tolist(), (sd * lo[i]).tolist(), rg[i]
            top, at, low, touches, wait, away, base, peak = C[0], 0, C[0], 1, False, False, C[0], {.1: False, .2: False}
            for t in range(1, LAST):
                p = C[t]
                if p > top:
                    if p > top + .05 * R:
                        touches, wait = 1, False
                    if low < top:
                        base = min(base, low) if top - low < .35 * R else low
                    top, at, low, away = p, t, p, False
                    peak = {.1: False, .2: False}
                    continue
                low = min(low, p)
                for d in peak:
                    if not peak[d] and p <= top - d * R:
                        peak[d] = True
                        if t >= 15 and top - base >= .35 * R:
                            add("PEAK turn %.2f" % d, i, bracket(C, O, t + 1, -1, .2 * R))
                away = away or p <= top - .25 * R
                if away and t - at >= 20 and p >= top - .05 * R:
                    touches, away, wait = touches + 1, False, True
                    if t >= 15:
                        add("LEVEL touch %s, at once" % ("2" if touches == 2 else "3+"), i, bracket(C, O, t + 1, -1, .2 * R))
                elif wait and p <= top - .10 * R:
                    wait = False
                    if t >= 15:
                        add("LEVEL touch %s, after turn" % ("2" if touches == 2 else "3+"), i, bracket(C, O, t + 1, -1, .2 * R))
    return {k: np.array(v) for k, v in out.items()}, crosses, chop


def day_t(q, n):
    s = np.bincount(q[:, 0].astype(int), q[:, 1], n)
    return s, s.sum() / np.sqrt((s ** 2).sum())


def main():
    later = "--later" in sys.argv
    D = [d for d in lab.load() if len(d.c) >= 390 and (d.date < lab.HALF or later and d.date < dt.date(2024, 12, 26))]
    first = sum(d.date < lab.HALF for d in D) - 20 if later else 0
    D = D[first:]
    lo, lc = np.log(np.array([d.o[:390] for d in D], float)), np.log(np.array([d.c[:390] for d in D], float))
    with ProcessPoolExecutor(4) as ex:
        W = list(ex.map(world, [(lo, lc, s) for s in range(25)]))
    (real, cr, ch), coin, n = W[0], W[1:], len(D)
    rng = np.random.default_rng(6)
    names = list(real)
    S = np.array([day_t(real[k], n)[0] for k in names])
    den = np.sqrt((S ** 2).sum(1))
    line = np.quantile([((S * rng.choice([-1, 1], n)).sum(1) / den).max() for _ in range(2000)], .95)
    print("%d days from %s to %s, %d of them choppy. Luck line, best of %d: t %.2f. bp a trade BEFORE 1 bp cost" % (n - 20, D[20].date, D[-1].date, ch[20:].sum(), len(names), line))
    print("%-28s %6s %8s %6s %6s | choppy days: %7s %7s" % ("", "trades", "real bp", "t", "wins", "real", "coin"))
    for k in sorted(names):
        q, t = real[k], day_t(real[k], n)[1]
        on = lambda w: w[0][k][w[2][w[0][k][:, 0].astype(int)], 1]
        m = q[:, 1].mean()
        print("%-28s %6d %+8.2f %+6.1f %5.0f%% | %20.2f %7.2f%s" % (k, len(q), m, t, 100 * (q[:, 1] > 0).mean(), on(W[0]).mean(), np.mean([on(w).mean() for w in coin]),
              "  FOUND" if t > line and m > 1 else "  LEAD" if t > 2 and m > 1 else ""))
    print("Crosses a day: choppy days, other days | coin choppy, coin other")
    for k in ("9/21 1m", "9/21 5m", "20/50 5m"):
        f = lambda w, c: w[1][k][20:][w[2][20:] == c].mean()
        print("   %-9s %.2f %.2f | %.2f %.2f" % (k, f(W[0], True), f(W[0], False), np.mean([f(w, True) for w in coin]), np.mean([f(w, False) for w in coin])))


if __name__ == "__main__":
    main()
