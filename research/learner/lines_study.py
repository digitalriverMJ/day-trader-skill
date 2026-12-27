#!/usr/bin/env python3
"""SLOPING LINES AND FALSE BREAKS (Jose, 27 Dec 2026: "They start setting base lines, drawing lines, when markets keep respecting a certain level, and then
they bounce off that level. Review all that, please. Don't leave no stone unturned."). A study: no card, no order. Written and committed before any
look at real prices. Flat levels, peaks and averages are the desk's part (range_angles.py).

DAYS before 1 July 2020, 20 to warm up. Charts of 1, 3, 5 and 15 minutes, joined from day to day, as on a screen of 130 candles.
rg = usual daily range (20 days before). "On the line" = within 0.03 rg. Everything is decided on finished candles; in at the next minute's open, 09:45 to
15:30; stop and target both 0.20 rg away (on 1-minute closes), else out 15:54: 50% wins is luck. bp a trade before 1 bp cost. Resistance shown,
support is the mirror; both are pooled.
A LINE: joins the newest swing high (highest of 3 candles each side, so known 3 candles later) with an earlier one on the screen, at least 10 candles
apart and 0.05 rg away in price (flat ones are the desk's), with no close beyond it since. If several fit: the one touching most swing highs, then the
longest. It lives 60 candles.
 BOUNCE: price has been 0.10 rg away, a candle reaches the line and closes on the near side: trade away from it (first time only).
 BREAK: a candle closes beyond it: go with the break.         Both for lines with 2 and with 3+ touches, four charts (16 numbers)
 CHANNEL: a line whose opposite partner (drawn in the last 60 candles) runs nearly parallel, 0.15 to 1 rg away, price between them: same two (8)
 TREND LINE only (rising support, falling resistance), all charts: BOUNCE with the trend, BREAK against it (2)
FALSE BREAK: price closes 0.03 rg beyond, then a close back inside: trade back. What is new against w4-pm-false-break, Card 45, the failure tests and Turtle
Soup, which used ONE extreme (of the day, yesterday, the first 30 minutes): here the level must have been RESPECTED several times first, because that is
where stops pile up, and the volume of the break says whether they went off.
 sloping lines, back within 30 minutes, four charts (4)
 flat RESPECTED level = 3 or more swing points (5-minute chart, highs and lows) within 0.03 rg of their middle: back within 5 minutes, or after 6 to 30;
   with a volume burst (5 minutes to the break at least 2 times usual for that time, 20 days) or without (4)
 the same level, price stays beyond for 5 minutes: go with it; with or without the burst (2)
 the day's high tested twice (0.15 rg away in between), then broken: back within 5, or after 6 to 30 minutes (2)
38 numbers. PLACEBO LINES: the same line, moved so that its distance from price at birth is one borrowed from another line of the same chart, on the same side;
40 sets. So slope, life, time of day and distance stay; only "price turned here before" is lost. If real lines are no better, price does not respect them.
LUCK LINE: best t of the 38 with each day's result given a coin-tossed sign, 2,000 times, 95%.
FOUND = t over the luck line, over 1 bp, better than 95% of placebo sets, 100+ trades. LEAD = the same with t over 2. Only these get ONE look at July 2020 to
25 Dec 2024 (--later): kept if over 1 bp, t over 2 and better than 95% of placebo sets there too. Sealed days stay shut. A number far BELOW zero is a surprise
to write down, not a trade. Choppy days are known only afterwards: shown only beside the placebo's choppy days.
usage: lines_study.py [--later] | coin (made-up market, checks the code) | plant (made-up market that respects lines, must be found)"""
import datetime as dt
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

LAST, FLAT, W, TOL, SCREEN, LIFE, SETS = 360, 384, 3, .03, 130, 60, 40
G = {}


def outcome(lo, lc, w):
    """bp of a long opened at minute k of day i: out at the first close w away either way, or flat."""
    n = len(lo)
    R = np.zeros((n, 390))
    for k in range(15, LAST + 1):
        d = np.abs(lc[:, k:FLAT] - lo[:, k:k + 1]) >= w[:, None]
        t = np.where(d.any(1), d.argmax(1) + k + 1, FLAT)
        R[:, k] = (lo[np.arange(n), t] - lo[:, k]) * 1e4
    return R


