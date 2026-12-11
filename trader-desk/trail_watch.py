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
DESK = os.environ.get("TRAIL_DESK") or os.path.join(HERE, "..", "trader", "desk")
STATE = os.path.join(DESK, "trail_state.json")
LOG = os.path.join(DESK, "trail_log.jsonl")
LOCK = os.path.join(DESK, "trail_state.lock")
PID = os.path.join(DESK, "trail_watch.pid")
PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2/stocks/trades/latest"
RISK_BY = {"QQQ": 200.0, "TQQQ": 100.0}  # Jose, 11 Dec 2026 ~00:00 ET: $200 on QQQ, $100 on TQQQ
NY = ZoneInfo("America/New_York")
H = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder", "Accept": "application/json"}


def now():
    return dt.datetime.now(NY)


def log(**kw):
    kw["t"] = now().isoformat(timespec="seconds")
    with open(LOG, "a") as f:
        f.write(json.dumps(kw) + "\n")


def http(method, url, body=None):
    if not (url.startswith(PAPER) or url.startswith(DATA)):
        raise SystemExit("refused: not the paper or data URL")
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


def add(a):
    side = 1 if int(a.side) > 0 else -1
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


def one_pass(dry=False):
    with Locked() as s:
        open_ = [x for x in s["lines"] if x["status"] == "open"]
        if not open_:
            return 0
        px = prices({x["symbol"] for x in open_})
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
            if x["sim"]:
                if (side > 0 and p <= x["stop"]) or (side < 0 and p >= x["stop"]):
                    ex = round(min(p, x["stop"]) - 0.01, 2) if side > 0 else round(max(p, x["stop"]) + 0.01, 2)
                    x.update(status="closed", exit=ex, why="stop (simulated)", closed=now().isoformat(timespec="seconds"))
                    log(event="closed", card=x["card"], exit=ex, why="stop (simulated)")
                    continue
                if (side > 0 and p >= x["target"]) or (side < 0 and p <= x["target"]):
                    x.update(status="closed", exit=x["target"], why="target (simulated)",
                             closed=now().isoformat(timespec="seconds"))
                    log(event="closed", card=x["card"], exit=x["target"], why="target (simulated)")
                    continue
            x["best"] = max(x["best"], p) if side > 0 else min(x["best"], p)
            new = cents(x["best"] - side * x["trail_ps"], side, "stop")
            better = (new > x["stop"] + 0.004) if side > 0 else (new < x["stop"] - 0.004)
            room = (new <= p - 0.02) if side > 0 else (new >= p + 0.02)
            if not (better and room):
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
            time.sleep(15)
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
    c = sp.add_parser("close", help="mark a line closed (the check exit or the 15:54 flatten closed it)")
    c.add_argument("--card", required=True)
    c.add_argument("--exit", required=True, type=float)
    c.add_argument("--why", default="signal")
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
                                                     "target", "sim", "status", "exit", "why")}))
    elif a.cmd == "run":
        if alive():
            raise SystemExit("already running")
        run()
    elif a.cmd == "once":
        print("open lines: %d" % one_pass(a.dry))


if __name__ == "__main__":
    main()
