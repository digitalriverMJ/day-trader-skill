"""W4 card w4-midday-pause: a strong morning, a quiet midday pause, then the afternoon goes on the morning's way."""
ID = "w4-midday-pause"
WHY = ("Continuation after a pause (flag/pennant in the chart books, e.g. Edwards and Magee, 'Technical Analysis of Stock "
       "Trends'; Bulkowski's pattern statistics): when a strong move is followed by a tight, low-range rest, the "
       "rest is digestion, not reversal, and the move tends to resume. Rule: the 09:30-11:59 move (09:30 open to the 11:59 "
       "close) is at least 0.5 times the average |open-to-close| move of the previous 14 days, AND the 12:00-13:44 range "
       "is under 35% of the 09:30-11:59 range; then at the 13:45 open go the morning's way; stop 1% from the signal "
       "price ($100 risk); take capped at 1R by the lab; out at the 15:54 flat. Enters at 13:45, between the :00/:30 "
       "checks of Card 2 and O1. Honest note: 0.5 and 0.35 are bin edges from W4 study peeks 7-8 on the older years "
       "(about 15 cells), so the random-timing gate and the sealed years must judge it.")
ZMIN, MIDQ, STOP_PCT, DECIDE = 0.5, 0.35, 0.01, 254
MINUTES = list(range(150, 360))


def signal(day):
    if day.k != DECIDE or len(day.prev) < 14:
        return None
    avg = sum(abs(float(p.c[-1]) - float(p.o[0])) / float(p.o[0]) for p in day.prev[-14:]) / 14.0
    mor = float(day.c[149]) / float(day.o[0]) - 1.0
    mr = float(day.h[:150].max() - day.l[:150].min())
    md = float(day.h[150:255].max() - day.l[150:255].min())
    if avg <= 0 or mr <= 0 or abs(mor) < ZMIN * avg or md >= MIDQ * mr:
        return None
    side = 1 if mor > 0 else -1
    p = float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
