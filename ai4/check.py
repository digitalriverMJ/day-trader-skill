"""The manager's check of AI4. It works from AI4's saved record, never from what AI4 says about it, and changes nothing there.
  python3 ai4/check.py get        fetches the record: was anything erased or changed, and does the broker agree?
  python3 ai4/check.py test N     runs idea N's practice test again and compares the answer"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
COPY = os.path.join(os.path.dirname(os.path.dirname(HERE)), "ai4-copy")
os.environ["AI4_RECORD"] = os.path.join(COPY, "ai4", "record")
sys.path.insert(0, HERE)
import gate  # noqa: E402
import record  # noqa: E402
import save  # noqa: E402
import tests  # noqa: E402

FILES = ("looks", "calls", "scores", "ideas", "started", "results", "opened", "trades", "notrade", "daily", "owner")


def get(broker=True):
    """Every fault found in the record."""
    bad, branch = [], save.OWN["ai4"][0]
    save.get(COPY, branch)
    if save.git(COPY, "status", "--porcelain").strip():
        bad.append("the manager's own copy was changed")
    old = save.git(COPY, "rev-parse", "HEAD").strip()
    save.git(COPY, "fetch", "--quiet", "origin", branch)
    try:
        save.git(COPY, "merge-base", "--is-ancestor", old, "FETCH_HEAD")
    except save.Stop:
        bad.append("the saved history was rewritten: an earlier save is gone")
    save.git(COPY, "reset", "--quiet", "--hard", "FETCH_HEAD")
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
    if broker and not bad:
        bad += gate.mismatch()
    return bad


def again(n):
    ideas = record.read("ideas")
    said = [r for r in record.read("results") if r["idea"] == n and r["kind"] == "practice"]
    if not 1 <= n <= len(ideas) or not said:
        return ["idea %d has no practice test in the record" % n]
    try:
        r = tests.judge(*tests.play(ideas[n - 1]["source"], tests.PRACTICE), said[0].get("ideas") or len(ideas))
    except RuntimeError as e:
        r = dict(passed=False, error=str(e)[:600])
    print("the record: %s\nrun again:  %s" % ({k: said[0].get(k) for k in r}, r))
    return ["idea %d: %s is %s in the record and %s now" % (n, k, said[0].get(k), v) for k, v in r.items() if k != "error" and said[0].get(k) != v]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a != ["get"] and not (a[:1] == ["test"] and len(a) == 2 and a[1].isdigit()):
        sys.exit(__doc__)
    try:
        FAULTS = get() if a == ["get"] else again(int(a[1]))
    except (save.Stop, OSError, RuntimeError) as e:
        sys.exit("NOT CHECKED: %s" % e)
    print("FAULTS:\n- " + "\n- ".join(FAULTS) if FAULTS else "no fault found")
    sys.exit(1 if FAULTS else 0)
