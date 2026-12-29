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
import glob
import json
import os
import re
import shlex
import subprocess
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


# ---------------------------------------------------------------- the desk's rules (Jose, 29 Dec 2026)
# A door check on the desk's Write, Edit and Bash calls. It sees the call, not what a program does once it runs.
PROJECT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
LEASH = ("CLAUDE.md", "trader-desk/DESK_JOB.md", "trader-desk/account_lock.py", ".claude")
OTHERS = re.compile(r"(research|trader-desk/(\w+_)?cards)(/|$)|trader-desk/MAJOR_RULE\.md$")
LIVE = re.compile(r"(?<![\w-])api\.alpaca\.markets", re.I)
BROKER = re.compile(r"trader-broker|\bbroker\.py\b", re.I)
SENDS = re.compile(r"""["'](POST|DELETE|PATCH|PUT)["']|requests\.(post|delete|patch|put)\b""")
ORDERS = re.compile(r"/orders|/positions|\balpaca\.markets")
WRITES = re.compile(r"""open\([^)]*,\s*(mode\s*=\s*)?["'][rb]*[wax+]|write_text|write_bytes|\.(replace|rename|remove|unlink)\(|"""
                    r"shutil\.|writeFile|appendFile")
MAY_RUN = ("trader-desk/desk.py", "trader-desk/account_lock.py")
SHELLS = ("bash", "sh", "zsh", "dash")
RUNNERS = SHELLS + ("python", "python3", "py", "node", "perl", "ruby")
WRAPPERS = ("sudo", "env", "nohup", "time", "timeout", "command", "exec", "nice", "stdbuf", "setsid", "xargs", "then", "do",
            "else", "if", "while", "until", "!", "{")
HISTORY = ("reset", "rebase", "tag", "remote", "filter-branch", "update-ref")


class Refused(Exception):
    pass


def _no(why):
    raise Refused("DESK LOCK: refused. " + why + " Tell Jose; do not look for another way.")


def _rel(real):
    return os.path.relpath(real, PROJECT)


def _find(path, cwd):
    return os.path.realpath(os.path.join(cwd, os.path.expanduser(path)))


def check_write(path, cwd, takes_away=False):
    """Raise Refused when the desk may not write here. takes_away: a move or a delete, so a parent folder counts too."""
    if path in ("/dev/null", "/dev/stdout", "/dev/stderr"):
        return
    if cwd is None or "$" in path or "`" in path:
        _no("The lock cannot tell where '%s' is." % path)
    for one in glob.glob(os.path.join(cwd, os.path.expanduser(path))) or [path]:
        real = _find(one, cwd)
        rel = _rel(real)
        if rel == ".." or rel.startswith("../"):
            _no("The desk writes inside the project and nowhere else, not in %s." % real)
        if rel == ".git" or rel.startswith(".git/"):
            _no("The desk leaves the git history alone.")
        if any(rel == x or rel.startswith(x + "/") or (takes_away and (rel == "." or x.startswith(rel + "/")))
               for x in LEASH):
            _no("%s is the desk's own leash: read yes, write no." % rel)
        if OTHERS.match(rel) or (rel not in MAY_RUN and rel.startswith("trader-desk/") and sends_orders(real)):
            _no("%s belongs to another window. The desk watches and reports, it never edits." % rel)


def sends_orders(path, seen=None):
    """True when this program, or a project program it imports, can place, change or cancel an order."""
    seen = set() if seen is None else seen
    if path in seen or _rel(path) in MAY_RUN or not os.path.isfile(path):
        return False
    seen.add(path)
    try:
        with open(path, errors="replace") as f:
            text = f.read(2000000)
    except OSError:
        return False
    return text_sends(text, os.path.dirname(path), seen)


def text_sends(text, folder, seen=None):
    if SENDS.search(text) and ORDERS.search(text):
        return True
    seen = set() if seen is None else seen
    for names in re.findall(r"^[ \t]*(?:import|from)[ \t]+([\w., \t]+)", text.replace(";", "\n"), re.M):
        for name in re.split(r"\s+import\b|,", names):
            name = (name.split() or [""])[0].replace(".", "/") + ".py"
            for d in (folder, os.path.join(PROJECT, "trader-desk"), os.path.join(PROJECT, "research"),
                      os.path.join(PROJECT, "research", "learner")):
                if sends_orders(os.path.realpath(os.path.join(d, name)), seen):
                    return True
    return False


