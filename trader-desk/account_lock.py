#!/usr/bin/env python3
"""ACCOUNT LOCK: one window = one paper account, checked at Alpaca before anything is sent (Jose, 26 Dec 2026: "fix all
windows and audit all windows are independent of each other").

Why: on 26 Dec window 4's keys were saved in the environment window 1 uses. Window 1's keeper, JB-1 and half-hour
tickets had no account check of their own, so on Monday they would have traded window 4's account.

How: every cloud window has a fixed session id, given by the platform. The table below says which account belongs to it.
Before an order, a cancel or a stop change, the account number is read fresh from Alpaca. Another account, or one that
cannot be read: refused. Reads (positions, orders) are refused too when the account is known to be another one, so the
keeper can never mistake an empty foreign account for its own trades being closed. It changes no signal, size, stop,
take or schedule: with the right key nothing is different.

The Alpaca CONNECTOR is a second road with its own key, and every window shares it: it reaches window 1's account. So
its order tools are blocked in every cloud window but window 1 (.claude/settings.json runs --connector before them).

  python3 trader-desk/account_lock.py               which window this is, which account its key reaches, OK or WRONG
  python3 trader-desk/account_lock.py --connector   exit 2 (blocked) when this window may not order by the connector
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

PAPER = "https://paper-api.alpaca.markets/v2"
HDR = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder", "Accept": "application/json"}
DESK = "0186L4fPuBkCeaJ7GiFTUTxR"                       # talks and studies; shares window 1's key; never orders
WINDOWS = {
    "0186L4fUBnjgMngiytDHwyrV": ("W1 QQQ TREND WATCHER", "PA3Z6NPEH"),
    "0186L4fU75iLVbnSYzxxWzpf": ("W2 QQQ TREND NO Watcher", "PA3U28DVH"),
    "0186L4fQn3esXSjAx9jbRDZZ": ("W3 QQQ ORIGINAL", "PA3I64VLC"),
    "0186L4fPvZ5vV4BBVNGvV84N": ("W4 Learner", "PA31UCWGG"),
    "0186L4fSMzqfJncMD9oowEBc": ("W5 Mayor Strategies", "PA38KEE0K"),
    "0186L4fQZiycQpeDhujFyXMY": ("W6 EMAS", "PA3WILC1Z"),
    DESK: ("Desk", "PA3Z6NPEH"),
}
KEEP_S = 10                                              # reads: a good answer is trusted this long
_ok_at = 0.0


def window():
    """(session id, window name, its account); the name is None outside the cloud windows (then window 1's account)."""
    sid = (os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID") or "").split("_")[-1]
    name, acct = WINDOWS.get(sid, (None, "PA3Z6NPEH"))
    return sid, name, acct


def read_account():
    """The account number this process's key reaches, or None if it cannot be read (three tries)."""
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(PAPER + "/account", headers=HDR), timeout=10) as r:
                n = json.load(r).get("account_number")
                if n:
                    return n
        except (OSError, ValueError) as e:
            if getattr(e, "code", 0) in (401, 403):
                return None
        time.sleep(0.5 * (i + 1))
    return None


def refuse(write=True):
    """None when the call may go; otherwise the reason it may not."""
    global _ok_at
    sid, name, want = window()
    if write and sid == DESK:
        return "ACCOUNT LOCK: the desk window never sends orders"
    if not write and time.time() - _ok_at < KEEP_S:
        return None
    seen = read_account()
    if seen == want:
        _ok_at = time.time()
        return None
    _ok_at = 0.0
    if seen is None:
        return "ACCOUNT LOCK: the account number could not be read, so nothing is sent" if write else None
    return "ACCOUNT LOCK: this key reaches %s, but %s owns %s. Nothing sent. Jose: check the keys in this window's " \
           "environment" % (seen, name or "this tool (window 1)", want)


def connector_refuse():
    """None when this window may send orders through the shared Alpaca connector (window 1 only), else the reason."""
    _, name, _ = window()
    if name is None or name.startswith("W1 "):
        return None
    return "ACCOUNT LOCK: the Alpaca connector reaches window 1's account, so %s may not order, cancel or close " \
           "through it. Use this window's own program." % name


def main():
    if "--connector" in sys.argv[1:]:
        no = connector_refuse()
        if no:
            print(no, file=sys.stderr)
        return 2 if no else 0
    sid, name, want = window()
    seen = read_account()
    print("%s | must be %s | the key reaches %s | %s" % (name or "unknown window", want, seen or "nothing (no answer or key "
          "refused)", "OK" if seen == want else "WRONG: do not trade"))
    return 0 if seen == want else 2


if __name__ == "__main__":
    sys.exit(main())
