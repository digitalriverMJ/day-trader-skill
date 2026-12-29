"""AI4's lock. Everything AI4 may do is named here; all else is refused, and it refuses when it breaks.
.claude/settings.json runs it before every tool AI4 uses: exit 2 = refused. A new line here needs the owner's yes.

AI4 writes only its notes and its ideas. It cannot touch its programs or its record by hand, and has no free shell.
After the cost limits it keeps only what closes, reports and saves."""
import datetime as D
import json
import os
import re
import shlex
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
PROJECT = os.path.dirname(HERE)
MINE = os.path.join(os.path.dirname(PROJECT), "day-trader-desk-files", "ai4")
NOTES, IDEAS, PICTURES = (os.path.join(MINE, x) for x in ("notes", "ideas", os.path.join("record", "pictures")))
FREE = ("ToolSearch", "ReadNotifications", "AskUserQuestion", "WrapUp", "TaskStop")
ALWAYS = {("gate.py", x) for x in ("out", "flat", "status", "daily", "notrade", "guard")} | {
    ("calls.py", "score"), ("calls.py", "show"), ("tests.py", "show"), ("tests.py", "drop"), ("record.py", ""), ("cost.py", ""), ("save.py", "")}
LOOKS = {("chart.py", ""), ("chart.py", "QQQ"), ("chart.py", "TQQQ"), ("calls.py", "call"), ("gate.py", "in")}
WORK = {("tests.py", x) for x in ("idea", "run", "final")}
SEND = "mcp__claude-code-remote__send_message"
DRIVE = "mcp__Google_Drive__read_file_content"


def listed(name):
    """ids the desk has written in ai4/allowed.json: "sessions" it may write to, "lessons" it may read."""
    return json.load(open(os.path.join(HERE, "allowed.json")))[name]


def command(text):
    """(program, first word) of one plain `python3 ai4/x.py ...`, or None. Nothing the shell would act on may be in it."""
    if re.search(r"[`$\\\n\r!]", text) or re.search(r"[;|&<>(){}\[\]*?~#=]", re.sub(r"\"[^\"]*\"|'[^']*'", "", text)):
        return None
    w = shlex.split(text)
    if len(w) < 2 or w[0] != "python3" or not re.fullmatch(r"ai4/[a-z]+\.py", w[1]):
        return None
    return w[1][4:], w[2] if len(w) > 2 else ""


def refuse(call, now=None, used=None):
    no = "AI4 LOCK: refused. %s Do not look for another way; tell your manager."
    try:
        import cost
        tool, args = call["tool_name"], call["tool_input"]
        if tool in FREE:
            return None
        what, want = "work", None                          # lessons, notes and ideas count as work
        if tool == "Bash":
            want = command(args["command"])
            if not want or os.path.realpath(call["cwd"]) != PROJECT:
                return no % "One plain command at a time, from the project folder: python3 ai4/<program>.py"
            if want in ALWAYS:
                return None
            what = "look" if want in LOOKS else "work" if want in WORK else None
            if not what:
                return no % ("%s %s is not on the list." % want)
        elif tool in ("Read", "Write", "Edit"):
            path = os.path.realpath(os.path.join(call["cwd"], args["file_path"]))
            inside = lambda *f: any(path.startswith(x + os.sep) for x in f)
            if tool == "Read":
                if inside(NOTES, IDEAS, PICTURES) or os.path.dirname(path) == HERE:
                    return None
                return no % "AI4 reads its programs, its notes, its ideas and its pictures."
            if not (inside(NOTES) and path.endswith(".md") or inside(IDEAS) and path.endswith(".py")):
                return no % "AI4 writes notes (.md) in its notes folder and rules (.py) in its ideas folder."
            if inside(NOTES):
                return None                                # writing down what happened is never cut off
        elif tool == SEND:
            if args.get("session_id") in listed("sessions") and not args.get("to") and not args.get("attachments"):
                return None
            return no % "AI4 writes only to its manager and the desk."
        elif tool == DRIVE:
            if (args.get("fileId") or args.get("file_id")) not in listed("lessons"):
                return no % "That file is not one of its lessons."
        else:
            return no % ("%s is not on the list." % tool)
        t = (now or D.datetime.now(cost.NY)).astimezone(cost.NY)
        if t.weekday() > 4 or not 9 <= t.hour < 19:
            return no % "It is outside 09:00 to 19:00 New York on a weekday."
        used = cost.spent() if used is None else used
        if used >= (cost.TRADE if what == "look" else cost.WORK):
            return no % ("Today's cost limit is reached (about $%.2f used). Close, report and save still work." % used)
        return None
    except Exception as e:
        return no % ("The lock could not read this call (%s)." % type(e).__name__)


if __name__ == "__main__":
    try:
        CALL = json.load(sys.stdin)
    except ValueError:
        CALL = None
    NO = refuse(CALL)
    if NO:
        print(NO, file=sys.stderr)
    sys.exit(2 if NO else 0)
