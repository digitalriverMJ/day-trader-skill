"""NYSE trading days by rule, 2016 on (known in advance, so a card may use them). Early closes count as trading days."""
import datetime as dt
import functools

D1 = dt.timedelta(days=1)
SPECIAL = {dt.date(2018, 12, 5), dt.date(2025, 1, 9)}          # national days of mourning, announced days before


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * l) // 451
    return dt.date(y, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def _nth(y, m, wd, n):
    d = dt.date(y, m, 1)
    return d + dt.timedelta(days=(wd - d.weekday()) % 7 + 7 * (n - 1))


@functools.lru_cache(None)
def holidays(y):
    last_mon = dt.date(y, 5, 31)
    while last_mon.weekday():
        last_mon -= D1
    H = {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - 2 * D1, last_mon, _nth(y, 9, 0, 1), _nth(y, 11, 3, 4)}
    for m, d in [(1, 1), (7, 4), (12, 25)] + ([(6, 19)] if y >= 2022 else []):
        x = dt.date(y, m, d)
        if x.weekday() == 5 and (m, d) == (1, 1):
            continue                                            # New Year on a Saturday is not made up
        H.add(x - D1 if x.weekday() == 5 else x + D1 if x.weekday() == 6 else x)
    return H


def is_open(d):
    return d.weekday() < 5 and d not in holidays(d.year) and d not in SPECIAL


@functools.lru_cache(None)
def month(y, m):
    d, out = dt.date(y, m, 1), []
    while d.month == m:
        if is_open(d):
            out.append(d)
        d += D1
    return out


def place(d):
    """(trading day of the month from 1, trading days left after it)."""
    M = month(d.year, d.month)
    i = M.index(d)
    return i + 1, len(M) - 1 - i


def expiry(y, m):
    """Monthly option expiry: the third Friday, or the last trading day before it when that Friday is a holiday."""
    d = _nth(y, m, 4, 3)
    while not is_open(d):
        d -= D1
    return d


def from_expiry(d):
    """Trading days from the nearest month's expiry: 0 on the day, +1 the next trading day, -1 the one before."""
    M = month(d.year, d.month)
    return M.index(d) - M.index(expiry(d.year, d.month))
