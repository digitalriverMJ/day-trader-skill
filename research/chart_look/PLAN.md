# Looking tests: plan, written before any result was seen (28 Dec 2026)

Asked by Jose: test every rejected idea again by LOOKING at the chart, and compare with the blind result.

**Question.** On the same old moments, does a reader who sees the picture take better trades than the ones the reader skips?

**Families.** m (Jose's M and its mirror W), average-cross, average-touch, vwap-bounce, vwap-cross, bollinger-break, bollinger-fade,
opening-range-break, fake-break, level-bounce, level-break. Each on 1, 3 and 5 minute candles (Jose: "W's on 1 minute windows, 5 minute
windows, on longer plays throughout the day"). That is 33 tries, all counted. M first, on all three sizes, then the averages. The simple rule for each is in `look.py`.

**Moments.** QQQ one-minute bars, joined into 3 and 5 minute candles, April 2016 to December 2024. 2025 and later stay sealed. At most one signal per day and side, drawn
at random, 240 signals and 40 random moments a family, shuffled together.

**What the reader sees.** Four charts a sheet: 110 candles (or the day so far) up to the signal minute, bands, EMA 9 and 21, VWAP, volume, the stop. No date,
clock, price, result or anything after the signal. The reader first reads the teachings we hold for that family (and Jose's own words for
the M), then writes TAKE or SKIP with a reason for every chart. Answers are finished before anything is scored. One look per family.

**Trade.** In at the next minute's open, stop as drawn, out by 15:54. `bank` = out at one times the risk (the main number). `ride` = held to
the stop or 15:54 (shown beside it). Cost: 3 cents a round trip at a price of 675, scaled to the old prices.

**Judging.**
1. First look, "goes on": taken minus skipped is at least 1.5 standard errors above zero AND the taken trades earn money after costs.
2. A family that goes on gets one second look: 240 new signals from days not used before, new readers, same guide.
3. PASS: over both looks together, taken minus skipped is at least 3.2 errors above zero (33 tries), the taken trades earn money after
   costs, and the second look alone is above zero on both.
4. A pass is a lesson for window 4 and a candidate. It is not a live card; the sealed days and Jose's yes come after.

**Known weak spots.** The reader is an AI, not Jose. 240 signals can only show a clear difference, not a small one: "not shown" is not
"doesn't work". The simple rules choose which moments are drawn, so a pattern the rule misses is never seen.

## Amendment 1 (28 Dec 2026, 13:39 New York, before any answer file was scored)

Jose: "If you catch it at the end of the move ... because you're trying to confirm ... you're not going to make money. You need to make
calculated guesses." New family `m-early` on 1, 3 and 5 minutes: sold on the first candle against the climb when price is back near the
first peak (two thirds of the drop won back or more), stop just over the second peak itself. A W is the mirror. It stands beside `m`,
which waits for a clear turn and keeps its stop over the first peak. Tries: 36. The marks stay as they are (3.2 errors is stricter than
36 tries ask for). `ride` stays the second number, shown for both.
Split with window 4: the desk tests these twelve families; window 4 tests trend lines, channels, gaps, candles, volume, RSI, MACD and
trend-or-choppy. One shared count of tries.
