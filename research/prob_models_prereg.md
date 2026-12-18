# Probability models: pre-registration (HMM chop state; Bayes card health)

Written Fri 18 Dec 2026 in the DESK window and committed BEFORE any code for this test exists and before any result
is computed. Contains no results. Two families: `prob-hmm` (Part A) and `prob-bayes` (Part B), origin human: Jose
asked for probability models and, on Fri 18 Dec 2026, said "test the probability models"; the desk drafted the two
ideas I-20261218-P1 (HMM chop state) and I-20261218-P2 (Bayes card health) in trader/desk/learn/hypotheses.jsonl.

Research only, shadow: no orders, no broker or Alpaca calls, no change to any card file (research/cards/),
trader-desk/ (desk.py, trail_watch.py, analyst.py and the rest), research/run_desk_chop_exit.py,
research/run_ema_chop_exit.py, research/run_sea_gauge.py, research/day_lenses.py, a live runner or a scheduled task.
Windows 1, 2 and 3 stay FROZEN (Jose, 17 Dec ~18:45 ET): no result here changes them. A verdict is information for
Jose and Major; a PASS is only a candidate for a separate pre-registered shadow card that they decide (Major first),
never an approval.

## What is already known (stated before the run; figures are in the files named, outside git)

- Day lenses (research/day_lenses.py, commit 6f2ebb3; trader/research/lenses_dev_out.txt, dev only): no lens (ER,
  Choppiness, DFA Hurst, Haar wavelet and Fourier wave sizes, permutation entropy) predicts the next hour's
  straightness: every |rho| <= 0.05 per hour pair and pooled. The 10:30 ER against the rest of the day's ER gave rho
  +0.055; the 10:30 ER read CHOP days with AUC about 0.60 against all other days (with overlap: the label uses the
  first hour too). Finding F7 (dead end).
- Sea gauge (research/sea_gauge_prereg.md, prereg c53ba91, code bb76b9e): blocking new entries while the rolling
  60-minute path is rough FAILED 12 of 12 (W1 TAKE, W2 TAKE, EMA T100, EMA OWN). The gauge reads rough about as often on
  TREND days as on CHOP days. Finding F10 (dead end for entry blocking by a rough-path gauge).
- Sea take (research/sea_take_prereg.md, prereg ebe8f3b, A1 8200eff, code 62632a7): switching the +$100 take on the
  path read FAILED 6 of 6; each beat TAKE, none beat NOTAKE. Findings F11 to F14: no take switch beats having no take.
