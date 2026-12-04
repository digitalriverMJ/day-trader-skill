"""Batch 12 (Jose, 4 Dec 2026: keep looking all day). Research only. Analysis, not a new strategy.
WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Question: what can 8 weeks of the paper book look like, in dollars, as Jose runs it now?
  Card 2 (74 shares) + Mauricio v1 (74 shares; Card 2 entries, 1% stop / 2% target, re-entries) + Card 46
  with re-entries before 10:30 (46C, $500 risk a trade). QQQ 1-minute SIP bars 2016-2026.
Sizing in today's dollars: Card 2 and v1 each = 74 x $655 = $48,470 of QQQ, so a day's dollars = the
  day's return (costs included) x $48,470 (this keeps 2016 comparable with 2026). Card 46/46C: shares =
  $500 / stop distance, at most $400,000 of QQQ (4x a $100,000 account; Judgment on the account size).
Costs: $0.0035 a share + 1 cent each side.
Reported: daily dollars of each line and the book; the worst days; how many days the book lost more than
  $1,000 (the daily limit: it blocks NEW entries, so open trades can still lose past it); every 40-trading-
  day window (8 weeks): percentiles and the share of windows that lose money; all years and 2023+.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import card46_reentry as cr  # noqa: E402
import index_engine as ie  # noqa: E402

NOTIONAL = 74 * 655.0
RISK46, CAP46 = 500.0, 400000.0


def pct(xs, p):
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, int(round(p / 100.0 * (len(s) - 1)))))]


def windows(dollars, alld, n=40):
    xs = [dollars.get(d, 0.0) for d in alld]
    return [sum(xs[i:i + n]) for i in range(0, len(xs) - n + 1)]


def show(name, dollars, alld):
    xs = [dollars.get(d, 0.0) for d in alld]
    w = windows(dollars, alld)
    w23 = windows(dollars, [d for d in alld if d.year >= 2023])
    print("  %-26s avg day $%+6.0f | worst day $%+7.0f | days below -$1,000: %3d | 8 weeks: 5%% $%+7.0f  25%% $%+7.0f"
          "  median $%+7.0f  75%% $%+7.0f  95%% $%+7.0f | losing 8-week windows %2.0f%% (2023+: %2.0f%%, median $%+.0f)"
          % (name, sum(xs) / len(xs), min(xs), sum(1 for x in xs if x < -1000), pct(w, 5), pct(w, 25), pct(w, 50),
             pct(w, 75), pct(w, 95), 100.0 * sum(1 for x in w if x < 0) / len(w),
             100.0 * sum(1 for x in w23 if x < 0) / len(w23), pct(w23, 50)))


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    s, rets, dates = ie.card2_all(days, prev, 0.0035, 0.01)
    card2 = {d: r * NOTIONAL for d, r in zip(dates, rets) if r != 0.0}
    data = c2.signals(days, prev)
    r1, _ = c2.run(data, 0.01, 0.02, "J2")
    v1 = {d: ie.day_return(v, 0.0035, 0.01) * NOTIONAL for d, v in r1.items()}
    c46 = {}
    for d, trades in cr.card46_multi(days, daily, "10:30", 99).items():
        tot = 0.0
        for side, entry, stop, px, how in trades:
            e, x = entry + side * 0.01, px - side * 0.01
            rps = abs(entry - stop)
            if rps <= 0:
                continue
            sh = min(RISK46 / rps, CAP46 / e)
            tot += side * (x - e) * sh - 2 * 0.0035 * sh
        c46[d] = tot
    book = {}
    for part in (card2, v1, c46):
        for d, v in part.items():
            book[d] = book.get(d, 0.0) + v
    print("QQQ %s to %s, %d days. Dollars in today's terms (see the notes).\n" % (alld[0], alld[-1], len(alld)))
    for nm, dl in (("Card 2 (74 sh)", card2), ("Mauricio v1 (74 sh)", v1), ("Card 46 + 46C ($500 risk)", c46),
                   ("BOOK (all three)", book)):
        show(nm, dl, alld)
    worst = sorted(book.items(), key=lambda kv: kv[1])[:5]
    print("\n  worst book days:", ", ".join("%s $%+.0f" % (d, v) for d, v in worst))
    best = sorted(book.items(), key=lambda kv: -kv[1])[:5]
    print("  best book days: ", ", ".join("%s $%+.0f" % (d, v) for d, v in best))
    both = sum(1 for d in alld if card2.get(d, 0) != 0 and v1.get(d, 0) != 0)
    print("  days Card 2 and v1 both traded: %d of %d (they share entries: one book, double the QQQ)" % (both, len(alld)))


if __name__ == "__main__":
    main()
