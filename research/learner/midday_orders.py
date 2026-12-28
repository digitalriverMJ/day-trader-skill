#!/usr/bin/env python3
"""Orders-only check for D1 (w4 round 13), 2018 only; no price after 13:15 and no profit is read. On days QQQ is down from its open by the usual distance or more
at 13:15: is small traders' lean in TQQQ 13:15-13:44 lower when their lean had TURNED by midday than when it had not? The bar, set before the look (critic): the
turned days must lean at least 0.03 lower, and lower in at least 90 of 100 resamples. Else D1 is dropped without a price test."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ideas13 as I  # noqa: E402
import lab  # noqa: E402

D = [d for y in (2017, 2018) for d in lab.load_year(y)]
for name, sym, side in (("D1 TQQQ, QQQ down", "TQQQ", -1), ("the mirror, SQQQ, QQQ up (told only)", "SQQQ", 1)):
    A, B, before = [], [], [[], []]
    for i, d in enumerate(D):
        if d.date.year != 2018 or i < 60:
            continue
        c = lab.cut(d, 225, D[i - 60:i])
        a, b = I.turned(c, sym, side), I.turned(c, sym, side, False)
        x = I.lean(d.date, sym + "@1315+30")
        if x is not None and (a or b):
            (A if a else B).append(x)
            before[0 if a else 1].append(I.lean(d.date, sym + I.NOON))
    if min(len(A), len(B)) < 5:
        print(name, "| too few:", len(A), len(B))
        continue
    r = np.random.default_rng(7)
    s = np.array([r.choice(A, len(A)).mean() - r.choice(B, len(B)).mean() for _ in range(4000)])
    print("%s | turned %d days, not turned %d | lean 12:30-12:59 %+.3f against %+.3f | lean 13:15-13:44 %+.3f against %+.3f: %+.3f, lower in %.0f%% of resamples" % (
        name, len(A), len(B), np.mean(before[0]), np.mean(before[1]), np.mean(A), np.mean(B), np.mean(A) - np.mean(B), 100 * (s < 0).mean()))
