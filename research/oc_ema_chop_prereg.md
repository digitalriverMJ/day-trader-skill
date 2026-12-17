# EMA cards on choppy days: pre-registration (ORIGINAL CARDS window)

Written Thu 17 Dec 2026 ~16:45 ET, committed and pushed BEFORE any result of this test is computed. Contains no
results. Jose, in the ORIGINAL CARDS window: "i think ema on chopy days might work better". Research only: no orders,
no card change, no change to a live runner or trader-desk/.

## Question
Do the trader's EMA cards (the eight batch 148 lines: E1, E1-200, E7, E3, E5, E4, E8, E2) make money on choppy days,
and do they do better on choppy days than on trend days?

## Engine and trades
research/run_batch148.py, unchanged, run on this window's own copy of the QQQ 1-minute SIP bars (same file format as
research/qqq_fetch.py; RESEARCH_DATA = trader/research). Its per-trade file trader/research/batch148_trades.csv
(date, card, mode, pnl at 2 cents a share a side) is scored here; every mode it writes is reported, the T100 mode
(the window 6 cards' rule) is the one judged. Trade days and periods are batch 148's: 2016-04-01..2026-12-10, IS
2016-2022, OOS 2023-2026-12-10.

## Day types (frozen, the chop scoreboard's definitions, from each day's own bars)
CHOP: |close - open| / range <= 0.30 and the close in the middle 60% of the range.
TREND (T1): close in the top or bottom 10% of the range and range >= the median range of the 60 previous sessions.
OTHER: the rest. A trade belongs to the day it was entered.

## Reported, per card and mode
Trades, won %, $ per trade, total, t, by day type and by IS / OOS.

## Verdict rule (per card, T100 mode)
"Works on choppy days": CHOP-day $ per trade above zero in IS AND OOS, and CHOP-day t >= 2 over all days.
"Better on choppy than trend days": CHOP-day $ per trade above TREND-day $ per trade in IS AND OOS.
Eight cards are tested, so about 1 in 5 chance that one passes by luck alone at t >= 2: a pass is a candidate for a
pre-registered shadow decided by Jose and Major, not a result. As the chop study showed, a choppy day is only known
after the close, so a card that works only on choppy days still needs a way to know the day type in time.
