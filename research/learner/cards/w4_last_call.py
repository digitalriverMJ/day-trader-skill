"""W4 card w4-last-call: short the afternoon before monthly option expiry."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas4 as _I  # noqa: E402

ID = "w4-last-call"
CHART = "clock rule: no chart size"
LOOKED = "none"
WHY = ("Invented in W4's second question loop (27 Dec 2026). Monthly S&P and Nasdaq-100 index options that settle at Friday's open trade for the last time on the trading day before; holders who won't "
       "gamble on the opening print must close or roll that afternoon, and as calls are closed, dealers sell the shares they held against them. Found after the direction was fixed (REPORTED, search summary "
       "only): OptionMetrics, S&P returns on third Thursdays negative, other Thursdays positive, no time window known. Rule: the trading day before monthly expiry, short QQQ at 14:30, stop 0.6% ($100 risk), "
       "bank at 1R (lab cap), out at 15:54. No look at our bars for this rule; the desk has no test of that afternoon. Controls: 14:30 on other Thursdays; 11:00 for 84 minutes the same day. Pass marks K1 to "
       "K3 in ideas4_study.py. PREDICTIONS: P1 beats both controls; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 299
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.signal(day, "last_call")
