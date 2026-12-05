# Strategy Scout ledger

Kept by the scout (see `PLAYBOOK.md`). Ideas, sources and status only: no performance numbers in
git (they stay in the chat and local reports). Status words: NEW (not tested), QUEUED (rules being
written), TESTED (batch and the cause of death or the verdict), NEEDS DATA (what is missing),
OUT OF SCOPE (why).

Next slot of the rotation: **1** (academic papers). Runs so far: 0.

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

Blocked here (use Instinct for these): SSRN, NBER, arXiv, Quantpedia, TradingView, Reddit,
substack, concretumgroup, alphatrends, bearbulltraders, luxalgo, turtletrader, trendfollowing.com.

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
