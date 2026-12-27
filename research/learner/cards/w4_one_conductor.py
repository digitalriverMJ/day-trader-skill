"""W4 card w4-one-conductor: one hand selling the whole list goes on until the close."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas9 as _I  # noqa: E402

ID = "w4-one-conductor"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's idea round 9 (27 Dec 2026), invented. A large allocator told to cut stocks sells a basket, sliced through the day, and must finish by the close; a basket lifts the volume of all big stocks by about the same multiple, thirteen separate stories do not. Rule: at 10:00, each of the 13 stocks' shares 09:30-09:59 over its own 20-session average: spread (standard deviation of the logs) in the lowest third of its last 60 sessions, median multiple above 1, median stock down since 09:30: sell, stop 1% ($100 risk), bank at 1R, out at 15:54. "
       "The 13 big stocks were picked knowing who is big today. LOOKED all years: bred with lessons of cards tested on those years in mind; no look at this rule itself. Code in ideas9.py.")
MINUTES = list(range(29, 90))


def signal(day):
    return _I.conductor(day)
