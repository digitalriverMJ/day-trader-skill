#!/usr/bin/env python3
"""The market reader's trades before July 2020, state by state, before and after costs; the rival is ALWAYS BUYING at the same minutes. After its basics; a look, no try."""
import collections
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

P = os.path.join(lab.HERE, "cards", "w4_reader.py")
D = [d for d in lab.load() if d.date < lab.HALF]
M, T = lab.load_card(P), lab.run(P, D)
at = {d.date.isoformat(): i for i, d in enumerate(D)}
S = collections.defaultdict(list)
for t in T:
    i = at[t["date"]]
    k = t["k"] - 1
    st = M.state(lab.cut(D[i], k, D[max(0, i - 260):i]))
    dist = abs(t["px"] - t["stop"])
    b = lab.fill(D[i], t["k"], {"side": 1, "stop": t["px"] - dist, "take": None, "hold": 45})
    for key in (st, "ALL"):
        S[key].append((t["gross"] / 100, t["net"] / 100, b["gross"] / 100 if b else 0.))
for k, v in sorted(S.items(), key=lambda x: -len(x[1])):
    g, n, b = map(np.array, zip(*v))
    print("%-14s %5d trades | before costs %+.3f R (error %.3f) | after %+.3f | wins %.0f%% | always buy, before costs %+.3f" % (k, len(v), g.mean(), g.std() / len(g) ** .5, n.mean(), 100 * (n > 0).mean(), b.mean()))
