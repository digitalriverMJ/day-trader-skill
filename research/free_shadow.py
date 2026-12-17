"""FREE SHADOW DESK v1: the live paper desk's card signals with EVERY block switched off (shadow, information only).

Jose, Wed 16 Dec 2026 ~10:09 ET: "I want you to do all the same trades. I want you to put them into a shadow trade
... with no trade watcher. Remove the trade watcher, remove any blocks, and trade freely ... on the shadow tests,
you've got no trading, no trending rules. I want to test you following the trends and you not following the trends."

Then, ~10:17 ET: "On the shadow trades, remember, there's no trend watcher, there's no blocks. You're trading how
you was trading before, okay? Before we set up the trending stuff." So each line uses its card's own signal as it was
before the trend layer; JB-1's raw signal has been the same since v1 (v4's in-script F2 check was removed in v5, and
v5 to v7 only changed the desk gate, which is off here). The card lists the version used for every line.

Pre-registered in research/cards/free-shadow-v1.json (status "shadow, information only; not approved") before the
first real run. It places NO orders and makes no broker order or account call: market-data GETs only (Alpaca's
data API). It does not change trader-desk/desk.py, desk_index.py, desk_guard.py, trail_watch.py, research/jb1_bb.py,
any card in force or any scheduled task. It imports desk.trend_gate only to READ, for each shadow trade, which live
rule would have blocked it.

THE LINES (each as the live paper desk runs it today, same raw card signal):
  JB-1 v7, Card 46/46C (one live line with re-entries), Card 2 (v-qqq-card2-tp250), the Card 2 control
  (v-qqq-control-tp250), Mauricio v1, O1, Card 2 MP and O1 MP on QQQ, their TQQQ copies, and Lag-1.
BLOCKS OFF: Rule One (DAY, OPEN, F1, F2, F4), G4 on JB-1, declared choppy days, Major's pivot side filter on the MP
  lines, "the account holds QQQ the other way" (each shadow line is independent, its own account: no netting, no
  shared take), the $750 daily loss limit (the time it WOULD first have refused a shadow entry is printed), loser
  limits, the Watcher, HALTs and missed checks.
MECHANICS KEPT: $100 risk at each card's own stop (shares = floor(100 / |entry - stop|)); Major's keeper per line
  (at +$200 lock +$100, then trail 0.5% behind the best price; take = the live TAKE_USD, +$100 now); each card's own exits (Card 2 / control
  exit or flip at their checks, v1 / O1 / MP O1 only at the stop, keeper or close, Card 46 re-entry on a band touch
  until 10:29 after any exit, JB-1 one position at a time and no entry from 15:30); flat at the open of the 15:54
  minute (Lag-1 at the 15:59 close); same day only.
FILLS: a bar-close signal fills at the OPEN of the next 1-minute bar after the signal bar. A Card 46 touch fills at
  the band (or the minute's open if it opened beyond it), as a resting stop entry. A stop fills at the stop, or at the
  bar's open if the bar opened through it. The take fills at its price, or the open if gapped through. One minute
  reaching both the stop and the take counts as the stop.
ENGINE: research/run_batch108.py sim_desk in mode P<live take> (card free-shadow-v2; v1 used P400), run one line at a time, with the daily
  limit removed and Card 46 re-entry after any exit (stop, trail or take), as the live line now does. Signals from
  research/run_batch107.py prep_day (the index engine's own functions in trader-desk/desk_index.py); JB-1 signals
  computed here on the raw IEX bars as research/jb1_bb.py reads them.
DATA: the day's QQQ and TQQQ 1-minute bars from Alpaca, IEX by default (what the live JB-1 and the trend gate read;
  missing minutes are filled flat at the last close), SIP with --feed sip for a past day; about 45 earlier SIP
  sessions for the noise-band sigma; Alpaca daily bars for the previous close, dividends, Card 46 arming and pivots.
TAGS per shadow trade: TOOK (a live paper trade of that line, same side, opened 90 s before to 6 min after the
  shadow entry minute), BLOCKED (by which rule: desk.trend_gate as in the code now, read at that minute; the MP pivot
  filter; JB-1's account check; the $750 limit; a known HALT), LIVE BUSY (the live line already held a trade) or
  NOT SEEN. Live trades with no shadow match are listed as REAL ONLY.
REAL: the live paper fills of the day from trader/desk/trail_log.jsonl and trail_state.json (the keeper's state, as
  trail_watch.py status prints it), plus trader/desk/paper_sim.json trades not in the keeper log; JB-1's entries are
  cross-checked with trader/desk/jb1.jsonl. Real $ = side x (exit - entry) x shares, before costs.
Dollars are shown before costs on both sides (the shadow after 1 cent a share a side is stored too).

Usage (keys are never printed or stored; the proxy injects the real ones):
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder python3 research/free_shadow.py now
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder python3 research/free_shadow.py eod [--date YYYY-MM-DD]
  python3 research/free_shadow.py status
eod appends one JSON row per line to trader/desk/free_shadow.jsonl (outside git; a re-run replaces that day's rows).
"""
import argparse
import datetime as dt
import inspect
import json
import math
import re
import os
import statistics as st
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
os.chdir(ROOT)                      # the desk's own relative paths (trader/desk/...) resolve from the repo root
import run_batch108 as b108  # noqa: E402
import run_batch89 as b89  # noqa: E402
import desk  # noqa: E402

