"""Strategy batch 42: after a three-day run that closes at its extreme, fade the next morning's gap
("The Architect", The Ticker, 1911) (Strategy Scout run 2, candidate S2-4; Jose, 5 Dec 2026: "ok
meanwhile test the next scout candidate").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: "The Architect", The Ticker 8(6), October 1911, p. 262 (archive.org text scan, read by the scout
helper: Verified by the helper): "After stocks have advanced three days, close at the top and open high
the next morning; there is almost sure to be a sharp reaction. After stocks have declined three days,
closing at the bottom, they are almost sure to advance the next day." F. H. Tubbs, as quoted by a reader
in 1914 (Reported): "the culmination of a rally is usually a dull, strong market, a wide opening, or a
quick bulge during the last hour of the day." Size of "open high", entry time, stop and exit: not found.

Our translation (Judgment). QQQ 1-minute SIP bars 2016-2026; prior close net of any dividend (as Card 2).
GF3 (the gated line), both sides, 1x of $100,000:
  SHORT: day t closed higher than day t-1, t-1 higher than t-2, t-2 higher than t-3 (three up closes),
  and day t's close is in the top 15% of its range ((C - L) / (H - L) >= 0.85); day t+1 opens at least
  0.2% above day t's close. Short at the open of the 09:35 bar. Stop: the high of 09:30-09:34 x 1.001
  (out at the stop, or at a bar's open if it opens above). Target: the gap fill, day t's close (out there,
  or at a bar's open if it opens below). Otherwise out at the last bar's close.
  LONG: the mirror (three down closes, close in the bottom 15% of the range, day t+1 opens at least 0.2%
  below day t's close; buy at the 09:35 bar's open; stop the 09:30-09:34 low x 0.999; target the gap fill).
  Early-close days are skipped as day t+1. No trade if, at the 09:35 bar's open, the gap is already
  filled or the price is already beyond the stop. Within a bar the stop is checked before the target.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Control: C-gap, the unfiltered gap fade with the same mechanics: every day t+1 that opens at least 0.2%
away from day t's close, faded the same way (the question is whether the three-day filter adds value).
Travel: GF3 on SPY.
Information (no gates): short leg and long leg alone; Tubbs's bulge (also require day t's last-hour
return, 15:00 to the close, to be in the top fifth of the previous 60 days' last-hour returns, short side;
bottom fifth, long side); gaps of at least 0.5%; the Architect's literal long rule (three down closes
closing at the bottom, buy day t+1's first bar open with no gap needed, stop day t's low, out at the
close); the 13 large Nasdaq stocks, long side only, 1/13 each.

Gates for GF3, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats C-gap on mean net return per trade AND on t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new QQQ shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above C-gap per trade: failed, kept with its cause.
 One idea in the tally.
FIX NOTE (5 Dec 2026, after the first run): the prior-close table is keyed by ISO date text, and the
first run looked it up with date objects, so the overnight dividend was never subtracted from the prior
close (about four ex-dividend days a year). No rule changed; the batch was
rerun with the lookup fixed and both runs are reported.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
GAP, TOP = 0.002, 0.85
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def daily_rows(days):
    """[(d, o, h, l, c, last-hour return)] from 1-minute bars."""
    out = []
    for d, bars in days:
        t15 = cm.ts_at(d, "15:00")
        lh = [b for b in bars if b[0] >= t15]
        lhr = bars[-1][4] / lh[0][1] - 1 if lh and d not in cm.EARLY else None
        out.append((d, bars[0][1], max(b[2] for b in bars), min(b[3] for b in bars), bars[-1][4], lhr))
    return out


def fade_trade(d, bars, side, target):
    """Enter at the 09:35 bar's open on `side`; stop beyond the 09:30-09:34 extreme; target `target`."""
    t5 = cm.ts_at(d, "09:35")
    first = [b for b in bars if b[0] < t5]
    rest = [i for i, b in enumerate(bars) if b[0] >= t5]
    if not first or not rest:
        return None
    i0 = rest[0]
    e = bars[i0][1]
    if side < 0:
        stop = max(b[2] for b in first) * 1.001
        if e >= stop or e <= target:
            return None
    else:
        stop = min(b[3] for b in first) * 0.999
        if e <= stop or e >= target:
            return None
    for b in bars[i0:]:
        if side < 0:
            if b[1] >= stop:
                return e, b[1], side
            if b[2] >= stop:
                return e, stop, side
            if b[1] <= target:
                return e, b[1], side
            if b[3] <= target:
                return e, target, side
        else:
            if b[1] <= stop:
                return e, b[1], side
            if b[3] <= stop:
                return e, stop, side
            if b[1] >= target:
                return e, b[1], side
            if b[2] >= target:
                return e, target, side
    return e, bars[-1][4], side


