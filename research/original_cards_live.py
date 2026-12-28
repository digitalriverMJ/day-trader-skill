"""ORIGINAL CARDS v3: the six original paper lines (Card 2, Control, Card 46, Card 46C, Mauricio v1, O1) with their
original settings, each trading on its own with its own buying-power pot, on the third Alpaca paper account
PA3I64VLC. (v2 = the same six cards at 74 shares each, no pots; v1 = Card 2, O1 and Card 46 only; both still loadable
with --v2 / --v1 for replays, the sim clock and tests.)

Jose, Wed 16 Dec 2026 ~17:00 ET: "go back to the original settings before we started making adjustments ... call it
original cards ... it's only going to trade the original trading cards ... Each card has its own stop loss. It's not
shared. And I want each card to be trading independently of each other." He chose PA3I64VLC (Alpaca "Paper
Trading"). ~20:00 ET: "ok yes trade all originals that we green lighted for paper trades" (v2). ~20:15 ET: "I want
each one to have its own power, i.e. its own limits, so it doesn't affect the others." (v3). The main desk PA3Z6NPEH
and Account 2 PA3U28DVH are never touched by this runner.

Pre-registered in research/cards/original-cards-v3.json (v2, v1: original-cards-v2.json, -v1.json) and
research/original_cards_prereg.md (status "paper test on Jose's word; not approved", evidence "None yet") before the
code was written.

THE CARDS (params as at commit cf60ff8, read from the card file; the shared index_cards / variant_cards files are not
edited), at most 74 shares each: Card 2 (noise band + VWAP, check exits, plus a 1% safety stop from the fill and re-entry at a
later check), Control (Card 2 with checks at :15 / :45, same 1% safety stop), Card 46 (narrow-range opening breakout,
other-band stop, 1R trail, max_trades 1), Card 46C (Card 46 with re-entries before 10:30, max_trades 99), Mauricio v1
(Card 2 entries, 1% stop and 2% target from the fill; the target is a local exit, not a limit leg), O1 (band without
VWAP, stop past the band capped at 0.3%, target 1.5 sigma, max_losses 4). No trend gate, G4, Major's keeper, $100
sizing, card flip, chop block or Watcher. Per-card daily loss limit $750 (own realised loss). Flat 15:59.

POTS (v3): at the first check of the day (before 09:30) the runner reads the account's buying_power B (live GET
/v2/account); each card's own pot P = B / 6, fixed for the day (a same-day restart reuses the B and P in the ledger).
A card's entry takes min(74, floor(P / price)) shares, price = the latest trade used for that entry; 0 = no trade
(logged). No card uses another card's pot. Replays, the sim clock and a dry run off PA3I64VLC use --buying-power
(default 200000), logged as assumed.

SIGNAL ENGINE: trader-desk/desk_index.py, imported. Every minute the book runs with final=False on the CLOSED bars of
the day plus the forming minute (open = high = low = close = the latest trade, the price a market order gets now),
and the runner mirrors it: a book trade opening at the forming minute = a market entry now; a book exit of a trade the
card holds = a market exit now. Between passes the stops sit at Alpaca (OTO leg) or with the local keeper, O1's target
and Card 46's band touch are watched on the latest trade, and Card 46's 1R trail is moved from the closed bars.

NETTING: research/free_shadow_live.py's Runner (imported): per-card ledger, OTO with the card's stop leg when every
open card is on the same side (same-side cards stack on one Alpaca position, one stop leg per card, each card at
most its own pot), otherwise the legs move to the local keeper and plain market orders are split at zero. A card's exit
cancels only its own leg and sends only its own shares.

SAFETY: every order action (new order, cancel, stop change) first reads GET /v2/account and is refused unless
account_number == ORIGINAL_ACCOUNT_NUMBER == PA3I64VLC; never PA3Z6NPEH or PA3U28DVH. Paper URL only. Dry run is the
default. QQQ only. Keys never printed (placeholders; a proxy injects the real ones).

Usage (APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder in front of each):
  python3 research/original_cards_live.py check                          OK only on PA3I64VLC
  ORIGINAL_ACCOUNT_NUMBER=PA3I64VLC python3 research/original_cards_live.py run --live    REAL paper orders
  python3 research/original_cards_live.py run                            dry run on the live clock (sends nothing)
  python3 research/original_cards_live.py run --replay 2026-12-16        walk a past day minute by minute
  python3 research/original_cards_live.py run --sim-clock 2026-12-16     dry run of the clock loop on a past day
  python3 research/original_cards_live.py verify 2026-12-04 2026-12-07 ... replay + book compare + causality
  python3 research/original_cards_live.py status [--dry | --replay DATE | --sim DATE]
  add --v1 or --v2 after run / verify / causal / status to use the v1 or v2 card file (replays, sim clock, tests only)
  add --buying-power N after run / verify to set B for replays, the sim clock and a dry run off PA3I64VLC (200000)
"""
import argparse
import contextlib
import datetime as dt
import fcntl
import io
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import free_shadow_live as fsl  # noqa: E402  (imports free_shadow: trader-desk on the path, chdir to the repo root)
import trail_watch as tw  # noqa: E402  (cents() only: no keeper state is read or written)

fs, core, data, NY = fsl.fs, fsl.core, fsl.data, fsl.NY
dix = fs.dix
http, PAPER, DATA = fsl.http, fsl.PAPER, fsl.DATA

CARD_V1 = "research/cards/original-cards-v1.json"
CARD_V2 = "research/cards/original-cards-v2.json"
CARD_V3 = "research/cards/original-cards-v3.json"
CARD_V4 = "research/cards/original-cards-v4.json"
CARD_V5 = "research/cards/original-cards-v5.json"
SIX = ("oc2", "oc2c", "oc46", "oc46c", "omv1", "oo1")
KEYS_BY_CARD = {CARD_V1: ("oc2", "oo1", "oc46"), CARD_V2: SIX, CARD_V3: SIX, CARD_V4: SIX, CARD_V5: SIX}
LOOK_MAX_S = 360            # v5: a look older than this allows no new entry
GATE_MODES = ("live", "dry")  # v5: the modes the look gate runs in (tests widen it to rehearse on replays)
LABEL = "paper test on Jose's word; not approved"
ORIGINAL = "PA3I64VLC"
FORBIDDEN = {"PA3Z6NPEH": "the MAIN desk account", "PA3U28DVH": "Account 2 (free shadow live)"}
BASE = os.path.join(ROOT, "trader", "desk", "original_acct")
SYM = "QQQ"
FIRST_MIN = 9 * 60 + 31
LATE_MAX = 2                # minutes: a book entry seen this late is still taken at market
DAY_LOSS = 750.0            # per card, its own realised loss today
NO_TARGET_PCT = 1e6         # Card 2's bracket has no take-profit
MAX_NOTIONAL = 200000.0
KEEP_S = 3                  # seconds between keeper passes on the latest trade
SIDEW = fsl.SIDEW
DEFAULT_BP = 200000.0       # PA3I64VLC's buying_power on 16 Dec 2026: B for replays, the sim clock and tests


def hm_ts(ts):
    return dt.datetime.fromtimestamp(ts, NY).strftime("%H:%M")


def mins(ts):
    t = dt.datetime.fromtimestamp(ts, NY)
    return t.hour * 60 + t.minute


def flat_min(day):
    return 12 * 60 + 59 if dix.is_early_close(day) else 15 * 60 + 59


# ---------------------------------------------------------------- the cards (from the pre-registered file)

def load_cards(path):
    doc = json.load(open(os.path.join(ROOT, path)))
    out = {}
    for c in doc["cards"]:
        base = {"id": c["id"], "name": c["name"], "book": "index", "family": c["family"], "status": "draft",
                "symbol": SYM, "params": dict(c["params"])}
        live = json.loads(json.dumps(base))
        if c.get("safety_stop_pct") is not None:
            live["params"]["bracket_stop_pct"] = float(c["safety_stop_pct"])
            live["params"]["bracket_target_pct"] = NO_TARGET_PCT
        for card in (base, live):
            bad = dix.validate(card)
            if bad:
                raise SystemExit("card %s: %s" % (c["key"], "; ".join(bad)))
        p = c["params"]
        lv = c.get("levels_from_fill") or {}
        if c.get("safety_stop_pct") is not None and lv:
            raise SystemExit("card %s: safety_stop_pct and levels_from_fill together" % c["key"])
        if lv and (p.get("exit") != "stop_target" or float(lv["stop_pct"]) != float(p["stop_pct"]) or
                   float(lv["target_pct"]) != float(p["target_pct"])):
            raise SystemExit("card %s: levels_from_fill must equal the stop_target params" % c["key"])
        out[c["key"]] = {
            "key": c["key"], "name": c["name"], "id": c["id"], "family": c["family"], "shares": int(c["shares"]),
            "safety": c.get("safety_stop_pct"),
            # the card's own stop / target in % from the FILL (Card 2, Control: 1% stop; Mauricio v1: 1% / 2%)
            "fill_stop": c.get("safety_stop_pct") if c.get("safety_stop_pct") is not None else lv.get("stop_pct"),
            "fill_target": lv.get("target_pct"),
            "book_target": p.get("exit") == "band_stop_target",          # O1: the book's stop and target
            "target_gap_open": p.get("exit") == "stop_target",           # Mauricio v1: a gap through the target
            "max_trades": int(p.get("max_trades", 1)) if c["family"] == "narrow_range_orb" else None,
            "book": live, "plain": base}
    want = KEYS_BY_CARD.get(path)
    if want is None or tuple(out) != want:
        raise SystemExit("card file %s lists %s, expected %s" % (path, tuple(out), want))
    return out


