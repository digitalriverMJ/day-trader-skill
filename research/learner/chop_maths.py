"""THE MATHS OF CHOP (desk study, Jose 27 Dec 2026: "study choppy days with algorithms, with mathematics, with science ... some type of common angle that
we could use to predict profits and make signals"). Written and committed before any result. A study: no card, no order, no live change.

QUESTION 1, SIGNALS. Ten kinds of maths read QQQ at 10:30, 11:00 ... 15:00 (finished minutes only) and say up or down for the next 30 and 60 minutes.
  M1 variance ratio (random-walk theory): follow the last 30 minutes if today's path has been spreading faster than luck, bet against them if slower
  M2 Ornstein-Uhlenbeck (physics: a spring): bet on the way back to the 90-minute middle, as strongly as the spring measured today is above its usual
  M3 directional change (intrinsic time): zig-zag legs of a quarter of the usual range; how far a leg has run against how far legs have run lately
  M4 ordinal patterns (chaos theory): the order of the last four 15-minute closes, 24 shapes
  M5 path signature (rough path theory): time, price and volume since the open, all products to level 3
  M6 nearest neighbours (dynamical systems): the 100 past hours, and their mirror images, most like this hour
  M7 waves (spectral analysis): the best-fitting cycle of the last two hours, carried forward
  M8 self-exciting jumps (Hawkes, earthquakes): how recent up jumps and down jumps are, at three speeds of forgetting
  M9 coupled markets: QQQ, SPY, IWM, DIA over 5, 15, 30 minutes and since the open
  M10 kernel machine: 300 random waves of all the above together
  M3 to M6 and M8 to M10 learn only from earlier days (refitted every 60 days, first 250 days are for learning). Fixed ridge strength, no tuning.
  Trade: direction of the score, in at the next open, out 30 or 60 minutes later, 1 bp a round trip. "Strong" = |score| in the top fifth of its past.
  40 numbers (10 x 2 holds x all/strong). LUCK LINE: the best of the 40 when each day's results get a coin-tossed sign, 2,000 times, 95% level.
  FOUND = t above the luck line and money after cost. LEAD = strong trades with t over 2 and money after cost at both holds. Only these get one look at
  July 2020 to 25 Dec 2024 (--later M..). The sealed days stay shut.
QUESTION 2, SHAPE. Can nine measures say how straight (|net| / path) the next 60 minutes will be? Rank correlation within the same minute, days shuffled 500
  times, best-of-nine luck line. Positive control: past hour's size of moves against the next hour's (this must work, or the machine is broken).
QUESTION 3, HOW CHOPPY DAYS REACT. Choppy days (net under a third of range, middle crossed 8+ times on 5-minute steps) against the choppy days of 40 coin worlds.
CONTROLS. world=luck: real step sizes, coin-tossed directions (nothing may be found). world=spring: the same with a pull to the day's average on a
  random quarter of the days, half-life 20 minutes (M1, M2 or a learner must find it: shows what this study could have seen).
Days before 1 July 2020: anything built on this is LOOKED = "first half".   usage: chop_maths.py real|luck|spring [--later M2,M5]"""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import credibility as C  # noqa: E402
import lab  # noqa: E402

TS, H, FUNDS = list(range(60, 331, 30)), (30, 60), ("QQQ", "SPY", "IWM", "DIA")
rng = np.random.default_rng(12)


def arrays(later):
    A = {m: {d.date: d for d in C.load(m, lab.DATA) if len(d.c) >= 390 and (d.date < lab.HALF or later and d.date < dt.date(2024, 12, 26))} for m in FUNDS}
    k = sorted(set.intersection(*[set(a) for a in A.values()]))
    f = lambda m, w: np.array([getattr(A[m][d], w)[:390] for d in k], float)
    return k, np.log(f("QQQ", "o")), np.log(f("QQQ", "c")), f("QQQ", "v"), {m: np.log(np.c_[f(m, "o")[:, 0], f(m, "c")]) for m in FUNDS}


