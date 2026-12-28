# EMA CARDS v1 pre-registration (live PAPER runner, window 6, paper account PA38KEE0K)

Written Wed 16 Dec 2026 evening (New York), for the session of Thu 17 Dec 2026 from 09:30 ET. Committed and pushed
BEFORE any runner code exists and before any replay. Rules only, no results. The full card is
`research/cards/ema-cards-v1.json` (status "forward paper test on Jose's word; not approved", evidence "None yet").

## Why

The trader (Jose), Wed 16 Dec 2026 evening, about the eight batch 148 lines: "let's not waste a window. Let's test these
ones on paper trades tomorrow." Then: "use window 6 for the EMA cards" (decision relayed by the desk window: the EMA
cards trade in window 6, account PA38KEE0K). This is a FORWARD PAPER TEST, not an approval of any card: batch 148
(research/batch148_prereg.md) is the backtest of the same rules and its result does not change this test. Paper only.

## The eight lines (one paper account, each line independent)

Exactly as `research/batch148_prereg.md` defines them, version (b), "T100": the card's own entry, stop and exit PLUS
Major's +$100 take per line (Major's rule is the desk's live trade rule, MAJOR_RULE.md 5a):

| key | line | entry | stop | own exit |
|---|---|---|---|---|
| e1 | E1 (control): raw 9/20 crossover, 5-min | buy stop high + 0.01 (next 5-min bucket) | signal bar low - 0.01 | opposite cross |
| e1g | E1-200: E1 + 5-min 200 EMA gate | as E1, long only above EMA200, short only below | as E1 | as E1 |
| e7 | E7: 9/20 + session VWAP gate | as E1, signal to 15:30 | bar low - 0.01 or 1% if nearer | 9 back under 20 |
| e3 | E3: 8/21 rotation zone | buy stop above the zone run's high | lower of zone low and EMA21, - 0.01; swing-low trail | the trail |
| e5 | E5: 9/21/50 stack, 1-min trigger | market, next 1-min open | nearer of EMA50 and the pullback low - 0.01 | 5-min close under EMA21 |
| e4 | E4: 20 EMA + 30-min opening range | market, next 1-min open | low of bars k-2..k - 0.01 | 2R take |
| e8 | E8: 9 EMA crossing VWAP | market, next 1-min open | signal bar low - 0.01 | opposite cross (and reverse) |
| e2 | E2: 9/20 value zone | buy stop high + 0.01 | pullback low - 0.05 | 5-min close under EMA9 |

Short = mirror. Every time window, filter, warm-up, gate and fill rule is batch 148's (its prereg sections "The EMA and
the other inputs", "Common trade rules" and "The cards"). No rule is changed here.

## Signal engine (imported, not re-written)

The runner imports the signal and simulation logic of `research/run_batch148.py` (the batch 148 runner) so that live
signals are the backtest's signals. If that file is not on the branch when the runner is written, the runner implements
the rules from `research/batch148_prereg.md` and says so in its header and in the report.

Point in time: every minute (from 09:31) the runner rebuilds each card's day from the indicator history (earlier
sessions) plus today's CLOSED 1-minute bars and the forming minute (open = high = low = close = the latest trade, the
price a market order gets now), and mirrors it. A 5-, 15- or 60-minute bar is used only after its clock end (batch 148).
History: at least 60 earlier regular sessions of SIP 1-minute bars (EMAs continuous across days, as batch 148; with 60
sessions the difference from batch 148's 2016-on EMAs is below a cent by many orders of magnitude, checked in the tests).

Data: today's bars from the Alpaca IEX feed (live, as every desk runner); history from SIP for past days only (recent SIP
returns HTTP 403 on this plan). Replays of past days read cached SIP bars. A missing IEX minute is filled flat at the last
close (as original_cards_live.py). Expect a few cents, and sometimes a signal, of difference between IEX live and SIP.

## Live mapping of batch 148's fills

- Market entries (E4, E5, E8) and every card's own signal exit: batch 148 fills them at the open of the next 1-minute
  bar; live = a market order at the first minute pass after the signal bar closed (about 2-20 s after the minute).
- Stop-order entries (E1, E1-200, E7, E3, E2): the order is HELD BY THE RUNNER, not rested at Alpaca (resting
  opposite-side orders on one account block other cards' orders). While the order works (batch 148: the next 5-minute
  bucket), the runner watches the latest IEX trade every 3 s; a touch (price at or beyond the level) = a market order at
  once. A minute that opens beyond the level is entered at the minute pass (batch 148: filled at that open).
- Shares are sized on the price batch 148 sizes on: the order level for a stop-order entry, the latest trade for a
  market entry (see Size).
