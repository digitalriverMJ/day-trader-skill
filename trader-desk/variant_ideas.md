# Variant ideas (not built, not tested)

Ideas for new versions of a card, written down before anything is built. An idea becomes a
variant card (`variant_cards/`) only after Jose says yes to its exact rules and it has a backtest.
Nothing here is traded or scored.

## QQQ three-part version (Jose, 4 Dec 2026), proposed name "QQQ Mauricio version 2"

Jose's idea: split each Card 2 trade into three parts. One part takes a quick profit, one takes a
medium profit, and one rides to the close for a larger slice. If price turns against us, cut what
is left.

Proposed rules (Claude's numbers, waiting for Jose's yes):

- Entry: exactly Card 2 (noise band + VWAP at 10:00, 10:30, ... 15:30), split into three equal parts
  (74 shares = 25 + 25 + 24).
- Part 1, scalp: take profit at +0.5% from the entry.
- Part 2, medium: take profit at +1.0% from the entry.
- Part 3, runner: no target; held to the close unless Card 2's own half-hour exit says flat.
- Protection: a 0.5% stop on all parts at first. Once part 1 is taken, the stop on the rest moves
  to break-even (the entry price), so the trade can no longer lose money.

To decide with Jose before building: the three profit levels, the first stop, whether the runner
also uses Card 2's half-hour exit, and whether a later check may enter again after everything closed.
