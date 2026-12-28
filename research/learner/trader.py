#!/usr/bin/env python3
"""W4 LEARNER TRADER (learner-v1, paper account PA31UCWGG): trades W4's own cards, sized by what W4 has learned.

Window 2's proven runner (research/free_shadow_live.py) is imported for every order, stop, exit and flatten. This file
only replaces WHERE signals come from (the cards' own signal(), the same function the lab tested) and HOW BIG a trade
is. Dry run by default; `run --live` sends paper orders.

WHAT MAY TRADE: the cards listed in research/learner/live.json ({"cards": ["w4-x.py", ...]}), each only if its file is
committed unchanged and the lab ledger shows: older years PASS, sealed years PASS, blind rebuild PASS.

SIZE (the learning part): for each card x market read (chop-reader-v1), belief = the average R after costs. It starts
  at the older-years backtest of that cell (the card's overall mean if the cell has under 30 trades), weighing 30
  trades, and moves with W4's own closed live trades up to YESTERDAY. At a signal one value is drawn from the belief:
  above +0.10 R risk $100, from -0.10 to +0.10 R $50, below -0.10 R $25. A card's first 20 live trades are always $25.
  The draw is seeded by date, card and minute, so anyone can recompute it. Every decision goes to decisions.jsonl.
LIMITS: $300 day loss (realised, plus the open risk and the new trade's risk) then no new entries; at most 3 open
  trades the same way; no entry after 15:30; flat 15:54; early-close days not traded; the take banks at 1R (Major).

$100 COPIES (amendment 2): a card file also listed under "copies_100" in live.json gets a second line, "<ID>-100": same
  signal, stop and exits, always $100 risk. The copies have their own count of 3 open the same way. The first lines keep
  their own limits above, unchanged. With copies on, the whole window stops new entries at a $750 day loss (realised,
  plus all open risk and the new trade's risk). The size learner reads each line's own trades only.

PRACTICE LINES (28 Dec 2026): files under "practice" in live.json, only while "practice_on" is true (Jose's own yes typed in window 4). One QQQ share a
  trade, as line "<ID>-p1": the card's own entry, stop, 1R bank and exit. These cards did NOT pass, so they are scored apart and never feed the size learner.
  Their money counts in the day limit. A practice trade is refused when 3 trades of any kind are open its way; it never takes a real card's place.

EYE GATE (28 Dec 2026, Jose: "No window can trade blind"): with "eye_gate" true in live.json every new entry waits for a look at the live chart. The signal is
  printed as ASK; only a TAKE written with gate.py within two minutes sends the order (signal, size, stop, exit and limits unchanged). SKIP or no look: no order,
  followed on paper. For entries at a set time the look can be written up to 15 minutes before. Exits never wait.

SAFETY (audit of 26 Dec 2026, tested against a fake broker): every order carries a fixed id, so a lost reply is looked up
  and never sent twice; a cancel counts only when Alpaca confirms it; the 15:54 exit repeats until Alpaca itself shows
  zero shares and no open order; an entry that Alpaca holds and this ledger lacks is picked up again; a stop kept only
  here goes back to Alpaca once no line is open the other way; no decision is made on a missing bar or stale history.

Usage (window 4 only; keys come from the environment's network secrets, never typed):
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder ALPACA_KEYS_VIA_PROXY=1 LEARNER_ACCOUNT_NUMBER=PA31UCWGG \\
      python3 research/learner/trader.py check | run [--live | --replay DATE] | status [--dry | --replay DATE]
"""
import datetime as dt
import json
import math
import os
import random
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import gate  # noqa: E402
import lab  # noqa: E402
import free_shadow_live as fsl  # noqa: E402

LABEL = "W4 Learner v1: own cards, learned size; paper"
OTHER_ACCOUNTS = ("PA3Z6NPEH", "PA3U28DVH", "PA3I64VLC", "PA3WILC1Z", "PA38KEE0K")
PRIOR_N, PROBATION, DAY_LOSS, MAX_SAME_WAY = 30, 20, 300.0, 3
COPY_RISK, WINDOW_LOSS, COPY_END = 100.0, 750.0, "-100"         # the $100 copies (learner-v1.md, amendment 2)
PRACTICE_END = "-p1"                                            # one-share practice lines of cards that did not pass
LIVE = os.path.join(HERE, "live.json")
EYE_FREE = ("w4-jose", "w4-picture")                             # these two are written after a look anyway

fsl.BASE = os.path.join(fsl.ROOT, "trader", "desk", "learner_acct")
fsl.CARD, fsl.LABEL = "research/cards/learner-v1.md", LABEL
fsl.fs.LINES[:] = []                                            # none of the other windows' cards run here
fsl.signals = lambda Y, replay=True: (None, {})
_check_orig = fsl.account_check
core, fs = fsl.core, fsl.fs
_raw = fsl.http                                                 # the self-tests put a fake broker here
_lost = [False]                                                 # True: the last order's outcome is still unknown


