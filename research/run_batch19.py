"""Strategy batch 19: "look everywhere" sweep, price-level rules (Jose, 4 Dec 2026). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ and SPY 1-minute SIP bars 2016-2026.

Sources (all Reported: the helpers could open no page, so these come from search summaries; every
detail the summaries did not give is my Judgment, fixed here before the run):
  P1 R-Breaker: Chinese CSI 300 futures system (vn.py community zhuanlan.zhihu.com/p/100533431; BigQuant;
     SJTU thesis). Claimed Sharpe about 2 on IF 1-minute bars 2010-2019 after splitting the legs; no costs.
  P2 Oops: Larry Williams (also DeMark's TD Open); Unger Academy test on the DAX, positive, fading after 2022.
  P3 80-20: Connors & Raschke, Street Smarts (1995); MQL5 article 2785. No backtest found.
  P4 Camarilla pivots: Nick Scott; QuantifiedStrategies found "no super profits"; an ES 5-minute TradingView
     test, profit factor 1.27, costs not stated.
  P5 Prior-day last-hour extreme: QuantifiedStrategies (Oddmund Groette), SPY, longs +15.9% over 136 trades,
     shorts +9.4% over 187, costs not stated, not updated after 2019.

Common to all: yesterday's O, H, L, C come from yesterday's regular-session 1-minute bars (H = highest high,
L = lowest low, C = the last minute's close, O = the first minute's open); on an ex-dividend day the dividend
is subtracted from all four. Signals use completed 1-minute bars; a "close above X" fills at the next
minute's open; a stop-order entry at a level fills at that level (or at the bar's open if it opened beyond
it). Everything is flat at the 15:59 close (12:59 on early-close days). A minute touching the stop and the
target counts as the stop.

P1 R-Breaker (1x, no stop):
   SellSetup = H + 0.35(C - L)       BuySetup = L - 0.35(H - C)
   SellEnter = 1.07/2 (H + L) - 0.07 L   BuyEnter = 1.07/2 (H + L) - 0.07 H
   BuyBreak  = SellSetup + 0.25(SellSetup - BuySetup)   SellBreak = BuySetup - 0.25(SellSetup - BuySetup)
   Flat: a 1-minute close above BuyBreak -> long; below SellBreak -> short.
   Long, and today's high so far above SellSetup, and a close below SellEnter -> reverse to short.
   Short, and today's low so far below BuySetup, and a close above BuyEnter -> reverse to long.
   Any number of trades a day, the classic rules (no stop).
   P1t trend leg only: the first breakout of the day, held to the close.
   P1r reversal leg only: flat, today's high above SellSetup then a close below SellEnter -> short (mirror for
       long); the first such signal of the day, held to the close.
   Control P1c: P1's trades with coin-flip directions (same entry and exit minutes, fixed seed).
P2 Oops (risk 1% of the account, at most 4x): today opens below yesterday's L -> buy stop at L, from 09:31 to
   15:00; stop 1 cent below today's low before the entry minute; hold to the close. Mirror for QQQ/SPY short:
   open above yesterday's H, sell stop at H, stop 1 cent above today's high so far. P2L long side alone.
   Control P2c: the same entries and stop distances, coin-flip direction.
P3 80-20 (risk 1%, at most 4x): yesterday opened in the top 20% of its range and closed in the bottom 20%.
   Today must first trade at least 0.05% below yesterday's L (the book: 5-15 ticks); then a buy stop at L
   (until 15:00); stop 1 cent below today's low so far; hold to the close (the book trails; Judgment: close).
   Mirror for the short (opened bottom 20%, closed top 20%, trades 0.05% above H, sell stop at H).
   Control P3x: the same failed-break entry on EVERY day (no 80-20 filter). Control P3c: coin flip.
P4 Camarilla (risk 1%, at most 4x): H3 = C + 1.1(H - L)/4, H4 = C + 1.1(H - L)/2; L3, L4 mirror.
   Only days that open between L3 and H3.
   P4f fade: the first minute reaching H3 -> short at H3, stop 1 cent above H4, target yesterday's C; or the
       first minute reaching L3 -> long at L3, stop 1 cent below L4, target C. Whichever comes first; one a day.
   P4b breakout: the first 1-minute close above H4 -> long at the next open, stop 1 cent below H3; first
       close below L4 -> short, stop 1 cent above L3. One a day, held to the close.
   Controls P4fc, P4bc: coin-flip direction, same entries and stop distances (no target for P4fc).
P5 Prior-day last-hour extreme (1x, no stop; the author found stops and targets hurt): yesterday's session low
   printed in its last hour -> buy today's 09:30 open; yesterday's high printed in its last hour -> short at
   the open; both or neither -> no trade. Out at the 11:29 minute's close (11:30).
   P5L, P5S each leg alone. Controls: P5c coin flip on the same days; P5a always long 09:30-11:29 every day.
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

CUTOFF = "15:00"


def with_prior(days, prev):
    """Yield (d, bars, (O, H, L, C), yesterday's bars) with the dividend subtracted."""
    for k in range(1, len(days)):
        d, bars = days[k]
        yd, yb = days[k - 1]
        div = prev.get(d.isoformat(), (0.0, 0.0))[1]
        O = yb[0][1] - div
        H = max(b[2] for b in yb) - div
        L = min(b[3] for b in yb) - div
        C = yb[b3.last_i(yd, yb)][4] - div
        if H > L:
            yield d, bars, (O, H, L, C), yd, yb


def rbreaker_levels(H, L, C):
    ss = H + 0.35 * (C - L)
    bs = L - 0.35 * (H - C)
    se = 1.07 / 2 * (H + L) - 0.07 * L
    be = 1.07 / 2 * (H + L) - 0.07 * H
    bb = ss + 0.25 * (ss - bs)
    sb = bs - 0.25 * (ss - bs)
    return ss, bs, se, be, bb, sb


def rbreaker(days, prev, mode="full", coin=False, seed=31):
    rng = random.Random(seed)
    res = {}
    for d, bars, (O, H, L, C), _, _ in with_prior(days, prev):
        ss, bs, se, be, bb, sb = rbreaker_levels(H, L, C)
        end = b3.last_i(d, bars)
        pos, entry, trades = 0, None, []
        hi, lo = bars[0][2], bars[0][3]
        done = False
        for i in range(0, end):
            b = bars[i]
            hi, lo = max(hi, b[2]), min(lo, b[3])
            c = b[4]
            want = pos
            if mode == "full":
                if pos == 0:
                    want = 1 if c > bb else -1 if c < sb else 0
                elif pos > 0 and hi > ss and c < se:
                    want = -1
                elif pos < 0 and lo < bs and c > be:
                    want = 1
            elif mode == "trend" and not done:
                want = 1 if c > bb else -1 if c < sb else 0
            elif mode == "rev" and not done:
                want = -1 if (hi > ss and c < se) else 1 if (lo < bs and c > be) else 0
            if want != pos:
                px = bars[i + 1][1]
                if pos:
                    trades.append((entry, px, float(pos)))
                pos, entry = want, px
                if mode != "full":
                    done = True
        if pos:
            trades.append((entry, bars[end][4], float(pos)))
        if trades:
            if coin:
                trades = [(e, x, rng.choice((1.0, -1.0))) for e, x, _ in trades]
            res[d] = trades
    return res


def stop_entry(bars, d, start, level, side, stop_pad=0.01):
    """First minute from `start` to the cutoff whose range reaches `level` (from the other side).
    Returns (k, entry, stop) or None. Stop = today's extreme before minute k, 1 cent beyond."""
    t_end = cm.ts_at(d, CUTOFF)
    for k in range(max(1, start), len(bars)):
        b = bars[k]
        if b[0] >= t_end:
            return None
        if (side > 0 and b[2] >= level) or (side < 0 and b[3] <= level):
            entry = max(b[1], level) if side > 0 else min(b[1], level)
            if side > 0:
                stop = min(x[3] for x in bars[:k]) - stop_pad
            else:
                stop = max(x[2] for x in bars[:k]) + stop_pad
            if (entry - stop) * side <= 0.01:
                return None
            return k, entry, stop
    return None


def finish(res, d, bars, k, side, entry, stop, target, coin, rng):
    if coin:
        dist = abs(entry - stop)
        side = rng.choice((1, -1))
        stop = entry - side * dist
        target = None
    px, how = b3.sim_to(bars, k, b3.last_i(d, bars), side, entry, stop, target)
    res[d] = (side, entry, stop, px, how)


def oops(days, prev, coin=False, seed=32):
    rng = random.Random(seed)
    res = {}
    for d, bars, (O, H, L, C), _, _ in with_prior(days, prev):
        o = bars[0][1]
        side = 1 if o < L else -1 if o > H else 0
        if not side:
            continue
        got = stop_entry(bars, d, 1, L if side > 0 else H, side)
        if got:
            k, entry, stop = got
            finish(res, d, bars, k, side, entry, stop, None, coin, rng)
    return res


def eighty_twenty(days, prev, filt=True, coin=False, seed=33):
    rng = random.Random(seed)
    res = {}
    for d, bars, (O, H, L, C), _, _ in with_prior(days, prev):
        R = H - L
        up_shape = (O - L) / R >= 0.8 and (C - L) / R <= 0.2   # opened top, closed bottom -> long setup
        dn_shape = (O - L) / R <= 0.2 and (C - L) / R >= 0.8   # opened bottom, closed top -> short setup
        best = None
        for side in (1, -1):
            if filt and not (up_shape if side > 0 else dn_shape):
                continue
            pierce = L * (1 - 0.0005) if side > 0 else H * (1 + 0.0005)
            kp, t_cut = None, cm.ts_at(d, CUTOFF)
            for k, b in enumerate(bars):
                if b[0] >= t_cut:
                    break
                if (side > 0 and b[3] <= pierce) or (side < 0 and b[2] >= pierce):
                    kp = k
                    break
            if kp is None:
                continue
            got = stop_entry(bars, d, kp + 1, L if side > 0 else H, side)
            if got and (best is None or got[0] < best[0][0]):
                best = (got, side)
        if best:
            (k, entry, stop), side = best
            finish(res, d, bars, k, side, entry, stop, None, coin, rng)
    return res


def camarilla(days, prev, kind, coin=False, seed=34):
    rng = random.Random(seed)
    res = {}
    for d, bars, (O, H, L, C), _, _ in with_prior(days, prev):
        R = H - L
        h3, h4, l3, l4 = C + 1.1 * R / 4, C + 1.1 * R / 2, C - 1.1 * R / 4, C - 1.1 * R / 2
        o = bars[0][1]
        if not (l3 < o < h3):
            continue
        end = b3.last_i(d, bars)
        for k in range(0, end):
            b = bars[k]
            if kind == "fade":
                if b[2] >= h3 or b[3] <= l3:
                    if b[2] >= h3 and b[3] <= l3:
                        break
                    side = -1 if b[2] >= h3 else 1
                    entry = max(b[1], h3) if side < 0 else min(b[1], l3)
                    stop = h4 + 0.01 if side < 0 else l4 - 0.01
                    if (entry - stop) * side <= 0.01:
                        break
                    finish(res, d, bars, k, side, entry, stop, C, coin, rng)
                    break
            else:
                c = b[4]
                if c > h4 or c < l4:
                    side = 1 if c > h4 else -1
                    entry = bars[k + 1][1]
                    stop = h3 - 0.01 if side > 0 else l3 + 0.01
                    if (entry - stop) * side <= 0.01:
                        break
                    finish(res, d, bars, k + 1, side, entry, stop, None, coin, rng)
                    break
    return res


def last_hour_extreme(days, prev, kind="both", coin=False, seed=35):
    rng = random.Random(seed)
    res = {}
    for d, bars, (O, H, L, C), yd, yb in with_prior(days, prev):
        i1130 = rq.idx_at(bars, d, "11:30")
        if i1130 is None or i1130 < 60:
            continue
        x = bars[i1130 - 1][4]
        if kind == "always":
            res[d] = [(bars[0][1], x, 1.0)]
            continue
        t_last = cm.ts_at(yd, b1.at_offset(yd, 60))
        k_hi = max(range(len(yb)), key=lambda j: yb[j][2])
        k_lo = min(range(len(yb)), key=lambda j: yb[j][3])
        hi_late, lo_late = yb[k_hi][0] >= t_last, yb[k_lo][0] >= t_last
        if hi_late == lo_late:
            continue
        side = 1.0 if lo_late else -1.0
        if (kind == "long" and side < 0) or (kind == "short" and side > 0):
            continue
        if coin:
            side = rng.choice((1.0, -1.0))
        res[d] = [(bars[0][1], x, side)]
    return res


def main():
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("==== %s %s to %s, %d days\n" % (sym, alld[0], alld[-1], len(alld)))
        print("== P1 R-Breaker (1x, no stop)")
        p1 = rbreaker(days, prev)
        print("  P1 %s: %d trades on %d days" % (sym, sum(len(v) for v in p1.values()), len(p1)))
        b1.eq_line("P1 %s R-Breaker, all rules" % sym, p1, alld)
        b1.eq_line("P1t %s trend leg only" % sym, rbreaker(days, prev, "trend"), alld)
        b1.eq_line("P1r %s reversal leg only" % sym, rbreaker(days, prev, "rev"), alld)
        b1.eq_line("P1c %s control: coin flip" % sym, rbreaker(days, prev, coin=True), alld)
        print("== P2 Oops (risk 1%, <= 4x)")
        p2 = oops(days, prev)
        b17_show("P2 %s Oops, both sides" % sym, p2, alld)
        b17_show("P2L %s long side only" % sym, {d: v for d, v in p2.items() if v[0] > 0}, alld)
        b17_show("P2c %s control: coin flip" % sym, oops(days, prev, coin=True), alld)
        print("== P3 80-20 (risk 1%, <= 4x)")
        b17_show("P3 %s 80-20" % sym, eighty_twenty(days, prev), alld)
        b17_show("P3x %s control: every day" % sym, eighty_twenty(days, prev, filt=False), alld)
        b17_show("P3c %s control: coin flip" % sym, eighty_twenty(days, prev, coin=True), alld)
        print("== P4 Camarilla (risk 1%, <= 4x)")
        b17_show("P4f %s fade H3/L3, target C" % sym, camarilla(days, prev, "fade"), alld)
        b17_show("P4fc %s control: coin flip" % sym, camarilla(days, prev, "fade", coin=True), alld)
        b17_show("P4b %s breakout H4/L4" % sym, camarilla(days, prev, "break"), alld)
        b17_show("P4bc %s control: coin flip" % sym, camarilla(days, prev, "break", coin=True), alld)
        print("== P5 Prior-day last-hour extreme, open -> 11:30 (1x)")
        b1.eq_line("P5 %s both legs" % sym, last_hour_extreme(days, prev), alld)
        b1.eq_line("P5L %s long leg" % sym, last_hour_extreme(days, prev, "long"), alld)
        b1.eq_line("P5S %s short leg" % sym, last_hour_extreme(days, prev, "short"), alld)
        b1.eq_line("P5c %s control: coin flip" % sym, last_hour_extreme(days, prev, coin=True), alld)
        b1.eq_line("P5a %s control: always long" % sym, last_hour_extreme(days, prev, "always"), alld)
        print()


def b17_show(nm, res, alld):
    hows = {}
    for v in res.values():
        hows[v[4]] = hows.get(v[4], 0) + 1
    print("  %s: %d trades, exits %s" % (nm, len(res), hows))
    rq.run_risk(nm[:30], res, alld)


if __name__ == "__main__":
    main()
