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
  and a backtester on Alpaca history. Use when the user says "run the desk", "scan
  the strategies", "what did the cards pick", "log my pick", "I choose pick 2",
  "end of day", "which strategies agree", "strategy stats", "backtest the cards",
  "kill switch", "flatten everything", or "is the desk over its limits".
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

## Desk risk and the kill switch

`desk.py risk` checks `trader/orders.json` against `desk_risk` in the desk config:
max open positions, max open risk at the stops, real losses today and this week
(from the fills in `trader/state/broker.json`), one position per stock, flagged
cards. Exits are never blocked. It does not replace `/trader-risk`; run both.

`desk.py kill` writes `trader/desk/kill.json`: cancel every order, then close every
position (Alpaca's `cancel_all_orders` and `close_all_positions`). Tickets only.
Show them, get Jose's yes for those exact steps, and Claude's Allow once card asks
again. Then check the broker that the account is flat.

## Settings

`desk.example.json`, overridden by `trader/desk/config.json`: the universe (a
starter list of liquid Nasdaq stocks until Jose confirms what counts as Nasdaq),
the index (QQQ), picks per card (3), the agreement window, the flag rule (3
losses in a row), costs, and the desk limits.

## Rules

- Never place an order. Never call a broker tool from this skill.
- Never mark a card approved. Never offer a draft card's pick as a trade.
- Never ask for, read or repeat API keys.
- The journal is append-only: add records, never edit or delete lines.
- Say plainly that free Yahoo data can lag and that shadow results are simulated.
- Keep `trader/` out of the public repository (`.gitignore` does it): the journal
  is Jose's record.
