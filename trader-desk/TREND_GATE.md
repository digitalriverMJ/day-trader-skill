# Trend gate (Jose's trend rule), live from Mon 14 Dec 2026 about 11:10 ET

RULE NUMBER ONE (Jose, 14 Dec 2026 ~11:20 ET, his first order since Fri 11 Dec): "If it's going down, you only make trades that are shorts. If the trend is going up, you make longs." It applies to every line on every account, paper or simulated, and no card, job or script may override it.

Jose, 14 Dec 2026: "always look at how the market is moving to decide either to sell, to short, or go long ...
you weren't going to do a long position with a trend going down, and you weren't going to do a short
position with a trend going up." (Agreed earlier as task 35; it was not built before Monday's open.)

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
