"""W4 card w4-late-strike: a new day extreme after 15:00 on days when S&P options expire"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas5 as _I  # noqa: E402

ID = "w4-late-strike"
CHART_SIZES = (1, 3, 5, 15)
CHART = 3
LOOKED = "first half"
WHY = ("Invented in W4's idea round 4 (27 Dec 2026). Sellers of same-day options must buy back or hedge when price breaks out of the day's range late in the day. Rule: on days when S&P options expire (Monday, Wednesday, Friday; Tuesday from 18 April and Thursday from 11 May 2022, Cboe), the first 3-minute candle that closes 15:00 to 15:28 beyond the whole 09:30 to 14:59 range: go that way, stop 0.5% ($100 risk), bank at 1R (lab cap), out at 15:54. Fridays were added before any look, because the reason holds on them too. Chart sizes 1, 3, 5 and 15 compared on days before July 2020 only; 3 was the only one that met the bar written first. "
       "Code in research/learner/ideas5.py, controls and pass marks K1 to K3 in ideas5_study.py. PREDICTIONS: P1 beats every control; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 332
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.strike(day, n=3)
