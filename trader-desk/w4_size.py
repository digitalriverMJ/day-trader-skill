#!/usr/bin/env python3
"""How many shares window 4 may buy or short (Jose's yes, 28 Dec 2026). It places no order.

Two limits, the smaller wins:
  1. The loss at the stop is $100 at most.
  2. All open trades and waiting entries in one direction together are at most half the account, counted as QQQ. TQQQ and
     SQQQ move three times as fast, so they count three times. SQQQ is only counted if held: window 4 never enters it.
The stop comes from the chart and is never moved to fit more shares in. Until a setup passes tested_bar.py and Jose says
yes, the answer is still one share: pass tested=True only then.

  python3 w4_size.py QQQ buy 678.00 677.30 --equity 100000 [--held QQQ:20:678 --held SQQQ:-50:30] [--tested]
--held is SYMBOL:SHARES:PRICE for each open trade and waiting entry, minus for a short.
"""
import argparse
import math

RISK, SHARE = 100.0, 0.5
TIMES = {"QQQ": 1, "TQQQ": 3, "SQQQ": -3}


def size(symbol, side, entry, stop, equity, held=(), tested=False):
    """(shares, why). held: (symbol, signed shares, price) of open trades and waiting entries."""
    if symbol not in ("QQQ", "TQQQ") or side not in ("buy", "short"):       # SQQQ is only counted if held, never entered
        return 0, "only QQQ or TQQQ, buy or short"
    if not all(isinstance(x, (int, float)) and math.isfinite(x) and x > 0 for x in (entry, stop, equity)):
        return 0, "entry, stop and equity must be real prices"
    if (entry - stop) * (1 if side == "buy" else -1) <= 0:
        return 0, "the stop is on the wrong side of the entry"
    way = (1 if side == "buy" else -1) * (1 if TIMES[symbol] > 0 else -1)
    used = 0.0
    for s, n, p in held:
        if s not in TIMES or not math.isfinite(n * p) or p <= 0:
            return 0, "can't count the open trade in %s, so no new entry" % s
        used += max(0.0, n * p * TIMES[s] * way)
    by_risk = math.floor(RISK / abs(entry - stop) + 1e-9)
    by_cap = math.floor(max(0.0, equity * SHARE - used) / (entry * abs(TIMES[symbol])) + 1e-9)
    n = min(by_risk, by_cap)
    why = "the $100 risk" if by_risk <= by_cap else "half the account"
    if n >= 1 and not tested:
        return 1, "one share until tested and Jose says yes (the limits alone would allow %d, set by %s)" % (n, why)
    return n, "limit: %s" % why


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("symbol")
    a.add_argument("side")
    a.add_argument("entry", type=float)
    a.add_argument("stop", type=float)
    a.add_argument("--equity", type=float, required=True)
    a.add_argument("--held", action="append", default=[])
    a.add_argument("--tested", action="store_true")
    z = a.parse_args()
    held = [(s, float(n), float(p)) for s, n, p in (h.split(":") for h in z.held)]
    n, why = size(z.symbol, z.side, z.entry, z.stop, z.equity, held, z.tested)
    print("%d shares, %s" % (n, why))


if __name__ == "__main__":
    main()