CARD, CARDS, KEYS, C46, LINES, POT, TAKE, LOOK = None, {}, (), (), {}, None, None, False


def setup(path):
    """Load a pre-registered card file (v4 by default; v5 with --v5; v3 / v2 / v1 for replays) into the module globals."""
    global CARD, CARDS, KEYS, C46, LINES, POT, TAKE, LOOK
    CARD = path
    CARDS = load_cards(path)
    doc = json.load(open(os.path.join(ROOT, path)))
    POT = doc.get("pot")
    TAKE = float(tw.TAKE_USD) if doc.get("take_per_line") else None    # v4: window 1's take per line
    LOOK = bool(doc.get("look_gate"))                                    # v5: no new entry without a fresh look
    if POT is not None:
        if int(POT["cards"]) != len(CARDS) or any(c["shares"] != int(POT["max_shares"]) for c in CARDS.values()):
            raise SystemExit("card file %s: pot cards / max_shares do not fit the cards" % path)
    KEYS = tuple(CARDS)
    C46 = tuple(k for k in KEYS if CARDS[k]["family"] == "narrow_range_orb")
    LINES = {k: (k, c["name"], [c["id"]], {"sym": SYM, "name": c["name"]}) for k, c in CARDS.items()}
    fsl.LINE_BY_KEY.update(LINES)      # this process only: lets the imported Runner methods name our cards
    p0 = CARDS[C46[0]]["book"]["params"] if C46 else None
    for k in C46[1:]:
        q = CARDS[k]["book"]["params"]
        if (q.get("stretch_days"), q.get("entry_until"), q.get("flat_at")) != (
                p0.get("stretch_days"), p0.get("entry_until"), p0.get("flat_at")):
            raise SystemExit("Card 46 family cards must share bands (stretch, entry_until, flat_at)")


def vtag():
    return {CARD_V5: "-v5", CARD_V4: "", CARD_V3: "-v3", CARD_V2: "-v2"}.get(CARD, "-v1")


LOOK_FILE = os.path.join(ROOT, "trader", "desk", "original_acct", "look_gate.json")


def look_refuses(side, now=None, path=None):
    """v5 look gate: None when a fresh look (today, at most LOOK_MAX_S old) allows this side, else the reason."""
    now = time.time() if now is None else now
    try:
        g = json.load(open(path or LOOK_FILE))
        t, allow = float(g["t"]), str(g["allow"])
    except FileNotFoundError:
        return "no look file"
    except Exception as e:
        return "look file unreadable (%s)" % type(e).__name__
    if dt.datetime.fromtimestamp(t, NY).date() != dt.datetime.fromtimestamp(now, NY).date():
        return "the look is from another day"
    age = now - t
    if age > LOOK_MAX_S or age < -60:
        return "the look is %d s old (max %d)" % (age, LOOK_MAX_S)
    if allow not in ("long", "short", "both", "none"):
        return "the look's allow %r is not long, short, both or none" % allow
    if allow == "both" or allow == ("long" if side > 0 else "short"):
        return None
    return "the %s look allows %s, not %s" % (dt.datetime.fromtimestamp(t, NY).strftime("%H:%M:%S"), allow,
                                             "long" if side > 0 else "short")


def write_look(allow, why, price=None, path=None):
    """The session's look: written atomically with the current time."""
    if allow not in ("long", "short", "both", "none"):
        raise SystemExit("allow must be long, short, both or none")
    p = path or LOOK_FILE
    os.makedirs(os.path.dirname(p), exist_ok=True)
    g = {"t": time.time(), "hm": dt.datetime.now(NY).strftime("%H:%M:%S"), "allow": allow, "why": why,
         "price": price}
    tmp = p + ".tmp"
    with open(tmp, "w") as f:
        json.dump(g, f)
    os.replace(tmp, p)
    return g


setup(CARD_V4)              # live default stays v4 until v5 is chosen with --v5 on the owner's word


def norm(x, is_open=False):
    return {"side": x["side"], "entry_t": x["entry_t"], "entry": x["entry"], "stop": x.get("stop"),
            "target": x.get("target"), "exit_t": None if is_open else x["exit_t"],
            "exit": None if is_open else x["exit"], "why": "open" if is_open else x.get("why_exit")}


def run_book(bars, I, final, plain=False):
    """The index book on `bars` for every card: {key: {"trades": [...], "info": {...}}} (open trade last)."""
    out = {}
    for key, c in CARDS.items():
        card = c["plain"] if plain else c["book"]
        if card["family"] == "noise_band":
            tr, op, _ = dix.noise_band_day(card, bars, I.hist, I.pc, I.div, final, None)
            info = {}
        else:
            tr, op, info = dix.narrow_range_day(card, bars, I.daily_prev, I.day, final)
        out[key] = {"trades": [norm(x) for x in tr] + ([norm(op, True)] if op else []), "info": info}
    return out


# ---------------------------------------------------------------- data (market-data GETs only)

class Inputs(object):
    def __init__(self, day, hist, pc, div, daily_prev):
        self.day, self.hist, self.pc, self.div, self.daily_prev = day, hist, pc, div, daily_prev


class Data(object):
    """History: the main desk's minute cache is READ only (never written); missing days go to original_acct/cache."""

    def __init__(self):
        self.main = data.Cache(os.path.join(ROOT, "trader", "desk", "cache"), 60)
        self.own = data.Cache(os.path.join(BASE, "cache"), 60)
        self._main_have = None

    def main_have(self):
        if self._main_have is None:
            self._main_have = self.main.have(SYM)
        return self._main_have

    def minute(self, d):
        if d.isoformat() in self.main_have():
            b = self.main.day(SYM, d)
            if b:
                return b
        return self.own.day(SYM, d) or []

    def daily(self, through):
        path = os.path.join(BASE, "cache", "daily_QQQ.json")
        doc = core.read_json(path, None) or {}
        need_from = (through - dt.timedelta(days=70)).isoformat()
        if doc.get("through", "") >= through.isoformat() and doc.get("from", "9") <= need_from:
            return doc["rows"]
        # one fetch that covers the cached range AND the new need (never one fetch per day)
        start = min(through - dt.timedelta(days=100), core.parse_date(doc["from"]) if doc.get("from") else through)
        end = max(through, core.parse_date(doc["through"]) if doc.get("through") else through)
        try:
            rows = data.alpaca_daily(SYM, start, end)
        except core.DeskError:          # the free plan refuses SIP from the last 15 minutes
            end = end - dt.timedelta(days=1)
            rows = data.alpaca_daily(SYM, start, end)
        core.write_json(path, {"from": start.isoformat(), "through": end.isoformat(), "rows": rows})
        return rows

    def inputs(self, day, live):
        """As desk.py index now (live: daily to yesterday, today's dividend 0) or eod (replay: daily to the day)."""
        rows = self.daily(day - dt.timedelta(days=1) if live else day)
        iso = day.isoformat()
        keys = sorted(k for k in rows if k < iso)
        if not keys:
            raise SystemExit("no daily bars before %s" % day)
        hdays = [core.parse_date(k) for k in keys if k >= (day - dt.timedelta(days=40)).isoformat()]
        miss = [d for d in hdays if d.isoformat() not in self.main_have() and d.isoformat() not in self.own.have(SYM)]
        if miss:
            data.ensure_history(self.own, [SYM], min(miss), max(miss))
        hist = []
        for d in hdays:
            b = dix.session_bars(self.minute(d), d)
            if len(b) >= (150 if dix.is_early_close(d) else 300):
                hist.append(dix.moves(b))
        div = 0.0 if live else float((rows.get(iso) or {}).get("div", 0.0) or 0.0)
        return Inputs(day, hist[-30:], rows[keys[-1]]["c"], div, [rows[k] for k in keys[-12:]])


def forming(T, p):
    return {"t": T, "o": p, "h": p, "l": p, "c": p, "v": 0, "forming": True}


def read_buying_power():
    """B for the pots: buying_power from a live GET /v2/account (None if it cannot be read). A read only."""
    st, a = http("GET", PAPER + "/account")
    try:
        return float(a["buying_power"]) if st == 200 and isinstance(a, dict) else None
    except (KeyError, TypeError, ValueError):
        return None


def latest_price():
    st, d = http("GET", DATA + "/stocks/trades/latest?symbols=QQQ&feed=iex")
    try:
        return float(d["trades"][SYM]["p"]) if st == 200 else None
    except (KeyError, TypeError, ValueError):
        return None


