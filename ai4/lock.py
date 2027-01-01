"""The lock on AI4 and on its manager. Everything they may do is named here; all else is refused, and it refuses when it breaks.
A window that is not in the table of account_lock.py is refused too: it may only fetch the branch that adds it.
The network adds the broker key to anything this window sends, so this file is the only thing between AI4 and the broker.
.claude/settings.json runs it before every tool the two windows use: exit 2 = refused. A new line here needs the owner's yes.

The manager reads AI4's saved record. AI4 writes only the rules of its ideas; every other word of both is saved by a program that checks its facts. It cannot touch its programs or its record by hand, and has no free shell."""
import datetime as D
import json
import os
import re
import shlex
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402
PROJECT = os.path.dirname(HERE)
NY = ZoneInfo("America/New_York")
MINE = os.path.join(os.path.dirname(PROJECT), "day-trader-desk-files", "ai4")
NOTES, IDEAS, PICTURES = (os.path.join(MINE, x) for x in ("notes", "ideas", os.path.join(record.folder(""), "pictures")))
FREE = ("ToolSearch", "ReadNotifications", "AskUserQuestion", "WrapUp")                # not TaskStop: it could stop the guard
ALWAYS = {("gate.py", x) for x in ("out", "flat", "status", "daily", "notrade", "guard")} | {
    ("calls.py", "show"), ("tests.py", "show"), ("tests.py", "dead"), ("tests.py", "blocked"), ("save.py", ""), ("lesson.py", "note"), ("facts.py", ""), ("ready.py", ""), ("switch.py", "off"), ("record.py", "show")}      # its own notes, one line at a time, only to read, at every hour (the owner, 31 Dec 2026, 22:33: "fix that asap")
LOOKS = {("switch.py", "on"), ("chart.py", ""), ("chart.py", "QQQ"), ("chart.py", "TQQQ"), ("eyes.py", "market"), ("eyes.py", "ready"), ("eyes.py", "aim"), ("calls.py", "call"), ("calls.py", "change"), ("chart.py", "numbers"), ("gate.py", "in"), *(("eyes.py", x) for x in ("on", "watch", "alarm", "name", "line", "noline", "nothing", "pass")), ("mirror.py", ""), ("mirror.py", "say"), ("tests.py", "now")}
WORK = {("tests.py", x) for x in ("idea", "run", "final", "drop", "clear")} | {("calls.py", "score"), ("eyes.py", "score"), ("record.py", ""), ("record.py", "show"), ("quiz.py", ""), ("quiz.py", "answer"), ("exam.py", ""), ("exam.py", "answer"), ("exam.py", "scores"), ("steps.py", ""), ("steps.py", "numbers"), ("steps.py", "say"), ("steps.py", "none"), ("steps.py", "scores"), ("practice.py", ""), ("practice.py", "say"), ("practice.py", "trade"), ("practice.py", "stay"), ("practice.py", "out"), ("practice.py", "learned"), ("practice.py", "scores")} | {
    ("lesson.py", x) for x in ("learned", "used", "pick", "review", "answer")}
# Windows 1, 2, 3 and 6: AI4 may look at their work and their rules, and touch nothing (the owner, 29 Dec 2026).
OTHERS = ("W1 ", "W2 ", "W3 ", "W6 ")
RULES_OF_OTHERS = [os.path.join(PROJECT, x) for x in (
    "trader-desk/index_cards", "trader-desk/variant_cards", "trader-desk/mix_cards", "trader-desk/tqqq_cards", "research/cards")]
RUNNERS = [os.path.join(PROJECT, "research", x) for x in ("free_shadow_live.py", "gated_free_shadow_live.py", "original_cards_live.py", "ema_cards_live.py")]
LEVELS = ("easy", "medium", "hard")
CHECKS = {("check.py", "get"), ("check.py", "test"), ("check.py", "show"), ("quiz.py", ""), ("quiz.py", "answer")} | {
    ("coach.py", x) for x in ("loop", "counts", "ask", "think", "round", "answers", "idea", "tell", "week", "used", "shapes", "market", "chart", "thinking", "bell")} | {("switch.py", "on"), ("switch.py", "off")} | {("exam.py", x) for x in ("answers", "mark", "done", "ask", "reply", "scores")}
