"""Strategy batch 77: S29-2 10-minute overreaction followed for 10 minutes, stocks LONG ONLY (scout run 25,
slot 1 fourth lap; the helper's second choice, because its first pick S29-1 needs a sourced peer map we lack).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, search snippets): Lis, Slepaczuk and Sakowski, "Overreaction as an indicator for momentum in
algorithmic trading: A Case of AAPL stocks", arXiv 2602.18912 (Feb 2026): overreactions are extreme returns
relative to contemporaneous volatility; "classical behavioral momentum effects dominate at intermediate
frequencies, particularly around 10 minutes". Thresholds, the benchmark rule text, years and net results: not
found. Batch 20 tested the opposite side (1-minute shock reversal).

Rule (Judgment, every number fixed now):
10-minute bars from 09:30 (built from the execution bars). For each stock, sd = the standard deviation of its
  10-minute bar returns (close / open - 1) over the previous 20 sessions, each day's first bar (09:30-09:40)
  left out; at least 20 earlier sessions needed.
Signal: a completed 10-minute bar ending from 09:50 to 15:30 with return >= +0.30% and return / sd >= 3.0.
  The first signal of the day only (one trade per stock per day).
Trade: buy at the open of the next bar (the minute the signal bar ends), sell at the close of that next
  10-minute bar. Stop 1 cent below the signal bar's low: stop first in a shared bar; a bar opening below the
  stop exits at its open.
Skipped days: the stock's earnings reaction session (SEC 8-K Item 2.02: filed after 16:00 -> the next session;
  before 09:30 -> that session) and FOMC days; early-close days.
Sample A (main): the no-hindsight top-100 list, 5-minute bars Nov 2021 to Dec 2026 (a stock-session counts
  only if the stock is on that morning's list; 10-minute bars from pairs of 5-minute bars; stops judged on
  5-minute highs and lows). Sample B (travel): the ten biggest Nasdaq-100 stocks at the start of 2016,
  1-minute bars 2016-2026. Each day's result = the day's trades split evenly (1x in total). Costs $0.0035 a
  share (35 cent minimum) + 1 cent each side (also 2 cents).
Control (G3): for every trade, a random later 10-minute bar of the same stock and day (at or after the signal
  bar, ending by 15:30) used as the signal bar instead, same stop distance in %; 20 seeds, mean.
Gates: G1 t >= 3 (Sample A, 1 cent); G2 2023+ positive with t >= 2; G3 beats the control and positive at
  2 cents; G4 Sample B positive at 1 cent; G6 positive at 2x commission + 2 cents. D1 / D2 / D3.
Prior (Judgment): low; a 10-minute hold leaves little room for costs, and batch 20's shock tests were tiny.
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
import run_batch25 as b25  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch75 as b75  # noqa: E402

ROOT = ie.ROOT
SEEDS = 20
K_FIRST, K_LAST = 1, 35          # signal bars ending 09:50 .. 15:30


def tens(d, bars):
    t0 = cm.ts_at(d, "09:30")
    g = {}
    for i, b in enumerate(bars):
        k = (b[0] - t0) // 600
        if k < 0 or k > 38:
            continue
        if k not in g:
            g[k] = [b[1], b[2], b[3], b[4], i, i]
        else:
            x = g[k]; x[1] = max(x[1], b[2]); x[2] = min(x[2], b[3]); x[3] = b[4]; x[5] = i
    return g


def hold(bars, g, k, stop):
    """Enter at the open of bar k+1, exit at its close; returns (entry, exit) or None."""
    if k + 1 not in g:
        return None
    _o, _h, _l, _c, i0, i1 = g[k + 1]
    e = bars[i0][1]
    if e <= stop:
        return None
    for j in range(i0, i1 + 1):
        if j > i0 and bars[j][1] <= stop:
            return e, bars[j][1]
        if bars[j][3] <= stop:
            return e, stop
    return e, bars[i1][4]


def stock_trades(sym, days, skip, members):
    out, hist = [], []
    for d, bars in days:
        g = tens(d, bars)
        rets = [g[k][3] / g[k][0] - 1 for k in sorted(g) if k >= 1 and g[k][0] > 0]
        ok = (d not in cm.EARLY and d not in skip and len(hist) >= 20
              and (members is None or sym in members.get(d, ())))
        if ok:
            pool = [r for day in hist[-20:] for r in day]
            m = sum(pool) / len(pool)
            sd = (sum((r - m) ** 2 for r in pool) / (len(pool) - 1)) ** 0.5
            for k in range(K_FIRST, K_LAST + 1):
                if k not in g or sd <= 0:
                    continue
                o, _h, lo, c = g[k][:4]
                r = c / o - 1
                if r >= 0.003 and r / sd >= 3.0:
                    stop = lo - 0.01
                    t = hold(bars, g, k, stop)
                    if t:
                        out.append({"d": d, "bars": bars, "g": g, "k": k, "e": t[0], "x": t[1],
                                    "sd": stop / t[0] - 1})
                    break
        if d not in cm.EARLY:
            hist.append(rets)
    return out


def skip_days(raw, cal, idx):
    return set(cal[j] for j in b75.event_sessions(raw, cal, idx))


def res_of(trades):
    by = {}
    for a in trades:
        by.setdefault(a["d"], []).append((a["e"], a["x"]))
    return {d: [(e, x, 1.0 / len(v)) for e, x in v] for d, v in by.items()}


def control(trades, alld):
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b77-%d" % s)
        out = []
        for a in trades:
            ks = [k for k in range(a["k"], K_LAST + 1) if k in a["g"] and k + 1 in a["g"]]
            if not ks:
                continue
            k = rng.choice(ks)
            g, bars = a["g"], a["bars"]
            e0 = bars[g[k + 1][4]][1]
            t = hold(bars, g, k, e0 * (1 + a["sd"]))
            if t:
                out.append({"d": a["d"], "e": t[0], "x": t[1]})
        f = b64.qstats(res_of(out), alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random later 10-minute bar", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def main():
    cal, idx, _adj = b75.calendar()
    _c, cal_prev = b25.calendar()
    fomc = set(b75.D(x) for x in json.load(open(os.path.join(ROOT, "fomc.json"))))
    top = json.load(open(os.path.join(ROOT, "top100_by_day.json")))
    mem = {b75.D(k): set(s for s in v if not (s == "GOOG" and "GOOGL" in v)) for k, v in top.items()}
    raw_a = json.load(open(os.path.join(ROOT, "sec", "earnings.json")))
    raw_b = json.load(open(os.path.join(ROOT, "sec", "earnings_ndx.json")))
    ta, da = [], set()
    for sym in sorted(set().union(*mem.values())):
        days, _p = b25.load_s5(sym, cal_prev)
        if not days:
            continue
        da |= set(d for d, _b in days if sym in mem.get(d, ()) and d not in cm.EARLY)
        ta += stock_trades(sym, days, fomc | skip_days(raw_a.get(sym, []), cal, idx), mem)
    tb, db_ = [], set()
    for sym in b25.BIG10:
        days, _p = ie.load(sym)
        db_ |= set(d for d, _b in days if d not in cm.EARLY)
        tb += stock_trades(sym, days, fomc | skip_days(raw_b.get(sym, []), cal, idx), None)
    alla, allb = sorted(da), sorted(db_)
    name = "S29-2 10-minute overreaction, long 10 minutes"
    print("==== Sample A (top-100, 5-minute) %s to %s: %d trades on %d of %d days"
          % (alla[0], alla[-1], len(ta), len(set(a["d"] for a in ta)), len(alla)))
    res = res_of(ta)
    line = b47.show_1x("A " + name, res, alla)
    ctl = control(ta, alla)
    stops = sum(1 for a in ta if a["x"] <= a["e"] * (1 + a["sd"]) + 1e-9)
    print("  exits at the stop: %.0f%%" % (100.0 * stops / max(1, len(ta))))
    print("\n==== Sample B (ten biggest of 2016, 1-minute) %s to %s: %d trades" % (allb[0], allb[-1], len(tb)))
    sb = b47.show_1x("  B travel: same rule", res_of(tb), allb)
    g6 = cs.g6("S29-2", res)
    print("\n==== gates (G5 only for a D1 line)")
    b48.verdict(name, line, ctl, sb[0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
