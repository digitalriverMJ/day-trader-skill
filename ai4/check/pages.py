"""The lock's record of lesson pages: it writes, and it neither refuses nor allows anything. Run through the real hook, with a window of its own.   python3 ai4/check/pages.py"""
import json, os, shutil, subprocess as sp, sys, tempfile
src = os.getcwd(); d = tempfile.mkdtemp() + "/day-trader-skill"; shutil.copytree(src, d, ignore=shutil.ignore_patterns(".git")); bad = []
H = json.load(open(d + "/.claude/settings.json"))["hooks"]; hook = [h["hooks"][0]["command"] for h in H["PreToolUse"] if "ai4/lock" in h["hooks"][0]["command"]][0]
p = d + "/trader-desk/account_lock.py"; s = open(p).read(); a = 'AI4_ACCOUNT = "W4 AI4", "AI4\'s manager", "PA31UCWGG"\n'; assert a in s
open(p, "w").write(s.replace(a, a + 'WINDOWS["NEWAI4"] = (AI4, AI4_ACCOUNT)\nWINDOWS["NEWMAN"] = (MANAGER, AI4_ACCOUNT)\n'))
x = open(d + "/ai4/exam.py").read(); y = 'if __name__ == "__main__":'; assert x.count(y) == 1
open(d + "/ai4/exam.py", "w").write(x.replace(y, 'def passed(rows=None):      # stand-in: the marks lie in the private repository\n    return {str(i): list(LEVELS) for i in range(1, 17)}\n\n\n' + y))
def ok(n, x): print("%-80s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def run(who, tool, rec=d + "/rec", **a):
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_REMOTE_SESSION_ID", "AI4_RECORD")}
    e.update(CLAUDE_PROJECT_DIR=d, AI4_RECORD=rec, CLAUDE_CODE_REMOTE_SESSION_ID=who)
    r = sp.run(["sh", "-c", hook], input=json.dumps(dict(tool_name=tool, tool_input=a, cwd=d)), capture_output=True, text=True, env=e, cwd=d); return r.returncode, r.stderr
def rows(): return [json.loads(x) for x in open(d + "/rec/pages.jsonl")] if os.path.exists(d + "/rec/pages.jsonl") else []
A, M, page = "cse_NEWAI4", "cse_NEWMAN", d + "/ai4/MY_LESSONS.md"
ok("AI4 opens its page: allowed, and written down as whole", run(A, "Read", file_path=page)[0] == 0 and [(r["page"], r["whole"]) for r in rows()] == [("MY_LESSONS.md", True)])
ok("only a part of it: allowed, and written down as a part", run(A, "Read", file_path=page, limit=5)[0] == 0 and rows()[-1]["whole"] is False)
ok("a course lesson: allowed and written down", run(A, "Read", file_path=d + "/ai4/lesson_11.md")[0] == 0 and rows()[-1]["page"] == "lesson_11.md")
n = len(rows()); ok("the job page: allowed, no line in this record", run(A, "Read", file_path=d + "/ai4/AI4_JOB.md")[0] == 0 and len(rows()) == n)
ok("AI4 may not change its page: refused, no line", run(A, "Edit", file_path=page, old_string="a", new_string="b")[0] == 2 and len(rows()) == n)
ok("a page by that name somewhere else: refused as before, no line", run(A, "Read", file_path=d + "/trader-desk/MY_LESSONS.md")[0] == 2 and len(rows()) == n)
ok("the manager opens the page: no line under AI4's name", run(M, "Read", file_path=page)[0] in (0, 2) and len(rows()) == n)
open(d + "/block", "w").write("x"); ok("the record can't be written: the page still opens, no refusal", run(A, "Read", rec=d + "/block/rec", file_path=page) == (0, ""))
L = open(d + "/ai4/lock.py").read(); i, j = L.index("    # A RECORD, NOT A RULE"), L.index("    if NO:\n        print(NO")
C = [("Read", dict(file_path=page)), ("Read", dict(file_path=d + "/ai4/gate.py")), ("Read", dict(file_path="/etc/passwd")), ("Read", {}), ("Bash", dict(command="ls")), ("Bash", dict(command="python3 ai4/gate.py flat")), ("Bash", dict(command="python3 ai4/save.py")), ("Edit", dict(file_path=page)), ("mcp__x__place_stock_order", dict(symbol="QQQ"))]
one = [run(w, t, **a) for w in (A, M) for t, a in C]; open(d + "/ai4/lock.py", "w").write(L[:i] + L[j:]); two = [run(w, t, **a) for w in (A, M) for t, a in C]
ok("%d calls with the record and without it: the same answer to every one (%d allowed)" % (len(one), sum(x[0] == 0 for x in one)), one == two and 0 < sum(x[0] == 0 for x in one) < len(one))
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
