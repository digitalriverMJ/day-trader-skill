"""Rules of the by-10:00 round (idea round 8, 27 Dec 2026), fixed before any look, with the critic's fixes. `day` holds closed bars only."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ideas7 as I7  # noqa: E402
import nyse_cal as N  # noqa: E402
import xbars  # noqa: E402


def halfstep(day):
    """09:35. A 60/40 fund of SPY and TLT, set right at last month's final close: when yesterday's close first took its stock weight past a new half
    point away from 60% (60.5, 61 ... or 59.5, 59 ...), trade QQQ against stocks until 15:30. Not in the month's first or last four sessions."""
    if day.k != 4 or len(day.prev) < 25:
        return None
    pos, left = N.place(day.date)
    m = [d.date for d in day.prev if (d.date.year, d.date.month) == (day.date.year, day.date.month)]
    old = [d.date for d in day.prev[-40:] if (d.date.year, d.date.month) != (day.date.year, day.date.month)]
    if pos < 2 or left < 4 or not m or not old:
        return None

    def close(s, d):
        b = xbars.cut(s, d, 389)
        return None if b is None else float(b["c"][389])

    s0, t0, top, side = close("SPY", old[-1]), close("TLT", old[-1]), {1: 0, -1: 0}, 0
    if s0 is None or t0 is None:
        return None
    for d in m:
        s, t, side = close("SPY", d), close("TLT", d), 0
        if s is None or t is None:
            continue
        w = 6000 * (s / s0) / (60 * s / s0 + 40 * t / t0) - 60
        g = 1 if w > 0 else -1
        n = int(abs(w) // .5)
        if n > top[g]:
            top[g], side = n, -g
    return I7._go(day, side, 355) if side else None


def settles(day):
    """09:35. One of the five sessions ending on the last day a sale still settles by the month's final trading day (four sessions before it under
    3-day settlement, three from September 2017, two from May 2024): short until 15:54. Not on monthly expiry."""
    if day.k != 4:
        return None
    d = day.date
    ym = (d.year, d.month)
    f = 4 if ym < (2017, 9) else 3 if ym < (2024, 5) else 2
    if not f <= N.place(d)[1] <= f + 4 or d == N.expiry(*ym):
        return None
    return {"side": -1, "stop": float(day.c[4]) * 1.01, "take": None, "hold": None}
