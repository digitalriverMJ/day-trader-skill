#!/usr/bin/env python3
"""Trade book: one linked row per trade per window, with the context at entry and the outcome.

Jose, Fri 18 Dec 2026 ~14:45 ET, after a post about Databricks' Unity Ontology: "Will it help us trading? Will it
help the brain? If it's a yes, then yes, start building now." The desk's answer: yes for the brain (one set of words,
trader-desk/GLOSSARY.md, and every trade linked to why it happened), only indirectly for trading. It creates no edge.

Information only. It places no orders and changes no card, gate, runner, rule or schedule in any window. It reads the
windows' logs, read-only Alpaca GETs (account, orders) and 1-minute IEX bars, and writes only
trader/desk/learn/trade_book.jsonl (outside git). The words in the rows are defined once in trader-desk/GLOSSARY.md.

Sources (whatever exists; a window or day with no source gets no rows, only a coverage line):
  W1  trader/desk/trail_log.jsonl (the keeper's add / closed / take / flip events, synced from W1) plus
      trader/desk/jb1.jsonl (JB-1 signal prices). A line still open in the log on a past day: its Alpaca stop leg is
      looked up (GET /v2/orders/{id}); filled = the stop, else exit "unknown". A day the log does not cover: W1's
      Alpaca orders (GET /v2/orders, nested, read only), used ONLY after GET /v2/account returns PA3Z6NPEH. Entries are
      the OTO orders; an exit is the stop leg's fill or the plain market order of the same size sent right after
      that entry's leg was cancelled. The line is "unknown" there (the orders do not name the card).
  W2  the private repo day-trader-desk-files trader/windows/W2/shadow_acct/ledger_history.jsonl (and a local
      trader/desk/shadow_acct ledger if a live one is ever here); W2's trade_table.jsonl if no ledger for the day.
  W3  trader/windows/W3/trade_table.jsonl in the private repo (closed trades only), or a local original_acct ledger.
  W6  a live ledger in trader/desk/ema_acct/ or trader/windows/W6/ (none exists yet: replays are never used).
  W4  a live ledger in trader/desk/learner_acct/ (the learning loop copies it from W4's notebook branch).
  W5 does not trade yet.

Each row (prices in $; R = $ / risk at entry):
  id date-window-line-n, date, window, account, line, line_name, card_id, card_version, symbol, side
  entry_t, entry_px, signal_px, qty, stop_px (stop at entry), risk_usd = qty x |fill - stop| (from the FILL),
  take_usd and take_px (the take in force at entry, None if none)
  exit_t, exit_px, exit_reason (take / stop / keeper / flip / signal / 15:54 / manual / open / unknown), exit_why
  usd (closed: fill to fill; open: None, with open_usd marked at the last 1-minute close), R, source
  context (QQQ, computed only from 1-minute bars CLOSED before the entry minute): min_since_open, vs_open_pct,
    vs_vwap_pct, er60 (calm gauge over the last 60 minutes), inside_m (an M whose second top is in and whose neck has
    not broken, busted or expired: trader-desk/m_journal.py find_ms on those bars), near_high / near_low (fill within
    0.10% of the day's high / low so far, or beyond it), label_eod (TREND / CHOP / MIXED from
    trader/research/day_labels.csv: END OF DAY, hindsight, used only to split results, never to filter)
  outcome: mfe_usd, mae_usd, mfe_R, mae_R from the traded symbol's 1-minute bars strictly between the entry minute
    and the exit minute plus the fill and exit prices (can be understated, never overstated)
  gate: W1's decision on the same signal where known (trader/desk/free_shadow.jsonl: TOOK / BLOCKED with the rule /
    LIVE BUSY / NOT SEEN), for W1 and W2 rows

Usage:
  python3 trader-desk/trade_book.py build [--date YYYY-MM-DD] [--no-save]   replaces that date's rows
  python3 trader-desk/trade_book.py ask [--date YYYY-MM-DD]                 canned questions, tables
  python3 trader-desk/trade_book.py coverage                                windows x days in the book
"""
import argparse
import collections
import csv
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import m_journal as mj  # noqa: E402

ROOT = os.path.dirname(HERE)
DESK = os.path.join(ROOT, "trader", "desk")
LEARN = os.path.join(DESK, "learn")
BOOK = os.path.join(LEARN, "trade_book.jsonl")
LABELS = os.path.join(ROOT, "trader", "research", "day_labels.csv")
FREE_SHADOW = os.path.join(DESK, "free_shadow.jsonl")
PRIVATE = os.path.join(os.path.dirname(ROOT), "day-trader-desk-files", "trader")
NY = ZoneInfo("America/New_York")
PAPER = "https://paper-api.alpaca.markets/v2"
HDR = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}
W1_ACCOUNT = "PA3Z6NPEH"
NEAR = 0.001          # near the day's high / low: within 0.10%
ER_LEN = 60           # calm gauge window, minutes
FIRST_DAY = dt.date(2026, 12, 14)   # the keeper log starts here

