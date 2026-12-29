# The coach loop: the desk questions window 4

Jose, 27 Dec 2026, typed in the desk window: "maybe you can help split this, so you also ask it questions that help it self-learn
itself. So between you and it creating loops together ... So you push back on it and you make it also look at the ways it's making
it self-learn to make it improve."

Two jobs, kept apart. WINDOW 4 invents, tests and keeps the notebook (idea_loop.md, idea_brain.py). THE DESK asks and checks, and
passes window 4 every idea and all the information. It never holds one back because it thinks it won't work. Window 4 looks at
it, learns why it works or doesn't, and decides (Jose, 28 Dec 2026 UTC; the desk's own line against handing over ideas is gone).

## Each evening, before window 4's nightly session
1. The desk reads last night's ideas, the memory, the scorecard and the live trades, and re-checks one claim itself.
2. It sends at most 5 questions, at least one of each kind:
   - PUSH BACK: "What is the plainest reason this is wrong? What plain version did you compare it with?"
   - WHAT IS MISSING: "What did we never look at? Which result did you skip over?"
   - HOW ARE YOU LEARNING: "What did you do differently tonight because of an earlier result?"
3. Window 4 answers each in its idea file: CHANGED (what), KEPT (why), or DON'T KNOW (what would tell us). It may prove the desk wrong.
4. One follow-up round at most. If the two still disagree, both views go to Jose in one line each.

## During the course (Jose, 28 Dec 2026: "It's a two-way street ... You need to be talking to each other. Remember the learning loop.")
1. After reading a lesson, window 4 writes to the desk by itself: what it understood, what confuses it, its questions, and where a
   teacher or the desk is wrong. Its questions are also in window4/questions.md (trader-desk/w4_questions.py shows the open ones).
2. The desk answers every question, teaches, and pushes back with its own.
3. Window 4 answers: CHANGED, KEPT or DON'T KNOW. It pushes back on the desk too.
4. The exam comes only when neither has anything open. Then each writes one line on what to do differently next lesson.
The day's trades wait until the course is finished; the talking never does.

## Is it really learning? Counted after every 10 tested ideas, against the start on 27 Dec 2026
- Guesses: are window 4's odds, written before the test, better than always saying 1 in 8?
- Passes: does the loop pass more often than before it, under the same gates?
- Repeats: how many ideas were an old one in new words? This should fall.
- Real money: do passed cards do on paper what the lab said, after 20 live trades each? This counts most.
- The desk too: did a desk question ever change a result? If not after 20 questions, ask better ones or stop.
Small counts are mostly luck, and the report must say so. Under 60 tested ideas "does it pass more often" prints TOO FEW TO SAY: with 10 ideas even a doubled pass rate
would show less than half the time. Faster signs, read weekly: `answers.py score` (guesses against the plain rival) and `idea_spread.py` (separate thoughts a night).

## Kept honest (27 Dec 2026)
- The AI remembers market days up to its training end, the sealed years included (desk check, 27 Dec). The idea-makers are the same model, so
  "saw no prices" does not mean they know nothing about any year before then. So a pass on the sealed years is an extra check, not proof; live days after the
  card's commit are the proof. Never score a guess about past days as skill.
- Each evening the desk reads `git log` of lab.py, idea_brain.py, answers.py and claims_book.py. A changed scorer is shown to Jose before its numbers are used.
- Change one part of the loop at a time and note the date, the reason and what should improve. A part that can't beat its plain version in two fair rounds is switched off.

## What the loop can never do
Add tries, loosen or change a gate, reopen a closed line, touch a live card, a size or a limit, or place an order. A new card still needs
every check and Jose's yes typed in window 4. The judge in idea_brain.py picks what to test first and nothing else.
