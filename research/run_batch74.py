"""Strategy batch 74: the traderdrysdale VWAP setups on the big Nasdaq stocks, LONG ONLY (asked by Jose on
8 Dec 2026, evening: "try his strategies on individual stocks like Apple, Tesla, the 100 big companies").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

The rules exactly as on QQQ, no new tuning (every setting was fixed by the QQQ batches on 2016-2022):
  B   S21-1b (batch 72): first test of VWAP on a trend day, band VWAP +/- 2 sd, three 5-minute closes beyond
      the band, a green close above VWAP in the touch bar or the next two, stop 1 cent below that bar, target
      the day's high so far or at least 1R, out at 15:55 (run_batch72.day_trades, k = 2).
  R   S21-1b RIDE (batch 72b): the same with band 1 sd and no target (run_batch72b.day_trade, k = 1).
  P   S21-1c (batch 72c): first pullback to the 1 sd band, no target (run_batch72c.day_trade, RIDE).
Stock rule: long only. The rules run as on QQQ and a short signal means no trade that day (first test only,
so a short signal ends the day for that stock).
Sample A (main): each morning the 100 most-traded Nasdaq stocks (14-day dollar volume known that morning,
  price above $5: ROOT/top100_by_day.json, no hindsight; GOOG dropped when GOOGL is listed). 5-minute
  split-adjusted bars (ROOT/s5), Nov 2021 to Dec 2026; a stock-day is used only if it is on that morning's
  list, has at least 70 bars and starts at 09:30. Early-close days skipped. On 5-minute bars the entry is the
  next 5-minute bar's open (the same price as the next 1-minute open), stops and targets are judged on
  5-minute highs and lows (stop first when both are in one bar), out at the 15:55 bar's open.
Sample B (travel): the ten biggest Nasdaq-100 stocks at the start of 2016 (AAPL, GOOGL, MSFT, AMZN, META,
  INTC, CMCSA, CSCO, GILD, AMGN; no hindsight, as in batch 25), 1-minute bars 2016-2026, executed exactly as
  on QQQ.
Each day's result = the day's trades split evenly (1x the account in total). Costs $0.0035 a share (35 cent
minimum) + 1 cent each side (also 2 cents).
Control (G3, Sample A): for every trade, a random entry on the same day at or after its signal (to 15:30), same
stop and target distances in %; 20 seeds, mean. Information: AAPL and TSLA alone, Sample A days.
Gates for each line: G1 t >= 3 (Sample A, 1 cent); G2 2023+ positive with t >= 2; G3 beats the control and
positive at 2 cents; G4 Sample B positive at 1 cent; G6 positive at 2x commission + 2 cents. D1 / D2 / D3.
Judgment notes written now: a most-traded list leans toward stocks that were moving, and 2021-2026 was a
strong time for the biggest names, so a long-only line can look good from drift alone; the random control
is there to catch that. Prior (Judgment): low; all five QQQ versions failed.
"""
import bisect
import datetime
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
import run_batch65 as b65  # noqa: E402
import run_batch72 as b72  # noqa: E402
import run_batch72b as b72b  # noqa: E402
import run_batch72c as b72c  # noqa: E402

SEEDS = 20
LINES = (("B", "S21-1b first VWAP test, 2 sd, target", lambda d, bars: (b72.day_trades(d, bars, 2, False) or [None])[0]),
         ("R", "S21-1b RIDE, 1 sd, no target", lambda d, bars: b72b.day_trade(d, bars, 1, False, True)),
         ("P", "S21-1c pullback to the 1 sd band, ride", lambda d, bars: b72c.day_trade(d, bars, True)))
INFO = ("AAPL", "TSLA")


def members():
    top = json.load(open(os.path.join(b25.ROOT, "top100_by_day.json")))
    out = {}
    for ds, names in top.items():
        out[datetime.date.fromisoformat(ds)] = set(s for s in names if not (s == "GOOG" and "GOOGL" in names))
    return out


