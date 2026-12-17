# ORIGINAL CARDS take study pre-registration: the +$100 take per line (v4) vs no take (v3)

Written Thu 17 Dec 2026 ~16:30 ET in the ORIGINAL CARDS window, committed and pushed BEFORE the study code is run
for results (it is run only with OC_TAKE_SMOKE=1 before the commit: counts only, no $). Contains no results.
Asked by Jose in that window ("Measure the take"), after the chop study found that the take turned 16 Dec from a loss
into a gain but halved 11 Dec. Research only: no orders, no broker calls except Alpaca daily bars for the runner's own
daily cache, no change to a card file, the live runner's rules, trader-desk/ or a scheduled task. The cards are not
changed; this measures the version already live (v4) against the one before it (v3).

## Question
Over 10 years, does the +$100 take per line (original-cards-v4) make the six original cards more money than the
same cards without it (original-cards-v3), and how does that differ on choppy days and trend days?

## Engine and data
- The live runner's own replay, unchanged: research/original_cards_live.py run_replay(day, quiet=True), once with
  setup(original-cards-v3.json) and once with setup(original-cards-v4.json), every session from 2016-04-01 to
  2026-12-16 that has a full set of 1-minute bars (early closes included as the runner handles them).
- Bars: Alpaca SIP 1-minute bars, regular session, written into the runner's own cache
  (trader/desk/original_acct/cache/60/QQQ, outside git). Daily bars: the runner's own Data.daily.
- Pots: B = $200,000 fixed every day (P = B / 6), shares = min(74, floor(P / entry price)) as in v3 and v4.
- Fills as the replay assumes (minute open; stops at the stop; O1 target at the target; Card 46 at the band).
  The replay's $ are fill to fill before costs. Costs added here: 1 cent a share and $0.0035 a share on each side
  of every closed trade (the desk rule).

## The size problem, and the two measures (both fixed here)
QQQ traded near $100 in 2016 and near $650 now. At 74 shares a +$100 take needed about a 1.35% move in 2016 but
only about 0.3% today, so the raw $100 take is a different rule in each era.
- A (as the card is): TAKE = $100 per line, every day. Judged on the HOLD period only (2024-01-01..2026-12-16),
  where share counts and prices are closest to live.
- B (same size as today): TAKE is set each day to the same fraction of the card's position value as today's
  $100 on a full pot: TAKE_day = 100 x (shares x open) / 33,333.33, with shares = min(74, floor(33,333.33 / open)),
  open = the day's first 1-minute open. (Implemented by setting the runner module's TAKE before each v4 replay.)
  Judged on dev, check and hold.

## Day types (frozen, from the day's own bars, the chop scoreboard's definitions)
CHOP: |close - open| / range <= 0.30 and the close in the middle 60% of the range.
TREND (T1): close in the top or bottom 10% of the range and range >= the median range of the 60 previous sessions.
OTHER: every other day. Periods: dev 2016-04-01..2021-12-31, check 2022..2023, hold 2024-01-01..2026-12-16.

## Reported
For v3, v4-A and v4-B: total $, trades, won %, $ per day, worst day, max drawdown, by period, by day type and by
card. The daily difference (v4 - v3) by period and day type: mean, t, and the share of days it is positive.

## Verdict rule (one per measure)
- "The take earns more" for measure B if the daily difference (v4-B minus v3, after costs) has a mean above zero in
  dev, check AND hold, and t >= 2 over the whole sample.
- "The take earns less" if the mean is below zero in all three periods and t <= -2.
- Otherwise "no clear difference".
- Measure A: the same sign test on the hold period alone (mean and t of the daily difference), reported as
  information beside B.
- Day types: information only (no verdict), expected beforehand: the take helps on CHOP days and costs on TREND days.
A verdict is information for Jose and Major. It does not change a card or the live runner.
