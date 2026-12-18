# Sea take: pre-registration (switch the +$100 take on the PATH of the sea, desk cards of windows 1 and 2)

Written Fri 18 Dec 2026 in the DESK window and committed BEFORE any code for this test exists and before any result
is computed. Contains no results. Family `sea-take`, origin human: Jose picked the ideas I-20261218-1, -2 and -4
(trader/desk/learn/hypotheses.jsonl) on Fri 18 Dec 2026 ~00:10 ET with the words "do both at the same time".

Research only, shadow: no orders, no broker or Alpaca calls, no change to any card file (research/cards/),
trader-desk/ (desk.py, trail_watch.py, analyst.py and the rest), research/run_desk_chop_exit.py,
research/run_sea_gauge.py, a live runner or a scheduled task. Windows 1, 2 and 3 stay FROZEN (Jose, 17 Dec ~18:45
ET): no result here changes them. A verdict is information for Jose and Major; a PASS is only a candidate for a
separate pre-registered shadow card that they decide (Major first), never an approval.

## The idea

research/desk_chop_exit_prereg.md (Test 1, commit b33936c) switched the +$100 take on or off with a RANGE read
(CALM = a small range so far, HOT = a big range or an open-drive). Jose's view (17 Dec ~21:10 ET): rough water is a
zig-zag PATH, not a big range. So this test switches the take on the PATH read: straightness ER = |net move| / sum
of |1-minute changes|. Low ER = rough water (zig-zag); high ER = calm water (a smooth current).

- S1, no take in calm water (I-20261218-1): base TAKE; the take is removed for the rest of the day when the first
  hour was smooth.
- S2, take only in rough water (I-20261218-2): base NOTAKE; the take is added for the rest of the day when the first
  hour was rough.
- S3, the combo, rolling (I-20261218-4): the take follows the rolling hour all day (armed in rough water, disarmed in
  calm water, kept in between).

## Stated expectation (written before any number of this test exists)

In the chop-exit Test 1 (trader/research/desk_chop_exit_out.txt), NOTAKE beat TAKE in every period and beat every
switch variant; every switch failed. So beating NOTAKE is the hard part of this test. A variant that only beats TAKE
does not pass. Also known before the run: the day-lenses study (HANDOVER 17 Dec ~22:50 ET) found that roughness
hardly persists from one hour to the next, which lowers the expectation for any read that assumes it does.

## Engine, desk, data, costs, periods, bases (exactly the chop-exit prereg)

- Engine: research/run_desk_chop_exit.py, imported and NOT edited: batch 149's engine with its switch SW (Test 1's
  Form A / Form B mechanics). Desk: the ten desk lines plus JB-1 v7 (Card 2, Control, Mauricio v1, O1, Card 46C,
  Card 2 MP QQQ, O1 MP QQQ, Card 2 MP TQQQ, O1 MP TQQQ, Lag-1, JB-1). Data: run_batch144_lock.prepare(), trade days
  2016-04-01..2026-12-10. Sizing, keeper, exits, fills and the minute order: unchanged from that prereg.
