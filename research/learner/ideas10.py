"""Rules of idea round 10 (28 Dec 2026), fixed before any look: failed ideas repaired (MENDED, each names its parent) and new ones. `day` holds
closed bars only; other funds through xbars.py (cut at the same minute), big stocks through morning30.py, hours before 09:30 through early().
Unless said otherwise the stop is half of the average daily range of the last 20 sessions (0.4% at least), profit is banked at 1R, out at 15:54."""
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ideas9 as I9  # noqa: E402
import lab  # noqa: E402
import morning30 as M  # noqa: E402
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


# ------------------------------------------------------------------------------------------------ mended
def late_extreme(day):
    """PARENT w4-pm-bigday-follow. At 13:00 QQQ is 1% or more from yesterday's close; the first 13:01-15:00 close beyond the day's high (up day) or
    low (down day) as it stood at 13:00: go with it."""
    k = day.k
    if not 210 <= k <= 329 or len(day.prev) < 20:
        return None
    r = float(day.c[209]) / float(day.prev[-1].c[-1]) - 1
    if abs(r) < .01:
        return None
    s = 1 if r > 0 else -1
    edge = day.h[:210].max() if s > 0 else day.l[:210].min()
    out = s * (day.c[210:] - edge) > 0
    return _go(day, s) if out[-1] and not out[:-1].any() else None


def half_back(day):
    """At 13:30: the 10:30 side (+1/-1) if 10:30 was 0.25% or more from the open and, at 13:30, half or more of the way to the furthest point is given
    back; and the share of the day's volume that traded at prices now losing for that side."""
    o = float(day.o[0])
    m = float(day.c[59]) / o - 1
    if abs(m) < .0025:
        return None
    s = 1 if m > 0 else -1
    far = float(day.h[:240].max() - o) if s > 0 else float(o - day.l[:240].min())
    if s * (float(day.c[239]) - o) > far / 2:
        return None
    p, v = (day.h[:240] + day.l[:240] + day.c[:240]) / 3, day.v[:240]
    return s, float(v[s * (p - float(day.c[239])) > 0].sum() / v.sum())


def trapped(day):
    """PARENT w4-half-ticket. half_back() and two thirds or more of the day's volume is losing for the morning's side: go AGAINST that side."""
    x = half_back(day) if _ok(day, 239, 20) else None
    return _go(day, -x[0]) if x and x[1] >= 2 / 3 else None


def fund_door(day):
    """PARENT w4-tourists. 10:00: QQQ's share of dollar volume against the 13 stocks, over its own 20-day average, in the top 12 of 60 sessions, and QQQ
    below its open: sell."""
    if not _ok(day, 29, 80) or not day.c[29] < day.o[0]:
        return None
    x = [I9.share(day, d.date) for d in day.prev[-80:]] + [I9.share(day)]
    if None in x:
        return None
    x = np.array(x)
    z = np.array([x[i] / x[i - 20:i].mean() for i in range(20, 81)])
    return _go(day, -1) if (z[:60] >= z[60]).sum() < 12 else None


def even_selling(day):
    """PARENT w4-one-conductor (too few signals). 10:00: the 13 stocks busier than usual on average, their multiples more even than the 60-session
    median, and QQQ below its open: sell."""
    if not _ok(day, 29, 80) or not day.c[29] < day.o[0]:
        return None
    u = I9.uneven(day)
    return _go(day, -1) if u is not None and u[1][-1] > 1 and u[0][-1] < np.median(u[0][:-1]) else None


def night_swap(day):
    """PARENT w4-insurance. 09:35: VIXY's move since yesterday's close that SPY's does not explain (60 sessions) is among the 6 highest: sell until 12:00."""
    if not _ok(day, 4, 61):
        return None
    a, b = _night(day, "VIXY", 4, 60), _night(day, "SPY", 4, 60)
    if a is None or b is None:
        return None
    s, i = np.polyfit(b[0], a[0], 1)
    e = a[0] - (s * b[0] + i)
    return _go(day, -1, 145) if (e >= a[1] - (s * b[1] + i)).sum() < 6 else None


def raw_fear(day):
    """PARENT w4-insurance (its raw control did better). 11:31: QQQ up since the open and VIXY up too: sell."""
    if not _ok(day, 120, 20) or not day.c[120] > day.o[0]:
        return None
    b = xbars.cut("VIXY", day.date, 120)
    return _go(day, -1) if b is not None and b["c"][120] > b["o"][0] else None


def wild_breakout(day):
    """PARENT w4-williams-vb. The first 09:31-10:29 close beyond the open +/- half of yesterday's range, only when the average range of the last 20
    sessions is above its median of the last 250: go with it. Stop at the open, as in the parent."""
    k = day.k
    if not 1 <= k <= 59 or len(day.prev) < 120:
        return None
    y, o, c = day.prev[-1], float(day.o[0]), day.c
    out = np.abs(c - o) >= .5 * float(y.h.max() - y.l.min())
    if not out[-1] or out[:-1].any():
        return None
    g = np.array([(d.h.max() - d.l.min()) / d.o[0] for d in day.prev[-250:]])
    g = np.convolve(g, np.ones(20) / 20, "valid")
    return {"side": 1 if c[k] > o else -1, "stop": o, "take": None, "hold": None} if g[-1] > np.median(g) else None


def rate_shock(day):
    """PARENT w4-stock-bond. 09:35: TLT down since yesterday's close by its 20-day average absolute move or more, QQQ opened below yesterday's close: sell."""
    if not _ok(day, 4, 21) or _new_month(day) or not day.o[0] < day.prev[-1].c[-1]:
        return None
    t = _night(day, "TLT", 4, 20)
    return _go(day, -1) if t is not None and t[1] <= -np.abs(t[0]).mean() else None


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


def night_buyers(day):
    """PARENT lines-false-break. 09:45: more trading before the open than its 20-day average, at an average price above yesterday's close, and QQQ now
    below that average price: sell until 12:00."""
    if not _ok(day, 14, 20):
        return None
    e, P = early(day.date), [early(d.date) for d in day.prev[-20:]]
    if e is None or None in P:
        return None
    return _go(day, -1, 135) if e[0] > np.mean([x[0] for x in P]) and e[1] > day.prev[-1].c[-1] and day.c[14] < e[1] else None


# ------------------------------------------------------------------------------------------------ new
def _place(d):
    """Where a day closed in its range, 0 low to 1 high."""
    r = float(d.h.max() - d.l.min())
    return .5 if r <= 0 else float(d.c[-1] - d.l.min()) / r


def spent_bell(day):
    """09:35: yesterday closed in the bottom fifth of its range: sell until 12:00 (the dip buyers have all bought at the bell)."""
    return _go(day, -1, 145, .005, .01) if _ok(day, 4, 20) and _place(day.prev[-1]) <= .2 else None


def waits_for_four(day):
    """10:00: one of the last 3 days closed in the bottom fifth of its range and QQQ is above yesterday's high: buy until 15:45."""
    if not _ok(day, 29, 20) or not day.c[29] > day.prev[-1].h.max() or min(_place(d) for d in day.prev[-3:]) > .2:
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


def no_leaners(day):
    """10:00: HYG closed yesterday below the average of its last 60 closes: go the way QQQ moved since 09:30."""
    if not _ok(day, 29, 20) or day.c[29] == day.o[0]:
        return None
    P = xbars.prev_sessions("HYG", day.date, 60)
    if len(P) < 60 or not P[-1]["c"][-1] < np.mean([p["c"][-1] for p in P]):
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
