#!/usr/bin/env python3
"""Controls and pass marks for w4-no-leaners, written after `basics` and before `test`. Older years only (to 25 Dec 2024); run AFTER the card's one test.
The card: HYG with payouts added back closed yesterday below its 60-close average; at 10:00 go the way QQQ moved since 09:30.
PASS MARKS, all needed next to the lab's gates:
 K1 more a trade than its control, the same follow while HYG is at or above that average
 K2 more a trade than the plain version: the same follow while QQQ itself closed yesterday below the average of its last 60 closes (else "credit" adds nothing)
 K3 above zero on two of SPY, IWM and DIA and on their average
 K4 net above zero without the trades the two live smooth cards also took (same day, same side): else it is those cards again
TOLD, not judged: by year (2022 alone?), and the days HYG is weak while QQQ is not.
Usage: ideas10_study.py"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import ideas10 as I  # noqa: E402
import ideas3_study as S  # noqa: E402
import lab  # noqa: E402


def run(Q, pick):
    """The card's trade on the days `pick` allows."""
    out = []
    for i in range(60, len(Q)):
        d = lab.cut(Q[i], 29, Q[i - 60:i])
        s = pick(d)
        t = s and lab.fill(Q[i], 30, s)
        if t:
            out.append(t)
    return out


def own(day, weak=True):
    """QQQ's own closes instead of HYG's."""
    P = [p.c[-1] for p in day.prev[-60:]]
    if day.c[29] == day.o[0] or (P[-1] < np.mean(P)) != weak:
        return None
    return I._go(day, 1 if day.c[29] > day.o[0] else -1, None, .005, .01)


def main():
    m, tot = lambda T: float(np.mean([t["net"] for t in T])) if T else 0.0, lambda T: sum(t["net"] for t in T)
    Q = [d for d in lab.load() if d.date < lab.SEALED_FROM]
    T, X, Y = run(Q, I.no_leaners), run(Q, lambda d: I.no_leaners(d, False)), run(Q, own)
    print("no-leaners CARD     ", S.st(T))
    print("  K1 HYG strong     ", S.st(X), "| card beats it in %.0f%% of resamples" % (100 * S.beats(T, X, True)))
    print("  K2 QQQ itself weak", S.st(Y), "| card beats it in %.0f%% of resamples" % (100 * S.beats(T, Y, True)))
    print("  HYG weak, QQQ not ", S.st(run(Q, lambda d: I.no_leaners(d) if own(d) is None else None)))
    v = []
    for s in ("SPY", "IWM", "DIA"):
        O = run([d for d in C.load(s, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM], I.no_leaners)
        print("  %s" % s, S.st(O))
        v.append(m(O))
    live = {(t["date"], t["side"]) for f in ("w4-smooth-up", "desk-smooth-down") for t in map(json.loads, open(os.path.join(lab.OUT, f + "_older.jsonl")))}
    R = [t for t in T if (t["date"], t["side"]) not in live]
    print("  without the smooth cards' trades", S.st(R), "| shared with them: %d of %d" % (len(T) - len(R), len(T)))
    h = lab.HALF.isoformat()
    print("  before July 2020", S.st([t for t in T if t["date"] < h]), "| after", S.st([t for t in T if t["date"] >= h]))
    print("  by year:", {y: round(tot([t for t in T if t["date"][:4] == str(y)])) for y in range(2016, 2025)})
    g = {"K1": m(T) > m(X), "K2": m(T) > m(Y), "K3": sum(x > 0 for x in v) >= 2 and np.mean(v) > 0, "K4": tot(R) > 0}
    print("  pass marks:", " ".join("%s %s" % (q, "ok" if x else "FAIL") for q, x in g.items()))


if __name__ == "__main__":
    main()
