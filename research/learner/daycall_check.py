#!/usr/bin/env python3
"""Trying to break the day call (daycall.py, unchanged). Checks fixed before running, none of them changes the rule:
  K1 no peeking: with every bar after 09:59 of the called day replaced by nonsense, all nine clues stay identical.
  K2 luck: 2,000 runs with the call's LONG/SHORT order shuffled inside each year; the real total must beat 95%.
  K3 cost: 2 cents a share a side still above $0.          K4 not a copy: the lab's copy check against all desk cards.
  K5 something new: days when w4-open-impulse did NOT trade must also be above $0 (else it is only that card again).
  K6 other markets: same method on IWM and DIA, share right (shown).   K7 by year, by side, worst losing stretch (shown).
  K8 clue left out one at a time: the total must stay above $0 without each one (else it is one clue in disguise)."""
import copy
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import credibility as C  # noqa: E402
import daycall as Q  # noqa: E402
import lab  # noqa: E402


def T(D, s):
    p = float(D.c[Q.K])
    t = lab.fill(D, Q.K + 1, {"side": int(s), "stop": p * (1 - s * 0.01), "take": None, "hold": None})
    return t


def main():
    days = {m: C.load(m, lab.DATA) for m in C.MK}
    rows = Q.clues("QQQ", days)
    F, P, G, w = Q.calls(rows)
    ok, rng = True, np.random.default_rng(5)
    for n in rng.choice(np.arange(200, len(rows)), 60, replace=False):              # K1
        i, d = rows[n][0], rows[n][1]
        X = {}
        for m in C.MK:
            X[m] = [x for x in days[m] if x.date <= d][-25:]
            if X[m][-1].date == d:
                z = copy.copy(X[m][-1])
                for f in "ohlcv":
                    a = getattr(z, f).copy()
                    a[Q.K + 1:] = rng.uniform(1, 9999, len(a) - Q.K - 1)
                    setattr(z, f, a)
                X[m][-1] = z
        r = Q.clues("QQQ", X)[-1]
        ok &= r[1] == d and np.allclose(r[2], rows[n][2], atol=1e-12)
    print("K1 no peeking on 60 random days:", "ok" if ok else "FAIL")
    z = ~np.isnan(F)
    D = [days["QQQ"][r[0]] for r, k in zip(rows, z) if k]
    s, yr = np.where(F[z] >= 0, 1, -1), np.array([d.date.year for d in D])
    L, S = [T(d, 1) for d in D], [T(d, -1) for d in D]
    nl, ns = (np.array([t["net"] if t else 0.0 for t in v]) for v in (L, S))
    net = np.where(s > 0, nl, ns)
    R = []
    for _ in range(2000):
        q = s.copy()
        for y in np.unique(yr):
            q[yr == y] = rng.permutation(q[yr == y])
        R.append(np.where(q > 0, nl, ns).sum())
    b = np.mean(np.array(R) < net.sum())
    print("K2 real $%+.0f beats %.1f%% of shuffled calls (their average $%+.0f): %s" % (net.sum(), 100 * b, np.mean(R), "ok" if b >= 0.95 else "FAIL"))
    tr = [t for t in (a if x > 0 else c for x, a, c in zip(s, L, S)) if t]
    st = sum(t["net2"] for t in tr)
    print("K3 at 2 cents a side $%+.0f: %s" % (st, "ok" if st > 0 else "FAIL"))
    O = lab.overlap(tr)
    cp = [k for k, v in O.items() if lab.is_copy(v)]
    print("K4 copy of: %s | nearest: %s" % (cp or "none", ", ".join("%s %.0f%% (chance %.0f%%)" % (k, 100 * v[0], 100 * v[1])
                                            for k, v in sorted(O.items(), key=lambda a: -a[1][0])[:4])))
    I = {t["date"]: t["side"] for t in C.trades("w4-open-impulse", days["QQQ"])}
    im = np.array([I.get(str(d.date), 0) for d in D])
    for a, q in (("impulse card did not trade", im == 0), ("same way as the impulse card", im == s), ("against the impulse card", (im != 0) & (im != s))):
        print("K5 %-28s %4d days $%+.0f, t %.2f" % (a, q.sum(), net[q].sum(), C.one_sided(net[q])[0] / net[q].std(ddof=1) * q.sum() ** 0.5))
    for m in ("IWM", "DIA"):
        r = Q.clues(m, days)
        f = Q.calls(r)[0]
        k = ~np.isnan(f)
        y = np.array([v[3] for v in r])[k]
        print("K6 %s right %.1f%% of %d days" % (m, 100 * np.mean(f[k] * y > 0), k.sum()))
    print("K7 by year:", ", ".join("%d $%+.0f" % (y, net[yr == y].sum()) for y in np.unique(yr)), "| long $%+.0f short $%+.0f | worst stretch $%.0f | won %.0f%%" % (
        net[s > 0].sum(), net[s < 0].sum(), lab.drawdown(net), 100 * np.mean(net > 0)))
    out = []
    for c in range(9):
        rr = [(a, d, [0.0 if n == c else v for n, v in enumerate(x)], y) for a, d, x, y in rows]
        f = Q.calls(rr)[0][z]
        out.append((Q.NAMES[c], np.where(f >= 0, nl, ns).sum()))
    print("K8 without each clue:", ", ".join("%s $%+.0f" % v for v in out), "->", "ok" if min(v[1] for v in out) > 0 else "FAIL")


if __name__ == "__main__":
    main()