class LiveFeed(object):
    """Today's IEX 1-minute bars (closed ones only) and the latest IEX trade."""

    def __init__(self, day):
        self.day = day
        self.notes = []

    def closed_bars(self, T):
        got = fs._raw_bars([SYM], self.day, self.day, 60, "iex").get(SYM) or []
        bars = [b for b in dix.session_bars(got, self.day) if b["t"] + 60 <= T]
        if not bars:
            return bars
        t930 = core.ts_at(self.day, "09:30")
        if bars[0]["t"] != t930:
            self.notes.append("no IEX 09:30 bar: a flat 09:30 bar at the first open %.2f was added" % bars[0]["o"])
            bars.insert(0, {"t": t930, "o": bars[0]["o"], "h": bars[0]["o"], "l": bars[0]["o"], "c": bars[0]["o"],
                            "v": 0, "filled": True})
        out = [bars[0]]
        for b in bars[1:]:
            while out[-1]["t"] + 60 < b["t"]:
                p = out[-1]["c"]
                out.append({"t": out[-1]["t"] + 60, "o": p, "h": p, "l": p, "c": p, "v": 0, "filled": True})
            out.append(b)
        return out

    def price(self, now_ts):
        return latest_price()


class SimFeed(object):
    """A past day's cached bars, for the dry-run clock smoke test: the price inside a minute walks o, h, l, c."""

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


# ---------------------------------------------------------------- the account check (before every order action)

def account_check():
    """(ok, account_number_seen, reason). ok only on PA3I64VLC, named in ORIGINAL_ACCOUNT_NUMBER."""
    want = (os.environ.get("ORIGINAL_ACCOUNT_NUMBER") or "").strip()
    st, a = http("GET", PAPER + "/account")
    seen = a.get("account_number") if isinstance(a, dict) else None
    if st != 200 or not seen:
        return False, seen, "could not read the account (HTTP %s: %s)" % (st, str(a)[:200])
    if seen in FORBIDDEN:
        return False, seen, "this is %s %s; Original Cards orders never go there" % (FORBIDDEN[seen], seen)
    if not want:
        return False, seen, "account is %s and ORIGINAL_ACCOUNT_NUMBER is not set" % seen
    if want != ORIGINAL:
        return False, seen, "ORIGINAL_ACCOUNT_NUMBER is %s; it must be %s" % (want, ORIGINAL)
    if seen != want:
        return False, seen, "account is %s, ORIGINAL_ACCOUNT_NUMBER is %s" % (seen, want)
    return True, seen, "Original Cards account %s" % seen


# ---------------------------------------------------------------- the runner

