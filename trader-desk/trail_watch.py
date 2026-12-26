"""Trailing stop keeper for the MP paper lines (Jose, 10 Dec 2026: risk a fixed $200 a trade on QQQ and $100
on TQQQ, trail the stop, keep the bracket).

Alpaca does not take a trailing stop as a bracket leg, so each entry is a normal bracket (stop one risk away:
$200 QQQ, $100 TQQQ; take-profit 3 risks away) and this script moves the bracket's STOP LEG behind the best
price, one risk / shares behind it, and only ever in the trade's favour. The stop itself sits at Alpaca, so if this script stops,
the last stop still protects the trade (never worse than the first risk).

PAPER ONLY: the only order URL is https://paper-api.alpaca.markets. Keys come from the network proxy
(the headers carry the word placeholder).

  python3 trail_watch.py add --card ID --symbol QQQ --side 1 --qty 74 --entry 632.10 \
          --stop-order ORDER_ID --target 636.15 [--parent ORDER_ID] [--sim]
  python3 trail_watch.py close --card ID --exit P [--why signal]
  python3 trail_watch.py levels --entry P --side 1 --qty 74 --symbol QQQ  the bracket's first stop and take-profit
  python3 trail_watch.py ensure     start the keeper in the background if it is not running
  python3 trail_watch.py status     print the lines
  python3 trail_watch.py run        the loop itself (every 15 s until 15:55 New York time)
  python3 trail_watch.py once [--dry]  one pass (--dry: no orders changed)

Files (outside git): ../trader/desk/trail_state.json, trail_log.jsonl, trail_watch.pid.
"""
import argparse
import datetime as dt
import fcntl
import json
import math
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account_lock  # noqa: E402
DESK = os.environ.get("TRAIL_DESK") or os.path.join(HERE, "..", "trader", "desk")
STATE = os.path.join(DESK, "trail_state.json")
LOG = os.path.join(DESK, "trail_log.jsonl")
LOCK = os.path.join(DESK, "trail_state.lock")
PID = os.path.join(DESK, "trail_watch.pid")
PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2/stocks/trades/latest"
RISK_BY = {"QQQ": 200.0, "TQQQ": 100.0}  # Jose, 11 Dec 2026 ~00:00 ET: $200 on QQQ, $100 on TQQQ
# MAJOR'S RULE (Major, Mon 14 Dec 2026 ~09:20 ET, all 15 paper lines): risk $100 a trade (shares cut so a
# stop-out at the card's own stop loses $100), no fixed take-profit; at +$200 (2:1) the stop jumps to lock +$100
# and then trails 0.5% behind the best price, only in the trade's favour. Order: market entry + stop leg (oto).
MAJOR = {"risk_usd": 100.0, "arm_usd": 200.0, "lock_usd": 100.0, "trail_pct": 0.5}
NY = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder", "Accept": "application/json"}


_lock_said = [0.0]


def now():
    return dt.datetime.now(NY)


def log(**kw):
    kw["t"] = now().isoformat(timespec="seconds")
    with open(LOG, "a") as f:
        f.write(json.dumps(kw) + "\n")