WINDOWS = collections.OrderedDict([
    ("W1", ("QQQ TREND WATCHER (PA3Z6NPEH)", "PA3Z6NPEH")),
    ("W2", ("QQQ TREND NO Watcher", "PA3U28DVH")),
    ("W3", ("QQQ ORIGINAL", "PA3I64VLC")),
    ("W4", ("AI_trading", "PA31UCWGG")),
    ("W5", ("Mayor Strategies", "PA38KEE0K")),
    ("W6", ("EMAS", "PA3WILC1Z")),
])
NOT_TRADING = {"W5": "keys missing, no orders"}
STARTED = {"W1": "2026-12-07", "W2": "2026-12-16", "W3": "2026-12-17", "W4": "2026-12-28", "W6": "2026-12-17"}   # first paper day

# card id -> (line code, line name). Codes follow research/free_shadow.py so rows link to its records.
LINES = {
    "v-qqq-jb1-bb": ("jb1", "JB-1"), "v-qqq-jb1x-bb": ("jb1x", "JB-1x"), "v-qqq-jb2-bb": ("jb2", "JB-2"),
    "v-qqq-card2-tp250": ("c2", "Card 2"), "i2-noise-band-qqq": ("c2", "Card 2"),
    "v-qqq-control-tp250": ("ctl", "Control"), "i2c-noise-band-qqq-control": ("ctl", "Control"),
    "v-qqq-mauricio-v1": ("v1", "Mauricio v1"), "v-qqq-o1": ("o1", "O1"),
    "v-qqq-card2-mp": ("c2mp", "Card 2 MP QQQ"), "v-qqq-o1-mp": ("o1mp", "O1 MP QQQ"),
    "v-tqqq-card2-mp": ("tc2mp", "Card 2 MP TQQQ"), "v-tqqq-o1-mp": ("to1mp", "O1 MP TQQQ"),
    "card46": ("c46", "Card 46"), "i46-narrow-range-orb-qqq": ("c46", "Card 46"),
    "card46c": ("c46c", "Card 46C"), "i46c-narrow-range-orb-qqq-reentry": ("c46c", "Card 46C"),
    "v-qqq-vc-lag1": ("lag1", "Lag-1"), "v-qqq-watcher-turn": ("wturn", "Watcher turn"),
}
# The take per line in force at the entry, by window (MAJOR_RULE.md 5a; original-cards-v4). None = no take.
TAKES = {
    "W1": [("2026-12-14T21:00", 400.0), ("2026-12-15T12:30", 200.0), ("2026-12-15T12:58", 400.0),
           ("2026-12-16T11:42", 100.0)],
    "W3": [("2026-12-17T14:48", 100.0)],
}


def ny(iso):
    return dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(NY)


def minute(iso):
    t = ny(iso)
    return t.hour * 60 + t.minute


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def line_of(card):
    if card in LINES:
        return LINES[card]
    s = "".join(ch if ch.isalnum() else "-" for ch in str(card or "unknown").lower()).strip("-")
    return s or "unknown", str(card or "unknown")


def take_in_force(window, entry_iso):
    usd = None
    t = ny(entry_iso).strftime("%Y-%m-%dT%H:%M")
    for since, v in TAKES.get(window, []):
        if t >= since:
            usd = v
    return usd


def card_version(window, card, entry_iso):
    """'<card id>@<rule set>': the card file or rule set that governed the trade."""
    t = ny(entry_iso).strftime("%Y-%m-%dT%H:%M")
    if window == "W1":
        if card == "v-qqq-jb1-bb" and t >= "2026-12-16T14:47":
            return card + "@jb1-v8-flip"
        if card == "v-qqq-jb1-bb" and t >= "2026-12-16":
            return card + "@jb1-v7-g4"
        return "%s@w1-desk-rules" % (card or "unknown")
    if window == "W2":
        return "%s@free-shadow-live-v1" % card
    if window == "W3":
        return "%s@original-cards-%s" % (card, "v4" if t >= "2026-12-17T14:48" else "v3")
    if window == "W4":
        return "%s@learner-v1" % card
    if window == "W6":
        return "%s@ema-cards-v3" % card
    return str(card)


def reason_of(why, side=None, entry=None, ex=None, armed=False):
    w = str(why or "").lower()
    if "jose" in w or "manual" in w:
        return "manual"
    if "take" in w or "bank" in w or "target" in w:
        return "take"
    if "flip" in w:
        return "flip"
    if "signal" in w:
        return "signal"
    if w.strip() in ("close", "flat") or "15:54" in w or "15:59" in w or "flat" in w or "close by" in w:
        return "15:54"
    if "stop" in w or "trail" in w or "lock" in w or "keeper" in w:
        if armed or (entry and ex and side and (ex - entry) * side > 0):
            return "keeper"
        return "stop"
    return "unknown"


