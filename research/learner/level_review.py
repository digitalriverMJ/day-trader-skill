"""EVERY FLAT LEVEL TRADERS DRAW (desk study, Jose 27 Dec 2026: "They start setting base lines, drawing lines, when markets keep respecting a certain level,
and then they bounce off that level. Review all that, please. Don't leave no stone unturned."). Written and committed before any result. A study: no card.

LEVELS, each known before it is touched:
  yesterday's high or low | yesterday's close | today's open | first 30 minutes' high or low | 5-day high or low | 20-day high or low | $5 round numbers |
  pivot P | pivots R1, S1 | yesterday's busiest price | drawn over 5 days, 3 to 4 turns there | drawn over 5 days, 5 or more | drawn today, 2 turns there |
  drawn today, 3 or more | VWAP | EMA 50 and EMA 200 on 5 minutes (moving).
  Drawn = turning points of the price (highest or lowest close for 30 minutes each side on 5-minute candles over the last 5 days; 15 minutes each side today, known
  15 minutes later) that lie within 0.05 rg of each other. rg = usual daily range, 20 days.
TOUCH: price was at least 0.15 rg away, comes within 0.02 rg (finished minute). BOUNCE trade: away from the level again, in at the next open, stop and
  target both 0.20 rg, flat 15:54. At once, or after the turn (0.07 rg back before 0.05 rg through). 09:45 to 15:30. A negative number means it breaks.
POOLED over all fixed levels: first touch today, third touch or later, a broken level touched from the other side, two or more kinds of level within 0.05 rg.
PLACEBO, the heart of it: the same levels moved by a random 0.10 to 0.50 rg up or down, 20 times, same days, same rule. If traders' lines matter, the real
  level must beat the moved one. On choppy days any line seems to hold, so there too only real against placebo counts.
BAR: luck line = largest |t| of all numbers when each day's result gets a coin-tossed sign, 2,000 times, 95%. FOUND = |t| over it, over 1 bp cost, and more than
  2 placebo spreads from the placebo. LEAD = |t| over 2 with the other two. Only these get one look at July 2020 to 25 Dec 2024 (--later). Sealed days shut.
Days before 1 July 2020. Prices as in the lab's files.   usage: level_review.py [--later]"""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
from range_angles import ema  # noqa: E402

LAST, FLAT, NP = 360, 384, 20
rng = np.random.default_rng(8)


def turns(x, w):
    """Index of closes that are the highest or lowest for w bars each side."""
    v = np.lib.stride_tricks.sliding_window_view(x, 2 * w + 1)
    return np.flatnonzero((v.argmax(1) == w) | (v.argmin(1) == w)) + w


def drawn(p, tol):
    """Groups of turning points within tol: (middle, how many), each point used once, biggest group first."""
    p, out = np.sort(p), []
    while len(p) > 1:
        n = np.searchsorted(p, p + tol, "right") - np.arange(len(p))
        j = n.argmax()
        if n[j] < 2:
            break
        out.append((p[j:j + n[j]].mean(), int(n[j])))
        p = np.r_[p[:j], p[j + n[j]:]]
    return out


