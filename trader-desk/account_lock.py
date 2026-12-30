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
  python3 trader-desk/account_lock.py --desk-tool   exit 2 (blocked) when a desk window may not do this; other windows pass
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
# Every desk window. The known cost: a window that can push this branch could add a line to these two tables, and one
# that listed itself in WINDOWS as window 1 could order. So: one new desk at a time, on Jose's word, dated here.
DESKS = {DESK,                                           # the original desk
         "0186L4fPvZ69oyd1PB5PkzMN",                     # 29 Dec 2026, failed, to be erased by Jose
         "0186L4fQRNCDMwiKnDbBJGnL",                     # 29 Dec 2026, version three, used to build the lock, resting
         "0186L4fSVH9BA9tfqTXG6A9J"}                     # 29 Dec 2026, THE DESK, opened fresh on Jose's word
# The same ids stand a second time in .claude/settings.json: those windows skip the AI4 lock. AI4 and its manager must never
# be on that list, and nobody may be on it who is not in this table. tests/test_account_lock.py checks both.
WINDOWS = {
    "0186L4fUBnjgMngiytDHwyrV": ("W1 QQQ TREND WATCHER", "PA3Z6NPEH"),
    "0186L4fU75iLVbnSYzxxWzpf": ("W2 QQQ TREND NO Watcher", "PA3U28DVH"),
    "0186L4fQn3esXSjAx9jbRDZZ": ("W3 QQQ ORIGINAL", "PA3I64VLC"),
    "0186L4fSMzqfJncMD9oowEBc": ("W5 Mayor Strategies", "PA38KEE0K"),
    "0186L4fQZiycQpeDhujFyXMY": ("W6 EMAS", "PA3WILC1Z"),
    DESK: ("Desk", "PA3Z6NPEH"),
    "0186L4fPvZ69oyd1PB5PkzMN": ("Desk", "PA3Z6NPEH"),
    "0186L4fQRNCDMwiKnDbBJGnL": ("Desk", "PA3Z6NPEH"),
    "0186L4fSVH9BA9tfqTXG6A9J": ("Desk", "PA3Z6NPEH"),
}
# Window 4's paper account belongs to AI4 now; the two old learner windows lost it (29 Dec 2026).
AI4, MANAGER, AI4_ACCOUNT = "W4 AI4", "AI4's manager", "PA31UCWGG"
WINDOWS.update({                                         # opened 29 Dec 2026 on the owner's word; these two stand here and nowhere else
    "0186L4fRBxKjY5hK6NHZkGpW": (AI4, AI4_ACCOUNT),
    "0186L4fTtg6MMR3Epz8C6UFp": (MANAGER, AI4_ACCOUNT),
})
KEEP_S = 10                                              # reads: a good answer is trusted this long
_ok_at = 0.0


def window():
    """(session id, window name, its account); the name is None for a window that is not in the table. Outside the
    cloud (no id) it is window 1's account; a cloud window that is not in the table has none."""
    sid = (os.environ.get("CLAUDE_CODE_REMOTE_SESSION_ID") or "").split("_")[-1]
    name, acct = WINDOWS.get(sid, (None, None if sid else "PA3Z6NPEH"))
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
    if write and sid in DESKS:
        return "ACCOUNT LOCK: the desk window never sends orders"
    if write and name == MANAGER:
        return "ACCOUNT LOCK: AI4's manager never sends orders"
    if sid and name is None:
        return "ACCOUNT LOCK: this window is not in the table, so it reads and sends nothing. Jose: add it first"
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
    sid, name, _ = window()
    if not sid or (name or "").startswith("W1 "):
        return None
    return "ACCOUNT LOCK: the Alpaca connector reaches window 1's account, so %s may not order, cancel or close " \
           "through it. Use this window's own program." % (name or "a window that is not in the table")


# ---------------------------------------------------------------- the desk's rules (Jose, 29 Dec 2026)
# Everything a desk window may do is named here, exactly. All else is refused: no name patterns and no shell.
# It is a door check: it sees the call, not a mind. A new line here needs Jose's yes.
# .claude/settings.json asks this for every tool a desk window uses, and refuses when this file breaks or is slow.
PROJECT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
PRIVATE = os.path.join(os.path.dirname(PROJECT), "day-trader-desk-files")
RECORD = os.path.join(PRIVATE, "desk")                    # the only folder it writes in; desk_save.py saves it
PAGE = os.path.join(PROJECT, "trader-desk", "DESK_JOB_V3.md")
NOTES = (".md", ".txt", ".csv", ".jsonl")
COMMANDS = ("python3 trader-desk/desk_check.py", "python3 trader-desk/desk_save.py",
            "git pull origin claude/tender-ride-ld9ud0",
            "python3 ai4/second.py watch")                # the clock: who is silent. It only looks (Jose, 29 Dec 2026)
TOOLS = ("ToolSearch", "ReadNotifications", "AskUserQuestion", "WrapUp")
REMOTE = "mcp__claude-code-remote__"


def desk_tool_refuse(call):
    """None when a desk window may make this tool call, else the reason. call: the hook's own JSON."""
    no = "DESK LOCK: refused. %s Tell Jose; do not look for another way."
    try:
        tool, args = call["tool_name"], call["tool_input"]
        if tool in TOOLS:
            return None
        if tool == "Bash":
            if args["command"] in COMMANDS and os.path.realpath(call["cwd"]) == PROJECT:
                return None
            return no % ("The desk runs only these, in the project folder: %s." % "; ".join(COMMANDS))
        if tool in ("Read", "Write", "Edit"):
            path = os.path.realpath(os.path.join(call["cwd"], args["file_path"]))
            if tool == "Read" and path == PAGE:
                return None
            if not path.startswith(RECORD + os.sep) or not path.endswith(NOTES):
                return no % "The desk reads its page and its record, and writes notes in its record (%s)." % RECORD
            if tool != "Read" and not os.path.isdir(os.path.join(PRIVATE, ".git")):
                return no % "The record folder is not connected yet. Run desk_save.py first."
            return None
        if tool in (REMOTE + "list_events", REMOTE + "send_message"):
            to = str(args.get("session_id") or "")
            name = WINDOWS.get(to[len("session_"):], ("W4",))[0] if to.startswith("session_") else "W4"
            if not name.startswith("W4") and name != AI4 and not args.get("to") and not args.get("attachments"):
                return None
            return no % "The desk reads and writes only to the windows on its page. Window 4 goes through its manager."
        return no % ("%s is not on the desk's list." % tool)
    except Exception as e:                               # the desk's lock fails closed
        return no % ("The lock could not read this call (%s)." % type(e).__name__)


def main():
    if "--desk-tool" in sys.argv[1:]:
        if window()[0] not in DESKS:
            return 0
        try:
            call = json.load(sys.stdin)
        except ValueError:
            call = None
        no = desk_tool_refuse(call)
        if no:
            print(no, file=sys.stderr)
        return 2 if no else 0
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
