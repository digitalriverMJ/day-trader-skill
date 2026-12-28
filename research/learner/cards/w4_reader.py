"""W4 line w4-reader: reads the state of the market every five minutes and trades the one-share trade written for it (reader_plan.md). Untested menu."""
import os as _os
import sys as _sys

import numpy as _np

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))

ID = "w4-reader"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Jose, 28 Dec 2026: window 4 must read the market by itself and use the trade that fits. States and menu fixed in reader_plan.md before any look; round numbers, nothing fitted; the parts are relatives of closed ideas (breakouts, range fades, following a move). LOOKED all years: written knowing those results. For one share only.")
SIDE = {"BREAKOUT UP": 1, "BREAKOUT DOWN": -1, "CLIMBING": 1, "FALLING": -1, "QUIET TOP": -1, "QUIET BOTTOM": 1}
FIRST, LAST, MOST = 59, 354, 10                         # 10:30 to 15:25, decided at the close of every fifth minute
MINUTES = list(range(FIRST, LAST + 1, 5))
_U = {}


def _usual(day):
    """For every minute: the average range so far, 30-minute move and 5-minute move of the last 20 days, and a quarter of the average day's range."""
    key = day.date, day.prev[-1].date
    if key not in _U:
        P = day.prev[-20:]
        rg = _np.mean([(_np.maximum.accumulate(d.h) - _np.minimum.accumulate(d.l)) / d.o[0] for d in P], axis=0)
        mv = lambda n: _np.concatenate([_np.full(n, _np.nan), _np.mean([_np.abs(d.c[n:] / d.c[:-n] - 1) for d in P], axis=0)])
        if len(_U) > 50:
            _U.clear()
        _U[key] = rg, mv(30), mv(5), max(.003, float(rg[-1]) / 4)
    return _U[key]


def state(day, k=None):
    k = day.k if k is None else k
    rg, m30, m5, _ = _usual(day)
    c, h, l = day.c, day.h, day.l
    for j in (k, k - 5, k - 10):
        if abs(c[j] / c[j - 5] - 1) >= 4 * m5[j]:
            return "SHOCK"
    hi, lo = float(h[:k + 1].max()), float(l[:k + 1].min())
    if h[k - 4:k + 1].max() > h[:k - 4].max() and h[k - 64:k - 4].max() < h[:k - 64].max() if k >= 69 else False:
        return "BREAKOUT UP"
    if l[k - 4:k + 1].min() < l[:k - 4].min() and l[k - 64:k - 4].min() > l[:k - 64].min() if k >= 69 else False:
        return "BREAKOUT DOWN"
    m, r = float(c[k] / c[k - 30] - 1), (hi - lo) / float(day.o[0]) / float(rg[k])
    if abs(m) >= 1.5 * m30[k]:
        return "CLIMBING" if m > 0 else "FALLING"
    x = (float(c[k]) - lo) / (hi - lo) if hi > lo else .5
    if r < .7:
        return "QUIET TOP" if x >= .8 else "QUIET BOTTOM" if x <= .2 else "QUIET MIDDLE"
    return "CHOPPY" if r >= 1 and abs(m) < .5 * m30[k] else "NO CLEAR STATE"


def starts(day):
    """(minute, state) each time a traded state began today, up to now."""
    out, was = [], None
    for k in range(FIRST, day.k + 1, 5):
        s = state(day, k)
        if s != was and s in SIDE:
            out.append((k, s))
        was = s
    return out


def signal(day):
    if day.k not in MINUTES or len(day.prev) < 20:
        return None
    S = starts(day)
    if not S or S[-1][0] != day.k or len(S) > MOST:
        return None
    side, p = SIDE[S[-1][1]], float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * _usual(day)[3]), "take": None, "hold": 45, "state": S[-1][1]}