def levels(o, h, l, c, v, rg):
    """Rows (kind, day, price or offset, first minute it may be used). Prices in logs."""
    R = []
    for i in range(20, len(c)):
        r, add = rg[i], lambda k, p, t=15: R.append((k, i, p, t))
        H, L, C = h[i - 1].max(), l[i - 1].min(), c[i - 1, -1]
        add("yesterday high/low", H), add("yesterday high/low", L), add("yesterday close", C), add("today's open", o[i, 0])
        add("first 30 min high/low", h[i, :30].max(), 30), add("first 30 min high/low", l[i, :30].min(), 30)
        for w in (5, 20):
            add("%d-day high/low" % w, h[i - w:i].max()), add("%d-day high/low" % w, l[i - w:i].min())
        a = np.exp(o[i, 0])
        for q in range(int(a * .97 // 5), int(a * 1.03 // 5) + 2):
            if q > 0:
                add("$5 round number", np.log(5 * q))
        P = (H + L + C) / 3
        add("pivot P", P), add("pivot R1/S1", 2 * P - L), add("pivot R1/S1", 2 * P - H)
        b = np.round(c[i - 1] / (.05 * r)).astype(int)
        w = np.bincount(b - b.min(), v[i - 1])
        add("yesterday's busiest price", (w.argmax() + b.min()) * .05 * r)
        x = c[i - 5:i, 4::5].reshape(-1)
        for p, n in drawn(x[turns(x, 6)], .05 * r):
            if n >= 3 and abs(p - o[i, 0]) < 1.5 * r:
                add("drawn 5 days, 3-4 turns" if n < 5 else "drawn 5 days, 5+ turns", p)
        got = {}
        for q in turns(c[i], 15):
            t = q + 15
            got[t] = c[i, q]
            near = [p for p in got.values() if abs(p - c[i, q]) <= .05 * r]
            if len(near) >= 2 and t < LAST:
                add("drawn today, 2 turns" if len(near) == 2 else "drawn today, 3+ turns", float(np.mean(near)), t)
    return R


def play(day, p, start, c, rg, move=None):
    """Touches of every row at once: (row, minute, side, nth touch today, came back from the other side, entry kind 0 touch / 1 turn)."""
    n = len(day)
    arm, pend, cnt, broke = np.zeros(n), np.zeros(n), np.zeros(n, int), np.zeros(n)
    ev = []
    for t in range(5, LAST):
        d = (c[day, t] - p - (move[day, t] if move is not None else 0)) / rg[day]
        live = t >= start
        hit = live & (arm != 0) & (d * arm <= .02)
        if hit.any():
            j = np.flatnonzero(hit)
            cnt[j] += 1
            ev.append(np.c_[j, np.full(len(j), t), arm[j], cnt[j], (broke[j] == -arm[j]) & (broke[j] != 0), np.zeros(len(j))])
            pend[j], arm[j] = arm[j], 0
        turn = (pend != 0) & (d * pend >= .07)
        if turn.any():
            j = np.flatnonzero(turn)
            ev.append(np.c_[j, np.full(len(j), t), pend[j], cnt[j], np.zeros(len(j)), np.ones(len(j))])
            pend[j] = 0
        gone = (pend != 0) & (d * pend <= -.05)
        broke[gone], pend[gone] = pend[gone], 0
        far = (np.abs(d) >= .15) & (arm == 0) & live
        arm[far] = np.sign(d[far])
    return np.concatenate(ev)


def main():
    later = "--later" in sys.argv
    D = [d for d in lab.load() if len(d.c) >= 390 and (d.date < lab.HALF or later and d.date < dt.date(2024, 12, 26))]
    D = D[sum(d.date < lab.HALF for d in D) - 40 if later else 0:]
    f = lambda w: np.log(np.array([getattr(d, w)[:390] for d in D], float))
    o, h, l, c, v = f("o"), f("h"), f("l"), f("c"), np.array([d.v[:390] for d in D], float)
    n = len(D)
    g = h.max(1) - l.min(1)
    rg = np.array([g[i - 20:i].mean() if i >= 20 else np.nan for i in range(n)])
    U = np.zeros((n, 390))                                   # what a long from the open of minute k makes until 0.20 rg either way, or 15:54
    for k in range(5, LAST + 1):
        far = np.abs(c[:, k:FLAT] - o[:, [k]]) >= .2 * rg[:, None]
        e = np.where(far.any(1), k + far.argmax(1) + 1, FLAT)
        U[:, k] = (o[np.arange(n), e] - o[:, k]) * 1e4
    x = np.c_[o[:, 5], c[:, 9:380:5]]
    hi, lw = x.max(1), x.min(1)
    s = np.where(x >= ((hi + lw) / 2)[:, None], 1, -1)
    chop = (np.abs(x[:, -1] - x[:, 0]) / (hi - lw) < 1 / 3) & ((np.diff(s, axis=1) != 0).sum(1) >= 8)
    LV = levels(o, h, l, c, v, rg)
    kind, day = np.array([a[0] for a in LV]), np.array([a[1] for a in LV])
    p, st = np.array([a[2] for a in LV]), np.array([a[3] for a in LV])
    agree = np.zeros(len(LV), bool)
    for i in range(20, n):
        j = np.flatnonzero((day == i) & (st == 15))
        agree[j] = [(np.abs(p[j] - p[q]) <= .05 * rg[i])[kind[j] != kind[q]].any() for q in j]
    five = c[:, 4::5]
    hold = lambda a: np.repeat(np.c_[np.r_[a[0, 0], a[:-1, -1]], a], 5, axis=1)[:, 4:394]          # the value known at the end of each minute
    cum = np.cumsum(v * (np.exp(h) + np.exp(l) + np.exp(c)) / 3, 1) / np.cumsum(v, 1)
    MV = {"VWAP": np.log(cum)}
    for q in (50, 200):
        MV["EMA %d on 5 min" % q] = hold(ema(five.reshape(-1), q).reshape(n, -1))
    dd = np.arange(20, n)

    def run(shift):
        out = {}
        mv = lambda m, r: rng.choice([-1, 1], m) * rng.uniform(.1, .5, m) * r if shift else 0
        e = play(day, p + mv(len(p), rg[day]), st, c, rg)
        r, t, sd = e[:, 0].astype(int), e[:, 1].astype(int), e[:, 2]
        y = np.c_[day[r], sd * U[day[r], t + 1]]
        for k in dict.fromkeys(kind):
            for w, a in ((0, "at once"), (1, "after turn")):
                out[k, a] = y[(kind[r] == k) & (e[:, 5] == w)]
        z = e[:, 5] == 0
        out["ANY LEVEL, first touch", "at once"] = y[z & (e[:, 3] == 1)]
        out["ANY LEVEL, third or later", "at once"] = y[z & (e[:, 3] >= 3)]
        out["ANY LEVEL, broken, comes back", "at once"] = y[z & (e[:, 4] == 1)]
        out["ANY LEVEL, 2+ kinds agree", "at once"] = y[z & agree[r]]
        for k, m in MV.items():
            e = play(dd, mv(len(dd), rg[dd]) + np.zeros(len(dd)), np.full(len(dd), 15), c, rg, m)
            r, t = dd[e[:, 0].astype(int)], e[:, 1].astype(int)
            for w, a in ((0, "at once"), (1, "after turn")):
                q = e[:, 5] == w
                out[k, a] = np.c_[r, e[:, 2] * U[r, t + 1]][q]
        return out

    A = run(False)
    B = [run(True) for _ in range(NP)]
    K = list(A)
    S = np.array([np.bincount(A[k][:, 0].astype(int), A[k][:, 1], n) for k in K])
    den = np.sqrt((S ** 2).sum(1))
    T = S.sum(1) / den
    line = np.quantile([np.abs((S * rng.choice([-1, 1], n)).sum(1) / den).max() for _ in range(2000)], .95)
    print("%d days %s to %s, %d choppy. %d numbers, luck line |t| %.2f. bp a bounce trade BEFORE 1 bp cost; 50%% wins is a coin" % (len(dd), D[20].date, D[-1].date, chop[20:].sum(), len(K), line))
    print("%-30s %-10s %6s %6s %7s %5s | %7s %6s | choppy days: %6s %7s %5s" % ("level", "entry", "trades", "wins", "bp", "t", "placebo", "z", "real", "placebo", "z"))
    ch = lambda q: q[chop[q[:, 0].astype(int)], 1].mean()
    for k, t in sorted(zip(K, T), key=lambda a: a[0]):
        q, b, bc = A[k], np.array([x[k][:, 1].mean() for x in B]), np.array([ch(x[k]) for x in B])
        m = q[:, 1].mean()
        z = (m - b.mean()) / b.std()
        ok = abs(m) > 1 and abs(z) > 2 and m * z > 0
        print("%-30s %-10s %6d %5.1f%% %+7.2f %+5.1f | %+7.2f %+6.1f | %+19.2f %+7.2f %+5.1f%s" % (k[0], k[1], len(q), 100 * (q[:, 1] > 0).mean(), m, t, b.mean(), z, ch(q), bc.mean(),
              (ch(q) - bc.mean()) / bc.std(), "  FOUND" if ok and abs(t) > line else "  LEAD" if ok and abs(t) > 2 else ""))


if __name__ == "__main__":
    main()