def trade(window, account, card, symbol, side, qty, entry_t, entry_px, stop_px, source, signal_px=None,
          take_px=None, exit_t=None, exit_px=None, exit_reason=None, exit_why=None, logged_usd=None, line=None,
          line_name=None):
    code, name = line_of(card) if card else ("unknown", "unknown")
    take_usd = take_in_force(window, entry_t)
    if take_px is not None and qty:
        take_usd = round(abs(take_px - entry_px) * qty, 2)
    elif take_usd is not None and qty:
        take_px = round(entry_px + side * take_usd / qty, 4)
    return {"window": window, "account": account, "line": line or code, "line_name": line_name or name,
            "card_id": card or "unknown", "card_version": card_version(window, card or "unknown", entry_t),
            "symbol": symbol, "side": "long" if side == 1 else "short", "_side": side, "qty": int(qty),
            "entry_t": ny(entry_t).isoformat(), "entry_px": round(entry_px, 4),
            "signal_px": round(signal_px, 4) if signal_px else None, "stop_px": stop_px,
            "risk_usd": round(qty * abs(entry_px - stop_px), 2) if stop_px else None,
            "take_usd": take_usd, "take_px": take_px,
            "exit_t": ny(exit_t).isoformat() if exit_t else None, "exit_px": round(exit_px, 4) if exit_px else None,
            "exit_reason": exit_reason, "exit_why": exit_why, "logged_usd": logged_usd, "source": source}


# ---------------------------------------------------------------- Alpaca, read only

_ACCOUNT = {}


def alpaca_get(path, q=None):
    url = PAPER + path + ("?" + urllib.parse.urlencode(q) if q else "")
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def w1_account_ok():
    """True only when the proxy's paper account is W1's PA3Z6NPEH (any other account is never used)."""
    if "ok" not in _ACCOUNT:
        try:
            num = alpaca_get("/account").get("account_number")
        except Exception as e:  # no network or no key: no W1 Alpaca rows
            num = "error: %s" % e
        _ACCOUNT["num"] = num
        _ACCOUNT["ok"] = num == W1_ACCOUNT
    return _ACCOUNT["ok"]


def stop_leg_fill(order_id):
    if not order_id or not w1_account_ok():
        return None
    try:
        o = alpaca_get("/orders/%s" % order_id)
    except Exception:
        return None
    if o.get("status") == "filled" and f(o.get("filled_avg_price")):
        return o["filled_at"], float(o["filled_avg_price"])
    return None


# ---------------------------------------------------------------- W1

def read_jsonl(path):
    out = []
    if os.path.exists(path):
        with open(path) as fh:
            for line in fh:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def w1_from_logs(day, today):
    """Pair the keeper log's add events with their real exits. Lines closed with exit 0.0 ("closed elsewhere")
    wait for the next event with a real price. Simulated lines are left out."""
    ev = [e for e in read_jsonl(os.path.join(DESK, "trail_log.jsonl"))
          if str(e.get("opened") or e.get("t", "")).startswith(day.isoformat())
          or str(e.get("t", "")).startswith(day.isoformat())]
    if not any(e.get("event") == "add" for e in ev):
        return None
    sig = {e.get("order_id"): f(e.get("ref")) for e in read_jsonl(os.path.join(DESK, "jb1.jsonl"))
           if e.get("event") == "entry"}
    opened, armed, pending, out = {}, set(), {}, []

    def close(card, ex_t, ex_px, why):
        a = opened.pop(card, None)
        if a is None or a.get("sim"):
            return
        side = int(a["side"])
        r = reason_of(why, side, float(a["entry"]), ex_px, card in armed)
        armed.discard(card)
        out.append(trade("W1", W1_ACCOUNT, card, a.get("symbol", "QQQ"), side, int(a["qty"]), a.get("opened") or a["t"],
                         float(a["entry"]), f(a.get("stop")), "trail_log.jsonl", signal_px=sig.get(a.get("parent_id")),
                         exit_t=ex_t, exit_px=ex_px, exit_reason=r, exit_why=why))

    for e in ev:
        k = e.get("event")
        if k == "add":
            opened[e["card"]] = e
        elif k == "armed +$200":
            armed.add(e.get("card"))
        elif k in ("take profit", "trend flip close"):
            pending[(k, e.get("symbol"))] = (list(e.get("cards") or []), e)
        elif k in ("take profit filled", "trend flip close filled"):
            base = k[:-len(" filled")]
            cards, head = pending.pop((base, e.get("symbol")), ([], {}))
            if e.get("card"):
                cards = [e["card"]]
            why = ("take profit +$%.0f" % float(head["pnl"]) if head.get("pnl") else "take profit") \
                if base == "take profit" else "trend flip: %s" % head.get("why", "")
            for c in cards:
                close(c, e["t"], f(e.get("fill")), why)
        elif k == "closed":
            ex = f(e.get("exit"))
            if not ex or "simulated" in str(e.get("why", "")):
                if "simulated" in str(e.get("why", "")):
                    opened.pop(e.get("card"), None)
                continue                       # closed elsewhere: wait for the event with the real price
            close(e.get("card"), e["t"], ex, e.get("why"))
    for c, a in list(opened.items()):
        if a.get("sim"):
            continue
        side = int(a["side"])
        got = None if day == today else stop_leg_fill(a.get("stop_order_id"))
        if got:
            r = reason_of("stop", side, float(a["entry"]), got[1])
            x = trade("W1", W1_ACCOUNT, c, a.get("symbol", "QQQ"), side, int(a["qty"]), a.get("opened") or a["t"],
                      float(a["entry"]), f(a.get("stop")), "trail_log.jsonl + Alpaca stop leg",
                      signal_px=sig.get(a.get("parent_id")), exit_t=got[0], exit_px=got[1], exit_reason=r,
                      exit_why="stop leg filled at Alpaca (not in the log)")
        else:
            x = trade("W1", W1_ACCOUNT, c, a.get("symbol", "QQQ"), side, int(a["qty"]), a.get("opened") or a["t"],
                      float(a["entry"]), f(a.get("stop")), "trail_log.jsonl", signal_px=sig.get(a.get("parent_id")),
                      exit_reason="open" if day == today else "unknown",
                      exit_why=None if day == today else "no exit in the log; stop leg not filled at Alpaca")
        out.append(x)
    return out


