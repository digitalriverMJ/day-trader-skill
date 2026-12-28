# Window 1 look gate: prereg (written before any code)

Card: `research/cards/w1-look-gate-v1.json`. Account: Alpaca paper PA3Z6NPEH only.

## Why

Jose, 28 Dec 2026, desk window: "every window must trade only with live windows. No window can trade blind."
The desk and window 1 agreed the plan the same afternoon. The look gate is the only change to window 1.

## What will be built

1. `trader-desk/look_gate.py`, a new file:
   - `look SIDE "why" PRICE` writes trader/desk/look_gate.json atomically, stamped with the New York time.
   - `gate` prints the current look and its age.
   - `refuse(order, card, now)` returns a reason to block an opening ticket, or None.
   - `skips DATE` follows the day's skipped entries on paper.
2. `trader-desk/desk.py`: in `cmd_guard`, after the trend gate and only for an opening ticket, call
   `look_gate.refuse` when the date is at or after LOOK_GATE_FROM (2026-12-29) and the window's account is PA3Z6NPEH.
   A block is reported exactly like a trend-gate block (`DO NOT SEND. look gate: ...`, exit 3).
3. Unit tests: `trader-desk/test_look_gate.py`.

Nothing else changes: research/jb1_bb.py, trail_watch.py, the cards, the keeper and the scheduled line checks are not edited.

## Fixed now, before the rehearsal

- Fresh means at most 360 seconds old and from today (New York date).
- Sides: buy-to-open needs long or both; sell-to-open needs short or both; none blocks both.
- Missing, unreadable or malformed file blocks (fails closed for entries).
- Exits never call the gate.
- Skipped entries are followed on paper with Major's rule: the card's own stop, +$100 take, or 15:54 flat.

## Rehearsal on 28 Dec

- Every opening ticket of the day (real entries and the ones the gate would see) against: fresh long, fresh short,
  both, none, stale (7 minutes), missing, yesterday's look, a broken file.
- The session's logged looks of 28 Dec turned into a look stream (TAKE long/short where the call says so, otherwise
  none) to show which real entries would have gone through.
- A dry `desk.py guard check` with LOOK_GATE_FROM moved to 28 Dec in a copy, to prove the block reaches the exit code.

Pass for going live on 29 Dec: every unit test passes, a fresh allowing look lets the ticket through unchanged, every
other case blocks, exits are untouched. If any of these fails, the gate stays off and the desk is told.
