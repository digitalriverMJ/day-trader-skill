# Batch 148 pre-registration: the trader's EMA cards on QQQ, same day (choosing a strategy for window 4)

Written Thu 17 Dec 2026, committed and pushed BEFORE any batch 148 code was written or run. Contains no results.
Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/, a card, a
scheduled task or a live runner.

## Why

The trader, Thu 17 Dec 2026: "now the indicators", then he handed the desk his EMA strategy document (local copy, outside
git: trader/research/ (the EMA cards document), version 1, 16 Dec 2026). Its rules are the hypotheses tested here and its
section 6 is his requested test spec. Question: does any of his EMA cards make money on QQQ, same day only, under the
desk's risk rules, well enough to be the strategy for trading window 4 (an empty paper account reserved for EMA
strategies)? Window 4 never runs the Trend Watcher or its gate (the trader, 16 Dec ~21:10 ET), so no line here uses the
desk's trend gate.

## Cards tested, and cards left out

Tested, in his ranked order: E1 (raw 9/20 crossover, the CONTROL), E7 (9/20 + session VWAP gate), E3 (8/21 rotation
zone), E5 (9/21/50 stack), E4 (20 EMA pullback + 30-minute opening range, run on QQQ, not MNQ), E8 (9 EMA x VWAP),
E2 (9/20 value zone). Plus, as his section 5 suggests, ONE separate variant E1-200: E1 with a 200 EMA (5-minute) gate.

Left out: E6 (5/8/13 ribbon: he ranks it 7th, "costs almost certainly eat it"), E9 (Holy Grail: daily bars, outside
the same-day rule), E10 (GMMA: "a regime read, not an entry", 12 lines a multiple-testing trap), E11 (34 EMA wave:
ranked 10th, no published evidence). He ranks them low or outside same-day; they can be a later batch if he asks.

