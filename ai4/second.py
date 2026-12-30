"""The consultant's side: the second marking of the manager's marks, and the clock that notices silence. AI4 and its manager can't run it.

  python3 ai4/second.py sheet 1            lesson 1: the answers to mark again, beside the key. The manager's marks are not shown
  python3 ai4/second.py mark 1 "easy1.1=right easy1.2=wrong ..."     saves my marks, all of them at once, and only then compares
  python3 ai4/second.py open 1 180 folder  the file watch.json for an evening of 180 minutes, with the code of the checked tests in that folder.
                                           Set the clock first, then push it on the manager's branch
  python3 ai4/second.py close      after every evening: was it whole or cut short, where, and with which tests. Saved for the morning
  python3 ai4/second.py watch              who is silent? Exit code 1 when somebody is

Lessons 1 to 3: every answer. After that three a lesson, picked by the program, and every answer that was marked wrong."""
import datetime as D
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import exam  # noqa: E402
import facts  # noqa: E402
import record  # noqa: E402
import save  # noqa: E402
from lock import NY  # noqa: E402

PRIVATE = os.environ.get("AI4_PRIVATE") or save.PRIVATE
BRANCH = {"ai4": "ai4-record", "manager": "ai4-manager", "consultant": "main"}
ALARMS = os.path.join(PRIVATE, "consultant", "alarms.jsonl")   # every time the clock saw silence
MARKS = "/".join(["consultant"] + ([record.REHEARSAL] if record.REHEARSAL else []) + ["marks.jsonl"])   # the marks of a rehearsal must not stand for the real lesson
LATE, STILL, MINE_LATE = 45, 30, 600                                  # minutes of the school day, 09:00 to 19:00 on weekdays


def fetch():
    for b in BRANCH.values():
        save.git(PRIVATE, "fetch", "--quiet", "origin", "+refs/heads/%s:refs/remotes/origin/%s" % (b, b))


def rows(who, path):
    ref = "refs/remotes/origin/" + BRANCH[who]
    if not save.git(PRIVATE, "ls-tree", "--name-only", ref, "--", path).strip():
        return []
    return [json.loads(x) for x in save.git(PRIVATE, "show", "%s:%s" % (ref, path)).splitlines()]


def saves(who):
    out = save.git(PRIVATE, "log", "-200", "--format=%cI", "refs/remotes/origin/" + BRANCH[who]).split()
    return sorted(D.datetime.fromisoformat(x) for x in out)


def key(r):
    return r["lesson"], r["level"], r["go"]


def picked(results, lesson):
    """[(level, go, k)] to mark again, in an order that shows nothing."""
    done = {key(r): r for r in results if r["what"] == "score" and r["lesson"] == lesson}
    M = [r for r in results if r["what"] == "mark" and key(r) in done]
    name = lambda r: (r["level"], r["go"], r["k"])
    everything = sorted({name(r) for r in M}, key=lambda x: (exam.LEVELS.index(x[0]),) + x[1:])
    if lesson <= 3:
        return everything
    seed = "".join(r["seal"] for r in done.values())        # fixed by the finished scores: nobody can choose it
    three = random.Random(seed).sample(everything, min(3, len(everything)))
    return sorted(set(three) | {name(r) for r in M if not r["right"]}, key=everything.index)


def sheet(results, answers, lesson, test):
    P = picked(results, lesson)
    if not P:
        raise SystemExit("Lesson %d has no scored test yet." % lesson)
    A = {key(r) + (r["k"],): r["text"] for r in answers}
    for level, go, k in P:
        q = test((lesson, level, go))[k - 1]
        print("%s%d.%d  %s\n   AI4: %s\n   key: %s\n   lesson: %s\n" % (level, go, k, q["q"], A[(lesson, level, go, k)], q["key"], q["line"]))


