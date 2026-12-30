"""Is this machine ready for a whole evening? It tries every step once, here, and lists everything that is missing at one time.
It writes nothing into any record and sends nothing. No lesson starts before both windows show READY.
On a weekday from 09:00 to 09:50 it asks only for what trading needs. What is missing is marked as trading or teaching.
  python3 ai4/ready.py"""
import datetime as D
import json
import os
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "trader-desk")]
import lock  # noqa: E402
import record  # noqa: E402
import save  # noqa: E402

FULL = 240                                                 # whole days in a year of old prices; 2026 is open until June only
AI4 = ("chart.py QQQ", "lesson.py learned 'a b'", "lesson.py used 1 QQQ 'a b'", "lesson.py answer 'a b'", "lesson.py note 'a b'", "practice.py", "practice.py say up 60 'a b' 'c d'",
       "practice.py say wait 50 'a b' 'c d'", "practice.py learned 'a b'", "practice.py scores", "exam.py", "exam.py answer 1 'a b'", "exam.py scores", "facts.py 'a b'", "save.py")
MANAGER = ("coach.py check", "coach.py counts", "coach.py answers", "coach.py tell", "coach.py note 'a b'", "check.py get", "exam.py answers", "exam.py mark 1 right 'a b'", "exam.py done",
           "exam.py ask 1 'a b?'", "exam.py reply 1 understood 'a b'", "exam.py scores", "save.py")
ROOM, SCHOOL = 500, 60                                     # megabytes that must be free; minutes the clock must still watch


def need(true, missing):
    if not true:
        raise SystemExit(missing)


def programs(who):
    """The newest version, and the package that draws."""
    git = lambda *a: save.git(record.PROJECT, *a)
    branch = lock.PULL.split()[-1]
    need(git("rev-parse", "HEAD").strip() == git("ls-remote", "origin", "refs/heads/" + branch).split()[0], "not the newest programs. Run: " + lock.PULL)
    need(not git("status", "--porcelain", "--untracked-files=no").strip(), "a program or a lesson was changed by hand")


def drawing(who):
    try:
        import matplotlib  # noqa: F401
        import numpy  # noqa: F401
    except ImportError as e:
        raise SystemExit("%s. Run: %s" % (e, lock.INSTALL))


def private(who):
    branch = save.OWN[who][0]
    need(os.path.isdir(os.path.join(save.PRIVATE, ".git")), "the private record isn't here. Run: python3 ai4/save.py")
    save.get(save.PRIVATE, branch)
    save.git(save.PRIVATE, "fetch", "--quiet", "origin", "refs/heads/" + branch)
    n = save.git(save.PRIVATE, "rev-list", "--count", "HEAD..FETCH_HEAD").strip()
    if who == "manager":                                   # AI4 gets the tests from GitHub, the manager marks with his own copy
        gone = save.git(save.PRIVATE, "diff", "--name-only", "FETCH_HEAD", "--", "manager").split()
        need(not [x for x in gone if "/exams/" in x], "my tests are not the ones on GitHub that AI4 gets: %s" % ", ".join(x for x in gone if "/exams/" in x))
    need(n == "0", "%s newer saves lie on GitHub. Run: python3 ai4/save.py" % n)
    save.git(save.PRIVATE, "push", "--dry-run", "--quiet", "origin", "refs/heads/%s:refs/heads/%s" % (branch, branch))


def unbroken(who):
    if who == "manager":
        import check
        save.get(check.COPY, save.OWN["ai4"][0])
        save.git(check.COPY, "fetch", "--quiet", "origin", save.OWN["ai4"][0])
    folder, old = record.folder(os.path.join(save.PRIVATE, who)), record.FOLDER
    record.FOLDER = folder
    try:
        for n in os.listdir(folder) if os.path.isdir(folder) else []:
            if n.endswith(".jsonl") and n != "seen.jsonl":
                record.read(n[:-6])
    finally:
        record.FOLDER = old


def clock(who):
    from gate import api
    a = D.datetime.now(D.timezone.utc)
    t = D.datetime.fromisoformat(api("GET", "/clock")["timestamp"])
    off = max((a - t).total_seconds(), (t - D.datetime.now(D.timezone.utc)).total_seconds())
    need(off < 10, "this machine's clock is %.0f seconds away from the broker's" % off)


def broker(who):
    from save import account_lock
    n = account_lock.read_account()
    need(n == account_lock.AI4_ACCOUNT, "the broker gives %s account" % ("no" if not n else "the wrong"))


def locked(who):
    """Every command and message of the evening goes through the real lock, at this hour."""
    call = lambda tool, **a: lock.refuse(dict(tool_name=tool, tool_input=a, cwd=record.PROJECT), who=who)
    W = lock.listed("windows")
    no = [(c, call("Bash", command="python3 ai4/" + c)) for c in (MANAGER if who == "manager" else AI4)]
    no += [("a line to " + n, call(lock.SEND, session_id=i, message=m)) for n, i, m in (
        [("AI4", W["ai4"], lock.HELLO), ("the consultant", lock.listed("consultant"), "AI4's easy test is scored and saved, see line 3")] if who == "manager" else [("the manager", W["manager"], lock.HELLO), ("the manager", W["manager"], "The easy test is answered and saved.")])]
    if who == "manager":
        no.append(("AI4's window", call(lock.EVENTS, session_id=W["ai4"], limit=20)))
    else:
        no.append(("the lesson", call("Read", file_path=record.course(lesson()))))
    no = [(c, x) for c, x in no if x]
    need(not no, "the lock refuses %s: %s" % (", ".join(c for c, _ in no), no[0][1] if no else ""))


