# Strategy Scout ledger

Kept by the scout (see `PLAYBOOK.md`). Ideas, sources and status only: no performance numbers in
git (they stay in the chat and local reports). Status words: NEW (not tested), QUEUED (rules being
written), TESTED (batch and the cause of death or the verdict), NEEDS DATA (what is missing),
OUT OF SCOPE (why).

Next slot of the rotation: **3** (fourth lap). Runs so far: 26.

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
- Prior-day midpoint holds or fails after an open beyond it (The Architect, 1911) (38)
- Bull or bear day persists into the next session (The Architect, 1911) (39)
- Reversal day after a four-day slide, next day open to close (The Architect, 1911) (41)
- Gap fade after a three-day run closing at its extreme (The Architect, 1911) (42)
- One o'clock, below yesterday's close and dull: buy (The Architect, 1911) (43)
- Fade a sharp first hour from 10:30 to the close (The Ticker, 1911) (44)
- Strong last hour on a trendless day carries into the next morning (Schabacker 1930) (45)
- QQQ gap-failure short at 10:00; 15-minute ORB pullback entry at the volume-profile level; big-cap
  lead-lag catch-up on 13 stocks (46)
- Oxford Strat ports: Card 46 with an N-day price-channel filter, stretch breakout after wide-range
  days, Larry Williams' Smash Day same day on QQQ (47)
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
- Scout run 2 (slot 2, 5 Dec 2026): The Ticker / Magazine of Wall Street, about 170 issues (Nov 1907-
  Dec 1912, Jan-Apr 1913, 1914-1915, Jan 1919-Sep 1920, Mar-Jun 1925, Oct 1927-Apr 1928) and its 46
  volume indexes 1907-1931; Schabacker 1930 (ch. 20-21); Dice 1926; keyword reads of Pratt, Van
  Antwerp, Meeker, Huebner, Carret, Van Riper, Keyes, Scientific Stock Speculation, Osborne, Bean,
  Scribner Browne, C. W. Morgan, Watts; Gutenberg: Butler 1922, Harper 1926, Brandenburg 1901. Not
  read: The Ticker 1916-1918, late 1920-1924, 1926-1927, 1928-1930 issues. archive.org page images
  and download links are refused here (only /stream/ text works), so 1911 fractions are OCR uncertain

- Scout run 3 (slot 3, 5 Dec 2026): web search snippets of Quantified Strategies (site, Substack, X
  thread), CXO Advisory, QuantRocket, Price Action Lab, Robot Wealth, TradingMarkets/Connors,
  Quantocracy, Jonathan Kinlay, QuantConnect forum, layquant, backtest.substack, Wealth-Lab. Page reads
  refused here (host did not resolve): quantifiedstrategies.com, robotwealth.com, quantconnect.com. Not
  reached: QuantStart, Allocate Smartly, CSS Analytics, Hanno, Return Sources, Relative Value Arb,
  Factor Research

- Scout run 4 (slot 4, 5 Dec 2026): GitHub repository search (intraday QQQ/SPY, zarattini, opening
  range, intraday reversal/seasonality/anomaly, crabel, raschke, red to green, power hour, last 30
  minutes, first hour, lead lag, day trading rules); about 35 repos read (README and rule files only).
  Refused here: github.com/topics pages and GitHub code search (needs sign-in)

- Scout run 5 (slot 5, 5 Dec 2026): web search snippets of Japanese (Osaka U., Nihon U., NDL, kabu.com,
  matsui, monex, Hitotsubashi), Chinese (TEDE, SJTU, CFRI, RePEc), Taiwanese (NTU, NCCU, NYCU, NCKU,
  TKU theses, wantgoo, histock, cnyes), Indian (marketcalls, Angel One, Kotak, Groww, TradingQnA,
  QuantInsti, IIMA, MPRA), Brazilian (Awake Trader, InfoMoney, Toro, UFMG), German (kagels-trading,
  stock3, lynxbroker, Unger), French (ProRealCode, Boursorama) and Spanish (Estrategias de Inversion,
  university repositories) sources. Refused here: awaketrader.com, jstage.jst.go.jp

- Scout run 6 (slot 6, 5 Dec 2026): web search snippets of futures day-trader material: futures.io /
  NexusFi, edgeful (blog, help center), nqstats-based scripts, Tradeify and MetroTrade market-profile
  pages, Kevin Davey, Build Alpha, Tomas Nesnidal, Automated Trading Strategies, Algorithmic Futures,
  Rogue Quant, Serious Alpha, NinjaTrader blog and forum, Optimus Futures, StoneX, CME Group education,
  Elite Trader journals. Refused here (host did not resolve): nexusfi.com, edgeful.com, tradeify.co,
  metrotrade.com, prorealcode.com

- Scout run 7 (slot 7, 6 Dec 2026): web search snippets of AFA/ASSA 2024-2026, WFA, EFA/EFMA, FMA, SFS
  Cavalcade, MFA, NFA, CICF, Paris December Finance Meeting programs, Fed Board FEDS/IFDP and Notes, NY
  Fed staff reports and Liberty Street, St. Louis Fed and ECB working papers, university seminar pages.
  Refused here: aeaweb.org, efmaefm.org, mfa.memberclicks.net, editorialexpress.com, newyorkfed.org,
  fernuni-hagen.de

- Scout run 8 (slot 8, 6 Dec 2026): web search snippets of Nasdaq Economic Research and nasdaqtrader
  cross FAQs, NYSE data insights, Databento docs, Alpaca blog, IBKR Traders' Insight, Cboe Insights and
  VIX FAQ, SpotGamma, SqueezeMetrics, FlashAlpha, MenthorQ, Goldman buyback-desk and Nomura vol-control
  press coverage, CME OpenMarkets, FTSE Russell, ChartingLens, Quantified Strategies, QuantConnect.
  Refused here: www.nasdaq.com, www.nyse.com, databento.com, www.interactivebrokers.com,
  support.spotgamma.com, squeezemetrics.com, www.home.saxo, www.cmegroup.com

- Scout run 9 (slot 1, second lap, 6 Dec 2026): about 30 web searches aimed at JF, JFE, RFS, JFQA,
  Review of Finance, J. Financial Markets, JBF, FAJ, JPM, Quantitative Finance, J. Futures Markets,
  J. Financial Research, JOIM, Finance Research Letters, Management Science (snippets only). Refused
  here: www.alexandria.unisg.ch, afajof.org, studylib.net, eprints.soton.ac.uk, ideas.repec.org

- Scout run 10 (slot 2, second lap, 6 Dec 2026): The Magazine of Wall Street issues lap 1 skipped (1916-
  1918, late 1920, 1921-1924, 1926-Sep 1927, May 1928-1930; about 310 issues and the 1916-1931 indexes,
  archive.org, keyword search and full reads of the hits); Bond, Stock Movements and Speculation (1930,
  chapters IX-X); Bond, Stock Prices (1911); Cowen (1922); Selden, Machinery of Wall Street (1917);
  Schabacker (1930, chapters 23-25). Skipped: an archive.org "Day Trader's Bible 1919" file (a
  1999-2001 copyrighted edition); Neill 1931 and the Wyckoff course (not public domain yet)

- Scout run 11 (slot 3, second lap, 6 Dec 2026): about 45 web searches (snippets only) of QuantStart,
  Allocate Smartly, CSS Analytics, Hanno, Return Sources, Relative Value Arb, Factor Research, Alvarez
  Quant Trading, Concretum Group (site, Substack, recaps May-Oct 2026), Quantpedia 2026, Quantified
  Strategies, QuantSeeker, setup4alpha, algotr, Automated Trading Strategies, OnlyQuants, layquant,
  risk.net, CXO, TradingView open-type scripts. Refused here (host did not resolve):
  quantifiedstrategies.substack.com, www.quantstart.com. No intraday material found at Alvarez, CSS
  Analytics, Hanno, Return Sources, Relative Value Arb, Factor Research, Allocate Smartly. P3-3 and
  P3-6: rules still not found (one snippet places "cover after 12:55" under P3-1, so P3-3's exit note
  may be misattributed; Reported)

- Scout run 12 (slot 4, second lap, 7 Dec 2026): 48 GitHub repository searches not used in run 4
  (intraday seasonality QQQ, NQ/MNQ/ES futures strategy, VWAP bands, gap and go, opening drive, initial
  balance, market profile, TPO, anchored VWAP, noise area, time of day, end of day drift, mean
  reversion, pre-registered, gap fill, first candle, stocks in play, naked POC, London session NQ and
  others); about 40 repos read (README and docs text only, from raw.githubusercontent.com; no .py,
  .ipynb or .pine file read, nothing cloned or run). Refused here: the GitHub API readme/contents
  endpoints for repos outside this session (HTTP 403). Most useful: chahatpatel2003/nqgc-research,
  Satihsh/nexa-research-lab (multi-test research ledgers)

- Scout run 13 (slot 5, second lap, 7 Dec 2026): about 45 web searches (snippets only) of Korean (KCI,
  koreascience, KAIST, naver research, volatility-breakout study notes), Russian (smart-lab, habr),
  Polish (strefainwestorow, Alior, Parkiet, Folia Oeconomica Stetinensia), Italian (ProRealCode,
  money.it, Milano Finanza, Bologna), Swedish (KTH, Umea, CBS, GU), Dutch (AEX), Turkish (BIST 30,
  DergiPark), Vietnamese (VN30), Hong Kong (PolyU HSI futures, HKEX), Australian (Ho, Lv and Schultz
  2021) and Chinese futures (BigQuant, wtpy, TqSdk, broker PDFs) sources. Refused here (host did not
  resolve): habr.com, smart-lab.ru, strefainwestorow.pl, sangmandu.gitbook.io, www.math.kth.se

- Scout run 14 (slot 6, second lap, 7 Dec 2026): web search snippets of Raschke (Taylor cycle, the Anti,
  Momentum Pinball), Fisher ACD (LuxAlgo, TradingView, Elite Trader, ForexFactory), ShadowTrader, Crabel
  (S&C listings, Oxford Strat), Carter (Squeeze, gap play, 3:52, HOLP), Cooper, Topstep, Apex, Lucid, AMP,
  Tradovate, Trader Dale, Al Brooks, QuantVue, Tradezella, Trader's Second Brain, TradingView NQ
  scripts. Page read: oxfordstrat.com only. Refused here (host did not resolve): futures.stonex.com,
  therighttrader.com, teamlbr.blogspot.com, traderssecondbrain.com, www.tradezella.com,
  www.whselfinvest.de, www.oreilly.com, www.shadowtrader.net

- Scout run 15 (slot 7, second lap, 7 Dec 2026): about 35 web searches (snippets only) of the
  Microstructure Exchange, SoFiE 2026, Stern/Salomon Microstructure (Dec 2026), NBER SI 2026 Financial
  Market Structure, CFM-Imperial, SAFE and Bundesbank Eltville, Toulouse, Vieco, FinEML 2026, CFEA, NFA
  2026, AFBC 2026, Asian FA, China International Risk Forum, NYU VRI/VINS, Q-Group 2026, Inquire
  Europe/UK, FAJ 2026, plus topic sweeps (0DTE, closing auctions, Treasury auctions, FOMC press
  conferences, index concentration). Most 2026 paper lists not published or not found. Refused here
  (host did not resolve): pages.stern.nyu.edu, www.nber.org, vieco2026.univie.ac.at, www.tse-fr.eu,
  safe-frankfurt.de, fba.um.edu.mo

- Scout run 16 (slot 8 second lap, 7 Dec 2026): web search snippets of Virtu Close Watch, Citadel
  Securities insights, BMLL, IEX, SSGA "Closing time", NYSE closing-auction notes, Nasdaq rebalance and
  leveraged-ETF articles, Cboe 0DTE and auction specs, Bloomberg coverage, Finalto, Alpha Architect,
  SentimenTrader, CXO Advisory, Seasonax, MarketChameleon, tastylive, Investing.com and Seeking Alpha
  settlement-day pieces, JPMorgan insights, CTA-level press coverage, Northern Trust and Dimensional
  rebalance notes, LSEG index reconstitution, Schaeffer's, etf.com. Refused here (host did not
  resolve): www.citadelsecurities.com, www.virtu.com, www.finalto.com, www.bloombergquint.com

- Scout run 17 (slot 1 third lap, 8 Dec 2026): about 45 web searches (snippets and abstracts) of
  2025-2026 work: SSRN listings, arXiv q-fin, RePEc, MDPI, J. Futures Markets, Finance Research Letters,
  J. Financial Markets, Management Science, JF/RFS/JFQA listings, AFA/AEA 2025 programs, university
  and Fed working papers, OptionMetrics, Alpha Architect, risk.net, Advisor Perspectives, thesis
  repositories. Refused here (host did not resolve): www.mdpi.com, arxiv.org, www.spglobal.com,
  ideas.repec.org, econpapers.repec.org

- Scout run 18 (slot 2 third lap, 8 Dec 2026): archive.org periodicals read by keyword in their OCR
  text: The Financial World (1902-1930), The Annalist (1913-1930), Forbes (1917-1930); about 37 older
  books read in full (among them Prill 1917, Boardman 1908, McLean 1902, Medbery, Clews, Fowler,
  Lefevre 1925, Van Strum 1927); Project Gutenberg catalogue (nothing new). Not on archive.org: Hoyle
  1898, "Fourteen Methods", "Studies in Stock Speculation", "The Art of Tape Reading". archive.org
  full-text search service returned HTTP 400

