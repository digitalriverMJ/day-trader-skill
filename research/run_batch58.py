"""Strategy batch 58: single-stock leveraged-ETF close momentum, stocks long (scout run 17, S17-1).
Research only. Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Idea (Reported, snippets only: Bloomberg via Advisor Perspectives, 10 Aug 2026; arXiv 2610.39097;
Bessembinder 2025 via Alpha Architect): a 2x daily single-stock ETF must buy its stock near the close
on up days to reset its leverage, which may push the stock up in the last half hour. The rule is our
Judgment.

Launch dates (Reported, 8 Dec 2026, search results and news; issuer, exchange and SEC pages were
blocked here, so NONE is Verified; notes in research_notes/scout/2026-12-08-letf-dates.md, local).
The first date a 2x LONG single-stock ETF traded; where sources disagree, the LATER date is used:
"""
import datetime
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402

LAUNCH = {
    "NVDA": "2023-10-19", "TSLA": "2023-10-19",   # T-Rex NVDX, TSLT
    "AAPL": "2024-01-11", "GOOGL": "2024-01-11", "MSFT": "2024-01-11",  # T-Rex AAPX, GOOX, MSFX
    "META": "2024-01-22",                         # GraniteShares FBL raised to 2x
    "AMD": "2024-03-18", "AMZN": "2024-03-18",    # GraniteShares AMDL, AMZZ
    "INTC": "2025-02-13",                         # GraniteShares INTW
    "CSCO": "2025-06-25",                         # Direxion CSCL
}
NONE = ("AMGN", "CMCSA", "GILD")                  # no single-stock 2x long ETF found (not proven)
LAG = 30          # calendar days after the launch date before "after" starts (dates are uncertain)
HALF_A = ("NVDA", "TSLA", "META")                 # the earliest and largest funds
HALF_B = ("AAPL", "AMD", "AMZN", "GOOGL", "MSFT", "INTC", "CSCO")
FIRST_NONE = datetime.date(2023, 10, 19) + datetime.timedelta(days=LAG)

__doc__ += """
Rule L1 (each stock with a 2x ETF, only from LAUNCH + 30 calendar days): r = the close of the 15:29
minute / the previous close (less any dividend) - 1. If r >= X, buy at the open of the 15:30 minute,
sell at the close of the day's last minute. Long only. X = that stock's 67th percentile of r over
2016-2022 (no look at the after period). Early-close days: no trade. 1x the account, split equally
over the stocks that trade that day. Costs $0.0035 a share + 1 cent each side (also 2 cents).
Controls: A (before/after) = the same rule on the same stocks BEFORE their launch dates;
B (no fund) = the same rule on AMGN, CMCSA and GILD from 2023-11-18 (first launch + 30 days).
Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted, no-trade days 0).
 G2  2023-2026 positive with t >= 2.
 G3  beats control B on total return and t (1 cent); positive at 2 cents; AND mean return per trade
     after launch above control A's mean per trade before launch (the claimed effect is new flow).
 G4  travel: positive at 1 cent on BOTH halves of the list (NVDA, TSLA, META) and the other seven.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if the others pass) the shuffle test, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose (nothing more). D2 positive at 1 cent but missing a gate:
near miss. D3 not positive, or not above control B, or not above control A per trade: failed.
Judgment notes written now: the after period is only 1.5 to 3 years per stock, so G1 is a high bar;
the launch dates are Reported, and the 30-day lag is there so a date a few weeks off cannot decide it.
"""


def signals(sym):
    days, prev = ie.load(sym)
    rows = []
    for d, bars in days:
        if d in cm.EARLY or str(d) not in prev:
            continue
        pc, div = prev[str(d)]
        base = pc - div
        t1529, t1530 = cm.ts_at(d, "15:29"), cm.ts_at(d, "15:30")
        a = [b for b in bars if b[0] == t1529]
        e = [b for b in bars if b[0] == t1530]
        if not (a and e) or base <= 0:
            continue
        rows.append((d, a[0][4] / base - 1, e[0][1], bars[-1][4]))
    early = sorted(r for d, r, _e, _x in rows if d.year <= 2022)
    x = early[int(0.67 * (len(early) - 1))]
    return rows, x


def collect(syms, start=None, end_by_sym=None, start_by_sym=None):
    """{date: [(entry, exit, sym)]} for days the rule fires, inside each stock's window."""
    picks = {}
    for s in syms:
        rows, x = SIG[s]
        lo = start_by_sym.get(s) if start_by_sym else start
        hi = end_by_sym.get(s) if end_by_sym else None
        for d, r, e, ex in rows:
            if lo and d < lo:
                continue
            if hi and d >= hi:
                continue
            if r >= x:
                picks.setdefault(d, []).append((e, ex, s))
    return picks


def to_res(picks):
    return {d: [(e, x, 1.0 / len(v)) for e, x, _s in v] for d, v in picks.items()}


def per_trade(picks):
    rs = [x / e - 1 for v in picks.values() for e, x, _s in v]
    return (statistics.mean(rs) if rs else 0.0), len(rs)


SIG = {}


def main():
    qqq, _ = ie.load("QQQ")
    alld = [d for d, _ in qqq]
    for s in list(LAUNCH) + list(NONE):
        SIG[s] = signals(s)
        print("  %-5s X (2016-22 67th pct of the 15:29 move) = %+.3f%%" % (s, 100 * SIG[s][1]))
    after = {s: cm.pdate(v) + datetime.timedelta(days=LAG) for s, v in LAUNCH.items()}
    before_end = {s: cm.pdate(v) for s, v in LAUNCH.items()}
    L1 = collect(LAUNCH, start_by_sym=after)
    CA = collect(LAUNCH, end_by_sym=before_end)
    CB = collect(NONE, start=FIRST_NONE)
    HA = collect(HALF_A, start_by_sym=after)
    HB = collect(HALF_B, start_by_sym=after)
    print("\n==== stocks 1-minute, %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    line = b47.show_1x("L1 LETF stocks, after launch +30d", to_res(L1), alld)
    ctlA = b47.show_1x("  control A: same stocks, before launch", to_res(CA), alld)
    ctlB = b47.show_1x("  control B: no-fund stocks, same period", to_res(CB), alld)
    ha = b47.show_1x("  G4 half A: NVDA TSLA META", to_res(HA), alld)
    hb = b47.show_1x("  G4 half B: the other seven", to_res(HB), alld)
    ma, na = per_trade(L1)
    mb, nb = per_trade(CA)
    mc, nc = per_trade(CB)
    print("  mean per trade before costs: L1 %+.4f%% (%d) | control A %+.4f%% (%d) | control B %+.4f%% (%d)"
          % (100 * ma, na, 100 * mb, nb, 100 * mc, nc))
    for s in LAUNCH:
        m1, n1 = per_trade(collect([s], start_by_sym=after))
        m0, n0 = per_trade(collect([s], end_by_sym=before_end))
        print("    %-5s after %+.4f%% (%d) | before %+.4f%% (%d)" % (s, 100 * m1, n1, 100 * m0, n0))
    print("\n==== G6 cost stress")
    g6 = cs.g6("L1", to_res(L1))
    print("\n==== gates")
    travel = ha[0.01][0]["total_pct"] > 0 and hb[0.01][0]["total_pct"] > 0
    b48.verdict("L1", line, ctlB, travel, g6)
    print("  G3 extra (after per trade > control A before per trade): %s" % ("pass" if ma > mb else "FAIL -> D3"))


if __name__ == "__main__":
    main()
