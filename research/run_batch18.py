"""Strategy batch 18: ideas from other countries' markets, ported to QQQ (Jose, 4 Dec 2026: "look for
strategies from japan china australia germany uk etc"). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ and SPY 1-minute SIP bars 2016-2026.

What the search found (Reported, from search summaries; the paper sites are blocked here):
  Japan, China, UK, Korea: mostly the US result "the first half-hour predicts the last half-hour" (Gao et
    al.) found again (e.g. Li, Sakkas & Urquhart: 12 of 16 developed markets). Already tested on QQQ in
    batch 1 (A1): failed, and inverted lately. Not repeated.
  Germany/UK: an independent replication of the 5-minute opening range on NQ, SPX, Dow, DAX and FTSE CFDs
    (2015-2026) found it "gross reproduced, net zero" (MQL5 blog): the same as our batch 3 K1.
  Australia: overnight gains vs intraday losses (an overnight effect; we are flat by the close).
New, portable ideas tested here:
I1. China (Lu Yang 2021, CSI 300 and its ETF, "last-hour momentum": the 7th half-hour predicts the 8th,
    i.e. the second-to-last half-hour predicts the last one). Port: the 15:00-15:29 return of QQQ; at the
    15:30 minute's open trade in its direction, out at the 15:59 close. 1x. Early-close days skipped.
    I1b: only when |15:00-15:29 return| >= 0.2%.
I2. Korea (Lai, Lin, Eom & Tsai 2022, KOSPI market intraday momentum; and traders' "first-hour bias"
    rules on KOSPI): the first hour sets the day. The 09:30 open -> 10:29 close return of QQQ; at the 10:30
    minute's open trade in its direction, out at the close. I2 1x no stop; I2s with a stop at the first
    hour's other extreme (low for a long), risk 1%, at most 4x.
Controls: I1c, I2c coin-flip direction at the same times (fixed seed); I2sc the same stop rule with a coin
    flip.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its control; must not fail on SPY.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def last_half(days, thr=0.0, coin=False, seed=21):
    rng = random.Random(seed)
    res = {}
    for d, bars in days:
        if d in cm.EARLY:
            continue
        i15, i1530 = rq.idx_at(bars, d, "15:00"), rq.idx_at(bars, d, "15:30")
        if i15 is None or i1530 is None or i1530 <= i15:
            continue
        r = bars[i1530 - 1][4] / bars[i15][1] - 1
        if r == 0 or abs(r) < thr:
            continue
        side = rng.choice((1.0, -1.0)) if coin else (1.0 if r > 0 else -1.0)
        res[d] = [(bars[i1530][1], bars[b3.last_i(d, bars)][4], side)]
    return res


def first_hour(days, coin=False, seed=22):
    rng = random.Random(seed)
    res = {}
    for d, bars in days:
        i = rq.idx_at(bars, d, "10:30")
        if i is None or i < 50:
            continue
        r = bars[i - 1][4] / bars[0][1] - 1
        if r == 0:
            continue
        side = rng.choice((1.0, -1.0)) if coin else (1.0 if r > 0 else -1.0)
        res[d] = [(bars[i][1], bars[-1][4], side)]
    return res


def first_hour_stop(days, coin=False, seed=23):
    rng = random.Random(seed)
    res = {}
    for d, bars in days:
        i = rq.idx_at(bars, d, "10:30")
        if i is None or i < 50:
            continue
        r = bars[i - 1][4] / bars[0][1] - 1
        if r == 0:
            continue
        hi, lo = max(b[2] for b in bars[:i]), min(b[3] for b in bars[:i])
        side = 1 if r > 0 else -1
        entry = bars[i][1]
        dist = (entry - lo) if side > 0 else (hi - entry)
        if dist <= 0.01:
            continue
        if coin:
            side = rng.choice((1, -1))
        stop = entry - side * dist
        px, how = b3.sim_to(bars, i, b3.last_i(d, bars), side, entry, stop, None)
        res[d] = (side, entry, stop, px, how)
    return res


def main():
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("== %s %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        b1.eq_line("I1 %s 15:00-15:30 sign -> close" % sym, last_half(days), alld)
        b1.eq_line("I1b %s same, |move| >= 0.2%%" % sym, last_half(days, 0.002), alld)
        b1.eq_line("I1c %s control: coin flip" % sym, last_half(days, coin=True), alld)
        b1.eq_line("I2 %s first hour -> close" % sym, first_hour(days), alld)
        b1.eq_line("I2c %s control: coin flip" % sym, first_hour(days, coin=True), alld)
        for nm, coin in (("I2s %s first hour, stop" % sym, False), ("I2sc %s control: coin, stop" % sym, True)):
            res = first_hour_stop(days, coin)
            hows = {}
            for v in res.values():
                hows[v[4]] = hows.get(v[4], 0) + 1
            print("  %s: %d trades, exits %s" % (nm, len(res), hows))
            rq.run_risk(nm[:30], res, alld)
        print()


if __name__ == "__main__":
    main()