- Scout run 19 (slot 3 third lap, 8 Dec 2026): web search snippets (no page opened) of Quantitativo,
  Algomatic Trading, Robot Wealth, Build Alpha, PyQuant News, Kevin Davey, Quant Science, Relative
  Value Arbitrage, Return Sources, Connors Research, Setup Alpha, Ernest Chan's blog, financialnoob,
  mikelhsia, QuantRocket, IBKR Campus, StrategyQuant, Unger Academy, MQL5, Longport, Project Kintoun,
  S&C Traders' Tips, Medium, SentimenTrader. Refused here: www.quantitativo.com, daytradingtoolkit.com,
  mrjerm.github.io, mypivots.com, epchan.blogspot.com, www.quantrocket.com, mikelhsia.github.io,
  www.mql5.com, www.tradesviz.com, longportapp.cn, strategyquant.com, www.smartquant.com

- Scout run 20 (slot 4 third lap, 8 Dec 2026): 36 GitHub repository searches and 8 code searches
  (terms not used in runs 4 and 12), about 27 repos' README and spec text read; no code read or run.
  Left alone: siusunsun/NQ-on-IB (publishes a server address and an ssh sync command)
- Scout run 21 (slot 5 third lap, 8 Dec 2026): about 55 native-language web searches (snippets only;
  ameblo.jp and editorial.fxstreet.com did not resolve): Turkish VIOP, Vietnamese VN30F, Japanese (JPX,
  All About, Monex, Rakuten, a Nikkei futures thesis), Chinese (broker PDFs, FMZ, BigQuant, qteasy), Hong
  Kong HSI, Taiwan (opening-pattern pages and theses), Korean (koreascience, VKOSPI), Spanish (university
  repositories, rankia), Brazilian (repositories, TradingView BR, Awake Trader), Indian (AlgoTest,
  unofficed), Russian (smart-lab, Gerchik scripts), Polish (strefainwestorow, parkiet, AGH), Thai,
  Indonesian, Hebrew, Swiss, Dutch (IG NL), Scandinavian theses (Lund, CBS, NHH, NMBU)
- Scout run 22 (slot 6 third lap, 9 Dec 2026): web search snippets only: DeMark (Symbolik, Wickra docs,
  Perl, Kaabar), Elite Trader (Collins Odds Czar journals, ES and NQ system threads), Topstep,
  Earn2Trade, TakeProfitTrader, Apex, damnpropfirms, MrTopStep, Better System Trader and Chat With
  Traders show notes, NQ statistics scripts (Noon Curve, AM TBR, TBR Stats+, NQ IB Odds, Range
  Probability, 9 AM hour bias), PyneSys Myth Busting (E01, E02, E04, E05, E07), Angell, Bernstein, Bill
  Williams, Pruitt and Hill, Pesavento, Kaufman, McNutt, CXO (10:00 releases, ISM, FOMC minutes),
  Almanac press coverage (Advisor Perspectives, CNBC, Benzinga, Yahoo), Linnsoft, emini-watch,
  esanalysis, mypivots, TradingMarkets, edgeful, NinjaTrader and Sierra Chart forums, Optimus, StoneX,
  CME pages; www.cqg.com and help.symbolik.com did not resolve
- Scout run 23 (slot 7 third lap, 9 Dec 2026): about 85 web searches (snippets only): AFA/ASSA 2027, FMA
  2026, EFA 2026, WFA 2026, SFS Cavalcade 2026, FIRS 2026, FEBS 2026, SFA 2026, AFBC 2026 programs; JF,
  RFS, JFE, JFQA, JFM, JBF, JEF, FAJ, Review of Finance, Management Science, JBFA, J. Futures Markets
  forthcoming lists; Fed FEDS and Notes, Liberty Street, Cleveland and SF Fed, BIS, ECB, Banque de France,
  Bank of England, Bank of Canada, SEC DERA, OFR; RePEc 2026 microstructure lists; Quantpedia Awards 2025
  and 2026. Did not resolve: www.aeaweb.org, afajof.org, fbf.eui.eu, firsociety.org, www.monash.edu; EFA
  2026 and SFS Cavalcade 2026 programs behind a login
- Scout run 24 (slot 8 third lap, 9 Dec 2026): web search snippets of NYSE, Euronext, Cboe, BMLL, IEX, MEMX,
  Nasdaq Trader, Citadel Securities, tastylive, Bespoke, StoneX/FOREX.com, TradeStation, MarketChameleon,
  Polygon/Massive, Intrinio, Tiingo, Barchart, Koyfin, Unusual Whales, BNY iFlow, S&P DJI risk-control
  pages, Reuters/Kitco/Nomura vol-control coverage, Resonanz, Convex, Risk.net, Dimensional, SEC DERA;
  nothing intraday from Man, AQR, Two Sigma, FactSet, Bloomberg Intelligence, Schwab, Morgan Stanley or
  E*TRADE. Did not resolve: www.forex.com, www.tastylive.com, resonanzcapital.com, spglobal.com,
  www.stonex.com
- Scout run 25 (slot 1 fourth lap, 9 Dec 2026): about 55 web searches (snippets only) of ScienceDirect
  (FRL, JFM, JBF, NAJEF 2026), Wiley J. Futures Markets, Springer and T&F listings, JFQA accepted
  manuscripts, CFR Cologne, HEC Montreal, Fed and NY Fed pages, index methodologies, new topic terms.
  Did not resolve: hstalks.com, onlinelibrary.wiley.com, link.springer.com

- Scout run 26 (slot 2 fourth lap, 9 Dec 2026): The Magazine of Wall Street issues no lap had read
  (May-Dec 1913, Jan-Feb 1925 with the 21 Feb 1925 supplement, Jul-Dec 1925; keyword scan, gap closed);
  about 45 further archive.org books 1850-1930 (among them Nelson 1907, Smith 1917, Brace 1913, Babson
  1914, USDA 1927 wheat scalper study): no new mechanical intraday rules; Project Gutenberg catalogue
  (nothing new); archive.org full-text search now works (about 20 phrase searches, hits mostly daily
  market columns). Skipped: a Gann course compilation of unclear copyright (its idea is the IBS family,
  S20-4). Refused here: Google Books, FRASER, Chronicling America, loc.gov, HathiTrust (403)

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

From scout run 2 (slot 2, old books and The Ticker; rules read in the scanned texts, Verified by the
helper; fractions in 1911 texts OCR uncertain; our rules Judgment):
- S2-1 Prior-day midpoint holds or fails, with a mirrored target ("The Architect", The Ticker, Oct and
  Nov 1911): QQQ both sides, stocks long. TESTED (batch 38): D3. Cause of death: after an open beyond
  the prior-day midpoint, the midpoint usually breaks instead of holding (the hold trade lost clearly,
  far worse than random lines near it), and trading the break to the mirrored target lost too; every
  threshold in the light sweep lost; the long legs on the 13 stocks lost
- S2-2 A bull or bear day persists into the next session, open to close (Architect, Jan and Oct 1911;
  Bower, Sept 1911): QQQ both sides, stocks long; daily bars back to 1999. TESTED (batch 39): D3.
  Cause of death: day types do not persist in QQQ or SPY (1999-2026); if anything they reverse a
  little, but that fade is weak, dies at 2 cents and is flat since 2023
- S2-3 Reversal day after a four- to five-day slide, buy at the next open (Architect, Oct 1911):
  TESTED (batch 41): D3. Cause of death: the reversal day does not lead to a good next day in QQQ or
  SPY (1999-2026); the long side lost, the short side was flat, and no variant (stop, closes, five
  days, three-day hold, 13 stocks) helped
- S2-4 Three-day run closing at its extreme, then a gap the same way: fade the gap (Architect, Oct
  1911; Tubbs 1913 as quoted in 1914, Reported): TESTED (batch 42): D3. Cause of death: the filter
  leaves few trades (86 in eleven years) and they are about flat; the unfiltered gap fade loses too;
  Tubbs's last-hour bulge, bigger gaps and the literal long rule did not help
- S2-5 At 1 p.m., below yesterday's close and a dull session: buy (Architect, Oct 1911): QQQ and stocks
  long. TESTED (batch 43): D3. Cause of death: buying a quiet weak afternoon loses about as much per
  trade as buying every weak afternoon; neither the volume nor the range test helps, and the 13 stocks
  lost too
- S2-6 Fade the first hour from 10:30 to the close (unsigned, The Ticker, Apr 1911): TESTED (batch 44,
  sharp first hours only; batch 18 I2 had already shown that following the first hour every day was
  weakly positive): D3. Cause of death: a sharp first hour tends to continue, not reverse, so the fade
  loses on both legs; the mirror (follow it) was positive but below t 3 (post-hoc, not proposed)
- S2-7 A strong last hour on a trendless day carries into the next morning (Schabacker 1930,
  pp. 526-528): TESTED (batch 45): D3. Cause of death: yesterday's strong last hour says nothing about
  this morning in QQQ, SPY or the 13 stocks (all near zero, no better than a coin); the Architect's
  contrary "closed at the bottom, rally next day" was flat too
- S2-8 After a long weekend, short from 10:30 if the pre-holiday session closed strong (Schabacker
  1930, pp. 524-526): NEW (few events)
- S2-9 Volume above versus below the day's midpoint, traded the next day, signal days Monday to
  Wednesday only (Architect, "Belt Line Rules", Nov 1911): NEW
- S2-10 The old fixed-clock "tides of the day" (Schabacker 1930, p. 528; Dice 1926, pp. 194-195): NEW
  (low prior: Schabacker doubted it himself)
- Card 46 variant idea (not a change to Card 46): an "open equals close" day as an extra setup day
  (Architect, Oct 1911). NEW
Seen and skipped as close to tested items: the 11 o'clock check (Card 2 check times), the small-gap
scalp (gap fade), Wyckoff's hourly cycle (queue #3), last-15-minute tight stops (batch 32), buying the
open after bad news (gap fade, fade extreme drops). Out of scope: "A Successful Scalper" (overnight).
Humphrey Neill 1931: not public domain until January 2027.

From scout run 3 (slot 3, practitioner sites, 5 Dec 2026). Rules come from search snippets only (no
page could be read here), so each needs a page read before it is coded:
- P3-1 QQQ morning gap failure short (Quantified Strategies, x.com/QuantifiedStrat thread and
  quantifiedstrategies.substack.com/p/gap-trading-strategies): prior day up, open 0.20% or more above
  yesterday's close, bearish 09:35 bar; at 10:00 the close is at or below the open and within 0.20% of
  yesterday's close; short the next bar. Exit not seen (sister rules exit at the close). TESTED (batch
  46): D2 near miss. Beat its control and held on SPY, but too few trades for t >= 3 and flat after 2022
- P3-2 QQQ strong trend day after a weak session (same thread): prior close-to-close -0.30% or worse,
  gap +0.50% or more; at 15:00 price 0.50% or more above the open and in the top 30% of the day's range;
  buy the next 5-minute bar, exit at the close. NEW filters on the tested late-day momentum (batches 1,
  11); few trades expected
- P3-3 QQQ late reversal short (same thread and .../p/mean-reversion-trading-strategies): prior day up,
  gap 0.20% or more, cover after 12:55. Entry signal not seen. NEEDS DATA (the page)
- P3-4 First-hour high/low touch fade (CXO Advisory 2023, cxoadvisory.com/technical-trading/use-first-
  hour-high-low-to-guide-spy-rest-of-day-trading): from 10:31 short a touch of the first-hour high or
  buy a touch of its low, close at 16:00. NEW (first-touch fade, not Card 38 or Card 45); batch 44
  argues against it
- P3-5 Gap down of 0.20 x ATR(20) or more: buy the open, sell 60 minutes later, variant with yesterday's
  RSI(5) above 70 (Quantified Strategies, NQ futures, .../p/day-trading-strategies). Mostly the tested
  gap fade; only the RSI filter is new. Low priority
- P3-6 SPY early-afternoon momentum into the close, three conditions at 13:15 (Quantified Strategies,
  .../p/an-intraday-strategy-with-28-years). Thresholds paywalled. NEEDS DATA (the rules)
Paywalled, rules unknown: QQQ Oversold Day Reversal, "A Rare Day Trading Strategy for the Short Side"
(QQQ), QQQ Collapse #13. Seen and skipped as tested: the QQQ VWAP rebound (Card 40), third-Friday short
(Card 42), three lower hourly bars (batch 21), QuantRocket trend day (leveraged-ETF close), ORB write-ups.

From scout run 4 (slot 4, public GitHub repositories, 5 Dec 2026; README and rule files read, no code
run):
- P4-1 Big-cap lead-lag catch-up (github.com/AldoEZ/nasdaq100-lead-lag-backtest, configs/strategy.yaml):
  same-sector pairs by 60-day correlation, leader is the larger company; buy the follower when the
  leader is above its 15-bar SMA x 1.006 and the follower still below its SMA x 1.002; exit when the
  leader falls back below its SMA or at the close. TESTED (batch 46, 13 stocks, 20 same-sector pairs,
  leader by dollar volume): D3 FAIL, a small loss after costs in both periods; it only lost less than
  random entry times
