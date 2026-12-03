#!/usr/bin/env python3
"""Desk-level risk, on top of trader-risk (which checks one order at a time and
is not changed). It looks across the whole book:

  open positions    no more than max_open_positions at once
  open risk         the loss at the stops of everything open, plus the new order
  real losses       money actually lost today and this week (from the fills in
                    trader/state/broker.json), not just risk at the stop
  one per symbol    a second position in a stock already held is blocked
  paused cards      a flagged card (losses in a row) cannot be offered until cleared

and the kill switch: tickets to cancel every open order and close every
position. Tickets only. Nothing here places an order: each still needs Jose's
YES and Claude's Allow once card.

It also hands a chosen pick to the original pipeline: it writes trader/plan.json
in trader-exit's format, so trader-budget, trader-risk and trader-broker run
exactly as before.
"""

import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402

BROKER_STATE = os.path.join("trader", "state", "broker.json")
PORTFOLIO = os.path.join("trader", "portfolio.json")
KILL = os.path.join("trader", "desk", "kill.json")


def realized(state, days):
    """Realized P&L from filled buys and sells on the given dates, first in first out per symbol."""
    want = {d.isoformat() if hasattr(d, "isoformat") else d for d in days}
    lots, pnl = {}, 0.0
    fills = [r for r in (state or {}).get("orders", []) if r.get("status") == "filled"]
    fills.sort(key=lambda r: str(r.get("at", "")))
    for r in fills:
        day = str(r.get("date") or str(r.get("at", ""))[:10])
        sym, side = str(r.get("symbol", "")).upper(), str(r.get("side", "")).lower()
        try:
            qty, px = float(r.get("qty")), float(r.get("price"))
        except (TypeError, ValueError):
            continue
        q = lots.setdefault(sym, [])
        if side == "buy":
            q.append([qty, px])
        elif side == "sell":
            left = qty
            while left > 1e-9 and q:
                take = min(left, q[0][0])
                if day in want:
                    pnl += take * (px - q[0][1])
                q[0][0] -= take
                left -= take
                if q[0][0] <= 1e-9:
                    q.pop(0)
    return round(pnl, 2)


def week_of(day):
    start = day - datetime.timedelta(days=day.weekday())
    return [start + datetime.timedelta(days=k) for k in range(5)]


def open_positions(portfolio):
    out = {}
    for p in (portfolio or {}).get("positions", []):
        sym = str(p.get("ticker") or p.get("symbol") or "").upper()
        try:
            n = float(p.get("shares", p.get("qty", 0)) or 0)
        except (TypeError, ValueError):
            n = 0
        if sym and n > 0:
            out[sym] = out.get(sym, 0) + n
    return out


def open_risk(journal_rows, held):
    """Loss at the stop for open positions that came from desk picks (fills without a sell)."""
    picks = {r["id"]: r for r in journal_rows if r.get("kind") == "pick"}
    net = {}
    for r in journal_rows:
        if r.get("kind") != "fill":
            continue
        net[r["id"]] = net.get(r["id"], 0.0) + (r["qty"] if r["side"] == "buy" else -r["qty"])
    risk = 0.0
    for pid, q in net.items():
        p = picks.get(pid)
        if p and q > 1e-9 and p["symbol"] in held:
            fills = [r for r in journal_rows if r.get("kind") == "fill" and r["id"] == pid and r["side"] == "buy"]
            px = fills[-1]["price"] if fills else p["entry"]
            risk += q * max(px - p["stop"], 0)
    return round(risk, 2)


