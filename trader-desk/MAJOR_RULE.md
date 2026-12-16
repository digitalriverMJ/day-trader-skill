# Major's risk rule (from Mon 14 Dec 2026, about 09:20 ET)

Source: Major, 14 Dec 2026 ~09:15 ET: "Every strategy we have in our system from number 1 to number 15 should
have a stop loss of $100. And we should be able to take a profit on a 2-to-1 basis. If you could put a trailing
stop of 0.5% in case it does shoots up based on volume." His answers the same minute: "At +$200, trail 0.5%",
"Risk $100, fewer shares", "Now, as each line comes due". Jose, 11 Dec: Major's lead overrules Jose's rules.

It replaces, for NEW entries of all 15 paper lines, every share count, stop distance in dollars, take-profit and
trailing rule (including Jose's $250 take-profit on Card 2 and the control from earlier the same morning).
Signals, entry times, check exits (a later check that wants flat or the other side), the guard, the $750 daily
limit and the 15:54 flatten stay as they were. Paper account PA3Z6NPEH only.

## The rule

1. The card finds its entry and its own stop price as before (table below).
2. Shares = floor(100 / |entry - stop|): a stop-out loses at most $100.
   `python3 trader-desk/trail_watch.py major --entry P --stop S --side 1|-1` prints qty, arm and lock prices.
3. Order: market (or the card's stop entry) with ONE stop-loss leg and NO take-profit leg:
   `{"symbol":..,"qty":..,"side":..,"type":"market","time_in_force":"day","order_class":"oto","stop_loss":{"stop_price":"S"}}`
4. Right after the fill: `python3 trader-desk/trail_watch.py add --mode major --card ID --symbol QQQ|TQQQ
   --side 1|-1 --qty N --entry FILL --stop S --stop-order STOP_LEG_ID --parent ORDER_ID` (add `--sim` and no ids
   for a simulated fill), then `python3 trader-desk/trail_watch.py ensure`.
5. The keeper (every 15 s): when the trade is +$200 (2:1), the stop jumps to lock +$100, then trails 0.5% behind
   the best price, only in the trade's favour. The stop leg sits at Alpaca the whole time.
5a. Take-profit PER LINE at +$100 from Wed 16 Dec 2026 ~11:42 ET (Jose, an executive decision for him and Major:
   "instead of 400, it's 100. Every time we are plus 100 in the trade, you bank it, regardless of anything").
   The $100 risk at the card's stop stays; a line that reaches +$100 is closed at market and banked, so the +$200
   lock no longer comes into play. Not backtested yet (batch 144). Before that: take-profit per line at +$400 again from Tue 15 Dec 2026 ~12:58 ET (Jose: "Back to 400", after batch 119: the live
   desk with JB-1 v6 made less at +$200 in every period). Between ~12:30 and ~12:58 it was +$200 (Jose: "It's better to bank 200 at a time and carry
   on the whole day banking, instead of waiting for one miracle bank of 400"; batch 108 P200, passed). Before that:
   +$400 per line (Jose, Mon 14 Dec 2026 ~21:00 ET: "We're 400. We're 400, please."; it was
   +$350 for a few hours the same evening). First set at +$350 (Jose, Mon 14 Dec 2026 evening: "We go with 350 per line", after batches 108,
   108b and 108c). When one line's own open profit reaches the take (+$400) the keeper cancels that line's stop leg and
   closes that line's shares at market; the other lines keep running. This replaces the same day's shared take
   (+$200 on all open lines in one symbol and direction together), which closed several lines at once while
   each was up only a little.
6. A check exit or the 15:54 flatten: cancel the stop leg, close at market, then
   `python3 trader-desk/trail_watch.py close --card ID --exit FILL --why signal|close`.
7. $750 daily limit: count $100 for each new entry.

## Each line's own stop (unchanged entry rules)

| # | Line (card id) | Stop price used for sizing |
|---|---|---|
| 1 | Card 2 (v-qqq-card2-tp250, signal of i2-noise-band-qqq) | entry -/+ 0.40% |
| 2 | Control (v-qqq-control-tp250) | entry -/+ 0.75% |
| 3 | Mauricio v1 (v-qqq-mauricio-v1) | entry -/+ 1% |
| 4 | O1 (v-qqq-o1) | the stop `index now` prints (past the band, max 0.3%); 4-loser rule stays |
| 5 | Card 46 | the other band; entry stop orders at the bands, each oto with its stop leg |
| 6 | Card 46C | same as Card 46, re-entries before 10:29 |
| 7 | Card 2 MP QQQ (v-qqq-card2-mp) | entry -/+ 2.70 (the old $200 / 74 distance) |
| 8 | O1 MP QQQ (v-qqq-o1-mp) | entry -/+ 2.70 |
| 9 | Card 2 MP TQQQ (v-tqqq-card2-mp) | entry -/+ 0.33 |
| 10 | O1 MP TQQQ (v-tqqq-o1-mp) | entry -/+ 0.33 |
| 11-13 | JB-1, JB-1x, JB-2 | the script's stop (middle band +/- 0.10, max 0.25%); the scripts do steps 2-4 themselves |
| 14 | M retest (v-qqq-m-retest) | the stop the watcher prints |
| 15 | Lag-1 (v-qqq-vc-lag1) | entry -/+ 0.5% (it had none); its market-on-close exit stays |

A share count under 1 means the stop is too far for $100: no entry, say so.

## 6. Per-card books (Jose, Wed 16 Dec 2026 ~13:58 ET)
Jose: "fix that the pot isn't shared ... One strategy cannot affect the other strategy because we're testing every
single one." No card is blocked by another card's open position any more. Before sending a NEW entry, run
`W mode --symbol <QQQ|TQQQ> --side 1|-1`:
- `oto`: send the usual oto order (market entry + stop leg) and `W add` as before.
- `book`: run the guard on the plain market ticket (no stop leg), then `W book --card <id> --symbol <sym> --side 1|-1
  --qty <qty> --stop <S>`. The keeper moves every open line on that symbol to a local stop (it cancels their Alpaca
  stop legs), sends the shares as market orders split at zero, and registers the card's own line (own shares, own
  stop, own +$100 bank). Signal exits of a book line: `W closeline --card <id>`.
The $100 risk, the $750 daily loss limit, the trend gate and the guard are unchanged. Local stops depend on the
keeper running: `W ensure` at every check.

## 7. Daily loss limit PER CARD (Jose, Wed 16 Dec 2026 ~14:30 ET)
Jose: "All cards can't share the same 750-day loss limit. Make it for each card so they're not shared ... Each card
has its own stop daily loss limit. Like that, we can test everyone." Before: one $750 limit shared by all paper
lines. Now each card may lose at most $750 a day of its OWN realised trades. Before a NEW entry run
`W cardloss --card <id> --risk <risk>`: "OK" = it fits; "BLOCKED by this card's daily loss limit" = no entry for that
card today. Other cards' losses do not count. The $100 risk per trade is unchanged.

## 8. Card flip (Jose, Wed 16 Dec 2026 ~14:50 ET)

Jose: "I want every strategy trading whenever a trade comes in, and I don't want one trade blocking another trade",
then "Build card flip".

- A card that is open and gets a signal on the OTHER side checks the new side first: its own daily loss limit
  (`W cardloss`) and the guard (`G yes` / `G check`, with the trend gates).
- If the new side passes, the card closes its OWN line at market (`W closeline --card <id> --why "card flip"`: its own
  Alpaca stop leg is cancelled, or its book line is closed; never another card's orders) and enters the new side as a
  NEW entry ($100 risk at the card's stop, `W mode` book or oto).
- If the new side is blocked, the old line stays with its stop.
- A signal on the SAME side while open is ignored: no stacking, so the risk stays $100 per card.
- No flip at or after 15:30 for JB-1; for the 30-minute cards, no new entry at or after 15:54 (flatten).
- Built in JB-1 (research/jb1_bb.py, v8) and in the scheduled checks for Card 2 (already flipped), Mauricio v1, O1,
  Card 2 MP and O1 MP. Untested when switched on: a backtest follows after the close.
