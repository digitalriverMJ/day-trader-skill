"""Strategy batch 50: third-Friday morning short (scout run 7, candidate S7-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Reported, conference-program snippets only): Baltussen, Terstegge and Whelan, the third Friday
price spike (ASSA 2025 program): on monthly option-expiry Fridays index futures rise into the 09:30
special opening settlement and "fully revert by about noon"; stronger on quarterly (triple witching)
expiries. Our nearest tested line is Card 42 (batch 17: short the same Fridays open to close, a MIX-A
member).

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Costs: $0.0035 a share + 1 cent slippage each side
(also 2 cents). 1x the account. Flat every night.

TF  On each third Friday (a Friday dated the 15th to the 21st, Card 42's convention; a holiday Friday is
    skipped): sell QQQ short at the open of the 09:31 minute, buy back at the close of the 11:59 minute
    (12:00). No stop.
Control TFc: the same short 09:31 -> 12:00 on every OTHER Friday.
Information: Card 42 re-printed (open to close, same days); quarterly expiries only (March, June,
September, December); only when the 09:30 open is above yesterday's close; short from the 09:30 open.

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose (nothing more). D2 positive at 1 cent but missing a gate:
near miss, recorded. D3 not positive, or not above its control: failed, kept with its cause.
Judgment note written now: about 130 events in 2016-2026, so G1 (t >= 3) is a high bar for this line.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch17 as b17  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402


def morning_short(days, prev, third=True, quarterly=False, gap_up=False, at_open=False):
    res = {}
    for d, bars in days:
        if d.weekday() != 4 or (15 <= d.day <= 21) != third:
            continue
        if quarterly and d.month not in (3, 6, 9, 12):
            continue
        if gap_up:
            p = prev.get(d.isoformat())
            if not p or bars[0][1] <= p[0] - p[1]:
                continue
        t931, t1159 = cm.ts_at(d, "09:31"), cm.ts_at(d, "11:59")
        e = [b for b in bars if b[0] == t931]
        x = [b for b in bars if b[0] == t1159]
        if not e or not x:
            continue
        res[d] = [(bars[0][1] if at_open else e[0][1], x[0][4], -1.0)]
    return res


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        r = morning_short(days, prev)
        L["TF", sym] = b47.show_1x("TF third-Friday short 09:31 -> 12:00", r, alld)
        if sym == "QQQ":
            R = r
            L["TFc"] = b47.show_1x("  control TFc: other Fridays", morning_short(days, prev, third=False), alld)
            b47.show_1x("  info Card 42 (open to close, same days)", b17.card42(days), alld)
            b47.show_1x("  info quarterly expiries only", morning_short(days, prev, quarterly=True), alld)
            b47.show_1x("  info only after an open above yesterday's close", morning_short(days, prev, gap_up=True), alld)
            b47.show_1x("  info short from the 09:30 open", morning_short(days, prev, at_open=True), alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("TF", R)
    print("\n==== gates")
    b48.verdict("TF", L["TF", "QQQ"], L["TFc"], L["TF", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
