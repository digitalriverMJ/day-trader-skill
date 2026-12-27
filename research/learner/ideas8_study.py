#!/usr/bin/env python3
"""Controls and pass marks for w4-last-settle, written after `basics` and before `test`. Older years only (to 25 Dec 2024); run AFTER the card's one test.
The card: short 09:35 to 15:54 on the five sessions ending on the last day a sale still settles by month end (4, 3 or 2 sessions before the last one).
PASS MARKS, all needed next to the lab's gates:
 K1 more a trade than its control: the same short on the FIVE SESSIONS JUST BEFORE the window (the critic's control)
 K2 net above zero before and from 1 July 2020 | K3 above zero on two of SPY, IWM and DIA and on their average
IF THE REASON IS TRUE, THEN ALSO (told, not judged; too few trades to decide):
 P1 the session that left the window with the law of September 2017 (8 before the end) pays the short while inside and stops paying outside
 P2 the session that came in (3 before the end) starts to pay after the law
 P3 the sessions after the window, but not the month's last, do NOT pay the short: the selling is over
Usage: ideas8_study.py"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import ideas3_study as S  # noqa: E402
import ideas8 as I  # noqa: E402
import lab  # noqa: E402
import nyse_cal as N  # noqa: E402


def era(d):
    return 4 if (d.year, d.month) < (2017, 9) else 3 if (d.year, d.month) < (2024, 5) else 2


def shorts(days, pick):
    """The card's own trade (same fill, stop and exit) on the days picked, never on monthly expiry."""
    out = []
    for D in days:
        d = D.date
        if d != N.expiry(d.year, d.month) and pick(d, N.place(d)[1], era(d)):
            t = lab.fill(D, 5, {"side": -1, "stop": float(D.c[4]) * 1.01, "take": None, "hold": None})
            if t:
                out.append(t)
    return out


def main():
    m, tot = lambda T: sum(t["net"] for t in T) / len(T) if T else 0.0, lambda T: sum(t["net"] for t in T)
    Q = [d for d in lab.load() if d.date < lab.SEALED_FROM]
    card = lambda d, left, f: f <= left <= f + 4
    T, X = shorts(Q, card), shorts(Q, lambda d, left, f: f + 5 <= left <= f + 9)
    same = [t["date"] for i, D in enumerate(Q) for t in [lab.fill(D, 5, I.settles(lab.cut(D, 4, Q[max(0, i - 3):i])) or {"side": 0, "stop": 0})] if t]
    print("last-settle CARD", S.st(T), "| same days as the card's own code:", same == [t["date"] for t in T])
    print("  control, five sessions before", S.st(X), "| card beats it in %.0f%% of resamples (by month)" % (100 * S.beats(T, X, True)))
    print("  every other day of the month ", S.st(shorts(Q, lambda d, left, f: not card(d, left, f))))
    h = lab.HALF.isoformat()
    a, b = [t for t in T if t["date"] < h], [t for t in T if t["date"] >= h]
    print("  before July 2020", S.st(a), "| after", S.st(b))
    print("  by year:", {y: round(tot([t for t in T if t["date"][:4] == str(y)])) for y in range(2016, 2025)})
    old, new = lambda d: era(d) == 4, lambda d: era(d) == 3
    print("  P1 8 before the end: inside (to Aug 2017)", S.st(shorts(Q, lambda d, left, f: left == 8 and old(d))), "| outside", S.st(shorts(Q, lambda d, left, f: left == 8 and new(d))))
    print("  P2 3 before the end: outside", S.st(shorts(Q, lambda d, left, f: left == 3 and old(d))), "| inside", S.st(shorts(Q, lambda d, left, f: left == 3 and new(d))))
    print("  P3 after the window, not the last session", S.st(shorts(Q, lambda d, left, f: 1 <= left < f)))
    v = []
    for s in ("SPY", "IWM", "DIA"):
        O = shorts([d for d in C.load(s, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM], card)
        print("  %s" % s, S.st(O))
        v.append(m(O))
    g = {"K1": m(T) > m(X), "K2": tot(a) > 0 and tot(b) > 0, "K3": sum(x > 0 for x in v) >= 2 and np.mean(v) > 0}
    print("  pass marks:", " ".join("%s %s" % (q, "ok" if x else "FAIL") for q, x in g.items()))


if __name__ == "__main__":
    main()
