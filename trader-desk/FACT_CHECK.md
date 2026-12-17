# Fact check (IN EFFECT: approved by Jose, with Major present, 7 Dec 2026)

Purpose: no made-up number reaches Jose or Major, and no order goes out on a stale fact.
Ideas borrowed (text only, no code) from two public GitHub skills, read 7 Dec 2026:
alirezarezvani/claude-skills (finance/skills/stock-analysis, "Never invent a number") and
Tlkh201313/Stop-hallucinating-skill (Chain-of-Verification, citation audit, multi-turn rules,
incident log); Anthropic's "Reduce hallucinations" guide (quote the source first, retract what
has none, best-of-N); serenakeyitan/citation-check-skill (number-by-number matching);
instantX-research/anthropic-anti-hallucinate-skills (a hedge is not a source; check in a fresh
context). The rest is our own practice from day 1.

## 1. Every number carries its source and its time
- Prices, P&L, positions, fills: from a live call (Alpaca or the data API) made in the same reply,
  with the time. Example: "SPY 719.12 (Alpaca, 12:53 NY)". Never from memory or an earlier message.
- Backtest numbers: name the run and the file ("our backtest, QQQ 1-minute 2016-01-04 to
  2026-12-02, batch 48, run 5 Dec 2026"). If the file can't be found, re-run or say "not verified".
- Outside claims: labelled Verified (read in the source), Reported (summary or snippet) or
  Judgment (ours), with a link.
- No source: write "not available" and what would be needed. Never fill the gap.
- "About" doesn't make a number safe: "about $412" from memory is still made up.
- A price older than a few minutes is stale for any trade decision: show its age, or fetch it again.
- P&L is worked out twice (from the fills, and from the broker's average price or P&L field). If
  the two differ, say so and don't state one as fact.

## 1b. Last scan before every message
- Find every number in the reply. Any number with no tool call or file behind it in this reply is
  replaced with "[] (not fetched)" or removed. This targets quick chat answers, the weak spot.

## 2. Check before sending any report to Jose and Major
- List the numbers and facts in the draft, each with an ID. Check each against its source with an
  exact match: a rounding or unit slip is an error to fix; a wrong sign or wrong size is a made-up
  number. Fix or remove any that fail. (Chain-of-Verification, done against the data, not against
  memory: each check question is answered from a fresh tool call, without looking at the draft.)
- A check by the same AI that wrote the draft is weak: it can "confirm" its own mistake. So the
  check re-reads the tool output or file, never the draft. For proposals and big reports, a
  separate helper does the check (as the devil's advocate does now).

## 3. Orders (lessons from 7 Dec 2026)
- Re-check the live price right before sending. If the setup is gone, don't send; say why.
- Enter with a wide safety stop; reset the stop from the REAL fill, never before it.
- After any partial fill, check the position before the next order, so a close can't open a
  new position. Size every closing order to the CURRENT position, not the original order.
- Re-read the order and position state right before each step that depends on it.
- Report fills only from the broker's order record (price, quantity, time).

## 4. Across a long conversation
- Anything marked "not verified" stays that way until checked; it never becomes fact by repetition.
- If a new number contradicts an earlier one, say so plainly and say which is right and why.
- When Jose or Major correct me, fix it and say what was wrong. Don't defend it.
- Point out a wrong premise in a question before answering it.

## 5. When a mistake gets through
- Tell Jose and Major at once: what was wrong, the right figure, and whether any order or
  decision used it.
- Log it in trader/desk/incidents.jsonl (local, never in git) (time, what, cause, fix), and add the fix to this list.

Limits: no checklist removes every error. This one makes errors visible and traceable.

Tool (17 Dec 2026, Jose: "an anti-hallucination type tool as well"): `python3 trader-desk/fact_check.py --draft
FILE --source RAW1 --source RAW2` runs rules 1b and 2 in code. Every number in the draft must be in a raw source or
be a sum of sourced numbers; it flags wrong signs, rounding slips and unsourced numbers, and exits 1 if any remain.
The trade table also tags PNL_MISMATCH when the P&L from the fills and the window's logged P&L differ (rule 1).