class OCRunner(fsl.Runner):
    """free_shadow_live.Runner's broker side (submit, send_delta, cancel_leg, legs_to_local, close, stop_out, net,
    move_stop, log_fill, ledger) with Original Cards' own account check, entries, keeper, mirror and 15:59 flat."""

    def __init__(self, mode, day, I):
        self.mode = mode                                 # live | dry | sim | replay
        self.day = day
        self.feed = "iex"
        self.I = I
        sub = {"live": None, "dry": "dry" + vtag(), "sim": os.path.join("sim" + vtag(), day.isoformat()),
               "replay": os.path.join("replay" + vtag(), day.isoformat())}[mode]
        self.dir = os.path.join(BASE, sub) if sub else BASE
        os.makedirs(self.dir, exist_ok=True)
        self.ledger_path = os.path.join(self.dir, "ledger.json")
        self.fills_path = os.path.join(self.dir, "fills.jsonl")
        if mode in ("sim", "replay") and os.path.exists(self.fills_path):
            os.remove(self.fills_path)
        self.clock = None
        self.c46 = None
        self.flat_m = flat_min(day)
        self.L = self.load()

    # ------------------------------------------------ ledger and printing
    def load(self):
        try:
            L = json.load(open(self.ledger_path))
        except (OSError, ValueError):
            L = None
        if L and L.get("date") == self.day.isoformat() and self.mode in ("live", "dry"):
            if L.get("card") != CARD:            # a same-day restart on a new card version (v3 -> v4 on 17 Dec)
                L.setdefault("card_history", []).append({"from": L.get("card"), "to": CARD,
                                                         "at": dt.datetime.now(NY).isoformat(timespec="seconds")})
                L["card"] = CARD
            return L
        if L and L.get("date") != self.day.isoformat():
            if any(t["status"] == "open" for t in L.get("trades", [])):
                self.say("NOTE", None, "ledger of %s still shows open cards: check PA3I64VLC by hand" % L.get("date"))
            with open(os.path.join(self.dir, "ledger_history.jsonl"), "a") as f:
                f.write(json.dumps(L) + "\n")
        return {"date": self.day.isoformat(), "mode": self.mode, "card": CARD, "label": LABEL, "account": None,
                "started": None, "trades": [], "acted": [], "noted": [], "c46_skip": {}, "pot": None}

    def say(self, event, line, text):
        tag = {"live": "LIVE", "dry": "DRY-RUN", "sim": "SIM-CLOCK", "replay": "REPLAY"}[self.mode]
        nm = (" | %s" % line[1]) if line else ""
        print("OC %s %s %s%s | %s" % (tag, self.stamp(), event, nm, text), flush=True)

    def guard(self, what):
        ok, seen, why = account_check()
        if not ok:
            self.say("REFUSED", None, "REFUSED: not the Original Cards account (%s); %s not sent" % (why, what))
        return ok

    def ts(self):
        return self.clock if self.clock is not None else int(time.time())

    def card_realised(self, key):
        return sum(t["usd"] for t in self.L["trades"]
                   if t["line"] == key and t["status"] == "closed" and t.get("usd") is not None)

    # ------------------------------------------------ v3 pots: B read once a day, P = B / 6 per card, fixed
    def set_pot(self, B, source):
        """Fix today's pots (v3 card files only). A pot already in today's ledger is kept (a same-day restart)."""
        if POT is None:
            return
        old = self.L.get("pot")
        if old and old.get("date") == self.day.isoformat():
            self.say("POT", None, "today's pots kept from the ledger (restart): B $%.2f (%s, %s), each card's pot P = "
                     "B / %d = $%.2f" % (old["B"], old["source"], old["read"], old["n"], old["P"]))
            return
        B = float(B) if B is not None and B > 0 else 0.0
        n = int(POT["cards"])
        P = B / n
        self.L["pot"] = {"date": self.day.isoformat(), "B": round(B, 2), "P": round(P, 2), "P_exact": P, "n": n,
                         "max_shares": int(POT["max_shares"]), "source": source, "read": self.stamp()}
        self.say("POT", None, "buying_power B $%.2f (%s, read %s); each card's own pot P = B / %d = $%.2f, fixed for "
                 "the day; shares = min(%d, floor(P / price at entry))%s" % (
                     B, source, self.stamp(), n, P, int(POT["max_shares"]),
                     "" if B > 0 else ". B is 0 or unreadable: NO card trades today"))
        self.save()

    def pot_shares(self, key, price):
        """(shares, why). v3: min(74, floor(P / price)) from this card's own pot; v1 / v2: the card's 74 shares."""
        cap = CARDS[key]["shares"]
        if POT is None:
            return cap, None
        pot = self.L.get("pot")
        if not pot or pot.get("date") != self.day.isoformat():
            return 0, "today's pot was never set (B not read)"
        if not price or price <= 0:
            return 0, "no price to size from"
        q = min(cap, int(math.floor(pot["P_exact"] / price)))
        while q > 0 and q * price > pot["P_exact"]:          # float guard: shares x price never above P
            q -= 1
        why = "pot $%.2f / price %.2f -> min(%d, %d) = %d shares ($%.2f)" % (
            pot["P_exact"], price, cap, int(math.floor(pot["P_exact"] / price)), q, q * price)
        return q, why

    def track(self, p=None):
        """Tests: the largest sum over the open cards of shares x entry ref / fill (and x price p, at market)."""
        pk = self.__dict__.setdefault("peak", {"ref": (0.0, None, 0), "fill": (0.0, None, 0),
                                                       "mkt": (0.0, None, 0)})
        op = self.open_trades(SYM)
        for k, v in (("ref", sum(t["qty"] * t["ref"] for t in op)), ("fill", sum(t["qty"] * t["entry"] for t in op)),
                     ("mkt", sum(t["qty"] * p for t in op) if p else 0.0)):
            if v > pk[k][0]:
                pk[k] = (v, self.stamp(), len(op))

    # ------------------------------------------------ Card 46 / 46C: one trade a day, or re-entries before 10:30
    def c46_trades(self, key):
        return [t for t in self.L["trades"] if t["line"] == key and not t["id"].endswith("p")]

    def c46_done(self, key):
        """No more entries today: the day was skipped (both bands in one minute) or max_trades reached."""
        return bool(self.L.setdefault("c46_skip", {}).get(key)) or \
            len(self.c46_trades(key)) >= CARDS[key]["max_trades"]

    def c46_ok(self, key, minute):
        """May this card enter on a touch in `minute`? Not done, flat, and the minute is after its last exit (the
        book re-enters only from the minute after the exit minute)."""
        if self.c46_done(key) or any(t["line"] == key for t in self.open_trades()):
            return False
        ex = [t.get("exit_t") or 0 for t in self.L["trades"] if t["line"] == key and t["status"] == "closed"]
        return minute > max(ex or [0])

    def close_filled(self, t, px, why, oid):
        if why.startswith("stop") and t.get("armed"):
            why = why.replace("stop", "trail stop", 1)
        t.update(status="closed", exit=round(px, 4), why=why, closed=self.iso(), exit_t=self.ts() // 60 * 60,
                 stop_order_id=None, usd=round(t["side"] * (px - t["entry"]) * t["qty"], 2))
        self.log_fill(LINES[t["line"]], t["symbol"], "sell" if t["side"] > 0 else "buy", t["qty"], px, oid, "exit", why)
        self.say("EXIT", LINES[t["line"]], "%s %s %d closed | fill %.2f | $%+.2f | why: %s | entry %.2f at %s | card "
                 "today $%+.2f" % (t["symbol"], SIDEW[t["side"]], t["qty"], px, t["usd"], why, t["entry"],
                                   t["opened_hm"], self.card_realised(t["line"])))
        self.save()

    def move_stop(self, t, new, price):
        if self.mode == "replay":                     # quiet in replays: the trail moves every minute
            t["stop"], t["armed"] = new, True
            t["moves"] = t.get("moves", 0) + 1
            return
        if t["line"] in C46:
            t["armed"] = True
        fsl.Runner.move_stop(self, t, new, price)

    # ------------------------------------------------ entries
    @staticmethod
    def sanity(side, qty, ref, stop, last_close):
        if int(qty) != qty or qty < 1:
            return "share count %s is not a whole number >= 1" % qty
        if qty * ref > MAX_NOTIONAL:
            return "notional $%.0f over $%.0f" % (qty * ref, MAX_NOTIONAL)
        if last_close and abs(ref / last_close - 1) > 0.02:
            return "price %.2f is more than 2%% from the last bar %.2f" % (ref, last_close)
        if side * (ref - stop) <= 0 or abs(ref - stop) / ref > 0.05:
            return "stop %.2f is not on the loss side within 5%% of %.2f" % (stop, ref)
        return None

    def open_card(self, key, x, ref, why, last_close):
        """Market entry of one card (74 shares) with its own stop: OTO leg at Alpaca, or local when netted. Several
        cards on the same side stack on one Alpaca position; each keeps its own ledger line, leg, stop and target."""
        c, line = CARDS[key], LINES[key]
        side = x["side"]
        qty, potwhy = self.pot_shares(key, ref)
        if qty < 1:
            self.say("NO-ENTRY", line, "%s %s not opened: 0 shares from this card's own pot (%s); no trade" % (
                SYM, SIDEW[side], potwhy))
            return None
        if self.card_realised(key) <= -DAY_LOSS:
            self.note_once("limit|" + key, "LIMIT", line, "%s's own realised loss today $%+.2f reached $%.0f: no new "
                           "entry for this card today (exits never blocked)" % (c["name"], self.card_realised(key),
                                                                              DAY_LOSS))
            return None
        if c["fill_stop"] is not None:              # Card 2, Control, Mauricio v1: % from the price (then the fill)
            stop = ref * (1 - side * float(c["fill_stop"]) / 100.0)
        else:                                       # O1: the book's stop; Card 46 / 46C: the other band
            stop = x["stop"]
        if c["fill_target"] is not None:            # Mauricio v1: 2% target, the card's own local exit
            target = ref * (1 + side * float(c["fill_target"]) / 100.0)
        elif c["book_target"]:                      # O1: the book's 1.5-sigma target, local
            target = x.get("target")
        else:
            target = None
        if LOOK and self.mode in GATE_MODES:
            no = look_refuses(side)
            if no:
                self.say("LOOK-SKIP", line, "%s %s %d not sent: %s (followed on paper: ref %.2f, stop %s, target %s; "
                         "%s)" % (SYM, SIDEW[side], qty, no, ref, "%.2f" % stop if stop is not None else "-",
                                  "%.2f" % target if target is not None else "-", why))
                self.L.setdefault("look_skips", []).append({
                    "line": key, "side": side, "qty": qty, "ref": ref, "stop": stop, "target": target,
                    "entry_t": x.get("entry_t"), "at": int(time.time()), "why": why, "refused": no})
                self.save()
                return None
        bad = self.sanity(side, qty, ref, stop, last_close)
        if bad:
            self.say("SANITY", line, "entry %s %s %d not sent: %s" % (SYM, SIDEW[side], qty, bad))
            return None
        word = "buy" if side > 0 else "sell"
        others = self.open_trades(SYM)
        same = all(o["side"] == side for o in others)
        net = self.net(SYM)
        legpx = tw.cents(stop, side, "stop")
        how, fill, oid, leg, got, rej = None, None, None, None, 0, []
        if same and net * side >= 0:
            order = {"symbol": SYM, "qty": str(qty), "side": word, "type": "market", "time_in_force": "day",
                     "order_class": "oto", "stop_loss": {"stop_price": "%.2f" % legpx}}
            r = self.submit(order, line, ref)
            if isinstance(r, tuple):
                got, fill, oid, o = r
                how = "OTO market, stop leg at Alpaca"
                if self.mode == "live":
                    leg = next((y.get("id") for y in (o.get("legs") or []) if y.get("type") in ("stop", "stop_limit")),
                               None)
                    if not leg:
                        self.say("NOTE", line, "no stop leg found on order %s: the stop is kept locally" % oid[:8])
                else:
                    leg = "dry-leg"
            elif isinstance(r, dict) and any(w in r["rejected"].lower() for w in ("insufficient qty", "held_for_orders",
                                                                                 "wash trade")):
                self.legs_to_local(SYM, "Alpaca refused the OTO: %s" % r["rejected"][:80])
                got, fill, ids_, rej = self.send_delta(SYM, side * qty, line, ref, why)
                got, oid, how = abs(got), (ids_[0] if ids_ else None), "plain market after a refused OTO, stop local"
            else:
                rej = [r["rejected"]] if isinstance(r, dict) else ["refused (not the Original Cards account)"]
        else:
            self.legs_to_local(SYM, "%s opening %s while the account holds another card the other way" % (
                c["name"], SIDEW[side]))
            got, fill, ids_, rej = self.send_delta(SYM, side * qty, line, ref, why)
            if not got and rej and any(w in " ".join(rej).lower() for w in ("insufficient qty", "held_for_orders",
                                                                           "wash trade")):
                self.legs_to_local(SYM, "retry after: %s" % rej[0][:80])
                got, fill, ids_, rej = self.send_delta(SYM, side * qty, line, ref, why)
            got, oid, how = abs(got), (ids_[0] if ids_ else None), "plain market (another card holds the other way), " \
                                                                    "stop local"
        if not got:
            self.say("NO-ENTRY", line, "%s %s %d not opened: %s (no fill recorded)" % (SYM, SIDEW[side], qty,
                                                                                       "; ".join(rej) or "?"))
            return None
        t = {"id": "%s-%s-%d" % (key, hm_ts(self.ts()).replace(":", ""), len(self.L["trades"]) + 1), "line": key,
             "name": c["name"], "card": c["id"], "symbol": SYM, "side": side, "qty": got, "ref": ref,
             "entry": round(fill, 4), "entry_t": x["entry_t"], "book_entry": x["entry"], "stop": stop, "stop0": stop,
             "target": target, "stop_where": "alpaca" if leg else "local",
             "stop_order_id": leg, "parent_id": oid, "armed": False,
             "best": x["entry"], "r0": abs(x["entry"] - x["stop"]) if key in C46 else None,
             "status": "open", "opened": self.iso(), "opened_hm": hm_ts(self.ts()), "sim_key": "%d|%d" % (
                 x["entry_t"], side), "why_in": why, "exit": None, "why": None, "usd": None,
             "pot": (self.L.get("pot") or {}).get("P"), "pot_why": potwhy}
        if c["fill_target"] is not None and abs(fill - ref) >= 0.005:    # Mauricio v1: 2% from the FILL
            t["target"] = fill * (1 + side * float(c["fill_target"]) / 100.0)
        self.L["trades"].append(t)
        self.track()
        self.log_fill(line, SYM, word, got, fill, oid, "entry", why)
        self.say("ENTRY", line, "%s %s %d | fill %.2f (ref %.2f) | stop %.2f %s%s | %s | why: %s%s" % (
            SYM, word.upper(), got, fill, ref, stop, "at Alpaca (leg %s)" % leg[:8] if leg else "LOCAL keeper",
            (" | target %.2f (local)" % t["target"]) if t["target"] is not None else "", how, why,
            (" | %s" % potwhy) if potwhy else ""))
        if c["fill_stop"] is not None and abs(fill - ref) >= 0.005:  # Card 2, Control, Mauricio v1: from the FILL
            new = tw.cents(fill * (1 - side * float(c["fill_stop"]) / 100.0), side, "stop")
            self.move_stop(t, new, fill)
        self.save()
        return t

    # ------------------------------------------------ the mirror (once a minute)
    def match(self, key, t, rows):
        if key in C46:
            same = [x for x in rows if x["side"] == t["side"]]
            if CARDS[key]["max_trades"] <= 1:          # one trade a day: the same side is the same trade
                return same[0] if same else None
            near = [x for x in same if abs(x["entry_t"] - t["entry_t"]) <= 120]   # 46C: the nearest touch
            return min(near, key=lambda x: abs(x["entry_t"] - t["entry_t"])) if near else None
        return next((x for x in rows if x["entry_t"] == t["entry_t"] and x["side"] == t["side"]), None)

    def on_minute(self, Y, p, T):
        """Y: the day's closed bars plus the forming minute at T (open = p, the latest trade)."""
        closed = Y[:-1]
        if self.c46 is None and closed:
            self.c46 = self.bands46(closed[0])
        res = run_book(Y, self.I, final=False)
        self.track(p)
        m_now = mins(T)
        last_close = closed[-1]["c"] if closed else None
        for key in KEYS:
            line = LINES[key]
            rows = res[key]["trades"]
            for t in [t for t in self.open_trades() if t["line"] == key]:
                x = self.match(key, t, rows)
                if x is None:
                    self.note_once("gone|" + t["id"], "NOTE", line, "the book no longer shows the %s %s trade (bars "
                                   "revised or a live-only touch); its stop and the 15:59 flat still hold" % (
                                       t["opened_hm"], SIDEW[t["side"]].lower()))
                    continue
                if key in C46 and x["entry"] != t["book_entry"]:
                    t["book_entry"], t["r0"] = x["entry"], abs(x["entry"] - x["stop"])
                if x["exit_t"] is not None and x["exit_t"] <= T:
                    self.close(t, "book: %s at %s" % (x["why"], hm_ts(x["exit_t"])), p)
                elif key in C46 and self.mode != "replay":
                    self.trail46(t, closed, p)
            for x in rows:
                ak = "%s|%d|%d" % (key, x["entry_t"], x["side"])
                if ak in self.L["acted"]:
                    continue
                self.L["acted"].append(ak)
                ehm = hm_ts(x["entry_t"])
                if key in C46:
                    mine = [t for t in self.L["trades"] if t["line"] == key and t["side"] == x["side"] and
                            abs(t["entry_t"] - x["entry_t"]) <= 120]
                    if mine:                           # the price watch already took this touch
                        continue
                    if self.c46_done(key):
                        self.say("SKIP", line, "book entry %s at %s: %s is done for today (%s)" % (
                            SIDEW[x["side"]], ehm, CARDS[key]["name"], self.L["c46_skip"].get(key) or
                            "%d trade(s), max %d" % (len(self.c46_trades(key)), CARDS[key]["max_trades"])))
                        continue
                    if not self.c46_ok(key, x["entry_t"]):
                        if not any(t["line"] == key for t in self.open_trades()):
                            self.say("SKIP", line, "book entry %s at %s: not after this card's last exit (its live "
                                     "trade ended differently from the book)" % (SIDEW[x["side"]], ehm))
                            continue
                late = (T - x["entry_t"]) // 60
                if late > LATE_MAX:
                    self.say("SKIP", line, "book entry %s at %s seen %d minutes late: not taken" % (
                        SIDEW[x["side"]], ehm, late))
                    continue
                if x["exit_t"] is not None and x["exit_t"] <= T:
                    self.say("SKIP", line, "book trade %s at %s opened and closed (%s) before the runner saw it" % (
                        SIDEW[x["side"]], ehm, x["why"]))
                    continue
                if m_now >= self.flat_m:
                    continue
                held = [t for t in self.open_trades() if t["line"] == key]
                if held and held[0]["side"] == x["side"]:
                    self.say("SKIP", line, "book entry %s at %s: the card still holds its %s trade (no stacking)" % (
                        SIDEW[x["side"]], ehm, held[0]["opened_hm"]))
                    continue
                for t in held:
                    self.close(t, "the card's book entered the other side at %s" % ehm, p)
                if any(t["line"] == key for t in self.open_trades()):
                    self.say("SKIP", line, "entry %s not sent: the card's earlier trade could not be closed" % ehm)
                    continue
                if late and CARDS[key]["fill_stop"] is None and x["side"] * (p - x["stop"]) <= 0.02:
                    self.say("SKIP", line, "late entry (%s, %d min): price %.2f already at or past the stop %.2f" % (
                        ehm, late, p, x["stop"]))
                    continue
                why = self.entry_why(key, x) + (" (seen %d min late: market now)" % late if late else "")
                t = self.open_card(key, x, p, why, last_close)
                if key in C46:
                    self.c46_done(key)              # makes sure c46_skip exists
                    self.c46_failed(key, t, x["entry_t"])
        self.save()

    def entry_why(self, key, x):
        if key in C46:
            b = self.c46 or {}
            return "%s band touch at %s (bands %.2f / %.2f, %s)" % (CARDS[key]["name"], hm_ts(x["entry_t"]),
                                                                   b.get("dn", 0), b.get("up", 0), b.get("why"))
        return "%s check on the %s bar wants %s" % (CARDS[key]["name"], hm_ts(x["entry_t"] - 60), SIDEW[x["side"]])

    # ------------------------------------------------ Card 46 / 46C: bands, touch, 1R trail
    def bands46(self, first):
        if not C46:
            return {"armed": False, "why": None}
        ok, why = dix.armed(self.I.daily_prev)
        p46 = CARDS[C46[0]]["book"]["params"]
        n = int(p46.get("stretch_days", 10))
        info = {"armed": False, "why": why, "until": core.ts_at(self.day, p46["entry_until"])}
        if ok:
            st = sum(min(r["h"] - r["o"], r["o"] - r["l"]) for r in self.I.daily_prev[-n:]) / n
            if st > 0:
                info.update(armed=True, up=first["o"] + st, dn=first["o"] - st, stretch=st)
        if first["t"] != core.ts_at(self.day, "09:30"):
            info["armed"] = False
            info["why"] = "no 09:30 bar"
        self.say("NOTE", LINES[C46[0]], ("ARMED (%s): bands %.2f / %.2f (open %.2f +/- stretch %.2f) until %s" % (
            ", ".join(info["why"]), info["dn"], info["up"], first["o"], info["stretch"], hm_ts(info["until"])))
                 if info["armed"] else "not armed today (%s)" % (info["why"] or "no NR4, NR7 or inside day"))
        return info

    def touch46(self, b=None, p=None, now_ts=None):
        """A band touch: replay on a bar (fill at the band, or the open if it opened beyond), live on a price. Each
        Card 46 family card that may enter now (c46_ok) takes it as its own 74-share line."""
        B = self.c46
        if not B or not B.get("armed"):
            return
        t_ = b["t"] if b else now_ts
        if t_ >= B["until"] or mins(t_) >= self.flat_m:
            return
        minute = t_ // 60 * 60
        keys = [k for k in C46 if self.c46_ok(k, minute)]
        if not keys:
            return
        if b:
            hu, hd = b["h"] >= B["up"], b["l"] <= B["dn"]
            if hu and hd:
                for k in keys:
                    self.L["c46_skip"][k] = "both bands in the %s minute" % hm_ts(t_)
                    self.say("SKIP", LINES[k], "the %s minute touched both bands: no more %s entries today" % (
                        hm_ts(t_), CARDS[k]["name"]))
                self.save()
                return
        else:
            hu, hd = p >= B["up"], p <= B["dn"]
        if not (hu or hd):
            return
        side = 1 if hu else -1
        if b:
            ref = max(B["up"], b["o"]) if side > 0 else min(B["dn"], b["o"])
        else:
            ref = p
        x = {"side": side, "entry_t": minute, "entry": B["up"] if side > 0 else B["dn"],
             "stop": B["dn"] if side > 0 else B["up"], "target": None}
        if b:
            x["entry"] = ref
        for k in keys:
            self.L["acted"].append("%s|%d|%d" % (k, minute, side))
            t = self.open_card(k, x, ref, "%s band touch at %s (price %.2f, band %.2f, %s)" % (
                CARDS[k]["name"], hm_ts(minute), ref, B["up"] if side > 0 else B["dn"], ", ".join(B["why"])), None)
            self.c46_failed(k, t, minute)

    def c46_failed(self, key, t, minute):
        """An entry that did not open (own day limit, sanity, Alpaca refusal) ends this card's entries today, as v1:
        the price watch never re-sends it every few seconds."""
        if t is None and key in C46:
            self.L["c46_skip"][key] = "the %s entry did not open" % hm_ts(minute)
            self.save()

    def trail46(self, t, closed, p):
        """Live and dry: the 1R trail from the closed bars since the entry bar (the book's walk())."""
        s = t["side"]
        best = t["book_entry"]
        for b in closed:
            if b["t"] >= t["entry_t"]:
                best = max(best, b["h"]) if s > 0 else min(best, b["l"])
        t["best"] = best
        if s * (best - t["book_entry"]) < t["r0"]:
            return
        new = best - s * t["r0"]
        if s * (new - t["stop"]) <= 0.004:
            return
        if p is not None and s * (p - new) <= 0.02:
            self.close(t, "trail 1R (price %.2f at or past the new stop %.2f)" % (p, new), p)
            return
        self.move_stop(t, tw.cents(new, s, "stop"), p)

    # ------------------------------------------------ the keeper
    @staticmethod
    def take_px(t):
        """v4: the price at which this line's open profit reaches the take (from its fill and shares)."""
        if TAKE is None or not t.get("qty"):
            return None
        return t["entry"] + t["side"] * TAKE / t["qty"]

    def keep_tick(self, p):
        """Live, dry and sim: legs at Alpaca are read; local stops and O1's target are checked on the latest trade."""
        for t in list(self.open_trades()):
            line = LINES[t["line"]]
            if t.get("pending_exit"):
                if p is not None:
                    self.close(t, t["pending_exit"], p)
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
            if p is None:
                continue
            s = t["side"]
            if (self.mode != "live" or t["stop_where"] == "local") and s * (p - t["stop"]) <= 0:
                self.stop_out(t, p, "stop")
                continue
            tk = self.take_px(t)
            if tk is not None and s * (p - tk) >= 0:
                self.close(t, "take +$%.0f (this line, as window 1): %+.2f open" % (
                    TAKE, s * (p - t["entry"]) * t["qty"]), p)
                continue
            if t.get("target") is not None and s * (p - t["target"]) >= 0:
                self.close(t, "target %.2f (local keeper)" % t["target"], p)
        self.save()

    def keep_bar(self, b, at_open=False):
        """Replay: the book's own order inside a minute: a gap through the stop at the open; then the stop at the
        stop price, then O1's target at the target; then Card 46's 1R trail for the next minutes."""
        for t in list(self.open_trades()):
            s = t["side"]
            if at_open:
                if t["entry_t"] < b["t"] and s * (b["o"] - t["stop"]) <= 0:
                    self.stop_out(t, b["o"], "stop (opened through it)")
                elif t["entry_t"] < b["t"] and CARDS[t["line"]]["target_gap_open"] and t.get("target") is not None \
                        and s * (b["o"] - t["target"]) >= 0:     # Mauricio v1, as desk_index.stop_target_trades
                    self.close(t, "target (opened through it)", b["o"])
                elif t["entry_t"] < b["t"] and self.take_px(t) is not None and s * (b["o"] - self.take_px(t)) >= 0:
                    self.close(t, "take +$%.0f (opened through it)" % TAKE, b["o"])
                continue
            if (s > 0 and b["l"] <= t["stop"]) or (s < 0 and b["h"] >= t["stop"]):
                self.stop_out(t, t["stop"], "stop")
                continue
            tk = self.take_px(t)
            if tk is not None and ((s > 0 and b["h"] >= tk) or (s < 0 and b["l"] <= tk)):
                self.close(t, "take +$%.0f (this line, as window 1)" % TAKE, tk)
                continue
            tg = t.get("target")
            if tg is not None and ((s > 0 and b["h"] >= tg) or (s < 0 and b["l"] <= tg)):
                self.close(t, "target", tg)
                continue
            if t["line"] in C46:
                t["best"] = max(t["best"], b["h"]) if s > 0 else min(t["best"], b["l"])
                if s * (t["best"] - t["book_entry"]) >= t["r0"]:
                    new = t["best"] - s * t["r0"]
                    if s * (new - t["stop"]) > 0:
                        self.move_stop(t, new, b["c"])
        self.save()

    # ------------------------------------------------ 15:59
    def flatten(self, p):
        for t in list(self.open_trades()):
            self.close(t, "flat %s" % fsl.hm(self.flat_m), p)
        if self.mode == "live" and self.guard("%s clean-up" % fsl.hm(self.flat_m)):
            st, oo = http("GET", PAPER + "/orders?status=open&symbols=QQQ&nested=false")
            for o in (oo if isinstance(oo, list) else []):
                if self.guard("cancel of open order %s" % o["id"]):
                    http("DELETE", PAPER + "/orders/" + o["id"])
                    self.say("FLAT", None, "cancelled open order %s %s %s %s" % (o["id"][:8], o.get("side"),
                                                                              o.get("qty"), o.get("symbol")))
            n = self.net(SYM)
            if n:
                self.say("FLAT", None, "residual QQQ %+d on PA3I64VLC after the card exits: closing it" % n)
                self.send_delta(SYM, -n, None, p, "residual at %s" % fsl.hm(self.flat_m))
        self.say("FLAT", None, "%s: every card flat. %s" % (fsl.hm(self.flat_m), "; ".join(
            "%s $%+.2f" % (CARDS[k]["name"], self.card_realised(k)) for k in KEYS)))
        self.save()


