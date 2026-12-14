# Trend gate (Jose's trend rule), live from Mon 14 Dec 2026 about 11:10 ET

RULE NUMBER ONE (Jose, 14 Dec 2026 ~11:20 ET, his first order since Fri 11 Dec): "If it's going down, you only make trades that are shorts. If the trend is going up, you make longs." It applies to every line on every account, paper or simulated, and no card, job or script may override it.

Jose, 14 Dec 2026: "always look at how the market is moving to decide either to sell, to short, or go long ...
you weren't going to do a long position with a trend going down, and you weren't going to do a short
position with a trend going up." (Agreed earlier as task 35; it was not built before Monday's open.)

## Version 2 (written Mon 14 Dec 2026 about 11:25 ET; live from 11:33 ET when Jose ordered trading to restart)
Jose, 14 Dec: "as soon as the day opens ... it hits a new market level, and from that point there, we start.
You have to learn to start viewing how the prices are going ... Is it a buyer's market? Is it a seller's market?"

Each line uses the trend filter that passed for it in Friday's batch 95 (research/run_batch95.py, the same
definitions), and Jose's open read covers the bell to 10:30. TQQQ lines read the trend on QQQ.
- OPEN read (new, NOT backtested): 10-minute bars from 09:30; the last two completed. Lower high and lower low =
  DOWN (a seller's market); higher high and higher low = UP (a buyer's market); else NEUTRAL. Applies to every
  line from 09:50 until 10:30.
