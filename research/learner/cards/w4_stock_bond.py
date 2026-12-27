"""W4 card w4-stock-bond: Stocks and bonds together."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas3 as _I  # noqa: E402

ID = "w4-stock-bond"
WHY = ("Invented in W4's first question loop (27 Dec 2026), no outside source opened. Rule: at 12:00, if QQQ and TLT have both moved the same way from yesterday's close by at least their own 20-session average move to that minute, go with QQQ (not on the first trading day of the month, when TLT goes ex-dividend); "
       "next open, 1% stop ($100 risk), bank at 1R (lab cap), out at 15:54. Funds that hold bonds to cushion stocks see their risk jump when both fall, and must cut the same day; the mirror when both rise. Control: equally large moves with TLT going the other way. It must also make money without 2022. "
       "Code in research/learner/ideas3.py; pass marks in ideas3_study.py; all fixed before any result.")
MINUTES = list(range(149, 360))


def signal(day):
    return _I.stock_bond(day)