def swings(x, w=W):
    """Positions of values higher than the w before and at least as high as the w after."""
    n = len(x)
    ok = np.zeros(n, bool)
    m = np.ones(n - 2 * w, bool)
    for j in range(1, w + 1):
        m &= (x[w:n - w] > x[w - j:n - w - j]) & (x[w:n - w] >= x[w + j:n - w + j if w - j else n])
    ok[w:n - w] = m
    return np.flatnonzero(ok)


def draw(H, C, rgb):
    """One line for each new swing high -> (birth candle, value at birth, slope, touches)."""
    s, out = swings(H), []
    for q in range(1, len(s)):
        b = s[q]
        t = b + W
        rg = rgb[t]
        if not rg > 0:
            continue
        a = s[max(0, q - 40):q]
        a = a[(a >= b - SCREEN) & (a <= b - 10)]
        a = a[np.abs(H[a] - H[b]) >= .05 * rg]
        best = None
        for i in a:                                                   # the oldest first, so a tie keeps the longest
            g = (H[b] - H[i]) / (b - i)
            if (C[i:t + 1] - (H[i] + g * np.arange(t + 1 - i))).max() > TOL * rg:
                continue
            m = s[(s >= i) & (s <= b)]
            k = int((np.abs(H[m] - H[i] - g * (m - i)) <= TOL * rg).sum())
            if best is None or k > best[3]:
                best = (t, H[b] + g * W, g, k)
        if best:
            out.append(best)
    return np.array(out).reshape(-1, 4)


def follow(L, v0, H, C, rgb, life, away=.10):
    """First bounce, first break and first return after a break, as candles (or -1). v0: the line's value at birth."""
    n = len(C)
    t = L[:, 0].astype(int)
    ix = t[:, None] + np.arange(life + 1)
    ok = ix < n
    ix = np.minimum(ix, n - 1)
    ln = v0[:, None] + L[:, 2:3] * np.arange(life + 1)
    rg = rgb[t][:, None]
    d, h = (C[ix] - ln) / rg, (H[ix] - ln) / rg
    far = np.minimum.accumulate(d, 1) <= -away
    beyond = (d > TOL) & ok
    beyond[:, 0] = False
    br = np.where(beyond.any(1), beyond.argmax(1), life + 1)
    j = np.arange(life + 1)
    bo = (h >= -TOL) & (d < 0) & ok & (j < br[:, None])
    bo[:, 1:] &= far[:, :-1]
    bo[:, 0] = False
    back = (d < 0) & ok & (j > br[:, None])
    one = lambda m: np.where(m.any(1), t + m.argmax(1), -1)
    return one(bo), np.where(br <= life, t + br, -1), one(back)