def compare(results, lesson, text):
    """({"easy1.1": true}, the ones where we differ). Refused unless exactly the picked ones are marked."""
    want = ["%s%d.%d" % x for x in picked(results, lesson)]
    try:
        mine = {k: {"right": True, "wrong": False}[v] for k, v in (x.split("=") for x in text.split())}
    except (KeyError, ValueError):
        raise SystemExit("REFUSED: write each one as easy1.1=right or easy1.1=wrong.")
    if not want or sorted(mine) != sorted(want) or len(text.split()) != len(want):
        raise SystemExit("REFUSED: mark exactly these: " + " ".join(want))
    theirs = {"%s%d.%d" % (r["level"], r["go"], r["k"]): r["right"] for r in results if r["what"] == "mark" and r["lesson"] == lesson}
    return mine, [k for k in want if mine[k] != theirs[k]]


def closing(school, code, lesson, answers, results, saves, alarms=(), files=None, prices=()):
    """The row about the evening. Nobody may read half an evening as a whole one."""
    inside = lambda t: school[0] <= t <= school[1]
    at = lambda r: D.datetime.fromisoformat(r["t"])
    P = [r["level"] for r in results if r["what"] == "score" and r["passed"] and r["lesson"] == lesson]
    done = {key(r) for r in results if r["what"] == "score"}
    begun = {}
    for r in answers:
        if key(r) not in done:
            begun[key(r)] = begun.get(key(r), 0) + 1
    S = [x for x in saves if inside(x)]
    how = "WHOLE" if P == list(exam.LEVELS) else "NEVER BEGAN" if not S else "CUT SHORT"
    return dict(how=how, lesson=lesson, code=code, passed=P, unfinished=["lesson %d, %s, try %d: %d answers, no score" % (*k, n) for k, n in begun.items()],
                alarms=[dict(t=r["t"], said=r["said"]) for r in alarms if inside(at(r))], files=files, prices=facts.three([r for r in prices if inside(at(r))]), last_save=max(S).isoformat() if S else None, began=school[0].isoformat(), until=school[1].isoformat())


def worked(a, b):
    """Minutes of the school day between two moments."""
    a, b, n = a.astimezone(NY), b.astimezone(NY), 0
    day = a.date()
    while day <= b.date():
        if day.weekday() < 5:
            s, e = (D.datetime.combine(day, D.time(h), NY) for h in (9, 19))
            n += max(0, (min(b, e) - max(a, s)).total_seconds() / 60)
        day += D.timedelta(days=1)
    return n


