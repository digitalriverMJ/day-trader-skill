"""Rules of idea round 4 (27 Dec 2026), fixed before any result. `mode` is "card" or a control's name. `day` holds closed bars only.
Candle rules take n, the chart size in minutes; sizes are compared on days before 1 July 2020 only (ideas5_study.py look)."""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xbars  # noqa: E402

DAILY = (dt.date(2022, 4, 18), dt.date(2022, 5, 11))                      # first Tuesday and Thursday S&P same-day options (Cboe)


def _go(day, side, stop, hold=None):
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * stop), "take": None, "hold": hold}


def capped(day, mode="card"):
    """14:00. Volume since the open under 75% of its 20-session average: go with the move since the open.
    normal: volume at 100% to 125%. early: the thin rule at 11:30, held 114 minutes."""
    k = 119 if mode == "early" else 269
    if day.k != k or len(day.prev) < 20:
        return None
    r = float(day.v[:k + 1].sum()) / (sum(float(p.v[:k + 1].sum()) for p in day.prev[-20:]) / 20)
    m = float(day.c[k]) - float(day.o[0])
    if m == 0 or not (1 <= r <= 1.25 if mode == "normal" else r < .75):
        return None
    return _go(day, 1 if m > 0 else -1, .0075, 114 if mode == "early" else None)


def two_signs(day, mode="card"):
    """11:00. QQQ 0.3% or more from yesterday's close and DIA on the other side of its own: go QQQ's way.
    same: DIA on QQQ's side. late: the card's rule at 13:30."""
    k = 239 if mode == "late" else 89
    if day.k != k or not day.prev:
        return None
    T, now = xbars.prev_sessions("DIA", day.date, 1), xbars.cut("DIA", day.date, k)
    if not T or now is None:
        return None
    q, d = float(day.c[k]) / float(day.prev[-1].c[-1]) - 1, float(now["c"][k]) / float(T[-1]["c"][-1]) - 1
    if abs(q) < .003 or q * d == 0 or (q * d < 0) == (mode == "same"):
        return None
    return _go(day, 1 if q > 0 else -1, .01)


def slicer(day, mode="card", n=5):
    """14:00. The 10:30-13:59 move is at least 30% of the path its 5-minute closes walked (other sizes: 30% x sqrt(n / 5), the same
    straightness for a random path) and no single minute made more than 15% of it. jumpy: one minute did."""
    if day.k != 269:
        return None
    a, c = float(day.o[60]), day.c[60:270]
    net, x = float(c[-1]) - a, np.concatenate([[a], c[n - 1::n]])
    path, big = float(np.abs(np.diff(x)).sum()), float(np.abs(np.diff(np.concatenate([[a], c]))).max())
    if net == 0 or path == 0 or abs(net) / path < .30 * (n / 5) ** .5 or (big > .15 * abs(net)) != (mode == "jumpy"):
        return None
    return _go(day, 1 if net > 0 else -1, .01)


def same_day_options(d):
    return d.weekday() in (0, 2, 4) or (d.weekday() == 1 and d >= DAILY[0]) or (d.weekday() == 3 and d >= DAILY[1])


def strike(day, mode="card", n=1):
    """First n-minute candle that closes 15:00-15:28 beyond the whole 09:30-14:59 range, on days when S&P options expire: go that way.
    none: Tuesdays and Thursdays before 2022, no options expiring. early: the same break 13:00-13:28 of the range before 13:00, held to 13:54."""
    s = 210 if mode == "early" else 330
    k = day.k
    if not s + n - 1 <= k <= s + 28 or (k + 1 - s) % n or same_day_options(day.date) == (mode == "none"):
        return None
    hi, lo = float(day.h[:s].max()), float(day.l[:s].min())
    side = lambda p: 1 if p > hi else -1 if p < lo else 0
    if not side(float(day.c[k])) or any(side(float(day.c[j])) for j in range(s + n - 1, k, n)):
        return None
    return _go(day, side(float(day.c[k])), .005, s + 54 - (k + 1) if mode == "early" else None)


