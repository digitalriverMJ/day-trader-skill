"""Strategy batch 41: a reversal day after a four- to five-day slide ("The Architect", The Ticker, 1911)
(Strategy Scout run 2, candidate S2-3; Jose, 5 Dec 2026: "ok meanwhile test the next scout candidate").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: "The Architect", The Ticker 8(6), October 1911, pp. 260-261 (read in the archive.org text scan
by the scout helper: Verified by the helper): "When a stock has been going down for four or five days and
there comes a day when the daily average is higher than the day before, and the closing for the day is
above the day's average and above the opening, buy at opening next day. Reverse for a sale." The same
list's stop: "one point above previous day's top when short; reverse for long position. Never use a stop
of over 2[1/2?] points" (fraction OCR uncertain). What "going down" means, and the exit: not found. 1911
stocks traded at about 140-190, so one point is about 0.6% and 2 1/2 points about 1.5% (Judgment).

Our translation (Judgment). Daily bars; mid = (high + low) / 2.
RD  (the gated line) QQQ, Yahoo daily bars (split-adjusted OHLC), Mar 1999 - Dec 2026, both sides.
    Down streak: the midpoint fell on each of the 4 days before day t (mid t-1 < mid t-2 < mid t-3 <
    mid t-4 < mid t-5). Day t is a bull reversal day if mid t > mid t-1, close t > mid t and close t >
    open t. Then BUY at day t+1's open; stop = max(low_t x 0.994, entry x 0.985), that is about one
    point below day t's low but never more than 1.5% below the entry; out at the stop
    (at the open if day t+1 opens below it) or at day t+1's close. Mirror for a SHORT: midpoint rose on
    each of the 4 days before day t, then mid t < mid t-1, close t < mid t and close t < open t; short at
    day t+1's open, stop = min(high_t x 1.006, entry x 1.015). A stop is hit if the day's range reaches it
    (daily bars cannot tell the order, and a touched stop is filled whatever the order). 1x of $100,000.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Control: C-coin, the same days with a random side (seed 41), each with the same stop rule for its side.
Travel: RD on SPY (Yahoo daily, Jan 1993 - Dec 2026).
Information (no gates): long leg and short leg alone; no stop; streaks of falling CLOSES instead of
midpoints; a 5-day streak; held up to 3 days while the stop is untouched (re-entered at each open, out
at each close, so still flat every night); the 13 large Nasdaq stocks, long side only, 1/13 each (raw
daily bars 2016-2026).

Gates for RD, written before the run:
 G1  t >= 3 over Mar 1999 - Dec 2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats C-coin on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new QQQ shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above C-coin: failed, kept with its cause.
 One idea in the tally.
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
SEED = 41
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def load_y(sym):
    r = json.load(open(os.path.join(ie.ROOT, "yahoo", sym + ".json")))
    return [(cm.pdate(k), r[k][0], r[k][1], r[k][2], r[k][3]) for k in sorted(r)]   # (d, o, h, l, c)


def signals(rows, n=4, by="mid"):
    """{index t: side} for reversal days after an n-day streak."""
    key = (lambda r: (r[2] + r[3]) / 2) if by == "mid" else (lambda r: r[4])
    out = {}
    for t in range(n + 1, len(rows) - 1):
        v = [key(rows[t - k]) for k in range(n + 1, -1, -1)]        # v[-1] = day t, v[-2] = t-1, ...
        streak = v[:-1]                                              # t-n-1 .. t-1
        down = all(streak[i + 1] < streak[i] for i in range(len(streak) - 1))
        up = all(streak[i + 1] > streak[i] for i in range(len(streak) - 1))
        o, h, lo, c = rows[t][1], rows[t][2], rows[t][3], rows[t][4]
        mid, pmid = (h + lo) / 2, (rows[t - 1][2] + rows[t - 1][3]) / 2
        if down and mid > pmid and c > mid and c > o:
            out[t] = 1
        elif up and mid < pmid and c < mid and c < o:
            out[t] = -1
    return out


def trade(rows, t, side, k=1, use_stop=True):
    """Trade day t+k open to close with day t's stop rule. Returns (entry, exit, side, stopped)."""
    b = rows[t + k]
    e = b[1]
    if side > 0:
        stop = max(rows[t][3] * 0.994, e * 0.985)
        if use_stop and b[1] <= stop:
            return e, b[1], side, True
        if use_stop and b[3] <= stop:
            return e, stop, side, True
    else:
        stop = min(rows[t][2] * 1.006, e * 1.015)
        if use_stop and b[1] >= stop:
            return e, b[1], side, True
        if use_stop and b[2] >= stop:
            return e, stop, side, True
    return e, b[4], side, False


