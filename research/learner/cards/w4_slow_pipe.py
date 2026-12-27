"""W4 card w4-slow-pipe: risky bonds weaken while QQQ is still up"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-slow-pipe"
CHART = "clock rule: no chart size"
LOOKED = "none"
WHY = ("Invented in W4's idea round 4 (27 Dec 2026). Managers of risky company bonds who want less risk find few buyers for the bonds late in the bond day and sell stock futures instead. Rule: at 14:00 HYG is down 0.15% or more since 10:00 while QQQ is up since 10:00: short QQQ, stop 1% ($100 risk), bank at 1R (lab cap), out at 15:54. The 14:00 clock is soft (HYG trades all day). "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 269
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.slow_pipe(day)
