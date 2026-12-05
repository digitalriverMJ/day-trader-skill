"""Strategy batch 37: "the day destroys the night" as a slow day-session filter on QQQ (Strategy Scout
run 1, candidate S1-2; Jose, 5 Dec 2026, after Instinct read the paper).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: Lou, Polk and Skouras, "The Day Destroys the Night, Night Extends the Day: A Clientele
Perspective on Equity Premium Variation", FMG Discussion Paper 961 (version May 2026). Read in full by
Instinct (Verified by Instinct; not readable here):
- intraday return = close / open - 1; overnight return imputed as (1 + close-to-close) / (1 + intraday)
  - 1 (corporate events assumed overnight). The open is the first-half-hour VWAP of SPY; results hold
  with plain open prices (fn 7).
- signal (eq. 1): EWMA of MONTHLY log overnight returns (daily returns compounded within the month),
  EWMA_t = lambda x log(1 + R_overnight,t) + (1 - lambda) x EWMA_t-1, lambda = 1/121 (centre of mass ten
  years), started at zero with a four-year burn-in; robustness lambda from 1/25 to 1/205.
- result: a high smoothed overnight return forecasts LOWER next-QUARTER intraday returns (t -3.98,
  1997Q1-2023Q4); smoothed intraday returns do not forecast intraday returns. No daily-horizon result
  exists in the paper (not found); the authors say the regressions are not trading strategies.
- their out-of-sample strategy (2000-2023, quarterly, SPY vs cash, holds overnight): position = signal
  minus its expanding-window median, scaled, signed by an expanding regression.
Instinct's Judgment, which we follow: no faithful same-day rule exists; the closest is a slow regime
filter (lean short the day session when the signal is high against its own history, long when low).

Our translation (Judgment). Daily bars from Yahoo (ROOT/yahoo/SYM.json, split-adjusted OHLC and
adjusted close): QQQ from Mar 1999, SPY from Jan 1993. Plain daily opens are used (fn 7). The signal is
built exactly as above from the symbol's own bars. At each month end (after the 48-month burn-in and at
least 12 further months), compare the EWMA with the median of all its post-burn-in month-end values so
far: above -> SHORT every day session of the next month (buy back at the close), below -> LONG (sell at
the close), equal -> flat. The sign is fixed to the paper's finding (it uses the paper's 1997-2023
result, so 2023+ and our QQQ port are the cleaner checks).

LD  QQQ, daily bars, open to close, 1x of $100,000, long or short as above (the gated line).
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Control: C-long, always long the same day sessions (open to close).
Travel: the same rule on SPY with SPY's own signal (from 1998).
Information (no gates): lambda = 1/25; QQQ traded on SPY's signal; the same rule driven by the EWMA of
INTRADAY returns (the paper says it should not work); long only (flat when the signal is high); QQQ
1-minute 2016-2026 entering at the 10:00 minute's open (after the paper's half-hour VWAP window).

Gates for LD, written before the run:
 G1  t >= 3 over the whole trading period at 1 cent (every trading day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats C-long on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
 G5  power: the signal changes side at least 10 times in the QQQ trading period. Fewer means the result
     rests on too few independent stretches, so the line can be at most a near miss.
Decision rules:
 D1  Passing G1-G5: PROPOSED to Jose as a slow filter for the day session (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above C-long: failed, kept with its cause.
 One idea in the tally.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
LAM = 1.0 / 121
BURN = 48
MIN_HIST = 12


def load_y(sym):
    r = json.load(open(os.path.join(ie.ROOT, "yahoo", sym + ".json")))
    return [(cm.pdate(k),) + tuple(r[k]) for k in sorted(r)]      # (d, o, h, l, c, adj, v)


def month_signal(rows, lam=LAM, kind="on"):
    """{(year, month): EWMA at that month's end}, post burn-in only."""
    months = collections.OrderedDict()
    for prev, cur in zip(rows, rows[1:]):
        d, o, c, adj, padj = cur[0], cur[1], cur[4], cur[5], prev[5]
        if not (o and c and adj and padj):
            continue
        r_id = c / o - 1
        r_cc = adj / padj - 1
        r_on = (1 + r_cc) / (1 + r_id) - 1
        x = math.log(1 + (r_on if kind == "on" else r_id))
        key = (d.year, d.month)
        months[key] = months.get(key, 0.0) + x
    ewma, out = 0.0, collections.OrderedDict()
    for i, (key, x) in enumerate(months.items()):
        ewma = lam * x + (1 - lam) * ewma
        if i >= BURN:
            out[key] = ewma
    return out


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def month_sides(sig, long_only=False):
    """{(year, month): side for the NEXT month's day sessions}."""
    sides, hist = {}, []
    keys = list(sig)
    for i, key in enumerate(keys):
        hist.append(sig[key])
        if len(hist) <= MIN_HIST:
            continue
        m = median(hist)
        side = -1 if sig[key] > m else (1 if sig[key] < m else 0)
        if long_only and side < 0:
            side = 0
        y, mo = key
        nxt = (y + 1, 1) if mo == 12 else (y, mo + 1)
        sides[nxt] = side
    return sides


def switches(sides):
    vals = [v for _k, v in sorted(sides.items()) if v != 0]
    return sum(1 for a, b in zip(vals, vals[1:]) if a != b)


def daily_trades(rows, sides):
    res = {}
    for r in rows:
        side = sides.get((r[0].year, r[0].month))
        if side:
            res[r[0]] = [(r[1], r[4], float(side))]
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
        print("  %-50s %d c | days %4d short %4d | total %+9.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), ntr, sum(1 for v in res.values() if v[0][2] < 0), f["total_pct"], f["t"],
                 f["max_dd_pct"], sb["total_pct"], sb["t"]))
    return out