# ---------------------------------------------------------------- modes

def run_replay(day, quiet=False, bp=DEFAULT_BP):
    """Walk a past day minute by minute (cached SIP bars). Returns (runner, bars, inputs) or None. bp = B (v3)."""
    D = Data()
    bars = dix.session_bars(D.minute(day), day)
    if len(bars) < (150 if dix.is_early_close(day) else 300):
        print("OC REPLAY %s: only %d bars in the cache" % (day, len(bars)))
        return None
    I = D.inputs(day, live=False)
    R = OCRunner("replay", day, I)
    out = io.StringIO() if quiet else sys.stdout
    with contextlib.redirect_stdout(out):
        print("OC REPLAY %s (%s). Card %s. No orders: every order is printed as DRY-RUN would send. %d SIP bars "
              "%s..%s. Fills assumed at the minute's open (stops at the stop, O1's target at the target, Card 46 at "
              "the band)." % (day, LABEL, CARD, len(bars), hm_ts(bars[0]["t"]), hm_ts(bars[-1]["t"])))
        R.clock = core.ts_at(day, "09:25")
        R.set_pot(bp, "assumed (replay, --buying-power)")
        flat_ts = core.ts_at(day, fsl.hm(R.flat_m))
        for k, b in enumerate(bars):
            if mins(b["t"]) < FIRST_MIN:
                continue
            R.clock = b["t"]
            if b["t"] >= flat_ts:
                R.flatten(bars[k - 1]["c"])
                break
            R.keep_bar(b, at_open=True)
            R.on_minute(bars[:k] + [forming(b["t"], b["o"])], b["o"], b["t"])
            R.touch46(b=b)
            R.keep_bar(b)
            R.track(b["h"])
        status_print(R.L, None)
    R.out = out.getvalue() if quiet else None
    return R, bars, I


