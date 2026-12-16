# Batch 145 pre-registration: the "+$200 a day" study of the live desk

Written Wed 16 Dec 2026 ~14:10 ET, committed BEFORE any run of the batch 145 code. Contains no results.
Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/ (desk.py,
trail_watch.py), research/jb1_bb.py, research/free_shadow_live.py, a card or a scheduled task.

## Why

Jose (owner), Wed 16 Dec 2026 ~14:07 ET: "The test is we need to be banking $200 a day. So either you start looking
for new strategies to make it work, or start perfecting the strategy we have now mathematically, start adjusting and
see what works."

## Questions

- Q1. How far is the live desk, as it runs today, from +$200 banked a day?
- Q2. What does each card bring on its own?
- Q3. Which changes that stay inside the risk rules ($100 risk a trade, $750 daily loss limit, flat by 15:54, paper
  only) raise the banked P&L a day out of sample?

## Engine, data, costs

- Engine: batch 144's desk simulator (research/run_batch144_lock.py, `sim_desk144` with no step), which is batch 108's
  `sim_desk` with batch 131's replacements. Data and trade days: `run_batch137.prepare` (cached QQQ 1-minute SIP bars,
  trade days 2016-04-01..2026-12-10; TQQQ bars only where cached, which is the last two years).
- Sizing: shares = floor(100 / |entry - stop|) at each card's own stop (Major's rule).
- $750 daily loss limit on new entries, shared by the desk (realised loss today + $100 must be <= $750).
- Flat at the open of the 15:54 minute (Lag-1: its market-on-close).
- Costs: 1 cent a share a side (1x); 2 cents a share a side (2x). Every run is done at both.
- A take at +$X per line is filled at the take price inside the minute (at the open if the open is past it). The live
  keeper polls every 15 s and sends a market order, so live fills can differ a little.

## LIVE (the desk as it runs today, the comparison for every variant)

