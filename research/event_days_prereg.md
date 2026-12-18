# Event days: pre-registration (scheduled news and announcements as a day-type read known before the open)

Written Fri 18 Dec 2026 in the DESK window and committed BEFORE any code for this test exists and before any event
date has been matched to a day label or a dollar. Contains no results. Family `event-days`, origin human: the
question is Jose's.

Research only, shadow: no orders, no broker or Alpaca trading calls, no change to any card file (research/cards/),
trader-desk/ (desk.py, trail_watch.py, news_desk.py and the rest), a live runner or a scheduled task. Windows 1, 2
and 3 stay FROZEN (Jose, 17 Dec ~18:45 ET): no result here changes them. A verdict is information for Jose and Major;
a PASS is only a candidate for a separate pre-registered shadow card that they decide (Major first), never an
approval.

## The question (Jose, Fri 18 Dec 2026)

Can news and scheduled announcements tell us how the day will behave? Every desk card earns on TREND days and loses
on CHOP days (hindsight labels, every period), and nothing read during the day has separated the two well enough to
act on (sea gauge, sea take, probability models, lenses; see `python3 trader-desk/analyst.py findings`). A calendar of
scheduled events is known BEFORE the open, so it cannot be late. This test asks whether those days differ.

## What is already known (stated before the run; figures are in the files named, outside git)

- The day-conditions study (research/day_conditions_prereg.md; trader/research/day_conditions_out.txt) printed the
  per-card mean daily $ on scheduled FOMC days and on the day after as INFORMATION only (never a trial there). Those
  lines were seen before this file was written. Most desk card means were lower on FOMC days. That is one of the
  four event types here and one input to the pooled flag, so E2 and E3 are not blind to it.
- CPI days were never tested (bls.gov is blocked from this container). Payroll days and mega-cap earnings reaction
  days were never tested as a day-type read on the QQQ desk.
- Pre-open reads (gap, VIX, previous day, week so far) moved P(CHOP) only a little in the day-cards study
  (trader/research/day_conditions_chop_odds.txt).

Expectation, stated before the run: FOMC days and mega-cap earnings reaction days may TREND more often than other
days (a scheduled shock gives the day a direction, and the seven names are a large share of QQQ). CPI and payroll
releases come at 08:30 ET, before the open, so much of the move may already be in the opening gap; no direction is
expected for them. An FOMC statement at 14:00 ET may whipsaw entries in the minutes around it (E3).

## Sources and date rules (fixed here)

Session calendar: the dates of trader/research/day_labels.csv (sessions 2016-01-04..2026-12-17). "Next session" =
the first date in that list after the given calendar date; "the session on or after D" = D if D is in the list, else
the next session. Early closes come from trader-desk/desk_index.py `is_early_close` (read only).

Event dates are fetched for 2016-04-01..2026-12-17 and saved outside git under trader/research/event_days/ with each
source URL, the fetch time and the raw page or JSON, so any date can be checked again.

1. FOMC decision days. Source: www.federalreserve.gov, monetarypolicy/fomccalendars.htm (2021 on) and
   monetarypolicy/fomchistoricalYYYY.htm (2016..2020), parsed as research/fomc_dates.py does (read only, its rules
   reused: the last day of each SCHEDULED meeting; unscheduled meetings, cancelled meetings, conference calls and
   notation votes are left out, because they are not known before the open; two listed days at most 2 calendar days
   apart count once, on the later day). The statement comes at 14:00 ET. Event day = the session on or after that day.
2. CPI release days. Source: ALFRED (alfred.stlouisfed.org/series/downloaddata?seid=CPIAUCSL), the list of vintage
   dates of CPIAUCSL. Each vintage date is one release (08:30 ET, before the open). Event day = the session on or after
   the vintage date. Every vintage date in range is used; a calendar month with more than one vintage date is printed
   and flagged, not dropped. bls.gov is blocked from this container; archive.org copies of the BLS schedule are the
   named fallback only if ALFRED cannot be read.
3. Employment Situation days. Source: ALFRED vintage dates of PAYEMS (alfred.stlouisfed.org/series/downloaddata?
   seid=PAYEMS), same rules as CPI (08:30 ET, the session on or after the vintage date, months with two dates flagged).