def check_program(text, cwd):
    """A program written inside the command itself."""
    if text_sends(text, cwd or PROJECT):
        _no("That program can place, change or cancel an order, and the desk never does.")
    if WRITES.search(text) and re.search(r"CLAUDE\.md|DESK_JOB\.md|account_lock\.py|\.claude\b", text):
        _no("That program writes to the desk's own leash.")


def check_git(args, cwd):
    where = cwd
    while args and args[0].startswith("-"):
        if args[0] in ("-C", "-c", "--git-dir", "--work-tree") and len(args) > 1:
            if args[0] != "-c":
                where = _find(args[1], cwd or PROJECT)
            args = args[1:]
        args = args[1:]
    if not args:
        return
    cmd, rest = args[0], args[1:]
    if cmd in HISTORY:
        _no("git %s: the desk leaves the git history alone." % cmd)
    if cmd in ("add", "commit", "push", "merge", "checkout", "switch", "restore", "rm", "mv", "clean", "apply", "stash"):
        rel = "../" if where is None else _rel(where) + "/"
        if rel.startswith("../"):
            _no("That is another repository. The desk works inside the project and nowhere else.")
    if cmd == "branch" and any(re.match(r"-[a-zA-Z]*[dDmMf]|--(delete|move|force)", x) for x in rest):
        _no("The desk deletes, moves and forces no branch.")
    if cmd in ("checkout", "restore", "rm", "mv"):
        for x in rest:
            if not x.startswith("-") and os.path.exists(_find(x, where)):
                check_write(x, where, takes_away=True)
    if cmd == "push":
        if any(re.match(r"--(force|delete|tags|follow-tags|mirror|all|prune)|-[a-zA-Z]*[fd]", x) for x in rest):
            _no("The desk pushes with no force, no tags and no deletes.")
        names = [x for x in rest if not x.startswith("-")]
        here = subprocess.run(["git", "-C", where, "branch", "--show-current"], capture_output=True, text=True,
                              timeout=5).stdout.strip()
        good = (here, "HEAD", here + ":" + here, "HEAD:" + here, "refs/heads/" + here)
        if not here or here in ("main", "master") or (names and names[0] != "origin") or any(
                x not in good for x in names[1:]):
            _no("The desk pushes only the branch it is sitting on, to origin, and never main.")


def check_one(words, cwd):
    """One simple command, already split in words. Returns the folder the next command runs in."""
    while words and (re.match(r"\w+=", words[0]) or os.path.basename(words[0]) in WRAPPERS):
        wrapped = os.path.basename(words[0]) in WRAPPERS
        words = words[1:]
        while wrapped and words and re.match(r"-|\d+[smh]?$", words[0]):
            words = words[1:]
    if not words:
        return cwd
    cmd, args = os.path.basename(words[0]), words[1:]
    plain = [x for x in args if not x.startswith("-")]
    flags = "".join(x[1:] for x in args if re.match(r"-[a-zA-Z]+$", x))
    if cmd == "cd":
        to = plain[0] if plain else "~"
        return None if "$" in to or to == "-" or cwd is None else _find(to, cwd)
    if cmd == "eval":
        check_shell(" ".join(args), cwd)
    elif cmd == "git":
        check_git(args, cwd)
    elif cmd == "rm":
        if (re.search("[rR]", flags) or "--recursive" in args) and ("f" in flags or "--force" in args):
            _no("rm -rf is not for the desk.")
        for x in plain:
            check_write(x, cwd, takes_away=True)
    elif cmd in ("cp", "mv", "ln", "install", "rsync"):
        to = [a for f, a in zip(args, args[1:]) if f in ("-t", "--target-directory")] or plain[-1:]
        for d in to:
            check_write(d, cwd)
            if cwd and os.path.isdir(_find(d, cwd)):
                for x in plain:
                    if x != d:
                        check_write(os.path.join(d, os.path.basename(x.rstrip("/"))), cwd)
        for x in plain[:-1] if cmd == "mv" else []:
            check_write(x, cwd, takes_away=True)
    elif cmd in ("tee", "touch", "mkdir", "truncate", "rmdir", "unlink", "shred"):
        for x in plain:
            check_write(x, cwd)
    elif cmd in ("chmod", "chown"):
        for x in plain[1:]:
            check_write(x, cwd)
    elif cmd == "dd":
        for x in args:
            if x.startswith("of="):
                check_write(x[3:], cwd)
    elif cmd in ("sed", "perl") and re.search(r"(^|\s)(-[a-zA-Z]*i|--in-place)", " ".join(args)):
        for x in plain:
            if cwd is None or os.path.exists(_find(x, cwd)) or glob.glob(os.path.join(cwd, x)):
                check_write(x, cwd)
    elif cmd in ("curl", "wget", "http", "xh"):
        text = " ".join(args)
        if re.search(r"alpaca\.markets", text) and re.search(
                r"\b(POST|DELETE|PATCH|PUT)\b|(^|\s)(-[a-zA-Z]*[dFT]\b|--(data|json|form|upload|post|body))", text):
            _no("The desk reads the account and never writes to it.")
        for f, x in zip(args, args[1:]):
            if f in ("-o", "--output", "--output-document") or (cmd == "wget" and f == "-O"):
                if x != "-":
                    check_write(x, cwd)
    script = words[0] if re.search(r"\.(py|sh|js)$", words[0]) else None
    if re.sub(r"[\d.]+$", "", cmd) in RUNNERS:
        for i, x in enumerate(args):
            if re.match(r"-[a-zA-Z]*[ce]$", x) and i + 1 < len(args):
                (check_shell if cmd in SHELLS else check_program)(args[i + 1], cwd)
                break
            if x == "-m":
                script = args[i + 1].replace(".", "/") + ".py" if i + 1 < len(args) else None
                break
            if not x.startswith("-"):
                script = x
                break
    if script and sends_orders(_find(script, cwd or PROJECT)):
        _no("%s can place, change or cancel an order, and the desk never does." % script)
    return cwd