def silent(now, ai4, manager, answers, results, mine, size, school=None):
    """Who should have acted and didn't. school: (from, until) of the evening that runs now. ai4, manager: the moments of their saves. size(at): how many questions a test has."""
    now, out = now.astimezone(NY), []
    close = now.replace(hour=16, minute=0, second=0, microsecond=0)
    at = lambda r: D.datetime.fromisoformat(r["t"])
    if school and school[0] <= now <= school[1]:            # nobody has to have begun anything: silence itself is the sign
        moves = [x for x in ai4 + manager if x >= school[0]]
        since = max(moves + [school[0]])
        over = {r["level"] for r in results if r["what"] == "score" and r["passed"] and at(r) >= school[0]} >= set(exam.LEVELS)
        if not over and (now - since).total_seconds() / 60 > STILL:
            out.append("NOTHING MOVES: the last save of the evening was at %s. LOOK into both windows. Only when neither has done anything for 10 minutes it has stopped" % since.astimezone(NY).strftime("%H:%M") if moves else
                       "THE EVENING NEVER BEGAN: no save since %s" % since.astimezone(NY).strftime("%H:%M"))
    if now.weekday() < 5:
        if now.hour >= 18 and not any(x >= close.replace(hour=9) for x in ai4):
            out.append("AI4 IS SILENT: nothing saved today (right only when the market was closed)")
        late = [x for x in ai4 if x >= close]
        if late and not any(x >= late[0] for x in manager) and worked(late[0], now) > LATE:
            out.append("THE MANAGER IS SILENT: AI4 saved its day at %s, and the manager hasn't saved since" % late[0].astimezone(NY).strftime("%H:%M"))
    scored = {key(r): at(r) for r in results if r["what"] == "score"}
    groups = {}
    for r in answers:
        groups.setdefault(key(r), []).append(at(r))
    for t, times in groups.items():
        if t not in scored and len(times) >= size(t) and worked(max(times), now) > LATE:
            out.append("THE MANAGER IS SILENT: the test of lesson %d, %s, try %d is answered and not scored" % t)
    for lesson in sorted({t[0] for t in scored}):
        want = {"%s%d.%d" % x for x in picked(results, lesson)}
        have = {k for r in mine if r["lesson"] == lesson for k in r["marks"]}
        hard = [v for t, v in scored.items() if t[0] == lesson]
        if want - have and worked(max(hard), now) > MINE_LATE:
            out.append("THE CONSULTANT IS LATE: lesson %d is scored and not marked again. Tell the owner" % lesson)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if save.role() or not a or (a[0], len(a)) not in (("sheet", 2), ("mark", 3), ("watch", 1), ("open", 4), ("close", 1)) or len(a) > 1 and not a[1].isdigit():
        sys.exit(__doc__)
    try:
        if a[0] == "open":
            def read(path):
                p = os.path.join(a[3], os.path.basename(path))
                return open(p).read() if os.path.exists(p) else None
            n = int(a[1])
            bad = ["%s %d" % (v, k) for v in exam.LEVELS for k in (1, 2) if not read("lesson_%d_%s_%d.json" % (n, v, k)) or exam.unsound(json.loads(read("lesson_%d_%s_%d.json" % (n, v, k))), n)]
            if bad:
                sys.exit("REFUSED: no sound test: " + ", ".join(bad))
            t = D.datetime.now(D.timezone.utc).replace(microsecond=0)
            sys.exit(print(json.dumps({"lesson": n, "code": exam.code(n, read), "files": exam.parts(n, read), "from": t.isoformat(), "until": (t + D.timedelta(minutes=int(a[2]))).isoformat()})))
        save.PRIVATE = PRIVATE
        fetch()
        E, A = rows("manager", record.folder("manager") + "/exams.jsonl"), rows("ai4", record.folder("ai4") + "/exam.jsonl")
        if a[0] == "sheet":
            sheet(E, A, int(a[1]), exam.test)
        elif a[0] == "mark":
            marks, differ = compare(E, int(a[1]), a[2])
            path = os.path.join(PRIVATE, MARKS)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a") as f:
                f.write(json.dumps(dict(lesson=int(a[1]), marks=marks, differ=differ, t=D.datetime.now(D.timezone.utc).isoformat(timespec="seconds"))) + "\n")
            print("saved in %s. Commit and push it.\n%s" % (path, "WE DIFFER ON: " + " ".join(differ) if differ else "The manager and I agree on all %d." % len(marks)))
        elif a[0] == "close":
            w = json.loads(exam.of_manager("watch.json") or "{}")
            if not w:
                sys.exit("REFUSED: no evening was opened.")
            row = closing(tuple(D.datetime.fromisoformat(w[k]) for k in ("from", "until")), w["code"], w["lesson"], A, E, saves("ai4") + saves("manager"),
                          [json.loads(x) for x in open(ALARMS)] if os.path.exists(ALARMS) else [], w.get("files"), rows("ai4", record.folder("ai4") + "/prices.jsonl"))
            path = os.path.join(PRIVATE, "consultant", "evenings.jsonl")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a") as f:
                f.write(json.dumps(dict(row, rehearsal=record.REHEARSAL, t=D.datetime.now(D.timezone.utc).isoformat(timespec="seconds"))) + "\n")
            print("\n".join("%s: %s" % x for x in row.items()) + "\nsaved in %s. Commit and push it." % path)
        else:
            w = json.loads(exam.of_manager("watch.json") or "{}")
            school = tuple(D.datetime.fromisoformat(w[k]) for k in ("from", "until")) if w else None
            S = silent(D.datetime.now(D.timezone.utc), saves("ai4"), saves("manager"), A, E, rows("consultant", MARKS),
                       lambda t: len(exam.test(t) or [0] * 8), school)
            if S:
                os.makedirs(os.path.dirname(ALARMS), exist_ok=True)
                with open(ALARMS, "a") as f:
                    f.write(json.dumps(dict(t=D.datetime.now(D.timezone.utc).isoformat(timespec="seconds"), said=S)) + "\n")
            print("\n".join(S) or "NOBODY IS SILENT")
            sys.exit(1 if S else 0)
    except save.Stop as e:
        print("THE CLOCK COULD NOT LOOK: %s" % e)
        sys.exit(2)