def slow_pipe(day, mode="card"):
    """14:00. HYG down 0.15% or more since its 10:00 open while QQQ is up since its own: short. rates: TLT in HYG's place. early: read 11:30."""
    k = 119 if mode == "early" else 269
    if day.k != k:
        return None
    b = xbars.cut("TLT" if mode == "rates" else "HYG", day.date, k)
    if b is None or not float(b["o"][30]) > 0:
        return None
    if float(b["c"][k]) / float(b["o"][30]) - 1 > -.0015 or float(day.c[k]) <= float(day.o[30]):
        return None
    return _go(day, -1, .01)


def bell(day, mode="card"):
    """10:30. Yesterday's close crossed its 50-session average of closes: go the way of the cross. later: the cross was two sessions before yesterday's
    (the trade two sessions late). plain: yesterday moved more than its 20-session average move and crossed nothing: go that way."""
    if day.k != 59 or len(day.prev) < 54:
        return None
    c = [float(p.c[-1]) for p in day.prev[-54:]]
    side = lambda i: 1 if c[i] > sum(c[i - 49:i + 1]) / 50 else -1             # i counts from the oldest of the 54
    i = 51 if mode == "later" else 53
    if mode == "plain":
        mv = [abs(c[j] / c[j - 1] - 1) for j in range(33, 53)]
        if side(53) != side(52) or abs(c[53] / c[52] - 1) <= sum(mv) / 20:
            return None
        return _go(day, 1 if c[53] > c[52] else -1, .01)
    return _go(day, side(i), .01) if side(i) != side(i - 1) else None


def _vol(day, a, b):
    """Volume of bars a to b - 1 against its own 20-session average."""
    return float(day.v[a:b].sum()) / (sum(float(p.v[a:b].sum()) for p in day.prev[-20:]) / 20)


def whale(day, mode="card"):
    """13:05 (round 5). Volume 12:00-13:00 at 1.3x its average or more after a morning at 1.0x or less: go with the 12:00-13:00 move.
    normal: lunch volume 0.8x to 1.1x. early: 10:30-11:30 busy after a quiet first hour, at 11:35."""
    a, b, k = (60, 120, 124) if mode == "early" else (150, 210, 214)
    if day.k != k or len(day.prev) < 20 or _vol(day, 0, a) > 1:
        return None
    r, m = _vol(day, a, b), float(day.c[b - 1]) - float(day.o[a])
    if m == 0 or not (.8 <= r <= 1.1 if mode == "normal" else r >= 1.3):
        return None
    return _go(day, 1 if m > 0 else -1, .008)


def margin(day, mode="card"):
    """13:00 (round 5). 0.8% or more below yesterday's close at noon and yesterday closed down: short. afternoon: that fall was reached only
    after noon (changed from a control that came up once in four years, by count only, before any result). up: yesterday closed up."""
    if day.k != 209 or len(day.prev) < 2:
        return None
    y, z = float(day.prev[-1].c[-1]), float(day.prev[-2].c[-1])
    noon, now = float(day.c[149]) / y - 1, float(day.c[209]) / y - 1
    if (y < z) != (mode != "up") or y == z or not (noon > -.008 and now <= -.008 if mode == "afternoon" else noon <= -.008):
        return None
    return _go(day, -1, .01)


def road(day, mode="card"):
    """13:30 (round 5). QQQ moved 0.3% or more 12:15-13:30 on less volume than its average: go against it for 90 minutes.
    heavy: the same move on average volume or more. early: a thin 10:45-12:00 move, faded at 12:00."""
    a, k = (75, 149) if mode == "early" else (165, 239)
    if day.k != k or len(day.prev) < 20:
        return None
    m = float(day.c[k]) / float(day.o[a]) - 1
    if abs(m) < .003 or (_vol(day, a, k + 1) < 1) == (mode == "heavy"):
        return None
    return _go(day, -1 if m > 0 else 1, .005, 90)


RULES = {"whale": (whale, ("normal", "early"), (214, 124)), "margin": (margin, ("afternoon", "up"), (209,)),
         "road": (road, ("heavy", "early"), (239, 149)), "bell": (bell, ("later", "plain"), (59,)), "slow_pipe": (slow_pipe, ("rates", "early"), (269, 119)), "capped": (capped, ("normal", "early"), (269, 119)), "two_signs": (two_signs, ("same", "late"), (89, 239)),
         "slicer": (slicer, ("jumpy",), (269,)), "strike": (strike, ("none", "early"), tuple(range(210, 239)) + tuple(range(330, 359)))}
