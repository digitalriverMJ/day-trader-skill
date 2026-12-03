# Research scripts (Project Digital River)

Paper research only. Not financial advice. Nothing here places an order.

These are the scripts behind the 3 Dec 2026 tests of the library cards. They download
Alpaca full-market (SIP) data into `trader/research/` (or `$RESEARCH_DATA`), which git
ignores: market data and results are never committed to this public repository.

Keys: as for the desk, the Alpaca keys come from the cloud proxy (network secrets for
`data.alpaca.markets`). The scripts send placeholders; never put keys in a file or the chat.

| script | what it does |
| --- | --- |
| `qqq_fetch.py` | QQQ (or `SYM=SPY`) 1-minute bars 2016 on, plus daily bars with dividends |
| `index_engine.py` | Cards 2 and 4 on one instrument, long and short, with costs |
| `run_card4.py` | Card 4 engine calibration: one cent of slippage must kill it |
| `run_card2.py` | Card 2 with costs 0 to 2 cents, long+short and long-only, 1x and volatility target |
| `run_card36_46.py` | Cards 36 and 46 on QQQ |
| `compare_desk.py` | runs the desk's index book on the same data, checks it against `index_engine.py`, and measures Card 2 / Card 46 agreement |
| `card46_variants.py` | 1,080 Card 46 variants (filters known before entry, incl. a Card 2 confirmation) with a 2023-2026 hold-out and a walk-forward selector that re-learns the settings each year |
| `card46_preconditions.py` | meta-labeling, first pass: 12 conditions measured before each Card 46 entry, cut into thirds on 2016-2022, checked on the 2023-2026 hold-out |
| `combo_2_46.py` | Cards 2 and 46 in one account (50/50 split, stacked, split + agreement filter) from the desk journal, with a 2023-2026 hold-out and QQQ for reference |
| `build_universe.py` | full-Nasdaq universe from Alpaca asset lists (delisted names included) |
| `stage1_daily.py` .. `stage5_ticks.py` | Card 3 (stocks in play) on the full Nasdaq: daily bars, the opening 5-minute bar, the top 20 by relative volume, 1-minute bars, and the trade tape for minutes that 1-minute bars cannot settle |
| `stage4_sim.py` | the Card 3 simulation (run it again after stage 5 for the tape-settled numbers) |

Order for Card 3: `build_universe.py`, `stage1_daily.py`, `stage2_first.py`, `stage3_picks.py`,
`stage4_sim.py ambiguous` (lists the minutes the tape must settle),
`stage5_ticks.py`, then `stage4_sim.py` again. About two hours of downloads on the free plan.

Known limits: Alpaca's delisted list is not complete (some survivorship bias), no news
filter, fills at the breakout level are assumed (real fills on fast breakouts are often worse).