def w1_from_alpaca(day, today, notes):
    """W1's own Alpaca orders for a day its logs do not cover. Line 'unknown'."""
    if not w1_account_ok():
        notes.append("W1 %s: Alpaca not used (account %s, not %s)" % (day, _ACCOUNT.get("num"), W1_ACCOUNT))
        return None
    a = dt.datetime.combine(day, dt.time(4, 0), NY).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    b = dt.datetime.combine(day, dt.time(20, 0), NY).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    orders = alpaca_get("/orders", {"status": "all", "after": a, "until": b, "direction": "asc", "limit": 500,
                                    "nested": "true"})
    orders = [o for o in orders if o.get("status") in ("filled", "partially_filled") and f(o.get("filled_avg_price"))]
    if not orders:
        return []
    side_n = {"buy": 1, "sell": -1}
    entries, out, used = [], [], set()
    for o in orders:
        if o.get("legs"):
            leg = o["legs"][0]
            entries.append({"o": o, "leg": leg, "side": side_n[o["side"]], "qty": int(float(o["filled_qty"])),
                            "open": True})
    for o in orders:
        if o.get("legs"):
            continue
        sub = o["submitted_at"]
        side = side_n[o["side"]]
        qty = int(float(o["filled_qty"]))
        best = None
        for en in entries:
            if not en["open"] or en["side"] != -side or en["qty"] != qty or en["o"]["symbol"] != o["symbol"]:
                continue
            if en["o"]["filled_at"] > sub:
                continue
            ca = en["leg"].get("canceled_at")
            if not ca or ca > sub:
                continue
            gap = (ny(sub) - ny(ca)).total_seconds()
            if gap <= 15 and (best is None or gap < best[0]):
                best = (gap, en)
        if best is None:
            notes.append("W1 %s: plain %s %s %d at %s not paired (no entry leg cancelled just before)"
                         % (day, o["side"], o["symbol"], qty, ny(o["filled_at"]).strftime("%H:%M:%S")))
            continue
        en = best[1]
        en["open"] = False
        en["exit"] = (o["filled_at"], float(o["filled_avg_price"]), o)
    for en in entries:
        o, leg, side, qty = en["o"], en["leg"], en["side"], en["qty"]
        px = float(o["filled_avg_price"])
        stop = f(leg.get("stop_price"))
        if leg.get("status") == "filled" and f(leg.get("filled_avg_price")):
            ex_t, ex_px = leg["filled_at"], float(leg["filled_avg_price"])
            why = "stop leg filled at Alpaca"
            r = reason_of("stop", side, px, ex_px)
        elif "exit" in en:
            ex_t, ex_px, xo = en["exit"]
            usd = (ex_px - px) * side * qty
            flip = any(z.get("legs") and z["symbol"] == o["symbol"] and side_n[z["side"]] == -side
                       and 0 <= (ny(z["submitted_at"]) - ny(xo["submitted_at"])).total_seconds() <= 20 for z in orders)
            tk = take_in_force("W1", o["filled_at"])
            if flip:
                r, why = "flip", "market exit, opposite entry within 20 s"
            elif tk and usd >= 0.85 * tk:
                r, why = "take", "market exit at about +$%.0f (take +$%.0f)" % (usd, tk)
            elif minute(ex_t) >= 954:
                r, why = "15:54", "market exit at or after 15:54"
            else:
                r, why = "unknown", "market exit, reason not in the orders"
        else:
            ex_t, ex_px = None, None
            r = "open" if day == today else "unknown"
            why = None if day == today else "no exit found in the day's orders"
        x = trade("W1", W1_ACCOUNT, None, o["symbol"], side, qty, o["filled_at"], px, stop,
                  "Alpaca orders (GET /v2/orders, account %s)" % W1_ACCOUNT, exit_t=ex_t, exit_px=ex_px,
                  exit_reason=r, exit_why=why)
        if leg.get("replaces") or leg.get("replaced_by"):
            x["stop_note"] = "the stop leg was replaced: stop_px is the last stop, not the stop at entry"
        out.append(x)
    return out


