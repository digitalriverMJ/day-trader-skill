"""W4 card w4-pm-bigday-follow: on a big day, follow the move from 13:00 to the flat."""
ID = "w4-pm-bigday-follow"
WHY = ("Invented (W4 round 8, idea 17; own reasoning, no outside source opened for this rule). Who is forced: "
       "volatility-target funds cut (add) exposure when a big down (up) day raises their volatility estimate, and "
       "leveraged ETFs must buy into up days and sell into down days before the close; big desks spread these orders "
       "over the afternoon, not only the last half hour. Rule: if the 12:59 close is at least 1.0% away from the previous "
       "session's last close, go that way at the 13:00 open; stop 1% from the signal price ($100 risk); take capped at 1R "
       "by the lab; out at the 15:54 flat. Different from try 15 (w4-lateday-mom: signal to 15:29, entry 15:30): earlier "
       "entry, fixed 1.0% threshold. The 1.0% is a round choice made before any look.")
STOP_PCT, DECIDE, MOVE = 0.01, 209, 0.01
MINUTES = list(range(DECIDE, 360))   # 27 Dec: was [DECIDE], which made the G4 copies identical (desk catch); rule unchanged


def signal(day):
    if day.k != DECIDE or len(day.prev) < 1:
        return None
    r = float(day.c[DECIDE]) / float(day.prev[-1].c[-1]) - 1.0
    if abs(r) < MOVE:
        return None
    side, p = (1 if r > 0 else -1), float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
