"""Shared logic for the CALL FAMILY cards (W4, 27 Dec 2026; Jose: "the prediction maths model to predict long or short
days with jb-1", then "also with the other cards"). Fixed before any look. Template, identical for every parent signal:
on a SMOOTH morning (w4-smooth-up's definition), take the FIRST parent signal decided on a bar that closed at 10:00 or
later (bar index >= 29) that goes the same way as the 10:00 day call (daycall.py, walk-forward; forecast >= 0 = LONG);
enter at the next open; stop 1% from the signal price; bank at 1R (lab cap); out at the 15:54 flat; no entry decided
after 15:29; one trade a day; longs and shorts by the same mirrored rule.
mode: "call" (the cards), "none" (control: any side, smooth mornings), "morning" (control: the 09:30-10:00 direction
instead of the call, smooth mornings)."""
import datetime as _dt
import json as _json
import os as _os
import sys as _sys

import numpy as _np

HERE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, HERE)
K, LOOK, STOP = 29, 60, 0.01
_TAB, _CACHE = {}, {}


def table():
    if not _TAB:
        import lab
        cache = _os.path.join(lab.OUT, "daycall_calls.json")
        if not _os.path.exists(cache):
            import credibility as C
            import daycall as DC
            rows = DC.clues("QQQ", {m: C.load(m, lab.DATA) for m in C.MK})
            F = DC.calls(rows)[0]
            _json.dump({str(r[1]): float(f) for r, f in zip(rows, F) if f == f}, open(cache, "w"))
        _TAB.update({_dt.date.fromisoformat(d): f for d, f in _json.load(open(cache)).items()})
    return _TAB


def eff(D):
    o, c = D.o, D.c
    path = abs(float(c[0]) - float(o[0])) + float(_np.abs(_np.diff(c[:K + 1].astype(float))).sum())
    return abs(float(c[K]) - float(o[0])) / path if path > 0 else 0.0


def smooth(day):
    return eff(day) > float(_np.median([eff(p) for p in day.prev[-LOOK:]]))


# ------------------------------------------------------------------ parent signals: f(day, i) -> +1, -1 or 0 on closed bar i
def jb1(day, i):
    """JB-1 (research/jb1_bb.py): close outside 20-close Bollinger bands (2 population sd) with the middle band moving that way."""
    c = day.c
    if i < 20:
        return 0
    w, v = c[i - 19:i + 1].astype(float), c[i - 20:i].astype(float)
    m, s, mp = w.mean(), w.std(), v.mean()
    return 1 if (c[i] > m + 2 * s and m > mp) else -1 if (c[i] < m - 2 * s and m < mp) else 0


def _sigma(day):
    """Card 2 / O1 noise band sigma per bar index: mean |close / open - 1| at that bar over the previous 14 sessions."""
    key = ("sig", day.date)
    if key not in _CACHE:
        P = day.prev[-14:]
        _CACHE[key] = _np.mean([_np.abs(p.c.astype(float) / float(p.o[0]) - 1.0) for p in P], axis=0)
    return _CACHE[key]


def _vwap(day, i):
    v = day.v[:i + 1].astype(float)
    tp = (day.h[:i + 1] + day.l[:i + 1] + day.c[:i + 1]).astype(float) / 3.0
    return float((tp * v).sum() / v.sum()) if v.sum() > 0 else float(day.c[i])


def _band(day, i, use_vwap):
    if (i + 1) % 30 != 0 or len(day.prev) < 14:          # checks on the bars closing at 10:00, 10:30, ... 15:30
        return 0
    s = float(_sigma(day)[i])
    o, pc, c = float(day.o[0]), float(day.prev[-1].c[-1]), float(day.c[i])
    ub, lb = max(o, pc) * (1 + s), min(o, pc) * (1 - s)
    side = 1 if c > ub else -1 if c < lb else 0
    if side and use_vwap and not (side * (c - _vwap(day, i)) > 0):
        side = 0
    return side


def card2(day, i):
    """Card 2 (i2-noise-band-qqq): 14-day noise band (Zarattini, Aziz, Barbon) AND the same side of VWAP, half-hour checks."""
    return _band(day, i, True)


def o1(day, i):
    """O1 (v-qqq-o1): Card 2's band without VWAP, same half-hour checks."""
    return _band(day, i, False)


def card46(day, i):
    """Card 46 (i46-narrow-range-orb-qqq): armed after an NR4, NR7 or inside day; bands = open +/- 10-day stretch
    (mean of min(high - open, open - low)); a bar touching the upper band = long, the lower = short, both = no signal;
    entries only on bars that start before 10:30 (index <= 59)."""
    if i > 59 or len(day.prev) < 10:
        return 0
    key = ("c46", day.date)
    if key not in _CACHE:
        P = [(float(p.o[0]), float(p.h.max()), float(p.l.min())) for p in day.prev[-10:]]
        rng = [h - l for _, h, l in P]
        y = rng[-1]
        armed = y <= min(rng[-4:]) or y <= min(rng[-7:]) or (P[-1][1] <= P[-2][1] and P[-1][2] >= P[-2][2])
        st = sum(min(h - o, o - l) for o, h, l in P) / 10.0
        _CACHE[key] = (armed and st > 0, float(day.o[0]) + st, float(day.o[0]) - st)
    ok, up, dn = _CACHE[key]
    if not ok:
        return 0
    hu, hd = day.h[i] >= up, day.l[i] <= dn
    return 0 if (hu and hd) else 1 if hu else -1 if hd else 0


def want(day, mode):
    """The side this day allows, or None."""
    if len(day.prev) < LOOK or not smooth(day):
        return None
    if mode == "none":
        return 0
    if mode == "morning":
        m = float(day.c[K]) - float(day.o[0])
        return None if m == 0 else (1 if m > 0 else -1)
    f = table().get(day.date)
    return None if f is None else (1 if f >= 0 else -1)


def signal(day, parent, mode="call"):
    k = day.k
    if k < K or k >= 360:
        return None
    w = want(day, mode)
    if w is None:
        return None
    for i in range(K, k):                                  # the day's one trade went to an earlier signal
        s = parent(day, i)
        if s and (w == 0 or s == w):
            return None
    s = parent(day, k)
    if not s or (w and s != w):
        return None
    p = float(day.c[k])
    return {"side": s, "stop": p * (1 - s * STOP), "take": None, "hold": None}
