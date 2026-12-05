---
name: trader-desk
description: >
  The Strategy Desk for Project Digital River. Runs many rule cards (opening-range
  breakout, VWAP reclaim, liquidity sweep, first pullback, volume profile, trend-day
  continuation, noise-band momentum, 30-minute windows, basket strength) on a Nasdaq
  universe, up to 3 picks per card per day, and logs every pick with the time, the
  trade, why it was picked and the market mood. Draft cards run in SHADOW mode only:
  logged and scored, never offered. Only cards Jose approved can be handed to
  trader-budget, trader-risk and trader-broker, where his YES is still required. The
  end-of-day robot scores every pick (stop, target or the close, in R, with costs),
  keeps each card's win/loss run, flags a card after 3 losses in a row for Jose and
  Major, and shows which cards agreed on the same trade. Also a desk-level risk check
  (open positions, open risk, real losses today and this week), kill-switch tickets
  and a backtester on Alpaca history. Also the INDEX BOOK: library Cards 2 and 46 on QQQ,
  long and short, as a shadow forward test (never offered, never placed). Use when the user says "run the desk", "scan
  the strategies", "what did the cards pick", "log my pick", "I choose pick 2",
  "end of day", "which strategies agree", "strategy stats", "backtest the cards",
  "kill switch", "flatten everything", "is the desk over its limits", "index book", "how
  is Card 2 doing", or "QQQ cards".
---

# trader-desk: the Strategy Desk

Not financial advice. Paper trading only. Nothing in this skill places an order.

The desk runs the strategy rule cards side by side, writes down every pick and
scores them every evening. It is the memory a learning model will train on later.
The original 11 skills are not changed: an approved pick is handed to them as
`trader/plan.json`, and they run exactly as before.

Tool in this folder (standard library Python 3.8+, no packages):

```bash
python3 "${CLAUDE_SKILL_DIR}/desk.py" --help
```

## The rule cards

`cards/*.json`, one file per card. Status:

| status | what happens |
| --- | --- |
| `draft` | runs in SHADOW mode: picks are logged and scored, never offered as trades |
| `approved` | picks may be offered; Jose approved it (`approved_by`, `approved_on` filled in) |
| `needs_card_text` | a library card waiting for its text; never runs |
| `not_buildable` | cannot run on the data we have (the footprint card) |

Shipped: 9 drafts (6 foundation strategies and 3 idea-family templates), the
footprint card as not buildable, and placeholders for library cards 2, 46, 36,
26, 27, 33, 4, 41, 44, 40, 45, 3, 38, 29, 39, 37, 28 and 8. Nothing is approved.
Never change a card's status to approved yourself: only Jose approves a card,
and he names himself in it.

Every family is long only and sees only bars that have closed. A card's pick
is the FIRST bar that met its rule, so a pick never changes later in the day,
and the backtest picks exactly what live would have picked (a test checks it).

## A trading day

1. `desk.py scan --write` during the session (every 5 minutes is plenty): each
   runnable card's picks so far, logged to `trader/desk/journal.jsonl` with an id.
2. Instinct may recommend one: `desk.py recommend ID --by instinct --note "..."`.
3. Jose chooses 1, 2 or 3 of a card's picks to play: `desk.py choose ID`
   (recorded with who recommended it). Only picks from APPROVED cards go further.
