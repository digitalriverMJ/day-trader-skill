#!/usr/bin/env python3
"""Paper lines: the market-on-close (MOC) exit for Card 2's paper trades.

Approved by Jose on 4 Dec 2026 ("yes build it for card 2"), after research batch 29: a MOC exit
filled at the official close did no worse than the 15:59 close Card 2 was tested on (+204.6% vs
+191.4%, t 4.03 vs 3.90, 2016-2026; most of the difference is the saved cent plus noise). Why:
the exit then matches the backtest's price, one YES can be given any time from 15:31 to 15:50,
and the position closes in the auction even if nobody is at the screen.

Rules (Card 2's own rule and card file are unchanged; this is only how its last exit is filled):
- Only cards listed in the config's paper.moc_exit_cards (Card 2: i2-noise-band-qqq). Not for
  lines with stop or target orders working (Mauricio v1, O1): a stop plus an MOC could both fill.
- The ticket is shown from 15:31 (after the 15:30 check's fill) until 15:50; Alpaca rejects CLS
  orders sent after 3:50 pm ET (Alpaca's orders page, read 4 Dec 2026). Early closes: 12:31 to
  12:50 (Judgment: the same ten minutes before a 13:00 close).
- It needs Jose's own YES, like every order. Without a YES by 15:50, the 15:54 flat-by check
  closes the position at market as before.
- While the Alpaca connector refuses orders, an approved MOC is a SIMULATED order: after the
  close it is filled at the official close (Alpaca's daily bar, available about 15 minutes after
  16:00), no slippage, and logged as "simulated, not a broker fill".

The paper record is trader/desk/paper_sim.json (kept out of git):
  {"note": ..., "trades": [{"date", "card", "side": "long"|"short", "shares",
                            "sim_entry": {"time", "price", ...}, "exit": {...} (once closed),
                            "exit_order": {...} (an approved MOC, until it is filled)}]}
"""

import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402

PAPER_SIM = os.path.join("trader", "desk", "paper_sim.json")
DEFAULT_PAPER = {"symbol": "QQQ", "moc_exit_cards": ["i2-noise-band-qqq"]}
FIRST, CUTOFF = "15:31", "15:50"
FIRST_EARLY, CUTOFF_EARLY = "12:31", "12:50"
SIM_SOURCE = "simulated, not a broker fill"


def paper_cfg(cfg):
    p = dict(DEFAULT_PAPER)
    p.update((cfg or {}).get("paper") or {})
    return p


def window(early):
    """(first, cutoff) New York HH:MM between which an MOC ticket may be shown and approved."""
    return (FIRST_EARLY, CUTOFF_EARLY) if early else (FIRST, CUTOFF)


def open_trades(doc, day, cards):
    """Today's paper trades of these cards that have no exit yet."""
    iso = day.isoformat()
    return [t for t in doc.get("trades", []) if t.get("date") == iso and t.get("card") in cards and not t.get("exit")]


def ticket(trade, symbol):
    """The Alpaca place_stock_order fields for a market-on-close exit of this trade."""
    side = "sell" if trade["side"] == "long" else "buy"
    return {"symbol": symbol, "side": side, "qty": str(int(trade["shares"])), "type": "market",
            "time_in_force": "cls"}


