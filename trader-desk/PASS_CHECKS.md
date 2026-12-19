# Pass checks and the 7-week run (Jose, Sat 19 Dec 2026)

Written after the independent audit of 19 Dec. Three separate agents checked the backtests. They found no look-ahead,
but two PASSes were cost effects: they only won because they cut trades that paid costs for no edge.

The desk proposed five fixes, A to E. Jose's answers, word for word: "All costs must be calculated, b-ok, c ok, D ok,
e - no all run for 7 weeks now". Major sees this first; his word can change it.

## A. Costs always in, and a random cut to beat ("All costs must be calculated")
Every test is judged with full costs, as now. No zero-cost pass. A rule that changes how many trades or days are
traded must also beat a matched random cut of the same size, judged with the same full costs. If the random cut
does as well, the rule is a cost effect, not an edge.

## B. The cut-off test ("b-ok")
Before a PASS counts, the no-peeking test runs: each signal is recomputed from the bars up to its decision minute
only, and must come out the same. Tool: research/audit_truncation.py (add the new signal to it).

## C. A second grader ("c ok")
Before a PASS goes to Major, a separate agent rebuilds the test from the written prereg only, without opening the
original code, and must reach the same verdict.

A, B and C are kept in the trial ledger: `python3 trader-desk/trial_ledger.py confirm ...` records each check and
`python3 trader-desk/trial_ledger.py passes` shows every PASS as CONFIRMED, UNCONFIRMED or REJECTED. Only a
PASS-CONFIRMED is taken to Major.

## D. Shadow first ("D ok")
A new card or filter (a gate, a block, a watcher) runs in shadow before it can trade or block trades in a window.
Its shadow target (how many days or trades, and what result) is written and committed before the shadow starts, the
same way a prereg is. The desk veto (trader-desk/desk_veto.py) is the first one done this way.

## E. No switch-off rule for now ("e - no all run for 7 weeks now")
No automatic switch-off. Every live card and filter keeps running unchanged for 7 weeks, from Mon 21 Dec 2026 to
Fri 5 Feb 2027. The desk keeps measuring each night (including window 1 with its blocks against window 2 without
them) and reports; the review is after Fri 5 Feb 2027, and any change then is Jose's and Major's decision.
