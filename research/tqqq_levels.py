"""TQQQ floors and ceilings: a separate PAPER test line (card v-tqqq-levels-v1).

Asked by Jose on 9 Dec 2026 at 10:47 NY: a separate TQQQ test, 300 shares at a time,
measure the floors and ceilings, enter on a good floor without asking, and signal.
These rules are fixed BEFORE the first run and do not change while the test runs.
A new idea becomes a new card (v2), never an edit of this one.

Rules (v1)
  Data      TQQQ 1-minute bars, Alpaca IEX feed, completed bars only, polled every 30 s.
  Levels    Prior day high, close and low; today's open; the opening range (09:30-09:44)
            high and low, once it is complete; today's VWAP (IEX volume, typical price).
  Floor     A level below the bar's close. A floor TOUCH is a completed 1-minute bar
            between 10:00 and 15:30 NY whose low comes within 0.10% above the level or
            dips at most 0.30% below it, that CLOSES at least 0.05% above the level, and
            whose previous bar closed above the level (price came down to it).
            When several floors qualify, the highest one counts.
  Entry     LONG only: market buy 300 shares, bracket order, time in force day.
  Stop      0.50% below the floor level, rounded down to the cent.
  Target    The lowest ceiling (the levels above plus the day's high so far) that is at
            least 1.5R above the bar's close; if none, the close plus 2R. Rounded to the cent.
  Limits    One TQQQ position at a time; at most 3 entries a day; no new entry within
            10 minutes after an exit; no entry if the day's account P&L minus this
            trade's loss at the stop (plus 2 cents a share) would pass -$750.
  Ceiling   A completed bar whose high comes within 0.10% of a ceiling and that closes
            below it is a CEILING SIGNAL only. No short is placed: TQQQ shorts are
            outside the paper scope unless Jose okays them.
  Exit      The bracket, or flat by 15:54 NY (the desk's flatten job).
  Gate      Every entry goes through desk.py guard yes + check (standing paper YES);
            only "OK to send" is sent. Paper account only.

Card v-tqqq-ceilings-short-v1 (added 9 Dec 2026 about 11:10 NY on Jose's words "allow shorts
in TQQ"; run with --side short; the long card's rules above are unchanged). The mirror image:
  Ceiling   A level above the bar's close, plus the day's high so far. A ceiling TOUCH is a
            completed 1-minute bar between 10:00 and 15:30 NY whose high comes within 0.10%
            below the level or pokes at most 0.30% above it, that CLOSES at least 0.05% below
            the level, and whose previous bar closed below the level. The lowest one counts.
  Entry     SHORT: market sell 300 shares, bracket order, time in force day.
  Stop      0.50% above the ceiling level, rounded up to the cent.
  Target    The highest floor that is at least 1.5R below the bar's close; else 2R.
  Limits    As the long card (one TQQQ position at a time across BOTH cards, at most 3
            entries a day for this card, 10 minutes cooling off, the daily loss limit).
Card v-tqqq-strong-ceilings-short-v2 (added 9 Dec 2026 about 11:35 NY on Jose's words "allow
shorts in TQQQ WHEN IT HITS STRONG CEILINGS"; run with --side short --strong). It replaces the
v1 short card, which was stopped with 0 trades. Same rules as v1 short, except a ceiling only
counts when it is STRONG:
  Confluence  another level (any of the levels, or the day's high) lies within 0.15% of it, or
  Double top  it is the day's high, and the bar that set that high is at least 10 minutes
              before the bar now touching it (price is testing the top a second time: an M).
Daily loss limit: --day-limit (default 750; Jose raised it to 1000 for 9 Dec 2026 only).
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
SYM = "TQQQ"
CARD = "v-tqqq-levels-v1"
QTY = 300
TOUCH_ABOVE, TOUCH_BELOW, CLOSE_ABOVE = 0.0010, 0.0030, 0.0005
STOP_PCT, MIN_R, DEFAULT_R = 0.0050, 1.5, 2.0
MAX_ENTRIES, COOLDOWN_MIN = 3, 10
DAY_LIMIT = -750.0
CARD_S = "v-tqqq-ceilings-short-v1"
CARD_S2 = "v-tqqq-strong-ceilings-short-v2"
CONFLUENCE, DOUBLE_TOP_MIN = 0.0015, 10
YES_S2 = "Jose, 9 Dec 2026 about 11:35: Yes, computer, allow shorts in TQQQ. WHEN IT HITS STRONG CEILINGS"
YES_S = "Jose, 9 Dec 2026 about 11:10: Yes, computer, allow shorts in TQQ and raise the limit to $1,000 just for today"
YES = "standing YES from Jose, 7 Dec 2026: you don't need my yes; Yes, all paper lines; 9 Dec 2026 10:47: please enter without permission and give us a signal"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DESK = os.path.join(ROOT, "trader-desk", "desk.py")
LOG = os.path.join(ROOT, "trader", "desk", "tqqq_levels.jsonl")
PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2"


def _req(url, body=None):
    if url.startswith(PAPER):                                # one window = one account (trader-desk/account_lock.py)
        sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
        import account_lock
        no = account_lock.refuse(write=body is not None)
        if no:
            raise RuntimeError(no)
    h = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
         "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=h, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(r, timeout=20) as f:
        return json.loads(f.read().decode())


def log(rec):
    rec["at"] = datetime.now(NY).strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def say(msg):
    print("TQQQ LEVELS %s %s" % (datetime.now(NY).strftime("%H:%M:%S"), msg), flush=True)


def prior_day(day):
    start = (day - timedelta(days=10)).isoformat()
    js = _req("%s/stocks/%s/bars?timeframe=1Day&start=%s&end=%s&feed=sip&adjustment=raw"
              % (DATA, SYM, start, (day - timedelta(days=1)).isoformat()))
    b = js["bars"][-1]
    return {"pdh": b["h"], "pdc": b["c"], "pdl": b["l"]}


def minute_bars(day):
    start = datetime(day.year, day.month, day.day, 9, 30, tzinfo=NY).astimezone(ZoneInfo("UTC"))
    js = _req("%s/stocks/%s/bars?timeframe=1Min&start=%s&limit=1000&feed=iex"
              % (DATA, SYM, start.strftime("%Y-%m-%dT%H:%M:%SZ")))
    out = []
    for b in js.get("bars") or []:
        t = datetime.strptime(b["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=ZoneInfo("UTC")).astimezone(NY)
        out.append(dict(b, ny=t))
    return out


def levels_at(bars, i, pdx):
    """Levels known after bar i-1 closed (no peeking at bar i except VWAP through i-1)."""
    lv = dict(pdx)
    lv["open"] = bars[0]["o"]
    orb = [b for b in bars[:i] if b["ny"].hour == 9 and b["ny"].minute < 45]
    if bars[i]["ny"] >= bars[0]["ny"].replace(hour=9, minute=45) and orb:
        lv["or_high"] = max(b["h"] for b in orb)
        lv["or_low"] = min(b["l"] for b in orb)
    pv = sum((b["h"] + b["l"] + b["c"]) / 3 * b["v"] for b in bars[:i])
    v = sum(b["v"] for b in bars[:i])
    if v:
        lv["vwap"] = round(pv / v, 4)
    return lv


def floor_touch(bar, prev, lv):
    hits = []
    for name, L in lv.items():
        if (L * (1 - TOUCH_BELOW) <= bar["l"] <= L * (1 + TOUCH_ABOVE)
                and bar["c"] >= L * (1 + CLOSE_ABOVE) and prev["c"] > L):
            hits.append((L, name))
    return max(hits) if hits else None


def ceiling_touch(bar, lv, day_high):
    c = dict(lv, day_high=day_high)
    for name, L in sorted(c.items(), key=lambda x: x[1]):
        if L * (1 - TOUCH_ABOVE) <= bar["h"] <= L * (1 + TOUCH_ABOVE) and bar["c"] < L:
            return (L, name)
    return None


def strong(name, L, lv, day_high, high_age_min):
    allv = dict(lv, day_high=day_high)
    if any(k != name and abs(v - L) <= L * CONFLUENCE for k, v in allv.items()):
        return True
    return name == "day_high" and high_age_min is not None and high_age_min >= DOUBLE_TOP_MIN


def ceiling_entry(bar, prev, lv, day_high, strong_only=False, high_age_min=None):
    hits = []
    for name, L in dict(lv, day_high=day_high).items():
        if strong_only and not strong(name, L, lv, day_high, high_age_min):
            continue
        if (L * (1 - TOUCH_ABOVE) <= bar["h"] <= L * (1 + TOUCH_BELOW)
                and bar["c"] <= L * (1 - CLOSE_ABOVE) and prev["c"] < L):
            hits.append((L, name))
    return min(hits) if hits else None


def plan_short(bar, ceil, lv):
    L, name = ceil
    entry = bar["c"]
    stop = -int(-L * (1 + STOP_PCT) * 100) / 100.0
    r = stop - entry
    floors = sorted((x for x in lv.values() if x <= entry - MIN_R * r), reverse=True)
    target = round(floors[0], 2) if floors else round(entry - DEFAULT_R * r, 2)
    return {"ceiling": name, "level": round(L, 4), "entry_ref": entry, "stop": round(stop, 2),
            "target": target, "risk_per_share": round(r, 4), "side": "sell"}


def plan(bar, floor, lv, day_high):
    L, name = floor
    entry = bar["c"]
    stop = int(L * (1 - STOP_PCT) * 100) / 100.0
    r = entry - stop
    ceilings = sorted(x for x in list(lv.values()) + [day_high] if x >= entry + MIN_R * r)
    target = round(ceilings[0], 2) if ceilings else round(entry + DEFAULT_R * r, 2)
    return {"floor": name, "level": round(L, 4), "entry_ref": entry, "stop": round(stop, 2),
            "target": target, "risk_per_share": round(r, 4)}


def guard(action, order, price, position, card=CARD, yes=YES):
    cmd = [sys.executable, DESK, "guard", action, "--order", json.dumps(order), "--price", str(price),
           "--position", str(position), "--card", card]
    if action == "yes":
        cmd += ["--yes", yes]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    return p.returncode, (p.stdout + p.stderr).strip()


def tqqq_position():
    for p in _req(PAPER + "/positions"):
        if p["symbol"] == SYM:
            return float(p["qty"])
    return 0.0


def place(p, live, limit=DAY_LIMIT):
    short = p.get("side") == "sell"
    card, yes = (CARD_S, YES_S) if short else (CARD, YES)
    if short and p.get("strong"):
        card, yes = CARD_S2, YES_S2
    acct = _req(PAPER + "/account")
    day_pl = float(acct["equity"]) - float(acct["last_equity"])
    worst = (p["risk_per_share"] + 0.02) * QTY + 0.0035 * QTY * 2
    if day_pl - worst < limit:
        return "BLOCKED by the $%d daily loss limit" % -limit + ": day %.2f, this trade's loss at the stop %.2f" % (day_pl, worst)
    pos = tqqq_position()
    if pos != 0:
        return "BLOCKED: a TQQQ position is already open (%g)" % pos
    price = _req("%s/stocks/%s/trades/latest?feed=iex" % (DATA, SYM))["trade"]["p"]
    lo, hi = (p["target"], p["stop"]) if short else (p["stop"], p["target"])
    if price <= lo or price >= hi:
        return "SKIPPED: price %.2f is already outside stop %.2f / target %.2f" % (price, p["stop"], p["target"])
    order = {"symbol": SYM, "qty": str(QTY), "side": "sell" if short else "buy", "type": "market", "time_in_force": "day",
             "order_class": "bracket", "stop_loss": {"stop_price": "%.2f" % p["stop"]},
             "take_profit": {"limit_price": "%.2f" % p["target"]}}
    if not live:
        return "DRY RUN: would send %s at %.2f" % (json.dumps(order), price)
    rc, txt = guard("yes", order, price, pos, card, yes)
    if rc != 0:
        return "guard yes failed: " + txt
    rc, txt = guard("check", order, price, pos, card, yes)
    if not txt.startswith("OK to send"):
        return "guard check said: " + txt
    try:
        o = _req(PAPER + "/orders", order)
    except urllib.error.HTTPError as e:
        msg = e.read().decode()
        log({"kind": "rejected", "card": card, "order": order, "price": price, "alpaca": msg})
        return "ALPACA REJECTED: %s (sim fill %.2f logged)" % (msg, price + 0.01)
    log({"kind": "entry", "card": card, "order": order, "price_before": price, "broker_id": o["id"], "plan": p})
    time.sleep(3)
    o2 = _req("%s/orders/%s" % (PAPER, o["id"]))
    return ("SOLD SHORT" if short else "BOUGHT") + " %s %s, status %s, fill %s (price before %.2f), stop %.2f, target %.2f, order %s" % (
        o2.get("filled_qty"), SYM, o2["status"], o2.get("filled_avg_price"), price, p["stop"], p["target"], o["id"][:8])


def run(a):
    day = datetime.now(NY).date()
    pdx = prior_day(day)
    short = a.side == "short"
    card = (CARD_S2 if a.strong else CARD_S) if short else CARD
    say("levels from prior day: high %.2f close %.2f low %.2f. Card %s, %d shares, %s. Daily limit $%d."
        % (pdx["pdh"], pdx["pdc"], pdx["pdl"], card, QTY, "SHORT at ceilings" if short else "long at floors only", a.day_limit))
    seen = set()
    since = a.since
    entries, last_exit, was_long = 0, None, False
    for r in (json.loads(x) for x in open(LOG)) if os.path.exists(LOG) else []:
        if r.get("kind") == "entry" and r.get("card") == card and r["at"].startswith(day.isoformat()):
            entries += 1
    end = datetime.now(NY).replace(hour=int(a.until[:2]), minute=int(a.until[3:]), second=0)
    while datetime.now(NY) < end:
        try:
            bars = minute_bars(day)
            now = datetime.now(NY)
            done = [b for b in bars if b["ny"] + timedelta(minutes=1) <= now]
            pos = tqqq_position()
            if was_long and pos == 0:
                last_exit = now
                say("TQQQ position closed (bracket). Entries today %d." % entries)
            was_long = pos != 0
            for i in range(1, len(done)):
                b = done[i]
                key = b["t"]
                if key in seen:
                    continue
                seen.add(key)
                hm = b["ny"].strftime("%H:%M")
                if hm < since:
                    continue
                lv = levels_at(done, i, pdx)
                day_high = max(x["h"] for x in done[:i])
                c = None if short else ceiling_touch(b, lv, day_high)
                if c:
                    say("CEILING SIGNAL %s: high %.2f tagged %s %.2f, closed %.2f below it. Signal only, no short placed."
                        % (hm, b["h"], c[1], c[0], b["c"]))
                    log({"kind": "ceiling", "bar": hm, "level": c[1], "value": c[0], "close": b["c"]})
                if not ("10:00" <= hm <= "15:30"):
                    continue
                if short:
                    hi_i = max(range(i), key=lambda k: done[k]["h"])
                    age = (b["ny"] - done[hi_i]["ny"]).total_seconds() / 60.0
                    f = ceiling_entry(b, done[i - 1], lv, day_high, a.strong, age)
                    if not f:
                        continue
                    p = plan_short(b, f, lv)
                    p["strong"] = bool(a.strong)
                    say("CEILING SHORT SIGNAL %s: high %.2f rejected %s %.2f, close %.2f. Plan: short %d, stop %.2f, target %.2f (risk %.2f a share)."
                        % (hm, b["h"], f[1], f[0], b["c"], QTY, p["stop"], p["target"], p["risk_per_share"]))
                    log({"kind": "ceiling_short", "bar": hm, "plan": p})
                else:
                    f = floor_touch(b, done[i - 1], lv)
                    if not f:
                        continue
                    p = plan(b, f, lv, day_high)
                if not short:
                    say("FLOOR SIGNAL %s: low %.2f held %s %.2f, close %.2f. Plan: buy %d, stop %.2f, target %.2f (risk %.2f a share)."
                    % (hm, b["l"], f[1], f[0], b["c"], QTY, p["stop"], p["target"], p["risk_per_share"]))
                    log({"kind": "floor", "bar": hm, "plan": p})
                if now - b["ny"] > timedelta(minutes=3):
                    say("(old bar from before this run: not traded)")
                    continue
                if entries >= MAX_ENTRIES:
                    say("not entered: %d entries already today" % entries)
                    continue
                if last_exit and now - last_exit < timedelta(minutes=COOLDOWN_MIN):
                    say("not entered: cooling off after the last exit")
                    continue
                res = place(p, a.live, -abs(a.day_limit))
                if res.startswith(("BOUGHT", "SOLD")):
                    entries += 1
                    was_long = True
                say(res)
        except Exception as e:  # keep watching; report the problem
            say("problem: %r" % (e,))
        time.sleep(30)
    say("stopped at %s" % a.until)


def levels_now(a):
    day = datetime.now(NY).date()
    pdx = prior_day(day)
    bars = minute_bars(day)
    lv = levels_at(bars, len(bars) - 1, pdx)
    last = bars[-1]["c"]
    lv["day_high"] = max(b["h"] for b in bars)
    lv["day_low"] = min(b["l"] for b in bars)
    print("TQQQ %.2f at %s NY" % (last, bars[-1]["ny"].strftime("%H:%M")))
    for k, v in sorted(lv.items(), key=lambda x: -x[1]):
        print("  %-8s %.2f  %s" % (k, v, "ceiling" if v > last else "floor"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["live", "levels"])
    ap.add_argument("--until", default="15:30")
    ap.add_argument("--since", default="10:00")
    ap.add_argument("--side", choices=["long", "short"], default="long")
    ap.add_argument("--day-limit", type=float, default=750.0)
    ap.add_argument("--strong", action="store_true", help="short card v2: strong ceilings only")
    ap.add_argument("--live", action="store_true", help="send paper orders (otherwise dry run)")
    a = ap.parse_args()
    run(a) if a.cmd == "live" else levels_now(a)
