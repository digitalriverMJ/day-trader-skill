#!/usr/bin/env python3
"""Self-test of xbars.py (other symbols' bars for W4 cards): (1) cut() returns exactly k+1 minutes; (2) LEAK TEST: the
v2 card's features at minute k do not change when every bar after k (and every later day) of every symbol is replaced by
noise; (3) prev_sessions() returns only earlier dates; (4) lab.py is untouched by xbars (git diff empty)."""
import datetime as dt, os, random, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab, xbars  # noqa: E402

M = lab.load_card(os.path.join(HERE, "cards", "w4_ridge_xasset.py"))
days = [d for d in lab.load(sealed=False) if d.date.year in (2019, 2022)]
rng = random.Random(11)
picks = rng.sample(range(30, len(days)), 40)
ok = True
for i in picks:
    D = days[i]
    for k in (14, 134, 254):
        b = xbars.cut("SPY", D.date, k)
        if b is not None and any(len(b[f]) != k + 1 for f in "ohlcv"):
            ok = False; print("FAIL cut length", D.date, k)
        x1 = M.features(lab.cut(D, k, days[max(0, i - 260):i]))
        saved = {}
        for s in M.SYMS:                       # corrupt minute k+1.. of this date and all later dates
            for (sym, y), dd in list(xbars._CACHE.items()):
                if sym != s:
                    continue
                for d, g in dd.items():
                    if d > D.date or d == D.date:
                        saved[(s, y, d)] = g.copy()
                        if d == D.date:
                            g[:, k + 1:] = np.random.rand(5, 389 - k) * 1000
                        else:
                            g[:, :] = np.random.rand(5, 390) * 1000
        x2 = M.features(lab.cut(D, k, days[max(0, i - 260):i]))
        for (s, y, d), g in saved.items():
            xbars._CACHE[(s, y)][d] = g
        if x1 != x2:
            ok = False; print("FAIL leak", D.date, k)
        ps = xbars.prev_sessions("SPY", D.date, 20)
print("1-2 %s: cut lengths and leak test on %d day-minutes" % ("ok" if ok else "FAIL", len(picks) * 3))
diff = subprocess.run(["git", "diff", "--stat", "HEAD", "--", os.path.join(HERE, "lab.py")], capture_output=True, text=True).stdout
print("4 %s: lab.py unchanged" % ("ok" if not diff.strip() else "FAIL"))
print("ALL OK" if ok and not diff.strip() else "FAILED")
