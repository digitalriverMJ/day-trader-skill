#!/usr/bin/env python3
"""Step 1 for card w4-smooth-up (fixed before any look): run the card unchanged on SPY, IWM and DIA, OLDER YEARS only
(2016-04-01 to 2024-12-25), lab engine and full costs. PASS = at least two of the three make money after costs AND the
average of the three nets is above zero. Also prints QQQ's split by whether w4-open-impulse traded (information)."""
import os, sys, math, datetime as dt
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab, credibility as C  # noqa: E402
CARD = os.path.join(HERE, "cards", "w4_smooth_up.py")


def show(sym, T):
    v = np.array([t["net"] for t in T])
    n = len(v)
    print("%s: %d trades | net $%+.0f (stress $%+.0f) | %+.3f R a trade | t %.2f" % (
        sym, n, v.sum(), sum(t["net2"] for t in T), v.mean() / 100, v.mean() / v.std(ddof=1) * math.sqrt(n)))
    return v.sum()


def main():
    nets = []
    for sym in ("SPY", "IWM", "DIA"):
        days = [d for d in C.load(sym, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM]
        nets.append(show(sym, lab.run(CARD, days)))
    ok = sum(x > 0 for x in nets) >= 2 and np.mean(nets) > 0
    print("STEP 1:", "PASS" if ok else "FAIL", "| average net $%+.0f" % np.mean(nets))


if __name__ == "__main__":
    main()