# ------------------------------------------------------------------------------------------------- broker and bars
def _once(method, url, body=None):
    try:
        return _raw(method, url, body)
    except Exception as e:                                      # a cut-off reply or bad JSON must not stop the runner
        return 0, "network error: %r" % e


def _bad(st):
    return st == 0 or st == 429 or st >= 500


def _again(method, url):
    for i in range(4):
        st, o = _once(method, url)
        if not _bad(st):
            break
        if i < 3:
            fsl.time.sleep(1 + i)
    return st, o


def http(method, url, body=None):
    """GET, DELETE and PATCH are repeated. An order whose reply is lost is looked up by its id before it is sent again."""
    if method == "PATCH":
        return _once(method, url, body)
    if method != "POST":
        return _again(method, url)
    body = dict(body)
    body.setdefault("client_order_id", "w4-" + uuid.uuid4().hex)
    for i in range(3):
        st, o = _once("POST", url, body)
        dup = st == 422 and "client_order_id" in str(o)
        _lost[0] = _bad(st) or dup
        if not _lost[0]:
            return st, o
        s2, o2 = _again("GET", fsl.PAPER + "/orders:by_client_order_id?client_order_id=" + body["client_order_id"])
        if s2 == 200 and isinstance(o2, dict) and o2.get("id"):
            _lost[0] = False
            s3, o3 = _again("GET", fsl.PAPER + "/orders/" + o2["id"] + "?nested=true")
            return (s3, o3) if s3 == 200 else (200, o2)
    return st, o


def fetch(day, feed, now_ts=None):
    """Today's QQQ minutes only (no W4 card reads anything else), retried inside the minute."""
    t0 = fsl.time.time()
    while True:
        try:
            rows = fs.data.alpaca_bars(["QQQ"], day, day, 60, feed).get("QQQ") or []
            break
        except Exception as e:
            if feed == "sip":
                feed = "iex"
            elif fsl.time.time() - t0 > 40:
                raise core.DeskError("bars: %r" % e)
            else:
                fsl.time.sleep(2)
    raw = fs.with_m([b for b in rows if now_ts is None or b["t"] + 60 <= now_ts], day)
    if not raw:
        return {"error": "no QQQ regular-session bars on %s yet" % day}
    return {"day": day, "feed": feed, "raw": raw, "bars": fs.b107.fill_minutes([dict(b) for b in raw]), "TQ": None,
            "n_tq": 0}


_prices = fsl.latest_prices


def latest_prices():
    px = _prices()
    if not px.get("QQQ"):
        print("W4 %s ERROR | no QQQ price from Alpaca after 4 tries" % fsl.now().strftime("%H:%M:%S"), flush=True)
    return px


fsl.http, fs.fetch, fsl.latest_prices = http, fetch, latest_prices


def account_check():
    want = (os.environ.get("LEARNER_ACCOUNT_NUMBER") or "").strip()
    if want != "PA31UCWGG":
        return False, None, "LEARNER_ACCOUNT_NUMBER must be PA31UCWGG"
    os.environ["SHADOW_ACCOUNT_NUMBER"] = want
    ok, seen, why = _check_orig()
    if seen in OTHER_ACCOUNTS:
        return False, seen, "account %s belongs to another window: nothing is sent" % seen
    return ok, seen, (why.replace("shadow account", "Learner account") if ok else why)


fsl.account_check = account_check


# ------------------------------------------------------------------------------------------------- the learner
def live_history(before):
    """W4's closed live trades on days before `before`: [{card, read, r, date}], fees and all fills real."""
    out, Ls, seen = [], [], set()
    for name in ("ledger_history.jsonl", "ledger.json"):
        p = os.path.join(fsl.BASE, name)
        if os.path.exists(p):
            Ls += [json.loads(l) for l in open(p) if l.strip()] if name.endswith("l") else [json.load(open(p))]
    for L in Ls:
        if L.get("mode") != "live" or L["date"] >= before.isoformat():
            continue
        done = {}
        for t in L["trades"]:                              # a part exit ("...p") belongs to its trade
            if t["status"] == "closed" and t.get("risk_usd"):
                me = (L["date"], t["id"], t.get("opened"), t.get("closed"))
                if me in seen:                             # the last day can sit in both files: count it once
                    continue
                seen.add(me)
                d = done.setdefault(t["id"].rstrip("p"), {"card": t["line"], "read": t["read"], "date": L["date"],
                                                          "usd": 0.0, "risk": t["risk_usd"]})
                sold = t["qty"] * (t["exit"] if t["side"] > 0 else t["entry"])
                d["usd"] += t["usd"] - lab.FEE * sold
        out += [dict(d, r=d["usd"] / d["risk"]) for d in done.values()]
    return out


