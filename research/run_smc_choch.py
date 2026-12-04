"""Change of character + fair value gap scalping model ("I Finally Reveal My Most EFFECTIVE Day Trading
Strategy", Craig Percoco, YouTube; rules from the auto-captions: Reported). He trades futures/forex; we use
QQQ 1-minute SIP bars 2016-2026. Research only. Sent by Jose on 4 Dec 2026.
Claims (Reported): "$53,000 in 30 days", wrong on "nearly 75%" of trades; sells a paid boot camp.

Rules as stated (1-minute entry, 15-minute guide): wait for a 1-minute change of character (in a down
  move, price closes above the last high made before the latest lower low), with a 1-minute fair value gap
  (FVG) left in that up-move. Draw a Fibonacci from the move's low to its high: the FVG must sit at or
  below the 50% level (discount), ideally at 61.8%. Limit entry at the FVG's midpoint ("consequential
  encroachment"). Stop under the sweep low. Target 1:4 (or the next 15-minute FVG). When price makes a
  new higher high (break of structure), stop to break-even. Better with a 15-minute point of interest
  (price reacting from a 15-minute FVG) or a sweep of the previous day's low/high. Mirror for shorts.
Ours (Judgment): swing highs/lows = 1-minute pivots, 3 bars each side (known 3 minutes later); change of
  character between 09:45 and 12:00, fill by 12:30, one trade a day; the move's high keeps updating until
  the fill; among the move's FVGs in discount, the one nearest 61.8%; cancelled if price trades below the
  move's low first; flat at the close. 15-minute POI = the move's low inside a 15-minute bullish FVG from
  yesterday or today; sweep = the move's low below yesterday's low.
Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none). Risk 1% of equity, at most 4x.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_profile_models as rpm  # noqa: E402
import run_qqq_more as rq  # noqa: E402

P = 3


def flip(bars):
    return [[b[0], -b[1], -b[3], -b[2], -b[4], b[5]] for b in bars]


def fvg15(bars):
    """Bullish 15-minute FVG zones (low, high, formed-at timestamp) from these 1-minute bars."""
    t0, g = bars[0][0], {}
    for b in bars:
        g.setdefault((b[0] - t0) // 900, []).append(b)
    cs = [(v[-1][0], max(x[2] for x in v), min(x[3] for x in v)) for _, v in sorted(g.items())]
    return [(cs[m - 1][1], cs[m + 1][2], cs[m + 1][0]) for m in range(1, len(cs) - 1) if cs[m - 1][1] < cs[m + 1][2]]


def long_trade(d, bars, zones, pdl, be, poi, sweep, target_r=4.0):
    """First long fill of the day under the model. Returns (fill index, entry, stop, px, how) or None."""
    n = len(bars)
    t_from, t_to, t_fill = cm.ts_at(d, "09:45"), cm.ts_at(d, "12:00"), cm.ts_at(d, "12:30")
    end_i = rpm.last_index(d, bars)
    highs, lows = [], []                         # confirmed pivots (index)
    last_ll = None                               # (index of lower low, index of the high before it)
    k = P
    while k < n - 1:
        j = k - P                                # pivot candidate confirmed now
        if j >= P:
            win = bars[j - P:j + P + 1]
            if bars[j][2] == max(b[2] for b in win):
                highs.append(j)
            if bars[j][3] == min(b[3] for b in win):
                if lows and bars[j][3] < bars[lows[-1]][3] and highs and highs[-1] < j:
                    last_ll = (j, highs[-1])
                lows.append(j)
        b = bars[k]
        if b[0] >= t_to:
            return None
        if last_ll and b[0] >= t_from and b[4] > bars[last_ll[1]][2]:
            hi_i = last_ll[1]
            lo_i = min(range(hi_i, k + 1), key=lambda i: bars[i][3])
            low = bars[lo_i][3]
            last_ll = None
            if sweep and not low < pdl:
                k += 1
                continue
            if poi and not any(z[0] <= low <= z[1] and z[2] < bars[lo_i][0] for z in zones):
                k += 1
                continue
            gaps = [(bars[m - 1][2] + bars[m + 1][3]) / 2 for m in range(lo_i + 1, k)
                    if bars[m - 1][2] < bars[m + 1][3]]
            if not gaps:
                k += 1
                continue
            top = max(bars[i][2] for i in range(lo_i, k + 1))
            stop = low - 0.01
            for f in range(k + 1, n - 1):
                fb = bars[f]
                if fb[0] >= t_fill or fb[3] <= stop:
                    break
                half, gold = low + 0.5 * (top - low), top - 0.618 * (top - low)
                ok = [g for g in gaps if g <= half]
                if ok:
                    ce = min(ok, key=lambda g: abs(g - gold))
                    if fb[3] <= ce:
                        entry = min(ce, fb[1])
                        r = entry - stop
                        if r <= 0.01:
                            break
                        px, how = sim(bars, f, entry, stop, entry + target_r * r, top if be else None, end_i)
                        return f, entry, stop, px, how
                top = max(top, fb[2])
            k += 1
            continue
        k += 1
    return None


def sim(bars, i, entry, stop, target, be_level, end_i):
    moved = False
    for k in range(i, end_i + 1):
        o, h, l = bars[k][1], bars[k][2], bars[k][3]
        if k > i and o <= stop:
            return o, "gap"
        if l <= stop:
            return stop, ("breakeven" if moved else "stop")
        if h >= target:
            return target, "target"
        if be_level is not None and not moved and h > be_level:
            stop, moved = entry, True
    return bars[end_i][4], "close"


def smc_day(d, bars, prev, **kw):
    if len(bars) < 200:
        return None
    two = prev + bars
    best = None
    for side in (1, -1):
        bb = bars if side > 0 else flip(bars)
        zones = fvg15(prev + bars if side > 0 else flip(two))
        pdl = min(b[3] for b in prev) if side > 0 else -max(b[2] for b in prev)
        x = long_trade(d, bb, zones, pdl, **kw)
        if x and (best is None or x[0] < best[0][0]):
            best = (x, side)
    if not best:
        return None
    (f, entry, stop, px, how), side = best
    return side, entry * side, stop * side, px * side, how


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    runs = [
        ("SMC CHoCH + FVG midpoint, 4R, break-even at BOS", dict(be=True, poi=False, sweep=False)),
        ("SMC same, no break-even", dict(be=False, poi=False, sweep=False)),
        ("SMC + 15-minute FVG point of interest", dict(be=True, poi=True, sweep=False)),
        ("SMC + sweep of yesterday's low/high", dict(be=True, poi=False, sweep=True)),
        ("SMC + 15-min POI + sweep (all confluences)", dict(be=True, poi=True, sweep=True)),
        ("SMC 2R target instead of 4R", dict(be=True, poi=False, sweep=False, target_r=2.0)),
    ]
    for name, kw in runs:
        res = {}
        for i in range(1, len(days)):
            x = smc_day(days[i][0], days[i][1], days[i - 1][1], **kw)
            if x:
                res[days[i][0]] = x
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        wins = sum(1 for v in res.values() if (v[3] - v[1]) * v[0] > 0)
        print("== %s: %d trades, gross win rate %.0f%%, exits %s" % (name, len(res), 100.0 * wins / max(1, len(res)), hows))
        rq.run_risk(name[:10], res, alld)
        rq.run_risk(name[:10], res, alld, long_only=True)


if __name__ == "__main__":
    main()
