# Batch 147 pre-registration: the three untested trader setups (Pinball, School Run, oscillator failure swings)

Written Thu 17 Dec 2026, committed and pushed BEFORE any batch 147 code was written or run. Contains no results.
Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/, a card, a
scheduled task or a live runner.

## Why

Jose, Thu 17 Dec 2026: "now the indicators". The research report "Best day traders and top indicators" (section
"Three trader setups remain untested, all with low odds") lists three setups the desk has never run: Raschke's
Momentum Pinball (same-day version), Hougaard's School Run, and Williams %R / Wilder RSI failure swings on 5-minute
bars. Question: does any of them make money on QQQ, same day only, under the desk's risk rules, well enough to be the
strategy for trading window 5 (paper account PA3WILC1Z, empty)? Window 5 never runs the Trend Watcher or its gate,
so no variant here uses a trend gate.

## Data, days, split, costs (as batch 146)

- QQQ 1-minute SIP bars, regular session 09:30-15:59, cached research data (`run_batch88.load`, RESEARCH_DATA).
- Trade days: batch 146's list (`run_batch137.prepare` -> `run_batch107.build_days`): 2016-04-01..2026-12-10, full
  sessions only (no early closes, at least 385 bars, a 15:54 bar).
- In-sample (IS): 2016-04-01..2022-12-31. Out-of-sample (OOS): 2023-01-01..2026-12-10. Nothing is chosen in this
  batch (all variants are fixed below), so IS is information only; the pass rule uses OOS.
- Costs: 1 cent a share a side (1x) and 2 cents a share a side (2x), every run at both.
- Indicator history (Judgment): the daily closes for setup A and the 5-minute series for setup C are built from EVERY
  session in the cached 1-minute data from 2016-01-04 on (early-close sessions included), so they are warm before the
  first trade day. Only trade days are traded.

## Common rules (Major's rule as live, MAJOR_RULE.md, with Jose's +$100 take; as batch 146)

