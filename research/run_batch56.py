"""Strategy batch 56: volatility breakout with an adaptive k and a moving-average score, same day (scout run
13, candidate S13-2). Research only. Under Jose's standing instruction to keep finding and backtesting
(PLAYBOOK step 4). RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Reported, snippets only): Korean study notes (sangmandu.gitbook.io/til/2021/may/3; the book behind
them not confirmed): daily noise = 1 - |open - close| / (high - low); k = the 20-day average noise; buy
when price rises above today's open + k x yesterday's range; position weight = the moving-average score
(the share of the 3-, 5-, 10- and 20-day averages that the close is above). The source sells at the next
open (an overnight hold); our same-day port is Judgment.

Data: QQQ and SPY 1-minute SIP bars 2016-2026 and their daily files (raw prices). Costs: $0.0035 a share +
1 cent slippage each side (also 2 cents). Long only (the source gives only the buy). Flat every night.
Early-close days skipped.

VB  Before the open, from daily bars up to yesterday: k = the average of 1 - |O-C|/(H-L) over the last 20
    sessions (a session with H = L counts as noise 1); R = yesterday's high minus low; score = the share of
    the 3-, 5-, 10- and 20-day averages of the close (ending yesterday) that yesterday's close is above
    (0, 0.25, 0.5, 0.75 or 1). Score 0: no trade. Level = today's 09:30 open (the first minute's open) +
    k x R. From the 09:31 minute to the 15:30 minute, the first minute whose high reaches the level: buy at
    the level (at the minute's open if it opens above it). Size = score x the account. No stop. Out at the
    close of the 15:55 minute.
Control VBc: the classic fixed rule, k = 0.5, full size every day, same entry and exit.
Information: adaptive k at full size (no score); k = 0.5 with the score.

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
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402


def pre_open(daily):
    """{iso: (k20, yesterday's range, score)} from daily rows [iso, o, h, l, c, ...] up to the day before."""
    out = {}
    for i in range(20, len(daily)):
        past = daily[i - 20:i]
        k = sum(1.0 if r[2] == r[3] else 1 - abs(r[1] - r[4]) / (r[2] - r[3]) for r in past) / 20
        closes = [r[4] for r in daily[:i]][-20:]
        c = closes[-1]
        score = sum(1 for n in (3, 5, 10, 20) if c > sum(closes[-n:]) / n) / 4
        y = daily[i - 1]
        out[daily[i][0]] = (k, y[2] - y[3], score)
    return out


def breakout(days, pre, adaptive=True, use_score=True):
    res = {}
    for d, bars in days:
        if d in cm.EARLY:
            continue
        p = pre.get(d.isoformat())
        if not p:
            continue
        k, rng, score = p
        size = score if use_score else 1.0
        if size <= 0 or rng <= 0:
            continue
        level = bars[0][1] + (k if adaptive else 0.5) * rng
        t931, t1530, t1555 = cm.ts_at(d, "09:31"), cm.ts_at(d, "15:30"), cm.ts_at(d, "15:55")
        x = [b for b in bars if b[0] == t1555]
        if not x:
            continue
        for b in bars:
            if b[0] < t931:
                continue
            if b[0] > t1530:
                break
            if b[2] >= level:
                res[d] = [(max(level, b[1]), x[0][4], size)]
                break
    return res


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        pre = pre_open(b47.daily_rows(sym))
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)), flush=True)
        r = breakout(days, pre)
        L["VB", sym] = b47.show_1x("VB adaptive k + MA score, long, out 15:55", r, alld)
        if sym == "QQQ":
            R = r
            L["VBc"] = b47.show_1x("  control VBc: k 0.5, full size", breakout(days, pre, False, False), alld)
            b47.show_1x("  info adaptive k, full size", breakout(days, pre, True, False), alld)
            b47.show_1x("  info k 0.5 with the score", breakout(days, pre, False, True), alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("VB", R)
    print("\n==== gates")
    b48.verdict("VB", L["VB", "QQQ"], L["VBc"], L["VB", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
