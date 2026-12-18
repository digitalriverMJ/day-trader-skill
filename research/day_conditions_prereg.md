# Day conditions search: pre-registration (family day-cond)

Written Thu 17 Dec 2026, evening ET, desk window. Research only: no orders, no broker calls, no card, gate, window
or scheduled task changes. Committed and pushed BEFORE the scoring code (research/day_conditions.py) exists, and
before any card's P&L has been split by any field below. Any later change is added at the end as a labelled
AMENDMENT, committed before the re-run.

## Question

Jose, Thu 17 Dec 2026 ~20:20 ET: "have this analysis of every day ... compile one of these cards, and we get exactly
what the market was and what the conditions were. Maybe ... mathematically find a way to give us an edge."

Do conditions that are KNOWN BEFORE THE ENTRY change how a card does? If a condition is real, a card could trade
more on some days and sit out on others. The day cards (research/day_cards.py, commit 8b84433, output
trader/research/day_cards.csv outside git) hold the fields; this search scores them.

## Data

- Day cards: trader/research/day_cards.csv, built by `research/day_cards.py build` at commit 8b84433.
- Card $ per day: the cards' `pnl_<card>` column (trades entered that day, 0 when the card did not trade) for
  pre_ fields, and `pnl_<card>_after1030` (trades entered at or after 10:30) for m1030_ fields.
  - Desk cards (windows 1 and 2): trader/research/newbase_trades.csv, made by research/chop_scoreboard.py `newbase`
    (the NEWBASE desk of run_batch133: run_batch131.sim, $100 risk at each card's stop, P400 keeper: arm +$200,
    lock +$100, trail 0.5%, take +$400 per line; $750 daily limit; batch 115's live gate; XONLY chop block on JB-1;
    flat 15:54). `usd` is after 1 cent a share a side. It is NOT the +$100 take now live on window 1.
  - EMA cards (window 6): trader/research/batch148_trades.csv, `pnl_2c` (after 2 cents a share).
- Calendar: desk days only (`desk_day` = 1: not a 1 p.m. early close, at least 385 bars, last bar at 15:54 or
  later, as run_batch107.build_days), 2016-04-01 to 2026-12-10, in date order. A day whose field value is blank is
  left out of that field's trials (in and out).
- Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10.

## Conditions (exact list, fixed now)

pre_ fields (known at 09:30), tested on the card's WHOLE-DAY $ (`pnl_<card>`):

| # | field | what it is |
|---|---|---|
| 1 | pre_gap_pct | open vs the prior close, % (signed) |
| 2 | pre_prev_label | the prior session's label: CHOP / TREND / MIXED (frozen chop_scoreboard definitions) |
| 3 | pre_prev_range_rel | prior session's range / its 60-session median |
| 4 | pre_rv20_rank | 20-day realised volatility, rank vs the previous 252 sessions (0..1) |
| 5 | pre_vix | VIX close of the prior session |
| 6 | pre_vix_ts | VIX / VIX3M, prior session (above 1 = inverted) |
| 7 | pre_ret20 | 20-session return to the prior close, % |
| 8 | pre_dd252 | prior close vs the highest high of the last 252 sessions, % |

m1030_ fields (known at 10:30 only), tested ONLY on the $ of trades entered at or after 10:30
(`pnl_<card>_after1030`):

| # | field | what it is |
|---|---|---|
| 9 | m1030_range_rel | 09:30..10:29 range / its 60-session median |
| 10 | m1030_move | (price at 10:30 - open) / that range, signed |
| 11 | m1030_vwap_x | VWAP crosses 09:30..10:29 |
| 12 | m1030_eff | path efficiency: abs(price at 10:30 - open) / sum of abs 1-minute changes |

Exact definitions: the docstring of research/day_cards.py (commit 8b84433).

Not tested (information only, printed, never trials): day of week, FOMC day, day after FOMC, last session of the
month, options-expiry Friday (too few days per bin, or more than 3 values). CPI days are not in the data: bls.gov
answered "Access Denied" to scripts and the FRED release calendar could not be read from this environment.

## Bins (cut points set on dev days only, frozen)

Each numeric field is split into 3 bins by the 1/3 and 2/3 quantiles (numpy.quantile, linear) of its values on the
dev desk days (2016-04-01..2021-12-31, 1,434 days): low = value <= q1; mid = q1 < value <= q2; high = value > q2.
The same cut points are used in every period. They were computed from the field values only (no P&L):

| field | q1 | q2 |
|---|---|---|
| pre_gap_pct | -0.0974 | 0.3037 |
| pre_prev_range_rel | 0.8097 | 1.2498 |
| pre_rv20_rank | 0.2579 | 0.6362 |
| pre_vix | 13.3700 | 18.4833 |
| pre_vix_ts | 0.8297 | 0.9019 |
| pre_ret20 | 0.7349 | 4.1146 |
| pre_dd252 | -3.9056 | -0.8877 |
| m1030_range_rel | 0.8403 | 1.2399 |
| m1030_move | -0.2352 | 0.3676 |
| m1030_vwap_x | 4.0000 | 7.0000 |
| m1030_eff | 0.0704 | 0.1631 |

