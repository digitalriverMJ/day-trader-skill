"""The tests of every lesson: easy, then medium, then hard. All three passed, in that order, opens the next lesson. The manager scores
(the owner, 29 Dec 2026). The questions and the key lie in the manager's folder; AI4 gets the questions through this program, never the key.

AI4:      python3 ai4/exam.py                          the questions of the test that is open now
          python3 ai4/exam.py answer K "my answer"     once for each question
Manager:  python3 ai4/exam.py answers                  the answers beside the key. What a program can mark is marked
          python3 ai4/exam.py mark K right|wrong "why"      the ones in words, by the key and nothing else
          python3 ai4/exam.py done                     the score. At most one wrong in eight passes
          python3 ai4/exam.py ask K "question?"        after the score: at most three questions a test, to find out whether it understood.
                                                       I don't give the answer away, and I write no numbers of my own
          python3 ai4/exam.py reply K understood|not "why"   what its reply showed: understood, or only learned by heart
Both:     python3 ai4/exam.py scores                   every test so far: is it learning?

A failed test is never taken again: the next try has new questions. Not enough new questions: it waits.
A test is a file manager/exams/lesson_1_easy_1.json (the last number is the try), a list of {"q": question, "key": answer,
"line": the words of the course lesson that the answer comes from, copied exactly (or a list of them),
"kind": "number", "time" (05:30), "choice" (a word of the question) or "words", "room": how far off a number may be, "picture": a file beside it}.
A question that divides (percent of the open) accepts any sensible divisor: "room" must be wide enough for the open and the high."""
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402
import save  # noqa: E402

LEVELS = ("easy", "medium", "hard")
QUESTIONS = 3
HOW = dict(number=" [one number, nothing else]", time=" [one time like 09:15, nothing else]", choice=" [the word or words of the choice, nothing else]", words=" [in my own words]")
GIVEN = re.compile(r"\b(the (right )?answer (is|was)|should have (been|said)|correct answer|buy|sell|you should|next trade)\b", re.I)


def of_manager(path, binary=False):
    """A file of the manager's folder. AI4's window reads it from the manager's branch, where AI4 can't write or look by itself."""
    if record.REHEARSAL and not path.startswith(("exams/sealed", "prices/")):
        path = record.REHEARSAL + "/" + path
    if save.role() == "manager":
        p = os.path.join(save.PRIVATE, "manager", path)
        return open(p, "rb" if binary else "r").read() if os.path.exists(p) else None
    save.git(save.PRIVATE, "fetch", "--quiet", "origin", "refs/heads/" + save.OWN["manager"][0])
    r = subprocess.run(["git", "-C", save.PRIVATE, "show", "FETCH_HEAD:manager/" + path], capture_output=True, timeout=60)
    return None if r.returncode else r.stdout if binary else r.stdout.decode()


def results():
    return [json.loads(x) for x in (of_manager("record/exams.jsonl") or "").splitlines()]


def passed(rows=None):
    """{"1": ["easy", "medium"]}: the tests passed for each lesson, in the order they were passed."""
    out = {}
    for r in results() if rows is None else rows:
        if r["what"] == "score" and r["passed"]:
            out.setdefault(str(r["lesson"]), []).append(r["level"])
    return out


def now(rows=None):
    """(lesson, level, try) that is open now."""
    rows = results() if rows is None else rows
    P, n = passed(rows), 1
    while P.get(str(n), []) == list(LEVELS):
        n += 1
    level = LEVELS[len(P.get(str(n), []))]
    return n, level, 1 + sum(r["what"] == "score" and (r["lesson"], r["level"]) == (n, level) for r in rows)


def test(at):
    text = of_manager("exams/lesson_%d_%s_%d.json" % at)
    Q = json.loads(text) if text else None
    return Q if Q and not unsound(Q, at[0]) else None      # a sheet that doesn't point to the lesson is no test