- Shares = floor(100 / |entry - stop|). Stop rounded to the cent away from the entry.
- Stop distance FLOOR 0.10% of the entry for every variant (as batch 146): a setup stop nearer than that is moved out
  to 0.10% (a tiny range would otherwise mean a huge share count). Stop distance CAP 0.40% of the entry only for C and
  C2, whose stop is a swing extreme plus a pad like batch 146's pivot stop. A and B keep their range stop with no cap
  (Judgment: the other side of the range IS the setup; Major's sizing keeps the loss at the stop at $100 anyway).
- Take +$100 a line: take price = entry + side x 100 / shares. Every variant is ALSO run WITHOUT the take (suffix
  -NT): exit only at the stop, the variant's own signal exit (C, C2 only) or the 15:54 flat. Both lines are fixed now.
- Fill order, bar by bar, as batch 108's simulator (and batch 146): at a bar's open: 15:54 flat (at the open of the
  15:54 bar); a signal exit (C, C2: the opposite signal, at this open); a stop or take the open has gapped through
  (filled at the open). Then entries. Then inside the bar: the stop first (filled at the stop), then the take (filled
  at the take price). The entry bar itself is checked inside the minute (stop first).
- Stop-order entries (A, B): a buy stop at price T fills at the bar's open if the open is at or above T, else at T if
  the bar's high reaches T (sell stop: mirror).
- No new entry on a bar starting at or after 15:30. $750 daily loss limit per variant: no entry when the variant's
  realised loss today + $100 > $750. No overnight: flat at the 15:54 bar's open.

## The variants (fixed; one position at a time per variant)

### A: Raschke Momentum Pinball, same-day version
- Daily closes: the last regular-session 1-minute close of each session. x(t) = C(t) - C(t-1).
- LBR/RSI = RSI(3) of the series x, Wilder smoothing as Pine `ta.rsi(ta.change(close), 3)`: u(t) = max(x(t) - x(t-1),
  0), dn(t) = max(x(t-1) - x(t), 0), averages seeded with the simple mean of the first 3 values, then
  avg = (2 x avg + new) / 3; RSI = 100 - 100 / (1 + avgU / avgD) (100 when avgD = 0). Judgment on the smoothing.
- The value used on trade day d is the one computed through the close of the session BEFORE d (prior sessions only).
- Value < 30: long setup. Buy stop at the first-hour high + 0.01 (first hour = bars 09:30-10:29), live from the 10:30
  bar to the 15:29 bar. Stop = first-hour low - 0.01 (floor applies). Value > 70: mirror short (sell stop at the
  first-hour low - 0.01, stop at the first-hour high + 0.01). 30..70: no trade. One trade per day at most.
- Exits: stop, take (A only), 15:54 flat.

### B: Hougaard School Run on QQQ
- Range = the 09:45-09:59 bars (the second 15-minute bar). From the 10:00 bar to the 15:29 bar: buy stop at range high
  + 0.01 and sell stop at range low - 0.01, OCO, first trigger only, one trade per day.
- Stop (Judgment): 1 cent beyond the other side of the range, i.e. the other order's trigger price (floor applies).
- If one bar reaches both triggers (Judgment): an open at or beyond a trigger fills that side at the open; otherwise
  the side whose trigger is nearer the bar's open is filled (ties: long), and the same bar's stop check then applies.
- Exits: stop, take (B only), 15:54 flat. Hougaard's overnight-range filter is NOT tested in this batch.

### C: Williams %R(10) failure swing on 5-minute bars
- 5-minute bars from the 1-minute bars: bucket k = (minute - 09:30) // 5; open = first bar's open, high / low = max /
  min, close = last present bar's close. A bucket is COMPLETE when the first 1-minute bar of a later bucket arrives;
  its signal is acted on at the open of that 1-minute bar (normally hh:m0 / hh:m5). Point in time, also on gap days.
- %R(10) = -100 x (HH10 - C) / (HH10 - LL10) over the last 10 complete 5-minute bars including the current one (-50
  when HH10 = LL10). Continuous across sessions (Judgment; yesterday's bars are complete and known).
- Long: previous %R <= -80 and current %R > -80. Short: previous %R >= -20 and current %R < -20.
- Stop: long = lowest low of the last 10 complete 5-minute bars (including the signal bar) - 0.05; short = highest
  high + 0.05; distance from the entry floored at 0.10% and capped at 0.40% of the entry.
- Entry at the open after the signal. Exit on the opposite signal at the same open, which also enters the other side
  (close and reverse, as batch 146's V2I-M), within the daily loss limit and the 15:30 cut-off. A same-side signal
  while in a trade is ignored (no stacking). After a stop or take the next signal may enter again.

### C2: RSI(14) failure swing on 5-minute bars
- As C, with Wilder RSI(14) of the 5-minute closes (seeded with the simple mean of the first 14 changes, continuous
  across sessions). Long: previous RSI <= 30 and current RSI > 30. Short: previous RSI >= 70 and current RSI < 70.
  Same stop, entry and exit rules as C.

Lines judged (8): A, A-NT, B, B-NT, C, C-NT, C2, C2-NT.

## Causal check (printed before any result; any mismatch = FAILED CHECK, the run stops and reports only the check)

On 40 trade days drawn at random (seed 147):
- A: the LBR/RSI value and setup side used on day d are recomputed by brute force from the daily closes of sessions
  strictly before d only; the first-hour high / low are recomputed from bars before 10:30 only; every A entry is on a
  bar at or after 10:30.
- B: the range is recomputed from the 09:45-09:59 bars only; every B entry is on a bar at or after 10:00.
- C, C2: at every 1-minute bar of the day, the signal side and the raw stop used by the simulation are recomputed by
  brute force from the raw 1-minute bars of the 20 previous sessions plus today's bars strictly before that bar
  (5-minute bars rebuilt, %R and RSI recomputed from scratch on that window). Every signal must match exactly.
- Also printed: how many trade days each setup was armed / traded.

## Baseline and measures (as batch 146)

- Baseline JB1-V7: JB-1 v7 as batch 145 runs it live (`run_batch145.run_job`, spec ((JB-1, +100),), gate "live"),
  same days, same split, batch 145's engine unchanged. JB1-NOGATE (gate "off") for information.
- Per line, FULL / IS / OOS, 1x and 2x: trades, win rate, average $ a trade, t of the per-trade P&L (information),
  $ a day (every trade day counts, no-trade days $0), share of days >= +$200 and <= -$200, max drawdown of the daily
  cumulative P&L, total $, longs / shorts; results per calendar year; exit mix; worst and best trade.

## Pass rule (frozen; exactly batch 146's; each line against JB1-V7 on the same days)

A line PASSES only if all five hold:
- P1: OOS mean $ a day at 2x costs is higher than JB1-V7's OOS mean $ a day at 2x costs.
- P2: OOS total at 2x costs is above $0.
- P3: OOS max drawdown at 2x costs is no worse (not larger) than JB1-V7's OOS max drawdown at 2x costs.
- P4: positive at 2x costs in at least 3 of the 4 OOS calendar years (2023, 2024, 2025, 2026 to 10 Dec).
- P5: at least 100 OOS trades; fewer = "too few to judge", not a pass.
Batch 146's rule has no t gate. Information, not gates: per-trade t; the HANDOVER research gates G1 (full-period t
>= 3 at 1x) and G2 (OOS positive with t >= 2), printed as would-pass / would-fail; a moving block bootstrap of the OOS
daily difference vs JB1-V7 (blocks of 20 days, 1,000 draws, seed 147, `run_batch108.boot_share`); the number of lines
(8) on top of the programme's earlier tries.

## Rules for the result

- Failures are kept and reported. A pass is evidence only: nothing is approved; any use in window 5 is a new card
  (shadow first, per Jose's rule of 11 Dec), decided by Jose or Major.
- Outputs (numbers) only in trader/research/batch147_out.txt and trader/research/batch147_summary.md (outside git).
- One amendment is allowed, for bugs only, written below as a labelled AMENDMENT and committed before the re-run.

## AMENDMENTS

None.
