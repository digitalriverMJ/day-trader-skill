"""W4 card w4-tourists: a fall made by people renting a hedge is given back."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas9 as _I  # noqa: E402

ID = "w4-tourists"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's idea round 9 (27 Dec 2026), invented. Managers who short QQQ at the open as a quick stand-in, while the prices of single stocks are still wide, buy it back later the same day; owners who really leave sell the stocks. So the share of trading done in QQQ itself says who is selling. Rule: at 10:00, QQQ's dollar volume 09:30-09:59 over that of the 13 big stocks is in the top fifth of its last 60 sessions, and the median of the 13 is down since 09:30: buy, stop 0.75% ($100 risk), bank at 1R, out at 15:54. "
       "The 13 big stocks were picked knowing who is big today. LOOKED all years: bred with lessons of cards tested on those years in mind; no look at this rule itself. Code in ideas9.py.")
MINUTES = list(range(29, 90))


def signal(day):
    return _I.tourists(day)