def compare(R, bars, I):
    """The runner's closed trades vs the book's full-day trades (final=True), per card. Returns (lines, ok).
    Expected difference: a card the book exits at the 16:00 close (Card 2, Control, Mauricio v1) is flat at 15:59."""
    full = run_book(bars, I, final=True)
    plain = run_book(bars, I, final=True, plain=True)
    L, ok = [], True
    close_ts = bars[-1]["t"] + 60
    for key in KEYS:
        mine = [t for t in R.L["trades"] if t["line"] == key and t["status"] == "closed"]
        book = full[key]["trades"]
        L.append("  %s (%s): book %d trade(s), runner %d" % (CARDS[key]["name"], CARDS[key]["id"], len(book),
                                                             len(mine)))
        for i in range(max(len(book), len(mine))):
            x = book[i] if i < len(book) else None
            t = mine[i] if i < len(mine) else None
            bs = ("%s %s @%.2f -> %s @%.2f (%s)" % (SIDEW[x["side"]], hm_ts(x["entry_t"]), x["entry"],
                                                     hm_ts(x["exit_t"]), x["exit"], x["why"])) if x else "-"
            rs = ("%s %s @%.2f -> %s @%.2f (%s) x%d" % (SIDEW[t["side"]], hm_ts(t["entry_t"]), t["entry"],
                                                         hm_ts(t["exit_t"]), t["exit"], t["why"], t["qty"])) if t else "-"
            if x and t and x["side"] == t["side"] and x["entry_t"] == t["entry_t"] and \
                    abs(x["entry"] - t["entry"]) < 5e-4 and x["exit_t"] == t["exit_t"] and abs(x["exit"] - t["exit"]) < 5e-4:
                verdict = "MATCH"
            elif x and t and x["why"] == "close" and x["exit_t"] == close_ts and \
                    x["side"] == t["side"] and x["entry_t"] == t["entry_t"] and abs(x["entry"] - t["entry"]) < 5e-4 \
                    and t["exit_t"] == core.ts_at(R.day, fsl.hm(R.flat_m)):
                verdict = "MATCH (expected: book exits at the %s close, runner flat at %s)" % (
                    hm_ts(close_ts), fsl.hm(R.flat_m))
            else:
                verdict = "MISMATCH"
                ok = False
            L.append("    book   %s\n    runner %s\n    -> %s" % (bs, rs, verdict))
        if CARDS[key]["safety"] is not None:
            p = plain[key]["trades"]
            same = [(x["side"], x["entry_t"], x["exit_t"]) for x in p] == [(x["side"], x["entry_t"], x["exit_t"])
                                                                         for x in book]
            L.append("    plain %s (no 1%% stop): %s" % (CARDS[key]["name"], "same trades: the 1% stop did not bite"
                                                           if same else
                                                            "; ".join("%s %s->%s (%s)" % (
                                                                SIDEW[x["side"]], hm_ts(x["entry_t"]),
                                                                hm_ts(x["exit_t"]), x["why"]) for x in p) +
                                                            "  <- the 1% stop BIT"))
    return L, ok


