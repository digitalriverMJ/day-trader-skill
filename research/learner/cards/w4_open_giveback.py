"""W4 card w4-open-giveback: a strong first five minutes that is fully given back by 10:29 is traded the other way."""
ID = "w4-open-giveback"
WHY = ("Invented (W4 round 8, idea 1; own reasoning, no outside source opened). Who is forced: traders who bought (sold) a "
       "strong opening drive are under water once price is back through the 09:30 open; their stops and give-up exits "
       "come through the late morning, and the drive's information is shown to be wrong. Reported support only (search "
       "snippet, SMB 'First Ticks - Wrong Ticks', ES 1997-, 3,195 days): failed drives trade back through the open in 84% "
       "of cases. Rule: impulse exactly as w4-open-impulse (|09:30 open -> 09:34 close| >= the 20-session average of the "
       "same); if the 10:29 close is on the OTHER side of the 09:30 open from the impulse, go against the impulse at the "
       "10:30 open; stop 1% from the signal price ($100 risk); take capped at 1R by the lab; out at the 15:54 flat. "
       "Honest flag: while w4-open-impulse is live, this card's trade offsets the impulse trade on these days, so together "
       "they act like an early exit of the impulse card. It is tested as a card on its own; the desk and Jose decide "
       "whether that is allowed.")
STOP_PCT, IMP, DECIDE, LOOK = 0.01, 4, 59, 20
MINUTES = [DECIDE]


def signal(day):
    if day.k != DECIDE or len(day.prev) < LOOK:
        return None
    av = sum(abs(float(p.c[IMP]) / float(p.o[0]) - 1.0) for p in day.prev[-LOOK:]) / LOOK
    o = float(day.o[0])
    mv = float(day.c[IMP]) / o - 1.0
    if av <= 0 or mv == 0 or abs(mv) < av:
        return None
    imp = 1 if mv > 0 else -1
    now = float(day.c[DECIDE]) / o - 1.0
    if now * imp >= 0:
        return None
    side, p = -imp, float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
