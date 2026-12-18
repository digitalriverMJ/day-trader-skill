# Choppy-day cards: pre-registration (FADE-RN, ACD-FILTER-46C, WAVE, WAVE-ROUGH, CLIFF; family chop-cards)

Written Fri 18 Dec 2026 in the DESK window and committed BEFORE any code for these tests exists and before any
result is computed. Contains no results. Family `chop-cards`.

Research only, shadow: no orders, no broker or Alpaca trading calls, no change to any card file (research/cards/),
trader-desk/ (desk.py, trail_watch.py and the rest), a live runner or a scheduled task. Windows 1, 2 and 3 stay
FROZEN (Jose, 17 Dec ~18:45 ET): no result here changes them. A verdict is information for Jose and Major; a PASS is
only a candidate for a separate pre-registered shadow card that they decide (Major first), never an approval. All
trading must be automatic (Jose, 17 Dec ~21:55 ET: no hand trading), so every idea below is an exact rule.

## The ideas

- Jose (Thu 17 Dec 2026 ~22:00 ET), verbatim: "test fade & test on choppy days the long candels long medium short but
  bunch togther with few shorts util like a wave the buying power ends and the sellers go and almost a mirroe going
  down and days like this clifs form say on thw way down the chop a little but then the momentun folllows through".
  His picture of a choppy day is a rough sea: highs and lows inside a range, a fast zig-zag, no breakout into a clear
  trend. Tested as WAVE (an up-wave of shrinking candles that runs out of buyers, faded for a mirror move), WAVE-ROUGH
  (the same only while the path is rough) and CLIFF (a leg, a small pause, then the move follows through). Origin human.
- The research report reports/Early chop day detection QQQ.md (outside git), rules A7 (round-number first-touch fade)
  and A5 (ACD failed-A filter on the opening-range cards). Origin ai.

Known before the run (figures in files outside git): every desk card earns on TREND days and loses on CHOP days in the
10-year backtests (trader/research/day_conditions_out.txt); every fade family tested so far on QQQ failed (Bollinger,
VWAP bands, RSI(2), stochastic, 80% rule, opening-range and gap fades; about 74 chop-bounce variants below the 2-cent
round trip); one-shot morning day reads did not help the take (desk_chop_exit). Prior for each card here: weak.

## Data, days, costs, periods (all cards)

- QQQ 1-minute bars: the cached research data (run_batch88.load, RESEARCH_DATA = the desk scratchpad's nas folder;
  rows [ts, o, h, l, c, v, vwap]; regular session 09:30-15:59 New York; a bar stamped m covers minute m).
- Trade days: the 2,664 days of the batch 149 engine (run_batch144_lock.prepare(), 2016-04-01..2026-12-10). Daily $
  series are over all these days, 0 on a day with no trade.
