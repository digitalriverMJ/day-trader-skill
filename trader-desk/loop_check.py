#!/usr/bin/env python3
"""Is the learning loop joined up? (Jose, 27 Dec 2026: "a full audit that our learning algorithm is working with the brain").
Runs at the end of every brain_export.py. Reads only. One line per check, OK or FAULT; a FAULT goes into the evening report.
  1 every real trade in the table has a review            2 the brain holds the same files as the desk
  3 window 4's ledger chain is whole                      4 every idea it tested is in its idea memory, same verdict
  5 every live card has its frozen promise in window 4's own notebook (else its live score cannot run), and has passed all looks"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drift_alarm  # noqa: E402

ROOT = os.path.dirname(HERE)
LEARN = os.path.join(ROOT, "trader", "desk", "learn")
PRIV = os.environ.get("DESK_FILES", "/home/user/day-trader-desk-files")
KNOWN = {"w4-gap-confirm-early": "a typing slip that ran the rule of w4-gap-confirm again",
         "w4-smooth-long": "passed the lab but failed the check written before the test"}


def lines(text):
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def notebook(name, ref):
    return subprocess.run(["git", "-C", PRIV, "show", "%s:learner/research/%s" % (ref, name)], capture_output=True, check=True).stdout.decode()


def main():
    bad = []

    def say(what, faults):
        print("  loop check: %-58s %s" % (what, "OK" if not faults else "FAULT: %s" % "; ".join(map(str, faults))[:400]))
        bad.extend(faults)
    T = [t for t in lines(open(os.path.join(LEARN, "trade_table.jsonl")).read()) if drift_alarm.real(t)]
    R = {r["trade_id"] for r in lines(open(os.path.join(LEARN, "analyst_reviews.jsonl")).read())}
    say("%d real trades, each with a review" % len(T), [t["trade_id"] for t in T if t["trade_id"] not in R])
    same = ("trade_table.jsonl", "analyst_reviews.jsonl", "lessons.jsonl", "findings.jsonl", "jose_lessons.md")
    say("the brain holds the desk's own files", [f for f in same if not os.path.exists(os.path.join(PRIV, "trader", "brain", f)) or
        open(os.path.join(LEARN, f), "rb").read() != open(os.path.join(PRIV, "trader", "brain", f), "rb").read()])
    subprocess.run(["git", "-C", PRIV, "fetch", "-q", "origin", "claude/learner-notebook"], check=True)
    ref = subprocess.run(["git", "-C", PRIV, "rev-parse", "FETCH_HEAD"], capture_output=True, check=True).stdout.decode().strip()
    L, p, broken = lines(notebook("ledger.jsonl", ref)), "start", []
    for i, r in enumerate(L):
        x = hashlib.sha256((p + json.dumps({k: v for k, v in r.items() if k != "hash"}, sort_keys=True)).encode()).hexdigest()[:16]
        if x != r["hash"]:
            broken.append("line %d changed" % (i + 1))
        p = r["hash"]
    say("window 4's ledger, %d lines, chain whole" % len(L), broken)
    M, last = {m["id"]: m for m in lines(notebook("idea_memory.jsonl", ref))}, {}
    for r in L:
        if r["kind"] in ("basics", "test"):
            last[r["id"]] = r
    f = [i + " not remembered" for i in last if i not in M and i not in KNOWN]
    f += [i + " remembered with another verdict" for i, r in last.items()
          if i in M and i not in KNOWN and r["kind"] == "test" and (M[i]["result"] == "PASS") != r["pass"]]
    say("%d tested ideas, all in the idea memory" % len(last), f)
    P, f = json.loads(notebook("credibility.json", ref))["cards"], []
    for c in json.load(open(os.path.join(ROOT, "research", "learner", "live.json")))["cards"]:
        b = open(os.path.join(ROOT, "research", "learner", "cards", c), "rb").read()
        s, name = hashlib.sha256(b).hexdigest()[:16], c[:-3].replace("_", "-")
        got = {r["kind"]: r["pass"] for r in L if r.get("sha") == s and r["kind"] in ("test", "sealed", "recheck", "confirm")}
        if not (got.get("test") and got.get("confirm") and (got.get("sealed") or got.get("recheck"))):
            f.append(name + " has not passed every look as it stands")
        if name not in P:
            f.append(name + " has no promise in window 4's notebook")
    say("live cards: exact text passed, promise on file", f)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
