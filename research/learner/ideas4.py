"""Rules of idea round 3 (27 Dec 2026), fixed before any result. Clock rules: only the calendar, the minute and a stop.
Each rule: which days, side, fill minute (bars from 09:30), minutes held (None = 15:54), stop as a share of price.
CONTROLS are the same trade on other days or at another time; pass marks are in ideas4_study.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nyse_cal as N  # noqa: E402

LAST_CALL = lambda d: N.from_expiry(d) == -1                                 # monthly index options trade for the last time
EXPIRY = lambda d: N.from_expiry(d) == 0
RULES = {
    "last_call": dict(when=LAST_CALL, side=-1, fill=300, hold=None, stop=.006),                                     # 14:30 to 15:54
    "last_call/other Thursdays": dict(when=lambda d: d.weekday() == 3 and not LAST_CALL(d) and not EXPIRY(d), side=-1, fill=300, hold=None, stop=.006),
    "last_call/same day 11:00": dict(when=LAST_CALL, side=-1, fill=90, hold=84, stop=.006),
    "call_writers": dict(when=EXPIRY, side=-1, fill=150, hold=90, stop=.006),                                       # 12:00 to 13:30
    "call_writers/other Fridays": dict(when=lambda d: d.weekday() == 4 and not EXPIRY(d), side=-1, fill=150, hold=90, stop=.006),
    "call_writers/same day 13:45": dict(when=EXPIRY, side=-1, fill=255, hold=90, stop=.006),
}


def signal(day, name):
    r = RULES[name]
    if day.k != r["fill"] - 1 or not r["when"](day.date):
        return None
    p = float(day.c[day.k])
    return {"side": r["side"], "stop": p * (1 - r["side"] * r["stop"]), "take": None, "hold": r["hold"]}