b107 = b108.b107
core, dix, data = desk.core, desk.dix, desk.data
NY = ZoneInfo("America/New_York")
CARD = "research/cards/free-shadow-v2.json"
LABEL = "shadow, information only; not approved"
START = "2026-12-16"
OUT = os.path.join(ROOT, "trader", "desk", "free_shadow.jsonl")
TRAIL_LOG = os.path.join(ROOT, "trader", "desk", "trail_log.jsonl")
TRAIL_STATE = os.path.join(ROOT, "trader", "desk", "trail_state.json")
PAPER_SIM = os.path.join(ROOT, "trader", "desk", "paper_sim.json")
JB1_LOG = os.path.join(ROOT, "trader", "desk", "jb1.jsonl")
VC_LOG = os.path.join(ROOT, "trader", "desk", "vc_shadow.jsonl")
HIST_CAL_DAYS = 70
def live_take():
    """The live keeper take per line, read (not imported) from trader-desk/trail_watch.py TAKE_USD."""
    src = open(os.path.join(ROOT, "trader-desk", "trail_watch.py")).read()
    m = re.search(r"^TAKE_USD\s*=\s*([0-9.]+)", src, re.M)
    if not m:
        raise SystemExit("free_shadow: TAKE_USD not found in trader-desk/trail_watch.py")
    return float(m.group(1))


TAKE = live_take()
MODE = "P%d" % TAKE
COST = b108.COST
DAY_LIMIT, RISK = 750.0, 100.0
TOOK_WINDOW = (-90, 360)            # seconds around the shadow entry minute
KNOWN_HALTS = {"2026-12-15": "15:11"}   # HANDOVER 15 Dec: "DESK HALTED (Jose: 'Trading, stop now.')" 15:11 ET
SIDEW = {1: "LONG", -1: "SHORT"}

# (key, name, live paper card ids, research card). The research card's cid is the live paper id (the gate reads it).
LINES = [
    ("jb1", "JB-1 v7", ["v-qqq-jb1-bb"],
     {"cid": "v-qqq-jb1-bb", "name": "JB-1", "kind": "enter", "src": "jb1", "stop": ("index",), "sym": "QQQ"}),
    ("c46", "Card 46/46C", ["card46", "i46-narrow-range-orb-qqq", "i46c-narrow-range-orb-qqq-reentry"],
     {"cid": "card46", "name": "Card 46/46C", "kind": "orb", "src": "orb", "stop": ("band",), "sym": "QQQ",
      "reentry": True}),
    ("c2", "Card 2", ["v-qqq-card2-tp250", "i2-noise-band-qqq"],
     {"cid": "v-qqq-card2-tp250", "name": "Card 2", "kind": "want", "src": "c2", "stop": ("pct", 0.40), "sym": "QQQ"}),
    ("ctl", "Control", ["v-qqq-control-tp250", "i2c-noise-band-qqq-control"],
     {"cid": "v-qqq-control-tp250", "name": "Control", "kind": "want", "src": "ctl", "stop": ("pct", 0.75),
      "sym": "QQQ"}),
    ("v1", "Mauricio v1", ["v-qqq-mauricio-v1"],
     {"cid": "v-qqq-mauricio-v1", "name": "Mauricio v1", "kind": "enter", "src": "v1", "stop": ("pct", 1.0),
      "sym": "QQQ"}),
    ("o1", "O1", ["v-qqq-o1"],
     {"cid": "v-qqq-o1", "name": "O1", "kind": "enter", "src": "o1", "stop": ("index",), "sym": "QQQ"}),
    ("c2mp", "Card 2 MP QQQ", ["v-qqq-card2-mp"],
     {"cid": "v-qqq-card2-mp", "name": "Card 2 MP QQQ", "kind": "want", "src": "c2mp", "stop": ("abs", 2.70),
      "sym": "QQQ"}),
    ("o1mp", "O1 MP QQQ", ["v-qqq-o1-mp"],
     {"cid": "v-qqq-o1-mp", "name": "O1 MP QQQ", "kind": "enter", "src": "o1mp", "stop": ("abs", 2.70),
      "sym": "QQQ"}),
    ("tc2mp", "Card 2 MP TQQQ", ["v-tqqq-card2-mp"],
     {"cid": "v-tqqq-card2-mp", "name": "Card 2 MP TQQQ", "kind": "want", "src": "c2mp", "stop": ("abs", 0.33),
      "sym": "TQQQ"}),
    ("to1mp", "O1 MP TQQQ", ["v-tqqq-o1-mp"],
     {"cid": "v-tqqq-o1-mp", "name": "O1 MP TQQQ", "kind": "enter", "src": "o1mp", "stop": ("abs", 0.33),
      "sym": "TQQQ"}),
    ("lag1", "Lag-1", ["v-qqq-vc-lag1"],
     {"cid": "v-qqq-vc-lag1", "name": "Lag-1", "kind": "enter", "src": "lag1", "stop": ("pct", 0.5), "sym": "QQQ",
      "flat": "close"}),
]
MP_KEYS = ("c2mp", "o1mp", "tc2mp", "to1mp")


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def hm_ts(ts):
    return dt.datetime.fromtimestamp(ts, NY).strftime("%H:%M")


