"""W4 card w4-empty-road: a move made on thin lunch volume comes back when trading returns"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-empty-road"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's idea round 5 (27 Dec 2026). A price pushed by few traders over a thin lunch does not survive the return of normal volume. Rule: at 13:30, if QQQ moved 0.3% or more since 12:15 on less than its 20-session average volume: go against it, stop 0.5% ($100 risk), bank at 1R (lab cap), out at 15:00. "
       "LOOKED all years: the question of the round (who acts 13:00 to 14:00) came from near misses on all older years, not a look at this rule. "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 239
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.road(day)
