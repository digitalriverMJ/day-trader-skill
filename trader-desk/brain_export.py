#!/usr/bin/env python3
"""Copy the desk's brain, and window 4's idea memory, into trader/brain/ of the private repo, so every window reads one brain.
From the desk: trades, reviews, lessons, findings, Jose's lessons, HANDOVER, incidents. From window 4's own branch (read with
git show, never checked out): its idea memory, scorecard, ranked ideas, study notes, reading log and nightly idea files, in
trader/brain/w4/. Also puts those in the desk's trader/desk/learn/w4/. Never writes trader/desk/ of the private repo (window 1's push).
Stops if anything looks like a key. Usage: brain_export.py [--push]"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIV = os.environ.get("DESK_FILES", "/home/user/day-trader-desk-files")
DESK, BRAIN = os.path.join(ROOT, "trader", "desk"), os.path.join(PRIV, "trader", "brain")
MINE = ["learn/" + f for f in ("trade_table.jsonl", "trade_table.csv", "trade_reviews.jsonl", "lessons.jsonl", "jose_lessons.md",
                               "findings.jsonl")] + ["HANDOVER.md", "incidents.jsonl"]
W4 = ("idea_memory.jsonl", "idea_scorecard.jsonl", "ranked_ideas.md", "study_notes.md", "reading_log.md")
KEY = re.compile(rb"\b(PK|AK)[A-Z0-9]{16,}\b|SECRET_KEY=[A-Za-z0-9/+]{20,}")
README = """The brain. The desk writes it after each close (trader-desk/brain_export.py); everyone else only reads it.
- trade_table, trade_reviews, lessons, findings: every window's trades and what was learned from them.
- jose_lessons.md, HANDOVER.md, incidents.jsonl: Jose's rules, where the work stands, every logged mistake. These are the CURRENT
  ones. trader/desk/ in this repo is window 1's own older copy: do not read the rules there.
- w4/: window 4's idea memory, scorecard, ranked ideas, study notes, reading log and nightly ideas (a copy; its branch
  claude/learner-notebook is the original).
"""


def git(*a, **k):
    return subprocess.run(["git", "-C", PRIV] + list(a), capture_output=True, check=True, **k).stdout


def main():
    if git("rev-parse", "--abbrev-ref", "HEAD").strip() != b"main":
        raise SystemExit("REFUSED: the private repo is not on main")
    out = {}
    for f in MINE:
        p = os.path.join(DESK, f)
        if os.path.exists(p):
            out[os.path.basename(f)] = open(p, "rb").read()
        else:
            print("missing at the desk, old copy kept:", f)
    git("fetch", "-q", "origin", "claude/learner-notebook")
    ref = git("rev-parse", "FETCH_HEAD").decode().strip()
    have = git("ls-tree", "-r", "--name-only", ref, "learner/research").decode().split("\n")
    for f in have:
        r = f[len("learner/research/"):]
        if r in W4 or (r.startswith("ideas/") and r.endswith(".md")):
            out["w4/" + r] = git("show", "%s:%s" % (ref, f))
    bad = [n for n, b in out.items() if KEY.search(b)]
    if bad:
        raise SystemExit("REFUSED: something like a key in %s; nothing written" % bad)
    out["README.md"] = README.encode()
    for n, b in out.items():
        for base in [BRAIN] + ([os.path.join(DESK, "learn")] if n.startswith("w4/") else []):
            p = os.path.join(base, n)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(b)
    print("brain: %d files, window 4 notebook at %s" % (len(out), ref[:7]))
    if "--push" in sys.argv:
        git("pull", "-q", "--no-rebase", "--no-edit")
        git("add", "trader/brain")
        if subprocess.run(["git", "-C", PRIV, "diff", "--cached", "--quiet", "--", "trader/brain"]).returncode:
            git("commit", "-q", "-m", "Brain export: desk lessons and handover, window 4's idea memory\n\nCo-Authored-By: Claude Opus 5.6 "
                "<noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_0186L4fPuBkCeaJ7GiFTUTxR", "--", "trader/brain")
            git("push", "-q", "origin", "main")
            print("pushed", git("log", "-1", "--format=%h").decode().strip())
        else:
            print("nothing new")


if __name__ == "__main__":
    main()