# ---------------------------------------------------------------- the engine (no daily limit, 46 re-entry after any exit)

def _engine():
    src = inspect.getsource(b108.sim_desk)
    old = 'not c.get("reentry") or l["last_why"] != "stop"'
    assert src.count(old) == 1, "run_batch108.sim_desk changed: Card 46 re-entry line not found"
    assert src.count("DAY_LIMIT") == 1, "run_batch108.sim_desk changed: day limit check not found"
    src = src.replace(old, 'not c.get("reentry") or l["last_why"] not in ("stop", "trail", "take")')
    src = src.replace("def sim_desk(", "def sim_free(")
    ns = dict(vars(b108))
    ns["DAY_LIMIT"] = float("inf")          # no daily loss limit: the would-be time is worked out after the run
    ns["MODES"] = dict(ns["MODES"], **{MODE: {"shared": False, "take": TAKE, "half": False}})
    exec(compile(src, "<sim_free>", "exec"), ns)
    return ns["sim_free"]


sim = _engine()


def no_gate(card, D, E, side):
    return True


# ---------------------------------------------------------------- data (market-data GETs only)

_raw_bars = data.alpaca_bars
_MEMO = {}


def _bars_memo(symbols, start, end, seconds=300, feed="sip"):
    """One fetch per request in this process (desk.trend_read reads the same day many times)."""
    key = (tuple(symbols), start, end, seconds, feed)
    if key not in _MEMO:
        _MEMO[key] = _raw_bars(symbols, start, end, seconds, feed)
    return _MEMO[key]


data.alpaca_bars = _bars_memo           # this process only; no file changes


def with_m(rows, day):
    out = []
    for r in core.regular(rows, day):
        t = dt.datetime.fromtimestamp(r["t"], NY)
        out.append({"t": r["t"], "m": t.hour * 60 + t.minute, "o": r["o"], "h": r["h"], "l": r["l"], "c": r["c"],
                    "v": r.get("v") or 0})
    return out


def fetch(day, feed, now_ts=None):
    """Everything one day needs. Returns a dict or {"error": ...}."""
    notes = []
    hs, he = day - dt.timedelta(days=HIST_CAL_DAYS), day - dt.timedelta(days=1)
    try:
        hist, hfeed = data.alpaca_bars(["QQQ"], hs, he, 60, "sip").get("QQQ") or [], "sip"
    except core.DeskError as e:
        notes.append("history SIP refused (%s), IEX used" % e)
        hist, hfeed = data.alpaca_bars(["QQQ"], hs, he, 60, "iex").get("QQQ") or [], "iex"
    try:
        got = data.alpaca_bars(["QQQ", "TQQQ"], day, day, 60, feed)
    except core.DeskError as e:
        if feed == "sip":
            notes.append("day SIP refused (%s), IEX used" % e)
            feed = "iex"
            got = data.alpaca_bars(["QQQ", "TQQQ"], day, day, 60, feed)
        else:
            raise
    q, tq = got.get("QQQ") or [], got.get("TQQQ") or []
    if now_ts is not None:
        q = [b for b in q if b["t"] + 60 <= now_ts]
        tq = [b for b in tq if b["t"] + 60 <= now_ts]
    raw = with_m(q, day)
    if not raw:
        return {"error": "no QQQ regular-session bars on %s yet (weekend, holiday, before 09:31 or not out)" % day}
    if raw[0]["m"] != 570:
        notes.append("first QQQ bar of the day is %s, not 09:30" % hm(raw[0]["m"]))
    bars = b107.fill_minutes([dict(b) for b in raw])
    tqb = with_m(tq, day)
    TQ = b89.align(bars, tqb) if tqb else None
    if TQ is None:
        notes.append("no TQQQ bars: TQQQ lines not replayed")
    days = {}
    for d in core.days_in(hist):
        s = dix.session_bars(hist, d)
        if len(s) >= (150 if dix.is_early_close(d) else 300):
            days[d] = s
    prior = sorted(d for d in days if d < day)
    h14 = [dix.moves(days[d]) for d in prior[-14:]]
    try:
        daily = data.alpaca_daily("QQQ", day - dt.timedelta(days=HIST_CAL_DAYS + 10), day)
    except core.DeskError as e:     # the free plan refuses SIP from the last 15 minutes: today's row is not needed
        daily = data.alpaca_daily("QQQ", day - dt.timedelta(days=HIST_CAL_DAYS + 10), day - dt.timedelta(days=1))
        notes.append("daily bars to yesterday only (%s); today's dividend taken as 0" % e)
    pk = sorted(k for k in daily if k < day.isoformat())
    if not pk or len(h14) < 14:
        return {"error": "not enough history before %s (%d sessions, %d daily rows)" % (day, len(h14), len(pk))}
    pc = daily[pk[-1]]["c"]
    div = (daily.get(day.isoformat()) or {}).get("div", 0.0) or 0.0
    daily_prev = [daily[k] for k in pk[-12:]]
    pv = dix.pivots_for({k: v for k, v in daily.items() if k < day.isoformat()}, day)
    return {"day": day, "feed": feed, "hist_feed": hfeed, "raw": raw, "bars": bars, "TQ": TQ, "h14": h14, "pc": pc,
            "div": div, "daily_prev": daily_prev, "pv": pv, "notes": notes, "prev_day": pk[-1],
            "n_tq": len(tqb), "n_hist": len(prior)}