# ---------------------------------------------------------------- W2, W3, W6 ledgers and tables

def ledgers(paths):
    out = []
    for folder in paths:
        p = os.path.join(folder, "ledger.json")
        if os.path.exists(p):
            try:
                out.append(json.load(open(p)))
            except ValueError:
                pass
        out += read_jsonl(os.path.join(folder, "ledger_history.jsonl"))
    return out


def from_ledgers(window, folders, day, today, src):
    acct = WINDOWS[window][1]
    seen, out = set(), []
    for L in ledgers(folders):
        if L.get("mode") != "live" or L.get("date") != day.isoformat():
            continue
        for t in L.get("trades", []):
            if t.get("id") in seen or not f(t.get("entry")):
                continue
            seen.add(t.get("id"))
            side = int(t["side"])
            closed = t.get("status") == "closed" and f(t.get("exit"))
            if closed and "assumed" in str(t.get("why", "")):
                closed = False
            r = reason_of(t.get("why"), side, float(t["entry"]), f(t.get("exit")), bool(t.get("armed"))) if closed \
                else ("open" if day == today else "unknown")
            out.append(trade(window, L.get("account") or acct, t.get("card"), t.get("symbol", "QQQ"), side,
                             int(t["qty"]), t["opened"], float(t["entry"]), f(t.get("stop0", t.get("stop"))), src,
                             signal_px=f(t.get("ref")), take_px=f(t.get("take")),
                             exit_t=t.get("closed") if closed else None, exit_px=f(t.get("exit")) if closed else None,
                             exit_reason=r, exit_why=t.get("why"), logged_usd=f(t.get("usd")),
                             line=t.get("line")))
    return out


def from_table(window, path, day, src):
    out = []
    for r in read_jsonl(path):
        if r.get("day") != day.isoformat() or r.get("window") != window:
            continue
        side = int(r["side"])
        out.append(trade(window, r.get("account") or WINDOWS[window][1], r.get("card"), r.get("symbol", "QQQ"), side,
                         int(r["qty"]), r["opened"], float(r["entry_px"]), f(r.get("stop_px")), src,
                         signal_px=f(r.get("signal_px")), exit_t=r.get("closed"), exit_px=f(r.get("exit_px")),
                         exit_reason=reason_of(r.get("exit_why"), side, float(r["entry_px"]), f(r.get("exit_px"))),
                         exit_why=r.get("exit_why"), logged_usd=f(r.get("logged_usd"))))
    return out


def collect(day, today):
    """{window: rows or None (no source)}, notes."""
    notes, got = [], {}
    rows = w1_from_logs(day, today)
    if rows is None:
        try:
            rows = w1_from_alpaca(day, today, notes)
        except Exception as e:
            notes.append("W1 %s: Alpaca orders not read (%s)" % (day, e))
            rows = None
        if rows is not None:
            notes.append("W1 %s: from Alpaca orders (log has no events that day); line unknown" % day)
    got["W1"] = rows
    w2 = from_ledgers("W2", [os.path.join(DESK, "shadow_acct"), os.path.join(PRIVATE, "windows", "W2", "shadow_acct")],
                      day, today, "W2 ledger (private repo trader/windows/W2)")
    if not w2:
        w2 = from_table("W2", os.path.join(PRIVATE, "windows", "W2", "trade_table.jsonl"), day,
                        "W2 trade_table (private repo)") or None
    got["W2"] = w2
    w3 = from_ledgers("W3", [os.path.join(DESK, "original_acct")], day, today, "W3 ledger (local)")
    if not w3:
        w3 = from_table("W3", os.path.join(PRIVATE, "windows", "W3", "trade_table.jsonl"), day,
                        "W3 trade_table (private repo, closed trades only)") or None
    got["W3"] = w3
    got["W4"] = from_ledgers("W4", [os.path.join(DESK, "learner_acct")], day, today, "W4 ledger") or None
    got["W6"] = from_ledgers("W6", [os.path.join(DESK, "ema_acct"), os.path.join(PRIVATE, "windows", "W6", "ema_acct"),
                                    os.path.join(PRIVATE, "desk", "ema_acct")],   # where W6 pushed it (4a1d7b9)
                             day, today, "W6 ledger") or None
    return got, notes


