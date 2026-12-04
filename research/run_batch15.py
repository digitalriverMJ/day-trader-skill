"""Strategy batch 15 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. 1-minute SIP bars 2016-2026.

Y. Card 2 on stocks, as a basket (it failed on NVDA alone, 4 Dec; Card 46 on the big five was a near miss,
   t 2.97). Card 2's own rules unchanged (noise band from the previous 14 days, VWAP, half-hour checks,
   next-minute fills, flat at the close) on AAPL, GOOGL, MSFT, AMZN, META (the five biggest Nasdaq stocks at
   the start of 2016, no hindsight), LONG ONLY (stock rule: a short signal means flat). Each stock 0.2x of
   the account (all five at once = 1x). A day's result = the sum over the five.
   On a split day the previous close is pre-split, so the band is wrong and the stock simply cannot trigger
   that day (no special handling; noted).
   Control Yc: buy each stock's 09:30 open at 0.2x and sell the close, every day.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its control.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402

BIG5 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META")


def basket(control, slip):
    per, per_sym, n = {}, {}, 0
    for sym in BIG5:
        days, prev = ie.load(sym)
        mine = {}
        if control:
            for d, bars in days:
                mine[d] = ie.day_return([(bars[0][1], bars[-1][4], 0.2)], 0.0035, slip)
                n += 1
        else:
            for d, bars, checks, tg in c2.signals(days, prev):
                tl = [max(0.0, x) * 0.2 for x in tg]
                tr = ie.run_positions(bars, tl, "next_open")
                if tr:
                    mine[d] = ie.day_return(tr, 0.0035, slip)
                    n += len(tr)
        per_sym[sym] = mine
        for d, v in mine.items():
            per[d] = per.get(d, 0.0) + v
    return per, per_sym, n


def main():
    qd, _ = ie.load()
    alld = [d for d, _ in qd]
    print("Big five, %s to %s\n" % (alld[0], alld[-1]))
    for control, nm in ((False, "Y Card 2 long, big five"), (True, "Yc control: open to close")):
        for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
            per, per_sym, n = basket(control, slip)
            s = rq.line(nm, label, alld, per)
            if slip == 0.01:
                print("      trades %d; by year: %s" % (n, s["by_year"]))
                if not control:
                    for sym, m in per_sym.items():
                        rq.line("   " + sym + " (0.2x)", label, alld, m)


if __name__ == "__main__":
    main()
