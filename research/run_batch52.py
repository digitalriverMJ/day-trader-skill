"""Strategy batch 52: first intraday break of the 52-week high, stocks long (scout run 9, S9-4).
Research only. Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.

Source (Reported, snippets only): Della Vedova, Grant and Westerholm, "Investor Behavior at the 52-Week
High", JFQA 2023: small investors sell with limit orders at the 52-week high, and the continuation after
it favours institutions (daily evidence; no intraday test seen). The same-day rule is our Judgment.

Data: the 13 large Nasdaq stocks' 1-minute SIP bars 2016-2026 (AAPL, AMD, AMGN, AMZN, CMCSA, CSCO, GILD,
GOOGL, INTC, META, MSFT, NVDA, TSLA) and their daily files. Long only. Costs: $0.0035 a share + 1 cent
slippage each side (also 2 cents). Flat every night.

Level: the 52-week high = the highest daily CLOSE of the previous 252 sessions (closes, not highs, so a
bad high print cannot set it; Judgment), in today's share units: a split is detected when yesterday's
close / today's open is above 1.8 and older closes are divided by the rounded ratio. A stock needs 252
sessions of history first.
HI  Between 09:45 and 15:00 (the signal minute), the first 1-minute close above the level whose previous
    minute closed at or below it -> buy at the next minute's open. Stop: the higher of today's low so far
    minus 1 cent and entry minus 0.5 x the 14-day average daily range (high minus low). A minute opening
    below the stop fills at its open; a minute touching it fills at the stop. Otherwise out at the close
    of the 15:54 minute. One trade per stock per day. Risk 1% of the account per trade, at most 4x per
    trade (run_fabio_bootcamp.acct_multi; trades on the same day add up).
Controls (G3 must beat both):
 HIr  the same stock-days, entry at a random minute between 09:46 and 15:01 (seed 52), same stop rule
      and exit.
 HI20 the same rule at the 20-day closing high, on days when that level is below the 52-week level.
Information: how the trades ended (stop, gap, close).

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats both controls on total return and t (1 cent); positive at 2 cents.
 G4  travel: positive at 1 cent on each half of the list (AAPL, AMD, AMGN, AMZN, CMCSA, CSCO / the other
     seven), as the playbook's "does not fail on the other stock list".
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose (nothing more). D2 positive at 1 cent but missing a gate:
near miss, recorded. D3 not positive, or not above its controls: failed, kept with its cause.
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402

STOCKS = ("AAPL", "AMD", "AMGN", "AMZN", "CMCSA", "CSCO", "GILD", "GOOGL", "INTC", "META", "MSFT", "NVDA", "TSLA")
HALF_A = STOCKS[:6]


def levels(daily):
    """{iso: (52-week closing high, 20-day closing high, 14-day average range)} in that day's units."""
    out, adj = {}, []          # adj: closes in current units, oldest first
    rng = []
    for i, r in enumerate(daily):
        if i:
            ratio = daily[i - 1][4] / r[1] if r[1] else 1.0
            if ratio > 1.8:
                f = round(ratio)
                adj = [c / f for c in adj]
                rng = [x / f for x in rng]
        if len(adj) >= 252 and len(rng) >= 14:
            out[r[0]] = (max(adj[-252:]), max(adj[-20:]), sum(rng[-14:]) / 14)
        adj.append(r[4])
        rng.append(r[2] - r[3])
    return out


def trades_for(days, lv, mode, rng):
    res = {}
    for d, bars in days:
        L = lv.get(d.isoformat())
        if not L:
            continue
        hi52, hi20, adr = L
        if mode == "hi20" and not hi20 < hi52:
            continue
        level = hi20 if mode == "hi20" else hi52
        t945, t1500, t1554 = cm.ts_at(d, "09:45"), cm.ts_at(d, "15:00"), cm.ts_at(d, "15:54")
        end = max([i for i, b in enumerate(bars) if b[0] <= t1554] or [0])
        sig = None
        for k in range(1, end):
            b = bars[k]
            if b[0] < t945:
                continue
            if b[0] > t1500:
                break
            if b[4] > level and bars[k - 1][4] <= level:
                sig = k
                break
        if sig is None:
            continue
        k = sig
        if mode == "random":
            cand = [i for i, b in enumerate(bars) if t945 <= b[0] <= t1500 and i < end]
            k = rng.choice(cand)
        e = k + 1
        if e >= end:
            continue
        entry = bars[e][1]
        low_so_far = min(b[3] for b in bars[:e])
        stop = max(low_so_far - 0.01, entry - 0.5 * adr)
        if entry - stop < 0.01:
            continue
        px, how = bars[end][4], "close"
        for j in range(e, end + 1):
            b = bars[j]
            if j > e and b[1] <= stop:
                px, how = b[1], "gap"
                break
            if b[3] <= stop:
                px, how = stop, "stop"
                break
        res[d] = [(1, entry, stop, px, how)]
    return res


def merge(dst, src):
    for d, v in src.items():
        dst.setdefault(d, []).extend(v)


def main():
    rng = random.Random(52)
    allres = {"HI": {}, "HIr": {}, "HI20": {}, "A": {}, "B": {}}
    alld = None
    for s in STOCKS:
        days, _prev = ie.load(s)
        daily = json.load(open(os.path.join(ie.ROOT, "qqq", s + "-daily.json")))
        lv = levels(daily)
        r = trades_for(days, lv, "hi52", rng)
        merge(allres["HI"], r)
        merge(allres["A" if s in HALF_A else "B"], r)
        merge(allres["HIr"], trades_for(days, lv, "random", rng))
        merge(allres["HI20"], trades_for(days, lv, "hi20", rng))
        ds = [d for d, _ in days]
        alld = sorted(set(alld or []) | set(ds))
        print("  %s: %d 52-week-high break days" % (s, len(r)), flush=True)
    print("\n==== 13 stocks, %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    L = {}
    L["HI"] = b47.show_risk("HI 52-week-high first break, long", allres["HI"], alld)
    L["HIr"] = b47.show_risk("  control HIr: random entry, same days", allres["HIr"], alld)
    L["HI20"] = b47.show_risk("  control HI20: 20-day high break", allres["HI20"], alld)
    L["A"] = b47.show_risk("  travel half A (AAPL..CSCO)", allres["A"], alld)
    L["B"] = b47.show_risk("  travel half B (GILD..TSLA)", allres["B"], alld)
    hows = {}
    for v in allres["HI"].values():
        for t in v:
            hows[t[4]] = hows.get(t[4], 0) + 1
    print("  info exits:", hows)
    print("\n==== G6 cost stress")
    g6 = cs.g6("HI", allres["HI"])
    f, b, _a = L["HI"][0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = all(f["total_pct"] > L[c][0.01][0]["total_pct"] and f["t"] > L[c][0.01][0]["t"] for c in ("HIr", "HI20")) \
        and L["HI"][0.02][0]["total_pct"] > 0
    g4 = L["A"][0.01][0]["total_pct"] > 0 and L["B"][0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4 and g6:
        v = "D1 PASS: propose to Jose (G5 shuffle test still to run)"
    elif f["total_pct"] <= 0 or not g3:
        v = "D3 FAIL" if f["total_pct"] <= 0 or f["total_pct"] <= max(L[c][0.01][0]["total_pct"] for c in ("HIr", "HI20")) \
            else "D2 near miss: recorded, not proposed"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  HI: G1 %s | G2 %s | G3 %s | G4 %s | G6 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4, g6)] + [v]))


if __name__ == "__main__":
    main()
