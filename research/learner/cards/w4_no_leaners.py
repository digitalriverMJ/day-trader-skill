"""W4 card w4-no-leaners: when credit weakens, those who stand against a move have less borrowed money."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas10 as _I  # noqa: E402

ID = "w4-no-leaners"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's idea round 10 (28 Dec 2026), invented. SMALL TRIAL's idea: the critic said CANNOT TELL (basics 45%, all gates 3%), named here before any look. Traders who stand against moves use borrowed money, and lenders cut their lines when credit weakens; then a move meets no opponent. Rule: HYG with its payouts added back closed yesterday below the average of its last 60 closes: at 10:00 go the way QQQ moved since 09:30, out at 15:54. "
       "Stop half of the usual day's range (0.5% to 1%, $100 risk), bank at 1R. Known weak points: names a climate, not a forced trader, and may repeat the two live smooth cards. LOOKED all years: bred with lessons of cards tested on those years in mind; no look at this rule itself. Code in ideas10.py.")
MINUTES = list(range(29, 330))


def signal(day):
    return _I.no_leaners(day)
