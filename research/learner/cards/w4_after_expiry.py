"""W4 card w4-after-expiry: The pin is off."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas3 as _I  # noqa: E402

ID = "w4-after-expiry"
WHY = ("Invented in W4's first question loop (27 Dec 2026), no outside source opened. Rule: on the 5 trading days after monthly option expiry, if at 12:00 QQQ is 0.4% or more from yesterday's close, go with the move; "
       "next open, 1% stop ($100 risk), bank at 1R (lab cap), out at 15:54. Before expiry, option dealers' hedging leans against moves; once those options are gone the brake is gone. Controls: the same rule on the 5 days up to and including expiry, and on all other days. "
       "Code in research/learner/ideas3.py; pass marks in ideas3_study.py; all fixed before any result.")
MINUTES = list(range(149, 360))


def signal(day):
    return _I.after_expiry(day)
