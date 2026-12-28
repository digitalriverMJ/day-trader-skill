"""Rules of idea round 10 (28 Dec 2026), fixed before any look. New ideas only: nine repairs of old failures were taken out, untested, on Jose's
word (28 Dec 2026 UTC). `day` holds closed bars only; other funds through xbars.py (cut at the same minute), hours before 09:30 through early().
Unless said otherwise the stop is half of the average daily range of the last 20 sessions (0.4% at least), profit is banked at 1R, out at 15:54."""
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import daily13  # noqa: E402
import lab  # noqa: E402
import xbars  # noqa: E402

_E = {}


def _go(day, side, hold=None, lo=.004, hi=1.):
    u = min(hi, max(lo, np.mean([(d.h.max() - d.l.min()) / d.o[0] for d in day.prev[-20:]]) / 2))
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * float(u)), "take": None, "hold": hold}


def _ok(day, k, n):
    return day.k == k and len(day.prev) >= n


def _new_month(day):
    """First session of a month: bond funds pay out that day and open lower for no reason."""
    return day.prev[-1].date.month != day.date.month


def _night(day, sym, k, n):
    """Move of `sym` from the last close to the close of minute k: the n sessions before, and today."""
    b, P = xbars.cut(sym, day.date, k), xbars.prev_sessions(sym, day.date, n + 1)
    if b is None or len(P) < n + 1:
        return None
    return np.array([P[i + 1]["c"][k] / P[i]["c"][-1] - 1 for i in range(n)]), float(b["c"][k] / P[-1]["c"][-1] - 1)