def belief(prior, hist, card, read):
    """Normal belief about the mean R of one cell: backtest worth PRIOR_N trades, then live trades."""
    c = prior.get(read) or {"n": 0}
    base = c if c["n"] >= PRIOR_N else prior["ALL"]
    rs = [h["r"] for h in hist if h["card"] == card and h["read"] == read]
    n = PRIOR_N + len(rs)
    return {"mean": (PRIOR_N * base["mean"] + sum(rs)) / n, "se": max(base["sd"], 0.1) / math.sqrt(n), "live": len(rs),
            "from": "cell" if base is c else "all reads"}


def size(prior, hist, card, read, day, k):
    b = belief(prior, hist, card, read)
    draw = random.Random("%s|%s|%d" % (day, card, k)).gauss(b["mean"], b["se"])
    risk = 100.0 if draw > 0.10 else 50.0 if draw >= -0.10 else 25.0
    n = sum(h["card"] == card for h in hist)
    b.update(draw=round(draw, 4), learned=risk, card_live=n)
    if n < PROBATION:
        risk = 25.0
    b.update(risk=risk, mean=round(b["mean"], 4), se=round(b["se"], 4))
    return b


# ------------------------------------------------------------------------------------------------- cards and bars
def live_cards(strict=True):
    out = []
    live = json.load(open(LIVE)) if os.path.exists(LIVE) else {}
    names, copies = live.get("cards", []), {os.path.basename(f) for f in live.get("copies_100", [])}
    if copies - {os.path.basename(f) for f in names}:
        raise SystemExit("REFUSED: copies_100 names a card that is not in cards")
    lab.verify()
    if names and strict and not lab.committed(LIVE):
        raise SystemExit("REFUSED: research/learner/live.json is not committed")
    for f in names:
        p = os.path.join(HERE, "cards", os.path.basename(f))
        M, s = lab.load_card(p), lab.sha(p)
        if strict and not (lab.committed(p) and lab.may_trade(s)):
            print("W4 NOT TRADED %s: it needs a commit, a sealed PASS and a blind rebuild PASS" % M.ID, flush=True)
            continue
        res = [r["res"] for r in lab.rows() if r["kind"] == "test" and r["sha"] == s]
        M.prior = res[-1]["cells"] if res else {"ALL": {"n": 0, "mean": 0.0, "sd": 1.0}}
        M.dsr = (res[-1].get("dsr") or 0.0) if res else 0.0
        M.fixed, M.shares = None, None
        out.append(M)
        if os.path.basename(f) in copies:                  # the copy comes right after its card, from the same file
            C = lab.load_card(p)
            C.ID, C.prior, C.dsr, C.fixed, C.shares = M.ID + COPY_END, M.prior, M.dsr, COPY_RISK, None
            out.append(C)
    for f in live.get("practice", []) if live.get("practice_on") is True else []:      # last, so real cards always go first
        p = os.path.join(HERE, "cards", os.path.basename(f))
        if strict and not lab.committed(p):
            print("W4 NOT TRADED practice %s: not committed" % f, flush=True)
            continue
        C = lab.load_card(p)
        C.ID, C.prior, C.dsr, C.fixed, C.shares = C.ID + PRACTICE_END, {"ALL": {"n": 0, "mean": 0.0, "sd": 1.0}}, 0.0, None, 1
        out.append(C)
    return out


def is_practice(line):
    return line.endswith(PRACTICE_END)


def fresh(M, day):
    """A practice card that reads another fund's daily closes needs the last session's close; stale prices would silence it without a word."""
    if not M.ID.startswith("w4-no-leaners"):
        return True
    import daily13
    import nyse_cal
    d = day - dt.timedelta(1)
    while not nyse_cal.is_open(d):
        d -= dt.timedelta(1)
    if daily13.last_paid() != d.isoformat():               # once, at the morning start
        try:
            daily13.download(["HYG"])
        except Exception as e:
            print("W4 NOTE | HYG download: %r" % e, flush=True)
    return daily13.last_paid() == d.isoformat()


def is_copy_line(line):
    return line.endswith(COPY_END)


def previous(day):
    """The last 260 full sessions before `day` from the lab's bar files (kept fresh by `lab.py data --from YEAR`)."""
    return [d for y in (day.year - 2, day.year - 1, day.year) for d in lab.load_year(y) if d.date < day][-260:]


def last_full_session(day):
    d = day - dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in core.NYSE_HOLIDAYS or lab.early_close(d) or fs.dix.is_early_close(d):
        d -= dt.timedelta(days=1)
    return d


