"""Desk card desk-smooth-down: a smooth, falling first half hour -> short at 10:00. Exact mirror of w4-smooth-up. Research only."""
import numpy as _np

ID = "desk-smooth-down"
WHY = ("Jose, 26 Dec 2026 evening New York time: make it work 'for shorts aswell as longs'. The exact mirror of w4-smooth-up "
       "(commit ec08c2d), nothing else changed, one version, committed before any result. Rule: at the 09:59 close, if "
       "|09:59 close - 09:30 open| divided by the sum of the absolute 1-minute moves 09:30 to 09:59 is above its own median "
       "over the previous 60 sessions, and the 09:59 close is BELOW the 09:30 open, short at the 10:00 open; stop 1% above "
       "the signal price ($100 risk); bank at 1R; out at 15:54. PASS needs, in this order: gates G1 to G5 on the older QQQ "
       "years; at least two of SPY, IWM and DIA above zero after costs on the older years, and their average above zero; "
       "then the sealed QQQ years once (S1, S2). Known beforehand: the desk had seen that window 2's shorts did better on "
       "smooth mornings (2018-26), so this is not a fully fresh idea, and it is UNPROVEN whatever its DSR.")
STOP_PCT, K, LOOK = 0.01, 29, 60
MINUTES = list(range(K, 360))


def eff(D):
    o, c = D.o, D.c
    path = abs(float(c[0]) - float(o[0])) + float(_np.abs(_np.diff(c[:K + 1].astype(float))).sum())
    return abs(float(c[K]) - float(o[0])) / path if path > 0 else 0.0


def signal(day):
    if day.k != K or len(day.prev) < LOOK:
        return None
    if float(day.c[K]) >= float(day.o[0]):
        return None
    if eff(day) <= float(_np.median([eff(p) for p in day.prev[-LOOK:]])):
        return None
    return {"side": -1, "stop": float(day.c[K]) * (1 + STOP_PCT), "take": None, "hold": None}
