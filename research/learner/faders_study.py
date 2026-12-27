#!/usr/bin/env python3
"""TRAPPED FADERS, chart-size look (Jose, 27 Dec: every candle idea on 1, 3, 5 and 15 minutes). Days before 1 July 2020 only; written before any result.
Range = high and low 12:00-13:59. From 14:00 to 15:20 a candle CLOSES at least 0.05% beyond one side; later candles close back inside for 5 minutes or more
(1 min: 5 candles, 3 min: 2, 5 and 15 min: 1). If the last candle closed by 15:30 is beyond that side again, go that way at 15:30, stop 0.3%, capped at 1R, out 15:54.
CONTROLS: CLEAN = beyond the side at 15:30 after a breakout that never failed; EARLIER = the same pattern one hour earlier (range 11:00-12:59, in 14:30, out 14:54).
GO to a card only if one size has 75 trades or more here (about 160 on all older years), earns more a trade than both controls, and has t 1.5 or more."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ideas3_study as S  # noqa: E402
import lab  # noqa: E402

NEED = {1: 5, 3: 2, 5: 1, 15: 1}


def find(D, n, sh):
    """-> (side, 'FAILED' or 'CLEAN') at 15:30 minus sh minutes, or None."""
    a, b, e, x = 150 - sh, 270 - sh, 350 - sh, 360 - sh
    ends = np.arange(b + n - 1, x, n)
    for s, L in ((1, float(D.h[a:b].max())), (-1, float(D.l[a:b].min()))):
        out = failed = False
        run = 0
        for k in ends:
            c = float(D.c[k])
            if not out:
                out = k < e and s * (c / L - 1) >= .0005
            elif k < e:
                run = run + 1 if s * (c - L) < 0 else 0
                failed |= run >= NEED[n]
        if out and s * (float(D.c[ends[-1]]) - L) > 0:
            return s, "FAILED" if failed else "CLEAN"
    return None


def main():
    Q = [d for d in lab.load() if d.date < lab.HALF]
    for n in (1, 3, 5, 15):
        T = {}
        for D in Q:
            for sh in (0, 60):
                f = find(D, n, sh)
                if f:
                    k = 360 - sh
                    p = float(D.c[k - 1])
                    t = lab.fill(D, k, {"side": f[0], "stop": p * (1 - f[0] * .003), "take": None, "hold": 24})
                    if t:
                        T.setdefault((f[1], sh), []).append(t)
        g = lambda k: T.get(k, [])
        c, m = g(("FAILED", 0)), lambda X: np.mean([t["net"] for t in X]) if X else 0.0
        v = np.array([t["net"] for t in c])
        t = v.mean() / v.std(ddof=1) * len(v) ** .5
        go = len(c) >= 75 and m(c) > m(g(("CLEAN", 0))) and m(c) > m(g(("FAILED", 60))) and t >= 1.5
        print("%2d-minute" % n, "FAILED", S.st(c), "\n          CLEAN  ", S.st(g(("CLEAN", 0))), "\n          EARLIER", S.st(g(("FAILED", 60))), "->", "GO" if go else "no")


if __name__ == "__main__":
    main()
