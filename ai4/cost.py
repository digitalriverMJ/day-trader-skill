"""What this window has used today, in dollars at list price, counted from its own session files. An estimate, not a bill.
Each window has its own machine, so every session file here is this window's.
  python3 ai4/cost.py"""
import datetime as D
import glob
import json
import os
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import record  # noqa: E402

NY = ZoneInfo("America/New_York")
FILES = "/root/.claude/projects/*/**/*.jsonl"
PRICE = dict(input_tokens=4, cache_read_input_tokens=.2, output_tokens=20, ephemeral_1h_input_tokens=8, ephemeral_5m_input_tokens=5)
KNOWN = "opus-5"                                            # another model is counted five times, so it can never be missed
LONG = D.datetime.now(NY).strftime("%Y-%m-%dT%H:%M") < "2026-12-30T04:50"   # "you can use now to 4:50 a.m." (the owner, 30 Dec 2026). $25 stays as a brake on a runaway
WORK, TRADE = (25.0, 25.0) if LONG else (6.5, 8.0)                                      # AI4's share of the $10; the manager stops at $2.00


def spent(files=None, now=None):
    today = record.day(now)
    start = D.datetime(today.year, today.month, today.day, 6, tzinfo=NY)
    seen, paths = {}, glob.glob(files or FILES, recursive=True)
    if not paths:                                          # nothing to count is not the same as nothing used
        raise RuntimeError("the cost can't be counted: no session files found")
    for path in paths:
        if os.path.getmtime(path) < start.timestamp():
            continue
        for line in open(path, errors="replace"):
            if '"usage"' not in line:
                continue
            try:
                r = json.loads(line)
                m = r.get("message") or {}
                if m.get("usage") and D.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00")) >= start:
                    seen[m.get("id")] = (str(m.get("model")), m["usage"])
            except (ValueError, KeyError, AttributeError):
                continue
    total = 0
    for model, u in seen.values():
        flat = {**u, **(u.get("cache_creation") or {})}
        total += sum((flat.get(k) or 0) * p for k, p in PRICE.items()) / 1e6 * (1 if KNOWN in model else 5)
    return total


if __name__ == "__main__":
    x = spent()
    print("used today: about $%.2f. No new lessons, ideas or tests from $%.2f; no new looks or trades from $%.2f." % (x, WORK, TRADE))
    sys.exit(0)
