"""FREE SHADOW LIVE v1: the free shadow desk (every block off) trading REAL paper orders on a SECOND paper account.

Jose, Wed 16 Dec 2026 ~10:25 ET: "do two [paper] accounts running. One with the market watcher, the watcher, and
the whatever we called it, and so we can see them trading live, but on a second account."
Before that, ~10:09 ET: "I want you to do all the same trades. I want you to put them into a shadow trade ... with
no trade watcher. Remove the trade watcher, remove any blocks, and trade freely", and ~10:17 ET: "On the shadow
trades, remember, there's no trend watcher, there's no blocks. You're trading how you was trading before, okay?
Before we set up the trending stuff."

So: account 1 (the main paper account PA3Z6NPEH) keeps the live desk with all its rules, unchanged. Account 2 (a
new paper account) runs the same lines with every block off, with real paper orders and fills. This script is
account 2's runner. Pre-registered in research/cards/free-shadow-live-v1.json (status "shadow on a second paper
account; not approved") before the first live run. It changes no live desk file, card in force or scheduled task.

SAFETY (before anything else):
  * Paper only. The only order URL is https://paper-api.alpaca.markets/v2; any other URL (and an
    APCA_API_BASE_URL that is not the paper URL) is refused.
  * At start and before EVERY order action (new order, cancel, stop change) the runner reads GET /v2/account and
    compares account_number with the env var SHADOW_ACCOUNT_NUMBER, which must be set. If it is the main paper
    account PA3Z6NPEH, or anything not equal to SHADOW_ACCOUNT_NUMBER, nothing is sent and it prints
    "REFUSED: not the shadow account".
  * Dry run is the default: `run` without --live prints every order it would send and sends none.
  * Keys are never printed or stored: headers carry APCA_API_KEY_ID / APCA_API_SECRET_KEY from the environment
    (the word placeholder when a proxy injects the real ones).

THE SIGNALS: exactly research/free_shadow.py (commit b0719a9), reused by import: the same 11 lines (JB-1, Card
  46/46C, Card 2, Control, Mauricio v1, O1, Card 2 MP and O1 MP on QQQ and TQQQ, Lag-1), the same pre-trend card
  versions, every block off (Rule One DAY/OPEN/F1/F2/F4, G4, choppy days, MP pivot filter, account-holds-the-other-
  way, the $750 limit, loser limits, the Watcher), each line independent. Every minute from 09:31 to 15:53 the
  runner rebuilds the day from the closed 1-minute bars plus the forming minute (open = high = low = close = the
  latest trade), runs free_shadow's engine line by line, and acts on what changed:
    - a replay trade that opens at the forming minute = an entry now (market);
    - a replay trade that opened one or two minutes ago and is still open (a Card 46 band touch inside the last
      closed minute) = a late entry now at market, shares recomputed for $100 at the card's stop;
    - a replay "signal" exit (Card 2 / Control / MP check wants flat or the other side) of a trade the line holds =
      a market exit now; a flip enters the other side the same minute.
  Stops, the keeper and the take are run LIVE on account 2 (below), not copied from the replay. A line whose live
  trade ended differently from the replay (live stopped, replay did not, or the reverse) waits for the replay's next
  entry; a replay entry on the same side while the live line still holds is skipped; on the other side it closes
  the live trade and enters. Each case is printed once.

NETTING ON ONE ACCOUNT: account 2 nets every QQQ line into one QQQ position (and the TQQQ lines into one TQQQ
  position), so each line's own shares are kept in a local ledger (trader/desk/shadow_acct/ledger.json) and every
  order is sized to that line's change only.
    - Same side as every open line in the symbol (or flat): market OTO with the line's own stop leg at Alpaca.
    - Other side (a short while lines are long, or the reverse): Alpaca cannot hold both, and stop legs hold shares
      (held_for_orders). The runner first cancels every Alpaca stop leg in that symbol and moves those stops to the
      local keeper, then sends PLAIN market orders for the line's shares, split at zero (one order to close down to
      flat, one to open the rest) so no single order crosses from long to short. The line's stop is local.
    - Rule kept: Alpaca stop legs exist only while every open line in the symbol is on one side.
    - If Alpaca still rejects (insufficient qty, held_for_orders, wash trade), the runner moves that symbol's legs
      to the local keeper and retries once with plain market orders. Alpaca's exact message is printed; a fill is
      never invented (a rejected entry is no trade; a rejected exit stays open and is retried every pass).
KEEPER (Major's rule, trader-desk/MAJOR_RULE.md, per line, account 2 only): $100 risk at the card's stop; at +$200
  open profit the stop jumps to lock +$100, then trails 0.5% behind the best price, only in the trade's favour;
  take +$400 per line (cancel the leg, close the line's shares at market). An Alpaca leg is moved with PATCH; a
  local stop is checked every 5 s on the latest trade and closed at market when crossed. State lives in
  trader/desk/shadow_acct/ (never trader/desk/trail_state.json, which is account 1's keeper).
15:54: every line is closed at market (Lag-1 too, which on account 1 exits at the 15:59 close), any open order left
  in QQQ/TQQQ on account 2 is cancelled and any residual QQQ/TQQQ position is closed. Same day only.
$750 LIMIT: off. The first entry it would have refused is printed and kept in the ledger (limit_hit).
SANITY (non-trend checks only, desk_guard style): symbol QQQ/TQQQ, whole shares >= 1, notional <= $200,000, the
  reference price within 2% of the last bar, the stop on the loss side within 5%.

OUTPUT: one line per event on stdout (ENTRY, EXIT, STOP-MOVED, LEG->LOCAL, REJECTED, REFUSED, SKIP, NOTE, LIMIT-OFF,
  FLAT), each naming the line, side, shares, fill and why, so a Monitor can relay it. Real fills are appended to
  trader/desk/shadow_acct/fills.jsonl. Dry runs write to shadow_acct/dry/, replays to shadow_acct/replay/DATE/
  (their fills are marked assumed: no order was sent).

Usage (keys never printed or stored; a proxy injects the real ones):
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder python3 research/free_shadow_live.py check
  ... python3 research/free_shadow_live.py run                      dry run, live clock (default, sends nothing)
  ... python3 research/free_shadow_live.py run --replay 2026-12-16  walk a past (or today's) day minute by minute
  ... SHADOW_ACCOUNT_NUMBER=PA... python3 research/free_shadow_live.py run --live   REAL paper orders on account 2
  python3 research/free_shadow_live.py status [--dry | --replay DATE]
"""
import argparse
import datetime as dt
import fcntl
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import free_shadow as fs  # noqa: E402  (also puts trader-desk on the path and chdirs to the repo root)
import trail_watch as tw  # noqa: E402  (constants and rounding only: cents, MAJOR, TAKE_USD; no state touched)