- Prior sessions (for M20, ATR14 and the cut point): every cached QQQ session, early closes included.
- M20(D) = median of the regular-session high-minus-low over the 20 previous sessions (the chop-exit preregs' M20).
- ATR14(D) = simple mean of the true range over the 14 previous sessions; TR = max(high, previous close) - min(low,
  previous close), regular-session bars.
- Flat minute F = 15:54 (the open of the 15:54 bar); on an early close, the last bar's minute minus 5 (12:54). No entry
  at or after F.
- Costs, standalone cards: 1 cent a share slippage per side plus $0.0035 a share commission per side, judged. The same
  with 2 cents slippage is reported as information. Slippage is charged on every fill, limit fills included.
- Sizing, standalone cards: $100 risk at the card's stop (Major's rule): shares = floor(100 / |entry - stop|), capped
  at floor(200,000 / entry) (the paper account's buying power). No trade if shares < 1 or if the stop is not on the
  losing side of the actual fill.
- Fills: a market entry fills at the OPEN of the 1-minute bar after the bar whose close gave the signal (no same-bar
  fill). Stops and targets are checked on 1-minute highs and lows from the fill bar on; a stop fills at the stop price,
  or at the bar's open if the open is already beyond it; a target the same way. When a bar reaches both, the stop is
  assumed first. A resting limit entry (FADE-RN) fills at its limit only when a bar trades THROUGH it (a cent beyond);
  in that fill bar the stop is checked but the target is not. A time exit fills at the open of the first bar at or
  after the exit minute; the flat at the open of the F bar.
- Periods: dev 2016-04-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-10.

## Card 1: FADE-RN (report rule A7, round-number first-touch fade)

- Levels: every $5 multiple L. Placebo levels (control): L + $2.37, run with the identical rule.
- Armed from below at minute t if the 30 bars stamped t-30..t-1 all have high <= L x (1 - 0.0030); armed from above if
  they all have low >= L x (1 + 0.0030). An armed side stays armed until the level is touched.
- Order: from below a resting SELL limit at L - 0.01; from above a BUY limit at L + 0.01. Touch / fill: the first bar
  stamped 11:00..15:00 (and before F) whose high >= L (from below) or low <= L (from above) while armed. Entry = the
  limit price. A touch of L while not armed fills nothing.
- Each level trades at most once a day (its first armed touch); one trade at a time across levels (a touch while a
  trade is open fills nothing, and that level is spent for the day).
- Stop 0.12% beyond the level: short L x 1.0012, long L x 0.9988. Target 0.20% from the entry. Time exit 30 minutes
  (the open of the bar at fill minute + 30). Flat at F.

## Card 2: ACD-FILTER-46C (report rule A5) on the batch 149 desk, window 1 settings

- Engine: research/run_desk_chop_exit.py (prereg b33936c, code 7ac9f00) imported and not edited; its sim_dce with every
  switch neutral, W1 settings (G4BASE gate, $750 desk daily limit, loser limits), mode P100 (+$100 take per line).
  Base = W1 TAKE. Reproduction check first: the base must equal batch 149 TP100 trade for trade and the TP100 row of
  trader/research/batch149_out.txt (20,742 trades, $ +46,534; total, max DD and periods within $1), as
  trader/research/desk_chop_exit_out.txt reproduced. FAILED CHECK stops the run and nothing else is reported.
- ACD on day D (QQQ bars only): OR = the bars stamped 09:30..09:44, ORH / ORL = their highest high / lowest low.
  A_up = ORH + 0.25 x ATR14(D), A_dn = ORL - 0.25 x ATR14(D). From the 09:45 bar on, up side: A is touched by a bar
  with high >= A_up; once touched, A is MADE when 8 consecutive 1-minute closes are > A_up (the count restarts after a
  close <= A_up); a FAILED A is a 1-minute close <= ORH after the touch and before A was made. Once made or failed,
  the up side is settled for the day. Down side mirrored (low <= A_dn, closes < A_dn, failure close >= ORL).
- The filter: after a failed A on a side (the close of the failing bar stamped m_f), every Card 46C entry on that side
  (long for up, short for down) at a bar stamped after m_f is refused, for the rest of the day. It is applied inside
  the engine as an extra gate condition on Card 46C only (after the W1 gate passes), so a refused entry marks that side
  blocked for the day exactly as the engine does for any gate refusal; every other line and rule is unchanged (the $750
  desk limit can make other lines differ, which is why it runs in the engine).
- Judged series: Card 46C's daily $ in the variant minus Card 46C's daily $ in the base.

## Card 3: WAVE (Jose's wave exhaustion, mirror), N = 5 (main) and N = 2 (variant)

- Candles: N-minute candles aligned to 09:30 (candle k = bars stamped 09:30 + N x k .. + N - 1; open of the first
  bar, highest high, lowest low, close of the last bar; a bucket with no bars is no candle). A candle is known at its
  close; its signal fills at the open of the next 1-minute bar. Green: close > open; red: close < open; body =
  |close - open|.
- Up-leg ending at candle i-1: the candles i-L..i-1 for some L in 4..12 with at least 75% of them green, net move
  close(i-1) - open(i-L) >= 0.25 x M20(D), and body(i-1) < 0.5 x the largest body among them. When several L qualify,
  the largest L is the leg.
- Signal at the close of candle i: candle i is red and its close < low(i-1), and an up-leg ends at i-1. SHORT.
- Stop = the highest high of the leg candles and candle i, + 0.01. Target = entry - 0.5 x the leg's net move
  (1.0 x is run as information only, not judged). Time exit 60 minutes (open of the bar at fill minute + 60). Flat at F.
- Mirror for down-legs: at least 75% red, net move open(i-L) - close(i-1) >= 0.25 x M20, body shrink; candle i green
  with close > high(i-1): LONG; stop = lowest low of the leg and candle i - 0.01; target entry + 0.5 x the net move.
- Entries: fill minute 10:00..15:00 (and before F). One trade at a time; a signal while a trade is open is ignored.
- N = 5 is WAVE-5m, N = 2 is WAVE-2m; both are judged trials.

## Card 4: WAVE-ROUGH-5m (WAVE N = 5 only while the sea is rough)

- A WAVE-5m signal is taken only if ROUGH at its fill minute t, else it is ignored (one-trade-at-a-time state is that
  of WAVE-ROUGH's own trades).
- ROUGH(t): ER(t) <= e*. ER is the sea gauge's straightness (research/sea_gauge_prereg.md, read, not edited), defined
  here in full: close(m) = the close of the last bar stamped at or before m on day D (before the first bar: its open);
  L = min(60, t - 09:30) (30 at 10:00, 60 from 10:30; at 10:00 only 30 closed bars exist); ER(t) = |close(t-1) -
  close(t-L)| / sum of |close(m) - close(m-1)| for m = t-L+1..t-1; ER = 1 if that sum is 0.
- e* = the 33.33rd percentile (numpy linear) of ER over every minute 10:00..15:50 of every full dev session (not an
  early close, at least 385 bars, a 15:54 bar). Computed in a smoke step that reads no $, frozen as a constant in the
  study code commit before any scoring run.

## Card 5: CLIFF (Jose's pause then follow-through), N = 5 (main) and N = 2 (variant)

- Candles as in WAVE. Down-leg ending at candle b: candles b-L+1..b for some L in 3..12 with size = open(b-L+1) -
  close(b) >= 0.35 x M20(D); when several L qualify, the one with the largest size (ties: the smaller L). Leg low = the
  lowest low of its candles.
- Pause: the candles after b, one by one as they close. With P = the pause candles so far: it holds while max high(P) -
  min low(P) < 0.35 x size AND max high(P) - leg low <= 0.5 x size; when it stops holding the setup is dead. With 2 to 6
  pause candles it is ARMED: pause low = min low(P), pause high = max high(P).
- Trigger: while armed, the first 1-minute bar inside the next candle whose close < pause low. SHORT at the open of
  the following 1-minute bar. If that candle closes with no trigger it joins the pause (if the pause then still holds
  and has at most 6 candles), else the setup is dead. A trigger consumes the setup.
- Stop = pause high + 0.01. Target = entry - 1.0 x size. Time exit 60 minutes. Flat at F. Entries: fill minute
  10:00..15:00 (and before F). One trade at a time across both directions (a trigger while a trade is open is
  ignored and consumes the setup). The leg may begin before 10:00.
- Setups: at most one active setup per direction. At each candle close the active setup is updated first; if there is
  then no active setup in that direction, a leg ending at this candle starts one.
- Mirror for up-legs (size = close(b) - open(b-L+1), leg high, pause retrace min low(P) >= leg high - 0.5 x size,
  trigger a 1-minute close > pause high, LONG, stop pause low - 0.01, target entry + size).
- N = 5 is CLIFF-5m, N = 2 is CLIFF-2m; both are judged trials.

## Random-entry control (standalone cards)

200 runs, generator seeded 20261218 (one fresh generator per card). Each real trade is replaced by one control trade on
the same day with the same side, the same shares, the same stop and target distances from its entry and the same time
exit, entered at the open of a random bar whose minute is drawn uniformly from [the real fill minute, 15:00] (at or
after the signal time, never before it: incidents of 8 Dec 2026, look-ahead in controls drawn before the signal).
Control trades are scored independently (no one-at-a-time rule), with the same fills and costs. For each run the hold
mean daily $ is computed; the 95th percentile of the 200 hold means is the bar.

## Pass rules (fixed here; nothing else is judged)

- Standalone card (FADE-RN, WAVE-5m, WAVE-2m, WAVE-ROUGH-5m, CLIFF-5m, CLIFF-2m), on its daily $ at 1 cent:
  (1) mean > 0 in dev, check AND hold; (2) t = mean / (sd / sqrt(days)) >= 3 over the full sample; (3) 20-day moving
  block bootstrap t >= 3 (2,000 resamples, seed 20261218; t = mean / sd of the resampled means); (4) hold mean > the
  95th percentile of its random-entry control. FADE-RN also (5): its mean daily $ is above the placebo-level
  version's in dev, check AND hold.
- ACD-FILTER-46C, on the 46C daily difference: (1) mean > 0 in dev, check AND hold; (2) t >= 3 full sample; (3)
  bootstrap t >= 3 as above; (4) the W1 desk total (all lines) in the variant is not below the base in any period.
- The DSR from trader-desk/trial_ledger.py at the ledger's N is reported beside each verdict, as information, not a
  gate.

## Information only (reported, never judged)

- Every card: trades, won %, total $, $ per day per period, max drawdown, exits; 2-cent figures; $ per day on CHOP /
  TREND / OTHER days (eod_label of trader/research/day_cards.csv, MIXED = OTHER; hindsight labels, description only);
  the Pearson correlation of the card's daily $ with the W1 TAKE desk daily total (all days, and CHOP days); the
  combined W1 TAKE + card daily series by period with its max drawdown (on the cumulative daily series) beside W1 TAKE
  alone. For ACD-FILTER the 46C difference by day type and the desk total by period.
- WAVE with a 1.0 x target (N = 5 and 2); the FADE-RN placebo run; how often ROUGH fires.

## Trials (7), registered before any result run

FADE-RN (origin ai), ACD-FILTER-46C (ai), WAVE-5m (human), WAVE-2m (human), WAVE-ROUGH-5m (human), CLIFF-5m
(human), CLIFF-2m (human): batch and family chop-cards, window DESK, prereg commit = this file's commit.

## Order of work and outputs

1. This file committed and pushed before any scoring code. 2. The 7 trials registered. 3. research/run_chop_cards.py
committed and pushed before the result run; before that commit it may only run in a smoke mode that prints counts
(and e*), never $. 4. One result run. 5. Every trial's result written to the ledger with its daily series (never
overwritten). 6. Outputs indexed with trader-desk/research_index.py. Outputs (outside git):
trader/research/chop_cards_out.txt and trader/research/chop_cards/ (per-trial daily CSVs, per-trade CSVs,
verdicts.json). No performance numbers in git.

AMENDMENTS: none.
