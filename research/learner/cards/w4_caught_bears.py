"""W4 card w4-caught-bears: small buyers of the fund that bets on a fall are losing at 10:00"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas13 as _I  # noqa: E402

ID = "w4-caught-bears"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's idea round 12 (28 Dec 2026), the mirror of w4-caught-buyers and judged alone. Small traders bought SQQQ 09:30-09:44 more than they sold, by more than on two thirds of the last 60 days, and QQQ at 10:00 is above what it was when they bought. Few keep that fund overnight; dealers who take their sales buy the index: buy QQQ 10:01, out 15:54. "
       "Stop half of the usual day's range (0.4% to 1%, $100 risk), bank at 1R. Small traders' orders are read from public trade records (small_traders.py), known 15 minutes late. Critic: CANNOT TELL (basics 40%, all gates 3%); tested on Jose's order to use today's tests, outside the small trial. LOOKED all years: bred with lessons of cards tested on those years in mind; no look at this rule itself. Code in ideas13.py.")
MINUTES = list(range(30, 330))


def signal(day):
    return _I.caught_bears(day)
