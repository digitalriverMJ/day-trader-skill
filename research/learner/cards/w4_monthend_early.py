"""W4 card w4-monthend-early: Month-end comes early."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas3 as _I  # noqa: E402

ID = "w4-monthend-early"
WHY = ("Invented in W4's first question loop (27 Dec 2026), no outside source opened. Rule: on the 4th, 3rd and 2nd-last trading days of the month, if QQQ has beaten TLT by 3 points or more since the month's first close (to yesterday's close), short at the 10:30 open; if it trails by 3 points or more, buy; "
       "next open, 1% stop ($100 risk), bank at 1R (lab cap), out at 15:54. Funds with fixed stock and bond weights must sell the winner before month end. The last day went the other way (try 26), so if they are real they traded earlier. Control: the same rule on trading days 9 to 11 of the month. Three days in one month are nearly one bet, so its strength is also judged by month. "
       "Code in research/learner/ideas3.py; pass marks in ideas3_study.py; all fixed before any result.")
MINUTES = list(range(59, 360))


def signal(day):
    return _I.month_end(day)