def unsound(Q, lesson):
    """The questions whose answer doesn't name a real line of the lesson, or whose key isn't the kind it says."""
    flat = lambda x: " ".join(x.replace("*", "").split())
    path = record.course(lesson)
    text = flat(open(path).read()) if os.path.exists(path) else ""
    lines = [q.get("line") or [] for q in Q]
    lines = [[x] if isinstance(x, str) else x for x in lines]
    shape = dict(number=r"-?\d+(\.\d+)?", time=r"([01]\d|2[0-3]):[0-5]\d", choice=r"(?!-?[\d.:]+$).+", words=r"(?s).+")
    odd = lambda q: not re.fullmatch(shape.get(q.get("kind"), r"(?!)"), str(q.get("key", "")))
    return [k for k, L in enumerate(lines, 1) if odd(Q[k - 1]) or not L or any(len(flat(x)) < 12 or flat(x) not in text for x in L)]


def sheet(at, read=None):
    """The fingerprint of the lesson and of this test with its key. AI4 saves it with every answer, and the manager marks only when his is the same."""
    text, path = (read or of_manager)("exams/lesson_%d_%s_%d.json" % tuple(at)), record.course(at[0])
    return hashlib.sha256((open(path).read() + "\n" + (text or "")).encode()).hexdigest()[:16]



def code(n, read=None):
    """One short code for a lesson and its six tests with their keys."""
    return hashlib.sha256("".join(sheet((n, v, k), read) for v in LEVELS for k in (1, 2)).encode()).hexdigest()[:12]



def parts(n, read=None):
    """What the code is made of, so that anybody can take the same files and count again."""
    fp = lambda x: hashlib.sha256((x or "").encode()).hexdigest()[:16]
    P = {"lesson_%d.md" % n: fp(open(record.course(n)).read())}
    P.update({"lesson_%d_%s_%d.json" % (n, v, k): fp((read or of_manager)("exams/lesson_%d_%s_%d.json" % (n, v, k))) for v in LEVELS for k in (1, 2)})
    return P


def pinned(n):
    """The consultant writes the code of the tests that were checked into watch.json, before the evening. Nobody answers or marks from others."""
    w = json.loads(of_manager("watch.json") or "{}")
    if w.get("lesson") != n:
        raise SystemExit("STOP: the consultant hasn't opened lesson %d. Tell the consultant." % n)
    if w.get("code") != code(n):
        raise SystemExit("STOP: the lesson or a test isn't the one that was checked: %s here, %s agreed. Tell the consultant." % (code(n), w.get("code")))
    return w["code"]


def given(at):
    return {r["k"]: r for r in record.read("exam") if (r["lesson"], r["level"], r["go"]) == tuple(at)}


def show():
    at = now()
    import practice
    if practice.left(at):
        return print("Lesson %d, %s test: " % at[:2] + practice.left(at) + ". python3 ai4/practice.py")
    Q = test(at)
    if not Q:
        print("Lesson %d, %s, try %d: there is no test ready. Tell my manager." % at)
        return
    mine = given(at)
    print("LESSON %d, %s test, try %d. %d questions." % (*at, len(Q)))
    for k, q in enumerate(Q, 1):
        print("%d%s  %s%s" % (k, " (answered)" if k in mine else "", q["q"], HOW[q["kind"]]))
        if q.get("picture") and re.fullmatch(r"[\w-]+\.png", q["picture"]):
            path = os.path.join(record.FOLDER, "pictures", "exam_%d_%s_%d_%s" % (*at, q["picture"]))
            if not os.path.exists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, "wb").write(of_manager("exams/" + q["picture"], True))
            print("   picture: " + path)


def answer(k, text):
    at, k = now(), int(k)
    import practice
    if practice.left(at):
        raise SystemExit("REFUSED: %s. python3 ai4/practice.py" % practice.left(at))
    Q = test(at)
    if not Q or not 1 <= k <= len(Q) or k in given(at):
        raise SystemExit("REFUSED: question %d isn't open, or it has its answer." % k)
    pinned(at[0])
    record.add("exam", lesson=at[0], level=at[1], go=at[2], k=k, text=text, sheet=sheet(at))
    left = len(Q) - len(given(at))
    print("saved. %s" % ("%d to go" % left if left else "That was the last one. Now save.py, then tell my manager."))


