"""Strategy batch 9 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ and SPY 1-minute SIP bars 2016-2026.

Part S: does what we trade travel? Card 46, Mauricio v1 (Card 2 entries, 1% stop / 2% target) and the
Mauricio v2 idea (three parts) re-run UNCHANGED on SPY. Nothing about the QQQ cards changes; this only
tells us how much to trust them (Judgment: a real effect should show on SPY too, maybe weaker; Card 2 on
SPY was already run on 3 Dec: weaker, t 1.88 at 1 cent).
  S1 Card 46 on SPY (risk 1%, at most 4x).  S2 Mauricio v1 on SPY (1x).  S3 Mauricio v2 on SPY (1x,
  targets 0.5% / 1%, stop 0.5% then break-even, runner with Card 2's check exit, one trade a day).
Part R (new idea): yesterday's range break (classic; Judgment on the details). Only days that open inside
  yesterday's high-low range. From 10:00 to 15:00, the first 1-minute close above yesterday's high -> long
  at the next minute's open; below yesterday's low -> short. Stop = yesterday's close. Ride to the close.
  One trade a day. Risk 1%, at most 4x. Run on QQQ (R1) and SPY (R1s).
  Control R1c: the same entry times and stops with a coin-flip direction (fixed seed; the stop is put at
  the same distance on the other side).
Gates for R: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3; 2023+ positive with t >= 2;
beats its control; and it must not fail on SPY.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_scale_out as so  # noqa: E402
import card2_stop_target as c2  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def prev_range(days, daily, coin=False, seed=5):
    rng = random.Random(seed)
    drow = {r[0]: i for i, r in enumerate(daily)}
    res = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 1:
            continue
        y = daily[i - 1]
        yh, yl, yc = y[2], y[3], y[4]
        o = bars[0][1]
        if not (yl < o < yh):
            continue
        t10, t15 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:00")
        end = b3.last_i(d, bars)
        for k in range(len(bars) - 1):
            if bars[k][0] < t10:
                continue
            if bars[k][0] >= t15 or k + 1 > end:
                break
            c = bars[k][4]
            if c > yh or c < yl:
                side = 1 if c > yh else -1
                entry = bars[k + 1][1]
                dist = (entry - yc) * side
                if dist <= 0.01:
                    break
                if coin:
                    side = rng.choice((1, -1))
                stop = entry - side * dist
                px, how = b3.sim_to(bars, k + 1, end, side, entry, stop, None)
                res[d] = (side, entry, stop, px, how)
                break
    return res


def show(nm, res, alld):
    hows = {}
    for v in res.values():
        hows[v[4]] = hows.get(v[4], 0) + 1
    print("  %s: %d trades, exits %s" % (nm, len(res), hows))
    rq.run_risk(nm[:30], res, alld)


def main():
    out = {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        daily = json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))
        out[sym] = (days, prev, daily, [d for d, _ in days])
    days, prev, daily, alld = out["SPY"]
    print("SPY %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    print("== S. What we trade, unchanged, on SPY")
    r46, d46, _ = rc.account(rc.card46_days(days, daily), 0.0035, 0.01)
    rq.line("S1 Card 46 on SPY", "$0.0035 + 1 cent", alld, dict(zip(d46, r46)))
    data = c2.signals(days, prev)
    s, rets, dates = ie.card2_all(days, prev, 0.0035, 0.01)
    rq.line("   Card 2 on SPY (reference)", "$0.0035 + 1 cent", alld, {d: r for d, r in zip(dates, rets) if r != 0.0})
    r1, _ = c2.run(data, 0.01, 0.02, "J2")
    rq.line("S2 Mauricio v1 on SPY", "$0.0035 + 1 cent", alld, {d: ie.day_return(v, 0.0035, 0.01) for d, v in r1.items()})
    r2, _ = so.run(data, 0.005, 0.01, 0.005, True, False)
    rq.line("S3 Mauricio v2 on SPY", "$0.0035 + 1 cent", alld, {d: ie.day_return(v, 0.0035, 0.01) for d, v in r2.items()})

    print("\n== R. Yesterday's range break (risk 1%, <= 4x)")
    for sym, tag in (("QQQ", "R1"), ("SPY", "R1s")):
        days, prev, daily, alld = out[sym]
        show("%s %s" % (tag, sym), prev_range(days, daily), alld)
        show("%s control: coin flip %s" % (tag, sym), prev_range(days, daily, coin=True), alld)


if __name__ == "__main__":
    main()
