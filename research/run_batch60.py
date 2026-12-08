"""Strategy batch 60: pre-weekend / pre-holiday evening up (scout run 18, S18-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Verified quotes from the scanned text, read by the scout helper): Prill, Trading in Wheat
(1917), pp. 90-91; The Financial World market reports 1909-1916: traders "even up" before a weekend or
holiday, so a market that has run one way for several days tends to give some of it back late on the
last day. The QQQ rule is our Judgment.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. A session's close = the close of its last minute bar.
"Pre-gap session" = a session whose next session is 2 or more calendar days later (Fridays, and the
day before a market holiday). The last session in the file has no known next session: skipped.
Early-close days: no trade (no 15:00 bar).

EV  On a pre-gap session: m = the close of the 14:59 minute / the close four sessions earlier - 1.
    If m <= -X, buy QQQ at the open of the 15:00 minute; if m >= X, sell short there. Out at the close
    of the day's last minute. 1x the account, no stop. X = the 67th percentile of |m| over the
    2016-2022 pre-gap sessions (set separately for each symbol, no look at 2023+).
Controls: EVc = the same rule, same X, on every other session (next session the next calendar day);
EVx = the opposite side on the same pre-gap days (information, it is the mirror of EV).
Costs $0.0035 a share + 1 cent each side (also 2 cents).
Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats EVc on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if the others pass) the shuffle test, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose. D2 positive at 1 cent but missing a gate: near miss.
D3 not positive, or not above its control: failed, kept with its cause.
Judgment notes written now: about 560 pre-gap sessions, a third of them signalled, one hour each, so
G1 is a high bar; dividends are ignored in the four-day move (small next to X).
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


def rows(days):
    """(date, pre_gap, m, entry, exit) for sessions with a 14:59 and a 15:00 minute."""
    out = []
    for i in range(4, len(days) - 1):
        d, bars = days[i]
        if d in cm.EARLY:
            continue
        a = [b for b in bars if b[0] == cm.ts_at(d, "14:59")]
        e = [b for b in bars if b[0] == cm.ts_at(d, "15:00")]
        if not (a and e):
            continue
        ref = days[i - 4][1][-1][4]
        pre_gap = (days[i + 1][0] - d).days >= 2
        out.append((d, pre_gap, a[0][4] / ref - 1, e[0][1], bars[-1][4]))
    return out


def threshold(rs):
    early = sorted(abs(m) for d, g, m, _e, _x in rs if g and d.year <= 2022)
    return early[int(0.67 * (len(early) - 1))]


def ev(rs, x, want_gap, flip=False):
    res = {}
    for d, g, m, e, ex in rs:
        if g != want_gap or abs(m) < x:
            continue
        side = 1.0 if m < 0 else -1.0
        res[d] = [(e, ex, -side if flip else side)]
    return res


def main():
    L, R = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        alld = [d for d, _ in days]
        rs = rows(days)
        x = threshold(rs)
        n_gap = sum(1 for r in rs if r[1])
        print("\n==== %s 1-minute, %s to %s, %d days; %d pre-gap sessions; X = %.2f%%"
              % (sym, alld[0], alld[-1], len(alld), n_gap, 100 * x))
        r = ev(rs, x, True)
        L["EV", sym] = b47.show_1x("EV pre-weekend evening up 15:00 -> close", r, alld)
        if sym == "QQQ":
            R = r
            L["EVc"] = b47.show_1x("  control EVc: same rule, other sessions", ev(rs, x, False), alld)
            b47.show_1x("  info EVx: opposite side, same days", ev(rs, x, True, flip=True), alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("EV", R)
    print("\n==== gates")
    b48.verdict("EV", L["EV", "QQQ"], L["EVc"], L["EV", "SPY"][0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
