"""W4 card w4-last-settle: who needs month-end cash must sell before the last day that still settles."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas8 as _I  # noqa: E402

ID = "w4-last-settle"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's by-10:00 round (27 Dec 2026). Pension and other funds that owe cash at month end sell stock up to the last session whose sale still settles in time (Etula, Rinne, Suominen and Vaittinen, 'Dash for Cash', 2020; REPORTED, summary only). The law moved that session in September 2017 and May 2024. Rule: on the five sessions ending on it, short at 09:35, out at 15:54, not on monthly expiry; stop 1% ($100 risk), bank at 1R. "
       "LOOKED all years: bred with lessons of cards tested on those years in mind; no look at this rule itself. Code in ideas8.py.")
MINUTES = list(range(4, 66))


def signal(day):
    return _I.settles(day)