4. `desk.py hand ID` writes `trader/plan.json`. Then the usual path:
   `/trader-timemachine` (optional), `/trader-budget`, `/trader-risk`,
   `desk.py risk` (the desk-wide limits), `/trader-broker`, which shows the
   ticket and waits for Jose's yes. After the fill: `desk.py fill ID --side buy
   --qty N --price P` (the difference from the plan is the slippage).
5. After the close: `desk.py eod`. It scores every pick of the day against the
   bars (full-market Alpaca bars by default, Yahoo with `--source yahoo`), updates
   each card's run of wins and losses, and writes `trader/desk/reports/DATE.md`.
   A card with 3 losses in a row is FLAGGED for Jose and Major and cannot be
   handed to the order path until `desk.py clear-flag CARD`.

## Scoring rules (live and backtest alike)

- Entry at the signal bar's close. Placed trades also record their real fill.
- A bar that touches both the stop and the target counts as the stop.
- A bar that opens past the stop exits at its open (a gap).
- Whatever is still open exits at the last bar ending by 15:55.
- Costs: slippage in cents a share each way (1 cent by default), commission.
- Results in R: the loss at the stop is -1R.
- A pick whose stop is wider than 3% of the price (`max_stop_pct`) or tighter than
  0.1% (`min_stop_pct`) is skipped: not a day trade.

## Stats and agreement

`desk.py stats` prints win rate, average R, profit factor and the worst drawdown,
by card, by market mood (QQQ trending up, down or choppy at the signal), by
hour, and by how many cards agreed. Cards "agree" when they pick the same stock
on the same day within 30 minutes (`agreement_minutes`). It also lists the pairs
of cards that pick together most and how those shared picks did. The edge
estimate shrinks a small sample toward zero. With `--split DATE` only the days
from that date on (out of sample) should be trusted.

## Backtest

```bash
python3 desk.py fetch --start 2024-01-02 --end 2024-12-31        # Alpaca bars into trader/desk/cache
python3 desk.py backtest --start 2024-01-02 --end 2024-12-31 --split 2024-09-01
```

Needs Alpaca keys in the environment (`APCA_API_KEY_ID`, `APCA_API_SECRET_KEY`;
paper keys work), or, in a cloud session whose proxy adds the keys (network secrets for
`data.alpaca.markets`), `ALPACA_KEYS_VIA_PROXY=1`. Never ask for keys in the chat. The free plan serves the full
market for anything older than 15 minutes. Backtests write their own journal under
`trader/desk/backtest/` and never mix with the live one. Known gaps: delisted
stocks are missing unless added to the universe, and bars hide the order inside a bar.

## The index book (QQQ, shadow only)

Approved by Jose on 3 Dec 2026 as a shadow forward test. `index_cards/*.json`:

| card | what it is | role |
| --- | --- | --- |
| `i2-noise-band-qqq` | Library Card 2: noise band + VWAP, checks at :00 and :30 from 10:00 | candidate |
| `i2c-noise-band-qqq-control` | the same rule with checks at :15 and :45 (paper from 7 Dec 2026, Jose's YES on every order) | control |
| `i46-narrow-range-orb-qqq` | Library Card 46: narrow-range day, opening band breakout, 1R trailing stop | candidate |
| `i46c-narrow-range-orb-qqq-reentry` | Card 46 with re-entries before 10:30 after a stop | candidate |

**Variants (`variant_cards/*.json`).** Jose's altered versions of a card live in their own folder,
so the original cards never change. The desk loads them next to the originals and scores them every
evening. A variant is shadow only unless its `approved_for` says Jose put it on paper; then its orders
go through tickets and his YES like any paper card. Each says which card it varies (`variant_of`).

| variant | what it is |
| --- | --- |
| `v-qqq-mauricio-v1` | QQQ Mauricio version 1: Card 2's entries; every entry gets a 1% stop and a 2% target (2:1); exits only at the stop, the target or the close; a later check may enter again |
| `v-qqq-o1` | QQQ O1 (paper from 7 Dec 2026, Jose's YES on every order): Card 2's noise band without the VWAP rule; stop 0.24 sigma past the band line, never more than 0.3% from the entry; target 1.5 sigma; exits only at the stop, the target or the close; re-entries allowed, none after 4 losing trades; 1x. Research batches 23 and 24 |

**The shadow mix (`mix_cards/*.json`, Jose said yes on 5 Dec 2026).** `m-qqq-mix-a` runs eight
lines we already tested in ONE account, each at its own size times a frozen weight: O1 with a 0.25%
stop cap, the QQQ-vs-SPY divergence follow, Card 40 (VWAP rebound after a weak day), Card 46, the
5-minute opening breakout on days the big five agree, the MIRROR of "bull/bear day persists", Card 42
(third-Friday short) and the long after a -2% day. Research batch 40 chose them on 2016-2022 only;
`desk_mix.py` holds the rules, and `research/compare_mix.py` checks they reproduce the research run.
Shadow only, no orders. It is scored after the close only (`index eod`), because it needs SPY and the
five largest stocks (AAPL, GOOGL, MSFT, AMZN, META) from Alpaca and the official daily bar; a member
whose data is missing is skipped and named in the report, never guessed. `index now` lists it as
"scored after the close". The weights and members never change during the test.

**MIX-A on paper (from 8 Dec 2026, Jose's YES on every order).** `desk.py mix now` lists the paper
tickets due at this minute; `desk.py mix watch` checks every minute (Yahoo 1-minute bars, only minutes
that have closed) and stops as soon as a new ticket is due, so it can be shown to Jose at once. Before
the open: the open-to-close members (bull/bear mirror, third-Friday short, long after a -2% day) as
market-on-open entries with market-on-close exits. At 09:31: the small Card 46 member's stop orders.
During the day: O1 (bracket), the divergence follow and Card 40 (exits by the rule, market orders) and
the big-five breakout (bracket). Share counts are each member's size x weight x $100,000; the YES on an
entry covers its exit. `research/compare_mix_live.py` replays past days minute by minute and checks the
watcher sees exactly the rule's entries and exits, never earlier. Seen tickets are kept in
`trader/desk/mix_alerts.json`.

One instrument (QQQ), long AND short: shorts exist only here, on paper, in shadow. The
control tells us if Card 2's clock effect is real: if the :00/:30 line stops beating it,
the backtest edge was luck. Scored on Alpaca full-market 1-minute bars with costs (1 cent
slippage each side, $0.0035 a share). The rules are in `desk_index.py`; a test checks
them on synthetic bars, and the engine was checked against the research run trade by trade.

```bash
python3 desk.py index cards                 # the three cards
python3 desk.py index now                   # positions so far today (Yahoo 1-minute, can lag)
python3 desk.py index eod [--date D]        # after the close: score the day, log it, report
python3 desk.py index status                # days, trades, result, drawdown, graduation
python3 desk.py index clear CARD            # after Jose and Major review a flag
python3 desk.py index clear CARD --restart  # start a stopped card again from zero
python3 desk.py index backtest --start 2016-01-04 --end 2026-12-02 --fetch
```

The index journal is `trader/desk/index/journal.jsonl` (append-only, one record per card per
day) and the running accounts are in `trader/desk/index/state.json`. A card is FLAGGED at a 5%
drawdown and STOPPED at 10%; a stopped card is never just cleared, only restarted, and a rule
change restarts the count. Because every decision uses only closed bars, scoring after the
close gives the same trades as watching live.

## Card 2's market-on-close exit (paper, approved by Jose on 4 Dec 2026)

Card 2's paper trade that is still open after the 15:30 check may close in the 16:00 closing
auction instead of with a market order at about 15:54. Research batch 29 found this no worse
than the close Card 2 was tested on (mostly the saved cent plus noise). It also gives the exact
closing price the backtest uses, and one YES any time from 15:31 to 15:50. Card 2's rule and
card file do not change; this is only how its last exit is filled.

```bash
python3 desk.py paper moc                    # 15:31-15:50: the MOC exit ticket, if Card 2 is open
python3 desk.py paper moc-yes i2-noise-band-qqq --yes "YES"   # Jose's own words, quoted
python3 desk.py paper moc-fill [--date D]    # after 16:15: fill approved MOCs at the official close
python3 desk.py paper status [--date D]      # the day's paper trades
```

- Every MOC still needs Jose's YES. Without a YES by 15:50 (Alpaca rejects `cls` orders after
  3:50 pm ET), the 15:54 flat-by check closes the position at market as before.
- Card 2 only (`paper.moc_exit_cards`). Never for a line with stop or target orders working
  (Mauricio v1, O1): a stop and an MOC could both fill and leave an unplanned position.
- While the Alpaca connector refuses orders, an approved MOC is simulated: it fills at the
  official close (Alpaca's daily bar), no slippage, logged in `trader/desk/paper_sim.json` as
  "simulated, not a broker fill". Early closes use 12:31-12:50 and the 13:00 close.

## The learning loop (approved by Jose on 3 Dec 2026, shadow only)

Every evening, after `desk.py eod` and `desk.py index eod`, run `desk.py learn eod`. It reads the
journals and writes `trader/desk/learn/record.json` and `trader/desk/reports/learn-DATE.md`. It
never changes a card, a rule, a flag or an order.

- **Cards against their backtest.** Each card's shadow results are compared with what its backtest
  expects (`learn_baselines.json`; cards without a line are compared with break-even). From 20
  trades on, it reports a z-score for the average, the win rate and the last 20 trades. A z-score
  of -2 or worse reads **DRIFT**: Jose and Major review it. Changing a baseline is a rule change.
- **Conditions that keep losing.** Any card + market mood or card + hour with 20+ trades in the last
  60 trading days averaging -0.3R or worse is listed as a suggestion. Nothing is blocked.
- **The Time Machine's odds.** Right after `/trader-timemachine run --write`, and BEFORE the entry
  time, run `desk.py learn forecast`. After the close, `learn eod` checks what happened (target
  first, stop first or neither) and keeps the Brier score (lower is better), a know-nothing guess's
  score for comparison, and a calibration table (said 40%: happened how often?). A forecast logged
  after the entry time is kept, marked LATE, and never counted.
- `desk.py learn status` shows the latest record.

## Rules Jose approved on 3 Dec 2026

- **Universe:** the Nasdaq-100, frozen on 3 Dec 2026, kept only if the price is above $5 and the
  average volume above 1 million shares (97 of 101). Reviewed once a quarter, never mid-test.
- **Rule 5, stock cards:** flagged for Jose and Major after 3 losses in a row; a win resets the
  count. A flag means review, not stop.
- **Index cards:** flagged at a 5% drawdown, stopped at 10%.
- **Daily loss:** $75, matching the rulebook ($50 a trade, $75 a day, 3 trades a day).
- **Approval:** YES per order, always. A card can be offered only after its shadow test meets the
  graduation bar (60+ trading days, 100+ trades, positive after costs) AND Jose approves it by
  name. `desk.py stats` and `desk.py index status` say where each card stands.
- **Shorts:** index cards on QQQ only, on paper, in shadow. Stock cards stay long only.

## Desk risk and the kill switch

`desk.py risk` checks `trader/orders.json` against `desk_risk` in the desk config:
max open positions, max open risk at the stops, real losses today and this week
(from the fills in `trader/state/broker.json`), one position per stock, flagged
cards. Exits are never blocked. It does not replace `/trader-risk`; run both.

`desk.py kill` writes `trader/desk/kill.json`: cancel every order, then close every
position (Alpaca's `cancel_all_orders` and `close_all_positions`). Tickets only.
Show them, get Jose's yes for those exact steps, and Claude's Allow once card asks
again. Then check the broker that the account is flat.

## The guard: YES bound to the ticket, approval log, HALT (Jose's yes, 5 Dec 2026)

`desk_guard.py`, via `desk.py guard`. It never places an order.

- **When Jose says YES** to a ticket: `desk.py guard yes --order '<ticket JSON>' --price P --position N
  --cash C --yes "<his words>"`. It records the ticket's fingerprint (SHA-256) and the moment's price,
  position and cash in `trader/desk/approvals.jsonl`.
- **Right before sending** (or logging a simulated fill): `desk.py guard check` with the ticket about
  to go out and a fresh price and position. "OK to send" only if this exact ticket has a YES and,
  for an opening order, the price moved no more than 0.25%, the YES is at most 10 minutes old and
  the desk is not halted; the position must not have changed. Anything else: DO NOT SEND, show the
  ticket again and ask Jose again. (0.25% and 10 minutes are defaults Jose can change.)
- **The approval log is tamper-evident**: each line carries the hash of the one before.
  `desk.py guard verify` says whether it is intact. A broken log stops new YES records: tell Jose.
- **HALT**: `desk.py guard halt --reason "..."` writes `trader/desk/HALT`. While it exists, show no
  new entry ticket (the index, paper, mix, hand and choose commands print a banner); exits, the
  kill-switch tickets and flattening still work. Only Jose's own words lift it:
  `desk.py guard resume --words "<his words>"`. Never lift it on your own.
- **Reports**: write "unknown" where data is missing, never a guess, and for any proposal say what
  would prove it wrong.
- Behaviour cases the desk must pass are written in `tests/evals/desk_behaviour.json`.

## Settings

`desk.example.json`, overridden by `trader/desk/config.json`: the universe (the frozen
Nasdaq-100 list and its rules),
the index (QQQ), picks per card (3), the agreement window, the flag rule (3
losses in a row), costs, the desk limits and the index book (`index_book`).

## Rules

- Never place an order. Never call a broker tool from this skill.
- Never mark a card approved. Never offer a draft card's pick as a trade.
- Never ask for, read or repeat API keys.
- The journal is append-only: add records, never edit or delete lines.
- Say plainly that free Yahoo data can lag and that shadow results are simulated.
- Keep `trader/` out of the public repository (`.gitignore` does it): the journal
  is Jose's record.
