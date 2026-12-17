# ORIGINAL CARDS pre-registration (paper account PA3I64VLC)

Written Wed 16 Dec 2026 after the close, committed and pushed BEFORE the runner code exists and before any replay.
Rules only, no results. The full card is `research/cards/original-cards-v1.json` (status "paper test on Jose's word;
not approved", evidence "None yet").

## Why

Jose, Wed 16 Dec 2026 ~17:00 ET: "go back to the original settings before we started making adjustments ... call it
original cards ... it's only going to trade the original trading cards ... Each card has its own stop loss. It's not
shared. And I want each card to be trading independently of each other." Account: PA3I64VLC (Alpaca "Paper
Trading"). The main desk PA3Z6NPEH and Account 2 PA3U28DVH are not touched.

## The three cards (settings as at commit cf60ff8, 11 Dec 2026)

- Card 2 (i2-noise-band-qqq): 14-day noise band and the same side of VWAP, checks on the bars closing at 10:00 ...
  15:30, enter at the next minute; exit at a later check when the signal no longer holds, or at the end of the day.
  74 shares. Added on Jose's word: a 1% safety stop from the fill (stop leg at Alpaca); after it, a later check that
  wants long or short may enter again. No take-profit.
- O1 (v-qqq-o1): Card 2's band without VWAP; stop at the band line -/+ 0.24 sigma, capped at 0.3% from the entry;
  target 1.5 sigma; exits only at the stop, the target or the end of the day; no new entry after 4 losers a day
  (max_losses 4). 74 shares.
- Card 46 (i46-narrow-range-orb-qqq): armed after NR4 / NR7 / inside day; bands at the open +/- the 10-day stretch
  until 10:30; stop at the other band, 1R trail, flat 15:59; one trade a day (max_trades 1). 74 shares.

Off: trend gate, Rule One, G4, Major's take / lock / trail, $100-risk sizing, card flip, chop block, Watcher.
Per-card daily loss limit $750 (each card its own realised loss; exits never blocked). Every card flat at 15:59.

## How it trades

Signal engine = `trader-desk/desk_index.py` (imported), run every minute with final=False on the closed bars plus the
forming minute (its open = the latest trade). The runner mirrors the book: the book opens a trade, the card enters
at market; the book closes one, the card exits. Stops sit at Alpaca as OTO legs (or with the local keeper when
another card holds the other way); netting and orders reuse `research/free_shadow_live.py` (per-card ledger, split at
zero). Files in `trader/desk/original_acct/` (outside git).

Safety: no order, cancel or stop change unless GET /v2/account says account_number == ORIGINAL_ACCOUNT_NUMBER ==
PA3I64VLC; never PA3Z6NPEH or PA3U28DVH. Dry run by default. QQQ only.

## Tests (before the first live run)

1. Replay 4, 7, 8, 9, 10, 11, 14, 15, 16 Dec minute by minute on cached SIP bars: per card, the runner's trades
   (times, sides, prices) must equal the book's full-day trades with the same params. Allowed differences, fixed
   now: Card 2 open at the end exits at 15:59 in the runner (the book: the 16:00 close); an entry refused by the
   card's own $750 limit. The plain Card 2 (no stop) is listed beside it, to show where the 1% stop bites.
2. Causality: the book run point in time at every minute must agree with the full-day run on every day.
3. Dry-run clock smoke test on a simulated clock (16 Dec cached bars, no orders).
4. `check` prints REFUSED in this session (its proxy holds the main account's keys). `run --live` is never run here.

A mismatch is reported with its cause; it is fixed in code before the first live run, or written down as not fixed.

## v2: all six original paper lines (from Thu 17 Dec 2026)

Written Wed 16 Dec 2026 ~20:15 ET, committed and pushed BEFORE any v2 code change and before any v2 replay. Rules
only, no results. Full card: `research/cards/original-cards-v2.json` (status "paper test on Jose's word; not
approved", evidence "None yet"). It supersedes v1 from Thu 17 Dec 2026; v1 stays loadable for replays (`--v1`).

Why: Jose, Wed 16 Dec 2026 ~20:00 ET: "ok yes trade all originals that we green lighted for paper trades" = the six
original paper lines as they stood at commit cf60ff8 (11 Dec 2026, HANDOVER section 3). Not included: MIX-A (Jose
removed it 14 Dec) and the MP lines (later variants under Major's rule). Same account PA3I64VLC.

The six cards (params from cf60ff8; 74 shares each; own ledger line; own $750 day limit; flat 15:59):

- Card 2 (i2-noise-band-qqq): as v1, with the 1% safety stop from the fill and re-entry at a later check.
- Control (i2c-noise-band-qqq-control): Card 2 with checks at :15 / :45 (check_offset_min 15). It had no stop
  originally; like Card 2 it gets a 1% safety stop from the fill and may re-enter at a later check after it.
- Card 46 (i46-narrow-range-orb-qqq): as v1 (other-band stop, 1R trail, max_trades 1).
- Card 46C (i46c-narrow-range-orb-qqq-reentry): Card 46 plus its original re-entries (max_trades 99): after a trade
  closes, the next band touch in a later minute before 10:30 enters again, same bands, stop and trail. Its first
  trade is Card 46's, held as a separate 74-share line.
- Mauricio v1 (v-qqq-mauricio-v1): Card 2 entries; 1% stop and 2% target from the fill; the checks do not close it;
  exits only at the stop, the target or 15:59; a later check may enter again. The stop is a stop leg at Alpaca (or
  local when sides differ); the 2% target is the card's own local exit (keeper on the latest trade, market order for
  this card's 74 shares), not a limit leg, so every leg in the stacked position stays a plain OTO stop.
- O1 (v-qqq-o1): as v1 (stop past the band capped at 0.3%, target 1.5 sigma, max_losses 4).

Off as in v1: trend gate, Rule One, G4, Major's take / lock / trail, $100 sizing, card flip, chop block, Watcher.

Stacking on one account: Card 2, Control, Mauricio v1 and O1 share Card 2's band signal family, and 46 / 46C share
one touch, so several cards are long (or short) together. Same-side cards stack on one Alpaca QQQ position (at most
6 x 74 = 444 shares); each card keeps its own shares, stop, target and P&L in the ledger. Netting unchanged from v1
(free_shadow_live.Runner): one OTO stop leg per card while all open cards are on one side; legs to the local keeper
and plain market orders split at zero when sides differ. A card's exit cancels only its own leg and sends only its
own shares. An entry Alpaca rejects (for example for buying power) is no trade for that card and is printed. Live: the
account's QQQ position is compared with the sum of the open card lines once a minute; a difference is printed.

Tests before the first v2 live run (results stay outside git):

1. Replay 4, 7, 8, 9, 10, 11, 14, 15, 16 Dec on cached SIP bars: every card's trades equal the book's full-day
   trades with the same params; allowed differences: Card 2, Control and Mauricio v1 open at the end exit at 15:59
   (book: the 16:00 close); an entry refused by the card's own $750 limit. Also read against
   trader/desk/reports/index-2026-12-*.md (e.g. 10 Dec Mauricio v1 short 11:00 at 641.10, out 16:00 at 632.42);
   any difference is explained.
2. Causality: point-in-time book = full-day book at every minute, all six cards, all those days.
3. Dry-run clock smoke test on 10 Dec cached bars.
4. Stacking: the day 2016-2026 with the most cards open at once (offline research data): replay = book for every
   card, and after every minute the position built by the runner's orders = the sum of the open card lines.
5. `check` prints REFUSED in the session that built it. `run --live` is never run there.

A mismatch is reported with its cause; fixed in code before the first live run, or written down as not fixed.

## v3: each card its own buying-power pot (from Thu 17 Dec 2026)

Written Wed 16 Dec 2026 ~20:30 ET, committed and pushed BEFORE any v3 code change and before any v3 replay. Rules
only, no results. Full card: `research/cards/original-cards-v3.json` (status "paper test on Jose's word; not
approved", evidence "None yet"). It supersedes v2 from Thu 17 Dec 2026; v1 and v2 stay loadable for replays, the sim
clock and tests only (`--v1`, `--v2`).

Why: Jose, Wed 16 Dec 2026 ~20:15 ET: "I want each one to have its own power, i.e. its own limits, so it doesn't
affect the others." Facts that day: PA3I64VLC has equity $100,000 and buying_power $200,000 (2x); the balance cannot
be changed and 4x is not available. All six cards long at 74 shares (444 QQQ, about $280k) is more than that, so in
v2 a later card could be refused by Alpaca because earlier cards had used the buying power.

The rule (only change from v2):

- At the first check of each day (before 09:30 ET) the runner reads the account's buying_power B from a live
  GET /v2/account. Each card's own pot P = B / 6, fixed for the day. B and P are logged. A restart the same day
  reuses the B and P saved in that day's ledger (B is not read again).
- When a card enters, its shares = min(74, floor(P / price)), where price = the latest trade used for that entry. If
  that is 0, the card takes no trade and the reason is logged.
- A card's pot is used only by that card; no card may use another card's pot. Pots are not pooled, an unused pot
  stays unused, and a pot does not grow or shrink with the day's P&L.
- Card 46 / 46C: this runner enters them at market on the band touch (no stop orders), so the price is the latest
  trade at the touch; in replays the band, or the open of a minute that opened beyond the band (the replay's fill).
  Were they stop-order entries, the band price.
- If buying_power cannot be read live (or is not above 0), P = 0 and no card trades that day (logged).
- Replays, the sim clock, tests and a dry run off PA3I64VLC take B from `--buying-power` (default 200000,
  PA3I64VLC's buying_power on 16 Dec 2026), logged as assumed.

Everything else as v2: the six cards and their own stops (incl. the 1% safety stop of Card 2 and the Control),
Mauricio v1 1% / 2% from the fill, O1 max_losses 4, Card 46 max_trades 1, Card 46C re-entries, own $750 day limit per
card, flat 15:59, netting (free_shadow_live.Runner), account guard PA3I64VLC only. An entry Alpaca refuses is still no
trade for that card and is printed (Alpaca's own buying power moves with the day's P&L). Status and reports: per-card
shares and dollars as before, plus the pot.

Tests before the first v3 live run (results stay outside git):

1. Replay 4, 7, 8, 9, 10, 11, 14, 15, 16 Dec on cached SIP bars with B = 200000: every card's trade times, sides and
   prices equal the index book (and the v2 replay); only share counts differ (about 52 at a price near 640).
2. Pots: 2026-11-09 (all six cards long at once; offline research data, no data calls), B = 200000: the sum over the
   open cards of shares x entry price never exceeds B at any moment; the largest sum is reported.
3. Causality: point-in-time book = full-day book at every minute, all six cards, all those days.
4. Dry-run clock smoke test on 10 Dec cached bars.
5. `check` prints REFUSED in the session that built it. `run --live` is never run there.
