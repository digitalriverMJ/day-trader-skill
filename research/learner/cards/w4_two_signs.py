"""W4 card w4-two-signs: tech down while old-economy stocks are up (or the reverse), go QQQ's way"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-two-signs"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's idea round 4 (27 Dec 2026). Stock funds that stay fully invested sell tech to pay for old-economy stocks, or the reverse, and work both legs until the close. Rule: at 11:00 QQQ is 0.3% or more from yesterday's close while DIA is on the other side of its own: go QQQ's way, stop 1% ($100 risk), bank at 1R (lab cap), out at 15:54. LOOKED all years: the desk's batch B36 followed QQQ's divergence from SPY, IWM and DIA (near misses). "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 the gain is not from one side only.")
DECIDE = 89
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.two_signs(day)
