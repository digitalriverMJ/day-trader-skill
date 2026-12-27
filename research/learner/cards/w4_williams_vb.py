"""W4 card w4-williams-vb: Larry Williams' volatility breakout (open +/- half of yesterday's range)."""
ID = "w4-williams-vb"
WHY = ("Source (REPORTED, rule descriptions opened via search summaries, no published index results found): Larry "
       "Williams' volatility breakout, as described by LuxAlgo https://www.luxalgo.com/library/concept/volatility-breakout/ "
       "and TradingView implementations: buy when price rises above today's open + k x yesterday's range, sell when it "
       "falls below the open - k x range, k = 0.5 (the usual default). The rule is the source's; the lab adaptation is "
       "mine: the trigger counts on a 1-minute CLOSE beyond the level (the lab has no stop orders) and fills at the next "
       "open; only the first trigger of the day, from 09:31 to 15:29; stop back at today's 09:30 open; take capped at 1R "
       "by the lab; out at the 15:54 flat. Different from Card 46 (only after NR4/NR7/inside days, stretch = 10-day mean of "
       "min(high-open, open-low), until 10:29) and from Card 2/O1 (noise band from 14-day average moves, :00/:30 checks).")
K = 0.5
MINUTES = list(range(1, 360))


def signal(day):
    k = day.k
    if k < 1 or not day.prev:
        return None
    p = day.prev[-1]
    r = float(p.h.max() - p.l.min())
    o = float(day.o[0])
    up, dn = o + K * r, o - K * r
    c = day.c
    if r <= 0 or (c[:k] >= up).any() or (c[:k] <= dn).any():
        return None                        # not the first trigger of the day
    if c[k] >= up:
        return {"side": 1, "stop": o, "take": None, "hold": None}
    if c[k] <= dn:
        return {"side": -1, "stop": o, "take": None, "hold": None}
    return None
