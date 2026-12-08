# S22 M-top short (Jose's idea, 8 Dec 2026): rules fixed before any test

Status: PROPOSED for batch 64. Not tested. Not a card. Nothing here trades.
Scope: QQQ only (index card, so shorts are allowed). Same day, flat by 15:55.
Data: QQQ 1-minute bars rebuilt into 5-minute bars, 2016-01-04 onward. Costs as usual
($0.0035 a share plus 1 cent, also 2 cents). Free choices (the drop size) are picked on
2016-2022 only, then frozen.

## The shape, in plain words
1. First peak: QQQ makes a high.
2. It comes down and chops sideways for a while.
3. It climbs back to about the same height as the first peak (the second peak).
4. Two red candles there ("a sell and a sell"): the ceiling held.
5. Short. Take profit at the bottom of the chop. Stop just above the peaks.

## Exact rules (5-minute bars, signals read at a bar's close)
- P1 (first peak): a 5-minute high that is the day's high so far, set between 09:45 and
  14:00, with two lower highs after it.
- Drop: after P1, a low at least D below P1. D is picked from 0.20%, 0.30% or 0.50% on
  2016-2022.
- Neck: the lowest low between P1 and the second peak.
- Chop: at least 30 minutes (6 bars) between P1 and the second peak.
- Base (B0): the 5-minute swing low where the rally up to P1 started (the lowest low of the
  rally leg into P1).
- Jose's neck rule (8 Dec): the neck must stay above B0. If the dip between the peaks goes
  below the start of the first rally, it is not an M and there is no trade.
- Second peak (Jose's rule, 8 Dec): its high must match or pass P1 (at least P1 minus 0.05%).
  A lower second peak is not an M (the lower-high short, S21-4, already failed). It may pass
  P1 by up to 0.40%; a 5-minute close more than 0.40% above P1 is a real breakout and there
  is no trade that day.
- Signal: two red 5-minute candles in a row (close below open), the first one starting at
  most 2 bars after the second-peak high, the second one closing below P1.
- Entry: short at the open of the next bar, only between 10:30 and 15:00.
- Stop: the higher of the two peaks plus 0.10%.
- Information: the same rules without the neck rule, to see what Jose's neck rule adds.
- Target: the neck plus 1 cent.
- Skip the trade if the distance to the target is less than the distance to the stop.
- Time exit: 15:55 at the latest. One trade a day.

## What our history adds (each one tested as its own variant, so we see what it adds)
- M-A: the base rules above.
- M-B, Card 2 filter: trade only when the price at entry is inside Card 2's noise band (a
  range day). Card 2 is our proven winner, and it is momentum. On trend days the second peak
  tends to break out and Card 2 goes long. That is where an M short would die.
- M-C, weaker second peak: the volume over the 3 bars around the second peak must be lower
  than over the 3 bars around P1 (the classic double-top tell: buyers running out).
- M-D, no narrow-range days: skip days when Card 46 is armed (NR4 or NR7), since narrow days
  tend to break out.
- M-E: B, C and D together.
- M-F, overshoot then fail (Jose's 4th chart, 8 Dec): the second peak may poke above P1
  (up to 0.40%) without cancelling. Signal: the first 5-minute close back below P1, then
  the two red candles. Stop: the overshoot high plus 0.10%. Target: the neck. Close to
  the tested failed-break fades (Card 45), so compare with those.

## Lessons from past tests built into the rules
- Batch 55 (S12-1, level retest): the old high did hold a little, but a 2-point stop was hit
  on most trades. So: a wider stop above both peaks, and confirmation first.
- Batch 63 (S21-2, two big red candles): a near miss that beat its mirror. So: the two red
  candles are the trigger here.
- Batch 44 and S2-6: a sharp move in QQQ tends to continue. So: at least 30 minutes of chop,
  and the M-B filter.
- Batch 37: the QQQ day session drifts up. So: a quick target at the neck, no letting it run,
  and a random-short control.
- Jose's three charts: the drop often snaps back hard at the old level. So: the target is the
  neck.

## Controls
- Random short: the same number of shorts at random times on the same days, same stop and
  target distances.
- Mirror: the W (double bottom) long with the same rules flipped, to check whether this is
  only a fade of the day's extremes.
- Touch entry: short on the second-peak touch with no red-candle confirmation (close to what
  batch 55 did).

## Gates
G1 to G4 and G6 as usual, also on SPY. G5 (the shuffle test) is never run in market hours.
If a version passes, it is proposed to Jose and Major as a separate paper line. Before any
paper trade, one problem has to be solved: Card 2 and the other lines trade QQQ in the same
Alpaca paper account, so a short here could net against a Card 2 long.

## M-P probability filter (Jose's idea, 8 Dec): fixed before testing
- For every M signal, estimate the chance that the target is hit before the stop, from past
  M signals only. Inputs (5, no more): time of day, dip depth as a share of the first rally,
  overshoot above P1, volume at the second peak versus P1, and the day's range so far versus
  its 10-day average.
- Model: a plain logistic regression, fitted on 2016-2022 only, then frozen. 2023 onward is
  the untouched test.
- Trade only when (chance x reward) minus ((1 - chance) x risk) is above the round-trip cost.
- Passes only if it beats the plain M (the version without the filter) from 2023 onward.
  If there are fewer than 150 M signals in 2016-2022, the model is not fitted (too few to
  learn from) and only a bucket table is shown, for information.

## Batch 64: three entry points (Jose, 8 Dec: "3 different entry points and pick the best 3")
Fixed before the run, in research/run_batch64.py (its docstring has the exact rules):
- E1 early: short when the price touches the first peak again (one shot).
- E2 confirmed: "a sell and a sell", two red candles at the second peak (E2F: after an overshoot
  and a close back below the first peak).
- E3 late: short the first close below the neck; stop halfway up the M; target one M height
  below the neck (the classic measured move).
For each entry, the best version (drop size x filter A to E) is chosen on 2016-2022 only, then
judged on 2023 onward, SPY, costs, a random-short control and the shuffle test.
