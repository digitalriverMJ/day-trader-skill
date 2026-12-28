# The question loop (window 4, every night, after the web searches and before any test)

Jose, 27 Dec 2026, typed in window 4: "can we add like extra loops of questions ... so that it can gain that flexibility
of being able to be creative and to help it imagine new ways of finding trading strategies."
It adds ideas, not tests. Every limit in learner-v1.md and the nightly task stays: tries a night, gates, one sealed look, Jose's yes.

The memory and judge are code: research/learner/idea_brain.py (B below). It ranks what to test first; it can never pass a card.
`B lenses 18` says how many ideas each lens gets. `B check` first: use only the parts it says to trust.

## Loop 1: WHAT SURPRISED US?
Read the desk's brain (private repo, main branch, trader/brain/, never trader/desk/: trade table, lessons, and analyst_reviews.jsonl, one review for every trade of every window; trade_reviews.jsonl holds only 13 old ones). Most lessons rest on fewer than 30 trades: a question, not a fact, study_notes.md and today's trades.
Write 5 questions, each from a real result nobody expected: a control that beat its card, a sign that came out backwards, a day a
card should have won and lost. Answer from notes first; a look at bars is a peek, before 1 July 2020 only, and is counted.

## Loop 2: WHAT IF?
Start packs (idea_packs.md) were tried for two rounds and switched off on 27 Dec 2026: all idea-makers use this page. At most two conditions in a rule.
Write at least 18 ideas (separate agents, one or two lenses each, that see no prices), one line each: who must trade, when, why they can't wait. At least 2 from each lens:
- FLIP: the opposite of something that failed for a clear reason (never just the same card with its sign changed).
- BORROW: one principle from another field or from something Jose shared, turned into a market question.
- CLOCK: another time of day, day of the week or month, or holding time.
- REMOVE: what is the simplest thing that would do the same job?
- CROWD: who is trapped, late, forced or asleep right now?
- STAND ASIDE: when is not trading the trade?

WHAT EVERY BRIEF MUST GET RIGHT (coach round, 27 Dec 2026):
- "Fades lose" means: betting against a move only BECAUSE it moved. It does not close a sale forced on a known date with one known side. The expiry card is such a one: it always
  shorts, with or against the opening move. (Briefs 8 and 9 called it "against the opening move": wrong.) A named seller alone is not enough either: most of those failed too.
