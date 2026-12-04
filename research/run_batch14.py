"""Strategy batch 14 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ 1-minute SIP bars 2016-2026.

X. Same half-hour seasonality on the index (Heston, Korajczyk & Sadka 2010, J. Finance, "Intraday patterns
   in the cross-section of stock returns": returns repeat at the same half-hour on later days; Reported.
   Tested on stocks on 3 Dec as "half-hour pattern"; here on QQQ itself; Judgment on the details).
   Slots: 09:30-09:59, 10:00-10:29, ... 15:30-15:59 (13 slots; early-close days skipped). A slot's return
   = close of its last minute / open of its first minute - 1.
   X1: in each slot, trade 1x in the direction of that slot's average return over the previous 20 trading
       days, but only if that average is at least 2 standard errors from zero (t >= 2); entry at the slot's
       first minute open, exit at its last minute close.
   X2: the same with the previous 60 trading days.
   Control Xc: the same slots as X1 (same days and times), coin-flip direction (fixed seed).
   A day's result = the sum of its slot trades.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its control.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402

NSLOT = 13


def slots(bars):
    t0 = bars[0][0]
    g = {}
    for k, b in enumerate(bars):
        j = (b[0] - t0) // 1800
        if j < NSLOT:
            g.setdefault(j, []).append(k)
    return {j: (bars[ks[0]][1], bars[ks[-1]][4]) for j, ks in g.items() if len(ks) >= 25}


def run(days, look, coin=False, seed=3):
    rng = random.Random(seed)
    hist = {j: [] for j in range(NSLOT)}
    res = {}
    for d, bars in days:
        if d in cm.EARLY:
            continue
        sl = slots(bars)
        trades = []
        for j, (o, c) in sorted(sl.items()):
            h = hist[j][-look:]
            if len(h) >= look:
                m = sum(h) / look
                sd = math.sqrt(sum((x - m) ** 2 for x in h) / (look - 1))
                if sd > 0 and abs(m) / (sd / math.sqrt(look)) >= 2.0:
                    side = rng.choice((1.0, -1.0)) if coin else (1.0 if m > 0 else -1.0)
                    trades.append((o, c, side))
        for j, (o, c) in sl.items():
            hist[j].append(c / o - 1)
        if trades:
            res[d] = trades
    return res


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    for nm, look, coin in (("X1 20-day, t >= 2", 20, False), ("X2 60-day, t >= 2", 60, False),
                           ("Xc control: X1 slots, coin flip", 20, True)):
        res = run(days, look, coin)
        print("  %s: %d slot trades on %d days" % (nm, sum(len(v) for v in res.values()), len(res)))
        b1.eq_line(nm, res, alld)


if __name__ == "__main__":
    main()