- P4-2 QQQ 1-minute MACD(12,26,9) histogram turns positive with RSI(14) above 50 and volume above 1.5x
  its 20-minute average, long only, 10:00-15:00, at most 3 a day; R = max(2 ATR, 0.1% of price), stop
  -1R, target +1.8R, also out on RSI below 40/45, after 180 minutes or at 15:55
  (github.com/richard00ai-ui/qqq-intraday-momentum-strategy). NEW as a rule; the repo itself reports
  every version lost money, so low priority
- P4-3 15-minute opening-range break, then a limit entry on the pullback to a volume-profile level
  (VAH long, POC short), stop at the far range edge, target 1R, 09:46-15:40
  (github.com/dws-data/nas-orb-backtester, docs/NQ_ORB_15m_backtest_analysis_final.md; NQ). NEW entry on
  the tested ORB; break threshold base and value-area percent not stated. TESTED (batch 46): D3 FAIL,
  lost money on QQQ, SPY and the 13 stocks, and did worse than buying the break itself
- P4-4 Opening drive (first 30 minutes at least 0.2x prior-day ATR), then three 15-minute bars inside
  0.25x ATR, enter on a close beyond the box with the drive, stop at the far side, target 2x, flat at
  the close (github.com/aprameyak/spy-algo, docs/approaches/trend_pullback.md). Combination of the tested
  opening drive and quiet-range breakout; low priority
- P4-5 Morning sell-off capitulation buy: on a weak pre-market, a volume-climax bar at the session low
  between 09:30 and 11:00, buy when price closes back above that bar, ATR stop and trail, out at 15:55
  (github.com/a5jiao/chasing-alpha, README; strategy.py not read). Near the tested extreme-drop fade;
  low priority
- P4-6 Dual Thrust (github.com/je-suis-tm/quant-trading; QuantConnect Lean VIXDualThrustAlpha): range =
  max(HH-LC, HC-LL) over 5 days, lines at open +/- 0.5x range, stop and reverse, flat at the close.
  Range-measure variant of Card 46 (sister of the tested R-Breaker), not a new card
- P4-7 Silver Bullet sweep reversal (github.com/hindsight-finance/Silver-Bullet-AM-Session, strategy.md).
  Mostly renamed (Card 45, SMC/FVG, Turtle Soup); NEEDS DATA (09:00 pre-market bars)
- Lead outside GitHub (snippet only): Momentum Pinball (Raschke and Connors), RSI(3) of the daily change
  below 30, buy a break of the next day's first-hour high, stop at the first-hour low; a same-day
  version would be NEW
Skipped as tested: opening-volume ORB filter (LudwigJMarx/quant-research), NVDA-QQQ spread z-score
(residual reversal), ORB variants, Lean gap fade, lunch break and leveraged-ETF close, about 15 Card 2
replications, QuantRocket first-last.

From scout run 5 (slot 5, other markets and languages, 5 Dec 2026). Search snippets only (no page could
be read here), so each needs a page read before it is coded:
- S5-1 Fade yesterday's afternoon (Xiang, Luo and Yu, Technological and Economic Development of Economy
  31(4), 2025, doi 10.3846/tede.2025.22634; CSI 300 ETF): today's last-three-hour return reverses
  yesterday's same window (also last 2 hours and last hour); stronger on volatile, high-volume days.
  QQQ port: at 13:00 (or about 11:40, the proportional window) take the side opposite to yesterday's
  same window, out at the close. NEW (the ledger has same-window persistence, not a reversal)
- S5-2 First-30 to last-30 momentum only on Fridays and after long holidays (Osaka University
  discussion paper 2311, TOPIX): NEW filter on the tested momentum (batches 1, 11)
- S5-3 Long-only first-half-hour momentum with a volume and gap gate (NTU master's thesis 2019,
  tdr.lib.ntu.edu.tw/handle/123456789/21539, TAIEX futures): buy at 15:30 to the close when the first
  30 minutes are up, their volume is above the 20-day median and the gap is positive. Partly NEW
- S5-4 Open equals low, large stocks long (Indian practitioner sites, angelone.in, tradingqna.com):
  buy a break of the prior-day high while the day's open is still its low, stop at the day low. NEW
  combination next to Card 39 and Card 36
- S5-5 Full-gap 15-minute ORB (marketcalls.in, Bank Nifty): trade only when the open is outside
  yesterday's range; exit 15 minutes before the close or after 2 hours. Low novelty (Card 37)
- S5-6 Setup 9.1, the EMA(9) turn (Brazil, awaketrader.com, after Larry Williams): enter on a break of
  the bar that turns the EMA(9), stop at its other end; exit not seen. NEW, low priority
- S5-7 Fade the bar before the B3 cash open (lilys.ai summary of a Portuguese video): weak port, needs
  pre-market bars or becomes the inverse of Card 36. NEEDS DATA
Seen and skipped: Nikkei VWAP slope (TradingView), BOJ ETF morning-drop rebound (ended 2024; Card 43,
S2-5), DAX/CAC/Taiwan ORBs, stock3 paywalled DAX rules, Bank Nifty gap fade, China last hour (18),
Supertrend and EMA crossovers.

From scout run 6 (slot 6, futures day-trader material, 5 Dec 2026). Search snippets only (no page could
be opened): every rule Reported, every QQQ translation Judgment.
- S6-1 First-hour midpoint / 75% pullback (edgeful IB 50 "Mr Zinc" and IB75): after 10:30 a limit entry
  at the first-hour midpoint (or the 75% level) toward the favoured edge, target that edge, stop at the
  other edge (or the midpoint). Partly NEW (a pullback entry; Cards 38, 45 and P4-3 are breaks)
- S6-2 First hour by rejection (edgeful): the side of the first hour formed FIRST predicts which edge
  breaks first. Stat only, no trade rule. Partly NEW, likely first-hour momentum (batch 18) again
  TESTED (batch 73, as a 10:30 stop entry at the first-hour extreme printed last, stop at the midpoint,
  out 15:55): D2 near miss, recorded, not proposed. Beats random entries after the same fills and the
  plain break either way, positive at 2 cents, on SPY and under G6, and the mirror loses; fails G1 (t
  below 3) and G2 (2023+ positive but t below 2). Most of the gain comes on days with a wide first hour
  (information only, not chosen)
- S6-3 Afternoon range (edgeful): 14:00-15:00 range, breaks counted 15:00-16:00. No entry rule given.
  Partly NEW (late-day momentum family)
- S6-4 Hourly-open sweep and return (nqstats-based TradingView scripts, NQ 1-minute 2013-2025): an hour
  that opens inside the prior hour's range and sweeps its high or low tends to return to the hour's
  open; odds by 20-minute bucket. Probabilities only, no trade rule, no costs. TESTED (batch 49): D3 FAIL,
  negative even before costs, below its coin-flip control, every hour and both 20-minute buckets, and on SPY
- S6-5 Market Profile 80% rule (Dalton): open outside yesterday's value area, two 30-minute periods back
  inside, target the far edge. Published re-tests disagree (a near-base-rate result vs about 62%).
  Partly NEW (volume-profile models tested, this rule not)
- S6-6 VIX expected-move channel with first-window bias (TradingView script): targets sized by VIX/15.87.
  Partly NEW (the bias is Card 36); faithful version NEEDS DATA (VIX or VXN at the open)
- S6-7 Naked point-of-control magnet (informal ES sampling): weak, low priority
Seen and skipped: Nesnidal 10-hour Nasdaq breakout (Card 46 family, overnight exit), edgeful opening
candle and outside days (Card 36, Card 39), Rogue Quant first hour, Fisher ACD (Card 46), SMT divergence
(batches 21, 22, 31), MNQ volatility-volume-gap classifier (batch 23), order-flow reversals (needs data),
paywalled systems.

From scout run 7 (slot 7, conference programs and working papers, 6 Dec 2026). Snippets only: every
paper claim Reported, every QQQ translation Judgment.
- S7-1 Third Friday price spike (Baltussen, Terstegge and Whelan, ASSA 2025 program): on third Fridays
  index futures spike into the 09:30 settlement and revert by about noon. QQQ: short at 09:31, cover at
  12:00. Partly NEW (Card 42 is the same days, open to close). TESTED (batch 50): D2 near miss, positive
  and above its other-Fridays control, but t well below 3, weak after 2022, and weaker than Card 42 itself
- S7-2 Thursday and Friday morning reversal (Boyarchenko, Larsen and Whelan, NY Fed SR 917): negative
  09:30-12:00 returns, significant only on Thursdays and Fridays. Partly NEW, low prior
- S7-3 CPI-day follow-through (Knox and Timmer, FEDS 2025-056): losses after CPI surprises persist.
  NEEDS DATA (CPI release dates, public BLS schedule)
- S7-4 Macro-release premium days (Knox, Londono, Samadi and Vissing-Jorgensen, ASSA 2026): long on CPI
  and NFP days. NEEDS DATA (release dates); the 08:30 release may leave nothing for the open
- S7-5 Push-response asymmetry (Vlasiuk and Smirnov, arXiv 2511.06177): bigger rebounds after large
  falls. Partly NEW, near the shock-reversal tests (batches 2, 13)
- S7-6 Overnight Twitter sentiment (Adams, Ajello, Silva and Vazquez-Grande, FEDS 2023-034). NEEDS DATA
  (no public daily index found)
- S7-7 QQQ leads its laggard stocks (Bouamara, Boudt, Laurent and Neely, St. Louis Fed WP 2024-006).
  Partly NEW (P4-1 used a big stock as the leader), low priority

From scout run 8 (slot 8, data-vendor and broker research, 6 Dec 2026). Snippets only: every source
claim Reported, every QQQ translation Judgment.
- S8-1 Follow the closing-cross (MOC) imbalance at 15:50 (Nasdaq Economic Research 2019; the source says
  it is priced in almost at once). NEEDS DATA (historical Nasdaq imbalance feed, paid)
- S8-2 Dealer-gamma regime switch (SpotGamma volatility trigger; SqueezeMetrics GEX): momentum when
  dealer gamma is low or negative, fade or stand aside when high. A data-backed form of Jose's regime
  switch. NEEDS DATA (daily GEX history; a free SPX-level file is reported, terms unverified)
- S8-3 VIX settlement Wednesday morning fade (Cboe VIX FAQ, MenthorQ): fade the 09:30-10:00 move at
  10:00, out at 12:00. NEW. TESTED (batch 51): D3 FAIL, negative on QQQ in both periods and before costs
- S8-4 Buyback open-window gate on stock dip buys (Goldman buyback desk, press coverage): the dip buy
  is tested (fade extreme drops, Card 28); only the gate outside the pre-earnings blackout is new.
  Partly NEW
- S8-5 Expiration-Friday strike pinning, stocks long (Ni, Pearson and Poteshman, JFE 2005): faithful
  version NEEDS DATA (open interest by strike); a round-strike proxy is possible. Partly NEW
- S8-6 Monday after monthly expiry weakness (ChartingLens): calendar days tested (batches 2, 10).
  Partly NEW, low prior

From scout run 9 (slot 1 second lap, journals, 6 Dec 2026). Snippets only: every paper claim Reported,
every translation Judgment.
- S9-1 Jump reversal outside news times (Xiao, Yin and Zhao, J. Financial Research 2020): index-ETF
  jumps without news reverse for 60+ minutes, negative more than positive. Partly NEW (shock reversal
  tested); faithful version NEEDS DATA (news and release timestamps)
- S9-2 Last-half-hour momentum from the overnight gap above a threshold (Rosa, J. Futures Markets
  2022). Partly NEW (batch 1 used the first half hour, every day)
- S9-3 Nasdaq-100 futures morning direction by the signs of yesterday and last night, Monday flag
  (Yu, Rentzler and Wolf, JOIM 2005). Partly NEW; exact windows behind a login
- S9-4 First intraday break of the 52-week high, stocks long (Della Vedova, Grant and Westerholm, JFQA
  2023, daily evidence). Partly NEW (Card 39 and the 20-day breakout use shorter levels; queue #7 is
  the round-number all-time high). TESTED (batch 52): D3 FAIL, negative on both halves of the list and
  below a random entry on the same days; the breakout itself was the losing part
- S9-5 Quarter-end close markup, stocks long (Carhart, Kaniel, Musto and Reed, JF 2002). NEW; about
  40 events
- S9-6 Round-number reclaim, stocks long (Bhattacharya, Holden and Jacobsen, Management Science 2012).
  Partly NEW, low prior
- S9-7 ETF intraday returns negative from retail demand (Liu, Zhang and Zhang, JBF 2026); ETF order
  imbalance (Filippou, Gozluklu and Rozental, JBF 2024). NEEDS DATA (retail flow, signed ETF trades)

