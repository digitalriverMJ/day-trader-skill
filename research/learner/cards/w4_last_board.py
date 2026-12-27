"""W4 card w4-last-board: the last of four indexes joins the others."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas6 as _I  # noqa: E402

ID = "w4-last-board"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's creation round (27 Dec 2026). While SPY, QQQ, DIA and IWM disagree about yesterday's close, a cautious person can't tell what others think; when the last one joins, everyone sees that everyone sees it. Rule: not all on one side at any minute 09:35 to 10:00; the first minute 10:00 to 14:30 with all four on one side of yesterday's closes: go that way, "
       "stop 0.75% ($100 risk), bank at 1R (lab cap), out at 15:54. LOOKED all years: the thought was bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas6.py.")
MINUTES = list(range(30, 301))


def signal(day):
    return _I.board(day)