# ---------------------------------------------------------------- bars, context, outcome

_BARS = {}


def bars(sym, day):
    """{date: [bars]} for sym, from 40 days before `day` (QQQ: ATR14 for the M detector) to `day`."""
    if sym not in _BARS or day not in _BARS[sym]:
        d0 = day - dt.timedelta(days=40 if sym == "QQQ" else 1)
        got = mj.fetch_range(sym, d0, day)
        _BARS.setdefault(sym, {}).update(got)
    return _BARS[sym]


def context(row, days, day):
    B = days.get(day) or []
    em = minute(row["entry_t"])
    before = [b for b in B if b["m"] < em]
    ctx = {"context_symbol": "QQQ", "min_since_open": em - 570}
    if not before:
        return ctx
    m, o, h, l, c, v = ([b[k] for b in before] for k in ("m", "o", "h", "l", "c", "v"))
    i = len(before) - 1
    px = row["entry_px"] if row["symbol"] == "QQQ" else c[i]   # TQQQ rows: QQQ's last close stands in for the fill
    vw = mj.vwap_at(h, l, c, v, i)
    er, _ = mj.er_at(m, c, i, ER_LEN)
    hod, lod = max(h), min(l)
    prev = sorted(d for d in days if d < day)
    pc = days[prev[-1]][-1]["c"] if prev else None
    atr = mj.atr14(days, day)
    live = [e for e in mj.find_ms(m, o, h, l, c, v, atr, pc) if e.get("outcome") == "open at the end of the data"]
    ctx.update(vs_open_pct=round((px / o[0] - 1) * 100, 3), vs_vwap_pct=round((px / vw - 1) * 100, 3),
               er60=round(er, 3) if er is not None else None, day_high_so_far=hod, day_low_so_far=lod,
               near_high=bool(px >= hod * (1 - NEAR)), near_low=bool(px <= lod * (1 + NEAR)),
               inside_m=bool(live), m_tops=["%s %.2f / %s %.2f" % (mj.hm(m[e["t1_i"]]), e["t1"], mj.hm(m[e["t2_i"]]),
                                                                   e["t2"]) for e in live] or None,
               m_neck=live[-1]["neck"] if live else None)
    return ctx


def outcome(row, B):
    side, qty, entry = row["_side"], row["qty"], row["entry_px"]
    t0 = minute(row["entry_t"])
    end = row["exit_px"]
    t1 = minute(row["exit_t"]) if row["exit_t"] else None
    pts = [entry] + ([end] if end else [])
    for b in B:
        if b["m"] > t0 and (t1 is None or b["m"] < t1):
            pts += [b["h"], b["l"]]
    if not pts:
        return {}
    fav = max(pts) if side == 1 else min(pts)
    adv = min(pts) if side == 1 else max(pts)
    mfe = round(max(0.0, (fav - entry) * side) * qty, 2)
    mae = round(max(0.0, (entry - adv) * side) * qty, 2)
    risk = row["risk_usd"]
    out = {"mfe_usd": mfe, "mae_usd": mae, "mfe_R": round(mfe / risk, 3) if risk else None,
           "mae_R": round(mae / risk, 3) if risk else None}
    if end:
        usd = round((end - entry) * side * qty, 2)
        out.update(usd=usd, R=round(usd / risk, 3) if risk else None, open_usd=None)
    else:
        last = [b for b in B if b["m"] >= t0]
        mark = last[-1]["c"] if last else None
        out.update(usd=None, R=None, open_usd=round((mark - entry) * side * qty, 2) if mark else None,
                   open_mark_t=mj.hm(last[-1]["m"]) if last else None)
    return out


def labels():
    out = {}
    if os.path.exists(LABELS):
        for r in csv.DictReader(open(LABELS)):
            if (r.get("CHOP") or "") == "1":
                out[r["date"]] = "CHOP"
            elif (r.get("T2") or "") in ("1", "-1"):
                out[r["date"]] = "TREND"
            else:
                out[r["date"]] = "MIXED"
    return out


