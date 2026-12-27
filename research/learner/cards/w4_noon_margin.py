"""W4 card w4-noon-margin: a second falling day after the noon margin run"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-noon-margin"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's idea round 5 (27 Dec 2026). Clearing houses re-mark futures and options positions around noon and can call for cash the same day; after a losing day the spare cash is used up. Rule: at 13:00, if QQQ was 0.8% or more below yesterday's close at noon and yesterday closed down: short, stop 1% ($100 risk), bank at 1R (lab cap), out at 15:54. "
       "LOOKED all years: the question of the round (who acts 13:00 to 14:00) came from near misses on all older years, not a look at this rule. "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 209
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.margin(day)
