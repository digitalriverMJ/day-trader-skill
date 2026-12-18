# Glossary: the desk's words, defined once

Jose, Fri 18 Dec 2026 ~14:45 ET: "Will it help us trading? Will it help the brain?" One set of definitions, so a word
means the same thing in every window, report and file. Each term says where its number comes from. If a report uses
a word in another sense, the report is wrong, not this file. `trader-desk/trade_book.py` writes its rows in these words.

## Windows and accounts

| Window | Title | Paper account | What it runs |
|---|---|---|---|
| W1 | QQQ TREND WATCHER (PA3Z6NPEH) | PA3Z6NPEH | the desk cards with the trend gate, G4, the Watcher and Major's rule |
| W2 | QQQ TREND NO Watcher | PA3U28DVH (Alpaca's own nickname shows "Paper Account 3") | the same cards, every block off (card free-shadow-live-v1) |
| W3 | QQQ ORIGINAL | PA3I64VLC | the original cards (original-cards-v4), no gate |
| W4 | Shorts JM | PA31UCWGG | the short-side lab; starts next week |
| W5 | Mayor Strategies | PA38KEE0K | Major's own window; keys missing |
| W6 | EMAS | PA3WILC1Z | the EMA cards (ema-cards-v3) |
| desk | the desk session | none | talks, plans, researches, reports. Places no orders |

- **window**: one Claude session with one paper account and one set of cards. A window's account number is read
  from GET /v2/account, field `account_number`, before any order or any use of its fills.
- **account**: one Alpaca paper account. It nets every line on a symbol into ONE position.

## Lines and cards

- **card**: the written rule for entry, stop and exit, with an id (for example `v-qqq-card2-tp250`). Card files live
  in `research/cards/` and `trader-desk/*cards/`.
- **card version**: the card id plus the rule set that governed the trade, for example `v-qqq-jb1-bb-v7-g4`. The
  trade book writes it as `<card id>@<rule set>`, for example `v-qqq-jb1-bb@jb1-v8-flip`.
- **line**: one card trading in one window, with its own shares, stop, take and P&L. Source: the window's ledger
  (W2, W3, W6: `ledger.json`; W1: `trail_log.jsonl` and `trail_state.json`). Several lines share one Alpaca position.
- **long / short**: the side of the LINE. A sell inside an account that is net long only reduces the long at Alpaca:
  it is a partial close of the position, not a real short, even when the line's book calls it a short.

## Money

- **day P&L**: `equity` minus `last_equity`, both from GET /v2/account at the time quoted. Never the starting balance.
- **banked**: the $ of closed trades: (exit fill minus entry fill) x shares x side, from the window's ledger or
  Alpaca fills (GET /v2/account/activities/FILL). No costs unless the report says so.
- **open by line**: (last price minus the line's own fill) x shares x side, from the line's ledger.
- **Alpaca's unrealized_pl**: from GET /v2/positions. Alpaca averages the cost of every lot still held across all
  lines (`avg_entry_price`), so it differs from the sum of open by line. Both are right; always say which one is quoted.
- **risk at entry**: shares x |fill minus stop at entry|, from the FILL, not the signal. Lines are sized so the risk at
  the signal price is $100, so the risk at the fill can be above $100.
- **R**: a trade's $ divided by its risk at entry. MFE and MAE in R use the same risk.
- **MFE / MAE**: the best and the worst open $ of a trade, from the 1-minute bars strictly between the entry minute and
  the exit minute plus the two fills. They can be understated, never overstated.
- **slippage**: entry fill minus signal price, or stop price minus exit fill, in cents, signed so that worse is positive
  (`trade_table.py` `entry_slip_c`, `stop_slip_c`).

## Exits

- **take**: +$100 per line (`trail_watch.py` `TAKE_USD`). When the line's own open profit reaches it, the runner closes
  that line with a MARKET order, so the fill can be a few cents under +$100. W2's exit text "take +$400 (this line)" is
  an old label; its take price is the +$100 one.
- **keeper**: Major's rule (`MAJOR_RULE.md`): at +$200 open profit the stop jumps to lock +$100, then trails 0.5%
  behind the best price, only in the trade's favour. With the +$100 take it rarely arms.
- **stop at Alpaca**: a stop leg resting at the broker. It works even if the runner dies.
- **local stop**: a stop kept by the runner or keeper process and sent as a market order when touched. It protects only
  while that process runs. W2 moves every stop local when its lines are on both sides of a symbol, and back to Alpaca
  legs only when all its lines are on one side.
- **flat 15:54**: every line closed at market at 15:54 ET (W1, W2, W6). W3 goes flat at 15:59.
- **exit reasons in the trade book**: take, stop (the stop at entry), keeper (a stop that had moved into profit), flip
  (closed to enter the other side), signal (the card's own check exit), 15:54, manual (Jose's plain words), open, unknown.

## Gates and day types

- **trend gate / Rule One**: `desk.py` `trend_gate`, W1 only. A new long is refused when any read that applies says
  DOWN (DAY, OPEN before 10:30, the line's filter F1, F2 or F4); a short when one says UP. Exits are never gated.
  `desk.py trend` prints the reads (`TREND_GATE.md`).
- **G4**: the JB-1 v7 gate: a long only when the last closed 1-minute price is above the day's 09:30 open AND above VWAP
  AND the 5-minute EMA50 rose on its last step; a short is the mirror.
- **the Watcher**: `trend_watcher.py` in W1. It reports trend reads and turns. It never trades and never changes a card,
  gate, stop or schedule.
- **CHOP day**: a date in `desk.py` `CHOP_DAYS`, declared by Jose or Major. That day JB-1 takes no entry and the gate
  blocks nothing else.
- **TREND / CHOP / MIXED labels**: `trader/research/day_labels.csv`, END OF DAY, from the whole day's bars
  (`research/chop_scoreboard.py`): CHOP = |close minus open| / range <= 0.30 and the close in the middle 60% of the
  range; TREND = |close minus open| / range >= 0.6 (T2); else MIXED. Hindsight: used only to split results, never to
  filter a trade. Not the same thing as a CHOP day.

## Market reads

- **calm gauge ER**: |close now minus close 60 minutes ago| / the sum of the |1-minute close changes| in between
  (`m_journal.py` `er_at`, IEX 1-minute bars). Near 0 = a rough, zig-zag sea; near 1 = a calm, straight current.
- **wave top**: the running high of a qualifying climb (`wave_journal.py`): a rise of at least 0.15% from the lowest low
  of the prior 30 minutes with at least 3 green 2-minute candles; a new high replaces it.
- **M (twin tops)**: `m_journal.py` `find_ms`: a first top at a new high of the day, a middle low (the neck) 0.10 to
  0.60 x daily ATR14 below it, a second top within 0.05% of the first, 10 to 120 minutes later. Neck break = the first
  1-minute close below the neck within 60 minutes. **Inside an M** (trade book) = at the last closed bar before the
  entry, an M has its second top and has not broken its neck, made a new high or expired.
- **near the day's high**: the fill within 0.10% of the highest high so far (closed bars before the entry), or above it.

## Research words

- **finding**: what a finished test taught, kind lead, dead_end or fact (`analyst.py finding`, `learn/findings.jsonl`).
- **idea**: a test drafted from leads (`analyst.py ideas`, id I-YYYYMMDD-n). Only Jose or Major pick one.
- **hypothesis**: a DRAFT rule from a lesson seen on at least 3 independent days (`analyst.py hypotheses`).
- **trial**: one pre-registered variant in `trader/research/trial_ledger.jsonl`, registered before its run, result after.
- **pass bar**: the pass rule written before the run (gates G1 to G6 in the prereg); the ledger also reports the DSR at
  the number of tries so far. Passing only makes a card a proposal.
- **Verified / Reported / Judgment** (`FACT_CHECK.md`): read in the source / from a summary or snippet / our own inference.
