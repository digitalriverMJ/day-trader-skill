#!/usr/bin/env python3
"""EXIT TEST for w4-open-impulse (Jose, 27 Dec 2026 UTC: "test the exit idea on the opening card"). One rule, one version,
written and committed before any result. Nothing goes live from it: the +$100 bank is Major's rule.

NOW (base): bank at +$100 (1R), stop 1% away ($100), out at 15:54.
IDEA (W4's draft, word for word: a trade "that reaches +1R moves its stop to break-even and runs to 15:54 instead of
banking"): the same entries, shares and first stop. In the minute the trade first touches +1R nothing is sold; from the
NEXT minute the stop sits at the entry price. No take-profit. Out at 15:54. A minute touching both the first stop and
+1R counts as the first stop. A stop jumped by the open fills at that open. Same costs as the lab (1 cent a share a side
plus fees; stress 2 cents).

PASS needs all six (difference = idea minus base, same trades, $100 risk):
  E1 difference above $0 on Apr 2016 to 25 Dec 2024.          E2 above $0 from 26 Dec 2024 on.
  E3 paired t of the difference, all years, at least 2.       E4 above $0 in at least 2 of SPY, IWM, DIA (same card).
  E5 still above $0 without its 5 best days.                  E6 worst losing stretch at most 1.25 times the base's.
Also shown, not judged: 2-cent stress, the real quote 5 seconds late as entry (trader/research/fill_quotes.jsonl), by
year, by side, how trades that touched +1R ended. The later years were already opened once for this card's entry, so E2
is a check, not untouched evidence. This is one more try: count it. A FAIL is kept and no second version is run.
Usage: LEARNER_DATA=folder exit_test.py"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import lab  # noqa: E402

CARD, CUT = "w4-open-impulse", str(lab.SEALED_FROM)
QUOTES = os.path.join(lab.ROOT, "trader", "research", "fill_quotes.jsonl")


def money(t, x, px, cost, entry_cost=True):
    q, s = t["q"], t["side"]
    return s * (x - px) * q - (2 if entry_cost else 1) * cost * q - lab.FEE * q * (x if s > 0 else px)


def idea(D, t, px=None):
    """-> (exit price, how, touched +1R). px: another entry price (real quote); shares and levels then follow from it."""
    px, s, stop = px or t["px"], t["side"], t["stop"]
    goal, armed = px + s * lab.RISK / t["q"], False
    for k in range(t["k"], lab.K_FLAT):
        o, bad, good = D.o[k], (D.l[k] if s > 0 else D.h[k]), (D.h[k] if s > 0 else D.l[k])
        if s * (bad - stop) <= 0:
            x = stop if k == t["k"] else (min(stop, o) if s > 0 else max(stop, o))
            return float(x), "break-even" if armed else "stop", armed
        if not armed and s * (good - goal) >= 0:
            stop, armed = px, True
    return float(D.o[lab.K_FLAT]), "ran to 15:54" if armed else "flat", armed


def fast(D, t):
    """The same rule written a second way (lab.walk twice), as a check on idea()."""
    j, x, why = lab.walk(D, t["k"], t["side"], t["stop"], t["take"], None)
    if why != "take":
        return x
    if j + 1 >= lab.K_FLAT:
        return float(D.o[lab.K_FLAT])
    a, s = t["px"], t["side"]
    b = ((D.l[j + 1:lab.K_FLAT] <= a) if s > 0 else (D.h[j + 1:lab.K_FLAT] >= a))
    if not b.any():
        return float(D.o[lab.K_FLAT])
    o = float(D.o[j + 1 + int(b.argmax())])
    return min(a, o) if s > 0 else max(a, o)


def t_of(x):
    return float(np.mean(x) / (np.std(x, ddof=1) / math.sqrt(len(x))))


def main():
    res = {}
    for m in C.MK:
        days = C.load(m, lab.DATA)
        T = C.trades(CARD, days)
        for t in T:
            D = days[t["i"]]
            x, t["how"], t["armed"] = idea(D, t)
            if abs(x - fast(D, t)) > 1e-9:
                raise SystemExit("CHECK FAILED: the two versions differ on %s %s" % (m, t["date"]))
            t["new"], t["new2"] = money(t, x, t["px"], lab.COST), money(t, x, t["px"], lab.STRESS)
            assert abs(money(t, t["x"], t["px"], lab.COST) - t["net"]) < 1e-6
            t["d"] = t["new"] - t["net"]
        res[m] = T
        n, b, d = len(T), sum(t["net"] for t in T), [t["d"] for t in T]
        print("%s %4d trades | now $%+.0f | idea $%+.0f | difference $%+.0f, t %.2f" % (m, n, b, b + sum(d), sum(d), t_of(d)))
        if m == "QQQ":
            Q = {d.date.isoformat(): d for d in days}
    T = res["QQQ"]
    d = np.array([t["d"] for t in T])
    old, new = sum(t["d"] for t in T if t["date"] < CUT), sum(t["d"] for t in T if t["date"] >= CUT)
    dd = [lab.drawdown([t[k] for t in T]) for k in ("net", "new")]
    g = {"E1": old > 0, "E2": new > 0, "E3": t_of(d) >= 2,
         "E4": sum(sum(t["d"] for t in res[m]) > 0 for m in C.MK[1:]) >= 2,
         "E5": np.sort(d)[:-5].sum() > 0, "E6": dd[1] <= 1.25 * dd[0]}
    print("QQQ older $%+.0f | later $%+.0f | without 5 best days $%+.0f | worst stretch now $%.0f, idea $%.0f" % (
        old, new, np.sort(d)[:-5].sum(), *dd))
    print("GATES", " ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in g.items()), "->",
          "PASS" if all(g.values()) else "FAIL")
    print("2-cent stress: now $%+.0f, idea $%+.0f" % (sum(t["net2"] for t in T), sum(t["new2"] for t in T)))
    print("won: now %.0f%%, idea %.0f%% | biggest win now $%.0f, idea $%.0f" % (
        100 * np.mean([t["net"] > 0 for t in T]), 100 * np.mean([t["new"] > 0 for t in T]),
        max(t["net"] for t in T), max(t["new"] for t in T)))
    a = [t for t in T if t["armed"]]
    print("touched +1R: %d of %d; now $%+.0f, idea $%+.0f" % (len(a), len(T), sum(t["net"] for t in a), sum(t["new"] for t in a)))
    for h in ("break-even", "ran to 15:54"):
        v = [t["new"] for t in a if t["how"] == h]
        print("   %-13s %4d trades, average $%+.0f, more than the bank: %d" % (h, len(v), np.mean(v), sum(x > 100 for x in v)))
    for s in (1, -1):
        v = [t["d"] for t in T if t["side"] == s]
        print("side %-5s %4d trades, difference $%+.0f" % ("long" if s > 0 else "short", len(v), sum(v)))
    y = {}
    for t in T:
        y.setdefault(t["date"][:4], [0, 0])
        y[t["date"][:4]][0] += t["net"]
        y[t["date"][:4]][1] += t["new"]
    print("by year, now / idea:", " | ".join("%s %+.0f / %+.0f" % (k, *v) for k, v in y.items()))
    quote = {}
    for l in open(QUOTES):
        r = json.loads(l)
        if r["k"] == 5 and r["q"].get("5"):
            quote[r["date"]] = r["q"]["5"]
    A = B = n = 0
    for t in T:
        z = quote.get(t["date"])
        px = z and (z[1] if t["side"] > 0 else z[0])
        if not px or z[1] <= z[0] or z[1] / z[0] > 1.005:
            continue
        D, dist = Q[t["date"]], t["side"] * (px - t["stop"])
        if dist < 0.02:
            continue
        u = dict(t, q=int(min(math.floor(lab.RISK / dist + 1e-9), lab.MAX_NOTIONAL // px)), px=px)
        _, x, _ = lab.walk(D, u["k"], u["side"], u["stop"], px + u["side"] * lab.RISK / u["q"], None)
        A += money(u, x, px, lab.COST, False)
        B += money(u, idea(D, u, px)[0], px, lab.COST, False)
        n += 1
    print("real quote 5 s late, %d trades: now $%+.0f, idea $%+.0f" % (n, A, B))


if __name__ == "__main__":
    main()
