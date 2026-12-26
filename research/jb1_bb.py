"""Card JB-1 (v-qqq-jb1-bb): Jose's Bollinger break on QQQ. Paper line. VERSION 8 (v7 + card flip).

VERSION 8, from Wed 16 Dec 2026 about 14:55 ET (Jose: "I want every strategy trading whenever a trade comes in, and I
don't want one trade blocking another trade", then "Build card flip"): a signal on the OTHER side while JB-1 is open
is no longer ignored. The new side is first checked by the guard (G4/F2 trend gates) and JB-1's own daily loss limit;
if it passes, JB-1's own line is closed at market (trail_watch.py closeline: its own stop leg is cancelled, never
another card's) and the new side is entered as usual. If the new side is blocked, the old line stays with its stop.
A signal on the SAME side while open is still ignored (no stacking). No flip at or after 15:30. Untested: no
backtest of the flip yet (batch to follow after the close). Card research/cards/jb1-v8-flip.json.

VERSION 7, from Wed 16 Dec 2026 (Jose, 15 Dec: "Yes lift the halt tomorrow, run JB-1 v7"): the G4 gate in
trader-desk/desk.py trend_gate (JB1_G4_FROM) lets a long in only above the day's open, above VWAP and with the
5-minute EMA50 rising; shorts the mirror. Card research/cards/jb1-v7-g4.json. Nothing in this script changes.

VERSION 6, from Tue 15 Dec 2026 about 11:50 ET (Jose: "cancel the 3 trades a day and it trades whenever it sees a
signal to trade"): no limit on entries a day. Everything else as version 5 (gate filter F2, one open at a time, no
new entry at or after 15:30, $100 risk, keeper, $750 daily loss limit, flat by 15:54). Tested as NOCAP in batch 112
(failed vs a cap of 3); Jose's decision.

VERSION 5, from Tue 15 Dec 2026 about 11:05 ET (Jose: "Switch JB-1 to J-F2"): JB-1's Rule One filter is F2
(VWAP + 5-minute EMA50) instead of F4, set in trader-desk/desk.py card_filter. The gate blocks a long when F2 or
DAY (or OPEN before 10:30) says DOWN, and a short when one says UP; F2 NEUTRAL does not block. Evidence: batch 114
(research/run_batch114.py, variant J-F2: passed its frozen rule, flagged "could be luck"; v4's J-F2A failed).
The v4 check below is removed; version 4 text is kept as history.

VERSION 4, from Tue 15 Dec 2026 about 11:05 ET (Jose, after the 10:51 long in a falling market was stopped out:
"I told you we only buy when the market is going up, not when it's going down"): a LONG needs F2 UP (QQQ above
VWAP and the 5-minute EMA50 rising) and a SHORT needs F2 DOWN (below VWAP, EMA50 falling), read from
`desk.py trend` just before sending; F2 NEUTRAL or a failed read = no entry. Rule One still applies on top.
Cap stays 3. Untested when switched on: batch 114 (research/run_batch114.py, variant J-F2A) tests this exact rule.

VERSION 3, from Tue 15 Dec 2026 about 10:50 ET (Jose: "take the 1 trade per day off", then "go back to 3
trades"): at most THREE entries a day again, the same as version 1. Nothing else changed. Version 2 below is
kept as history; read "Max 1" as "Max 3" from now on.

VERSION 2, from Tue 15 Dec 2026 (Jose, about 09:10 ET: "Switch JB-1 to cap 1"): at most ONE entry a day
(was 3). Evidence: research/run_batch113.py (CAP1 passed its frozen rule vs CAP3; flagged "could be luck", and the
idea came from batch 112's data). Nothing else changed. Version 1 rules below, with "Max 3" now read as "Max 1".

Rules fixed 10 Dec 2026 13:06 NY, before the first run (Jose: "yes start JB-1 on paper").
Untested: a two-year test of these exact rules follows after the close.

Data: QQQ 1-minute bars, Alpaca IEX. Bollinger Bands 20 closes, 2 population std.
Short: a closed 1-min bar closes below the lower band AND the middle band is below
       the previous bar's middle band (falling). Enter at market right after that bar.
Long:  a closed bar closes above the upper band AND the middle band is rising.
Stop:  middle band at the signal bar +/- 0.10, but never more than 0.25% from the
       reference price (last trade just before sending).
Target: 2 x risk from the reference price.
Size 74 shares. Bracket order (stop and target legs). Max 1 entry a day (v2; was 3), one open
at a time, no new entries at or after 15:30, flat by 15:54 (desk flatten).
Against another card's open line it trades through the keeper's per-card book (16 Dec 2026), not blocked. $750 daily loss limit:
(JB-1's OWN loss so far today, from the keeper, per card since 16 Dec ~14:30 ET) + (this trade's risk) <= $750.
Every entry goes through desk.py guard yes / guard check before it is sent.
"""
import datetime as dt
import json
import os
import statistics as st
import subprocess
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
CARD = "v-qqq-jb1-bb"
SYM = "QQQ"
QTY = 74
MAX_ENTRIES = None  # v6, 15 Dec 2026: no daily cap (v3-v5 were 3, v2 was 1, v1 was 3)
LAST_ENTRY = "15:30"
STOP_OFF = 0.10
STOP_CAP = 0.0025
DAY_LIMIT = 750.0
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "trader", "desk", "jb1.jsonl")
GUARD = ["python3", os.path.join(ROOT, "trader-desk", "desk.py"), "guard"]
YES = "Yes. Jose 10 Dec 2026 13:06: yes start JB-1 on paper; standing YES from Jose, 7 Dec 2026: you don't need my yes; Yes, all paper lines"
HDR = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder", "Content-Type": "application/json"}
PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2"


sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
import account_lock  # noqa: E402


def http(method, url, body=None):
    no = account_lock.refuse(write=method != "GET") if url.startswith(PAPER) else None
    if no:
        raise RuntimeError(no)
    req = urllib.request.Request(url, method=method, headers=HDR,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read())
        except Exception:
            return {"message": f"HTTP {e.code}"}


def now():
    return dt.datetime.now(NY)


def log(rec):
    rec = {"ts": now().isoformat(timespec="seconds"), "card": CARD, **rec}
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def say(msg):
    print(f"JB-1 {now():%H:%M:%S} {msg}", flush=True)


def bars():
    d = now().date()
    start = dt.datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY).astimezone(dt.timezone.utc)
    b = http("GET", f"{DATA}/stocks/{SYM}/bars?timeframe=1Min&limit=1000&feed=iex"
                    f"&start={start:%Y-%m-%dT%H:%M:%SZ}").get("bars") or []
    t0 = dt.datetime.now(dt.timezone.utc)
    return [x for x in b if dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00"))
            + dt.timedelta(minutes=1) <= t0]


def band(c, i):
    w = c[i - 19:i + 1]
    m = st.mean(w)
    s = st.pstdev(w)
    return m + 2 * s, m, m - 2 * s


def last_price():
    return float(http("GET", f"{DATA}/stocks/{SYM}/trades/latest?feed=iex")["trade"]["p"])


def qqq_qty():
    p = http("GET", f"{PAPER}/positions/{SYM}")
    return float(p.get("qty", 0) or 0)


def day_loss():
    a = http("GET", f"{PAPER}/account")
    return max(0.0, float(a["last_equity"]) - float(a["equity"])), a["cash"]


def f2_read():
    """v4: the F2 read (VWAP + 5-minute EMA50) from desk.py trend. Returns UP, DOWN, NEUTRAL or None."""
    try:
        out = subprocess.run(["python3", os.path.join(ROOT, "trader-desk", "desk.py"), "trend"],
                             capture_output=True, text=True, cwd=ROOT, timeout=60)
        for line in out.stdout.splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[0] == "F2":
                return parts[1]
    except Exception:
        return None
    return None


def guard(cmd, order, price, cash):
    args = GUARD + [cmd, "--card", CARD, "--order", json.dumps(order), "--price", str(price),
                    "--position", "0", "--cash", str(cash)]
    if cmd == "yes":
        args += ["--yes", YES]
    out = subprocess.run(args, capture_output=True, text=True, cwd=ROOT)
    return (out.stdout + out.stderr).strip().splitlines()[-1] if (out.stdout + out.stderr).strip() else ""


# MAJOR'S RULE (Major, Mon 14 Dec 2026 ~09:20 ET, all paper lines): risk $100 a trade at the card's own stop
# (shares = floor(100 / stop distance)), no take-profit leg; at +$200 the keeper (trader-desk/trail_watch.py,
# --mode major) locks +$100 and trails 0.5% behind the best price. JB_RULE=v1 restores the old 74-share bracket.
MAJOR = os.environ.get("JB_RULE", "major") == "major"
TW = ["python3", os.path.join(ROOT, "trader-desk", "trail_watch.py")]


