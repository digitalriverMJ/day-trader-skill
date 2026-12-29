#!/usr/bin/env python3
"""When does one of window 4's setups count as TESTED, so it may trade more than one share?

Jose, 28 Dec 2026, typed in the desk window: "Use that bar". All four, on live one-share paper trades of that setup:
  1. at least 14 different trading days with a closed trade,
  2. at least 50 closed trades,
  3. at least $1.20 won for every $1 lost,
  4. never more than 15% of the account down from its best point.
Measured as if each trade had risked the planned $100 (its R times $100), because that is the size it would get.
A trade whose R is missing blocks the answer: no guess is made. Backtests and chart practice do not count.

Passing changes nothing by itself: the desk shows Jose the result, and Jose says yes or no. It only reads the trade
table. It applies to window 4 only; windows 1, 2, 3 are frozen and window 6 has its own cards.

  python3 trader-desk/tested_bar.py            every window 4 setup
  python3 trader-desk/tested_bar.py --card ID  one setup (exit 0 only if it meets the bar)
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "trader", "desk", "learn", "trade_table.jsonl")
MIN_DAYS, MIN_TRADES, MIN_PF, MAX_FALL = 14, 50, 1.20, 0.15
RISK, ACCOUNT = 100.0, 100_000.0


def judge(trades):
    """trades: closed trades of ONE setup. Returns (met, facts, reasons it is not met)."""
    trades = sorted(trades, key=lambda t: t["closed"])
    missing = sum(t.get("R") is None for t in trades)
    usd = [t["R"] * RISK for t in trades if t.get("R") is not None]
    won, lost = sum(x for x in usd if x > 0), -sum(x for x in usd if x < 0)
    equity = best = ACCOUNT
    fall = 0.0
    for x in usd:
        equity += x
        best = max(best, equity)
        fall = max(fall, (best - equity) / best)
    days = len({t["day"] for t in trades})
    pf = won / lost if lost else (float("inf") if won else 0.0)
    why = []
    if missing:
        why.append(f"{missing} trade(s) without R: fix the table first")
    if days < MIN_DAYS:
        why.append(f"{days} of {MIN_DAYS} days")
    if len(trades) < MIN_TRADES:
        why.append(f"{len(trades)} of {MIN_TRADES} trades")
    if pf < MIN_PF:
        why.append(f"${pf:.2f} won per $1 lost, needs ${MIN_PF:.2f}")
    if fall > MAX_FALL:
        why.append(f"fell {fall:.1%} from its best point, limit {MAX_FALL:.0%}")
    return not why, dict(days=days, trades=len(trades), pf=pf, fall=fall), why


def main(argv):
    card = argv[argv.index("--card") + 1] if "--card" in argv else None
    groups = {}
    with open(TABLE) as f:
        for line in f:
            t = json.loads(line)
            if t["window"] == "W4" and card in (None, t["card"]):
                groups.setdefault(t["card"], []).append(t)
    if not groups:
        print("NOT TESTED: no live trades" + (f" for {card}" if card else " in window 4") + ". One share only.")
        return 1
    ok = True
    for name, trades in sorted(groups.items()):
        met, _, why = judge(trades)
        ok &= met
        print(f"{name}: " + ("MEETS THE BAR. Show Jose; more than one share only after Jose's yes."
                             if met else "NOT TESTED, one share only: " + "; ".join(why)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