def build(rows, sig, use_stop=True, want=None, hold=1, size=1.0):
    res = {}
    for t, side in sig.items():
        if want is not None and side != want:
            continue
        for k in range(1, hold + 1):
            if t + k >= len(rows):
                break
            if hold > 1:
                # the stop stays where it was set from day t and the first entry
                b = rows[t + k]
                e0 = rows[t + 1][1]
                stop = max(rows[t][3] * 0.994, e0 * 0.985) if side > 0 else min(rows[t][2] * 1.006, e0 * 1.015)
                e = b[1]
                if side > 0:
                    hit = b[3] <= stop
                    x = (b[1] if b[1] <= stop else stop) if hit else b[4]
                else:
                    hit = b[2] >= stop
                    x = (b[1] if b[1] >= stop else stop) if hit else b[4]
                res.setdefault(b[0], []).append((e, x, side * size))
                if hit:
                    break
            else:
                e, x, s, _st = trade(rows, t, side, k, use_stop)
                res.setdefault(rows[t + k][0], []).append((e, x, s * size))
    return res


def coin(rows, sig):
    rng = random.Random(SEED)
    return build(rows, {t: rng.choice((-1, 1)) for t in sorted(sig)})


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
        print("  %-48s %d c | days %4d trades %5d | total %+8.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), len(res), ntr, f["total_pct"], f["t"], f["max_dd_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def main():
    lines = {}
    for sym in ("QQQ", "SPY"):
        rows = load_y(sym)
        alld = [r[0] for r in rows]
        sig = signals(rows)
        print("\n==== %s daily, %s to %s, %d days; signals: %d long, %d short"
              % (sym, alld[0], alld[-1], len(alld), sum(1 for v in sig.values() if v > 0),
                 sum(1 for v in sig.values() if v < 0)))
        lines[sym] = show("RD reversal day after a 4-day slide", build(rows, sig), alld)
        if sym == "QQQ":
            lines["coin"] = show("  control C-coin: same days, random side", coin(rows, sig), alld)
            show("  info: long leg", build(rows, sig, want=1), alld)
            show("  info: short leg", build(rows, sig, want=-1), alld)
            show("  info: no stop", build(rows, sig, use_stop=False), alld)
            show("  info: streak of falling closes", build(rows, signals(rows, by="close")), alld)
            show("  info: 5-day streak", build(rows, signals(rows, n=5)), alld)
            show("  info: held up to 3 days (flat each night)", build(rows, sig, hold=3), alld)
            qdays = [d for d in alld if d.year >= 2016]
    per = {}
    for s in STOCKS:
        r = json.load(open(os.path.join(ie.ROOT, "qqq", s + "-daily.json")))
        srows = [(cm.pdate(x[0]), x[1], x[2], x[3], x[4]) for x in r]
        for d, v in build(srows, signals(srows), want=1, size=1.0 / 13).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks, long side only, 1/13 each, 2016-2026")
    show("  info: 13 stocks", per, qdays)
    f, b = lines["QQQ"][0.01]
    ctl = lines["coin"]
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
    print("\n==== gates\n  RD: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