pre_prev_label uses its 3 values as the bins (CHOP, TREND, MIXED). The scoring code recomputes the cut points from
the cards and stops (FAILED CHECK) if any differs from this table by more than 0.0001.

## Cards and trials

Cards (19, each a trial set):
- the 11 desk lines: c2 (Card 2), control (Control), v1 (Mauricio v1), o1 (O1), c46c (Card 46C), c2mp_qqq
  (Card 2 MP QQQ), o1mp_qqq (O1 MP QQQ), c2mp_tqqq (Card 2 MP TQQQ), o1mp_tqqq (O1 MP TQQQ), lag1 (Lag-1),
  jb1 (JB-1);
- the 8 EMA cards in OWN mode: e1_own, e1_200_own, e2_own, e3_own, e4_own, e5_own, e7_own, e8_own.
- The EMA cards in T100 mode are printed as information only, not trials.

A trial = one card x one bin of one field. Variant name `<card>|<field>=<bin>` (bins low, mid, high, or CHOP, TREND,
MIXED), batch `day-cond`, family `day-cond`, origin ai, settings 1, window DESK, registered with this file's commit.
- pre_ trials: 19 cards x 8 fields x 3 bins = 456.
- m1030_ trials: Card 46C has no trade entered at or after 10:30 in the whole sample (it re-enters only before
  10:30), so its after-10:30 series is all zero; it gets no m1030_ trials. 18 cards x 4 fields x 3 bins = 216.
- Total: 672 trials. Every one is registered in the ledger (trader-desk/trial_ledger.py) BEFORE the run, and every
  one gets a result (PASS or FAIL) after it, failures included. Nothing is overwritten.

## Statistic and pass rule (frozen)

For a card and a bin: D = mean of the card's daily $ on bin days minus the mean on the other days of the same
calendar (days with a value for that field, not in the bin). Computed on the full sample and on each period.

- t: Welch t of D over the full sample, D / sqrt(var_in / n_in + var_out / n_out) (sample variances, n - 1).
- Bootstrap t: circular moving blocks of 20 consecutive desk days over the full calendar in date order, 2,000 draws,
  seed 20261218, one set of draws shared by all trials; each draw keeps each day's $ and its bin flag together and
  recomputes D; bootstrap t = D / standard deviation of the 2,000 resampled D.
- PASS only if ALL hold: (1) D has the same sign (nonzero) in dev, in check and in hold; (2) abs(t) >= 3;
  (3) abs(bootstrap t) >= 3; (4) at least 150 bin days in the full sample. Else FAIL.
- Direction: a PASS with D > 0 is labelled "trade more" (the card does better on bin days); D < 0 "sit out".
- DSR: reported next to the verdict, read from the ledger's result record (information, not a gate).

Daily series given to the ledger (`trial_ledger.result`): the bin days only (dates in order), each value = the
card's $ that day minus the full-sample out-of-bin mean. Its mean equals D. Its t is the one-sample t of the bin days
around the out-of-bin mean (it ignores the uncertainty of that mean), so the ledger's t and DSR are information.

## Information only (not trials, no verdict)

- Each card's mean daily $ by eod_label (CHOP / TREND / MIXED), full sample and per period, with day counts: what
  kind of day each card likes. eod_label is HINDSIGHT: it answers "what market do the cards like", never "what to do
  today".
- The same D for the EMA cards in T100 mode, and for the calendar flags (FOMC, day after FOMC, month end, opex) and
  day of week, all cards.

## Outputs (outside git)

- trader/research/day_conditions/: one CSV per trial (date, period, in_bin, card $, contribution) and
  all_trials.csv (every trial: D full / dev / check / hold, n, t, bootstrap t, verdict, direction, DSR).
- trader/research/day_conditions_out.txt: checks, counts of PASS / FAIL, every PASS with its numbers, the top results
  with all three periods, the eod-label table per card, the information tables.

## Warnings (read before using any result)

- eod_ fields are hindsight. They are NEVER a filter or an entry rule. Only pre_ (at 09:30) and m1030_ (at 10:30,
  for trades after 10:30) fields are usable before an entry.
- 672 trials is many. The ledger's N rises by 672, so the luck bar (the DSR benchmark) rises for every later test
  too. With this many tries some cells will look strong by luck; the three-period sign rule, t >= 3 and the block
  bootstrap are there to cut that down, not to remove it. Fields are correlated (VIX, realised volatility, drawdown),
  so passes may be one effect counted several times.
- The card $ come from backtests with the settings named above (P400 keeper on the desk cards), not from the live
  windows' current rules.
- A PASS is only a CANDIDATE for a shadow card. Any use goes to Major first, then Jose; it is never a live change,
  and windows 1, 2 and 3 are frozen (Jose, 17 Dec 2026 ~18:45 ET).
