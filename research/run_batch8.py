"""Strategy batch 8 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. "Does it travel?": batch 6/7's best opening-range ideas,
found on QQQ, re-run unchanged on data they were not found on. SPY and AAPL, GOOGL, MSFT, AMZN, META
1-minute SIP bars 2016-2026.

Gates as before (costs $0.0035/share + 1 cent each side; t >= 3; 2023+ positive with t >= 2; beats its
control). An idea that only works on QQQ is treated as luck (Judgment: SPY moves with QQQ, so a real
opening-range effect should show there too, maybe weaker).

Q1. On SPY, unchanged: K1 (5-minute range, 10R target), N2 (stop at 10% of the 14-day range, no target),
    N2c coin-flip control, N3 (K1 on days at least 4 of the big five's first candles match SPY's),
    N4 (N2 on those days) and N4c (N2 on the other days). Risk 1%, at most 4x.
Q2. N2 on each of the big five stocks, LONG ONLY (stock rule): first 5-minute candle up -> buy at 09:35,
    stop 10% of the stock's own 14-day range below the entry, out at the close. One shared account: each
    trade risks 0.5% of equity, each position at most 0.8x (five at most 4x). Days within 30 calendar
    days after a stock split are skipped (the 14-day range would mix pre- and post-split prices).
    Control Q2c: buy every day at 09:35 with the same stop (no candle colour).
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch2 as b2  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch6 as b6  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def near_split(sym, d):
    return any(0 <= (d - sd).days <= 30 for sd, _ in b2.SPLITS[sym])


def stock_n2(control=False):
    per, n = {}, 0
    for sym in b6.BIG5:
        days, _ = ie.load(sym)
        daily = json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))
        res = b6.atr_stop(days, daily)
        if control:
            drow = {r[0]: i for i, r in enumerate(daily)}
            res = {}
            for d, bars in days:
                i = drow.get(d.isoformat())
                f = b6.first5(bars, d)
                if i is None or i < 15 or f is None:
                    continue
                adr = sum(daily[k][2] - daily[k][3] for k in range(i - 14, i)) / 14.0
                entry = bars[f["i5"]][1]
                stop = entry - 0.10 * adr
                px, how = b3.sim_to(bars, f["i5"], b3.last_i(d, bars), 1, entry, stop, None)
                res[d] = (1, entry, stop, px, how)
        for d, (side, entry, stop, px, how) in res.items():
            if side < 0 or near_split(sym, d):
                continue
            e, x = entry + 0.01, px - 0.01
            rps = abs(entry - stop)
            if rps <= 0:
                continue
            sh = min(0.8 / e, 0.005 / rps)
            per[d] = per.get(d, 0.0) + (x - e) * sh - 2 * 0.0035 * sh
            n += 1
    return per, n


def main():
    days, prev = ie.load("SPY")
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "SPY-daily.json")))
    print("SPY %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    print("== Q1. Opening-range ideas on SPY, unchanged")
    k1 = b3.orb5(days)
    b6.show("K1 on SPY", k1, alld)
    n2 = b6.atr_stop(days, daily)
    b6.show("N2 on SPY", n2, alld)
    b6.show("N2c coin flip on SPY", b6.atr_stop(days, daily, coin=True), alld)
    yes, no = b6.agree_days(days)
    b6.show("N3 on SPY", {d: v for d, v in k1.items() if d in yes}, alld)
    b6.show("N4 on SPY", {d: v for d, v in n2.items() if d in yes}, alld)
    b6.show("N4c on SPY (other days)", {d: v for d, v in n2.items() if d in no}, alld)

    print("\n== Q2. N2 long only on the big five (0.5% risk, <= 0.8x each)")
    qd, _ = ie.load()
    qall = [d for d, _ in qd]
    for control in (False, True):
        per, n = stock_n2(control)
        nm = "Q2c control: buy 09:35 every day" if control else "Q2 N2 long on the big five"
        print("  %s: %d trades" % (nm, n))
        s = rq.line(nm, "$0.0035 + 1 cent", qall, per)
        print("      by year:", s["by_year"])


if __name__ == "__main__":
    main()
