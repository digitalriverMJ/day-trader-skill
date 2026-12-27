"""Desk card desk-jb1-smooth: JB-1's first signal after 10:00 on a smooth morning, both sides, 1% stop. Research only."""
import os as _os
import sys as _sys

import numpy as _np

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import callfam as _F  # noqa: E402

ID = "desk-jb1-smooth"
WHY = ("Jose, 27 Dec 2026: 'back test jb-1 if there arw ideas the cards has to make it stronger ... so it works for shorts aswell "
       "aswell as longs'. One version, committed before its test. Rule: on a smooth morning (w4-smooth-up's definition), take "
       "the FIRST JB-1 signal (research/jb1_bb.py: close outside the 20-close, 2 population SD bands with the middle band moving "
       "that way) on a bar closing at 10:00 or later, long or short by the same mirrored rule; next open; stop 1% from the signal "
       "price instead of JB-1's 0.25% at most; bank at 1R; out 15:54; one trade a day. No day call. HOW IT WAS FOUND: window 4 saw "
       "it as a control in its call family on QQQ 2018 to 2024, so those years are NOT evidence. Tests, marks and order are in "
       "research/learner/jb1_smooth_test.py. G5 will call it a copy of jb1, because it is JB-1's own entry: even a full pass "
       "is evidence for Jose and Major about window 2's card, not a card window 4 may trade under learner-v1.")
MINUTES = list(range(_F.K, 360))
_S = {}


def _smooth(day):
    key = (day.date, float(day.o[0]), float(day.c[0]), float(day.c[_F.K]))
    if key not in _S:
        _S[key] = _F.smooth(day)
    return _S[key]


def signal(day):
    k = day.k
    if k < _F.K or k >= 360 or len(day.prev) < _F.LOOK:
        return None
    s = _F.jb1(day, k)
    if not s or not _smooth(day) or any(_F.jb1(day, i) for i in range(_F.K, k)):
        return None
    return {"side": s, "stop": float(day.c[k]) * (1 - s * _F.STOP), "take": None, "hold": None}
