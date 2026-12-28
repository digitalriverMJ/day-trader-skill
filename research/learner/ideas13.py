"""Rules on small traders' orders (28 Dec 2026), fixed before any look. Records of small_traders.py, 09:30-09:44, which our data plan shows from 10:00 on; both
rules decide when the minute 10:00 has closed and enter at 10:01. Stop half of the usual day's range (0.4% at least), profit banked at 1R, out at 15:54."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import small_traders as R  # noqa: E402
from ideas10 import _go, _ok  # noqa: E402

LOOK = 60


def lean(d, syms):
    """Small traders' dollars bought less sold, over both, 09:30-09:44: -1 all sold, +1 all bought. A three-times fund's dollar counts three times."""
    b = s = 0.
    for sym in syms:
        m = R.table(sym).get(d.isoformat())
        if m is None:
            return None
        w = 1 if sym == "QQQ" else 3
        b, s = b + w * sum(x[2] for x in m), s + w * sum(x[3] for x in m)
    return (b - s) / (b + s) if b + s > 0 else None


def crowd(day, syms):
    """Small traders bought more than they sold, and by more than on two thirds of the last LOOK sessions."""
    t, P = lean(day.date, syms), [lean(d.date, syms) for d in day.prev[-LOOK:]]
    if t is None or None in P:
        return None
    return t > 0 and t >= np.quantile(P, 2 / 3)


def paid(day):
    """The average price of QQQ's first 15 minutes, by shares."""
    p = (day.h[:15] + day.l[:15] + day.c[:15]) / 3
    return float((p * day.v[:15]).sum() / day.v[:15].sum())


def caught_buyers(day, full=True):
    """S1. The crowd bought QQQ and TQQQ and QQQ is now under the quarter hour's average price: they lose and must be out by the close: sell.
    full=False: the control, the same price with small traders net sellers."""
    if not _ok(day, 30, LOOK) or not day.c[30] < paid(day):
        return None
    ok = crowd(day, ("QQQ", "TQQQ")) if full else (lambda x: None if x is None else x < 0)(lean(day.date, ("QQQ", "TQQQ")))
    return _go(day, -1) if ok else None


def caught_bears(day, full=True):
    """S2. The crowd bought SQQQ and QQQ is now above the quarter hour's average price: they lose, few keep it overnight, their sales make dealers buy: buy.
    full=False: the control, the same price with small traders net sellers of SQQQ."""
    if not _ok(day, 30, LOOK) or not day.c[30] > paid(day):
        return None
    ok = crowd(day, ("SQQQ",)) if full else (lambda x: None if x is None else x < 0)(lean(day.date, ("SQQQ",)))
    return _go(day, 1) if ok else None