def as_day(bars, day, prev):
    import numpy as np
    b = [x for x in bars if not x.get("forming") and 570 <= x["m"] < 960]
    if b and b[0]["m"] > 570:                              # no trade in the first minutes: flat bars, as in the lab
        p = b[0]["o"]
        b = [{"m": m, "o": p, "h": p, "l": p, "c": p, "v": 0} for m in range(570, b[0]["m"])] + b
    if not b or [x["m"] for x in b] != list(range(570, 570 + len(b))):
        return None
    D = lab.Day()
    D.date, D.k, D.prev = day, len(b) - 1, prev
    for f in ("o", "h", "l", "c", "v"):
        setattr(D, f, np.array([x[f] for x in b], float))
    return D


_Base = fsl.Runner


def quote_mid():
    """The middle of the live bid and ask; the feed's last trade can be a minute old. None when it does not answer or the quote is wide."""
    try:
        st, x = http("GET", fsl.DATA + "/stocks/QQQ/quotes/latest?feed=iex")
        b, a = float(x["quote"]["bp"]), float(x["quote"]["ap"])
        return round((a + b) / 2, 2) if st == 200 and a > b > 0 and (a - b) / b < .0004 else None
    except Exception:
        return None


class Tick:
    """The clock of the main loop. Its one-second pause also looks for a trade window 4 has just written, so it goes out within seconds, not at the next minute."""
    def __init__(self, base, runner):
        self._base, self._runner = getattr(base, "_base", base), runner

    def __getattr__(self, name):
        return getattr(self._base, name)

    def sleep(self, s):
        if s in (1, 2) and sys._getframe(1).f_code.co_name == "run_clock":       # 2: while it waits for the last minute bar
            self._runner.quick()
        self._base.sleep(s)


