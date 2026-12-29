#!/usr/bin/env python3
"""The desk's check of window 4's question list, so a question is never forgotten when other jobs come in.

Jose, 28 Dec 2026: "make a rule between you two how you're going to communicate ... if he asks you a question,
it's left written there, and I ask you to do 3 more jobs, you're going to forget it."

Window 4 owns the list: window4/questions.md on its notebook branch in the private repo. One row per question:
| Q14 | 2026-12-28 | the question | BLOCKS | OPEN | the answer and its source |
Weight: BLOCKS or WAIT. State: OPEN, ANSWERED, JOSE (Jose decides) or LATER (say which lesson or day).
Only window 4 moves a row to ANSWERED, after it has the answer. The desk only reads this file.

  python3 trader-desk/w4_questions.py            show what is not answered
  python3 trader-desk/w4_questions.py --install  desk window only: run this check at every message (local settings)
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("DESK_FILES", os.path.join(os.path.dirname(ROOT), "day-trader-desk-files"))
BRANCH, FILE = "claude/window4-course", "window4/questions.md"
REF = "refs/remotes/origin/" + BRANCH
STATES = ("OPEN", "ANSWERED", "JOSE", "LATER")


def parse(text):
    rows, bad = [], []
    for line in text.splitlines():
        if not re.match(r"\s*\|\s*Q\d+\b", line):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) < 5 or c[4].upper() not in STATES:
            bad.append(line.strip())
            continue
        rows.append(dict(q=c[0], day=c[1], text=c[2], weight=c[3].upper(), state=c[4].upper(),
                         note=" | ".join(c[5:])))
    return rows, bad


def report(rows, bad, stale=False):
    out = []
    if stale:
        out.append("WARNING: could not fetch window 4's list now; this is the last copy.")
    now = [r for r in rows if r["state"] == "OPEN"]
    now.sort(key=lambda r: not r["weight"].startswith("BLOCK"))
    if now:
        out.append(f"WINDOW 4 IS WAITING FOR {len(now)} ANSWER(S). Answer these first, or tell it when:")
        out += [f"  {r['q']} [{r['weight']}] since {r['day']}: {r['text']}" for r in now]
    jose = [r for r in rows if r["state"] == "JOSE"]
    if jose:
        out.append("Waiting for Jose: " + "; ".join(f"{r['q']} {r['text']}" for r in jose))
    later = [r for r in rows if r["state"] == "LATER"]
    if later:
        out.append("Promised for later: " + "; ".join(f"{r['q']} {r['text']} ({r['note']})" for r in later))
    if bad:
        out.append("Rows I can't read, ask window 4 to fix them: " + " / ".join(bad))
    return "\n".join(out or ["Window 4's questions: none open."])


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, timeout=12)


def check():
    try:
        stale = git("fetch", "-q", "origin", f"+refs/heads/{BRANCH}:{REF}").returncode != 0
    except (subprocess.TimeoutExpired, OSError):
        stale = True
    try:
        r = git("show", f"{REF}:{FILE}")
    except (subprocess.TimeoutExpired, OSError) as e:
        return f"WARNING: window 4's question list could not be read ({e}). Ask window 4 directly."
    if r.returncode:
        return "WARNING: window 4's question list was not found. Ask window 4 for its open questions."
    return report(*parse(r.stdout), stale=stale)


def install():
    p = os.path.join(ROOT, ".claude", "settings.local.json")
    s = json.load(open(p)) if os.path.exists(p) else {}
    hooks = s.setdefault("hooks", {}).setdefault("UserPromptSubmit", [])
    cmd = 'python3 "$CLAUDE_PROJECT_DIR"/trader-desk/w4_questions.py'
    if not any(h.get("command") == cmd for g in hooks for h in g.get("hooks", [])):
        hooks.append({"hooks": [{"type": "command", "command": cmd, "timeout": 30}]})
        with open(p, "w") as f:
            json.dump(s, f, indent=2)
    print("Installed: the check runs at every message in this window.")


if __name__ == "__main__":
    install() if "--install" in sys.argv else print(check())
