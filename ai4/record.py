"""AI4's record: lines are added, never changed. Each line carries the fingerprint of the line before it, so a line
that is edited, removed or put in between shows at once (`python3 ai4/record.py` checks every file).
It shows tampering, it does not stop it: the copy on GitHub and the manager's check do the rest."""
import datetime as D
import fcntl
import hashlib
import json
import os
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FOLDER = os.environ.get("AI4_RECORD") or os.path.join(os.path.dirname(PROJECT), "day-trader-desk-files", "ai4", "record")


def seal(row):
    return hashlib.sha256(json.dumps({k: v for k, v in row.items() if k != "seal"}, sort_keys=True).encode()).hexdigest()


def read(name):
    """Every line of one file; stops with an error when the chain is broken."""
    rows, last = [], ""
    try:
        lines = open(os.path.join(FOLDER, name + ".jsonl")).read().splitlines()
    except FileNotFoundError:
        return rows
    for i, line in enumerate(lines, 1):
        try:
            r = json.loads(line)
        except ValueError:
            r = {}
        if r.get("before") != last or r.get("n") != i or r.get("seal") != seal(r):
            raise SystemExit("RECORD BROKEN: %s, line %d was changed, removed or added by hand. Tell the owner." % (name, i))
        rows.append(r)
        last = r["seal"]
    return rows


def add(name, check=None, /, **row):
    """Add one line. `check(rows)` runs while the file is held, so two calls at once cannot both pass it."""
    os.makedirs(FOLDER, exist_ok=True)
    with open(os.path.join(FOLDER, "." + name + ".lock"), "w") as hold:
        fcntl.flock(hold, fcntl.LOCK_EX)
        rows = read(name)
        if check:
            check(rows)
        row.update(n=len(rows) + 1, t=D.datetime.now(D.timezone.utc).isoformat(timespec="seconds"),
                   before=rows[-1]["seal"] if rows else "")
        row["seal"] = seal(row)
        with open(os.path.join(FOLDER, name + ".jsonl"), "a") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
    return row


if __name__ == "__main__":
    names = sorted(n[:-6] for n in os.listdir(FOLDER) if n.endswith(".jsonl")) if os.path.isdir(FOLDER) else []
    for n in names:
        r = read(n)
        print("%s: %d lines, unbroken, last seal %s" % (n, len(r), r[-1]["seal"][:16] if r else "none"))
    sys.exit(0 if names else print("no record yet"))
