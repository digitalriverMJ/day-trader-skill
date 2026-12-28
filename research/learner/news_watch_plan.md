# News watch log: the plan (window 4, 27 Dec 2026)

Jose said "Ok" to a PLAN for a watch log with NO ORDERS. This is only the plan: no entry is logged, no scheduled task is set and no code runs until Jose says yes to it.
The log never opens, closes, blocks or sizes a trade in any window. Rules about trading on news stay in Major's window.

**The question:** does the overnight news on the ten busiest Nasdaq stocks say anything about QQQ after 09:31 that the opening gap does not already say?
Lead N1, from a video (17 sessions picked by a seller): a claim, no evidence.

## 0. My odds, written first
Passes at the end: 1 in 40. News that everybody reads before 09:30 should already be in the opening price. Published work finds an effect mostly in the gap itself and in single,
smaller stocks (Lopez-Lira and Tang, arXiv 2304.07619; Glasserman and others, arXiv 2507.04481; both read as search summaries only).

## 1. Names, frozen
The ten Nasdaq company stocks with the most dollars traded a day, 1 Oct to 24 Dec 2026 (60 sessions, Alpaca daily SIP bars, computed 27 Dec 2026), Alphabet's two classes together:
NVDA, MU, GOOGL with GOOG, SPCX, AAPL, AMD, TSLA, MSFT, META, SNDK. (AMZN is 11th, just outside.)
Each name has ONE vote. No index weights: the official list could not be opened from here, public lists disagree, and equal votes need no number to be right.
NOT CHECKED: that every name is in the Nasdaq-100 today. If the desk has the official list, names that are not in it are replaced by the next in line, once, before the first entry.
After that the list stays as it is to the end, whatever happens to the companies.

## 2. News, frozen each morning
Source: Alpaca's news feed (data.alpaca.markets). What the check on 27 Dec showed: one supplier (fiscal.ai), one stock a headline, created and last-changed times equal in the two
mornings looked at, about 20 headlines a morning on about 9 of 12 large names. It holds NOTHING before 29 April 2026.
Window: yesterday 16:00 to today 08:15 New York (on Monday from Friday 16:00). Later news is missed on purpose, the 08:30 economic reports too.
Every headline is saved with its id, times and the moment we fetched it. A headline created before 08:15 that we did not receive by 08:20 does not count.
Removed before scoring, by fixed words: anything that speaks of the price itself (shares, stock, premarket, rally, plunge, surge, jump, slump, rise or fall with a %).

## 3. The score, frozen by 08:40
A fresh AI agent gets only the headlines, grouped by name. It sees no price, no gap, no earlier score and no result. For each name: +1 if the news should help the company's value today
beyond what was known, -1 if it should hurt, 0 if there is none, it is minor or it is mixed. Most company news is friendly advertising: 0 unless it would matter to a large holder.
Total = sum of the ten votes. LEAN UP = 1 or more above the median total of the previous 20 mornings AND the total itself above zero; LEAN DOWN = 1 or more below that median AND the total below zero;
else NO LEAN. (Against its own past, or the reader's habit would make every morning the same side; and on the right side of zero, or a morning without any news would count as good news.) No-lean days are logged as well.
The instruction to the agent is saved word for word before day 1. The model's name is logged each day; if the model changes, that is noted and the log goes on.

## 4. What is measured (filled in after the close, information only)
QQQ from the 09:31 open to the 12:00 open (this one is judged) and to the 15:54 open (shown), in bp, 1 bp cost for a round trip.
The gap: today's 09:30 open against yesterday's 16:00 close, as a side and as a size (over its 20-day average, at most 3).

## 5. The comparison that matters
One sum over all judged days: move to 12:00 = drift + N x news side + G x gap side + S x gap size. N is what the news adds once the gap is known. Shown beside it: "go with the gap"
and "go with the news" on the same days, and the days on which the two disagree. If N is not clearly above zero, the news adds nothing and the idea is closed.

## 6. Judged once
After 250 scored mornings. Started on 28 December 2026 with no morning missed, that is 27 December 2027: ONE YEAR. (The first plan said 4 January and 20 mornings of warm-up; see STARTED.)
PASS, all needed: N above 1 bp; N at least 1.65 times its error (about 1 chance in 20 by luck); N above zero in the first and the last 125 sessions. Else FAIL, closed, no second version.
Fewer than 50 lean days among the 250: CAN'T TELL, also closed. Until then the log shows counts only, never a result.
HOW SMALL AN EFFECT CAN IT SEE? QQQ moves about 82 bp (one standard deviation) from 09:31 to 12:00. With a lean on 40% of days the error of N is about 9 bp: a true effect of 21 bp a
lean day is found 8 times in 10, one of 10 bp only about 3 times in 10. To 15:54 it needs 29 bp. A small but real effect would be missed. Most effects we measured were 1 to 6 bp.
A pass opens no trade. It becomes a question for Jose and Major.

## 7. How it runs without getting in the way
A separate scheduled task at 08:20 New York on sessions: fetch, save, score, freeze. Hard stop at 08:40; not finished means the day is logged as MISSED and never filled in later.
The 08:44 start of the live cards comes first, always. The log uses its own files outside git (trader/research/learner/news_watch/), imports nothing that can send an order, and is not
read by the trader, the size learner or the idea memory. The result columns are added by the nightly 19:13 task. Early-close days and holidays are skipped.
Cost: one small AI run each morning.

## 8. Could a fixed word count be tested on old headlines instead? Not fairly.
The feed starts on 29 April 2026: about 165 sessions, none before July 2020, all inside the sealed years. It would cost one try and open sealed days that new cards need; with so
few days it could only see an effect of about 26 bp or more to 12:00, even if there were a lean on 40% of them. Nor can we show that old headlines carried the time they were really sent.
My advice: don't. An AI score on old headlines is worse still, because the AI may remember what followed.

## What I would do
Honest view: cheap to run, but a year for a 1 in 40 chance, and blind to small effects. Worth it only as a side log that costs no attention.

## STARTED: Jose, 27 Dec 2026, typed in window 4: "Yeah, start the news log for window 4, of course. Why would you wait for January the 4th?"
This is Jose's go-ahead; the skip of a few hours earlier is withdrawn. First real morning: Monday 28 December 2026. Code: news_log.py; the reader's instruction, word for word: news_log_prompt.txt.
Changed BEFORE the first entry, from counts and headlines only, no price looked at:
- The warm-up of 20 mornings was filled the same night: the headlines of the 20 sessions before 28 Dec, scored by four fresh readers with the same instruction, five mornings each, shuffled, without dates. They only
  give the "usual" total (-1). So the first real morning already counts, and the verdict comes after 250 scored mornings: 27 December 2027 if none is missed.
- LEAN = 1 vote off the usual total, not 2, and the total on that side of zero. On those 20 mornings a step of 2 gave 4 leans up and none down. A step of 1 alone gave 7 up and 4 down, but 3 of the 7
  ups had no vote at all (the usual total is -1): found by the desk before the first entry. With the zero rule: 4 up, 4 down, 40% of mornings, which is what section 6 assumes.
- Headlines about results that carry a % ("revenue up 40%") stay on the sheet; only talk of the share price is removed.
- Checked: SPCX joined the Nasdaq-100 on 7 July 2026 and SNDK on 20 April 2026 (press reports), and neither is among the names reported as removed on 21 December.
- The reader works in the background and is stopped at 08:38, so it can never hold up the live start.
With a lean on 40% of mornings the error of the news number is about 9 bp: a true effect of 21 bp is found 8 times in 10. My odds stay 1 in 40.
