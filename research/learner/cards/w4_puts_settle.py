"""W4 card w4-puts-settle: dealers who sold puts that end this afternoon buy their hedge back. UNTESTED; written for a one-share practice line only."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas10 as _I  # noqa: E402

ID = "w4-puts-settle"
CHART = "clock rule: no chart size"
LOOKED = "none"
WHY = ("W4's idea round 10 (28 Dec 2026), from Instinct's rows. Dealers who sold puts hold short index futures; when the puts settle at 16:00 the hedge has to be bought back. Rule: at 15:00, on a day when S&P index options settle that afternoon (Monday to Friday now, never the third Friday or the day before it), QQQ is below yesterday's close by half its 20-day average daily move or more: buy, out at 15:54. "
       "Stop half of the usual day's range (0.4% at least), bank at 1R. The critic called it EMPTY: that buying comes at or after the close, when we are out, and in a falling hour the same dealers sell more. NEVER TESTED: no result was looked at. Code in ideas10.py.")
MINUTES = list(range(329, 360))


def signal(day):
    return _I.puts_settle(day)
