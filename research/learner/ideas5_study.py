#!/usr/bin/env python3
"""Written before any result. `look` compares chart sizes on days before 1 July 2020 only; `marks` runs AFTER a card's one lab test.
LOOK: the size with the best average trade is frozen, and only if it has 45 trades or more there, beats every control and has t 1.0 or more. Else no try.
MARKS: K1 more a trade than EVERY control | K2 net above zero before and from 1 July 2020 | K3 above zero on two of SPY, IWM, DIA and on their average
(two_signs has no K3: DIA is part of the rule. slow_pipe: "QQQ up" is asked of the traded fund). Usage: ideas5_study.py look slicer|strike | marks NAME [n]"""
import functools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import ideas3_study as S  # noqa: E402
import ideas5 as I  # noqa: E402
import lab  # noqa: E402


def run(days, name, mode, **kw):
    f, _, K = I.RULES[name]
    f, out = functools.partial(f, mode=mode, **kw), []
    for i, D in enumerate(days):
        prev = days[max(0, i - 25):i]
        for k in K:
            s = f(lab.cut(D, k, prev))
            t = lab.fill(D, k + 1, s) if s else None
            if t:
                out.append(t)
                break
    return out


m = lambda T: sum(t["net"] for t in T) / len(T) if T else 0.0
n_ = lambda T: sum(t["net"] for t in T)


def look(name):
    Q, best = [d for d in lab.load() if d.date < lab.HALF], None
    for n in (1, 3, 5, 15):
        T, X = run(Q, name, "card", n=n), {c: run(Q, name, c, n=n) for c in I.RULES[name][1]}
        print("%2d-minute CARD  " % n, S.st(T), *("\n            %-6s %s" % (c, S.st(x)) for c, x in X.items()))
        v = [t["net"] for t in T]
        sd = (sum((x - m(T)) ** 2 for x in v) / max(1, len(v) - 1)) ** .5
        ok = len(T) >= 45 and all(m(T) > m(x) for x in X.values()) and sd and m(T) / sd * len(T) ** .5 >= 1
        if ok and (best is None or m(T) > best[1]):
            best = (n, m(T))
    print("->", "freeze %d minutes" % best[0] if best else "no size qualifies: no try")


def marks(name, **kw):
    Q = lab.load()
    T, X = run(Q, name, "card", **kw), {c: run(Q, name, c, **kw) for c in I.RULES[name][1]}
    print(name, "CARD", S.st(T))
    for c, x in X.items():
        print("  control %-7s" % c, S.st(x), "| card beats it in %.0f%% of resamples" % (100 * S.beats(T, x, False)))
    h = lab.HALF.isoformat()
    a, b = [t for t in T if t["date"] < h], [t for t in T if t["date"] >= h]
    print("  before July 2020", S.st(a), "| after", S.st(b))
    print("  by year:", {y: round(n_([t for t in T if t["date"][:4] == str(y)])) for y in range(2016, 2025)})
    g = {"K1": all(m(T) > m(x) for x in X.values()), "K2": n_(a) > 0 and n_(b) > 0}
    if name != "two_signs":
        v = []
        for s in ("SPY", "IWM", "DIA"):
            O = run([d for d in C.load(s, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM], name, "card", **kw)
            print("  %s" % s, S.st(O))
            v.append(m(O))
        g["K3"] = sum(x > 0 for x in v) >= 2 and sum(v) > 0
    print("  pass marks:", " ".join("%s %s" % (k, "ok" if x else "FAIL") for k, x in g.items()))


if __name__ == "__main__":
    a = sys.argv[1:]
    look(a[1]) if a[0] == "look" else marks(a[1], **({"n": int(a[2])} if len(a) > 2 else {}))
