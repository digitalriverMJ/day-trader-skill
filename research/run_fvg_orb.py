"""5-minute range + fair-value-gap breakout ("This Scalping Strategy Works Everyday", Jesse Rogers /
Casper Trading, YouTube; rules from the auto-captions: Reported). Our version: QQQ 1-minute SIP bars,
2016-2026 (he trades one Nasdaq futures contract). Research only. Sent by Jose on 3 Dec 2026.

Rules as stated:
  range = high and low of the 09:30-09:35 candle. On 1-minute bars from 09:35, a candle that CLOSES
  above the range high (below the low for a short) is the breakout candle. A fair value gap: the candle
  after the breakout candle does not overlap the candle before it (long: low[k+1] > high[k-1]).
  Enter when that third candle closes (we fill at the next minute's open). Stop at the base of the
  breakout candle (its low; short: its high). Target 2R.
  Version A: only a gap made by the breakout candle itself.
  Version B: also later gaps (a retest), still with the stop at the ORIGINAL breakout candle.
ASSUMED (Judgment, not stated): one trade a day, entries until 11:00, flat at the close if neither the
stop nor the target is hit; risk 1% of equity per trade, at most 4x (as Cards 36/46).
Costs: $0.0035 a share + 1 cent slippage per side (also shown at 2 cents and none).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def fvg_day(d, bars, retest):
    if len(bars) < 30:
        return None
    hi = max(b[2] for b in bars[:5])
    lo = min(b[3] for b in bars[:5])
    t_end = cm.ts_at(d, "11:00")
    brk = None                                   # (side, index of the first candle that closed outside)
    for k in range(5, len(bars) - 2):
        if bars[k + 1][0] >= t_end:
            break
        b = bars[k]
        if brk is None:
            if b[4] > hi:
                brk = (1, k)
            elif b[4] < lo:
                brk = (-1, k)
            else:
                continue
        side, kb = brk
        if k != kb and not retest:
            return None
        # a gap whose middle candle is k (the breakout candle, or later ones in the same direction)
        if k == kb or (side > 0 and b[4] > hi) or (side < 0 and b[4] < lo):
            gap = bars[k + 1][3] > bars[k - 1][2] if side > 0 else bars[k + 1][2] < bars[k - 1][3]
            if gap:
                if k + 2 >= len(bars):
                    return None
                entry = bars[k + 2][1]
                stop = bars[kb][3] if side > 0 else bars[kb][2]
                if (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
                    return None
                r = abs(entry - stop)
                px, how = rc.sim(bars, k + 2, side, entry, stop, target=entry + side * 2 * r)
                return side, entry, stop, px, how
        if k == kb and not retest:
            return None
    return None


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    for name, retest in (("FVG breakout A (breakout candle only)", False), ("FVG breakout B (with retests)", True)):
        res = {}
        for d, bars in days:
            x = fvg_day(d, bars, retest)
            if x:
                res[d] = x
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        print("==", name, "exits", hows)
        rq.run_risk(name[:15], res, alld)
        rq.run_risk(name[:15], res, alld, long_only=True)


if __name__ == "__main__":
    main()