def run(days, prev, mode="gf3", want=None, gap=GAP, tubbs=False, size=1.0, guard=False):
    rows = daily_rows(days)
    res = {}
    for j in range(4, len(days)):
        d, bars = days[j]
        if d in cm.EARLY:
            continue
        t = rows[j - 1]
        c0 = t[4] - ((prev.get(d.isoformat()) or (None, 0.0))[1] or 0.0)
        o = bars[0][1]
        if guard and not 0.6 < o / t[4] < 1.6:
            continue
        g = o / c0 - 1
        rng = t[2] - t[3]
        loc = (t[4] - t[3]) / rng if rng > 0 else 0.5
        ups = rows[j - 1][4] > rows[j - 2][4] > rows[j - 3][4] > rows[j - 4][4]
        dns = rows[j - 1][4] < rows[j - 2][4] < rows[j - 3][4] < rows[j - 4][4]
        side = 0
        if mode == "literal":
            if dns and loc <= 1 - TOP:
                stop = t[3]
                e = o
                x = bars[-1][4]
                for b in bars:
                    if b[1] <= stop:
                        x = b[1]
                        break
                    if b[3] <= stop:
                        x = stop
                        break
                res[d] = [(e, x, size)]
            continue
        if mode == "gap":
            side = -1 if g >= gap else (1 if g <= -gap else 0)
        else:
            if ups and loc >= TOP and g >= gap:
                side = -1
            elif dns and loc <= 1 - TOP and g <= -gap:
                side = 1
            if side and tubbs:
                hist = [r[5] for r in rows[max(0, j - 61):j - 1] if r[5] is not None]
                if t[5] is None or len(hist) < 40:
                    side = 0
                else:
                    srt = sorted(hist)
                    hi, lo = srt[int(0.8 * len(srt))], srt[int(0.2 * len(srt))]
                    if (side < 0 and t[5] < hi) or (side > 0 and t[5] > lo):
                        side = 0
        if not side or (want is not None and side != want):
            continue
        tr = fade_trade(d, bars, side, c0)
        if tr:
            res[d] = [(tr[0], tr[1], tr[2] * size)]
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
        mpt = sum(per.values()) / max(1, ntr)
        out[slip] = (f, sb, mpt)
        print("  %-48s %d c | trades %4d | per trade %+6.3f%% | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), ntr, mpt * 100, f["total_pct"], f["t"], f["max_dd_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def main():
    lines = {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        lines[sym] = show("GF3 three-day run, extreme close, fade the gap", run(days, prev), alld)
        if sym == "QQQ":
            lines["ctl"] = show("  control C-gap: every 0.2% gap faded the same way", run(days, prev, "gap"), alld)
            show("  info: short leg", run(days, prev, want=-1), alld)
            show("  info: long leg", run(days, prev, want=1), alld)
            show("  info: with Tubbs's last-hour bulge", run(days, prev, tubbs=True), alld)
            show("  info: gaps of at least 0.5%", run(days, prev, gap=0.005), alld)
            show("  info: the Architect's literal long rule", run(days, prev, "literal"), alld)
            qdays = alld
    per = {}
    for s in STOCKS:
        days, prev = ie.load(s)
        for d, v in run(days, prev, want=1, size=1.0 / 13, guard=True).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks, long side only, 1/13 each")
    show("  info: 13 stocks", per, qdays)
    f, b, m = lines["QQQ"][0.01]
    cf, _cb, cm_ = lines["ctl"][0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = m > cm_ and f["t"] > cf["t"] and lines["QQQ"][0.02][0]["total_pct"] > 0
    g4 = lines["SPY"][0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a new QQQ shadow card"
    elif f["total_pct"] <= 0 or m <= cm_:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  GF3: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
