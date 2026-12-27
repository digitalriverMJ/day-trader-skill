"""W4 card w4-raschke-8020: Linda Raschke's 80-20 fade of a failed break of yesterday's extreme."""
ID = "w4-raschke-8020"
WHY = ("Source (REPORTED via https://therighttrader.com/learn/trading-strategies/eighty-twenty-setup and an MQL5 article "
       "describing Raschke and Connors, 'Street Smarts', 1996; no published statistics found): a day that opens in the top "
       "20% of its range and closes in the bottom 20% sets up a BUY the next day: if price trades below that day's low "
       "and then comes back above it, buy, stop at the new low. Mirror for a day opening in the bottom 20% and closing in "
       "the top 20% (SELL after a failed break of its high). Rule fixed from the source; lab adaptation is mine: the "
       "'back above' counts on a 1-minute close above yesterday's low after today's low went below it, from 09:31 to "
       "11:29 (the setup is an early-session trade), first trigger only; stop at today's low (high) so far; take capped "
       "at 1R by the lab; out at the 15:54 flat. A failed-break fade: different from every window's breakout/trend cards.")
MINUTES = list(range(1, 120))


def signal(day):
    k = day.k
    if k < 1 or k > 119 or not day.prev:
        return None
    p = day.prev[-1]
    H, L = float(p.h.max()), float(p.l.min())
    r = H - L
    if r <= 0:
        return None
    op, cp = (float(p.o[0]) - L) / r, (float(p.c[-1]) - L) / r
    lo, hi, c = day.l, day.h, day.c
    if op >= 0.8 and cp <= 0.2:            # buy setup
        if lo[:k + 1].min() < L and c[k] > L and not any(c[j] > L and lo[:j + 1].min() < L for j in range(k)):
            return {"side": 1, "stop": float(lo[:k + 1].min()), "take": None, "hold": None}
    if op <= 0.2 and cp >= 0.8:            # sell setup
        if hi[:k + 1].max() > H and c[k] < H and not any(c[j] < H and hi[:j + 1].max() > H for j in range(k)):
            return {"side": -1, "stop": float(hi[:k + 1].max()), "take": None, "hold": None}
    return None
