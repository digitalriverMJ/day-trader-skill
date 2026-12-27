"""W4 card w4-uninsured: a fall the fear fund does not believe."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas7 as _I  # noqa: E402

ID = "w4-uninsured"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's choppy-day round (27 Dec 2026). When stocks drop and the price of protection barely moves, it is one seller, not news. Rule: the first close 10:30 to 13:59 that is 0.5% under the highest price of the last hour; if VIXY rose less than half of what SPY's own fall usually brings: buy, out after 120 minutes. "
       "Stop and cap: half of the usual day's range, 0.4% at least ($100 risk, bank at 1R). LOOKED all years: bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas7.py.")
MINUTES = list(range(60, 270))


def signal(day):
    return _I.uninsured(day)
