# Opening AI4's window and its manager's

For the desk. Both windows stay closed until the owner says yes.

1. Open the window in window 4's environment, from this branch, with no work to do yet. It can do nothing except fetch this branch. That is right, not a fault.
2. Add its row to `WINDOWS` in `trader-desk/account_lock.py`, by its new id. Nothing goes on the list in `.claude/settings.json`: a window on that list has no AI4 lock.
3. Run the lock tests, push, and let the window fetch the branch: `git pull origin claude/tender-ride-ld9ud0`.
4. The window runs `python3 ai4/save.py`, then `python3 ai4/gate.py status`.
5. Check from outside: something forbidden is refused, and the account is the right one.
6. The manager is opened the same way, after AI4.
7. The desk's check after the close looks for AI4's daily line and wakes the manager if it is missing.

No trade opens before the owner types "start" in AI4's window. Before that word, both old window 4s must be archived: they sit in the
same environment, so the same key reaches AI4's account from there, and their own copy of the lock is an old one.

**Exams.** The desk sends the questions, one exam at a time. They and the answers are not in this project. When all eight are marked and passed, the marker
raises `open_lesson` in `ai4/allowed.json` by one, pushes it, and tells AI4 to pull. Until then the lock keeps the next lesson and its picture shut.

**The size.** One share for the first 20 closed trades, then about $50 at the stop. A fault of the machinery (an order refused, a stop missing or not
moved, something left behind, broker and record apart) puts it back to one share. The desk finds the cause, repairs it, and only then adds
the number of that fault, as `gate.py status` shows it, to `repaired` in `ai4/allowed.json`. One repair, one number. Never to get the size back without a repair.
