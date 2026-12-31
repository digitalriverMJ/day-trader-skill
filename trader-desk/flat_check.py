#!/usr/bin/env python3
"""FLAT CHECK: a second pair of eyes after a window's own end-of-day exit (Jose, 26 Dec 2026: "Add the 3:56 check").

Why: the runners of windows 2, 3 and 6 try their last exit once and do not ask Alpaca afterwards. If a stop is slow to
cancel or a web call fails, shares could stay open overnight. Those runners are frozen, so this is a separate program.

What: it waits for the window's time below, then asks ALPACA (not the ledger) for open orders and shares in QQQ and
TQQQ. Nothing open: it says so and ends. Something open: it cancels those orders, closes the shares with Alpaca's own
"close this position" call (which can never turn a long into a short) and repeats until Alpaca shows zero. It sends
nothing while the window's own runner is still closing (found by window 3: two programs closing at once could open a
trade the other way), unless that runner is still busy 20 seconds before the bell; and nothing in the last 10 seconds; if shares are still there it prints an ALERT. It takes no entries and
changes no card, stop, take or time: each check comes after that window's own exit.

  W2 and W6 exit at 15:54, checked at 15:56:00.  W3 exits at 15:59 by its own rules, checked at 15:59:20.
  W1 (owner, 30 Dec 2026 23:46: "Yes, build the safety net for window 1"): its 15:54 close is made by the window
  itself, which can't work when it can't think. Checked at 15:57:30. If its orders
  moved within the last minute it is awake and closing by itself: this waits until a minute is quiet, at the latest
  until 15:59:00. A working closing-auction order (Lag-1) is left
  alone: only shares it does not cover are closed. Only in window 1 itself, never from a desk on the same account.
  Window 4's trader has its own check.

Usage, in the window that owns the account, any time before the check: flat_check.py [--now]
Exit code: 0 flat, 1 nothing to do today, 2 refused, 3 NOT FLAT."""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import account_lock as lock  # noqa: E402
import desk_core as core  # noqa: E402

NY, SYMS = ZoneInfo("America/New_York"), ("QQQ", "TQQQ")
W1, QUIET, LATEST = "PA3Z6NPEH", 60, 60           # window 1: seconds without any move in its orders; seconds before the bell when it waits no more
BEFORE_CLOSE = {W1: 150, "PA3U28DVH": 240, "PA3WILC1Z": 240, "PA3I64VLC": 40}          # seconds before the closing bell
RUNNER = {"PA3U28DVH": "free_shadow_live.py", "PA3WILC1Z": "ema_cards_live.py", "PA3I64VLC": "original_cards_live.py"}
LOG = os.path.join(os.path.dirname(HERE), "trader", "desk", "flat_check.jsonl")


def now():
    return dt.datetime.now(NY)


def say(text):
    print("FLAT-CHECK %s | %s" % (now().strftime("%H:%M:%S"), text), flush=True)


def call(method, path):
    """(status, answer); status 0 when no usable answer came back."""
    try:
        rq = urllib.request.Request(lock.PAPER + path, headers=lock.HDR, method=method)
        with urllib.request.urlopen(rq, timeout=8) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:
        return 0, repr(e)


def busy(acct):
    """Is the window's own live runner still working? (Its process ends by itself after its exit.)"""
    if acct not in RUNNER:
        return False
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                with open("/proc/%s/cmdline" % d, "rb") as f:
                    a = f.read().decode("utf-8", "replace").split("\0")
            except OSError:
                continue
            if "python" in os.path.basename(a[0]) and "--live" in a and any(x.endswith(RUNNER[acct]) for x in a):
                return True
    return False


def state():
    """(open orders, {symbol: shares}) straight from Alpaca, or None when either is unknown."""
    a, oo = call("GET", "/orders?status=open&limit=500&nested=false&symbols=" + ",".join(SYMS))
    b, pp = call("GET", "/positions")
    if a != 200 or b != 200 or not isinstance(oo, list) or not isinstance(pp, list):
        return None
    return oo, {p["symbol"]: float(p["qty"]) for p in pp if p["symbol"] in SYMS and float(p["qty"])}


def split(oo, pos):
    """Window 1: (orders to cancel, shares to close, shares a closing-auction order already closes)."""
    keep, held = set(), {}
    for o in oo:
        q = float(o.get("qty") or 0) - float(o.get("filled_qty") or 0)
        have, s = pos.get(o.get("symbol"), 0), o.get("symbol")
        out = have and (o.get("side") == "sell") == (have > 0)
        if o.get("time_in_force") == "cls" and out and held.get(s, 0) + q <= abs(have):
            keep.add(o["id"])
            held[s] = held.get(s, 0) + q
    return [o for o in oo if o["id"] not in keep], {s: q for s, q in pos.items() if abs(q) - held.get(s, 0) > 0}, held


