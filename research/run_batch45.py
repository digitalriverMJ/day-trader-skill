"""Strategy batch 45: a strong last hour on a trendless day carries into the next morning (Schabacker,
1930) (Strategy Scout run 2, candidate S2-7; Jose, 5 Dec 2026: "ok meanwhile test the next scout
candidate", "Ok let's make this the last 1").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: R. W. Schabacker, "Stock Market Theory and Practice" (B. C. Forbes, 1930), ch. 21, pp. 526-528
(archive.org text scan, read by the scout helper: Verified by the helper): "if there is a well-defined
movement on at the close it is more than an even bet that the next day's market is to be a speedy one
... This is especially true if the previous movements of the day have been erratic, irregular and
without any very strong trend. In such case, a strong upward movement at the close is almost sure to
presage a good day tomorrow, or at least a good morning." Exception: window dressing before "a longer
holiday". The length and size of the closing move, the entry, exit and stop: not found. A contrary 1911
claim ("The Architect", The Ticker, Oct 1911, p. 261, Verified by the helper): "If stocks close at the
bottom of the day it generally indicates some rally for the next day."

Our translation (Judgment). QQQ 1-minute SIP bars 2016-2026, both sides, 1x of $100,000, flat every
night (the trade is the NEXT morning only). Early-close days are skipped as day t and as day t+1.
LH  (the gated line) Day t: L = the last bar's close / the 15:00 bar's open - 1; trend = |the 14:59
    bar's close - the day's open| / (high - low of the bars before 15:00). Signal when trend < 0.3 AND
    |L| > the mean |L| of the previous 20 days. Day t+1 (the next trading day in the data; skipped if it
    comes 4 or more calendar days after day t, i.e. after a long-weekend closure, Schabacker's exception):
    enter at the 09:31 bar's open in L's direction; stop = 1 x the mean 09:30-11:59 range of the previous
    20 days (as a share of each day's open) from the entry; out at the stop (or at a bar's open beyond it)
    or at the 12:00 bar's open ("a good morning").
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Control: C-coin, the same days with a random side (seed 45), the same stop rule for its side.
Travel: LH on SPY.
Information (no gates): long leg and short leg alone; held to the close instead of 12:00; no trend filter;
the Architect's contrary claim (day t closes in the bottom 10% of its range -> long day t+1 from 09:31 to
12:00, same stop); the 13 large Nasdaq stocks, long side only (signal on each stock's own last hour),
1/13 each.

Gates for LH, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats C-coin on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new QQQ shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above C-coin: failed, kept with its cause.
 One idea in the tally.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
LOOK = 20
SEED = 45
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def day_info(d, bars):
    """(L, trend, morning range share, closes in bottom 10%) or None."""
    if d in cm.EARLY:
        return None
    t15, t12 = cm.ts_at(d, "15:00"), cm.ts_at(d, "12:00")
    pre = [b for b in bars if b[0] < t15]
    lh = [b for b in bars if b[0] >= t15]
    mo = [b for b in bars if b[0] < t12]
    if not pre or not lh or not mo:
        return None
    o = bars[0][1]
    rng = max(b[2] for b in pre) - min(b[3] for b in pre)
    trend = abs(pre[-1][4] - o) / rng if rng > 0 else 1.0
    L = bars[-1][4] / lh[0][1] - 1
    mrange = (max(b[2] for b in mo) - min(b[3] for b in mo)) / o
    hi, lo = max(b[2] for b in bars), min(b[3] for b in bars)
    bottom = (bars[-1][4] - lo) / (hi - lo) <= 0.10 if hi > lo else False
    return L, trend, mrange, bottom


def morning_trade(d, bars, side, stop_frac, to_close=False):
    t931, t12 = cm.ts_at(d, "09:31"), cm.ts_at(d, "12:00")
    ib = [i for i, b in enumerate(bars) if b[0] >= t931]
    if not ib:
        return None
    i0 = ib[0]
    e = bars[i0][1]
    stop = e * (1 - stop_frac) if side > 0 else e * (1 + stop_frac)
    for b in bars[i0:]:
        if not to_close and b[0] >= t12:
            return e, b[1], side
        if side > 0:
            if b[1] <= stop:
                return e, b[1], side
            if b[3] <= stop:
                return e, stop, side
        else:
            if b[1] >= stop:
                return e, b[1], side
            if b[2] >= stop:
                return e, stop, side
    return e, bars[-1][4], side


def run(days, mode="lh", flip=1, want=None, coin=False, to_close=False, use_trend=True, size=1.0):
    rng_ = random.Random(SEED)
    info = [day_info(d, b) for d, b in days]
    res = {}
    for j in range(LOOK + 1, len(days)):
        d0, d1 = days[j - 1][0], days[j][0]
        x0 = info[j - 1]
        if x0 is None or d1 in cm.EARLY or (d1 - d0).days >= 4:
            continue
        hist = [x for x in info[j - 1 - LOOK:j - 1] if x is not None]
        if len(hist) < LOOK // 2:
            continue
        mean_l = sum(abs(x[0]) for x in hist) / len(hist)
        stop_frac = sum(x[2] for x in hist) / len(hist)
        L, trend, _mr, bottom = x0
        if mode == "lh":
            if (use_trend and trend >= 0.3) or abs(L) <= mean_l or L == 0:
                continue
            side = 1 if L > 0 else -1
        else:                                       # the Architect's contrary claim
            if not bottom:
                continue
            side = 1
        side = rng_.choice((-1, 1)) if coin else side * flip
        if want is not None and side != want:
            continue
        t = morning_trade(d1, days[j][1], side, stop_frac, to_close)
        if t:
            res[d1] = [(t[0], t[1], t[2] * size)]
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
        print("  %-46s %d c | trades %4d | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), ntr, f["total_pct"], f["t"], f["max_dd_pct"], sb["total_pct"], sb["t"]))
    return out


def main():
    lines = {}
    for sym in ("QQQ", "SPY"):
        days, _ = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        lines[sym] = show("LH strong last hour, trendless day -> next morning", run(days), alld)
        if sym == "QQQ":
            lines["coin"] = show("  control C-coin: same days, random side", run(days, coin=True), alld)
            show("  info: long leg", run(days, want=1), alld)
            show("  info: short leg", run(days, want=-1), alld)
            show("  info: held to the close", run(days, to_close=True), alld)
            show("  info: no trend filter", run(days, use_trend=False), alld)
            show("  info: Architect: closed at the bottom -> long", run(days, mode="arch"), alld)
            qdays = alld
    per = {}
    for s in STOCKS:
        days, _ = ie.load(s)
        for d, v in run(days, want=1, size=1.0 / 13).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks, long side only, 1/13 each")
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
    print("\n==== gates\n  LH: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
