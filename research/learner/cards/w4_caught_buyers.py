"""W4 card w4-caught-buyers: small buyers of the first quarter hour are losing at 10:00"""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas13 as _I  # noqa: E402

ID = "w4-caught-buyers"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's idea round 12 (28 Dec 2026). Small traders bought TQQQ 09:30-09:44 more than they sold, by more than on two thirds of the last 60 days, and QQQ at 10:00 is under what they paid. A loss in a three-times fund grows fast, many trade on borrowed intraday money and must be out by the close: sell QQQ 10:01, out 15:54. "
       "Stop half of the usual day's range (0.4% to 1%, $100 risk), bank at 1R. Small traders' orders are read from public trade records (small_traders.py), known 15 minutes late. Critic: CANNOT TELL (basics 35%, all gates 3%); tested on Jose's order to use today's tests, outside the small trial. LOOKED all years: bred with lessons of cards tested on those years in mind; no look at this rule itself. Code in ideas13.py.")
MINUTES = list(range(30, 330))


def signal(day):
    return _I.caught_buyers(day)
