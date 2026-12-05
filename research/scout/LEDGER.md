# Strategy Scout ledger

Kept by the scout (see `PLAYBOOK.md`). Ideas, sources and status only: no performance numbers in
git (they stay in the chat and local reports). Status words: NEW (not tested), QUEUED (rules being
written), TESTED (batch and the cause of death or the verdict), NEEDS DATA (what is missing),
OUT OF SCOPE (why).

Next slot of the rotation: **2** (free old books). Runs so far: 1.

## Already tested (do not repeat; a variant counts as new only if its rule is genuinely different)

Passed our gates (as of 5 Dec 2026): Card 2 noise-band momentum on QQQ (the running paper line) and
O1 (noise band with a stop and target, batches 23-24). Card 46 and Mauricio v1 run as shadow/paper
lines.

QQQ / SPY timing and levels:
- Card 2 (Zarattini, Aziz, Barbon noise band), its execution (batch 29), entry-check times and
  weekdays (10), long only, stocks (15, 25), stop/target and scale-out (Mauricio v1/v2), add to
  winners, swing-low trail, Parabolic SAR trail and time stop (32)
- Card 4 VWAP cross (Zarattini, Aziz), Card 41 five closes vs VWAP, Card 40 VWAP rebound, VWAP stretch
  fade (3)
- Opening-range breakouts: 5-minute (3, 6, 8), 15-minute Card 37, first hour Card 38 (Steidlmayer's
  initial balance), Card 36 first-bar bias, Card 46 NR4/NR7/inside-day stretch bands (Crabel) and
  1,080 variants, Card 46C re-entries, failed-breakout fade Card 45, Pat ORB, FVG ORB, Korea first
  hour (18)
- Quiet range then breakout, opening drive, quiet midday breakout (4); 15-minute 20-bar Donchian
  breakout and Gann Monday fade (23)
- Prior-day high/low break (Card 39, batch 9), R-Breaker, Oops, 80-20, Camarilla fade and breakout,
  prior-day extreme in the last hour (19), narrow CPR, Holy Grail ADX/EMA pullback, three lower
  hourly bars, hourly reversal (21)
- Gaps: gap fade and gap-and-go (1), overnight reversal Card 27 (16), early-VIX gap direction and
  volatility-volume-gap fade (23)
- Intraday momentum (first half-hour predicts the last), hedging-demand momentum, leveraged-ETF close
  (1, 11), China last-hour momentum (18), same half-hour seasonality (14), lunch reversal Card 43,
  third-Friday short Card 42 (17)
- Breadth of the big five / big ten as a signal and a filter (5, 6, 7, 10, 13); QQQ vs SPY / IWM /
  DIA relative-move follow and reversal (21, 22, 31)
- Calendar and events: Fed-day reversal, Fed-morning drift, pre-holiday, calendar days (2, 10),
  month-end pension rebalancing (26), earnings-cluster days (27), the morning after a giant reports
  (28), FOMC cycle (30)
- Filters on Cards 2/46: VIX (1), 200/50-day trend (3), 12 pre-entry conditions, walk-forward
  learners (no filter earned a place)
- Wilder's Volatility System and Parabolic SAR with DMI, 5- and 30-minute (34)
- Monday-afternoon reversal traded on Tuesday, QQQ and stocks (35)
- Smoothed past overnight returns as a slow day-session filter (Lou, Polk and Skouras) (37)
- Buying after the Rule 201 short-sale circuit breaker (-10% from the prior close) (36)
- Order-flow and pattern ideas tested on bars: volume-profile models (Fabio), CRT 3-candle, SMC change
  of character with FVG

Stocks (long only, no-hindsight list unless noted):
- Card 3 stocks in play (full Nasdaq), Card 8, low-beta basket, Card 28 end-of-day losers, Card 44
  gap-up continuation, Card 39 prior-day high, fade extreme drops, half-hour pattern