def moving():
    """Seconds since any QQQ or TQQQ order of this account was sent, filled or cancelled; None when unknown."""
    a, oo = call("GET", "/orders?status=all&limit=100&nested=false&direction=desc&symbols=" + ",".join(SYMS))
    if a != 200 or not isinstance(oo, list):
        return None
    t = [dt.datetime.fromisoformat((o.get("updated_at") or o["submitted_at"])[:19] + "+00:00") for o in oo if o.get("updated_at") or o.get("submitted_at")]
    return min(((now() - x).total_seconds() for x in t), default=9999)


def sweep(end, acct):
    sent, seen, had = [], None, {}
    told = touched = False
    while now() < end:
        if busy(acct) and now() < end - dt.timedelta(seconds=10):
            if not told:
                say("this window's own runner is still closing: waiting for it")
            told = True
            time.sleep(1)
            continue
        no = lock.refuse(write=True)
        if no:
            say(no)
            if "reaches" in no or "never" in no:
                return 2
            time.sleep(2)
            continue
        seen = state()
        if seen is None:
            say("Alpaca did not answer: trying again")
            time.sleep(2)
            continue
        oo, pos = seen
        held = {}
        if acct == W1:
            oo, pos, held = split(oo, pos)
        if not oo and not pos:
            if busy(acct):                                 # it may still send something: keep watching to the end
                time.sleep(1)
                continue
            if held:
                say("%s: %s shares wait for the closing auction, their order is working. LOOK AGAIN AFTER 16:00" % (acct, held))
            if not sent:
                if not held:
                    say("%s is flat: 0 QQQ, 0 TQQQ, no open orders" % acct)
                return 0
            fills = []
            for i in sent:
                st, o = call("GET", "/orders/" + i)
                if st == 200:
                    fills.append({k: o.get(k) for k in ("id", "symbol", "side", "filled_qty", "filled_avg_price", "filled_at")})
            say("CLOSED what was left on %s: %s. Alpaca now shows %s. Fills: %s" % (acct, had, "only the auction shares" if held else "zero", json.dumps(fills)))
            os.makedirs(os.path.dirname(LOG), exist_ok=True)
            with open(LOG, "a") as f:
                f.write(json.dumps({"t": now().isoformat(timespec="seconds"), "account": acct, "left": had, "fills": fills}) + "\n")
            return 0
        if acct == W1 and not touched and now() < end - dt.timedelta(seconds=LATEST - 10):
            m = moving()                                   # window 1 may be closing by itself this minute: never two at once
            if m is None or m < QUIET:
                say("window 1's orders moved %s s ago, it is awake: waiting" % ("?" if m is None else int(m)))
                time.sleep(3)
                continue
        touched = True
        for s, q in pos.items():
            had.setdefault(s, q)
        say("still open on %s: shares %s, orders %d" % (acct, pos or "none", len(oo)))
        for o in oo:
            if o["id"] not in sent:
                call("DELETE", "/orders/" + o["id"])
        if oo:
            time.sleep(1)
            seen = state()
            if seen is None:
                continue
            oo, pos = seen
            if acct == W1:
                oo, pos, held = split(oo, pos)
            if oo:
                continue
        for s in pos:
            part = "?qty=%g" % (abs(pos[s]) - held[s]) if held.get(s) else ""
            st, o = call("DELETE", "/positions/" + s + part)
            if st == 200 and isinstance(o, dict) and o.get("id"):
                sent.append(o["id"])
            else:
                say("close of %s answered %s %s" % (s, st, str(o)[:160]))
        time.sleep(2)
    last = state()
    if last is not None and acct == W1 and split(*last)[2] and not split(*last)[1]:
        say("%s: only the closing-auction shares are left. LOOK AGAIN AFTER 16:00" % acct)
        return 0
    if last is not None and last[1] == {}:
        say("%s shows zero shares at the bell" % acct)
        return 0
    say("ALERT: NOT FLAT on %s. Alpaca shows %s. TELL JOSE NOW" % (acct, last[1] if last else "no answer"))
    return 3


def main(argv):
    _, name, acct = lock.window()
    if name is None or acct not in BEFORE_CLOSE or (acct == W1 and not name.startswith("W1 ")):
        say("not used in this window (%s)" % name)
        return 2
    d = now().date()
    if d.weekday() >= 5 or d.isoformat() in core.NYSE_HOLIDAYS:
        say("the market is closed today")
        return 1
    bell = dt.datetime.combine(d, dt.time(13 if d.isoformat() in core.NYSE_EARLY_CLOSE else 16), NY)
    start = bell - dt.timedelta(seconds=BEFORE_CLOSE[acct])
    if now() < start and "--now" in argv:
        say("REFUSED: before %s this window's own trades may still be open" % start.strftime("%H:%M:%S"))
        return 2
    if now() < start:
        say("%s (%s): waiting for %s" % (name, acct, start.strftime("%H:%M:%S")))
    while now() < start:
        time.sleep(min(20, max(0.2, (start - now()).total_seconds())))
    return sweep(bell - dt.timedelta(seconds=10), acct)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
