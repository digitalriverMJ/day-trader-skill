"""W4 one-day line w4-own-read: window 4's own read of 28 Dec 2026, one share. NOT A TESTED RULE; it can trade once, at minute K of DAY, and never again."""
import datetime as _dt
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas10 as _I  # noqa: E402

ID = "w4-own-read"
CHART = "clock rule: no chart size"
LOOKED = "none"
DAY, K = _dt.date(2026, 12, 28), None                 # K is set on Jose's yes typed in window 4; None = it can't trade
WHY = ("Jose asked for a trade now. The only read written before any price of the day: DOWN, strength 1 of 3, 07:44 (news_reads.md): what can still come today is mostly bad, China's answer to the chip bill and Cuba. Sell one QQQ share, stop half of the usual day's range above, bank at the same distance, out at 15:54. "
       "A coin toss with a reason: no test, no known edge. Scored apart.")
MINUTES = list(range(60, 360))


def signal(day):
    return _I._go(day, -1) if day.date == DAY and K is not None and day.k == K else None
