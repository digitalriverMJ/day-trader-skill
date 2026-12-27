"""Rules of the choppy-day round (idea round 7, 27 Dec 2026), fixed before any look, with the critic's fixes. `day` holds closed bars only.
U = half of the average daily high-low range of the last 20 sessions, in % of the open, never under 0.4%: stop and profit cap."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xbars  # noqa: E402


def _go(day, side, hold=None):
    u = max(.004, np.mean([(d.h.max() - d.l.min()) / d.o[0] for d in day.prev[-20:]]) / 2)
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * float(u)), "take": None, "hold": hold}


def guest(day):
    """The first 15-minute move ending 10:45-13:59 that is 3 times the median for that minute (20 sessions). 30 minutes later three quarters of
    it is still there: go with it for 90 minutes."""
    k = day.k
    if not 105 <= k <= 299 or len(day.prev) < 20:
        return None
    a = np.arange(75, min(k, 269) + 1)
    m = day.c[a] / day.c[a - 15] - 1
    usual = np.median([np.abs(d.c[a] / d.c[a - 15] - 1) for d in day.prev[-20:]], axis=0)
    big = np.abs(m) >= 3 * np.maximum(usual, 1e-9)
    if not big.any() or a[big.argmax()] != k - 30:
        return None
    j = k - 45                                                                # the price the move started from
    kept, move = float(day.c[k] - day.c[j]), float(day.c[k - 30] - day.c[j])
    return _go(day, 1 if move > 0 else -1, 90) if kept / move >= .75 else None


def ticket(day):
    """10:30 at least 0.25% from the open. The first close 10:31-13:30 that has given back half of the way from the open to the day's
    furthest point: go in the 10:30 direction."""
    k = day.k
    if not 60 <= k <= 239 or len(day.prev) < 20:
        return None
    o = float(day.o[0])
    m = float(day.c[59]) / o - 1
    if abs(m) < .0025:
        return None
    s = 1 if m > 0 else -1
    far = np.maximum.accumulate(day.h - o) if s > 0 else np.maximum.accumulate(o - day.l)
    back = s * (day.c - o) <= far / 2
    return _go(day, s) if back[k] and not back[60:k].any() else None


def leftovers(day):
    """09:35. Yesterday's 15:50-16:00 move in the largest fifth of 60 sessions: against it until 10:30."""
    if day.k != 4 or len(day.prev) < 60:
        return None
    p = np.array([d.c[389] / d.c[379] - 1 for d in day.prev[-60:]])
    return _go(day, -1 if p[-1] > 0 else 1, 55) if p[-1] != 0 and abs(p[-1]) >= np.quantile(np.abs(p), .8) else None


def uninsured(day):
    """The first minute 10:30-13:59 that closes 0.5% under the highest price of the last 60 minutes: if VIXY rose less than half of what SPY's own
    fall since then usually brings (slope of hourly moves, 20 sessions), buy for 120 minutes. SPY must have fallen."""
    k = day.k
    if not 60 <= k <= 269 or len(day.prev) < 20:
        return None
    low = lambda j: float(day.c[j]) <= .995 * float(day.h[j - 59:j + 1].max())
    if not low(k) or any(low(j) for j in range(60, k)):
        return None
    j = k - 59 + int(day.h[k - 59:k + 1].argmax())
    S, V = xbars.cut("SPY", day.date, k), xbars.cut("VIXY", day.date, k)
    A, B = xbars.prev_sessions("SPY", day.date, 20), xbars.prev_sessions("VIXY", day.date, 20)
    if S is None or V is None or len(A) < 20 or len(B) < 20 or j == k:
        return None
    e = np.arange(59, 390, 60)
    hr = lambda X: np.concatenate([d["c"][e[1:]] / d["c"][e[:-1]] - 1 for d in X])
    x, y = hr(A), hr(B)
    fall, rise = float(S["c"][k] / S["c"][j]) - 1, float(V["c"][k] / V["c"][j]) - 1
    want = float((x * y).sum() / (x * x).sum()) * fall
    return _go(day, 1, 120) if fall < 0 and want > 0 and rise < want / 2 else None
