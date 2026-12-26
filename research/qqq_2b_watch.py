"""QQQ 2B top watch (third push over the first peak, then failure). SIGNAL ONLY, no orders.

Asked by Jose on 9 Dec 2026 at about 11:09 NY: today's QQQ made a first peak, a choppy
lower second push, and "usually the next peak passes the first peak, and that's when the M
shorting sometimes comes into play". This watch says when that happens. Rules fixed before
the first run:
  Peak 1      The day's high when the watch starts (passed with --peak).
  Overthrow   A completed 1-minute bar whose high is above peak 1.
  2B signal   Within 15 minutes of the first overthrow bar, a completed 1-minute bar CLOSES
              back below peak 1. Signal: short idea at that close, stop 0.10 above the
              overthrow high, first target today's VWAP, second target the neck (--neck).
  Also said   Break of the chop low (--chop-low) on a 1-minute close: lower high confirmed.
              A 1-minute close below VWAP, and a 1-minute close below the neck.
  Expiry      An overthrow that holds above peak 1 for 15 minutes is a real breakout: the
              2B idea is dead for the day (said once).

Card v-qqq-2b-v1 (Jose's yes, 9 Dec 2026 about 11:14 NY: the 2B signal also places a paper
short). With --trade, on the 2B SIGNAL (entries until 15:30 only, one trade a day):
  Order       Sell short 74 QQQ at market, bracket: stop 0.10 above the overthrow high,
              take profit at today's VWAP at the signal bar (target 1). Through desk.py
              guard yes + check; only "OK to send" goes. Paper account only.
  Loss limit  Skipped if the day's account P&L minus the loss at the stop (plus 2 cents a
              share) would pass the daily limit (--day-limit; $1,000 on 9 Dec 2026 only).
  Rejection   If Alpaca rejects it (the account is net long QQQ from other lines), the
              exact message is printed and the trade is SIMULATED at the last price minus
              1 cent; the watch then exits it on the 1-minute bars: stop if a bar's high
              reaches it, target if a bar's low reaches it (stop first if both), else at
              the 15:54 bar's close.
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

NY, UTC = ZoneInfo("America/New_York"), ZoneInfo("UTC")


def bars():
    d = datetime.now(NY)
    start = d.replace(hour=9, minute=30, second=0, microsecond=0).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = urllib.request.Request(
        "https://data.alpaca.markets/v2/stocks/QQQ/bars?timeframe=1Min&start=%s&limit=1000&feed=iex" % start,
        headers={"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
                 "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")})
    with urllib.request.urlopen(r, timeout=20) as f:
        out = []
        for b in json.loads(f.read().decode()).get("bars") or []:
            b["ny"] = datetime.strptime(b["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).astimezone(NY)
            out.append(b)
        return out


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "trader", "desk", "qqq_2b.jsonl")
CARD = "v-qqq-2b-v1"
YES = "Jose, 9 Dec 2026 about 11:14: yes (the QQQ 2B signal also places a paper short, 74 QQQ, stop just above the poke's high)"
QTY = 74
PAPER = "https://paper-api.alpaca.markets/v2"


def api(path, body=None, base=PAPER):
    if base == PAPER:                                # one window = one account (trader-desk/account_lock.py)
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
    r = urllib.request.Request(base + path, data=data, headers=h, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(r, timeout=20) as f:
        return json.loads(f.read().decode())


def log(rec):
    rec["at"] = datetime.now(NY).strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def guard(action, order, price, position):
    cmd = [sys.executable, os.path.join(ROOT, "trader-desk", "desk.py"), "guard", action, "--order",
           json.dumps(order), "--price", str(price), "--position", str(position), "--card", CARD]
    if action == "yes":
        cmd += ["--yes", YES]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    return (p.stdout + p.stderr).strip()


def enter_short(stop, target, limit):
    acct = api("/account")
    day_pl = float(acct["equity"]) - float(acct["last_equity"])
    price = api("/stocks/QQQ/trades/latest?feed=iex", base="https://data.alpaca.markets/v2")["trade"]["p"]
    worst = (stop - price + 0.02) * QTY
    if day_pl - worst < -abs(limit):
        return None, "BLOCKED by the $%d daily loss limit: day %.2f, loss at the stop %.2f" % (abs(limit), day_pl, worst)
    if price >= stop or price <= target:
        return None, "SKIPPED: price %.2f already outside stop %.2f / target %.2f" % (price, stop, target)
    pos = 0.0
    for p in api("/positions"):
        if p["symbol"] == "QQQ":
            pos = float(p["qty"])
    order = {"symbol": "QQQ", "qty": str(QTY), "side": "sell", "type": "market", "time_in_force": "day",
             "order_class": "bracket", "stop_loss": {"stop_price": "%.2f" % stop},
             "take_profit": {"limit_price": "%.2f" % target}}
    guard("yes", order, price, 0)
    chk = guard("check", order, price, 0)
    if not chk.startswith("OK to send"):
        return None, "guard check said: " + chk
    try:
        o = api("/orders", order)
    except urllib.error.HTTPError as e:
        msg = e.read().decode()
        fill = round(price - 0.01, 2)
        log({"kind": "entry", "card": CARD, "simulated": True, "alpaca": msg, "fill": fill, "stop": stop,
             "target": target, "account_qqq_before": pos})
        return {"sim": True, "fill": fill, "stop": stop, "target": target}, (
            "ALPACA REJECTED: %s. SIMULATED short 74 at %.2f (last %.2f minus 1 cent), stop %.2f, target %.2f."
            % (msg, fill, price, stop, target))
    time.sleep(3)
    o2 = api("/orders/" + o["id"])
    log({"kind": "entry", "card": CARD, "simulated": False, "broker_id": o["id"], "fill": o2.get("filled_avg_price"),
         "stop": stop, "target": target, "account_qqq_before": pos})
    return {"sim": False, "id": o["id"]}, "SOLD SHORT 74 QQQ, status %s, fill %s, stop %.2f, target %.2f, order %s" % (
        o2["status"], o2.get("filled_avg_price"), stop, target, o["id"][:8])


def say(m):
    print("QQQ 2B %s %s" % (datetime.now(NY).strftime("%H:%M:%S"), m), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--peak", type=float, required=True)
    ap.add_argument("--neck", type=float, required=True)
    ap.add_argument("--chop-low", type=float, required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", default="15:55")
    ap.add_argument("--trade", action="store_true", help="place the paper short on the 2B signal")
    ap.add_argument("--day-limit", type=float, default=750.0)
    a = ap.parse_args()
    say("watching: peak 1 %.2f, neck %.2f, chop low %.2f. Signal only." % (a.peak, a.neck, a.chop_low))
    seen, said = set(), set()
    over_t, over_hi = None, None
    trade = None
    end = datetime.now(NY).replace(hour=int(a.until[:2]), minute=int(a.until[3:]), second=0)
    while datetime.now(NY) < end:
        try:
            bb = bars()
            now = datetime.now(NY)
            pv = v = 0.0
            for b in bb:
                pv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
                v += b["v"]
                b["vwap"] = pv / v if v else b["c"]
            for b in bb:
                if b["ny"] + timedelta(minutes=1) > now or b["t"] in seen:
                    continue
                seen.add(b["t"])
                hm = b["ny"].strftime("%H:%M")
                if hm < a.since:
                    continue
                if trade and trade.get("sim") and not trade.get("done") and b["ny"] > trade["t"]:
                    ex = None
                    if b["h"] >= trade["stop"]:
                        ex = ("stop", trade["stop"])
                    elif b["l"] <= trade["target"]:
                        ex = ("target", trade["target"])
                    elif hm >= "15:54":
                        ex = ("15:54 close", b["c"])
                    if ex:
                        trade["done"] = True
                        pnl = (trade["fill"] - ex[1]) * QTY - 0.0035 * QTY * 2
                        log({"kind": "exit", "card": CARD, "simulated": True, "bar": hm, "how": ex[0],
                             "price": ex[1], "pnl_usd": round(pnl, 2)})
                        say("2B SHORT EXIT (simulated) %s: %s at %.2f, P&L %+.2f" % (hm, ex[0], ex[1], pnl))
                if b["h"] > a.peak and over_t is None and "dead" not in said:
                    over_t, over_hi = b["ny"], b["h"]
                    say("OVERTHROW %s: high %.2f is above peak 1 %.2f. Watching 15 minutes for a close back below %.2f (2B)."
                        % (hm, b["h"], a.peak, a.peak))
                if over_t is not None:
                    over_hi = max(over_hi, b["h"])
                    if b["c"] < a.peak and b["ny"] - over_t <= timedelta(minutes=15):
                        say("2B SIGNAL %s: closed %.2f back below peak 1 %.2f. Short idea at %.2f, stop %.2f, target 1 VWAP %.2f, target 2 neck %.2f. Signal only, no order."
                            % (hm, b["c"], a.peak, b["c"], over_hi + 0.10, b["vwap"], a.neck))
                        over_t = None
                        said.add("dead")
                        if a.trade and hm <= "15:30" and now - b["ny"] <= timedelta(minutes=3):
                            tr, msg = enter_short(round(over_hi + 0.10, 2), round(b["vwap"], 2), a.day_limit)
                            say(msg)
                            if tr:
                                trade = dict(tr, t=b["ny"])
                    elif b["ny"] - over_t > timedelta(minutes=15):
                        say("BREAKOUT HELD %s: 15 minutes above peak 1 %.2f (high %.2f). 2B idea is off for today."
                            % (hm, a.peak, over_hi))
                        over_t = None
                        said.add("dead")
                if b["c"] < a.chop_low and "chop" not in said:
                    said.add("chop")
                    say("LOWER HIGH CONFIRMED %s: closed %.2f below the chop low %.2f." % (hm, b["c"], a.chop_low))
                if b["c"] < b["vwap"] and "vwap" not in said:
                    said.add("vwap")
                    say("BELOW VWAP %s: closed %.2f under VWAP %.2f." % (hm, b["c"], b["vwap"]))
                if b["c"] < a.neck and "neck" not in said:
                    said.add("neck")
                    say("NECK BROKEN %s: closed %.2f under the neck %.2f." % (hm, b["c"], a.neck))
        except Exception as e:
            say("problem: %r" % (e,))
        time.sleep(30)
    say("stopped")


if __name__ == "__main__":
    main()
