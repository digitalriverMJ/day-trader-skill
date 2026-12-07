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
| `walkforward_learn.py` | the learning loop replayed over 2016-2026 on Cards 2 and 46: records every trade with no-peek conditions, re-learns each year from all earlier trades (skip rules, logistic regression), applies to the next year |
| `fomc_dates.py` | scheduled Fed (FOMC) statement days 2016-2026 (or `--since 1999`) from the Federal Reserve's own calendar pages |
| `run_qqq_more.py` | more QQQ cards: Fed-day reversal, Fed-morning drift, Cards 41, 37, 38, 39 |
| `run_fvg_orb.py` | 5-minute range + fair-value-gap breakout from a YouTube transcript (Casper Trading), on QQQ 2016-2026 |
| `stress_2_46.py` | stress tests for Cards 2 and 46: late fills (1-3 minutes), wild vs calm days (hindsight, explains only), and Cards 37/38/2/46 on volatile mornings known before the open |
| `run_pat_orb.py` | 15-minute opening range, 5-minute break and close, pullback entry with partial and break-even, EMA and daily-bias filters (YouTube transcript: Trade with Pat), QQQ 2016-2026 |
| `run_profile_models.py` | volume-profile skeleton of two order-flow models (YouTube transcript: Fabio Valentino): value-area breakout with retest, and failed auction back to the point of control; the order-flow trigger itself is not testable on bars |
| `run_fabio_bootcamp.py` | Fabio Valentino's bootcamp and "value migration" model (YouTube transcripts): locked-value trades at yesterday's VAH/POC/VAL with a value-migration bias, stacked profiles (open outside the merged value area), and per-5-minute-candle value migration with 1:1 targets; order flow not testable |
| `run_crt.py` | "Candle Range Theory" 3-candle setup (YouTube transcript: Nitro Trades on IQCapital): sweep of candle 1, close back inside, break of candle 2, target candle 1's other end, 1.5 reward:risk; direct break and rebreak, 15/30/60-minute, bias and Monday filters, QQQ 2016-2026 |
| `run_smc_choch.py` | change of character + 1-minute fair value gap in the discount zone, limit at the gap midpoint, 4R target, break-even at the next break of structure, 15-minute FVG and prior-day sweep filters (YouTube transcript: Craig Percoco), QQQ 2016-2026 |
| `sec_earnings_fetch.py` | earnings release dates (8-K Item 2.02) from SEC EDGAR for the no-hindsight stock list; the SEC contact comes from the SEC_USER_AGENT environment variable and is never stored |
| `run_earnings_orb.py` | 30-minute opening-range break on the first session after earnings, long only, on the no-hindsight list, with gap, volume and market filters and a non-earnings control (YouTube transcript: TheOneLanceB) |
| `card46_reentry.py` | Card 46 with re-entries after its trade closes: one, any number before 10:30, or any until 15:00, against the one-trade card (asked by Jose) |
| `run_nvda_cards.py` | Card 2 and Card 46/46C on NVIDIA 1-minute bars 2016-2026 (split-adjusted look-backs), long only per the stock rule, against holding NVDA and buying the open on armed days (asked by Jose). Fetch the bars with `SYM=NVDA python3 qqq_fetch.py` |
| `card2_stop_target.py` | Card 2 with a fixed stop and target (1%/2%, also 0.5%/1% and 0.75%/1.5%): instead of its half-hour exits, with re-entries, or on top of them (asked by Jose) |
| `card2_scale_out.py` | QQQ Mauricio v2 idea: Card 2 entries split in three parts (+0.5% and +1% targets, a runner), 0.5% stop moving to break-even after part 1 (asked by Jose) |
| `run_batch1.py` | strategy batch 1, rules committed before the first run: market intraday momentum (Gao et al. 2018), hedging-demand momentum (Baltussen et al. 2021), leveraged-ETF close, gap fade / gap-and-go, and a VIX filter on Cards 2 and 46 (needs `vix_daily.json` from Yahoo ^VIX) |
| `run_batch2.py` | strategy batch 2, rules committed before the first run: big-drop bounce on QQQ, calendar days for Cards 2/46, Card 46 long-only on the five biggest Nasdaq stocks of 2016 (fetch them with `SYM=AAPL python3 qqq_fetch.py` etc.) |
| `run_batch3.py` | strategy batch 3, rules committed before the first run: 5-minute opening range on QQQ (Zarattini & Aziz, SSRN 4416622) with a coin-flip control, VWAP stretch fade, 200/50-day trend filter on Cards 2/46 |
| `run_batch4.py` | strategy batch 4, rules committed before the first run: quiet first hour then breakout, strong opening drive, quiet midday then breakout, each with an every-day control |
| `run_batch5.py` | strategy batch 5, rules committed before the first run: yesterday's big move reversed today (open to close), big-five breadth at 10:00 driving a QQQ trade, with controls |
| `run_batch6.py` | strategy batch 6, rules committed before the first run: the 5-minute opening range on high-volume opens, with a stop at 10% of the 14-day range (Zarattini, Barbon & Aziz 2024), and with big-five agreement, each with a control |
| `run_batch7.py` | strategy batch 7, rules committed before the first run: big-five agreement as a filter on Cards 2 and 46; plus a post-hoc combination of batch 6's two near misses, labelled as having no clean hold-out |
| `run_batch8.py` | strategy batch 8, rules committed before the first run: do batch 6/7's opening-range ideas travel? Unchanged on SPY, and long only on the big five stocks |
| `run_batch9.py` | strategy batch 9, rules committed before the first run: Card 46 and the Mauricio v1/v2 lines unchanged on SPY (trust check), and yesterday's range break on QQQ and SPY with a coin-flip control |
| `run_batch10.py` | strategy batch 10, rules committed before the first run: Card 2 by entry check time and Cards 2/46 by weekday (filter only if the removed part loses in both periods), big-five rotation at 10:00 (long only), pre-holiday long |
| `run_batch11.py` | strategy batch 11, rules committed before the first run: leveraged single-stock ETF rebalancing into the close on NVDA, TSLA, AMD, AAPL, MSFT, GOOGL, AMZN, META (long only, 15:45 to the close), 2016-2022 as a placebo (fetch TSLA and AMD with `qqq_fetch.py` first) |
| `run_batch12.py` | what 8 weeks of the paper book can look like in today's dollars: Card 2 and Mauricio v1 at 74 shares, Card 46/46C at $500 risk; worst days, days past the $1,000 limit, every 40-day window |
| `run_batch13.py` | strategy batch 13, rules committed before the first run: breadth of the ten biggest Nasdaq-100 stocks of 2016 at 10:00 driving QQQ/SPY, and as a filter on the 5-minute opening range (fetch INTC, GILD, CMCSA, CSCO, AMGN first) |
| `run_batch14.py` | strategy batch 14, rules committed before the first run: same half-hour seasonality on QQQ (Heston, Korajczyk & Sadka 2010) with 20- and 60-day look-backs and a coin-flip control |
| `run_batch15.py` | strategy batch 15, rules committed before the first run: Card 2 unchanged, long only, on the big five stocks as a basket, against buying their opens |
| `run_batch16.py` | library Card 27 (Iwanaga & Sakemoto, overnight return reversal in the first half-hour) on QQQ and SPY: against the gap at three sizes, long side only, one-minute-late fills, VIX split, with-the-gap and always-long controls |
| `run_batch17.py` | library Cards 40 (VWAP rebound after a weak day), 42 (third-Friday short), 43 (lunch reversal) and 45 (failed opening-range break fade, thresholds fixed before the run) on QQQ and SPY, each with a control |
| `run_batch18.py` | ideas from other markets ported to QQQ and SPY: China's last-hour momentum (second-to-last half-hour predicts the last) and Korea's first-hour bias (with and without a stop), each with a coin-flip control |
| `run_stock_daily.py` | long-only stock baskets on daily open/close: low-beta basket, Card 8; on the desk's 97 names, all Nasdaq, and the no-hindsight daily top-100 list |
| `stock5_fetch.py` | 5-minute bars: the desk's 97 names (2016-2026) or every name in the no-hindsight top-100 list (Nov 2021-2026) |
| `run_stock_5min.py` | stock cards on 5-minute bars, long only, no-hindsight top-100 list: Cards 28, 44, 39, fade extreme drops, half-hour pattern |
| `build_universe.py` | full-Nasdaq universe from Alpaca asset lists (delisted names included) |
| `stage1_daily.py` .. `stage5_ticks.py` | Card 3 (stocks in play) on the full Nasdaq: daily bars, the opening 5-minute bar, the top 20 by relative volume, 1-minute bars, and the trade tape for minutes that 1-minute bars cannot settle |
| `stage4_sim.py` | the Card 3 simulation (run it again after stage 5 for the tape-settled numbers) |