- Tug of war, intraday betting against beta, residual reversal, 1-minute shock reversal (20, 13
  stocks)
- Earnings-day 30-minute opening-range break with filters; anchored-VWAP pullback after an earnings
  gap (33); Card 2 / Mauricio v1 / O1 on stocks (25); NVDA cards

## Places already searched

- 526 changed copies of Jake's project on GitHub (about 10 with real research)
- Four "look everywhere" sweeps (batches 19-21): academic summaries, Chinese and Korean sources, a
  German traders' magazine, practitioner blogs
- Instinct's research files (batches 23, 26-28): papers read outside this environment
- Classic traders (report of 5 Dec 2026): Gutenberg and Internet Archive texts of Lefevre
  (Reminiscences), Selden, Wyckoff 1910/1922/course, Hamilton, Nelson (Dow), Gann, Gibson; Wilder
  1978; Bollinger's methods pages; Crabel, Williams, Raschke and Connors, Fisher, Velez, Haggerty,
  Brooks, Shannon, Aziz (summaries); the academic record on technical rules after costs
- MIT 18.S096 (Fall 2013) lecture summaries from Instinct: math background, no entry rules
- Scout run 1 (slot 1, 5 Dec 2026): web search of intraday return-predictability papers 2022-2026
  (momentum, auctions, overnight vs day, 0DTE, time of day, macro release days, factor zoo, opening
  volume, Rule 201, Monday effects, off-exchange flow); hosts seen: RePEc/IDEAS, MDPI, FMG/LSE, AFA,
  OFR, NY Fed. No full text read (www3.nd.edu, fmg.ac.uk and personal.lse.ac.uk refused here)

Blocked here (use Instinct for these): SSRN, NBER, arXiv, Quantpedia, TradingView, Reddit,
substack, concretumgroup, alphatrends, bearbulltraders, luxalgo, turtletrader, trendfollowing.com,
www3.nd.edu, fmg.ac.uk, personal.lse.ac.uk; alphaarchitect.com did not resolve.

## Candidate queue (NEW unless marked)

From the classic-traders report (rule numbers are that report's):
- #18 Oscillators on QQQ 5-minute: Williams %R(10) and RSI(14) failure swings (one clean test)
- #21 20-day Turtle Soup (Raschke and Connors): stocks long, QQQ both sides
- #7 Livermore's round-number all-time-high cross, stocks (rare: power check first)
- #28 Haggerty Trap Door, first-hour 0.618 pullback (NEEDS DATA for the faithful version: NYSE TICK;
  a VWAP stand-in is possible)
- #3 Wyckoff "drive down" buy: pullback lasting as long as the last one on falling volume, 1-minute
- #24 Aziz VWAP pullback in a stock in play (long, gap >= 2% or relative volume >= 2)
- #25 VWAP + 9/20 EMA pullback; Velez Pristine buy; Brooks High 2 (one family)
- #20 Bollinger Method II (%b > 0.8 and MFI(10) > 80)
- #38 Climax exit on Card 2 or Card 46 (session-high volume bar after +2R)
- #39 Wilder ADXR(14) < 20 as a skip-day filter on Card 2 / Card 46
- #9 Dow 3/8 retracement entry (weak: built for daily swings)
- #8 Selden non-response to news on CPI and jobs days (NEEDS DATA: consensus forecasts)
- #31 Arms TRIN filter (NEEDS DATA: NYSE breadth)
- #32 Houtkin SOES / Level 2 (OUT OF SCOPE: needs Level 2, and the stale-quote edge is gone)

