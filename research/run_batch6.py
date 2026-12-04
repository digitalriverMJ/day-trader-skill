"""Strategy batch 6 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ 1-minute SIP bars 2016-2026.
Aim: rescue K1 (batch 3: 5-minute opening range on QQQ, a real edge before costs that costs kill) by
trading it only where the move should be bigger, or with the stop the authors' later paper uses.

Gates (all must pass): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026;
2023+ hold-out positive with t >= 2; beats its control.

K1 as in batch 3: first 5-minute candle 09:30-09:34 up -> long at 09:35, down -> short; stop at the
candle's other end; target 10R; else out at the close. Risk 1% a trade, at most 4x.
N1. High-volume opens ("stocks in play" idea of Zarattini, Barbon & Aziz 2024, SSRN 4729284: Reported):
    K1 only when the 09:30-09:34 volume is at least 1.5x its average over the previous 14 days.
    Control N1c: K1 on the other days.
N2. ATR-style stop (the same 2024 paper puts the stop at 10% of the 14-day ATR: Reported). K1's entry and
    direction; stop = 10% of the 14-day average daily range from the entry; no target, out at the close.
    Risk 1%, at most 4x. Control N2c: the same with a coin-flip direction (fixed seed).
N3. Big-five agreement: K1 only when at least 4 of AAPL, GOOGL, MSFT, AMZN, META (biggest Nasdaq stocks at
    the start of 2016) had a first 5-minute candle of the same colour as QQQ's. Control N3c: K1 on the
    other days.
Same-minute rule: a minute touching the stop and the target counts as the stop.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_qqq_more as rq  # noqa: E402

BIG5 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META")


def first5(bars, d):
    i5 = rq.idx_at(bars, d, "09:35")
    if i5 is None or i5 < 1:
        return None
    o, c = bars[0][1], bars[i5 - 1][4]
    return {"i5": i5, "sign": (c > o) - (c < o), "vol": sum(b[5] for b in bars[:i5])}


def vol_days(days, mult=1.5, n=14):
    hist, hi, lo = [], set(), set()
    for d, bars in days:
        f = first5(bars, d)
        if f is None:
            continue
        if len(hist) >= n:
            (hi if f["vol"] >= mult * sum(hist[-n:]) / n else lo).add(d)
        hist.append(f["vol"])
    return hi, lo


def agree_days(days):
    signs = {}
    for sym in BIG5:
        sd, _ = ie.load(sym)
        for d, bars in sd:
            f = first5(bars, d)
            if f is not None:
                signs.setdefault(d, []).append(f["sign"])
    yes, no = set(), set()
    for d, bars in days:
        f = first5(bars, d)
        ss = signs.get(d, [])
        if f is None or f["sign"] == 0 or len(ss) < 5:
            continue
        (yes if sum(1 for s in ss if s == f["sign"]) >= 4 else no).add(d)
    return yes, no


def atr_stop(days, daily, coin=False, seed=11):
    rng = random.Random(seed)
    drow = {r[0]: i for i, r in enumerate(daily)}
    res = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        f = first5(bars, d)
        if i is None or i < 15 or f is None or f["sign"] == 0:
            continue
        adr = sum(daily[k][2] - daily[k][3] for k in range(i - 14, i)) / 14.0
        side = rng.choice((1, -1)) if coin else f["sign"]
        entry = bars[f["i5"]][1]
        stop = entry - side * 0.10 * adr
        px, how = b3.sim_to(bars, f["i5"], b3.last_i(d, bars), side, entry, stop, None)
        res[d] = (side, entry, stop, px, how)
    return res


def show(nm, res, alld):
    hows = {}
    for v in res.values():
        hows[v[4]] = hows.get(v[4], 0) + 1
    print("  %s: %d trades, exits %s" % (nm, len(res), hows))
    rq.run_risk(nm[:30], res, alld)


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    k1 = b3.orb5(days)
    show("K1 reference (all days)", k1, alld)
    print("\n== N1. High-volume opens (first 5 minutes >= 1.5x the 14-day average)")
    hi, lo = vol_days(days)
    show("N1 high-volume opens", {d: v for d, v in k1.items() if d in hi}, alld)
    show("N1c control: the other days", {d: v for d, v in k1.items() if d in lo}, alld)
    print("\n== N2. Stop at 10% of the 14-day average range, no target")
    show("N2 ATR stop", atr_stop(days, daily), alld)
    show("N2c control: coin-flip direction", atr_stop(days, daily, coin=True), alld)
    print("\n== N3. Big-five agreement with the first candle (>= 4 of 5)")
    yes, no = agree_days(days)
    show("N3 big five agree", {d: v for d, v in k1.items() if d in yes}, alld)
    show("N3c control: they don't", {d: v for d, v in k1.items() if d in no}, alld)


if __name__ == "__main__":
    main()