- Chop-exit tests (research/desk_chop_exit_prereg.md b33936c; research/ema_chop_exit_prereg.md ff32c8e): one-shot
  morning reads that switch the take failed (F9). Their T3 variant (a line's first stop ends its day) is the nearest
  earlier test to a card-health switch; it passed the batch rule only on EMA cards and still lost money (DSR 0.000).
- Day-cond search (research/day_conditions_prereg.md): pre-open reads move P(CHOP) only 19-27% around a 23% base (F2).
- Detector studies (batches 116, 130, 132, 140): chop detectors fire about as often on random-walk days as on real
  days. Every desk card earns on TREND days and loses on CHOP days (F1).
- trader-desk/drift_alarm.py watches each card's live R against its backtest (CUSUM). It reports only; it was never
  tested as a switch.

This test is new in two ways: Part A reads the chop state with a fitted hidden-state model instead of a hand-made
gauge, and must first show prediction skill BEFORE any dollar test; Part B switches each line on its OWN recent
results, not on the sea. Not re-tested here: the sea gauge's G1-G3 blocks and every take switch.

## Data, periods, day types (both parts)

- Bars: QQQ 1-minute SIP bars from run_batch88.load() (RESEARCH_DATA, cached, no downloads). A bar stamped m covers
  minute m (09:30 = 570).
- Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10.
- Day types for reporting only (hindsight, never an input), from trader/research/day_labels.csv exactly as
  research/run_sea_gauge.py reads them: CHOP if CHOP = 1; TREND if T1 = 1 or -1; OTHER the rest.

# PART A: 3-state Gaussian HMM (family `prob-hmm`)

## Inputs

- 5-minute grid closes per session: c(k) for k = 0, 1, ... = the close of the last 1-minute bar stamped at or before
  09:34 + 5k (before the first bar: the first bar's open). c(-1) = the first bar's open. Log return r(k) =
  ln(c(k) / c(k-1)); r(k) is known at minute 09:35 + 5k (it uses only bars stamped before that minute). A full
  session gives 78 returns, the first known at 09:35 and the last at 16:00. An early close gives the returns whose
  bars exist (k with 09:34 + 5k at or before the last bar's minute).
- Standardised return z(k) = r(k) / (M20(D) / open(D)), with M20(D) = the median of the regular-session high minus
  low over the 20 previous cached sessions (early closes included; the same M20 as run_sea_gauge.load_gauge) and
  open(D) = the session's first bar open.

## The model and the fit (DEV ONLY, then frozen)

- Model: 3 hidden states, Gaussian emission per state (mean mu_i, variance v_i), a 3x3 transition matrix A over
  consecutive 5-minute returns, an initial distribution pi. Each session is its own sequence.
- Implementation: written in numpy in research/run_prob_models.py (scaled forward-backward and Baum-Welch EM over
  many sequences). hmmlearn is NOT used (not installed; no pip install).
- Fit data: the z values of every DEV full session (2016-04-01..2021-12-31; full = not an early close, at least 385
  bars, a 15:54 bar, as run_sea_gauge.full_session), 78 returns each. Nothing else is read by the fit: no ER, no
  label, no $, no date after 2021-12-31.
- EM with 5 fixed seeds 20261218 + k, k = 0..4. Start for each seed, with s2 = the variance and m = the mean of all
  dev z: mu = m + sqrt(s2) x 3 draws N(0, 1); v = s2 x 3 draws U(0.5, 2.0); each row of A = 0.7 x identity row + 0.3 x
  a Dirichlet(1, 1, 1) draw; pi = (1/3, 1/3, 1/3); draws from numpy default_rng(seed) in that order. Iterate until the
  log-likelihood rises by less than 0.01 or 500 iterations; variance floor 0.001 x s2. pi is learnt as in standard
  Baum-Welch; it is only reported (the filter below uses the stationary distribution).
- Keep the seed with the highest final dev log-likelihood (ties: the lower seed). Freeze pi, A, mu, v, the stationary
  distribution of A and the labels in trader/research/prob_models/hmm_params.json BEFORE any check or hold number is
  computed. The file's sha256 is written as a constant into the study code, which is committed before the result
  run; the result run refuses to start if the file's sha256 differs.
- Labels, fixed on dev before any outcome is read: UP = the state with the highest mu, DOWN = the lowest mu, CHOP =
  the middle mu.

## The read

- Forward filter only. Each morning the state distribution is reset to the stationary distribution of A (the left
  eigenvector for eigenvalue 1, normalised). After each return z(k): alpha = (alpha_prev A) x N(z(k); mu, v),
  normalised (for k = 0: stationary x N(z(0))). P(CHOP)(t) at decision minute t = the CHOP component of alpha after
  the last return known at t (09:35 + 5k <= t); before 09:35 it is the stationary CHOP share.

## Stage 1: prediction, no dollars (2 trials)

Lens values and ER targets are read from trader/research/hour_lenses.csv and trader/research/day_lenses.csv
(research/day_lenses.py, read only; lens columns er, chop, hurst, wave_fast, wave_swell, four_fast, four_swell,
pent).

- A1, next hour. Decision minutes 10:30, 11:30, 12:30, 13:30, 14:30 (slots 1..5). Target = the ER (hour_lenses.csv
  `er`) of the hour window that starts at the decision minute (win_idx slot + 1). Lenses = the 8 lens values of the
  hour window just before it (win_idx slot). Pairs = (session, slot) with the target, all 8 lenses and P(CHOP)
  present; every predictor is scored on the same pairs. Measure: pooled Spearman per period: inside each period and
  slot, values become fractional ranks u = (rank - 0.5) / n (ties averaged); rho = the Pearson correlation of the
  pooled u of predictor and target (the lens study's "ranks within each hour, then pooled"). Expected sign:
  negative (a high chance of chop, a rougher next hour).
- A2, rest of the day and the day type. P(CHOP) at 10:30. (a) Spearman rho against rod_lens_er (day_lenses.csv, the
  ER of 10:30-15:59), per period, expected negative; lenses = the 8 m1030_lens_* values; sessions with rod_lens_er,
  all 8 m1030 lenses and P(CHOP) present. (b) AUC for the CHOP/TREND day label: the CHOP and TREND days of the period
  (OTHER left out); AUC = P(P(CHOP) on a CHOP day > on a TREND day), ties count half. Expected: above 0.5.
- The best lens, per period and per measure: the largest |rho| over the 8 lenses (any sign), and for AUC the largest
  max(AUC, 1 - AUC) over the 8 lenses (any orientation). This is stricter than a fixed lens orientation.
- Pass, A1: rho <= -0.10 in dev, in check AND in hold; and |rho| above the best lens |rho| in each period.
- Pass, A2: rho <= -0.10 in each period and |rho| above the best lens |rho| in each period; AND AUC >= 0.60 in each
  period and above the best lens AUC in each period.
- Lens reproduction (printed, information, not a stop): the pooled dev rho of the er and chop lenses and the 10:30 er
  against rod_lens_er are printed next to the lens study's figures (-0.005, -0.014 oriented, +0.055); a difference
  above 0.005 is reported as "did not reproduce" (the pair sets may differ slightly).
- Ledger series for a stage-1 trial (not $): per session, the mean over its slots of -12 x (u_P - 0.5) x (u_ER - 0.5)
  with the ranks above, so its mean is close to minus the pooled rho (positive = the expected direction). The ledger's
  DSR on it is reported but has no dollar meaning.

## Stage 2: dollars (2 trials, registered now, run ONLY if A1 or A2 passes)

- Engine: research/run_desk_chop_exit.py's engine (batch 149's, prereg b33936c), imported and not edited, rebuilt
  with one more switch exactly where research/run_sea_gauge.py put its gauge block (the last check before a position
  opens). Desk: the 11 lines (Card 2, Control, Mauricio v1, O1, Card 46C, Card 2 MP QQQ, O1 MP QQQ, Card 2 MP TQQQ,
  O1 MP TQQQ, Lag-1, JB-1 v7). W1 = gates on (batch 149's desk exactly); W2 = every block off; both as
  run_desk_chop_exit.window_setup.
- Bases: W1 NOTAKE and W2 NOTAKE (mode PNONE: stop, keeper +$200 arm / lock +$100 / 0.5% trail, signal exits, flat).
- Rule: a NEW entry at minute m with 10:30 <= m <= 15:53 and P(CHOP)(m) >= 0.70 is refused (dropped, like a
  daily-limit refusal; a Card 46C side is not marked blocked). Open trades are untouched.
- Trials: W1NOTAKE-HMM, W2NOTAKE-HMM.
- Control (the sea gauge's random-flag control): 200 runs; each session's 324 flags (10:30..15:53) are rotated
  circularly by an offset uniform on 1..323, drawn independently per session; a fresh numpy generator seeded 20261218
  per trial.
- Pass rule: the sea gauge's four conditions (below, "Pass bar"), judged at 1 cent a share a side.
- If neither A1 nor A2 passes, stage 2 is NOT RUN: the two trials stay registered with no result and the output says
  NOT RUN.
- Neutral check (if run; printed first, FAILED CHECK stops): with every flag off, each base equals
  run_desk_chop_exit's base trade for trade, and the bases equal batch 149's engine as in run_sea_gauge (W1 NOTAKE,
  W2 NOTAKE).

# PART B: Bayes card health (family `prob-bayes`)

## The rule

- For each line (desk) or card (EMA), on each trade day D: its trades before day D, in order (date, then entry
  time), x_1 .. x_n ($ per trade at that run's cost). Weight of trade i: w_i = 0.5 ^ ((n - i) / 60) (half-life 60
  trades; the newest has weight 1).
- Prior on the line's mean $ per trade: Normal, mean 0, precision 20 / sigma^2, with sigma = the standard deviation
  of the line's own DEV trades (2016-04-01..2021-12-31) in that base and cost. Likelihood: Normal with known sigma,
  each trade counted with its weight. Posterior: mean = sum(w x) / (20 + sum w), sd = sigma / sqrt(20 + sum w).
  P(mean > 0) = Phi(posterior mean / posterior sd).
- The line trades on day D only if P(mean > 0) >= 0.50, and always while it has fewer than 20 trades before D.
- Stated before the run: with a prior centred at 0 and the 0.50 bar, the rule is the same as "the weighted sum of the
  line's past trade $ is at or above 0"; the prior width and sigma change P but never the decision. They are kept as
  specified and P is reported.
- Shadow trades: the trades the line makes in the base run of the same window, base and cost (every line always on).
  The posterior always uses those trades, whether the line was on or off, so a line that is off keeps updating and can
  come back on. The on/off schedule is therefore fixed before the variant run. (On W1 a line's real trades on an ON
  day can differ from its base trades only through the shared $750 desk day limit; the posterior does not use them.)

## Trials (6) and engines

- Bases: W1 TAKE (P100), W1 NOTAKE (PNONE), W2 TAKE, W2 NOTAKE on the desk engine above (same 11 lines, same rebuilt
  engine; the switch refuses every NEW entry of a line on its OFF days at the same place as the Part A block); EMA OWN
  and EMA T100 on the batch 148 EMA cards (8 cards E1, E1-200, E7, E3, E5, E4, E8, E2; batch 148's sim_day via
  run_ema_chop_exit.job148; a card's OFF day has no trades; each card-day is independent in that engine, so the EMA
  variant is the sum of the cards' base daily $ on their ON days).
- Trials: W1TAKE-BAYES, W1NOTAKE-BAYES, W2TAKE-BAYES, W2NOTAKE-BAYES, EMAOWN-BAYES, EMAT100-BAYES.
- Costs: desk judged at 1 cent a share a side and repeated at 2 cents (information); EMA judged at 2 cents (batch
  148's) and repeated at 1 cent (information). At each cost the schedule is computed from that cost's base trades.
- Control: 200 runs per trial; in each, every line is switched off on randomly chosen trade days, in each period on
  exactly as many trade days as its real schedule switched it off in that period (drawn uniformly without
  replacement from that period's trade days); a fresh numpy generator seeded 20261218 per trial. Desk controls are
  full engine runs; EMA controls are composed from the per-card base daily $ (exact, as above).
- Neutral checks (printed first; FAILED CHECK stops the run): with no OFF day, each desk variant equals its base
  trade for trade; W1 TAKE equals batch 149's TP100 trade for trade and its row of trader/research/batch149_out.txt;
  W1 NOTAKE, W2 TAKE, W2 NOTAKE equal batch 149's engine with the window's settings (as run_sea_gauge checked); every
  EMA card's OWN and T100 trades at 2 cents equal trader/research/batch148_trades.csv trade by trade; trade-day count
  2,664.

# Pass bar (Part A stage 2 and Part B; the sea gauge's, all four must hold)

Daily difference = variant minus its base, desk sum (desk: 11 lines; EMA: 8 cards), every trade day, judged cost.
1. The mean daily difference is above zero in dev, in check AND in hold.
2. t >= 3 over the full sample (t = mean / (sd / sqrt(days))).
3. 20-day block bootstrap t >= 3: moving blocks of 20 sessions, 2,000 resamples, seed 20261218, t = mean difference /
   standard deviation of the resampled means.
4. The variant's hold-period mean daily desk $ is above the 95th percentile of its 200 control runs' hold means.

# Reporting

- Stage 1: rho per period for P(CHOP) and for every lens (A1 per slot too), the best lens per period, AUCs; the share
  of minutes with P(CHOP) >= 0.70 by period and day type; the fitted parameters and the 5 seeds' log-likelihoods.
- Dollar trials: total $, trades, $ per day, max DD, by period; the daily difference by period (mean, t), boot t,
  control mean, p95 and percentile; totals at 1 cent and 2 cents beside the base's; the ledger's DSR at its N; the day
  type split (CHOP / TREND / OTHER, reporting only); per line differences; for Part B the share of line-days switched
  off (by period and line) and the share of base trades that fell on OFF days.
- Outputs (outside git): trader/research/prob_models_out.txt; trader/research/prob_models/ (hmm_params.json, per-trial
  daily CSVs "date,pnl" or "date,score", verdicts.json).
- Study code: research/run_prob_models.py, written after this commit; the HMM fit (dev only) runs and is frozen, the
  code is committed with the frozen sha256, then the result run. Before that commit it runs only the dev fit and
  smoke modes that print counts, never a check or hold number and never $.

# Multiple testing

Ten trials (prob-hmm: A1, A2, W1NOTAKE-HMM, W2NOTAKE-HMM; prob-bayes: six), registered in trader-desk/trial_ledger.py
with this file's commit before any result run, origin human, window DESK. The stage-2 trials count in N even if they
are not run. W1 and W2 share signals and most trades, TAKE and NOTAKE share entries, and EMA OWN and T100 share
entries, so the trials are far from independent; a pass on one base only is weak. The ledger's DSR is reported for
each.
