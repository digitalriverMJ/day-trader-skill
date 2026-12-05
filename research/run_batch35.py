"""Strategy batch 35: the Monday-afternoon reversal (Strategy Scout run 1, slot 1, 5 Dec 2026; Jose's
standing instruction to keep finding and backtesting, "& yes keep searching").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, abstracts and summaries only; the full texts were not reachable here):
Pigorsch and Schaefer (2024), "Reversal of Monday returns: It is the afternoon that matters", Finance
Research Letters 65, 105525: US stocks, intraday data 2007-2022; only the AFTERNOON part of a stock's
Monday return reverses later in the week, the morning part does not; stronger in larger firms.
Background: Ulku and Andonov (2016), "Reversal of Monday returns", Quantitative Finance 16(4):
reversals over five days, after both up and down Mondays. The papers give no trading rule, no split
time, no entry, exit or stop (not found). Everything below is our translation (Judgment).

Definitions. A "pair" is a Monday and the next calendar day (Tuesday), both in the data (a Monday or
Tuesday holiday skips the week). Monday's afternoon return PM = Monday's last regular bar's close /
the open of Monday's 12:00 bar - 1. Monday's morning return AM = the 12:00 bar's open / Monday's first
bar's open - 1. Tuesday's trade: buy (or short) at Tuesday's first regular bar's open, out at Tuesday's
last regular bar's close. Early closes use the last bar.

MQ   QQQ, both sides. Threshold = 0.5 x the standard deviation of PM over the previous 52 Mondays (at
     least 26 needed, else no trade). PM <= -threshold -> long QQQ on Tuesday; PM >= +threshold -> short.
     Size 1x of $100,000. 1-minute SIP bars 2016-2026.
MS13 The 13 large Nasdaq stocks (AAPL MSFT AMZN GOOGL META NVDA TSLA AMD INTC GILD CMCSA CSCO AMGN;
     chosen in 2026, so survivors), LONG ONLY: on Tuesday buy the 5 stocks with the lowest Monday PM,
     1/5 of the account each. 1-minute bars 2016-2026; at least 10 of the 13 must have both days.
MS100 The no-hindsight top-100 list (the 100 most-traded Nasdaq stocks known that Tuesday morning,
     ROOT/top100_by_day.json), LONG ONLY: buy the 10 members with the lowest Monday PM, 1/10 each.
     5-minute split-adjusted bars, Nov 2021-2026; a member needs Monday's 12:00 bar and Tuesday's
     09:30 bar; at least 50 members needed.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.

Controls (written before the run):
 MQ    C-coin: the same Tuesdays, entry and exit, with a random side (seed 35).
 MS13  C-rand: 5 stocks drawn at random (seed 35) from the same Tuesday's candidates, 1/5 each.
 MS100 C-rand: 10 members drawn at random (seed 35) from the same Tuesday's candidates, 1/10 each.
Travel: MQ on SPY. For the stock lines the travel test is the other stock list.
Information (no gates): long and short legs of MQ; MQ with no threshold; split at 13:00 instead of 12:00;
the MORNING return used the same way (the paper says the morning part does not reverse, so this should
NOT work); MQ held the same way on Wednesday and Thursday too (still flat every night); the 5 / 10
HIGHEST Monday-PM stocks.

Gates for MQ, MS13, MS100, written before the run:
 G1  t >= 3 over the whole period at 1 cent (daily account returns, every trading day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  MQ: positive on SPY. MS13: MS100 positive. MS100: MS13 positive (1 cent).
Decision rules:
 D1  A line passing G1-G4 is PROPOSED to Jose as a new shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above its control: failed, kept with its cause.
 The three lines count as three ideas in the tally; information lines do not.
"""
import datetime
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_stock_5min as rs  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")
NLOOK, NMIN, K = 52, 26, 0.5
SEED = 35
ONE_DAY = datetime.timedelta(days=1)


def bar_open_at(bars, d, hhmm, width):
    """Open of the bar that starts at hhmm (allowing a gap of up to one bar width), else None."""
    t = cm.ts_at(d, hhmm)
    for b in bars:
        if b[0] >= t:
            return b[1] if b[0] < t + width else None
    return None


