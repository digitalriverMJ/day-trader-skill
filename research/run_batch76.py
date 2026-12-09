"""Strategy batch 76: S28-1 volatility-control lagged close flow (scout run 24, slot 8 third lap).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, search snippets): S&P DJI risk-control index brochure: daily risk-control indices rebalance
"on a 2-3-day lag using EOD volatility observations"; the EdgeTools "Vol-Control Fund Positioning" script
models fund exposure as a volatility target over realized volatility, so tomorrow's adjustment is set by past
closes. No trade rule, sizes or costs in the sources.

Rule (Judgment, every number fixed now):
Model exposure X(s) on day s, from SPY daily adjusted closes (ROOT/yahoo/SPY.json, 1993 on): for L in {21, 63},
  sigma_L = standard deviation of the last L daily log returns through day s x sqrt(252);
  X_L = min(1.25, 0.10 / sigma_L); X(s) = the average of X_21 and X_63.
Predicted flow on day t: F(t) = X(t-2) - X(t-3) (trading days of the SPY daily file). It uses closes through
  t-2 only, so it is known before day t opens.
Signal: |F(t)| at or above the 80th percentile of |F| on all earlier days (expanding, from the first valid
  day; at least 250 earlier values).
Trade (QQQ, 1-minute bars 2016-2026): on a signal day, at the open of the 15:30 minute buy if F > 0 (the
  funds add exposure) or sell short if F < 0; exit at the close of the day's last minute. No stop, no target.
  Early-close days skipped. 1x the account. Costs $0.0035 a share + 1 cent each side (also 2 cents).
Controls and information:
 random   (G3 control) the same days and times with a random side; 20 seeds, mean.
 plain    every day, in the sign of F (no threshold): G3 requires the line to beat it on t.
 info     lag 1 (X(t-1) - X(t-2)) and lag 3 (X(t-3) - X(t-4)) with the same threshold; the same days traded
          in the sign of today's own 09:30-15:30 move (the tested same-day close idea); totals by year; the
          line without its 5 best days.
 SPY      travel: the same rule on SPY 1-minute bars.
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats random and plain, positive at 2 cents;
  G4 SPY positive; G6 positive at 2x commission + 2 cents; G5 shuffle only for a D1 line (never in market
  hours). D1 / D2 / D3 as before.
Prior (Judgment): low to moderate. Real funds differ in targets, lookbacks and lags, so the model is blurred;
the effect, if any, likely sits in a few volatility spikes (the year totals and the drop-5 line show that).
"""
import bisect
import json
import math
import os
import random
import sys
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402

ROOT = ie.ROOT
SEEDS = 20


def exposure():
    raw = json.load(open(os.path.join(ROOT, "yahoo", "SPY.json")))
    ds = sorted(raw)
    adj = [raw[d][4] for d in ds]
    lr = [0.0] + [math.log(adj[i] / adj[i - 1]) for i in range(1, len(adj))]
    X = [None] * len(ds)
    for i in range(64, len(ds)):
        xs = []
        for L in (21, 63):
            w = lr[i - L + 1:i + 1]
            m = sum(w) / L
            sd = math.sqrt(sum((v - m) ** 2 for v in w) / (L - 1)) * math.sqrt(252)
            xs.append(min(1.25, 0.10 / sd) if sd > 0 else 1.25)
        X[i] = sum(xs) / 2
    return [datetime.date.fromisoformat(d) for d in ds], X


def flows(dates, X, lag):
    """{date: (F, signal)} with F(t) = X(t-lag) - X(t-lag-1) and the expanding 80th-percentile signal."""
    out, hist = {}, []
    for t in range(len(dates)):
        a, b = t - lag, t - lag - 1
        if b < 0 or X[a] is None or X[b] is None:
            continue
        F = X[a] - X[b]
        sig = False
        if len(hist) >= 250:
            k = int(0.8 * (len(hist) - 1))
            sig = abs(F) >= hist[k]
        out[dates[t]] = (F, sig)
        bisect.insort(hist, abs(F))
    return out


def leg(d, bars):
    ts = [b[0] for b in bars]
    i = bisect.bisect_left(ts, cm.ts_at(d, "15:30"))
    if i >= len(bars) or ts[i] != cm.ts_at(d, "15:30"):
        return None
    j = bisect.bisect_left(ts, cm.ts_at(d, "09:30"))
    return bars[i][1], bars[-1][4], bars[i][1] - bars[j][1]


def run(days, fl, mode="sig", rng=None):
    res, alld = {}, []
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300 or d not in fl:
            continue
        alld.append(d)
        F, sig = fl[d]
        if mode != "all" and not sig:
            continue
        lg = leg(d, bars)
        if not lg or F == 0:
            continue
        e, x, move = lg
        if mode == "random":
            side = rng.choice((1.0, -1.0))
        elif mode == "sameday":
            if move == 0:
                continue
            side = 1.0 if move > 0 else -1.0
        else:
            side = 1.0 if F > 0 else -1.0
        res[d] = [(e, x, side)]
    return res, alld


def main():
    dates, X = exposure()
    fl = {lag: flows(dates, X, lag) for lag in (1, 2, 3)}
    q, _p = ie.load("QQQ")
    res, alld = run(q, fl[2])
    n_long = sum(1 for v in res.values() if v[0][2] > 0)
    print("==== QQQ %s to %s, %d days; signal days traded %d (%d long, %d short)"
          % (alld[0], alld[-1], len(alld), len(res), n_long, len(res) - n_long))
    name = "S28-1 vol-control lagged flow, 15:30 to close"
    line = b47.show_1x(name, res, alld)
    plain = b47.show_1x("  plain: every day in the sign of F", run(q, fl[2], "all")[0], alld)
    tots, ts = [], []
    for s in range(SEEDS):
        f = b64.qstats(run(q, fl[2], "random", random.Random("b76-%d" % s))[0], alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    ctl = {0.01: ({"total_pct": sum(tots) / SEEDS, "t": sum(ts) / SEEDS}, None, None)}
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: same days, random side", SEEDS,
                                                                        sum(tots) / SEEDS, sum(ts) / SEEDS))
    b47.show_1x("  info: lag 1", run(q, fl[1])[0], alld)
    b47.show_1x("  info: lag 3", run(q, fl[3])[0], alld)
    b47.show_1x("  info: same days, sign of today's 09:30-15:30 move", run(q, fl[2], "sameday")[0], alld)
    per = {d: ie.day_return(v, b47.COMM, 0.01) for d, v in res.items()}
    yrs = {}
    for d, r in per.items():
        yrs[d.year] = yrs.get(d.year, 0.0) + r
    print("  info: by year (sum, 1 c): " + " ".join("%d %+.1f%%" % (y, 100 * v) for y, v in sorted(yrs.items())))
    top5 = set(sorted(per, key=per.get, reverse=True)[:5])
    b47.show_1x("  info: without its 5 best days", {d: v for d, v in res.items() if d not in top5}, alld)
    s, _p = ie.load("SPY")
    sres, sdays = run(s, fl[2])
    sp = b47.show_1x("  SPY travel: same rule", sres, sdays)
    g6 = cs.g6(name, res)
    print("\n==== gates (G5 only for a D1 line)")
    b48.verdict(name, line, ctl, sp[0.01][0]["total_pct"] > 0, g6, plain=plain)


if __name__ == "__main__":
    main()
