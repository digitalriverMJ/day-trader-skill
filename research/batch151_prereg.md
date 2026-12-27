# Batch 151 pre-registration: skip Card 2 the day after a hot run-up

Written Sun 27 Dec 2026, committed and pushed BEFORE the code was run. Contains no results. Research only: no orders, no
change to a card, a window or a live runner. Card 2 runs in frozen windows; whatever this says, any change is Major's.

## The rule (one version, one threshold, from a video the desk read, number 39 of the QQQ set)
- No Card 2 entry on a day when the 5-day RSI of QQQ's daily closes, at the PREVIOUS session's close, is above 70.
- RSI: Wilder's, length 5, on daily closes adjusted for dividends, seeded with the plain mean of the first five changes.
- Every other day Card 2 trades unchanged. No other threshold, length or direction is run in this batch.

## Lines
- B (decides): Card 2 as the desk trades it: `audit_cards_rebuild.py`, config card2_mp_desk ($100 risk, +$100 take, flat 15:54).
- A (agreement): Card 2 as published: `index_engine.py` card2 rules, exits at the half-hour checks and the close, 1x of $100,000.
- Days: 2016-04-01 to 2026-12-10, full sessions. Costs: 1 and 2 cents a share a side; line A also pays $0.0035 a share.
  2 cents decides.

## Pass rule (all four, line B at 2 cents unless said)
1. The skipped days' own total is below zero in BOTH 2016-04 to 2021 and 2022 to 2026-12.
2. The worst fall of the daily dollar curve is at least 20% smaller with the skip.
3. The total with the skip beats at least 95% of 2,000 random skips: the same skip flags moved round the calendar as one
   block (a circular shift, seed 151), so the count and the bunching of skipped days stay the same.
4. Line A agrees: its skipped days' total is not above zero.
A miss on any one = FAIL, the idea is closed, and no other threshold is tried.

## What a pass would and would not mean
The speaker chose the filter after looking at 1999 to 2026, so these years are not fresh for it. A PASS is a paper lead for
Major with a forward check still to come, never a proof. Truncation check: the RSI of 50 random days must be the same when
every later day is cut away.
