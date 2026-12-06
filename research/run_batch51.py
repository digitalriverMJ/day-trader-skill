"""Strategy batch 51: VIX settlement-day morning fade (scout run 8, candidate S8-3). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Reported, snippets only): Cboe VIX FAQ (VIX futures and options settle on a Special Opening
Quotation built from SPX option opening prices, normally on a Wednesday) and a MenthorQ guide (brief
SPX volatility in the opening minutes of settlement days; no data given). The rule is our Judgment.

Settlement dates (Cboe's published calendar rule, applied by us; Judgment): for each month, the
Wednesday 30 days before the third Friday of the FOLLOWING month. If that third Friday is not a
trading day, 30 days before the trading day just before it. If the date found is not a trading day,
the trading day just before it. Trading days = days in our QQQ 1-minute file.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Costs: $0.0035 a share + 1 cent slippage each side
(also 2 cents). 1x the account. Flat every night.

VS  On each settlement day: m = the close of the 09:59 minute / the 09:30 open - 1. If m > 0, sell
    short at the open of the 10:00 minute; if m < 0, buy; m = 0: no trade. Out at the close of the
    11:59 minute (12:00). No stop.
Control VSc: the same rule on every other Wednesday.
Information: out at the close instead of 12:00; only when |m| is above its median on the settlement
days (median over 2016-2022 only).

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose (nothing more). D2 positive at 1 cent but missing a gate:
near miss, recorded. D3 not positive, or not above its control: failed, kept with its cause.
Judgment note written now: about 130 events, so G1 is a high bar.
"""
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402


def third_friday(y, m):
    d = datetime.date(y, m, 15)
    return d + datetime.timedelta(days=(4 - d.weekday()) % 7)


def settlement_days(trading):
    tset, out = set(trading), set()
    first, last = trading[0], trading[-1]
    y, m = first.year, first.month
    while datetime.date(y, m, 1) <= last:
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        f = third_friday(ny, nm)
        if f not in tset and f <= last:
            f = max(d for d in trading if d < f)
        s = f - datetime.timedelta(days=30)
        while s >= first and s not in tset:
            s -= datetime.timedelta(days=1)
        if first <= s <= last:
            out.add(s)
        y, m = ny, nm
    return out


def fade(days, which, exit_at="11:59", min_abs=None):
    res, moves = {}, {}
    for d, bars in days:
        if d not in which:
            continue
        t959, t1000 = cm.ts_at(d, "09:59"), cm.ts_at(d, "10:00")
        tx = cm.ts_at(d, exit_at) if exit_at != "close" else None
        a = [b for b in bars if b[0] == t959]
        e = [b for b in bars if b[0] == t1000]
        x = [b for b in bars if b[0] == tx] if exit_at != "close" else [bars[-1]]
        if not (a and e and x):
            continue
        m = a[0][4] / bars[0][1] - 1
        moves[d] = abs(m)
        if m == 0 or (min_abs is not None and abs(m) <= min_abs):
            continue
        res[d] = [(e[0][1], x[0][4], -1.0 if m > 0 else 1.0)]
    return res, moves


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        alld = [d for d, _ in days]
        sd = settlement_days(alld)
        others = {d for d in alld if d.weekday() == 2 and d not in sd}
        print("\n==== %s 1-minute, %s to %s, %d days; %d settlement days (%d on a Wednesday)"
              % (sym, alld[0], alld[-1], len(alld), len(sd), sum(1 for d in sd if d.weekday() == 2)))
        r, mv = fade(days, sd)
        L["VS", sym] = b47.show_1x("VS settlement-day fade 10:00 -> 12:00", r, alld)
        if sym == "QQQ":
            R = r
            L["VSc"] = b47.show_1x("  control VSc: other Wednesdays", fade(days, others)[0], alld)
            b47.show_1x("  info out at the close", fade(days, sd, exit_at="close")[0], alld)
            early = sorted(v for d, v in mv.items() if d.year <= 2022)
            med = early[len(early) // 2]
            b47.show_1x("  info only |move| above the 2016-22 median", fade(days, sd, min_abs=med)[0], alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("VS", R)
    print("\n==== gates")
    b48.verdict("VS", L["VS", "QQQ"], L["VSc"], L["VS", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
