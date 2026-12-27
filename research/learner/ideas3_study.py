#!/usr/bin/env python3
"""Pass marks for the first question loop's three cards, on top of the lab's G1 to G5, fixed before any result. Older years only.
 K1 the card earns more a trade than EVERY one of its controls (same rule, same exits, other days)
 K2 net above zero in 2016-20 and in 2021-24
 K3 at least two of SPY, IWM and DIA above zero after costs, and their average above zero (the same rule with that symbol in QQQ's place)
 K4 month-end: t of the monthly sums at least 1.65 | stock-bond: net above zero without 2022 | after-expiry: none
Printed, not pass marks (desk coach, added before any result): signal counts first; how often the card beats each control when both are
resampled (whole months for month-end, days for the others), and under 90% a PASS carries "CONTROL NOT SETTLED"; the card and its
controls without Fed statement days (research/fomc_dates.py -> trader/research/fomc.json).
Usage: ideas3_study.py month_end|after_expiry|stock_bond"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import ideas3 as I  # noqa: E402
import lab  # noqa: E402

CONTROLS = {"month_end": ("mid-month",), "after_expiry": ("before", "other"), "stock_bond": ("opposite",)}
AT = {"month_end": 59, "after_expiry": 149, "stock_bond": 149}


def run(days, f, mode):
    k, out = AT[f], []
    for i, D in enumerate(days):
        s = getattr(I, f)(lab.cut(D, k, days[max(0, i - 260):i]), mode)
        t = lab.fill(D, k + 1, s) if s else None
        if t:
            out.append(t)
    return out


def st(T):
    v = np.array([t["net"] for t in T])
    if len(v) < 2:
        return "%d trades" % len(v)
    return "%4d trades  net $%+7.0f  %+.3f R a trade  t %+.2f" % (len(v), v.sum(), v.mean() / 100, v.mean() / v.std(ddof=1) * math.sqrt(len(v)))


def beats(T, X, monthly, n=4000):
    """Share of resamples in which the card earns more a trade than the control."""
    r = np.random.default_rng(7)

    def draws(Z):
        g = {}
        for t in Z:
            g.setdefault(t["date"][:7] if monthly else t["date"], []).append(t["net"])
        a, c = np.array([sum(v) for v in g.values()]), np.array([len(v) for v in g.values()])
        i = r.integers(0, len(a), (n, len(a)))
        return a[i].sum(1) / c[i].sum(1)
    return float((draws(T) > draws(X)).mean())


def main(f):
    m = lambda T: np.mean([t["net"] for t in T]) if T else 0.0
    n = lambda T: sum(t["net"] for t in T)
    Q = lab.load()
    T = run(Q, f, "card")
    R = {c: run(Q, f, c) for c in CONTROLS[f]}
    print("COUNTS card %d, %s" % (len(T), ", ".join("%s %d" % (c, len(x)) for c, x in R.items())))
    print(f, "CARD   ", st(T), "| long", st([t for t in T if t["side"] > 0]), "| short", st([t for t in T if t["side"] < 0]))
    fed = set(json.load(open(os.path.join(HERE, "..", "..", "trader", "research", "fomc.json"))))
    sure = []
    for c, x in R.items():
        sure.append(beats(T, x, f == "month_end"))
        print("  control %-10s" % c, st(x), "| card beats it in %.0f%% of resamples" % (100 * sure[-1]))
    print("  without Fed days: card", st([t for t in T if t["date"] not in fed]), *("| %s %s" % (c, st([t for t in x if t["date"] not in fed])) for c, x in R.items()))
    a, b = [t for t in T if t["date"] < "2021"], [t for t in T if t["date"] >= "2021"]
    print("  2016-20", st(a), "| 2021-24", st(b))
    print("  by year:", {y: round(n([t for t in T if t["date"][:4] == str(y)])) for y in range(2016, 2025)})
    O = {}
    for s in ("SPY", "IWM", "DIA"):
        O[s] = run([d for d in C.load(s, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM], f, "card")
        print("  %s    " % s, st(O[s]))
    g = {"K1": all(m(T) > m(x) for x in R.values()), "K2": n(a) > 0 and n(b) > 0,
         "K3": sum(n(x) > 0 for x in O.values()) >= 2 and np.mean([n(x) for x in O.values()]) > 0}
    if f == "month_end":
        by = {}
        for t in T:
            by[t["date"][:7]] = by.get(t["date"][:7], 0) + t["net"]
        v = np.array(list(by.values()))
        z = v.mean() / v.std(ddof=1) * math.sqrt(len(v))
        print("  by month: %d months, t %+.2f" % (len(v), z))
        g["K4"] = z >= 1.65
    if f == "stock_bond":
        x = [t for t in T if t["date"][:4] != "2022"]
        print("  without 2022", st(x))
        g["K4"] = n(x) > 0
    print("  MARKS", " ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in g.items()), "->", "PASS" if all(g.values()) else "FAIL", "" if min(sure) >= 0.9 else "(CONTROL NOT SETTLED)")


if __name__ == "__main__":
    main(sys.argv[1])
