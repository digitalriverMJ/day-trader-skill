# EMA cards choppy-day exit tests: pre-registration (three tests on the batch 148 EMA cards)

Written Fri 18 Dec 2026 in the DESK window and committed BEFORE any code for these tests exists and before any
result is computed. Contains no results. Asked by Jose (17 Dec ~19:15 ET): "ok run the tests but shadow & dont change
any card in any window". The choppy-day work belongs to window 6 (EMA cards); windows 1, 2 and 3 stay frozen.

Research only, shadow: no orders, no broker or Alpaca trading calls, no change to any card file (research/cards/),
trader-desk/, a live runner or a scheduled task. A verdict is information for Jose and Major; any card change after it
is a new pre-registered card version they decide (Major first). A PASS is a candidate for a shadow card, never an
approval.

Adapted from research/chop_exit_tests_prereg.md (the same three tests written for the Original Cards). The common terms
below are copied from it unchanged; the engine, cards, costs, sizing and sessions are batch 148's.

## Why

What is already known (desk check, 17 Dec, information only): all 8 EMA cards lose on choppy days and earn on trend
days, in both exit modes; the +$100 take helps on choppy days and costs on trend days. The three tests ask whether an
early, causal read of the day, or a take sized to the day, or stopping a line after its first stop, keeps the take's
help on choppy days without its cost on trend days.

## Engine, cards, data, costs, periods (exactly batch 148)

- Engine: research/run_batch148.py, imported and NOT edited: its 5-, 15- and 60-minute series, the card event code
  (`day_events`) and its simulator's fill order (`sim_day`). The test code copies `sim_day` into a generalised
  simulator with three switches (when the +$100 take is on, how far the take is, whether a line may open again); with
  every switch neutral it must give batch 148's trades exactly (checked, see below).
- Cards: the 8 cards of batch 148: E1, E1-200, E7, E3, E5, E4, E8, E2. Exit modes: OWN (the card's own exit) and T100
  (OWN plus the +$100 take per line, take price = fill + side x 100 / shares). Window 6 trades T100. A card's own take
  (E4's 2R) stays in every variant; when two takes are on, the nearer one works.
- Entries, stops, trails, signal exits, sizing (shares = floor(100 / |entry - stop|), capped at floor(200,000 /
  entry)), the $750 daily loss limit per line and the 15:54 flat are batch 148's, unchanged.
- Bars: QQQ 1-minute SIP bars from the cached research data that batch 148 loads (`run_batch88.load`, RESEARCH_DATA
  as for batch 148). Indicator history from every cached session (2016-01-04 on), as batch 148.
- Sessions: batch 148's trade days, 2016-04-01 to its last day (2026-12-10): full sessions only (no early close, at
  least 385 bars, a 15:54 bar). The code rebuilds the list with that filter and must find the same count batch 148
  printed (2,664 days) or it stops.
- Costs: 2 cents a share a side is the judged cost. 1 cent and 3 cents are run and reported beside it, not judged.
- Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10.
- Reproduction check (before anything else): from batch 148's own trade log, trader/research/batch148_trades.csv (2
  cents), the code reproduces every card's OWN and T100 total $ and trade count with the generalised simulator in
  neutral mode. Any card or mode that does not match = FAILED CHECK: the run stops and reports only the check.
- Study code: research/run_ema_chop_exit.py, written after this commit and committed before its first result run;
  before that commit it may be run only in a smoke mode that prints counts, never $.

## Common terms (all computed with data up to the decision minute only; unchanged from the Original Cards prereg)

- D = the session; D-1 = the previous session. Prior sessions for the terms below are every cached session (early
  closes included), as in batch 148's indicator history.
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
  the 60 previous sessions; OTHER the rest. Computed as the desk's reference scorer for the EMA-by-day-type test
  (sessions 2016-04-01..2026-12-10, a TREND label needs 60 previous sessions in that list).
- Where a minute's bar is missing, "the bar stamped T-1" means the last bar before T on that day.

## Test 1: exit switch on an early read (6 variants, per card)

- Form A (take on, switched off on a trend read): run as T100. At decision time T, if TREND READ(T), the +$100 take
  is removed from the open of the T bar for the rest of the day, for open and new lines; those lines are then managed
  exactly as OWN.
