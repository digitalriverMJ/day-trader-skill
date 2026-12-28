# Original Cards v5 pre-registration: the look gate (window 3, paper PA3I64VLC)

Written and committed before any v5 code. Card file: research/cards/original-cards-v5.json.

## Why

Jose, Mon 28 Dec 2026, typed in the desk window: ~13:17 ET "every window must trade only with live windows. No window
can trade blind."; ~13:18 ET "Every window must follow trading desk. If trading desk says a yes, you don't need a yes
from me because it's got the yes from me."; ~13:22 ET "leave window 1, 2, or 3. Let's see now how it reacts to being
able to ... watch ... The live charts." The desk passed the yes for this gate to window 3. The look gate is the only
change: every other rule of v4 stays as it is.

## The rule (v5 = v4 + look gate)

1. The window-3 session looks at the live QQQ 1-minute chart about every 5 minutes from 09:25 to 15:50 ET and writes
   trader/desk/original_acct/look_gate.json with `original_cards_live.py look --allow long|short|both|none --why ...`.
2. Before any NEW entry (book entry or Card 46/46C band touch), the runner reads that file. The entry is sent only if
   the file exists, is readable, is from today, is at most 360 seconds old, and allows the entry's side.
3. Otherwise the entry is not sent. A LOOK-SKIP line is logged and the entry is stored in the day's ledger
   (look_skips). A Card 46/46C LOOK-SKIP counts as an entry that did not open: no more entries for that card today, as
   v4 does. A skipped book entry is not re-sent later.
4. Never gated: exits, stops, the take, targets, the Card 46 trail, the 15:59 flat and clean-up, account checks, the
   per-card $750 limit.
5. Fail safe: no look = no new entry.

## How it is judged

- Each LOOK-SKIP is followed on paper with that day's v4 replay (same entries and exits), so the dollars of the
  skipped trades are known each day. Taken trades are the live trades.
- Score after each close: taken trades' dollars vs skipped trades' paper dollars, and the count of each. No verdict
  before 20 trading days; the numbers stay out of git (trader/ only).
- The gate is a judgement call, so it cannot be backtested; it is a live experiment only.

## Rehearsal before the first live run (29 Dec 2026)

All must pass before any live start with --v5 (the runner's live default stays v4; v5 runs only when started with --v5):

1. v5 replays equal v4 replays trade for trade on at least 5 past days.
2. Gate unit tests: missing, stale, unreadable, other-day, allow none, other side, same side, both.
3. A dry run on PA3I64VLC with an allow-none file: no order sent, LOOK-SKIP logged; check prints OK.
4. No change to v4 behaviour outside the gate (diff review).

## Known weak spots

- A look up to 6 minutes old can miss a fast turn.
- If the session cannot look, entries are skipped all that time.
- Data limits: the look must stay light (about 3 requests per picture with the cached live_chart.py).
