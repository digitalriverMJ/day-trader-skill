"""W4 card w4-opex-fade: on monthly option-expiry Fridays, fade the morning after the opening settlement print."""
import datetime as _dt

ID = "w4-opex-fade"
WHY = ("Source (REPORTED via the round-6 calendar research agent, search summary of the paper; full text not opened): "
       "Baltussen, Terstegge and Whelan, 'The Equity Derivative Payoff Bias': on monthly expiry days, index futures rise "
       "from Thursday's close into the Friday opening settlement print (SOQ, +18.5 bp on average, S&P E-mini ~2003-2021) "
       "and fall back by about noon; the fall-back was positive in 16 of 19 years, Sharpe ~0.8 after costs. Mechanism: "
       "hedging and settlement flows around the AM-settled index options (NDX options, the Nasdaq-100 behind QQQ, are also "
       "AM-settled on the third Friday, which is the reason it should transfer; not checked in the source). W4 can trade "
       "only the fall-back. Rule fixed from the source before any look at our data: on each monthly expiry day (third "
       "Friday of the month; the Thursday before when that Friday is Good Friday), short QQQ at the 09:35 open (after the "
       "09:34 bar), cover at the 12:00 open; stop 1% above the signal price (the source gives no stop; 1% as every W4 "
       "card); take capped at 1R by the lab. PREDICTIONS written before the test: P1 the same rule on the 2nd and 4th "
       "Fridays earns about zero (placebo); P2 the fall-back is larger on quarterly expiries (Mar, Jun, Sep, Dec) than on "
       "other months; P3 the same rule on SPY earns more than zero.")
DECIDE, HOLD = 4, 145              # fill at k=5 (09:35), out at k=150 (12:00)
MINUTES = list(range(4, 330))


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    return _dt.date(y, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def expiry_day(d):
    first = _dt.date(d.year, d.month, 1)
    third_fri = first + _dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
    if third_fri == _easter(d.year) - _dt.timedelta(days=2):
        third_fri -= _dt.timedelta(days=1)
    return d == third_fri


def signal(day):
    if day.k != DECIDE or not expiry_day(day.date):
        return None
    p = float(day.c[DECIDE])
    return {"side": -1, "stop": p * 1.01, "take": None, "hold": HOLD}
