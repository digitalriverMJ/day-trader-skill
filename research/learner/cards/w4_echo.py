"""W4 card w4-echo: rises that bring a crowd, falls that bring silence."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas6 as _I  # noqa: E402

ID = "w4-echo"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's creation round (27 Dec 2026). If volume swells in the minute after rises but not after falls, buying feeds itself. Rule: at 11:00, how much busier the minute after a rising minute is than after a falling one, in standard errors, less its average of the last 20 sessions: 1 or more, buy; -1 or less, short, "
       "stop 0.75% ($100 risk), bank at 1R (lab cap), out at 15:54. LOOKED all years: the thought was bred from lessons of cards tested on those years; no look at this rule itself. Code in ideas6.py.")
MINUTES = list(range(89, 360))


def signal(day):
    return _I.echo(day)
