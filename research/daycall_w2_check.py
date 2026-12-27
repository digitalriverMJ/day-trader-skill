#!/usr/bin/env python3
"""After the result of daycall_w2.py: where does the gain come from? Exploration, no pass mark, nothing here can pass a rule."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "learner")]
import credibility as C  # noqa: E402
import daycall as Q  # noqa: E402
import daycall_w2 as W  # noqa: E402

days = {m: C.load(m, os.environ["LEARNER_DATA"]) for m in C.MK}
rows = Q.clues("QQQ", days)
F = Q.calls(rows)[0]
call = {str(r[1]): (1 if f >= 0 else -1) for r, f in zip(rows, F) if not np.isnan(f)}
S0 = {}
for d in days["QQQ"]:
    c = np.concatenate([[d.o[0]], d.c[:30]])
    S0[str(d.date)] = abs(c[-1] - c[0]) / max(1e-9, abs(np.diff(c)).sum())
ds = list(S0)
sm = {d: S0[d] > np.median([S0[x] for x in ds[i - 60:i]]) for i, d in enumerate(ds) if i >= 60}
up = {str(d.date): 1 if d.c[29] >= d.o[0] else -1 for d in days["QQQ"]}
for name in ("P100_1", "PNONE_1"):
    T = [r for r in W.load_trades(name, call) if r[1] >= W.LAST_BEFORE]
    D, M, S, V, L = (np.array([r[k] for r in T]) for k in range(5))
    a, s, u = np.array([call[d] for d in D]) != S, np.array([sm[d] for d in D]), np.array([up[d] for d in D]) == S
    print(name, "| first entry minutes:", min(M), "| before 10:30: %d" % (M < 630).sum())
    for g, q in (("JB-1", L == "JB-1"), ("the other ten lines", L != "JB-1")):
        print("  %-20s as it is $%+.0f | refused by the call: %5d trades $%+.0f (t %.2f) | kept $%+.0f" % (
            g, V[q].sum(), (q & a).sum(), V[q & a].sum(), W.t_day(V[q & a], D[q & a]), V[q & ~a].sum()))
        print("  %-20s refused by period: %s" % ("", ", ".join("%s $%+.0f" % (n, V[q & a & (D >= x) & (D < y)].sum())
              for n, x, y in (("2018-20", "2018", "2021"), ("2021-24", "2021", "2025"), ("2025-26", "2025", "2027")))))
        for n, z in (("smooth morning, with the 10:00 move", s & u), ("smooth, against it", s & ~u), ("choppy, with", ~s & u), ("choppy, against", ~s & ~u)):
            print("      %-36s %5d trades $%+.0f, $%+.2f each, t %.2f" % (n, (q & z).sum(), V[q & z].sum(), V[q & z].mean(), W.t_day(V[q & z], D[q & z])))
