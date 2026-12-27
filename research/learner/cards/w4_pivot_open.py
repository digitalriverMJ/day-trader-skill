"""W4 card w4-pivot-open: the open's side of yesterday's pivot point sets the day's direction."""
ID = "w4-pivot-open"
WHY = ("Source (REPORTED via the German-language research agent, search summary of stock3; page not opened): DAX "
       "pivot-open bias: go long at the open if it opens above the prior day's pivot P = (high + low + close) / 3, short "
       "if below, exit at the close; reported 10 years, 2,614 trades, about 7 DAX points a trade before costs and 3-4 "
       "after. Rule fixed from the source before any look at our data: at the close of the 09:30 bar, side = sign(09:30 "
       "open - P) from yesterday's regular-session high, low and last close; fill at the 09:31 open; out at the 15:54 "
       "flat. The source gives no stop: 1% from the signal price (the stop every W4 card uses); take capped at 1R by the "
       "lab. Every day. Not the gap rules already tested (try 4 faded gaps vs the prior CLOSE only when >= 0.5%; this "
       "uses the pivot and trades every day with the open's side).")
MINUTES = list(range(0, 360))


def signal(day):
    if day.k != 0 or not day.prev:
        return None
    p = day.prev[-1]
    piv = (float(p.h.max()) + float(p.l.min()) + float(p.c[-1])) / 3.0
    o = float(day.o[0])
    if o == piv:
        return None
    side = 1 if o > piv else -1
    s = float(day.c[0])
    return {"side": side, "stop": s * (1 - side * 0.01), "take": None, "hold": None}
