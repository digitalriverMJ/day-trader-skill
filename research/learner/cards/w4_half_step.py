"""W4 card w4-half-step: funds with a fixed stock and bond mix sell what has grown too big."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas8 as _I  # noqa: E402

ID = "w4-half-step"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's by-10:00 round (27 Dec 2026). Funds that must hold a fixed mix of stocks and bonds have to sell stocks after stocks outgrow bonds past their band, and buy after the opposite; the breach is measured on closing values, so they act the next day (Harvey, Mazzoleni and Melone 2025, NBER 33554; REPORTED: the paper could not be opened, so the band is our own round number, not theirs). Rule: 60/40 in SPY and TLT since last month's final close; when yesterday's close first takes the stock weight past a new half point: at 09:35 against stocks, out at 15:30, not in the month's first or last four sessions. Stop and cap: half of the usual day's range, 0.4% at least ($100 risk, bank at 1R). "
       "LOOKED all years: bred with lessons of cards tested on those years in mind; no look at this rule itself. Code in ideas8.py.")
MINUTES = list(range(4, 66))


def signal(day):
    return _I.halfstep(day)
