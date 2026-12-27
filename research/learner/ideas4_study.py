#!/usr/bin/env python3
"""Pass marks on top of the lab's gates, fixed before any result. Older years only; run AFTER the card's one lab test.
 K1 the card earns more a trade than EVERY control | K2 net above zero before and from 1 July 2020
 K3 the same rule above zero after costs on at least two of SPY, IWM and DIA, and on their average
Usage: ideas4_study.py last_call|call_writers"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import ideas3_study as S  # noqa: E402
import ideas4 as I  # noqa: E402
import lab  # noqa: E402


def run(days, name):
    k, out = I.RULES[name]["fill"] - 1, []
    for D in days:
        s = I.signal(lab.cut(D, k, []), name)
        t = lab.fill(D, k + 1, s) if s else None
        if t:
            out.append(t)
    return out


def main(f):
    m, n = lambda T: sum(t["net"] for t in T) / len(T) if T else 0.0, lambda T: sum(t["net"] for t in T)
    Q = lab.load()
    T, X = run(Q, f), {c: run(Q, c) for c in I.RULES if c.startswith(f + "/")}
    print(f, "CARD", S.st(T))
    for c, x in X.items():
        print("  control %-28s" % c.split("/")[1], S.st(x), "| card beats it in %.0f%% of resamples" % (100 * S.beats(T, x, False)))
    a, b = [t for t in T if t["date"] < lab.HALF.isoformat()], [t for t in T if t["date"] >= lab.HALF.isoformat()]
    print("  before July 2020", S.st(a), "| after", S.st(b))
    print("  by year:", {y: round(n([t for t in T if t["date"][:4] == str(y)])) for y in range(2016, 2025)})
    O = {s: run([d for d in C.load(s, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM], f) for s in ("SPY", "IWM", "DIA")}
    for s, x in O.items():
        print("  %s" % s, S.st(x))
    v = [m(x) for x in O.values()]
    g = {"K1": all(m(T) > m(x) for x in X.values()), "K2": n(a) > 0 and n(b) > 0, "K3": sum(x > 0 for x in v) >= 2 and sum(v) > 0}
    print("  pass marks:", " ".join("%s %s" % (k, "ok" if x else "FAIL") for k, x in g.items()))


if __name__ == "__main__":
    main(sys.argv[1])
