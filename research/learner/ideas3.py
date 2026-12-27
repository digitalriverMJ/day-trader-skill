"""The three survivors of the first question loop (W4, 27 Dec 2026), fixed before any look at a result. Each rule takes `mode`: "card" or
the name of its control. `day` is the traded symbol's day as the lab gives it (closed bars only); TLT comes from xbars."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nyse_cal as N  # noqa: E402
import xbars  # noqa: E402

STOP = 0.01


def _go(day, side):
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * STOP), "take": None, "hold": None}


def _tlt(date, k=389):
    b = xbars.cut("TLT", date, k)
    return None if b is None else float(b["c"][k])


def month_end(day, mode="card"):
    """10:30. The month so far = first session's close to yesterday's close (so TLT's early-month dividend is left out)."""
    if day.k != 59 or not day.prev:
        return None
    n, left = N.place(day.date)
    if not (left in (1, 2, 3) if mode == "card" else n in (9, 10, 11)):
        return None
    S = [p for p in day.prev if (p.date.year, p.date.month) == (day.date.year, day.date.month)]
    if len(S) < 5:
        return None
    a, b = _tlt(S[0].date), _tlt(S[-1].date)
    if a is None or b is None:
        return None
    gap = float(S[-1].c[-1]) / float(S[0].c[-1]) - b / a
    return _go(day, -1 if gap > 0 else 1) if abs(gap) >= 0.03 else None


def after_expiry(day, mode="card"):
    """12:00. Follow a move of 0.4% or more from yesterday's close."""
    if day.k != 149 or not day.prev:
        return None
    x = N.from_expiry(day.date)
    where = "card" if 1 <= x <= 5 else "before" if -4 <= x <= 0 else "other"
    if where != mode:
        return None
    m = float(day.c[149]) / float(day.prev[-1].c[-1]) - 1
    return _go(day, 1 if m > 0 else -1) if abs(m) >= 0.004 else None


def stock_bond(day, mode="card"):
    """12:00. Both moved at least their own 20-session average (yesterday's close to 12:00); card: the same way."""
    if day.k != 149 or len(day.prev) < 21 or N.place(day.date)[0] == 1:
        return None
    P = day.prev[-21:]
    q = [float(b.c[149]) / float(a.c[-1]) - 1 for a, b in zip(P, P[1:])]
    T = xbars.prev_sessions("TLT", day.date, 21)
    now = _tlt(day.date, 149)
    if len(T) < 21 or now is None:
        return None
    t = [float(b["c"][149]) / float(a["c"][-1]) - 1 for a, b in zip(T, T[1:])]
    mq, mt = float(day.c[149]) / float(P[-1].c[-1]) - 1, now / float(T[-1]["c"][-1]) - 1
    if abs(mq) < sum(map(abs, q)) / 20 or abs(mt) < sum(map(abs, t)) / 20 or mq * mt == 0:
        return None
    if (mq * mt > 0) != (mode == "card"):
        return None
    return _go(day, 1 if mq > 0 else -1)