4. Mega-cap earnings reaction days. Source: data.sec.gov submissions JSON (CIK##########.json and its older "files"
   pages) for AAPL (CIK 320193), MSFT (789019), NVDA (1045810), AMZN (1018724), GOOGL (Alphabet, 1652044), META
   (1326801) and TSLA (1318605). A release = a filing of form "8-K" whose items include 2.02. Time = its
   acceptanceDateTime (EDGAR gives UTC; converted to New York time). Reaction day, with D the New York date and t the
   New York time:
   - D is a session and t is before 09:30: D (the same day).
   - D is a session and t is at or after that session's close (16:00, or 13:00 on an early close): the next session.
   - D is a session and 09:30 <= t < its close: D (the reaction starts in that session). Counted and listed
     separately; expected to be rare.
   - D is not a session: the session on or after D.
   One reaction day per filing; the type's flag is the union over the seven names. User-Agent: the SEC_USER_AGENT
   environment variable; if unset, a generic research string with no name or email. The value is never written to a
   file or printed. Requests are paced well under SEC's 10 a second.
5. ANY event (E2 only): the union of the four types' event days.

Sanity counts, printed before any test: events per type per year (about 8 FOMC, 12 CPI and 12 payroll days a year;
about 28 earnings filings a year, fewer reaction days where names share a day), per company per year for earnings,
and the number of days where types overlap.

## Day labels, periods

Labels are the frozen ones in trader/research/day_labels.csv (hindsight, never an input to a trade): CHOP if
CHOP = 1; TREND if T1 = 1 or -1; OTHER the rest (blank labels included). This is the sea gauge's mapping.

Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10. The hold period ends
2026-12-10 as in every recent desk study; event days after it are fetched and counted but not used.

## E1: day type, no dollars (4 trials: FOMC, CPI, NFP, EARN)

- Sample: every session of trader/research/day_labels.csv dated 2016-04-01..2026-12-10.
- For event type X, flag f = 1 on X's event days. Per period and on the full sample: counts, P(TREND | f = 1),
  P(TREND | f = 0), P(CHOP | f = 1), P(CHOP | f = 0) and the differences.
- Statistic S = P(TREND | f = 1) - P(TREND | f = 0) on the full sample (pooled).
- Permutation test: 10,000 shuffles; in each, the flag is permuted within each period separately (so each period
  keeps its event count); a fresh numpy generator seeded 20261218 for each trial. One-sided p = (1 + number of
  shuffles with S at or above the real S) / (1 + 10,000).
- PASS (both must hold): the TREND difference is above zero in dev, in check AND in hold; and p < 0.01.
- Reported, not gated: the CHOP difference per period and its two-sided permutation p from the same shuffles; the
  OTHER share; for EARN, the split by company and by release time (after the close, before the open, in session).
- Ledger series (NOT dollars): per session z = (f - fbar)(T - Tbar) / (fbar (1 - fbar)), with T = 1 on a TREND day
  and the bars the full-sample means; the mean of z equals S. The note says so.

## E2: dollars, trade only on event days or skip them (10 trials)

