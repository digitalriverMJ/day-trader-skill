"""Rules of the creation round (idea round 6, 27 Dec 2026), fixed before any result. `day` holds closed bars only. All stops 0.75%, out at 15:54.
Changes made on the critic's word, before any look: losers 0.5 -> 0.35 (trade count only), loud minutes judged against that minute's usual size."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xbars  # noqa: E402

STOP, _Z = .0075, {}


def _go(day, side):
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * STOP), "take": None, "hold": None}


def losers(day):
    """11:00. Share of the last two sessions' volume traded above a price: up by 0.35 or more from today's open to now -> short."""
    if day.k != 89 or len(day.prev) < 2:
        return None
    p = np.concatenate([(d.h + d.l + d.c) / 3 for d in day.prev[-2:]])
    v = np.concatenate([d.v for d in day.prev[-2:]])
    above = lambda x: float(v[p > x].sum() / v.sum())
    return _go(day, -1) if above(float(day.c[89])) - above(float(day.o[0])) >= .35 else None


def quiet(day):
    """11:31. Of the 115 one-minute returns 09:36-11:30 drop the 11 largest against that minute's usual size (20 sessions). If the rest adds up
    to the opposite sign of all of them: go the way of the rest."""
    if day.k != 120 or len(day.prev) < 20:
        return None
    ret = lambda d: d.c[6:121] / d.c[5:120] - 1
    r, usual = ret(day), np.mean([np.abs(ret(d)) for d in day.prev[-20:]], axis=0)
    rest = np.delete(r, np.argsort(-np.abs(r) / np.maximum(usual, 1e-9), kind="stable")[:11]).sum()
    return _go(day, 1 if rest > 0 else -1) if rest * r.sum() < 0 else None


def board(day):
    """SPY, QQQ, DIA and IWM not all on one side of yesterday's closes at any minute 09:35-10:00; the first minute 10:00-14:30 that puts all four
    on one side -> that way."""
    k = day.k
    if not 30 <= k <= 300 or not day.prev:
        return None
    S = [np.sign(day.c[5:] / float(day.prev[-1].c[-1]) - 1)]
    for s in ("SPY", "DIA", "IWM"):
        y, b = xbars.prev_sessions(s, day.date, 1), xbars.cut(s, day.date, k)
        if not y or b is None:
            return None
        S.append(np.sign(b["c"][5:] / float(y[-1]["c"][-1]) - 1))
    t = np.sum(S, axis=0)
    return _go(day, 1 if t[-1] > 0 else -1) if abs(t[-1]) == 4 and not (np.abs(t[:-1]) == 4).any() else None


def _echo(d, prev):
    """How much busier the minute after a rising minute is than the minute after a falling one, 09:30-10:59, in standard errors."""
    v = np.log(np.maximum(d.v[:90], 1) / np.maximum(np.mean([p.v[:90] for p in prev], axis=0), 1))
    s = np.sign(np.diff(np.concatenate([[d.o[0]], d.c[:89]])))
    a, b = v[1:][s > 0], v[1:][s < 0]
    if len(a) < 10 or len(b) < 10:
        return None
    return float((a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def echo(day):
    """11:00. Today's echo less its average of the last 20 sessions: +1 or more -> buy, -1 or less -> short."""
    if day.k != 89 or len(day.prev) < 40:
        return None
    P, Z = day.prev, []
    for i in range(len(P) - 20, len(P)):
        key = (P[i].date, float(P[i].o[0]))
        if key not in _Z:
            _Z[key] = _echo(P[i], P[i - 20:i])
        Z.append(_Z[key])
    z, Z = _echo(day, P[-20:]), [x for x in Z if x is not None]
    if z is None or len(Z) < 15 or abs(z - np.mean(Z)) < 1:
        return None
    return _go(day, 1 if z > np.mean(Z) else -1)


def insurance(day):
    """11:31. The part of VIXY's move since the open that QQQ's does not explain (60 sessions, same window), beyond 1.645: dear -> short, cheap -> buy."""
    if day.k != 120 or len(day.prev) < 60:
        return None
    b, V = xbars.cut("VIXY", day.date, 120), xbars.prev_sessions("VIXY", day.date, 60)
    if b is None or len(V) < 60 or V[0]["c"] is None:
        return None
    q = np.array([d.c[120] / d.o[0] - 1 for d in day.prev[-60:]])
    x = np.array([d["c"][120] / d["o"][0] - 1 for d in V])
    r = float(np.corrcoef(q, x)[0, 1])
    zq = (float(day.c[120] / day.o[0]) - 1 - q.mean()) / q.std(ddof=1)
    zx = (float(b["c"][120] / b["o"][0]) - 1 - x.mean()) / x.std(ddof=1)
    e = (zx - r * zq) / (1 - r * r) ** .5
    return _go(day, -1 if e > 0 else 1) if abs(e) >= 1.645 else None
