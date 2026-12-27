"""W4 card w4-smooth-long: the 10:00 day call says LONG, the morning was smooth, and price is up -> buy at 10:00."""
import os as _os
import sys as _sys

import numpy as _np

ID = "w4-smooth-long"
WHY = ("Jose's task (27 Dec, relayed by the desk, backtest only): 'use this prediction with our cards and back test long, "
       "long days with low choppy waves'. Uses the desk's 10:00 day call (research/learner/daycall.py, method f557090, "
       "walk-forward from 2018, weights fitted on earlier years only). Rule fixed before any result: at the 09:59 close, "
       "if (1) the day call is LONG (forecast >= 0), (2) the morning was SMOOTH: |09:59 close - 09:30 open| divided by "
       "the sum of the absolute 1-minute moves 09:30 to 09:59 (first term |09:30 close - 09:30 open|) is above its own "
       "median over the previous 60 sessions, and (3) the 09:59 close is above the 09:30 open, then buy at the 10:00 "
       "open; stop 1% below the signal price ($100 risk); bank at 1R (lab cap); out at the 15:54 flat. Long only. No "
       "trade before 2018 (no call exists). Known against it: desk batches 130/132/140 found no chop reading that "
       "beat shuffled bars, and the call earned only t 0.89 on days the opening card sat out.")
STOP_PCT, K, LOOK = 0.01, 29, 60
MINUTES = list(range(K, 360))
_TAB = {}


def _table():
    """The walk-forward day calls, cached in the notebook (outside git) so the lab's worker processes only read them."""
    if not _TAB:
        import datetime as _dt
        import json as _json
        here = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        _sys.path.insert(0, here)
        import lab
        cache = _os.path.join(lab.OUT, "daycall_calls.json")
        if not _os.path.exists(cache):
            import credibility as C
            import daycall as DC
            rows = DC.clues("QQQ", {m: C.load(m, lab.DATA) for m in C.MK})
            F = DC.calls(rows)[0]
            _json.dump({str(r[1]): float(f) for r, f in zip(rows, F) if f == f}, open(cache, "w"))
        _TAB.update({_dt.date.fromisoformat(d): f for d, f in _json.load(open(cache)).items()})
    return _TAB


def eff(D):
    o, c = D.o, D.c
    path = abs(float(c[0]) - float(o[0])) + float(_np.abs(_np.diff(c[:K + 1].astype(float))).sum())
    return abs(float(c[K]) - float(o[0])) / path if path > 0 else 0.0


def signal(day):
    if day.k != K or len(day.prev) < LOOK:
        return None
    f = _table().get(day.date)
    if f is None or f < 0:
        return None
    if float(day.c[K]) <= float(day.o[0]):
        return None
    if eff(day) <= float(_np.median([eff(p) for p in day.prev[-LOOK:]])):
        return None
    p = float(day.c[K])
    return {"side": 1, "stop": p * (1 - STOP_PCT), "take": None, "hold": None}
