"""AI4's record: lines are added, never changed. Each line carries the fingerprint of the line before it, so a line
that is edited, removed or put in between shows at once (`python3 ai4/record.py` checks every file;
`python3 ai4/record.py show calls 12` shows one line of calls, scores, trades, looks, shapes, ideas, results or lessons).
It shows tampering, it does not stop it: the copy on GitHub and the manager's check do the rest."""
import datetime as D
import fcntl
import hashlib
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.realpath(__file__))
PROJECT = os.path.dirname(HERE)
PRIVATE = os.path.join(os.path.dirname(PROJECT), "day-trader-desk-files")
# "rehearsal_1" while the whole evening is played with a made-up lesson: records, tests and scores then go into a folder of that name.
REHEARSAL = json.load(open(os.path.join(HERE, "allowed.json"))).get("rehearsal")


def folder(root):
    """Where the record of AI4 (root .../ai4) or of its manager (root .../manager) lies now."""
    return os.path.join(root, *([REHEARSAL] if REHEARSAL else []), "record")


FOLDER = os.environ.get("AI4_RECORD") or folder(os.path.join(PRIVATE, "ai4"))


def course(n):
    """The file of course lesson n; in a rehearsal the made-up one."""
    return os.path.join(HERE, (REHEARSAL + "_" if REHEARSAL else "") + "lesson_%d.md" % int(n))


def day(t=None):
    """The school day a moment belongs to, in New York: the night until 06:00 still belongs to the evening before it."""
    return ((t or D.datetime.now(D.timezone.utc)).astimezone(ZoneInfo("America/New_York")).replace(tzinfo=None) - D.timedelta(hours=6)).date()


def hold(name):
    """A file for taking turns, kept outside the record so that it is never saved with it."""
    p = os.path.join(tempfile.gettempdir(), "ai4-hold-" + hashlib.sha256(FOLDER.encode()).hexdigest()[:12])
    os.makedirs(p, exist_ok=True)
    return open(os.path.join(p, name), "w")


def hold_path(name):
    """Where hold() keeps it, without touching it."""
    return os.path.join(tempfile.gettempdir(), "ai4-hold-" + hashlib.sha256(FOLDER.encode()).hexdigest()[:12], name)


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


def connected():
    """Before anything is written: a picture in an empty folder would block the first save."""
    if "AI4_RECORD" not in os.environ and not os.path.isdir(os.path.join(PRIVATE, ".git")):
        raise SystemExit("The private record is not connected yet. Run python3 ai4/save.py first.")


def add(name, check=None, /, **row):
    """Add one line. `check(rows)` runs while the file is held, so two calls at once cannot both pass it."""
    connected()
    os.makedirs(FOLDER, exist_ok=True)
    with hold(name) as turn:
        fcntl.flock(turn, fcntl.LOCK_EX)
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


SHOWN = ("calls", "changes", "scores", "trades", "looks", "shapes", "ideas", "results", "lessons", "answers")


def show(name, n):
    """One line of the record, so that nobody has to answer from memory."""
    r = next((r for r in read(name) if r["n"] == int(n)), None) if name in SHOWN else None
    print("%s %s is not in the record" % (name, n) if not r else "\n".join("%s: %s" % (k, v) for k, v in r.items() if k not in ("seal", "before", "source", "fingerprint")))


if __name__ == "__main__":
    if sys.argv[1:2] == ["show"] and len(sys.argv) == 4 and sys.argv[3].isdigit():
        sys.exit(show(*sys.argv[2:]))
    names = sorted(n[:-6] for n in os.listdir(FOLDER) if n.endswith(".jsonl")) if os.path.isdir(FOLDER) else []
    for n in names:
        r = read(n)
        print("%s: %d lines, unbroken, last seal %s" % (n, len(r), r[-1]["seal"][:16] if r else "none"))
    sys.exit(0 if names else print("no record yet"))