def lag1_side(day):
    try:
        with open(VC_LOG) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("date") == day.isoformat() and r.get("kind") == "signal":
                    if r.get("signal") and r.get("side") in ("long", "short"):
                        return 1 if r["side"] == "long" else -1, "signal %s" % r["side"]
                    return None, "no signal"
    except OSError:
        pass
    return None, "no vc_shadow record for the day"


# ---------------------------------------------------------------- signals

def jb1_events(raw, bars, F):
    """JB-1 as research/jb1_bb.py reads it: Bollinger(20, 2, pstdev) on the raw bars (no gap filling); the 21st bar
    is the first one the live script sees and is skipped; no signal on a bar closing at or after 15:30. Entry at the
    next minute's open of the filled bars; stop = mid +/- 0.10 capped at 0.25% of that price."""
    idx = {b["t"]: i for i, b in enumerate(bars)}
    c = [b["c"] for b in raw]
    ev = []
    for i in range(21, len(raw)):
        if raw[i]["m"] + 1 >= 930:
            break
        w, w0 = c[i - 19:i + 1], c[i - 20:i]
        m, m0 = st.mean(w), st.mean(w0)
        s = st.pstdev(w)
        u, lo = m + 2 * s, m - 2 * s
        side = -1 if (c[i] < lo and m < m0) else (1 if (c[i] > u and m > m0) else 0)
        if not side:
            continue
        g = idx.get(raw[i]["t"])
        if g is None or g + 1 >= F or g + 1 >= len(bars):
            continue
        P = bars[g + 1]["o"]
        stop = min(m + 0.10, P * 1.0025) if side < 0 else max(m - 0.10, P * 0.9975)
        if abs(P - stop) <= 0.02 or side * (P - stop) <= 0:
            continue
        ev.append((g, side, stop))
    return ev


def build_day(X, replay):
    cards_json = {k: core.read_json(os.path.join(ROOT, "trader-desk", v)) for k, v in b107.CARD_FILES.items()}
    lag, lag_note = lag1_side(X["day"])
    D = b107.prep_day(X["day"], X["bars"], X["h14"], X["pc"], X["div"], None, X["daily_prev"], lag, X["TQ"],
                      cards_json, replay=replay)
    # NO pivot filter: the MP lines take Card 2's checks and O1's entries as they are
    D["chk"]["c2mp"] = dict(D["chk"].get("c2", {}))
    D["ev"]["c2mp"] = list(D["ev"].get("c2", []))
    D["ev"]["o1mp"] = list(D["ev"].get("o1", []))
    D["ev"]["jb1"] = jb1_events(X["raw"], X["bars"], D["F"])
    D["lag_note"] = lag_note
    return D


# ---------------------------------------------------------------- real paper trades

def real_trades(day):
    """Live paper trades opened on the day, from the keeper's log (and state), plus paper_sim trades not there."""
    iso = day.isoformat()
    out, open_ = [], {}
    try:
        f = open(TRAIL_LOG)
    except OSError:
        f = None
    if f:
        with f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if not str(e.get("t", "")).startswith(iso):
                    continue
                ev, card = e.get("event"), e.get("card")
                if ev == "add" and card:
                    if card in open_:
                        out.append(open_.pop(card))
                    open_[card] = {"card": card, "symbol": e.get("symbol") or "QQQ", "opened": e.get("opened") or e["t"],
                                   "side": int(e["side"]), "qty": int(e["qty"]), "entry": float(e["entry"]),
                                   "stop": e.get("stop"), "exit": None, "closed": None, "why": None,
                                   "sim": bool(e.get("sim")), "src": "keeper"}
                elif ev == "closed" and card in open_ and float(e.get("exit") or 0) > 0:
                    open_[card].update(exit=float(e["exit"]), closed=e["t"], why=e.get("why"))
                    out.append(open_.pop(card))
                elif ev == "take profit" and e.get("price"):
                    for cc in e.get("cards") or []:
                        if cc in open_:
                            open_[cc].update(exit=float(e["price"]), closed=e["t"], why="take profit")
                            out.append(open_.pop(cc))
    # the keeper's state (what trail_watch.py status prints) settles trades the log left open
    stt = core.read_json(TRAIL_STATE, {}) or {}
    for card, t in list(open_.items()):
        for x in stt.get("lines", []):
            if x.get("card") == card and str(x.get("opened", "")) == t["opened"] and x.get("status") == "closed" \
                    and float(x.get("exit") or 0) > 0:
                t.update(exit=float(x["exit"]), closed=x.get("closed"), why=x.get("why"))
        out.append(open_.pop(card))
    for x in stt.get("lines", []):        # a state line the log does not have
        if str(x.get("opened", "")).startswith(iso) and not any(
                r["card"] == x.get("card") and r["opened"] == x.get("opened") for r in out):
            out.append({"card": x["card"], "symbol": x.get("symbol") or "QQQ", "opened": x["opened"],
                        "side": int(x["side"]), "qty": int(x["qty"]), "entry": float(x["entry"]), "stop": x.get("stop"),
                        "exit": float(x["exit"]) if float(x.get("exit") or 0) > 0 else None, "closed": x.get("closed"),
                        "why": x.get("why"), "sim": bool(x.get("sim")), "src": "keeper state"})
    def num(x):
        if isinstance(x, dict):
            x = x.get("price")
        try:
            return float(x) if x not in (None, "") else None
        except (TypeError, ValueError):
            return None

    ps = core.read_json(PAPER_SIM, {}) or {}
    for t in ps.get("trades", []):
        if t.get("date") != iso:
            continue
        hhmm = str(t.get("time") or (t.get("sim_entry") or {}).get("time") or "")[:5]
        entry, qty = num(t.get("entry")) or num(t.get("sim_entry")), int(t.get("qty") or t.get("shares") or 0)
        if not entry or not qty or len(hhmm) != 5:
            continue
        if any(r["card"] == t.get("card") and r["opened"][11:16] == hhmm for r in out):
            continue
        out.append({"card": t.get("card"), "symbol": t.get("symbol") or "QQQ", "opened": dt.datetime.fromtimestamp(core.ts_at(day, hhmm), NY).isoformat(),
                    "side": 1 if str(t.get("side")).lower() in ("long", "buy") else -1, "qty": qty,
                    "entry": entry, "stop": None, "exit": num(t.get("exit")), "closed": None, "why": t.get("why"),
                    "sim": not t.get("real", True), "src": "paper_sim"})
    for r in out:
        r["ts"] = int(dt.datetime.fromisoformat(r["opened"]).timestamp())
        r["cts"] = int(dt.datetime.fromisoformat(r["closed"]).timestamp()) if r.get("closed") else None
    out.sort(key=lambda r: r["ts"])
    return out