def gate_links(day):
    """W1's decision on each free-shadow signal of the day: [(line, side, signal minute, tag, why, live minute)]."""
    out = []
    for r in read_jsonl(FREE_SHADOW):
        if r.get("date") != day.isoformat():
            continue
        for t in r.get("trades", []):
            sm = int(t["time"][:2]) * 60 + int(t["time"][3:5])
            why = str(t.get("tag_why") or "")
            lm = None
            if why.startswith("live "):
                try:
                    lm = int(why[5:7]) * 60 + int(why[8:10])
                except ValueError:
                    lm = None
            out.append((r.get("line"), int(t["side"]), sm, t.get("tag"), why, lm))
    return out


def link(row, links):
    em, side = minute(row["entry_t"]), row["_side"]
    best = None
    for ln, sd, sm, tag, why, lm in links:
        if ln != row["line"] or sd != side:
            continue
        if row["window"] == "W1":
            if lm is None or abs(lm - em) > 1:
                continue
            d = abs(lm - em)
        else:
            if not -3 <= em - sm <= 3:
                continue
            d = abs(em - sm)
        if best is None or d < best[0]:
            best = (d, {"src": "free_shadow.jsonl", "signal_t": mj.hm(sm), "w1_decision": tag, "why": why[:200]})
    return best[1] if best else None


# ---------------------------------------------------------------- build

def build(day, save=True, quiet=False):
    today = dt.datetime.now(NY).date()
    got, notes = collect(day, today)
    labs = labels()
    links = gate_links(day)
    rows = []
    for w in ("W1", "W2", "W3", "W4", "W6"):
        rows += got.get(w) or []
    rows.sort(key=lambda r: (r["window"], r["entry_t"]))
    days = bars("QQQ", day) if rows else {}
    tq = bars("TQQQ", day) if any(r["symbol"] == "TQQQ" for r in rows) else {}
    seq = collections.Counter()
    for r in rows:
        seq[(r["window"], r["line"])] += 1
        r["id"] = "%s-%s-%s-%d" % (day.isoformat(), r["window"], r["line"], seq[(r["window"], r["line"])])
        r["date"] = day.isoformat()
        r.update(context(r, days, day))
        r.update(outcome(r, (tq if r["symbol"] == "TQQQ" else days).get(day) or []))
        r["label_eod"] = labs.get(day.isoformat())
        r["gate"] = link(r, links) if r["window"] in ("W1", "W2") else None
        r.pop("_side", None)
    cov = coverage_lines(day, got)
    if not quiet:
        print("Trade book %s: %d row(s)" % (day, len(rows)))
        for c in cov + notes:
            print("  " + c)
    if save:
        keep = [r for r in read_jsonl(BOOK) if r.get("date") != day.isoformat()]
        allrows = sorted(keep + [dict(r, coverage=None) for r in rows], key=lambda r: (r["date"], r["window"],
                                                                                         r["entry_t"]))
        os.makedirs(LEARN, exist_ok=True)
        tmp = BOOK + ".tmp"
        with open(tmp, "w") as fh:
            for r in allrows:
                r.pop("coverage", None)
                fh.write(json.dumps(r, sort_keys=True) + "\n")
        os.replace(tmp, BOOK)
        cov_path = os.path.join(LEARN, "trade_book_coverage.json")
        allcov = json.load(open(cov_path)) if os.path.exists(cov_path) else {}
        allcov[day.isoformat()] = cov + notes
        json.dump(allcov, open(cov_path, "w"), indent=1, sort_keys=True)
        if not quiet:
            print("  saved: %s (%d rows in the book)" % (BOOK, len(allrows)))
    return rows


def coverage_lines(day, got):
    out = []
    for w, (title, acct) in WINDOWS.items():
        if w in NOT_TRADING:
            out.append("%s %s %s: no rows (%s)" % (w, acct, day, NOT_TRADING[w]))
            continue
        rows = got.get(w)
        if rows is None and day.isoformat() < STARTED.get(w, ""):
            out.append("%s %s %s: no rows (not trading yet, first paper day %s)" % (w, acct, day, STARTED[w]))
        elif rows is None:
            out.append("%s %s %s: MISSING, no source for this window and day" % (w, acct, day))
        else:
            srcs = sorted({r["source"] for r in rows}) or ["source read, no trades"]
            out.append("%s %s %s: %d row(s) from %s" % (w, acct, day, len(rows), "; ".join(srcs)))
    return out


# ---------------------------------------------------------------- ask

def pct(a, b):
    return "%3.0f%%" % (100.0 * a / b) if b else "  - "


