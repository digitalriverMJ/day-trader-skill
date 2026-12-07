"""Strategy batch 55: intraday double top / double bottom limit retest (scout run 12, S12-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Verified in the README; no results given there): github.com/filussteve-cmyk/s4-bot, README.md,
read 7 Dec 2026: ES 5-minute regular-hours bars; a swing extreme L (5 bars each side) that pulls back at
least 10 points and is retested at least 30 minutes later; limit order at L, stop 2 points, target 7
points, one try per level per day, flat at the close.

Translation (Judgment, fixed now): ES points become fractions of price at an ES level of 5,000 (10 points
= 0.20%, 2 points = 0.04%, 7 points = 0.14%). The README's touch tolerance is dropped: a resting limit
fills whatever the touch bar's extreme turns out to be.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Costs: $0.0035 a share + 1 cent slippage each side (also
2 cents). 1x the account per trade. Flat every night. Early-close days skipped.

DT  5-minute bars aligned to the clock from 09:30 (09:30-09:34, ...). A swing high at bar i: its high is
    above the highs of the 5 bars before and the 5 bars after (strictly); it is known at the close of
    bar i+5. Swing low: mirror. A level L is armed once it is known AND, after bar i, price has traded at
    least 0.20% away from L (lows at or below L x 0.998 for a high). From the later of the arming minute
    and 30 minutes after bar i's end, on 1-minute bars: a sell limit at a high L fills in the first
    minute whose high is ABOVE L (at L, or at the minute's open if it opens above L); buy limit at a low
    mirror. Stop L x 1.0004 (short) / L x 0.9996 (long); target L x 0.9986 / L x 1.0014. A minute
    reaching the stop counts as the stop first (also in the fill minute); a minute opening through a
    level exits at its open. Not hit: out at the close of the 15:59 minute. One try per level, one
    position at a time, no new fill after 15:30, both sides (index card).
Control DTc: the same fill minutes and prices, the side by coin flip (seed 55), same stop and target.
Information: the 13 stocks, bottoms only (long); exits split by stop / target / close.

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: devil's advocate, then PROPOSED to Jose (nothing more). D2 positive at 1 cent
but missing a gate: near miss, recorded. D3 not positive, or not above its control: failed, kept with
its cause. Judgment note written now: the stop is only 0.04% of price, so costs are a large share of
each trade's risk; G6 is a high bar here.
"""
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

PULL, STOP, TGT, WAIT = 0.002, 0.0004, 0.0014, 30 * 60
STOCKS = ("AAPL", "AMD", "AMGN", "AMZN", "CMCSA", "CSCO", "GILD", "GOOGL", "INTC", "META", "MSFT", "NVDA", "TSLA")


def five(bars, d):
    t930 = cm.ts_at(d, "09:30")
    out = []
    for b in bars:
        g = (b[0] - t930) // 300
        if out and out[-1][0] == g:
            o = out[-1]
            out[-1] = (g, o[1], o[2], max(o[3], b[2]), min(o[4], b[3]), b[0])
        else:
            out.append((g, b[0], b[1], b[2], b[3], b[0]))   # (group, first t, open, high, low, last t)
    return out


def levels(f):
    """[(side to trade, L, pivot end ts, known ts)]; side -1 = short at a high, +1 = long at a low."""
    lv = []
    for i in range(5, len(f) - 5):
        hi, lo = f[i][3], f[i][4]
        if all(hi > f[j][3] for j in range(i - 5, i + 6) if j != i):
            lv.append((-1, hi, f[i][5] + 60, f[i + 5][5] + 60, i))
        if all(lo < f[j][4] for j in range(i - 5, i + 6) if j != i):
            lv.append((1, lo, f[i][5] + 60, f[i + 5][5] + 60, i))
    return lv


def day_trades(bars, d, sides=(-1, 1), coin=None):
    f = five(bars, d)
    t1530, t1559 = cm.ts_at(d, "15:30"), cm.ts_at(d, "15:59")
    end = max(i for i, b in enumerate(bars) if b[0] <= t1559)
    cands = []
    for side, L, pend, known, _i in levels(f):
        if side not in sides:
            continue
        away = L * (1 - PULL) if side < 0 else L * (1 + PULL)
        arm = None
        for b in bars:
            if b[0] < pend:
                continue
            if (side < 0 and b[3] <= away) or (side > 0 and b[2] >= away):
                arm = b[0] + 60
                break
        if arm is None:
            continue
        start = max(arm, known, pend + WAIT)
        for k, b in enumerate(bars):
            if b[0] < start:
                continue
            if b[0] > t1530 or k >= end:
                break
            if (side < 0 and b[2] > L) or (side > 0 and b[3] < L):
                px = b[1] if (side < 0 and b[1] > L) or (side > 0 and b[1] < L) else L
                cands.append((b[0], k, side, px))
                break
    cands.sort()
    trades, busy = [], 0
    for t0, k, side, px in cands:
        if t0 < busy:
            continue
        if coin is not None:
            side = coin.choice((1, -1))
        stop, tgt = px * (1 + STOP * -side), px * (1 + TGT * side)
        out, how, tx = bars[end][4], "close", bars[end][0]
        for j in range(k, end + 1):
            b = bars[j]
            if j > k and ((side > 0 and b[1] <= stop) or (side < 0 and b[1] >= stop)):
                out, how, tx = b[1], "stop", b[0]
                break
            if (side > 0 and b[3] <= stop) or (side < 0 and b[2] >= stop):
                out, how, tx = stop, "stop", b[0]
                break
            if j > k and ((side > 0 and b[1] >= tgt) or (side < 0 and b[1] <= tgt)):
                out, how, tx = b[1], "target", b[0]
                break
            if (side > 0 and b[2] >= tgt) or (side < 0 and b[3] <= tgt):
                out, how, tx = tgt, "target", b[0]
                break
        trades.append((px, out, float(side), how))
        busy = tx + 60
    return trades


def run(days, sides=(-1, 1), coin=None):
    res, hows = {}, {}
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        tr = day_trades(bars, d, sides, coin)
        if tr:
            res[d] = [t[:3] for t in tr]
            for t in tr:
                hows[t[3]] = hows.get(t[3], 0) + 1
    return res, hows


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)), flush=True)
        r, hows = run(days)
        L["DT", sym] = b47.show_1x("DT double top/bottom limit retest", r, alld)
        if sym == "QQQ":
            R = r
            print("  info exits:", hows)
            L["DTc"] = b47.show_1x("  control DTc: coin-flip side, same fills", run(days, coin=random.Random(55))[0], alld)
    allst, alld = {}, set()
    for s in STOCKS:
        days, _prev = ie.load(s)
        alld |= {d for d, _ in days}
        for d, v in run(days, sides=(1,))[0].items():
            allst.setdefault(d, []).extend(v)
    b47.show_1x("  info 13 stocks, bottoms only (long)", allst, sorted(alld))
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("DT", R)
    print("\n==== gates")
    b48.verdict("DT", L["DT", "QQQ"], L["DTc"], L["DT", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