From scout run 25 (slot 1 fourth lap, academic papers, 9 Dec 2026). Snippets only (every page refused):
source claims Reported, translations Judgment. IDs S29. Notes: research_notes/scout/2026-12-09-slot1-lap4.md
(not in git).
- S29-1 Peer intraday momentum spillover, Nasdaq stocks long (Wang, "Decoding Momentum Spillover Effects",
  JFQA accepted manuscript, Oct 2025, jfqa.org): rank stocks monthly by their peers' summed open-to-close
  returns over 21 days; buy the top fifth 09:30 to 15:55 every day of the next month, skipping stocks whose
  peers lead on overnight returns. Partly NEW (batch 20 used a stock's own tug of war). NEEDS DATA: a
  sourced peer map (the paper uses analyst co-coverage; an industry map written from memory would break
  the sources rule)
- S29-2 10-minute overreaction followed for 10 minutes, stocks long (Lis, Slepaczuk and Sakowski, arXiv
  2602.18912, Feb 2026, AAPL; "momentum dominates around 10 minutes"; thresholds not found): a 10-minute
  bar at least 3 sd above its 20-day norm and up 0.30% or more, buy the next minute, out 10 minutes later,
  stop at the bar's low. Partly NEW (batch 20 tested the reversal side; S17-5). Testable
  TESTED (batch 77): D3 FAIL. See batch 77 below
- S29-3 Skewness, kurtosis and Hurst turning points on QQQ (Kownatzki and Park, J. Risk Management in
  Financial Institutions 18(2) 2025; crisis-era tops and bottoms; no rule or windows found). Partly NEW,
  low prior. Testable only with windows and thresholds of our own
- S29-4 "RTH Confluence Signal" on MNQ (Mesfin, arXiv 2605.04004, 2026, used there as a positive control).
  NEEDS DATA (the rule text; Instinct can read arXiv)
Seen and skipped as covered (about 25, listed in the notes): FOMC and FedWatch papers, the disappearing
overnight drift, end-of-day reversal, half-hour periodicity, option seasonality, gap fade, opening-auction
reversal.

From scout run 26 (slot 2 fourth lap, old books and periodicals, 9 Dec 2026). IDs S30. Notes:
research_notes/scout/2026-12-09-slot2-lap4.md (not in git). The author himself called both ideas weak.
- S30-1 Ten-minute up/down volume balance on QQQ (R. F. Wellington, "My Experience in the Market (Fourth
  Article)", Magazine of Wall Street vol 13 no 1, Nov 1913, pp. 67-68,
  archive.org/details/sim_magazine-of-wall-street_1913-11_13_1). Verified: he compares each 10-minute
  period's volume and direction with earlier ones and says it works better than prices alone but "isn't
  much of a success"; the first hour is heavier and different. Judgment translation: after the first
  hour, a running sum of 10-minute volume signed by the bar's direction; long or short QQQ when it
  crosses a threshold, out on a cross back through zero or at 15:59. Partly NEW: close to batch 48's
  bulk-volume flow (which largely restated price) and S2-9. Testable, low prior
- S30-2 Trades at the asked price versus the bid (same author, Third Article, vol 12 no 6, Oct 1913,
  pp. 485-486, archive.org/details/sim_magazine-of-wall-street_1913-10_12_6). Verified: judge the trend by
  whether the large trades go through at the asked or the bid; he says it does well in a bull market and
  is "a flat failure" in a bear or narrow market. NEEDS DATA (trade and quote ticks); from bars it
  becomes S30-1