def jb1_log_entries(day):
    n = 0
    try:
        with open(JB1_LOG) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if str(r.get("ts", "")).startswith(day.isoformat()) and r.get("event") == "entry":
                    n += 1
    except OSError:
        pass
    return n


# ---------------------------------------------------------------- tagging

def live_open(r, E):
    """A live trade holds its shares at E: opened by E and not closed by E (still open = no exit yet)."""
    if r["ts"] > E:
        return False
    if r["cts"] is not None:
        return r["cts"] > E
    return r["exit"] is None

def tag_trade(line, tr, D, X, reals, used, sim_ts_close):
    key, name, ids, card = line
    E = tr["E"]
    side = tr["side"]
    for i, r in enumerate(reals):
        if i in used or r["card"] not in ids or r["side"] != side:
            continue
        if TOOK_WINDOW[0] <= r["ts"] - E <= TOOK_WINDOW[1]:
            used.add(i)
            return "TOOK", "live %s %s %d @%.2f" % (r["opened"][11:19], SIDEW[r["side"]], r["qty"], r["entry"]), i
    why = []
    order = {"symbol": card["sym"], "side": "buy" if side > 0 else "sell"}
    try:
        g = desk.trend_gate(order, None, card["cid"], now_ts=E, day=X["day"])
    except Exception as e:  # information only
        g = "trend gate read failed (%s)" % e
    if g:
        iso = X["day"].isoformat()
        if iso in desk.CHOP_DAYS or iso in desk.F2_OFF_DAYS:
            # the listing was made during that day (15 Dec ~13:12 / ~13:18 / ~15:08 ET); show Rule One without it
            keep = (desk.CHOP_DAYS, desk.F2_OFF_DAYS)
            desk.CHOP_DAYS, desk.F2_OFF_DAYS = keep[0] - {iso}, keep[1] - {iso}
            try:
                g2 = desk.trend_gate(order, None, card["cid"], now_ts=E, day=X["day"])
            except Exception as e:  # information only
                g2 = "read failed (%s)" % e
            finally:
                desk.CHOP_DAYS, desk.F2_OFF_DAYS = keep
            g += " [without the day's choppy-day / F2-off listing: %s]" % (
                g2.replace("trend gate: ", "") if g2 else "Rule One allows it")
        why.append(g.replace("trend gate: ", "trend gate "))
    if key in MP_KEYS and card["kind"] in ("want", "enter"):
        close = D["B"][tr["e"] - 1]["c"]
        pv = X["pv"]
        if not dix.pivot_ok(side, close, pv):
            why.append("MP pivot side filter (QQQ %.2f vs weekly PP %s, monthly PP %s)" % (
                close, "%.2f" % pv["w"] if pv else "?", "%.2f" % pv["m"] if pv else "?"))
    qqq_net = sum(r["side"] * r["qty"] for r in reals if r["symbol"] == "QQQ" and live_open(r, E))
    if key == "jb1" and qqq_net * side < 0:
        why.append("account holds QQQ %+d the other way" % qqq_net)
    loss = -sum(r["side"] * (r["exit"] - r["entry"]) * r["qty"] for r in reals
                if r["exit"] is not None and r["cts"] is not None and r["cts"] <= E)
    if max(0.0, loss) + RISK > DAY_LIMIT:
        why.append("$750 daily loss limit (live realised -%.2f)" % loss)
    h = KNOWN_HALTS.get(X["day"].isoformat())
    if h and hm_ts(E) >= h:
        why.append("desk HALTED from %s" % h)
    if why:
        return "BLOCKED", "; ".join(why), None
    busy = [r for r in reals if r["card"] in ids and r["ts"] < E + TOOK_WINDOW[0] and live_open(r, E)]
    if busy:
        r = busy[-1]
        return "LIVE BUSY", "live line already in a %s since %s" % (SIDEW[r["side"]].lower(), r["opened"][11:16]), None
    return "NOT SEEN", "no live entry; none of the rules read now blocks it", None


