"""W4 card w4-new-losers: a fall that turns many recent buyers into losers in one morning."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas6 as _I  # noqa: E402

ID = "w4-new-losers"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's creation round (27 Dec 2026). A fall hurts by how many recent buyers it turns from winners into losers, not by its size (Grinblatt and Han give the direction for single stocks over weeks; REPORTED). Rule: at 11:00, if the share of the last two sessions' volume traded above the price has grown by 0.35 or more since today's open: short, "
       "stop 0.75% ($100 risk), bank at 1R (lab cap), out at 15:54. LOOKED all years: the thought was bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas6.py.")
MINUTES = list(range(89, 360))


def signal(day):
    return _I.losers(day)