core, data, NY = fs.core, fs.data, fs.NY
CARD = "research/cards/free-shadow-live-v1.json"
LABEL = "shadow on a second paper account; not approved"
PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2"
MAIN_ACCOUNT = "PA3Z6NPEH"
BASE = os.path.join(ROOT, "trader", "desk", "shadow_acct")
SYMS = ("QQQ", "TQQQ")
FIRST_MIN, LAST_ENTRY_MIN, FLAT_MIN = 9 * 60 + 31, 15 * 60 + 53, 15 * 60 + 54
RISK = tw.MAJOR["risk_usd"]          # 100
ARM = tw.MAJOR["arm_usd"]            # 200
LOCK = tw.MAJOR["lock_usd"]          # 100
TRAIL = tw.MAJOR["trail_pct"]        # 0.5 (%)
TAKE = tw.TAKE_USD                   # 400 per line
DAY_LIMIT = 750.0                    # OFF: only the time it would have refused an entry is logged
LATE_MAX = 2                         # minutes: a replay entry seen this late is still taken (at market, resized)
MAX_NOTIONAL = 200000.0
SIDEW = {1: "LONG", -1: "SHORT"}
LINE_BY_KEY = {l[0]: l for l in fs.LINES}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def ny(ts):
    return dt.datetime.fromtimestamp(ts, NY)


def now():
    """Aware New York time (desk_core.now_ny() is naive, so its .timestamp() would be read as UTC)."""
    return dt.datetime.now(NY).replace(microsecond=0)


def keys():
    return os.environ.get("APCA_API_KEY_ID") or "placeholder", os.environ.get("APCA_API_SECRET_KEY") or "placeholder"