def build_order(side, risk, stop, tgt):
    """(order, qty): Major's oto order with a stop leg only, or the v1 bracket."""
    if MAJOR:
        import math
        qty = int(math.floor(100.0 / risk + 1e-9))
        return {"symbol": SYM, "qty": str(qty), "side": side, "type": "market", "time_in_force": "day",
                "order_class": "oto", "stop_loss": {"stop_price": f"{stop:.2f}"}}, qty
    return {"symbol": SYM, "qty": str(QTY), "side": side, "type": "market", "time_in_force": "day",
            "order_class": "bracket", "take_profit": {"limit_price": f"{tgt:.2f}"},
            "stop_loss": {"stop_price": f"{stop:.2f}"}}, QTY


def after_fill(oid, fill, side, qty, stop):
    """Major's rule: hand the stop leg to the keeper so it locks +$100 at +$200 and trails 0.5%."""
    if not MAJOR:
        return ""
    o = http("GET", f"{PAPER}/orders/{oid}?nested=true")
    leg = next((l.get("id") for l in (o.get("legs") or []) if l.get("type") in ("stop", "stop_limit")), None)
    if not leg or not fill:
        return "keeper NOT registered (no stop leg or fill yet): register by hand"
    r = subprocess.run(TW + ["add", "--mode", "major", "--card", CARD, "--symbol", SYM, "--side",
                             "1" if side == "buy" else "-1", "--qty", str(qty), "--entry", str(fill), "--stop",
                             f"{stop:.2f}", "--stop-order", leg, "--parent", oid], capture_output=True, text=True)
    subprocess.run(TW + ["ensure"], capture_output=True, text=True)
    return "keeper registered" if r.returncode == 0 else "keeper add failed: " + (r.stderr or r.stdout)[-200:]


def card_loss():
    """JB-1's own realised loss today from the keeper (per-card daily loss limit, Jose 16 Dec 2026 ~14:30 ET)."""
    r = subprocess.run(TW + ["cardloss", "--card", CARD, "--risk", "0"], capture_output=True, text=True)
    try:
        return max(0.0, -float(json.loads(r.stdout.strip().splitlines()[-1])["realised_today"]))
    except (ValueError, IndexError, KeyError):
        return DAY_LIMIT  # cannot read it: treat the limit as used, no new entry


def book_mode(side):
    """'book' or 'oto' from the keeper (trail_watch.py mode); None if it cannot be read."""
    if not MAJOR:
        return "oto"
    r = subprocess.run(TW + ["mode", "--symbol", SYM, "--side", "1" if side == "buy" else "-1"],
                       capture_output=True, text=True)
    m = r.stdout.strip()
    return m if m in ("book", "oto") else None


def plan(side, m):
    """(ref, stop, risk, target) for a new JB-1 trade on side, from the middle band m."""
    ref = last_price()
    if side == "sell":
        stop = min(m + STOP_OFF, ref * (1 + STOP_CAP))
        risk = stop - ref
        return ref, stop, risk, ref - 2 * risk
    stop = max(m - STOP_OFF, ref * (1 - STOP_CAP))
    risk = ref - stop
    return ref, stop, risk, ref + 2 * risk


def flip_own(side, m, why):
    """v8 card flip: probe the new side through the guard (yes + check on the oto ticket), then close JB-1's own line
    through the keeper (trail_watch.py closeline). Returns 'closed ...' or the reason the flip did not happen."""
    ref, stop, risk, tgt = plan(side, m)
    if risk <= 0.02:
        return "price already past the new side's stop level"
    _, cash = day_loss()
    order, qn = build_order(side, risk, stop, tgt)
    if card_loss() + risk * qn > DAY_LIMIT:
        return "new side blocked by JB-1's own daily loss limit"
    guard("yes", order, ref, cash)
    g2 = guard("check", order, last_price(), cash)
    if not g2.startswith("OK to send"):
        return "new side blocked by the guard: " + g2[:220]
    r = subprocess.run(TW + ["closeline", "--card", CARD, "--why", "card flip: " + why[:80]], capture_output=True,
                       text=True)
    subprocess.run(TW + ["ensure"], capture_output=True, text=True)
    try:
        rows = [json.loads(x) for x in r.stdout.strip().splitlines() if x.startswith("{")]
    except ValueError:
        rows = []
    done = [x for x in rows if x.get("exit")]
    if not done:
        return "close of the old line FAILED, nothing entered: " + (r.stdout + r.stderr).strip()[-250:]
    return "closed the old line at %s" % done[0]["exit"]


