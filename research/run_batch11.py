"""Strategy batch 11 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. 1-minute SIP bars 2016-2026.

V. Leveraged single-stock ETF rebalancing into the close. Source: Bloomberg (Aug 2026, via Advisor
   Perspectives, "Leveraged ETF Boom Creates New Ways to Profit From Sudden Bursts of Volatility"): daily
   rebalancing of leveraged ETFs amplifies moves and traders use intraday momentum, notably in chip stocks
   (Reported; the rules below are mine, Judgment). A 2x ETF on a stock must BUY its stock late in the day
   when the stock is up (and sell when it is down), so a big up day should keep rising into the close.
   Stocks with 2x single-stock ETFs: NVDA, TSLA, AMD, AAPL, MSFT, GOOGL, AMZN, META.
   V1: at 15:45, a stock up at least 3% from yesterday's close (dividend-adjusted; the 15:44 minute's close)
       -> buy at the 15:45 minute's open, sell at the 15:59 close. LONG ONLY (stock rule).
   V1b: the same at a 2% move.
   Each day's result = the average of that day's trades (1x the account, split evenly).
   Controls: V1c buy at 15:45 the stocks that are DOWN at least 3% (the 2x ETFs sell those: should do
       worse); V1a buy all eight at 15:45 every day.
   Skipped: early-close days, and a stock's split day (yesterday's close is pre-split).
   Costs: $0.0035 a share + 1 cent each side (also 2 cents).
GATE (stated before the run, different from the usual one because the mechanism is dated: 2x single-stock
   ETFs on these names launched from late 2022): 2023+ positive with t >= 3 at 1 cent, still positive at
   2 cents, and better than both controls in 2023+. 2016-2022 is a placebo: if the effect is just as strong
   before 2023, the rebalancing story is wrong even if the trade works (noted, not hidden).
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_qqq_more as rq  # noqa: E402

D = datetime.date
SYMS = ("NVDA", "TSLA", "AMD", "AAPL", "MSFT", "GOOGL", "AMZN", "META")
SPLIT_DAYS = {"NVDA": [D(2021, 7, 20), D(2024, 6, 10)], "TSLA": [D(2020, 8, 31), D(2022, 8, 25)],
              "AAPL": [D(2020, 8, 31)], "AMZN": [D(2022, 6, 6)], "GOOGL": [D(2022, 7, 18)]}


def net(e, x, slip):
    return (x - slip) / (e + slip) - 1 - 2 * 0.0035 / e


def late_moves():
    """{date: [(sym, move to 15:44, entry 15:45 open, exit 15:59 close)]}"""
    out = {}
    for sym in SYMS:
        p = os.path.join(ie.ROOT, "qqq", sym + "-daily.json")
        if not os.path.exists(p):
            raise SystemExit("missing data for %s: fetch it first (SYM=%s python3 qqq_fetch.py)" % (sym, sym))
        days, prev = ie.load(sym)
        for d, bars in days:
            ds = d.isoformat()
            if d in cm.EARLY or ds not in prev or d in SPLIT_DAYS.get(sym, []):
                continue
            i = rq.idx_at(bars, d, "15:45")
            if i is None or i < 300:
                continue
            pc = prev[ds][0] - prev[ds][1]
            out.setdefault(d, []).append((sym, bars[i - 1][4] / pc - 1, bars[i][1], bars[b3.last_i(d, bars)][4]))
    return out


def book(moves, keep, slip):
    per, n = {}, 0
    for d, rows in moves.items():
        rs = [net(e, x, slip) for sym, m, e, x in rows if keep(m)]
        if rs:
            per[d] = sum(rs) / len(rs)
            n += len(rs)
    return per, n


def main():
    qd, _ = ie.load()
    alld = [d for d, _ in qd]
    moves = late_moves()
    print("Eight stocks with 2x ETFs, %s to %s\n" % (alld[0], alld[-1]))
    for nm, keep in (("V1 up >= 3% at 15:45", lambda m: m >= 0.03), ("V1b up >= 2% at 15:45", lambda m: m >= 0.02),
                     ("V1c control: down >= 3%", lambda m: m <= -0.03), ("V1a control: all eight", lambda m: True)):
        for label, slip in (("$0.0035 + 1 cent", 0.01), ("$0.0035 + 2 cents", 0.02)):
            per, n = book(moves, keep, slip)
            s = rq.line(nm, label, alld, per)
            if slip == 0.01:
                print("      trades %d; by year: %s" % (n, s["by_year"]))
                pre = [per[d] for d in per if d.year < 2023]
                post = [per[d] for d in per if d.year >= 2023]
                print("      days 2016-2022: %d avg %+.3f%% t %.2f | 2023+: %d avg %+.3f%% t %.2f"
                      % (len(pre), 100 * sum(pre) / max(1, len(pre)), rq.tstat(pre),
                         len(post), 100 * sum(post) / max(1, len(post)), rq.tstat(post)))


if __name__ == "__main__":
    main()
