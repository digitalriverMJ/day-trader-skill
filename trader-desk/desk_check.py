#!/usr/bin/env python3
"""DESK CHECK: what this window's paper account holds right now. It only reads (Jose, 29 Dec 2026: one small read-only
check for the desk). It has no way to send, change or cancel an order.

The desk's key opens window 1's account only. For the other windows the desk uses each window's own report.

Usage: desk_check.py     exit code 0 flat, 1 something is open, 2 could not read"""
import datetime as dt
import json
import sys
import urllib.request
from zoneinfo import ZoneInfo

import account_lock as lock


def read(path):
    with urllib.request.urlopen(urllib.request.Request(lock.PAPER + path, headers=lock.HDR), timeout=10) as r:
        return json.load(r)


def main():
    now = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%a %d %b %H:%M:%S ET")
    try:
        acct, held, orders = read("/account"), read("/positions"), read("/orders?status=open&limit=500")
        day = float(acct["equity"]) - float(acct["last_equity"])
    except (OSError, ValueError, KeyError) as e:
        print("%s | NOT CHECKED: the account could not be read (%s)" % (now, e))
        return 2
    print("%s | account %s | day %+.2f" % (now, acct["account_number"], day))
    for p in held:
        print("  holds %s %s at %s, now %s, open result %s" % (p["qty"], p["symbol"], p["avg_entry_price"],
                                                              p["current_price"], p["unrealized_pl"]))
    for o in orders:
        print("  open order: %s %s %s, %s, stop %s, limit %s" % (o["side"], o["qty"], o["symbol"], o["type"],
                                                                o["stop_price"], o["limit_price"]))
    print("  FLAT, no open orders" if not held and not orders else "  NOT FLAT")
    return 1 if held or orders else 0


if __name__ == "__main__":
    sys.exit(main())
