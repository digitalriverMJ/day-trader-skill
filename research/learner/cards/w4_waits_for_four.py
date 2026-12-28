"""W4 card w4-waits-for-four: the people who would sell into a strong day are waiting for its close."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas10 as _I  # noqa: E402

ID = "w4-waits-for-four"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("W4's idea round 10 (28 Dec 2026), from Instinct's weak-close rows. Public rules buy a weak close and sell at the first strong close. They can't sell sooner, because no close exists yet, so the natural profit-takers are absent all day on the first strong day. Rule: at 10:00 QQQ is above yesterday's high, one of the last 3 days closed in the bottom fifth of its range, and no day since closed above the high of the day before: buy, out at 15:45, before they sell. "
       "Stop half of the usual day's range (0.5% to 1%, $100 risk), bank at 1R. LOOKED all years: thought up with lessons of cards tested on those years in mind; no look at this rule itself. Critic: good enough, narrowly; basics 45%, all gates 5%. Code in ideas10.py.")
MINUTES = list(range(29, 330))


def signal(day):
    return _I.waits_for_four(day)