Order for Card 3: `build_universe.py`, `stage1_daily.py`, `stage2_first.py`, `stage3_picks.py`,
`stage4_sim.py ambiguous` (lists the minutes the tape must settle),
`stage5_ticks.py`, then `stage4_sim.py` again. About two hours of downloads on the free plan.

Known limits: Alpaca's delisted list is not complete (some survivorship bias), no news
filter, fills at the breakout level are assumed (real fills on fast breakouts are often worse).
| run_batch19.py | "Look everywhere" sweep, price levels: R-Breaker (China), Oops (Williams), 80-20 (Raschke), Camarilla pivots, prior-day last-hour extreme; QQQ and SPY with controls |
| run_batch20.py | "Look everywhere" sweep, stocks: tug-of-war intraday momentum, intraday betting against beta, stock-minus-QQQ residual reversal, 1-minute shock reversal; 13 Nasdaq stocks with controls |
| run_batch21.py | "Look everywhere" sweep, QQQ timing: smoothed overnight-return terciles, hourly reversal after down hours (VIX-scaled), narrow-CPR breakout, Holy Grail ADX/EMA pullback, QQQ-vs-SPY spread reversal, three lower hourly bars; QQQ and SPY with controls |
| run_batch22.py | Follow-up of a post-hoc finding (batch 21 control T5m: follow QQQ's divergence from SPY): late fills, long/short legs, thresholds, SPY travel, own-momentum control, overlap with Card 2 |
| run_batch23.py | Rules from Instinct's research file: Gann Monday fade, early-VIX gap direction (Yahoo VIX opens), volatility-volume-gap fade (Mesfin 2026), 15-minute 20-bar breakout, noise band with stop/target (OrderBlock; a separate Card 2 variant); QQQ and SPY with controls |
| run_batch24.py | Robustness of batch 23's O1 (noise band with stop/target), which passed its gates: late fills, stop slippage, 2x/1x leverage caps, long only, VWAP rule, neighbours, before/after the paper's publication |
| run_batch25.py | Card 2, Mauricio v1 and O1 on stocks, long only (asked by Jose): the 30 most-traded Nasdaq stocks each morning (no hindsight, 5-minute bars, Nov 2021-2026) and the ten biggest Nasdaq-100 stocks of 2016 (1-minute bars 2016-2026), against buying the open and selling the close |
| yahoo_daily.py | full daily history (open, high, low, close, adjusted close) from Yahoo's public chart JSON: `python3 yahoo_daily.py QQQ SPY AGG IEF TLT` |
| run_batch26.py | Month-end pension rebalancing on QQQ (Harvey, Mazzoleni & Melone 2025, as reported): last 4 days of the month, short QQQ open to close when stocks beat bonds month to date, long otherwise; 2003-2026 daily data with neighbours, SPY travel, turn-of-month, placebo and coin controls, and a power check written before the run |
| run_batch27.py | Earnings-cluster days on QQQ (Chen, Cohen & Wang, via Instinct's file): long QQQ open to close on the 3 days of each Jan/Apr/Jul/Oct when the most famous Nasdaq-100 firms (prior-year dollar volume) report after the close; 2005-2026 with AM, other-day, random and off-month controls, SPY travel and a power check. Needs `sec_earnings_fetch.py --since 2004-08-01 --out earnings_ndx.json SYMBOLS` and `yahoo_daily.py SYMBOLS` |
| run_batch28.py | QQQ the morning after a Nasdaq giant reports: follow the giant's own earnings gap (2% or more) with QQQ from the open to the close, 2005-2026; giant count and threshold neighbours, 09:31 fills, SPY travel, plain gap-and-go, coin and always-long controls, power check |
| run_batch29.py | Card 2's execution on QQQ, signal unchanged: entries late (1-10 minutes) with exits on time, every order late, limit entries at the check bar's close (skip or chase), market-on-close for the final exit, slippage 0-5 cents and the break-even; decision rules D1-D4 written first |
| run_batch29_posthoc.py | POST-HOC information for batch 29 (written after its first run): is Yahoo's close the official close, does the closing auction move with Card 2's side, and a final exit at 15:50 / 15:55 instead of the close |
| run_batch30.py | The FOMC cycle on QQQ (Cieslak, Morse & Vissing-Jorgensen 2019, as reported): long open to close in even weeks of FOMC cycle time (weeks 0, 2, 4, 6), 1999-2026 daily data with scheduled FOMC days from `fomc_dates.py --since 1999 --out fomc_1999.json`; weeks 2/4/6 only, 09:31 fills, SPY travel, every-day / odd-week / random controls, by-week and overnight information, power check |
| run_batch31.py | Does batch 22's post-hoc near miss travel? Follow QQQ's divergence from IWM (small caps) and from DIA (the Dow) instead of SPY, one-minute-late fills, long/short legs, own-move and coin controls, overlap with F1 and Card 2; decision rules D1-D3 written first (fetch IWM and DIA with `SYM=IWM python3 qqq_fetch.py`) |
| run_batch32.py | The classic traders' trade management on Card 2 and Card 46 (top three tests of the classic-traders report): add only to winners in thirds against Card 2 at the same exposure, Wyckoff's swing-low trail and Wilder's Parabolic SAR as trailing stops, and a time stop on Cards 2 and 46; QQQ and SPY, gates G1-G4 and decision rules D1-D3 written first |
| run_batch33.py | Brian Shannon's anchored VWAP after an earnings gap (classic-traders report, test 4): long-only pullback to the VWAP anchored at a +3% earnings gap's open, 20 sessions after, on the no-hindsight list (5-minute bars); controls: the same rule on non-earnings gaps and a 10:00 buy on the same stock-days; travel on 13 large stocks 2016-2026; gates and decision rules written first. Post-hoc note: C2 picks its days with later-in-the-day information (hindsight), so it is not a valid control; C3 is the clean baseline |
| run_batch34.py | Wilder's own systems on QQQ (classic-traders report, test 5): Volatility System (ATR 7 x 3.0, DMI direction, daily ADXR filter) and Parabolic SAR with DMI, on 5- and 30-minute bars; coin-flip controls, pure-system and leg information, SPY travel; gates and decision rules written first |
| run_batch35.py | batch 35 (Strategy Scout run 1): the Monday-afternoon reversal (Pigorsch and Schaefer 2024) on QQQ both sides, the 13 stocks and the top-100 list long only, traded on Tuesday; rules, controls and gates committed before the first run |
| run_batch36.py | batch 36 (Strategy Scout run 1, S1-5): buy after the Rule 201 short-sale circuit breaker (-10% from the prior close) on the top-100 list, long only, with -8% and random-stock controls and the 13 stocks as travel; rules committed before the first run |
| run_batch37.py | batch 37 (Strategy Scout run 1, S1-2): Lou, Polk and Skouras's smoothed overnight returns (10-year EWMA of monthly overnight returns) as a slow long/short filter for QQQ's day session, daily bars 1999-2026, SPY as travel; rules committed before the first run |
| run_batch38.py | batch 38 (Strategy Scout run 2, S2-1): "The Architect" (The Ticker, 1911), the prior-day midpoint holds or fails after an open beyond it, QQQ both sides, random-line control, SPY travel; rules committed before the first run |
| run_batch39.py | batch 39 (Strategy Scout run 2, S2-2): "The Architect" (The Ticker, 1911), yesterday's bull or bear day sets today's open-to-close side on QQQ, daily bars 1999-2026, always-long control, SPY travel; rules committed before the first run |
| run_batch40.py | batch 40 (Jose's combination and reversal ideas): weak QQQ lines and their mirror images chosen by a fixed rule on 2016-2022 only, mixed with inverse-volatility weights, judged on 2023-2026 against Card 2 and random picks; members rebuilt by pool_series.py; rules committed before the first run |
| pool_series.py | rebuilds the 131 already-tested QQQ lines trade by trade for batch 40; each must reproduce its printed full-period total and t or it is left out; `python3 pool_series.py` runs the check |
| compare_mix.py | checks that the desk's shadow mix (trader-desk/desk_mix.py, card m-qqq-mix-a) reproduces batch 40's MIX-A member by member and day by day on the research files |
| compare_mix_live.py | replays past days minute by minute and checks that the MIX-A minute watcher (desk_mix.live_events) sees exactly the full-day rule's entries and exits, never earlier |
| permutation_test.py | the shuffle test (gate G5 from 5 Dec 2026): runs the desk's index book on copies of the research days with the 1-minute bars scrambled inside each day (same open, close and daily bars) and gives each card's p-value; `PERM_OUT=` saves runs, `combine` joins them |
| cost_stress.py | the cost stress (gate G6 from 5 Dec 2026): a line must stay positive at 2x commission with 2 cents slippage, and its break-even slippage per share is reported |
| run_batch47.py | batch 47: the three Oxford Strat candidates (Card 46 with a price-channel filter, stretch breakout after wide-range days, Smash Day same day) |
| run_batch48.py | batch 48: order-flow filters from 1-minute bars on Cards 46 and 2 (OF-1..3), Camarilla breakout on 5-minute closes |
| perm_batch48.py | G5 shuffle test for batch 48's OF-2 (the only line that passed G1-G4 and G6) |
| run_batch49.py | batch 49: hourly-open sweep and return to the hour open (scout S6-4) |
| run_batch50.py | batch 50: third-Friday morning short, 09:31 to 12:00 (scout S7-1) |
| run_batch51.py | batch 51: VIX settlement-day morning fade (scout S8-3) |
| run_batch52.py | batch 52: first intraday break of the 52-week high, 13 stocks long (scout S9-4) |
| run_batch53.py | batch 53: morning up, buy the afternoon (1918 rule, scout S10-1) |
| run_batch54.py | batch 54: Card 2 with a pullback entry (fast-alpha overlay, scout S11-1) |
| run_batch55.py | batch 55: intraday double top/bottom limit retest (scout S12-1) |
| run_batch56.py | batch 56: volatility breakout with adaptive k and MA score, same day (scout S13-2) |
| run_batch57.py | batch 57: TTM Squeeze on 5-minute QQQ bars (scout S14-1) |
| barsize_robust.py | the paper lines re-run on 2-, 3- and 5-minute bars (information only) |
| run_batch41.py | batch 41 (Strategy Scout run 2, S2-3): "The Architect" (The Ticker, 1911), a reversal day after a four-day slide, traded next day open to close with a one-point stop, QQQ both sides on daily bars 1999-2026, coin control, SPY travel; rules committed before the first run |
| run_batch42.py | batch 42 (Strategy Scout run 2, S2-4): "The Architect" (The Ticker, 1911), after a three-day run closing at its extreme, fade the next morning's gap to the fill, QQQ both sides on 1-minute bars, unfiltered gap fade as control, SPY travel; rules committed before the first run |
| run_batch43.py | batch 43 (Strategy Scout run 2, S2-5): "The Architect" (The Ticker, 1911), at 1 p.m. below the prior close on a dull midday (volume and range below their 20-day medians), buy QQQ to the close with a stop under the day's low; every-day-below control, SPY travel; rules committed before the first run |
| run_batch44.py | batch 44 (Strategy Scout run 2, S2-6): The Ticker (April 1911), fade a sharp first hour (beyond 1.5 x its 20-day mean move) from 10:30 to the close with a stop past the first hour's extreme, QQQ both sides, coin control, SPY travel; rules committed before the first run |
| run_batch45.py | batch 45 (Strategy Scout run 2, S2-7): Schabacker (1930), a strong last hour on a trendless day carries into the next morning, QQQ both sides 09:31 to 12:00 with a range stop, coin control, SPY travel; rules committed before the first run |
| scout/ | the Strategy Scout (approved by Jose on 5 Dec 2026): `PLAYBOOK.md` (scope, rotation of sources, run steps, labels) and `LEDGER.md` (ideas already tested, places searched, the candidate queue; no performance numbers) |
