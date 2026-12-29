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
import re
import shlex
import sys
import time
import urllib.error
import urllib.request

PAPER = "https://paper-api.alpaca.markets/v2"
HDR = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder", "Accept": "application/json"}
DESK = "0186L4fPuBkCeaJ7GiFTUTxR"                       # talks and studies; shares window 1's key; never orders
DESKS = {DESK, "0186L4fPvZ69oyd1PB5PkzMN", "0186L4fQRNCDMwiKnDbBJGnL"}               # every desk window; a new desk adds its own session id here
WINDOWS = {
    "0186L4fUBnjgMngiytDHwyrV": ("W1 QQQ TREND WATCHER", "PA3Z6NPEH"),
    "0186L4fU75iLVbnSYzxxWzpf": ("W2 QQQ TREND NO Watcher", "PA3U28DVH"),
    "0186L4fQn3esXSjAx9jbRDZZ": ("W3 QQQ ORIGINAL", "PA3I64VLC"),
    "0186L4fPvZ5vV4BBVNGvV84N": ("W4 Learner", "PA31UCWGG"),
    "0186L4fSMzqfJncMD9oowEBc": ("W5 Mayor Strategies", "PA38KEE0K"),
    "0186L4fQZiycQpeDhujFyXMY": ("W6 EMAS", "PA3WILC1Z"),
    DESK: ("Desk", "PA3Z6NPEH"),
    "0186L4fPvZ69oyd1PB5PkzMN": ("Desk", "PA3Z6NPEH"),
    "0186L4fQRNCDMwiKnDbBJGnL": ("Desk", "PA3Z6NPEH"),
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
    if write and sid in DESKS:
        return "ACCOUNT LOCK: the desk window never sends orders"
    if write and sid and name is None:
        return "ACCOUNT LOCK: this window is not in the table, so it sends nothing. Jose: add it first"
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
# A short list of what a desk window MAY do. Everything else is refused, so a new tool or name cannot slip past.
# It writes only in its record folder in the private repository, writes no program, runs only the programs named here,
# sends nothing to a broker, plans no job for itself, and never talks to window 4 (that is the AI4 manager's work).
# It is a door check: it sees the call, not a mind. Adding a program to MAY_RUN needs Jose's yes and a read of its code.
PROJECT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
PRIVATE = os.path.join(os.path.dirname(PROJECT), "day-trader-desk-files")
RECORD = os.path.join(PRIVATE, "desk")
RECORD_BRANCH = "desk-record"
NOTES = (".md", ".txt", ".json", ".jsonl", ".csv", ".png")
MAY_RUN = ("trader-desk/account_lock.py", "trader-desk/desk_check.py")
MAY_USE = ("cat", "head", "tail", "ls", "grep", "rg", "find", "jq", "wc", "sort", "uniq", "cut", "tr", "diff", "date",
           "echo", "printf", "pwd", "true", "test", "[", "sleep", "stat", "basename", "dirname", "realpath")
GIT_READS = ("status", "log", "diff", "show", "fetch", "pull", "ls-files", "ls-tree", "rev-parse")
TOOLS = r"_(create|update|delete|fire)_trigger$|_send_later$|_(create|archive|unarchive|interrupt)_session$|" \
        r"_(create|update|switch)_environment$|_set_session_(title|tags)$|^(Cron(Create|Delete)|ScheduleWakeup)$"


class Refused(Exception):
    pass


def _no(why):
    raise Refused("DESK LOCK: refused. " + why + " Tell Jose; do not look for another way.")


def _inside(path, folder):
    return path == folder or path.startswith(folder + os.sep)


def check_write(path, cwd, folder=False):
    """Refused unless the path is a note in the desk's record folder."""
    if path in ("/dev/null", "/dev/stdout", "/dev/stderr"):
        return
    if not path or cwd is None or re.search(r"[$`*?\[{]", path):
        _no("The lock cannot tell where '%s' is." % path)
    real = os.path.realpath(os.path.join(cwd, os.path.expanduser(path)))
    if not _inside(real, RECORD):
        _no("%s is not in the desk's record folder (%s). The desk writes nowhere else." % (real, RECORD))
    if not folder and not real.endswith(NOTES):
        _no("The desk writes notes (%s), never a program." % " ".join(NOTES))


def check_git(args, cwd):
    where = cwd
    if args[:1] == ["-C"] and len(args) > 1:
        where, args = os.path.realpath(os.path.join(cwd or PROJECT, args[1])), args[2:]
    cmd, rest = (args + [""])[0], args[1:]
    if any(re.match(r"--(output|upload-pack|receive-pack|exec)", x) or "ext::" in x for x in rest):
        _no("git %s with that option can write or run something." % cmd)
    if cmd in GIT_READS or (cmd == "branch" and all(x in ("-a", "-r", "-v", "-vv", "--show-current") for x in rest)) or (
            cmd == "remote" and rest in ([], ["-v"])):
        return
    if cmd not in ("add", "commit", "push"):
        _no("git %s is not something the desk does." % (cmd or "?"))
    if where is None or not _inside(where, PRIVATE):
        _no("The desk saves only its own record, in the private repository. This one is not it.")
    if cmd == "add":
        for x in rest:
            if x.startswith("-") or not _inside(os.path.realpath(os.path.join(where, x)), RECORD):
                _no("The desk adds only files in its record folder, by name.")
    if cmd == "commit" and any(re.match(r"-[a-zA-Z]*[aoi]|--(all|amend|only|include|author|date)", x) for x in rest
                               if x.startswith("-")):
        _no("The desk commits only what it added, and never changes an old commit.")
    if cmd == "push" and [x for x in rest if x != "-u"] != ["origin", RECORD_BRANCH]:
        _no("The desk pushes with 'git push -u origin %s' and nothing else." % RECORD_BRANCH)


def check_web(cmd, args, cwd):
    """curl and gh api: reading only."""
    text = " ".join(args)
    if re.search(r"(?<![\w-])api\.alpaca\.markets", text, re.I):
        _no("That is the live Alpaca address. Paper only.")
    if cmd == "gh" and args[:1] != ["api"]:
        _no("The desk only reads GitHub, with 'gh api'.")
    how = re.findall(r"(?:^|\s)(?:-[a-zA-Z]*X|--request|--method)[\s=]*[\"']?(\w+)", text)
    if any(x.upper() not in ("GET", "HEAD") for x in how):
        _no("The desk reads and never sends.")
    sends = r"-[a-zA-Z]*[fF]|--(field|raw-field|input)" if cmd == "gh" else r"-[a-zA-Z]*[dFTK]|--(data|json|form|upload|config)"
    if any(re.match(sends, x) for x in args):
        _no("The desk reads and never sends.")
    for i, x in enumerate(args if cmd == "curl" else []):
        if re.match(r"--(output|dump|cookie-jar|trace|stderr|remote-name|create-dirs|etag-save)|-[a-zA-Z]*[oOcDJ]", x):
            if not (re.fullmatch(r"-[a-zA-Z]*o", x) and i + 1 < len(args)):
                _no("curl may save only with '-o FILE' into the record folder.")
            check_write(args[i + 1], cwd)


def check_one(words, cwd):
    """One simple command, already split in words. Returns the folder the next command runs in."""
    if not words:
        return cwd
    cmd, args = words[0], words[1:]
    if cmd == "cd":
        to = args[0] if args else "~"
        return None if "$" in to or to.startswith("-") or cwd is None else os.path.realpath(
            os.path.join(cwd, os.path.expanduser(to)))
    if cmd == "git":
        check_git(args, cwd)
    elif cmd in ("curl", "gh"):
        check_web(cmd, args, cwd)
    elif cmd in ("mkdir", "touch", "tee", "rm", "cp", "mv"):
        plain = [x for x in args if not x.startswith("-")]
        if any(x not in ("-p", "-a", "-f", "-n", "-v") for x in args if x.startswith("-")):
            _no("%s with that option is not for the desk." % cmd)
        for x in plain[1:] if cmd == "cp" else plain:
            check_write(x, cwd, folder=cmd in ("mkdir", "cp", "mv"))
        if cmd in ("cp", "mv") and any(not x.endswith(NOTES) for x in plain[:-1]):
            _no("The desk copies and moves notes, never a program.")
    elif cmd in ("python3", "python"):
        script = os.path.realpath(os.path.join(cwd or PROJECT, args[0])) if args else ""
        if script not in [os.path.join(PROJECT, x) for x in MAY_RUN]:
            _no("The desk runs only these programs: %s." % ", ".join(MAY_RUN))
    elif cmd not in MAY_USE:
        _no("'%s' is not on the desk's list." % cmd)
    if cmd == "find" and any(re.match(r"-(exec|ok|delete|fprint|fls)", x) for x in args):
        _no("find may only look.")
    if cmd == "sort" and any(re.match(r"-[a-zA-Z]*o|--(output|compress)", x) for x in args):
        _no("sort may only print.")
    if cmd == "rg" and any(re.match(r"--(pre|hostname-bin)", x) for x in args):
        _no("rg may only look.")
    if cmd == "uniq" and len([x for x in args if not x.startswith("-")]) > 1:
        _no("uniq may only print.")
    return cwd


def check_shell(command, cwd):
    out, wait, quoted = [], None, True
    for line in command.replace("\\\n", " ").split("\n"):    # here-documents are text, unless the shell would run inside
        if wait is not None:
            if line.strip() == wait:
                wait = None
            elif not quoted and re.search(r"\$\(|`", line):
                _no("Quote the end word of that text (<<'END'), so nothing in it can run.")
            continue
        out.append(line)
        m = re.findall(r"(?<!<)<<-?[ \t]*(['\"]?)([\w-]+)", line)
        if len(m) > 1:
            _no("One piece of text at a time.")
        if m:
            quoted, wait = bool(m[0][0]), m[0][1]
    text = "\n".join(out)
    if re.search(r"""\$\(|`|[<>]\(|\$\{|\$'|['"]\s*[<>]+\s*['"]|\\[<>]""", text):
        _no("No command inside another command. Run them one by one.")
    lex = shlex.shlex(re.sub(r"^[ \t]*#[^\n]*", "", text, flags=re.M), posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    try:
        words = list(lex) + [";"]
    except ValueError as e:
        _no("The lock could not read that command (%s)." % e)
    one, i = [], 0
    while i < len(words):
        w = words[i]
        i += 1
        if "\n" in w and not w.strip("();<>|&\n"):
            w = w.replace("\n", "") or ";"
        if not w or w.strip("();<>|&\n"):
            one.append(w)
        elif re.fullmatch(r"&?>>?&?|>\||<|<<-?|<<<", w):       # a redirect: the next word is its target
            to = words[i] if i < len(words) else ""
            i += 1
            if ">" in w:
                if one and one[-1].isdigit():
                    one.pop()
                if not (w == ">&" and re.fullmatch(r"\d+|-", to)):
                    check_write(to, cwd)
        elif re.fullmatch(r";+|\||&&|\|\|", w):
            cwd = check_one(one, cwd)
            one = []
        else:
            _no("The lock does not know '%s'. Keep the command simple." % w.strip())


def check_message(args):
    """The desk talks to the trading windows and the first desk. Not to window 4, not to a window nobody listed."""
    to = str(args.get("session_id") or args.get("to") or "")
    name = WINDOWS.get(to.split("_")[-1], ("",))[0]
    if to not in ("@parent", "parent") and (not name or name.startswith("W4")):
        _no("The desk does not write to that window. Window 4 is reached through its manager.")


def desk_tool_refuse(call):
    """None when a desk window may make this tool call, else the reason. call: the hook's own JSON."""
    try:
        tool, args = call["tool_name"], call["tool_input"]
        cwd = os.path.realpath(call.get("cwd") or os.getcwd())
        if tool == "Bash":
            check_shell(args["command"], cwd)
        elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            check_write(args.get("file_path") or args["notebook_path"], cwd)
        elif re.search(TOOLS, tool):
            _no("Jobs, windows and settings are Jose's. The desk does not change them.")
        elif tool.endswith("__send_message"):
            check_message(args)
    except Refused as e:
        return str(e)
    except Exception as e:                               # the desk's lock fails closed
        return "DESK LOCK: refused. The lock could not read this call (%s: %s). Tell Jose." % (type(e).__name__, e)
    return None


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
