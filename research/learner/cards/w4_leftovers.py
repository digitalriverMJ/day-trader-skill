"""W4 card w4-leftovers: dealers unload what the closing auction left them."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas7 as _I  # noqa: E402

ID = "w4-leftovers"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's choppy-day round (27 Dec 2026). Funds that must trade at the closing price push it, and dealers want to be rid of the stock next morning (Bogousslavsky and Muravyev; REPORTED). Rule: yesterday's 15:50 to 16:00 move in the largest fifth of 60 sessions: at 09:35 against it, out at 10:30. The part that went against its own day is reported as a subgroup only. "
       "Stop and cap: half of the usual day's range, 0.4% at least ($100 risk, bank at 1R). LOOKED all years: bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas7.py.")
MINUTES = list(range(4, 66))


def signal(day):
    return _I.leftovers(day)
