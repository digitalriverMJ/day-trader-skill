"""W4 card w4-smooth-up: a smooth, rising first half hour -> buy at 10:00 (no day call)."""
import numpy as _np

ID = "w4-smooth-up"
WHY = ("Jose's ask (27 Dec, via the desk): 'long, long days with low choppy waves'. FOUND ON W4's OLDER YEARS (round 9, "
       "control b of try 31), so those years cannot confirm it; judged on SPY, IWM and DIA older years, then the sealed "
       "QQQ years once, and labelled UNPROVEN whatever its DSR. Rule (same smooth definition as w4-smooth-long, no "
       "variants): at the 09:59 close, if |09:59 close - 09:30 open| divided by the sum of the absolute 1-minute moves "
       "09:30 to 09:59 (first term |09:30 close - 09:30 open|) is above its own median over the previous 60 sessions, "
       "and the 09:59 close is above the 09:30 open, buy at the 10:00 open; stop 1% below the signal price ($100 risk); "
       "bank at 1R (lab cap); out at the 15:54 flat. Long only. Why it might work: a steady one-way morning means "
       "patient buyers working orders, not a few bursts, and such orders tend to keep coming.")
STOP_PCT, K, LOOK = 0.01, 29, 60
MINUTES = list(range(K, 360))


def eff(D):
    o, c = D.o, D.c
    path = abs(float(c[0]) - float(o[0])) + float(_np.abs(_np.diff(c[:K + 1].astype(float))).sum())
    return abs(float(c[K]) - float(o[0])) / path if path > 0 else 0.0


def signal(day):
    if day.k != K or len(day.prev) < LOOK:
        return None
    if float(day.c[K]) <= float(day.o[0]):
        return None
    if eff(day) <= float(_np.median([eff(p) for p in day.prev[-LOOK:]])):
        return None
    p = float(day.c[K])
    return {"side": 1, "stop": p * (1 - STOP_PCT), "take": None, "hold": None}
