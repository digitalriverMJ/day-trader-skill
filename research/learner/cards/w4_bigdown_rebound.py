"""W4 card w4-bigdown-rebound: short-term reversal after a big down day in the index."""
ID = "w4-bigdown-rebound"
WHY = ("Short-term reversal at the index level: after a large daily fall, US index ETFs tend to rebound over the next "
       "day (Connors and Alvarez, 'Short Term Trading Strategies That Work', 2008; daily mean reversion in SPY/QQQ, "
       "liquidity-provision explanation in Nagel 2012, RFS, 'Evaporating liquidity': reversal returns are larger when "
       "volatility is high). Rule: if QQQ's previous session closed at least 1.5% below the session before it, buy at "
       "the 09:31 open, stop 1% below the signal price ($100 risk), take capped at 1R by the lab, out at the 15:54 flat. "
       "Long only. The 1.5% and 1% are round numbers chosen before the test, not tuned.")
DROP = -0.015
STOP_PCT = 0.01
MINUTES = list(range(0, 360))


def signal(day):
    if day.k != 0 or len(day.prev) < 2:
        return None
    r = float(day.prev[-1].c[-1]) / float(day.prev[-2].c[-1]) - 1.0
    if r > DROP:
        return None
    p = float(day.c[0])
    return {"side": 1, "stop": p * (1 - STOP_PCT), "take": None, "hold": None}
