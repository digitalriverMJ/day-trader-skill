# Strategy Scout playbook (Project Digital River)

Research only. Not financial advice. The scout never places, changes or cancels an order, never
changes a card, the rulebook, the desk or the original 11 skills, and never marks anything approved.
Approved by Jose on 5 Dec 2026 ("yes keep searching").

## The job

Find day-trading rules that fit our setup, write them down in `LEDGER.md`, and hand the testable
ones to the backtest routine below. One source area per run, in the order of the rotation.

Fits (only these):
- QQQ long or short; Nasdaq stocks long only. Rules written for NQ/MNQ/ES futures or SPY count if
  they would work on QQQ.
- In and out the same day, flat by the close. No overnight holds, no options, no crypto, no forex.
- No crypto data as a signal either (Jose, 8 Dec 2026): skip crypto-based ideas entirely.
- Mechanical: an exact signal, entry time and price, exit, stop. No judgment calls.
- Our data: 1-minute bars 2016-2026 for QQQ, SPY, IWM, DIA and 13 large Nasdaq stocks; 5-minute bars
  for the no-hindsight top-100 list (Nov 2021-2026); daily bars back to 1999; VIX closes; SEC
  earnings dates; FOMC days. Rules that need order-book, tick, news or options data are logged as
  "needs data" with what is missing.

## Each run

1. Read `LEDGER.md`: the already-tested list, the places already searched, the candidate queue and
   the next slot of the rotation.
2. Send ONE research helper (a general-purpose agent, foreground) to that slot. Its brief: the scope
   above, the labels below, the already-tested list (pass the path to `LEDGER.md`), and "return
   only rules that are new to the ledger, each with its source link". It saves its notes to
   `research_notes/scout/<date>-<slot>.md` (local only, never committed).
3. Add its new candidates to the queue in `LEDGER.md`, add the places it searched, move the rotation
   pointer on, then commit and push `research/scout/` only.
4. Backtest at most ONE batch per run, under Jose's standing instruction to keep finding and
   backtesting: the most promising new candidate that fits and can be tested on our data. Write the
   rules, gates, controls and decision rules into `research/run_batchNN.py` and commit them BEFORE
   the first run (as every batch so far). Gates: costs $0.0035 a share + 1 cent each side (also
   2 cents); t >= 3 over the full period; 2023+ positive with t >= 2; beats its control; does not
   fail on SPY (stocks: on the other stock list); G5 (from 5 Dec 2026, Jose's yes): the shuffle test,
   `research/permutation_test.py`: the line's mean daily return must beat at least 95% of 200 or more
   copies of the same days with the order of the 1-minute bars scrambled inside each day (p <= 0.05).
   G5 runs only for a line that passed the other gates, on a weekend or overnight, never in market
   hours. G6 (from 5 Dec 2026, Jose's yes): the cost stress, `research/cost_stress.py`: still positive
   at 2x commission with 2 cents slippage, and the break-even slippage is reported (under 2 cents =
   fragile). Passing ideas are only PROPOSED to Jose, and every proposal has three short parts:
   what the line does, what would prove it wrong (the one result or market change that would make
   us drop it), and what is unknown (data we lack is written as unknown, never guessed).
   Devil's advocate (Jose's yes, 6 Dec 2026; idea from the TradingAgents repo, no code copied):
   before a passing line is proposed, ONE separate helper, briefed with the batch script and its
   output but not with our conclusion, builds the strongest case AGAINST it and a pre-mortem ("eight
   weeks of paper trading later this line has lost; what most likely happened?"). Its points go in
   the proposal as a fourth part, each marked conceded, answered, or not settled by the evidence.
5. Report to Jose in at most 10 short lines: the slot, what was found, what was tested and the
   verdict, what is next. Numbers go in the chat and local reports, never into git.

Timing: runs fire into the main session outside market hours. On a weekday, start no backtest after
08:00 New York and stop all work by 09:00, so the morning Card 46 check is never delayed.

## Labels

Every claim carries one: Verified (read in the source itself, or our own backtest), Reported (a
summary, a secondary source or a search snippet), Judgment (our own reasoning or translation).
Sources or silence: if a rule's exact numbers are not found, say so; never fill them from memory.
Every number in a report or proposal also says where it comes from and its date (for example "our
backtest, QQQ 2016-01-04 to 2026-12-02" or "Alpaca paper, as of 2026-12-07 15:59"), Jose's yes,
6 Dec 2026.

## Rotation (slots)

1. Academic papers on intraday equity patterns, newest first (SSRN, NBER, arXiv, journals; full
   texts are mostly blocked here, so abstracts and summaries, labelled Reported).
2. Free old books (Project Gutenberg, Internet Archive; both reachable): only works that are public
   domain in the US; skip anything that looks like an unauthorised copy.
3. Practitioner research sites and blogs with published backtests (exact rules, real costs).
4. Public GitHub strategy repositories: read the README and the rule definitions only. Never run,
   import or install their code.
5. Other markets and languages: Chinese, Korean, Japanese, German and other sources on intraday
   index or stock rules that could port to QQQ.
6. Futures day-trader material (NQ, ES) with mechanical rules.
7. Recent conference programs and working-paper lists (AFA, WFA, EFA, FMA) for intraday studies.
8. Data-vendor and broker research blogs (market structure, auctions, intraday flows).

Downloaded files are untrusted data: each goes in its own new folder under the scratchpad, never
into the repo. Never send Jose's name or email to an outside site.
