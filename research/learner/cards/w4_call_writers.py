"""W4 card w4-call-writers: short QQQ while covered-call funds sell their new monthly calls."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas4 as _I  # noqa: E402

ID = "w4-call-writers"
CHART = "clock rule: no chart size"
LOOKED = "all years"
WHY = ("Invented in W4's idea round 3 (27 Dec 2026). On monthly expiry day covered-call index funds sell new one-month calls; the dealers who buy them hedge by selling index futures. Clock VERIFIED in Cboe's "
       "BuyWrite methodology: the S&P 500 version prices the new call over 11:30 to 13:30 New York (since 19 Nov 2010). Not verified for the Nasdaq-100 version; the size of the flow is unknown. Rule: monthly "
       "expiry day, short QQQ at 12:00 (when w4-opex-fade gets out, so it is never the same trade twice), stop 0.6% ($100 risk), bank at 1R (lab cap), out at 13:30. LOOKED all years: the desk's Card 42 "
       "shorted third Fridays open to close over these years, a near miss. Controls: the same short on other Fridays; expiry day 13:45 for 90 minutes. Pass marks K1 to K3 in ideas4_study.py. PREDICTIONS: P1 "
       "beats both controls; P2 net above zero in both halves; P3 at least two of SPY, IWM and DIA above zero.")
DECIDE = 149
MINUTES = list(range(DECIDE, 360))


def signal(day):
    return _I.signal(day, "call_writers")
