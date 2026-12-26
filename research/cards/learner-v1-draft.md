# Learner v1 (DRAFT): a self-learning quant window with its own strategies

Status: DRAFT. Not pre-registered, not approved, not running. Jose's answers are in; Major has not seen it yet
(Jose shows him when he is online). Nothing here trades until Major says yes and this version is committed
before its first run.

Window: W4 (was "Shorts JM", paper account PA31UCWGG). Jose, 26 Dec 2026: "use JM SHORTS window for this
window". The shorts card shorts-jm-c2short-v1 and its harness test stop there when the Learner starts (kept on
file, not deleted). W4's market-data key (HTTP 401) must be fixed first.

## 0. Jose's words (26 Dec 2026), the source of every rule below

- "add another strategy window where self-learning AI that changes trades by itself"
- "its core rule, to immerse itself into 10 years of data to become the very best day trader it can, to create
  what we humans call curiosity, and go out into the internet and find first where to learn about trading, this
  decision is made by the window"
- "i need the window to become a maths, and all sub trees of this skill, probabilities, basically QUANT maths,
  polymath"
- "this window's sole purpose is to out trade in profit the other windows but the strategies can never be the
  same as the other windows"
- Sizes: "ok 25 %" (full / half / quarter). Learning from other windows' trades: "yes". Prior from 10 years:
  "yes". Start: "straight away, nothing like jumping into the sea to learn how to swim".

## 1. Purpose (the one goal)

Make more net profit, after full costs, than every other window (W1, W2, W3, W6, and W5 once it trades), with
strategies of its own, inside the hard limits in section 6.

## 2. Two parts: the researcher (night) and the trader (day)

- The researcher is the W4 Claude session outside market hours. It studies, invents, tests and writes cards.
  It decides itself what to read and what to test (Jose: "this decision is made by the window").
- The trader is a fixed Python runner during the session. It trades only the W4 cards that are committed and
  live that day, exactly as written, and sizes them with the learner in section 5. Nobody, the AI included,
  improvises a trade during the session. This keeps every trade explainable and every result honest.

## 3. Curiosity: what the researcher does every night and weekend

1. Reads: trading and quant sources it chooses on the hosts this environment allows (arXiv, SSRN, Quantpedia,
   CBOE, NY Fed, Federal Reserve, SEC, BLS, FRED, university pages, Gutenberg/HathiTrust/archive.org books,
   GitHub). It keeps a reading log: what it read, why, what idea it took.
2. Learns the maths: probability, statistics, time series, market microstructure, volatility, risk and sizing
   (Kelly and fractional Kelly), multiple testing and overfitting (deflated Sharpe ratio, probability of
   backtest overfitting, White's reality check), Bayesian updating. Its notes go into a W4 study file.
3. Asks questions of the 10 years of QQQ and TQQQ 1-minute data and of every window's live trade table:
   which hours, which market reads, which moves pay, and why trades fail.
4. Turns each idea into a written hypothesis, then a card, then a test (section 4).
5. Keeps a ledger of every idea and every test, passes and fails both. Nothing is deleted.

## 4. Its own scientist's rules (it may never break these, because they are what stop it fooling itself)

- Locked hold-out: the last 2 years of data are sealed. Ideas are built and tuned on the older 8 years only.
  A card reaches the hold-out once, after its rules are committed; if it fails there it is a FAIL, kept.
- Counting tries: every variant tried counts. The bar rises with the number of tries (deflated Sharpe), so
  trying 500 things does not produce a "winner" by luck.
- Full costs always: real fills (spread and slippage) plus fees, plus a stress of 2 cents a share each side.
- Pre-registration: a card's rules are committed to git before its hold-out test and before its first live
  trade. Changing a live card means a new version, committed first.
- A PASS needs: positive net result on the hold-out after costs, a deflated Sharpe above zero, the same sign in
  at least 2 of 3 random cuts of the years, and its trades reproduced by a blind rebuild of its code.

## 5. Different from the other windows (Jose: "the strategies can never be the same")

- No W4 card may use the same entry rule as any card in W1, W2, W3, W5 or W6 (Card 2, Control, O1, Mauricio v1,
  the MP versions, JB-1, Card 46/46C, Lag-1, E1 to E8, the news card, the shorts card).
- Overlap check before going live: on the 10 years, at most 30% of a W4 card's trades may share the same
  direction and the same 30 minutes as a trade from any existing card. Above that it counts as a copy and is
  refused.
- It may learn from the other windows' trades (Jose: "yes"), but only as evidence, never by copying a card.

## 6. Hard limits (it can never change these; they need Jose's and Major's written yes)

- Alpaca PAPER only, account PA31UCWGG only; refuses W1, W2, W3, W5, W6 accounts. Never Live.
- QQQ and TQQQ shares only. No options, crypto, futures. No overnight holds.
- At most $100 risk per trade. At most $300 loss per day, then no new entries (exits never blocked).
- At most 3 open trades in the same direction. Flat at 15:54 ET (12:54 on early-close days). No new entries
  after 15:30 (12:30).
- Every order account-checked before it is sent; keys only from the environment.

## 7. The sizing learner (the part that learns during the 7 weeks)

- For each W4 card x market read (chop-reader-v1: CURRENT up/down, MIXED, ROUGH, PRE-10:00) it keeps a Bayesian
  estimate of the average R after costs. Start: the card's 8-year backtest, worth 30 trades. Updated every
  night from live trades, never during the session.
- At a signal it draws from that estimate (Thompson sampling): above +0.10 R full ($100 risk), between -0.10
  and +0.10 R half ($50), below -0.10 R a quarter ($25). It never skips, so it keeps learning; it tries most
  where it knows least.

## 8. Start: "straight away"

- No shadow week. As soon as Major says yes, the account works and the researcher has its first card that
  passes section 4 and section 5, W4 trades it with real paper orders.
- New cards start at a quarter size ($25 risk) for their first 20 live trades, whatever the learner says:
  jump in the sea, but in the shallow end first.

## 9. How it is judged

- Same 7-week run and the same full costs as every window, from W4's first trading day.
- Daily and weekly: W4's net $ after costs against each other window over the same days, and its worst
  drawdown. The learning loop reports it with the others.
- Its research ledger (ideas tried, passed, failed) is shown to Jose and Major every Friday.

## 10. Still to settle

- Major's yes on the whole window (Jose shows him this file).
- Jose: fix W4's market-data key (the 401), with both W4 keys saved by Jose in W4's environment, never in chat.
- Whether the shorts card shorts-jm-c2short-v1 is retired or moved to another window.