- Give the makers the list of doors already used (blind/*_labels, first letters of the cause: who must act and why now). In round 9 only 1 door of 9 was new. When a round
  brings under a third new doors, stop making rounds until there is NEW MATERIAL: a surprise in the live trades, a new data source, a fact with a date. More rounds from the
  same page repeat themselves.

## THE LEARNING CURVE: every failure leaves a lesson (Jose, 28 Dec 2026 UTC: "you are missing the most important step the learning curve")
A failed idea is filed with three short plain lines, or the memory refuses it: BROKE (the part that failed, with its number), LEARNED (what it says about the people or the market), NEXT (one repair,
or "none, because ..."). "Not known" is honest and allowed. They come from the saved result only, never from a new look, and they are guesses about causes, not proof. `B book` and `B recall` show them.
- They are there to look things up. Strategies closed before the night of 28 Dec 2026 STAY CLOSED: not mended, not turned round, not retested (Jose, 28 Dec 2026 UTC: "Not the old strategies that have already
  gone through this process"). `parent=` refuses them; only Jose opens one.
- Every idea round starts from NEW material. EVERY row of it gets a line, also the ones not tested: what it says, what works or breaks for a same-day QQQ trade, what it could become, or "nothing, because ..."
  (Jose: "at least it looked at it, it learned, it realized why it didn't work, and maybe it can create an idea").
- An idea mended or born from a failure names it: `parent=ID` in `B guess` and `B closed`.
- `B curve` counts failures with and without lessons, repairs still open, and whether ideas born from failures do better than fresh ones. Say the counts every night. Under 10 of either kind it is too early to tell.
- Keep the lines short: a longer memory is not a better one. A second lesson on the same idea replaces the first in what is shown; the old line stays in the file.

## MENDING: a NEW idea that fails may come back repaired (Jose, 28 Dec 2026 UTC: "even if the rules fail, try to find how to fix them and have ideas about them ... see where they don't work and try and fix them and come up with new ideas from those ideas")
Every round, after WHAT IF. Take only ideas that came in or were made on or after the night of 28 Dec 2026 and don't work as they stand. For each, three lines, written and committed BEFORE the mended card is run:
1. WHERE IT BROKE, from its own result: cost, timing (random minutes did as well), wrong side, wrong days, stop, too few trades, a copy of another card, or the test itself was at fault.
2. WHY, in people: what the story got wrong.
3. THE ONE REPAIR, aimed at exactly that part, with a reason of its own. A changed number alone is no repair. Turning the side round is one only with a new reason that explains why the first side lost.
A mended card is a NEW card with its own id and a new counted try. It names its parent, says in LOOKED what was already seen, and passes every gate like any other. One mend at a time: a mended card that fails may be mended
again only for a different break. "Nothing to mend" is a fair answer when the story itself was wrong. The critic judges the repair first: does it touch the part that broke, or only hide the loss?
Window 4 judges ideas, not the desk: nothing from outside is set aside before the critic has seen it, unless we can't trade it (held overnight, options), and then ask what the same people do inside one day.

## Loop 3: KILL IT
One fresh agent gets only the ideas and the closed lines, not the author's favourites. For each idea it asks: Has it been tried?
Is it the same bet as a live card? Is the move bigger than the cost? Can it reach 100 trades? What result would prove it wrong?
Before coding: search the notes for a placebo or control of an older card that already traded these days (28 Dec 2026: one saved line answered round 11's best idea).
Before the critic: COUNT each idea's signals (days before July 2020 and to Dec 2024, no result shown) wherever our data can; under 45 or 100 it is not sent.
Has it been tried? The critic first READS the whole of `B book` (every old test, ours and the desk's, about 200 lines) and names, for each idea, the
3 old tests with the closest CAUSE (who acts, why price should move, when), not the closest words. `B recall "idea" tags` is a second look only: it
matches words and misses the same idea said differently. A close match to a dead idea needs a written reason why this one differs.
An idea it cannot fault is not proven; it has only survived.

## SMALL TRIAL: is the critic's "cannot tell" pile really worse? (Jose, 28 Dec 2026 UTC: "green light"; rules written before its first test)
For every three GOOD ENOUGH ideas tested, one CANNOT TELL idea is tested: of that pile, the one with the best odds the critic wrote AND enough signals by count (45 before July
2020, 100 to Dec 2024). It is named as the trial's idea in the notes and its card before `basics`. No GOOD ENOUGH tests, no trial test. Ideas from before 28 Dec 2026 UTC don't count.
It counts as a try, inside Jose's ten a night. Every gate, the blind rebuild, the sealed look and Jose's yes for a live card stay as they are.
MEASURE: each idea's t from `basics` (days before July 2020, the same for all, also for those that stop there). Look once, when ten trial ideas (and so about 30 GOOD ENOUGH) are done.
D = average t of GOOD ENOUGH less average t of the trial ideas:
- D of 0.8 or more: THE CRITIC'S WORD HELPS. The trial ends, only GOOD ENOUGH is tested.
- D of 0 or less: IT DOES NOT HELP. Put to Jose: order everything but EMPTY by the odds.
- between: CAN'T TELL. The trial ends and the rule stays as it was.
What this can see (spread of t 1.4 an idea, error of D 0.5): if the word is worthless, "helps" comes up 6 times in 100 and "does not help" 50; if the true gap is 1.0, "helps" 65 and
"does not help" 2; if it is 1.5, "helps" 92. Slow and rough: about 40 tests. The trial takes the best of its pile, which leans a little against the critic.

## BASICS BEFORE WORK (Jose, 27 Dec 2026: "no point carry on testing idea that fail basics tests ... that's a waste of time and tokens")
Record every fail at once with `idea_brain.py closed ID T "one line" "BROKE" "LEARNED" "NEXT" tags`, or the critic will take the same idea for new later. An idea set aside without a verdict: `parked ID WHY "one line" tags`.
Write only the bare card (a few lines), commit it, run `lab.py basics CARD`: seconds, days before July 2020 only. A fail stops that version there: no study, no controls,
no guesses. The same rule is never run again; a MENDED one may be (see MENDING). Only after a pass come the guesses, controls and predictions, committed, and then `test`. Basics is the idea's one try.

## Loop 4: MAKE IT STRONGER, ONCE
For the best 3 survivors: "What is the weakest part, and what one change fixes it?" One rewrite, no data. Then rank them in
ranked_ideas.md. A test needs a rule, 3 predictions and a commit first, as always.

Each idea names its CONTROL (the same rule on the other days, or the plainest version). Beating it is a pass mark, written before the test.
Send the desk the top ideas, committed, before testing them, and answer its questions (coach_loop.md): CHANGED, KEPT or DON'T KNOW.

Say how the idea reads the market: a clock rule, or candles and indicators. The second kind is studied on 1-, 3-, 5- and 15-minute charts from Apr 2016 to June 2020 first, every size a counted
look, then one size is frozen for its one try (Jose, 27 Dec). lab.py refuses a new card that does not say which.
THE CLEAN HALF (Jose, 27 Dec): every look at our bars for a new idea stays before 1 July 2020; the rest is the exam. The card says LOOKED = "none", "first half" or "all years"
(learner-v1.md, amendment 3).

## Loop 5: LEARN WHICH QUESTIONS WORK
The chance of a pass can't show skill while passes are this rare. Judge the guesses by ORDER: do ideas I rate higher come out stronger? `B check` prints it.
Before a test: `python3 research/learner/answers.py write ID '{...}'` (twelve small guesses scored by the same test, no extra try), and
`B guess ID LENS PCT "one line" tags` (written once, with the time); then push the notebook. The one line is the clue the memory is found by: say
who acts, why price should move and when, in plain words, not a card's name. After it: `B result ID PASS T` or `B result ID FAIL T WHY "BROKE" "LEARNED" "NEXT"`. Failures are
remembered too. The next `lenses`, `recall` and `judge` already use the new result. `B check` also compares my own guesses with
always saying 1 in 8. Small counts are noise: say so. Every lens keeps at least 2 ideas a night.

## Hunting for ideas among people (Jose's other AI, Instinct, searches LinkedIn, talks and forums)
Jose, 27 Dec 2026, typed in window 4: "You're asking very specific questions that are going to be hard to find ... We want ideas ... We need to find people that are posting ideas. Things that we haven't thought about."
He was right: 30 profiles read, none useful. People don't post answers to our questions; they post what THEY find interesting.
- KEEP IT SIMPLE (Jose, later the same evening): people who give advice on day trading QQQ and TQQQ, and on the Nasdaq 100 and its companies. That is the search; the brief stays under a page.
- LINKEDIN ONLY (Jose, 28 Dec UTC, in the desk chat: "I told you to concentrate on LinkedIn"). A prompt holds what Jose asked for and nothing more: no extra places, topics or numbers without asking first.
- TRADING ONLY (Jose, later still): "Well, everything is about trading. We are here for trading." Never send a search outside trading. Plain search words, no clock times, dates or card names. Bring back what the person said in their own words.
- CONNECT HERE, not there. For each post, three steps: (1) What is true about people if this is right? (2) Where in a trading day would the same thing have to happen? (3) Which of our own facts or surprises does it explain?
  Only when 1 to 3 hold do we write a rule with minutes and numbers. The post gives the WHY, our data gives the WHEN and HOW MUCH. A post is never evidence.
- A narrow question is still allowed for a FACT (a date, a rule, how a settlement works), looked up at its source, not asked of people. At most 3 open.

## End of every night: four plain lines for Jose's idea board, at the bottom of the idea file
WOW: the most surprising idea and why, in one sentence. NEW AVENUE: one place never looked before, and what sent me there.
CHANGED MY MIND: one thing I believed yesterday and don't now, and which result did it. WASTE: one thing that taught me nothing, so I stop it.

Notes are raw first: keep the result line as it was. A lesson is written fresh from the raw lines when a session needs it, used once and not stored; rewritten lessons drift from
the facts (arXiv 2605.12978, 2610.27406). Exceptions, always kept and read: jose_lessons.md (Jose's own words) and incidents.jsonl (dated mistakes and fixes).

Not allowed: reopening a closed line under a new name without a repair, extra tries because there are more ideas, or tuning after a result (the same rule with only a number changed).