# ---------------------------------------------------------------- the replay

def replay(day, feed, now_ts=None):
    X = fetch(day, feed, now_ts)
    if "error" in X:
        return X
    if dix.is_early_close(day):
        return {"error": "early close day: not replayed (pre-registered)"}
    bars = X["bars"]
    complete = bars[-1]["m"] >= 954
    if now_ts is None and not (bars[-1]["m"] >= 958):
        return {"error": "the %s session is not complete in the data (last bar %s): use now" % (day, hm(bars[-1]["m"]))}
    replay_mode = not complete if now_ts is not None else False
    D = build_day(X, replay_mode)
    reals = real_trades(day)
    used = set()
    lines_out = []
    allsh = []
    for line in LINES:
        key, name, ids, card = line
        B = D["TQ"] if card["sym"] == "TQQQ" else D["B"]
        res = {"key": key, "name": name, "card": ids[0], "symbol": card["sym"], "trades": [], "open": None,
               "note": ""}
        if B is None:
            res["note"] = "no TQQQ bars"
        elif key == "lag1":
            res["note"] = D["lag_note"]
        log = []
        if B is not None:
            sim([card], no_gate, [D], MODE, log)
        for x in sorted(log, key=lambda x: x["e"]):
            e, j = x["e"], x["j"]
            gross = x["pnl"] + 2 * COST * x["q"]
            tr = {"time": hm(bars[e]["m"]), "E": bars[e]["t"], "e": e, "side": x["side"], "qty": x["q"],
                  "entry": round(x["P"], 4), "stop": round(x["S0"], 2), "exit_time": hm(bars[j]["m"]),
                  "exit": round(x["x"], 4), "why": x["why"], "usd": round(gross, 2), "usd_after_costs": round(x["pnl"], 2)}
            tr["exit_ts"] = bars[j]["t"] + (0 if x["why"] in ("signal", "flat") else 60)
            if x["why"] == "open (marked)":
                res["open"] = tr
            tr["tag"], tr["tag_why"], ri = tag_trade(line, tr, D, X, reals, used, None)
            if ri is not None:
                tr["real_index"] = ri
            res["trades"].append(tr)
            allsh.append((tr, name))
        lines_out.append(res)
    # real per line, with open real positions marked at the last close
    last = {"QQQ": bars[-1]["c"], "TQQQ": (D["TQ"][-1] or {}).get("c") if D["TQ"] else None}
    for res in lines_out:
        ids = next(l[2] for l in LINES if l[0] == res["key"])
        rr = []
        for i, r in enumerate(reals):
            if r["card"] not in ids:
                continue
            px, marked = r["exit"], False
            if px is None and last.get(r["symbol"]) is not None:
                px, marked = last[r["symbol"]], True
            usd = None if px is None else round(r["side"] * (px - r["entry"]) * r["qty"], 2)
            busy = next((t for t in res["trades"] if t["E"] <= r["ts"] < t["exit_ts"]), None)
            rr.append({"time": r["opened"][11:19], "side": r["side"], "qty": r["qty"], "entry": round(r["entry"], 4),
                       "exit": px, "why": "open (marked)" if marked else r["why"], "usd": usd, "sim": r["sim"],
                       "src": r["src"], "matched": i in used,
                       "shadow_then": ("shadow line was in its %s %s trade" % (busy["time"], SIDEW[busy["side"]].lower()))
                       if busy else "no shadow entry within the window"})
        res["real"] = rr
        res["shadow_usd"] = round(sum(t["usd"] for t in res["trades"]), 2)
        res["shadow_usd_after_costs"] = round(sum(t["usd_after_costs"] for t in res["trades"]), 2)
        res["real_usd"] = round(sum(r["usd"] for r in rr if r["usd"] is not None), 2)
    # the $750 limit, desk-wide over the shadow lines: the first entry it would have refused
    hit = None
    for tr, name in sorted(allsh, key=lambda z: z[0]["E"]):
        realised = sum(t["usd"] for t, _ in allsh if t["why"] != "open (marked)" and t["exit_ts"] <= tr["E"])
        if max(0.0, -realised) + RISK > DAY_LIMIT:
            hit = {"time": tr["time"], "line": name, "realised": round(realised, 2)}
            break
    unmatched = [r for i, r in enumerate(reals) if i not in used and not any(r["card"] in l[2] for l in LINES)]
    return {"date": day.isoformat(), "label": LABEL, "card": CARD, "feed": X["feed"], "hist_feed": X["hist_feed"],
            "notes": X["notes"], "bars": len(X["raw"]), "filled": len(bars) - len(X["raw"]),
            "first_bar": hm(bars[0]["m"]), "last_bar": hm(bars[-1]["m"]), "n_tq": X["n_tq"],
            "history_sessions": X["n_hist"], "prev_close": X["pc"], "complete": complete,
            "orb": {k: (round(v, 2) if isinstance(v, float) else v) for k, v in (D.get("orb") or {}).items()},
            "pivots": {k: round(v, 2) for k, v in X["pv"].items()} if X["pv"] else None,
            "lines": lines_out, "limit_hit": hit, "jb1_log_entries": jb1_log_entries(day),
            "other_real": [{"card": r["card"], "time": r["opened"][11:19]} for r in unmatched],
            "written": core.now_ny().isoformat(timespec="seconds")}