From the MIT 18.S096 lectures (Judgment: our own translations; the course gives no trading rules):
- GARCH(1,1) volatility forecast in place of Card 2's 14-day average move (a separate Card 2 variant)
- Volume clock: Card 2's checks at fixed shares of the day's expected volume instead of every
  30 minutes (lecture 9's subordinated "volume time")
- Kelly / half-Kelly sizing for the live account (sizing, not an entry; for Jose and Major later)
- Kalman-filtered trend (lecture 12) as a QQQ trend signal (expect the same fate as moving averages)

From scout run 1 (slot 1, academic papers; sources Reported from abstracts and snippets, our rules
Judgment):
- S1-1 Monday-afternoon reversal (Pigorsch and Schaefer, Finance Research Letters 2024; Ulku and
  Andonov, Quantitative Finance 2016): QQQ both sides and stocks long on Tuesday. TESTED (batch 35):
  QQQ D2 weak (2023+ negative), 13 stocks D2 weak (negative at 2 cents), top-100 D3. Cause of death:
  no reliable Tuesday reversal after 2023, and the paper's afternoon-versus-morning split did not
  show in our data
- S1-2 Smoothed past overnight market returns reverse in the day session (Lou, Polk and Skouras,
  working paper 2026, FMG DP961): QQQ both sides, day session. Definition read by Instinct
  (Verified by Instinct): EWMA of monthly log overnight returns, lambda 1/121, quarterly horizon only;
  no same-day rule in the paper. TESTED (batch 37, as a slow long/short filter on the day session):
  D3. Cause of death: the signal sat on "short" for almost all of 2013-2026 while QQQ's day session
  kept rising; the paper's effect is a next-quarter forecast, not a daily one
- S1-3 Opening-volume share (IVU) as a filter on last-half-hour momentum (Int. J. Financial Studies
  14(2):47, 2026, CSI 300): QQQ. NEW. Definition read by Instinct (Verified by Instinct): IVU = volume
  of the first 30 minutes / volume of the first seven 30-minute intervals of the same day; low IVU
  means stronger last-half-hour momentum
- S1-4 Pre-lunch return predicting the last 30 minutes on "boring" days, and post-Fed days (Zhang and
  Hua, Risks 12(11):180, 2024): QQQ. NEW. Read by Instinct (Verified by Instinct): positive momentum;
  a boring day has a previous overnight return below the median (full-sample median in the paper: we
  would use an expanding median); the exact pre-lunch window is not yet pinned down
- S1-5 Buy after a Rule 201 short-sale circuit breaker trigger at -10% (Barardehi, Bird, Karolyi and
  Ruchti, Management Science 2025): stocks long. TESTED (batch 36): D3. Cause of death: on the top-100
  list a stock that has fallen 10% keeps falling into the close (mostly the morning triggers), no
  better than buying at -8%, and far worse than a random stock bought at the same moment; on the 13
  mega caps it was small and weak
- S1-6 ISM pre-announcement drift, the 09:30-09:54 leg (Hu, Pan, Wang and Zhu, Journal of Financial
  Economics; year not confirmed): QQQ long. NEEDS DATA (a list of ISM release dates; minor)
- S1-7 Last-half-hour momentum only on days with "discrete" information (Li, Sakkas and Urquhart,
  Journal of Financial Markets 2022): QQQ. NEW (filter variant of batch 1 A)
- S1-8 Factor-zoo intraday market timing (Aleti, Bollerslev and Siggaard, Management Science 2025).
  NEEDS DATA (intraday factor returns for the whole cross-section)
- S1-9 Option order imbalance in the first 10 minutes (Kang, Kang and Lee, Journal of Futures
  Markets 2022). NEEDS DATA (signed intraday index-option trades)
- S1-10 Off-exchange order-flow reversal after the opening auction (AFA-hosted paper, title not
  found): stocks long. NEEDS DATA (daily off-exchange buy/sell imbalance by stock)
Skipped as already tested: end-of-day reversal (Card 28), Haendler et al. 2025 periodicity (half-hour
seasonality), Baule, Schlie and Zhou 2025 (residual and shock reversal), Iwanaga and Sakemoto (Card 27),
Barbon, Zarattini and Aziz (Card 2). Out of scope: overnight-drift holds and multi-day holds.