def http(method, url, body=None):
    if not (url.startswith(PAPER) or url.startswith(DATA)):
        raise SystemExit("refused: not the paper or data URL")
    if url.startswith(PAPER):
        no = account_lock.refuse(write=method != "GET")
        if no:
            return 0, no
    data = json.dumps(body).encode() if body is not None else None
    hd = dict(H, **({"Content-Type": "application/json"} if body is not None else {}))
    req = urllib.request.Request(url, data=data, headers=hd, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        e.close()
        return e.code, txt


class Locked:
    def __enter__(self):
        self.f = open(LOCK, "a")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        try:
            self.s = json.load(open(STATE))
        except (OSError, ValueError):
            self.s = {"lines": []}
        return self.s

    def __exit__(self, *a):
        if a[0] is None:
            tmp = STATE + ".tmp"
            json.dump(self.s, open(tmp, "w"), indent=1)
            os.replace(tmp, STATE)
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def cents(x, side, kind):
    """Round a stop so the risk never exceeds the line's risk (long stop up, short stop down); a target toward price."""
    if kind == "stop":
        return math.ceil(x * 100 - 1e-6) / 100 if side > 0 else math.floor(x * 100 + 1e-6) / 100
    return math.floor(x * 100 + 1e-6) / 100 if side > 0 else math.ceil(x * 100 - 1e-6) / 100


def levels(entry, side, qty, symbol):
    d = RISK_BY[symbol] / qty
    return cents(entry - side * d, side, "stop"), cents(entry + side * 3 * d, side, "target")


def major_size(entry, stop, side):
    """Major's rule: shares so the loss at the card's own stop is at most $100; arm and lock prices."""
    d = abs(entry - stop)
    if d <= 0 or (side > 0 and stop >= entry) or (side < 0 and stop <= entry):
        raise SystemExit("the stop must be below a long entry / above a short entry")
    qty = int(math.floor(MAJOR["risk_usd"] / d + 1e-9))
    if qty < 1:
        raise SystemExit("stop too far: one share would risk more than $100")
    return {"qty": qty, "stop": round(stop, 2), "risk_usd": round(qty * d, 2),
            "arm": cents(entry + side * MAJOR["arm_usd"] / qty, side, "target"),
            "lock": cents(entry + side * MAJOR["lock_usd"] / qty, side, "stop"), "trail_pct": MAJOR["trail_pct"]}


def add(a):
    side = 1 if int(a.side) > 0 else -1
    if getattr(a, "mode", None) == "major":
        if a.stop is None:
            raise SystemExit("--mode major needs --stop (the stop leg actually sent)")
        m = {"arm": cents(a.entry + side * MAJOR["arm_usd"] / a.qty, side, "target"),
             "lock": cents(a.entry + side * MAJOR["lock_usd"] / a.qty, side, "stop")}
        line = {"card": a.card, "symbol": a.symbol, "side": side, "qty": a.qty, "entry": a.entry, "mode": "major",
                "risk": round(abs(a.entry - a.stop) * a.qty, 2), "arm": m["arm"], "lock": m["lock"],
                "trail_pct": MAJOR["trail_pct"], "armed": False, "best": a.entry, "stop": a.stop, "target": None,
                "stop_order_id": a.stop_order, "parent_id": a.parent, "sim": bool(a.sim), "status": "open",
                "opened": now().isoformat(timespec="seconds")}
        with Locked() as s:
            for x in s["lines"]:
                if x["card"] == a.card and x["status"] == "open":
                    x["status"] = "replaced"
            s["lines"].append(line)
        log(event="add", **line)
        print(json.dumps(line))
        return
    stop, tgt = levels(a.entry, side, a.qty, a.symbol)
    line = {"card": a.card, "symbol": a.symbol, "side": side, "qty": a.qty, "entry": a.entry,
            "risk": RISK_BY[a.symbol], "trail_ps": RISK_BY[a.symbol] / a.qty, "best": a.entry, "stop": a.stop if a.stop else stop,
            "target": a.target if a.target else tgt, "stop_order_id": a.stop_order, "parent_id": a.parent,
            "sim": bool(a.sim), "status": "open", "opened": now().isoformat(timespec="seconds")}
    with Locked() as s:
        for x in s["lines"]:
            if x["card"] == a.card and x["status"] == "open":
                x["status"] = "replaced"
        s["lines"].append(line)
    log(event="add", **line)
    print(json.dumps(line))


def prices(symbols):
    st, d = http("GET", DATA + "?symbols=" + ",".join(sorted(symbols)) + "&feed=iex")
    if st != 200:
        return {}
    return {k: v["p"] for k, v in d.get("trades", {}).items()}


def leg_fill(x):
    """If the bracket closed at Alpaca, return (price, why); None if the stop leg is still working."""
    st, o = http("GET", PAPER + "/orders/" + x["stop_order_id"])
    if st != 200:
        return None
    if o.get("status") == "filled":
        return float(o["filled_avg_price"]), "stop"
    if o.get("status") in ("new", "accepted", "held", "pending_replace", "partially_filled"):
        return None
    if o.get("status") == "replaced" and o.get("replaced_by"):
        x["stop_order_id"] = o["replaced_by"]
        return None
    if x.get("parent_id"):
        st, p = http("GET", PAPER + "/orders/" + x["parent_id"] + "?nested=true")
        if st == 200:
            for leg in p.get("legs") or []:
                if leg.get("status") == "filled":
                    return float(leg["filled_avg_price"]), "target" if leg.get("type") == "limit" else "stop"
    return 0.0, "closed elsewhere (" + str(o.get("status")) + ")"


# JOSE'S TAKE-PROFIT. First version (Mon 14 Dec 2026 ~11:47 ET): +$200 on the whole trade (every open line in the
# same symbol and direction together). Changed the same evening (Jose, ~16:55 ET: "We go with 350 per line"), after
# batches 108, 108b and 108c: the shared take closed several lines at once when each was up only a little, so the
# take is now counted PER LINE (per card and symbol). When one line's own open profit reaches +$350 the keeper
# cancels that line's stop leg and closes that line's shares at market (now +$400, see below). Other lines keep running. Major's per-line
# lock (+$100 once a line is up +$200) and the 0.5% trail still run below the take.
# Raised to +$400 per line (Jose, Mon 14 Dec 2026 ~21:00 ET: "We're 400. We're 400, please."), batch 108's frozen pick.
# Lowered to +$200 per line (Jose, Tue 15 Dec 2026 ~12:30 ET: "It's better to bank 200 at a time and carry on the
# whole day banking, instead of waiting for one miracle bank of 400."). Batch 108 P200 (passed). The take now fires
# at the same +$200 that arms Major's lock, so a line that reaches +$200 is closed and banked.
# Back to +$400 per line (Jose, Tue 15 Dec 2026 ~12:58 ET: "Back to 400"), after batch 119 showed the live desk with
# JB-1 v6 makes less at +$200 than at +$400 in every period.
# Lowered to +$100 per line (Jose, Wed 16 Dec 2026 ~11:42 ET, an executive decision for him and Major: "instead
# of 400, it's 100. Every time we are plus 100 in the trade, you bank it, regardless of anything ... at least we
# secure the 100 every time"). The $100 risk at the card's stop stays. Not backtested yet (batch 144 has the lock
# and take variants); a line that reaches +$100 is closed and banked, so Major's +$200 lock no longer comes into play.
TAKE_USD = 100.0


def take_profit(s, px, dry=False):
    for x in s["lines"]:
        if x["status"] != "open" or x.get("mode") != "major" or px.get(x["symbol"]) is None:
            continue
        sym, side, p = x["symbol"], x["side"], px[x["symbol"]]
        pnl = side * (p - x["entry"]) * x["qty"]
        if pnl < TAKE_USD:
            continue
        log(event="take profit", symbol=sym, side=side, pnl=round(pnl, 2), price=p, cards=[x["card"]])
        if dry:
            continue
        fill = None
        if not x["sim"] and x.get("local"):
            if now().strftime("%H:%M") >= "15:54":
                continue
            if book_close(x, "take profit: this line +$%.0f" % pnl) is None:
                log(event="take profit REFUSED", symbol=sym, card=x["card"], answer="book close incomplete")
            continue
        if not x["sim"]:
            if x.get("stop_order_id"):
                http("DELETE", PAPER + "/orders/" + x["stop_order_id"])
            time.sleep(1)
            st, o = http("POST", PAPER + "/orders", {"symbol": sym, "qty": str(x["qty"]), "side": "buy" if side < 0 else "sell",
                                                     "type": "market", "time_in_force": "day"})
            if st not in (200, 201) or not isinstance(o, dict):
                log(event="take profit REFUSED", symbol=sym, card=x["card"], http=st, answer=str(o)[:300])
                continue
            for _ in range(20):
                time.sleep(1)
                st2, o2 = http("GET", PAPER + "/orders/" + o["id"])
                if isinstance(o2, dict) and o2.get("status") == "filled":
                    fill = float(o2["filled_avg_price"])
                    break
            log(event="take profit filled", symbol=sym, card=x["card"], qty=x["qty"], fill=fill, order=o.get("id"))
        ex = (fill if (not x["sim"] and fill) else round(p + (0.01 if side < 0 else -0.01), 2))
        x.update(status="closed", exit=ex, why="take profit: this line +$%.0f" % pnl,
                 closed=now().isoformat(timespec="seconds"))


# PER-CARD BOOKS (Jose, Wed 16 Dec 2026 ~13:58 ET: "fix that the pot isn't shared ... One strategy cannot affect
# the other strategy because we're testing every single one"). All main-account cards trade in one Alpaca account,
# which keeps ONE net QQQ position and holds stop legs against it, so a card could not open against another card's
# position (JB-1 buys were blocked 11:44-13:50 by the Card 46 short). Book mode: when a card opens against another
# card's open line, or any line on the symbol is already in book mode, every open line on that symbol moves to a
# LOCAL stop kept here (its Alpaca stop leg is cancelled), and the new card's shares go as plain market orders split
# at zero (no single order crosses long/short). Each card keeps its own shares, stop, +$100 bank and result in
# trail_state.json; Alpaca only sees the net. A local stop is checked every 5 s on the latest trade and closed at
# market. If the account is found flat while the book still has open lines (the 15:54 flatten or a hand close), the
# book lines are marked closed and nothing is sent. Same design as the shadow account (research/free_shadow_live.py).
# Risk rules are unchanged: $100 risk per card, the daily loss limit (per card from 16 Dec ~14:30 ET) and the guard.

def net_qty(sym):
    st, p = http("GET", PAPER + "/positions/" + sym)
    if st == 404:
        return 0
    if st != 200 or not isinstance(p, dict):
        raise RuntimeError("position read failed: HTTP %s %s" % (st, str(p)[:200]))
    return int(round(float(p["qty"])))


def wait_fill(oid, tries=30):
    for _ in range(tries):
        time.sleep(1)
        st, o = http("GET", PAPER + "/orders/" + oid)
        if isinstance(o, dict) and o.get("status") == "filled":
            return float(o["filled_avg_price"]), int(round(float(o["filled_qty"])))
        if isinstance(o, dict) and o.get("status") in ("canceled", "rejected", "expired"):
            return None, int(round(float(o.get("filled_qty") or 0)))
    return None, 0


def send_delta(sym, signed, why):
    """Plain market orders for `signed` shares of sym, split at zero. Returns (avg fill, shares filled, ids, errors)."""
    net = net_qty(sym)
    parts = [-net, signed + net] if (net != 0 and (net > 0) != (signed > 0) and abs(signed) > abs(net)) else [signed]
    tot, val, ids, errs = 0, 0.0, [], []
    for q in parts:
        st, o = http("POST", PAPER + "/orders", {"symbol": sym, "qty": str(abs(q)), "side": "buy" if q > 0 else "sell",
                                                 "type": "market", "time_in_force": "day"})
        if st not in (200, 201) or not isinstance(o, dict) or not o.get("id"):
            errs.append("Alpaca HTTP %s: %s" % (st, str(o)[:300]))
            break
        ids.append(o["id"])
        f, n = wait_fill(o["id"])
        if f is None:
            errs.append("order %s not filled (filled %d)" % (o["id"], n))
            break
        tot += n
        val += f * n
    fill = round(val / tot, 6) if tot else None
    log(event="book order", symbol=sym, shares=signed, net_before=net, parts=parts, fill=fill, filled=tot, orders=ids,
        errors=errs, why=why)
    return fill, tot, ids, errs


def book_active(s, sym):
    return any(x["status"] == "open" and x["symbol"] == sym and x.get("local") and not x["sim"] for x in s["lines"])


def needs_book(s, sym, side):
    """True when a new line on `side` must go through the book (another card is open the other way, or book mode)."""
    return book_active(s, sym) or any(x["status"] == "open" and x["symbol"] == sym and x["side"] != side
                                      and not x["sim"] for x in s["lines"])


def to_local(s, sym):
    """Move every open real line on sym to a local stop: cancel its Alpaca stop leg (a leg that already filled closes
    the line instead)."""
    for x in s["lines"]:
        if x["status"] != "open" or x["symbol"] != sym or x["sim"] or x.get("local"):
            continue
        oid = x.get("stop_order_id")
        if oid:
            http("DELETE", PAPER + "/orders/" + oid)
            for _ in range(10):
                time.sleep(0.5)
                st, o = http("GET", PAPER + "/orders/" + oid)
                if isinstance(o, dict) and o.get("status") in ("canceled", "filled", "expired", "rejected"):
                    break
            if isinstance(o, dict) and o.get("status") == "filled":
                x.update(status="closed", exit=float(o["filled_avg_price"]), why="stop",
                         closed=now().isoformat(timespec="seconds"))
                log(event="closed", card=x["card"], exit=x["exit"], why="stop (leg filled while moving to book)")
                continue
            if not (isinstance(o, dict) and o.get("status") in ("canceled", "expired")):
                raise RuntimeError("could not cancel the stop leg %s of %s (status %s)"
                                   % (oid, x["card"], o.get("status") if isinstance(o, dict) else o))
        x.update(local=True, stop_order_id=None, alpaca_leg_cancelled=oid)
        log(event="moved to book (local stop)", card=x["card"], stop=x["stop"], leg=oid)


def book_open(card, sym, side, qty, stop):
    """Open a card's line through the book: move lines on sym to local stops, send split market orders, register."""
    with Locked() as s:
        to_local(s, sym)
        fill, n, ids, errs = send_delta(sym, side * qty, "book open " + card)
        if not n:
            return {"ok": False, "errors": errs}
        m = {"arm": cents(fill + side * MAJOR["arm_usd"] / n, side, "target"),
             "lock": cents(fill + side * MAJOR["lock_usd"] / n, side, "stop")}
        for x in s["lines"]:
            if x["card"] == card and x["status"] == "open":
                x["status"] = "replaced"
        line = {"card": card, "symbol": sym, "side": side, "qty": n, "entry": fill, "mode": "major",
                "risk": round(abs(fill - stop) * n, 2), "arm": m["arm"], "lock": m["lock"],
                "trail_pct": MAJOR["trail_pct"], "armed": False, "best": fill, "stop": stop, "target": None,
                "stop_order_id": None, "parent_id": ids[0], "orders": ids, "local": True, "sim": False,
                "status": "open", "opened": now().isoformat(timespec="seconds")}
        s["lines"].append(line)
        log(event="add", **line)
    return {"ok": True, "fill": fill, "qty": n, "orders": ids, "errors": errs, "line": line}


def book_close(x, why):
    """Close one local line at market (split at zero). Returns the fill or None."""
    fill, n, ids, errs = send_delta(x["symbol"], -x["side"] * x["qty"], "book close %s: %s" % (x["card"], why))
    if n >= x["qty"]:
        x.update(status="closed", exit=fill, why=why, closed=now().isoformat(timespec="seconds"))
        log(event="closed", card=x["card"], exit=fill, why=why, orders=ids)
        return fill
    if n:
        x["qty"] -= n
    log(event="book close INCOMPLETE", card=x["card"], filled=n, left=x["qty"], errors=errs)
    return None


def own_close(x, why):
    """Close one card's own open line at market (card flip, Jose 16 Dec 2026 ~14:50 ET: "Build card flip").
    A book line closes through book_close. An Alpaca-stop line has its own stop leg cancelled first (only its own),
    then the market order; if that leg filled meanwhile, the line was stopped and nothing more is sent."""
    if x.get("local"):
        return book_close(x, why)
    oid = x.get("stop_order_id")
    if oid:
        http("DELETE", PAPER + "/orders/" + oid)
        o = None
        for _ in range(10):
            time.sleep(0.5)
            st, o = http("GET", PAPER + "/orders/" + oid)
            if isinstance(o, dict) and o.get("status") in ("canceled", "filled", "expired", "rejected"):
                break
        if isinstance(o, dict) and o.get("status") == "filled":
            x.update(status="closed", exit=float(o["filled_avg_price"]), why="stop",
                     closed=now().isoformat(timespec="seconds"))
            log(event="closed", card=x["card"], exit=x["exit"], why="stop (leg filled before the flip close)")
            return x["exit"]
        if not (isinstance(o, dict) and o.get("status") in ("canceled", "expired")):
            log(event="own close REFUSED", card=x["card"], leg=oid,
                answer=str(o.get("status") if isinstance(o, dict) else o)[:200])
            return None
        x.update(stop_order_id=None, alpaca_leg_cancelled=oid)
    fill, n, ids, errs = send_delta(x["symbol"], -x["side"] * x["qty"], "own close %s: %s" % (x["card"], why))
    if n >= x["qty"]:
        x.update(status="closed", exit=fill, why=why, closed=now().isoformat(timespec="seconds"))
        log(event="closed", card=x["card"], exit=fill, why=why, orders=ids)
        return fill
    if n:
        x["qty"] -= n
    # the leg is gone: keep the rest under a local stop so it is never left without one
    x.update(local=True)
    log(event="own close INCOMPLETE", card=x["card"], filled=n, left=x["qty"], errors=errs)
    return None


def book_reconcile(s, px_syms):
    """If the account is flat while the book holds open local lines, they were closed elsewhere: mark them closed."""
    for sym in px_syms:
        loc = [x for x in s["lines"] if x["status"] == "open" and x["symbol"] == sym and x.get("local") and not x["sim"]]
        if not loc:
            continue
        ledger = sum(x["side"] * x["qty"] for x in s["lines"] if x["status"] == "open" and x["symbol"] == sym
                     and not x["sim"])
        if ledger != 0 and net_qty(sym) == 0:
            for x in s["lines"]:
                if x["status"] == "open" and x["symbol"] == sym and not x["sim"]:
                    x.update(status="closed", exit=0.0, why="closed elsewhere (account flat)",
                             closed=now().isoformat(timespec="seconds"))
                    log(event="closed", card=x["card"], why="closed elsewhere (account flat)")


# PER-CARD DAILY LOSS LIMIT (Jose, Wed 16 Dec 2026 ~14:30 ET: "All cards can't share the same 750-day loss limit.
# Make it for each card so they're not shared ... Each card has its own stop daily loss limit. Like that, we can test
# everyone."). Was one $750 limit shared by all paper lines on the account. Now each card may lose at most $750 a day
# of its OWN realised trades (from this file's closed lines, real fills only): a new entry needs the card's realised
# loss today + the new trade's risk <= $750. Other cards' losses do not count. The $100 risk per trade is unchanged.
CARD_DAY_LIMIT = 750.0


def card_day(card, s=None):
    """(realised P&L today for this card, closed lines today with no known exit price)."""
    if s is None:
        try:
            s = json.load(open(STATE))
        except (OSError, ValueError):
            s = {"lines": []}
    today = now().date().isoformat()
    pnl, unknown = 0.0, 0
    for x in s["lines"]:
        if x.get("card") != card or x.get("sim") or x.get("status") != "closed":
            continue
        if not str(x.get("closed") or x.get("opened") or "").startswith(today):
            continue
        if not x.get("exit"):
            unknown += 1
            continue
        pnl += x["side"] * (float(x["exit"]) - float(x["entry"])) * x["qty"]
    return round(pnl, 2), unknown


def flip_close(keep_side, why, dry=False):
    """Jose's trend-flip rule (14 Dec 2026): when the trend turns, close every open line on the
    other side (cancel its stop leg, one market order per symbol), so the desk can trade the new side."""
    out = []
    with Locked() as s:
        groups = {}
        for x in s["lines"]:
            if x["status"] == "open" and x["side"] != keep_side:
                groups.setdefault((x["symbol"], x["side"]), []).append(x)
        for (sym, side), xs in groups.items():
            log(event="trend flip close", symbol=sym, side=side, cards=[x["card"] for x in xs], why=why)
            if dry:
                out.append((sym, side, [x["card"] for x in xs], None))
                continue
            for x in xs:
                if x.get("stop_order_id"):
                    http("DELETE", PAPER + "/orders/" + x["stop_order_id"])
            time.sleep(1)
            qty = sum(x["qty"] for x in xs)
            fill, n, ids, errs = send_delta(sym, -side * qty, "trend flip close")
            o = {"id": ids[0] if ids else None}
            if n < qty:
                log(event="trend flip close REFUSED", symbol=sym, filled=n, answer="; ".join(errs)[:300])
                out.append((sym, side, [x["card"] for x in xs], "REFUSED %s" % "; ".join(errs)[:200]))
                continue
            for x in xs:
                x.update(status="closed", exit=fill, why="trend flip: " + why, closed=now().isoformat(timespec="seconds"))
            log(event="trend flip close filled", symbol=sym, qty=qty, fill=fill, order=o.get("id"))
            out.append((sym, side, [(x["card"], x["qty"], x["entry"]) for x in xs], fill))
    return out


def one_pass(dry=False):
    no = None if dry else account_lock.refuse(write=False)
    if no:                                       # another window's account: touch no line, open or closed
        if time.time() - _lock_said[0] > 60:
            _lock_said[0] = time.time()
            log(event="account lock", err=no)
        return 1
    with Locked() as s:
        open_ = [x for x in s["lines"] if x["status"] == "open"]
        if not open_:
            return 0
        px = prices({x["symbol"] for x in open_})
        if not dry:
            book_reconcile(s, {x["symbol"] for x in open_})
        take_profit(s, px, dry)
        open_ = [x for x in open_ if x["status"] == "open"]
        for x in open_:
            p = px.get(x["symbol"])
            side = x["side"]
            if not x["sim"] and x.get("stop_order_id"):
                done = leg_fill(x)
                if done:
                    x.update(status="closed", exit=done[0], why=done[1], closed=now().isoformat(timespec="seconds"))
                    log(event="closed", card=x["card"], exit=done[0], why=done[1])
                    continue
            if p is None:
                continue
            if x.get("local") and not x["sim"] and not dry:
                if now().strftime("%H:%M") >= "15:54":
                    continue  # the 15:54 flatten closes the account; the book only reconciles after it
                if (side > 0 and p <= x["stop"]) or (side < 0 and p >= x["stop"]):
                    book_close(x, "stop (local %.2f, last %.2f)" % (x["stop"], p))
                    continue
            if x["sim"]:
                if (side > 0 and p <= x["stop"]) or (side < 0 and p >= x["stop"]):
                    ex = round(min(p, x["stop"]) - 0.01, 2) if side > 0 else round(max(p, x["stop"]) + 0.01, 2)
                    x.update(status="closed", exit=ex, why="stop (simulated)", closed=now().isoformat(timespec="seconds"))
                    log(event="closed", card=x["card"], exit=ex, why="stop (simulated)")
                    continue
                if x.get("target") is not None and ((side > 0 and p >= x["target"]) or (side < 0 and p <= x["target"])):
                    x.update(status="closed", exit=x["target"], why="target (simulated)",
                             closed=now().isoformat(timespec="seconds"))
                    log(event="closed", card=x["card"], exit=x["target"], why="target (simulated)")
                    continue
            x["best"] = max(x["best"], p) if side > 0 else min(x["best"], p)
            if x.get("mode") == "major":
                if not x["armed"] and ((side > 0 and x["best"] >= x["arm"]) or (side < 0 and x["best"] <= x["arm"])):
                    x["armed"] = True
                    log(event="armed +$200", card=x["card"], best=x["best"], lock=x["lock"])
                if not x["armed"]:
                    continue
                tr = x["best"] * (1 - side * x["trail_pct"] / 100.0)
                new = cents(max(x["lock"], tr) if side > 0 else min(x["lock"], tr), side, "stop")
            else:
                new = cents(x["best"] - side * x["trail_ps"], side, "stop")
            better = (new > x["stop"] + 0.004) if side > 0 else (new < x["stop"] - 0.004)
            room = (new <= p - 0.02) if side > 0 else (new >= p + 0.02)
            if not (better and room):
                continue
            if x.get("local") and not dry:
                log(event="trail (local)", card=x["card"], old=x["stop"], new=new, price=p)
                x["stop"] = new
                continue
            if x["sim"] or dry:
                log(event="trail" + (" dry" if dry else " sim"), card=x["card"], old=x["stop"], new=new, price=p)
                if not dry:
                    x["stop"] = new
                continue
            st, o = http("PATCH", PAPER + "/orders/" + x["stop_order_id"], {"stop_price": "%.2f" % new})
            if st == 200 and isinstance(o, dict):
                log(event="trail", card=x["card"], old=x["stop"], new=new, price=p, order=o.get("id"))
                x["stop"] = new
                x["stop_order_id"] = o.get("id") or x["stop_order_id"]
            else:
                log(event="trail refused", card=x["card"], new=new, price=p, http=st, answer=str(o)[:300])
        return len(open_)


def alive():
    try:
        pid = int(open(PID).read().strip())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


def run():
    open(PID, "w").write(str(os.getpid()))
    log(event="start", pid=os.getpid())
    try:
        while True:
            t = now()
            if t.hour * 60 + t.minute >= 15 * 60 + 55 or t.weekday() >= 5:
                break
            try:
                one_pass()
            except Exception as e:  # keep the keeper alive; the stop at Alpaca still protects
                log(event="error", err=repr(e)[:300])
            time.sleep(5)
    finally:
        log(event="stop", pid=os.getpid())
        try:
            os.remove(PID)
        except OSError:
            pass


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("add")
    a.add_argument("--card", required=True)
    a.add_argument("--symbol", required=True, choices=["QQQ", "TQQQ"])
    a.add_argument("--side", required=True, type=int)
    a.add_argument("--qty", required=True, type=int)
    a.add_argument("--entry", required=True, type=float)
    a.add_argument("--stop", type=float, help="the stop actually sent (default: one risk away)")
    a.add_argument("--target", type=float)
    a.add_argument("--stop-order", dest="stop_order")
    a.add_argument("--parent")
    a.add_argument("--sim", action="store_true")
    a.add_argument("--mode", choices=["major"], help="Major's rule: no target, at +$200 lock +$100 and trail 0.5%%")
    ms = sp.add_parser("major", help="Major's rule: shares for $100 risk at the card's own stop, arm and lock prices")
    ms.add_argument("--entry", required=True, type=float)
    ms.add_argument("--stop", required=True, type=float, help="the card's own stop price")
    ms.add_argument("--side", required=True, type=int)
    c = sp.add_parser("close", help="mark a line closed (the check exit or the 15:54 flatten closed it)")
    c.add_argument("--card", required=True)
    c.add_argument("--exit", required=True, type=float)
    c.add_argument("--why", default="signal")
    fl = sp.add_parser("flip", help="trend flip: close every open line on the other side of --side")
    fl.add_argument("--side", required=True, type=int, help="the NEW trend side to keep: 1 up, -1 down")
    fl.add_argument("--why", default="watcher confirmed a new trend")
    fl.add_argument("--dry", action="store_true")
    bk = sp.add_parser("book", help="open a card's line through the per-card book (local stop, split market orders)")
    bk.add_argument("--card", required=True)
    bk.add_argument("--symbol", required=True, choices=["QQQ", "TQQQ"])
    bk.add_argument("--side", required=True, type=int)
    bk.add_argument("--qty", required=True, type=int)
    bk.add_argument("--stop", required=True, type=float)
    md = sp.add_parser("mode", help="prints book or oto: how a new line on --side must be sent")
    md.add_argument("--symbol", required=True, choices=["QQQ", "TQQQ"])
    md.add_argument("--side", required=True, type=int)
    cl = sp.add_parser("closeline", help="close a card's own open line at market (signal exit or card flip; book or Alpaca-stop line)")
    cl.add_argument("--card", required=True)
    cl.add_argument("--why", default="signal")
    cdl = sp.add_parser("cardloss", help="this card's own daily loss limit: realised today and room for a new trade")
    cdl.add_argument("--card", required=True)
    cdl.add_argument("--risk", type=float, default=100.0, help="the new trade's risk in dollars")
    sp.add_parser("ensure")
    sp.add_parser("status")
    sp.add_parser("run")
    o = sp.add_parser("once")
    o.add_argument("--dry", action="store_true")
    lv = sp.add_parser("levels")
    lv.add_argument("--entry", required=True, type=float)
    lv.add_argument("--side", required=True, type=int)
    lv.add_argument("--qty", required=True, type=int)
    lv.add_argument("--symbol", required=True, choices=["QQQ", "TQQQ"])
    a = ap.parse_args()
    if a.cmd == "flip":
        for r in flip_close(1 if a.side > 0 else -1, a.why, a.dry):
            print(json.dumps(r))
        return
    if a.cmd == "cardloss":
        pnl, unknown = card_day(a.card)
        loss = max(0.0, -pnl)
        ok = loss + a.risk <= CARD_DAY_LIMIT
        print(json.dumps({"card": a.card, "realised_today": pnl, "unknown_exits": unknown, "limit": CARD_DAY_LIMIT,
                          "risk": a.risk, "verdict": "OK" if ok else "BLOCKED by this card's daily loss limit"}))
        if not ok:
            sys.exit(3)
        return
    if a.cmd == "mode":
        try:
            s = json.load(open(STATE))
        except (OSError, ValueError):
            s = {"lines": []}
        print("book" if needs_book(s, a.symbol, 1 if a.side > 0 else -1) else "oto")
        return
    if a.cmd == "book":
        side = 1 if a.side > 0 else -1
        if (side > 0 and a.stop >= 1e9) or a.qty < 1:
            raise SystemExit("bad qty")
        r = book_open(a.card, a.symbol, side, a.qty, a.stop)
        print(json.dumps({k: r.get(k) for k in ("ok", "fill", "qty", "orders", "errors")}))
        if not r["ok"]:
            sys.exit(2)
        return
    if a.cmd == "closeline":
        with Locked() as s:
            xs = [x for x in s["lines"] if x["card"] == a.card and x["status"] == "open" and not x["sim"]]
            for x in xs:
                print(json.dumps({"card": x["card"], "side": x["side"], "qty": x["qty"], "exit": own_close(x, a.why)}))
            if not xs:
                print(json.dumps({"card": a.card, "note": "no open line"}))
        return
    if a.cmd == "major":
        print(json.dumps(major_size(a.entry, a.stop, 1 if a.side > 0 else -1)))
        return
    if a.cmd == "add":
        if not a.sim and not a.stop_order:
            raise SystemExit("a real line needs --stop-order (the bracket's stop leg id)")
        add(a)
    elif a.cmd == "close":
        with Locked() as s:
            n = 0
            for x in s["lines"]:
                if x["card"] == a.card and x["status"] == "open":
                    x.update(status="closed", exit=a.exit, why=a.why, closed=now().isoformat(timespec="seconds"))
                    n += 1
        log(event="closed", card=a.card, exit=a.exit, why=a.why)
        print("closed %d line(s)" % n)
    elif a.cmd == "levels":
        s, t = levels(a.entry, 1 if a.side > 0 else -1, a.qty, a.symbol)
        print(json.dumps({"stop": s, "take_profit": t, "risk_usd": RISK_BY[a.symbol],
                          "risk_per_share": round(RISK_BY[a.symbol] / a.qty, 4)}))
    elif a.cmd == "ensure":
        pid = alive()
        if pid:
            print("running, pid %d" % pid)
        else:
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "run"], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=open(os.path.join(DESK, "trail_watch.err"), "a"))
            print("started, pid %d" % p.pid)
    elif a.cmd == "status":
        try:
            s = json.load(open(STATE))
        except (OSError, ValueError):
            s = {"lines": []}
        print("keeper: %s" % ("running, pid %d" % alive() if alive() else "not running"))
        for x in s["lines"]:
            print(json.dumps({k: x.get(k) for k in ("card", "symbol", "side", "qty", "entry", "best", "stop",
                                                     "target", "mode", "armed", "lock", "sim", "status", "exit", "why")}))
    elif a.cmd == "run":
        if alive():
            raise SystemExit("already running")
        run()
    elif a.cmd == "once":
        print("open lines: %d" % one_pass(a.dry))


if __name__ == "__main__":
    main()
