# Account 2 look gate (free-shadow-live-v2): pre-registration

Written 28 Dec 2026 after the close and before any code for it.

## Why
Jose, 28 Dec 2026, in the desk window: "every window must trade only with live windows. No window can trade
blind." He also said the desk's yes is his yes, and that windows 1, 2 and 3 otherwise stay as they are. Window 2
checked his words in the desk session's own events before starting.

## What changes
One thing: a new entry on Account 2 (PA3U28DVH) is sent only if the standing look in
`trader/desk/shadow_acct/look_gate.json` is at most 6 minutes old and allows that side. The full rule is in
`research/cards/free-shadow-live-v2.json`. Nothing else in free-shadow-live-v1 moves: signals, sizes, stops,
keeper, take, netting, account checks and the 15:54 flat stay the same. Exits are never gated.

## How it is built
- A new file, `research/gated_free_shadow_live.py`, imports `research/free_shadow_live.py` and changes only the
  entry step. v1 is not edited. The name ends in `free_shadow_live.py`, so the desk's 15:56 flat check still sees
  the runner while it is alive, and the same process searches still find it.
- It uses the same ledger folder as v1 (`trader/desk/shadow_acct/`), so trade_table, the flat check and the
  private-repo copies keep working.

## Rehearsal before the first live run (pass = all of these)
1. Unit tests of the gate: fresh long/short/both/none files, a stale file (> 360 s), a missing file and a broken
   file. Each must give the expected allow or skip.
2. Replay of past days with no look file (`--look-file` left out) gives the same trades as the v1 replay.
3. Replay with a look file that allows nothing skips every entry and still runs every exit and the 15:54 flat.
4. Replay with a file that allows only one side takes only that side's entries.
5. `skips DATE` prints the paper result of every skipped entry.
6. `check` prints OK for PA3U28DVH.

If any step fails, Tuesday 29 Dec starts v1 unchanged and the desk is told.

## Judged
There is no pass mark for trading results. Each day reports the entries taken and the entries skipped (followed on
paper), in dollars.