def http(method, url, body=None):
    """Paper and market-data URLs only. Returns (status, parsed JSON or text)."""
    if not (url.startswith(PAPER + "/") or url.startswith(DATA + "/")):
        raise SystemExit("REFUSED: %s is not the paper or market-data URL" % url.split("?")[0])
    base = os.environ.get("APCA_API_BASE_URL", "")
    if base and "paper-api.alpaca.markets" not in base:
        raise SystemExit("REFUSED: APCA_API_BASE_URL is not the paper URL; this runner is paper only")
    kid, sec = keys()
    hd = {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec, "Accept": "application/json"}
    if body is not None:
        hd["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=hd,
                                 method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        e.close()
        try:
            return e.code, json.loads(txt)
        except ValueError:
            return e.code, txt
    except (urllib.error.URLError, OSError) as e:
        return 0, "network error: %s" % e


def account_check():
    """(ok, account_number_seen, reason). ok only when the account is SHADOW_ACCOUNT_NUMBER and not PA3Z6NPEH."""
    want = (os.environ.get("SHADOW_ACCOUNT_NUMBER") or "").strip()
    st, a = http("GET", PAPER + "/account")
    seen = a.get("account_number") if isinstance(a, dict) else None
    if st != 200 or not seen:
        return False, seen, "could not read the account (HTTP %s: %s)" % (st, str(a)[:200])
    if seen == MAIN_ACCOUNT:
        return False, seen, "this is the MAIN paper account %s (account 1); shadow orders never go there" % MAIN_ACCOUNT
    if not want:
        return False, seen, "SHADOW_ACCOUNT_NUMBER is not set"
    if want == MAIN_ACCOUNT:
        return False, seen, "SHADOW_ACCOUNT_NUMBER is set to the main account %s" % MAIN_ACCOUNT
    if seen != want:
        return False, seen, "account is %s, SHADOW_ACCOUNT_NUMBER is %s" % (seen, want)
    return True, seen, "shadow account %s" % seen


# ---------------------------------------------------------------- market data (GETs only)

_daily_orig = data.alpaca_daily
_daily_memo = {}


def _daily_cached(*a, **kw):
    """Daily bars do not change during the day: one fetch per request in this process (errors cached too)."""
    k = (a, tuple(sorted(kw.items())))
    if k not in _daily_memo:
        try:
            _daily_memo[k] = _daily_orig(*a, **kw)
        except core.DeskError as e:
            _daily_memo[k] = e
    v = _daily_memo[k]
    if isinstance(v, Exception):
        raise v
    return v


data.alpaca_daily = _daily_cached       # this process only; no file changes


def fresh_day(day):
    """Forget the memoised bars of `day` so the next fetch reads the new minutes (history stays cached)."""
    for k in list(fs._MEMO):
        if k[1] == day and k[2] == day:
            del fs._MEMO[k]


def latest_prices():
    st, d = http("GET", DATA + "/stocks/trades/latest?symbols=QQQ,TQQQ&feed=iex")
    if st != 200 or not isinstance(d, dict):
        return {}
    return {k: float(v["p"]) for k, v in (d.get("trades") or {}).items()}


def flat_bar(prev, t):
    return {"t": t, "m": prev["m"] + 1 if "m" in prev else None, "o": prev["c"], "h": prev["c"], "l": prev["c"],
            "c": prev["c"], "v": 0, "filled": True}


def with_forming(X, minute_ts, px_q, px_t):
    """X with the closed bars up to minute_ts (gaps filled flat) plus the forming minute at the given prices."""
    bars = [dict(b) for b in X["bars"] if b["t"] < minute_ts]
    TQ = None
    if X.get("TQ") is not None:
        TQ = [dict(b) if b else None for b, q in zip(X["TQ"], X["bars"]) if q["t"] < minute_ts]
    while bars and bars[-1]["t"] + 60 < minute_ts:
        nb = flat_bar(bars[-1], bars[-1]["t"] + 60)
        bars.append(nb)
        if TQ is not None:
            TQ.append(flat_bar(TQ[-1], nb["t"]) if TQ and TQ[-1] else None)
    m = ny(minute_ts).hour * 60 + ny(minute_ts).minute
    bars.append({"t": minute_ts, "m": m, "o": px_q, "h": px_q, "l": px_q, "c": px_q, "v": 0, "forming": True})
    if TQ is not None:
        TQ.append({"t": minute_ts, "o": px_t, "h": px_t, "l": px_t, "c": px_t} if px_t else None)
    raw = [r for r in X["raw"] if r["t"] < minute_ts]
    Y = dict(X)
    Y.update(bars=bars, TQ=TQ, raw=raw)
    return Y


def signals(Y, replay=True):
    """free_shadow's engine on the bars of Y, every block off, one line at a time: {key: [trade, ...]}.
    replay=True: the day is not over (no engine flatten; the runner flattens at 15:54 itself)."""
    D = fs.build_day(Y, replay)
    out = {}
    for key, name, ids, card in fs.LINES:
        B = D["TQ"] if card["sym"] == "TQQQ" else D["B"]
        log = []
        if B is not None:
            fs.sim([card], fs.no_gate, [D], fs.MODE, log)
        out[key] = sorted(log, key=lambda x: x["e"])
    return D, out


# ---------------------------------------------------------------- the runner

class Runner(object):
    def __init__(self, mode, day, feed="iex"):
        self.mode = mode                         # live | dry | replay
        self.day = day
        self.feed = feed
        self.dir = BASE if mode == "live" else (os.path.join(BASE, "dry") if mode == "dry"
                                                  else os.path.join(BASE, "replay", day.isoformat()))
        os.makedirs(self.dir, exist_ok=True)
        self.ledger_path = os.path.join(self.dir, "ledger.json")
        self.fills_path = os.path.join(self.dir, "fills.jsonl")
        self.clock = None                        # replay: the bar time being walked
        self.L = self.load()

    # ------------------------------------------------ ledger
    def load(self):
        try:
            L = json.load(open(self.ledger_path))
        except (OSError, ValueError):
            L = None
        if L and L.get("date") == self.day.isoformat() and self.mode != "replay":
            return L
        if L and L.get("date") != self.day.isoformat():
            if any(t["status"] == "open" for t in L.get("trades", [])):
                self.say("NOTE", None, "ledger of %s still shows open lines: check account 2 by hand" % L.get("date"))
            with open(os.path.join(self.dir, "ledger_history.jsonl"), "a") as f:
                f.write(json.dumps(L) + "\n")
        return {"date": self.day.isoformat(), "mode": self.mode, "card": CARD, "label": LABEL, "account": None,
                "started": None, "trades": [], "acted": [], "noted": [], "limit_hit": None}

    def save(self):
        tmp = self.ledger_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.L, f, indent=1)
        os.replace(tmp, self.ledger_path)

    def stamp(self):
        if self.clock is not None:
            return ny(self.clock).strftime("%H:%M")
        return now().strftime("%H:%M:%S")

    def say(self, event, line, text):
        tag = {"live": "LIVE", "dry": "DRY-RUN", "replay": "REPLAY"}[self.mode]
        nm = (" | %s (%s)" % (line[1], line[2][0])) if line else ""
        print("FS2 %s %s %s%s | %s" % (tag, self.stamp(), event, nm, text), flush=True)

    def note_once(self, key, event, line, text):
        if key in self.L["noted"]:
            return
        self.L["noted"].append(key)
        self.say(event, line, text)

    def open_trades(self, sym=None):
        return [t for t in self.L["trades"] if t["status"] == "open" and (sym is None or t["symbol"] == sym)]

    def ledger_net(self, sym):
        return sum(t["side"] * t["qty"] for t in self.open_trades(sym))

    def realised(self):
        return sum(t["usd"] for t in self.L["trades"] if t["status"] == "closed" and t.get("usd") is not None)

    def log_fill(self, line, sym, side_word, qty, price, oid, kind, why):
        rec = {"t": now().isoformat(timespec="seconds") if self.clock is None else ny(self.clock).isoformat(),
               "date": self.day.isoformat(), "mode": self.mode, "line": line[0] if line else None,
               "card": line[2][0] if line else None, "symbol": sym, "side": side_word, "qty": qty, "fill": price,
               "order_id": oid, "kind": kind, "why": why}
        if self.mode != "live":
            rec["assumed"] = "no order sent; fill assumed at the reference price"
        with open(self.fills_path, "a") as f:
            f.write(json.dumps(rec) + "\n")

    # ------------------------------------------------ broker actions (every one guarded in live mode)
    def guard(self, what):
        ok, seen, why = account_check()
        if not ok:
            self.say("REFUSED", None, "REFUSED: not the shadow account (%s); %s not sent" % (why, what))
        return ok

    def net(self, sym):
        if self.mode != "live":
            return self.ledger_net(sym)
        st, p = http("GET", PAPER + "/positions/" + sym)
        if st == 200 and isinstance(p, dict):
            return int(float(p.get("qty") or 0))
        return 0

    def submit(self, order, line, ref):
        """Live: guard, POST, wait for the fill. Returns (filled_qty, avg_price, order_id, order) or None."""
        if self.mode != "live":
            self.say("WOULD-SEND", line, "DRY-RUN would send %s" % json.dumps(order))
            return int(order["qty"]), ref, None, None
        if not self.guard("order %s %s %s" % (order["side"], order["qty"], order["symbol"])):
            return None
        st, o = http("POST", PAPER + "/orders", order)
        if st not in (200, 201) or not isinstance(o, dict) or not o.get("id"):
            msg = o.get("message") if isinstance(o, dict) else o
            self.say("REJECTED", line, "Alpaca rejected %s: HTTP %s %s" % (json.dumps(order), st,
                                                                         json.dumps(o) if isinstance(o, dict) else msg))
            return {"rejected": str(msg)}
        oid = o["id"]
        last = o
        for _ in range(20):
            time.sleep(1)
            s2, o2 = http("GET", PAPER + "/orders/" + oid + "?nested=true")
            if isinstance(o2, dict):
                last = o2
                if o2.get("status") == "filled":
                    return int(float(o2["filled_qty"])), float(o2["filled_avg_price"]), oid, o2
                if o2.get("status") in ("rejected", "canceled", "expired"):
                    break
        fq = int(float(last.get("filled_qty") or 0))
        if last.get("status") not in ("rejected", "canceled", "expired"):
            if self.guard("cancel of unfilled order %s" % oid):
                http("DELETE", PAPER + "/orders/" + oid)
        self.say("NOTE", line, "order %s status %s after 20 s, filled %d of %s%s" % (
            oid[:8], last.get("status"), fq, order["qty"], "; rest cancelled" if fq < int(order["qty"]) else ""))
        if fq > 0:
            return fq, float(last["filled_avg_price"]), oid, last
        return {"rejected": "not filled (status %s)" % last.get("status")}

    def cancel_leg(self, t, why):
        if not t.get("stop_order_id"):
            t["stop_where"] = "local"
            return True
        if self.mode != "live":
            self.say("WOULD-SEND", LINE_BY_KEY[t["line"]], "DRY-RUN would cancel stop leg of the %s trade (%s)" % (
                t["opened_hm"], why))
            t["stop_order_id"], t["stop_where"] = None, "local"
            return True
        if not self.guard("cancel of stop leg %s" % t["stop_order_id"]):
            return False
        st, o = http("GET", PAPER + "/orders/" + t["stop_order_id"])
        if isinstance(o, dict) and o.get("status") == "filled":
            self.close_filled(t, float(o["filled_avg_price"]), "stop leg filled at Alpaca", o.get("id"))
            return False
        st, o = http("DELETE", PAPER + "/orders/" + t["stop_order_id"])
        if st not in (200, 204):
            self.say("NOTE", LINE_BY_KEY[t["line"]], "cancel of leg %s answered HTTP %s %s" % (
                t["stop_order_id"][:8], st, str(o)[:200]))
        time.sleep(1)
        t["stop_order_id"], t["stop_where"] = None, "local"
        return True

    def legs_to_local(self, sym, why, skip=None):
        for o in self.open_trades(sym):
            if o is skip or o["stop_where"] != "alpaca":
                continue
            if self.cancel_leg(o, why):
                self.say("LEG->LOCAL", LINE_BY_KEY[o["line"]], "%s %s %d: stop %.2f moved from Alpaca to the local "
                         "keeper (%s)" % (sym, SIDEW[o["side"]], o["qty"], o["stop"], why))

    def send_delta(self, sym, signed, line, ref, why):
        """Plain market orders for `signed` shares of sym, split at zero so no order crosses long/short.
        Returns (filled signed qty, avg price, [order ids], [rejection messages])."""
        net = self.net(sym)
        parts = []
        if signed > 0 and net < 0:
            c = min(signed, -net)
            parts = [c, signed - c]
        elif signed < 0 and net > 0:
            c = min(-signed, net)
            parts = [c, -signed - c]
        else:
            parts = [abs(signed)]
        word = "buy" if signed > 0 else "sell"
        got, cost, ids, rej = 0, 0.0, [], []
        for i, q in enumerate(p for p in parts if p > 0):
            order = {"symbol": sym, "qty": str(q), "side": word, "type": "market", "time_in_force": "day"}
            if len([p for p in parts if p > 0]) > 1:
                self.say("SPLIT", line, "%s %d %s split at zero (account net %+d): part %d of %d = %s %d" % (
                    word, abs(signed), sym, net, i + 1, len([p for p in parts if p > 0]), word, q))
            r = self.submit(order, line, ref)
            if r is None:
                rej.append("refused (not the shadow account)")
                break
            if isinstance(r, dict):
                rej.append(r["rejected"])
                break
            fq, px, oid, _ = r
            got += fq
            cost += fq * px
            ids.append(oid)
            if fq < q:
                break
        return (got if signed > 0 else -got), (cost / got if got else None), ids, rej

    # ------------------------------------------------ entries and exits
    def enter(self, line, side, qty, stop, ref, why, sim_key, entry_hm):
        key, name, ids, card = line
        sym = card["sym"]
        word = "buy" if side > 0 else "sell"
        others = [o for o in self.open_trades(sym)]
        same = all(o["side"] == side for o in others)
        net = self.net(sym) if self.mode == "live" else self.ledger_net(sym)
        realised = self.realised()
        if self.L["limit_hit"] is None and max(0.0, -realised) + RISK > DAY_LIMIT:
            self.L["limit_hit"] = {"time": self.stamp(), "line": name, "realised": round(realised, 2)}
            self.say("LIMIT-OFF", line, "the $750 daily limit (switched off here) would have refused this entry: "
                     "realised $%+.2f + $100 risk > $750; sent anyway" % realised)
        how, fill, oid, leg, got, rej = None, None, None, None, 0, []
        if same and net * side >= 0:
            order = {"symbol": sym, "qty": str(qty), "side": word, "type": "market", "time_in_force": "day",
                     "order_class": "oto", "stop_loss": {"stop_price": "%.2f" % stop}}
            r = self.submit(order, line, ref)
            if isinstance(r, tuple):
                got, fill, oid, o = r
                how = "OTO market, stop leg at Alpaca"
                if self.mode == "live":
                    leg = next((x.get("id") for x in (o.get("legs") or []) if x.get("type") in ("stop", "stop_limit")),
                               None)
                    if not leg:
                        self.say("NOTE", line, "no stop leg found on order %s: the stop is kept locally" % oid[:8])
                else:
                    leg = "dry-leg"
            elif isinstance(r, dict) and any(w in r["rejected"].lower() for w in ("insufficient qty", "held_for_orders",
                                                                                 "wash trade")):
                self.legs_to_local(sym, "Alpaca refused the OTO: %s" % r["rejected"][:80])
                got, fill, ids_, rej = self.send_delta(sym, side * qty, line, ref, why)
                got, oid, how = abs(got), (ids_[0] if ids_ else None), "plain market after a refused OTO, stop local"
            else:
                rej = [r["rejected"]] if isinstance(r, dict) else ["refused (not the shadow account)"]
        else:
            self.legs_to_local(sym, "%s opening %s while the account holds lines the other way" % (name, SIDEW[side]))
            got, fill, ids_, rej = self.send_delta(sym, side * qty, line, ref, why)
            if not got and rej and any(w in " ".join(rej).lower() for w in ("insufficient qty", "held_for_orders",
                                                                           "wash trade")):
                self.legs_to_local(sym, "retry after: %s" % rej[0][:80])
                got, fill, ids_, rej = self.send_delta(sym, side * qty, line, ref, why)
            got, oid, how = abs(got), (ids_[0] if ids_ else None), "plain market (other side held), stop local"
        if not got:
            self.say("NO-ENTRY", line, "%s %s %d not opened: %s (no fill recorded)" % (sym, SIDEW[side], qty,
                                                                                       "; ".join(rej) or "?"))
            return None
        t = {"id": "%s-%s-%d" % (key, entry_hm.replace(":", ""), len(self.L["trades"]) + 1), "line": key, "name": name,
             "card": ids[0], "symbol": sym, "side": side, "qty": got, "ref": ref, "entry": round(fill, 4),
             "stop": round(stop, 2), "stop0": round(stop, 2), "stop_where": "alpaca" if leg else "local",
             "stop_order_id": leg, "parent_id": oid, "armed": False, "best": fill,
             "arm": tw.cents(fill + side * ARM / got, side, "target"), "lock": tw.cents(fill + side * LOCK / got, side,
                                                                                       "stop"),
             "take": round(fill + side * TAKE / got, 4), "status": "open", "opened": self.iso(),
             "opened_hm": entry_hm, "sim_key": sim_key, "why_in": why, "exit": None, "why": None, "usd": None}
        self.L["trades"].append(t)
        self.log_fill(line, sym, word, got, fill, oid, "entry", why)
        self.say("ENTRY", line, "%s %s %d | fill %.2f (ref %.2f) | stop %.2f %s | arm %.2f lock %.2f take %.2f | %s | "
                 "why: %s" % (sym, word.upper(), got, fill, ref, stop,
                              "at Alpaca (leg %s)" % (leg[:8] if leg else "") if leg else "LOCAL keeper",
                              t["arm"], t["lock"], t["take"], how, why))
        self.save()
        return t

    def iso(self):
        return (ny(self.clock) if self.clock is not None else now()).isoformat(timespec="seconds")

    def close_filled(self, t, px, why, oid):
        line = LINE_BY_KEY[t["line"]]
        if why.startswith("stop") and t["armed"]:
            why = why.replace("stop", "trail", 1)
        t.update(status="closed", exit=round(px, 4), why=why, closed=self.iso(), stop_order_id=None,
                 usd=round(t["side"] * (px - t["entry"]) * t["qty"], 2))
        self.log_fill(line, t["symbol"], "sell" if t["side"] > 0 else "buy", t["qty"], px, oid, "exit", why)
        self.say("EXIT", line, "%s %s %d closed | fill %.2f | $%+.2f | why: %s | entry %.2f at %s" % (
            t["symbol"], SIDEW[t["side"]], t["qty"], px, t["usd"], why, t["entry"], t["opened_hm"]))
        self.save()

    def close(self, t, why, ref):
        """Market exit of one line's shares (its leg cancelled first). A rejected exit stays open and is retried."""
        line = LINE_BY_KEY[t["line"]]
        if t["stop_where"] == "alpaca" and t.get("stop_order_id"):
            if not self.cancel_leg(t, why):
                if t["status"] == "closed":
                    return True
                t["pending_exit"] = why
                return False
        got, px, ids, rej = self.send_delta(t["symbol"], -t["side"] * t["qty"], line, ref, why)
        if abs(got) == t["qty"]:
            t.pop("pending_exit", None)
            self.close_filled(t, px, why, ids[0] if ids else None)
            return True
        if got:
            gq = abs(got)
            done = dict(t, qty=gq, id=t["id"] + "p")
            t["qty"] -= gq
            self.L["trades"].append(done)
            self.close_filled(done, px, why + " (part)", ids[0] if ids else None)
        t["pending_exit"] = why
        self.say("EXIT-FAILED", line, "%s %s %d still open, exit retried each pass: %s" % (
            t["symbol"], SIDEW[t["side"]], t["qty"], "; ".join(rej) or "?"))
        self.save()
        return False

    # ------------------------------------------------ the keeper (Major's rule, per line, account 2 only)
    def keep(self, bars, at_open=False):
        """bars: {sym: {"o","h","l","c"}} (live and dry: the latest trade as one tick). Replay walks each minute twice:
        at its open (gaps through the stop or the take) and through its high and low."""
        for t in list(self.open_trades()):
            b = bars.get(t["symbol"])
            line = LINE_BY_KEY[t["line"]]
            if t.get("pending_exit"):
                if b:
                    self.close(t, t["pending_exit"], b["c"])
                continue
            if self.mode == "live" and t["stop_where"] == "alpaca" and t.get("stop_order_id"):
                st, o = http("GET", PAPER + "/orders/" + t["stop_order_id"])
                if isinstance(o, dict):
                    if o.get("status") == "filled":
                        self.close_filled(t, float(o["filled_avg_price"]), "stop leg filled at Alpaca", o.get("id"))
                        continue
                    if o.get("status") == "replaced" and o.get("replaced_by"):
                        t["stop_order_id"] = o["replaced_by"]
                    elif o.get("status") in ("canceled", "expired", "rejected"):
                        t["stop_order_id"], t["stop_where"] = None, "local"
                        self.say("LEG->LOCAL", line, "stop leg is %s at Alpaca: stop %.2f kept by the local keeper" % (
                            o.get("status"), t["stop"]))
            if not b:
                continue
            s = t["side"]
            simulated_leg = self.mode != "live" or t["stop_where"] == "local"
            if at_open:
                if s * (b["o"] - t["stop"]) <= 0:
                    self.stop_out(t, b["o"], "stop (opened through it)")
                elif s * (b["o"] - t["take"]) >= 0:
                    self.close(t, "take +$400 (this line)", b["o"])
                continue
            if simulated_leg and ((s > 0 and b["l"] <= t["stop"]) or (s < 0 and b["h"] >= t["stop"])):
                self.stop_out(t, t["stop"] if self.mode == "replay" else b["c"], "stop")
                continue
            hit = (s > 0 and b["h"] >= t["take"]) or (s < 0 and b["l"] <= t["take"])
            if hit:
                self.close(t, "take +$400 (this line)", t["take"] if self.mode == "replay" else b["c"])
                continue
            t["best"] = max(t["best"], b["h"]) if s > 0 else min(t["best"], b["l"])
            if not t["armed"] and s * (t["best"] - t["arm"]) >= 0:
                t["armed"] = True
                self.say("ARMED", line, "+$200 reached (best %.2f): stop to lock +$100 at %.2f, then trail %.1f%%" % (
                    t["best"], t["lock"], TRAIL))
            if not t["armed"]:
                continue
            tr = t["best"] * (1 - s * TRAIL / 100.0)
            new = tw.cents(max(t["lock"], tr) if s > 0 else min(t["lock"], tr), s, "stop")
            better = (new > t["stop"] + 0.004) if s > 0 else (new < t["stop"] - 0.004)
            room = (new <= b["c"] - 0.02) if s > 0 else (new >= b["c"] + 0.02)
            if self.mode == "replay":
                room = True                       # the replay moves the stop for the next minute, as the engine does
            if not (better and room):
                continue
            self.move_stop(t, new, b["c"])
        self.save()

    def stop_out(self, t, px, why):
        line = LINE_BY_KEY[t["line"]]
        if self.mode == "live":
            if t["stop_where"] == "alpaca":
                return                            # the leg at Alpaca does it; the next pass reads its fill
            self.close(t, why + " (local keeper)", px)
            return
        if t["stop_where"] == "alpaca":
            self.say("WOULD-FILL", line, "stop leg %.2f would fill at Alpaca (assumed %.2f)" % (t["stop"], px))
            self.close_filled(t, px, why + " (Alpaca leg, assumed)", None)
        else:
            self.say("WOULD-SEND", line, "DRY-RUN local stop %.2f crossed: would send %s %d %s market" % (
                t["stop"], "sell" if t["side"] > 0 else "buy", t["qty"], t["symbol"]))
            self.close_filled(t, px, why + " (local keeper, assumed)", None)

    def move_stop(self, t, new, price):
        line = LINE_BY_KEY[t["line"]]
        old = t["stop"]
        if t["stop_where"] == "alpaca" and self.mode == "live":
            if not self.guard("stop change %s" % t["stop_order_id"]):
                return
            st, o = http("PATCH", PAPER + "/orders/" + t["stop_order_id"], {"stop_price": "%.2f" % new})
            if st != 200 or not isinstance(o, dict):
                self.say("REJECTED", line, "stop move %.2f -> %.2f refused by Alpaca: HTTP %s %s" % (
                    old, new, st, json.dumps(o) if isinstance(o, dict) else o))
                return
            t["stop_order_id"] = o.get("id") or t["stop_order_id"]
        elif t["stop_where"] == "alpaca":
            pass                                  # dry / replay: the PATCH it would send is printed below
        t["stop"] = new
        self.say("STOP-MOVED", line, "%s %s %d stop %.2f -> %.2f (%s, price %.2f)%s" % (
            t["symbol"], SIDEW[t["side"]], t["qty"], old, new, "at Alpaca" if t["stop_where"] == "alpaca" else "local",
            price, " DRY-RUN would PATCH the leg" if (self.mode != "live" and t["stop_where"] == "alpaca") else ""))

    # ------------------------------------------------ one minute of signals
    def on_minute(self, Y, px):
        """Y: the day's closed bars plus the forming minute (last bar). px: {sym: price now}."""
        D, sims = signals(Y)
        B = D["B"]
        syn = len(B) - 1
        m_now = B[syn]["m"]
        # 1. signal exits (and the notes when the replay and the live line part ways)
        for t in list(self.open_trades()):
            line = LINE_BY_KEY[t["line"]]
            mt = next((x for x in sims.get(t["line"], []) if "%d|%d" % (B[x["e"]]["t"], x["side"]) == t["sim_key"]),
                      None)
            if mt is None:
                self.note_once("gone|" + t["id"], "NOTE", line, "the replay no longer shows the %s %s trade (bars "
                               "revised); the live keeper keeps it" % (t["opened_hm"], SIDEW[t["side"]].lower()))
                continue
            if mt["why"] == "signal" and mt["j"] <= syn:
                self.close(t, "signal: the card's %s check wants %s" % (hm(B[mt["j"] - 1]["m"]), "flat or the other side"),
                           px.get(t["symbol"]))
            elif mt["why"] in ("stop", "trail", "take"):
                self.note_once("diverge|" + t["id"], "NOTE", line, "the replay's own %s exit at %s (%.2f) did not happen "
                               "live; the live keeper decides" % (mt["why"], hm(B[mt["j"]]["m"]), mt["x"]))
        # 2. entries
        for key, name, ids, card in fs.LINES:
            line = LINE_BY_KEY[key]
            sym = card["sym"]
            BB = D["TQ"] if sym == "TQQQ" else B
            for x in sims.get(key, []):
                sk = "%d|%d" % (B[x["e"]]["t"], x["side"])
                ak = key + "|" + sk
                if ak in self.L["acted"]:
                    continue
                late = syn - x["e"]
                ehm = hm(B[x["e"]]["m"])
                if late > LATE_MAX:
                    self.L["acted"].append(ak)
                    if self.L.get("started_m") is not None and B[x["e"]]["m"] >= self.L["started_m"]:
                        self.say("SKIP", line, "replay entry %s %s at %s seen %d minutes late: not taken" % (
                            sym, SIDEW[x["side"]], ehm, late))
                    else:
                        self.say("SKIP", line, "replay entry %s %s at %s came before the runner was watching: not taken"
                                 % (sym, SIDEW[x["side"]], ehm))
                    continue
                if x["why"] != "open (marked)":
                    self.L["acted"].append(ak)
                    self.say("SKIP", line, "replay trade %s %s at %s opened and closed (%s) before the runner saw it"
                             % (sym, SIDEW[x["side"]], ehm, x["why"]))
                    continue
                self.L["acted"].append(ak)
                if m_now > LAST_ENTRY_MIN:
                    self.say("SKIP", line, "entry after 15:53: not taken (flat at 15:54)")
                    continue
                held = [t for t in self.open_trades(sym) if t["line"] == key]
                if held and held[0]["side"] == x["side"]:
                    self.say("SKIP", line, "replay entry %s %s at %s: the line still holds its %s trade (the live keeper "
                             "did not stop it): no second position" % (sym, SIDEW[x["side"]], ehm, held[0]["opened_hm"]))
                    continue
                for t in held:
                    self.close(t, "the card entered the other side at %s" % ehm, px.get(sym))
                if any(t["line"] == key for t in self.open_trades(sym)):
                    self.say("SKIP", line, "entry %s not sent: the line's earlier trade could not be closed" % ehm)
                    continue
                ref = px.get(sym)
                if ref is None:
                    self.say("SKIP", line, "no %s price now: entry not sent" % sym)
                    continue
                stop, side = x["S0"], x["side"]
                if late == 0:
                    qty = x["q"]
                else:
                    if side * (ref - stop) <= 0.02:
                        self.say("SKIP", line, "late entry (%s, %d min): price %.2f already past the stop %.2f" % (
                            ehm, late, ref, stop))
                        continue
                    qty = int(math.floor(RISK / abs(ref - stop) + 1e-9))
                bad = self.sanity(sym, side, qty, ref, stop, BB[syn - 1]["c"] if BB and syn >= 1 and BB[syn - 1] else ref)
                if bad:
                    self.say("SANITY", line, "entry %s %s %d not sent: %s" % (sym, SIDEW[side], qty, bad))
                    continue
                why = self.entry_why(card, B, x, D) + (" (seen %d min late: market now, shares for $100 at the stop)"
                                                        % late if late else "")
                self.enter(line, side, qty, stop, ref, why, sk, hm(m_now))
        self.save()

    def entry_why(self, card, B, x, D):
        if card["kind"] == "orb":
            o = D.get("orb") or {}
            return "Card 46 band touch at %s (bands %.2f / %.2f)" % (hm(B[x["e"]]["m"]), o.get("dn", 0), o.get("up", 0))
        if card["kind"] == "want":
            return "%s check on the %s bar wants %s" % (card["name"], hm(B[x["e"] - 1]["m"]), SIDEW[x["side"]])
        return "%s signal on the %s bar" % (card["name"], hm(B[x["e"] - 1]["m"]))

    @staticmethod
    def sanity(sym, side, qty, ref, stop, last_close):
        if sym not in SYMS:
            return "symbol %s is not QQQ/TQQQ" % sym
        if int(qty) != qty or qty < 1:
            return "share count %s is not a whole number >= 1" % qty
        if qty * ref > MAX_NOTIONAL:
            return "notional $%.0f over $%.0f" % (qty * ref, MAX_NOTIONAL)
        if last_close and abs(ref / last_close - 1) > 0.02:
            return "price %.2f is more than 2%% from the last bar %.2f" % (ref, last_close)
        if side * (ref - stop) <= 0 or abs(ref - stop) / ref > 0.05:
            return "stop %.2f is not on the loss side within 5%% of %.2f" % (stop, ref)
        return None

    # ------------------------------------------------ 15:54
    def flatten(self, px):
        for t in list(self.open_trades()):
            self.close(t, "flat 15:54", px.get(t["symbol"]))
        if self.mode == "live" and self.guard("15:54 clean-up"):
            st, oo = http("GET", PAPER + "/orders?status=open&symbols=QQQ,TQQQ&nested=false")
            for o in (oo if isinstance(oo, list) else []):
                if self.guard("cancel of open order %s" % o["id"]):
                    http("DELETE", PAPER + "/orders/" + o["id"])
                    self.say("FLAT", None, "cancelled open order %s %s %s %s" % (o["id"][:8], o.get("side"),
                                                                              o.get("qty"), o.get("symbol")))
            for sym in SYMS:
                n = self.net(sym)
                if n:
                    self.say("FLAT", None, "residual %s %+d on account 2 after the line exits: closing it" % (sym, n))
                    self.send_delta(sym, -n, None, None, "residual at 15:54")
        self.say("FLAT", None, "15:54: every line flat. Day $%+.2f on %d trades%s" % (
            self.realised(), len([t for t in self.L["trades"] if t["status"] == "closed"]),
            ("; the $750 limit would first have refused an entry at %s (%s)" % (
                self.L["limit_hit"]["time"], self.L["limit_hit"]["line"])) if self.L["limit_hit"] else ""))
        self.save()


