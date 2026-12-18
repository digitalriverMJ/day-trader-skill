# Sea gauge: pre-registration (no new entries while the sea is rough; desk cards of windows 1 and 2, EMA cards)

Written Fri 18 Dec 2026 in the DESK window and committed BEFORE any code for this test exists and before any result
is computed. Contains no results. Family `sea-gauge`, origin human: the idea is Jose's.

Research only, shadow: no orders, no broker or Alpaca trading calls, no change to any card file (research/cards/),
trader-desk/ (desk.py, trail_watch.py and the rest), a live runner or a scheduled task. Windows 1, 2 and 3 stay
FROZEN (Jose, 17 Dec ~18:45 ET): no result here changes them. A verdict is information for Jose and Major; a PASS is
only a candidate for a separate pre-registered shadow card that they decide (Major first), never an approval.

## The idea, in Jose's words (Thu 17 Dec 2026 ~21:10 ET)

"Choppy days are like a rough sea ... candles going up and down and our windows or boats don't adjust to the waves
... high fast buys then crashing down to lows, zig-zagging like a rough sea. Our cards know how to steer calm seas
with clear currents up or down." Then: "Test the sea gauge".

So: CHOPPY = highs and lows stay inside a range, no breakout into a clear trend, a fast zig-zag path. CALM = a smooth
one-way move (17 Dec 2026 had a wide range but a smooth path). His "volatile" means a ROUGH PATH, not a big range. The
gauge therefore measures the shape of the path (straightness, swings, a box), never the size of the range.

The question: does keeping the boats in harbour while the sea is rough (no NEW entries; open trades unchanged)
improve each window's 10-year result?

## What is already known (stated before the run; figures are in the files named, outside git)

- Batch 150 (trader/research/batch150_summary.md): a VWAP-cross count over the first 90 minutes used as a gate
  (no new entries from 11:00 on high-count mornings) FAILED for all cards together (hold-out worse at every K). It
  passed only when applied to JB-1 alone, which looked mostly like "JB-1 after 11:00 loses", not a day read.
- Day-cards study (trader/research/day_conditions_out.txt, day_conditions_chop_odds.txt): a jerky first hour (low
  path efficiency at 10:30) was followed by a CHOP day about twice as often as a smooth first hour. That is the
  strongest morning hint found so far, and it is a path-shape read, like this gauge.
- Tonight's chop-exit tests (research/desk_chop_exit_prereg.md, research/ema_chop_exit_prereg.md; outputs
  trader/research/desk_chop_exit_out.txt, ema_chop_exit_out.txt) FAILED for one-shot day reads at 10:00, 10:30 and
  11:00 that switched the take on or off.
- Earlier detector studies (batches 116, 130, 132, 140): VWAP-cross and swing-structure reads fire about as often on
  random-walk days as on real days. The random-flag control below is there for that reason.
- Every desk card earns on TREND days and loses on CHOP days (hindsight labels), in every period. A gauge helps only
  if it keeps the boats out on CHOP days without keeping them out of TREND days.

This test differs from all of the above: the gauge runs all day (10:00 to 15:50), reads a rolling hour, and only
blocks NEW entries while it reads ROUGH; it never closes or changes an open trade.

## The gauge (all reads use QQQ 1-minute bars that CLOSED before the decision minute t; fixed here)

- Decision minutes t: every minute from 10:00 to 15:50 inclusive (351 minutes a day). An entry at a minute before
  10:00 or after 15:50 is never blocked (the gauge is off then).
