"""15-minute opening range, 5-minute break and close, enter on the pullback ("The BEST Nasdaq Trading
Strategy for Beginners", Trade with Pat, YouTube; rules from the auto-captions: Reported). He trades
Nasdaq CFDs/futures; we use QQQ 1-minute SIP bars, 2016-2026. Research only. Sent by Jose on 4 Dec 2026.

Rules as stated:
  range = high and low of the 09:30-09:45 candle. On 5-minute candles, wait for one to CLOSE above the
  range high (buys) or below the range low (sells). Then wait for a pullback and buy with a limit order
  at the retest of the range edge, or at the range midline. Stop beyond the range (long: below the range
  low). Take 30% off "about halfway", then move the stop to break-even. Final target: a "recent level"
  (not mechanical); his live example was 1:2. Extras: 9/21 EMA cross on 5-minute candles agreeing;
  "daily bias" from yesterday's candle (swept the prior low and closed back inside, or closed above the
  prior high = bullish; the mirror = bearish); "the Nasdaq is mostly buys".
ASSUMED (Judgment, not stated): one trade a day; the breakout must close by 11:00; the limit must fill
  by 12:00 or no trade; final target 2R; partial at 1R; flat at the close; risk 1% of equity a trade,
  at most 4x (as the other QQQ cards). The EMAs run on 5-minute closes carried across days.
Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def sim_partial(bars, i, side, entry, stop, target, end_i, part=0.3, part_r=1.0):
    """From minute i (filled at `entry` in that minute). Optional partial at part_r R, then stop to entry.
    A minute touching both the stop and a profit level counts as the stop. Returns the blended exit price."""
    r = abs(entry - stop)
    p1 = entry + side * part_r * r if part else None
    took, booked = False, 0.0
    for k in range(i, end_i + 1):
        o, h, l = bars[k][1], bars[k][2], bars[k][3]
        if k > i and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            px, how = o, "gap"
            break
        if (side > 0 and l <= stop) or (side < 0 and h >= stop):
            px, how = stop, ("breakeven" if took else "stop")
            break
        if (side > 0 and h >= target) or (side < 0 and l <= target):
            px, how = target, "target"
            break
        if p1 is not None and not took and ((side > 0 and h >= p1) or (side < 0 and l <= p1)):
            took, booked, stop = True, p1, entry
    else:
        px, how = bars[end_i][4], "close"
    if took:
        return part * booked + (1 - part) * px, how + "+partial"
    return px, how


def bias_of(daily, i):
    """Pat's daily bias for day i from yesterday (i-1) against the day before (i-2)."""
    y, p = daily[i - 1], daily[i - 2]
    bull = (y[3] < p[3] and y[4] > p[3]) or y[4] > p[2]
    bear = (y[2] > p[2] and y[4] < p[2]) or y[4] < p[3]
    return 1 if bull and not bear else (-1 if bear and not bull else 0)


def pat_days(days, daily, entry_mode, part, use_ema=False, use_bias=False):
    drow = {r[0]: i for i, r in enumerate(daily)}
    out, e9, e21 = {}, None, None
    a9, a21 = 2 / 10.0, 2 / 22.0
    for d, bars in days:
        t0 = bars[0][0]
        five = {}
        for k, b in enumerate(bars):
            five.setdefault((b[0] - t0) // 300, []).append(k)
        ema_at = {}
        for s in sorted(five):
            c = bars[five[s][-1]][4]
            e9 = c if e9 is None else e9 + a9 * (c - e9)
            e21 = c if e21 is None else e21 + a21 * (c - e21)
            ema_at[s] = (e9, e21)
        if len(bars) < 200 or 2 not in five:
            continue
        hi = max(b[2] for b in bars[:15])
        lo = min(b[3] for b in bars[:15])
        if hi <= lo:
            continue
        t_brk, t_fill = cm.ts_at(d, "11:00"), cm.ts_at(d, "12:00")
        side, s_brk = 0, None
        for s in sorted(five):
            if s < 3:
                continue
            last = bars[five[s][-1]]
            if last[0] + 60 > t_brk:
                break
            if last[4] > hi:
                side, s_brk = 1, s
                break
            if last[4] < lo:
                side, s_brk = -1, s
                break
        if not side:
            continue
        if use_ema and (ema_at[s_brk][0] - ema_at[s_brk][1]) * side <= 0:
            continue
        i = drow.get(d.isoformat())
        if use_bias and (i is None or i < 2 or bias_of(daily, i) != side):
            continue
        start = five[s_brk][-1] + 1
        stop = lo if side > 0 else hi
        if entry_mode == "market":
            fill_i, entry = start, bars[start][1] if start < len(bars) else None
        else:
            lvl = (hi if side > 0 else lo) if entry_mode == "retest" else (hi + lo) / 2
            fill_i, entry = None, None
            for k in range(start, len(bars)):
                b = bars[k]
                if b[0] >= t_fill:
                    break
                if (side > 0 and b[3] <= lvl) or (side < 0 and b[2] >= lvl):
                    fill_i = k
                    entry = min(lvl, b[1]) if side > 0 else max(lvl, b[1])
                    break
        if fill_i is None or entry is None or (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
            continue
        end_i = len(bars) - 1
        t1559 = cm.ts_at(d, "12:59" if d in cm.EARLY else "15:59")
        while end_i > 0 and bars[end_i][0] >= t1559:
            end_i -= 1
        r = abs(entry - stop)
        px, how = sim_partial(bars, fill_i, side, entry, stop, entry + side * 2 * r, end_i, part=part)
        out[d] = (side, entry, stop, px, how)
    return out


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    runs = [
        ("Pat A retest, 30% at 1R + break-even", dict(entry_mode="retest", part=0.3)),
        ("Pat B midline, 30% at 1R + break-even", dict(entry_mode="midline", part=0.3)),
        ("Pat C retest, no partial", dict(entry_mode="retest", part=0.0)),
        ("Pat D market at the break (control)", dict(entry_mode="market", part=0.3)),
        ("Pat E retest + 9/21 EMA agrees", dict(entry_mode="retest", part=0.3, use_ema=True)),
        ("Pat F retest + daily bias agrees", dict(entry_mode="retest", part=0.3, use_bias=True)),
        ("Pat G retest + EMA + daily bias", dict(entry_mode="retest", part=0.3, use_ema=True, use_bias=True)),
    ]
    for name, kw in runs:
        res = pat_days(days, daily, **kw)
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        wins = sum(1 for v in res.values() if (v[3] - v[1]) * v[0] > 0)
        print("== %s: %d trades, gross win rate %.0f%%, exits %s" % (name, len(res), 100.0 * wins / max(1, len(res)), hows))
        rq.run_risk(name[:6], res, alld)
        rq.run_risk(name[:6], res, alld, long_only=True)


if __name__ == "__main__":
    main()
