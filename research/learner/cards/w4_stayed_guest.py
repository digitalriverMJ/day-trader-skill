"""W4 card w4-stayed-guest: a sudden move that is still there half an hour later."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas7 as _I  # noqa: E402

ID = "w4-stayed-guest"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's choppy-day round (27 Dec 2026). Pressure fades and news stays, so waiting 30 minutes sorts them; those who bet on the return must give up. Rule: the first 15-minute move ending 10:45 to 13:59 that is 3 times the median for that minute (20 sessions); if three quarters of it is still there 30 minutes later: go with it, out after 90 minutes. "
       "Stop and cap: half of the usual day's range, 0.4% at least ($100 risk, bank at 1R). LOOKED all years: bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas7.py.")
MINUTES = list(range(105, 300))


def signal(day):
    return _I.guest(day)