- Form B (take off, switched on on a calm read): run as OWN. At T, if CALM READ(T), the +$100 take is added from the
  open of the T bar for the rest of the day, for open and new lines (take price from each line's own fill and shares).
  An open line already past its take at T closes at the open of the T bar (batch 148's gap rule at that open).
- T in {10:00, 10:30, 11:00}. Variants: T1-A1000, T1-A1030, T1-A1100, T1-B1000, T1-B1030, T1-B1100.
- The read is the same for every card on a day (it reads only QQQ's bars).
- Random-flag control: for each variant, 200 runs in which the switch fires on randomly chosen days, in each period
  on exactly as many days as the real read fired in that period (drawn without replacement), same T, same form. A
  fresh generator seeded 20261218 is used for each variant. Because each day is simulated independently (batch 148's
  simulator keeps no state between days), a control run is computed exactly from the per-day results with and
  without the switch.
- Pass (per variant): the daily P&L difference against T100 AND against OWN has a mean above zero in dev, check and
  hold; t >= 3 over the whole sample for both differences (t of the daily differences, every trade day counted); and
  the variant's hold-period mean daily P&L is above the 95th percentile of its random-flag control.

## Test 2: a take sized to the day (2 variants)

- The +$100 take of T100 is replaced by a price distance: a line closes when side x (price - entry) >= DIST, with
  DIST = k x M20(D) x clip(RR(D, entry minute), 0.5, 2.0); RR is set to 1.0 for an entry before 09:45. The entry
  minute is the minute of the fill bar, so RR uses bars up to the minute before the fill. The take is filled as
  batch 148's take (at the open if gapped through, else at the take price inside the bar).
- k0 is calibrated once, on dev days only, before any scoring: k0 = median over dev trades of ($100 / shares) /
  M20(D), the trades being that card's T100 trades at 2 cents. Judgment: k0 is per card, because the cards' stops
  (and so their share counts and $100 take distances) differ a lot; one pooled k0 would change some cards' takes far
  more than others. The pooled value is printed for information. k0 is printed and frozen before the scoring step of
  the same run. Variants: T2-k0 (k = k0) and T2-k15 (k = 1.5 x k0). No other k is run.
- Pass (per variant): the daily difference against T100 AND against OWN has a mean above zero in dev, check and hold;
  t >= 3 over the whole sample against T100; and the maximum drawdown of the daily cumulative P&L over the whole
  sample no worse than T100's.

## Test 3: a line's first stop ends its day (2 variants)

- After a line's first trade of the day that closes on its stop (batch 148 exit reason "stop", which includes a
  trailed stop, e.g. E3's swing trail), that line opens no new trade that day. Other lines are unaffected. Variants:
  T3-T100 (on T100) and T3-OWN (on OWN).
- Method: computed exactly by dropping, per card and day, every base trade after the first "stop" trade. This is exact
  because in batch 148's simulator a later trade in a day depends on earlier ones only through the line's own state
  (position occupancy, the working stop order, the realised loss for the $750 limit, E4's one-trade cap), and up to
  and including the first stop exit the variant's state is identical to the base's; after it the variant enters
  nothing, so it has no further trades. The code also runs the rule inside the generalised simulator and must get the
  same trades (a mismatch = FAILED CHECK).
- Information first, per card on the base runs: mean next-trade $ (same day) after a losing trade vs after a winning
  trade, with counts.
- Pass (per variant): the daily difference against its own base has a mean above zero in dev, check and hold, and
  t >= 3 over the whole sample where t = mean daily difference / its day-block bootstrap standard error (moving
  blocks of 20 consecutive sessions, 2,000 resamples, seed 20261218).

## Judged units, ledger, multiple testing

- Each variant is judged on the 8-card sum (the daily P&L of the 8 lines added) and, as information, on each card
  separately with the same pass rule (per-card Test 1 controls use the same random days).
- Ten variants. One ledger trial per variant, judged on the 8-card sum, registered in trader-desk/trial_ledger.py
  (batch and family ema-chop-exit, origin ai, window DESK, this commit) BEFORE the run. Registering every card x
  variant (80) is not done: per-card results are information, not trials. The ledger result for each variant is the
  daily DIFFERENCE vs its base at 2 cents (8-card sum): Form A vs T100, Form B vs OWN, Test 2 vs T100, Test 3 vs its
  own base.
- The verdict is this pre-registered rule. The ledger's deflated Sharpe at its N is reported beside it; it is not a
  gate here. A pass is a candidate for a pre-registered shadow card decided by Jose and Major (Major first).

## Reported for every variant

Total $, trades, won %, $ per day, worst day, maximum drawdown, by period, by card and by day type, at 1, 2 and 3
cents (judged at 2); the daily difference against each base by period and day type (mean, t, share of days
positive). How often each read fires (TREND READ, CALM READ, OPEN-DRIVE, at each T), by period and by day type. For
Test 1 and Test 2 also split by "W(D, T) already >= the median full-session range of the 60 previous sessions at T:
yes / no" (for Test 2, T = 10:30, information), because on wide mornings part of the TREND label is already known by T.

## Outputs (outside git)

trader/research/ema_chop_exit_out.txt; daily series per variant and per base (8-card sum, 2 cents) as CSV "date,pnl"
in trader/research/ema_chop_exit/, plus the daily difference vs its base used for the ledger.

## AMENDMENTS

None.
