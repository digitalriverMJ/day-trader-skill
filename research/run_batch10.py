"""Strategy batch 10 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ + AAPL, GOOGL, MSFT, AMZN, META 1-minute SIP bars.

Gates for new strategies: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026;
2023+ positive with t >= 2; beats its control. A filter on Cards 2/46 counts only if the part it removes
LOSES money in BOTH 2016-2022 and 2023+ (fewer tickets for Jose without giving up profit).

T1. Card 2 by the time of its entry check: morning (10:00-11:30), midday (12:00-13:30), afternoon
    (14:00-15:30). Each trade is credited to the check that opened it (fill at the next minute's open).
T2. Day of the week for Cards 2 and 46 (Monday ... Friday).
T3. Big-five rotation at 10:00, long only (cross-sectional intraday; Judgment): at 10:00 rank the five by
    their 09:30 open -> 09:59 close return. T3s: buy the strongest at the 10:00 minute's open; T3w: buy the
    weakest. Hold to the close, 1x equity, no stop. Control T3c: all five, 0.2x each, same times.
    Days within 30 calendar days after a split are fine here (no look-back on prices).
T4. Pre-holiday (Ariel 1990, J. Finance: Reported): long QQQ open -> close on the trading day before a
    market holiday (a weekday with no session). 1x. Control: long open -> close on every day.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch2 as b2  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_qqq_more as rq  # noqa: E402

BIG5 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


def timed_positions(bars, target):
    """Like ie.run_positions (next-open fills) but each trade carries the minute index that opened it."""
    trades, pos, entry, ei = [], 0.0, None, None
    n = len(bars)
    for i in range(n):
        want = 0.0 if i == n - 1 else target[i]
        if want == pos:
            continue
        px = bars[i][4] if i == n - 1 else bars[i + 1][1]
        if pos != 0:
            trades.append((ei, entry, px, pos))
        pos, entry, ei = want, (px if want != 0 else None), (i if want != 0 else None)
    return trades


def bucket(bars, i):
    hm = cm.ny_hm(bars[i][0] + 60)
    return "morning" if hm <= "11:30" else "midday" if hm <= "13:30" else "afternoon"


def rotation(pick):
    per = {}
    loaded = {}
    for sym in BIG5:
        sd, _ = ie.load(sym)
        loaded[sym] = dict(sd)
    common_days = sorted(set.intersection(*[set(v) for v in loaded.values()]))
    for d in common_days:
        rets = []
        for sym in BIG5:
            bars = loaded[sym][d]
            i10 = rq.idx_at(bars, d, "10:00")
            if i10 is None or i10 < 20:
                break
            rets.append((bars[i10 - 1][4] / bars[0][1] - 1, sym, bars[i10][1], bars[b3.last_i(d, bars)][4]))
        if len(rets) < 5:
            continue
        rets.sort()
        if pick == "strong":
            trades = [(rets[-1][2], rets[-1][3], 1.0)]
        elif pick == "weak":
            trades = [(rets[0][2], rets[0][3], 1.0)]
        else:
            trades = [(r[2], r[3], 0.2) for r in rets]
        per[d] = trades
    return per


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))

    print("== T1. Card 2 by entry check time (each part on its own, $0.0035 + 1 cent)")
    data = c2.signals(days, prev)
    parts = {"morning": {}, "midday": {}, "afternoon": {}}
    allc2 = {}
    for d, bars, checks, tg in data:
        for ei, e, x, size in timed_positions(bars, tg):
            r = ie.day_return([(e, x, size)], 0.0035, 0.01)
            b = parts[bucket(bars, ei)]
            b[d] = b.get(d, 0.0) + r
            allc2[d] = allc2.get(d, 0.0) + r
    b1.split_line("Card 2 all", allc2, alld, lambda d: True)
    for nm, per in parts.items():
        b1.split_line("Card 2 entries " + nm, per, alld, lambda d: True)

    print("\n== T2. Day of the week (Cards 2 and 46)")
    r46, d46, _ = rc.account(rc.card46_days(days, daily), 0.0035, 0.01)
    c46 = dict(zip(d46, r46))
    for nm, per in (("Card 2", allc2), ("Card 46", c46)):
        for wd, wname in enumerate(DAYS):
            b1.split_line("%s %s" % (nm, wname), per, alld, lambda d, w=wd: d.weekday() == w)

    print("\n== T3. Big-five rotation at 10:00, long only, 1x, to the close")
    for pick, nm in (("strong", "T3s buy the strongest"), ("weak", "T3w buy the weakest"),
                     ("all", "T3c control: all five 0.2x each")):
        b1.eq_line(nm, rotation(pick), alld)

    print("\n== T4. Pre-holiday long QQQ open -> close (1x)")
    fl = b2.calendar_flags(alld)
    days_d = dict(days)
    pre = {d: [(days_d[d][0][1], days_d[d][-1][4], 1.0)] for d in alld if "day before a holiday" in fl[d]}
    b1.eq_line("T4 day before a holiday", pre, alld)
    b1.eq_line("T4c control: every day", {d: [(b[0][1], b[-1][4], 1.0)] for d, b in days}, alld)


if __name__ == "__main__":
    main()
