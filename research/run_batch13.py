"""Strategy batch 13 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN (and before the five new stocks finished downloading).
Why (Judgment): "the big stocks agree" was the one signal that kept showing up (batch 5 M3: t 2.09; batch 6
N3: t 2.55; it also held on SPY in batch 8, weaker). Five names may be too few. Here: the ten biggest
Nasdaq-100 stocks at the START of 2016 (no hindsight; ranks from my knowledge of the end-2015 index
weights, Reported): AAPL, MSFT, AMZN, GOOGL, META, INTC, GILD, CMCSA, CSCO, AMGN. 1-minute SIP bars.

W1. Breadth-10 at 10:00 -> QQQ to the close, 1x, no stop: each stock's 09:59 close vs its own 09:30 open;
    at least 8 of 10 up -> long QQQ at the 10:00 minute's open, out at the close; at least 8 down -> short.
    W1a: all 10 agree.  Control W1c: QQQ's own 10:00 sign on every day (as batch 5 M3c).
W2. Breadth-10 with the 5-minute opening range (batch 3 K1 rules: first QQQ 5-minute candle, stop at its
    other end, 10R target, else the close; risk 1%, at most 4x), only when at least 8 of 10 first 5-minute
    candles have QQQ's colour. Control W2c: K1 on the other days.
W3. W1 and W2 run unchanged on SPY (the travel test; it must not fail there).
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its control; does not fail on SPY.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch6 as b6  # noqa: E402
import run_qqq_more as rq  # noqa: E402

TEN = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def signs_at(hhmm):
    """{date: [sign of (close of the minute before hhmm) vs the 09:30 open, per stock]}"""
    out = {}
    for sym in TEN:
        sd, _ = ie.load(sym)
        for d, bars in sd:
            i = rq.idx_at(bars, d, hhmm)
            if i is None or i < 1:
                continue
            c, o = bars[i - 1][4], bars[0][1]
            out.setdefault(d, []).append((c > o) - (c < o))
    return out


def side_from(ss, need):
    if len(ss) < len(TEN):
        return 0
    up, dn = sum(1 for s in ss if s > 0), sum(1 for s in ss if s < 0)
    return 1 if up >= need else -1 if dn >= need else 0


def w1(days, s10, need, control=False):
    res = {}
    for d, bars in days:
        s, i10 = b1_sign(bars, d)
        if s is None:
            continue
        side = s if control else side_from(s10.get(d, []), need)
        if side:
            res[d] = [(bars[i10][1], bars[-1][4], float(side))]
    return res


def b1_sign(bars, d):
    i10 = rq.idx_at(bars, d, "10:00")
    if i10 is None or i10 < 20:
        return None, None
    c, o = bars[i10 - 1][4], bars[0][1]
    return (c > o) - (c < o), i10


def main():
    s10 = signs_at("10:00")
    s5 = signs_at("09:35")
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("== %s %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        b1.eq_line("W1 %s >= 8 of 10 agree at 10:00" % sym, w1(days, s10, 8), alld)
        b1.eq_line("W1a %s all 10 agree" % sym, w1(days, s10, 10), alld)
        b1.eq_line("W1c %s control: own 10:00 sign" % sym, w1(days, s10, 8, control=True), alld)
        k1 = b3.orb5(days)
        yes, no = set(), set()
        for d, bars in days:
            f = b6.first5(bars, d)
            if f is None or f["sign"] == 0:
                continue
            ss = s5.get(d, [])
            if len(ss) < len(TEN):
                continue
            (yes if sum(1 for s in ss if s == f["sign"]) >= 8 else no).add(d)
        b6.show("W2 %s K1, >= 8 of 10 agree" % sym, {d: v for d, v in k1.items() if d in yes}, alld)
        b6.show("W2c %s K1 on the other days" % sym, {d: v for d, v in k1.items() if d in no}, alld)
        print()


if __name__ == "__main__":
    main()