- Each card's stop: an OTO stop leg at Alpaca while every open card is on the same side; when cards hold opposite
  sides, the legs move to the runner's local keeper (3 s, latest trade) and plain market orders are split at zero.
  E3's swing-low trail moves the leg (PATCH) or the local stop. The stop price is the card's own price (not moved to
  the fill): slippage on the entry can make the real loss at the stop a little more than planned; it is printed.
- Take +$100 per line: take price = fill + side x 100 / shares, from the real fill, watched by the local keeper on
  the latest trade (market order for that card's own shares). E4's own 2R take stays; the nearer of the two works.
- The mirror: a point-in-time book exit of a trade the card holds that the live stop or take did not catch (a signal
  exit, or a stop / take on a closed bar) = a market exit now. A book entry seen up to 2 minutes late (a restart) is
  taken at market now unless the price is already at or past its stop; later ones are skipped and printed.

## Size and pots

- shares = floor(100 / |entry - stop|) (Major's $100 risk), capped by the card's own pot: P = buying_power / 8, read
  ONCE from a live GET /v2/account before 09:30 and logged as a POT line; cap = floor(P / entry price); shares =
  min(risk shares, cap); 0 = no trade (logged). Never more than the pot. Pots are fixed for the day, not pooled, not
  grown or shrunk by P&L. A same-day restart reuses the pot saved in the ledger; a first read after 09:30 is marked LATE.
  Buying power unreadable or 0 = P 0 = no card trades that day.
- Replays and tests take B from `--buying-power` (default 200000, a $100,000 paper account at 2x). Batch 148 caps shares
  at floor(200,000 / entry) instead of a pot: so the replay-vs-batch-148 match test runs with B = 1,600,000 (P = 200,000,
  the same cap) and must match trade for trade; at B = 200,000 the pot cap binds more often, shares are fewer and the
  +$100 take sits further away, so exits may differ (reported, expected).

## Each card on its own

One position per card at a time; a same-side signal while open is ignored (no stacking inside a card). Each card its own
stop, its own ledger line, its own $750 day limit (batch 148: no entry when its realised loss today + $100 > $750; exits
never blocked). Same-side cards stack on one Alpaca QQQ position (one stop leg per card); a card's exit cancels only its
own leg and sends only its own shares (own-close only). Once a minute the account's QQQ position is compared with the sum
of the open card lines; a difference prints a NOTE.

Flat: every open card closed at market at the 15:54 bar open (15:54:00 ET), and any open QQQ order and residual QQQ
position on the account closed then. No overnight. An early-close day (e.g. Thu 24 Dec): no trading (batch 148 never
tested early closes); the runner says so and stops.

Off: the Trend Watcher, its trend gate, Rule One, desk.py guard, trail_watch.py (and its +$200 lock / 0.5% trail),
card flip beyond the cards' own rules, chop block, daily goal. Jose, 16 Dec ~21:10 ET: the Trend Watcher lives only in
its own window.

## Account guard (every order action)

- Only https://paper-api.alpaca.markets/v2 for orders (any other URL or a non-paper APCA_API_BASE_URL is refused).
- Before every new order, cancel and stop change, and at start: GET /v2/account; nothing is sent unless account_number
  == the env var EMA_ACCOUNT_NUMBER == the intended account PA38KEE0K (window 6).
- ALWAYS refused, whatever EMA_ACCOUNT_NUMBER says: PA3Z6NPEH (main desk), PA3I64VLC (Original Cards), PA3U28DVH
  (Account 2), PA31UCWGG (window 4), PA3WILC1Z (window 5), and any account number not starting "PA" (not a paper
  account). PA31UCWGG and PA3WILC1Z can be allowed later only by a new pre-registered version on Jose's word.
- Keys: placeholder headers (APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder); the environment's proxy
  injects the real keys. Keys are never printed, stored or asked for.
- Dry run is the default; `run --live` sends real paper orders. One runner at a time (lock file).

## Commands (research/ema_cards_live.py)

check | run [--live] | run --replay DATE | verify DATE ... | causal DATE ... | status. Files in trader/desk/ema_acct/
(outside git): ledger.json, fills.jsonl, run.log, runner.lock, cache/, replay/, tests/.

## Tests before the first live run (outputs trader/desk/ema_acct/tests/, outside git)

1. Replay 5 recent days inside batch 148's range (Fri 4, Mon 7, Tue 8, Wed 9, Thu 10 Dec 2026), the same cached SIP
   bars, B = 1,600,000: every card's trades (entry time, side, entry, stop, exit time, exit, reason) equal batch 148's
   T100 trades on those days. Also at B = 200,000 (differences from the pot cap reported). 11, 14, 15, 16 Dec replayed
   for information (outside batch 148's range).
2. Causal: the point-in-time book at every minute equals the full-day book on the replay days; the EMA values from a
   60-session history equal those from the full history (to 1e-6).
3. Notional: on the busiest day found (most cards open at once), the sum over the open cards of shares x entry price
   stays at or under B at every moment.
4. `check` prints REFUSED in the session that builds it (its proxy holds another account's keys). `run --live` is never
   started there. No order or trading call is made there.

A mismatch is reported with its cause and fixed in code before the first live run, or written down as not fixed.

## Judged

No pass rule: a forward paper test on Jose's word, information for Jose and Major, reported per card in real paper
dollars. A day or a week is a tiny sample. E1-200 shares E1's signals; E7 and E2 share E1's 9/20 lines: the eight lines
are not independent evidence.

## v2 (pre-registered Thu 17 Dec 2026 before the open, before any v2 code)

One change from v1: each of the eight lines uses the card's OWN exit only, as batch 148's "-OWN" lines (version (a) in
research/batch148_prereg.md). The +$100 take per line is removed. A card with its own price target (E4's 2R) keeps it,
measured from the real fill (target = fill + side x R multiple x |fill - stop|). Everything else is as v1: account,
refusals, pot = buying power / 8 read before 09:30, shares = min(floor(100 / |entry - stop|), floor(P / entry)), own
stop, own ledger line, $750 day limit per card, flat at 15:54, no overnight, IEX intraday, batch 148 signal code.

Reason, in the trader's own words after seeing batch 148: "run them on paper with own exit". v2 is the live default;
v1 stays selectable with --v1 for replays only. Card file: research/cards/ema-cards-v2.json. Status: forward paper
test on the trader's word; not approved.

## v3 (pre-registered Thu 17 Dec 2026 about 09:37 ET, before any v3 code)

One change from v2: the account. Jose's Alpaca account list labels PA3WILC1Z as "6" and PA38KEE0K as "5", and Jose
said (17 Dec, 09:36 ET): "PA38KEE0K is window 5, PA3WILC1Z is 6, connect 6". So v3 trades only on PA3WILC1Z
(window 6) and always refuses PA38KEE0K (window 5), with the same refusals as before for PA3Z6NPEH, PA3I64VLC,
PA3U28DVH, PA31UCWGG and any number not starting "PA". Card file research/cards/ema-cards-v3.json. Every card rule,
pot, size, exit (own exit only, as v2), day limit and flat time is unchanged from v2. The start is late today (after
09:30); the runner's own late-start handling applies and is noted in its log.


## v4 (Mon 28 Dec 2026, ~14:00 ET): take-profit on, written before any v4 code

Jose's words (desk chat, relayed by the desk under Jose's 13:18 command): ~13:37 ET "EMAs are with take profits, otherwise we can't never see ... Take profit, close, make the next move." ~13:38 ET "100 at a time. Bank it. Go again."

Changed versus v3, the take only:
- (a) per card: take = real fill + side x $100 / qty (E4: the nearer of that and its own 2R target), exactly v1's T100 path.
- (b) combined: when the open EMA lines' combined open profit, sum over open lines of side x (price - fill) x qty, reaches +$100, every open line is closed at market and booked at its real fill.
- after a take, a card enters again only on its next own signal.

Unchanged: signals, entries, stops, sizes, pots (B / 8), per-card $750 day limit, account guard (PA3WILC1Z only), 15:54 flat, no Trend Watcher.

Test before live: replay of 28 Dec and the verify days with v4 on; the combined take must close every open line once, and nothing else may change against v1 replays. Live only after that, and the start of a live run still needs this session's permission check to pass.


## v5 (Mon 28 Dec 2026 evening): standing look gate, written before any v5 code

Jose's words (relayed under his 13:18 command): ~13:17 ET "every window must trade only with live windows. No window can trade blind."

Changed versus v4, new entries only:
- This session writes a standing look about every 5 minutes: one line in trader/desk/ema_acct/look_gate.jsonl, {t, allow: long|short|both|none, why, price}.
- At a new entry signal the runner takes the latest line at or before the signal time. No line, older than 6 minutes, or the side not allowed: no entry; logged GATED in gated.jsonl and the run log.
- Never gated: exits, stops, takes (per card and group), a card's own exit when its book flips, the $750 per-card limit, the account guard, the 15:54 flat.

Score (after each close, from the second live day on): v5 real trades against the same day replayed as v4 (ungated); every GATED signal followed on paper to its v4 exit. Count of looks written, of entries allowed and gated, and the dollars of each group. Judged by Jose and Major, not by this runner.

Rehearsal before live: replay 28 Dec with a look file made from this session's own looks of that day (the TAKE/WAIT/SKIP notes in trader/desk/looks/looks_2026-12-28.jsonl mapped to allow), check that every gated signal is logged once, that exits are never blocked, and that with a permissive file (allow both, always fresh) the result equals v4 exactly.
