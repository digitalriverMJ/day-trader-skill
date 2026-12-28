"""Rules of idea round 11 (28 Dec 2026), fixed before any look. `day` holds closed bars only; helpers as in ideas10.py. Unless said otherwise the stop is half
of the average daily range of the last 20 sessions (0.4% at least), profit is banked at 1R, out at 15:54."""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daily13  # noqa: E402
import nyse_cal as N  # noqa: E402
import xbars  # noqa: E402
from ideas10 import _go, _ok  # noqa: E402

BUYERS = ("AAPL", "MSFT", "GOOGL")


def window(d):
    """From the 5th session of February, May, August and November to the 10th of the month after: results are out, the quiet weeks have not begun."""
    n = N.place(d)[0]
    return d.month % 3 == 2 and n >= 5 or d.month % 3 == 0 and n <= 10


def buyback(day, inside=True):
    """09:35: in the weeks companies may buy their own shares, Apple, Microsoft and Alphabet open lower on average by more than their own 20-session average
    size: written plans buy more at lower prices: buy until 15:49. Not on monthly expiry. inside=False is the control: the same open in the other weeks."""
    if not _ok(day, 4, 21) or day.date == N.expiry(day.date.year, day.date.month) or window(day.date) != inside:
        return None
    g = lambda d: (lambda x: None if x is None else float(np.mean([x[s] for s in BUYERS])))(daily13.gaps(d))
    t, P = g(day), [g(_at(day, i)) for i in range(1, 21)]
    if t is None or None in P or not (t < 0 and -t > np.mean(np.abs(P))):
        return None
    return _go(day, 1, 374)


class _at(object):
    """The day `i` sessions ago, as daily13.gaps wants it."""
    def __init__(self, day, i):
        self.k, self.date, self.prev = 0, day.prev[-i].date, day.prev[:-i][-1:]


def _votes(day):
    """Votes turned up minus turned down at yesterday's close: SPY, IWM and DIA, each above its close 20, 60 and 120 sessions before?"""
    n = 0
    for s in ("SPY", "IWM", "DIA"):
        P = [p["c"][-1] for p in xbars.prev_sessions(s, day.date, 122)]
        if len(P) < 122:
            return None
        for b in (20, 60, 120):
            n += int(P[-1] > P[-1 - b]) - int(P[-2] > P[-2 - b])
    return n


def trend_turn(day):
    """09:35: three or more of the nine votes, net, turned at yesterday's close: funds that follow trends by formula trade that way today: go with them."""
    v = _votes(day) if _ok(day, 4, 21) else None
    return None if v is None or abs(v) < 3 else {"side": 1 if v > 0 else -1, "stop": float(day.c[4]) * (1 - .01 * np.sign(v)), "take": None, "hold": None}


def _week(d):
    """The sessions of d's week."""
    m = d - dt.timedelta(d.weekday())
    return [x for x in (m + dt.timedelta(i) for i in range(5)) if N.is_open(x)]


def giants_up(day):
    """How many of the 13 big stocks opened today above their own opening price of the week's first session."""
    W, n = _week(day.date), 0
    for s in daily13.BIG:
        T = daily13.table(s)
        a, b = T.get(W[0].isoformat()), T.get(day.date.isoformat())
        if a is None or b is None:
            return None
        n += b[0] > a[0]
    return n


def weekly_calls(day, back=0, up=True):
    """09:35 on the week's last session, never in the week of monthly expiry: 9 or more of the 13 giants opened above their first price of the week. Holders of
    calls that end today and are worth money must sell them in the session or pay for the shares; dealers then sell the shares held against them: sell
    until 12:00. back=1 is the control on the session before; up=False the control with 4 or fewer of 13 up."""
    W = _week(day.date)
    if not _ok(day, 4, 20) or len(W) < 3 or day.date != W[-1 - back] or N.expiry(day.date.year, day.date.month) in W:
        return None
    n = giants_up(day)
    return None if n is None or not (n >= 9 if up else n <= 4) else _go(day, -1, 145, .004, .01)


def _crowd(rows):
    """One reading for one stock from 65 finished days: the last five days' shares over their own average of the 60 days before, plus on days it closed
    above its open, minus below."""
    v = np.mean([r[2] for r in rows[:-5]])
    return sum(r[2] / v * np.sign(r[1] - r[0]) for r in rows[-5:])


def call_crowd(day, high=True):
    """09:35: the 13 giants traded heavily on rising days this past week (average reading in the top third of its last 60) and open 0.3% or more down on
    average: dealers who sold calls on them hold too many shares: sell until 12:00. high=False is the control: the same lower open without the crowd."""
    if not _ok(day, 4, 21):
        return None
    g = daily13.gaps(day)
    if g is None or np.mean(list(g.values())) > -.003:
        return None
    B = [daily13.back(day, s, 125) for s in daily13.BIG]
    if None in B:
        return None
    C = [np.mean([_crowd(b[i:i + 65]) for b in B]) for i in range(61)]
    return _go(day, -1, 145) if (C[-1] >= np.quantile(C[:-1], 2 / 3)) == high else None
