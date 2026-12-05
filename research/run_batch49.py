"""Strategy batch 49: hourly-open sweep and return (scout run 6, candidate S6-4). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Reported, search snippets only; no page could be opened): nqstats-based TradingView scripts
("NQ Hourly Retracement Levels", "NQ Hourly Retracements 12y Stats"), NQ 1-minute 2013-2025: when an
hour opens inside the prior hour's range and then sweeps the prior hour's high or low, price tends to
return to the hour's open, with odds that depend on the 20-minute bucket of the sweep. The source gives
probabilities, not a trade rule and no costs. Every trade detail below is our Judgment, fixed now.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Costs: $0.0035 a share + 1 cent slippage each side
(also 2 cents). 1x the account per trade. Flat every night.

HS  Hours starting 10:00, 11:00, 12:00, 13:00, 14:00, 15:00 (on early-close days only hours ending by
    12:59). Prior hour = the minutes from one hour before up to the minute before (for 10:00: 09:30-
    09:59). Hour open O = the open of the hour's first minute. Armed when O is strictly inside the
    prior hour's range (low < O < high).
    Short: the first minute in the hour's first 20 minutes whose high reaches the prior hour's high +
    1 cent -> sell short at that level (at the minute's open if it opened above). Long: mirror at the
    prior hour's low - 1 cent. A minute reaching both levels: no trade that hour.
    Target: O (the hour open). Stop: the same distance on the other side of the entry (1:1).
    Watched from the minute after the entry; a minute opening through a level fills at its open; a
    minute touching both counts as the stop. Not hit by the hour's last minute: out at its close.
    One trade per hour, at most six a day.
Control HSc: the same hours, entry minutes, entry prices and distances, coin-flip direction (seed 49).
Information: the continuation side (trade the break: long above the prior high, target and stop at the
same distances); sweeps in minutes 0-9 versus 10-19; each hour alone.

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose as a new shadow card (nothing more). D2 positive at 1 cent
but missing a gate: near miss, recorded. D3 not positive, or not above its control: failed, kept with
its cause.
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

HOURS = ("10:00", "11:00", "12:00", "13:00", "14:00", "15:00")


def walk(bars, k, end, side, entry, stop, target):
    for j in range(k + 1, end + 1):
        b = bars[j]
        if side > 0:
            if b[1] <= stop:
                return b[1]
            if b[1] >= target:
                return b[1]
            if b[3] <= stop:
                return stop
            if b[2] >= target:
                return target
        else:
            if b[1] >= stop:
                return b[1]
            if b[1] <= target:
                return b[1]
            if b[2] >= stop:
                return stop
            if b[3] <= target:
                return target
    return bars[end][4]


def sweeps(days, mode="fade", coin=False, bucket=None, hours=HOURS, seed=49):
    """{date: [(entry, exit, size)]}. mode 'fade' (the rule) or 'break' (continuation)."""
    rng = random.Random(seed)
    out = {}
    for d, bars in days:
        idx = {b[0]: i for i, b in enumerate(bars)}
        close_ts = cm.ts_at(d, "13:00" if d in cm.EARLY else "16:00")
        trades = []
        for hh in hours:
            h0 = cm.ts_at(d, hh)
            if h0 + 3600 > close_ts:
                continue
            k0 = idx.get(h0)
            if k0 is None:
                continue
            p0 = max(cm.ts_at(d, "09:30"), h0 - 3600)
            prior = [b for b in bars[:k0] if b[0] >= p0]
            if len(prior) < 20:
                continue
            ph, pl = max(b[2] for b in prior), min(b[3] for b in prior)
            o = bars[k0][1]
            if not (pl < o < ph):
                continue
            end = max(i for i in range(k0, len(bars)) if bars[i][0] < h0 + 3600)
            up, dn = ph + 0.01, pl - 0.01
            for k in range(k0, min(k0 + 20, end)):
                b = bars[k]
                hu, hd = b[2] >= up, b[3] <= dn
                if hu and hd:
                    break
                if not (hu or hd):
                    continue
                minute = (b[0] - h0) // 60
                if bucket is not None and not (bucket[0] <= minute <= bucket[1]):
                    break
                swept_high = hu
                entry = max(up, b[1]) if swept_high else min(dn, b[1])
                dist = abs(entry - o)
                if dist < 0.02:
                    break
                side = -1 if swept_high else 1
                if mode == "break":
                    side = -side
                if coin:
                    side = rng.choice((1, -1))
                target, stop = entry + side * dist, entry - side * dist
                px = walk(bars, k, end, side, entry, stop, target)
                trades.append((entry, px, float(side)))
                break
        if trades:
            out[d] = trades
    return out


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        r = sweeps(days)
        L["HS", sym] = b47.show_1x("HS hourly sweep, fade back to the hour open", r, alld)
        if sym == "QQQ":
            R = r
            L["HSc"] = b47.show_1x("  control HSc: coin flip", sweeps(days, coin=True), alld)
            b47.show_1x("  info continuation side", sweeps(days, mode="break"), alld)
            b47.show_1x("  info sweep in minutes 0-9", sweeps(days, bucket=(0, 9)), alld)
            b47.show_1x("  info sweep in minutes 10-19", sweeps(days, bucket=(10, 19)), alld)
            for hh in HOURS:
                b47.show_1x("  info hour %s only" % hh, sweeps(days, hours=(hh,)), alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("HS", R)
    print("\n==== gates")
    b48.verdict("HS", L["HS", "QQQ"], L["HSc"], L["HS", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
