"""W4 card w4-gap-confirm: go with an opening gap once the first hour confirms it (trend family)."""
ID = "w4-gap-confirm"
WHY = ("Idea: an overnight gap is usually partly given back (Lou, Polk and Skouras 2019; W4 try 4), but when the first "
       "trading hour moves the SAME way as the gap, informed demand is still arriving and the rest of the day tends to "
       "continue (information-flow and slow-diffusion view, Hong and Stein 1999). Rule: if QQQ opened at least 0.35% "
       "away from the previous close AND the 10:29 close is on the same side of the 09:30 open as the gap, enter in that "
       "direction at the 10:30 open; stop 1% from the signal price ($100 risk); take capped at 1R by the lab; out at the "
       "15:54 flat. Honest note: the 0.35% and the agree condition came from W4 study peeks 3-4 on the older years "
       "(about 60 cells looked at in peeks 1-4), so the lab's random-timing gate and the sealed years must judge it.")
GAP, STOP_PCT, DECIDE = 0.0035, 0.01, 59
MINUTES = list(range(59, 360))


def signal(day):
    if day.k != DECIDE or not day.prev:
        return None
    pc = float(day.prev[-1].c[-1])
    g = float(day.o[0]) / pc - 1.0
    f = float(day.c[DECIDE]) / float(day.o[0]) - 1.0
    if abs(g) < GAP or g * f <= 0:
        return None
    side = 1 if g > 0 else -1
    p = float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
