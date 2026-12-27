"""W4 card w4-insurance: the fear fund moves more than stocks explain."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas6 as _I  # noqa: E402

ID = "w4-insurance"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's creation round (27 Dec 2026). Protection normally mirrors the market; the part stocks do not explain is news. Rule: at 11:31, VIXY's move since the open less what QQQ's explains (last 60 sessions, same window), beyond 1.645 standard deviations: dear, short; cheap, buy, "
       "stop 0.75% ($100 risk), bank at 1R (lab cap), out at 15:54. LOOKED all years: the thought was bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas6.py.")
MINUTES = list(range(120, 360))


def signal(day):
    return _I.insurance(day)
