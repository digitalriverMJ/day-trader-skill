"""Rules of idea round 9 (27 Dec 2026), fixed before any look. Decided when the 10:00 half hour has closed; volumes of the 13 big stocks from
morning30.py. `day` holds closed bars only."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morning30 as M  # noqa: E402

LOOK = 60


def fell(day):
    """Median move of the 13 stocks, 09:30 to 10:00."""
    r = [M.first(day, s) for s in M.BIG]
    return None if None in r else float(np.median([x[1] / x[0] - 1 for x in r]))


def share(day, d=None):
    """QQQ's dollar volume 09:30-09:59 divided by that of the 13 stocks: who trades, the fund or its parts."""
    q, r = M.first(day, "QQQ", d), [M.first(day, s, d) for s in M.BIG]
    return None if q is None or None in r else q[3] / sum(x[3] for x in r)


def uneven(day):
    """(standard deviation of the 13 log multiples, median multiple): each stock's 09:30-09:59 shares over its own average of 20 sessions; for each
    of the last LOOK sessions and, last, for today."""
    ds = [d.date for d in day.prev[-(LOOK + 20):]] + [day.date]
    V = [[M.first(day, s, d) for d in ds] for s in M.BIG]
    if any(None in v for v in V):
        return None
    V = np.array([[x[2] for x in v] for v in V], float)
    X = np.array([V[:, i] / V[:, i - 20:i].mean(1) for i in range(20, V.shape[1])])
    return np.log(X).std(1), np.median(X, axis=1)


def _go(day, side, stop):
    p = float(day.c[29])
    return {"side": side, "stop": p * (1 - side * stop), "take": None, "hold": None}


def tourists(day):
    """10:00. QQQ's share of trading in the top fifth of its last 60 sessions and the median big stock down: buy until 15:54, stop 0.75%."""
    if day.k != 29 or len(day.prev) < LOOK:
        return None
    m, t, P = fell(day), share(day), [share(day, d.date) for d in day.prev[-LOOK:]]
    if m is None or t is None or None in P:
        return None
    return _go(day, 1, .0075) if m < 0 and t >= np.quantile(P, .8) else None


def conductor(day):
    """10:00. The 13 stocks are busier than usual by nearly the same multiple (spread in the lowest third of 60 sessions, median above 1) and the
    median one is down: sell until 15:54, stop 1%."""
    if day.k != 29 or len(day.prev) < LOOK + 20:
        return None
    m, u = fell(day), uneven(day)
    if m is None or u is None:
        return None
    return _go(day, -1, .01) if m < 0 and u[1][-1] > 1 and u[0][-1] <= np.quantile(u[0][:-1], 1 / 3) else None
