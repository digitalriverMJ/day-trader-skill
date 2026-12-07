"""Strategy batch 57: TTM Squeeze on 5-minute QQQ bars (scout run 14, candidate S14-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Reported, snippets only): John Carter's TTM Squeeze (barchart.com/education/technical-indicators/
ttm_squeeze): the squeeze is on while Bollinger(20, 2) lies inside Keltner(20, 1.5); trade the first bar
it fires, in the direction of the momentum histogram; a community script quoting Carter
(tradingview.com/script/9oGIxnJa/) waits for 5 or more squeeze bars and exits on the second fading
histogram bar. Every detail below that the snippets do not fix is our Judgment, fixed now.

Data: QQQ and SPY 1-minute SIP bars 2016-2026, regular hours only. Costs: $0.0035 a share + 1 cent
slippage each side (also 2 cents). 1x the account per trade. Flat every night. Early-close days skipped.

Bars: 5-minute bars aligned to the clock from 09:30, built from the 1-minute bars; the indicators run on
one continuous series of regular-hours 5-minute bars (yesterday's last bars feed today's first values).
Bollinger: 20-bar simple average of the close +/- 2 population standard deviations. Keltner (Judgment,
the ATR form): the same average +/- 1.5 x the 20-bar simple average of the true range. Squeeze on: both
Bollinger bands inside the Keltner bands. Momentum (Carter's simple form, not the regression form):
close - ((20-bar highest high + 20-bar lowest low) / 2 + the 20-bar average close) / 2.
SQ  A bar FIRES when the squeeze was on for at least the 5 bars before it and is off at this bar. If the
    firing bar ends between 10:00 and 15:30, enter at the open of the next minute: long if momentum > 0,
    short if < 0. Stop: the Keltner band on the other side at the firing bar (1-minute bars; a minute
    opening through it exits at its open). Exit at the open of the minute after the SECOND 5-minute bar
    (after the entry) whose |momentum| is below the previous bar's (fading bars need not be in a row),
    or at the stop, or at the close of the 15:55 minute. One position at a time.
Control SQc: the same entries and the same fade/close exits, the side by coin flip (seed 57), no stop.
Information: fires without the 5-bar minimum; the same entries held to 15:55 (stop kept); exits split.

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: devil's advocate, then PROPOSED to Jose (nothing more). D2 positive at 1 cent
but missing a gate: near miss, recorded. D3 not positive, or not above its control: failed, kept with its
cause.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402


def five_series(days):
    """[(date, o, h, l, c, end_ts, index of the last 1-minute bar in that day's list)] over all full days."""
    out = []
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        t930 = cm.ts_at(d, "09:30")
        cur = None
        for k, b in enumerate(bars):
            g = (b[0] - t930) // 300
            if cur and cur[0] == g:
                cur = [g, cur[1], max(cur[2], b[2]), min(cur[3], b[3]), b[4], b[0], k]
            else:
                if cur:
                    out.append((d,) + tuple(cur[1:]))
                cur = [g, b[1], b[2], b[3], b[4], b[0], k]
        out.append((d,) + tuple(cur[1:]))
    return out


def indicators(f):
    n = len(f)
    sq, mom, kup, klo = [None] * n, [None] * n, [None] * n, [None] * n
    tr = [0.0] * n
    for i in range(n):
        pc = f[i - 1][4] if i else f[i][4]
        tr[i] = max(f[i][2], pc) - min(f[i][3], pc)
    for i in range(20, n):
        cl = [x[4] for x in f[i - 19:i + 1]]
        m = sum(cl) / 20
        sd = math.sqrt(sum((c - m) ** 2 for c in cl) / 20)
        atr = sum(tr[i - 19:i + 1]) / 20
        bu, bl, ku, kl = m + 2 * sd, m - 2 * sd, m + 1.5 * atr, m - 1.5 * atr
        sq[i] = bu < ku and bl > kl
        hh = max(x[2] for x in f[i - 19:i + 1])
        ll = min(x[3] for x in f[i - 19:i + 1])
        mom[i] = f[i][4] - ((hh + ll) / 2 + m) / 2
        kup[i], klo[i] = ku, kl
    return sq, mom, kup, klo


def squeeze(days, min_on=5, hold=False, coin=None):
    byday = dict(days)
    f = five_series(days)
    sq, mom, kup, klo = indicators(f)
    res, hows = {}, {}
    busy_until = None
    for i in range(25, len(f)):
        d, end_t, kk = f[i][0], f[i][5], f[i][6]
        if not (sq[i] is False and all(sq[j] for j in range(i - min_on, i))):
            continue
        if not (cm.ts_at(d, "09:59") <= end_t <= cm.ts_at(d, "15:29")) or mom[i] == 0:
            continue
        if busy_until is not None and busy_until[0] == d and end_t + 60 <= busy_until[1]:
            continue
        bars = byday[d]
        t1555 = cm.ts_at(d, "15:55")
        last = max(k for k, b in enumerate(bars) if b[0] <= t1555)
        e = kk + 1
        if e >= last:
            continue
        side = 1.0 if mom[i] > 0 else -1.0
        stop = klo[i] if side > 0 else kup[i]
        entry = bars[e][1]
        if (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
            continue
        xk = last
        if not hold:
            fades, j = 0, i + 1
            while j < len(f) and f[j][0] == d and f[j][5] <= t1555:
                if abs(mom[j]) < abs(mom[j - 1]):
                    fades += 1
                    if fades == 2:
                        xk = min(f[j][6] + 1, last)
                        break
                j += 1
        px, how, xt = (bars[xk][1] if xk < last else bars[last][4]), ("fade" if xk < last else "close"), bars[xk][0]
        if coin is None:
            for k in range(e, xk + (1 if xk == last else 0)):
                b = bars[k]
                if k > e and ((side > 0 and b[1] <= stop) or (side < 0 and b[1] >= stop)):
                    px, how, xt = b[1], "stop", b[0]
                    break
                if (side > 0 and b[3] <= stop) or (side < 0 and b[2] >= stop):
                    px, how, xt = stop, "stop", b[0]
                    break
        else:
            side = coin.choice((1.0, -1.0))
        res.setdefault(d, []).append((entry, px, side))
        hows[how] = hows.get(how, 0) + 1
        busy_until = (d, xt)
    return res, hows


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)), flush=True)
        r, hows = squeeze(days)
        L["SQ", sym] = b47.show_1x("SQ TTM squeeze fire, 5-minute bars", r, alld)
        if sym == "QQQ":
            R = r
            print("  info exits:", hows)
            L["SQc"] = b47.show_1x("  control SQc: coin-flip side, same minutes", squeeze(days, coin=random.Random(57))[0], alld)
            b47.show_1x("  info fires without the 5-bar minimum", squeeze(days, min_on=1)[0], alld)
            b47.show_1x("  info held to 15:55 (stop kept)", squeeze(days, hold=True)[0], alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("SQ", R)
    print("\n==== gates")
    b48.verdict("SQ", L["SQ", "QQQ"], L["SQc"], L["SQ", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