def made_up(kind, lo, lc, F):
    r = np.diff(np.c_[lo[:, 0], lc], axis=1) * rng.choice([-1, 1], lc.shape)
    p = np.zeros((len(r), 391))
    k = np.where(rng.random(len(r)) < .25, np.log(2) / 20, 0) if kind == "spring" else np.zeros(len(r))
    s = np.zeros(len(r))
    for t in range(390):
        s += p[:, t]
        p[:, t + 1] = p[:, t] + r[:, t] - k * (p[:, t] - s / (t + 1))
    F = {m: np.c_[np.zeros(len(r)), np.cumsum(np.diff(F[m], axis=1) * rng.choice([-1, 1], r.shape), axis=1)] for m in F}
    F["QQQ"] = p
    return p[:, :390], p[:, 1:], F


def trail(x, w, f=np.nanmean):
    """f of the w days before each day; nothing before 20 days."""
    return np.array([f(x[max(0, i - w):i], axis=0) if i >= 20 else np.full(x.shape[1:], np.nan) for i in range(len(x))])


def legs(lc, d):
    """Zig-zag state at each time in TS: direction, run since the turn was confirmed / d; and each finished run with its minute."""
    n, st, done = len(lc), np.zeros((len(lc), len(TS), 2)), [[] for _ in lc]
    for i in range(n):
        if not np.isfinite(d[i]):
            continue
        x, D, hi, lo, conf = lc[i].tolist(), 0, lc[i, 0], lc[i, 0], 0.0
        for t, p in enumerate(x):
            if t in WHEN:
                st[i, WHEN[t]] = D, (((hi if D > 0 else lo) - conf) * D / d[i] if D else 0)
            hi, lo = max(hi, p), min(lo, p)
            if D >= 0 and p <= hi - d[i]:
                if D:
                    done[i].append((t, (hi - conf) / d[i]))
                D, lo, conf = -1, p, p
            elif D <= 0 and p >= lo + d[i]:
                if D:
                    done[i].append((t, (conf - lo) / d[i]))
                D, hi, conf = 1, p, p
    return st, done


WHEN = {t: j for j, t in enumerate(TS)}