def chart(a):
    """All numbers of one chart size: list of (name, day, value), for the real lines (set 0) and the placebo sets."""
    c, seed = a
    lo, lc, lh, ll, rg, R, VR = (G[k] for k in ("lo", "lc", "lh", "ll", "rg", "R", "VR"))
    n, m = len(lc), 390 // c
    B = lc[:, c - 1::c][:, :m].reshape(-1)
    H, Lw = lh[:, :m * c].reshape(n, m, c).max(2).reshape(-1), ll[:, :m * c].reshape(n, m, c).min(2).reshape(-1)
    rgb = np.repeat(rg, m)
    S = {1: (H, B), -1: (-Lw, -B)}
    D = {s: draw(S[s][0], S[s][1], rgb) for s in S}
    r = np.random.default_rng(seed)

    def trades(at, side, max_wait=None, since=None):
        ok = at >= 0
        if since is not None:
            ok &= (since >= 0) & ((at - since) * c <= max_wait)
        day, k = at // m, (at % m + 1) * c
        ok &= (k >= 15) & (k <= LAST) & (rg[np.minimum(day, n - 1)] > 0)
        return ok, day, k, side

    out = []
    for z in range(SETS + 1):
        res, pool = {}, {}
        for s in (1, -1):
            L = D[s]
            t = L[:, 0].astype(int)
            dist = (L[:, 1] - S[s][1][t]) / rgb[t]                    # the line above price, in usual ranges
            dd = dist if z == 0 else r.permutation(dist)
            v0 = S[s][1][t] + dd * rgb[t]
            pool[s] = (L, v0, follow(L, v0, S[s][0], S[s][1], rgb, LIFE))
        for s in (1, -1):
            L, v0, (bo, br, ba) = pool[s]
            t = L[:, 0].astype(int)
            O, u0, _ = pool[-s]                                       # the partner on the other side: the last one drawn before this line
            q = np.searchsorted(O[:, 0], t, "right") - 1
            ok = q >= 0
            q = np.maximum(q, 0)
            to = O[q, 0].astype(int)
            low = -(u0[q] + O[q, 2] * (t - to))                       # its value now, in this side's sign
            wide = (v0 - low) / rgb[t]
            chan = ok & (t - to <= 60) & (np.abs(L[:, 2] + O[q, 2]) * 60 <= .10 * rgb[t]) & (wide >= .15) & (wide <= 1) & (S[s][1][t] > low)
            three, trend = L[:, 3] >= 3, L[:, 2] < 0
            for nm, at, side, since in (("BOUNCE", bo, -s, None), ("BREAK", br, s, None), ("FALSE", ba, -s, br)):
                g, day, k, side = trades(at, side, 30, since)
                sets = [("FALSE BREAK line %dm" % c, g)] if nm == "FALSE" else [
                    ("%s 2 touches %dm" % (nm, c), g & ~three), ("%s 3+ touches %dm" % (nm, c), g & three), ("CHANNEL %s %dm" % (nm.lower(), c), g & chan),
                    ("TREND LINE %s" % ("bounce with it" if nm == "BOUNCE" else "break against it"), g & trend)]
                for name, w in sets:
                    res.setdefault(name, set()).update(zip(day[w].tolist(), k[w].tolist(), [side] * int(w.sum())))
        out.append({nm: np.array([(i, x * R[i, k]) for i, k, x in sorted(v)]).reshape(-1, 2) for nm, v in res.items()})
    return out