From scout run 24 (slot 8 third lap, data-vendor, venue and broker research, 9 Dec 2026). Snippets only
(every page refused): source claims Reported, translations Judgment. IDs S28. Notes:
research_notes/scout/2026-12-09-slot8-lap3.md (not in git).
- S28-1 Volatility-control lagged close flow (S&P DJI risk-control brochure: daily rebalancing "on a 2-3-day
  lag using EOD volatility observations"; EdgeTools "Vol-Control Fund Positioning" script): model exposure
  X = min(1.25, 10% / realized vol of SPY), averaged over 21- and 63-day lookbacks; flow F(t) = X(t-2) -
  X(t-3), known before the open; when |F| is above its expanding 80th percentile, trade QQQ 15:30 to the
  close in the sign of F. NEW (every close rule tested so far trades the same day's move: leveraged-ETF
  close, batches 1 and 11, S17-1). Testable
  TESTED (batch 76): D2 near miss, recorded, not proposed. See batch 76 below
  TESTED (batch 78, lag 1 on IWM and DIA, asked by Jose): PARTLY, recorded. See batch 78 below
  FORWARD SHADOW from 9 Dec 2026 (Jose: "yes start the lag 1 shadow"): lag 1, QQQ, research/vc_shadow.py,
  information only, no orders; not a card, not approved. Results stay in trader/desk (not in git)
- S28-2 Opening-auction overshoot, 5-minute fade, Nasdaq stocks long (the AFA-hosted paper behind S1-10:
  opening-auction trades lose most in the first 5 minutes, more on Nasdaq): buy at the open when the stock
  is down 1% or more and in its own bottom decile against QQQ's gap, sell at 09:35. Partly NEW (S1-10).
  Testable after checking that our 09:30 bar open equals the official opening cross. Low prior
- S28-3 Intraday volatility-control triggers (S&P 500 Advantage index, 7 windows; Dynamic Intraday index,
  13 windows). Partly NEW (Card 2 family). NEEDS DATA (window times and trigger rule; spglobal.com refused)
Seen and skipped as covered: tastylive gap by VIX regime (batches 1, 23), time-of-day findings (batch 14,
Card 43), Monday futures (Sunday session, out of scope), SocGen midday trend (Card 2, S10-1), retail buying
big losers (Card 28, batch 20), LULD papers (batches 20, 36), index share changes (overnight), MOC imbalance
studies (S8-1), pension estimates (batch 26), refunding days (no rule).

From scout run 23 (slot 7 third lap, conference programs, journals and working papers, 9 Dec 2026).
Snippets only (no page opened): every source claim Reported, QQQ translations Judgment. IDs S27. Notes:
research_notes/scout/2026-12-09-slot7-lap3.md (not in git).
- S27-1 Pre-earnings lottery run-up, stocks long (Nguyen and Truong, J. Business Finance and Accounting
  53(1) 2026, ideas.repec.org/a/bla/jbfnac/v53y2026i1p32-52.html; Liu, Wang, Yu and Zhao, JFE 138(3)
  2020): stocks with the biggest past earnings-day reactions rise in the days before their next report.
  Port: high group = the largest market-adjusted reaction over the last four reports in the top 20%
  (trailing); buy 09:35, sell 15:55 on each of the 5 sessions before the report; flat before the release.
  NEW (batches 27, 28, 33 trade around reports, none in the days before by past reaction). Testable (SEC
  8-K acceptance times on hand)
  TESTED (batch 75): D2 near miss by the formula, recorded, not proposed. See batch 75 below
- S27-2 Month-end "dash for cash" (Nathan, Suominen and Tasa 2026, Quantpedia Awards 2026; Etula et al.,
  RFS 2020): QQQ short 09:31-15:55 on the 6 sessions ending 4 before month-end (one session later from
  2024-05-28, T+1 settlement); stocks: buy the 10 worst 12-month losers on sessions +1 to +3 of the new
  month. Partly NEW (near batch 26 and the batch 2/10 month-day filters). Testable from 1999 (daily)
- S27-3 Same-weekday momentum, stocks long (Da and Zhang, AFA listing, SSRN 4806275): each day buy the 10
  top-100 names with the best average open-to-close return on that weekday over sessions 252 to 22 back,
  09:35-15:55. Partly NEW (batch 14 tested half-hour seasonality). Testable. Risk: much of momentum is
  earned overnight
- S27-4 S&P 500 addition, stocks long (Goldman research via ETF Stream, 2025): the session after the
  announcement, buy 09:45 if the first 15 minutes were up, stop at their low; or 15:00 to the close on
  the effective date. Partly NEW. NEEDS DATA (announcement dates and prior membership); few events
Seen and skipped as covered (about 30, listed in the notes): S1-2, S1-4, Card 27, Card 28, batch 14, S9-7,
S1-10, the 0DTE gamma papers (S8-2), overnight-session papers (out of scope). Context (Reported): Nasdaq
and NYSE Arca extended sessions began 6 Dec 2026, after our data ends; rules keyed to the open may need a
date split from then.

From scout run 22 (slot 6 third lap, futures day-trader material, NQ and ES, 9 Dec 2026). Snippets only:
every source claim Reported, QQQ translations Judgment. IDs S26 (S22 to S25 are taken). Notes:
research_notes/scout/2026-12-09-slot6-lap3.md (not in git).
- S26-1 Noon Curve (TradingView script on NQ 1-minute data, 2004/2008-2026): which morning extreme printed
  first (AM window 08:00-12:00) sets the afternoon's first-break side ("high first = bearish, low first =
  bullish"); probability table not found. QQQ port: AM = 09:30-11:59; at 12:00 a stop entry 1 cent beyond
  the extreme printed last, in the AM tendency's direction, orders live to 15:00, stop at the AM midpoint,
  out 15:55. Partly NEW (near S6-2, S10-1, batch 4 L9). The 08:00 window NEEDS DATA (pre-market bars)
  TESTED (batch 73): D2 near miss, recorded, not proposed. Positive, but no better than random entries
  taken after the same fills or than the plain break either way, so the order of the extremes adds
  nothing at noon; below t 3, 2023+ below t 2
- S26-2 AM TBR (NQ Stats study, 2,572 NQ sessions 2016-2026): after a touch of the open +/- 0.25 x a 20-day
  SD, about 69% return to the open by noon if still pending at 09:00. No entry, stop or costs. QQQ port:
  fade the first close beyond open +/- 0.25 SD before 10:30 toward the 09:30 open. Partly NEW, low prior
  (S6-4, its hourly analog, lost before costs in batch 49). The 08:00 anchor NEEDS DATA
- S26-3 DeMark TD Clop, same day (Wickra docs, Symbolik, Perl 2008 contents): open below both of yesterday's
  open and close, buy the first close back above both, stop at the session low, out 15:55; short mirror.
  Partly NEW (red-to-green failed in batches 65 and 67; near Oops, batch 19). Low prior
- S26-4 Week after quarterly expiry, short the day session (Stock Trader's Almanac via Advisor Perspectives
  and CNBC: S&P 500 down on average the week after September expiry since 1990, close-to-close weeks):
  short 09:30 to the close every session of the week after the March, June, September and December third
  Friday; all quarters and September only. No free parameters; about 20 sessions a year, so low power.
  Partly NEW (near Card 42, S7-1 batch 50, S8-6)
- S26-5 Art Collins "Odds Czar" bias vote (Elite Trader journals 2005-2006, ES and NQ): +1 / -1 daily
  biases (40-day average, 15-day high-low midpoint, CUP/CAP, fade of the last three open-to-close moves)
  summed into a lean, traded open to close. Partly NEW. Full version NEEDS DATA (the remaining biases and
  their signs; a page read of the threads or his 2006 book)
- S26-6 Quick Flip (video summaries; PyneSys Myth Busting E02): first 15-minute candle at least 25% of the
  14-day ATR, then within 90 minutes a reversal candle outside that box, fade to the far side, stop beyond
  the signal bar. Partly NEW (near Card 45; batch 44 argues against). Testable
- S26-7 Bernstein moving-average channel: two bars fully outside the channel, then a limit entry on the
  retest. Partly NEW. NEEDS DATA (stop, exit and channel lengths from the book)
- S26-8 10:00 macro-release surprise momentum (CXO summaries): Partly NEW. NEEDS DATA (a release calendar
  with consensus figures, and bars finer than 1 minute)
Seen and skipped as tested, out of scope or needing data (about 20, listed in the notes): Sneaky Pivot
(Oops, Card 45, 2B family), two-candle bias (Globex bars), ORB retest variants (Cards 37/38, P4-3), NQ IB
Odds (S6-1, S6-2), edgeful noon checkpoint (S10-1), gap fill and ultimate reversal (batch 1, S24-4),
Turnaround Tuesday (overnight), Super Combo (Cards 37, 45, 46, batch 70), Angell LSS (S14-3; CFTC found
its record hypothetical), 10 Handle Rule (no fixed rule), first-hour extremes held (P3-4), half-hour
seasonality (batch 14), expiry opening quotation (Card 42, S7-1), FOMC minutes (batches 2, 30), opening
price principle (Card 36, Card 2).

From scout run 21 (slot 5 third lap, other markets and languages, 8 Dec 2026). Snippets only: every
source claim Reported, QQQ translations Judgment. IDs start at S21-5 (S21-1 to S21-4 are batch 63's).
- S21-5 Thermostat regime switch (FMZ quant forum, fmz.com/bbs-topic/9891; dev.to/fmzquant repost):
  Choppy Market Index CMI(30) = |close change over 30 bars| / (30-bar high - low) x 100. CMI below 20:
  swing mode, KD(9,3,3) long when K > D and D < 30, short when K < D and D > 70; CMI 20 or more: trend
  mode, Bollinger breakout (N and k not found). Stops not found; no intraday rule in the source. Partly
  NEW: an exact, published form of Jose's open regime-switch item. TESTED (batch 70): D3 FAIL for both
  lines. A (Bollinger trend mode / KD swing mode): negative before costs, worse than picking the mode
  at random, negative on SPY; both modes lose on their own. B (Card 2 on trend days, KD fade on choppy
  days): below the random-mode control and far below plain Card 2; the KD fade loses on every kind
  of day, so swapping out Card 2 on choppy days only hurts. Jose's regime-switch item is answered in
  this form (CMI state); a volatility-state version stays untested
- S21-6 Gerchik ATR exhaustion gate (Russian TradingView script descriptions): ATR = mean of the last 5
  daily ranges after dropping days above 2x or below 0.5x it; do not enter once about 75-80% of it is
  used. Partly NEW as a gate on Cards 2, 46 and 37 (not among the 12 Card 46 pre-entry features,
  Verified in research/card46_preconditions.py). Testable; no filter has earned a place so far
- S21-7 Gap half-fill then continue with the gap (Polish "Dead Cat Bounce" on FW20 futures,
  strefainwestorow.pl): gap of at least 10 points, price touches the 50% fill, no close beyond 61.8%,
  then trade with the gap; exact trigger, stop and exit not found; the source holds into day two (our
  port is same day). Partly NEW (near batch 1, P3-1, S24-4 and S21-4; none enters at the 50% level with
  the 61.8% hold). Testable
- S21-8 Ichimoku three-signal trend entry (Japanese master's thesis on Nikkei futures,
  cting.neocities.org/Teaching/M240007_thesis.pdf, abstract only): candles on a trade-count clock; two
  of the three conditions unconfirmed; parameters and results not found. Partly NEW (near the moving-
  average and channel families). Testable on time or volume bars; trade-count bars NEED DATA
- S21-9 RCI(9) turn through -80 / +80 (Monex, Rakuten help pages; daily use): Partly NEW, low priority.
  Testable on 5-minute bars
- S21-10 Eight opening patterns (Taiwan, wantgoo and PTT; CYUT thesis 2004 found no excess return after
  costs): signs of the index at 9:05, 9:10 and 9:15 against the prior close. Low prior. NEEDS DATA (the
  readings of the six mixed patterns)
Seen and skipped as tested or out of scope: DAX prior-close reclaim (gap fade, red-to-green), Brazil PFR
(2B / Turtle Soup family, closed in batch 69), Ponto Continuo (queue #25), elephant bar (bull flag),
first-hour candle with the gap (Card 38 + gap-and-go), Gann Square of 9 (noise-band family), 9:20
straddle (options), Japanese open-to-close and calendar tests (batches 2, 10, 39), GFTD, grid trading,
VN30 scripts, KOSPI order imbalance (needs data), BPJS/BSJP (overnight).

From scout run 20 (slot 4 third lap, GitHub strategy repositories, 8 Dec 2026). Rules Verified from the
repos' own text; their results Reported.
- S20-1 Friday 30-minute ORB on QQQ (github.com/Shahmiruuu/Friday-ORB, docs/MODEL_SPEC.md): Fridays
  only, stop orders at the 09:30-10:00 range edges from 10:00, stop 1 range width, no target, out at
  the close. Friday was chosen from a weekday search; the author's Monday-Thursday version failed; the
  repo's data ends June 2026. Partly NEW (Cards 37/38; batch 10 tested weekdays on Card 2 only)
  TESTED (batch 62): D2 near miss, recorded not proposed. Below t 3 over 2016-2026 and below t 2 in
  2023+; beats its Monday-Thursday control, SPY travel positive, survives the G6 cost stress; on the days
  outside the author's sample it is barely positive at 1 cent and not at 2 cents, and 2026-06-15 onward
  is negative. Numbers in chat only
- S20-2 Card 2 band plus EMA16 rising, 8-bar high break and efficiency ratio > 0.40 on 5-minute bars,
  ATR stop and trail (Darthh/NasdaqBacktests; Shahmiruuu/Before-the-Boom). The repo's own
  pre-registered NQ test failed. Partly NEW (Card 2, batch 32)
- S20-3 VWAP cross with a 0.15 x 14-day standard deviation buffer, 5-minute checks from 10:00, skip
  FOMC days (dantecoderr/vwap-nq). Partly NEW (Card 4)
- S20-4 Buy QQQ at the open when yesterday's IBS is below x and today opens at or below yesterday's
  close, sell at the close (Essa-Shakeel/daytrade-1000, SPEC.md rule 044; the repo says not
  significant after 1000 trials). NEW
- S20-5 Buy QQQ at the open after a gap down when VIX rose the day before, out at the close (same repo,
  rule 068). Partly NEW (batches 1, 23); few trades
- S20-6 Drift VWAP pullback (jalv92/DriftVwapPullback). Partly NEW (Card 40)
- S20-7 Side set by where price sits in the 09:30-10:00 range at 10:22, out at 12:00
  (Mbaka11/OpeningRangeTradingStrategy; the repo says the edge faded from 2025). Partly NEW (Card 36)
- S20-8 Buy QQQ at 11:00 on Tuesdays and Wednesdays, out at the close (tanambam/trading-playbook; six
  months of 2024 only). Partly NEW, data-mined. Low priority

From scout run 19 (slot 3 third lap, practitioner backtests, 8 Dec 2026). Snippets only: every source
claim Reported, every rule Judgment.
- S19-1 Buy-on-gap, stocks long (Ernest Chan's book; replications by financialnoob, mikelhsia and
  QuantRocket): buy at the open the stocks whose open is below yesterday's low by more than one
  standard deviation of daily returns, only if the open is above the 20-day average close; sell at
  the close. Reported: strong around 2008-2011 after costs, weaker since. Partly NEW (fade extreme
  drops, gap fade on QQQ; the low-based gap and the trend filter are new). TESTED (batch 61): D3 FAIL,
  about flat on 63 trades, below the same gap without the trend filter (itself far from t 3) and
  negative on half the list
- S19-2 Big stock gap down while QQQ also gaps down, stocks long (StrategyQuant blog): stock opens 5% or
  more down after a down day and QQQ opens 0.5% or more down. Partly NEW; same-day exit unclear; few
  trades
- S19-3 Short the stretch from yesterday's close with a small target (Longport, SPY 1-minute 2024-2026):
  short at +X% from the prior close, cover at a Y% reversion, else out at 15:55; X and Y from a grid
  search, no stop. Partly NEW (Card 2 fades nothing; batch 44). Testable, overfit risk
- S19-4 Connors RSI(2) on 30-minute bars, QQQ long (an MQL5 article). Partly NEW; NEEDS DATA (the exit
  rule, page blocked)
- S19-5 NQ 15-minute ORB break and retest with VWAP (Project Kintoun). NEEDS DATA (thresholds); close to
  P4-3 (failed). Low priority

From scout run 18 (slot 2 third lap, public-domain books and periodicals, 8 Dec 2026). Quotes Verified
from the scanned text; every QQQ rule Judgment.
- S18-1 Pre-weekend / pre-holiday evening up (Prill, Trading in Wheat, 1917, pp. 90-91; The Financial
  World 1909-1916 market reports): on the last session before a weekend or holiday, at 15:00 buy QQQ
  if down X% or more from the close four sessions earlier, short if up X%, out at the close (X set on
  2016-2022). Partly NEW (pre-holiday and calendar days, batches 2 and 10; S2-8; late-day momentum,
  batches 1 and 11). TESTED (batch 60): D2 near miss, positive and above its
  control, but t well below 3 and negative after 2022 (on SPY too)
- S18-2 Bull-market Monday strength, Tuesday reaction (Forbes, 7 Jan 1922): QQQ above its 50-day average
  and Monday up X% open to close: short Tuesday 09:31 to the close. Partly NEW (batch 35)
- S18-3 After a rise, a strong Tuesday or Thursday warns of a decline (same Forbes article): short the
  next session. Partly NEW (S2-2). Low priority
- S18-4 Late in an advance, morning gains fade (The Financial World, 20 Oct 1919): QQQ well above its
  50-day average and up X% at noon: short 12:00 to the close. Partly NEW (S10-1, batch 44, Card 43).
  Low prior
- S18-5 Scalper's wide stop, target 0.25-0.33 of the stop (Boardman & Co., 1908, pp. 26-27), as a separate
  Card 46 or Card 2 variant. Partly NEW (batch 32, Mauricio, O1). Low priority
- S18-6 Three-day swing exhaustion: after three closes one way, the other side on day four (Prill 1917,
  p. 91; the author calls it a minority belief). Partly NEW (S2-3, S2-4, batches 41-42). Low prior

From scout run 17 (slot 1 third lap, academic papers 2025-2026, 8 Dec 2026). Snippets only: every
paper claim Reported, every QQQ or stock rule Judgment.
- S17-1 Single-stock leveraged-ETF rebalancing momentum, stocks long (Bloomberg via Advisor
  Perspectives, 10 Aug 2026; arXiv 2610.39097; Bessembinder 2025 via Alpha Architect): for our stocks
  with a 2x single-stock ETF, buy at 15:30 if up at least X% on the day (X set on 2016-2022), out at
  the close; before/after each stock's first launch date, against stocks without one. Partly NEW
  (batches 1 and 11 tested the leveraged-ETF close on QQQ only). TESTED (batch 58, launch dates
  Reported, none Verified): D3 FAIL, negative after the launches, below the same stocks before their
  launches (the late push got weaker after the funds arrived in 9 of 10 stocks) and below stocks
  with no fund
- S17-2, S17-3 (crypto-weekend signals): OUT OF SCOPE. Jose, 8 Dec 2026: no crypto, not even as a
  signal, for now. A test run on 8 Dec (batch 59) was removed with its data at his request
- S17-4 Follow the morning Treasury move on bond-risky days (Hu, Jin and Pan, AFA 2025). NEEDS DATA
  (intraday Treasury futures or TLT bars)
- S17-5 First-half-hour continuation after 1-minute shocks, stocks long (Baule, Schlie and Zhou, CESA
  WP 14, 2025). Partly NEW (batch 20 shock reversal, Card 36); low prior, the effect is mostly
  under a minute
- S17-6 ICT AMD model on NQ (arXiv 2610.35887, 2026). NEEDS DATA (overnight NQ bars); the paper finds
  no signal beyond the daily trend. Low prior
- S17-7 VIX1D/VIX ratio as a gate on Card 2 (J. Futures Markets 2025). NEEDS DATA (VIX1D history,
  from 2023 only). Partly NEW (VIX filter, batch 1)
- S17-8 Earnings-day sentiment giveback, stocks (Vamossy 2025; a Lund student paper). NEEDS DATA
  (social-media sentiment). Low priority

From scout run 16 (slot 8 second lap, data-vendor and broker research, 7 Dec 2026). Snippets only:
every source claim Reported, every QQQ rule Judgment.
- S16-1 Fade yesterday's closing-auction jump next morning (Finalto blog summary of an unnamed study;
  AEA 2021 preliminary paper): auction leg = official close minus the 15:59 1-minute close; if it is
  in the top decile (threshold set on 2016-2022), take the opposite side at 09:31, out at 11:30; stocks
  long only after a negative leg. Partly NEW (Card 27, gap fade, Card 28 use the gap or the whole day,
  not the auction leg). Testable; check first that the daily close is the official auction close. Data check
  (7 Dec 2026, Judgment): on QQQ the auction leg is tiny next to costs and the noise of a two-hour
  hold, so a t >= 3 pass is implausible; no batch run. A stock-only version (larger legs) stays NEW
- S16-2 S16-1 only the morning after index-rebalance closes (SSGA, NYSE, Nasdaq coverage). Partly NEW
  (Card 42 and S7-1 are same-day); about 10-12 events a year, t >= 3 unlikely
- S16-3 Short QQQ on Treasury coupon settlement days (Investing.com and Seeking Alpha contributors).
  NEEDS DATA (settlement calendar, free); claimed only since late 2025, too few days. Low prior
- S16-4 Buy Nasdaq-100 deletions on the effective day, out at the close (Northern Trust, Schaeffer's).
  NEEDS DATA (deletion lists; names may be missing from our bar files); about 6 a year
- S16-5 Same-day QQQ short on a break of the CTA "flip" level (bank desk notes in the press). NEEDS DATA
  (levels are proprietary)
- S16-6 Fade the first-hour move 10:31-11:30 on heavy 0DTE counter-trend flow (Cboe Insights, tastylive).
  NEEDS DATA (0DTE or signed flow); without it this repeats batch 44
- S16-7 Smart Money Index divergence as a day-session filter (SentimenTrader, older literature).
  Partly NEW, low prior

From scout run 15 (slot 7 second lap, conference programs and working papers, 7 Dec 2026). Snippets
only: paper claims Reported, same-day rules Judgment.
- S15-1 Quarter-end mega-cap trim and rebound (Pastor, Sikorskaya and Wang, "The Hidden Cost of Stock
  Market Concentration", NBER WP 35007 / BFI WP 2026-51, May 2026): funds near the IRS diversification
  limits trim their largest holdings, depressing prices for a while. The quarter-end timing is our
  reading, not the paper's. Our rule: buy the largest of our stocks on the first day of a quarter,
  short QQQ on its last days. NEW; only about 40 events, so a t >= 3 test is near impossible (not run)
- S15-2 Treasury auction price pressure carried to stocks (Fleming, Liu and Nguyen, NY Fed SR 1188,
  2026): yields rise into auctions and fall back after; buying QQQ after 10- and 30-year auctions is our
  extension. NEEDS DATA (the auction calendar, free); low prior
- S15-3 Idiosyncratic lead-lag ranking by Levy area (Shi, Cucuringu and Cartea, FinEML 2026): buy the
  followers after the leaders' residual move. Close relative of P4-1 (batch 46, failed); one clean test
  at most
- S15-4 FOMC press-conference fade, 14:31 to 15:55 (anecdotes only, Cboe Insights, TheStreet, 2026).
  Weak, close to batch 2
Seen and skipped as tested: end-of-day reversal (Card 28 family), "Warp speed" intraday momentum
(batches 27-28), the disappearing overnight drift (out of scope), MNQ papers already logged.

From scout run 14 (slot 6 second lap, futures day-trader material, 7 Dec 2026). Snippets only except
S14-7 (page read, Verified); QQQ translations Judgment; no source results seen.
- S14-1 TTM Squeeze on 5-minute bars (John Carter; barchart.com/education/technical-indicators/
  ttm_squeeze; exit from tradingview.com/script/9oGIxnJa/, a community script): squeeze on while
  Bollinger(20, 2) sits inside Keltner(20, 1.5); after 5 or more squeeze bars, enter on the first bar it
  fires, in the direction of momentum; exit on the second fading histogram bar. NEW (a compression gate
  batch 4 did not use). TESTED (batch 57): D3 FAIL, lost money on QQQ and SPY after costs
  (about break-even before them); held to the close it was no better
- S14-2 The Anti on 5-minute bars (Raschke and Connors; nexusfi.com thread 23724, mql5.com/en/forum/
  198172): stochastic 7/4/10 (manual says 12); with %D rising, %K pulls back then hooks up; buy one tick
  above the hook bar, stop below the entry bar, out in 2-4 bars. NEW; costs on short holds are the risk
- S14-3 Taylor Buy Day, same day (c.mql5.com/forextsd/forum/161/chap08.doc): after 1-2 down days, buy as
  price rejects yesterday's low early in the session (our port: back above yesterday's low before 11:00,
  stop at the session low, out at 15:55). Partly NEW (Oops needs a gap). An 85% claim seen
  (investmacro.com) was not verified
- S14-4 Fisher ACD with time confirmation and pivot-range bias (luxalgo.com/library/concept/acd-method/;
  forexfactory.com/thread/post/4484882): A-up/A-down must hold for half the opening-range time; trade
  only with an open beyond the prior day's pivot range. Partly NEW (run 6 skipped plain ACD as Card 46);
  the A offset is free and would be fixed on 2016-2022
- S14-5 HOLP/LOHP on 30-minute bars, same day (Carter; whselfinvest.de, tradingsystem 19-holp): a close at
  a 20-bar low marks the low bar; buy the first close above that bar's high; stop at its low; after 2
  bars trail at the low two bars back. Partly NEW (batch 21 used other hourly rules)
- S14-6 Carter small-gap fill (simplertrading; a book summary): gaps of 1 ES point or more, target the
  previous close; no stop given; the faithful version NEEDS DATA (pre-market volume). Low priority
- S14-7 Crabel Bear/Bull Hook gate (Verified, oxfordstrat.com/trading-strategies/pattern-bear-hook/):
  yesterday opened below the prior low, closed above the prior close, on a narrower range; sell stop at
  the open minus a stretch of 2 x the 10-day average of min(H-O, O-L). Graded D there with multi-day
  exits; a same-day port is Judgment; rare. Partly NEW (Card 46 gates are NR4/NR7/inside day)
- S14-8 Pivot-range open bias, open to close (ForexFactory, as S14-4). Partly NEW, close to batch 38 and
  the narrow-CPR test. Low priority
Seen and skipped: Trader's Second Brain 15-minute ORBs (Card 37), 9:30 FVG scalp (tested family),
Tradezella NQ 80/20 levels; Carter 3:52 play and ShadowTrader internals NEED DATA (NYSE TICK, breadth).

From scout run 13 (slot 5 second lap, other markets and languages, 7 Dec 2026). Snippets only: source
claims Reported, QQQ translations Judgment; no source results were seen.
- S13-1 Two-day high/low structure at the open (Rezvyakov's system on Moscow futures; smart-lab.ru/blog/
  1130044.php, habr.com/en/articles/891786): long at the open when both highs and lows rose over the last
  two days, short when both fell; trailing stop (size not confirmed), out late in the session. Partly NEW
  (S2-2 used close against open; batch 39 found no day-type persistence). NEEDS DATA (the stop) before
  a faithful test
- S13-2 Volatility breakout with an adaptive k and a moving-average score (Korean study notes,
  sangmandu.gitbook.io/til/2021/may/3; book not confirmed): k = the 20-day average of 1 - |O-C|/(H-L);
  buy above today's open + k x yesterday's range; size = the share of the 3/5/10/20-day averages that
  the close is above. Sold next open there (overnight); our port is same day. Partly NEW (Card 46, Dual
  Thrust and R-Breaker use fixed multiples). TESTED (batch 56): D3 FAIL, t near zero and below the
  classic fixed k = 0.5 control; the moving-average score cut the result rather than helping it
- S13-3 Sky Garden (wtdocs.readthedocs.io/zh/latest/docs/strategies/ctadaytradestra.html; CSI 1000
  futures on BigQuant): only after an open 1% or more from yesterday's close, buy a break of the first
  bar's high or sell a break of its low, flat before the close; bar size and stop not given. Partly NEW
  (near S5-5 and Card 36)
- S13-4 WIG20 noon short held at most an hour (strefainwestorow.pl, outline only). NEEDS DATA (the page);
  low prior, close to batch 14
- S13-5 OMXS30 dip-search strategies (Bergfast, KTH thesis 2009). NEEDS DATA (the PDF's rules)
Seen and skipped as tested: Bernstein's FW20 gap system (Oops family), Fiali four prices (Card 39), wtpy
ATR open band (Card 2/46 family), KOSPI inter-market overreaction and overnight-versus-day reversal (gap
fade), KAIST end-of-day reversal (Card 28), Australian/Chinese/Turkish intraday momentum (batches 1, 11,
18), ORB scripts; FTSE MIB overnight (out of scope); order-book and options papers (needs data).

From scout run 12 (slot 4 second lap, public GitHub repositories, 7 Dec 2026). README and docs text read
(Verified where the rule is written there); translations to QQQ Judgment; repo-reported results are the
authors' own, Reported.
- S12-1 Double top/bottom limit retest (github.com/filussteve-cmyk/s4-bot, README.md; ES 5-minute,
  regular hours): a swing extreme L (5 bars each side) pulls back at least 10 points, is retested 30
  minutes or more later; limit at L, stop 2 points, target 7 points, one try per level per day, flat at
  the close. No results given. NEW family (level retest), not an ORB/VWAP variant. TESTED (batch 55):
  D3 FAIL, negative even before costs on QQQ, SPY and the 13 stocks; the tiny stop was hit on most
  trades. The coin-flip control lost more, so the level holds a little, but nowhere near the costs
- S12-2 First-hour low break and reclaim, long to VWAP, low-ADX days only (github.com/Charlie-Davis1110/
  NQ-initial-balance-VWAP-mean-reversion-research, README.md): stop about 0.1%, target VWAP; the short
  mirror lost there. Partly NEW (near Card 45)
- S12-3 First-hour breakout only on mornings with first-hour realised volatility above its median
  (github.com/LinusWeigand/ttf-natural-gas-intraday-breakout-strategy, README.md): enter at the next
  bar's open after the first close through the first-hour high or low, hold to the close, stop 1.25
  sigma, out if back inside the range by 0.1 sigma within 30 minutes. Card 38 variant with a new filter
  and exit (an expanding median needed, the repo's uses the whole sample)
- S12-4 Fast-slow level retest (github.com/chahatpatel2003/nq-strategy-research, FAST_SLOW_SPEC.md): the
  repo's own pre-registered test failed. Low prior; overnight levels NEED DATA
- S12-5 Five parallel opening ranges (10-60 minutes), long only, target half the stop (github.com/
  jadenmachado2009/nq-algo-strategy-lab, README.md). Tested ORB family; low novelty
- S12-6 10:00 open stop-hunt reversal (github.com/FilipWolski1/nasdaq-strategy-audit, README.md): exact
  parameters only in code (not read); the repo's own verdict is negative. Low priority
- S12-7 SPY Bollinger + RSI + VWAP triple fade (github.com/BozcaFevzi/Systematic-Trading-Intraday-Mean-
  Reversion-on-SPY, README.md): bar size and indicator lengths not stated. NEEDS DATA (the rules)
- S12-8 Asia range engulfing London, NY breaks the London high (github.com/jroberts0907/aln-sessions-nq,
  README.md): a statistic, not a rule. NEEDS DATA (overnight futures bars)

From scout run 11 (slot 3 second lap, practitioner sites, 6 Dec 2026). Snippets only: every source claim
Reported, every rule translation Judgment; each needs a page read before it is final.
- S11-1 Card 2 with a pullback entry ("fast alphas" overlay; Concretum QuanTip, Feb 2026, concretumgroup
  .com/wp-content/uploads/2026/02/Improving-Performance-with-Fast-Alphas-A-Tactical-Overlay-for-
  Intraday-Trend-Trading.pdf): fading runs of same-sign 5-minute bars loses alone after costs, but used
  to delay trend entries until a short pullback it helped an SPY trend model (Reported). Our version:
  Card 2's signals, entry delayed until N 5-minute bars against the signal. Partly NEW (batch 32 tried
  other trade management on Card 2). A separate variant; Card 2 stays unchanged. TESTED (batch 54): D3
  FAIL, waiting for the pullback (N=2, chosen on 2016-2022) cut Card 2's result and did no better than a
  random delay; also worse than plain Card 2 on SPY. Card 2's entry at the rule minute is already the best
- S11-2 Card 2 bands sized from VIX (concretumgroup.substack.com/p/can-vix-improve-intraday-trend-
  following): band = open x prior VIX close / 100 / sqrt(252) x k. Partly NEW; the source says VIX helps
  only without lag, so the faithful version NEEDS DATA (VIX or VXN at the open)
- S11-3 Four exits per trend trade (concretumgroup.com/how-to-manage-an-intraday-trend-trade/,
  paywalled; details from a wikidocs summary): quarters exit back through the open, at the band midline,
  at VWAP, and on a Parabolic SAR trail. Partly NEW
- S11-4 Open-rejection-reverse (Dalton open types; tradingview.com/script/CERMLJMk-Open-Type-with-
  Measured-Outcomes/): tolerance 0.05 x the 20-session median range; in the first 30 minutes price goes
  beyond it both above and below the open, and minute 30 closes on the side opposite the first extreme;
  enter at 10:00 that way, stop at the first extreme, out at 15:55. Partly NEW
- S11-5 Month-end rebalancing gate on Card 2 (concretumgroup.substack.com/p/can-rebalancing-flows-
  enhance-intraday): late in the month take only trades in the expected rebalancing direction. NEEDS
  DATA (daily TLT or a bond index; public, minor)
- S11-6 Weakening morning order flow predicts an SPY reversal (Quantpedia, 24 Sep 2026). NEEDS DATA
  (signed trade flow); holding period not seen
- S11-7 Retail-flow trend signal on 1-minute SPY (Quantpedia). NEEDS DATA (retail flow); the best
  version holds overnight, mostly OUT OF SCOPE
Seen and skipped: Concretum's VIX "volatility burst" (multi-day) and overnight-carry tests (out of
scope); an improved SPY ORB (filters paywalled; tested family); risk.net Nasdaq end-of-day momentum
(tested family, batches 1 and 11); paywalled NQ systems (rules unknown).

From scout run 10 (slot 2 second lap, old books, 6 Dec 2026). Quotes Verified in the scanned text
(OCR); translations Judgment. NYSE hours then were 10:00-15:00.
- S10-1 Morning up, buy the afternoon ("Old Timer", Magazine of Wall Street, 20 Jul 1918, p. 617: up from
  the opening at 11:10, it will react and be a purchase at 1:30, the close strong; the author calls it a
  "crank" method). Partly NEW (the afternoon leg next to Card 43). TESTED (batch 53): D2 by the written
  rule (above its control) but t near zero, negative before 2023, failed on SPY and on costs: no edge.
  The literal-clock information line looked better; not a gated line, so it proves nothing
- S10-2 The close equals the 1:30 price (same page): fade a large 13:30-15:00 move into the close.
  Partly NEW, low prior (batch 1 found late-day momentum)
- S10-3 First-15-minute block print sets the day's side (same page). NEEDS DATA (trade prints); a
  big-volume-minute proxy is possible. Partly NEW
- S10-4 Bond's "spurt" (Stock Movements and Speculation, 1930, pp. 154-155): breakout from a quiet range
  where volume rises with time but falls per unit of price gain; buy at once, the move lasts an hour or
  two. Partly NEW (batch 4 had no volume-per-price test)
- S10-5 The professional scalper's window (Bond 1930, pp. 131-133): leaders only, 10:30 to just after
  14:00 then; Card 2 with an earlier flat. Partly NEW, low priority
- S10-6 Judge volume against the same hour of the day (Magazine of Wall Street, 2 Feb 1918, p. 682).
  A method note for every volume filter, not a card
- S10-7 Exits just inside round figures (Magazine of Wall Street, 18 Feb 1922, pp. 560-561). Partly NEW;
  queue effects need quote data
- S10-8 Triple bottom with a stop entry and a trailing stop (Magazine of Wall Street, 25 May 1918, pp.
  305-306). A swing rule in the source. Partly NEW, low priority
Note: the magazine's line from 1916 to 1930 is consistently against scalping (costs, taxes, tape lag).

From Oxford Strat (5 Dec 2026; Jose asked; public test pages at oxfordstrat.com/trading-strategies/, 98
graded: none A, 5 B; all daily bars on 42 futures since 1980, multi-day holds, charts before costs):
- OX-1 Card 46 with a price-channel filter ("ORBP with Price Channel Filter", graded C there): Card 46's
  stretch bands, but take the long only if price is also above the prior N-day high and the short only
  if below the prior N-day low (N chosen on 2016-2022 only). NEW filter; a separate variant, Card 46
  stays unchanged. TESTED (batch 47): D3 FAIL, the filter cut Card 46's trades and its result; the
  chosen N was flat after 2022
- OX-2 Stretch breakout after wide-range days ("Volatility Clustering Part 3", oxfordstrat.com/data/
  volatility-clustering-3/, ungraded data study): the opposite of Card 46's narrow-range gate; same-day
  QQQ, out at the close. TESTED (batch 47): D3 FAIL, negative on QQQ in both periods and both scenarios
- OX-3 Smash Day, same-day QQQ (Larry Williams; "Smash Day Pattern Type B", graded B there): after a
  day that closes below the prior day's low, buy stop one tick above yesterday's high, out at the
  close; mirror short after a close above the prior day's high (index card, so shorts allowed).
  TESTED (batch 47): D2 near miss, positive and beat its control, but t below 3 and flat after 2022.
  Information line with Williams' 20-day trend filter looked better; a separate idea, not tested as a
  gated line (SMASH-T, needs Jose's yes)
Seen and skipped: Gap Pattern Type A and Ross Hook (graded B, but multi-day holds; no same-day port),
ORB exits, weekly ORB, ORBP counter-trend and Friday momentum (graded D); members' pages locked.

From Jose (5 Dec 2026):
- Regime switch: follow the trend on wild days, fade on calm days (one rule whose side depends on a
  volatility state known before the entry). NEW. Nearest: the VIX and trend filters on Cards 2 and 46
  (no filter earned a place) and the wild-versus-calm stress test; a side switch is not tested
- Order flow / "whale" candles as a signal filter (Jose, 5 Dec 2026: "yes order flow", then "YES OF"):
  step 1 from 1-minute bars (bulk volume classification, Easley, Lopez de Prado and O'Hara 2012).
  OF-1 Card 46 + net flow agreeing; OF-2 Card 46 + a big-volume minute agreeing; OF-3 Card 2 + 30-minute
  net flow agreeing; each against a flipped control and the plain card. Rules in run_batch48.py,
  committed before the run. TESTED (batch 48): OF-1 D2 near miss (weak after 2022); OF-2 passed G1-G4
  and G6 on only 66 trades, then FAILED the shuffle test G5 (p 0.134, 200 shuffles): D2 near miss, a
  big minute placed at random did about as well; OF-3 D2 near miss (below plain Card 2). Flipped
  controls made almost nothing, but this flow estimate is built from price moves, so it largely
  restates price. Step 2 (real trade data) not triggered
- Camarilla breakout on 5-minute closes (CAM5): the bar-size audit (5 Dec 2026) found batch 19's P4b
  used 1-minute closes where the source's ES test used 5-minute bars. TESTED (batch 48): D2 near miss,
  t well below 3 and weaker than the 1-minute version; the original failure was not a bar-size mistake
- Overnight drift on NQ futures (Instagram reel, NinjaTrader "Pure Overnight Drift", 5 Dec 2026): long
  at the 17:00 Central reopen, out at 03:00 Central, every night or only after a red day; the creator's
  own backtest (Reported). Academic support: Boyarchenko, Larsen and Whelan, "The Overnight Drift" (New
  York Fed staff report). OUT OF SCOPE (holds overnight; futures). Information run only, not gated
  (5 Dec 2026, QQQ and SPY daily, close to next open, our costs): the overnight effect shows up and beats
  the day session, but below our t bar; the red-day filter did not keep most of the gain as claimed, and
  2022 was not positive on QQQ. Put on the agenda for Jose and Major as a possible later rule change
  (overnight holds), not for the current test
- Mirror images of losing QQQ lines and mixes of weak lines: TESTED (batch 40). MIX-A (whole pool,
  8 members chosen on 2016-2022 only): D1, built as a desk line (mix_cards/m-qqq-mix-a.json), paper from 8 Dec 2026. MIX-N (near
  misses only, 6 members): D2 near miss, did not beat Card 2 alone. Mirrors: one was chosen and the
  mixes without mirrors did better after 2022, so reversing added nothing here
- Batch 63 (8 Dec 2026, run_batch63.py, rules committed before the run; G5 not run, market hours):
  - S21-1 VWAP Wave (Instinct transcript: trend days ride VWAP pullbacks after 3 closes beyond 2sd,
    balance days fade 2sd back to VWAP): D3 FAIL. Cause of death: negative in both halves and both
    periods on QQQ and SPY; the trend half loses most, the balance half also loses
  - S21-2 two big red 5-minute candles, short the next bar (Jose's chart idea): D2 near miss,
    recorded, not proposed. Beats its mirror-long control, positive on SPY, passes G6; fails G1/G2
    (t well below 3; 2016-2022 flat). The 1-minute version loses
  - S21-3 VWAP rejection short, 5-minute: D3 FAIL. Cause of death: loses before costs; mirror loses too
  - S21-4 lower-high break short, 5-minute (Jose's red-runs idea): D3 FAIL. Cause of death: loses
    before costs on QQQ and SPY
- S22 the M strategy (Jose's M-top short, 8 Dec 2026; rules in research/scout/S22_M_TOP_RULES.md),
  TESTED (batch 64, run_batch64.py, three entry points, best version of each chosen on 2016-2022):
  - Early (short the touch of the first peak): D3 FAIL. Cause of death: negative over 2016-2026 and
    stopped out on most trades, in every version. (Its random-short control is not valid: see the
    note below; no conclusion is drawn from it)
  - Confirmed (two red candles; best was the overshoot-then-fail version): D2 by the written gates,
    but about flat: positive only after 2023, below t 1, and not positive on SPY after 2023
  - Late (neck break, measured-move target): about flat, below t 1, fails G1, G2 and G6 (D2 at
    best, not proposed). First recorded as D3 against its random-short control, but that control is
    not valid (note below)
  - All 60 versions were negative in 2016-2022. Jose's neck rule helped (without it the line was
    worse). History book: Ms signalled before 12:00 came out about break-even, later ones lost;
    the stop was hit first on most Ms. The probability model had too few Ms to fit (under 150)
  - Note (found 8 Dec 2026, logged as an incident): the random-short controls in batches 64 and 65
    drew entry times on the days a signal fired, including times BEFORE the signal. Those days are
    picked by what the price did later, so the controls carry look-ahead and are biased. Verdicts
    above do not rely on them; future batches draw random entries only at or after the signal time
- Batch 65 (8 Dec 2026, run_batch65.py, rules committed before the run; five ideas from the
  short-strategy search, sources Reported):
  - S23-1 green-to-red short: D3 FAIL. Cause of death: about zero on QQQ, negative after 2023 and
    negative on SPY; its random-short control is not valid (look-ahead, note above)
  - S23-2 Raschke wide-range reversal climax short: D3 FAIL. Cause of death: loses before costs on
    QQQ and SPY in both periods; the long mirror also loses
  - S23-3 Brooks Low 2 at the 20 EMA short: D3 FAIL. Cause of death: negative, no better than its
    mirror, fragile to costs
  - S23-4 first red day (filtered green-to-red): D2 near miss by the gates, but about flat, few
    trades, negative after 2023 and on SPY
  - S23-5 overbought-day short (RSI2 above 95, same day): D2 near miss by the gates, but it worked
    only up to 2022 and lost from 2023 on QQQ and SPY
  - Information only: the mirror of S23-5 (QQQ long open to close after a daily RSI2 below 5) was
    positive in both periods but below t 3; a possible separate idea for the queue, not tested as
    a gated line
- Batch 66 and 66b (8 Dec 2026, run_batch66.py / run_batch66b.py; the M strategy part 2, from the
  worldwide sweep Jose relayed: Japan's modori-uri and RSI divergence, Germany's retest entry; Reported):
  - Confirmed entry plus RSI divergence (5- and 15-minute): D3 FAIL. Cause of death: negative and no
    better than random shorts taken at or after the signal; the 15-minute versions had too few trades
  - Retest entry, first written with the stop above the second high: no trades at all (a rule-design
    error: with a measured-move target the reward is below the risk by construction; logged as an
    incident). Re-tested in 66b with two tighter stops, rules fixed before that run
  - Retest entry with the stop above the retest bar (66b): D2 near miss, recorded, not proposed. The
    best M version so far and above its random-short control, but well below t 1.5, small after 2023
    and flat on SPY. A second attempt at the same entry, so it also carries less weight
- Batch 67 (8 Dec 2026, run_batch67.py, rules committed before the run; new strategies from a 17-strategy
  library Jose relayed, sources Reported; stock lines on a 13-stock hindsight list):
  - S24-1a oversold bounce, 13 stocks: NOT TESTABLE AS WRITTEN. Its daily conditions (RSI below 30,
    below the lower band, yet above the 200-day) together fired once in eleven years
  - S24-1b QQQ long after RSI2 below 5, only above the 200-day: D2 near miss, recorded, not proposed.
    Small, negative after 2023 and negative on SPY; the 200-day filter did worse than the plain
    RSI2 below 5 information line seen in batch 65
  - S24-2 intraday bull flag, QQQ and 13 stocks: D3 FAIL. Cause of death: negative before costs; no
    better than random longs after the same signal; positive in only 5 of 13 stocks
  - S24-3 Bollinger squeeze breakout, QQQ and 13 stocks: D3 FAIL. Cause of death: negative before
    costs on QQQ, SPY and the stocks
  - S24-4 small gap-fill fade with a stall, QQQ: D3 FAIL. Cause of death: negative before costs; the
    stall filter did not fix the tested gap fade
  - S24-5 red-to-green, 13 stocks: D3 FAIL. Cause of death: clearly negative (positive in 2 of 13
    stocks), as on QQQ in batch 65
  - Already tested before, not rerun: gap-and-go, opening-range breakout and fade, floor pivots, VWAP
    band fade, VWAP reclaim and trend pullback, dead cat bounce (as S21-4), H2 pullback (as S23-3
    mirror). Out of scope: parabolic short on stocks. Not yet tested: ABCD (low priority)
- Batch 68 (8 Dec 2026, run_batch68.py, rules committed before the run; the "EMA VWAP cross" from a video
  transcript Jose pasted, Reported; the presenter's settings came from optimizing on the same history,
  not repeated here):
  - S25-1 VWAP cross in, EMA 9 out, 3-minute bars, QQQ long only and long/short: D3 FAIL. Cause of
    death: negative before costs, in both periods, on SPY too, and no better than random entries
    taken at or after the same signals. Several trades a day, so costs make it far worse
  - Information lines (not choosable): EMA 21 and the plain 3-minute VWAP cross also negative. The EMA
    exit made the plain VWAP cross worse, not better. Card 4 (1-minute VWAP cross) already failed on costs
- Batch 69 (8 Dec 2026, run_batch69.py, rules committed before the run; the four M rule sets and the
  equal-highs measurement from reports/Double top M strategy worldwide.md, all Judgment from Reported
  sources):
  - Measurement (information): equal second highs were traded through later the same day no more often
    than ordinary lower second highs. The "equal highs are a magnet" claim (auction theory, ICT) is not
    supported on QQQ 5-minute bars. Busted Ms happened less often than Bulkowski's daily-chart figure
  - RS-1 weak return to the neck (volume tests, sell-stop entry, half-height target, time stop): TOO FEW
    TRADES. No version reached 40 trades in 2016-2022; information only
  - RS-2 M at the first-hour high failing 10:30-11:30: D3 FAIL. Cause of death: flat overall, negative
    after 2023, no better than random shorts after the same signal, negative on SPY
  - RS-3 sweep of equal highs then a sharp break (ICT plus Turtle Soup): NOT TESTABLE AS WRITTEN. A
    handful of setups in eleven years
  - RS-4 neck break with Brandt's breakout-bar stop: D2 near miss, recorded, not proposed. Best version
    (5-minute long black candle with volume, stop at the candle's open): positive in both periods, above
    its random-short control, positive on SPY and at double costs, but far below t 3 and few trades. The
    15-minute close version was negative. About the same strength as the 66b retest line
  - STOPPING RULE MET (written in the report before the run): no rule set was positive on 2016-2022 with
    t of at least 2 and positive from 2023. The M family is closed for new research versions after about
    140 tries. The 66b retest shadow watcher keeps running as Jose asked; it is information only
- Seen and skipped as tested (8 Dec 2026): a second video of the same EMA VWAP cross (a different account
  reusing the first video's footage, Reported) claiming a bot backtest since January 2025. Its stated rule
  is exactly S25-1 (batch 68); the claimed trade count and win rate do not match that rule on QQQ over
  the same window, so the bot must use conditions the video does not show. Nothing new to test
- Batch 71 (9 Dec 2026, run_batch71.py, rules committed before the run; a third EMA/VWAP video Jose pasted,
  Reported; the source trades options, tested here on QQQ shares):
  - S25-2 EMA 9 crossing session VWAP (OHLC4) to enter, a close through the EMA 9 to exit, 3- and
    5-minute bars, long and short: D3 FAIL. Cause of death: negative before costs on both time frames,
    in both periods and on SPY, and worse than random entries taken at or after the same signals. The
    calls-only side also loses. With Card 4 and batch 68, the EMA/VWAP cross family is done on QQQ
- Batch 72 (8 Dec 2026 after the close, run_batch72.py, rules committed before the run; the traderdrysdale
  "VWAP bounce, setup number four" reel Jose relayed, Reported; same trader as S21-1):
  - S21-1b VWAP bounce, trend days only, first test only, 5-minute: D3 FAIL. Cause of death: about break-even
    before costs and negative after them, in both periods and on SPY; most trades end at the stop. It does a
    little better than random entries taken after the same signals, and first test only loses much less than
    taking every test (so his "first test only" advice is right in direction, but it does not make money)
- Batch 72b (8 Dec 2026 after the close, run_batch72b.py, rules committed before the batch 72 result was seen;
  two details read from the reel's chart frames Jose sent, Reported):
  - S21-1b RIDE (no target: hold to the stop or 15:55): D2 near miss by the formula, recorded, not proposed.
    It beats random entries, but the gain sits only in 2016-2022, where its band was chosen; from 2023 it
    loses with a t past -2, it loses at 2 cents and on SPY, and it fails every gate. Judgment: no edge
  - S21-1b NEAR (a pullback that stops just short of VWAP counts): D3 FAIL. Cause of death: negative before
    costs, in both periods and on SPY
  - S21-1b BOTH (RIDE and NEAR): D2 near miss by the formula, same pattern as RIDE (2016-2022 only, loses
    from 2023, at 2 cents and on SPY). Judgment: no edge
  - S21-1c (batch 72c, run_batch72c.py, rules committed before the run; one more frame Jose sent: "wait for
    acceptance outside the VWAP band, look for the first pullback", the pullback going to the 1 sigma band,
    not to VWAP): first pullback to the 1 sd band, 5R target or ride: D3 FAIL. Cause of death: negative
    before costs with either exit, in both periods, worse than random entries after the same signals; most
    trades end at the stop. SPY is about flat
  - With batch 63, this trader's VWAP wave and bounce family is done on QQQ
- Batch 74 (8 Dec 2026 after the close, run_batch74.py, rules committed before the run; Jose asked for the
  same setups on Apple, Tesla and the 100 big Nasdaq stocks): S21-1b, S21-1b RIDE and S21-1c, long only, the
  QQQ settings unchanged, on the no-hindsight top-100 list (5-minute, Nov 2021 to Dec 2026) and the ten
  biggest of 2016 (1-minute, 2016-2026): all three D3 FAIL. Cause of death: negative before costs on both
  samples, worst from 2023, and no better than random entries after the same signals (the band pullback is
  worse than random). AAPL and TSLA alone were positive under RIDE but far below t 2, and they were named
  with hindsight; information only. The family is done on stocks too
- Batch 75 (9 Dec 2026 overnight, run_batch75.py, rules committed before the run; scout run 23 pick):
  - S27-1 pre-earnings lottery run-up, stocks long only (top-100 list, 5-minute, late 2022 to Dec 2026;
    travel on the ten biggest of 2016): D2 near miss by the formula, recorded, not proposed. Positive, beats
    every event and random sessions of the same stocks, and the low group loses (the papers' direction),
    but t is far below 1 with deep drawdowns, so the line itself is mostly noise; travel about flat.
    Information: random day sessions of these volatile stocks lose heavily, and the overnight move before
    reports is no larger for the high group than for all events
- Batch 76 (9 Dec 2026 overnight, run_batch76.py, rules committed before the run; scout run 24 pick):
  - S28-1 volatility-control lagged close flow, QQQ 15:30 to the close in the sign of the modelled flow
    (lag 2, top fifth of days): D2 near miss, recorded, not proposed. Beats random sides on the same days
    and the every-day version, positive on SPY and under G6; fails G1 and G2 (t well below 3), and without
    its 5 best days it is about flat. Information only (chosen after the fact, so not a new line without
    fresh data): the lag 1 version is strong from 2023, and trading the same days in the sign of the day's
    own move loses (the close tends to fade the day on these days)
- Batch 83 (9 Dec 2026 late evening NY, run_batch83.py, rules committed before the run; Jose: "Go for it"
  to an order-flow test on 1 to 2 years of real QQQ trades). Step 2 of batch 48's plan (batch 48 inferred
  flow from bars; this one measures it from every consolidated trade, tick rule, off-price prints dropped):
  - OF-T: a 5-minute bar (09:35 to 14:55 starts) whose buy-minus-sell imbalance is in the top 10% of the
    previous 20 sessions and that closes up in the top quarter of its range: long at the next minute,
    stop under the bar, out after 30 minutes or 15:55 (mirror short). Sample 2024-12-02 to 2026-12-02.
    Controls: a price-only twin (same rule with the bar's return in place of the imbalance; OF-T must
    have the higher t) and random entries. G2 adapted to two years (each year positive, the second with
    t >= 2). A pass means only "worth a 10-year run". Result: FAILED (D3), all gates (G1, G2, G3, G4, G6). Cause of death: buying (or selling) after a bar where real buyers (or sellers) dominated did not pay after costs in either year, did no better than random entries with the same stops, and was negative on SPY; it was negative before costs. Order flow matches the same bar's move (moderate correlation) but does not predict the next 30 minutes. Info lines: fading the same signals was worse; 15 and 60 minute holds, imbalance alone, flow-versus-price divergence and big trades (5000+ shares) alone all lost. Same verdict as batch 48 (order flow estimated from bars), now on real trade data. Do not retest without a new mechanism.
- Batch 82 (9 Dec 2026 late evening NY, run_batch82.py, rules committed before the run; Jose: "The test for
  skip opening range breaks. Yes, make that into a new card"):
  - 46V: Card 46 exactly as running, plus no trade on a day that opens inside yesterday's value area
    (batch 81's value area). Card 46 itself unchanged. Must beat Card 46 on t and beat random skips of
    the same number of days. Result: D3 FAIL (no better than Card 46 itself). Cause of death: on Card 46
    the inside-value days are NOT the losers; their trades earn about the same per trade as the rest, so
    skipping them only shrinks the card (t falls from 3.25 to 2.79) and it is no better than skipping the
    same number of days at random. The "room" version is weaker still. The plain opening-range break's
    inside-value losses (batch 81) do not carry over to Card 46's bands. Card 46 stays as it is; no card
- Batch 81 (9 Dec 2026 late evening NY, run_batch81.py, rules committed before the run; Jose's yes to test what
  the "VWAP reference pack rev 2" (from Instinct, Reported) marks as untested here):
  - V: 15-minute opening-range break taken only with room (long when the day opened above yesterday's
    value area, short when below), stop the other side, target 1R; plain break as the bar (pack 8.7)
  - D: Dalton 80% rule (open outside yesterday's value area, two 30-minute closes back inside, trade to
    the far edge; pack 3.2 and 8.6)
  - I: initial-balance failure (first close outside the 09:30-10:29 range, then a close back inside,
    trade back to the midpoint; pack 7.5, failure version only)
  - Value area from 1-minute bars ($0.05 rows, 70%, CBOT two-row method); exact-from-trades check on 12
    sample days as information. Results (QQQ SIP 2016-2026, output kept local):
  - V: D3 FAIL. Cause of death: negative before costs and below random entries; the "room" filter does
    cut the plain break's losses (the plain break loses, worst on inside-value days, as the source said),
    but what is left is flat, not positive. The filter explains losses, it does not create a profit
  - D: D3 FAIL. Cause of death: negative before costs in both periods; the far edge is reached about as
    often as a price the same distance the other way (a coin flip, as the published futures re-count
    found). The POC target, 60% and 80% value areas all lose. SPY slightly positive, far below t 2
  - I: D3 FAIL. Cause of death: negative at 1 cent, fails SPY and G6; it beats random entries only
    because random entries with the same stop lose more. The continuation version is flat after costs.
    Information: the failure on above-value days loses clearly
- Batch 81b (9 Dec 2026 late evening NY, run_batch81b.py, rules committed before the run; two complete rules
  from the traderdrysdale reels in Instinct's 9 Dec inventory, Reported):
  - F: failed breakout back to yesterday's POC (open outside yesterday's value, a close back through VWAP
    and back inside value from 09:45, stop at the day's extreme, target yesterday's POC; long mirror)
  - M: "Madonna", the first test of the initial balance edge after 10:30 with a close back inside, target
    the IB midpoint, stop beyond the test bar; 2nd and 3rd tests as information (his touch-decay claim).
  Results (QQQ SIP 2016-2026, output kept local):
  - F: D2 near miss, recorded, not proposed. Beats random entries, positive on SPY and at 2x costs (G6),
    but far below t 3 and 2023+ below t 2. Most trades reach the POC (high win rate, small wins); after
    costs the average trade is close to zero. Short side (his reel) and long mirror both small positives.
    Target the far value edge instead: negative overall
  - M: D3 FAIL. Cause of death: negative before costs, no better than random entries, fails SPY; the
    test bar's extreme is too close a stop and most trades are stopped (win rate in the low teens). His
    touch-decay claim does not show: the 2nd test loses more than the 1st, the 3rd a little less; all lose
- Batch 81 exact check (information): value areas built from every consolidated trade disagree with the
  bar approximation by tens of cents to several dollars when all trades are kept, because large prints
  that do not set the last sale (average price, contingent, derivatively priced, out of sequence) carry
  stale prices. A trade-level profile has to drop those prints. Cleaned (--clean, 12 days): value-area
  edges agree with the bar approximation to about 10 cents (median), the POC less well (median about 60
  cents; a flat profile moves its peak easily), and the next day's open is classed differently on 2 of
  12 days. The bar approximation is fair for the edges, rough for the POC; F's POC target carries that
  caveat. A full trade-level rerun would need every trade for about 2,700 days (not run)
- Batch 80 (9 Dec 2026 after the close, run_batch80.py, rules committed before the run in c31ade4; Jose's
  yes in the live session to test the buying-climax short that batch 79 hinted at):
  - BCS-1 Buying-Climax Short (QQQ runs up fast from the open, one 5-minute candle on 2 or 3 times normal
    volume marks the climax, short when price breaks that candle's low or after two red candles, stop over
    the climax high, target halfway back, VWAP or 2R, optional quick exit; 48 versions, chosen on
    2016-2022): FAIL in practice (the code's label is D2 near miss: it beat random entries and survives
    costs, but G1, G2 and G4 fail). Cause of death: real climaxes are rare (about six a year), most
    versions lose in the choosing period, and the best one is close to flat both before and after 2023,
    with most trades ending on the quick exit. The volume test does help: the same rule without it loses
    clearly and random entries lose too, so the climax candle carries a little information, just not
    enough to trade. The SPY travel test loses. Information only: not a line, no card
- Batch 79 (9 Dec 2026 midday, run_batch79.py, rules committed before the run; Jose's idea from the live
  session, named by him "opening reverse counter trade"):
  - ORC-1 Opening Reverse Counter-trade (first big move from the open by 10:30, then 2 or 3 five-minute
    candles against it, trade the counter move with a stop past the extreme, target halfway back, VWAP
    or the open, optional quick exit on 2 candles against; 72 versions, chosen on 2016-2022): FAIL in
    practice (the code's label is D2 because it beat random entries, but G1, G2, G3 and G6 all fail).
    Cause of death: almost every version loses in the choosing period, and the best one is flat and
    negative from 2023; on QQQ the opening move tends to carry on more than it swings back, as batch 44
    found for the first hour. Information only (post-hoc, not a line): the short side after up drives was
    mildly positive from 2023 while the long side after down drives lost; a buying-climax short would be
    its own new card with rules written first
- Batch 78 (9 Dec 2026 before the open, run_batch78.py, rules committed before the run; Jose asked to test
  the lag 1 version on fresh data):
  - S28-1 lag 1 on IWM and DIA, instruments batch 76 never used (the 1-minute data has no new period yet):
    PARTLY, recorded, not proposed. Both beat random sides and both are positive from 2023 (the years where
    QQQ showed it), but both lose in 2016-2022, IWM turns negative at 2 cents and the half-and-half line is
    far from the bar on the full period. Judgment: the effect lives in 2023 and later only, and the four
    index funds share the same closing flows, so this is not independent proof; only a forward record can
    settle it. One new signal day since the data ends (8 Dec, long): a small loss on all three funds
- Batch 77 (9 Dec 2026 before the open, run_batch77.py, rules committed before the run; scout run 25, the
  helper's second choice because S29-1 needs a sourced peer map):
  - S29-2 10-minute overreaction followed for 10 minutes, stocks long (top-100 list 5-minute 2021-2026; the
    ten biggest of 2016 on 1-minute bars 2016-2026): D3 FAIL. Cause of death: negative before costs on both
    samples and in both periods, and no better than random later bars; following a 10-minute jump does not
    pay on these stocks (batch 20 found the reversal side tiny too)
- Batch 73 (8 Dec 2026 after the close, run_batch73.py, rules committed before the run; scout run 22 pick):
  - S26-1 Noon Curve (box 09:30-11:59, stop entry at the extreme printed last from 12:00 to 15:00, stop at
    the box midpoint, out 15:55): D2 near miss, recorded, not proposed. Not better than random entries
    after the same fills, nor than breaking either way: the order filter adds nothing at noon
  - S6-2 first hour by order (the same rule on 09:30-10:29, orders from 10:30): D2 near miss, recorded, not
    proposed. Passes G3, G4 and G6 (the order filter does add here; the mirror loses), fails G1 and G2.
    The source's first-break odds reproduce on QQQ (Verified, run output), but much of that is distance
    to the nearer extreme. Wide first-hour days carry most of the gain: information only; a filter on it
    would be chosen after seeing the result, so it is not a new line without fresh data