def _early_year(y):
    """date -> (volume, volume-weighted price) of QQQ from 04:00 to 09:29."""
    if y not in _E:
        out, p = {}, os.path.join(lab.DATA, "QQQ-1min-%d.json" % y)
        a = np.array([r[:6] for r in json.load(open(p))], float) if os.path.exists(p) else np.empty((0, 6))
        for u in np.unique(a[:, 0] // 86400):
            m = a[a[:, 0] // 86400 == u]
            w = dt.datetime.fromtimestamp(u * 86400 + 16 * 3600, lab.NY)
            t = (m[:, 0] + w.utcoffset().total_seconds()) % 86400 // 60
            m = m[(t >= 240) & (t < 570)]
            if len(m) and m[:, 5].sum() > 0:
                out[w.date()] = float(m[:, 5].sum()), float((m[:, 5] * m[:, 1:5].mean(1)).sum() / m[:, 5].sum())
        _E[y] = out
    return _E[y]


def early(d):
    return _early_year(d.year).get(d)


# ------------------------------------------------------------------------------------------------ new
def _place(d):
    """Where a day closed in its range, 0 low to 1 high."""
    r = float(d.h.max() - d.l.min())
    return .5 if r <= 0 else float(d.c[-1] - d.l.min()) / r


def spent_bell(day):
    """09:35: yesterday closed in the bottom fifth of its range: sell until 12:00 (the dip buyers have all bought at the bell)."""
    return _go(day, -1, 145, .005, .01) if _ok(day, 4, 20) and _place(day.prev[-1]) <= .2 else None


def waits_for_four(day, weak=True):
    """10:00: QQQ is above yesterday's high; one of the last 3 days closed in the bottom fifth of its range, and no day since then closed above the high of
    the day before it (the critic's change: else the dip buyers have sold already). Buy until 15:45. weak=False is the control: above yesterday's high
    with no such close in the last 10 days."""
    if not _ok(day, 29, 20) or not day.c[29] > day.prev[-1].h.max():
        return None
    P = day.prev
    if weak:
        w = [i for i in (1, 2, 3) if _place(P[-i]) <= .2]                    # sessions ago
        if not w or any(P[-i].c[-1] > P[-i - 1].h.max() for i in range(1, w[0])):
            return None
    elif min(_place(d) for d in P[-10:]) <= .2:
        return None
    return _go(day, 1, 345, .005, .01)


def europe_both(day):
    """10:00: QQQ and the dollar fund UUP both 0.10% or more below yesterday's close (UUP not over 0.8%: its yearly payout): sell until 11:30."""
    if not _ok(day, 29, 20) or day.c[29] / day.prev[-1].c[-1] - 1 > -.001:
        return None
    u = _night(day, "UUP", 29, 1)
    return _go(day, -1, 90, .005, .01) if u is not None and -.008 < u[1] <= -.001 else None


def shelves(day):
    """10:00: QQQ, SPY, IWM, TLT and HYG each busier than their own 20-session median 09:30-09:59, and QQQ below yesterday's close: sell."""
    if not _ok(day, 29, 20) or not day.c[29] < day.prev[-1].c[-1]:
        return None
    if not day.v[:30].sum() > np.median([d.v[:30].sum() for d in day.prev[-20:]]):
        return None
    for s in ("SPY", "IWM", "TLT", "HYG"):
        b, P = xbars.cut(s, day.date, 29), xbars.prev_sessions(s, day.date, 20)
        if b is None or len(P) < 20 or not b["v"].sum() > np.median([p["v"][:30].sum() for p in P]):
            return None
    return _go(day, -1, None, .005, .01)


def lenders(day):
    """10:00: HYG is below yesterday's close by its 20-session average absolute move over the same stretch, or more: sell. Not on a month's first day."""
    if not _ok(day, 29, 21) or _new_month(day):
        return None
    h = _night(day, "HYG", 29, 20)
    return _go(day, -1, None, .005, .01) if h is not None and h[1] <= -np.abs(h[0]).mean() else None


def _public(d):
    """The public five-minute rule on a past day: with the first five minutes at 09:35, stop at that bar's other end, out 15:54. -> money per share."""
    s = np.sign(d.c[4] - d.o[0])
    if s == 0:
        return 0.
    stop, j = (d.l[:5].min() if s > 0 else d.h[:5].max()), 5
    hit = (d.l[5:384] <= stop) if s > 0 else (d.h[5:384] >= stop)
    return float(s * ((stop if hit.any() else d.o[384]) - d.o[j]))


def quitters(day):
    """09:35: the public five-minute rule lost on both of the last two days and today's first five minutes are smaller than their 20-day average: go
    with them."""
    if not _ok(day, 4, 20):
        return None
    m = float(day.c[4] / day.o[0]) - 1
    if m == 0 or abs(m) >= np.mean([abs(d.c[4] / d.o[0] - 1) for d in day.prev[-20:]]) or max(_public(d) for d in day.prev[-2:]) >= 0:
        return None
    return _go(day, 1 if m > 0 else -1, None, .005, .01)


def no_leaners(day, weak=True):
    """10:00: HYG, payouts added back, closed yesterday below the average of its last 60 closes: go the way QQQ moved since 09:30.
    weak=False is the control: HYG at or above that average."""
    if not _ok(day, 29, 20) or day.c[29] == day.o[0]:
        return None
    P = daily13.paid_closes(day, 60)
    if P is None or (P[-1] < np.mean(P)) != weak:
        return None
    return _go(day, 1 if day.c[29] > day.o[0] else -1, None, .005, .01)


def range30(day):
    """The first 10:00-11:59 close beyond the high or low of the first half hour: go with it, stop at the other end."""
    k = day.k
    if not 30 <= k <= 149 or len(day.prev) < 20:
        return None
    hi, lo, c = float(day.h[:30].max()), float(day.l[:30].min()), day.c[30:]
    out = (c > hi) | (c < lo)
    if not out[-1] or out[:-1].any():
        return None
    return {"side": 1 if c[-1] > hi else -1, "stop": lo if c[-1] > hi else hi, "take": None, "hold": None}


def close_decides(day):
    """10:30: the 10:00-10:30 candle closed beyond the first half hour's range: go with it; it went beyond one end only and closed back inside: against."""
    if not _ok(day, 59, 20):
        return None
    hi, lo = float(day.h[:30].max()), float(day.l[:30].min())
    a, b, c = float(day.h[30:60].max()), float(day.l[30:60].min()), float(day.c[59])
    s = 1 if c > hi else -1 if c < lo else -1 if a > hi and b >= lo else 1 if b < lo and a <= hi else 0
    return _go(day, s) if s else None


def hurt_giant(day, alone=True):
    """09:35 (from Instinct's rows 107 and 108): the worst of the 13 big stocks opened 3% or more down while the middle one of the other 12 opened within
    0.5% of its last close: holders of the hurt stock hedged overnight with index futures and buy them back once its own options trade. QQQ opened below
    yesterday's close (the critic's change: the least sign of that hedge). Buy until 11:00, stop 0.75%. alone=False is the control: the worst one 3% down and the others down with it."""
    if not _ok(day, 4, 20) or not day.o[0] < day.prev[-1].c[-1]:
        return None
    g = daily13.gaps(day)
    if g is None:
        return None
    x = sorted(g.values())
    mid = float(np.median(x[1:]))
    if x[0] > -.03 or not (abs(mid) <= .005 if alone else mid < -.005):
        return None
    p = float(day.c[4])
    return {"side": 1, "stop": p * .9925, "take": None, "hold": 85}


def settles_today(d):
    """S&P index options that settle on this afternoon's close: Fridays and Wednesdays, Mondays from 15 Aug 2016, Tuesdays from 18 Apr 2022, Thursdays from
    11 May 2022 (Cboe's launch dates, from memory: check before a live use). Never the third Friday or the day before it."""
    w = d.weekday()
    if w == 4 and 15 <= d.day <= 21 or w == 3 and 14 <= d.day <= 20:
        return False
    return w in (2, 4) or w == 0 and d >= dt.date(2016, 8, 15) or w == 1 and d >= dt.date(2022, 4, 18) or w == 3 and d >= dt.date(2022, 5, 11)


def puts_settle(day, on=True):
    """15:00 (from research100 finds row 2): options settle this afternoon and QQQ is down from yesterday's close by half its 20-day average absolute daily
    move or more (critic, untested: the control wrongly holds third Fridays, month ends are missing): dealers who sold the puts buy their hedge back before 16:00. Buy until 15:54. on=False: the control, the same fall on other days."""
    if not _ok(day, 329, 21) or settles_today(day.date) != on:
        return None
    P = day.prev[-21:]
    usual = np.mean([abs(P[i + 1].c[-1] / P[i].c[-1] - 1) for i in range(20)])
    return _go(day, 1) if day.c[329] / P[-1].c[-1] - 1 <= -usual / 2 else None


def day_count(day):
    """09:35 (from ideas-qqq row 13): 45 calendar days before a monthly expiry new puts are sold, dealers buy: buy; 21 days before it they are bought back,
    dealers sell: sell. Until 12:00."""
    if not _ok(day, 4, 20):
        return None
    for n, side in ((45, 1), (21, -1)):
        e = day.date + dt.timedelta(n)
        if e.weekday() == 4 and 15 <= e.day <= 21:
            return _go(day, side, 145)
    return None


def sold_at_the_high(day):
    """PARENT w4-waits-for-four (failed this night, 28 Dec 2026). The same mornings: the holders do not wait for the close, their selling sits AT yesterday's
    high as resting orders, so the price above it is met by sellers: sell at 10:00 until 15:45."""
    s = waits_for_four(day)
    return _go(day, -1, 345, .005, .01) if s else None