def causal(day, D=None):
    """The book point in time (closed bars only, final=False) at every minute vs the full-day run. (ok, text)."""
    D = D or Data()
    bars = dix.session_bars(D.minute(day), day)
    I = D.inputs(day, live=False)
    full = run_book(bars, I, final=True)
    bad, n = [], 0
    ends = [b["t"] for b in bars[1:]] + [bars[-1]["t"] + 60]
    for T in ends:
        part = run_book([b for b in bars if b["t"] < T], I, final=False)
        n += 1
        for key in KEYS:
            F = full[key]["trades"]
            for x in part[key]["trades"]:
                if x["exit_t"] is None:
                    f = next((y for y in F if y["side"] == x["side"] and y["entry_t"] == x["entry_t"] and
                              abs(y["entry"] - x["entry"]) < 1e-9), None)
                    if f is None or (f["exit_t"] < T and f["why"] != "close"):
                        bad.append("%s %s open at %s not in the full day (or exited earlier)" % (key, hm_ts(T), x))
                else:
                    f = next((y for y in F if y["side"] == x["side"] and y["entry_t"] == x["entry_t"] and
                              abs(y["entry"] - x["entry"]) < 1e-9 and y["exit_t"] == x["exit_t"] and
                              abs(y["exit"] - x["exit"]) < 1e-9), None)
                    if f is None:
                        bad.append("%s %s closed trade differs from the full day: %s" % (key, hm_ts(T), x))
            for y in F:
                if y["why"] != "close" and y["exit_t"] < T:
                    if not any(x["exit_t"] == y["exit_t"] and x["entry_t"] == y["entry_t"] for x in
                               part[key]["trades"]):
                        bad.append("%s %s: full-day trade %s missing point in time" % (key, hm_ts(T), y))
    endp = run_book(bars, I, final=False)
    for key in KEYS:
        a = [(x["side"], x["entry_t"], x["entry"]) for x in full[key]["trades"]]
        b = [(x["side"], x["entry_t"], x["entry"]) for x in endp[key]["trades"]]
        if a != b:
            bad.append("%s end of day: entries differ %s vs %s" % (key, a, b))
    txt = "causality %s: %d minutes checked, %s" % (day, n, "OK (point in time = full day)" if not bad else
                                                    "%d PROBLEMS: %s" % (len(bad), "; ".join(bad[:5])))
    return not bad, txt


