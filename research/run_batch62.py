"""Strategy batch 62: Friday 30-minute opening-range breakout on QQQ (scout run 20, S20-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (rule Verified from the repo's own text by the scout helper; results Reported):
github.com/Shahmiruuu/Friday-ORB, docs/MODEL_SPEC.md. The author chose Friday from a search across
weekdays (17 trials reported) on May 2018 to 12 Jun 2026 data, so our periods OUTSIDE that sample
(2016-01-04 to 2018-04-30, and 2026-06-15 to 2026-12-02) are the honest test of the weekday choice.
No code from the repo was read or run; the rule below is written from its description.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Costs $0.0035 a share + 1 cent each side (also 2 cents).
1x the account per trade. Flat every night. Early-close days: no trade.

FO  Fridays only (the last session of the week if Friday is a holiday is NOT used; Fridays only).
    Range = the high and low of the 09:30-09:59 minutes; w = high - low. From the 10:00 minute to the
    day's last minute, stop orders rest at both edges: the first minute whose high reaches the upper
    edge buys there, whose low reaches the lower edge sells short there; a minute that OPENS beyond an
    edge fills at its open. A minute that touches both edges with its open inside: the edge nearer the
    open (Judgment). One trade a day. Stop = entry -/+ w, never moved; a minute opening beyond the stop
    fills at its open, else at the stop. If the entry minute itself also reaches the stop, the stop
    counts as hit in that minute (conservative). No target. Otherwise out at the close of the last
    minute.
Controls: FOc = the same rule Monday to Thursday (G3 must beat it).
Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats FOc on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 HO  (extra, because Friday was picked by a search) positive at 1 cent on the days outside the
     author's sample: 2016-01-04 to 2018-04-30 plus 2026-06-15 to 2026-12-02.
 G5  (only if the others pass) the shuffle test, on a weekend or overnight.
Decision rules: D1 passing all of G1-G4, G6 and HO: PROPOSED to Jose. D2 positive at 1 cent but
missing a gate: near miss. D3 not positive, or not above FOc: failed, kept with its cause.
Judgment notes written now: about 550 Fridays; a weekday chosen by search usually shrinks out of sample.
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

HO_A = (datetime.date(2016, 1, 4), datetime.date(2018, 4, 30))
HO_B = (datetime.date(2026, 6, 15), datetime.date(2026, 12, 2))


def orb_day(d, bars):
    t10 = cm.ts_at(d, "10:00")
    rng = [b for b in bars if b[0] < t10]
    rest = [b for b in bars if b[0] >= t10]
    if len(rng) < 25 or not rest:
        return None
    hi, lo = max(b[2] for b in rng), min(b[3] for b in rng)
    w = hi - lo
    if w <= 0:
        return None
    side = entry = None
    k0 = None
    for k, b in enumerate(rest):
        o = b[1]
        if o >= hi:
            side, entry = 1, o
        elif o <= lo:
            side, entry = -1, o
        else:
            up, dn = b[2] >= hi, b[3] <= lo
            if up and dn:
                side, entry = (1, hi) if hi - o <= o - lo else (-1, lo)
            elif up:
                side, entry = 1, hi
            elif dn:
                side, entry = -1, lo
        if side:
            k0 = k
            break
    if not side:
        return None
    stop = entry - side * w
    b = rest[k0]
    if (side > 0 and b[3] <= stop) or (side < 0 and b[2] >= stop):
        return (entry, stop, float(side))
    for b in rest[k0 + 1:]:
        if side > 0 and b[1] <= stop:
            return (entry, b[1], 1.0)
        if side < 0 and b[1] >= stop:
            return (entry, b[1], -1.0)
        if (side > 0 and b[3] <= stop) or (side < 0 and b[2] >= stop):
            return (entry, stop, float(side))
    return (entry, rest[-1][4], float(side))


def run(days, fridays):
    res = {}
    for d, bars in days:
        if d in cm.EARLY or (d.weekday() == 4) != fridays:
            continue
        t = orb_day(d, bars)
        if t:
            res[d] = [t]
    return res


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        r = run(days, True)
        L["FO", sym] = b47.show_1x("FO Friday 30-minute ORB, stop 1 range, to the close", r, alld)
        if sym == "QQQ":
            R = r
            L["FOc"] = b47.show_1x("  control FOc: same rule Monday-Thursday", run(days, False), alld)
            ho = [d for d in alld if HO_A[0] <= d <= HO_A[1] or HO_B[0] <= d <= HO_B[1]]
            L["HO"] = b47.show_1x("  HO: outside the author's sample only", {d: v for d, v in r.items() if d in set(ho)}, ho)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("FO", R)
    print("\n==== gates")
    b48.verdict("FO", L["FO", "QQQ"], L["FOc"], L["FO", "SPY"][0.01][0]["total_pct"] > 0, g6)
    print("  HO (outside the author's sample) positive at 1 cent: %s"
          % ("pass" if L["HO"][0.01][0]["total_pct"] > 0 else "FAIL (so no D1)"))


if __name__ == "__main__":
    main()