- Bars: QQQ 1-minute SIP bars from the cached research data both engines load (run_batch88.load, RESEARCH_DATA = the
  desk scratchpad's nas folder). A bar stamped m covers minute m. The closes are put on a minute grid: close(m) = the
  close of the last bar stamped at or before m on that day (before the first bar of the day: the first bar's open).
- Lookback: L = min(60, t - 09:30) minutes, so 30 minutes at 10:00 and 60 minutes from 10:30. The window is the
  minutes t-L .. t-1.
- M20(D) = median of the regular-session high-minus-low over the 20 previous cached sessions (early closes included),
  the same M20 as the chop-exit preregs. h = 0.25 x M20(D) (in price).
- Straightness ER(t) = |close(t-1) - close(t-L)| / sum of |close(m) - close(m-1)| for m = t-L+1 .. t-1. If the sum is
  zero, ER = 1.
- Swings S(t): a zig-zag on the window's grid closes close(t-L) .. close(t-1) with turn size h. Start: running high =
  running low = the first close, no direction. While there is no direction: update the running high and low with
  each close; the first time high - low >= h, the direction is up if that close is the running high, else down, and
  the extreme is that close (this first leg is not a turn). Then, direction up: a close above the extreme becomes the
  extreme; a close at or below extreme - h is a TURN (S += 1), the direction becomes down and the extreme is that
  close. Down is the mirror. S = the number of turns.
- Boxed B(t): with HI / LO = the highest high / lowest low of the bars stamped t-L .. t-1, and hi15 / lo15 = the
  highest high / lowest low of the bars stamped t-15 .. t-1 (minus / plus infinity if none): B = hi15 < HI AND
  lo15 > LO (neither the window's high nor its low was set or equalled in the last 15 minutes). The price close(t-1)
  is inside [LO, HI] by construction, so the 15-minute condition is the binding part.
- Cut points, set on dev data only and frozen as constants in the study code before any $ is computed:
  dev minutes = every decision minute (10:00..15:50) of every dev trade day (2016-04-01..2021-12-31; full sessions:
  not an early close, at least 385 bars, a 15:54 bar).
  e* = the 33.33rd percentile of dev ER values (numpy linear); ER is in the bottom third when ER <= e*.
  s* = the smallest integer s >= 1 such that the share of dev minutes with S >= s is at most one third; S is in the
  top third when S >= s*. (S is a count with many ties; this keeps the share at or under a third.)
- Variants:
  G1: ROUGH(t) if ER(t) <= e*.
  G2: ROUGH(t) if G1 AND S(t) >= s*.
  G3: ROUGH(t) if G2 AND B(t).
- Free settings: L = 60 (minimum 30), the one-third cuts, h = 0.25 x M20, the 15-minute box. No other value is run.

## The block (inside each engine, not by deleting trades afterwards)

- An entry the engine would make at minute m (the bar whose open fills a market entry, or the bar in which a resting
  stop entry fills), with 10:00 <= m <= 15:50 and ROUGH(m), is refused. The gauge at m reads only bars stamped before
  m. It is refused exactly where each engine refuses an entry for its daily loss limit, so a refused signal is dropped
  and the card may enter on a later signal (desk engine: a Card 46C band touch refused by the gauge does not mark that
  side blocked for the day; EMA engine: a resting stop entry hit while ROUGH is cancelled, as for any refused entry).
- Open trades keep their stop, keeper (+$200 arm / lock +$100 / 0.5% trail where the engine has it), take, signal
  exits and the flat, unchanged. Every other rule of each engine is unchanged; the $750 limits and the re-entry rules
  interact with the block as they would live, which is why it runs inside the engine.
- The gauge reads QQQ only and is the same for every line, TQQQ lines included.

## Engines, bases, costs, periods (reproduced first)

Desk cards (windows 1 and 2): research/run_desk_chop_exit.py's engine (batch 149's, prereg b33936c, code 7ac9f00),
imported and not edited, rebuilt with one more switch (the gauge block). Lines: Card 2, Control, Mauricio v1, O1,
Card 46C, Card 2 MP QQQ, O1 MP QQQ, Card 2 MP TQQQ, O1 MP TQQQ, Lag-1, JB-1 v7 (Card 46 is not in this engine's
desk; 46C stands for the family). W1 = gates on (batch 149's desk exactly: G4BASE gate, $750 desk daily limit, loser
limits); W2 = every block off (gate allows all, no $750 limit, no loser limits). Sizing $100 risk at each line's
stop. Costs: 1 cent a share a side judged (batch 149's); every desk run is repeated at 2 cents a side and reported
as information.
- Bases: W1 TAKE (live window 1 rule, +$100 take per line) and W2 TAKE (judged); W1 NOTAKE and W2 NOTAKE (no take)
  reported as information.
- Reproduction (printed first; FAILED CHECK stops the run): with the gauge off, W1 TAKE = batch 149 TP100 trade for
  trade and the TP100 row of trader/research/batch149_out.txt (20,742 trades; total, max DD and periods within $1),
  as trader/research/desk_chop_exit_out.txt reproduced; W1 NOTAKE, W2 TAKE, W2 NOTAKE = batch 149's engine with the
  window's settings, trade for trade.

EMA cards (window 6): research/run_ema_chop_exit.py (prereg ff32c8e, code 1cad8fe), its generalised simulator
(batch 148's sim_day) with one more switch (the gauge block); batch 148's series, events, sizing (capped at floor(200,000
/ entry)), $750 daily loss limit per line and 15:54 flat unchanged. Cards E1, E1-200, E7, E3, E5, E4, E8, E2; desk =
the 8-card sum. Costs: 2 cents a share a side judged (batch 148's); 1 cent and 3 cents not run.
- Bases: EMA T100 (own exit plus the +$100 take per line) and EMA OWN (own exit only), both judged.
- Reproduction (printed first; FAILED CHECK stops the run): with the gauge off, every card's OWN and T100 trades at
  2 cents equal batch 148's sim_day on every day and trader/research/batch148_trades.csv trade by trade and in total
  $ (as trader/research/ema_chop_exit_out.txt reproduced); the trade-day count is batch 148's 2,664.

Window 3 (Original Cards) runs only in window 3's container: out of scope here.

Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10.

## Trials (12) and the random-flag control (information, and the fourth pass condition)

Trials: G1, G2, G3 x bases W1 TAKE, W2 TAKE, EMA T100, EMA OWN. Ledger variants `W1TAKE-G1` .. `EMAOWN-G3`
(batch and family sea-gauge, origin human, window DESK), registered with this file's commit before any result run.
The NOTAKE runs and the controls are not trials.

Random-flag control (per trial): 200 runs of the same engine and base in which every trade day's ROUGH flags over its
351 decision minutes are rotated circularly by an offset drawn uniformly from 1..350 (independently for each day),
so each day keeps exactly its blocked share and the length of its ROUGH stretches; only the timing is random. A fresh
numpy generator seeded 20261218 is used for each trial. All trade days are run; the pass rule reads the hold period.

## Pass rule (per trial; all four must hold)

Daily difference = variant minus its base, desk sum (desk: all 11 lines; EMA: the 8-card sum), every trade day,
at the judged cost.
1. The mean daily difference is above zero in dev, in check AND in hold.
2. t >= 3 over the full sample (t = mean / (sd / sqrt(days)) of the daily difference).
3. 20-day block bootstrap t >= 3: moving blocks of 20 sessions, 2,000 resamples, seed 20261218, t = mean difference /
   standard deviation of the resampled means.
4. The variant's hold-period mean daily desk $ is above the 95th percentile of its 200 random-flag control runs'
   hold-period means.
Reported next to the verdict, not gates: the ledger's deflated Sharpe (DSR) at its N; the maximum drawdown of the
variant vs its base (desk: trades in entry order, as the desk engine reports it; EMA: the daily series, as batch 148
reports it); the control percentile over the full sample.

## Reporting

- Per trial: total $, trades, won %, $ per day, worst day, max DD, by period; the daily difference by period (mean,
  t); the 2-cent desk figures; per line / per card differences by period; entries refused by the gauge.
- By day type, from trader/research/day_labels.csv (hindsight, description only, never an input): CHOP if CHOP = 1;
  TREND if T1 = 1 or -1; OTHER the rest. The daily difference by day type (mean, t, n), and the trades and refused
  entries by day type: did the gauge keep the boats out on CHOP days without missing TREND days?
- How often each gauge reads ROUGH: share of decision minutes ROUGH, by period and by day type (CHOP vs TREND vs
  OTHER), and the share of days with any ROUGH minute.
- Outputs (outside git): trader/research/sea_gauge_out.txt; trader/research/sea_gauge/ (per-trial daily difference
  CSVs "date,pnl" against the trial's base, verdicts.json).
- Study code: research/run_sea_gauge.py, written after this commit and committed before its result run; before that
  commit it may be run only in smoke modes that print counts and the dev cut points, never $.

## Multiple testing

Twelve trials in a programme of about 2,700 counted tests. W1 and W2 share signals and most trades, and EMA T100 and
EMA OWN share entries, so the 12 are far from independent; a pass on one base only is weak. The ledger's DSR is
reported for each.