Near repeats of earlier desk tests (run anyway, as the trader asked, and labelled REPEAT in the output):
- E8 is close to inventory row C6 (batch 71, S25-2: EMA9 crossing session VWAP on 3- and 5-minute QQQ bars, failed
  D3). Differences here: VWAP on typical price (the desk's), exit on the opposite cross, Major's $100 sizing.
- E4 and E2 (pullback to the 20 EMA and a close back on the trend side) overlap C35 (batch 120 EB1 / EB5: touch of the
  EMA20 and close back on the trend side, all failed), C4 (batch 65 S23-3: Low 2 at the 20 EMA, D3) and C40 (batches
  128 / 131 / 133: the first dip inside a steep rising 5-minute EMA20, a lead that failed max drawdown).
- E5 (pullback to the 21 inside a 9/21/50 stack) is a partial repeat of C40.
- E1, E1-200, E7 and E3: no earlier desk test of a 9/20 or 8/21 crossover on QQQ was found in the inventory.

## Data, days, split, costs (as batch 146)

- QQQ 1-minute SIP bars, regular session 09:30-15:59, cached research data (`run_batch88.load`, RESEARCH_DATA).
- Trade days: batch 146's list (`run_batch137.prepare` -> `run_batch107.build_days`): 2016-04-01..2026-12-10, full
  sessions only (no early closes, at least 385 bars, a 15:54 bar).
- In-sample (IS): 2016-04-01..2022-12-31. Out-of-sample (OOS): 2023-01-01..2026-12-10. Nothing is chosen in this batch
  (every rule is fixed below), so IS is information only; the pass rule uses OOS. Also printed, as the trader's spec asks
  (information): 2016-2020 / 2021-2026.
- Costs: 1, 2 and 3 cents a share a side, every line at all three, reported separately (his spec item 5). Commission
  $0 (Alpaca paper; he says commission separate). The pass rule uses 2 cents (batch 146's 2x level).
- Indicator history: built from EVERY session in the cached 1-minute data from 2016-01-04 on (early-close sessions
  included: they are real regular-hours bars), so every line is warm before the first trade day. Only trade days are
  traded.

## The EMA and the other inputs (his section 2, exactly; one implementation shared by every card)

- 5-minute bars from the 1-minute bars, point in time: bucket k = (minute - 09:30) // 5; open = first present bar's
  open, high / low = max / min, close = last present bar's close, volume = sum. A bucket that has no 1-minute bar is
  skipped (no forward fill). A bucket is CLOSED at its clock end (bucket start + 5 minutes); its values are used only
  from the open of the first 1-minute bar at or after that time. 15-minute and 60-minute bars the same way from 09:30
  (60-minute buckets 09:30, 10:30, ..., 15:30; the last one ends at 16:00 and is never read during trading).
- EMA(n) of closes: alpha = 2 / (n + 1); seed = simple mean of the first n closes of the whole series; then
  EMA[t] = alpha x close[t] + (1 - alpha) x EMA[t-1]. Continuous across days (no 09:30 reset), regular-hours bars only.
  Warm-up: a value is usable only from the series' 3n-th bar on (index >= 3n - 1). A signal that reads a line that is
  not warm does not fire.
- Slope: EMA rising at bar t if EMA[t] > EMA[t-3] (k = 3 bars on the card's timeframe); falling if EMA[t] < EMA[t-3].
- Higher timeframe (15-minute for E2, 60-minute for E3): the value of the last CLOSED higher-timeframe bar at the
  signal bar's close, never the forming one.
- Session VWAP: the desk's (`desk_index.vwap_line`): cumulative typical price (high + low + close) / 3 x volume over
  the day's 1-minute bars from 09:30; the VWAP of a 5-minute bar = the value at its last 1-minute bar. Resets each day.
- Opening range (E4): high and low of the 1-minute bars 09:30-09:59, known from the 10:00 bar on.
- Tick = $0.01 (QQQ shares). "1 tick above the trigger candle's high" = high + 0.01.

## Common trade rules (Major's rule as live, MAJOR_RULE.md)

- One position at a time per line. A same-side signal while in a trade is ignored (no stacking).
- Shares = floor(100 / |entry - stop|), entry = the order's level for a stop order, the fill price (the 1-minute open)
  for a market entry. A share count under 1 = no trade. BUYING-POWER CAP (Judgment): shares are also capped at
  floor(200,000 / entry), the paper buying power of a $100,000 account at 2x; a card's own stop a
  few cents away would otherwise ask for more shares than the account can buy. How often the cap binds is printed. No
  0.10% stop floor (unlike batches 146 / 147): the cards' own stops are the trader's exact rules.
- Stop prices are rounded to the cent away from the entry (a long's stop down, a short's up).
- Stop-order entries (his spec item 4): a buy stop at level T fills at the 1-minute bar's open if the open is at or
  above T, else at T if the bar's high reaches T (sell stop: mirror). Never filled if the level does not trade.
  Judgment: a stop order works during the next 5-minute bucket only (the 5 one-minute bars after the signal bar
  closes), unless the card says otherwise; it is cancelled when the line opens a trade, and replaced by a newer order.
- Market entries ("enter on that close", or no entry type given): filled at the open of the first 1-minute bar after
  the signal bar closes (the first price a trader can get after the close).
- Fill order, bar by bar, as batch 108's simulator (and batch 146): at a 1-minute bar's open: 15:54 flat (at the open
  of the 15:54 bar); the card's own signal exit read at the closes just completed (filled at this open); a stop (or
  take) the open has gapped through (filled at the open). Then entries at this open. Then inside the bar: the stop first
  (filled at the stop), then the take (filled at the take price). Judgment: on the minute a STOP ORDER fills, only the
  stop is checked inside that minute (pessimistic: the low may have come before the high); a market entry's minute is
  checked for the stop, then the take.
- $750 daily loss limit per line: no entry when the line's realised loss today + $100 > $750. Flat at the open of the
  15:54 bar (all cards say flat by 15:55; Major's rule flattens at 15:54). No overnight.
- Each card runs TWO ways, both fixed now: (a) OWN = the card's own exit as the trader wrote it (one exit rule chosen below
  where he lists alternatives) plus its stop and the 15:54 flat; Major's +$200 lock / 0.5% trail is NOT applied;
  (b) T100 = the same plus Major's +$100 take per line (take price = entry + side x 100 / shares, from the fill), as
  live since 16 Dec. A take of the card's own (E4's 2R) stays in both; with T100 the nearer of the two works.

## The cards (5-minute signals, evaluated on the bar's close only; long rules shown, short = mirror)

Times below are the SIGNAL bar's close time unless "fill" is said. "Judgment" marks every choice the card leaves open.

### E1 (the control): raw 9/20 crossover
- Signal at 5-minute bar k, close time 09:45..15:00: EMA9[k] > EMA20[k] and EMA9[k-1] <= EMA20[k-1], and close[k] >
  EMA20[k]. Buy stop at high[k] + 0.01 (works during the next 5-minute bucket).
- Stop (Judgment, his "pick one"): the TIGHT version, low[k] - 0.01.
- Exit (Judgment, his "pick one"): the opposite cross (EMA9 closes back below EMA20), filled at the next 1-minute open.
  The opposite cross is also a new short signal if its own conditions hold. Chosen so E1 and E7 differ ONLY by E7's
  VWAP gate (his section 5: "each filter needs its own test, one at a time ... against E1 as the baseline").

### E1-200: E1 + a 200 EMA (5-minute) gate (his section 5)
- E1, and a long only if close[k] > EMA200[k] (5-minute, warm), a short only if close[k] < EMA200[k].

### E7: 9/20 with session VWAP as the regime gate
- E1's signal, close time 09:45..15:30, and a long only if close[k] > VWAP[k] (short: below).
- Entry (Judgment, the card gives no order type): E1's buy stop at high[k] + 0.01, so the only differences from E1
  are the VWAP gate and the longer signal window.
- Stop: the signal bar's low - 0.01, or 1% below the entry level if that is nearer (his "hard stop at about 1%").
- Exit: the 9 crossing back below the 20 (as E1).

### E3: 8/21 rotation-zone pullback
- Zone bar: a 5-minute bar whose close is at or below EMA8 and at or above EMA21 (inside the rotation zone).
- Setup (read at the last bar BEFORE the run of zone bars, bar s): EMA8[s] > EMA21[s], both rising, and "separated"
  (Judgment): EMA8[s] - EMA21[s] > EMA8[s-3] - EMA21[s-3] (the lines were moving apart before the pullback).
- Entry (Judgment, the trendline break written as code): after 2 to 4 consecutive zone bars (bars s+1..k, run length
  2, 3 or 4 at bar k's close), a buy stop 1 cent above the highest high of those zone bars, working during the next
  5-minute bucket; refreshed at each zone bar while the run is 2..4 long. A run of 5 or more zone bars, or a close
  outside the zone, ends the setup (a touch of the 8 or the 21 alone is never an entry).
- Fill window (his "first 3 hours and last hour"): fills 09:30..12:29 and 15:00..15:53.
- Hourly filter (Judgment, his "running into an hourly rotation zone"): skip a long when the entry level is below the
  lower edge of the last closed 60-minute zone (min of the 60-minute EMA8 and EMA21) and that edge is less than 2R above
  the entry level (R = entry level - stop). Mirror for shorts.
- Stop: the lower of (the lowest low of the zone bars) and (EMA21 at bar k), minus 0.01.
- Exit (Judgment, his "pick one"): trail under each new swing low. A swing low = a 5-minute bar j that closed after the
  entry fill with low[j] < low[j-1] and low[j] < low[j+1], known when bar j+1 closes; the stop moves up to low[j] - 0.01
  if that is higher than the current stop (never down). The "8 and 21 flatten and converge" exit is not used.

### E5: 9/21/50 stacked trend continuation (1-minute trigger, as written)
- Setup on the last closed 5-minute bar: EMA9 > EMA21 > EMA50, all three rising, and that bar's close above EMA21 and
  EMA50 (Judgment: "price above all three" read as above the 21 and the 50, because a pullback to the 21 puts price
  under the 9). "Skip when the 50 is flat" is covered by the 50 rising.
- Arm: a 1-minute bar whose low is at or below the 5-minute EMA21 (last closed value) and whose close is at or above it
  ("pulls back to the 21 and holds it").
- Trigger (Judgment on "then a 1-minute candle closes back in trend direction"): the first LATER 1-minute bar, at most
  5 minutes after the arm bar, with close > open, close > the 5-minute EMA21, and volume above the mean volume of the 20
  previous 1-minute bars (his volume rule, on the trigger bar). A 1-minute close below the EMA21 in between cancels the
  arm. The setup must still hold at the trigger.
- Entry: market, the open of the next 1-minute bar ("enter there"). Fill windows: 10:00..11:29 and 14:00..15:29.
- Stop: the 5-minute EMA50, or the lowest 1-minute low from the arm bar to the trigger bar minus 0.01, whichever is
  nearer the entry ("whichever is closer"). No trade if the open is already at or below that stop.
- Exit (Judgment, his "or"): the first 5-minute close below EMA21 (the 9-below-21 cross is not used).

### E4: 20 EMA pullback with a 30-minute opening range (QQQ)
- Opening range (OR) = 09:30-09:59 high and low. One entry per day; fills 10:00..11:59.
- Side (Judgment, "which side of the opening range price is holding"): long only when close[k] > OR high.
- Signal at bar k, close time 10:05..11:55: min(low[k-1], low[k]) at or below EMA20 of that bar (a pullback to the 20),
  close[k] > EMA20[k] and close[k] > open[k] (the recovery candle). Entry: market, at the next 1-minute open ("enter on
  that close").
- Stop (Judgment, "beyond the pullback extreme"): the lowest low of bars k-2..k minus 0.01.
- Exit: 2R from the fill (take at entry + 2 x (entry - stop)), mechanically.
- Room filter: skip a long when the previous session's regular-hours high lies above the entry and below the 2R target
  (overnight high / low: not in the cached regular-hours data, so not applied; stated, not substituted).

### E8: 9 EMA crossing VWAP (5-minute)
- Timeframe (Judgment): 5-minute, his section 2 primary timeframe (the source's best was 15-minute on MNQ; one
  timeframe, no tuning). Signal at bar k with k-1 in the same session, close time 09:40..15:30: EMA9[k] > VWAP[k] and
  EMA9[k-1] <= VWAP[k-1].
- Entry (Judgment, none given): market at the next 1-minute open. Stop (Judgment, "fixed per-trade dollar risk" needs
  a stop price): the signal bar's low - 0.01 (as E7's); no trade if the open is already at or below it.
- Exit: the opposite cross, at the next 1-minute open, which also enters the other side (close and reverse) within the
  daily limit and the 15:30 cut-off.

### E2: 9/20 pullback continuation ("value zone")
- Setup at bar k (close time 09:45..15:30): EMA9 > EMA20, both rising, the last closed 15-minute bar's EMA9 > its EMA20.
- Pullback (Judgment): the run of consecutive bars ending at k-1 whose close is at or below EMA9 and at or above EMA20
  (closed inside the zone), at least 1 bar and at most 12; bar k closes above EMA9[k] ("closes back above the 9").
- Entry (Judgment, his "at that close or on a stop"): a buy stop at high[k] + 0.01 (his spec item 4 prefers stop
  orders), working during the next 5-minute bucket.
- Stop: the lowest low of the pullback run and bar k, minus 0.05 ("a few cents below the swing low").
- Filters: skip if close[k] < VWAP[k]; skip when "flat and tangled" (Judgment): the sign of EMA9 - EMA20 changed 2 or
  more times in the last 12 five-minute bars; skip a long when today's high so far or the previous session's high
  lies above the entry level and below the entry level + 2R ("a prior high within 2R").
- Exit (Judgment, his first option): the first 5-minute close below EMA9, at the next 1-minute open.

Lines judged (16): E1, E1-200, E7, E3, E5, E4, E8, E2, each OWN and T100. Every line also at 1, 2 and 3 cents.

## Causal check (printed before any result; any mismatch = FAILED CHECK, the run stops and reports only the check)

On 40 trade days drawn at random (seed 148): for every 1-minute bar of the day, the card events the simulation acts on
at that bar's open (orders with their side, level, stop and expiry; exit flags; trail levels; E5 triggers) are
recomputed by brute force from the raw 1-minute bars visible then (every earlier session, plus today's bars strictly
before that minute): 5-, 15- and 60-minute bars rebuilt with only buckets whose clock end has passed, EMAs carried from
a from-scratch recomputation over the earlier sessions only, VWAP and the opening range rebuilt from today's visible
bars. Every event must match exactly (prices to 1e-9). Also printed: the EMA definition check (SMA seed and recursion
on the first bars of the series vs a direct formula) and how many days each card armed / traded.

## Baselines and measures

- E1 (same exit mode, same cost) is the CONTROL every card is compared with (his spec item 6: "against the E1
  baseline"): the OOS difference in $ a day, the t of the day-by-day difference, and a moving block bootstrap of it
  (blocks of 20 days, 1,000 draws, seed 148, `run_batch108.boot_share`), information except P9 below.
- JB1-V7 (batch 146's pass-rule reference, JB-1 v7 as batch 145 runs it live: `run_batch145.run_job`, spec
  ((JB-1, +100),), gate "live"), same days, batch 145's engine unchanged, at 1 and 2 cents.
- Per line, FULL / IS / OOS / 2016-2020 / 2021-2026, at 1, 2, 3 cents (his spec item 6): trades, win rate, average win
  and average loss in R (R = the trade's net $ / its planned risk, shares x |fill - initial stop|), profit factor (net
  wins / net losses), expectancy a trade after costs ($ and R), max drawdown of the daily cumulative P&L, total $, $ a
  day (every trade day counts, no-trade days $0), t of the per-trade P&L, longs / shorts; per calendar year; exit mix;
  how often the buying-power cap bound. Every trade is logged (his spec item 7) to trader/research/batch148_trades.csv:
  date, time, card, symbol, direction, entry, stop, target, exit, R, reason.

## Pass rule (frozen; a line passes only if it clears BOTH parts)

Part A, the desk rule (batch 146's P1-P5, each at 2 cents, OOS, against JB1-V7 on the same days) plus the t gate the
desk asks for:
- P1: OOS mean $ a day higher than JB1-V7's OOS mean $ a day.
- P2: OOS total above $0.
- P3: OOS max drawdown no worse (not larger) than JB1-V7's OOS max drawdown.
- P4: positive in at least 3 of the 4 OOS calendar years (2023, 2024, 2025, 2026 to 10 Dec).
- P5: at least 100 OOS trades; fewer = "too few to judge", not a pass.
- P6: OOS t of the per-trade P&L >= 3.0 (batch 146's text has no t gate; this one is added for this batch, as the
  HANDOVER research gate G1 "t >= 3").
Part B, the trader's own bar (his sections 1 and 6 item 8: "t about 3.3 with the multiple-testing correction we already
use"):
- P7: OOS t of the per-trade P&L at 2 cents >= 3.3.
- P8: the desk's multiple-testing correction (Bonferroni style, as batches 131-139): the moving block bootstrap share of
  the OOS daily P&L at 2 cents being above $0 must be at least 1 - 0.05 / 16 = 0.996875 (16 lines judged here).
- P9: for every line but E1 itself, OOS mean $ a day at 2 cents higher than E1's (same exit mode): "if a filtered
  version cannot beat this on the same data, the filter added nothing."
Information, not gates: the same at 1 and 3 cents, IS and FULL, 2016-2020 / 2021-2026, and the programme's earlier
tries on the same history (several hundred lines; a pass here is evidence, not proof).

## Rules for the result

- Failures are kept and reported, each with its cause of death (his spec item 8, "the Onyx"). A pass is evidence
  only: nothing is approved; any use in window 4 is a new card (shadow first, per the trader's rule of 11 Dec), decided by
  the trader or the reviewer, and needs the reviewer's yes (16 Dec ~15:36 ET).
- Outputs (numbers) only in trader/research/batch148_out.txt, trader/research/batch148_summary.md and
  trader/research/batch148_trades.csv (outside git).
- One amendment is allowed, for bugs only, written below as a labelled AMENDMENT and committed before the re-run.

## AMENDMENTS

None.