def moc_lines(doc, now, pcfg, early):
    """Plain lines for Jose at this moment: a ticket inside the window, a note otherwise."""
    day, hhmm = now.date(), now.strftime("%H:%M")
    first, cutoff = window(early)
    out = []
    for t in open_trades(doc, day, pcfg["moc_exit_cards"]):
        what = "%s %s %s QQQ" % (t["card"], t["side"].upper(), t["shares"])
        if t.get("exit_order"):
            out.append("%s: MOC exit already approved at %s; it fills at the official close (logged after 16:15)."
                       % (what, t["exit_order"].get("yes_at", "?")))
        elif hhmm < first:
            out.append("%s: open. The MOC exit ticket comes at the %s check." % (what, first))
        elif hhmm >= cutoff:
            out.append("%s: too late for MOC (Alpaca rejects CLS orders after %s); the flat-by check closes it "
                       "at market." % (what, cutoff))
        else:
            o = ticket(t, pcfg["symbol"])
            out.append("MOC EXIT TICKET (needs Jose's YES, by %s New York): %s %s %s at the close "
                       "(market-on-close, time_in_force cls). Closes %s in the 16:00 closing auction at the "
                       "official close. Without a YES by %s, the 15:54 check closes it at market as before."
                       % (cutoff, o["side"].upper(), o["qty"], o["symbol"], what, cutoff))
            out.append("  Alpaca place_stock_order: %s" % json.dumps(o, sort_keys=True))
    return out


def _is_yes(text):
    words = re.findall(r"[a-z']+", str(text or "").lower())
    return bool(words) and ("yes" in words or words[0] == "y")


def approve(doc, card, now, yes_text, pcfg, early):
    """Record Jose's YES to the MOC ticket on today's open paper trade of `card`. Returns the trade."""
    if card not in pcfg["moc_exit_cards"]:
        raise core.DeskError("%s has no MOC exit (only %s)" % (card, ", ".join(pcfg["moc_exit_cards"])))
    if not _is_yes(yes_text):
        raise core.DeskError("no YES in %r: nothing recorded" % (yes_text,))
    first, cutoff = window(early)
    hhmm = now.strftime("%H:%M")
    if not (first <= hhmm < cutoff):
        raise core.DeskError("an MOC can be approved from %s until %s New York, it is %s: nothing recorded"
                             % (first, cutoff, hhmm))
    trades = open_trades(doc, now.date(), [card])
    if not trades:
        raise core.DeskError("no open %s paper trade today: nothing to close" % card)
    if len(trades) > 1:
        raise core.DeskError("%d open %s paper trades today (it holds one position at a time): check %s first, "
                             "nothing recorded" % (len(trades), card, PAPER_SIM))
    t = trades[0]
    if t.get("exit_order"):
        raise core.DeskError("%s already has an approved MOC exit (at %s)" % (card, t["exit_order"].get("yes_at")))
    t["exit_order"] = {"type": "moc", "order": ticket(t, pcfg["symbol"]), "yes": str(yes_text), "yes_at": hhmm,
                       "sent": "simulated: the Alpaca connector refuses orders; filled at the official close"}
    return t


def pending(doc, day):
    return [t for t in doc.get("trades", []) if t.get("date") == day.isoformat() and t.get("exit_order")
            and not t.get("exit")]


def fill(doc, day, close_px, close_time="16:00"):
    """Fill every approved MOC of `day` at the official close. Returns the filled trades."""
    done = []
    for t in pending(doc, day):
        entry = float(t["sim_entry"]["price"])
        sign = 1 if t["side"] == "long" else -1
        t["exit"] = {"time": close_time, "price": round(close_px, 4),
                     "how": "market-on-close (time_in_force cls): the official close, no slippage",
                     "reason": "close (MOC)", "pnl_usd": round(sign * (close_px - entry) * int(t["shares"]), 2),
                     "source": SIM_SOURCE}
        done.append(t)
    return done


def read(path):
    doc = core.read_json(path, None)
    if doc is None:
        doc = {"note": "SIMULATED paper fills: the Alpaca connector refuses orders. Not broker fills.", "trades": []}
    return doc


def official_close(symbol, day, offline=None):
    """The official close from the daily bar, or None when it is not out yet."""
    if offline:
        rows = core.read_json(os.path.join(offline, symbol + "-index.json"))["daily"]
    else:
        import desk_data as data
        rows = data.alpaca_daily(symbol, day, day)
    r = rows.get(day.isoformat())
    return float(r["c"]) if r and r.get("c") else None


def is_after_close(now, early):
    return now.time() >= (datetime.time(13, 0) if early else datetime.time(16, 0))
