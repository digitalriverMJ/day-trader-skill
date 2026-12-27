# Quiet-open days: pre-registration (family quiet-open)

Written Sat 26 Dec 2026, evening New York time (27 Dec UTC), desk window. Research only: no orders, no card, gate,
window or schedule changes. Committed BEFORE any card's P&L has been split by this field. Later changes only as a
labelled AMENDMENT, committed before a re-run.

## Question
Jose: "Test quiet open days". Source of the idea: AI_trading (window 4), which found on QQQ 2016-2024 that nothing
trended after a quiet first five minutes. Do our OTHER cards lose on those days?

## Day label (known at 09:35)
m = abs(close of the 09:34 bar / open of the 09:30 bar - 1). QUIET if m < the average m of the previous 20 full
sessions, else STRONG. This is exactly the threshold in research/learner/cards/w4_open_impulse.py; no other
threshold is a trial. Bars: QQQ 1-minute, research/learner/lab.py loading (full sessions, from 2016-04-01).

## Trades
Only trades entered at 09:35 or later (the label is not known before that).
- Desk cards, 11 lines: trader/research/newbase_trades.csv, `usd` (1 cent a share a side; $100 risk; the older +$400
  take, not the +$100 take now live).
- EMA cards, 8, OWN mode: trader/research/batch148_trades.csv, `pnl_2c`.
Calendar: every labelled full session from 2016-05-02 to 2026-12-02. A day without a trade counts as $0.
Periods: dev to 2021-12-31, check 2022-2023, hold from 2024-01-01. All three have been used by earlier desk work, so
none is truly fresh.

## Trials (21, all registered and all reported)
Two groups, desk-all (11 lines added up) and ema-all (8 cards added up), and each of the 19 cards.

## Statistic and pass rule
D = mean daily $ on QUIET days minus mean daily $ on STRONG days. Welch t; bootstrap t from circular blocks of 20
days, 2,000 draws, seed 20261226. PASS ("sit out quiet days") only if ALL hold:
1. D < 0 in dev, check and hold;
2. the QUIET days' own total is below zero in dev, check and hold (else sitting out costs money);
3. t <= -3 and bootstrap t <= -3 (about 0.05 shared over 21 trials);
4. sitting out QUIET days beats at least 95% of 2,000 random sit-outs of as many days per calendar year.
Otherwise FAIL. A PASS changes nothing by itself: windows 1 to 3 are frozen to 5 Feb 2027, and it would still need the
three confirmations (random cut with full costs, truncation, blind rebuild), a new card version, and Major.

## Information only
$ per trade on QUIET and STRONG days; the same split by thirds of m / its 20-session average.

## Known limits
The 1-cent files carry no fees. JB-1 in the desk file has its older chop block on. The $750 day limit is not re-run
without the quiet days.
