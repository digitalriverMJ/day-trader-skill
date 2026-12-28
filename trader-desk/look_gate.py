"""WINDOW 1 LOOK GATE (card research/cards/w1-look-gate-v1.json, prereg research/w1_look_gate_prereg.md).

Jose, 28 Dec 2026, desk window: "every window must trade only with live windows. No window can trade blind."

Window 1's session draws the live QQQ chart about every 5 minutes and writes a standing look:
    trader/desk/look_gate.json  {"t": ISO time with zone, "allow": long|short|both|none, "why": text, "price": QQQ}
`desk.py guard check` calls refuse() for an OPENING ticket on PA3Z6NPEH from LOOK_GATE_FROM on. The ticket passes
only if the look is from today, at most MAX_AGE seconds old and allows its side. Missing, broken, stale or
not allowing = blocked, logged to trader/desk/look_skips.jsonl and followed on paper by `skips DATE`.
Exits never come here (closeline, flatten, keeper, stops and MOC exits do not call guard check).

  python3 trader-desk/look_gate.py look long|short|both|none "why" PRICE   write the standing look
  python3 trader-desk/look_gate.py gate                                    print the look and its age
  python3 trader-desk/look_gate.py skips [DATE]                            skipped entries followed on paper
"""
import datetime as dt
import json
import math
import os
import sys
import tempfile
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESK = os.path.join(ROOT, "trader", "desk")
GATE = os.path.join(DESK, "look_gate.json")
SKIPS = os.path.join(DESK, "look_skips.jsonl")
LOOKS = os.path.join(DESK, "looks")
LOOK_GATE_FROM = "2026-12-29"      # Tue 29 Dec 2026 09:30 ET (agreed with the desk on 28 Dec)
ACCOUNT = "PA3Z6NPEH"              # window 1 only; other windows' accounts never read this file
MAX_AGE = 360                      # seconds
ALLOWS = {"long": ("buy",), "short": ("sell",), "both": ("buy", "sell"), "none": ()}
TAKE_USD = 100.0                   # Major's rule as in force: +$100 per line
FLAT = dt.time(15, 54)


def now_ny():
    return dt.datetime.now(NY)


def read_look(path=GATE):
    """The look as a dict, or None if the file is missing, unreadable or not a JSON object."""
    try:
        with open(path) as f:
            x = json.load(f)
    except (OSError, ValueError):
        return None
    return x if isinstance(x, dict) else None


def decide(look, side, at):
    """None if `side` ('buy' or 'sell') may open at datetime `at` under `look`, else the reason (text)."""
    if look is None:
        return "no standing look (file missing or unreadable): no window trades blind"
    allow = look.get("allow")
    if allow not in ALLOWS:
        return "standing look has no valid allow (%r)" % (allow,)
    try:
        t = dt.datetime.fromisoformat(str(look["t"]).replace("Z", "+00:00"))
    except (KeyError, ValueError):
        return "standing look has no valid time"
    if t.tzinfo is None:
        return "standing look time has no zone"
    t = t.astimezone(NY)
    at = at.astimezone(NY)
    if t.date() != at.date():
        return "standing look is from %s, not today" % t.date()
    age = (at - t).total_seconds()
    if age > MAX_AGE:
        return "standing look is %.0f s old (%s), over %d s" % (age, t.strftime("%H:%M:%S"), MAX_AGE)
    if age < -5:
        return "standing look is stamped in the future (%s)" % t.strftime("%H:%M:%S")
    if side not in ALLOWS[allow]:
        word = "long" if side == "buy" else "short"
        return "standing look at %s allows %s, not a new %s (%s)" % (t.strftime("%H:%M"), allow, word,
                                                                     str(look.get("why", ""))[:120])
    return None


def active(day=None, account=None):
    """True when the gate is in force: from LOOK_GATE_FROM, on window 1's account only."""
    day = (day or now_ny().date()).isoformat()
    if day < LOOK_GATE_FROM:
        return False
    if account is None:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import account_lock
            account = account_lock.window()[2]
        except Exception:
            account = ACCOUNT        # cannot tell: treat it as window 1 (fails closed for entries)
    return account == ACCOUNT


def refuse(order, card="", at=None, path=None, skips=None, price=None):
    """Reason to block this OPENING ticket (and log the skip), or None. Call only for opening tickets."""
    at = at or now_ny()
    path = path or GATE
    skips = skips or SKIPS
    side = str(order.get("side", "")).lower()
    why = decide(read_look(path), side, at)
    if why:
        stop = None
        try:
            stop = float((order.get("stop_loss") or {}).get("stop_price"))
        except (TypeError, ValueError):
            pass
        rec = {"t": at.astimezone(NY).isoformat(timespec="seconds"), "card": card, "symbol": order.get("symbol"),
               "side": side, "qty": order.get("qty"), "price": price, "stop": stop, "reason": why,
               "look": read_look(path)}
        try:
            with open(skips, "a") as f:
                f.write(json.dumps(rec) + "\n")
        except OSError:
            pass
        return "look gate: " + why
    return None