def split_bodies(command):
    """The command without its here-documents, and those documents apart."""
    out, bodies, waiting, body = [], [], [], []
    for line in command.split("\n"):
        if waiting:
            if line.strip() == waiting[0]:
                waiting.pop(0)
                bodies.append("\n".join(body))
                body = []
            else:
                body.append(line)
            continue
        out.append(line)
        waiting = re.findall(r"(?<!<)<<-?[ \t]*['\"\\\\]?([\w-]+)", line)
    return "\n".join(out), bodies + (["\n".join(body)] if body else [])


def check_shell(command, cwd):
    text, bodies = split_bodies(command)
    text = re.sub(r"^[ \t]*#[^\n]*", "", text.replace("\\\n", " "), flags=re.M)
    lex = shlex.shlex(text, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    try:
        words = list(lex)
    except ValueError as e:
        _no("The lock could not read that command (%s)." % e)
    one, i, runs = [], 0, []
    words += [";"]
    while i < len(words):
        w = words[i]
        i += 1
        if w and not w.strip("();<>|&\n"):
            if ">" in w and "<" not in w:
                if one and one[-1].isdigit():
                    one.pop()
                to = words[i]
                if not (w.endswith("&") and re.match(r"\d+$|-$", to)):
                    check_write(to, cwd)
                i += 1
                if w[0] in ">&" and not w.startswith("&&"):
                    continue
            elif "<" in w:
                i += 1
                continue
            runs += [re.sub(r"[\d.]+$", "", os.path.basename(x)) for x in one]
            cwd = check_one(one, cwd)
            one = []
        else:
            for inner in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", w):
                check_shell(inner[0] or inner[1], cwd)
            one.append(w)
    if one:
        check_one(one, cwd)
    for b in bodies:
        if any(x in SHELLS for x in runs):
            check_shell(b, cwd)
        if any(x in RUNNERS for x in runs):
            check_program(b, cwd)


def desk_tool_refuse(call):
    """None when a desk window may make this tool call, else the reason. call: the hook's own JSON."""
    try:
        tool, args = call["tool_name"], call["tool_input"]
        cwd = os.path.realpath(call.get("cwd") or os.getcwd())
        if tool == "Bash":
            command = args["command"]
            if LIVE.search(command):
                _no("That is the live Alpaca address. Paper only.")
            if any(BROKER.search(w) for w in re.split(r"[\s'\"]+", command)):
                _no("The desk does not run the broker.")
            check_shell(command, cwd)
        else:
            path = args.get("file_path") or args["notebook_path"]
            if LIVE.search(path):
                _no("That is the live Alpaca address. Paper only.")
            check_write(path, cwd)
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