- F1 (30-minute bars, last two completed, from 10:30): Card 2 (passed), v1, the MP lines, M retest and any other
  line (no filter passed for them; F1 is Jose's channel rule).
- F4 (yesterday's close to the 09:59 close, fixed from 10:00): the control and the JB lines (passed), Card 46
  (no filter passed; F4 so it is covered from 10:00).
- F2 (VWAP and the 5-minute EMA50 against 6 bars earlier): O1 and lag-1 (passed).
- DAY read (Jose, 14 Dec about 11:28 ET, new and NOT backtested), all day, every line: "it hits a new market level,
  and from that point there, we start." 10-minute bars. If the day's high came after the day's low and the last two
  completed 10-minute bars both have highs below it = DOWN, a seller's market, until a new day high. Mirror: the
  day's low came last and the last two 10-minute lows are above it = UP. Else NEUTRAL. When the day read has a
  direction, F4 (fixed all day from 09:59) is not used for that line.
  Fix 14 Dec 11:52 ET: the gate refused a JB short at 11:51 with QQQ at a new day low (639.19, under Friday's
  close) because the day read was NEUTRAL (the low was too new) and F4 still said UP from 09:59. Now new day lows
  in the last two completed 10-minute bars (after the day high) = DOWN; new day highs after the day low = UP.
- A long is refused when any check that applies says DOWN, a short when one says UP. NEUTRAL refuses nothing.
- `desk.py trend` prints the reads now (or `--at HH:MM --date YYYY-MM-DD`) and what each line may do.

### Replay of 14 Dec 2026 through version 2
- 09:34 all NEUTRAL: Card 46 long allowed.
- 09:52 OPEN UP: longs only.
- 10:00 OPEN DOWN, F4 UP: O1 long refused; the F4 lines (control, JB, Card 46) may do nothing.
- 10:31 OPEN UP (the 10:20 bounce made a higher high and higher low), F4 UP, F2 UP: the Card 2 and v1 longs
  would still have been allowed. Version 2 would NOT have stopped them.
- F4 said UP all day (09:59 was far above Friday's close), so the control, JB and Card 46 were long-only all day;
  today's JB shorts would have been refused.
- 11:00 on: F1 DOWN, shorts only for the F1 lines.

### Replay of 14 Dec 2026 with the DAY read added
- 09:34 all NEUTRAL: Card 46 long allowed. 10:00 O1 long refused (open read DOWN).
- From 10:10 the DAY read says DOWN (650.00 high at 09:4x, every 10-minute high since below it): longs refused on
  every line, so the 10:30 Card 2 and v1 longs are refused; the JB, control and Card 46 shorts are allowed.

## Version 1 (14 Dec 2026 11:10 to 11:33 ET, replaced)
## Rule
- Trend = the price against today's session VWAP for that symbol (QQQ for QQQ lines, TQQQ for TQQQ lines),
  from Alpaca IEX 1-minute bars since 09:30 New York.
- Check 2 (from 11:30 ET, after Jose's chart): the 20-minute middle band (average of the last 20 one-minute closes)
  against its value 10 minutes earlier. Falling = trend down, rising = trend up. Both checks must agree; if they
  disagree, no new entry either way. Before 30 one-minute bars exist (about 10:00) VWAP alone decides.
- Price below VWAP = trend down: NO new long entries.
- Price above VWAP = trend up: NO new short entries.
- Exits, stops, trails and the 15:54 flatten are never gated.

## Where it runs
`desk.py guard check` runs the gate for every OPENING order on QQQ or TQQQ, after the approval checks.
A gated order prints "DO NOT SEND. trend gate: ..." and exits with code 3, so nothing is sent.
Every paper route uses guard check: the scheduled Card 2 / control / v1 / O1 / MP / lag-1 / M retest jobs,
the JB scripts and Card 46. If the VWAP check cannot get data, the entry is blocked (fails closed).

## Open questions for tonight
- Card 46 places two stop orders at once at 09:30. At that moment price and VWAP are almost equal, so the
  gate should be read when a band is touched, not at placement. To be settled before Tuesday's open.
- Backtest each card with and without the gate (new card versions, pre-registered) and report to Jose and Major.
- TREND_GATE=off in the environment switches it off (only on Jose's or Major's word).

## Replay of 14 Dec 2026 through both checks
- Card 46 long 09:34 allowed; O1 long 10:00 blocked (below VWAP); Card 2 and v1 longs 10:30 blocked (middle band falling);
  JB shorts 09:59, 10:34, 10:39 allowed.

## Trend flip rule (Jose, Mon 14 Dec 2026 ~13:34, untested, NOT approved) - RETIRED 14 Dec ~14:30

RETIRED. Jose, 14 Dec 2026 ~14:30: "take [it] out totally from the trades, keep the info & lessons, but I think the other cards are stronger." The Watcher backtests (batches 99 to 102, pre-registered) all failed. From then on THE WATCHER reports only: no automatic flip closes and no watcher-turn entries (v-qqq-watcher-turn retired). The cards and the trend gate above decide every trade. The text below is kept as the record.

Jose: "When you notice that the market is going up ... the buyers are coming in, and if we have a short that is open, then the best decision would be to close the short and now concentrate on longs."

- Trigger: THE WATCHER (trend_watcher.py) prints "new UP trend CONFIRMED" (or "new DOWN trend CONFIRMED").
- Action, at once and automatically: `trail_watch.py flip --side 1` (or `--side -1`). It cancels the stop leg of every open line on the other side and closes those shares at market, one order per symbol, and marks each line closed with the reason "trend flip".
- Then the desk trades only the new side: the watcher-turn line (v-qqq-watcher-turn) enters with the watcher's stop and $100 risk, and the cards may enter on their own signals if the trend gate allows that side.
- Limits: at most 2 flips a day; no flip in the first 30 minutes; exits are never blocked.
- First use: 13:35 on 14 Dec, the Mauricio v1 short (15) was closed and the watcher-turn long (55) was opened.
- Witnesses (Jose, 14 Dec ~13:45: "make a decision based on volumes, on all the other indicators ... plus how many red and green candles"): on a CONFIRMED turn the Watcher counts 5 witnesses from the day low (up) or high (down): more candles that way, bigger candle bodies that way, more volume that way, the DAY read that way, price on that side of VWAP. The flip runs only with at least 3 of 5. On 14 Dec at 13:38 the UP turn had 4 of 5 (VWAP no).
