"""The short page of lessons: one cap, each line with its source, no limit on it, no silent change, and what sends AI4 to it is there.   AI4_RECORD=folder python3 ai4/check/page.py"""
import hashlib, os, re, sys
sys.path[:0] = ["ai4", "trader-desk"]
import coach
CAP = 20                                                   # lines, the only number: a new one pushes an old one out
bad = []
def ok(n, x): print("%-84s %s" % (n, "ok" if x else "WRONG")); x or bad.append(n)
text, job, log, lock = (open("ai4/" + f, encoding="utf-8").read() for f in ("MY_LESSONS.md", "AI4_JOB.md", "MY_LESSONS_CHANGES.md", "lock.py")); L = re.findall(r"(?m)^(\d+)\. (.+)$", text)
ok("the page has %d of at most %d lines" % (len(L), CAP), len(L) <= CAP)
ok("every line names where it comes from", all(re.search(r"\((L\d+|T \d+|J|P|S)\b[^)]*\)$", x) for _, x in L))
ok("no line longer than 360 characters: two lessons in one line are two", all(len(x) <= 360 for _, x in L))
ok("numbered in order", L and [int(n) for n, _ in L] == list(range(1, len(L) + 1)))
ok("no limit stands on it", not re.search(r"\$|dollar|15:30|15:54|three the same way", text))
rows = [r.strip("| \n").split(" | ") for r in log.splitlines() if re.match(r"\| \d{4}-", r)]
ok("no silent change: the last row of the list of changes has the mark of this page", rows and rows[-1][3] == hashlib.sha256(text.encode()).hexdigest()[:12])
ok("each change has its date, its reason and the line it replaced", all(len(r) == 4 and all(r) for r in rows))
ok("the job page sends AI4 here before the first chart and after a shortening", "Before the first chart I read `ai4/MY_LESSONS.md`" in job and "After my memory was shortened" in job[:700])
ok("the morning message sends AI4 here, and holds no digit", "MY_LESSONS.md" in coach.MORNING and not re.search(r"\d", coach.MORNING))
a = lock.index("A RECORD, NOT A RULE"); ok("the lock says of its record of pages that it is no rule", a > lock.index("NO = refuse(CALL") and "NO =" not in lock[a:])
print("ALL OK" if not bad else "WRONG: %d" % len(bad)); sys.exit(bool(bad))