def reads(lo, lc, v, F):
    """All features, days x times x k, scaled by the usual minute (20 days before)."""
    n, T = len(lc), len(TS)
    r = np.diff(np.c_[lo[:, 0], lc], axis=1)
    sd = np.sqrt(trail((r ** 2).mean(1), 20))
    rg = trail(lc.max(1) - lc.min(1), 20)
    st, done = legs(lc, .25 * rg)
    om = trail(np.array([np.mean([z for _, z in q]) if q else np.nan for q in done]), 20)
    S = {k: np.full((n, T), np.nan) for k in ("M1", "M2", "M7")}
    X = {k: [] for k in ("M3", "M4", "M5", "M6", "M8", "M9")}
    Q = {k: np.full((n, T), np.nan) for k in ("variance ratio", "spring", "disorder", "wave", "roughness", "jumps feed jumps", "legs today", "leg run", "straightness")}
    size = np.full((n, T), np.nan)
    cv = np.cumsum(v, 1) / trail(v.sum(1), 20)[:, None]
    ev = np.abs(r) > 2 * sd[:, None]
    from itertools import permutations
    P4, P3 = list(permutations(range(4))), list(permutations(range(3)))
    for j, t in enumerate(TS):
        w = min(t, 120)
        x = r[:, t - w:t]
        cs = np.c_[np.zeros(n), x.cumsum(1)]
        va = {k: (cs[:, k:] - cs[:, :-k]).var(1) for k in (1, 2, 5, 10, 15, 20)}
        vr = va[15] / (15 * va[1])
        mv = (lc[:, t - 1] - lc[:, t - 31]) / sd / 30 ** .5
        S["M1"][:, j] = mv * (vr - trail(vr, 60, np.nanmedian))
        y = lc[:, t - min(t, 90):t]
        m = y.mean(1, keepdims=True)
        kap = -(np.diff(y, axis=1) * (y - m)[:, :-1]).sum(1) / ((y - m)[:, :-1] ** 2).sum(1)
        S["M2"][:, j] = -(y[:, -1] - m[:, 0]) / y.std(1) * (kap - trail(kap, 60, np.nanmedian))
        X["M3"].append(np.c_[st[:, j, 0], st[:, j, 0] * (om - np.nanmean(om[:250])), st[:, j, 0] * st[:, j, 1]])
        b = np.argsort(lc[:, [t - 46, t - 31, t - 16, t - 1]], axis=1)
        X["M4"].append(np.array([[float(tuple(q) == p) for p in P4] for q in b.tolist()]))
        inc = np.stack([np.full((n, t // 5), 5 / 390), r[:, :t].reshape(n, -1, 5).sum(2) / sd[:, None] / 390 ** .5, np.diff(np.c_[np.zeros(n), cv[:, 4:t:5]], axis=1)], 2)
        s1, s2, s3 = np.zeros((n, 3)), np.zeros((n, 3, 3)), np.zeros((n, 3, 3, 3))
        for q in range(inc.shape[1]):
            a = inc[:, q]
            s3 += np.einsum("nij,nk->nijk", s2, a) + np.einsum("ni,nj,nk->nijk", s1, a, a) / 2 + np.einsum("ni,nj,nk->nijk", a, a, a) / 6
            s2 += np.einsum("ni,nj->nij", s1, a) + np.einsum("ni,nj->nij", a, a) / 2
            s1 += a
        X["M5"].append(np.c_[s1, s2.reshape(n, 9), s3.reshape(n, 27)])
        X["M6"].append(r[:, t - 60:t].reshape(n, 12, 5).sum(2) / sd[:, None] / 5 ** .5)
        tm = np.arange(w)
        z = lc[:, t - w:t]
        L = np.c_[np.ones(w), tm]
        z = z - (L @ np.linalg.lstsq(L, z.T, rcond=None)[0]).T
        best, sc = np.zeros(n), {h: np.zeros(n) for h in H}
        for per in np.geomspace(20, w, 12):
            f = lambda u: np.c_[np.sin(2 * np.pi * u / per), np.cos(2 * np.pi * u / per)]
            co = np.linalg.lstsq(f(tm), z.T, rcond=None)[0]
            r2 = 1 - ((z.T - f(tm) @ co) ** 2).sum(0) / (z ** 2).sum(1)
            up = r2 > best
            best[up] = r2[up]
            for h in H:
                sc[h][up] = ((f(np.array([w - 1 + h])) - f(np.array([w - 1]))) @ co)[0][up]
        S["M7"][:, j] = sc[30] / sd * best
        g = []
        for dec in (5, 15, 45):
            e = np.exp(-np.arange(t, 0, -1) / dec)
            g += [(ev[:, :t] * (r[:, :t] > 0)) @ e, (ev[:, :t] * (r[:, :t] < 0)) @ e]
        g = np.array(g).T
        X["M8"].append(np.c_[g, g[:, ::2] - g[:, 1::2]])
        X["M9"].append(np.concatenate([np.array([(F[m][:, t] - F[m][:, t - k]) / sd / k ** .5 for k in (5, 15, 30, t)]).T for m in FUNDS], 1))
        a = np.abs(x) - np.abs(x).mean(1, keepdims=True)
        o = np.argsort(np.stack([x[:, -60:-2], x[:, -59:-1], x[:, -58:]], 2), axis=2) @ np.array([9, 3, 1])
        pr = np.array([(o == np.dot(p, [9, 3, 1])).mean(1) for p in P3])
        ks = np.array([1, 2, 5, 10, 20])
        lk = np.log(ks) - np.log(ks).mean()
        for k, q in (("variance ratio", vr), ("spring", -kap), ("disorder", (pr * np.log(pr + 1e-12)).sum(0)), ("wave", best), ("roughness", lk @ np.log([va[i] for i in ks])),
                     ("jumps feed jumps", (a[:, 1:] * a[:, :-1]).sum(1) / (a ** 2).sum(1)), ("legs today", -np.array([sum(u < t for u, _ in q) for q in done], float)), ("leg run", om),
                     ("straightness", np.abs(x[:, -60:].sum(1)) / np.abs(x[:, -60:]).sum(1))):
            Q[k][:, j] = q
        size[:, j] = np.abs(x[:, -60:]).sum(1) / sd
    X = {k: np.stack(q, 1) for k, q in X.items()}
    X["M10"] = np.concatenate([X["M3"], X["M5"], X["M6"], X["M8"], X["M9"], np.stack([S[k] for k in S], 2)], 2)
    return r, sd, S, X, Q, size, done


def learn(X, Y, kind):
    """Walk forward: each 60-day block is told by a ridge (or neighbours) fitted on all earlier days."""
    n, T, k = X.shape
    out, W = np.full((n, T), np.nan), None
    if kind == "M10":
        W, ph = np.random.default_rng(1).normal(size=(k, 300)) / k ** .5, np.random.default_rng(2).uniform(0, 6.283, 300)
    for a in range(250, n, 60):
        tr, te = X[20:a - 1].reshape(-1, k), X[a:a + 60].reshape(-1, k)
        y = np.clip(Y[20:a - 1].reshape(-1), -5, 5)
        ok = np.isfinite(tr).all(1) & np.isfinite(y)
        tr, y, te = tr[ok], y[ok], np.nan_to_num(te)
        if kind == "M6":
            B, yy = np.r_[tr, -tr].astype(np.float32), np.r_[y, -y]
            D = (te.astype(np.float32) ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * te.astype(np.float32) @ B.T
            p = yy[np.argpartition(D, 100, axis=1)[:, :100]].mean(1)
        else:
            m, s = tr.mean(0), tr.std(0) + 1e-9
            tr, te = np.clip((tr - m) / s, -5, 5), np.clip((te - m) / s, -5, 5)
            if W is not None:
                tr, te = np.cos(tr @ W + ph) * 2 ** .5, np.cos(te @ W + ph) * 2 ** .5
            lam = len(y) * (1.0 if kind in ("M5", "M10") else .1)
            p = te @ np.linalg.solve(tr.T @ tr + lam * np.eye(tr.shape[1]), tr.T @ (y - y.mean()))
        out[a:a + 60] = p.reshape(-1, T)
    return out


def signals(lo, sd, S, X, first, only=None):
    names, G = [], []
    for h in H:
        y = np.array([lo[:, min(t + h, 389)] - lo[:, t] for t in TS]).T
        Y = y / sd[:, None] / h ** .5
        for k in ["M%d" % i for i in range(1, 11)]:
            if only and k not in only:
                continue
            s = S[k] if k in S else learn(X[k], Y, k)
            cut = np.array([np.nanquantile(np.abs(s[max(0, i - 250):i]), .8) if i >= 60 and np.isfinite(s[max(0, i - 250):i]).sum() > 200 else np.nan for i in range(len(s))])
            use = np.isfinite(s) & (np.arange(len(s)) >= max(first, 250))[:, None]
            for w, m in (("all", use), ("strong", use & (np.abs(s) > cut[:, None]))):
                g = np.where(m, np.sign(np.nan_to_num(s)) * y * 1e4, 0)
                names.append((k, h, w, int(m.sum()), g.sum() / max(1, m.sum())))
                G.append(g.sum(1))
    G = np.array(G)
    den = np.sqrt((G ** 2).sum(1)) + 1e-12
    t = G.sum(1) / den
    line = np.quantile([((G * rng.choice([-1, 1], G.shape[1])).sum(1) / den).max() for _ in range(2000)], .95)
    return names, t, line


def main():
    kind, only = sys.argv[1], sys.argv[3].split(",") if "--later" in sys.argv else None
    k, lo, lc, v, F = arrays(bool(only))
    if kind != "real":
        lo, lc, F = made_up(kind, lo, lc, F)
    first = sum(d < lab.HALF for d in k) if only else 0
    r, sd, S, X, Q, size, done = reads(lo, lc, v, F)
    print("WORLD %s, %d days %s to %s" % (kind, len(k), k[first], k[-1]))
    names, t, line = signals(lo, sd, S, X, first, only)
    print("1. SIGNALS, bp a trade before 1 bp cost (t by day). Luck line for the best of %d: t %.2f" % (len(t), line))
    for q in sorted({a[0] for a in names}, key=lambda a: int(a[1:])):
        print("   %-4s" % q + "  ".join("%d min %-6s %+6.2f (%+.1f, n %d)%s" % (a[1], a[2], a[4], z, a[3], " FOUND" if z > line and a[4] > 1 else "") for a, z in zip(names, t) if a[0] == q))
    if only:
        return
    nx = lambda f: np.array([f(r[:, a:a + 60]) for a in TS]).T
    str_, big = nx(lambda x: np.abs(x.sum(1)) / np.abs(x).sum(1)), nx(lambda x: np.abs(x).sum(1)) / sd[:, None]
    rk = lambda a: (lambda z: (z - z.mean(0)) / z.std(0))(np.argsort(np.argsort(a[60:], 0), 0).astype(float))
    ys, yb, pm = rk(str_), rk(big), [rng.permutation(len(k) - 60) for _ in range(500)]
    N = {a: rk(q) for a, q in Q.items()}
    lk = np.array([[(N[a] * ys[p]).mean() for a in N] for p in pm])
    print("2. SHAPE of the next hour (rank correlation; luck line for the best of nine %.3f)" % np.quantile(np.abs(lk).max(1), .95))
    print("   " + "  ".join("%s %+.3f" % (a, (N[a] * ys).mean()) for a in N))
    print("   positive control, size of moves: %+.3f" % (rk(size) * yb).mean())
    if kind == "real":
        react(r, v, lc, lo)


def react(r, v, lc, lo):
    f = r[:, 5:380].reshape(len(r), -1, 5).sum(2)
    us = trail((r ** 2).mean(1), 20) ** .5

    def facts(f):
        x = np.c_[np.zeros(len(f)), f.cumsum(1)]
        hi, lw = x.max(1), x.min(1)
        g, s = hi - lw, np.where(x >= ((hi + lw) / 2)[:, None], 1, -1)
        ch = (np.abs(x[:, -1]) / g < 1 / 3) & ((np.diff(s, axis=1) != 0).sum(1) >= 8)
        a, b = np.minimum(x.argmax(1), x.argmin(1)), np.maximum(x.argmax(1), x.argmin(1))
        half = (np.maximum.accumulate(x, 1) - np.minimum.accumulate(x, 1))[:, 24] / g
        late, dv = f[:, -12:].sum(1), x[:, -13] - (hi + lw) / 2
        e = lambda q: q[ch].mean()
        return ch, [ch.mean(), e(a) * 5, e(b) * 5, e(half), e(np.abs(late) / g), -np.corrcoef(dv[ch], late[ch])[0, 1], e(np.sqrt((f ** 2).sum(1)) / us) / 75 ** .5 / 5 ** .5]
    ch, R = facts(f)
    L = np.array([facts(f * rng.choice([-1, 1], f.shape))[1] for _ in range(40)])
    print("3. HOW CHOPPY DAYS REACT, %d real ones against the choppy days of 40 coin worlds" % ch.sum())
    for a, q, l in zip(("share of days", "first extreme, minutes after 09:35", "second extreme", "share of the range made by 11:35", "last hour's move / range", "last hour goes back to the middle (corr)",
                        "size of steps against usual"), R, L.T):
        print("   %-44s real %.3f  coin %.3f  z %+.1f" % (a, q, l.mean(), (q - l.mean()) / l.std()))
    nr = np.abs(lc[1:, -1] - lo[1:, 0]) / (lc[1:].max(1) - lc[1:].min(1))
    sz, vol, gap = (lc[1:].max(1) - lc[1:].min(1)) / us[1:] / 390 ** .5, v.sum(1) / trail(v.sum(1), 20), np.abs(lo[1:, 0] - lc[:-1, -1]) / us[1:] / 390 ** .5
    c, ok = ch[:-1], np.arange(len(ch) - 1) >= 20
    for a, q in (("next day: net / range", nr), ("next day: range against usual", sz), ("next morning's gap against usual", gap), ("same day: volume against usual", vol[:-1])):
        x, y = q[ok & c], q[ok & ~c]
        print("   %-44s after/on choppy %.3f  other %.3f  t %+.1f" % (a, x.mean(), y.mean(), (x.mean() - y.mean()) / (x.var() / len(x) + y.var() / len(y)) ** .5))


if __name__ == "__main__":
    main()
