"""The manager's check of AI4. It works from AI4's saved record, never from what AI4 says about it, and changes nothing there.
  python3 ai4/check.py get        fetches the record: was anything erased or changed, and does the broker agree?
  python3 ai4/check.py show N     idea N in the order of the check: idea, guess, rules, tests, lessons
  python3 ai4/check.py test N     runs idea N's practice test again and compares the answer"""
import datetime as D
import glob
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
COPY = os.path.join(os.path.dirname(os.path.dirname(HERE)), "ai4-copy")
sys.path.insert(0, HERE)
import record  # noqa: E402
os.environ["AI4_RECORD"] = record.FOLDER = record.folder(os.path.join(COPY, "ai4"))
import gate  # noqa: E402
import save  # noqa: E402
import tests  # noqa: E402

FILES = ("ready", "aims", "looks", "calls", "changes", "scores", "ideas", "started", "results", "opened", "runs", "peeks", "views", "pages", "shortened", "refused", "lines", "wakes", "shapes", "waits", "passes", "ends", "missed", "markets", "steps", "trades", "notrade", "daily", "owner", "lessons", "wrong", "blocked", "quiz", "mirror", "exam", "practice", "answers")
SEEN = os.path.join(save.PRIVATE, "manager", "record", "seen.jsonl")


def get(broker=True):
    """Every fault found in the record."""
    bad, branch = [], save.OWN["ai4"][0]
    save.get(COPY, branch)
    if save.git(COPY, "status", "--porcelain").strip():
        bad.append("the manager's own copy was changed")
    old = save.git(COPY, "rev-parse", "HEAD").strip()
    save.git(COPY, "fetch", "--quiet", "origin", branch)
    if not os.path.isdir(os.path.join(save.PRIVATE, ".git")):
        raise save.Stop("run python3 ai4/save.py first: the manager's own notes are not here")
    seen = [json.loads(x)["save"] for x in open(SEEN)] if os.path.exists(SEEN) else []
    try:                                                   # the manager's own list, where AI4 can't write
        for x in {old, *seen[-1:]}:
            save.git(COPY, "merge-base", "--is-ancestor", x, "FETCH_HEAD")
    except save.Stop:
        bad.append("the saved history was rewritten: an earlier save is gone")
    save.git(COPY, "reset", "--quiet", "--hard", "FETCH_HEAD")
    head = save.git(COPY, "rev-parse", "HEAD").strip()
    if not bad and head not in seen:
        os.makedirs(os.path.dirname(SEEN), exist_ok=True)
        with open(SEEN, "a") as f:
            f.write(json.dumps(dict(save=head)) + "\n")
    line = save.git(COPY, "rev-list", "--reverse", "--first-parent", "HEAD").split()
    for a, b in zip(line, line[1:]):
        bad += ["%s lost or changed something in save %s" % (p, b[:7]) for p in save.shrunk(COPY, a, b)]
    for name in FILES:
        try:
            rows = record.read(name)
        except SystemExit as e:
            bad.append(str(e))
            continue
        if name == "looks":
            for r in rows:
                p = os.path.join(record.FOLDER, "pictures", r["picture"])
                if not os.path.exists(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != r["fingerprint"]:
                    bad.append("the picture of look %d is missing or changed" % r["n"])
        print("%s: %d lines" % (name, len(rows)))
    if not bad:
        done = {(r["idea"], r["kind"]) for r in record.read("results")}
        bad += ["idea %d: its %s test was started and has no result" % (r["idea"], r["kind"]) for r in record.read("started") if (r["idea"], r["kind"]) not in done]
        for r in record.read("ideas"):
            if not any(open(p).read() == r["source"] for p in glob.glob(os.path.join(COPY, "ai4", "ideas", "**", "*.py"), recursive=True)):
                bad.append("idea %d: no rules file is the same as the rules that were tested" % r["n"])
    if broker and not bad:
        bad += gate.mismatch()
    return bad


def course():
    """Days without a finished lesson. A remark for the evening and no fault of the record: it must never stop the manager's own work (31 Dec 2026)."""
    out, lessons = [], record.read("lessons")
    for d in sorted({r["day"] for r in record.read("daily")})[:-1]:      # today's lesson may still come
        learned = {r["n"] for r in lessons if r["what"] == "learned" and day_of(r) == d}
        if not any(r["what"] == "used" and r["lesson"] in learned and day_of(r) == d for r in lessons):
            out.append("%s: no lesson that was also used on a chart" % d)
    return out


def day_of(r):
    return record.day(D.datetime.fromisoformat(r["t"])).isoformat()


def show(n):
    ideas = record.read("ideas")
    if not 1 <= n <= len(ideas):
        return ["there is no idea %d" % n]
    r, rows = ideas[n - 1], [x for f in ("opened", "started", "results") for x in record.read(f) if x["idea"] == n]
    print("1 IDEA %s, saved %s\n  comes from: %s\n  guess: %s\n2 RULES\n%s\n3 AND 4 TESTS AND NUMBERS" % (r["name"], r["t"], r.get("base"), r["guess"], r["source"]))
    for x in sorted(rows, key=lambda x: x["t"]):
        print("  ", {k: v for k, v in x.items() if k not in ("seal", "before", "n")})
    print("5 LESSONS")
    for x in record.read("lessons")[-10:]:
        print("  ", {k: v for k, v in x.items() if k not in ("seal", "before")})
    return ["idea %d was tested before it was saved" % n for x in rows if x["t"] < r["t"]][:1]


def again(n):
    ideas = record.read("ideas")
    said = [r for r in record.read("results") if r["idea"] == n and r["kind"] == "practice"]
    if not 1 <= n <= len(ideas) or not said:
        return ["idea %d has no practice test in the record" % n]
    try:
        trades, table = tests.play(ideas[n - 1]["source"], tests.PRACTICE, tests.yardstick(ideas[n - 1]))
        r = tests.judge(trades, table, said[0].get("ideas") or len(ideas))
        base = ideas[n - 1].get("base", "")
        if base.startswith("from "):
            runs = {x["idea"]: x["trades"] for x in record.read("runs")}
            mine = [[t["day"].isoformat(), t["at"], t["side"], t["stop"], round(float(t["r"]), 4)] for t in trades]
            r.update(tests.compared(mine, runs[int(base.split()[1].strip(":"))], r["bar"]))
            r["passed"] = r["passed"] and r["changed"] and r["better"]
    except RuntimeError as e:
        r = dict(passed=False, error=str(e)[:600])
    print("the record: %s\nrun again:  %s" % ({k: said[0].get(k) for k in r}, r))
    return ["idea %d: %s is %s in the record and %s now" % (n, k, said[0].get(k), v) for k, v in r.items() if k != "error" and said[0].get(k) != v]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a != ["get"] and not (a[:1] in (["test"], ["show"]) and len(a) == 2 and a[1].isdigit()):
        sys.exit(__doc__)
    try:
        FAULTS = get() if a == ["get"] else (again if a[0] == "test" else show)(int(a[1]))
    except (save.Stop, OSError, RuntimeError) as e:
        sys.exit("NOT CHECKED: %s" % e)
    print("FAULTS:\n- " + "\n- ".join(FAULTS) if FAULTS else "no fault found")
    sys.exit(1 if FAULTS else 0)
