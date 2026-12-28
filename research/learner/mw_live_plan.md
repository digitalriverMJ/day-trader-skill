# M and W, one share, live (written before the first trade, 28 Dec 2026)
Jose, 28 Dec 2026, passed on by the desk: "ok so teaching it m" / "showing it livbe it make smoney"; under the standing yes for one-share trades. Line w4-mw-p1.
TRIGGER: the pattern watcher (patterns.py) calls an M COMPLETE on the 1-, 3- or 5-minute chart, 10:00 to 15:29: a close under the dip between two tops. Sell one share at the next minute. A W is the mirror: buy. When several charts complete in one minute, the biggest chart is the one that counts.
STOP one cent beyond the higher top (W: under the lower bottom). TARGET one height beyond the dip, never more than the stop distance. Else out at 15:54. One M or W trade at a time, only the first six completions of a day.
WHY THIS TRIGGER: in the count (1,041 days before July 2020, 12 combinations) none beat random trades; completed ones lost least, selling at the second top lost two to three times as much (tight stop, costs).
WHAT TO EXPECT: about half win, a small loss from costs. It teaches Jose and me what an M does live; it is not an edge.
SCORE: apart, each chart size apart, against a sell (or buy) of the same size at a random minute, and Jose's own M calls apart again. After 20 trades: plainly, does it earn after costs.
LIMITS, unchanged: one share, $100 a trade, $300 a day, three open the same way (all lines counted), nothing new after 15:30, flat 15:54.
SCORING: research/learner/mw_score.py after each close. The earlier minutes of the same day are hindsight for an M (it completes after a fall), so the random minute is also shown for the minutes after the signal only.

# Second line: Jose's second-peak sell (written 28 Dec 2026, before its first trade; line w4-peak-p1)
Jose, 28 Dec, passed on by the desk with a chart: "so clear easy trades simple" / "loom at all that profit on the way down".
TRIGGER, the shape as Jose draws it, 1-minute chart only, 10:00 to 15:29 (sell; a buy is the exact mirror):
- first peak: the highest price of the last hour, after a climb at least as high as the dip that follows is deep;
- a dip, at least four usual candles deep (usual = today's average of the last 60 one-minute candles);
- a second peak, at least 10 minutes after the first, lower than it, but back up at least two thirds of the dip;
- the turn: within five minutes of the second peak a minute closes two usual candles under it, and still over the dip. Sell the next minute.
The numbers were set on one picture (Jose's M of 12:19 today: 676.50 / 675.71 / 676.30), not on results.
STOP one cent above the first peak. TARGET one height below the dip, but banked at one times the risk at most, like every trade of this window (learner-v1.md section 6). Else out at 15:54.
ON PAPER beside each trade, what the full ride would have paid: A, one height below the dip; B, in while a minute closes on the right side of the 20-minute middle line. A change of the bank needs Jose's and Major's written yes.
(Corrected at 12:57, before any trade: a first version let this line go past one times its risk. That is not mine to change; it never ran live.)
One at a time, only the first six of a day. Nobody knows at the second peak whether it becomes an M, so every one is taken and counted, also those that never complete.
WHAT TO EXPECT: the count lost at the second peak, about as much as random trades did; it used the dip as target and costs that were too heavy. The count of Jose's version comes after the close.
SCORE: apart from the completion trade, same way. All limits as above.

# Third line: Jose's live calls (28 Dec 2026, line w4-jose-p1)
Jose: "and i also sais when it was happening". When Jose names a pattern live, window 4 looks at once and decides within a minute, by its own judgement, whether to take one share. Side, stop and target are written with jose_call.py before the order; the bank is 1R at most. If not taken: one line why, and the call is still logged with its 15, 30 and 60 minutes. Scored as its own line. All limits as above.

# Fourth line: my own read of the picture (28 Dec 2026, line w4-picture-p1)
Jose: "when they look at the chart ... reading the chart, watching how if it's going up, if it's going down". I draw the live one-minute chart (candles, middle line, bands, volume) and read the structure first, then the numbers. Only when the picture is clear do I write side, stop and target (jose_call.py --mine) and take one share; the bank is 1R at most, at most six a day. Every look is written down, also those not taken, with the price after 15, 30 and 60 minutes. Scored apart: taken against not taken, and against my number reads.

# On paper only: a second share when the pattern finishes (28 Dec 2026)
Jose: "If it keeps going down, then you bet heavy because it's going down." For each M or W that any of these lines trades: a second share at the close under the dip (over the middle for a W), stop one cent past the SECOND peak or low, target one height past the dip, else 15:54, 3 cents a share for the round trip. Never ordered; size stays one share. For Jose's and Major's decision.

# The eye gate (28 Dec 2026)
Jose: "every window must trade only with live windows. No window can trade blind." From the first restart after 13:20 on 28 Dec every new entry of this window waits for a look at the live chart (trader.py EYE GATE, gate.py): the set looks, the market reader, the M lines, puts-settle, and from their next trade the four $25 cards. Only a TAKE sends the order; a SKIP or a missed look is followed on paper to its normal exit. Exits never wait. Signals, sizes, stops, exits and limits are unchanged.
SCORES: trades before the gate and after it are never mixed. The ledger's "asks" list says which trades were gated; the lab results of the cards belong to the ungated version.

# The whole playbook (28 Dec 2026)
Jose: "I called Windows 4 AI trading. I didn't call it M trading, did I? ... This fucking window is supposed to be able to do different types of strategies." So line w4-picture-p1 trades any strategy that fits the picture: every look says first what the market does (trend, range, squeeze, break, fade), then goes through the playbook: pullbacks to the averages, flags and channels, VWAP cross and bounce, Bollinger break and fade, breaks and bounces at levels and drawn lines, false breaks, opening range, gaps, momentum, volume spikes, the giants first, news, time of day, M and W. Each plan has its name, entry, stop and exit written before it triggers; scored apart by name. Cap raised from six to twelve a day (my own cap). All limits unchanged.