def check(orders, cfg, day, portfolio=None, state=None, journal_rows=None, streaks=None):
    """[(order, verdict, reasons)] for entries; exits always pass (getting out is never blocked)."""
    lim = cfg.get("desk_risk", {})
    held = open_positions(portfolio)
    risk_now = open_risk(journal_rows or [], held)
    real_day = realized(state, [day])
    real_week = realized(state, week_of(day))
    flagged = {k for k, v in (streaks or {}).items() if v.get("flagged")}
    out, add_pos, add_risk = [], 0, 0.0
    for o in orders:
        side = str(o.get("side", "")).lower()
        sym = str(o.get("symbol", "")).upper()
        reasons = []
        if side != "buy":
            out.append((o, "PASS", ["exit: getting out is never blocked"]))
            continue
        plan = o.get("plan") or {}
        loss = plan.get("max_loss")
        if loss is None:
            try:
                loss = float(o.get("qty")) * (float(plan["entry"]) - float(o.get("stop_loss_stop_price")))
            except (TypeError, ValueError, KeyError):
                loss = None
        mx = lim.get("max_open_positions")
        if mx is not None and len(held) + add_pos >= int(mx):
            reasons.append("open positions: %d open, your desk limit is %d" % (len(held) + add_pos, int(mx)))
        if lim.get("one_position_per_symbol", True) and sym in held:
            reasons.append("one per symbol: %s is already held" % sym)
        cap = lim.get("max_open_risk_usd")
        if cap is not None and loss is not None and risk_now + add_risk + loss > float(cap) + 0.005:
            reasons.append("open risk: $%.2f open + $%.2f new is over $%.2f"
                           % (risk_now + add_risk, loss, float(cap)))
        dl = lim.get("max_realized_loss_day_usd")
        if dl is not None and -real_day >= float(dl):
            reasons.append("daily stop: $%.2f lost today, your limit is $%.2f" % (-real_day, float(dl)))
        wl = lim.get("max_realized_loss_week_usd")
        if wl is not None and -real_week >= float(wl):
            reasons.append("weekly stop: $%.2f lost this week, your limit is $%.2f" % (-real_week, float(wl)))
        card = o.get("desk_card") or plan.get("desk_card")
        if card and card in flagged:
            reasons.append("card %s is flagged (losses in a row): Jose and Major clear it first" % card)
        if reasons:
            out.append((o, "BLOCK", reasons))
        else:
            add_pos += 1
            add_risk += loss or 0.0
            out.append((o, "PASS", ["open positions %d, open risk $%.2f, today $%+.2f, week $%+.2f"
                                    % (len(held) + add_pos, risk_now + add_risk, real_day, real_week)]))
    return out


def kill_tickets(portfolio, now=None):
    """The kill switch, as tickets for Alpaca's MCP tools. Placed only on Jose's YES."""
    held = open_positions(portfolio)
    t = [{"step": 1, "tool": "cancel_all_orders", "tool_input": {},
          "plain": "Cancel EVERY open order (brackets included) on the paper account."},
         {"step": 2, "tool": "close_all_positions", "tool_input": {"cancel_orders": True},
          "plain": "Close EVERY open position at market: %s." % (
              ", ".join("%g %s" % (n, s) for s, n in sorted(held.items())) or "none on record here, check the broker")}]
    doc = {"created_by": "trader-desk kill switch", "at": (now or core.now_ny()).strftime("%Y-%m-%d %H:%M"),
           "paper": True, "tickets": t,
           "note": "Nothing has been placed. Say YES to these exact steps, then Claude's Allow once card asks again. "
                   "Check the broker afterwards (get_all_positions) that you are flat."}
    return doc


def plan_from_pick(p, flat_by="15:55"):
    """A desk pick as trader/plan.json, in trader-exit's format, for trader-budget."""
    risk = round(p["entry"] - p["stop"], 2)
    target = p.get("target")
    if target is None:
        raise core.DeskError("this pick exits at the close and has no target; trader-budget needs one. "
                             "Use a card with a target, or set one by hand with trader-exit.")
    t = core.ny_of_ts(p["signal_ts"])
    return {"created_by": "trader-desk", "symbol": p["symbol"], "side": "buy", "date": p["date"],
            "setup": p["family"], "entry": p["entry"],
            "entry_time": t.strftime("%I:%M %p").lstrip("0"), "interval": "5m",
            "stop": p["stop"], "stop_rule": "desk:" + p["card"], "stop_label": "card %s" % p["card"],
            "target": target, "target_r": round((target - p["entry"]) / risk, 2) if risk else None,
            "target_label": "card %s" % p["card"], "risk_per_share": risk,
            "reward_risk": round((target - p["entry"]) / risk, 2) if risk else None,
            "flat_by": p.get("time_exit") or flat_by, "desk_card": p["card"], "desk_pick": p["id"],
            "why": p.get("why", "")}
