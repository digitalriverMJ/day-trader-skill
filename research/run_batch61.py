"""Strategy batch 61: buy-on-gap, Nasdaq stocks long (scout run 19, S19-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Reported, snippets only): Ernest Chan's buy-on-gap model as replicated by financialnoob,
mikelhsia and QuantRocket: buy at the open the stocks that opened below yesterday's low by more than
one standard deviation of daily returns, only when the open is above the 20-day moving average of the
close; sell at the close. The source reports strong results around 2008-2011 that weakened later.
Our port to our 13 stocks is Judgment.

Data: the 13 large Nasdaq stocks' 1-minute SIP bars 2016-2026 (AAPL, AMD, AMGN, AMZN, CMCSA, CSCO, GILD,
GOOGL, INTC, META, MSFT, NVDA, TSLA) and their raw daily files. Splits: when yesterday's close /
today's open is above 1.8, older prices are divided by the rounded ratio (as batch 52). Long only.
Costs $0.0035 a share + 1 cent each side (also 2 cents). Flat every night. Early-close days included
(the exit is the last minute either way).

BG  For each stock and day with 90 earlier sessions: s = the standard deviation of the previous 90
    close-to-close returns; g = today's open (the open of the 09:30 minute) / yesterday's low - 1;
    m = the average of the previous 20 closes. Signal when g < -s AND open > m. Buy at that open, sell
    at the close of the day's last minute. All signalled stocks that day share 1x the account equally.
Controls (G3 must beat both):
 BGn  the same gap signal on days when the open is at or below m (the trend filter reversed).
 BGd  drift: buy at the open, sell at the close, every stock-day with open > m and NO gap signal
      (what holding these stocks for the day made anyway), 1x shared equally.
Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats BGn and BGd on total return and t (1 cent); positive at 2 cents.
 G4  travel: positive at 1 cent on each half of the list (AAPL, AMD, AMGN, AMZN, CMCSA, CSCO / the other
     seven).
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if the others pass) the shuffle test, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose. D2 positive at 1 cent but missing a gate: near miss.
D3 not positive, or not above its controls: failed, kept with its cause.
Judgment notes written now: 13 stocks, not Chan's few hundred, so there will be fewer and lumpier
trades; the source itself says the effect faded after 2011.
"""
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402

STOCKS = ("AAPL", "AMD", "AMGN", "AMZN", "CMCSA", "CSCO", "GILD", "GOOGL", "INTC", "META", "MSFT", "NVDA", "TSLA")
HALF_A = STOCKS[:6]


def state(daily):
    """{iso: (s, prev_low, ma20)} in that day's share units."""
    out, closes, lows = {}, [], []
    for i, r in enumerate(daily):
        if i:
            ratio = daily[i - 1][4] / r[1] if r[1] else 1.0
            if ratio > 1.8:
                f = round(ratio)
                closes = [c / f for c in closes]
                lows = [x / f for x in lows]
        if len(closes) >= 91:
            rets = [closes[k] / closes[k - 1] - 1 for k in range(len(closes) - 90, len(closes))]
            out[r[0]] = (statistics.pstdev(rets), lows[-1], sum(closes[-20:]) / 20)
        closes.append(r[4])
        lows.append(r[3])
    return out


def picks(sym):
    """{date: [(kind, entry, exit)]} with kind 'bg', 'bgn' or 'drift'."""
    days, _prev = ie.load(sym)
    st = state(b47.daily_rows(sym))
    out = {}
    for d, bars in days:
        S = st.get(d.isoformat())
        if not S:
            continue
        s, plow, ma = S
        o, x = bars[0][1], bars[-1][4]
        gap = o / plow - 1 < -s
        if gap and o > ma:
            kind = "bg"
        elif gap:
            kind = "bgn"
        elif o > ma:
            kind = "drift"
        else:
            continue
        out.setdefault(d, []).append((kind, o, x))
    return out


def build(per_sym, kind, syms):
    res = {}
    for s in syms:
        for d, v in per_sym[s].items():
            for k, e, x in v:
                if k == kind:
                    res.setdefault(d, []).append((e, x))
    return {d: [(e, x, 1.0 / len(v)) for e, x in v] for d, v in res.items()}


def main():
    qqq, _ = ie.load("QQQ")
    alld = [d for d, _ in qqq]
    per = {s: picks(s) for s in STOCKS}
    print("\n==== 13 stocks 1-minute, %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    bg = build(per, "bg", STOCKS)
    line = b47.show_1x("BG buy-on-gap, above the 20-day average", bg, alld)
    ctn = b47.show_1x("  control BGn: same gap, below the 20-day average", build(per, "bgn", STOCKS), alld)
    ctd = b47.show_1x("  control BGd: open-to-close drift, above the average", build(per, "drift", STOCKS), alld)
    ha = b47.show_1x("  G4 half A: AAPL AMD AMGN AMZN CMCSA CSCO", build(per, "bg", HALF_A), alld)
    hb = b47.show_1x("  G4 half B: the other seven", build(per, "bg", [s for s in STOCKS if s not in HALF_A]), alld)
    print("\n==== G6 cost stress")
    g6 = cs.g6("BG", bg)
    f, b, _a = line[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = all(f["total_pct"] > c[0.01][0]["total_pct"] and f["t"] > c[0.01][0]["t"] for c in (ctn, ctd)) \
        and line[0.02][0]["total_pct"] > 0
    g4 = ha[0.01][0]["total_pct"] > 0 and hb[0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4 and g6:
        v = "D1 PASS: propose to Jose as a new shadow variant (G5 shuffle test still to run)"
    elif f["total_pct"] <= 0 or not all(f["total_pct"] > c[0.01][0]["total_pct"] for c in (ctn, ctd)):
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates")
    print("  BG: G1 %s | G2 %s | G3 %s | G4 %s | G6 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4, g6)] + [v]))


if __name__ == "__main__":
    main()
