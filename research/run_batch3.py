"""Strategy batch 3 (Jose, 4 Dec 2026: "keep looking and back testing all day"). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ 1-minute SIP bars 2016-2026.

Gates (all must pass): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026;
2023+ hold-out positive with t >= 2; beats its control.

K1. 5-minute opening range on QQQ (Zarattini & Aziz, "Can Day Trading Really Be Profitable?", SSRN 4416622:
    paper Verified; the exact rule below is from my knowledge of the paper, Reported). First 5-minute
    candle 09:30-09:34: if it closes up, buy at 09:35; if down, sell short at 09:35; flat candle, no trade.
    Stop at the candle's other end (low for a long); target 10R; otherwise out at the close (15:59).
    Risk 1% a trade, at most 4x. K1b: no target (stop or close only).
    Control K1c: the same entries and stops with the direction decided by a coin flip (fixed seed).
K2. VWAP stretch fade (classic mean reversion; Judgment on the numbers). ADR = mean daily high-low of
    the previous 14 days. From 10:00 to 15:00, the first 1-minute close at least 0.5 ADR above VWAP ->
    short at the next minute's open (below -> long); target = VWAP at the signal; stop = 0.25 ADR beyond
    the entry; else the close. One trade a day. Risk 1%, at most 4x.
    Control K2c: the same signal traded WITH the stretch (trend), target and stop mirrored.
K3. Trend filter for Cards 2 and 46 (no new rule; previous close vs its 200-day and 50-day average,
    known before the open): longs only above the average, shorts only below. A filter counts only if it
    helps in BOTH 2016-2022 and 2023+.
Same-minute rule: a minute touching the stop and the target counts as the stop.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def last_i(d, bars):
    t = cm.ts_at(d, "12:59" if d in cm.EARLY else "15:59")
    k = len(bars) - 1
    while k > 0 and bars[k][0] >= t:
        k -= 1
    return k


def sim_to(bars, k, end, side, entry, stop, target):
    for i in range(k, end + 1):
        o, h, lo = bars[i][1], bars[i][2], bars[i][3]
        if i > k and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o, "gap"
        if (side > 0 and lo <= stop) or (side < 0 and h >= stop):
            return stop, "stop"
        if target is not None and ((side > 0 and h >= target) or (side < 0 and lo <= target)):
            return target, "target"
    return bars[end][4], "close"


def orb5(days, target_r=10.0, coin=False, seed=7):
    rng = random.Random(seed)
    res = {}
    for d, bars in days:
        i5 = rq.idx_at(bars, d, "09:35")
        if i5 is None or i5 < 1:
            continue
        o, c = bars[0][1], bars[i5 - 1][4]
        hi, lo = max(b[2] for b in bars[:i5]), min(b[3] for b in bars[:i5])
        if c == o:
            continue
        side = 1 if c > o else -1
        if coin:
            side = rng.choice((1, -1))
        entry = bars[i5][1]
        stop = lo if side > 0 else hi
        r = (entry - stop) * side
        if r <= 0.01:
            continue
        tg = entry + side * target_r * r if target_r else None
        px, how = sim_to(bars, i5, last_i(d, bars), side, entry, stop, tg)
        res[d] = (side, entry, stop, px, how)
    return res


def vwap_fade(days, daily, trend=False):
    drow = {r[0]: i for i, r in enumerate(daily)}
    res = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 15:
            continue
        adr = sum(daily[k][2] - daily[k][3] for k in range(i - 14, i)) / 14.0
        vw = ie.vwap_line(bars)
        t10, t15 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:00")
        end = last_i(d, bars)
        for k in range(len(bars) - 1):
            if bars[k][0] < t10:
                continue
            if bars[k][0] >= t15 or k + 1 > end:
                break
            dist = bars[k][4] - vw[k]
            if abs(dist) < 0.5 * adr:
                continue
            side = -1 if dist > 0 else 1
            entry = bars[k + 1][1]
            if trend:
                side = -side
                stop = entry - side * 0.25 * adr
                target = entry + side * abs(entry - vw[k])
            else:
                stop = entry - side * 0.25 * adr
                target = vw[k]
                if (target - entry) * side <= 0:
                    break
            px, how = sim_to(bars, k + 1, end, side, entry, stop, target)
            res[d] = (side, entry, stop, px, how)
            break
    return res


def trend_ok(daily, n):
    """{date: previous close minus its n-day average (sign)} using only earlier days."""
    out = {}
    for i in range(n + 1, len(daily)):
        closes = [daily[k][4] for k in range(i - n, i)]
        out[daily[i][0]] = 1 if daily[i - 1][4] > sum(closes) / n else -1
    return out


def card2_trades(data):
    """{date: [(entry, exit, side)]} for Card 2 as tested (1x)."""
    out = {}
    for d, bars, checks, tg in data:
        tr = ie.run_positions(bars, tg, "next_open")
        if tr:
            out[d] = tr
    return out


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))

    print("== K1. 5-minute opening range (risk 1%, <= 4x)")
    for nm, kw in (("K1 10R target", {}), ("K1b no target", {"target_r": 0}),
                   ("K1c coin-flip direction", {"coin": True})):
        res = orb5(days, **kw)
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        print("  %s: %d trades, exits %s" % (nm, len(res), hows))
        rq.run_risk(nm, res, alld)

    print("\n== K2. VWAP stretch fade (risk 1%, <= 4x)")
    for nm, tr in (("K2 fade 0.5 ADR to VWAP", False), ("K2c control: with the stretch", True)):
        res = vwap_fade(days, daily, tr)
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        print("  %s: %d trades, exits %s" % (nm, len(res), hows))
        rq.run_risk(nm[:28], res, alld)

    print("\n== K3. Trend filter on Cards 2 and 46 (sides allowed by the previous close vs its average)")
    data = c2.signals(days, prev)
    t2 = card2_trades(data)
    c46 = rc.card46_days(days, daily)
    for n in (200, 50):
        tr = trend_ok(daily, n)
        for nm, keep in (("all trades", lambda d, s: True),
                         ("with the %d-day trend" % n, lambda d, s, tr=tr: tr.get(d.isoformat(), 0) == s),
                         ("against the %d-day trend" % n, lambda d, s, tr=tr: tr.get(d.isoformat(), 0) == -s)):
            per = {}
            for d, ts in t2.items():
                kept = [t for t in ts if keep(d, 1 if t[2] > 0 else -1)]
                if kept:
                    per[d] = ie.day_return(kept, 0.0035, 0.01)
            b1.split_line("Card 2 " + nm, per, alld, lambda d: True)
            sub = {d: v for d, v in c46.items() if keep(d, v[0])}
            r, dts, _ = rc.account(sub, 0.0035, 0.01)
            b1.split_line("Card 46 " + nm, dict(zip(dts, r)), alld, lambda d: True)


if __name__ == "__main__":
    main()
