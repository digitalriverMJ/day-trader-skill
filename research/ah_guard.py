"""After-hours guard for an open QQQ position (Jose 10 Dec 2026 15:47: keep the position open
past the close; close only when Jose says "close for the day").

Outside 9:30-16:00 Alpaca takes only limit orders with extended_hours=true, so bracket stops do
not work. This watches the latest trade every 10 s and, when the take-profit or the safety level
trades, sends a LIMIT sell (long) / buy (short) for the whole position, extended_hours=true, day.
Usage: python3 ah_guard.py <tp> <safety> [until HH:MM, default 20:00] [start HH:MM, default 16:00]
"""
import sys
import time

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import jb1_bb as base  # noqa: E402

PAPER = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets/v2"


def say(m):
    print(f"AH-GUARD {base.now():%H:%M:%S} {m}", flush=True)


def main():
    tp, safety = float(sys.argv[1]), float(sys.argv[2])
    until = sys.argv[3] if len(sys.argv) > 3 else "20:00"
    start = sys.argv[4] if len(sys.argv) > 4 else "16:00"
    say(f"armed from {start} to {until}: take profit {tp}, safety {safety}")
    while base.now().strftime("%H:%M") < start:
        time.sleep(5)
    while base.now().strftime("%H:%M") < until:
        try:
            pos = [p for p in base.http("GET", f"{PAPER}/positions") if p["symbol"] == "QQQ"]
            if not pos:
                say("no QQQ position: done")
                return
            q = int(float(pos[0]["qty"]))
            px = base.http("GET", f"{DATA}/stocks/QQQ/trades/latest?feed=iex")["trade"]["p"]
            hit = None
            if q > 0 and px >= tp:
                hit, lim = "take profit", tp
            elif q > 0 and px <= safety:
                hit, lim = "safety", round(px - 0.10, 2)
            elif q < 0 and px <= tp:
                hit, lim = "take profit", tp
            elif q < 0 and px >= safety:
                hit, lim = "safety", round(px + 0.10, 2)
            if hit:
                for o in base.http("GET", f"{PAPER}/orders?status=open&symbols=QQQ"):
                    base.http("DELETE", f"{PAPER}/orders/{o['id']}")
                time.sleep(1)
                r = base.http("POST", f"{PAPER}/orders", {"symbol": "QQQ", "qty": str(abs(q)),
                              "side": "sell" if q > 0 else "buy", "type": "limit",
                              "limit_price": str(lim), "time_in_force": "day", "extended_hours": True})
                say(f"EXIT {hit}: last {px}, limit {lim}, order {r.get('id', '')[:8]} {r.get('status', r)}")
                return
        except Exception as e:
            say(f"error {e}")
        time.sleep(10)
    say("ended")


if __name__ == "__main__":
    main()
