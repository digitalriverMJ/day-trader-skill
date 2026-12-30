# Opening AI4's window and its manager's

For the consultant, who prepares the course and checks the manager (the owner, 29 Dec 2026). Both windows stay closed until the owner says yes.

1. Open the window in window 4's environment, from this branch, with no work to do yet. It can do nothing except fetch this branch. That is right, not a fault.
2. Add its row to `WINDOWS` in `trader-desk/account_lock.py`, by its new id. Nothing goes on the list in `.claude/settings.json`: a window on that list has no AI4 lock.
3. Run the lock tests, push, and let the window fetch the branch: `git pull origin claude/tender-ride-ld9ud0`.
4. The window runs `python3 ai4/save.py`, then `python3 ai4/gate.py status`.
5. Check from outside: something forbidden is refused, and the account is the right one.
6. The manager is opened the same way, after AI4.
7. The clock: `python3 ai4/second.py watch` on every school evening. It says who is silent. The consultant wakes them, and tells the owner when that doesn't help.

No trade opens before the owner types "start" in AI4's window. Before that word, both old window 4s must be archived: they sit in the
same environment, so the same key reaches AI4's account from there, and their own copy of the lock is an old one.

**The tests of the lessons.** Every lesson has three: easy, medium, hard. The files go in `manager/exams/` on the manager's private branch, never in this project
(`ai4/exam.py` says how they are written), with a second set for a second try. The manager scores them. The next lesson opens by itself when all three are passed
and the manager has saved. Beside each test stands one hidden chart (`ai4/practice.py`), after three days of practice. `exams/sealed.json` on that branch
holds the 180 days of the final exam: nothing may show them before. The old prices lie there too, in `prices/`; the programs fetch them once. The first three tests are also marked by the consultant and by the outside reviewer, without seeing the manager's marks (`second.py sheet 1`). After lesson 3: three answers a lesson, picked by the program, and every one marked wrong. If they differ, the consultant finds out why and tells the owner.
Every answer on a sheet names its line of the lesson; `exam.py` refuses a sheet that doesn't. No question needs a fact that isn't in the lesson. The outside reviewer checks each sheet of lessons 1 to 3 against the lesson before AI4 takes the test.

**Before every lesson** both windows run `python3 ai4/ready.py`. It tries each step once on that machine and lists all that is missing. Before it the consultant sets his clock (`second.py watch`, every 15 minutes) and only then writes `watch.json` (`{"from": ..., "until": ...}`, with time zone) beside `exams/` on the manager's branch. After READY the two windows send each other one fixed line. No lesson starts before both say READY, both lines have arrived, and the fingerprint of the lesson and its tests is the same in both.

**A rehearsal.** Put `"rehearsal": "rehearsal_1"` in `ai4/allowed.json`, the made-up lesson in `ai4/rehearsal_1_lesson_1.md` and its tests in `manager/rehearsal_1/exams/` on the manager's branch. Records, tests and scores then go into a folder of that name, and the real lessons don't see them. Its practice days are never used again. Take the word out of `allowed.json` afterwards.

**Before AI4 starts** the fact checker takes a test of forms, written by somebody who didn't write the checker and who keeps the answers: `python3 ai4/check/facts.py exam FILE.zip OUT.csv`. After any change to `ai4/facts.py`, a test again.

**The size.** One share for the first 20 closed trades, then about $50 at the stop. A fault of the machinery (an order refused, a stop missing or not
moved, something left behind, broker and record apart) puts it back to one share. The desk finds the cause, repairs it, and only then adds
the number of that fault, as `gate.py status` shows it, to `repaired` in `ai4/allowed.json`. One repair, one number. Never to get the size back without a repair.
