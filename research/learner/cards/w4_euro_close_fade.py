"""W4 card w4-euro-close-fade: an outsized 11:00-11:29 move fades after the European close."""
ID = "w4-euro-close-fade"
WHY = ("Invented (W4 round 8, idea 9; own reasoning, no outside source opened). Who is forced: European funds must finish "
       "their US-linked orders before the 16:30 London close (11:30 New York for most of the year); an outsized move in "
       "the half hour before it is order pressure, not news, and should partly come back once that pressure stops. "
       "Rule: if the 11:00 open -> 11:29 close move is at least 2x the 20-session average |move| over the same window, "
       "go against it at the 11:30 open; stop 0.5% from the signal price ($100 risk; 0.5% because the hold is short); "
       "take capped at 1R by the lab; out at the 13:00 open (hold 90). The 2x and 0.5% are round choices made before any "
       "look. Known flaw, kept on purpose: in the few weeks when US and UK clocks change on different dates, the London "
       "close is 12:30 New York, so the rule fires on those days without the flow behind it.")
STOP_PCT, A, B, LOOK, MULT, HOLD = 0.005, 90, 119, 20, 2.0, 90
MINUTES = [B]


def signal(day):
    if day.k != B or len(day.prev) < LOOK:
        return None
    av = sum(abs(float(p.c[B]) / float(p.o[A]) - 1.0) for p in day.prev[-LOOK:]) / LOOK
    mv = float(day.c[B]) / float(day.o[A]) - 1.0
    if av <= 0 or abs(mv) < MULT * av:
        return None
    side, p = (-1 if mv > 0 else 1), float(day.c[B])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": HOLD}
