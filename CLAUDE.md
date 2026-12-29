# Read this first (every session on this repo)

**Trading desk only** (the session whose id ends in `QRNCDMwiKnDbBJGnL`): your page is `trader-desk/DESK_JOB_V3.md`.
Read that one page and nothing else. The list below is not for you. Every other window: carry on below.

Before any trading, research or rule change, read these files in full. They hold the lessons from past
sessions; nothing else carries them over:

1. `trader/desk/learn/jose_lessons.md`: what the trader taught us, and the mistakes not to repeat.
2. `trader/desk/incidents.jsonl`: every logged mistake and its fix.
3. `trader/desk/HANDOVER.md`: the latest rules in force and where the work stands.
4. `trader-desk/MAJOR_RULE.md`: the reviewer's trade rule (risk, keeper, take-profit).

Rules that came from those lessons are enforced in code (for example the trend gate in `trader-desk/desk.py`), so
they hold even if a lesson is not remembered. When a new lesson changes how the desk should behave, put it in code
or a card, not only in a note.

The `trader/`, `research_notes/` and `reports/` folders stay out of git. No performance numbers in git.