# ---------------------------------------------------------------- modes

def run_replay(day, feed):
    R = Runner("replay", day, feed)
    today = now().date()
    now_ts = int(time.time())
    X = fs.fetch(day, feed, now_ts - now_ts % 60 if day == today else None)
    if "error" in X:
        print("FS2 REPLAY %s: %s" % (day, X["error"]))
        return 1
    if fs.dix.is_early_close(day):
        print("FS2 REPLAY %s: early close day, not traded (pre-registered)" % day)
        return 1
    R.L["started_m"] = FIRST_MIN
    print("FS2 REPLAY %s (%s). Card %s. No orders: every order is printed as DRY-RUN would send. Bars QQQ %s %d "
          "(%s..%s), TQQQ %d. Fills assumed at the forming minute's open (stops at the stop, the take at +$400)." % (
              day, LABEL, CARD, X["feed"].upper(), len(X["raw"]), hm(X["bars"][0]["m"]), hm(X["bars"][-1]["m"]),
              X["n_tq"]))
    bars, TQ = X["bars"], X["TQ"]
    for k, b in enumerate(bars):
        if b["m"] < FIRST_MIN:
            continue
        R.clock = b["t"]
        tq = TQ[k] if TQ else None
        if b["m"] >= FLAT_MIN:
            R.flatten({"QQQ": b["o"], "TQQQ": tq["o"] if tq else None})
            break
        bar = {"QQQ": b}
        if tq:
            bar["TQQQ"] = tq
        R.keep(bar, at_open=True)
        Y = with_forming(X, b["t"], b["o"], tq["o"] if tq else None)
        R.on_minute(Y, {"QQQ": b["o"], "TQQQ": tq["o"] if tq else None})
        R.keep(bar)
    else:
        print("FS2 REPLAY %s: data ends at %s (day not over); open lines marked at the last close." % (
            day, hm(bars[-1]["m"])))
    status_print(R.L, {"QQQ": bars[-1]["c"], "TQQQ": (TQ[-1] or {}).get("c") if TQ else None})
    # the same day through free_shadow.py's own engine, as a cross-check of the runner (information only)
    D, sims = signals(X, bars[-1]["m"] < 954)
    print("Cross-check, free_shadow.py engine on the same bars (fills at the next bar open, Card 46 at the band, "
          "Lag-1 to 15:59): " + ", ".join("%s %d trade(s) $%+.2f" % (LINE_BY_KEY[k][1], len(v),
                                                                     sum(x["pnl"] + 2 * fs.COST * x["q"] for x in v))
                                        for k, v in sims.items() if v))
    return 0