def avgs(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fm(x, f_="%+.2f"):
    return f_ % x if x is not None else "   n/a"


def group_table(title, rows, keyf, keyname):
    print(title)
    print("  %-28s %4s %4s %5s %10s %7s %8s %8s %9s %9s" % (keyname, "n", "open", "win", "$", "avg R", "MFE R",
                                                            "MAE R", "MFE $", "MAE $"))
    g = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: str(keyf(r))):
        g.setdefault(keyf(r), []).append(r)
    for k, xs in g.items():
        cl = [x for x in xs if x.get("usd") is not None]
        print("  %-28s %4d %4d %5s %+10.2f %7s %8s %8s %9s %9s" % (
            str(k)[:28], len(cl), len(xs) - len(cl), pct(sum(1 for x in cl if x["usd"] > 0), len(cl)),
            sum(x["usd"] for x in cl), fm(avgs(x.get("R") for x in cl)), fm(avgs(x.get("mfe_R") for x in cl)),
            fm(avgs(x.get("mae_R") for x in cl)), fm(avgs(x.get("mfe_usd") for x in cl), "%.0f"),
            fm(avgs(x.get("mae_usd") for x in cl), "%.0f")))
    if not g:
        print("  (no rows)")


def ask(day=None):
    rows = read_jsonl(BOOK)
    labs = labels()
    for r in rows:
        r["label_eod"] = labs.get(r["date"]) or r.get("label_eod") or "no label yet"
    scope = [r for r in rows if day is None or r["date"] == day]
    head = "all days in the book (%s)" % ", ".join(sorted({r["date"] for r in rows})) if day is None else day
    print("TRADE BOOK ASK, %s. $ = closed trades, fill to fill, no costs. Information only." % head)
    print("Labels TREND/CHOP/MIXED are END OF DAY (hindsight): they split results, they never filter.")
    group_table("\n1. By window and line", scope, lambda r: "%s %s" % (r["window"], r["line_name"]), "window line")
    group_table("\n2. By end-of-day label", scope, lambda r: "%s %s" % (r["window"], r["label_eod"]), "window label")
    longs = [r for r in scope if r["side"] == "long"]

    def where(r):
        if r.get("inside_m") is None and r.get("near_high") is None:
            return "no context"
        if r.get("inside_m") and r.get("near_high"):
            return "inside M and near high"
        if r.get("inside_m"):
            return "inside M"
        if r.get("near_high"):
            return "near day high"
        return "other"
    group_table("\n3. Longs: bought inside an M or near the day's high vs others", longs,
                lambda r: "%s %s" % (r["window"], where(r)), "window where")
    card2 = [r for r in longs if r["line"] == "c2"]
    group_table("   Card 2 longs only", card2, where, "where")
    print("\n4. W2 trades with no W1 entry on the same line and side within -2..+5 minutes (what W1 did not take)")
    w1 = [r for r in scope if r["window"] == "W1"]
    w1_days = {r["date"] for r in w1}
    miss = []
    for r in [x for x in scope if x["window"] == "W2"]:
        if r["date"] not in w1_days:
            miss.append((r, "no W1 rows that day"))
            continue
        em = ny(r["entry_t"])
        m = [x for x in w1 if x["date"] == r["date"] and x["side"] == r["side"]
             and (x["line"] == r["line"] or x["line"] == "unknown")
             and -120 <= (ny(x["entry_t"]) - em).total_seconds() <= 300]
        if not m:
            g = r.get("gate") or {}
            miss.append((r, "%s: %s" % (g.get("w1_decision") or "no W1 record", g.get("why") or "")))
    for r, why in miss:
        print("  %s %s %-14s %-5s %s @%.2f  %s  %s" % (r["date"], r["entry_t"][11:16], r["line_name"][:14], r["side"],
                                                     r["qty"], r["entry_px"], fm(r.get("usd")), why[:110]))
    tot = collections.OrderedDict()
    for r, why in miss:
        k = why.split(":")[0]
        if "G4" in why:
            k += " (G4)"
        elif "day read" in why:
            k += " (day read)"
        elif "F1" in why:
            k += " (F1)"
        elif "F2" in why:
            k += " (F2)"
        tot.setdefault(k, []).append(r.get("usd") or 0.0)
    for k, v in tot.items():
        print("  sum %-40s n %2d  W2 $ %+9.2f" % (k, len(v), sum(v)))
    if not miss:
        print("  (none)")
    return 0


def coverage():
    path = os.path.join(LEARN, "trade_book_coverage.json")
    if not os.path.exists(path):
        print("no coverage file yet; run build")
        return 0
    for d, lines in sorted(json.load(open(path)).items()):
        for x in lines:
            print("  " + x)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Trade book (information only; no orders).")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("build")
    s.add_argument("--date")
    s.add_argument("--no-save", action="store_true")
    s = sub.add_parser("ask")
    s.add_argument("--date")
    sub.add_parser("coverage")
    a = p.parse_args(argv)
    if a.cmd == "build":
        day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(NY).date()
        build(day, save=not a.no_save)
    elif a.cmd == "ask":
        ask(a.date)
    else:
        coverage()
    return 0


if __name__ == "__main__":
    sys.exit(main())
