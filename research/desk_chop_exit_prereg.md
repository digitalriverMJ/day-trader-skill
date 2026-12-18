# Desk cards choppy-day exit tests: pre-registration (three tests on the batch 149 desk, windows 1 and 2)

Written Fri 18 Dec 2026 in the DESK window and committed BEFORE any code for these tests exists and before any
result is computed. Contains no results. Asked by Jose (17 Dec ~19:15 ET): "ok run the tests but shadow & dont change
any card in any window", then "run all windows each stratergy". This file covers the desk cards of window 1 (QQQ with
Trend Watcher) and window 2 (the same cards, every block off).

Research only, shadow: no orders, no broker or Alpaca trading calls, no change to any card file (research/cards/),
trader-desk/ (desk.py, trail_watch.py, jb1_bb.py and the rest), a live runner or a scheduled task. Windows 1, 2 and 3
stay FROZEN (Jose, 17 Dec ~18:45 ET): no result here changes them. A verdict is information for Jose and Major; a PASS
is only a candidate for a separate pre-registered shadow card that they decide (Major first), never an approval.

Adapted from research/chop_exit_tests_prereg.md (the same three tests written for the Original Cards). The common terms
are copied from it unchanged; the engine, desk, costs, sizing, fills and periods are batch 149's.

## Engine, desk, data, costs, periods (exactly batch 149)

- Engine: research/run_batch149_take.py, imported and NOT edited (batch 108's sim_desk with batch 131's replacements,
  batch 144's step hooks and batch 149's account-take hooks, none of the steps or account takes used). The test code
  rebuilds the same engine from the same source with the same replacements, plus three switches (when the take is on,
  how far the take is, whether a line may open again). With every switch neutral it must give batch 149's trades
  exactly (checks below).
- Desk: batch 149's desk as reproduced by batch 150: the ten desk lines with no daily trade limits (Card 2, Control,
  Mauricio v1, O1, Card 46C, Card 2 MP QQQ, O1 MP QQQ, Card 2 MP TQQQ, O1 MP TQQQ, Lag-1) plus JB-1 v7. Card 46 (the
  one-trade line) is not in this engine's desk (run_batch107.CARDS marks it desk false); Card 46C stands for the Card
  46 family. Per-card results are reported for all eleven lines.
- Data: run_batch144_lock.prepare(): cached QQQ 1-minute bars (RESEARCH_DATA = the desk scratchpad's nas folder, the
  default batch 149 and 150 used), trade days 2016-04-01..2026-12-10 (2,664 days), TQQQ bars aligned to the QQQ
  minutes (TQQQ lines trade from 2024-12-03).
- Sizing and exits: $100 risk at each line's own stop (shares = floor(100 / |entry - stop|)), the keeper's +$200 arm
  / lock +$100 / 0.5% trail, each line's own signal exits, flat at the open of the 15:54 minute (Lag-1 at the close).
- Fills: the engine's minute order, unchanged: at the open the 15:54 flatten, a signal exit, an open through the
  stop, the take at the open; then new entries; then a low / high through the stop fills at the stop; then the take;
  then the keeper moves the stop for the next minute. A minute reaching both stop and take counts as the stop.
- Costs: 1 cent a share a side (batch 149's judged cost). Every run is repeated at 2 cents a side and reported beside
  it as information, not judged.
- Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10.

## The two window versions (run and judged separately)

- W1 (window 1, gates on): batch 149's desk exactly: gate run_batch139.arm_gate(..., "G4BASE", {JB-1}, {}) (the live
  gate with F2 on every line, the MP pivot filter, G4 and the XONLY chop block on JB-1), the $750 desk daily loss
  limit on new entries, O1 / O1 MP 4-loser limits.
- W2 (window 2, every block off, as research/free_shadow.py lists it): the same engine and lines with the gate
  replaced by one that allows every entry, the $750 daily loss limit off and the loser limits off. Each line is then
  independent of the others. Known difference to the live window 2 (stated, not fixed): the live Card 46 line
  re-enters after any exit; this engine's Card 46C re-enters only after a stop before 10:29, as in W1.

## Bases (per window)

