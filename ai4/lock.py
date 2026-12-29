"""The lock on AI4 and on its manager. Everything they may do is named here; all else is refused, and it refuses when it breaks.
A window that is not in the table of account_lock.py is refused too: it may only fetch the branch that adds it.
The network adds the broker key to anything this window sends, so this file is the only thing between AI4 and the broker.
.claude/settings.json runs it before every tool the two windows use: exit 2 = refused. A new line here needs the owner's yes.

The manager reads AI4's saved record and writes only its own notes. AI4 writes only its notes and its ideas. It cannot touch its programs or its record by hand, and has no free shell.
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
FREE = ("ToolSearch", "ReadNotifications", "AskUserQuestion", "WrapUp")                # not TaskStop: it could stop the guard
ALWAYS = {("gate.py", x) for x in ("out", "flat", "status", "daily", "notrade", "guard")} | {
    ("calls.py", "show"), ("tests.py", "show"), ("cost.py", ""), ("save.py", "")}
LOOKS = {("chart.py", ""), ("chart.py", "QQQ"), ("chart.py", "TQQQ"), ("calls.py", "call"), ("gate.py", "in")}
WORK = {("tests.py", x) for x in ("idea", "run", "final", "drop")} | {("calls.py", "score"), ("record.py", ""), ("lesson.py", "learned"), ("lesson.py", "used")}
# Windows 1, 2, 3 and 6: AI4 may look at their work and their rules, and touch nothing (the owner, 29 Dec 2026).
OTHERS = ("W1 ", "W2 ", "W3 ", "W6 ")
RULES_OF_OTHERS = [os.path.join(PROJECT, x) for x in (
    "trader-desk/index_cards", "trader-desk/variant_cards", "trader-desk/mix_cards", "trader-desk/tqqq_cards", "research/cards")]
RUNNERS = [os.path.join(PROJECT, "research", x) for x in ("free_shadow_live.py", "gated_free_shadow_live.py", "original_cards_live.py", "ema_cards_live.py")]
CHECKS = {("check.py", "get"), ("check.py", "test"), ("check.py", "show")}
NUM, WORDS, SYM, SIDE = r"\d{1,4}", r"[^-/\s][^\0]{0,1500}", r"QQQ|TQQQ", r"up|down"
PCT, RULES = r"\d{0,2}\.?\d{1,4}", r"[\w./-]{1,200}\.py"
FORMS = {("gate.py", "in"): (SYM, SIDE, PCT, PCT, NUM, WORDS), ("gate.py", "out"): (NUM, WORDS), ("gate.py", "notrade"): (WORDS,),
         ("calls.py", "call"): (SYM, SIDE, PCT, WORDS, WORDS), ("tests.py", "idea"): (RULES, WORDS, WORDS, WORDS), ("tests.py", "run"): (NUM,),
         ("tests.py", "final"): (NUM,), ("tests.py", "drop"): (NUM, WORDS), ("check.py", "test"): (NUM,), ("check.py", "show"): (NUM,),
         ("lesson.py", "learned"): (WORDS,), ("lesson.py", "used"): (NUM, SYM, WORDS)}     # what may follow; else nothing may
CHECKED = {("save.py", ""), ("cost.py", "")}
COPY, VIEWS = os.path.join(os.path.dirname(PROJECT), "ai4-copy"), os.path.join(os.path.dirname(MINE), "manager")
MANAGER = 1.5                                              # the manager's share of the $10
EVENTS = "mcp__claude-code-remote__list_events"
PULL = "git pull origin claude/tender-ride-ld9ud0"
SEND = "mcp__claude-code-remote__send_message"
DRIVE = "mcp__Google_Drive__read_file_content"


def listed(name):
    """ids: the two "windows" from the account table; the "desk", the "lessons" AI4 may read in Drive, and
    "open_lesson", the last one that is open, from ai4/allowed.json. Only the marker changes that number, after a passed exam."""
    if name == "windows":
        import save
        return save.windows()
    return json.load(open(os.path.join(HERE, "allowed.json")))[name]


def others():
    from save import account_lock                          # save.py knows where the table is
    return ["session_" + k for k, v in account_lock.WINDOWS.items() if v[0].startswith(OTHERS)]


def command(text):
    """(program, first word) of one plain `python3 ai4/x.py ...`, or None. Nothing the shell would act on may be in it."""
    if re.search(r"[`$\\\n\r!]", text) or re.search(r"[;|&<>(){}\[\]*?~#=]", re.sub(r"\"[^\"]*\"|'[^']*'", "", text)):
        return None
    w = shlex.split(text)
    if len(w) < 2 or w[0] != "python3" or not re.fullmatch(r"ai4/[a-z]+\.py", w[1]):
        return None
    want, rest = (w[1][4:], w[2] if len(w) > 2 else ""), w[3:]
    form = FORMS.get(want, ())
    if len(rest) != len(form) or not all(re.fullmatch(f, x) for f, x in zip(form, rest)):
        return None
    if want == ("tests.py", "idea") and not os.path.realpath(os.path.join(PROJECT, rest[0])).startswith(IDEAS + os.sep):
        return None
    return want


def refuse(call, now=None, used=None, who="ai4"):
    boss = who == "manager"
    no = "AI4 LOCK: refused. %s Do not look for another way; tell " + ("the desk." if boss else "your manager.")
    try:
        import cost
        tool, args = call["tool_name"], call["tool_input"]
        if tool in FREE:
            return None
        peek, what, want = None, "work", None                          # lessons, notes and ideas count as work
        if tool == "Bash":
            if args["command"] == PULL and os.path.realpath(call["cwd"]) == PROJECT:
                return None
            want = command(args["command"])
            if not want or os.path.realpath(call["cwd"]) != PROJECT:
                return no % "One plain command at a time, from the project folder, with the words its own help shows: python3 ai4/<program>.py"
            if want in (CHECKED if boss else ALWAYS):
                return None
            what = "work" if want in (CHECKS if boss else WORK) else "look" if want in LOOKS and not boss else None
            if not what:
                return no % ("%s %s is not on the list." % want)
        elif tool in ("Read", "Write", "Edit"):
            path = os.path.realpath(os.path.join(call["cwd"], args["file_path"]))
            inside = lambda *f: any(path.startswith(x + os.sep) for x in f)
            if boss:
                if tool == "Read" and (inside(COPY, VIEWS) or os.path.dirname(path) == HERE) or inside(VIEWS) and path.endswith(".md"):
                    return None
                return no % "The manager reads the programs and AI4's saved record, and writes only its own notes (.md)."
            if tool == "Read":
                lesson = re.match(r"lesson_?(\d+)\.", os.path.basename(path))
                if lesson and os.path.dirname(path) == HERE and int(lesson[1]) > listed("open_lesson"):
                    return no % ("Lesson %s opens when the exam before it is passed. The marker opens it, then I pull." % lesson[1])
                if inside(NOTES, IDEAS, PICTURES) or os.path.dirname(path) == HERE:
                    return None
                if not ((inside(*RULES_OF_OTHERS) and path.endswith(".json") and not re.search("learner|major|opt-walls|shorts-jm|stock-", os.path.basename(path))) or path in RUNNERS):
                    return no % "AI4 reads its own files, and the rules of windows 1, 2, 3 and 6."
            elif not (inside(NOTES) and path.endswith(".md") or inside(IDEAS) and path.endswith(".py")):
                return no % "AI4 writes notes (.md) in its notes folder and rules (.py) in its ideas folder."
            elif inside(NOTES):
                return None                                # writing down what happened is never cut off
        elif tool == SEND:
            if args.get("session_id") in [listed("desk")] + [v for k, v in listed("windows").items() if v and k != who] and not args.get("to") and not args.get("attachments"):
                return None
            return no % "It may write only to the desk, and AI4 and its manager to each other."
        elif tool == EVENTS and boss:
            if args.get("session_id") != listed("windows")["ai4"]:
                return no % "The manager reads only AI4's window."
        elif tool == EVENTS:
            if args.get("session_id") not in others():
                return no % "AI4 may look at windows 1, 2, 3 and 6 only."
            if not 1 <= int(args.get("limit") or 20) <= 40 or not args.get("kinds") or not set(args["kinds"]) <= {"assistant", "user", "result"}:
                return no % "Ask for at most 40 events, with kinds assistant, user or result. More costs too much."
            import record
            from calls import when
            t = (now or D.datetime.now(cost.NY)).astimezone(cost.NY)
            if t.strftime("%H:%M") < "16:00" and not any(when(r).astimezone(cost.NY).date() == t.date() for r in record.read("calls")):
                return no % "First your own call of today, then their trades."
            peek = args["session_id"]
        elif tool == DRIVE and not boss:
            if (args.get("fileId") or args.get("file_id")) not in listed("lessons"):
                return no % "That file is not one of its lessons."
        else:
            return no % ("%s is not on the list." % tool)
        t = (now or D.datetime.now(cost.NY)).astimezone(cost.NY)
        if t.weekday() > 4 or not 9 <= t.hour < 19:
            return no % "It is outside 09:00 to 19:00 New York on a weekday."
        used = cost.spent() if used is None else used
        if used >= (MANAGER if boss else cost.TRADE if what == "look" else cost.WORK):
            return no % ("Today's cost limit is reached (about $%.2f used). Close, report and save still work." % used)
        if peek:                                           # written down first: calls.py refuses a call for five minutes after it
            record.add("peeks", window=peek)
        return None
    except Exception as e:
        return no % ("The lock could not read this call (%s)." % type(e).__name__)


if __name__ == "__main__":
    try:
        CALL = json.load(sys.stdin)
        import save
        WHO = save.role()
        if WHO:
            NO = refuse(CALL, who=WHO)
        elif CALL["tool_name"] == "ToolSearch" or CALL["tool_name"] == "Bash" and CALL["tool_input"]["command"] == PULL:
            NO = None
        else:
            NO = "AI4 LOCK: refused. This window is not in the account table. It may only run: " + PULL
    except BaseException as e:
        NO = "AI4 LOCK: refused. The lock is broken (%s). Tell the owner." % type(e).__name__
    if NO:
        print(NO, file=sys.stderr)
    sys.exit(2 if NO else 0)
