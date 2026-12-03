#!/usr/bin/env python3
"""Score a pick against the bars that came AFTER it: did the stop or the target
come first, or was it still open at the time exit? With costs, in R.

Rules, the same for the end-of-day robot and the backtest:
- the entry is the close of the signal bar (live fills will differ: placed
  trades record their real fill, and the difference is the slippage)
- a bar that opens through the stop exits at its open (a gap), likewise a
  bar that opens through the target
- a bar that touches both the stop and the target counts as the STOP (we
  cannot see which came first inside a bar, so assume the worse)
- at the time exit (flat_by, 15:55 by default) whatever is open exits at the
  close of the last bar that ends by then
- costs: slippage in cents a share on the way in and out, plus commission
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402


def simulate(pick, day_bars, costs=None, risk_usd=None):
    costs = costs or {}
    slip = float(costs.get("slippage_cents", 1)) / 100.0
    comm = float(costs.get("commission_per_share", 0.0))
    entry, stop, target = float(pick["entry"]), float(pick["stop"]), pick.get("target")
    target = float(target) if target is not None else None
    risk = entry - stop
    out = {"result": "no_data", "exit": None, "exit_time": None, "r": None, "r_gross": None,
           "mfe_r": None, "mae_r": None, "win": None}
    if risk <= 0:
        out["result"] = "bad_plan"
        return out
    if not day_bars:
        return out
    day = core.ny_of_ts(pick["signal_ts"]).date()
    sec = core.interval_of(day_bars) if len(day_bars) > 1 else 300
    t_exit = core.ts_at(day, pick.get("time_exit") or "15:55")
    after = [b for b in core.regular(day_bars, day) if b["t"] >= pick["signal_ts"] and b["t"] + sec <= t_exit]
    if not after:
        out["result"] = "no_data"
        return out
    hi, lo = entry, entry
    exit_px, why, when = None, None, None
    for b in after:
        if b["o"] <= stop:
            exit_px, why, when = b["o"], "stop", b["t"]
            lo = min(lo, b["o"])
            break
        if target is not None and b["o"] >= target:
            exit_px, why, when = b["o"], "target", b["t"]
            hi = max(hi, b["o"])
            break
        hit_stop = b["l"] <= stop
        hit_tgt = target is not None and b["h"] >= target
        if hit_stop:
            lo = min(lo, stop)
            hi = max(hi, min(b["h"], target) if target is not None else b["h"])
            exit_px, why, when = stop, "stop", b["t"] + sec
            break
        hi, lo = max(hi, b["h"]), min(lo, b["l"])
        if hit_tgt:
            exit_px, why, when = target, "target", b["t"] + sec
            break
    if exit_px is None:
        last = after[-1]
        exit_px, why, when = last["c"], "time", last["t"] + sec
    gross = (exit_px - entry) / risk
    net = (exit_px - entry - 2 * slip - 2 * comm) / risk
    out.update({"result": why, "exit": round(exit_px, 2), "exit_time": core.hm(when),
                "r_gross": round(gross, 3), "r": round(net, 3),
                "mfe_r": round((hi - entry) / risk, 3), "mae_r": round((lo - entry) / risk, 3),
                "win": net > 0})
    if risk_usd:
        out["pnl_usd_at_risk"] = round(net * float(risk_usd), 2)
    return out