def lesson():
    import exam
    return exam.now()[0]


def tests_there(who):
    import exam
    n = lesson()
    need(os.path.exists(record.course(n)), "lesson %d isn't written" % n)
    gone = ["%s, try %d" % (v, k) for v in exam.LEVELS for k in (1, 2) if not exam.test((n, v, k))]
    need(not gone, "lesson %d has no sound test: %s. Tell the consultant" % (n, "; ".join(gone)))
    need(exam.of_manager("exams/sealed.json"), "the list of the sealed days can't be read")
    return "the checked ones, code " + exam.pinned(n)


def watched(who):
    """The consultant's clock looks while the lesson runs. He writes until when, after he has set it."""
    import exam
    w = json.loads(exam.of_manager("watch.json") or "{}")
    now = D.datetime.now(D.timezone.utc)
    need(w and D.datetime.fromisoformat(w["from"]) <= now and now + D.timedelta(minutes=SCHOOL) <= D.datetime.fromisoformat(w["until"]),
         "nobody would notice if we stopped: the consultant's clock isn't set for the next %d minutes" % SCHOOL)


def space(who):
    """Really written, because the machine's own count of free space can be wrong."""
    try:
        with tempfile.TemporaryFile(dir=save.PRIVATE) as f:
            for _ in range(ROOM):
                f.write(b"1" * (1 << 20))
            f.flush()
            os.fsync(f.fileno())
    except OSError as e:
        raise SystemExit("less than %d megabytes are free where the record is written (%s)" % (ROOM, e))


def prices(who):
    import tests
    for y in tests.PRACTICE:
        n = len(tests.days([y]))
        need(n >= (FULL if y[0] < 2026 else 115), "the old prices of %d have only %d whole days" % (y[0], n))


def picture(who):
    import chart
    import facts
    M, first = chart.day("QQQ")
    at = chart.local(M[0]).date()
    need(at == record.day(), "the prices are from %s, today is %s" % (at, record.day()))
    with tempfile.TemporaryDirectory() as d:
        chart.picture(os.path.join(d, "x.png"), "QQQ", M, first)
    facts.panel("QQQ", M)
    return "prices of %s, %d minutes" % (at, len(M))


def closed_box(who):
    import box
    b = box.Box("def decide(b, p, y):\n    return None\n")
    try:
        need(b.ask(["bar", [0, 1, 1, 1, 1, 1], None]) is None, "it gives a wrong answer")
    finally:
        b.close()


TRADING = (("the programs", programs), ("the package that draws", drawing), ("the private record, reading and saving", private), ("the record is unbroken", unbroken),
           ("the clock", clock), ("the broker's account", broker), ("room where the record is written", space))
TEACHING = (("the consultant's clock", watched), ("the lock lets every step through", locked), ("the lesson and its tests", tests_there))
ONLY_AI4 = (("the old prices", prices), ("today's chart", picture), ("the closed box for ideas", closed_box))


def morning(t=None):
    """Before the open only what trading needs is asked: a lesson's clock must never stand in front of an open (our partner, 30 Dec 2026)."""
    t = (t or D.datetime.now(D.timezone.utc)).astimezone(ZoneInfo("America/New_York"))
    return t.weekday() < 5 and "09:00" <= t.strftime("%H:%M") < "09:50"


def main():
    who, gone, early = save.role(), [], morning()
    if not who:
        sys.exit("NOT READY: this window is not in the account table.")
    print("%s, %s" % (who, "before the open: only what trading needs" if early else "REHEARSAL " + record.REHEARSAL if record.REHEARSAL else "the real lessons"))
    todo = [("trading",) + x for x in TRADING] + ([] if early else [("teaching",) + x for x in TEACHING + (ONLY_AI4 if who == "ai4" else ())])
    for kind, name, step in todo:
        try:
            more = step(who)
            print("ok       " + name + (": " + more if more else ""))
        except (Exception, SystemExit) as e:               # one missing thing must not hide the next
            gone.append(kind)
            print("MISSING  (%s) %s: %s" % (kind, name, " ".join(str(e).split())[:300] or type(e).__name__))
    tell = "the consultant" if who == "manager" else "my manager"
    if early:
        print("READY TO TRADE." if not gone else "NOT READY FOR TRADING: %d missing. I put right what stands above, run this again, and tell %s at once." % (len(gone), tell))
    elif not gone:
        print("READY. I send the other window exactly this, and begin only when the same line has come back:\n" + lock.HELLO)
    else:
        t = gone.count("trading")
        print("NOT READY FOR A LESSON: %d missing, %d of them for trading, %d only for teaching. I start no lesson. %s Tell %s." % (
            len(gone), t, len(gone) - t, "Trading needs them too." if t else "This says nothing against trading.", tell))
    sys.exit(1 if gone else 0)


if __name__ == "__main__":
    try:
        main()
    except subprocess.SubprocessError as e:
        sys.exit("NOT READY: %s" % e)
