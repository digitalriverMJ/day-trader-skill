#!/usr/bin/env python3
"""Backtest: replay every runnable card on every past day in the cache, exactly as
the live engine would have seen it, score the picks with costs, and report.

Why one pass per day is honest: each family returns the FIRST bar that met its
rule and decides that bar using only the bars up to it (VWAP and the range are
running values). So asking at the close gives the same picks as asking every 5
minutes through the day. A test checks that.

Results go to their own journal (trader/desk/backtest/<name>.jsonl), never mixed
with the live one, with source "backtest". Use --split to hold back the later
days: tune on the in-sample days, judge only on the out-of-sample ones.

Gaps it does not close: stocks that were delisted are missing unless you add
them to the universe yourself (survivorship bias), bars hide what happened
inside them (we assume the stop on a bar that touched both), and fills are at
the signal bar's close plus slippage, not a real order book.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402
import desk_journal as journal  # noqa: E402
import desk_strategies as strat  # noqa: E402


def run(cards, symbols, index_symbol, bars_for, days, cfg, out_path, lookback=20, progress=None):
    """bars_for(symbol, day) -> regular bars of that day. Returns (picks, outcomes)."""
    costs = cfg.get("costs", {})
    risk_usd = cfg.get("risk_usd_per_trade")
    per_card = int(cfg.get("picks_per_card", 3))
    hist = {s: {} for s in symbols}
    idx_hist = {}
    all_picks, all_out = [], []
    for n, day in enumerate(days):
        today = {s: bars_for(s, day) for s in symbols}
        idx = bars_for(index_symbol, day)
        if not idx and not any(today.values()):
            continue
        close_ts = core.ts_at(day, core.CLOSE)
        ctxs = [strat.Ctx(s, day, today[s], close_ts, hist[s], idx) for s in symbols if today[s]]
        prev_idx = sorted(idx_hist)[-1] if idx_hist else None
        pc = idx_hist[prev_idx][-1]["c"] if prev_idx and idx_hist[prev_idx] else None
        sec = core.interval_of(idx) if len(idx) > 1 else 300
        picks = strat.run_cards(cards, ctxs, per_card, lambda ts: strat.regime(idx, day, ts, pc, sec))
        logged = journal.log_picks(picks, day, out_path, source="backtest")
        outs = journal.score_day(day, today, costs, out_path, risk_usd)
        all_picks.extend(logged)
        all_out.extend(outs)
        for s in symbols:
            if today[s]:
                hist[s][day] = today[s]
                for old in sorted(hist[s])[:-lookback]:
                    del hist[s][old]
        if idx:
            idx_hist[day] = idx
            for old in sorted(idx_hist)[:-lookback]:
                del idx_hist[old]
        if progress:
            progress(n + 1, len(days), day, len(logged))
    return all_picks, all_out
