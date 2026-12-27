"""W4 card w4-halfhour-period: a half-hour's return repeats at the same clock time on later days."""
import numpy as _np

ID = "w4-halfhour-period"
WHY = ("Source (REPORTED, abstract only; full text refused at bauer.uh.edu and conference.nber.org): Heston, Korajczyk "
       "and Sadka (2010, Journal of Finance, 'Intraday patterns in the cross-section of stock returns'): a stock's return "
       "in a given half-hour predicts its return in the SAME half-hour on later days, for at least 40 days. They "
       "attribute it to institutions trading at the same time each day. Mapped by me to one index ETF (the paper ranks "
       "stocks against each other, so this is a time-series reading of a cross-sectional result). Rule fixed before any "
       "look at our data: for each half-hour starting 10:00, 10:30, ..., 15:00, take its return (open to last close) on "
       "each of the previous 40 sessions; pick the half-hour with the largest |mean / (sd / sqrt 40)|; at its start, go "
       "the way of that mean; hold 30 minutes; stop 0.5% from the signal price ($100 risk); take capped at 1R by the lab. "
       "One trade a day. The 40 days are the paper's horizon; the 0.5% stop and pick-the-strongest are my choices.")
STOP_PCT, LOOK, HOLD = 0.005, 40, 30
SLOTS = list(range(30, 331, 30))            # half-hour starts as bar indices: 10:00 ... 15:00
MINUTES = list(range(SLOTS[0] - 1, 330))    # later minutes only; signal fires only at the chosen slot


def pick(prev):
    best, side, bt = None, 0, 0.0
    for s in SLOTS:
        r = _np.array([float(p.c[s + 29]) / float(p.o[s]) - 1.0 for p in prev[-LOOK:]])
        sd = r.std(ddof=1)
        if sd <= 0:
            continue
        t = r.mean() / (sd / LOOK ** 0.5)
        if abs(t) > abs(bt):
            best, side, bt = s, (1 if t > 0 else -1), t
    return best, side


def signal(day):
    if len(day.prev) < LOOK or (day.k + 1) not in SLOTS:
        return None
    s, side = pick(day.prev)
    if s is None or day.k + 1 != s:
        return None
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * STOP_PCT), "take": None, "hold": HOLD}
