# Batch 146 pre-registration: entries on the Watcher's V2 trend turns vs JB-1

Written Wed 16 Dec 2026 after the close, committed and pushed BEFORE any run of the batch 146 code. Contains no
results. Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/
(desk.py, trend_watcher.py, trail_watch.py), research/jb1_bb.py, a card or a scheduled task.

## Why

Jose, Wed 16 Dec 2026 after the close: "backtest the V2 trend turn entries first". Today JB-1 (1-minute Bollinger
20/2 close beyond the band, middle band sloping the same way) entered late in every move. The Watcher's "V2 ON
TRIAL" trend reader called today's intermediate legs earlier. Question: do entries taken on V2 trend turns make money
on QQQ, same day only, under the desk's risk rules, and do they beat JB-1?

## Data, days, split, costs (as batch 145)

- QQQ 1-minute SIP bars, regular session 09:30-15:59, cached research data (`run_batch88.load`, RESEARCH_DATA).
- Trade days: batch 145's list (`run_batch137.prepare` -> `run_batch107.build_days`): 2016-04-01..2026-12-10, full
  sessions only (no early closes, at least 385 bars, a 15:54 bar).
- In-sample (IS): 2016-04-01..2022-12-31. Out-of-sample (OOS): 2023-01-01..2026-12-10. Nothing is chosen in this
  batch (all variants are fixed below), so IS is information only; the pass rule uses OOS.
- Costs: 1 cent a share a side (1x) and 2 cents a share a side (2x), every run at both.

## The V2 read (the live code, imported, not copied)

- `trader-desk/trend_watcher.py`, section V2 ON TRIAL: `v2_supertrend` (1-minute Supertrend, Wilder ATR 14, x3.0),
  `v2_atr5` (5-minute ATR14, today only), `v2_zz`, `v2_hold`, settings `V2_ST` and `V2_ZZ`, run per session from
  09:30 exactly as `v2_read` does. INT: zigzag-confirm k 0.7 on R = 0.25 x ADR20, held with the Supertrend. DAY:
  break-with-grace k 0.5 on R = 0.50 x ADR20 (b = 0.25 x ATR5, G = 5), held with the Supertrend.
- ADR20 = mean regular-session high - low of the 20 previous sessions in the data (as `adr20()` live and batch 104).
- POINT IN TIME. The call at bar i is the LAST value of the V2 computation run on that session's bars 0..i only
  (what the live Watcher would say after bar i closed). Supertrend, zigzag and hold are forward state machines, so the
  whole-day replay equals the point-in-time call except where `v2_atr5` revises a 5-minute bucket whose last
  clock minute is missing (a gap): the whole-day replay closes that bucket at its last present bar, a minute-by-
  minute recomputation only when the next bar arrives. So: on every day with such a gap bucket the DAY call is
  computed by full recomputation at every minute; on other days the single replay is used.
- CAUSAL CHECK (printed before any result): on 40 sessions drawn at random (seed 146), including up to 10 gap days if
  any exist, the INT and DAY calls used by the simulation are compared at every minute with a brute-force
  recomputation on bars 0..i. Any mismatch = FAILED CHECK, the run stops and reports only the check. Also printed:
  how many days and minutes the whole-day replay differs from the point-in-time call (the repainting size).
- A TURN at bar j = the call changes at j to UP or DOWN (the first call of the day, from NONE, counts as a turn). It
  is known at the close of bar j; an entry fills at the open of bar j + 1.

## Variants (fixed; one position at a time per variant; each variant its own $750 daily loss limit)

Common rules (Major's rule as live, MAJOR_RULE.md, with Jose's +$100 take):
- Shares = floor(100 / |entry - stop|).
- Stop from the turn's PIVOT: long = the lowest 1-minute low from the previous turn bar of the same level (the first
  bar of the day if none) up to and including the turn bar j, minus 0.05; short = the highest high plus 0.05.
  Distance from the entry: at most 0.40% and at least 0.10% of the entry (a pivot on the wrong side of the entry gets
  0.10%). Stop rounded to the cent away from the entry.
- Take +$100 a line: take price = entry + side x 100 / shares. (The +$200 lock / 0.5% trail can never arm before a
  +$100 take fills, so it is not simulated.)
- Exits, bar by bar in the order of batch 108's simulator: at a bar's open: 15:54 flat (at the open of the 15:54
  bar); a signal exit (opposite turn of the variant's level at the previous bar's close); a stop or take the open has
  gapped through (filled at the open). Then entries at that open. Then inside the bar: the stop first (filled at the
  stop), then the take (filled at the take price). The entry bar itself is checked inside the minute.