- TAKE: the engine's take mode as live, P100 (+$100 take per line). In W1 this is batch 149's TP100.
- NOTAKE: the same engine with no take, PNONE (the keeper's other exits only: stop, +$200 arm / lock +$100 / 0.5%
  trail, signal exits, flat).
- Reproduction checks, printed first; FAILED CHECK stops the run and nothing else is reported: (a) W1 TAKE with the
  switches neutral equals run_batch149_take.run_job(("TP100", 1)) trade for trade ($ within 1e-6) and equals the TP100
  row in trader/research/batch149_out.txt (trades equal; total, max DD, dev, check, hold each within $1; read from
  that file, the figures batch 150 also reproduced); (b) W1 NOTAKE neutral equals batch 149's engine run in PNONE
  trade for trade; (c) W2 TAKE and NOTAKE neutral equal batch 149's engine run with W2's gate, limit and loser
  settings, trade for trade.

## Common terms (all computed with data up to the decision minute only; unchanged from the Original Cards prereg)

- D = the session; D-1 = the previous session. Prior sessions are every cached QQQ session (run_batch88.load, early
  closes included).
- M20(D) = median of the regular-session high-minus-low over D-20..D-1.
- W(D, T) = high minus low of the 1-minute bars from 09:30 up to T-1 minute on day D.
- RR(D, T) = W(D, T) / median of W(d, T) over d = D-20..D-1 (same clock window on each prior day).
- sigma(T) = Card 2's noise unit: mean over D-14..D-1 of |close at clock T-1 / that day's open - 1|.
- P(T) = the close of the 1-minute bar ending at T (the bar stamped T-1).
- CALM(T): RR(D, T) <= 0.8 AND |P(T) / open - 1| < sigma(T).
- HOT(T): RR(D, T) >= 1.25 OR |P(T) / open - 1| >= sigma(T).
- OPEN-DRIVE (known at 10:00): with x = 0.05 x M20 and y = 0.20 x M20, up if low(09:30-09:59) >= open - x and
  close(09:59 bar) >= open + y; down is the mirror.
- TREND READ(T) = HOT(T) OR OPEN-DRIVE. CALM READ(T) = CALM(T) AND NOT OPEN-DRIVE.
- Day types for reporting only (after the close, never an input): CHOP |close-open| / range <= 0.30 with the close
  in the middle 60% of the range; TREND close in the top or bottom 10% of the range and range >= median range of
  the 60 previous sessions; OTHER the rest.
- Where a minute's bar is missing, "the bar stamped T-1" means the last bar before T on that day. A median with a zero
  denominator gives RR = 1.0.
- All reads use QQQ's bars only and are the same for every line, TQQQ lines included.

## Test 1: exit switch on an early read (6 variants per window)

- Form A (take on, switched off on a trend read): run as TAKE. At decision time T, if TREND READ(T), the take is
  removed from the open of the T bar for the rest of the day for every line, open or new; those lines are then managed
  exactly as NOTAKE.
- Form B (take off, switched on on a calm read): run as NOTAKE. At T, if CALM READ(T), the +$100 take is added from
  the open of the T bar for the rest of the day for every line, open or new (take price = the line's own fill +
  side x 100 / shares). An open line already past its take at T closes at the open of the T bar (the engine's take at
  the open).
- T in {10:00, 10:30, 11:00}. Variants: T1-A1000, T1-A1030, T1-A1100, T1-B1000, T1-B1030, T1-B1100.
- Random-flag control: for each variant and window, 200 runs in which the switch fires on randomly chosen days, in
  each period on exactly as many days as the real read fired in that period (drawn without replacement), same T, same
  form. A fresh generator seeded 20261218 is used for each variant. Each engine day starts with fresh state (no line,
  limit or counter carries over), so a control run is computed exactly from the per-day results with the switch fired
  and not fired; the code checks this on the real flags (composed = engine run, trade for trade).
- Pass (per variant and window): the mean daily desk difference against TAKE AND against NOTAKE is above zero in dev,
  check and hold; t >= 3 over the whole sample for both differences (t = mean / (sd / sqrt(days)) of the daily
  difference); and the variant's hold-period mean daily desk $ is above the 95th percentile of its random-flag
  control's hold-period means.

