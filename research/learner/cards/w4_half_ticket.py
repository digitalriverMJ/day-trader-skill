"""W4 card w4-half-ticket: go with the day, but only at the half-way price."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas7 as _I  # noqa: E402

ID = "w4-half-ticket"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's choppy-day round (27 Dec 2026). A real trend rarely gives half back, so the order is not filled on the days it would be late; late chasers sell at the middle. Rule: 0.25% or more from the open at 10:30; the first close 10:31 to 13:30 that has given back half of the way to the day's furthest point: go in the 10:30 direction, out at 15:54. "
       "Stop and cap: half of the usual day's range, 0.4% at least ($100 risk, bank at 1R). LOOKED all years: bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas7.py.")
MINUTES = list(range(60, 240))


def signal(day):
    return _I.ticket(day)
