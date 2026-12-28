"""EMA CARDS v1: the trader's eight batch 148 EMA lines (E1, E1-200, E7, E3, E5, E4, E8, E2), version T100 (the card's
own exit plus Major's +$100 take per line), trading REAL PAPER orders on the window 6 paper account PA3WILC1Z (v3; PA38KEE0K before v3), each
line on its own (own stop, own ledger line, own $750 day limit, own buying-power pot B / 8). A forward paper test on
Jose's word, NOT an approval of any card.

Jose, Wed 16 Dec 2026 evening, about the eight batch 148 lines: "let's not waste a window. Let's test these ones on
paper trades tomorrow." Then "use window 6 for the EMA cards" (v1 and v2 named PA38KEE0K; v3: PA3WILC1Z, Jose's Alpaca "6").
Pre-registered in research/cards/ema-cards-v1.json and research/ema_cards_prereg.md (commit 9a4e07d) before this code.
Version v3 (17 Dec): rules as v2, account PA3WILC1Z (window 6); pre-registered in research/cards/ema-cards-v3.json, commit 459a3af.

SIGNAL ENGINE: research/run_batch148.py (commit 76a081d), IMPORTED, not re-written: its Series / EMA / VWAP / buckets,
its card event functions (day_events) and its simulator (sim_day, T100). Every minute the runner rebuilds each card's
day point in time, exactly as run_batch148.brute_day does: the indicator history (earlier sessions) is marked, today's
CLOSED 1-minute bars are added with only the buckets whose clock end has passed, and sim_day runs on the closed bars
plus the forming minute (open = high = low = close = the latest trade). sim_day's buying-power cap (run_batch148.BP) is
set to the card's own pot P in this process, so the simulator sizes exactly as the runner: shares = min(floor(100 /
|entry - stop|), floor(P / entry)). The runner mirrors the simulator per card:
  * an entry at the forming minute (market entry; a stop order the minute opened through) = a market order now;
  * a stop order touched inside a minute: between minute passes the latest IEX trade is read every 3 s and sim_day is
    run again with the forming minute's high / low so far; a touch = a market order at once (stop orders are held by
    the runner, never rested at Alpaca);
  * an exit of a held trade (signal exit at the forming open, a stop or take the live keeper did not catch) = a market
    exit now; E3's swing-low trail is applied from the same events (sim_day's rule);
  * an entry seen up to 2 minutes late (restart, missed touch) = market now unless the price is already past its stop.
Stops: an OTO stop leg at Alpaca while every open card is on one side; otherwise the legs move to the local keeper (3 s,
latest trade) and plain market orders are split at zero. Take +$100 (and E4's 2R, the nearer) from the REAL fill,
local keeper. Flat at 15:54:00 ET; early-close days: no trading.

OFF: Trend Watcher, trend gate, desk.py guard, trail_watch.py, chop block, daily goal. Nothing here imports desk.py,
trail_watch.py or free_shadow_live.py; the broker code below follows research/original_cards_live.py's model.

SAFETY: orders only to https://paper-api.alpaca.markets/v2. Before EVERY order action (new order, cancel, stop change)
GET /v2/account is read; refused unless account_number == EMA_ACCOUNT_NUMBER == PA3WILC1Z; ALWAYS refused for
PA3Z6NPEH, PA3I64VLC, PA3U28DVH, PA31UCWGG, PA38KEE0K and any account number not starting "PA". Dry run is the default.
QQQ only. Keys never printed (APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder; the proxy injects them).

Usage (APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder in front of each):
  python3 research/ema_cards_live.py check                                   OK only on PA3WILC1Z
  EMA_ACCOUNT_NUMBER=PA3WILC1Z python3 research/ema_cards_live.py run --live   REAL paper orders
  python3 research/ema_cards_live.py run                                     dry run on the live clock (sends nothing)
  python3 research/ema_cards_live.py run --replay 2026-12-10 [--buying-power B] [--hist full|60]
  python3 research/ema_cards_live.py run --sim-clock 2026-12-10              the clock loop on a simulated clock
  python3 research/ema_cards_live.py verify 2026-12-04 ... [--buying-power B]  replay vs batch 148 + causal + notional
  python3 research/ema_cards_live.py status [--dry | --replay DATE]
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
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
import desk_core as core  # noqa: E402
import desk_data as data  # noqa: E402
import desk_index as dix  # noqa: E402
import run_batch148 as b148  # noqa: E402  (the signal engine; importing it reads no data)

NY = ZoneInfo("America/New_York")
CARD_FILE = "research/cards/ema-cards-v3.json"  # v3: rules as v2, account PA3WILC1Z (window 6)
T100_ON = False   # v2 (default, live): each card's own exit only. --v1 (replays only) sets True: +$100 take
LOOK_GATE = None   # v5 (--v5): path of the standing look file; new entries need a fresh look that allows the side
LOOK_MAX_S = 360   # v5: a look older than 6 minutes does not count
GROUP_TAKE = None  # v4 (--v4, live allowed): +$100 per card (T100) and all open lines banked at +$100 together
LABEL = "forward paper test on Jose's word; not approved"
INTENDED = "PA3WILC1Z"   # v3: Jose's Alpaca label "6"
FORBIDDEN = {"PA3Z6NPEH": "the MAIN desk account", "PA3I64VLC": "the Original Cards account",
             "PA3U28DVH": "Account 2", "PA31UCWGG": "window 4's account", "PA38KEE0K": "window 5's account"}
PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2"
BASE = os.path.join(ROOT, "trader", "desk", "ema_acct")
SYM = "QQQ"
KEYS = ("e1", "e1g", "e7", "e3", "e5", "e4", "e8", "e2")
CARD_OF = {"e1": "E1", "e1g": "E1-200", "e7": "E7", "e3": "E3", "e5": "E5", "e4": "E4", "e8": "E8", "e2": "E2"}
STOP_ENTRY = ("e1", "e1g", "e7", "e3", "e2")       # batch 148 stop-order entries (held by the runner)
FIRST_MIN = 9 * 60 + 31
FLAT_M = b148.FLAT_M                               # 15:54
RISK, DAY_LOSS, TAKE = b148.RISK, b148.DAY_LIMIT, b148.TAKE
LATE_MAX = 2
KEEP_S = 3
HIST_N = 60                                        # earlier sessions of history live (EMAs continuous)
DEFAULT_BP = 200000.0
MATCH_BP = 1600000.0                               # P = 200,000 = batch 148's floor(200,000 / entry) cap
SIDEW = {1: "LONG", -1: "SHORT"}
VERIFY_DAYS = ("2026-12-04", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10")


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def ny(ts):
    return dt.datetime.fromtimestamp(ts, NY)


def m_of(ts):
    t = ny(ts)
    return t.hour * 60 + t.minute


def load_cards():
    doc = json.load(open(os.path.join(ROOT, CARD_FILE)))
    keys = tuple(c["key"] for c in doc["cards"])
    if keys != KEYS or any(CARD_OF[c["key"]] != c["line"] for c in doc["cards"]):
        raise SystemExit("card file %s lists %s, expected %s" % (CARD_FILE, keys, KEYS))
    if set(CARD_OF.values()) != set(b148.CARDS) or int(doc["pot"]["cards"]) != len(KEYS):
        raise SystemExit("card file %s does not fit batch 148's cards %s" % (CARD_FILE, b148.CARDS))
    if doc.get("label") != LABEL:
        raise SystemExit("card file %s: label is not %r" % (CARD_FILE, LABEL))
    return {c["key"]: c for c in doc["cards"]}, doc


CARDS, DOC = load_cards()
NPOT = int(DOC["pot"]["cards"])


# ---------------------------------------------------------------- HTTP (paper and market data only)

def http(method, url, body=None):
    if not (url.startswith(PAPER + "/") or url.startswith(DATA + "/")):
        raise SystemExit("REFUSED: %s is not the paper or market-data URL" % url.split("?")[0])
    base = os.environ.get("APCA_API_BASE_URL", "")
    if base and "paper-api.alpaca.markets" not in base:
        raise SystemExit("REFUSED: APCA_API_BASE_URL is not the paper URL; this runner is paper only")
    hd = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID") or "placeholder",
          "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY") or "placeholder", "Accept": "application/json"}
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


def judge_account(seen, want):
    """(ok, reason) for an account number read from GET /v2/account and the EMA_ACCOUNT_NUMBER env value."""
    if not seen:
        return False, "no account number"
    if seen in FORBIDDEN:
        return False, "this is %s %s; EMA cards orders never go there" % (FORBIDDEN[seen], seen)
    if not seen.startswith("PA"):
        return False, "account %s is not a paper account (paper numbers start PA)" % seen
    if not want:
        return False, "account is %s and EMA_ACCOUNT_NUMBER is not set" % seen
    if want in FORBIDDEN:
        return False, "EMA_ACCOUNT_NUMBER is %s (%s): always refused" % (want, FORBIDDEN[want])
    if want != INTENDED:
        return False, "EMA_ACCOUNT_NUMBER is %s; it must be %s (window 6)" % (want, INTENDED)
    if seen != want:
        return False, "account is %s, EMA_ACCOUNT_NUMBER is %s" % (seen, want)
    return True, "EMA cards account %s (window 6)" % seen


def account_check():
    """(ok, account_number_seen, reason, account dict). A read only."""
    want = (os.environ.get("EMA_ACCOUNT_NUMBER") or "").strip()
    st, a = http("GET", PAPER + "/account")
    seen = a.get("account_number") if isinstance(a, dict) else None
    if st != 200 or not seen:
        return False, seen, "could not read the account (HTTP %s: %s)" % (st, str(a)[:200]), None
    ok, why = judge_account(seen, want)
    return ok, seen, why, a


def latest_price():
    st, d = http("GET", DATA + "/stocks/trades/latest?symbols=QQQ&feed=iex")
    try:
        return float(d["trades"][SYM]["p"]) if st == 200 else None
    except (KeyError, TypeError, ValueError):
        return None


# ---------------------------------------------------------------- data

def with_m(bars):
    return [dict(b, m=m_of(b["t"])) for b in bars]


def fill_gaps(bars):
    """A missing minute is filled flat at the last close (as original_cards_live.py)."""
    out = []
    for b in bars:
        while out and out[-1]["t"] + 60 < b["t"]:
            p = out[-1]["c"]
            out.append({"t": out[-1]["t"] + 60, "o": p, "h": p, "l": p, "c": p, "v": 0, "filled": True})
        out.append(b)
    return out


class Store(object):
    """Regular-session 1-minute bars by date. Research data (batch 148's own, run_batch88.load) when present, else
    the desk's minute caches (read only) and this runner's own cache (SIP, past days only)."""

    def __init__(self, research=True):
        self.research = {}
        if research:
            try:
                self.research = b148._cached_load()
            except (OSError, ValueError):
                self.research = {}
        self.main = data.Cache(os.path.join(ROOT, "trader", "desk", "cache"), 60)
        self.own = data.Cache(os.path.join(BASE, "cache"), 60)

    def day(self, d):
        if d in self.research:
            return self.research[d]
        for c in (self.main, self.own):
            if d.isoformat() in c.have(SYM):
                b = c.day(SYM, d)
                if b:
                    return with_m(dix.session_bars(b, d))
        return None

    def sessions_before(self, d, n=None, fetch=False):
        """[(date, bars)] of the sessions before d (all research sessions when n is None)."""
        if n is None and self.research:
            out = [(x, self.research[x]) for x in sorted(self.research) if x < d]
            k = max(self.research) if self.research else None
            x = (k or d) + dt.timedelta(days=1)
            while x < d:                                  # days after the research data, from the caches
                b = self.day(x) if x.weekday() < 5 else None
                if b:
                    out.append((x, b))
                x += dt.timedelta(days=1)
            return out
        n = n or HIST_N
        want, x = [], d - dt.timedelta(days=1)
        while len(want) < int(n * 1.6) + 10:
            if x.weekday() < 5:
                want.append(x)
            x -= dt.timedelta(days=1)
        want.reverse()
        if fetch:
            miss = [x for x in want if x not in self.research and x.isoformat() not in self.main.have(SYM)
                    and x.isoformat() not in self.own.have(SYM)]
            if miss:                                      # SIP, past days only (recent SIP is refused on this plan)
                data.ensure_history(self.own, [SYM], min(miss), max(miss))
        out = [(x, self.day(x)) for x in want]
        out = [(x, b) for x, b in out if b]
        return out[-n:]


# ---------------------------------------------------------------- the engine (batch 148's code, point in time)

class Engine(object):
    """Batch 148's Series built over the history, then today point in time (as run_batch148.brute_day)."""

    def __init__(self, day, hist):
        self.day = day
        self.S = b148.new_series()
        for d, bars in hist:
            for S in self.S:
                S.add(d, bars)
        self.marks = [S.mark() for S in self.S]
        prev = hist[-1][1] if hist else None
        self.prevH = max(x["h"] for x in prev) if prev else None
        self.prevL = min(x["l"] for x in prev) if prev else None
        self.nhist = len(hist)

    def events(self, Y, final=False):
        """Events {card: {j: [ev]}} for the bars Y (closed bars + the forming minute; final: the whole day)."""
        closed = Y if final else [b for b in Y if not b.get("forming")]
        now_m = None if final else Y[-1]["m"]
        for S, mk in zip(self.S, self.marks):
            S.rollback(mk)
            S.add(self.day, closed, now_m=now_m)
        V = b148.View(self.S[0], self.S[1], self.S[2], self.day, Y, self.prevH, self.prevL)
        return b148.day_events(V, Y)

    @staticmethod
    def sim(Y, EV, pot):
        """{key: rows} by run_batch148.sim_day (T100, cost 0), its buying-power cap set to the card's pot."""
        F = next((i for i, x in enumerate(Y) if x["m"] >= FLAT_M), len(Y))
        b148.BP = pot
        return {k: b148.sim_day(CARD_OF[k], None, Y, F, EV[CARD_OF[k]], 0.0, T100_ON) for k in KEYS}


def row(r):
    """A sim_day row as a dict."""
    return {"j": r[1], "side": r[2], "pnl": r[3], "why": r[4], "P": r[5], "q": r[6], "S0": r[7], "x": r[8],
            "risk": r[9], "take": r[10], "cap": r[11], "m": r[12]}


def forming(T, p, o=None, h=None, lo=None):
    o = p if o is None else o
    return {"t": T, "m": m_of(T), "o": o, "h": max(o, p, h if h is not None else p),
            "l": min(o, p, lo if lo is not None else p), "c": p, "v": 0, "forming": True}


# ---------------------------------------------------------------- the runner

class Runner(object):
    def __init__(self, mode, day, engine, tag=""):
        self.mode = mode                                      # live | dry | sim | replay
        self.day = day
        self.E = engine
        sub = {"live": None, "dry": "dry", "sim": os.path.join("sim", day.isoformat()),
               "replay": os.path.join("replay", day.isoformat() + tag)}[mode]
        self.dir = os.path.join(BASE, sub) if sub else BASE
        os.makedirs(self.dir, exist_ok=True)
        self.ledger_path = os.path.join(self.dir, "ledger.json")
        self.fills_path = os.path.join(self.dir, "fills.jsonl")
        if mode in ("sim", "replay") and os.path.exists(self.fills_path):
            os.remove(self.fills_path)
        self.clock = None
        self.EV = None
        self.out = []
        self.peak = {"ref": (0.0, None, 0), "mkt": (0.0, None, 0)}
        self.L = self.load()

    # ------------------------------------------------ ledger, printing
    def load(self):
        try:
            L = json.load(open(self.ledger_path))
        except (OSError, ValueError):
            L = None
        if L and L.get("date") == self.day.isoformat() and self.mode in ("live", "dry"):
            return L
        if L and L.get("date") != self.day.isoformat():
            if any(t["status"] == "open" for t in L.get("trades", [])):
                self.say("NOTE", None, "ledger of %s still shows open cards: check %s by hand" % (L.get("date"),
                                                                                            INTENDED))
            with open(os.path.join(self.dir, "ledger_history.jsonl"), "a") as f:
                f.write(json.dumps(L) + "\n")
        return {"date": self.day.isoformat(), "mode": self.mode, "card": CARD_FILE, "label": LABEL, "account": None,
                "started": None, "trades": [], "acted": [], "noted": [], "pot": None}

    def save(self):
        tmp = self.ledger_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.L, f, indent=1)
        os.replace(tmp, self.ledger_path)

    def ts(self):
        return self.clock if self.clock is not None else int(time.time())

    def stamp(self):
        if self.clock is not None:
            return ny(self.clock).strftime("%H:%M:%S" if self.mode == "sim" else "%H:%M")
        return dt.datetime.now(NY).strftime("%H:%M:%S")

    def iso(self):
        return ny(self.ts()).isoformat(timespec="seconds")

    def say(self, event, key, text):
        tag = {"live": "LIVE", "dry": "DRY-RUN", "sim": "SIM-CLOCK", "replay": "REPLAY"}[self.mode]
        nm = (" | %s" % CARD_OF[key]) if key else ""
        s = "EMA %s %s %s%s | %s" % (tag, self.stamp(), event, nm, text)
        if self.mode == "replay" and getattr(self, "quiet", False):
            self.out.append(s)
        else:
            print(s, flush=True)

    def note_once(self, k, event, key, text):
        if k in self.L["noted"]:
            return
        self.L["noted"].append(k)
        self.say(event, key, text)

    def open_trades(self):
        return [t for t in self.L["trades"] if t["status"] == "open"]

    def held(self, key):
        return [t for t in self.open_trades() if t["line"] == key]

    def ledger_net(self):
        return sum(t["side"] * t["qty"] for t in self.open_trades())

    def card_realised(self, key):
        return sum(t["usd"] for t in self.L["trades"] if t["line"] == key and t["status"] == "closed"
                   and t.get("usd") is not None)

    def log_fill(self, key, side_word, qty, price, oid, kind, why):
        rec = {"t": self.iso(), "date": self.day.isoformat(), "mode": self.mode, "line": key,
               "card": CARD_OF[key] if key else None, "symbol": SYM, "side": side_word, "qty": qty, "fill": price,
               "order_id": oid, "kind": kind, "why": why}
        if self.mode != "live":
            rec["assumed"] = "no order sent; fill assumed at the reference price"
        with open(self.fills_path, "a") as f:
            f.write(json.dumps(rec) + "\n")

    def track(self, p=None):
        op = self.open_trades()
        for k, v in (("ref", sum(t["qty"] * t["ref"] for t in op)), ("mkt", sum(t["qty"] * p for t in op) if p else 0)):
            if v > self.peak[k][0]:
                self.peak[k] = (v, self.stamp(), len(op))

    # ------------------------------------------------ pots: B read once a day, P = B / 8 per card, fixed
    def set_pot(self, B, source):
        old = self.L.get("pot")
        if old and old.get("date") == self.day.isoformat():
            self.say("POT", None, "today's pots kept from the ledger (restart): B $%.2f (%s, read %s), each card's pot "
                     "P = B / %d = $%.2f" % (old["B"], old["source"], old["read"], old["n"], old["P"]))
            return
        B = float(B) if B is not None and B > 0 else 0.0
        P = B / NPOT
        self.L["pot"] = {"date": self.day.isoformat(), "B": round(B, 2), "P": round(P, 2), "P_exact": P, "n": NPOT,
                         "source": source, "read": self.stamp()}
        self.say("POT", None, "buying_power B $%.2f (%s, read %s); each card's own pot P = B / %d = $%.2f, fixed for "
                 "the day; shares = min(floor(100 / |entry - stop|), floor(P / entry))%s" % (
                     B, source, self.stamp(), NPOT, P, "" if B > 0 else ". B is 0 or unreadable: NO card trades today"))
        self.save()

    def pot(self):
        p = self.L.get("pot")
        return p["P_exact"] if p and p.get("date") == self.day.isoformat() else 0.0

    # ------------------------------------------------ broker actions (every one guarded live)
    def guard(self, what):
        ok, seen, why, _ = account_check()
        if not ok:
            self.say("REFUSED", None, "REFUSED: not the EMA cards account (%s); %s not sent" % (why, what))
        return ok

    def net(self):
        if self.mode != "live":
            return self.ledger_net()
        st, p = http("GET", PAPER + "/positions/" + SYM)
        if st == 200 and isinstance(p, dict):
            return int(float(p.get("qty") or 0))
        return 0

    def submit(self, order, key, ref):
        """Live: guard, POST, wait for the fill. Returns (filled_qty, avg_price, order_id, order) or {"rejected"}."""
        if self.mode != "live":
            self.say("WOULD-SEND", key, "%s would send %s" % (self.mode.upper(), json.dumps(order)))
            return int(order["qty"]), ref, None, None
        if not self.guard("order %s %s %s" % (order["side"], order["qty"], order["symbol"])):
            return {"rejected": "refused (not the EMA cards account)"}
        st, o = http("POST", PAPER + "/orders", order)
        if st not in (200, 201) or not isinstance(o, dict) or not o.get("id"):
            msg = o.get("message") if isinstance(o, dict) else o
            self.say("REJECTED", key, "Alpaca rejected %s: HTTP %s %s" % (json.dumps(order), st,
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
        if last.get("status") not in ("rejected", "canceled", "expired", "filled"):
            if self.guard("cancel of unfilled order %s" % oid):
                http("DELETE", PAPER + "/orders/" + oid)
        self.say("NOTE", key, "order %s status %s after 20 s, filled %d of %s%s" % (
            oid[:8], last.get("status"), fq, order["qty"], "; rest cancelled" if fq < int(order["qty"]) else ""))
        if fq > 0:
            return fq, float(last["filled_avg_price"]), oid, last
        return {"rejected": "not filled (status %s)" % last.get("status")}

    def cancel_leg(self, t, why):
        if not t.get("stop_order_id"):
            t["stop_where"] = "local"
            return True
        if self.mode != "live":
            self.say("WOULD-SEND", t["line"], "%s would cancel the stop leg of the %s trade (%s)" % (
                self.mode.upper(), t["opened_hm"], why))
            t["stop_order_id"], t["stop_where"] = None, "local"
            return True
        if not self.guard("cancel of stop leg %s" % t["stop_order_id"]):
            return False
        st, o = http("GET", PAPER + "/orders/" + t["stop_order_id"])
        if isinstance(o, dict) and o.get("status") == "filled":
            self.close_filled(t, float(o["filled_avg_price"]), "stop", "stop leg filled at Alpaca", o.get("id"))
            return False
        st, o = http("DELETE", PAPER + "/orders/" + t["stop_order_id"])
        if st not in (200, 204):
            self.say("NOTE", t["line"], "cancel of leg %s answered HTTP %s %s" % (t["stop_order_id"][:8], st,
                                                                                str(o)[:200]))
        time.sleep(1)
        st, o = http("GET", PAPER + "/orders/" + t["stop_order_id"])
        if isinstance(o, dict) and o.get("status") == "filled":
            self.close_filled(t, float(o["filled_avg_price"]), "stop", "stop leg filled at Alpaca", o.get("id"))
            return False
        t["stop_order_id"], t["stop_where"] = None, "local"
        return True

    def legs_to_local(self, why):
        for o in self.open_trades():
            if o["stop_where"] != "alpaca":
                continue
            if self.cancel_leg(o, why):
                self.say("LEG->LOCAL", o["line"], "%s %s %d: stop %.2f moved from Alpaca to the local keeper (%s)" % (
                    SYM, SIDEW[o["side"]], o["qty"], o["stop"], why))

    def send_delta(self, signed, key, ref, why):
        """Plain market orders, split at zero so no order crosses long/short. (signed got, avg, ids, rejections)."""
        net = self.net()
        if signed > 0 and net < 0:
            c = min(signed, -net)
            parts = [c, signed - c]
        elif signed < 0 and net > 0:
            c = min(-signed, net)
            parts = [c, -signed - c]
        else:
            parts = [abs(signed)]
        parts = [p for p in parts if p > 0]
        word = "buy" if signed > 0 else "sell"
        got, cost, ids, rej = 0, 0.0, [], []
        for i, q in enumerate(parts):
            if len(parts) > 1:
                self.say("SPLIT", key, "%s %d %s split at zero (account net %+d): part %d of %d = %s %d" % (
                    word, abs(signed), SYM, net, i + 1, len(parts), word, q))
            r = self.submit({"symbol": SYM, "qty": str(q), "side": word, "type": "market", "time_in_force": "day"},
                            key, ref)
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

    # ------------------------------------------------ entries
    @staticmethod
    def sanity(side, qty, ref, stop, last_close, pot):
        if int(qty) != qty or qty < 1:
            return "share count %s is not a whole number >= 1" % qty
        if qty * ref > pot + 1e-6:
            return "notional $%.2f over the card's pot $%.2f" % (qty * ref, pot)
        if last_close and abs(ref / last_close - 1) > 0.02:
            return "price %.2f is more than 2%% from the last bar %.2f" % (ref, last_close)
        if side * (ref - stop) <= 0 or abs(ref - stop) / ref > 0.05:
            return "stop %.2f is not on the loss side within 5%% of %.2f" % (stop, ref)
        return None

    def open_card(self, key, r, ref, why, last_close, entry_m, bystop):
        """Market entry of one card with its own stop (sim row r: side, stop S0, shares q from the card's pot)."""
        side = r["side"]
        P = self.pot()
        if P <= 0:
            self.say("NO-ENTRY", key, "%s %s not opened: today's pot is 0 or not set; no trade" % (SYM, SIDEW[side]))
            return None
        if self.card_realised(key) - RISK < -DAY_LOSS:
            self.note_once("limit|" + key, "LIMIT", key, "own realised loss today $%+.2f + $100 > $750: no new entry "
                           "for this card today (exits never blocked)" % self.card_realised(key))
            return None
        qty = int(r["q"])
        capq = int(math.floor(P / ref + 1e-12)) if ref > 0 else 0
        while capq > 0 and capq * ref > P:
            capq -= 1
        sizing = "risk %d sh (|%.2f - %.2f|), pot $%.2f / %.2f = %d sh" % (
            int(math.floor(RISK / abs(r["P"] - r["S0"]) + 1e-9)) if r["P"] != r["S0"] else 0, r["P"], r["S0"], P,
            ref, capq)
        if capq < qty:
            qty = capq
        if qty < 1:
            self.say("NO-ENTRY", key, "%s %s not opened: 0 shares (%s); no trade" % (SYM, SIDEW[side], sizing))
            return None
        stop = r["S0"]
        bad = self.sanity(side, qty, ref, stop, last_close, P)
        if bad:
            self.say("SANITY", key, "entry %s %s %d not sent: %s" % (SYM, SIDEW[side], qty, bad))
            return None
        word = "buy" if side > 0 else "sell"
        same = all(o["side"] == side for o in self.open_trades())
        net = self.net()
        how, fill, oid, leg, got, rej = None, None, None, None, 0, []
        if same and net * side >= 0:
            order = {"symbol": SYM, "qty": str(qty), "side": word, "type": "market", "time_in_force": "day",
                     "order_class": "oto", "stop_loss": {"stop_price": "%.2f" % stop}}
            res = self.submit(order, key, ref)
            if isinstance(res, tuple):
                got, fill, oid, o = res
                how = "OTO market, stop leg at Alpaca"
                if self.mode == "live":
                    leg = next((y.get("id") for y in (o.get("legs") or []) if y.get("type") in ("stop", "stop_limit")),
                               None)
                    if not leg:
                        self.say("NOTE", key, "no stop leg found on order %s: the stop is kept locally" % oid[:8])
                else:
                    leg = "dry-leg"
            elif any(w in res["rejected"].lower() for w in ("insufficient qty", "held_for_orders", "wash trade")):
                self.legs_to_local("Alpaca refused the OTO: %s" % res["rejected"][:80])
                g_, fill, ids_, rej = self.send_delta(side * qty, key, ref, why)
                got, oid, how = abs(g_), (ids_[0] if ids_ else None), "plain market after a refused OTO, stop local"
            else:
                rej = [res["rejected"]]
        else:
            self.legs_to_local("%s opening %s while the account holds another card the other way" % (
                CARD_OF[key], SIDEW[side]))
            g_, fill, ids_, rej = self.send_delta(side * qty, key, ref, why)
            got, oid, how = abs(g_), (ids_[0] if ids_ else None), "plain market (another card holds the other way), " \
                                                                  "stop local"
        if not got:
            self.say("NO-ENTRY", key, "%s %s %d not opened: %s (no fill recorded)" % (SYM, SIDEW[side], qty,
                                                                                      "; ".join(rej) or "?"))
            return None
        fill = float(fill)
        tgt = None
        if r.get("take") is not None and abs(r["P"] - r["S0"]) > 0:   # the card's own target, as a multiple of R
            own = abs(r["take"] - r["P"]) / abs(r["P"] - r["S0"])
            if not T100_ON or CARD_OF[key] == "E4":
                tgt = fill + side * (own if not T100_ON else 2.0) * abs(fill - stop)
        if T100_ON:                                                   # v1: +$100 on this card's own shares
            take = fill + side * TAKE / got
            if CARD_OF[key] == "E4":                                  # E4's own 2R from the fill (the nearer works)
                tgt = fill + side * 2.0 * abs(fill - stop)
                take = min(take, tgt) if side > 0 else max(take, tgt)
        else:                                                         # v2: own exit only (own target if any)
            take = tgt
        if self.mode == "replay" and r.get("take") is not None and got == r["q"] and abs(fill - r["P"]) < 1e-9:
            take = r["take"]                                          # identical arithmetic path as sim_day
        t = {"id": "%s-%s-%d" % (key, hm(entry_m).replace(":", ""), len(self.L["trades"]) + 1), "line": key,
             "card": CARD_OF[key], "symbol": SYM, "side": side, "qty": got, "ref": ref, "entry": round(fill, 4),
             "entry_m": entry_m, "book_P": r["P"], "stop": stop, "stop0": stop, "take": take, "bystop": bystop,
             "stop_where": "alpaca" if leg else "local", "stop_order_id": leg, "parent_id": oid,
             "status": "open", "opened": self.iso(), "opened_hm": hm(entry_m), "open_m": m_of(self.ts()),
             "why_in": why, "exit": None, "why": None, "code": None, "usd": None, "pot": round(P, 2),
             "sizing": sizing, "risk_usd": round(got * abs(fill - stop), 2)}
        self.L["trades"].append(t)
        self.track()
        self.log_fill(key, word, got, fill, oid, "entry", why)
        self.say("ENTRY", key, "%s %s %d | fill %.2f (ref %.2f) | stop %.2f %s | take %s (local) | risk at stop "
                 "$%.2f | %s | %s | why: %s" % (SYM, word.upper(), got, fill, ref, stop,
                                                "at Alpaca (leg %s)" % leg[:8] if leg else "LOCAL keeper", "none" if take is None else "%.2f" % take,
                                                t["risk_usd"], sizing, how, why))
        self.save()
        return t

    # ------------------------------------------------ exits
    def close_filled(self, t, px, code, why, oid):
        t.update(status="closed", exit=round(px, 4), code=code, why=why, closed=self.iso(), exit_m=m_of(self.ts()),
                 stop_order_id=None, usd=round(t["side"] * (px - t["entry"]) * t["qty"], 2))
        self.log_fill(t["line"], "sell" if t["side"] > 0 else "buy", t["qty"], px, oid, "exit", why)
        self.say("EXIT", t["line"], "%s %s %d closed | fill %.2f | $%+.2f | why: %s | entry %.2f at %s | card today "
                 "$%+.2f" % (SYM, SIDEW[t["side"]], t["qty"], px, t["usd"], why, t["entry"], t["opened_hm"],
                             self.card_realised(t["line"])))
        self.save()

    def close(self, t, code, why, ref):
        """Market exit of one card's own shares (its own leg cancelled first). A failed exit is retried each pass."""
        if t["stop_where"] == "alpaca" and t.get("stop_order_id"):
            if not self.cancel_leg(t, why):
                if t["status"] == "closed":
                    return True
                t["pending_exit"] = (code, why)
                return False
        got, px, ids, rej = self.send_delta(-t["side"] * t["qty"], t["line"], ref, why)
        if abs(got) == t["qty"]:
            t.pop("pending_exit", None)
            self.close_filled(t, px, code, why, ids[0] if ids else None)
            return True
        if got:
            gq = abs(got)
            done = dict(t, qty=gq, id=t["id"] + "p")
            t["qty"] -= gq
            self.L["trades"].append(done)
            self.close_filled(done, px, code, why + " (part)", ids[0] if ids else None)
        t["pending_exit"] = (code, why)
        self.say("EXIT-FAILED", t["line"], "%s %s %d still open, exit retried each pass: %s" % (
            SYM, SIDEW[t["side"]], t["qty"], "; ".join(rej) or "?"))
        self.save()
        return False

    def stop_out(self, t, px, why):
        if self.mode == "live":
            if t["stop_where"] == "alpaca":
                return                                   # the leg at Alpaca does it; the keeper reads its fill
            self.close(t, "stop", why + " (local keeper)", px)
            return
        if t["stop_where"] == "alpaca":
            self.close_filled(t, px, "stop", why + " (Alpaca leg, assumed)", None)
        else:
            self.say("WOULD-SEND", t["line"], "%s local stop %.2f crossed: would send %s %d %s market" % (
                self.mode.upper(), t["stop"], "sell" if t["side"] > 0 else "buy", t["qty"], SYM))
            self.close_filled(t, px, "stop", why + " (local keeper, assumed)", None)

    def move_stop(self, t, new, price):
        old = t["stop"]
        if self.mode == "live" and t["stop_where"] == "alpaca" and t.get("stop_order_id"):
            if not self.guard("stop change %s" % t["stop_order_id"]):
                return
            st, o = http("PATCH", PAPER + "/orders/" + t["stop_order_id"], {"stop_price": "%.2f" % new})
            if st != 200 or not isinstance(o, dict):
                self.say("REJECTED", t["line"], "stop move %.2f -> %.2f refused by Alpaca: HTTP %s %s; the new stop is "
                         "kept by the local keeper" % (old, new, st, json.dumps(o) if isinstance(o, dict) else o))
                if self.cancel_leg(t, "the PATCH was refused") and t["status"] == "open":
                    t["stop"] = new
                return
            t["stop_order_id"] = o.get("id") or t["stop_order_id"]
        t["stop"] = new
        self.say("STOP-MOVED", t["line"], "%s %s %d stop %.2f -> %.2f (E3 swing trail, %s, price %s)" % (
            SYM, SIDEW[t["side"]], t["qty"], old, new, "at Alpaca" if t["stop_where"] == "alpaca" else "local",
            "%.2f" % price if price is not None else "-"))

    # ------------------------------------------------ the mirror
    @staticmethod
    def match(t, rows):
        return next((r for r in rows if r["m"] == t["entry_m"] and r["side"] == t["side"]), None)

    def trail(self, t, Y, EV, p):
        """E3: sim_day's swing trail (events at the opens after the entry minute, swing bar after the entry)."""
        s = t["side"]
        new = t["stop"]
        for j, evs in EV.get("E3", {}).items():
            if j >= len(Y) or Y[j]["m"] <= t["entry_m"]:
                continue
            for ev in evs:
                sw = ev["sw"].get(s)
                if sw is not None and sw[1] > t["entry_m"] and s * (sw[0] - new) > 0:
                    new = sw[0]
        if s * (new - t["stop"]) <= 1e-9:
            return
        if self.mode != "replay" and p is not None and s * (p - new) <= 0.02:
            self.move_stop(t, new, p)
            self.close(t, "stop", "E3 trail %.2f: price %.2f already at or past it" % (new, p), p)
            return
        self.move_stop(t, new, p)

    def on_minute(self, Y, p, last_close):
        """Y: today's closed bars + the forming minute (open = the latest trade p). Exits, trail, entries."""
        m_now = Y[-1]["m"]
        self.EV = EV = self.E.events(Y)
        rows = {k: [row(r) for r in v] for k, v in Engine.sim(Y, EV, self.pot()).items()}
        self.track(p)
        for key in KEYS:
            R = rows[key]
            for t in self.held(key):
                r = self.match(t, R)
                if r is None:
                    self.note_once("gone|" + t["id"], "NOTE", key, "the book no longer shows the %s %s trade (IEX bars "
                                   "revised or a live-only touch); its stop, take and the 15:54 flat still hold" % (
                                       t["opened_hm"], SIDEW[t["side"]].lower()))
                    continue
                if t.get("pending_exit"):
                    self.close(t, t["pending_exit"][0], t["pending_exit"][1], p)
                    continue
                if r["why"] != "end":
                    self.close(t, r["why"], "book: %s" % r["why"], p)
                elif key == "e3":
                    self.trail(t, Y, EV, p)
            for r in R:
                self.consider(key, r, m_now, p, last_close, R)
        self.save()

    def consider(self, key, r, m_now, p, last_close, R, touch=False):
        ak = "%s|%d|%d" % (key, r["m"], r["side"])
        if ak in self.L["acted"]:
            return
        late = m_now - r["m"]
        ehm = hm(r["m"])
        if late > 0 and r["why"] != "end":
            self.L["acted"].append(ak)
            self.say("SKIP", key, "book trade %s at %s opened and closed (%s) before the runner saw it" % (
                SIDEW[r["side"]], ehm, r["why"]))
            return
        if late > LATE_MAX:
            self.L["acted"].append(ak)
            self.say("SKIP", key, "book entry %s at %s seen %d minutes late: not taken" % (SIDEW[r["side"]], ehm, late))
            return
        if m_now >= FLAT_M:
            return
        self.L["acted"].append(ak)
        held = self.held(key)
        if held and held[0]["side"] == r["side"]:
            self.say("SKIP", key, "book entry %s at %s: the card still holds its %s trade (no stacking)" % (
                SIDEW[r["side"]], ehm, held[0]["opened_hm"]))
            return
        for t in held:
            self.close(t, "signal", "the card's book entered the other side at %s" % ehm, p)
        if self.held(key):
            self.say("SKIP", key, "entry %s not sent: the card's earlier trade could not be closed" % ehm)
            return
        if late and r["side"] * (p - r["S0"]) <= 0.02:
            self.say("SKIP", key, "late entry (%s, %d min): price %.2f already at or past the stop %.2f" % (
                ehm, late, p, r["S0"]))
            return
        if LOOK_GATE is not None:
            ok, why_g = self.look_allows(r["side"])
            if not ok:
                self.say("GATED", key, "entry %s at %s not sent: %s (v5 look gate; followed on paper)" % (
                    SIDEW[r["side"]], ehm, why_g))
                try:
                    with open(os.path.join(self.dir, "gated.jsonl"), "a") as f:
                        f.write(json.dumps({"t": self.iso(), "card": CARD_OF[key], "side": r["side"], "m": r["m"],
                                            "price": p, "stop": r["S0"], "why": why_g}) + "\n")
                except OSError:
                    pass
                return
        kind = ("stop order, fill %.2f in the book" % r["P"]) if key in STOP_ENTRY else "market signal"
        why = "%s %s at %s (%s)%s" % (CARD_OF[key], SIDEW[r["side"]].lower(), ehm, kind,
                                      " (seen %d min late: market now)" % late if late else "")
        ref = r["P"] if self.mode == "replay" else p
        self.open_card(key, r, ref, why, last_close, r["m"], key in STOP_ENTRY)

    def look_allows(self, side):
        """v5: (allowed, reason) from the latest standing look at or before now, at most LOOK_MAX_S old."""
        now, best = self.ts(), None
        try:
            for line in open(LOOK_GATE):
                try:
                    x = json.loads(line)
                    t = int(dt.datetime.fromisoformat(x["t"]).timestamp())
                except (ValueError, KeyError, TypeError):
                    continue
                if t <= now and (best is None or t >= best[0]):
                    best = (t, x)
        except OSError:
            return False, "no look file"
        if best is None:
            return False, "no look yet"
        age = now - best[0]
        if age > LOOK_MAX_S:
            return False, "last look %d s old (over %d s)" % (age, LOOK_MAX_S)
        allow = str(best[1].get("allow", "none")).lower()
        if allow == "both" or (allow == "long" and side > 0) or (allow == "short" and side < 0):
            return True, "look %s allows %s" % (best[1]["t"][11:19], allow)
        return False, "look %s allows %s" % (best[1]["t"][11:19], allow)

    def touch(self, Yb, p, last_close):
        """A stop order touched inside the forming minute (live: every 3 s; replay: the bar's high / low)."""
        if self.EV is None:
            return
        cand = [k for k in STOP_ENTRY if not self.held(k)]
        if not cand:
            return
        m_now = Yb[-1]["m"]
        if m_now >= FLAT_M:
            return
        F = next((i for i, x in enumerate(Yb) if x["m"] >= FLAT_M), len(Yb))
        b148.BP = self.pot()
        for key in cand:
            rows = [row(r) for r in b148.sim_day(CARD_OF[key], None, Yb, F, self.EV[CARD_OF[key]], 0.0, T100_ON)]
            for r in rows:
                if r["m"] == m_now:
                    self.consider(key, r, m_now, p, last_close, rows, touch=True)

    # ------------------------------------------------ the keeper
    def keep_tick(self, p):
        """Live, dry, sim: Alpaca legs read; local stops and every take checked on the latest trade."""
        for t in list(self.open_trades()):
            if t.get("pending_exit"):
                if p is not None:
                    self.close(t, t["pending_exit"][0], t["pending_exit"][1], p)
                continue
            if self.mode == "live" and t["stop_where"] == "alpaca" and t.get("stop_order_id"):
                st, o = http("GET", PAPER + "/orders/" + t["stop_order_id"])
                if isinstance(o, dict):
                    if o.get("status") == "filled":
                        self.close_filled(t, float(o["filled_avg_price"]), "stop", "stop leg filled at Alpaca",
                                          o.get("id"))
                        continue
                    if o.get("status") == "replaced" and o.get("replaced_by"):
                        t["stop_order_id"] = o["replaced_by"]
                    elif o.get("status") in ("canceled", "expired", "rejected"):
                        t["stop_order_id"], t["stop_where"] = None, "local"
                        self.say("LEG->LOCAL", t["line"], "stop leg is %s at Alpaca: stop %.2f kept by the local "
                                 "keeper" % (o.get("status"), t["stop"]))
            if p is None:
                continue
            s = t["side"]
            if (self.mode != "live" or t["stop_where"] == "local") and s * (p - t["stop"]) <= 0:
                self.stop_out(t, p, "stop %.2f" % t["stop"])
                continue
            if t["take"] is not None and s * (p - t["take"]) >= 0:
                self.close(t, "take", "take %.2f (%s, local keeper)" % (
                    t["take"], ("+$100 line take" + (" / 2R" if t["card"] == "E4" else "")) if T100_ON
                    else "card's own target"), p)
        self.group_take(p)
        self.save()

    def group_take(self, p):
        """v4: when the open lines' combined open profit reaches GROUP_TAKE, close every open line at market."""
        if GROUP_TAKE is None or p is None:
            return
        op = [t for t in self.open_trades() if not t.get("pending_exit")]
        if len(op) < 2:
            return
        tot = sum(t["side"] * (p - t["entry"]) * t["qty"] for t in op)
        if tot >= GROUP_TAKE:
            self.say("NOTE", None, "combined open profit $%+.2f >= $%.0f on %d lines: banking all (v4 group take)" % (
                tot, GROUP_TAKE, len(op)))
            for t in op:
                if t["status"] == "open":
                    self.close(t, "take", "group take: all open lines $%+.2f (v4)" % tot, p)

    def keep_bar(self, b):
        """Replay: inside the minute, sim_day's order: the stop at the stop price, then the take at the take price
        (not on the minute a stop order filled)."""
        for t in list(self.open_trades()):
            s = t["side"]
            if (s > 0 and b["l"] <= t["stop"]) or (s < 0 and b["h"] >= t["stop"]):
                self.stop_out(t, t["stop"], "stop %.2f" % t["stop"])
                continue
            if t["bystop"] and t["entry_m"] == b["m"]:
                continue
            if t["take"] is not None and ((s > 0 and b["h"] >= t["take"]) or (s < 0 and b["l"] <= t["take"])):
                self.close(t, "take", "take %.2f" % t["take"], t["take"])
        self.group_take(b["c"])
        self.save()

    # ------------------------------------------------ 15:54
    def flatten(self, p):
        for t in list(self.open_trades()):
            self.close(t, "flat", "flat 15:54", p)
        if self.mode == "live" and self.guard("15:54 clean-up"):
            st, oo = http("GET", PAPER + "/orders?status=open&symbols=QQQ&nested=false")
            for o in (oo if isinstance(oo, list) else []):
                if self.guard("cancel of open order %s" % o["id"]):
                    http("DELETE", PAPER + "/orders/" + o["id"])
                    self.say("FLAT", None, "cancelled open order %s %s %s %s" % (o["id"][:8], o.get("side"),
                                                                              o.get("qty"), o.get("symbol")))
            n = self.net()
            if n:
                self.say("FLAT", None, "residual QQQ %+d on %s after the card exits: closing it" % (n, INTENDED))
                self.send_delta(-n, None, p, "residual at 15:54")
        self.say("FLAT", None, "15:54: every card flat. %s" % "; ".join(
            "%s $%+.2f" % (CARD_OF[k], self.card_realised(k)) for k in KEYS))
        self.save()


# ---------------------------------------------------------------- replay, reference, checks

def build_engine(store, day, hist_mode):
    hist = store.sessions_before(day, None if hist_mode == "full" else HIST_N)
    return Engine(day, hist), hist


def run_replay(day, store=None, bp=DEFAULT_BP, hist_mode="full", quiet=False, tag="", eng=None):
    """Walk a past day minute by minute (cached SIP bars). Returns the runner (or None)."""
    store = store or Store()
    bars = store.day(day)
    if not bars or len(bars) < 385 or bars[-1]["m"] < FLAT_M or dix.is_early_close(day):
        print("EMA REPLAY %s: not a full session in the data (%d bars)" % (day, len(bars or [])))
        return None
    E = eng or build_engine(store, day, hist_mode)[0]
    R = Runner("replay", day, E, tag)
    R.quiet = quiet
    R.say("START", None, "replay %s (%s). Card %s. Engine run_batch148.py. History %d sessions (%s). No orders. %d SIP "
          "bars." % (day, LABEL, CARD_FILE, E.nhist, hist_mode, len(bars)))
    R.clock = core.ts_at(day, "09:25")
    R.set_pot(bp, "assumed (replay, --buying-power)")
    for k, b in enumerate(bars):
        if b["m"] < FIRST_MIN:
            continue
        R.clock = b["t"]
        last_close = bars[k - 1]["c"]
        if b["m"] >= FLAT_M:
            R.flatten(b["o"])
            break
        R.on_minute(bars[:k] + [forming(b["t"], b["o"])], b["o"], last_close)
        R.touch(bars[:k] + [forming(b["t"], b["c"], o=b["o"], h=b["h"], lo=b["l"])], b["o"], last_close)
        R.keep_bar(b)
        R.track(b["h"] if R.ledger_net() >= 0 else b["l"])
    R.save()
    return R


def reference(eng, bars, bp):
    """Batch 148's own full-day pipeline for the day (Series through the day, day_events, sim_day T100, cost 0), its
    buying-power cap set to bp / 8 (bp = 1,600,000 gives batch 148's own 200,000). Exit minute from prefix runs."""
    EV = eng.events(bars, final=True)
    F = next((i for i, x in enumerate(bars) if x["m"] >= FLAT_M), len(bars))
    b148.BP = bp / NPOT
    out = {}
    for k in KEYS:
        rows = [row(r) for r in b148.sim_day(CARD_OF[k], None, bars, F, EV[CARD_OF[k]], 0.0, T100_ON)]
        for r in rows:                                 # first prefix through bar j that shows the trade closed
            for j in range(r["j"], F + 1):
                pre = [row(x) for x in b148.sim_day(CARD_OF[k], None, bars[:j + 1], F, EV[CARD_OF[k]], 0.0, T100_ON)]
                x = next((y for y in pre if y["m"] == r["m"] and y["side"] == r["side"]), None)
                if x is not None and x["why"] != "end":
                    r["exit_m"] = bars[j]["m"]
                    break
        out[k] = rows
    return out, EV


def compare(R, ref):
    lines, ok = [], True
    for k in KEYS:
        mine = [t for t in R.L["trades"] if t["line"] == k and t["status"] == "closed"]
        book = ref[k]
        lines.append("  %s: batch 148 %d trade(s), runner %d" % (CARD_OF[k], len(book), len(mine)))
        for i in range(max(len(book), len(mine))):
            x = book[i] if i < len(book) else None
            t = mine[i] if i < len(mine) else None
            bs = ("%s %s @%.2f stop %.2f x%d -> %s @%.2f (%s)" % (SIDEW[x["side"]], hm(x["m"]), x["P"], x["S0"], x["q"],
                                                                  hm(x.get("exit_m", 0)), x["x"], x["why"])) if x else "-"
            rs = ("%s %s @%.2f stop %.2f x%d -> %s @%.2f (%s)" % (SIDEW[t["side"]], hm(t["entry_m"]), t["entry"],
                                                                  t["stop0"], t["qty"], hm(t["exit_m"]), t["exit"],
                                                                  t["code"])) if t else "-"
            same = bool(x and t and x["side"] == t["side"] and x["m"] == t["entry_m"] and abs(x["P"] - t["entry"]) < 5e-4
                        and abs(x["S0"] - t["stop0"]) < 5e-4 and x["q"] == t["qty"] and abs(x["x"] - t["exit"]) < 5e-4
                        and x["why"] == t["code"] and x.get("exit_m") == t["exit_m"])
            ok = ok and same
            lines.append("    batch148 %s\n    runner   %s\n    -> %s" % (bs, rs, "MATCH" if same else "MISMATCH"))
    return lines, ok


def causal_check(day, store, eng):
    """(1) batch 148's own brute_day on this day (events from the bars visible at each minute) vs its full-day events;
    (2) the runner's point-in-time Engine events at every minute vs the full-day events."""
    bars = store.day(day)
    full = eng.events(bars, final=True)
    bad = 0
    n = 0
    for j in range(1, len(bars)):
        Y = bars[:j] + [forming(bars[j]["t"], bars[j]["o"])]
        pit = eng.events(Y)
        for c in b148.CARDS:
            for jj in set(pit[c]) | {x for x in full[c] if x <= j}:
                if jj > j:
                    continue
                if not b148.same_ev(pit[c].get(jj, []), full[c].get(jj, [])):
                    bad += 1
        n += 1
    srt = [d for d, _ in store.sessions_before(day, None)] + [day]
    b148.G.update(days={**dict(store.sessions_before(day, None)), day: bars}, srt=srt)
    d_, br, nb = b148.brute_day(day)
    bad2 = sum(1 for c in b148.CARDS for jj in set(br[c]) | set(full[c])
               if not b148.same_ev(full[c].get(jj, []), br[c].get(jj, [])))
    ok = bad == 0 and bad2 == 0
    return ok, "causal %s: runner point-in-time events vs full day at %d minutes: %s; batch 148 brute_day: %s" % (
        day, n, "SAME" if not bad else "%d DIFFER" % bad, "SAME" if not bad2 else "%d DIFFER" % bad2)


def ema_hist_check(day, store, eF):
    """EMAs on today's buckets: 60-session history vs the full history (max abs difference)."""
    bars = store.day(day)
    e6, _ = build_engine(store, day, "60")
    eF.events(bars, final=True)
    e6.events(bars, final=True)
    worst = 0.0
    for SF, S6 in zip(eF.S, e6.S):
        iF, i6 = list(SF.today(day)), list(S6.today(day))
        for n in SF.ns:
            for a, b in zip(iF, i6):
                va, vb = SF.e[n][a], S6.e[n][b]
                if va is None or vb is None:
                    if (va is None) != (vb is None):
                        worst = float("inf")
                    continue
                worst = max(worst, abs(va - vb))
    return worst


# ---------------------------------------------------------------- the clock (live, dry, sim)

class LiveFeed(object):
    def __init__(self, day):
        self.day = day
        self.notes = []

    def closed_bars(self, T):
        got = data.alpaca_bars([SYM], self.day, self.day, 60, "iex").get(SYM) or []
        bars = [b for b in dix.session_bars(got, self.day) if b["t"] + 60 <= T]
        if not bars:
            return bars
        t930 = core.ts_at(self.day, "09:30")
        if bars[0]["t"] != t930:
            self.notes.append("no IEX 09:30 bar: a flat 09:30 bar at the first open %.2f was added" % bars[0]["o"])
            bars.insert(0, {"t": t930, "o": bars[0]["o"], "h": bars[0]["o"], "l": bars[0]["o"], "c": bars[0]["o"],
                            "v": 0, "filled": True})
        return with_m(fill_gaps(bars))

    def price(self, now_ts):
        return latest_price()


class SimFeed(object):
    def __init__(self, bars):
        self.bars = bars
        self.by_t = {b["t"]: b for b in bars}
        self.notes = []

    def closed_bars(self, T):
        return [b for b in self.bars if b["t"] + 60 <= T]

    def price(self, now_ts):
        b = self.by_t.get(now_ts // 60 * 60)
        if b is None:
            prev = [x for x in self.bars if x["t"] < now_ts]
            return prev[-1]["c"] if prev else None
        return b[("o", "h", "l", "c")[min(3, (now_ts % 60) // 15)]]


class RealClock(object):
    def now(self):
        return dt.datetime.now(NY).replace(microsecond=0)

    def sleep(self, s):
        time.sleep(s)


class SimClock(object):
    def __init__(self, start):
        self.t = start

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += dt.timedelta(seconds=max(1, int(round(s))))


def run_clock(mode, sim_day=None, bp=DEFAULT_BP):
    clock = SimClock(dt.datetime.combine(sim_day, dt.time(9, 25), NY)) if mode == "sim" else RealClock()
    day = clock.now().date()
    if mode == "sim":
        ok, seen, why, acct = False, None, "skipped (simulated clock)", None
    else:
        ok, seen, why, acct = account_check()
    if mode == "live" and not ok:
        print("REFUSED: not the EMA cards account (%s). Nothing sent; the runner stops." % why, flush=True)
        return 2
    if mode != "sim" and core.session(day) is None:
        print("EMA no session today (%s): nothing to do" % day)
        return 0
    if dix.is_early_close(day):
        print("EMA %s is an early-close day: no trading (batch 148 never tested early closes)" % day)
        return 0
    store = Store(research=(mode == "sim"))
    if mode == "sim":
        hist = store.sessions_before(day, None)
        feed = SimFeed(store.day(day) or [])
    else:
        hist = store.sessions_before(day, HIST_N, fetch=True)
        feed = LiveFeed(day)
    E = Engine(day, hist)
    R = Runner(mode, day, E)
    lock = open(os.path.join(R.dir, "runner.lock"), "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("EMA another runner holds %s: not starting a second one" % os.path.join(R.dir, "runner.lock"))
        return 1
    if mode == "sim":
        R.clock = int(clock.now().timestamp())
    if mode == "live":
        R.say("START", None, "LIVE on %s (%s). Card %s, engine research/run_batch148.py. Every order re-checks the "
              "account first." % (seen, LABEL, CARD_FILE))
        R.L["account"] = seen
    else:
        R.say("START", None, "%s (no order is sent). Account check for information: %s" % (
            mode.upper(), why if mode == "sim" else ("OK, " if ok else "REFUSED: not the EMA cards account, ") + why))
    R.say("NOTE", None, "history %d sessions (%s..%s), previous session high %.2f low %.2f; flat at 15:54" % (
        E.nhist, hist[0][0] if hist else "-", hist[-1][0] if hist else "-", E.prevH or 0, E.prevL or 0))
    if mode == "live" or (mode == "dry" and ok):
        have = R.L.get("pot")
        if have and have.get("date") == day.isoformat():
            R.set_pot(None, "kept")
        else:
            B = None
            try:
                B = float(acct["buying_power"]) if acct else None
            except (KeyError, TypeError, ValueError):
                B = None
            late = clock.now().hour * 60 + clock.now().minute >= 9 * 60 + 30
            R.set_pot(B, "GET /v2/account buying_power of %s%s" % (seen, ", read LATE (after 09:30): open positions "
                                                                     "or orders may have lowered it" if late else ""))
    else:
        R.set_pot(bp, "assumed (%s, --buying-power; not read from %s)" % (mode, INTENDED))
    if R.L.get("started") is None:
        R.L["started"] = clock.now().isoformat()
    if mode == "live":
        n, ln = R.net(), R.ledger_net()
        if n != ln:
            R.say("NOTE", None, "%s holds QQQ %+d, the ledger's open cards add up to %+d" % (INTENDED, n, ln))
    R.save()
    last_min, last_keep, mo, mh, ml = None, 0, None, None, None
    while True:
        t = clock.now()
        if mode == "sim":
            R.clock = int(t.timestamp())
        now_ts = int(t.timestamp())
        m = t.hour * 60 + t.minute
        if m >= FLAT_M:
            R.flatten(feed.price(now_ts))
            break
        if m < FIRST_MIN:
            clock.sleep(min(30, max(1, (FIRST_MIN - m) * 60 - t.second)))
            continue
        T = now_ts // 60 * 60
        if T != last_min and t.second >= 2:
            last_min = T
            mo = mh = ml = None
            try:
                closed = []
                for _ in range(10):                   # wait (up to ~20 s) for the just-closed bar
                    closed = feed.closed_bars(T)
                    if closed and closed[-1]["t"] >= T - 60 and not closed[-1].get("filled"):
                        break
                    clock.sleep(2)
                for note in feed.notes:
                    R.note_once("feed|" + note, "NOTE", None, note)
                if not closed:
                    R.say("NOTE", None, "no bars yet: no signals this minute")
                else:
                    if closed[-1]["t"] < T - 60:
                        R.say("NOTE", None, "no %s bar in the feed after 20 s: filled flat at the last close %.2f" % (
                            hm(m_of(T - 60)), closed[-1]["c"]))
                        while closed[-1]["t"] + 60 < T:
                            c_ = closed[-1]["c"]
                            closed.append({"t": closed[-1]["t"] + 60, "m": m_of(closed[-1]["t"] + 60), "o": c_,
                                           "h": c_, "l": c_, "c": c_, "v": 0, "filled": True})
                    p = feed.price(int(clock.now().timestamp()))
                    if p:
                        mo = mh = ml = p
                        R.closed = closed
                        R.on_minute(closed + [forming(T, p)], p, closed[-1]["c"])
                    if mode == "live":
                        n_, ln_ = R.net(), R.ledger_net()
                        if n_ != ln_:
                            R.note_once("net|%d|%d" % (n_, ln_), "NOTE", None, "%s holds QQQ %+d, the open card lines "
                                        "add up to %+d (a stop leg that just filled shows until the keeper reads it)" % (
                                            INTENDED, n_, ln_))
            except Exception as e:  # keep running: the stops at Alpaca and the local keeper still protect
                R.say("ERROR", None, "minute %s: %r" % (hm(m_of(T)), e))
        now_ts = int(clock.now().timestamp())
        if now_ts - last_keep >= KEEP_S:
            last_keep = now_ts
            try:
                p = feed.price(now_ts)
                if p is not None and mo is not None and getattr(R, "closed", None):
                    mh, ml = max(mh, p), min(ml, p)
                    R.touch(R.closed + [forming(T, p, o=mo, h=mh, lo=ml)], p, R.closed[-1]["c"])
                if R.open_trades():
                    R.keep_tick(p)
            except Exception as e:
                R.say("ERROR", None, "keeper: %r" % e)
        clock.sleep(1)
    status_print(R.L, feed.price(int(clock.now().timestamp())))
    return 0


# ---------------------------------------------------------------- status

def status_print(L, p=None):
    print("EMA CARDS status %s (%s, mode %s, account %s). Card %s." % (
        L.get("date"), LABEL, L.get("mode"), L.get("account") or "-", L.get("card") or CARD_FILE))
    pot = L.get("pot")
    if pot:
        print("  pots: B $%.2f (%s, read %s); each card's own pot P = B / %d = $%.2f" % (
            pot["B"], pot["source"], pot["read"], pot["n"], pot["P"]))
    else:
        print("  pots: NOT SET for this ledger (B not read yet): no card can enter until it is")
    tr = to = 0.0
    for key in KEYS:
        ts = [t for t in L.get("trades", []) if t["line"] == key]
        r = sum(t["usd"] for t in ts if t["status"] == "closed" and t.get("usd") is not None)
        op = [t for t in ts if t["status"] == "open"]
        o, pos = 0.0, "flat"
        if op:
            t = op[0]
            o = t["side"] * (p - t["entry"]) * t["qty"] if p else 0.0
            pos = "%s %d @%.2f stop %.2f (%s) take %s%s" % (SIDEW[t["side"]], t["qty"], t["entry"], t["stop"],
                                                           t["stop_where"],
                                                           "none" if t["take"] is None else "%.2f" % t["take"],
                                                             (" open $%+.2f" % o) if p else "")
        tr += r
        to += o
        print("  %-7s %2d closed $%+9.2f | now %s%s" % (CARD_OF[key], len([t for t in ts if t["status"] == "closed"]),
                                                        r, pos, " | LIMIT reached" if r - RISK < -DAY_LOSS else ""))
    print("  TOTAL realised $%+.2f, open $%+.2f, day $%+.2f (fill to fill, before costs)" % (tr, to, tr + to))
    print("  ledger net QQQ %+d; open cards' entry notional $%.2f%s" % (
        sum(t["side"] * t["qty"] for t in L.get("trades", []) if t["status"] == "open"),
        sum(t["qty"] * t["ref"] for t in L.get("trades", []) if t["status"] == "open"),
        (" of B $%.2f" % pot["B"]) if pot else ""))


def status(which, rdate):
    d = {"live": BASE, "dry": os.path.join(BASE, "dry")}.get(which) or os.path.join(BASE, "replay", rdate)
    try:
        L = json.load(open(os.path.join(d, "ledger.json")))
    except (OSError, ValueError):
        print("No ledger at %s" % os.path.join(d, "ledger.json"))
        return 1
    p = latest_price() if which in ("live", "dry") else None
    status_print(L, p)
    if which == "live":
        ok, seen, why, _ = account_check()
        if not ok:
            print("  %s position not read: REFUSED: not the EMA cards account (%s)" % (INTENDED, why))
        else:
            st, pos = http("GET", PAPER + "/positions/" + SYM)
            print("  %s QQQ position: %s" % (seen, pos.get("qty") if isinstance(pos, dict) and st == 200 else 0))
    return 0


# ---------------------------------------------------------------- verify

def verify(days, bp):
    store = Store()
    tdir = os.path.join(BASE, "tests")
    os.makedirs(tdir, exist_ok=True)
    rep, all_ok = [], True
    for day in days:
        E, hist = build_engine(store, day, "full")
        bars = store.day(day)
        if not bars:
            rep.append("%s: no data" % day)
            all_ok = False
            continue
        ref, _ = reference(E, bars, bp)
        R = run_replay(day, store, bp, "full", quiet=True, tag="-bp%d" % int(bp), eng=E)
        lines, ok = compare(R, ref)
        R6 = run_replay(day, store, bp, "60", quiet=True, tag="-bp%d-h60" % int(bp))
        l6, ok6 = compare(R6, ref)
        cok, ctxt = causal_check(day, store, E)
        emad = ema_hist_check(day, store, E)
        P = bp / NPOT
        over = R.peak["ref"][0] > bp + 1e-6
        ok_all = ok and ok6 and cok and emad < 1e-6 and not over
        all_ok = all_ok and ok_all
        block = ("== %s (B $%.0f, P $%.2f): replay (full history) vs batch 148 %s; replay (60-session history) vs batch "
                 "148 %s; %s; EMA 60-session vs full history max |diff| %.2e; largest open entry notional $%.2f at %s "
                 "(%d cards) %s B; at minute extremes $%.2f\n%s" % (
                     day, bp, P, "MATCH" if ok else "MISMATCH", "MATCH" if ok6 else "MISMATCH", ctxt, emad,
                     R.peak["ref"][0], R.peak["ref"][1], R.peak["ref"][2], "ABOVE" if over else "<=",
                     R.peak["mkt"][0], "\n".join(lines)))
        rep.append(block)
        with open(os.path.join(tdir, "replay-%s-bp%d.txt" % (day, int(bp))), "w") as f:
            f.write("\n".join(R.out) + "\n\n" + block + "\n")
        print(block.split("\n")[0], flush=True)
    text = "\n".join(rep) + "\n\nALL DAYS: %s" % ("MATCH, causal, notional <= B" if all_ok else "see MISMATCH above")
    with open(os.path.join(tdir, "verify-bp%d.txt" % int(bp)), "w") as f:
        f.write(text + "\n")
    print(text.split("\n\n")[-1])
    return 0 if all_ok else 1


def main():
    ap = argparse.ArgumentParser(description="EMA CARDS v2 (own exit) on paper account %s (%s)" % (INTENDED, LABEL))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="read GET /v2/account and say whether orders would be allowed")
    r = sub.add_parser("run", help="dry run by default; --live sends real paper orders to %s only" % INTENDED)
    g = r.add_mutually_exclusive_group()
    g.add_argument("--live", action="store_true", help="REAL paper orders (needs EMA_ACCOUNT_NUMBER=%s)" % INTENDED)
    g.add_argument("--replay", metavar="DATE", help="walk DATE minute by minute on cached bars; no orders")
    g.add_argument("--sim-clock", metavar="DATE", help="the clock loop on a simulated clock over DATE; no orders")
    r.add_argument("--buying-power", type=float, default=DEFAULT_BP, metavar="B")
    r.add_argument("--hist", choices=("full", "60"), default="full", help="replay history: all sessions or the last 60")
    r.add_argument("--v1", action="store_true", help="v1 (T100, +$100 take) for replays only; live is always v2")
    r.add_argument("--v5", action="store_true", help="v5 (card ema-cards-v5): v4 plus the standing look gate")
    r.add_argument("--look-file", metavar="PATH", help="v5: the standing look file (default trader/desk/ema_acct/"
                   "look_gate.jsonl)")
    r.add_argument("--v4", action="store_true", help="v4 (card ema-cards-v4): +$100 per card and +$100 all open "
                   "lines together; live allowed")
    s = sub.add_parser("status", help="per card position and today's dollars (from the ledger)")
    s.add_argument("--dry", action="store_true")
    s.add_argument("--replay", metavar="DATE")
    v = sub.add_parser("verify", help="replay vs batch 148 + causal + notional for each DATE")
    v.add_argument("dates", nargs="*", default=list(VERIFY_DAYS))
    v.add_argument("--buying-power", type=float, default=MATCH_BP, metavar="B")
    v.add_argument("--v1", action="store_true", help="verify v1 (T100) instead of v2 (OWN)")
    c = sub.add_parser("causal", help="point-in-time events vs full day for each DATE")
    c.add_argument("dates", nargs="+")
    a = ap.parse_args()
    global T100_ON, GROUP_TAKE, CARD_FILE, LOOK_GATE
    if getattr(a, "v5", False):
        if getattr(a, "v1", False) or getattr(a, "v4", False):
            print("--v5 includes v4; do not add --v1 or --v4")
            return 2
        T100_ON, GROUP_TAKE, CARD_FILE = True, 100.0, "research/cards/ema-cards-v5.json"
        LOOK_GATE = getattr(a, "look_file", None) or os.path.join(BASE, "look_gate.jsonl")
    if getattr(a, "v4", False):
        if getattr(a, "v1", False):
            print("--v4 and --v1 together: pick one")
            return 2
        T100_ON, GROUP_TAKE, CARD_FILE = True, 100.0, "research/cards/ema-cards-v4.json"
    if getattr(a, "v1", False):
        if getattr(a, "live", False):
            print("--v1 is for replays only: live always runs v2 (own exit)")
            return 2
        T100_ON = True
    os.makedirs(BASE, exist_ok=True)
    if a.cmd == "check":
        ok, seen, why, acct = account_check()
        if not ok:
            print("REFUSED: not the EMA cards account (%s)" % why)
            return 2
        dst, _ = http("GET", DATA + "/stocks/trades/latest?symbols=QQQ&feed=iex")
        print("OK: %s; orders would be allowed. buying_power $%s. Data host latest trade HTTP %s%s" % (
            why, acct.get("buying_power"), dst, "" if dst == 200 else " (DATA KEY NOT WORKING: no signals)"))
        return 0 if dst == 200 else 3
    if a.cmd == "status":
        if a.replay:
            return status("replay", a.replay)
        return status("dry" if a.dry else "live", None)
    if a.cmd == "verify":
        return verify([core.parse_date(d) for d in a.dates], a.buying_power)
    if a.cmd == "causal":
        store = Store()
        okall = True
        for d in a.dates:
            day = core.parse_date(d)
            ok, txt = causal_check(day, store, build_engine(store, day, "full")[0])
            okall = okall and ok
            print(txt)
        return 0 if okall else 1
    if a.buying_power <= 0:
        print("--buying-power must be above 0")
        return 2
    if a.live and a.buying_power != DEFAULT_BP:
        print("--buying-power is not used live: B is read from %s" % INTENDED)
        return 2
    if a.replay:
        R = run_replay(core.parse_date(a.replay), bp=a.buying_power, hist_mode=a.hist)
        if R:
            status_print(R.L)
        return 0
    if a.sim_clock:
        return run_clock("sim", core.parse_date(a.sim_clock), a.buying_power)
    return run_clock("live" if a.live else "dry", bp=a.buying_power)


if __name__ == "__main__":
    sys.exit(main())
