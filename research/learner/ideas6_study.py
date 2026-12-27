#!/usr/bin/env python3
"""Controls and pass marks for the creation round's cards, written after `basics` and before `test`. Older years; run AFTER the card's one test.
 K1 more a trade than its control | K2 net above zero before and from 1 July 2020 | K3 above zero on two of SPY, IWM and DIA and on their average
CONTROLS losers: a fall from the open above its own 60-session median that grew the share of losing volume by less than 0.25.
 quiet: minutes dropped at random (seed = the date) until as much squared movement is gone as the 11 loudest held. insurance: VIXY's raw move beyond 1.645.
Usage: ideas6_study.py losers|quiet|insurance"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import ideas3_study as S  # noqa: E402
import ideas6 as I  # noqa: E402
import lab  # noqa: E402
import xbars  # noqa: E402

AT = {"losers": 89, "quiet": 120, "insurance": 120}


def losers(day):
    if len(day.prev) < 60:
        return None
    fall = lambda d: float(d.c[89] / d.o[0]) - 1
    p = np.concatenate([(d.h + d.l + d.c) / 3 for d in day.prev[-2:]])
    v = np.concatenate([d.v for d in day.prev[-2:]])
    grew = float((v[p > float(day.c[89])].sum() - v[p > float(day.o[0])].sum()) / v.sum())
    F = [-fall(d) for d in day.prev[-60:] if fall(d) < 0]
    return I._go(day, -1) if F and -fall(day) > np.median(F) and grew < .25 else None


def quiet(day):
    if len(day.prev) < 20:
        return None
    ret = lambda d: d.c[6:121] / d.c[5:120] - 1
    r, usual = ret(day), np.mean([np.abs(ret(d)) for d in day.prev[-20:]], axis=0)
    gone = float((r[np.argsort(-np.abs(r) / np.maximum(usual, 1e-9), kind="stable")[:11]] ** 2).sum())
    i = np.random.default_rng(day.date.toordinal()).permutation(len(r))
    n = int(np.searchsorted(np.cumsum(r[i] ** 2), gone)) + 1
    rest = float(np.delete(r, i[:n]).sum())
    return I._go(day, 1 if rest > 0 else -1) if rest * r.sum() < 0 else None


def insurance(day):
    b, V = xbars.cut("VIXY", day.date, 120), xbars.prev_sessions("VIXY", day.date, 60)
    if b is None or len(V) < 60 or len(day.prev) < 60:
        return None
    x = np.array([d["c"][120] / d["o"][0] - 1 for d in V])
    z = (float(b["c"][120] / b["o"][0]) - 1 - x.mean()) / x.std(ddof=1)
    return I._go(day, -1 if z > 0 else 1) if abs(z) >= 1.645 else None


def run(days, f, k):
    out = []
    for i, D in enumerate(days):
        s = f(lab.cut(D, k, days[max(0, i - 70):i]))
        t = lab.fill(D, k + 1, s) if s else None
        if t:
            out.append(t)
    return out


def main(n):
    m, tot = lambda T: sum(t["net"] for t in T) / len(T) if T else 0.0, lambda T: sum(t["net"] for t in T)
    Q, k = lab.load(), AT[n]
    T, X = run(Q, getattr(I, n), k), run(Q, globals()[n], k)
    print(n, "CARD", S.st(T), "| long", S.st([t for t in T if t["side"] > 0]), "| short", S.st([t for t in T if t["side"] < 0]))
    print("  control", S.st(X), "| card beats it in %.0f%% of resamples | same days %d" % (100 * S.beats(T, X, False), len({t["date"] for t in T} & {t["date"] for t in X})))
    h = lab.HALF.isoformat()
    a, b = [t for t in T if t["date"] < h], [t for t in T if t["date"] >= h]
    print("  before July 2020", S.st(a), "| after", S.st(b))
    print("  by year:", {y: round(tot([t for t in T if t["date"][:4] == str(y)])) for y in range(2016, 2025)})
    if n == "losers":
        up = {q.date.isoformat(): p.c[-1] > r.c[-1] for r, p, q in zip(Q, Q[1:], Q[2:])}
        print("  yesterday up", S.st([t for t in T if up.get(t["date"])]), "| down", S.st([t for t in T if not up.get(t["date"])]))
    v = []
    for s in ("SPY", "IWM", "DIA"):
        O = run([d for d in C.load(s, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM], getattr(I, n), k)
        print("  %s" % s, S.st(O))
        v.append(m(O))
    g = {"K1": m(T) > m(X), "K2": tot(a) > 0 and tot(b) > 0, "K3": sum(x > 0 for x in v) >= 2 and sum(v) > 0}
    print("  pass marks:", " ".join("%s %s" % (q, "ok" if x else "FAIL") for q, x in g.items()))


if __name__ == "__main__":
    main(sys.argv[1])
