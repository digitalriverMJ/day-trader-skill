# Learner v1 (DRAFT): a self-learning paper window that picks which tested cards to trade

Status: DRAFT for Jose and Major. Not pre-registered, not approved, not running. Nothing here trades until
Major says yes and the final version is committed before its first run.

Source: Jose, 26 Dec 2026: "add another strategy window where self-learning AI that changes trades by itself.
I want to have a window where AI does have that." Then: "ok lets start writing the rules for this window".

## 1. What it is, in one paragraph

A new window (W7 "Learner") on its own new Alpaca PAPER account. It runs the same 11 tested lines as W2
(free-shadow-live-v1: JB-1, Card 46/46C, Card 2, Control, Mauricio v1, O1, and the MP versions on QQQ and
TQQQ, signals imported from research/free_shadow.py, not copied). When a line signals, the Learner decides how
much to risk on it: full ($100), half ($50) or a quarter ($25). It decides from what it has learned about that
line in that kind of market. It learns every night from the day's closed trades. It never writes new entry or
exit rules, never adds cards, and never changes its own safety limits.

## 2. What it looks at (the context)

- The market read at the signal (research/chop_reader.py, chop-reader-v1, last read at or before the signal):
  CURRENT up, CURRENT down, MIXED, ROUGH, or PRE-10:00 (before the first read).
- The trade direction relative to a CURRENT read: with the current, or against it.
- Nothing else in v1. More inputs means more ways to fit noise.

So each "cell" is: line x market read (x with/against for CURRENT). About 11 x 5 cells.

## 3. How it learns (the rule, fixed for v1)

- For each cell it keeps a running estimate of the average R after full costs (fills plus fees), with its
  uncertainty: a Bayesian normal estimate.
- Starting point (prior): the 10-year backtest trades of that line, joined to replay market reads from the
  same chop_reader code, counted as at most 30 trades of weight. So day one starts from 10 years of evidence,
  and live trades then move it.
- Live updates: every night after the close, from the trade table, using that line's closed trades in ALL
  windows that run it unchanged (W1, W2, W3 and W7), each trade once. Never during the session.
- Decision at a signal (Thompson sampling): draw one value from the cell's estimate.
  - draw above +0.10 R: full size ($100 risk)
  - draw between -0.10 R and +0.10 R: half size ($50)
  - draw below -0.10 R: quarter size ($25)
  It never skips a signal completely, so every cell keeps learning (the quarter size is the exploration).
- Exits are the line's own rules unchanged (stop, take, signal exit, flat time). The take scales with the
  size so the reward-to-risk of the line stays the same (half size: half the $ take).

## 4. Hard limits it can never change

- Alpaca PAPER only; refuses any account number that is not W7's own (W1-W6 accounts listed and refused).
- QQQ and TQQQ shares only. No options, crypto, futures, no overnight holds.
- At most $100 risk per trade; at most $300 loss per day, then no new entries (exits never blocked).
- At most 3 open lines in the same direction at once.
- Flat at 15:54 ET (12:54 on early-close days); no new entries after 15:30 (12:30).
- Every order follows the desk sequence and is account-checked before it is sent.

## 5. What is logged (so the brain and Major can see what it learned)

- Every decision: time, line, market read, the cell's estimate (mean, uncertainty, trades behind it), the draw,
  the size chosen, and why.
- Every night: the table of cells before and after the update, saved with the date. Nothing is overwritten.
- Its trades go into the desk trade table like every window (window W7).

## 6. Test before it goes live (to be pre-registered with the final version)

Walk-forward on 10 years of QQQ 1-minute data, full costs:
- The Learner starts with no prior, learns only from past trades, and decides each day going forward.
- Compared with "take every signal at full size" (that is W2 sized the same) over the same days.
- PASS needs all of: higher net $ after costs; a smaller or equal worst drawdown; the same result in at least
  2 of 3 random cuts of the years; and a blind rebuild of the code giving the same trades.
- FAIL is kept and reported to Major. (Jose, 26 Dec: the start does not wait for this test; see section 9.)

## 7. How it is judged live

- Same 7-week run as the other cards from its first day, no switch-off rule, full costs.
- Judged against W2 over the same days: net $ after costs and worst drawdown.
- Learning that does not beat W2 means the learning did not help, however clever it looks.

## 8. What changes need

- The learning above is the only thing that changes by itself, and only the size per cell.
- Any change to the rule, the inputs, the thresholds or the limits is a new version (learner-v2), written down
  and committed before it runs, with Jose's and Major's yes.

## 9. Jose's answers (26 Dec 2026), Major still to say yes

1. Sizes: "full": read by the desk as the full set, full / half / quarter of $100 (Jose to correct if he meant
   full size only, which would leave the Learner nothing to change).
2. W1's and W3's trades count in the learning: "yes".
3. Prior weight of 30 trades of 10-year backtest evidence per cell: "yes".
4. Start: "straight away, nothing like jumping into the sea to learn how to swim". So no shadow week: W7 starts
   with real paper orders on its first day, once Major says yes and the account and keys are ready. This
   replaces Jose's 19 Dec "shadow first" rule for W7 only. The walk-forward test in section 6 still runs before
   the first day and its result goes to Major, but it no longer blocks the start.
   "Teach that window that": the Learner explores most when it knows least (Thompson sampling draws widely
   from uncertain cells), so in its first weeks it will try every line at every size often, and settle as
   evidence builds.