NUM, WORDS, SYM, SIDE = r"\d{1,4}", r"[^-/\s][^\0]{0,1500}", r"QQQ|TQQQ", r"up|down"
PRICE, TIME = r"\d{2,4}\.\d{1,2}", r"(?:09|1[0-5]):[0-5][05]"
PCT, RULES, SURE = r"\d{0,2}\.?\d{1,4}", r"[\w./-]{1,200}\.py", r"[5-9]\d"
FORMS = {("gate.py", "in"): (SYM, SIDE, PCT, PCT, NUM, WORDS), ("gate.py", "out"): (NUM, WORDS), ("gate.py", "notrade"): (WORDS,), ("eyes.py", "on"): (SYM,), ("eyes.py", "watch"): (SYM, PRICE, PRICE), ("eyes.py", "nothing"): (WORDS,), ("eyes.py", "noline"): (SYM, WORDS),
         ("eyes.py", "name"): ("[1-6]", SYM, SIDE, PRICE, PRICE, PCT, PCT, WORDS), ("eyes.py", "line"): (SYM, "rising|falling|support|resistance", TIME, TIME), ("eyes.py", "pass"): (NUM, r"\d", WORDS), ("eyes.py", "aim"): (NUM, PRICE + "|none", WORDS),
         ("calls.py", "call"): (SYM, SIDE, PCT, SURE, r"\d{1,2}(?:,\d{1,2}){0,9}", r"\d{1,2}", WORDS, WORDS), ("calls.py", "change"): (SYM, SIDE, PCT, SURE, r"\d{1,2}(?:,\d{1,2}){0,9}", r"\d{1,2}", WORDS, WORDS), ("tests.py", "idea"): (RULES, WORDS, WORDS, WORDS), ("tests.py", "run"): (NUM,),
         ("tests.py", "final"): (NUM,), ("tests.py", "drop"): (NUM, WORDS), ("check.py", "test"): (NUM,), ("check.py", "show"): (NUM,),
         ("lesson.py", "learned"): (WORDS,), ("lesson.py", "used"): (NUM, SYM, WORDS),
         ("lesson.py", "review"): (NUM, r"[a-z]{4,7}", SURE, WORDS), ("lesson.py", "answer"): (WORDS,), ("lesson.py", "note"): (WORDS,),
         ("tests.py", "blocked"): (NUM, WORDS, WORDS, WORDS), ("tests.py", "clear"): (NUM, WORDS), ("mirror.py", "say"): (SIDE, SURE), ("steps.py", "say"): ("m|w", PRICE, PRICE, WORDS), ("steps.py", "none"): (WORDS,), ("practice.py", "say"): ("up|down|wait", SURE, WORDS, WORDS), ("practice.py", "learned"): (WORDS,), ("practice.py", "trade"): (SIDE, PCT, PCT, WORDS, WORDS), ("practice.py", "stay"): (r"[1-9]\d{0,2}", WORDS), ("practice.py", "out"): (WORDS,),
         ("quiz.py", "answer"): (r"[a-z]{2,7}|\d{1,4}(?:\.\d{1,4})?",), ("record.py", "show"): (r"[a-z]{5,7}", NUM),
         ("exam.py", "answer"): (NUM, r"[^\0]{1,1500}"), ("exam.py", "mark"): (NUM, "right|wrong", WORDS), ("exam.py", "ask"): (NUM, WORDS),
         ("exam.py", "reply"): (NUM, "understood|not", WORDS), ("coach.py", "ask"): (NUM, WORDS), ("coach.py", "think"): (r"[a-z]{3,8}", WORDS), ("coach.py", "idea"): (NUM, "ok|no", WORDS), ("coach.py", "note"): (WORDS,), ("coach.py", "thinking"): (WORDS,), ("coach.py", "push"): ("clock|picture|new|morning|empty",), ("coach.py", "market"): ("up|down|sideways|choppy", r"[a-z]{4,8},[a-z]{4,8}", r"\d{1,2}", WORDS), ("coach.py", "agree"): (NUM,), ("coach.py", "back"): (WORDS,), ("eyes.py", "market"): ("up|down|sideways|choppy", r"[a-z]{4,8},[a-z]{4,8}", r"0|[1-6](?:,[1-6]){0,5}", WORDS), ("coach.py", "shapes"): (r"\d{1,2}",)}     # what may follow; else nothing may