- Lines: Card 2, Control, Mauricio v1, O1, Card 46C (the desk's Card 46 line, batch 107 convention), Card 2 MP QQQ,
  O1 MP QQQ, Card 2 MP TQQQ, O1 MP TQQQ, Lag-1, JB-1 v7. No daily trade limits on any line.
- Gate: Rule One as live (`run_batch115.live_gate`: each line's own filter, the DAY read, the OPEN read before 10:30,
  F2 on every line) plus G4 on JB-1 (`run_batch139.arm_gate`). NO computed chop block: the automatic chop read is off
  live since 15 Dec ~15:42 (CHOP_AUTO False), and declared choppy days do not exist in the history. This is the one
  difference from batch 144's BASE gate (which blocked JB-1 on the computed XONLY chop read).
- Exit: take +$100 per line (TAKE_USD = 100 since 16 Dec ~11:42), the $100 stop, the +$200 arm / lock +$100 / 0.5%
  trail (rarely reached under a +$100 take), each card's signal exits, 15:54.
- Per-card books (16 Dec ~13:58): each line holds its own position. Item (e) below checks the simulator does this.
- Reproduction check, printed first: the same engine with batch 144's gate (XONLY chop block on JB-1) and the +$100
  take must equal batch 144's TP100 row in trader/research/batch144_out.txt (trades equal; total and max DD within $1).
  If it does not, the run stops and reports the failed check only.

## Split

- In-sample (IS), used for every choice: 2016-04-01..2022-12-31.
- Out-of-sample (OOS), used only for the report and the pass gates: 2023-01-01..2026-12-10.
- The TQQQ lines have no IS data. Any per-line choice keeps them at the live setting (kept, +$100 take, gate on).

## Measures (per desk and per line alone; full, IS and OOS; at 1x and 2x)

- Banked P&L a day = the sum of the day's closed trades after costs. Every trade day counts, days with no trade as $0.
- Mean $ a day; share of days >= +$200; share of days <= -$200; worst day; max drawdown of the daily cumulative P&L;
  trades a day; total $.
- Each line ALONE: the line run by itself in the same engine (LIVE gate, +$100 take, its own $750 limit).
- Each line INSIDE the LIVE desk: n, total $, IS / OOS.

## Variants (all inside the risk rules)

- (a) DROP: the LIVE desk without the lines whose in-desk IS total (1x) is below $0.
- (b) TAKE: each line's take chosen IS from {+$100, +$200, +$400, none}: the desk is run four times with every line on
  one take; for each line the take with the highest in-desk IS total (1x) is picked (ties: the smaller take). Then one
  desk run with the picked takes. "None" = no take, the +$200 arm / lock +$100 / 0.5% trail, signal exits and 15:54.
- (b0) The uniform takes TAKE200, TAKE400, TAKENONE (every line the same take) are reported and judged by the same
  gates as fixed variants (they need no choice).
- (c) GATEOFF: LIVE with no entry gate at all on any line (no Rule One reads, no F2, no G4).
  (c-card) The gate on or off per line, chosen IS: for each line, the in-desk IS total (1x) under LIVE vs GATEOFF;
  off only if strictly higher.
- (d) BANK200: LIVE plus: once the day's realised desk P&L (closed trades, after costs) reaches +$200, no new entry on
  any line for the rest of the day; open lines run to their own exits.
- (e) Not a variant, a check: in the LIVE run, count the trades that were open at the same minute as a trade on the
  opposite side in the same symbol (other line). If the count is above 0 the simulator already lets opposite-side
  cards trade at once, as the per-card books now do live.
- (f) COMBO (my own variant 1, declared here before any run): the lines kept by (a), each with its take from (b) and
  its gate on/off from (c-card), all IS choices as above, in one desk run.
- Up to 2 more of my own variants may be added after the first run if the numbers point to them. Each is written below
  as a labelled AMENDMENT with its reason and committed before its run; every IS choice still uses IS only.

## Pass gates (all three, each against LIVE on the same days)

- P1: OOS mean banked $ a day is higher than LIVE's OOS mean.
- P2: the OOS total at 2x costs is above $0.
- P3: the OOS max drawdown (daily cumulative, 1x) is at most 1.5 x LIVE's OOS max drawdown.
- Information (not a gate): moving block bootstrap of the OOS day-by-day difference vs LIVE (blocks of 20 trade days,
  1,000 draws, seed 145, `run_batch108.boot_share`), share of draws with the variant ahead; whether the OOS mean
  reaches +$200 a day; the number of variants tried (multiple testing).

## Rules for the result

- Failures are kept and reported. Every claim is labelled Verified (run and file named) / Reported / Judgment.
- A pass is evidence only. Nothing is approved; any live change is a new card version that Jose or Major decide.
- Outputs (numbers) go to trader/research/batch145_out.txt and trader/research/batch145_summary.md (outside git).

## AMENDMENTS

- A1 (Wed 16 Dec 2026, written after the first full run, committed before the re-run). My own variant 2, JOINT: for
  each line, one IS choice among 9 options, drop, or a take in {+$100, +$200, +$400, none} with the gate on or off; the
  option with the highest in-desk IS total (1x) wins (drop counts as $0; ties: keep the live setting first, then the
  smaller take, then gate on). TQQQ lines (no IS trades) stay live. Then one desk run. Needs three extra 1x desk runs
  (every line at +$200 / +$400 / none with the gate off; +$100 with the gate off is GATEOFF). Reason: the first run
  showed (a) and (b) interact: (a) dropped O1, Lag-1 and JB-1 using the +$100 take, but O1 and JB-1 are positive IS
  at +$400 or with no take. JOINT is judged by the same three gates vs LIVE. The first run's output is kept as
  trader/research/batch145_out_run1_registered.txt; every registered figure must come out the same.
  Also a print fix: the reference block B144-TP100 printed its 1x rows as 2x; it now prints the real 2x run.