def run_clock(mode, sim_day=None, bp=DEFAULT_BP):
    clock = SimClock(dt.datetime.combine(sim_day, dt.time(9, 25), NY)) if mode == "sim" else RealClock()
    day = clock.now().date()
    ok, seen, why = (False, None, "skipped (simulated clock)") if mode == "sim" else account_check()
    if mode == "live" and not ok:
        print("REFUSED: not the Original Cards account (%s). Nothing sent; the runner stops." % why, flush=True)
        return 2
    if mode != "sim" and core.session(day) is None:
        print("OC no session today (%s): nothing to do" % day)
        return 0
    D = Data()
    I = D.inputs(day, live=True)
    R = OCRunner(mode, day, I)
    lock = open(os.path.join(R.dir, "runner.lock"), "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("OC another runner holds %s: not starting a second one" % os.path.join(R.dir, "runner.lock"))
        return 1
    if mode == "sim":
        feed = SimFeed(dix.session_bars(D.minute(day), day))
        R.clock = int(clock.now().timestamp())
    else:
        feed = LiveFeed(day)
    if mode == "live":
        R.say("START", None, "LIVE on %s (%s). Card %s. Every order re-checks the account first." % (seen, LABEL, CARD))
        R.L["account"] = seen
    else:
        R.say("START", None, "%s (no order is sent). Account check for information: %s" % (
            mode.upper(), why if mode == "sim" else ("OK, " if ok else "REFUSED: not the Original Cards account, ") + why))
    R.say("NOTE", None, "history %d sessions, previous close %.2f, today's dividend taken as 0 (as index now); "
          "flat at %s" % (len(I.hist), I.pc, fsl.hm(R.flat_m)))
    if POT is not None:                   # v3: B once a day, at the first check (the runner starts before 09:30)
        if mode == "live" or (mode == "dry" and ok):
            have = R.L.get("pot")
            B = None if have and have.get("date") == day.isoformat() else read_buying_power()
            late = clock.now().hour * 60 + clock.now().minute >= 9 * 60 + 30
            R.set_pot(B, "GET /v2/account buying_power of %s%s" % (seen, ", read LATE (after 09:30): open positions "
                                                                       "or orders may have lowered it" if late else ""))
        else:
            R.set_pot(bp, "assumed (%s, --buying-power; not read from PA3I64VLC)" % mode)
    if R.L.get("started") is None:
        R.L["started"] = clock.now().isoformat()
    if mode == "live":
        n, ln = R.net(SYM), R.ledger_net(SYM)
        if n != ln:
            R.say("NOTE", None, "PA3I64VLC holds QQQ %+d, the ledger's open cards add up to %+d" % (n, ln))
    R.save()
    last_min, last_keep = None, 0
    while True:
        t = clock.now()
        if mode == "sim":
            R.clock = int(t.timestamp())
        now_ts = int(t.timestamp())
        if t.weekday() >= 5:
            R.say("END", None, "weekend: nothing to do")
            break
        m = t.hour * 60 + t.minute
        if m >= R.flat_m:
            R.flatten(feed.price(now_ts))
            break
        if m < FIRST_MIN:
            clock.sleep(min(30, max(1, (FIRST_MIN - m) * 60 - t.second)))
            continue
        T = now_ts // 60 * 60
        if T != last_min and t.second >= 2:
            last_min = T
            try:
                closed = []
                for _ in range(10):                  # wait (up to ~20 s) for the just-closed bar to be published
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
                        R.say("NOTE", None, "no %s bar in the feed after 20 s: minutes %s..%s filled flat at the last "
                              "close %.2f" % (hm_ts(T - 60), hm_ts(closed[-1]["t"] + 60), hm_ts(T - 60),
                                              closed[-1]["c"]))
                        while closed[-1]["t"] + 60 < T:
                            c_ = closed[-1]["c"]
                            closed.append({"t": closed[-1]["t"] + 60, "o": c_, "h": c_, "l": c_, "c": c_, "v": 0,
                                           "filled": True})
                    p = feed.price(int(clock.now().timestamp()))
                    if p:
                        R.on_minute(closed + [forming(T, p)], p, T)
                    if mode == "live":           # stacked cards: the account's QQQ = the sum of the open card lines
                        n_, ln_ = R.net(SYM), R.ledger_net(SYM)
                        if n_ != ln_:
                            R.note_once("net|%d|%d" % (n_, ln_), "NOTE", None, "PA3I64VLC holds QQQ %+d, the open "
                                        "card lines add up to %+d (a stop leg that just filled shows until the keeper "
                                        "reads it)" % (n_, ln_))
            except Exception as e:  # keep running: the stops at Alpaca and the local keeper still protect
                R.say("ERROR", None, "minute %s: %r" % (hm_ts(T), e))
        now_ts = int(clock.now().timestamp())
        if now_ts - last_keep >= KEEP_S:
            last_keep = now_ts
            try:
                p = feed.price(now_ts)
                if p is not None:
                    R.touch46(p=p, now_ts=now_ts)
                if R.open_trades():
                    R.keep_tick(p)
            except Exception as e:
                R.say("ERROR", None, "keeper: %r" % e)
        clock.sleep(1)
    status_print(R.L, feed.price(int(clock.now().timestamp())))
    return 0


def status_print(L, p=None):
    print("ORIGINAL CARDS status %s (%s, mode %s, account %s). Card %s." % (
        L.get("date"), LABEL, L.get("mode"), L.get("account") or "-", L.get("card") or CARD))
    pot = L.get("pot")
    if pot:
        print("  pots: B $%.2f (%s, read %s); each card's own pot P = B / %d = $%.2f; shares = min(%d, floor(P / price))"
              % (pot["B"], pot["source"], pot["read"], pot["n"], pot["P"], pot["max_shares"]))
    elif POT is not None:
        print("  pots: NOT SET for this ledger (B not read yet): no card can enter until it is")
    tr, to = 0.0, 0.0
    for key in KEYS:
        ts = [t for t in L.get("trades", []) if t["line"] == key]
        r = sum(t["usd"] for t in ts if t["status"] == "closed" and t.get("usd") is not None)
        op = [t for t in ts if t["status"] == "open"]
        o, pos = 0.0, "flat"
        if op:
            t = op[0]
            o = t["side"] * (p - t["entry"]) * t["qty"] if p else 0.0
            pos = "%s %d @%.2f stop %.2f (%s)%s%s" % (SIDEW[t["side"]], t["qty"], t["entry"], t["stop"], t["stop_where"],
                                                     (" target %.2f" % t["target"]) if t.get("target") else "",
                                                     (" open $%+.2f" % o) if p else "")
        tr += r
        to += o
        sh = ",".join(str(t["qty"]) for t in ts if not t["id"].endswith("p")) or "-"
        used = sum(t["qty"] * t.get("ref", t["entry"]) for t in op)
        print("  %-12s %2d closed $%+9.2f | shares %s | now %s%s%s" % (
            CARDS[key]["name"], len([t for t in ts if t["status"] == "closed"]), r, sh, pos,
            (" | pot $%.2f, in use $%.2f" % (pot["P"], used)) if pot else "", " | LIMIT reached" if r <= -DAY_LOSS else ""))
    print("  TOTAL realised $%+.2f, open $%+.2f, day $%+.2f (fill to fill, before costs)" % (tr, to, tr + to))
    print("  ledger net QQQ %+d" % sum(t["side"] * t["qty"] for t in L.get("trades", []) if t["status"] == "open"))
    if pot:
        print("  open cards' entry notional $%.2f of B $%.2f" % (sum(t["qty"] * t.get("ref", t["entry"]) for t in
                                                                     L.get("trades", []) if t["status"] == "open"),
                                                                 pot["B"]))


def status(which, rdate):
    d = {"live": BASE, "dry": os.path.join(BASE, "dry" + vtag())}.get(which) or os.path.join(BASE, which + vtag(),
                                                                                              rdate)
    try:
        L = json.load(open(os.path.join(d, "ledger.json")))
    except (OSError, ValueError):
        print("No ledger at %s" % os.path.join(d, "ledger.json"))
        return 1
    p = latest_price() if which in ("live", "dry") else None
    status_print(L, p)
    if which == "live":
        ok, seen, why = account_check()
        if not ok:
            print("  PA3I64VLC position not read: REFUSED: not the Original Cards account (%s)" % why)
        else:
            st, pos = http("GET", PAPER + "/positions/" + SYM)
            print("  PA3I64VLC QQQ position: %s" % (pos.get("qty") if isinstance(pos, dict) and st == 200 else 0))
    return 0


def verify(days, bp=DEFAULT_BP):
    D = Data()
    D.daily(max(days))                     # one daily fetch (2 calls) covers every replay day
    rep = []
    tdir = os.path.join(BASE, {CARD_V1: "tests", CARD_V2: "tests-v2"}.get(CARD, "tests-v3"))
    os.makedirs(tdir, exist_ok=True)
    all_ok = True
    for day in days:
        r = run_replay(day, quiet=True, bp=bp)
        if r is None:
            rep.append("%s: no data" % day)
            all_ok = False
            continue
        R, bars, I = r
        lines, ok = compare(R, bars, I)
        cok, ctxt = causal(day, D)
        all_ok = all_ok and ok and cok
        block = "== %s: replay vs book %s; %s\n%s" % (day, "MATCH" if ok else "MISMATCH", ctxt, "\n".join(lines))
        if POT is not None:
            pk, pot = R.peak, R.L["pot"]
            over = pk["ref"][0] > pot["B"] + 1e-6
            all_ok = all_ok and not over
            block += ("\n  pots: B $%.2f, P $%.2f; largest open entry notional $%.2f at %s (%d cards) %s B; at the fills "
                      "$%.2f; at market (minute highs) $%.2f at %s" % (
                          pot["B"], pot["P"], pk["ref"][0], pk["ref"][1], pk["ref"][2], "ABOVE" if over else "<=",
                          pk["fill"][0], pk["mkt"][0], pk["mkt"][1]))
        rep.append(block)
        with open(os.path.join(tdir, "replay-%s.txt" % day), "w") as f:
            f.write(R.out + "\n" + block + "\n")
    text = "\n".join(rep) + "\n\nALL DAYS: %s" % ("MATCH and causal" if all_ok else "see MISMATCH / PROBLEMS above")
    with open(os.path.join(tdir, "verify.txt"), "w") as f:
        f.write(text + "\n")
    print(text)
    return 0 if all_ok else 1


def main():
    ap = argparse.ArgumentParser(description="ORIGINAL CARDS on paper account %s (%s)" % (ORIGINAL, LABEL))
    vp = argparse.ArgumentParser(add_help=False)
    vg = vp.add_mutually_exclusive_group()
    vg.add_argument("--v1", action="store_true", help="use the v1 card file (Card 2, O1, Card 46): replays, the sim "
                    "clock and tests only; live and dry runs use v4, or v5 with --v5")
    vg.add_argument("--v2", action="store_true", help="use the v2 card file (six cards, 74 shares, no pots): replays, "
                    "the sim clock and tests only; live and dry runs use v4, or v5 with --v5")
    vg.add_argument("--v3", action="store_true", help="use the v3 card file (pots, no take): replays, the sim clock "
                    "and tests only; live and dry runs use v4, or v5 with --v5")
    vg.add_argument("--v5", action="store_true", help="use the v5 card file (v4 + look gate, "
                    "research/original_cards_v5_prereg.md): live, dry, replays and tests")
    bpp = argparse.ArgumentParser(add_help=False)
    bpp.add_argument("--buying-power", type=float, default=DEFAULT_BP, metavar="B",
                     help="B for the v3 pots in replays, the sim clock, tests and a dry run off PA3I64VLC (default "
                     "%.0f); live always reads it from PA3I64VLC" % DEFAULT_BP)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="read GET /v2/account and say whether orders would be allowed")
    lk = sub.add_parser("look", help="v5: write the session's live-chart look (which sides a new entry may take)")
    lk.add_argument("--allow", required=True, choices=("long", "short", "both", "none"))
    lk.add_argument("--why", required=True)
    lk.add_argument("--price", type=float)
    r = sub.add_parser("run", parents=[vp, bpp], help="dry run by default; --live sends real paper orders to PA3I64VLC only")
    g = r.add_mutually_exclusive_group()
    g.add_argument("--live", action="store_true", help="REAL paper orders (needs ORIGINAL_ACCOUNT_NUMBER=PA3I64VLC)")
    g.add_argument("--dry-run", action="store_true", default=True, help="print the orders, send none (default)")
    g.add_argument("--replay", metavar="DATE", help="walk DATE minute by minute on cached bars; no orders")
    g.add_argument("--sim-clock", metavar="DATE", help="the clock loop on a simulated clock over DATE; no orders")
    s = sub.add_parser("status", parents=[vp], help="per card position and today's dollars (from the ledger)")
    s.add_argument("--dry", action="store_true")
    s.add_argument("--replay", metavar="DATE")
    s.add_argument("--sim", metavar="DATE")
    v = sub.add_parser("verify", parents=[vp, bpp], help="replay + book compare + causality for each DATE")
    v.add_argument("dates", nargs="+")
    c = sub.add_parser("causal", parents=[vp], help="point-in-time book vs full-day book for each DATE")
    c.add_argument("dates", nargs="+")
    a = ap.parse_args()
    os.makedirs(BASE, exist_ok=True)
    old = "--v1" if getattr(a, "v1", False) else ("--v2" if getattr(a, "v2", False) else
                                                   ("--v3" if getattr(a, "v3", False) else None))
    if getattr(a, "v5", False):
        setup(CARD_V5)
    if old:
        if a.cmd == "run" and not (a.replay or a.sim_clock):
            print("%s is for replays, the sim clock and tests only: live and dry runs use v4 (%s) or --v5" % (old, CARD_V4))
            return 2
        if a.cmd == "status" and not (a.replay or a.sim):
            print("%s is for replay / sim status only" % old)
            return 2
        setup({"--v1": CARD_V1, "--v2": CARD_V2, "--v3": CARD_V3}[old])
    if getattr(a, "buying_power", DEFAULT_BP) <= 0:
        print("--buying-power must be above 0")
        return 2
    if a.cmd == "run" and a.live and a.buying_power != DEFAULT_BP:
        print("--buying-power is not used live: B is read from PA3I64VLC")
        return 2
    if a.cmd == "look":
        g = write_look(a.allow, a.why, a.price)
        print("LOOK %s allow %s%s: %s" % (g["hm"], g["allow"], " at %.2f" % a.price if a.price else "", a.why))
        return 0
    if a.cmd == "check":
        ok, seen, why = account_check()
        print(("OK: %s; orders would be allowed" % why) if ok else ("REFUSED: not the Original Cards account (%s)" % why))
        return 0 if ok else 2
    if a.cmd == "status":
        if a.replay:
            return status("replay", a.replay)
        if a.sim:
            return status("sim", a.sim)
        return status("dry" if a.dry else "live", None)
    if a.cmd == "verify":
        return verify([core.parse_date(d) for d in a.dates], a.buying_power)
    if a.cmd == "causal":
        D = Data()
        okall = True
        for d in a.dates:
            ok, txt = causal(core.parse_date(d), D)
            okall = okall and ok
            print(txt)
        return 0 if okall else 1
    if a.replay:
        res = run_replay(core.parse_date(a.replay), bp=a.buying_power)
        if res:
            lines, ok = compare(*res)
            print("Replay vs the index book (final=True, same params):\n" + "\n".join(lines))
        return 0
    if a.sim_clock:
        return run_clock("sim", core.parse_date(a.sim_clock), a.buying_power)
    return run_clock("live" if a.live else "dry", bp=a.buying_power)


if __name__ == "__main__":
    sys.exit(main())
