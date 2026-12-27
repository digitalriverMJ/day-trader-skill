"""W4 card w4-monthend-rebal: on the last trading day of the month, trade against the month's move in the afternoon."""
import datetime as _dt

ID = "w4-monthend-rebal"
WHY = ("Invented (W4 round 8, idea 6; own reasoning, no outside source opened, so no citation). Who is forced: balanced, "
       "pension and target-date funds must bring their stock weight back to target at month end; after a strong (weak) "
       "month they sell (buy) stocks, much of it into the last afternoon and the close. Rule: on the last weekday of the "
       "month, if the 12:59 close is above (below) the previous month's last close, go short (long) at the 13:00 open; "
       "stop 1% from the signal price ($100 risk); take capped at 1R by the lab; out at the 15:54 flat. No threshold. "
       "Known gap, kept on purpose: when the last weekday is a market holiday the month is skipped.")
STOP_PCT, DECIDE = 0.01, 209
MINUTES = [DECIDE]


def last_weekday(d):
    n = d + _dt.timedelta(days=1)
    while n.weekday() >= 5:
        n += _dt.timedelta(days=1)
    return n.month != d.month


def signal(day):
    if day.k != DECIDE or not day.prev or not last_weekday(day.date):
        return None
    ref = None
    for p in reversed(day.prev):
        if (p.date.year, p.date.month) != (day.date.year, day.date.month):
            ref = float(p.c[-1])
            break
    if ref is None:
        return None
    r = float(day.c[DECIDE]) / ref - 1.0
    if r == 0:
        return None
    side, p = (-1 if r > 0 else 1), float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