- No new entry on a bar starting at or after 15:30. $750 daily loss limit: no entry when the variant's realised loss
  today + $100 > $750. No overnight.

- V2I-M: enter at the open after every V2 INT turn (UP = long, DOWN = short). The opposite INT turn closes at the
  next open and enters the other side at the same open (close and reverse).
- V2I-P: after each INT turn, enter only on the first PULLBACK within 30 minutes: the first closed bar q after the turn
  bar j (minute of q at most minute of j + 30) whose low is at or below the 1-minute EMA20 of closes and whose close
  is above it (short: high at or above, close below); entry at the open of q + 1. EMA20: alpha 2/21, carried across
  days. The window ends early if the INT call changes. No pullback in the window = no trade. One entry per turn. Same
  stop rule (the turn's pivot, distance from this entry). The opposite INT turn closes at the next open; the new
  turn then waits for its own pullback.
- V2D-M: V2I-M on V2 DAY turns (pivot and signal exits from the DAY level).
- V2I-M-G: V2I-M with the trend gate G4 at entry (JB-1 v7's gate: long only if the last closed 1-minute close is above
  the day's 09:30 open and above session VWAP and the 5-minute EMA50 rose on its last step; short the mirror), the
  research copy that matches desk.py (`run_batch137.RT.day_dir`, as batches 137-145 use it), read at the entry
  minute. A blocked turn is skipped; an open position is still closed by the opposite turn.

## Baselines (same days, same split, batch 145's engine unchanged)

- JB1-V7: JB-1 v7 alone as batch 145 runs it live (Rule One + F2 + G4 gate, +$100 take, JB-1's own stop,
  $100 risk, own $750 limit, flat 15:54): `run_batch145.run_job` with spec ((JB-1, +100),) and gate "live".
- JB1-NOGATE: the same with gate "off".
- Engine differences (stated, not adjusted): the V2 variants use this batch's own simulator written to batch 108's
  fill order; JB-1 uses batch 145's.

## Measures (per variant and baseline; FULL, IS, OOS; 1x and 2x)

Trades, win rate, average $ a trade, $ a day (every trade day counts, no-trade days $0), share of days >= +$200 and
<= -$200, max drawdown of the daily cumulative P&L, total $, results per calendar year, longs / shorts.
LATENESS (hindsight answer key, the Watcher diary's own legs: `trend_watcher.truth_legs`, INT R = 0.25 x ADR20 with
legs of 15+ minutes; DAY R = 0.50 x ADR20 with 45+ minutes, on the whole day's closes): for each entry, the true INT
leg in force at the entry bar; if the leg runs the trade's way: minutes from the leg's start pivot to the entry and
the share of the leg's pivot-to-pivot move already done at the entry price (the measure behind "70-95% done");
otherwise the entry is counted AGAINST (leg the other way) or NO LEG. Medians are printed (also at DAY level, for
information). JB-1's entry price for this measure = the entry bar's open.

## Pass rule (frozen; each V2 variant against JB1-V7 on the same days)

A variant PASSES only if all five hold:
- P1: OOS mean $ a day at 2x costs is higher than JB1-V7's OOS mean $ a day at 2x costs.
- P2: OOS total at 2x costs is above $0.
- P3: OOS max drawdown at 2x costs is no worse (not larger) than JB1-V7's OOS max drawdown at 2x costs.
- P4: positive at 2x costs in at least 3 of the 4 OOS calendar years (2023, 2024, 2025, 2026 to 10 Dec).
- P5: at least 100 OOS trades; fewer = "too few to judge", not a pass.
Information, not gates: the same comparison IS and FULL, against JB1-NOGATE too; a moving block bootstrap of the
OOS daily difference vs JB1-V7 (blocks of 20 days, 1,000 draws, seed 146, `run_batch108.boot_share`); the number of
variants (4) on top of the programme's earlier tries.

## Rules for the result

- Failures are kept and reported. A pass is evidence only: nothing is approved; any live use is a new card (shadow
  first, per Jose's rule of 11 Dec), decided by Jose or Major.
- Outputs (numbers) only in trader/research/batch146_out.txt and trader/research/batch146_summary.md (outside git).
- One amendment is allowed, for bugs only, written below as a labelled AMENDMENT and committed before the re-run.

## AMENDMENTS

None.