- Windows: W1 (gates on: batch 149's desk exactly, the $750 desk daily limit, loser limits) and W2 (every block off),
  as run_desk_chop_exit.window_setup. Run and judged separately.
- Bases: TAKE = P100 (+$100 take per line, live window 1); NOTAKE = PNONE (no take; stop, keeper +$200 arm / lock
  +$100 / 0.5% trail, signal exits, flat).
- Costs: 1 cent a share a side judged; every run repeated at 2 cents a side, reported as information, not judged.
- Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10.
- Day types for reporting only (hindsight, never an input): the chop-exit prereg's CHOP / TREND / OTHER, as
  run_desk_chop_exit.build_reads computes them.

## The reads (QQQ 1-minute bars only, same for every line, TQQQ lines included)

- m1030_eff (S1, S2): research/day_cards.py's definition (research/day_conditions_prereg.md, field 12): with o = the
  day's first bar open and the bars stamped 09:30..10:29, eff = |close of the last of those bars - o| / sum of
  |1-minute close changes| (the first change from o); 0 if the sum is 0. Bars from run_batch88.load(), the source
  day_cards.py uses. Cuts frozen in trader-desk/analyst.py CUTS["m1030_eff"] = (0.0704, 0.1631), binned as
  analyst._bin does: ROUGH if eff <= 0.0704; SMOOTH if eff > 0.1631; MID otherwise. (The brief said SMOOTH ">=
  0.1631"; the code prints how many days have eff exactly 0.1631, expected none, so the two readings are the same.)
  Check (printed first; FAILED CHECK stops the run): the computed eff matches the m1030_eff column of
  trader/research/day_cards.csv within 1e-5 relative (the CSV keeps about 6 significant figures) on every trade
  day, and the ROUGH / MID / SMOOTH bin agrees on every trade day.
- Rolling ER (S3): research/sea_gauge_prereg.md's straightness exactly, computed with research/run_sea_gauge.py's
  gauge_day (imported, not edited): decision minutes t = 10:00..15:50; L = min(60, t - 09:30); closes on the minute
  grid; ER(t) = |close(t-1) - close(t-L)| / path over t-L..t-1 (1 if the path is 0). The gauge at t reads only bars
  stamped before t.
- S3 cuts, both from the same dev minutes as the sea gauge (every decision minute 10:00..15:50 of every dev full
  session: not an early close, at least 385 bars, a 15:54 bar), numpy linear percentiles of the dev ER values:
  e* = the 33.33rd percentile (the sea gauge's frozen E_STAR 0.072653; the calibration recomputes it and stops if it
  differs by more than 1e-6); e^ = the 66.67th percentile (np.percentile(ER, 200 / 3)). ER is in the bottom third
  (ROUGH) when ER <= e*, in the top third (CALM) when ER > e^, else in the middle third. Both cuts are printed by a
  calibration smoke mode that reads no $, and frozen as constants in the study code commit before any $ is computed.

## Variants (3 per window, 6 trials)

- S1 (Form A at 10:30): run as TAKE. If the day's m1030_eff is SMOOTH, the take is removed from the open of the 10:30
  bar for the rest of the day for every line, open or new: run_desk_chop_exit's SW = {"T": 630, "days": SMOOTH days,
  "on": True}, mode P100.
- S2 (Form B at 10:30): run as NOTAKE. If m1030_eff is ROUGH, the +$100 take (the line's own fill + side x 100 /
  shares) is added from the open of the 10:30 bar for the rest of the day for every line, open or new; an open line
  already past its take at 10:30 closes at the open of the 10:30 bar (the engine's take at the open): SW = {"T": 630,
  "days": ROUGH days, "on": False}, mode PNONE.
- S3 (rolling): a take state per minute of the day. Before 10:00 ARMED (as live TAKE). At each decision minute t from
  10:00 to 15:50: ER(t) <= e* gives ARMED; ER(t) > e^ gives DISARMED; otherwise the state of minute t-1 is kept. After
  15:50 the 15:50 state is kept to the flat. The engine is run_desk_chop_exit's engine rebuilt by its own builder,
  with SW set and the switch's TAKE_ON read replaced by the S3 state of the bar's minute, so at the open of every
  minute the existing SW mechanics apply: ARMED adds the +$100 take to every open line without one (Form B; a line
  already past its take closes at that open) and new lines open with the take; DISARMED removes the take from every
  open line (Form A) and new lines open without it. Mode P100 (the base before 10:00).
- Neutral checks (printed first; FAILED CHECK stops the run, nothing else is reported): per window, S1 with no fired
  day equals run_desk_chop_exit's TAKE base trade for trade; S2 with no fired day equals its NOTAKE base; S3 with every
  minute ARMED equals TAKE and with every minute DISARMED equals NOTAKE, trade for trade ($ within 1e-6). The TAKE and
  NOTAKE bases are also checked against batch 149's engine exactly as run_desk_chop_exit.main does (W1 TAKE = batch
  149 TP100 trade for trade and the TP100 row of trader/research/batch149_out.txt; W1 NOTAKE, W2 TAKE, W2 NOTAKE =
  batch 149's engine with the window's settings).

