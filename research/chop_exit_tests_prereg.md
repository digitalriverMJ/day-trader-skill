# Choppy-day exit tests: pre-registration (three tests on the Original Cards)

**WITHDRAWN, Thu 17 Dec 2026 ~18:45 ET, before any code or run.** Jose froze the rules and strategies of
windows 1, 2 and 3 ("those rules and those strategies can't be touched anymore"). These tests aim at changing
the Original Cards (window 3), so they will not be run. The ten trials stay in the ledger with no result.

**REINSTATED AS SHADOW RESEARCH, Thu 17 Dec 2026 ~19:25 ET, still before any code or run.** Jose: "ok run the
tests but shadow & dont change any card in any window", then "run all windows each stratergy". The rules below are
unchanged and are run as research only. Window 3 stays frozen: no card, runner or rule changes from any result.

Written Thu 17 Dec 2026 ~18:30 ET in the DESK window and committed BEFORE any code for these tests exists and before
any result is computed. Contains no results. Asked by Jose ("yes pre-register the top 3 tests"), after the research
report "Early chop day detection QQQ" (reports/, outside git) ranked these three first. Research only: no orders, no
card change, no change to a live runner, trader-desk/ or a scheduled task. A verdict is information for Jose and
Major; any card change after it is a new card version they decide.

## Engine, data, costs, periods (the same as research/oc_take_prereg.md, so results compare directly)
- Engine: research/original_cards_live.py run_replay(day, quiet=True), setup(original-cards-v3.json) for the
  no-take base and setup(original-cards-v4.json) for the take base. The tests below change only WHEN the take is on,
  HOW FAR it is, or WHETHER a line may open again; entries, stops, targets, Card 46 trail and flat time are the
  card's own.
- Bars: Alpaca SIP 1-minute QQQ bars, regular session, in the runner's own cache. Daily bars: the runner's
  Data.daily. Sessions 2016-04-01..2026-12-16 with a full set of bars.
- Pots: B = $200,000 every day, P = B / 6, shares = min(74, floor(P / entry price)), as in v3 and v4.
- Costs: 1 cent a share plus $0.0035 a share on each side of every closed trade.
- Take size: wherever a test uses "the take", it is measure B of the take study, the same size as today's $100:
  TAKE_day = 100 x (shares x open) / 33,333.33, shares = min(74, floor(33,333.33 / open)), open = the day's first
  1-minute open. Measure A (a flat $100) is reported beside it for the hold period only.
- Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-16.
- Study code: written after this commit, committed before its first result run; before that commit it may be run
  only in a smoke mode that prints counts, never $.

## Common terms (all computed with data up to the decision minute only)
- D = the session; D-1 = the previous session.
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

## Test 1: exit switch on an early read (6 variants)
- Form A (take on, switched off on a trend read): run as v4 with the take on from the open. At decision time T,
  if TREND READ(T), the take is removed for the rest of the day for every line, open or new; those lines are then
  managed exactly as v3 (no take).
- Form B (take off, switched on on a calm read): run as v3. At T, if CALM READ(T), the take is added for the rest
  of the day for every line, open or new. An open line already past its take at T closes at the open of the T bar.
- T in {10:00, 10:30, 11:00}. Variants: A-1000, A-1030, A-1100, B-1000, B-1030, B-1100.
- Random-flag control: for each variant, 200 runs where the switch fires on randomly chosen days at the same rate
  as the real read fired in that period (fixed seed 20261217), same T, same form.
- Pass (per variant): the daily P&L difference against v4 AND against v3 has a mean above zero in dev, check and
  hold; t >= 3 over the whole sample for both differences; and the variant's hold-period mean is above the 95th
  percentile of its random-flag control.

## Test 2: a take sized to the day (2 variants)
- The take is a price distance instead of a dollar amount: line closes when side x (price - entry) >= DIST, with
  DIST = k x M20(D) x clip(RR(D, entry minute), 0.5, 2.0). For an entry before 09:45, RR is set to 1.0.
- k0 is calibrated once, on dev days only, before any scoring: k0 = median over dev days of
  (TAKE_day / shares_day) / M20(D), with TAKE_day and shares_day as defined above. k0 is printed and frozen before
  the scoring run. Variants: A2-k0 (k = k0) and A2-k15 (k = 1.5 x k0). No other k is run.
- Pass (per variant): the daily difference against v4 AND against v3 has a mean above zero in dev, check and hold,
  t >= 3 over the whole sample against v4, and maximum drawdown over the whole sample no worse than v4's.

## Test 3: a card's first stop ends its day (2 variants)
- After a line's first trade of the day that closes on its stop (exit reason containing "stop"), that line opens
  no new trade that day. Other lines are unaffected. Variants: A3-v4 (on v4) and A3-v3 (on v3).
- Information first, reported per line on the base runs: mean next-trade $ after a losing trade vs after a winning
  trade, with counts.
- Pass (per variant): the daily difference against its own base has a mean above zero in dev, check and hold, and
  t >= 3 over the whole sample with a day-block bootstrap (blocks of 20 sessions, 2,000 resamples, seed 20261217).

## Reported for every variant
Total $, trades, won %, $ per day, worst day, maximum drawdown, by period, by line and by day type; the daily
difference against each base by period and day type (mean, t, share of days positive); for Test 1 and Test 2 also
split by "W(D, T) already >= the 60-day median range at T: yes / no", because on wide mornings part of the TREND
label is already known by T. How often each read fires, by period.

## Multiple testing
Ten variants. All ten are registered in the trial ledger (family chop-exit) before the run, results recorded with
their daily series, and judged at the desk's bar (t >= 3, deflated Sharpe at the ledger's N). A pass is a candidate
for a pre-registered shadow decided by Jose and Major, not an approval.
