# Learner v1: a self-learning quant window with its own strategies

Status: PRE-REGISTERED, committed before any W4 idea was tested. Jose: yes (26 Dec 2026). Major: yes, relayed by Jose
in the desk chat on 26 Dec 2026 ("Major said yes"). Paper only. No W4 card exists yet, so nothing trades yet.
Built in research/learner/: lab.py (tests), trader.py (paper orders), selftest.py and selftest_trader.py.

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
  live that day, exactly as written, and sizes them with the learner in section 7. Nobody, the AI included,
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

- Locked hold-out: every day from 26 Dec 2024 on is sealed. Ideas are built and tuned on the older years only.
  Honest limit: the desk already studied those 2 years for other cards, so they are sealed for W4's ideas, not
  untouched. Only live paper trades are truly new.
  A card reaches the hold-out once, after its rules are committed; if it fails there it is a FAIL, kept.
- Counting tries: every variant tried counts. The bar rises with the number of tries (deflated Sharpe), so
  trying 500 things does not produce a "winner" by luck.
- Full costs always: real fills (spread and slippage) plus fees, plus a stress of 2 cents a share each side.
- Pre-registration: a card's rules are committed to git before its hold-out test and before its first live
  trade. Changing a live card means a new version, committed first.
- A PASS needs, in this order: on the older years, net profit after full costs, also under the 2-cent stress, at
  least 100 trades, and better than 95% of 200 random-timing copies of itself; then one look at the sealed years
  with net profit after costs, and profit in at least 2 of 3 random cuts of all the weeks; then a blind rebuild (a
  separate agent, from the card's words only) that gives the same trades.
- Correction to the draft: it asked for "a deflated Sharpe above zero". That number is a probability and is always
  above zero, so the rule tested nothing. It is now printed for every card, with the count of all ideas tried, and a
  card under 0.95 is labelled UNPROVEN in every report. The random-timing test above is the added hurdle.

## 5. Different from the other windows (Jose: "the strategies can never be the same")

- No W4 card may use the same entry rule as any card in W1, W2, W3, W5 or W6 (Card 2, Control, O1, Mauricio v1,
  the MP versions, JB-1, Card 46/46C, Lag-1, E1 to E8, the news card, the shorts card).
- Copy check in the lab: a W4 card is refused if over 30% of its trades enter the same way in the same half hour as
  any one existing card AND that is at least 1.5 times what chance gives. (The second half was added while building:
  JB-1 trades so often that even coin flips meet it more than 30% of the time.) Checked against Card 2, O1, their MP
  versions, JB-1, W3's Card 2 and O1, and the EMA cards. Card 46/46C, Mauricio v1, Control, Lag-1 and the news card
  have no saved 10-year entry list, so for those the "same entry rule" ban above is checked by reading.
- Amendment 1 (26 Dec 2026, written before any W4 idea was tested; Major to be told). Jose: "JB-1 trades off course
  can be evolved into a new strategy, same for the 6 strategies in the other". So W4 may take JB-1 or any other
  window's card as a PARENT and evolve it. The child is a new card with its own id that names its parent, and it goes
  through every test in section 4. It must decide its entries differently: the "same entry rule" ban and the copy
  check still apply. A parent with only a filter, a new stop or a new size on top enters at the same moments, so it
  is a copy, not a child. The parents keep running unchanged in their own windows.
- It may learn from the other windows' trades (Jose: "yes").

## 6. Hard limits (it can never change these; they need Jose's and Major's written yes)

- Alpaca PAPER only, account PA31UCWGG only; refuses W1, W2, W3, W5, W6 accounts. Never Live.
- QQQ and TQQQ shares only (the lab has 10 years of QQQ bars only, so v1 cards trade QQQ). No options, crypto, futures. No overnight holds.
- At most $100 risk per trade. At most $300 loss per day (realised loss + open risk + the new trade's risk), then no new entries (exits never blocked).
- At most 3 open trades in the same direction. Flat at 15:54 ET. No new entries after 15:30.
  Early-close days are not traded.
- Major's take: a trade banks at 1R at most (+$100 at full size, +$50 at half, +$25 at a quarter).
- Every order account-checked before it is sent; keys only from the environment.

## 7. The sizing learner (the part that learns during the 7 weeks)

- For each W4 card x market read (chop-reader-v1: CURRENT up/down, MIXED, ROUGH, PRE-10:00) it keeps a Bayesian
  estimate of the average R after costs. Start: the card's 8-year backtest, worth 30 trades. Updated every
  night from live trades, never during the session.
- At a signal it draws from that estimate (Thompson sampling): above +0.10 R full ($100 risk), between -0.10
  and +0.10 R half ($50), below -0.10 R a quarter ($25). It never skips, so it keeps learning; it tries most
  where it knows least. A cell with under 30 backtest trades starts from the card's overall average.
- Each draw is seeded by date, card and minute, so anyone can recompute and check it.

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

## 10. Before the first trade

- Jose: W4's market-data key (the 401) and the research sites on W4's allowed hosts, both in W4's environment.
- W4: download the bars, run both self-tests, then find a first card that passes section 4 and section 5.
- The shorts card shorts-jm-c2short-v1 is retired from W4 (it never placed an order); its files stay.

## Amendment 2 (27 Dec 2026): $100 copies of the passed cards. BUILT, NOT IN FORCE until Major's yes is recorded here

- Jose, 27 Dec 2026, typed in the desk window: "ofr the cards passed for paper tardig in windiow 4 clone the cards but
  put 100usd change the the limit". Major: pending. Section 6 asks for both, because this raises the day limit.
- Every card in live.json can get a second line, "<ID>-100", from the same file: same signal, stop, bank at 1R and
  15:54 exit, always $100 risk. For the copies, Jose waives the "first 20 trades at $25" rule of section 8.
- Limits for the copies: at most 3 open the same way, counted on their own. The $25 lines keep their own $300 day loss
  and their own count of 3, so their test is not disturbed.
- New limit for the whole window: $750 day loss (realised + all open risk + the new trade's risk), then no new entries.
- The copies prove nothing extra: they are the same trades, larger. Judge the cards on the $25 lines or on R, never on
  both added together.
- Switch: "copies_100" in live.json. It is absent until Major's yes.

## Amendment 3 (27 Dec 2026): the clean half, and the "seen by the AI" label. IN FORCE for new cards

- Jose, 27 Dec 2026, typed in the desk window, after asking what it is: "Add the rule if it make our learning better". It was measured
  first on made-up markets with no edge (research/learner/worlds.py): it lets far fewer empty rules through. It can only refuse more, never less.
- New ideas may be looked at on 1 Apr 2016 to 30 June 2020 only. 1 July 2020 to 25 Dec 2024 is the exam and is not looked at first.
- Every new card file says LOOKED = "none", "first half" or "all years", honestly. lab.py refuses a card without it and writes it in the ledger.
- Unless LOOKED is "none", gate G6 applies on top of G1 to G5: the trades from 1 July 2020 must pass net, stress and 95% of random-timing
  copies on their own. "all years" is for ideas found before this rule: same gate, but the result says NOT CLEAN.
- The label: the AI that makes the ideas remembers market days up to its training end, hidden years included. Results on such days say so.
  Only live days after a card's commit are clean proof. The label blocks nothing.
- The four live cards, their size, the limits and the number of tries do not change.

## Amendment 4 (27 Dec 2026): random copies start no earlier than the trade itself. IN FORCE for all new tests

- Jose, 27 Dec 2026, typed in the desk window: "yes, fix the check for all new tests". Window 4 found the fault, the desk confirmed it on every saved test.
- Before: for a card that waits for an event (a break, a failure), a random copy could start before the event and already carry its side. That was too hard on
  cards that follow a move and too easy on cards that fade one.
- Now: each trade's copies start at that trade's own signal minute or later. It applies to G4 and G6. Everything else about the gates is unchanged.
- Cards that enter at one fixed minute, all live cards among them, get the same copies as before. No earlier pass or fail changes, and nothing is re-tested because of it.

## Amendment 5 (27 Dec 2026): basics before any test. IN FORCE for new cards

- Jose, 27 Dec 2026, typed in the desk window: "more ideas no point carry on testing idea that fail basics tests ) that's a waste of time and tokens".
- `lab.py basics` runs the bare card on the days before 1 July 2020 only. It needs at least 45 trades there and money left after doubled costs.
- A fail closes the idea: no study, no test, no second version. The exam years are never opened for it. A pass allows `test`; both together are one try.
- Because every new card is now sifted on the first half, the clean half (G6) applies to all of them, LOOKED = "none" included.
- It can only refuse more. Every other gate, the live cards and past results stay as they are. Honest cost: a good idea with few early trades can be dropped by bad luck.

## Amendment 6 (27 Dec 2026): the last check asks the hidden years alone. IN FORCE for new cards

- Jose, 27 Dec 2026, typed in the desk window: "Yes, make them stricter, but not so strict that they fail automatically. Some maths is going to have to be used here. Probability, statistics".
- S3: from the hidden years' trades alone, the chance of a real edge must be at least 70%. S1 and S2 stay.
- A card that misses S1 or S2 fails, as before. A card that misses only S3 goes on WATCH: no orders. After 30 trades newer than its look it gets one
  `recheck`: hidden and new trades together at least 80%, or it is closed.
- It was measured on made-up cards before it was switched on (the desk's notes hold the figures). The levels 70, 80 and 30 were chosen by the desk.
- The four live cards and every card that had its look before today's rule keep their results. The blind rebuild and Jose's yes stay as they are.
- w4-new-losers: Jose, 27 Dec 2026, typed in the desk window: "watch new-losers". No orders. It may trade only after a passed `recheck`, and then his yes (enforced in lab.py).
