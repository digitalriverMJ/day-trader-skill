"""W4 card w4-bell-signal: the morning after QQQ closes across its 50-day average, go the way of the cross"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-bell-signal"
CHART = "clock rule: no chart size"
LOOKED = "none"
WHY = ("Invented in W4's idea round 4 (27 Dec 2026). Trend funds that read their signal from the daily close can act only in the next session, and big ones spread the order over the day. Rule: yesterday's QQQ close "
       "crossed its 50-session average of closes: at 10:30 go the way of the cross, stop 1% ($100 risk), bank at 1R (lab cap), out at 15:54. No look at our bars for this rule. "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 59
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.bell(day)