# ---------------------------------------------------------------- printing

def print_result(r, mode):
    print("FREE SHADOW DESK %s %s (%s). Card %s." % (mode.upper(), r["date"], LABEL, CARD))
    print("No orders, no account calls. Blocks OFF: Rule One (DAY/OPEN/F1/F2/F4), G4, choppy-day block, MP pivot "
          "filter, account-other-way, $750 limit, loser limit, Watcher.")
    print("Kept: $100 risk at each card's stop, keeper (+$200 lock +$100, trail 0.5%%, take +$%d per line), each " % TAKE +
          "card's exits, flat 15:54. Fills: next bar open (Card 46: at the band).")
    print("Data: QQQ 1-min %s %d bars %s..%s (%d minutes filled flat), TQQQ %d bars; history %d SIP sessions; prev "
          "close %.2f.%s" % (r["feed"].upper(), r["bars"], r["first_bar"], r["last_bar"], r["filled"], r["n_tq"],
                             r["history_sessions"], r["prev_close"],
                             (" Notes: " + "; ".join(r["notes"])) if r["notes"] else ""))
    orb = r.get("orb") or {}
    print("Card 46: %s. MP pivots (weekly / monthly PP): %s." % (
        ("armed (%s), bands %.2f / %.2f, %d shares" % (", ".join(orb.get("why") or []), orb["dn"], orb["up"], orb["qty"]))
        if orb else "not armed", ("%.2f / %.2f" % (r["pivots"]["w"], r["pivots"]["m"])) if r["pivots"] else "n/a"))
    print("$ are before costs (shadow fills at bar prices; real = the live paper fills).")
    for res in r["lines"]:
        print("")
        print("== %s (%s, %s)%s" % (res["name"], res["card"], res["symbol"], ("  [" + res["note"] + "]") if res["note"] else ""))
        if not res["trades"]:
            print("   shadow: no trade")
        for t in res["trades"]:
            print("   %s %-5s %4d @%.2f stop %.2f -> %s %.2f %-13s $%+8.2f | %s: %s" % (
                t["time"], SIDEW[t["side"]], t["qty"], t["entry"], t["stop"], t["exit_time"], t["exit"], t["why"],
                t["usd"], t["tag"], t["tag_why"]))
        if mode == "now":
            o = res["open"]
            print("   open now: %s" % (("%s %d since %s @%.2f, marked %.2f $%+.2f" % (
                SIDEW[o["side"]], o["qty"], o["time"], o["entry"], o["exit"], o["usd"])) if o else "flat"))
        for x in res["real"]:
            if not x["matched"]:
                print("   REAL ONLY: %s %-5s %d @%.2f -> %s $%s%s (%s)" % (
                    x["time"], SIDEW[x["side"]], x["qty"], x["entry"], ("%.2f %s" % (x["exit"], x["why"] or ""))
                    if x["exit"] else "open", "%+.2f" % x["usd"] if x["usd"] is not None else "?",
                    " [simulated fill]" if x["sim"] else "", x["shadow_then"]))
        print("   shadow %d trade(s) $%+.2f | real %d trade(s) $%+.2f" % (
            len(res["trades"]), res["shadow_usd"], len(res["real"]), res["real_usd"]))
    print("")
    print("COMPARISON %s (%s): SHADOW = no rules, REAL = live paper with the rules" % (r["date"], LABEL))
    print("%-16s %5s %10s %5s %10s %10s %5s %5s %5s %5s" % ("line", "sh n", "SHADOW $", "re n", "REAL $",
                                                           "SH - RE", "took", "blk", "busy", "nsee"))
    tot = [0, 0.0, 0, 0.0, 0, 0, 0, 0]
    for res in r["lines"]:
        c = {k: sum(1 for t in res["trades"] if t["tag"] == k) for k in ("TOOK", "BLOCKED", "LIVE BUSY", "NOT SEEN")}
        row = [len(res["trades"]), res["shadow_usd"], len(res["real"]), res["real_usd"], c["TOOK"], c["BLOCKED"],
               c["LIVE BUSY"], c["NOT SEEN"]]
        print("%-16s %5d %+10.2f %5d %+10.2f %+10.2f %5d %5d %5d %5d" % (
            res["name"], row[0], row[1], row[2], row[3], row[1] - row[3], row[4], row[5], row[6], row[7]))
        tot = [a + b for a, b in zip(tot, row)]
    print("%-16s %5d %+10.2f %5d %+10.2f %+10.2f %5d %5d %5d %5d" % (
        "TOTAL", tot[0], tot[1], tot[2], tot[3], tot[1] - tot[3], tot[4], tot[5], tot[6], tot[7]))
    h = r["limit_hit"]
    print("$750 day limit (switched off here): %s" % (
        "would first have refused a shadow entry at %s (%s), shadow realised then $%+.2f" % (h["time"], h["line"],
                                                                                         h["realised"])
        if h else "never reached by the shadow lines"))
    if r["other_real"]:
        print("Live trades of lines not in this shadow: %s" % ", ".join("%s %s" % (x["card"], x["time"])
                                                                       for x in r["other_real"]))
    print("JB-1 entries in jb1.jsonl: %d (cross-check of the keeper log)." % r["jb1_log_entries"])
    if r["date"] < START:
        print("Note: %s is before the start date %s (a check day, not counted in status)." % (r["date"], START))