## Controls

- S1 and S2: the chop-exit random-flag control. 200 runs; in each, the switch fires on randomly chosen trade days,
  in each period on exactly as many days as the real read fired in that period (drawn without replacement), same T
  10:30, same form. A fresh numpy generator seeded 20261218 per trial. Each engine day starts fresh, so a control
  run is composed from the per-day results of the base and of the run with the switch fired on every day; the code
  checks the composition on the real flags (composed = engine run, day for day).
- S3: a 200-run path control. In each run every hold-period trade day gets the S3 state path computed from the
  rolling-ER path of another trade day drawn uniformly at random from the hold period (with replacement across days,
  never the day itself), with the same frozen cuts. A fresh generator seeded 20261218 per trial. The pass rule reads
  only the hold period, so only hold-period days are run in the control (each engine day starts fresh; the code checks
  that the engine run on the hold days alone with the real paths equals the full run's hold days, day for day).

## Pass rule (per trial; exactly the chop-exit Test 1 rule)

Daily difference = variant minus base, desk sum of the 11 lines, every trade day, 1 cent a side.
1. The mean daily difference against TAKE AND against NOTAKE is above zero in dev, in check AND in hold.
2. t >= 3 over the whole sample for BOTH differences (t = mean / (sd / sqrt(days))).
3. The variant's hold-period mean daily desk $ is above the 95th percentile of its 200 control runs' hold means.

## Reporting

Per trial: total $, trades, won %, $ per day, worst day, max drawdown, by period; the daily difference against each
base by period (mean, t, share of days positive) and by day type (CHOP / TREND / OTHER); the 2-cent totals beside
TAKE's and NOTAKE's at 2 cents; per line differences; the control mean, p95 and percentile. How often each read fires
(S1 SMOOTH days, S2 ROUGH days by period; S3 share of minutes ARMED by period and day type, and the number of state
changes per day). Outputs (outside git): trader/research/sea_take_out.txt; trader/research/sea_take/ (per-trial
daily difference CSVs "date,pnl", one against each base, verdicts.json). The ledger gets the series against the
trial's own base: S1 and S3 against TAKE, S2 against NOTAKE.

Study code: research/run_sea_take.py, written after this commit and committed (with the frozen e^) before its result
run; before that commit it may run only in smoke modes that print counts and the cut points, never $.

## Multiple testing

Six trials (S1, S2, S3 x W1, W2), ledger batch and family `sea-take`, variants W1-S1 .. W2-S3, origin human, window
DESK, registered in trader-desk/trial_ledger.py with this file's commit before any result run. W1 and W2 share
signals and most trades, and S3 overlaps S1 and S2, so the six are far from independent; a pass in one window only is
weak. The ledger's deflated Sharpe at its N is reported beside each verdict.

## AMENDMENT A1 (written after the calibration smoke, which reads no $, and before any result run)

The m1030_eff check above assumed trader/research/day_cards.csv keeps about 6 significant figures. It keeps 4
decimals (for example 0.2121 for 0.212083). The calibration smoke (counts only) found every value within that
rounding, and 3 trade days where the rounded CSV value lands on the other side of a cut than the full value (for
example 0.163135 is written 0.1631, and 0.070439 is written 0.0704). Changed, nothing else:
- The value check is |computed - CSV| <= 0.00005 (+1e-9) on every trade day; FAILED CHECK stops the run as before.
- The bins use the full-precision computed value (ROUGH if eff <= 0.0704, SMOOTH if eff > 0.1631; no day has eff
  exactly at a cut, so ">" and the brief's ">=" give the same days). Days whose rounded CSV value falls in another
  bin are listed as information, not a stop.
- Frozen from the same smoke (dev minutes only, no $): e* = 0.072653 (equal to the sea gauge's E_STAR within 1e-6),
  e^ = 0.161165.
