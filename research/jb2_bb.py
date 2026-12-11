"""Card JB-2 (v-qqq-jb2-bb): Jose's two-strong-candle Bollinger break on QQQ. Paper line.

Rules fixed 10 Dec 2026 13:16 NY, before the first run (Jose: "start JB-2 alongside JB-1").
Runs next to JB-1 (research/jb1_bb.py), same data and bands. Untested; a two-year
test of these exact rules follows after the close.

Strong red candle: close < open, body |close - open| >= 60% of its high-low range,
  and its range >= the mean high-low range of the 20 bars before it.
Strong green candle: the same with close > open.
Short: two strong red candles in a row (both closed); the second closes below the lower
  band (BB 20, 2 population std, 1-min closes) and the middle band is falling at that bar.
Long: two strong green candles in a row; the second closes above the upper band and the
  middle band is rising. Enter at market right after the second candle.
Stop: middle band at the signal bar +/- 0.10, never more than 0.25% from the reference price.
Target: +$100 on 74 shares (reference price +/- 100/74).
Size 74. Bracket order. Max 3 entries a day, one open at a time, no new entries at or after
15:30, flat by 15:54 (desk flatten). No entry while the account holds QQQ the other way.
$750 daily loss limit as in JB-1. Every entry goes through desk.py guard yes / guard check.
"""
import json
import os
import statistics as st
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jb1_bb as base  # noqa: E402

base.CARD = "v-qqq-jb2-bb"
base.LOG = os.path.join(base.ROOT, "trader", "desk", "jb2.jsonl")
base.YES = ("Yes. Jose 10 Dec 2026 13:16: start JB-2 alongside JB-1; standing YES from Jose, "
            "7 Dec 2026: you don't need my yes; Yes, all paper lines")
TARGET_USD = 100.0


def say(msg):
    print(f"JB-2 {base.now():%H:%M:%S} {msg}", flush=True)


def strong(b, i):
    x = b[i]
    rg = x["h"] - x["l"]
    if rg <= 0 or i < 20:
        return None
    avg = st.mean(y["h"] - y["l"] for y in b[i - 20:i])
    if abs(x["c"] - x["o"]) >= 0.6 * rg and rg >= avg:
        return "red" if x["c"] < x["o"] else ("green" if x["c"] > x["o"] else None)
    return None


def main():
    until = sys.argv[1] if len(sys.argv) > 1 else "15:54"
    entries, open_oid, seen = 0, None, None
    if os.path.exists(base.LOG):
        for line in open(base.LOG):
            r = json.loads(line)
            if r.get("ts", "").startswith(base.now().date().isoformat()) and r.get("event") == "entry":
                entries += 1
                open_oid = r.get("order_id")
            elif r.get("event") in ("exit", "closed") and r.get("order_id") == open_oid:
                open_oid = None
    say(f"started (rules fixed 13:16), entries today {entries}, until {until}")
    while base.now().strftime("%H:%M") < until:
        try:
            if open_oid and not base.order_open(open_oid):
                say(f"position closed (bracket or flatten), order {open_oid}")
                base.log({"event": "closed", "order_id": open_oid})
                open_oid = None
            b = base.bars()
            if len(b) >= 22 and b[-1]["t"] != seen:
                first = seen is None
                seen = b[-1]["t"]
                c = [x["c"] for x in b]
                n = len(c) - 1
                u, m, l = base.band(c, n)
                _, m0, _ = base.band(c, n - 1)
                s1, s2 = strong(b, n - 1), strong(b, n)
                x = b[-1]
                side = None
                if s1 == "red" and s2 == "red" and x["c"] < l and m < m0:
                    side = "sell"
                elif s1 == "green" and s2 == "green" and x["c"] > u and m > m0:
                    side = "buy"
                t = base.now().strftime("%H:%M")
                if side and not first:
                    why = (f"two strong {'red' if side == 'sell' else 'green'} candles, close {x['c']} "
                           f"{'below lower' if side == 'sell' else 'above upper'} {l if side == 'sell' else u:.2f}, "
                           f"mid {m:.2f} {'falling' if side == 'sell' else 'rising'}")
                    if open_oid:
                        say(f"signal {side} ignored: JB-2 already open ({why})")
                    elif entries >= base.MAX_ENTRIES:
                        say(f"signal {side} ignored: 3 entries used ({why})")
                    elif t >= base.LAST_ENTRY:
                        say(f"signal {side} ignored: after 15:30 ({why})")
                    else:
                        q = base.qqq_qty()
                        if (side == "sell" and q > 0) or (side == "buy" and q < 0):
                            say(f"signal {side} BLOCKED: account holds QQQ {q} the other way ({why})")
                        else:
                            ref = base.last_price()
                            step = TARGET_USD / base.QTY
                            if side == "sell":
                                stop = min(m + base.STOP_OFF, ref * (1 + base.STOP_CAP))
                                risk = stop - ref
                                tgt = ref - step
                            else:
                                stop = max(m - base.STOP_OFF, ref * (1 - base.STOP_CAP))
                                risk = ref - stop
                                tgt = ref + step
                            if risk <= 0.02:
                                say(f"signal {side} skipped: price already past the stop level ({why})")
                            else:
                                loss, cash = base.day_loss()
                                if loss + risk * base.QTY > base.DAY_LIMIT:
                                    say(f"signal {side} BLOCK by daily loss limit: loss {loss:.2f} + risk {risk * base.QTY:.2f} > 750")
                                else:
                                    order = {"symbol": base.SYM, "qty": str(base.QTY), "side": side, "type": "market",
                                             "time_in_force": "day", "order_class": "bracket",
                                             "take_profit": {"limit_price": f"{tgt:.2f}"},
                                             "stop_loss": {"stop_price": f"{stop:.2f}"}}
                                    g1 = base.guard("yes", order, ref, cash)
                                    g2 = base.guard("check", order, base.last_price(), cash)
                                    if not g2.startswith("OK to send"):
                                        say(f"DO NOT SEND from guard: {g2} | {g1}")
                                    else:
                                        o = base.http("POST", f"{base.PAPER}/orders", order)
                                        if not o.get("id"):
                                            say(f"REJECTED by Alpaca: {o.get('message')}")
                                            base.log({"event": "rejected", "order": order, "message": o.get("message"), "why": why})
                                        else:
                                            time.sleep(3)
                                            f = base.http("GET", f"{base.PAPER}/orders/{o['id']}")
                                            entries += 1
                                            open_oid = o["id"]
                                            word = "SOLD SHORT" if side == "sell" else "BOUGHT"
                                            say(f"{word} {base.QTY} QQQ, fill {f.get('filled_avg_price')} (ref {ref}), stop {stop:.2f}, target {tgt:.2f} (+$100), risk ${risk * base.QTY:.0f}, order {o['id'][:8]} | {why}")
                                            base.log({"event": "entry", "order_id": o["id"], "side": side, "ref": ref,
                                                      "fill": f.get("filled_avg_price"), "stop": round(stop, 2),
                                                      "target": round(tgt, 2), "why": why, "bar": t})
        except Exception as e:
            say(f"error {e}")
        time.sleep(10)
    say("ended")


if __name__ == "__main__":
    main()
