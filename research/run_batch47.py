"""Strategy batch 47: the three Oxford Strat candidates (scout ledger OX-1, OX-2, OX-3). Jose, 5 Dec 2026:
"Yes, add them to the ledger" then "Test baby".
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Three ideas, three
gated lines, each judged on its own; three ideas in the tally.

Data: QQQ and SPY 1-minute SIP bars 2016-2026 and their daily files (levels from the daily file, as
Card 46 does). Costs: $0.0035 a share + 1 cent slippage each side (also 2 cents). Flat every night.

OX-1  Card 46 with a price-channel filter (oxfordstrat.com/trading-strategies/orbp-with-price-channel-
      filter/, graded C there on daily futures). Card 46 exactly as tested (card46_reentry.card46_multi,
      one trade a day: armed after an NR4, NR7 or inside day; bands = open +/- the 10-day stretch; first
      touch before 10:30; stop at the other band, trailing 1R; flat at 15:59; 1% risk, at most 4x). The
      trade is KEPT only when, on its entry minute, today's high so far is above the highest daily high
      of the previous N days (long) or today's low so far is below the lowest daily low of the previous
      N days (short); otherwise no trade that day. N from (5, 10, 20, 50), chosen on 2016-2022 only (best
      t at 1 cent); 2023+ is the hold-out. Control: Card 46 itself. Travel: SPY with the same N.
      Information: every N.

OX-2  Stretch breakout after wide-range days (oxfordstrat.com/data/volatility-clustering-3/, X = 2).
      Two-day true range ending day j: max(close[j-2], high[j-1], high[j]) - min(close[j-2], low[j-1],
      low[j]). Armed when the window ending yesterday is the widest of the windows ending on the previous
      20 days (Y = 20, the middle of their 10-40 grid; Judgment). Then Card 46's trade mechanics (bands,
      first touch before 10:30, stop, trailing 1R, flat at 15:59, 1% risk), both sides.
      Control: the same stretch trade on every day (no day filter). Travel: SPY.
      Information: their Scenario 1 (reversal: trade only against the two-day move, open of day j-1 vs
      yesterday's close) and Scenario 2 (continuation: only with it); Y = 10 and 40.

OX-3  Smash Day, same day (Larry Williams; oxfordstrat.com/trading-strategies/smash-day-pattern-b1/,
      graded B there). Long setup: yesterday closed below the low of the day before. Short setup:
      yesterday closed above the high of the day before. Long: buy stop at yesterday's high + 1 cent,
      from 09:30 to 15:30 (a bar opening above it fills at its open). Short: sell stop at yesterday's
      low - 1 cent. Their quick exit made same-day: the stop is 1 cent beyond the lower of yesterday's
      low and today's low up to the entry bar (long; mirror for short), checked from the next bar (a bar
      opening beyond it fills at its open). Out at the last bar's close. 1x of the account. Early-close
      days skipped.
      Control C-range: the same stop entries, stops and exit on EVERY day with both sides armed (first
      trigger wins; a bar touching both = no trade). Travel: SPY.
      Information: long leg, short leg; with their trend filter (long only if yesterday's close > the
      close 20 days earlier; short mirror).

Gates for each of OX-1, OX-2, OX-3, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G5  (only for a line passing G1-G4) the shuffle test, p <= 0.05, run separately on a weekend night.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above its control: failed, kept with its cause.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import card46_reentry as c46  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_fabio_bootcamp as fb  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
NS = (5, 10, 20, 50)


def daily_rows(sym):
    return json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))


# ---------------------------------------------------------------- stretch trades (Card 46 mechanics)
def stretch_trades(days, daily, gate, side_ok=None, until="10:30"):
    """One stretch-band trade a day on days where gate(i) is True. side_ok(side, i, bars, k) may veto the
    first touch (then no trade that day). Returns {date: [(side, entry, stop, px, how)]}."""
    drow = {r[0]: i for i, r in enumerate(daily)}
    out = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 60 or not gate(i):
            continue
        stretch = sum(min(daily[k][2] - daily[k][1], daily[k][1] - daily[k][3]) for k in range(i - 10, i)) / 10
        if stretch <= 0:
            continue
        o = bars[0][1]
        up, dn = o + stretch, o - stretch
        t_until = cm.ts_at(d, until)
        last = len(bars) - 1
        t1559 = cm.ts_at(d, "12:59" if d in cm.EARLY else "15:59")
        while last > 0 and bars[last][0] >= t1559:
            last -= 1
        for k in range(0, last + 1):
            b = bars[k]
            if b[0] >= t_until:
                break
            hu, hd = b[2] >= up, b[3] <= dn
            if hu and hd:
                break
            if not (hu or hd):
                continue
            side = 1 if hu else -1
            if side_ok and not side_ok(side, i, bars, k):
                break
            entry = max(up, b[1]) if side > 0 else min(dn, b[1])
            stop = dn if side > 0 else up
            px, how, _kx = c46.sim_i(bars, k, side, entry, stop, last)
            out[d] = [(side, entry, stop, px, how)]
            break
    return out


def nr_gate(daily):
    rng = lambda r: r[2] - r[3]  # noqa: E731

    def g(i):
        y = daily[i - 1]
        nr4 = rng(y) <= min(rng(daily[k]) for k in range(i - 4, i))
        nr7 = rng(y) <= min(rng(daily[k]) for k in range(i - 7, i))
        inside = y[2] <= daily[i - 2][2] and y[3] >= daily[i - 2][3]
        return nr4 or nr7 or inside
    return g


def channel_ok(daily, n):
    def ok(side, i, bars, k):
        if side > 0:
            return max(b[2] for b in bars[:k + 1]) > max(daily[j][2] for j in range(i - n, i))
        return min(b[3] for b in bars[:k + 1]) < min(daily[j][3] for j in range(i - n, i))
    return ok


def wr2(daily, j):
    return (max(daily[j - 2][4], daily[j - 1][2], daily[j][2]) - min(daily[j - 2][4], daily[j - 1][3], daily[j][3]))


def wide_gate(daily, y=20):
    def g(i):
        w = wr2(daily, i - 1)
        return all(w >= wr2(daily, j) for j in range(i - y, i - 1))
    return g


def scenario_ok(daily, reverse):
    def ok(side, i, bars, k):
        move = daily[i - 1][4] - daily[i - 2][1]
        if move == 0:
            return False
        with_move = (side > 0) == (move > 0)
        return (not with_move) if reverse else with_move
    return ok


# ---------------------------------------------------------------- OX-3 Smash Day
def smash(days, daily, control=False, want=0, trend=0):
    drow = {r[0]: i for i, r in enumerate(daily)}
    out = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if d in cm.EARLY or i is None or i < 30:
            continue
        y, yy = daily[i - 1], daily[i - 2]
        sides = []
        if control or y[4] < yy[3]:
            sides.append(1)
        if control or y[4] > yy[2]:
            sides.append(-1)
        if trend:
            sides = [s for s in sides if (s > 0 and y[4] > daily[i - 1 - trend][4]) or (s < 0 and y[4] < daily[i - 1 - trend][4])]
        if want:
            sides = [s for s in sides if s == want]
        if not sides:
            continue
        lvl_up, lvl_dn = round(y[2] + 0.01, 2), round(y[3] - 0.01, 2)
        t1530 = cm.ts_at(d, "15:30")
        trade = None
        for k, b in enumerate(bars):
            if b[0] > t1530:
                break
            hu = 1 in sides and b[2] >= lvl_up
            hd = -1 in sides and b[3] <= lvl_dn
            if hu and hd:
                break
            if not (hu or hd):
                continue
            side = 1 if hu else -1
            lows, highs = [x[3] for x in bars[:k + 1]], [x[2] for x in bars[:k + 1]]
            if side > 0:
                e, stop = max(lvl_up, b[1]), min(y[3], min(lows)) - 0.01
            else:
                e, stop = min(lvl_dn, b[1]), max(y[2], max(highs)) + 0.01
            x = bars[-1][4]
            for b2 in bars[k + 1:]:
                if side > 0 and b2[1] <= stop:
                    x = b2[1]
                    break
                if side < 0 and b2[1] >= stop:
                    x = b2[1]
                    break
                if side > 0 and b2[3] <= stop:
                    x = stop
                    break
                if side < 0 and b2[2] >= stop:
                    x = stop
                    break
            trade = (e, x, float(side))
            break
        if trade:
            out[d] = [trade]
    return out


# ---------------------------------------------------------------- report
def summarize(name, per_by_slip, ntr, alld):
    out = {}
    for slip in SLIPS:
        per = per_by_slip[slip]
        daily = [per.get(d, 0.0) for d in alld]
        f = ie.stats(daily, alld)
        b = [d for d in alld if d.year >= 2023]
        a = [d for d in alld if d.year < 2023]
        sb = ie.stats([per.get(d, 0.0) for d in b], b)
        sa = ie.stats([per.get(d, 0.0) for d in a], a)
        out[slip] = (f, sb, sa)
        print("  %-50s %d c | trades %5d | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2016-22 %+7.1f%% t %5.2f | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), ntr, f["total_pct"], f["t"], f["max_dd_pct"], sa["total_pct"], sa["t"],
                 sb["total_pct"], sb["t"]))
    return out


def show_risk(name, res, alld):
    """1% risk sizing (Card 46's), via run_fabio_bootcamp.acct_multi."""
    return summarize(name, {s: fb.acct_multi(res, COMM, s, False)[0] for s in SLIPS}, sum(len(v) for v in res.values()), alld)


def show_1x(name, res, alld):
    return summarize(name, {s: {d: ie.day_return(v, COMM, s) for d, v in res.items()} for s in SLIPS},
                     sum(len(v) for v in res.values()), alld)


def verdict(tag, line, ctl, travel_ok):
    f, b, _a = line[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and line[0.02][0]["total_pct"] > 0
    if g1 and g2 and g3 and travel_ok:
        v = "D1 PASS: propose to Jose as a new shadow card (G5 shuffle test still to run)"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  %s: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple([tag] + ["pass" if x else "FAIL" for x in (g1, g2, g3, travel_ok)] + [v]))


def main():
    L, n_pick = {}, None
    for sym in ("QQQ", "SPY"):
        days, _prev = ie.load(sym)
        daily = daily_rows(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        nr = nr_gate(daily)
        if sym == "QQQ":
            L["C46"] = show_risk("control: Card 46 as tested", stretch_trades(days, daily, nr), alld)
            best = None
            for n in NS:
                r = show_risk("  info OX-1 N=%d" % n, stretch_trades(days, daily, nr, channel_ok(daily, n)), alld)
                t_in = r[0.01][2]["t"]
                if best is None or t_in > best[0]:
                    best = (t_in, n)
            n_pick = best[1]
            print("  OX-1: N chosen on 2016-2022 only = %d" % n_pick)
        L["OX1", sym] = show_risk("OX-1 Card 46 + %d-day channel filter" % n_pick,
                                  stretch_trades(days, daily, nr, channel_ok(daily, n_pick)), alld)
        L["OX2", sym] = show_risk("OX-2 stretch after wide-range days (Y=20)", stretch_trades(days, daily, wide_gate(daily)), alld)
        L["OX3", sym] = show_1x("OX-3 Smash Day, same day", smash(days, daily), alld)
        if sym == "QQQ":
            L["OX2c"] = show_risk("  control: stretch trade every day", stretch_trades(days, daily, lambda i: True), alld)
            show_risk("  info OX-2 reversal only (Scenario 1)",
                      stretch_trades(days, daily, wide_gate(daily), scenario_ok(daily, True)), alld)
            show_risk("  info OX-2 continuation only (Scenario 2)",
                      stretch_trades(days, daily, wide_gate(daily), scenario_ok(daily, False)), alld)
            show_risk("  info OX-2 Y=10", stretch_trades(days, daily, wide_gate(daily, 10)), alld)
            show_risk("  info OX-2 Y=40", stretch_trades(days, daily, wide_gate(daily, 40)), alld)
            L["OX3c"] = show_1x("  control C-range: same entries every day", smash(days, daily, control=True), alld)
            show_1x("  info OX-3 long leg", smash(days, daily, want=1), alld)
            show_1x("  info OX-3 short leg", smash(days, daily, want=-1), alld)
            show_1x("  info OX-3 with 20-day trend filter", smash(days, daily, trend=20), alld)
    print("\n==== gates")
    verdict("OX-1", L["OX1", "QQQ"], L["C46"], L["OX1", "SPY"][0.01][0]["total_pct"] > 0)
    verdict("OX-2", L["OX2", "QQQ"], L["OX2c"], L["OX2", "SPY"][0.01][0]["total_pct"] > 0)
    verdict("OX-3", L["OX3", "QQQ"], L["OX3c"], L["OX3", "SPY"][0.01][0]["total_pct"] > 0)


if __name__ == "__main__":
    main()
