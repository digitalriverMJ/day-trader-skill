#!/usr/bin/env python3
"""THE ANSWER SHEET (desk, 27 Dec 2026). A test gives one PASS or FAIL, so guessing well is learned very slowly. Here twelve small
guesses are written BEFORE the same single test and all are scored by it: more to learn from, no extra try, no gate touched.
RANGES (low, middle, high; the truth should fall inside 8 times in 10): trades, r (average R a trade after costs), t, random (share of
random-timing copies beaten, 0 to 1), stops (share of trades stopped, 0 to 1), hold (average minutes held).
CHANCES (0 to 1): G1 G2 G3 G4 G5 (each gate passes), halves (net above zero in both halves of the older years).
The rival is a plain one: the spread and the pass rates of every card tested before. Guesses on one card are linked, so CARDS are
counted, not guesses: under 20 cards it says TOO FEW. It never picks a test, passes a card or unlocks the judge.
Usage: answers.py rival                      the plain guess, from past cards
       answers.py write ID '{"trades":[90,105,120],...,"G1":0.4,...}'     once, after its `basics` and before its `test`
       answers.py score                      reads the lab's ledger and trade files"""
import datetime as dt
import json
import os
import sys
from statistics import NormalDist

import numpy as np

BOOK = os.environ.get("W4_BOOK") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "trader", "research", "learner")
RANGE, CHANCE = ("trades", "r", "t", "random", "stops", "hold"), ("G1", "G2", "G3", "G4", "G5", "halves")
Q = np.array([.1, .5, .9])


def rows(f):
    p = os.path.join(BOOK, f)
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []


def truth():
    """{card: what its LAST older-years test showed}, in the order tested. A card whose text never ran has no truth."""
    out = {}
    for r in rows("ledger.jsonl"):
        x = r.get("res") or {}
        if r["kind"] != "test" or not x.get("trades"):
            continue
        z = {"trades": x["trades"], "r": x["net"] / 100 / x["trades"], "t": x["t"], "random": x.get("beats_random")}
        z.update({k: float(v) for k, v in r["gates"].items()})
        T = rows(r["id"] + "_older.jsonl")
        if len(T) == x["trades"]:                                            # the file belongs to this test
            half = [sum(y["net"] for y in T if (y["date"] < "2020-07-01") == a) for a in (True, False)]
            z.update(stops=np.mean([y["why"] == "stop" for y in T]), hold=np.mean([y["j"] - y["k"] for y in T]), halves=float(min(half) > 0))
        out.pop(r["id"], None)
        out[r["id"]] = {k: float(v) for k, v in z.items() if v is not None}
    return out


def rival(P):
    """The plain guess from past cards: their 10%, 50% and 90% points, and their pass rates pulled a little to one half."""
    z = {k: [round(float(v), 4) for v in np.quantile([p[k] for p in P if k in p], Q)] for k in RANGE}
    z.update({k: round((sum(p[k] for p in P if k in p) + 1) / (sum(k in p for p in P) + 2), 3) for k in CHANCE})
    return z


def loss(k, g, y):
    if k in CHANCE:
        return (g - y) ** 2
    g = np.array(g)
    return float(np.mean(2 * ((y < g) - Q) * (g - y)))


def main(a):
    c, T, S = a[0] if a else "score", truth(), rows("answers.jsonl")
    if c == "rival":
        print(json.dumps(rival(list(T.values()))))
    elif c == "write":
        g = json.loads(a[2])
        bad = [k for k in RANGE if len(g.get(k, [])) != 3 or sorted(g[k]) != list(g[k])] + [k for k in CHANCE if not 0 <= g.get(k, -1) <= 1]
        if bad or set(g) - set(RANGE + CHANCE):
            raise SystemExit("refused: three rising numbers or a chance needed for %s" % (bad or "known names only"))
        seen = [r["kind"] for r in rows("ledger.jsonl") if r["id"] == a[1]]                       # learner-v1 amendment 5: basics first, then the guesses
        if any(s["id"] == a[1] for s in S) or (seen and seen != ["try", "basics"]):
            raise SystemExit("refused: one sheet a card, and only before its `test`")
        with open(os.path.join(BOOK, "answers.jsonl"), "a") as f:
            f.write(json.dumps({"id": a[1], "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "guess": g, "rival": rival(list(T.values()))}) + "\n")
        n = len({r["sha"] for r in rows("ledger.jsonl") if r["kind"] == "try"}) + (not seen)
        print("sheet written for %s: push the notebook, then test. This is try %d: about t %.2f on the older years is what the best of %d empty rules "
              "reaches 1 time in 20 (information, not a gate)" % (a[1], n, NormalDist().inv_cdf(.95 ** (1 / n)), n))
    else:
        S = [s for s in S if s["id"] in T]
        if not S:
            print("no scored sheet yet")
            return
        print("%d cards scored%s" % (len(S), "; TOO FEW to say anything (needs 20)" if len(S) < 20 else ""))
        for k in RANGE + CHANCE:
            X = [(loss(k, s["guess"][k], T[s["id"]][k]), loss(k, s["rival"][k], T[s["id"]][k]), s) for s in S if k in T[s["id"]]]
            if X:
                m, r = np.mean([x[0] for x in X]), np.mean([x[1] for x in X])
                hit = "" if k in CHANCE else " | %d of %d inside the range" % (sum(s["guess"][k][0] <= T[s["id"]][k] <= s["guess"][k][2] for *_, s in X), len(X))
                print("%-7s error %.4f, plain rival %.4f%s" % (k, m, r, hit))


if __name__ == "__main__":
    main(sys.argv[1:])
