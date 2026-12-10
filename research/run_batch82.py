"""Batch 82: Card 46V, Card 46 that skips days opening inside yesterday's value area (Jose, 9 Dec 2026
about 22:10 NY: "The test for skip opening range breaks. Yes, make that into a new card").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.
Card 46 itself (i46-narrow-range-orb-qqq, a running paper line) is NOT changed; 46V is a separate card.

Where it comes from: batch 81 V (information, post-hoc): the plain 15-minute opening-range break lost
most on days that opened inside yesterday's value area (Trader Drysdale's "opening range trap", reel
DgasOGEJ6wd, Reported). Card 46 is our one breakout card that passed the gates (t 3.25, 3 Dec run).
This batch asks one question: does skipping inside-value days make Card 46 better, or just smaller?

46V rule = Card 46 exactly as tested (run_card36_46.card46_days via card46_reentry.card46_multi with one
trade a day: armed after an NR4, NR7 or inside day; bands = today's open +/- the 10-day mean of
min(high - open, open - low); the first band touch before 10:30 enters, long at the upper band, short at
the lower; a minute touching both = no trade; stop at the other band, trailing 1R once 1R in profit; flat
at 15:59; 1% of equity risked, at most 4x) PLUS: no trade on a day whose 09:30 open is inside yesterday's
value area (VAL <= open <= VAH). Value area exactly as batch 81 (run_batch81.prior_va: yesterday's
regular-session 1-minute bars, $0.05 rows, 70%, CBOT two-row growth). Days without a value area (the
first day, the day after an early close) keep Card 46's trade.
Live note (not part of the test): live, yesterday's value area would be built each evening from that
day's consolidated trades with the off-price prints removed (run_batch81 --clean), which matched the bar
version to about 10 cents at the edges on 12 sample days.

Controls:
  plain    Card 46 itself. G3 asks 46V to beat it on t (a filter that only shrinks the line fails).
  random   skip the same NUMBER of Card 46 trade days, chosen at random among its trade days; 200 seeds.
           G3 asks 46V's t to beat at least 95% of them (p <= 0.05).
Information: the skipped trades on their own (inside-value days); the "room" version (keep longs only on
days opening above value, shorts only below); Card 46C (re-entries) with the same skip.
Costs $0.0035 a share + 1 cent each side (also 2 cents). Gates: G1 t >= 3; G2 2023+ positive, t >= 2;
G3 as above and positive at 2 cents; G4 SPY travel positive; G6 positive at 2x commission + 2 cents.
G5 shuffle only if D1, never in market hours. D1 = all pass: propose to Jose as a paper card (Card 46
keeps running unchanged either way). Otherwise D2 / D3 as before.
Prior (Judgment): middling. The filter removes about a third of the days; t falls with fewer trades
unless the removed trades really lose. Batch 81 showed the plain break losing most inside value, but
Card 46 is a different breakout (bands from the open, armed only after a narrow day).
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import card46_reentry as c46  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch81 as b81  # noqa: E402
import run_fabio_bootcamp as fb  # noqa: E402

COMM = 0.0035
SEEDS = 200


def stats(res, alld, comm=COMM, slip=0.01):
    per, rs = fb.acct_multi(res, comm, slip, False)
    f = ie.stats([per.get(d, 0.0) for d in alld], alld)
    b = [d for d in alld if d.year >= 2023]
    a = [d for d in alld if d.year < 2023]
    return f, ie.stats([per.get(d, 0.0) for d in b], b), ie.stats([per.get(d, 0.0) for d in a], a), rs


def show(name, res, alld):
    out = {}
    for slip in (0.01, 0.02):
        f, b, a, rs = stats(res, alld, COMM, slip)
        out[slip] = (f, b, a)
        n = sum(len(v) for v in res.values())
        print("  %-46s %d c | trades %4d | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2016-22 %+7.1f%% t %5.2f | 2023+ %+7.1f%% t %5.2f | avg R %+.3f"
              % (name, round(slip * 100), n, f.get("total_pct", 0), f.get("t", 0), f.get("max_dd_pct", 0),
                 a.get("total_pct", 0), a.get("t", 0), b.get("total_pct", 0), b.get("t", 0),
                 sum(rs) / max(1, len(rs))))
    return out


def load(sym):
    days, _p = ie.load(sym)
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))
    return days, daily


def filtered(days, base, va, mode):
    opens = {d: bars[0][1] for d, bars in days}
    out = {}
    for d, trades in base.items():
        if d not in va:
            if mode == "skip":
                out[d] = trades
            continue
        loc = b81.where(opens[d], va[d])
        if mode == "skip" and loc != "inside":
            out[d] = trades
        elif mode == "inside" and loc == "inside":
            out[d] = trades
        elif mode == "room":
            keep = [t for t in trades if (t[0] > 0 and loc == "above") or (t[0] < 0 and loc == "below")]
            if keep:
                out[d] = keep
    return out


def main():
    days, daily = load("QQQ")
    alld = [d for d, _ in days]
    va = b81.prior_va(days)
    base = c46.card46_multi(days, daily, "10:30", 1)
    print("==== QQQ %s to %s | Card 46 trade days %d | with a value area %d"
          % (alld[0], alld[-1], len(base), sum(1 for d in base if d in va)))
    plain = show("plain: Card 46 as running", base, alld)
    line_res = filtered(days, base, va, "skip")
    line = show("46V: Card 46, skip inside-value days", line_res, alld)
    show("info: the skipped trades (inside-value days)", filtered(days, base, va, "inside"), alld)
    show("info: room version (aligned with the open)", filtered(days, base, va, "room"), alld)
    c46c = c46.card46_multi(days, daily, "10:30", 99)
    show("info: Card 46C (re-entries)", c46c, alld)
    show("info: Card 46C, skip inside-value days", filtered(days, c46c, va, "skip"), alld)

    nskip = len(base) - len(line_res)
    pool = [d for d in base if d in va]
    tl = line[0.01][0].get("t", 0)
    beats, ts = 0, []
    for s in range(SEEDS):
        rng = random.Random("b82-%d" % s)
        drop = set(rng.sample(pool, min(nskip, len(pool))))
        r = {d: v for d, v in base.items() if d not in drop}
        t = stats(r, alld)[0].get("t", 0)
        ts.append(t); beats += tl > t
    print("  control: random skips of the same %d trade days, %d seeds: mean t %.2f | 46V beats %d of %d (p = %.3f)"
          % (nskip, SEEDS, sum(ts) / SEEDS, beats, SEEDS, 1 - beats / SEEDS))

    sdays, sdaily = load("SPY")
    salld = [d for d, _ in sdays]
    sres = filtered(sdays, c46.card46_multi(sdays, sdaily, "10:30", 1), b81.prior_va(sdays), "skip")
    sp = show("SPY travel: 46V rule", sres, salld)
    harsh = stats(line_res, alld, 2 * COMM, 0.02)[0].get("total_pct", 0)
    print("  G6 46V at 2x commission + 2 c: total %+.1f%%" % harsh)

    f, b, _a = line[0.01]
    g1 = f.get("t", 0) >= 3
    g2 = b.get("total_pct", 0) > 0 and b.get("t", 0) >= 2
    g3 = f.get("t", 0) > plain[0.01][0].get("t", 0) and beats >= 0.95 * SEEDS and line[0.02][0].get("total_pct", 0) > 0
    g4 = sp[0.01][0].get("total_pct", 0) > 0
    g6 = harsh > 0
    if g1 and g2 and g3 and g4 and g6:
        v = "D1 PASS: propose to Jose as a paper card (G5 shuffle still to run; Card 46 unchanged)"
    elif f.get("total_pct", 0) <= 0 or f.get("t", 0) <= plain[0.01][0].get("t", 0):
        v = "D3 FAIL (no better than Card 46 itself)"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  46V: G1 %s | G2 %s | G3 %s | G4 %s | G6 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4, g6)] + [v]))


if __name__ == "__main__":
    main()
