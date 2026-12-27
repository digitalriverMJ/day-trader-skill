"""W4 card w4-pm-false-break: an afternoon break of the day's range that fails within 15 minutes is traded back."""
ID = "w4-pm-false-break"
WHY = ("Invented (W4 round 8, idea 14; own reasoning; Turtle Soup (Connors and Raschke 1995) is a cousin, rules not "
       "opened). Who is forced: traders who buy (sell) a new high (low) of the day late in the session are trapped once "
       "price closes back inside, and with the close near they cannot wait for it to come back. Rule: the level is the "
       "high and low of 09:30-13:29. The FIRST 1-minute close beyond either level at or after 13:30 is the break; if "
       "within the next 15 bars a 1-minute close is back inside that level, go against the break at the next open (no "
       "entry decided after the 15:15 close); stop 1% from the signal price ($100 risk); take capped at 1R by the lab; "
       "out at the 15:54 flat. One trade a day. The 15 bars are a round choice made before any look.")
STOP_PCT, START, LAST, WIN = 0.01, 240, 345, 15
MINUTES = list(range(START + 1, LAST + 1))


def signal(day):
    k = day.k
    if k <= START or k > LAST:
        return None
    hi, lo = float(day.h[:START].max()), float(day.l[:START].min())
    c = day.c
    j = None
    for i in range(START, k):
        if c[i] > hi or c[i] < lo:
            j = i
            break
    if j is None or k - j > WIN:
        return None
    d = 1 if c[j] > hi else -1
    for m in range(j + 1, k + 1):
        back = c[m] < hi if d == 1 else c[m] > lo
        if back:
            if m != k:
                return None
            side, p = -d, float(c[k])
            return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
    return None