def flat(a):
    """Respected flat levels and the day's twice-tested extreme, on 1-minute closes."""
    lc, lh, ll, rg, R, VR = (G[k] for k in ("lc", "lh", "ll", "rg", "R", "VR"))
    n, m = len(lc), 78
    C1, r = lc.reshape(-1), np.random.default_rng(a[1])
    rg1, vr = np.repeat(rg, 390), VR.reshape(-1)
    H, Lw = lh.reshape(n, m, 5).max(2).reshape(-1), ll.reshape(n, m, 5).min(2).reshape(-1)
    sw = sorted([(p + W, H[p]) for p in swings(H)] + [(p + W, -x) for p, x in ((p, -Lw[p]) for p in swings(-Lw))])
    T, X = np.array([x[0] for x in sw]), np.array([x[1] for x in sw])
    lev, last = [], {}
    for q in range(3, len(T)):
        t = (T[q] + 1) * 5 - 1                                        # the 1-minute bar at which the newest swing point is known
        if t >= len(C1) or not rg1[t] > 0:
            continue
        w = np.flatnonzero((T[:q + 1] >= T[q] - SCREEN)[max(0, q - 80):]) + max(0, q - 80)
        near = w[np.abs(X[w] - X[q]) <= 2 * TOL * rg1[t]]
        mid = X[near].mean()
        near = near[np.abs(X[near] - mid) <= TOL * rg1[t]]
        if len(near) < 3 or q not in near or abs(mid - last.get("v", 9)) <= TOL * rg1[t] and t - last["t"] < 390:
            continue
        last = {"v": mid, "t": t}
        lev.append((t, mid, 1 if mid >= C1[t] else -1))
    ext = []
    for i in range(20, n):
        for s in (1, -1):
            x = (s * lc[i]).tolist()
            top, low, two = x[0], x[0], False
            for k in range(1, LAST):
                if x[k] > top + (TOL * rg[i] if two else 0):
                    top, low, two = x[k], x[k], False
                    continue
                if not two and low <= top - .15 * rg[i] and x[k] >= top - .05 * rg[i]:
                    two, low = True, x[k]
                low = min(low, x[k])
                if two and low <= top - .10 * rg[i]:
                    ext.append((i * 390 + k, s * top, s))
                    break
    out = []
    for z in range(SETS + 1):
        res = {}
        for kind, E, life in (("LEVEL", np.array(lev), 390), ("DAY EXTREME x2", np.array(ext), 330)):
            t, s = E[:, 0].astype(int), E[:, 2]
            dist = np.abs(E[:, 1] - C1[t]) / rg1[t]
            v = C1[t] + s * (dist if z == 0 else r.permutation(dist)) * rg1[t]
            ix = np.minimum(t[:, None] + np.arange(life + 1), len(C1) - 1)
            d = s[:, None] * (C1[ix] - v[:, None]) / rg1[t][:, None]
            be = d > TOL
            be[:, 0] = False
            j = np.arange(life + 1)
            br = np.where(be.any(1), be.argmax(1), life + 1)
            bk = (d < 0) & (j > br[:, None])
            back = np.where(bk.any(1), bk.argmax(1), 10 ** 6)
            wait = back - br
            burst = vr[np.minimum(t + np.minimum(br, life), len(C1) - 1)] >= 2
            hit = br <= life

            def put(name, g, at, side):
                at = t + at
                day, k = at // 390, at % 390 + 1
                g = g & (at < len(C1)) & (k >= 15) & (k <= LAST)
                g &= (t + np.minimum(br, life)) // 390 == day                  # break and entry on the same day
                res.setdefault(name, set()).update(zip(day[g].tolist(), k[g].tolist(), side[g].tolist()))

            if kind == "LEVEL":
                for nm, b in (("burst", burst), ("no burst", ~burst)):
                    put("FALSE BREAK level, fast, " + nm, hit & b & (wait <= 5), back, -s)
                    put("FALSE BREAK level, slow, " + nm, hit & b & (wait > 5) & (wait <= 30), back, -s)
                    put("REAL BREAK level, 5 min out, " + nm, hit & b & (wait > 5), br + 5, s)
            else:
                put("FALSE BREAK day extreme x2, fast", hit & (wait <= 5), back, -s)
                put("FALSE BREAK day extreme x2, slow", hit & (wait > 5) & (wait <= 30), back, -s)
        out.append({nm: np.array([(i, x * R[int(i), int(k)]) for i, k, x in sorted(q)]).reshape(-1, 2) for nm, q in res.items()})
    return out


def job(a):
    return flat(a) if a[0] == 0 else chart(a)


def prepare(lo, lc, lh, ll, v):
    n = len(lc)
    D = lc.max(1) - lc.min(1)
    G["rg"] = rg = np.array([D[max(0, i - 20):i].mean() if i >= 20 else np.nan for i in range(n)])
    five = np.cumsum(np.c_[np.zeros((n, 5)), v], 1)
    five = five[:, 5:] - five[:, :-5]
    VR = np.zeros((n, 390))
    for i in range(20, n):
        VR[i] = five[i] / np.maximum(five[i - 20:i].mean(0), 1)
    with np.errstate(invalid="ignore"):
        G.update(lo=lo, lc=lc, lh=lh, ll=ll, VR=VR, R=outcome(lo, lc, .2 * np.nan_to_num(rg, nan=9.)))
    x = np.c_[lo[:, 5], lc[:, 9:380:5]]
    hi, lw = x.max(1), x.min(1)
    s = np.where(x >= ((hi + lw) / 2)[:, None], 1, -1)
    return (np.abs(x[:, -1] - x[:, 0]) / (hi - lw) < 1 / 3) & ((np.diff(s, axis=1) != 0).sum(1) >= 8)


def tossed(lo, lc, lh, ll, seed):
    """The same minutes with every direction tossed."""
    g = np.random.default_rng(seed)
    n = len(lc)
    s = g.choice([-1, 1], lc.shape)
    body, up, dn = (lc - lo) * s, np.where(s > 0, lh - lo, lo - ll), np.where(s > 0, ll - lo, lo - lh)
    gap = np.c_[np.r_[0, lo[1:, 0] - lc[:-1, -1]], lo[:, 1:] - lc[:, :-1]] * g.choice([-1, 1], lc.shape)
    st = (np.cumsum(gap.reshape(-1)) + np.r_[0, np.cumsum(body.reshape(-1))[:-1]]).reshape(n, 390) + 5
    return st, st + body, st + up, st + dn


