"""W4 card w4-tom-long: turn-of-the-month long (the days around month end and start)."""
import datetime as _dt

ID = "w4-tom-long"
WHY = ("McConnell and Xu (2008, Financial Analysts Journal, 'Equity returns at the turn of the month'): US large-cap "
       "returns concentrate on trading days -1 to +3 around the month turn (0.15% a day vs 0.01% on other days, t 7.8, "
       "1926-2005, holding out of sample after 1987), linked to month-end pay and fund flows. Rule: on the last trading "
       "day of a month and the first 3 trading days of the next, buy QQQ at the 09:31 open (after the 09:30 bar), stop 1% "
       "below the signal price ($100 risk), take capped at 1R by the lab, out at the 15:54 flat. Days are known in "
       "advance from the calendar (weekends, Memorial Day, Good Friday). Long only. Fixed from the paper, nothing tuned.")
STOP_PCT = 0.01
MINUTES = list(range(0, 360))


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    return _dt.date(y, mo, (h + l - 7 * m + 114) % 31 + 1)


def _closed(d):
    if d.weekday() >= 5:
        return True
    if d == _easter(d.year) - _dt.timedelta(days=2):
        return True                                            # Good Friday
    if d.month == 5 and d.weekday() == 0 and d.day >= 25:
        return True                                            # Memorial Day
    return False


def _last_of_month(d):
    x = d + _dt.timedelta(days=1)
    while x.month == d.month:
        if not _closed(x):
            return False
        x += _dt.timedelta(days=1)
    return True


def signal(day):
    if day.k != 0:
        return None
    d = day.date
    n_before = sum(1 for p in day.prev[-5:] if p.date.month == d.month and p.date.year == d.year)
    if not (_last_of_month(d) or n_before < 3):
        return None
    p = float(day.c[0])
    return {"side": 1, "stop": p * (1 - STOP_PCT), "take": None, "hold": None}