CHECKED = {("coach.py", "push"), ("coach.py", "back"), ("coach.py", "agree"), ("save.py", ""), ("coach.py", "check"), ("coach.py", "note"), ("facts.py", ""), ("ready.py", "")}
COPY, VIEWS = os.path.join(os.path.dirname(PROJECT), "ai4-copy"), os.path.join(os.path.dirname(MINE), "manager")
NIGHT = ("2026-12-31T19:00", "2027-01-01T01:00")           # until 01:00 since 23:19 (the owner, "Yes"); this one night only, New York time: one block of old charts and the learning round after it, no trading (the owner, 31 Dec 2026, 18:53: "once you finished we start")
# Training days, Saturday 2 and Sunday 3 January 2027 only, 09:00 to 19:00 New York (the owner, 31 Dec 2026, 16:36: "Lift the lock under the idea of testing and lessons. Not real trading").
# Only these words are added to what a weekend already allows. No word here can open a trade; gate.py in stays refused.
TRAINING = ("2027-01-02", "2027-01-03")
TRAIN = {"ai4": {("steps.py", ""), ("steps.py", "numbers"), ("steps.py", "say"), ("steps.py", "none"), ("steps.py", "scores"), ("lesson.py", "answer")},
         "manager": {("coach.py", "ask"), ("coach.py", "answers"), ("coach.py", "round"), ("check.py", "get"), ("check.py", "show")}}
TONIGHT = {"ai4": TRAIN["ai4"], "manager": TRAIN["manager"] | {("coach.py", "think")}}      # the weekend's words, and the manager's one question after the block
EVENTS = "mcp__claude-code-remote__list_events"
PULL = "git pull origin claude/tender-ride-ld9ud0"
INSTALL = "python3 -m pip install matplotlib==3.11.2"        # the charts are drawn with it; this one line and no other
SEND = "mcp__claude-code-remote__send_message"
HELLO = "I am here and ready. Did this reach you? Then answer me."     # before a lesson both send it and wait for the other's
ATTACH = "mcp__claude-code-remote__add_repo"


def listed(name):
    """ids: the two "windows" from the account table; the "desk", the "consultant" and
    "repaired" from ai4/allowed.json; "passed", the tests passed for each lesson, from the manager's scores on its own branch. Every lesson has three: easy, medium, hard. "open_lesson", the last one that
    is open, is worked out from it: the first lesson without all three (the owner, 29 Dec 2026). "repaired": the line
    numbers of the faults that are repaired. Only the desk changes it, after it has checked the repair."""
    if name == "windows":
        import save
        return save.windows()
    if name == "passed":
        import exam
        return exam.passed()
    if name == "open_lesson":
        passed, n = listed("passed"), 1
        while passed.get(str(n), [])[:3] == list(LEVELS):    # in this order, none skipped
            n += 1
        if n == 17 and len({r["d"] for r in record.read("practice") if r["what"] == "said" and r.get("now", 0) >= 384}) >= 40:
            n = 18                                         # lesson 17 has no test: its forty simulated days are the work
        return n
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
    if want[0] == "facts.py":                              # its only word is the sentence itself
        return ("facts.py", "") if len(w) == 3 and re.fullmatch(WORDS, w[2]) else None
    if want == ("eyes.py", "ready") and rest:              # the list alone, or one item with its words
        return want if len(rest) == 2 and re.fullmatch(r"[a-z]{3,9}", rest[0]) and re.fullmatch(WORDS, rest[1]) else None
    form = FORMS.get(want, ())
    if len(rest) != len(form) or not all(re.fullmatch(f, x) for f, x in zip(form, rest)):
        return None
    if want == ("tests.py", "idea") and not os.path.realpath(os.path.join(PROJECT, rest[0])).startswith(IDEAS + os.sep):
        return None
    return want


def unsaid(text, exact):
    """Why this message may not go. The manager sends AI4 only what coach.py saved today (exact), and in the day that is only the fixed question of coach.py push.
    Between them, and from the manager to the consultant, words without numbers are free too; numbers go through the record."""
    if text.strip() == HELLO:
        return None
    if exact:
        import coach
        ok = [r["message"] for f in ("asked", "told", "thoughts", "pushed") for r in coach.on(coach.mine(f))]
        return None if text.strip() in ok else "To AI4 I send only the exact message that coach.py or exam.py printed today."
    if re.search(r"\d", re.sub(r"(?i)\bAI4(?:'s)?\b|\b(call|change|trade|idea|lesson|look|shape|pass|save|line|fault|number)s? \d+\b", "", text)):
        return "Numbers go through the record, not through a message: save it, and write which line it is."
    return None