def main(a):
    later, fake = "--later" in a, a[:1] in (["coin"], ["plant"])
    D = [d for d in lab.load() if d.date < (dt.date(2024, 12, 26) if later else lab.HALF)]
    if later:
        D = D[sum(d.date < lab.HALF for d in D) - 20:]
    P = [np.log(np.array([getattr(d, f)[:390] for d in D], float)) for f in "oclh"]
    lo, lc, ll, lh = P
    v = np.array([d.v[:390] for d in D], float)
    if fake:
        lo, lc, lh, ll = tossed(lo, lc, lh, ll, 77)
    chop = prepare(lo, lc, lh, ll, v)
    if a[:1] == ["plant"]:                                            # after a real 5-minute bounce the next 20 minutes get a push away from the line
        n, push = len(lc), np.zeros(lc.shape)
        B, H, Lw = lc[:, 4::5].reshape(-1), lh.reshape(n, 78, 5).max(2).reshape(-1), ll.reshape(n, 78, 5).min(2).reshape(-1)
        rgb = np.repeat(G["rg"], 78)
        for s, h, b in ((1, H, B), (-1, -Lw, -B)):
            L = draw(h, b, rgb)
            for at in follow(L, L[:, 1], h, b, rgb, LIFE)[0]:
                i, k = at // 78, (at % 78 + 1) * 5
                if at >= 0 and k < 365:
                    push[i, k:k + 20] -= s * .004 * G["rg"][i]
        q = np.cumsum(np.nan_to_num(push).reshape(-1)).reshape(n, 390)
        w = q - np.nan_to_num(push)
        chop = prepare(lo + w, lc + q, lh + np.maximum(w, q), ll + np.minimum(w, q), v)
    with ProcessPoolExecutor(4) as ex:
        J = list(ex.map(job, [(1, 1), (3, 3), (5, 5), (15, 15), (0, 9)]))
    n, sets = len(lc), []
    for z in range(SETS + 1):
        o = {}
        for x in J:
            for k, q in x[z].items():
                o[k] = np.concatenate([o[k], q]) if k in o else q
        sets.append(o)
    real, names = sets[0], sorted(sets[0])
    S = np.array([np.bincount(real[k][:, 0].astype(int), real[k][:, 1], n) for k in names])
    den = np.sqrt((S ** 2).sum(1)) + 1e-9
    r = np.random.default_rng(6)
    line = np.quantile([((S * r.choice([-1, 1], n)).sum(1) / den).max() for _ in range(2000)], .95)
    print("%s%d days %s to %s, %d choppy. %d numbers, luck line t %.2f. bp a trade BEFORE 1 bp cost" % (
        a[0].upper() + " MARKET, no real prices. " if fake else "", n - 20, D[20].date, D[-1].date, chop[20:].sum(), len(names), line))
    print("%-38s %6s %7s %5s %5s | placebo %5s %5s %6s | choppy: %6s %7s" % ("", "trades", "bp", "t", "wins", "bp", "wins", "beaten", "real", "placebo"))
    mean = lambda q: q[:, 1].mean() if len(q) else 0.0
    on = lambda q: q[chop[q[:, 0].astype(int)]]
    for k, s, e in zip(names, S, den):
        q, pl = real[k], [x[k] for x in sets[1:] if k in x]
        m, t, M = mean(q), s.sum() / e, np.array([mean(x) for x in pl])
        beat = 100 * (M < m).mean()
        good = m > 1 and beat >= 95 and len(q) >= 100
        print("%-38s %6d %+7.2f %+5.1f %4.0f%% | %13.2f %4.0f%% %5.0f%% | %14.2f %7.2f%s" % (k, len(q), m, t, 100 * (q[:, 1] > 0).mean(), M.mean(),
              100 * np.mean([(x[:, 1] > 0).mean() for x in pl if len(x)]), beat, mean(on(q)), np.mean([mean(on(x)) for x in pl]),
              "  FOUND" if good and t > line else "  LEAD" if good and t > 2 else "  (below zero past the line)" if t < -line else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
