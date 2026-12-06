"""Strategy batch 53: morning up, buy the afternoon (scout run 10, candidate S10-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Verified in the scanned text, OCR): "Old Timer", "Some Odd Trading Methods", The Magazine of
Wall Street, 20 Jul 1918, p. 617: "if the market is up on average from the opening figures at 11:10
a. m. it will react and be a purchase at 1:30 p. m., and that the close will be strong." The author
calls it a "crank" method and gives no record. The NYSE then traded 10:00-15:00.

Translation (Judgment, fixed now): the times are kept as minutes after the open (11:10 = 70 minutes,
13:30 = 210 minutes after a 10:00 open), so the check is the close of the 10:39 minute and the entry
the open of the 13:00 minute.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Costs: $0.0035 a share + 1 cent slippage each side (also
2 cents). 1x the account. Long only (the source gives only the buy). Early-close days skipped.

AU  If the close of the 10:39 minute is above the 09:30 open, buy at the open of the 13:00 minute, sell
    at the close of the 15:59 minute. No stop.
Control AUc: buy 13:00 -> close on EVERY day.
Information: the same on days down at 10:39; with the "react" filter (the 12:59 close below the 10:39
close); the literal clock (check 11:10, entry 13:30); the session-proportional times (check 11:01, entry
14:03).

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose (nothing more). D2 positive at 1 cent but missing a gate:
near miss, recorded. D3 not positive, or not above its control: failed, kept with its cause.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402


def afternoon(days, check="10:39", entry="13:00", want=1, react=False, every=False):
    res = {}
    for d, bars in days:
        if d in cm.EARLY:
            continue
        tc, te, tx = cm.ts_at(d, check), cm.ts_at(d, entry), cm.ts_at(d, "15:59")
        by = {b[0]: b for b in bars}
        c, e, x = by.get(tc), by.get(te), by.get(tx)
        if not (c and e and x):
            continue
        if not every:
            up = c[4] > bars[0][1]
            if (want > 0 and not up) or (want < 0 and (up or c[4] == bars[0][1])):
                continue
            if react:
                pre = by.get(te - 60)
                if not pre or not pre[4] < c[4]:
                    continue
        res[d] = [(e[1], x[4], 1.0)]
    return res


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        r = afternoon(days)
        L["AU", sym] = b47.show_1x("AU up at 10:39 -> buy 13:00, out at the close", r, alld)
        if sym == "QQQ":
            R = r
            L["AUc"] = b47.show_1x("  control AUc: buy 13:00 -> close every day", afternoon(days, every=True), alld)
            b47.show_1x("  info days DOWN at 10:39, same buy", afternoon(days, want=-1), alld)
            b47.show_1x("  info with the react filter", afternoon(days, react=True), alld)
            b47.show_1x("  info literal clock 11:10 / 13:30", afternoon(days, "11:10", "13:30"), alld)
            b47.show_1x("  info proportional 11:01 / 14:03", afternoon(days, "11:01", "14:03"), alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("AU", R)
    print("\n==== gates")
    b48.verdict("AU", L["AU", "QQQ"], L["AUc"], L["AU", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