def collect_a():
    _cal, cal_prev = b25.calendar()
    mem = members()
    names = sorted(set().union(*mem.values()))
    trades = {tag: {} for tag, _n, _f in LINES}
    alld, missing = set(), []
    for sym in names:
        days, _prev = b25.load_s5(sym, cal_prev)
        if not days:
            missing.append(sym)
            continue
        for d, bars in days:
            if d in cm.EARLY or sym not in mem.get(d, ()) or len(bars) < 70:
                continue
            alld.add(d)
            for tag, _n, f in LINES:
                a = f(d, bars)
                if a and a["side"] > 0:
                    trades[tag].setdefault(d, []).append((sym, bars, a))
    return trades, sorted(alld), len(names), missing


def collect_b():
    trades = {tag: {} for tag, _n, _f in LINES}
    alld = set()
    for sym in b25.BIG10:
        days, _prev = ie.load(sym)
        for d, bars in days:
            if d in cm.EARLY or len(bars) < 300:
                continue
            alld.add(d)
            for tag, _n, f in LINES:
                a = f(d, bars)
                if a and a["side"] > 0:
                    trades[tag].setdefault(d, []).append((sym, bars, a))
    return trades, sorted(alld)


def to_res(tr, only=None):
    res = {}
    for d, lst in tr.items():
        lst = [x for x in lst if only is None or x[0] == only]
        if lst:
            w = 1.0 / len(lst)
            res[d] = [(a["px"], a["x"], w) for _s, _b, a in lst]
    return res


def control(tr, alld):
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b74-%d" % s)
        res = {}
        for d, lst in tr.items():
            out = []
            for _sym, bars, a in lst:
                ts1 = [x[0] for x in bars]
                ek = b65.exit_index(bars, d, 1)
                z = min(bisect.bisect_right(ts1, cm.ts_at(d, "15:30")), ek)
                st = bisect.bisect_left(ts1, a["t"])
                if st >= z:
                    continue
                kk = rng.randrange(st, z)
                px = bars[kk][1]
                sd, td = abs(a["stop"] / a["px"] - 1), abs(a["tgt"] / a["px"] - 1)
                out.append((px, b72.manage(bars, kk, 1, px, px * (1 - sd), px * (1 + td), ek)[0]))
            if out:
                res[d] = [(e, x, 1.0 / len(out)) for e, x in out]
        f = b64.qstats(res, alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random entries at/after the signal", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def main():
    ta, alla, nn, missing = collect_a()
    tb, allb = collect_b()
    print("==== Sample A: no-hindsight top-100 list, %d names (%d without data), %s to %s, %d days"
          % (nn, len(missing), alla[0], alla[-1], len(alla)))
    print("==== Sample B: the ten biggest of 2016, 1-minute, %s to %s, %d days" % (allb[0], allb[-1], len(allb)))
    for tag, name, _f in LINES:
        tr = ta[tag]
        res = to_res(tr)
        hits = [a for lst in tr.values() for _s, _b, a in lst]
        print("\n==== %s %s, long only" % (tag, name))
        line = b47.show_1x("A " + name, res, alla)
        ctl = control(tr, alla)
        if hits:
            print("  exits: target %.0f%% | stop %.0f%% | 15:55 %.0f%% | stocks traded %d | avg trades a day %.1f"
                  % tuple([sum(1 for a in hits if a["how"] == h) / len(hits) * 100 for h in ("target", "stop", "time")]
                          + [len({s for lst in tr.values() for s, _b, _a in lst}), len(hits) / len(alla)]))
        for sym in INFO:
            b47.show_1x("  info: %s alone (Sample A days)" % sym, to_res(tr, sym), alla)
        sb = b47.show_1x("  B travel: ten biggest of 2016, 1-minute", to_res(tb[tag]), allb)
        g6 = cs.g6(tag, res)
        b48.verdict("%s %s" % (tag, name), line, ctl, sb[0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