def save(r):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    keep = []
    if os.path.exists(OUT):
        with open(OUT) as f:
            for line in f:
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                if j.get("date") != r["date"]:
                    keep.append(j)
    for res in r["lines"]:
        keep.append({"date": r["date"], "line": res["key"], "name": res["name"], "card": res["card"],
                     "symbol": res["symbol"], "label": LABEL, "feed": r["feed"], "note": res["note"],
                     "shadow": {"trades": len(res["trades"]), "usd": res["shadow_usd"],
                                "usd_after_costs": res["shadow_usd_after_costs"],
                                "tags": {k: sum(1 for t in res["trades"] if t["tag"] == k)
                                         for k in ("TOOK", "BLOCKED", "LIVE BUSY", "NOT SEEN")}},
                     "real": {"trades": len(res["real"]), "usd": res["real_usd"]},
                     "trades": [{k: v for k, v in t.items() if k not in ("E", "e", "exit_ts")} for t in res["trades"]],
                     "real_trades": res["real"], "limit_hit": r["limit_hit"], "written": r["written"],
                     "shadow_card": CARD, "take": TAKE})
    keep.sort(key=lambda j: (j.get("date", ""), [l[0] for l in LINES].index(j["line"]) if j.get("line") in
                             [l[0] for l in LINES] else 99))
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        for j in keep:
            f.write(json.dumps(j) + "\n")
    os.replace(tmp, OUT)


def status():
    rows = []
    if os.path.exists(OUT):
        with open(OUT) as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    print("FREE SHADOW DESK running totals (%s). Card %s. SHADOW = no rules, REAL = live paper with the rules; $ before"
          " costs." % (LABEL, CARD))
    pre = sorted({r["date"] for r in rows if r.get("date", "") < START})
    cur = [r for r in rows if r.get("date", "") >= START]
    if pre:
        print("Check days before the start %s (not counted): %s" % (START, ", ".join(pre)))
    dates = sorted({r["date"] for r in cur})
    print("Days counted: %d%s" % (len(dates), (" (%s .. %s)" % (dates[0], dates[-1])) if dates else ""))
    print("%-16s %5s %5s %11s %5s %11s %11s" % ("line", "days", "sh n", "SHADOW $", "re n", "REAL $", "SH - RE"))
    tot = [0, 0.0, 0, 0.0]
    for key, name, _, _ in LINES:
        xs = [r for r in cur if r.get("line") == key]
        a = [sum(r["shadow"]["trades"] for r in xs), sum(r["shadow"]["usd"] for r in xs),
             sum(r["real"]["trades"] for r in xs), sum(r["real"]["usd"] for r in xs)]
        print("%-16s %5d %5d %+11.2f %5d %+11.2f %+11.2f" % (name, len(xs), a[0], a[1], a[2], a[3], a[1] - a[3]))
        tot = [p + q for p, q in zip(tot, a)]
    print("%-16s %5s %5d %+11.2f %5d %+11.2f %+11.2f" % ("TOTAL", "", tot[0], tot[1], tot[2], tot[3], tot[1] - tot[3]))
    for d in dates:
        h = next((r.get("limit_hit") for r in cur if r["date"] == d), None)
        if h:
            print("  %s: the $750 limit would have refused a shadow entry at %s (%s)" % (d, h["time"], h["line"]))
    print("Information for Jose and Major, not a verdict: a few days say nothing about the rules on their own.")


def main():
    ap = argparse.ArgumentParser(description="Free shadow desk: live card signals with every block off (%s)" % LABEL)
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("now", help="replay today up to the last closed minute")
    n.add_argument("--feed", choices=["iex", "sip"], default="iex")
    e = sub.add_parser("eod", help="the full day; saves one row per line")
    e.add_argument("--date")
    e.add_argument("--feed", choices=["iex", "sip"], default="iex")
    e.add_argument("--no-save", action="store_true")
    sub.add_parser("status")
    a = ap.parse_args()
    if a.cmd == "status":
        status()
        return 0
    if a.cmd == "now":
        day = core.now_ny().date()
        now_ts = int(time.time())
        r = replay(day, a.feed, now_ts - now_ts % 60)
    else:
        day = core.parse_date(a.date) if a.date else core.now_ny().date()
        r = replay(day, a.feed)
    if "error" in r:
        print("FREE SHADOW DESK %s (%s): %s" % (day, LABEL, r["error"]))
        return 1
    print_result(r, a.cmd)
    if a.cmd == "eod" and not a.no_save:
        save(r)
        print("Saved %d rows to trader/desk/free_shadow.jsonl (rows for %s replaced)." % (len(r["lines"]), r["date"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
