# Fed press-conference reversal: pre-registration (family fed-presser)

Written Sat 26 Dec 2026, evening New York time, desk window, BEFORE any look at QQQ's 14:00 to 15:30 path on Fed days
for this rule. Research only: no orders, no card or window change. Jose, on this idea: "include it why not".

Source (found by window 4, read as an abstract only: Reported): Narain and Sangani, "The Market Impact of Fed
Communications: The Role of the Press Conference", IJCB 22(1), 2026: under chair Powell, markets tended to move during
the 14:30 press conference against their move after the 14:00 statement.
Earlier desk Fed tests were other rules (against the prior 24 hours at 13:50; Fed-morning drift; FOMC-cycle weeks;
day type; an entry blackout).

## The one rule (one trial)
On scheduled FOMC decision days WITH a press conference (March, June, September, December 2016 to 2018; every
scheduled meeting from 2019): M = close of the 14:29 bar / close of the 13:59 bar - 1. At the 14:30 open trade AGAINST M
(no trade if M = 0). Stop 1% from the signal price, $100 risk, take at 1R, out at the 15:30 open at the latest.
Dates: research/fomc_dates.py list (the Fed's own pages). Bars: QQQ 1-minute SIP. Engine: research/learner/lab.py.
Costs: 1 cent a share a side plus fees; stresses at 2 and 5 cents a side, because spreads widen on Fed days.

## Verdict (fixed now)
SUPPORTED only if ALL hold: (1) net > 0 at 1 cent and at 5 cents a side; (2) t >= 2; (3) beats at least 95% of 2,000
random sets of the same number of ordinary days per calendar year, trading the same rule at the same time; (4) net > 0
both in 2016 to 2021 and in 2022 to 2026. Otherwise NOT SUPPORTED. No other window, size filter, stop or exit is run.
About 75 events: this can never meet learner-v1's 100-trade gate, so even SUPPORTED is only "may be tried on paper as a
separate, labelled event card", for Jose and Major to decide.

## Information only
By chair: to 15 May 2026 (Powell's term as chair ended) and after. The source's claim is about Powell's press
conferences, so the past may not carry over.