def main():
    q, s = load_y("QQQ"), load_y("SPY")
    qsig, ssig = month_signal(q), month_signal(s)
    qside, sside = month_sides(qsig), month_sides(ssig)
    first = min(qside)
    qdays = [r[0] for r in q if (r[0].year, r[0].month) >= first]
    sfirst = min(sside)
    sdays = [r[0] for r in s if (r[0].year, r[0].month) >= sfirst]
    print("QQQ signal months %d (first trade month %d-%02d), side changes %d; SPY first trade month %d-%02d, changes %d"
          % (len(qsig), first[0], first[1], switches(qside), sfirst[0], sfirst[1], switches(sside)))
    print("QQQ sides by year (share of months short):",
          {y: round(sum(1 for (yy, _m), v in qside.items() if yy == y and v < 0) / max(1, sum(1 for (yy, _m) in qside if yy == y)), 2)
           for y in sorted({k[0] for k in qside})})
    print("\n==== QQQ daily bars, %s to %s, %d days" % (qdays[0], qdays[-1], len(qdays)))
    ld = show("LD day destroys the night, open to close", daily_trades(q, qside), qdays)
    ctl = show("  control C-long: always long the day session", daily_trades(q, {k: 1 for k in qside}), qdays)
    show("  info: lambda 1/25", daily_trades(q, month_sides(month_signal(q, 1.0 / 25))), qdays)
    show("  info: QQQ on SPY's signal", daily_trades(q, sside), qdays)
    show("  info: INTRADAY-return EWMA (should not work)", daily_trades(q, month_sides(month_signal(q, kind="id"))), qdays)
    show("  info: long only", daily_trades(q, month_sides(qsig, long_only=True)), qdays)
    print("  (lambda 1/25 side changes %d; intraday-EWMA side changes %d)"
          % (switches(month_sides(month_signal(q, 1.0 / 25))), switches(month_sides(month_signal(q, kind="id")))))
    print("\n==== SPY daily bars, %s to %s, %d days" % (sdays[0], sdays[-1], len(sdays)))
    trav = show("LD on SPY (travel)", daily_trades(s, sside), sdays)
    show("  control C-long on SPY", daily_trades(s, {k: 1 for k in sside}), sdays)
    days1, _ = ie.load("QQQ")
    res1 = {}
    for d, bars in days1:
        side = qside.get((d.year, d.month))
        t10 = cm.ts_at(d, "10:00")
        b10 = [b for b in bars if t10 <= b[0] < t10 + 300]
        if side and b10:
            res1[d] = [(b10[0][1], bars[-1][4], float(side))]
    print("\n==== QQQ 1-minute, 10:00 entry, %s to %s" % (days1[0][0], days1[-1][0]))
    show("  info: 10:00 to close, same signal", res1, [d for d, _ in days1])
    f, b = ld[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and ld[0.02][0]["total_pct"] > 0
    g4 = trav[0.01][0]["total_pct"] > 0
    g5 = switches(qside) >= 10
    if g1 and g2 and g3 and g4 and g5:
        v = "D1 PASS: propose to Jose as a slow day-session filter"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  LD: G1 %s | G2 %s | G3 %s | G4 %s | G5 %s -> %s"
          % tuple(["pass" if g else "FAIL" for g in (g1, g2, g3, g4, g5)] + [v]))


if __name__ == "__main__":
    main()
