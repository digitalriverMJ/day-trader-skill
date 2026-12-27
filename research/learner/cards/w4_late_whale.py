"""W4 card w4-late-whale: a big order that arrived at noon is worked until the close"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-late-whale"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's idea round 5 (27 Dec 2026). A large order that reaches the desk around noon must be done by the close; it shows as heavy lunch volume after a normal morning. Rule: at 13:05 QQQ's volume 12:00 to 13:00 is 1.3 times its 20-session average or more and 09:30 to 12:00 is at or below its own: go with the 12:00 to 13:00 move, stop 0.8% ($100 risk), bank at 1R (lab cap), out at 15:54. "
       "LOOKED all years: the question of the round (who acts 13:00 to 14:00) came from near misses on all older years, not a look at this rule. "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 214
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.whale(day)
