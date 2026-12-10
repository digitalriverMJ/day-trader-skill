"""Jose's exit rule for an open JB band trade (10 Dec 2026 14:38, override on an open trade).

Jose: "we only cancel the position if there's a big breakout ... like 2 strong ... candles.
Those little candles, you can't pull us out of a position just because it touched the line."
Exit a LONG at market only when two strong red candles in a row close, the second below the
lower band. Exit a SHORT only on two strong green candles, the second above the upper band.
Strong candle and bands as in jb2_bb.py. A wide safety stop stays on the broker as a bracket leg.
Usage: python3 jb_close_exit.py <long|short> <entry_order_id> <log_path> [until HH:MM]
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jb1_bb as base  # noqa: E402
import jb2_bb  # noqa: E402

PAPER = "https://paper-api.alpaca.markets/v2"


def say(msg):
    print(f"EXIT-WATCH {base.now():%H:%M:%S} {msg}", flush=True)


def main():
    side, oid, logp = sys.argv[1], sys.argv[2], sys.argv[3]
    until = sys.argv[4] if len(sys.argv) > 4 else "15:54"
    base.LOG = logp
    seen = None
    say(f"watching {side} {oid[:8]}: exit only on 2 strong candles closing beyond the opposite band")
    while base.now().strftime("%H:%M") < until:
        try:
            if not base.order_open(oid):
                say(f"position already closed (bracket or flatten), order {oid[:8]}")
                return
            b = base.bars()
            if len(b) >= 22 and b[-1]["t"] != seen:
                seen = b[-1]["t"]
                c = [x["c"] for x in b]
                n = len(c) - 1
                u, m, l = base.band(c, n)
                s1, s2 = jb2_bb.strong(b, n - 1), jb2_bb.strong(b, n)
                x = b[-1]
                hit = (side == "long" and s1 == "red" and s2 == "red" and x["c"] < l) or \
                      (side == "short" and s1 == "green" and s2 == "green" and x["c"] > u)
                if hit:
                    o = base.http("GET", f"{PAPER}/orders/{oid}?nested=true")
                    for leg in o.get("legs") or []:
                        if leg["status"] in ("new", "held", "accepted", "pending_new"):
                            base.http("DELETE", f"{PAPER}/orders/{leg['id']}")
                    time.sleep(2)
                    q = abs(int(float(o["filled_qty"])))
                    r = base.http("POST", f"{PAPER}/orders", {"symbol": "QQQ", "qty": str(q),
                                  "side": "sell" if side == "long" else "buy", "type": "market",
                                  "time_in_force": "day"})
                    why = f"2 strong {'red' if side == 'long' else 'green'} candles, close {x['c']} vs band {l if side == 'long' else u:.2f}"
                    say(f"EXIT sent {r.get('id', '')[:8]} {r.get('status', r)} | {why}")
                    base.log({"event": "jose_close_exit", "order_id": oid, "exit_order": r.get("id"), "why": why})
                    return
        except Exception as e:  # keep watching
            say(f"error {e}")
        time.sleep(10)
    say("ended")


if __name__ == "__main__":
    main()
