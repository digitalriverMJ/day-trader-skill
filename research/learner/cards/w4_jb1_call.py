"""W4 card w4-jb1-call: JB-1's Bollinger break, evolved: first break after 10:00 that agrees with the 10:00 day call, smooth mornings only."""
import datetime as _dt
import json as _json
import os as _os
import sys as _sys

import numpy as _np

ID = "w4-jb1-call"
WHY = ("Jose (27 Dec, via the desk): 'move this evolved idea to 4': JB-1 (window 2, research/jb1_bb.py) with the desk's "
       "10:00 day call (daycall.py, walk-forward from 2018). The desk saw JB-1 do better WITH the call and on smooth "
       "mornings (found by looking, so not evidence). Rule fixed before any look: JB-1's signal on QQQ 1-minute closes: "
       "Bollinger bands of the last 20 closes of today's session, 2 population standard deviations; LONG when a closed bar "
       "closes above the upper band and the middle band is above the previous bar's middle band; SHORT the mirror. "
       "Only on SMOOTH mornings (|09:59 close - 09:30 open| / sum of absolute 1-minute moves 09:30-09:59, above its "
       "60-session median, the w4-smooth-up definition), take only the FIRST signal decided on a bar that closed at 10:01 "
       "or later that goes the same way as the 10:00 call (forecast >= 0 is LONG); enter at the next open; stop = "
       "JB-1's: the middle band -/+ $0.10, never more than 0.25% from the signal price; bank at 1R (lab cap, $100 "
       "risk); out at the 15:54 flat; no entry decided after 15:29; one trade a day. Longs and shorts. No JB-1 v4-v8 "
       "gates (trend gate, flip, caps). Likely flagged by G5 as a copy of jb1 by design; reported as it comes out.")
K, LOOK, N, OFF, CAP = 29, 60, 20, 0.10, 0.0025
MINUTES = list(range(K + 1, 360))
_TAB = {}


def _table():
    if not _TAB:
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


def jb(c, i):
    """JB-1 signal on closed bar i: +1, -1 or 0, and the middle band."""
    w, v = c[i - N + 1:i + 1].astype(float), c[i - N:i].astype(float)
    m, s, mp = w.mean(), w.std(), v.mean()
    if c[i] > m + 2 * s and m > mp:
        return 1, m
    if c[i] < m - 2 * s and m < mp:
        return -1, m
    return 0, m


def signal(day):
    k = day.k
    if k <= K or k >= 360 or len(day.prev) < LOOK:
        return None
    f = _table().get(day.date)
    if f is None:
        return None
    side = 1 if f >= 0 else -1
    if eff(day) <= float(_np.median([eff(p) for p in day.prev[-LOOK:]])):
        return None
    c = day.c
    for i in range(K + 1, k):                      # an earlier agreeing signal already used the day's one trade
        if jb(c, i)[0] == side:
            return None
    s, m = jb(c, k)
    if s != side:
        return None
    p = float(c[k])
    stop = m - side * OFF
    if side * (p - stop) > CAP * p:
        stop = p * (1 - side * CAP)
    return {"side": side, "stop": stop, "take": None, "hold": None}
