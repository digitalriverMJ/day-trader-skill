# Market reader: one-share trades that follow the state of the market (written before the first one, 28 Dec 2026)
Jose, 28 Dec 2026, passed on by the desk: "i need 4 to be faster in thinking about startegies that it can use depending on the market" / "i cant keep holding its hand". Runs by itself inside the live trader; line w4-reader-p1; under Jose's standing yes for one-share trades.
EVERY FIVE MINUTES, 10:30 to 15:25, from closed QQQ minutes only. Everything is measured against the last 20 days at the same minute: the day's range so far, and the size of a 30-minute and a 5-minute move.
| state | how it is told | trade when the state STARTS |
|---|---|---|
| SHOCK | the last 5 minutes moved 4 times the usual or more | none; no other state for 15 minutes |
| BREAKOUT UP / DOWN | first new day high / low after an hour without one | buy / sell |
| CLIMBING / FALLING | the last 30 minutes moved 1.5 times the usual or more, up / down | buy / sell |
| QUIET TOP / BOTTOM | range under 0.7 of the usual, price in the top / bottom fifth of it | sell / buy |
| QUIET MIDDLE | range under 0.7 of the usual, price in between | none |
| CHOPPY | range usual or more, the last 30 minutes less than half the usual move | none |
| NO CLEAR STATE | anything else | none |
The first line that fits counts. Stop a quarter of the usual day's range (0.3% at least), bank at the same distance, out after 45 minutes. One reader trade at a time, only the first ten starts of a day (six on 28 Dec; ten from the 29th, because Jose wants a window that trades).
HONESTY: breakouts, fades of a range and following a move were all tested here as cards and closed: none earned money on its own. Nothing here is a tested edge; numbers are round guesses, not fitted. These trades are there to learn state by state.
SCORE: every state apart, against always buying at the same minute; shown every evening; a state that has cost more than 5 times its risk after 20 trades or more is switched off; none gets bigger by itself.
LIMITS, unchanged: one share, $100 a trade, $300 a day, three open the same way (all lines counted), nothing new after 15:30, flat 15:54.
