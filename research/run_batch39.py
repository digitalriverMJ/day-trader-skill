"""Strategy batch 39: a "bull day" or "bear day" persists into the next session ("The Architect", The
Ticker, 1911) (Strategy Scout run 2, candidate S2-2; Jose, 5 Dec 2026: "meanwhile test the next scout
candidate").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (read in the archive.org text scans by the scout helper: Verified by the helper):
 "The Architect", "Calculating the Force of the Market", The Ticker 7(3), January 1911, pp. 112-113:
 "A 'bull' day is considered to be one in which stock closes above the average for the day and above
 the opening: the reverse is a 'bear' day." The October 1911 list (The Ticker 8(6), pp. 260-262):
 "A bull market, a bear market, or a variable market has a 75% chance that the same kind of market
 will follow next day" (the author's claim, not checked), with a variant definition (opening below the
 average and closing above it). Dr. A. L. Bower, The Ticker 8(5), September 1911: a bullish day whose
 high came before its low. Entry, exit and stop: not found. The "average for the day" is the middle of
 the day's range.

Our translation (Judgment). Regular-session daily bars: mid = (high + low) / 2.
BD  (the gated line) QQQ, Yahoo daily bars (split-adjusted OHLC), Mar 1999 - Dec 2026. Day t is a BULL
    day if close > open and close > mid; a BEAR day if close < open and close < mid; otherwise neutral.
    After a bull day: buy QQQ at day t+1's open, sell at its close. After a bear day: short the same
    way. After a neutral day: flat. 1x of $100,000.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Control: C-long, always long QQQ open to close every day.
Travel: BD on SPY (Yahoo daily, Jan 1993 - Dec 2026).
Information (no gates): the fade (opposite side); long leg and short leg alone; the October 1911
definition (bull: open < mid < close; bear: open > mid > close); Bower's version (bull day whose high
came before its low, bear day whose low came before its high; QQQ 1-minute 2016-2026); the same rule
on QQQ 1-minute bars 2016-2026 (check of the daily bars); the 13 large Nasdaq stocks, long only after
their own bull days, 1/13 of the account each (raw daily bars 2016-2026).

Gates for BD, written before the run:
 G1  t >= 3 over Mar 1999 - Dec 2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats C-long on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new QQQ shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above C-long: failed, kept with its cause.
 One idea in the tally.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def load_y(sym):
    r = json.load(open(os.path.join(ie.ROOT, "yahoo", sym + ".json")))
    return [(cm.pdate(k), r[k][0], r[k][1], r[k][2], r[k][3]) for k in sorted(r)]   # (d, o, h, l, c)


def day_type(o, h, lo, c, defn="jan"):
    mid = (h + lo) / 2
    if defn == "jan":
        if c > o and c > mid:
            return 1
        if c < o and c < mid:
            return -1
        return 0
    if o < mid < c:
        return 1
    if o > mid > c:
        return -1
    return 0


def next_day(rows, types, flip=1, want=None, size=1.0):
    """rows: [(d, o, h, l, c)]; types: {d: side}. Trade day t+1 open to close on day t's type."""
    res = {}
    for a, b in zip(rows, rows[1:]):
        side = types.get(a[0], 0) * flip
        if side and (want is None or side == want):
            res[b[0]] = [(b[1], b[4], side * size)]
    return res


def show(name, res, alld):
    out = {}
    ntr = sum(len(v) for v in res.values())
    for slip in SLIPS:
        per = {d: ie.day_return(v, COMM, slip) for d, v in res.items()}
        daily = [per.get(d, 0.0) for d in alld]
        f = ie.stats(daily, alld)
        b = [d for d in alld if d.year >= 2023]
        sb = ie.stats([per.get(d, 0.0) for d in b], b)
        out[slip] = (f, sb)
        print("  %-50s %d c | days %4d trades %5d | total %+9.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), len(res), ntr, f["total_pct"], f["t"], f["max_dd_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def main():
    lines = {}
    for sym in ("QQQ", "SPY"):
        rows = load_y(sym)
        alld = [r[0] for r in rows[1:]]
        types = {r[0]: day_type(r[1], r[2], r[3], r[4]) for r in rows}
        nb = sum(1 for v in types.values() if v > 0)
        ns = sum(1 for v in types.values() if v < 0)
        print("\n==== %s daily, %s to %s, %d days (bull %d, bear %d, neutral %d)"
              % (sym, alld[0], alld[-1], len(alld), nb, ns, len(types) - nb - ns))
        lines[sym] = show("BD bull/bear day persists, next open to close", next_day(rows, types), alld)
        if sym == "QQQ":
            lines["ctl"] = show("  control C-long: always long open to close", {r[0]: [(r[1], r[4], 1.0)] for r in rows[1:]}, alld)
            show("  info: the fade (opposite side)", next_day(rows, types, flip=-1), alld)
            show("  info: long leg (after bull days)", next_day(rows, types, want=1), alld)
            show("  info: short leg (after bear days)", next_day(rows, types, want=-1), alld)
            t2 = {r[0]: day_type(r[1], r[2], r[3], r[4], "oct") for r in rows}
            show("  info: October 1911 definition", next_day(rows, t2), alld)
    # QQQ 1-minute checks
    days, _ = ie.load("QQQ")
    rows1 = [(d, b[0][1], max(x[2] for x in b), min(x[3] for x in b), b[-1][4]) for d, b in days]
    d1 = [r[0] for r in rows1[1:]]
    types1 = {r[0]: day_type(r[1], r[2], r[3], r[4]) for r in rows1}
    bower = {}
    for (d, bars), r in zip(days, rows1):
        t = types1[d]
        if not t:
            continue
        ih = max(range(len(bars)), key=lambda i: bars[i][2])
        il = min(range(len(bars)), key=lambda i: bars[i][3])
        if (t > 0 and ih < il) or (t < 0 and il < ih):
            bower[d] = t
    print("\n==== QQQ 1-minute, %s to %s" % (d1[0], d1[-1]))
    show("  info: BD on 1-minute bars", next_day(rows1, types1), d1)
    show("  info: Bower (high before low on bull days)", next_day(rows1, bower), d1)
    # 13 stocks, long only after their own bull days
    per = {}
    for s in STOCKS:
        r = json.load(open(os.path.join(ie.ROOT, "qqq", s + "-daily.json")))
        srows = [(cm.pdate(x[0]), x[1], x[2], x[3], x[4]) for x in r]
        st = {x[0]: day_type(x[1], x[2], x[3], x[4]) for x in srows}
        for d, v in next_day(srows, st, want=1, size=1.0 / 13).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks, long after their own bull days, 1/13 each")
    show("  info: 13 stocks", per, d1)
    f, b = lines["QQQ"][0.01]
    ctl = lines["ctl"]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and lines["QQQ"][0.02][0]["total_pct"] > 0
    g4 = lines["SPY"][0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a new QQQ shadow card"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  BD: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
