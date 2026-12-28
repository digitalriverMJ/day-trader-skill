"""Rules on small traders' orders (28 Dec 2026), fixed before any look, with the critic's changes. Records of small_traders.py; our data plan shows them 15
minutes late, so 09:30-09:44 decides at the close of the minute 10:00 (enter 10:01) and 12:30-12:59 at the close of 13:15 (enter 13:16). Stop half of
the usual day's range, 0.4% to 1%; profit banked at 1R.
The lean of a window is the AVERAGE of its minutes' leans, so one big block weighs one minute and not the day (the method also tags some big investors)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import small_traders as R  # noqa: E402
from ideas10 import _go, _ok  # noqa: E402

LOOK = 60
_L = {}


def lean(d, sym):
    """-1 all minutes sold, +1 all minutes bought, by small traders; None when the day has no record."""
    k = sym, d
    if k not in _L:
        m = R.table(sym).get(d.isoformat())
        x = [(a[2] - a[3]) / (a[2] + a[3]) for a in m or [] if a[2] + a[3] > 0]
        _L[k] = float(np.mean(x)) if len(x) >= 10 else None
    return _L[k]


def rank(day, sym):
    """Share of the last LOOK sessions with a lower lean than today's; needs 55 of them."""
    t, P = lean(day.date, sym), [lean(d.date, sym) for d in day.prev[-LOOK:]]
    P = [x for x in P if x is not None]
    return None if t is None or len(P) < 55 else float(np.mean(np.array(P) < t))


def paid(day, sym):
    """What small buyers paid, in QQQ's price: QQQ's average price of each minute 09:30-09:44, weighed by the dollars they bought in that minute."""
    b = np.array([x[2] for x in R.table(sym)[day.date.isoformat()]])
    p = (day.h[:15] + day.l[:15] + day.c[:15]) / 3
    return float((p * b).sum() / b.sum())


def caught_buyers(day, full=True):
    """S1. Small traders bought TQQQ in the first quarter hour, more than on two thirds of the last 60 days, and QQQ is now under what they paid: they lose and
    many must be out by the close: sell 10:01, out 15:54. full=False: the control, the same price with small traders net sellers."""
    if not _ok(day, 30, LOOK):
        return None
    r, t = rank(day, "TQQQ"), lean(day.date, "TQQQ")
    if r is None or not day.c[30] < paid(day, "TQQQ"):
        return None
    return _go(day, -1, None, .004, .01) if (t > 0 and r >= 2 / 3 if full else t < 0) else None


def caught_bears(day, full=True):
    """S2. The mirror with SQQQ, the fund that rises when QQQ falls: its buyers lose when QQQ is above what it was when they bought: buy 10:01, out 15:54."""
    if not _ok(day, 30, LOOK):
        return None
    r, t = rank(day, "SQQQ"), lean(day.date, "SQQQ")
    if r is None or not day.c[30] > paid(day, "SQQQ"):
        return None
    return _go(day, 1, None, .004, .01) if (t > 0 and r >= 2 / 3 if full else t < 0) else None


NOON = "@1230+30"


def turned(day, sym="TQQQ", side=-1, full=True):
    """D1 (sym TQQQ, side -1). At 13:15 QQQ is below its open by the median of the last 60 sessions' distance at this minute or more, and small traders' lean
    in TQQQ has turned: its 60-day rank is lower 12:30-12:59 than it was 09:30-09:44: they bought the fall and now give up: sell 13:16, out 15:25.
    full=False: the control, equally down and not turned."""
    if not _ok(day, 225, LOOK):
        return None
    f = lambda d: float(d.c[225]) / float(d.o[0]) - 1
    if side * f(day) < np.median([abs(f(d)) for d in day.prev[-LOOK:]]):
        return None
    a, b = rank(day, sym), rank(day, sym + NOON)
    return None if a is None or b is None or (b < a) != full else _go(day, side, 129, .004, .01)
