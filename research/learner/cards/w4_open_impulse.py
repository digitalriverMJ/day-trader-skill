"""W4 card w4-open-impulse: a strong first five minutes sets the day's direction."""
ID = "w4-open-impulse"
WHY = ("Opening price discovery: the first minutes absorb the overnight order flow, and an unusually strong first move "
       "shows one-sided demand that keeps arriving through the day (opening-drive idea in Crabel 1990, 'Day Trading "
       "with Short Term Price Patterns and Opening Range Breakout'; information diffusion, Hong and Stein 1999). Rule: "
       "if the 09:34 close is away from the 09:30 open by at least the average |09:30 open -> 09:34 close| move of the "
       "previous 20 sessions, go that way at the 09:35 open; stop 1% from the signal price ($100 risk); take capped at "
       "1R by the lab; out at the 15:54 flat. Enters before the 10:00 checks of Card 2 and O1; Card 46's opening-range "
       "stops arm only after narrow-range days and use a stretch from the open, not a 5-minute impulse. The 1% stop is "
       "the same as every W4 card so far; the 1x threshold is the plainest choice. Studied in W4 peeks 9-10 on the older "
       "years (21 cells + 2 stops), so the random-timing gate and the sealed years must judge it.")
STOP_PCT, DECIDE, LOOK = 0.01, 4, 20
MINUTES = list(range(4, 360))


def signal(day):
    if day.k != DECIDE or len(day.prev) < LOOK:
        return None
    av = sum(abs(float(p.c[DECIDE]) / float(p.o[0]) - 1.0) for p in day.prev[-LOOK:]) / LOOK
    mv = float(day.c[DECIDE]) / float(day.o[0]) - 1.0
    if av <= 0 or mv == 0 or abs(mv) < av:
        return None
    side = 1 if mv > 0 else -1
    p = float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
