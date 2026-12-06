"""Strategy batch 54: Card 2 with a pullback entry (scout run 11, candidate S11-1). Research only.
Under Jose's standing instruction to keep finding and backtesting (PLAYBOOK step 4).
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. One idea, one gated line.
A separate variant: Card 2 and its paper line stay unchanged whatever this shows.

Source (Reported, snippets only): Concretum Group QuanTip, Feb 2026, "Improving Performance with Fast
Alphas: A Tactical Overlay for Intraday Trend Trading": fading runs of same-sign 5-minute SPY bars loses
on its own after costs, but used to delay a trend model's entries until a short pullback it lifted the
model's Sharpe and net return. N and the waiting cap were not seen; the translation is our Judgment.

Data: QQQ and SPY 1-minute SIP bars 2016-2026. Card 2's own trades come from the desk's book
(trader-desk/desk_index.py, unchanged, through compare_desk.load_series). Costs: $0.0035 a share + 1 cent
slippage each side (also 2 cents). 1x the account per trade, as Card 2.

PB  For every Card 2 trade (side, rule entry minute E = the minute after the check, Card 2's exit minute
    and price unchanged): 5-minute bars aligned to the clock from E (E to E+4, E+5 to E+9, ...). Wait for
    N bars in a row that close against the trade (long: close below the bar's open; short: above), then
    enter at the open of the next minute. If that has not happened by E+30, enter at the open of minute
    E+30. If the delayed entry is not before Card 2's exit minute, no trade. N is 2 or 3, chosen on
    2016-2022 only (higher total at 1 cent), then fixed for every other number.
Plain Card 2 (the same trades entered at E) is reported next to it.
Control PBr: the same trades with the entry at a random minute from E to E+30 (seed 54), same skip rule.

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats BOTH plain Card 2 and the random-delay control on total return and t (1 cent); positive at
     2 cents.
 G4  travel (Judgment, written now: Card 2 itself fails on SPY, so a "positive on SPY" gate would test
     Card 2, not the overlay): on SPY, PB with the same N beats plain Card 2 on SPY on total return at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only if G1-G4 and G6 pass) the shuffle test, p <= 0.05, on a weekend or overnight.
Decision rules: D1 passing: PROPOSED to Jose (nothing more), after the devil's-advocate step. D2 positive
at 1 cent but missing a gate: near miss, recorded. D3 not positive, or not above plain Card 2: failed,
kept with its cause.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DESK = os.path.join(os.path.dirname(HERE), "trader-desk")
sys.path.insert(0, DESK)
sys.path.insert(0, HERE)
import compare_desk as cd  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402

di = cd.di
CARD = "i2-noise-band-qqq"


def card2_trades(sym):
    """[(date, minute bars, [trade dicts])] from the desk's own Card 2 on `sym`."""
    cap = []
    orig = di.day_result

    def wrap(card, day, *a, **k):
        res = orig(card, day, *a, **k)
        cap.append((day, res.get("trades") or []))
        return res
    di.day_result = wrap
    try:
        series = cd.load_series(sym)
        cards = [c for c in di.load_cards() if c["id"] == CARD]
        di.run_days(cards, series, di.book_cfg({}))
    finally:
        di.day_result = orig
    return [(d, series.minute_bars_for(d), tr) for d, tr in cap], [d for d, _ in cap]


def delayed(rows, n=2, cap=30, mode="pb", seed=54):
    rng = random.Random(seed)
    out = {}
    for d, bars, trades in rows:
        idx = {b["t"]: i for i, b in enumerate(bars)}
        got = []
        for t in trades:
            side, e_t, x_t = (1.0 if t["side"] > 0 else -1.0), t["entry_t"], t["exit_t"]
            k0 = idx.get(e_t)
            if k0 is None:
                continue
            if mode == "plain":
                got.append((t["entry"], t["exit"], side))
                continue
            target = e_t + 60 * cap
            if mode == "random":
                target = e_t + 60 * rng.randint(0, cap)
            else:
                run, k = 0, k0
                while True:
                    blk = [b for b in bars[k:k + 5] if b["t"] < e_t + 60 * cap]
                    if len(blk) < 5 or blk[-1]["t"] - blk[0]["t"] != 240:
                        break
                    against = (blk[-1]["c"] < blk[0]["o"]) if side > 0 else (blk[-1]["c"] > blk[0]["o"])
                    run = run + 1 if against else 0
                    k += 5
                    if run >= n:
                        target = blk[-1]["t"] + 60
                        break
            if target >= x_t:
                continue
            j = idx.get(target)
            if j is None:
                continue
            got.append((bars[j]["o"], t["exit"], side))
        if got:
            out[d] = got
    return out


def total(line):
    return line[0.01][0]["total_pct"]


def main():
    L = {}
    for sym in ("QQQ", "SPY"):
        rows, alld = card2_trades(sym)
        print("\n==== %s Card 2 trades from the desk book, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)),
              flush=True)
        L["plain", sym] = b47.show_1x("plain Card 2 (entry at the rule minute)", delayed(rows, mode="plain"), alld)
        if sym == "QQQ":
            early = [r for r in rows if r[0].year <= 2022]
            pick = {}
            for n in (2, 3):
                acc = 1.0
                for v in delayed(early, n=n).values():
                    acc *= 1 + ie.day_return(v, b47.COMM, 0.01)
                pick[n] = acc - 1
                print("  choose N on 2016-2022 only: N=%d total at 1 c %+.1f%%" % (n, pick[n] * 100))
            N = max(pick, key=lambda n: pick[n])
            print("  chosen N = %d (2016-2022 only)" % N)
            R = delayed(rows, n=N)
            L["PB", sym] = b47.show_1x("PB pullback entry, N=%d, cap 30 min" % N, R, alld)
            L["PBr"] = b47.show_1x("  control PBr: random delay 0-30 min", delayed(rows, mode="random"), alld)
        else:
            L["PB", sym] = b47.show_1x("PB on SPY, N=%d" % N, delayed(rows, n=N), alld)
    print("\n==== G6 cost stress (QQQ)")
    g6 = cs.g6("PB", R)
    f, b, _a = L["PB", "QQQ"][0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = all(f["total_pct"] > L[c][0.01][0]["total_pct"] and f["t"] > L[c][0.01][0]["t"]
             for c in (("plain", "QQQ"), "PBr")) and L["PB", "QQQ"][0.02][0]["total_pct"] > 0
    g4 = total(L["PB", "SPY"]) > total(L["plain", "SPY"])
    if g1 and g2 and g3 and g4 and g6:
        v = "D1 PASS: devil's advocate, then propose to Jose (G5 shuffle test still to run)"
    elif f["total_pct"] <= 0 or f["total_pct"] <= total(L["plain", "QQQ"]):
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  PB: G1 %s | G2 %s | G3 %s | G4 %s | G6 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4, g6)] + [v]))


if __name__ == "__main__":
    main()
