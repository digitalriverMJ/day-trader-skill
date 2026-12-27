"""Desk card desk-drift-burst: buy a very fast fall and sell the bounce five minutes later. Research only, one version."""
import numpy as np

ID = "desk-drift-burst"
WHY = ("University search, 27 Dec 2026 UTC: picked first by both the UK and the Europe reader. Christensen, Oomen and Reno "
       "('drift bursts'; follow-up arXiv 2601.08974, S&P futures 2010-17): when price drifts far faster than its own "
       "volatility explains, it is mostly a shortage of buyers and part of the fall comes back within minutes. The paper "
       "times each burst at its peak, which nobody knows live; this rule only uses closed bars. Rule (UK reader's words, "
       "fixed before any result): r = 1-minute log returns today, j = minutes ago; D = sum(exp(-j/5) r)/5; V = sum(exp(-j/25) "
       "r^2)/25; T = sqrt(10) D / sqrt(V). Buy at the first minute of the day from 09:55 to 15:30 with T <= -4 and the last "
       "5 minutes' volume above its 20-day average for those minutes; sell 5 minutes later; stop 1%; one trade a day. "
       "Under 100 signals on the older years: stop, and do not lower the 4. Known against it: the desk's bounce batches "
       "126-136 all failed.")
FIRST, LEVEL, LOOK, HOLD = 24, -4.0, 20, 5
MINUTES = list(range(FIRST, 360))


def tstat(o, c):
    r = np.diff(np.log(np.concatenate([[o], c])))
    j = np.arange(len(r))[::-1]
    v = float((np.exp(-j / 25.0) * r * r).sum()) / 25.0
    return 10 ** 0.5 * float((np.exp(-j / 5.0) * r).sum()) / 5.0 / v ** 0.5 if v > 0 else 0.0


def hit(day, k):
    if tstat(float(day.o[0]), np.asarray(day.c[:k + 1], float)) > LEVEL:
        return False
    return float(day.v[k - 4:k + 1].sum()) > np.mean([float(p.v[k - 4:k + 1].sum()) for p in day.prev[-LOOK:]])


def signal(day):
    k = day.k
    if k < FIRST or len(day.prev) < LOOK or not hit(day, k) or any(hit(day, q) for q in range(FIRST, k)):
        return None
    return {"side": 1, "stop": float(day.c[k]) * 0.99, "take": None, "hold": HOLD}
