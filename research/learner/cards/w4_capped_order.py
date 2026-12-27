"""W4 card w4-capped-order: big orders held back by a thin day catch up after 14:00"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-capped-order"
CHART = "clock rule: no chart size"
LOOKED = "none"
WHY = ("Invented in W4's idea round 4 (27 Dec 2026); no source found for the late catch-up itself. Large orders capped at a share of volume fall behind on a thin day and must catch up before the close. Rule: at 14:00 QQQ's volume since the open is under 75% of its 20-session average for the same minutes: go with the move since the open, stop 0.75% ($100 risk), bank at 1R (lab cap), out at 15:54. "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 269
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.capped(day)