# ---- the manager's side
def marks(at):
    return {r["k"]: r for r in results() if r["what"] == "mark" and (r["lesson"], r["level"], r["go"]) == tuple(at)}


def by_program(q, text):
    """True, False, or None when a person has to read it."""
    if q["kind"] == "choice":
        return text.strip(" .\"'").lower() == str(q["key"]).lower()
    if q["kind"] == "time":
        T = re.findall(r"\b(\d{1,2}):(\d\d)\b", text)
        return len(T) == 1 and "%02d:%s" % (int(T[0][0]), T[0][1]) == str(q["key"])
    if q["kind"] == "number":
        N = re.findall(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
        return len(N) == 1 and abs(float(N[0]) - float(q["key"])) <= float(q.get("room", 0)) + 1e-9
    return None


def keep(**row):
    from quiz import own
    with own():
        return record.add("exams", **row)


def answers():
    at = now()
    Q, A = test(at), given(at)
    if not Q or len(A) < len(Q):
        raise SystemExit("Lesson %d, %s, try %d: " % at + ("%d of %d answered. Nothing to mark yet." % (len(A), len(Q)) if Q else "there is no test. Tell the consultant."))
    pinned(at[0])
    other = [k for k in A if A[k].get("sheet") != sheet(at)]
    if other:
        raise SystemExit("NOT MARKED: AI4 answered question %s from another version of the lesson or the test than mine. Tell the consultant." % ", ".join(map(str, other)))
    M = marks(at)
    for k, q in enumerate(Q, 1):
        auto = by_program(q, A[k]["text"])
        if k not in M and auto is not None:
            M[k] = keep(what="mark", lesson=at[0], level=at[1], go=at[2], k=k, right=auto, why="marked by the program")
        print("%d  %s\n   AI4: %s\n   key: %s\n   lesson: %s\n   %s" % (k, q["q"], A[k]["text"], q["key"], q["line"], "MARK IT" if k not in M else "right" if M[k]["right"] else "wrong"))


def mark(k, word, why):
    at, k = now(), int(k)
    Q = test(at) or []
    if not 1 <= k <= len(Q) or Q[k - 1]["kind"] != "words" or k not in given(at) or k in marks(at):
        raise SystemExit("REFUSED: question %d isn't waiting for my mark." % k)
    pinned(at[0])
    if len(why.split()) < 5:
        raise SystemExit("REFUSED: say why, by the key, at least 5 words.")
    keep(what="mark", lesson=at[0], level=at[1], go=at[2], k=k, right=word == "right", why=why)
    print("saved")


def done():
    at = now()
    Q, M = test(at) or [], marks(at)
    if not Q or len(M) < len(Q):
        raise SystemExit("REFUSED: %d of %d questions are marked." % (len(M), len(Q)))
    pinned(at[0])
    right = sum(r["right"] for r in M.values())
    ok = len(Q) - right <= len(Q) // 8
    keep(what="score", lesson=at[0], level=at[1], go=at[2], right=right, of=len(Q), passed=ok)
    message = "Lesson %d, %s test, try %d: %d of %d. %s" % (*at, right, len(Q), "Passed." if ok else "Not passed. The next try has new questions.")
    say(message)


def say(message):
    from quiz import own
    with own():
        record.add("told", message=message)
    print("Saved. Send exactly this:\n" + message)


def scored():
    return {(r["lesson"], "%s %d" % (r["level"], r["go"])) for r in results() if r["what"] == "score"}


def last():
    S = [r for r in results() if r["what"] == "score"]
    if not S:
        raise SystemExit("REFUSED: score a test first.")
    return S[-1]["lesson"], S[-1]["level"], S[-1]["go"]


def ask(k, text):
    at, k = last(), int(k)
    rows, A = [r for r in results() if (r["lesson"], r["level"], r["go"]) == at], given(at)
    if k not in A or k in [r["k"] for r in rows if r["what"] == "asked"] or sum(r["what"] == "asked" for r in rows) >= QUESTIONS:
        raise SystemExit("REFUSED: a question of the last test, each one once, and at most %d for a test." % QUESTIONS)
    if not text.strip().endswith("?") or GIVEN.search(text) or re.search(r"\d", text) or len(text.split()) > 60:
        raise SystemExit("REFUSED: one question, at most 60 words, without numbers of my own, and without giving the answer away or advice to trade.")
    keep(what="asked", lesson=at[0], level=at[1], go=at[2], k=k, text=text)
    say('Lesson %d, %s test, question %d. You answered: "%s". %s' % (*at[:2], k, A[k]["text"][:300], text.strip()))


def reply(k, word, why):
    k, name = int(k), lambda r: (r["lesson"], r["level"], r["go"])
    done = {name(r) for r in results() if r["what"] == "reply" and r["k"] == k}
    at = next((name(r) for r in reversed(results()) if r["what"] == "asked" and r["k"] == k and name(r) not in done), last())   # also when the next test is scored already
    rows = [r for r in results() if name(r) == at and r.get("k") == k]
    if not any(r["what"] == "asked" for r in rows) or any(r["what"] == "reply" for r in rows) or len(why.split()) < 8:
        raise SystemExit("REFUSED: only once, for a question I asked, and with why in at least 8 words.")
    keep(what="reply", lesson=at[0], level=at[1], go=at[2], k=k, understood=word == "understood", why=why)
    print("saved")


def table(rows=None):
    """Every lesson with its scores, and the same level compared over the lessons: the first try only, because a second try is easier."""
    rows = results() if rows is None else rows
    S = [r for r in rows if r["what"] == "score"]
    if not S:
        return ["- no test taken yet"]
    L = ["| Lesson | Easy | Medium | Hard |", "|---|---|---|---|"]
    for n in sorted({r["lesson"] for r in S}):
        cell = lambda lv: ", then ".join("%d of %d%s" % (r["right"], r["of"], "" if r["passed"] else " (failed)") for r in S if (r["lesson"], r["level"]) == (n, lv)) or "-"
        L.append("| %d | %s |" % (n, " | ".join(cell(lv) for lv in LEVELS)))
    L.append("")
    for lv in LEVELS:
        F = [r for r in S if r["level"] == lv and r["go"] == 1]
        if len(F) >= 4:
            h, share = len(F) // 2, lambda x: 100 * sum(r["right"] for r in x) / sum(r["of"] for r in x)
            L.append("- %s, first tries: %.0f%% right in the first %d lessons, %.0f%% in the last %d" % (lv.capitalize(), share(F[:h]), h, share(F[-h:]), h))
    A = [r for r in rows if r["what"] == "reply"]
    if A:
        L.append("- After the manager's questions: understood %d of %d" % (sum(r["understood"] for r in A), len(A)))
    L.append("- A test shows what it knows about the lesson. Only its calls on the live chart show whether that helps.")
    return L


if __name__ == "__main__":
    a, boss = sys.argv[1:], save.role() == "manager"
    if boss:
        import check  # noqa: F401  (it points the record at the manager's copy of AI4's)
    todo = {"answers": (answers, 0), "mark": (mark, 3), "done": (done, 0), "ask": (ask, 2), "reply": (reply, 3)} if boss else {"answer": (answer, 2)}
    import practice
    todo["scores"] = (lambda: print("\n".join(table() + practice.table(scored()))), 0)
    try:
        if not a and not boss:
            show()
        elif a and a[0] in todo and len(a) == 1 + todo[a[0]][1] and (len(a) < 2 or a[1].isdigit()):
            if a[0] == "mark" and a[2] not in ("right", "wrong") or a[0] == "reply" and a[2] not in ("understood", "not"):
                sys.exit(__doc__)
            todo[a[0]][0](*a[1:])
        else:
            sys.exit(__doc__)
    except save.Stop as e:
        sys.exit("NOT NOW: %s" % e)
