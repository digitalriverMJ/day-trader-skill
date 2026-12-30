"""The consultant's check of the manager's own book: nobody checks their own (our partner, 30 Dec 2026). It only reads.

    AI4_BOOK=folder python3 ai4/check_manager.py          folder: a copy of the manager's branch, fetched by the consultant

It is on nobody's list in lock.py, so neither the manager nor AI4 can run it. Every *.jsonl is read, not only the ones named here."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import record  # noqa: E402

EXPECTED = ("notes", "pushed", "told", "seen", "checked", "bells", "charts", "thinking")
LOOSE = ("seen",)                                          # the list of saves it has seen: plain lines without a chain


def book(folder):
    """[(file, lines, what is wrong or None)]"""
    out = []
    for p in sorted(glob.glob(os.path.join(folder, "**", "*.jsonl"), recursive=True)):
        name, last, bad = os.path.relpath(p, folder)[:-6], "", None
        rows = [json.loads(x) for x in open(p).read().splitlines()]
        if os.path.basename(name) in LOOSE:
            out.append((name, len(rows), None if all(r.get("save") for r in rows) else "a line without its save"))
            continue
        for i, r in enumerate(rows, 1):
            if r.get("before") != last or r.get("n") != i or r.get("seal") != record.seal(r):
                bad = "line %d was changed, removed or added by hand" % i
                break
            if i > 1 and r["t"] < rows[i - 2]["t"]:
                bad = "line %d is older than the line before it" % i
                break
            last = r["seal"]
        for r in rows if os.path.basename(name) == "charts" else ():
            if not glob.glob(os.path.join(folder, "**", r["picture"]), recursive=True):
                bad = bad or "chart %d has no picture" % r["n"]
        out.append((name, len(rows), bad))
    return out


if __name__ == "__main__":
    B = book(os.environ["AI4_BOOK"])
    for name, n, bad in B:
        print("%-28s %4d lines  %s" % (name, n, bad or "ok"))
    there = {os.path.basename(b[0]) for b in B}
    for x in EXPECTED:
        if x not in there:
            print("%-28s    not there yet" % x)
    print("ALL OK" if B and not any(b[2] for b in B) else "WRONG")
