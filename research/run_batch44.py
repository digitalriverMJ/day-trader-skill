"""Strategy batch 44: fade a SHARP first hour from 10:30 to the close (The Ticker, April 1911) (Strategy
Scout run 2, candidate S2-6; Jose, 5 Dec 2026: "ok meanwhile test the next scout candidate").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: unsigned editorial, "The Short Interest: Its Ordinary Extent, Effect on the Market", The Ticker
7(6), April 1911, pp. about 259-261 (archive.org text scan, read by the scout helper: Verified by the
helper): "A sharp drop in the first hour of the session often results in an increase of the scalping
short interest which gives the market a firm tone during the rest of the day; and likewise a quick
advance in the first hour may frighten shorts to cover, so that it is difficult to advance prices any
further during that day." The size of "sharp", the entry, exit and stop: not found.
Already known (batch 18, I2, Verified): FOLLOWING the first hour's direction from 10:30 to the close on
EVERY day was positive on QQQ at 1 cent (weak, t below 3), so an every-day fade would lose; this batch
tests only the sharp first hours the 1911 text speaks of.

Our translation (Judgment). QQQ 1-minute SIP bars 2016-2026, 1x of $100,000. Early-close days skipped.
FH  (the gated line) r1 = the 10:29 bar's close / the first bar's open - 1; scale = the mean |r1| of the
    previous 20 days. If r1 <= -1.5 x scale: BUY at the 10:30 bar's open, stop = the first hour's low x
    0.999. If r1 >= +1.5 x scale: SHORT at the 10:30 bar's open, stop = the first hour's high x 1.001.
    Out at the stop (or at a bar's open beyond it) or at the last bar's close.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Control: C-coin, the same days with a random side (seed 44), each with the stop rule for its side.
Travel: FH on SPY.
Information (no gates): drop leg (long) and rise leg (short) alone; no stop; thresholds 1.0 x and
2.0 x scale; the mirror (follow the sharp first hour, with the mirrored stop); the 13 large Nasdaq
stocks, drop leg only (long), 1/13 each.

Gates for FH, written before the run:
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
K = 1.5
LOOK = 20
SEED = 44
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def signals(days, k=K):
    """{date: (side for the fade, i0, first-hour low, first-hour high)}."""
    out, hist = {}, []
    for d, bars in days:
        if d in cm.EARLY:
            continue
        t10 = cm.ts_at(d, "10:30")
        fh = [b for b in bars if b[0] < t10]
        ib = [i for i, b in enumerate(bars) if b[0] >= t10]
        if not fh or not ib:
            continue
        r1 = fh[-1][4] / bars[0][1] - 1
        if len(hist) >= LOOK:
            scale = sum(hist[-LOOK:]) / LOOK
            lo, hi = min(b[3] for b in fh), max(b[2] for b in fh)
            if r1 <= -k * scale:
                out[d] = (1, ib[0], lo, hi)
            elif r1 >= k * scale:
                out[d] = (-1, ib[0], lo, hi)
        hist.append(abs(r1))
    return out


def trade(bars, side, i0, lo, hi, use_stop=True):
    e = bars[i0][1]
    stop = lo * 0.999 if side > 0 else hi * 1.001
    if use_stop and ((side > 0 and e <= stop) or (side < 0 and e >= stop)):
        return e, e, side
    if use_stop:
        for b in bars[i0:]:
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


def run(days, sig, flip=1, want=None, use_stop=True, coin=False, size=1.0):
    rng = random.Random(SEED)
    bars_of = dict(days)
    res = {}
    for d in sorted(sig):
        side, i0, lo, hi = sig[d]
        side = rng.choice((-1, 1)) if coin else side * flip
        if want is not None and side != want:
            continue
        e, x, s = trade(bars_of[d], side, i0, lo, hi, use_stop)
        res[d] = [(e, x, s * size)]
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
        sig = signals(days)
        print("\n==== %s 1-minute, %s to %s, %d days; sharp first hours: %d down, %d up"
              % (sym, alld[0], alld[-1], len(alld), sum(1 for v in sig.values() if v[0] > 0),
                 sum(1 for v in sig.values() if v[0] < 0)))
        lines[sym] = show("FH fade a sharp first hour, 10:30 to close", run(days, sig), alld)
        if sym == "QQQ":
            lines["coin"] = show("  control C-coin: same days, random side", run(days, sig, coin=True), alld)
            show("  info: drop leg (long)", run(days, sig, want=1), alld)
            show("  info: rise leg (short)", run(days, sig, want=-1), alld)
            show("  info: no stop", run(days, sig, use_stop=False), alld)
            show("  info: threshold 1.0 x", run(days, signals(days, 1.0)), alld)
            show("  info: threshold 2.0 x", run(days, signals(days, 2.0)), alld)
            show("  info: the mirror (follow the sharp first hour)", run(days, sig, flip=-1), alld)
            qdays = alld
    per = {}
    for s in STOCKS:
        days, _ = ie.load(s)
        for d, v in run(days, signals(days), want=1, size=1.0 / 13).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks, drop leg only (long), 1/13 each")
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
    print("\n==== gates\n  FH: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
