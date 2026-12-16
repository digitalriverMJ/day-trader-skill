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
