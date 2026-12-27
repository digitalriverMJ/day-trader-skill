"""W4 card w4-imom-firsthalf: market intraday momentum (the first half hour points the way for the last half hour)."""
ID = "w4-imom-firsthalf"
WHY = ("Gao, Han, Li and Zhou (2018, Journal of Financial Economics, 'Market intraday momentum'): the S&P 500 ETF's "
       "return from the previous close to 10:00 predicts the sign of its return in the last half hour, explained by "
       "late-informed and rebalancing traders. Rule: at the close of the 15:29 bar, go the way QQQ moved from the "
       "previous session's last close to the 09:59 bar's close; in at the 15:30 open, out at the 15:54 flat (the lab "
       "cannot hold to 16:00). Stop 0.4% from the signal price ($100 risk); take capped at 1R by the lab. "
       "Not the same entry rule as any other window: Lag-1 also enters at 15:30 but decides from a volatility-flow "
       "signal of SPY daily closes, not from the morning's move. One try, nothing tuned.")
STOP_PCT = 0.004
DECIDE = 359                      # the 15:29 bar has closed: fill at the 15:30 open
MINUTES = list(range(30, 360))    # the minutes the random-timing copies may use (after the first half hour)


def signal(day):
    if day.k != DECIDE or not day.prev or day.k < 29:
        return None
    pc = float(day.prev[-1].c[-1])
    r1 = float(day.c[29]) / pc - 1.0
    if r1 == 0.0:
        return None
    side = 1 if r1 > 0 else -1
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
