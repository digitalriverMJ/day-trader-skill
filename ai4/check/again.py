"""After a shortening: the hook writes one line, only for AI4 and only for that; practice waits for the page, a text waits once, and no exit knows of it.   python3 ai4/check/again.py"""
import json, os, shutil, subprocess as sp, sys, tempfile, time
src = os.getcwd(); d = tempfile.mkdtemp() + "/day-trader-skill"; shutil.copytree(src, d, ignore=shutil.ignore_patterns(".git")); bad = []; REC = d + "/rec"
H = json.load(open(d + "/.claude/settings.json"))["hooks"]; X = H["SessionStart"]; hook = X[0]["hooks"][0]["command"]; ups = H["UserPromptSubmit"][0]["hooks"][0]["command"]
lock = [h["hooks"][0]["command"] for h in H["PreToolUse"] if "ai4/lock" in h["hooks"][0]["command"]][0]
p = d + "/trader-desk/account_lock.py"; s = open(p).read(); a = 'AI4_ACCOUNT = "W4 AI4", "AI4\'s manager", "PA31UCWGG"\n'; assert a in s
open(p, "w").write(s.replace(a, a + 'WINDOWS["NEWAI4"] = (AI4, AI4_ACCOUNT)\nWINDOWS["NEWMAN"] = (MANAGER, AI4_ACCOUNT)\n'))
def ok(n, x): print("%-88s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
def go(cmd, who="cse_NEWAI4", rec=REC, **j):
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_REMOTE_SESSION_ID", "AI4_RECORD")}; e.update(CLAUDE_PROJECT_DIR=d, AI4_RECORD=rec, CLAUDE_CODE_REMOTE_SESSION_ID=who)
    r = sp.run(["sh", "-c", cmd], input=json.dumps(j), capture_output=True, text=True, env=e, cwd=d); return r.returncode, r.stdout, r.stderr
def rows(n="shortened"): return [json.loads(x) for x in open(REC + "/%s.jsonl" % n)] if os.path.exists(REC + "/%s.jsonl" % n) else []
PY = sys.executable
def py(code): return go("%s -c '%s'" % (PY, "import sys; sys.path[:0] = [\"ai4\", \"trader-desk\"]\nimport again, record\n" + code))
ids = lambda c: c[c.index("in ") + 3:c.index(") ;;")]
ok("one hook, only for a shortening; the same windows are left out as by the lock", len(X) == 1 and X[0]["matcher"] == "compact" and ids(hook) == ids(ups) == ids(lock))
ok("nothing shortened yet: practice and texts go on as before", py("again.read_first(); again.before_text(); print(\"free\")")[1].strip() == "free")
for w in "0186L4fUBnjgMngiytDHwyrV 0186L4fU75iLVbnSYzxxWzpf 0186L4fQn3esXSjAx9jbRDZZ 0186L4fQZiycQpeDhujFyXMY 0186L4fPuBkCeaJ7GiFTUTxR 0186L4fSVH9BA9tfqTXG6A9J".split():
    bad_ = go(hook, "cse_" + w, source="compact"); ok("  window %s...: no word and no line" % w[-6:], bad_ == (0, "", "") and not rows())
ok("the manager: no word and no line", go(hook, "cse_NEWMAN", source="compact")[1] == "" and not rows())
ok("AI4 opened anew, not shortened: no line", go(hook, source="startup")[1] == "" and not rows())
py("record.add(\"steps\", what=\"ground said\", chart=7, step=2, text=\"I see it. Stop under the low.\"); record.add(\"lessons\", what=\"note\", text=\"x\" * 9000)")
time.sleep(1.1)
r = go(hook, source="compact"); ok("AI4 shortened: one line, and the text names both pages and the exit first", len(rows()) == 1 and r[0] == 0 and r[1].index("gate.py status") < r[1].index("MY_LESSONS.md") and "AI4_JOB.md" in r[1])
ok("  its own last answers stand in it word for word, and it stays under the platform's 10,000 signs", "chart 7, step 2: I see it. Stop under the low." in r[1] and len(r[1]) < 6000)
r = go("%s ai4/steps.py none 'I see nothing here at all'" % PY); q = py("again.read_first()"); ok("practice waits: the page first", "NOT YET" in q[2] and q[0] != 0)
time.sleep(1.1); py("record.add(\"steps\", what=\"ground said\", chart=7, step=3, text=\"too soon\")")
r = py("again.before_text()"); ok("its first text waits once, and shows the times and what came before the reading", "NOT SAVED YET" in r[2] and "have not opened" in r[2] and "a practice answer: 1" in r[2])
ok("  the second time it goes through", py("again.before_text(); print(\"free\")")[1].strip() == "free")
page = d + "/ai4/MY_LESSONS.md"; time.sleep(1.1)
go(lock, tool_name="Read", tool_input=dict(file_path=page, limit=5), cwd=d); ok("a part of the page isn't enough", len(rows("pages")) == 1 and "NOT YET" in py("again.read_first()")[2])
go(lock, tool_name="Read", tool_input=dict(file_path=page), cwd=d); ok("the whole page: practice goes on", py("again.read_first(); print(\"free\")")[1].strip() == "free")
t = py("print(again.times())")[1]; ok("the three times in order, from the record", all("%d. " % i in t for i in (1, 2, 3)) and "a practice answer: 1" in t); print("   " + t.strip().replace("\n", "\n   "))
n = len([r for r in rows() if r["what"] == "shortened"]); r = go(hook, source="compact")
ok("called twice within minutes, page read since: kept, but no new shortening", len([x for x in rows() if x["what"] == "shortened"]) == n and rows()[-1]["what"] == "again" and "second time" in r[1] and py("again.read_first(); print(\"free\")")[1].strip() == "free")
import re; A = d + "/ai4/again.py"; s_ = open(A).read(); open(A, "w").write(s_.replace("SOON = 300", "SOON = 0", 1))      # as if the five minutes were over
time.sleep(1.1); go(hook, source="compact"); ok("shortened again: it all counts anew", "NOT YET" in py("again.read_first()")[2] and "NOT SAVED" in py("again.before_text()")[2])
ok("AI4 can't call it by hand", go(lock, tool_name="Bash", tool_input=dict(command="python3 ai4/again.py shortened"), cwd=d)[0] == 2)
open(d + "/block", "w").write("x"); r = go(hook, rec=d + "/block/rec", source="compact"); ok("the record can't be written: a plain word, no stop", r[0] == 0 and "NOT recorded" in r[1])
time.sleep(1.1); T = d + "/when.py"; open(T, "w").write("""import sys; sys.path[:0] = ["ai4", "trader-desk"]
import ground, record
try: ground.page_first(dict(n=9, **({"steps": 67} if sys.argv[1] == "day" else {})), int(sys.argv[2])); print("free")
except SystemExit as e: print(e)
if sys.argv[3:]: record.add("steps", what="ground said", chart=9, step=1, text="x")
"""); w = lambda *a: go("%s %s %s" % (PY, T, " ".join(a)))[1]
w("day", "1", "said"); time.sleep(1.1)
ok("a whole day begins: the page comes first, every time", "NOT YET: a new day" in w("day", "0")); ok("  not in the middle of the day, and not for a short chart", w("day", "5").strip() == w("chart", "0").strip() == "free")
go(lock, tool_name="Read", tool_input=dict(file_path=page), cwd=d); ok("  the page opened whole: the day begins", w("day", "0").strip() == "free")
N = lambda new, since="None": py("import datetime as D\nS = %s\nagain.my_notes(%s, S)" % (since, new))[1]
ok("no notes for the test yet: nothing is shown", N("True") == "")
py("record.add(\"lessons\", what=\"note\", text=\"My notes for the test. FIRST the old sheet.\"); record.add(\"lessons\", what=\"note\", text=\"My notes for the test. FIRST the new sheet.\"); record.add(\"lessons\", what=\"note\", text=\"Another note.\")")
time.sleep(1.1); x = N("True"); ok("a new set begins: its newest notes stand there whole, by themselves", "FIRST the new sheet." in x and "old sheet" not in x and rows("pages")[-1]["by"] == "program")
ok("  the same set again, and the middle of a set: not once more", N("True") == N("False") == "")
time.sleep(1.1); py("record.add(\"steps\", what=\"ground said\", chart=9, step=2, text=\"x\")"); LAST = "[r for r in record.read(\"steps\")][-1]"
time.sleep(1.1); ok("  the next set: shown again", "new sheet" in N("True", LAST)); ok("  once", N("True", LAST) == "")
time.sleep(1.1); go(hook, source="compact"); time.sleep(1.1); ok("shortened in the middle of a set: shown again, and once", "new sheet" in N("False", LAST) and N("False", LAST) == "")
W = lambda t: go("%s ai4/lesson.py note '%s'" % (PY, t)); t_ = "My lines, a word for each of them: KEEP, for the reasons that I gave before in my notes."
ok("a word about its lines before the page was read again: refused", "NOT YET" in W(t_)[2])
go(lock, tool_name="Read", tool_input=dict(file_path=page), cwd=d); ok("  with the page read: no longer", "NOT YET: my memory" not in "".join(W(t_)[1:]))
import re; G = {f: open(d + "/ai4/" + f).read() for f in ("gate.py", "switch.py", "eyes.py", "calls.py", "lock.py", "save.py")}
ok("no word of it in the gate, the switch, the eyes, the calls, the lock, the save", not any(re.search(r"\bagain\.(?:read_first|before_text|times|own|last|shortened)|import again|\"shortened\"", x) for x in G.values()))
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
