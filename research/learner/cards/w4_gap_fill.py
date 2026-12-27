"""W4 card w4-gap-fill: fade a large opening gap toward the previous close."""
ID = "w4-gap-fill"
WHY = ("Overnight vs intraday 'tug of war' (Lou, Polk and Skouras, 2019, JFE, 'A tug of war: overnight versus intraday "
       "expected returns'; Berkman et al. 2012 on opening price pressure): overnight moves in US equities tend to be "
       "partly reversed during the session. Rule: if QQQ opens at least 0.5% away from the previous session's close, "
       "trade toward that close at the 09:31 open (short after a gap up, long after a gap down); take = the previous "
       "close (the gap fill, capped at 1R by the lab); stop 1% from the signal price on the far side ($100 risk); out at "
       "the 15:54 flat. 0.5% and 1% fixed before the test.")
GAP = 0.005
STOP_PCT = 0.01
MINUTES = list(range(0, 360))


def signal(day):
    if day.k != 0 or not day.prev:
        return None
    pc = float(day.prev[-1].c[-1])
    g = float(day.o[0]) / pc - 1.0
    if abs(g) < GAP:
        return None
    side = -1 if g > 0 else 1
    p = float(day.c[0])
    if side * (pc - p) <= 0:
        return None                      # already filled during the first minute
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": pc, "hold": None}