def run_clock(mode, feed):
    day = now().date()
    ok, seen, why = account_check()            # first, before any file or order
    if mode == "live" and not ok:
        print("REFUSED: not the shadow account (%s). Nothing sent; the runner stops." % why, flush=True)
        return 2
    R = Runner(mode, day, feed)
    lock = open(os.path.join(R.dir, "runner.lock"), "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("FS2 another runner holds %s: not starting a second one" % os.path.join(R.dir, "runner.lock"))
        return 1
    if mode == "live":
        R.say("START", None, "LIVE on %s (%s). Card %s. Every order re-checks the account first." % (seen, LABEL, CARD))
        R.L["account"] = seen
    else:
        R.say("START", None, "DRY-RUN (no order is sent). Account check for information: %s%s" % (
            "OK, " if ok else "REFUSED: not the shadow account, ", why))
    now_m = now().hour * 60 + now().minute
    if R.L.get("started_m") is None:
        R.L["started_m"] = max(now_m, FIRST_MIN)
        R.L["started"] = now().isoformat(timespec="seconds")
    if mode == "live":
        for sym in SYMS:
            n, ln = R.net(sym), R.ledger_net(sym)
            if n != ln:
                R.say("NOTE", None, "account 2 holds %s %+d, the ledger's open lines add up to %+d" % (sym, n, ln))
    R.save()
    last_min, last_keep = None, 0.0
    while True:
        t = now()
        if t.weekday() >= 5:
            R.say("END", None, "weekend: nothing to do")
            break
        m = t.hour * 60 + t.minute
        if m >= FLAT_MIN:
            R.flatten(latest_prices())
            break
        if m < FIRST_MIN:
            time.sleep(min(30, max(1, (FIRST_MIN - m) * 60 - t.second)))
            continue
        mts = int(t.timestamp()) // 60 * 60
        if mts != last_min and t.second >= 2:
            last_min = mts
            try:
                X = None
                for _ in range(10):                  # wait (up to ~20 s) for the just-closed bar to be published
                    fresh_day(day)
                    X = fs.fetch(day, feed, mts)
                    if "error" in X or (X["raw"] and X["raw"][-1]["t"] >= mts - 60):
                        break
                    time.sleep(2)
                if "error" in X:
                    R.say("NOTE", None, "no signals this minute: %s" % X["error"])
                else:
                    if X["raw"][-1]["t"] < mts - 60:
                        R.say("NOTE", None, "the %s bar is not in the feed yet: filled flat" % hm(m - 1))
                    px = latest_prices()
                    if px.get("QQQ"):
                        R.on_minute(with_forming(X, mts, px["QQQ"], px.get("TQQQ")), px)
            except Exception as e:  # keep running: the stops at Alpaca and the local keeper still protect
                R.say("ERROR", None, "minute %s: %r" % (hm(m), e))
        if time.time() - last_keep >= 5:
            last_keep = time.time()
            try:
                if R.open_trades():
                    px = latest_prices()
                    R.keep({s: {"o": p, "h": p, "l": p, "c": p} for s, p in px.items()})
            except Exception as e:
                R.say("ERROR", None, "keeper: %r" % e)
        time.sleep(1)
    status_print(R.L, latest_prices())
    return 0


def status_print(L, px=None):
    px = px or {}
    print("FREE SHADOW LIVE status %s (%s, mode %s, account %s). Card %s." % (
        L.get("date"), LABEL, L.get("mode"), L.get("account") or "-", CARD))
    tot_r, tot_o = 0.0, 0.0
    for key, name, ids, card in fs.LINES:
        ts = [t for t in L.get("trades", []) if t["line"] == key]
        r = sum(t["usd"] for t in ts if t["status"] == "closed" and t.get("usd") is not None)
        op = [t for t in ts if t["status"] == "open"]
        o = 0.0
        pos = "flat"
        if op:
            t = op[0]
            p = px.get(t["symbol"])
            o = t["side"] * (p - t["entry"]) * t["qty"] if p else 0.0
            pos = "%s %d @%.2f stop %.2f (%s)%s" % (SIDEW[t["side"]], t["qty"], t["entry"], t["stop"], t["stop_where"],
                                                   (" open $%+.2f" % o) if p else "")
        tot_r += r
        tot_o += o
        print("  %-16s %-5s %2d closed $%+9.2f | now %s" % (name, card["sym"], len([t for t in ts if t["status"] ==
                                                                                       "closed"]), r, pos))
    print("  TOTAL realised $%+.2f, open $%+.2f, day $%+.2f (before costs)" % (tot_r, tot_o, tot_r + tot_o))
    for sym in SYMS:
        print("  ledger net %s %+d" % (sym, sum(t["side"] * t["qty"] for t in L.get("trades", [])
                                                if t["status"] == "open" and t["symbol"] == sym)))
    h = L.get("limit_hit")
    print("  $750 limit (off): %s" % (("would first have refused an entry at %s (%s, realised $%+.2f)" % (
        h["time"], h["line"], h["realised"])) if h else "not reached"))


def status(which, rdate):
    d = BASE if which == "live" else (os.path.join(BASE, "dry") if which == "dry" else
                                      os.path.join(BASE, "replay", rdate))
    try:
        L = json.load(open(os.path.join(d, "ledger.json")))
    except (OSError, ValueError):
        print("No ledger at %s" % os.path.join(d, "ledger.json"))
        return 1
    px = latest_prices()
    status_print(L, px)
    if which == "live":
        ok, seen, why = account_check()
        if not ok:
            print("  account 2 positions not read: REFUSED: not the shadow account (%s)" % why)
        else:
            for sym in SYMS:
                st, p = http("GET", PAPER + "/positions/" + sym)
                print("  account 2 %s position: %s" % (sym, (p.get("qty") if isinstance(p, dict) and st == 200 else 0)))
    return 0


def main():
    ap = argparse.ArgumentParser(description="Free shadow desk on a second paper account (%s)" % LABEL)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="read GET /v2/account and say whether orders would be allowed")
    r = sub.add_parser("run", help="dry run by default; --live sends real paper orders to account 2 only")
    g = r.add_mutually_exclusive_group()
    g.add_argument("--live", action="store_true", help="REAL paper orders (needs SHADOW_ACCOUNT_NUMBER)")
    g.add_argument("--dry-run", action="store_true", default=True, help="print the orders, send none (default)")
    g.add_argument("--replay", metavar="DATE", help="walk DATE minute by minute; no orders, no account calls")
    r.add_argument("--feed", choices=["iex", "sip"], default="iex")
    s = sub.add_parser("status", help="per line position and today's dollars on account 2 (from the ledger)")
    s.add_argument("--dry", action="store_true")
    s.add_argument("--replay", metavar="DATE")
    a = ap.parse_args()
    os.makedirs(BASE, exist_ok=True)
    if a.cmd == "check":
        ok, seen, why = account_check()
        print(("OK: %s; orders would be allowed" % why) if ok else ("REFUSED: not the shadow account (%s)" % why))
        return 0 if ok else 2
    if a.cmd == "status":
        return status("replay" if a.replay else ("dry" if a.dry else "live"), a.replay)
    if a.replay:
        return run_replay(core.parse_date(a.replay), a.feed)
    return run_clock("live" if a.live else "dry", a.feed)


if __name__ == "__main__":
    sys.exit(main())