## Test 2: a take sized to the day (2 variants per window)

- The take is a price distance instead of a dollar amount: a line closes when side x (price - entry) >= DIST, with
  DIST = k x M20(D) x clip(RR(D, entry minute), 0.5, 2.0); RR(D, entry minute) uses the bars before the entry minute;
  for an entry before 09:45 RR is set to 1.0. The take fills as the engine's take does (at its price, or the open if
  gapped through).
- k0 is calibrated once per line and per window, on dev trades only, before any scoring: k0 = the median over that
  line's dev-period trades in the window's TAKE base of (100 / shares) / M20(D) (100 / shares is the price distance
  of today's +$100 take for that trade). Calibration reads only shares and M20, never $. The k0 values are printed by
  a calibration step and frozen as constants in the study code commit, before the first scoring run.
  Per line, because the lines' stops (and so their shares and take distances) differ by a factor of several.
- The TQQQ lines (Card 2 MP TQQQ, O1 MP TQQQ) have no dev trades, so no k0: they keep the +$100 take in Test 2.
- Variants: T2-k0 (k = k0) and T2-k15 (k = 1.5 x k0). No other k is run.
- Pass (per variant and window): the mean daily desk difference against TAKE AND against NOTAKE is above zero in
  dev, check and hold; t >= 3 over the whole sample against TAKE; and the maximum drawdown over the whole sample (desk
  trades in entry order, run_batch108d.maxdd) no worse than TAKE's.

## Test 3: a line's first stop ends its day (2 variants per window)

- After a line's trade closes on its stop (engine exit label "stop": the line's own -$100 stop, not "trail", the
  keeper's locked stop), that line opens no new trade that day (Card 46C re-entries included). Other lines are
  unaffected. Variants: T3-take (on TAKE) and T3-notake (on NOTAKE).
- Exactness: in W2 the lines are independent (no gate state, no shared limit), so the variant equals its base with
  each line's trades after its first stop dropped; the code computes both ways and checks they are equal. In W1 it is
  NOT exact: the $750 desk daily limit counts every line's realised $, so dropping one line's later trades can let
  another line enter later (or not) that day. W1 is run through the engine.
- Information first, reported per line on the base runs: mean $ of a line's next trade the same day after a losing
  trade vs after a winning trade, with counts.
- Pass (per variant and window): the mean daily desk difference against its own base is above zero in dev, check
  and hold, and t >= 3 over the whole sample with a day-block bootstrap (moving blocks of 20 sessions, 2,000
  resamples, seed 20261218): t = mean difference / standard deviation of the resampled means.

## Judging and reporting

- The desk sum is judged; per-card results are information. W1 and W2 are judged separately.
- Reported for every variant and window: total $, trades, won %, $ per day, worst day, maximum drawdown, by period,
  by line and by day type; the daily difference against each base by period and day type (mean, t, share of days
  positive); for Test 1 the random-control percentile of the hold mean; the 2-cent cost figures beside the 1-cent ones.
- Split by "W(D, T) already >= the median of W(d, T) over the 60 previous sessions: yes / no": at the variant's own T
  for Test 1, and at T = 10:30 for Tests 2 and 3, because on wide mornings part of the TREND label is already known by
  T. How often each read (TREND READ, CALM READ, OPEN-DRIVE) fires, by T and period.
- Outputs (outside git): trader/research/desk_chop_exit_out.txt; daily difference series per variant and window as
  "date,pnl" CSVs in trader/research/desk_chop_exit/ (one against each base; the ledger gets the one against the
  variant's own base: Form A and T2 against TAKE, Form B against NOTAKE, T3 against its base).
- Study code: research/run_desk_chop_exit.py, written after this commit and committed before its first result run;
  before that commit it may be run only in a smoke mode that prints counts (and the k0 calibration), never $.

## Multiple testing

Twenty trials: ten variants x two windows. All are registered in trader-desk/trial_ledger.py (batch desk-chop-exit,
family desk-chop-exit, variant W1-<name> / W2-<name>) before the run, results recorded with their daily difference
series, and reported with the ledger's deflated Sharpe at its N. W1 and W2 are not independent tests of different
ideas (same signals, mostly the same trades), so a pass in only one window is weak.