- Flag: ANY event (the four types pooled), on each base's trade days.
- Bases (reproduced first, see below): W1 TAKE, W1 NOTAKE, W2 TAKE, W2 NOTAKE (the desk engine of
  research/run_sea_gauge.py, the 11 lines Card 2, Control, Mauricio v1, O1, Card 46C, Card 2 MP QQQ, O1 MP QQQ,
  Card 2 MP TQQQ, O1 MP TQQQ, Lag-1, JB-1 v7; judged at 1 cent a share a side, 2 cents as information) and EMA OWN
  (the 8 EMA cards of batch 148, own exit only, judged at 2 cents a share a side, batch 148's cost).
- Variants: ONLY = the desk trades only on event days (daily $ = base on event days, 0 on other days); SKIP = the desk
  does not trade on event days (0 on event days, base on other days). Every trade day is independent in both engines
  (the $750 limits, loser limits and take state reset each day; prob_models_prereg.md relied on the same fact), so
  each variant is composed exactly from its base's daily $. Checked first (desk): the engine run on the non-event days
  alone and on the event days alone gives the base's trades on those days, trade for trade; FAILED CHECK stops the
  run. EMA: each card-day is simulated alone (batch 148's sim_day), so composition is exact by construction.
- Trials: {W1TAKE, W1NOTAKE, W2TAKE, W2NOTAKE, EMAOWN} x {ONLY, SKIP} = 10, ledger variants `E2-W1TAKE-ONLY` ..
  `E2-EMAOWN-SKIP`.
- Reported, not gated: mean daily desk $ on event days vs non-event days per base and period (Welch t), and the same
  split for each of the four types alone; totals at 2 cents beside 1 cent for the desk; the day type split.

## E3: FOMC 14:00 blackout (4 trials)

- On FOMC event days only, no NEW entries in the minutes 13:58..14:05 inclusive (8 minutes; minute m = the QQQ minute
  of the bar in which the entry fills, as the sea gauge's block reads it). Open trades, stops, takes, signal exits and
  the flat are unchanged; a refused signal is dropped like a daily-loss-limit refusal and the card may enter on a later
  signal. Implemented with research/run_sea_gauge.py's block switch (its rebuilt engine, imported, not edited), the
  flags being these minutes instead of the gauge.
- Bases: W1 TAKE, W1 NOTAKE, W2 TAKE, W2 NOTAKE (judged at 1 cent; 2 cents as information). Trials `E3-W1TAKE`,
  `E3-W1NOTAKE`, `E3-W2TAKE`, `E3-W2NOTAKE`.
- Neutral check: with no blocked minute the variant equals its base trade for trade.

## Reproduction (printed first; FAILED CHECK stops the run)

- W1 TAKE = batch 149 TP100 trade for trade and the TP100 row of trader/research/batch149_out.txt (20,742 trades;
  total, max DD and periods within $1), as research/run_sea_gauge.py reproduced it. W1 NOTAKE, W2 TAKE, W2 NOTAKE =
  batch 149's engine with the window's settings, trade for trade.
- EMA OWN at 2 cents: every card's trades equal trader/research/batch148_trades.csv trade by trade and in total $;
  the trade-day count is batch 148's 2,664.

## Pass bar (E2 and E3, per trial; the sea gauge's, all four must hold)

Daily difference = variant minus its base, desk sum (desk: 11 lines; EMA: 8 cards), every trade day, judged cost.
1. The mean daily difference is above zero in dev, in check AND in hold.
2. t >= 3 over the full sample (t = mean / (sd / sqrt(days))).
3. 20-day block bootstrap t >= 3: moving blocks of 20 sessions, 2,000 resamples, seed 20261218, t = mean difference /
   standard deviation of the resampled means.
4. The variant's hold-period mean daily desk $ is above the 95th percentile of its 200 control runs' hold means.

Controls (200 runs per trial, a fresh numpy generator seeded 20261218 for each trial):
- E2 random-day control: in each run, a random set of trade days with, in each period, exactly as many days as the
  real ANY flag has in that period (drawn uniformly without replacement from that period's trade days) takes the
  place of the event days; the variant (ONLY or SKIP) is composed with that set.
- E3 random-window control: in each run, every FOMC event day gets its own random 8-minute window, its first minute
  drawn uniformly from 10:00..15:43 (so the window lies inside 10:00..15:50, where the block switch acts), in place
  of 13:58..14:05. Days that are not FOMC days keep the base result.

Reported next to each verdict, not gates: the ledger's deflated Sharpe (DSR) at its N; max drawdown of variant vs
base; the control percentile over the full sample; entries refused (E3).

## Outputs and code

- Dates (outside git): trader/research/event_days/ (fomc.json, cpi.json, nfp.json, earnings.json with every filing
  and its reaction day, events.csv one row per session with the four flags, sources.json with URLs and fetch times,
  raw/ with the fetched pages).
- Results (outside git): trader/research/event_days_out.txt; trader/research/event_days/ per-trial CSVs ("date,pnl"
  for E2 and E3 against the base, "date,score" for E1) and verdicts.json.
- Study code: research/run_event_days.py, written after this commit and committed before its result run. Before that
  commit it may run only the fetch (dates and counts per year) and smoke modes that print counts, never a label rate
  by event, a check or hold figure or a dollar.
- Ledger: 18 trials (E1 x 4, E2 x 10, E3 x 4), batch and family `event-days`, origin human, window DESK, registered
  with this file's commit before the first result run; every result recorded, failures kept, nothing marked approved.

## Multiple testing

Eighteen trials in a programme of about 2,770 counted tests. The four E1 trials share days (types overlap), the ten
E2 trials share one flag and the bases share most trades, and the four E3 trials share signals, so the 18 are far
from independent; a pass on one base only is weak. The ledger's DSR is reported for each.