def summary(d, bars, width):
    """Per-day numbers: first open, last close, 12:00 and 13:00 bar opens."""
    return {"o": bars[0][1], "c": bars[-1][4],
            "p12": bar_open_at(bars, d, "12:00", width), "p13": bar_open_at(bars, d, "13:00", width)}


def signal(s, kind):
    if kind == "pm12":
        return s["c"] / s["p12"] - 1 if s["p12"] else None
    if kind == "pm13":
        return s["c"] / s["p13"] - 1 if s["p13"] else None
    if kind == "am12":
        return s["p12"] / s["o"] - 1 if s["p12"] else None
    raise ValueError(kind)


def pairs(dates):
    have = set(dates)
    return [(d, d + ONE_DAY) for d in sorted(have) if d.weekday() == 0 and d + ONE_DAY in have]


def later_days(d, have, n):
    """The n calendar days after d that are consecutive trading days in the data."""
    out = []
    for k in range(1, n + 1):
        x = d + k * ONE_DAY
        if x not in have:
            break
        out.append(x)
    return out


def sd(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def index_line(summ, kind="pm12", k=K, extra=0):
    """{date: [(entry, exit, side)]} for the QQQ/SPY rule."""
    have = set(summ)
    res, hist = {}, []
    for mon in sorted(d for d in summ if d.weekday() == 0):
        r = signal(summ[mon], kind)
        if r is None:
            continue
        past = hist[-NLOOK:]
        hist.append(r)
        tue = mon + ONE_DAY
        if tue not in have or len(past) < NMIN:
            continue
        if k > 0 and abs(r) < k * sd(past):
            continue
        if r == 0:
            continue
        side = 1 if r < 0 else -1
        for d in [tue] + later_days(tue, have, extra):
            res[d] = [(summ[d]["o"], summ[d]["c"], side)]
    return res


def coin(res, seed=SEED):
    rng = random.Random(seed)
    return {d: [(e, x, rng.choice((-1, 1))) for e, x, _s in v] for d, v in sorted(res.items())}


def legs(res, want):
    out = {d: [t for t in v if t[2] == want] for d, v in res.items()}
    return {d: v for d, v in out.items() if v}


def stock_line(tab, prs, kind, n, pick, min_cands, members=None, seed=SEED):
    """tab: {sym: {date: summary}}. pick: 'low', 'high' or 'rand'. Returns {tuesday: [(e, x, size)]}."""
    rng = random.Random(seed)
    res = {}
    for mon, tue in prs:
        names = members(tue) if members else STOCKS
        cands = []
        for s in names:
            t = tab.get(s)
            if not t or mon not in t or tue not in t:
                continue
            r = signal(t[mon], kind)
            if r is None:
                continue
            cands.append((r, s))
        if len(cands) < min_cands:
            continue
        cands.sort()
        if pick == "low":
            chosen = cands[:n]
        elif pick == "high":
            chosen = cands[-n:]
        else:
            chosen = rng.sample(cands, n)
        res[tue] = [(tab[s][tue]["o"], tab[s][tue]["c"], 1.0 / n) for _r, s in chosen]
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
        print("  %-52s %d c | days %4d trades %5d | total %+8.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), len(res), ntr, f["total_pct"], f["t"], f["max_dd_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def verdict(name, ov, ctl, travel):
    f, b = ov[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and ov[0.02][0]["total_pct"] > 0
    g4 = travel[0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a new shadow card"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  %s: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % (name, "pass" if g1 else "FAIL", "pass" if g2 else "FAIL", "pass" if g3 else "FAIL",
             "pass" if g4 else "FAIL", v))


def one_min_table(sym):
    days, _ = ie.load(sym)
    return {d: summary(d, bars, 60) for d, bars in days}


def five_min_table(sym, need):
    out = {}
    for iso, bars in rs.days_of(sym).items():
        d = cm.pdate(iso)
        if d not in need:
            continue
        bars = [b for b in bars if 0 <= rs.slot(iso, b) < 78]
        if not bars or rs.slot(iso, bars[0]) != 0:
            continue
        if len(bars) < (40 if d in cm.EARLY else 70):
            continue
        out[d] = summary(d, bars, 300)
    return out


def main():
    lines = {}
    # ---- index lines
    for sym in ("QQQ", "SPY"):
        summ = one_min_table(sym)
        alld = sorted(summ)
        print("\n==== %s 1-minute, %s to %s, %d days, %d Monday-Tuesday pairs"
              % (sym, alld[0], alld[-1], len(alld), len(pairs(alld))))
        res = index_line(summ)
        lines[sym] = show("MQ Monday PM reversal on Tuesday", res, alld)
        if sym == "QQQ":
            qdays = alld
            lines["QQQ-coin"] = show("  control: same Tuesdays, random side", coin(res), alld)
            show("  info: long leg", legs(res, 1), alld)
            show("  info: short leg", legs(res, -1), alld)
            show("  info: no threshold", index_line(summ, k=0), alld)
            show("  info: split at 13:00", index_line(summ, kind="pm13"), alld)
            show("  info: MORNING return (should not work)", index_line(summ, kind="am12"), alld)
            show("  info: held Tuesday to Thursday", index_line(summ, extra=2), alld)
    # ---- 13 stocks, 1-minute
    tab13 = {}
    for s in STOCKS:
        tab13[s] = one_min_table(s)
    prs13 = pairs(qdays)
    print("\n==== 13 stocks 1-minute, %d Monday-Tuesday pairs" % len(prs13))
    lines["S13"] = show("MS13 5 lowest Monday PM, bought Tuesday", stock_line(tab13, prs13, "pm12", 5, "low", 10), qdays)
    lines["S13-rand"] = show("  control: 5 random of the same candidates", stock_line(tab13, prs13, "pm12", 5, "rand", 10), qdays)
    show("  info: split at 13:00", stock_line(tab13, prs13, "pm13", 5, "low", 10), qdays)
    show("  info: 5 lowest MORNING return (should not work)", stock_line(tab13, prs13, "am12", 5, "low", 10), qdays)
    show("  info: 5 HIGHEST Monday PM", stock_line(tab13, prs13, "pm12", 5, "high", 10), qdays)
    del tab13
    # ---- top-100 list, 5-minute
    top = json.load(open(os.path.join(ie.ROOT, "top100_by_day.json")))
    tdays = sorted(cm.pdate(k) for k in top)
    prs100 = pairs(tdays)
    need = set()
    for mon, tue in prs100:
        need.add(mon)
        need.add(tue)
    syms = sorted({s for _m, tue in prs100 for s in top[tue.isoformat()]})
    tab100 = {}
    for s in syms:
        t = five_min_table(s, need)
        if t:
            tab100[s] = t

    def members(d):
        return top[d.isoformat()]

    print("\n==== top-100 list 5-minute, %s to %s, %d days, %d pairs, %d symbols with data"
          % (tdays[0], tdays[-1], len(tdays), len(prs100), len(tab100)))
    lines["S100"] = show("MS100 10 lowest Monday PM, bought Tuesday",
                         stock_line(tab100, prs100, "pm12", 10, "low", 50, members), tdays)
    lines["S100-rand"] = show("  control: 10 random of the same candidates",
                              stock_line(tab100, prs100, "pm12", 10, "rand", 50, members), tdays)
    show("  info: split at 13:00", stock_line(tab100, prs100, "pm13", 10, "low", 50, members), tdays)
    show("  info: 10 lowest MORNING return (should not work)", stock_line(tab100, prs100, "am12", 10, "low", 50, members), tdays)
    show("  info: 10 HIGHEST Monday PM", stock_line(tab100, prs100, "pm12", 10, "high", 50, members), tdays)
    print("\n==== gates (G1 t>=3; G2 2023+ positive, t>=2; G3 beats control on total and t, positive at 2 cents; G4 travel)")
    verdict("MQ", lines["QQQ"], lines["QQQ-coin"], lines["SPY"])
    verdict("MS13", lines["S13"], lines["S13-rand"], lines["S100"])
    verdict("MS100", lines["S100"], lines["S100-rand"], lines["S13"])


if __name__ == "__main__":
    main()