class LearnerRunner(_Base):
    def __init__(self, mode, day, feed="iex"):
        _Base.__init__(self, mode, day, feed)
        self.cards = live_cards(strict=mode == "live")
        for M in [M for M in self.cards if is_practice(M.ID) and mode == "live" and not fresh(M, day)]:
            self.cards.remove(M)
            print("W4 NOT TRADED %s: its daily prices do not end on the last session: run `daily13.py download HYG`" % M.ID, flush=True)
        for M in self.cards:
            fsl.LINE_BY_KEY[M.ID] = (M.ID, M.ID, [M.ID], {"sym": "QQQ", "kind": "learner", "name": M.ID})
        self.prev = previous(day)
        self.hist = live_history(day)
        self._tag, self._n, self._looked, self._state = None, 0, False, None
        self._D = None
        if mode == "live":
            fsl.time = Tick(fsl.time, self)
        self.eye = mode == "live" and bool(json.load(open(LIVE)).get("eye_gate")) and (not os.environ.get("LOOKS_DIR") or bool(os.environ.get("EYE_TEST")))
        need = last_full_session(day)
        if not self.prev or (mode == "live" and self.prev[-1].date != need) or (day - self.prev[-1].date).days > 5:
            self.say("ALERT", None, "the lab's bar files do not end on %s: run `lab.py data` and start again; nothing "
                     "trades until then" % need)
            self.cards = []
        self.off = fsl.fs.dix.is_early_close(day)
        if mode == "live" and not self.off and not os.environ.get("LOOKS_DIR") and any(is_practice(M.ID) for M in self.cards):
            import subprocess                                  # helpers that send no order: the set looks' sides, the pattern log
            for f in ("looks_prep.py", "patterns.py"):
                if subprocess.run(["pgrep", "-f", f + " run"], capture_output=True).returncode:
                    subprocess.Popen([sys.executable, os.path.join(HERE, f), "run"], start_new_session=True)
        self.say("CARDS", None, "%s | %d earlier sessions, last %s | %d live trades learned from%s" % (
            ", ".join("%s%s" % (M.ID, "" if M.dsr >= 0.95 else " (UNPROVEN)") for M in self.cards) or "none yet: no card "
            "has passed, so nothing will trade", len(self.prev), self.prev[-1].date if self.prev else "none",
            len(self.hist), " | early close: not traded today" if self.off else ""))

    def say(self, event, line, text):
        tag = {"live": "LIVE", "dry": "DRY-RUN", "replay": "REPLAY"}[self.mode]
        print("W4 %s %s %s%s | %s" % (tag, self.stamp(), event, " | " + line[1] if line else "", text), flush=True)

    def decide(self, row):
        with open(os.path.join(self.dir, "decisions.jsonl"), "a") as f:
            f.write(json.dumps(dict(row, date=self.day.isoformat(), at=self.stamp())) + "\n")

    # ------------------------------------------------ safety
    def pos(self, sym):
        """Shares Alpaca holds, or None when it does not answer."""
        st, p = http("GET", fsl.PAPER + "/positions/" + sym)
        return int(float(p.get("qty") or 0)) if st == 200 and isinstance(p, dict) else 0 if st == 404 else None

    def net(self, sym):
        n = self.pos(sym) if self.mode == "live" else None
        return self.ledger_net(sym) if n is None else n

    def submit(self, order, line, ref):
        if self.mode != "live" or not self._tag:
            return _Base.submit(self, order, line, ref)
        _lost[0] = False
        r = _Base.submit(self, dict(order, client_order_id="%s-%d" % (self._tag, self._n)), line, ref)
        if not _lost[0]:                                   # outcome unknown: the next try keeps the same id
            self._n += 1
        return r

    def close(self, t, why, ref):
        why = why.replace("take +$400 (this line)", "take (1R bank)")
        self._tag, self._n = "x-%s-%s" % (t["id"], self.day), t.get("xn", 0)
        try:
            return _Base.close(self, t, why, ref)
        finally:
            t["xn"], self._tag = self._n, None
            self.save()

    def cancel_leg(self, t, why):
        """A stop leg is gone only when Alpaca says so. Shares it sold on the way are booked."""
        oid, where = t.get("stop_order_id"), t["stop_where"]
        ok = _Base.cancel_leg(self, t, why)
        if not (ok and oid and self.mode == "live"):
            return ok
        for _ in range(20):
            st, o = http("GET", fsl.PAPER + "/orders/" + oid)
            s = o.get("status") if st == 200 and isinstance(o, dict) else None
            if s == "filled":
                self.close_filled(t, float(o["filled_avg_price"]), "stop leg filled at Alpaca", oid)
                return False
            if s in ("canceled", "expired", "rejected"):
                part = int(float(o.get("filled_qty") or 0))
                if part >= t["qty"]:
                    self.close_filled(t, float(o["filled_avg_price"]), "stop leg filled at Alpaca", oid)
                    return False
                if part:
                    done = dict(t, qty=part, id=t["id"] + "p")
                    t["qty"] -= part
                    self.L["trades"].append(done)
                    self.close_filled(done, float(o["filled_avg_price"]), "stop leg filled at Alpaca (part)", oid)
                return True
            fsl.time.sleep(1)
        t["stop_order_id"], t["stop_where"] = oid, where
        self.say("ALERT", fsl.LINE_BY_KEY[t["line"]], "Alpaca has not confirmed the cancel of the stop: trying again")
        return False

    def restop(self):
        """A stop kept only by this program goes back to Alpaca once no line is open the other way."""
        for sym in fsl.SYMS:
            T = self.open_trades(sym)
            todo = [t for t in T if t["stop_where"] == "local" and not t.get("pending_exit")]
            if not todo or len({t["side"] for t in T}) > 1:
                continue
            n = self.pos(sym)
            if n is None or n != self.ledger_net(sym):
                continue
            for t in todo:
                if not self.guard("stop order"):
                    return
                st, o = http("POST", fsl.PAPER + "/orders", {
                    "symbol": sym, "qty": str(t["qty"]), "side": "sell" if t["side"] > 0 else "buy", "type": "stop",
                    "stop_price": "%.2f" % t["stop"], "time_in_force": "day"})
                if st in (200, 201) and isinstance(o, dict) and o.get("id"):
                    t["stop_order_id"], t["stop_where"] = o["id"], "alpaca"
                    self.say("STOP", fsl.LINE_BY_KEY[t["line"]], "stop %.2f is at Alpaca again" % t["stop"])
                else:
                    self.note_once("restop|" + t["id"], "NOTE", fsl.LINE_BY_KEY[t["line"]],
                                   "stop stays with the local keeper: HTTP %s %s" % (st, str(o)[:160]))

    def adopt(self, D):
        """Entries Alpaca filled today that this ledger does not have (lost reply, restart, new container)."""
        st, oo = http("GET", fsl.PAPER + "/orders?status=all&limit=500&nested=true&symbols=QQQ&after=%sT05:00:00Z" % self.day)
        if st != 200 or not isinstance(oo, list):
            return False
        have = {t.get("parent_id") for t in self.L["trades"]}
        for o in sorted(oo, key=lambda x: str(x.get("client_order_id"))):
            for M in self.cards:
                tag = "%s-%s-" % (M.ID, self.day)
                cid = str(o.get("client_order_id") or "")
                if not cid.startswith(tag) or o["id"] in have or o.get("status") != "filled":
                    continue
                k = int(cid[len(tag):].split("-")[0])
                q = int(float(o["filled_qty"])) * (1 if o["side"] == "buy" else -1)
                n = self.pos("QQQ")
                stopped = any(x.get("status") == "filled" for x in (o.get("legs") or []))
                s = M.signal(lab.cut(D, k, self.prev)) if k <= D.k else None
                if n is None or not s or not (stopped or n - self.ledger_net("QQQ") == q):
                    self.note_once("orphan|" + cid, "ALERT", None, "order %s (%+d QQQ) is not in the ledger and was not "
                                   "picked up: account %s, ledger %+d" % (cid, q, n, self.ledger_net("QQQ")))
                    continue
                self.say("PICK-UP", None, "%s: Alpaca filled this entry, the ledger did not have it" % cid)
                if "%s|%d" % (M.ID, k) not in self.L["acted"]:
                    self.L["acted"].append("%s|%d" % (M.ID, k))
                self.take_signal(M, s, lab.cut(D, k, self.prev), float(o["filled_avg_price"]), 571 + k)
                have.add(o["id"])
        return True

    def flatten(self, px):
        """15:54: repeat until Alpaca shows zero shares and no open order. Nothing is sent after 15:59:45."""
        if self.mode != "live":
            return _Base.flatten(self, px)
        end = dt.datetime.combine(self.day, dt.time(15, 59, 45), fsl.NY).timestamp()
        while True:
            late = fsl.time.time() >= end
            try:
                for t in [] if late else list(self.open_trades()):
                    T, n = self.open_trades(t["symbol"]), self.pos(t["symbol"])
                    if not t.get("stop_order_id") and len({x["side"] for x in T}) == 1 and n is not None and \
                            n * t["side"] < t["qty"] and not t.get("pending_exit"):
                        self.note_once("gone|" + t["id"], "ALERT", fsl.LINE_BY_KEY[t["line"]], "the ledger has %d shares "
                                       "open, Alpaca holds %+d: no exit sent, check by hand" % (t["qty"], n))
                        continue
                    self.close(t, "flat 15:54", px.get(t["symbol"]))
                st, oo = http("GET", fsl.PAPER + "/orders?status=open&symbols=QQQ,TQQQ&nested=false")
                known = st == 200 and isinstance(oo, list)
                for o in oo if known and not late else []:
                    if self.guard("cancel of open order"):
                        http("DELETE", fsl.PAPER + "/orders/" + o["id"])
                held = {s: self.pos(s) for s in fsl.SYMS}
                if known and not oo and not any(held.values()) and None not in held.values() and (
                        late or not any(t.get("pending_exit") or t.get("stop_order_id") for t in self.open_trades())):
                    self.say("FLAT", None, "15:54: Alpaca shows 0 QQQ, 0 TQQQ and no open order. Day $%+.2f on %d "
                             "trades" % (self.realised(), sum(t["status"] == "closed" for t in self.L["trades"])))
                    return self.save()
                if known and not oo and not self.open_trades() and not late:
                    for s, n in held.items():
                        if n:
                            self.say("FLAT", None, "%s %+d still at Alpaca after the line exits: closing it" % (s, n))
                            self.send_delta(s, -n, None, None, "residual at 15:54")
            except Exception as e:
                held = "unknown"
                self.say("ERROR", None, "flatten: %r" % e)
            if late:
                self.say("ALERT", None, "NOT FLAT at 15:59:45. Alpaca holds %s. CLOSE IT BY HAND NOW" % (held,))
                return self.save()
            self.say("NOTE", None, "not flat at Alpaca yet: trying again")
            fsl.time.sleep(3)

    def on_minute(self, Y, px):
        ref, m_now = px.get("QQQ"), Y["bars"][-1]["m"]
        just = set()
        for t in list(self.open_trades()):
            if t.get("hold") and m_now >= t["in_m"] + t["hold"]:
                self.close(t, "time: held %d minutes" % t["hold"], ref)
                just.add(t["line"])
        D = None if self.off or ref is None else as_day(Y["bars"], self.day, self.prev)
        self._D = D
        if D is None:
            if not self.off:
                self.note_once("gap|%d" % m_now, "NOTE", None, "no price or a hole in the bars: no signals this minute")
            return self.save()
        if self.mode == "live":
            if not self._looked or self.net("QQQ") != self.ledger_net("QQQ"):
                self._looked = self.adopt(D) or self._looked
            self.restop()
            if self.net("QQQ") != self.ledger_net("QQQ"):
                self.say("ALERT", None, "Alpaca holds %+d QQQ, the ledger %+d" % (self.net("QQQ"), self.ledger_net("QQQ")))
        if self.mode != "replay" and Y["raw"][-1]["t"] < Y["bars"][-1]["t"] - 60:
            self.say("NOTE", None, "the last bar has not arrived: no signals this minute")
            return self.save()
        for M in self.cards:                                  # the market reader names the state, also when nothing trades
            if hasattr(M, "state") and D.k in M.MINUTES:
                try:
                    st = M.state(lab.cut(D, D.k, self.prev))
                    if st != self._state:
                        self.say("MARKET", None, "%s -> %s | QQQ %.2f" % (self._state or "start", st, D.c[-1]))
                    self._state = st
                except Exception as e:
                    self.say("CARD-ERROR", fsl.LINE_BY_KEY[M.ID], "state: %s: %s" % (type(e).__name__, e))
        if self.eye:
            self.answers(D, ref, m_now)
        for M in self.cards:
            key = "%s|%d" % (M.ID, D.k)
            if any(q["line"] == M.ID and q["do"] is None for q in self.L.get("asks", [])):
                continue
            if D.k not in M.MINUTES or D.k >= lab.K_LAST_ENTRY or key in self.L["acted"] or M.ID in just or any(
                    t["line"] == M.ID for t in self.open_trades()):
                continue
            self.L["acted"].append(key)
            try:
                s = M.signal(lab.cut(D, D.k, self.prev))
            except Exception as e:                        # one broken card must not stop the keeper
                self.say("CARD-ERROR", fsl.LINE_BY_KEY[M.ID], "%s: %s" % (type(e).__name__, e))
                continue
            if s:
                if self.gated(M):
                    self.ask(M, s, D, ref, m_now)
                else:
                    self.take_signal(M, s, D, ref, m_now)
        self.save()

    def quick(self):
        """Trades written after a look (jose_call.py): taken at once, with every limit of take_signal. Refused when older than 90 seconds, when price ran a quarter of the risk
        away, or when less than half of the planned distance to the stop is left."""
        D = self._D
        if self.off or D is None:
            return
        try:
            for M in self.cards:
                for key, x in (M.written(self.day) if hasattr(M, "written") else []):
                    if key in self.L["acted"] or x["t"] > fsl.time.time() + 5:
                        continue
                    self.L["acted"].append(key)                          # first, so nothing can go out twice
                    self.save()
                    line, now = fsl.LINE_BY_KEY[M.ID], fsl.now()
                    m_now, s = now.hour * 60 + now.minute, x["side"]
                    ref = quote_mid() or fsl.latest_prices().get("QQQ")
                    plan = s * (x["px"] - x["stop"])
                    no = ("no price" if not ref else "written more than 90 seconds ago" if fsl.time.time() - x["t"] > 90 else
                          "no fresh minute bars" if not 0 <= m_now - 571 - D.k <= 3 else "after 15:30" if m_now >= 930 else
                          "this line still has a trade" if any(t["line"] == M.ID for t in self.open_trades()) else
                          "price ran away: %.2f, decided at %.2f" % (ref, x["px"]) if s * (ref - x["px"]) > .25 * plan else
                          "too close to the stop now: %.2f" % ref if s * (ref - x["stop"]) < .5 * plan else None)
                    if no:
                        self.say("SKIP", line, no)
                    else:
                        self.take_signal(M, {"side": s, "stop": x["stop"], "take": x["take"], "hold": None, "state": x["why"][:60]}, D, ref, m_now)
                    self.save()
        except Exception as e:
            self.say("ERROR", None, "written trade: %r" % e)

    # ------------------------------------------------ the eye gate (Jose, 28 Dec 2026: "No window can trade blind")
    def gated(self, M):
        return self.eye and not M.ID.startswith(EYE_FREE)

    def ask(self, M, s, D, ref, m_now):
        """A signal waits for a look at the live chart. A look written in the minutes before (gate.py pre) answers at once."""
        s = {a: (b if b is None or isinstance(b, (str, bool)) else float(b)) for a, b in s.items()}
        s["side"], s["hold"] = int(s["side"]), None if s.get("hold") is None else int(s["hold"])
        q = {"id": "%s|%d" % (M.ID, D.k), "line": M.ID, "k": D.k, "s": s, "ref": ref, "at": self.stamp(), "do": None}
        self.L.setdefault("asks", []).append(q)
        self.say("ASK", fsl.LINE_BY_KEY[M.ID], "%s at %.2f, stop %.2f, target %s, %s | id %s" % ("BUY" if s["side"] > 0 else "SELL", ref, s["stop"],
                 "1R" if s.get("take") is None else "%.2f" % s["take"], s.get("state") or "set time", q["id"]))
        self.answers(D, ref, m_now, first=q["id"])

    def answers(self, D, ref, m_now, first=None):
        """TAKE sends the order, SKIP or no look within two minutes does not. Skips are followed on paper by gate.py score."""
        wait = [q for q in self.L.get("asks", []) if q["do"] is None and first in (None, q["id"])]
        if not wait:
            return
        A = gate.read(self.day)
        for q in wait:
            a = next((x for x in A if x.get("id") == q["id"]), None) or next((x for x in reversed(A) if x.get("pre") == q["line"] and x["k"] <= q["k"] <= x["k"] + 15), None)
            if a is None and (first or D.k < q["k"] + 2):
                continue
            M = next((M for M in self.cards if M.ID == q["line"]), None)
            q["do"] = "NO LOOK" if a is None or M is None else a["do"] if "id" in a else "TAKE" if q["s"]["side"] in a["sides"] else "SKIP"
            q["why"] = a["why"] if a else "nobody looked in time"
            self.say("EYE", fsl.LINE_BY_KEY[q["line"]], "%s | %s" % (q["do"], q["why"]))
            if q["do"] == "TAKE" and D.k <= q["k"] + 3 and D.k < lab.K_LAST_ENTRY and not any(t["line"] == q["line"] for t in self.open_trades()):
                self.take_signal(M, q["s"], D, ref, m_now)

    def take_signal(self, M, s, D, ref, m_now):
        line, side, stop = fsl.LINE_BY_KEY[M.ID], int(s["side"]), round(float(s["stop"]), 2)
        rd = lab.read(D, D.k)
        z = size(M.prior, self.hist, M.ID, rd, self.day.isoformat(), D.k)
        if getattr(M, "fixed", None):
            z["risk"] = M.fixed
        dist = side * (ref - stop)
        qty = int(min(math.floor(z["risk"] / dist + 1e-9), lab.MAX_NOTIONAL // ref)) if dist >= 0.02 else 0
        if getattr(M, "shares", None) and dist >= 0.02:
            qty, z["risk"] = M.shares, round(M.shares * dist, 2)
        copy, everything = is_copy_line(M.ID), self.open_trades()
        opened = [t for t in everything if is_copy_line(t["line"]) == copy]
        at_risk, all_risk = (sum(t.get("risk_usd", 100.0) for t in x) for x in (opened, everything))
        done = sum(t.get("usd") or 0.0 for t in self.L["trades"] if t["status"] == "closed" and is_copy_line(t["line"]) == copy)
        no = ("price already past the stop" if dist < 0.02 else
              "under one share at this stop" if qty < 1 else
              "3 trades already open this way" if sum(t["side"] == side for t in (everything if is_practice(M.ID) else [
                  t for t in opened if not is_practice(t["line"])])) >= MAX_SAME_WAY else
              "day limit: realised $%+.0f, open risk $%.0f" % (done, at_risk)
              if not copy and -done + at_risk + z["risk"] > DAY_LOSS else
              "window day limit $%.0f: realised $%+.0f, open risk $%.0f" % (WINDOW_LOSS, self.realised(), all_risk)
              if -self.realised() + all_risk + z["risk"] > WINDOW_LOSS else
              self.sanity("QQQ", side, qty, ref, stop, float(D.c[-1])))
        self.decide(dict(z, state=s.get("state"), card=M.ID, k=D.k, read=rd, side=side, ref=ref, stop=stop, qty=qty, refused=no))
        if no:
            return self.say("SKIP", line, no)
        self.save()                                        # `acted` is on disk before anything is sent
        self._tag, self._n = "%s-%s-%d" % (M.ID, self.day, D.k), 0
        try:
            t = self.enter(line, side, qty, stop, ref, "%s | risk $%.0f, belief %+.2f R +/- %.2f, drew %+.2f" % (
                rd, z["risk"], z["mean"], z["se"], z["draw"]), "%d|%d" % (D.k, side), fsl.hm(m_now))
        finally:
            self._tag = None
        if not t:
            return None
        cap = t["entry"] + side * z["risk"] / qty
        tk = s.get("take")
        t["take"] = round(cap if tk is None else (min(cap, tk) if side > 0 else max(cap, tk)), 4)
        t.update(risk_usd=z["risk"], read=rd, hold=s.get("hold"), in_m=m_now)
        self.say("PLAN", line, "bank at %.2f%s" % (t["take"], ", out after %d minutes" % t["hold"] if t["hold"] else ""))
        self.save()
        return t


fsl.Runner = LearnerRunner


def all_lines():
    """Every card file, so `status` can show its trades."""
    folder = os.path.join(HERE, "cards")
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if f.endswith(".py"):
            for i in (lab.load_card(os.path.join(HERE, "cards", f)).ID + e for e in ("", COPY_END, PRACTICE_END)):
                fsl.fs.LINES.append((i, i, [i], {"sym": "QQQ", "kind": "learner", "name": i}))


if __name__ == "__main__":
    all_lines()
    sys.argv[0] = "learner trader.py"
    sys.exit(fsl.main())