def refuse(call, now=None, who="ai4"):
    boss = who == "manager"
    no = "AI4 LOCK: refused. %s Do not look for another way; tell " + ("the consultant." if boss else "your manager.")
    try:
        tool, args = call["tool_name"], call["tool_input"]
        if tool in FREE:
            return None
        if tool == ATTACH and args == dict(owner="digitalriverMJ", repo="day-trader-desk-files", access="push"):
            return None                                    # the private repository its record is saved in; no other one
        peek = want = None
        if tool == "Bash":
            if args["command"] in (PULL, INSTALL) and os.path.realpath(call["cwd"]) == PROJECT:
                return None
            want = command(args["command"])
            if not want or os.path.realpath(call["cwd"]) != PROJECT:
                return no % "One plain command at a time, from the project folder, with the words its own help shows: python3 ai4/<program>.py"
            if want in (CHECKED if boss else ALWAYS):
                return None
            if want not in (CHECKS if boss else WORK | LOOKS):
                return no % ("%s %s is not on the list." % want)
        elif tool in ("Read", "Write", "Edit"):
            path = os.path.realpath(os.path.join(call["cwd"], args["file_path"]))
            inside = lambda *f: any(path.startswith(x + os.sep) for x in f)
            rules = (inside(*RULES_OF_OTHERS) and path.endswith(".json") and not re.search("learner|major|opt-walls|shorts-jm|stock-", os.path.basename(path))) or path in RUNNERS
            if boss:
                if tool == "Read" and (inside(COPY, VIEWS) or os.path.dirname(path) == HERE or rules):
                    return None
                return no % "The manager reads the programs and AI4's saved record. It writes only with coach.py, through the fact checker."
            if tool == "Read":
                lesson = re.match(r"lesson_?(\d+)\.", os.path.basename(path))
                if lesson and os.path.dirname(path) == HERE and int(lesson[1]) > listed("open_lesson"):
                    return no % ("Lesson %s opens when the lesson before it has passed its easy, medium and hard test. The marker opens it, then I pull." % lesson[1])
                if inside(PICTURES) and os.path.exists(path):
                    record.add("views", picture=os.path.basename(path))        # written by the lock, not by me: this picture was opened
                if inside(NOTES, IDEAS, PICTURES) or os.path.dirname(path) == HERE:
                    return None
                if not rules:
                    return no % "AI4 reads its own files, and the rules of windows 1, 2, 3 and 6."
            elif not (inside(IDEAS) and path.endswith(".py")):
                return no % "AI4 writes only rules (.py) in its ideas folder. A note is saved with lesson.py note, through the fact checker."
        elif tool == SEND:
            boss_of = listed("consultant" if boss else "desk")    # the manager reports to the consultant (the owner, 29 Dec 2026)
            if args.get("session_id") in [boss_of] + [v for k, v in listed("windows").items() if v and k != who] and not args.get("to") and not args.get("attachments"):
                if args["session_id"] == boss_of and not boss:
                    return None                            # its answers to an exam have the numbers of the exam in them
                bad = unsaid(args.get("message") or "", boss and args["session_id"] != boss_of)
                return no % bad if bad else None
            return no % "AI4 may write only to its manager and the desk, the manager only to AI4 and the consultant."
        elif tool == EVENTS and boss:
            if args.get("session_id") != listed("windows")["ai4"]:
                return no % "The manager reads only AI4's window."
        elif tool == EVENTS:
            if args.get("session_id") not in others():
                return no % "AI4 may look at windows 1, 2, 3 and 6 only."
            if not 1 <= int(args.get("limit") or 20) <= 40 or not args.get("kinds") or not set(args["kinds"]) <= {"assistant", "user", "result"}:
                return no % "Ask for at most 40 events, with kinds assistant, user or result."
            if (now or D.datetime.now(NY)).astimezone(NY).strftime("%H:%M") < "15:30":
                return no % "Their trades can be read from 15:30, when no call and no trade of today can follow them."
            peek = args["session_id"]
        else:
            return no % ("%s is not on the list." % tool)
        t = (now or D.datetime.now(NY)).astimezone(NY)
        if (t.weekday() > 4 or not 9 <= t.hour < 19) and not (want in TONIGHT[who] and NIGHT[0] <= t.strftime("%Y-%m-%dT%H:%M") < NIGHT[1]) and not (
                t.date().isoformat() in TRAINING and 9 <= t.hour < 19 and want in TRAIN[who]):
            return no % "It is outside 09:00 to 19:00 New York on a weekday."
        if peek:                                           # written down first: the manager sees when it looked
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
    # A RECORD, NOT A RULE. The decision above is already made; this can neither refuse nor allow anything. It writes down
    # which lesson page AI4 opened, and whether it asked for the whole page (the owner, 30 December 2026: "both yes").
    try:
        if not NO and WHO == "ai4" and CALL["tool_name"] == "Read" and re.fullmatch(r"(MY_LESSONS|lesson_\d+)\.md", os.path.basename(CALL["tool_input"]["file_path"])):
            record.add("pages", page=os.path.basename(CALL["tool_input"]["file_path"]), whole=not (CALL["tool_input"].get("offset") or CALL["tool_input"].get("limit")))
    except BaseException:
        pass
    if NO:
        print(NO, file=sys.stderr)
    sys.exit(2 if NO else 0)
