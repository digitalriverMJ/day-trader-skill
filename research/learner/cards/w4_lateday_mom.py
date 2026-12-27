"""W4 card w4-lateday-mom: late-day market momentum (the day's move so far points the way into the close)."""
ID = "w4-lateday-mom"
WHY = ("Source: Baltussen, Da, Lammers and Martens (2021, Journal of Financial Economics, 'Hedging demand and market "
       "intraday momentum', https://www3.nd.edu/~zda/intramom.pdf; REPORTED from abstracts and summaries, full text "
       "refused here): across 60+ futures 1974-2020 the market's return from the previous close to 15:30 predicts the "
       "15:30-16:00 return, driven by short-gamma dealer and leveraged-ETF hedging; Gao et al. (2018) on SPY. NOT Jose's "
       "excluded rule (first half hour -> last half hour): the signal here is the whole day to 15:30. Rule fixed from the "
       "source before any look at our data: at the close of the 15:29 bar, go the way QQQ moved from the previous "
       "session's last close to that close; fill at the 15:30 open; out at the 15:54 flat (the lab cannot hold to 16:00, "
       "so the last 6 minutes, part of the source's effect, are missed). Stop 0.3% from the signal price (my choice: the "
       "source has no stop; 0.3% keeps costs near 0.01 R on a 24-minute hold); take capped at 1R by the lab. Every day.")
STOP_PCT, DECIDE = 0.003, 359
MINUTES = list(range(30, 360))


def signal(day):
    if day.k != DECIDE or not day.prev:
        return None
    r = float(day.c[DECIDE]) / float(day.prev[-1].c[-1]) - 1.0
    if r == 0:
        return None
    side = 1 if r > 0 else -1
    p = float(day.c[DECIDE])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": None}