def write_look(allow, why, price, path=GATE, looks_dir=LOOKS, at=None):
    """Atomic write of the standing look, plus one line in looks_DATE.jsonl."""
    if allow not in ALLOWS:
        raise ValueError("allow must be long, short, both or none")
    at = (at or now_ny()).astimezone(NY)
    rec = {"t": at.isoformat(timespec="seconds"), "allow": allow, "why": why, "price": float(price)}
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".look_gate.")
    with os.fdopen(fd, "w") as f:
        json.dump(rec, f)
    os.replace(tmp, path)
    if looks_dir:
        os.makedirs(looks_dir, exist_ok=True)
        with open(os.path.join(looks_dir, "looks_%s.jsonl" % at.date()), "a") as f:
            f.write(json.dumps(dict(rec, kind="gate")) + "\n")
    return rec


# ---------- skipped entries followed on paper ----------

def bars_1m(sym, day):
    q = urllib.parse.urlencode({"timeframe": "1Min", "feed": "sip", "limit": 10000, "adjustment": "raw",
                                "start": dt.datetime.combine(day, dt.time(9, 30), NY).isoformat(),
                                "end": dt.datetime.combine(day, dt.time(16, 0), NY).isoformat()})
    req = urllib.request.Request("https://data.alpaca.markets/v2/stocks/%s/bars?%s" % (sym, q), headers={
        "APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
        "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")})
    with urllib.request.urlopen(req, timeout=30) as r:
        b = json.load(r).get("bars") or []
    return [dict(x, ts=dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")).astimezone(NY)) for x in b]


def follow(skip, bars):
    """Paper follow-up of one skip: fill at the next minute's open; exit at the card's stop, the +$100 take, or the
    15:54 flat, whichever comes first (stop checked first inside a bar). Without a stop in the ticket (book mode) the
    stop distance is 100 / qty (Major's sizing). Returns a dict, or None if no bar is left."""
    t = dt.datetime.fromisoformat(skip["t"]).astimezone(NY)
    qty = int(float(skip.get("qty") or 0))
    if qty <= 0:
        return None
    side = 1 if skip["side"] == "buy" else -1
    later = [b for b in bars if b["ts"] > t - dt.timedelta(seconds=t.second) and b["ts"].time() < FLAT]
    if not later:
        return None
    entry = later[0]["o"]
    dist = abs(entry - skip["stop"]) if skip.get("stop") else 100.0 / qty
    stop = entry - side * dist
    take = entry + side * TAKE_USD / qty
    for b in later:
        if (side == 1 and b["l"] <= stop) or (side == -1 and b["h"] >= stop):
            return {"entry": entry, "exit": round(stop, 4), "why": "stop", "at": b["ts"].strftime("%H:%M"),
                    "usd": round(side * (stop - entry) * qty, 2)}
        if (side == 1 and b["h"] >= take) or (side == -1 and b["l"] <= take):
            return {"entry": entry, "exit": round(take, 4), "why": "take", "at": b["ts"].strftime("%H:%M"),
                    "usd": round(side * (take - entry) * qty, 2)}
    flat = [b for b in bars if b["ts"].time() >= FLAT]
    px = flat[0]["o"] if flat else later[-1]["c"]
    return {"entry": entry, "exit": px, "why": "15:54 flat", "at": "15:54", "usd": round(side * (px - entry) * qty, 2)}


def cmd_skips(day):
    try:
        rows = [json.loads(x) for x in open(SKIPS) if x.strip()]
    except OSError:
        rows = []
    rows = [r for r in rows if r["t"][:10] == day.isoformat()]
    print("LOOK GATE skips %s (paper follow-up, not trades): %d" % (day, len(rows)))
    cache, tot = {}, 0.0
    for r in rows:
        sym = r.get("symbol") or "QQQ"
        if sym not in cache:
            cache[sym] = bars_1m(sym, day)
        o = follow(r, cache[sym])
        if o:
            tot += o["usd"]
        print("  %s %-22s %-4s %5s %s | %s" % (r["t"][11:19], r.get("card"), r["side"], r.get("qty"), sym,
              ("%s @%.2f -> %s %.2f %s $%+.2f" % (o["at"], o["entry"], o["why"], o["exit"], "", o["usd"]))
              if o else "no bars left") + "  (" + r["reason"][:80] + ")")
    print("  paper total of skipped entries: $%+.2f" % tot)


def main(argv):
    if not argv or argv[0] == "gate":
        lk = read_look()
        if lk is None:
            print("no standing look")
            return 1
        print(json.dumps(lk))
        print("in force: %s | buy %s | sell %s" % (active(), decide(lk, "buy", now_ny()) or "allowed",
                                                   decide(lk, "sell", now_ny()) or "allowed"))
        return 0
    if argv[0] == "look":
        if len(argv) < 4:
            print(__doc__)
            return 2
        print(json.dumps(write_look(argv[1], argv[2], argv[3])))
        return 0
    if argv[0] == "skips":
        cmd_skips(dt.date.fromisoformat(argv[1]) if len(argv) > 1 else now_ny().date())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