def order_open(oid):
    if MAJOR:
        try:
            st = json.load(open(os.path.join(ROOT, "trader", "desk", "trail_state.json")))
            return any(x.get("parent_id") == oid and x.get("status") == "open" for x in st.get("lines", []))
        except (OSError, ValueError):
            pass
    o = http("GET", f"{PAPER}/orders/{oid}?nested=true")
    if o.get("status") not in ("filled", "partially_filled", "new", "accepted", "pending_new"):
        return False
    legs = o.get("legs") or []
    if any(l.get("status") == "filled" for l in legs) or o.get("status") == "canceled":
        return False
    # closed by hand (legs cancelled, position sold): no leg left working
    if o.get("status") == "filled" and legs and not any(
            l.get("status") in ("new", "held", "accepted", "pending_new", "partially_filled") for l in legs):
        return False
    return True


def main():
    until = sys.argv[1] if len(sys.argv) > 1 else "15:54"
    entries, open_oid, open_side, seen = 0, None, None, None
    if os.path.exists(LOG):
        for line in open(LOG):
            r = json.loads(line)
            if r.get("ts", "").startswith(now().date().isoformat()) and r.get("event") == "entry":
                entries += 1
                open_oid, open_side = r.get("order_id"), r.get("side")
            elif r.get("event") in ("exit", "closed") and r.get("order_id") == open_oid:
                open_oid = None
    say(f"started (v8: v7 + card flip, G4 gate, no daily cap, gate filter F2), entries today {entries}, until {until}")
    while now().strftime("%H:%M") < until:
        try:
            if open_oid and not order_open(open_oid):
                say(f"position closed (bracket or flatten), order {open_oid}")
                log({"event": "closed", "order_id": open_oid})
                open_oid = None
            b = bars()
            if len(b) >= 21 and b[-1]["t"] != seen:
                first = seen is None
                seen = b[-1]["t"]
                c = [x["c"] for x in b]
                u, m, l = band(c, len(c) - 1)
                _, m0, _ = band(c, len(c) - 2)
                x = b[-1]
                side = None
                if x["c"] < l and m < m0:
                    side = "sell"
                elif x["c"] > u and m > m0:
                    side = "buy"
                t = now().strftime("%H:%M")
                if side and not first:
                    why = f"bar close {x['c']} {'below lower' if side == 'sell' else 'above upper'} {l if side == 'sell' else u:.2f}, mid {m:.2f} {'falling' if side == 'sell' else 'rising'}"
                    flip_msg = None
                    if open_oid and open_side == side:
                        say(f"signal {side} ignored: JB-1 already open on this side ({why})")
                    elif open_oid and t >= LAST_ENTRY:
                        say(f"signal {side} ignored: after 15:30, no flip, the {open_side} line keeps its stop ({why})")
                    elif open_oid:
                        # v8 CARD FLIP (Jose, 16 Dec 2026 ~14:50 ET: "Build card flip"): an opposite signal while open
                        # closes JB-1's own line and enters the new side, but only if the new side passes the guard
                        # (trend gates G4/F2) first; if it is blocked, the old line stays with its stop.
                        flip_msg = flip_own(side, m, why)
                        if flip_msg.startswith("closed"):
                            log({"event": "closed", "order_id": open_oid, "why": "card flip"})
                            say(f"FLIP: {flip_msg}; now entering {side} ({why})")
                            open_oid, open_side = None, None
                        else:
                            say(f"signal {side}: flip skipped, {flip_msg}; the {open_side} line keeps its stop ({why})")
                    if open_oid:
                        pass  # kept: same side, after 15:30, or the flip was blocked
                    elif MAX_ENTRIES is not None and entries >= MAX_ENTRIES:
                        say(f"signal {side} ignored: {MAX_ENTRIES} entries used ({why})")
                    elif t >= LAST_ENTRY:
                        say(f"signal {side} ignored: after 15:30 ({why})")
                    else:
                        q = qqq_qty()
                        # Per-card books (Jose, 16 Dec 2026 ~13:58 ET: "fix that the pot isn't shared"): a card
                        # opening against another card goes through the keeper's book instead of being blocked.
                        mode = book_mode(side)
                        if mode is None:
                            say(f"signal {side} skipped: could not read the keeper's book mode ({why})")
                        elif mode != "book" and ((side == "sell" and q > 0) or (side == "buy" and q < 0)):
                            say(f"signal {side} BLOCKED: account holds QQQ {q} the other way ({why})")
                        else:
                            ref = last_price()
                            if side == "sell":
                                stop = min(m + STOP_OFF, ref * (1 + STOP_CAP))
                                risk = stop - ref
                                tgt = ref - 2 * risk
                            else:
                                stop = max(m - STOP_OFF, ref * (1 - STOP_CAP))
                                risk = ref - stop
                                tgt = ref + 2 * risk
                            if risk <= 0.02:
                                say(f"signal {side} skipped: price already past the stop level ({why})")
                            else:
                                _, cash = day_loss()
                                loss = card_loss()  # this card's own loss today (Jose 16 Dec ~14:30: per-card limit)
                                order, qn = build_order(side, risk, stop, tgt)
                                if mode == "book":
                                    order = {k: v for k, v in order.items() if k not in ("order_class", "stop_loss")}
                                if loss + risk * qn > DAY_LIMIT:
                                    say(f"signal {side} BLOCK by JB-1's own daily loss limit: loss {loss:.2f} + risk {risk * qn:.2f} > 750")
                                else:
                                    g1 = guard("yes", order, ref, cash)
                                    g2 = guard("check", order, last_price(), cash)
                                    if not g2.startswith("OK to send"):
                                        say(f"DO NOT SEND from guard: {g2} | {g1}")
                                    elif mode == "book":
                                        r = subprocess.run(TW + ["book", "--card", CARD, "--symbol", SYM, "--side",
                                                                 "1" if side == "buy" else "-1", "--qty", str(qn),
                                                                 "--stop", f"{stop:.2f}"], capture_output=True, text=True)
                                        try:
                                            br = json.loads(r.stdout.strip().splitlines()[-1])
                                        except (ValueError, IndexError):
                                            br = {"ok": False, "errors": [(r.stderr or r.stdout)[-300:]]}
                                        subprocess.run(TW + ["ensure"], capture_output=True, text=True)
                                        if not br.get("ok"):
                                            say(f"REJECTED (book) by Alpaca: {br.get('errors')}")
                                            log({"event": "rejected", "order": order, "message": str(br.get("errors")), "why": why})
                                        else:
                                            entries += 1
                                            open_oid = br["orders"][0]
                                            open_side = side
                                            word = "SOLD SHORT" if side == "sell" else "BOUGHT"
                                            say(f"{word} {br['qty']} QQQ through the book (own line, local stop kept by the keeper), fill {br['fill']} (ref {ref}), stop {stop:.2f}, bank at +$100, risk ${abs(br['fill'] - stop) * br['qty']:.0f}, orders {[i[:8] for i in br['orders']]} | {why}")
                                            log({"event": "entry", "order_id": open_oid, "side": side, "ref": ref,
                                                 "fill": br["fill"], "stop": round(stop, 2), "target": round(tgt, 2),
                                                 "why": why, "bar": t, "book": True})
                                    else:
                                        o = http("POST", f"{PAPER}/orders", order)
                                        if not o.get("id"):
                                            say(f"REJECTED by Alpaca: {o.get('message')}")
                                            log({"event": "rejected", "order": order, "message": o.get("message"), "why": why})
                                        else:
                                            time.sleep(3)
                                            f = http("GET", f"{PAPER}/orders/{o['id']}")
                                            entries += 1
                                            open_oid = o["id"]
                                            open_side = side
                                            word = "SOLD SHORT" if side == "sell" else "BOUGHT"
                                            kp = after_fill(o["id"], f.get("filled_avg_price"), side, qn, stop)
                                            say(f"{word} {qn} QQQ, fill {f.get('filled_avg_price')} (ref {ref}), stop {stop:.2f}, " + ("no target: at +$200 lock +$100, trail 0.5% (" + kp + ")" if MAJOR else f"target {tgt:.2f}") + f", risk ${risk * qn:.0f}, order {o['id'][:8]} | {why}")
                                            log({"event": "entry", "order_id": o["id"], "side": side, "ref": ref,
                                                 "fill": f.get("filled_avg_price"), "stop": round(stop, 2),
                                                 "target": round(tgt, 2), "why": why, "bar": t})
        except Exception as e:
            say(f"error {e}")
        time.sleep(2)  # 15 Dec 2026 ~11:55: was 10 s; a closed bar is seen within about 2 s (Jose: "can you fix it")
    say("ended")


if __name__ == "__main__":
    main()
