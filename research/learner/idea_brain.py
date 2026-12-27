#!/usr/bin/env python3
"""THE IDEA BRAIN (window 4; Jose, 27 Dec 2026: "let's start creating that self-learning loop ... extremely important for
the brain and window 4"). Four parts, after the two papers Jose shared as videos (a memory that recalls a path; four
faculties in a row), used as a way of working and not as a price model:
  MEMORY        idea_memory.jsonl: every idea ever tested, tagged, with its strength t and its verdict (notebook, not in git)
  IMAGINATION   the nightly question loop (idea_loop.md); `lenses` says how many ideas each kind of question gets
  UNDERSTANDING `recall`: which past ideas is this one like, and how did they end?
  REASON        `judge`: chance of a pass and likely strength, pulled hard towards the average
It learns: `guess` is written BEFORE a test, `result` after it, and `check` asks whether the judge's guesses about ideas it
has not seen beat the plain average. Until they do, the judge says so and hands back the average. It picks what to test first. It can
never pass a card, change a gate, add a try or touch a trade.
Usage: idea_brain.py recall "words" [tags] | judge tags | lenses [N] | check | show
       idea_brain.py guess ID LENS PCT "one line" tags | result ID PASS|FAIL T
Tags: origin=SOURCE|INVENTED|SURPRISE clock=OPEN|TEN|MIDDAY|LATE act=WITH|AGAINST|CLOCK|MODEL days=ALL|STATE|CALENDAR"""
import datetime as dt
import json
import math
import os
import random
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, "..", "..", "trader", "research", "learner")
MEM, CARD = os.path.join(BOOK, "idea_memory.jsonl"), os.path.join(BOOK, "idea_scorecard.jsonl")
KEYS = {"origin": ("SOURCE", "INVENTED", "SURPRISE"), "clock": ("OPEN", "TEN", "MIDDAY", "LATE"),
        "act": ("WITH", "AGAINST", "CLOCK", "MODEL"), "days": ("ALL", "STATE", "CALENDAR")}
USED = ("clock", "act", "days")     # not origin: ideas found in our own data look strong because they were found there
LENSES = ("FLIP", "BORROW", "CLOCK", "REMOVE", "CROWD", "STAND_ASIDE")
PULL, LENS_PULL, BASE = 8.0, 8.0, 1 / 8.0          # pseudo-ideas behind the average; prior pass rate of a lens
STOP = set("the a an of to and in on at is it its if or for with then than by from day days".split())


def rows(p):
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []


def tags(a):
    z = dict(x.split("=", 1) for x in a if "=" in x)
    for k, v in z.items():
        if v not in KEYS.get(k, ()):
            raise SystemExit("unknown tag %s=%s" % (k, v))
    return z


def words(s):
    return {w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in STOP}


def recall(text, z, M, n=5):
    """Likeness 0 to 1: half rare shared words, half shared tags."""
    df = {}
    for m in M:
        for w in words(m["what"]):
            df[w] = df.get(w, 0) + 1
    idf = lambda w: math.log((1 + len(M)) / (1 + df.get(w, 0))) + 0.1
    q, out = words(text), []
    for m in M:
        v = words(m["what"])
        a = sum(idf(w) ** 2 for w in q & v) / math.sqrt(sum(idf(w) ** 2 for w in q) * sum(idf(w) ** 2 for w in v) or 1)
        b = sum(m[k] == z[k] for k in z) / len(z) if z else a
        out.append((0.5 * a + 0.5 * b, m))
    return sorted(out, key=lambda x: -x[0])[:n]


def judge(z, M):
    """-> (likely t, chance of a pass): the average plus each tag's own difference, shrunk by n / (n + PULL) and shared."""
    z = {k: v for k, v in z.items() if k in USED}
    t, p = np.array([m["t"] for m in M]), np.array([m["result"] == "PASS" for m in M], float)
    mt, mp = t.mean(), (p.sum() + 1) / (len(p) + 1 / BASE)
    dt_, dp = 0.0, 0.0
    for k, v in z.items():
        i = np.array([m[k] == v for m in M])
        if i.any():
            w = i.sum() / (i.sum() + PULL) / math.sqrt(len(z))
            dt_ += w * (t[i].mean() - mt)
            dp += w * (p[i].mean() - p.mean())
    return mt + dt_, float(np.clip(mp + dp, 0.01, 0.90))


def _gain(M):
    """Leave one FAMILY out: how much smaller the judge's squared error is than the average's (strength, pass)."""
    d = []
    for m in M:
        R = [x for x in M if x["family"] != m["family"]]
        a, b = judge({k: m[k] for k in USED}, R)
        mt, mp = np.mean([x["t"] for x in R]), (sum(x["result"] == "PASS" for x in R) + 1) / (len(R) + 1 / BASE)
        w = m["result"] == "PASS"
        d.append(((m["t"] - mt) ** 2 - (m["t"] - a) ** 2, (w - mp) ** 2 - (w - b) ** 2))
    return np.mean(d, axis=0)


def check(M, say=True, n=200):
    """Does the judge beat the average on ideas it has not seen, by more than 95% of runs with the results shuffled?"""
    g, r, S = _gain(M), random.Random(5), []
    for _ in range(n):
        y = [(m["t"], m["result"]) for m in M]
        r.shuffle(y)
        S.append(_gain([dict(m, t=a, result=b) for m, (a, b) in zip(M, y)]))
    pv = ((np.array(S) >= g).sum(0) + 1) / (n + 1)
    ok = [bool(x > 0 and p < 0.05) for x, p in zip(g, pv)]
    if say:
        print("%d ideas, %d families (tags were written after the first 33 results, so this flatters)" % (len(M), len({m["family"] for m in M})))
        for nm, x, p, k in zip(("strength", "chance of a pass"), g, pv, ok):
            print("%s: error smaller by %+.4f, shuffled p %.3f -> %s" % (nm, x, p, "TRUST a little" if k else "NOT better, use the average"))
    return ok


def lenses(n, S, seed=None):
    """At least 2 ideas a lens; the rest go by a random draw from what each lens has earned so far."""
    r, out = random.Random(seed or str(dt.date.today())), {k: 2 for k in LENSES}
    for _ in range(max(0, n - 2 * len(LENSES))):
        d = {}
        for k in LENSES:
            T = [s for s in S if s["lens"] == k and s.get("result") in ("PASS", "FAIL")]
            w = sum(s["result"] == "PASS" for s in T)
            d[k] = r.betavariate(BASE * LENS_PULL + w, (1 - BASE) * LENS_PULL + len(T) - w)
        out[max(d, key=d.get)] += 1
    return out


def main(a):
    M, S = rows(MEM), rows(CARD)
    c = a[0] if a else "show"
    if c == "recall":
        for s, m in recall(a[1], tags(a[2:]), M):
            print("%.2f %-24s %-4s t %+.1f  %s" % (s, m["id"], m["result"], m["t"], m["what"]))
    elif c == "judge":
        z = tags(a[1:])
        t, p = judge(z, M)
        ok = check(M, False)
        base = (np.mean([m["t"] for m in M]), (sum(m["result"] == "PASS" for m in M) + 1) / (len(M) + 1 / BASE))
        print("likely strength t %+.1f%s | chance of a pass %.0f%%%s" % (
            t if ok[0] else base[0], "" if ok[0] else " (the average; tags not trusted yet)",
            100 * (p if ok[1] else base[1]), "" if ok[1] else " (the average; tags not trusted yet)"))
    elif c == "lenses":
        print(lenses(int(a[1]) if len(a) > 1 else 18, S))
    elif c == "check":
        check(M)
        g = [s for s in S if s.get("guess") is not None and s.get("result")]
        if g:
            print("My own guesses: %d, average error %.3f; always saying 1 in 8: %.3f" % (len(g), *(np.mean([
                ((s["result"] == "PASS") - x(s)) ** 2 for s in g]) for x in (lambda s: s["guess"] / 100, lambda s: BASE))))
    elif c == "guess":
        z = tags(a[5:])
        if set(z) != set(KEYS) or a[2] not in LENSES + ("SURPRISE", "SOURCE") or any(s.get("id") == a[1] for s in S):
            raise SystemExit("refused: give all four tags and a known lens, and guess once per idea")
        with open(CARD, "a") as f:
            f.write(json.dumps(dict(z, id=a[1], lens=a[2], guess=float(a[3]), what=a[4], result=None,
                                    at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))) + "\n")
        print("guess written:", a[1], a[3] + "%")
    elif c == "result":
        s = [s for s in S if s.get("id") == a[1]]
        if len(s) != 1 or s[0]["result"] or a[2] not in ("PASS", "FAIL"):
            raise SystemExit("refused: needs one open guess, and a result is written once")
        s[0].update(result=a[2], t=float(a[3]))
        with open(CARD, "w") as f:
            f.writelines(json.dumps(x) + "\n" for x in S)
        with open(MEM, "a") as f:
            f.write(json.dumps(dict({k: s[0][k] for k in KEYS}, id=a[1], family=a[1], what=s[0]["what"], t=float(a[3]), result=a[2])) + "\n")
        print("remembered")
    else:
        for k, vs in KEYS.items():
            for v in vs:
                T = [m for m in M if m[k] == v]
                if T:
                    print("%-7s %-9s %2d ideas, %d passed, average t %+.1f" % (k, v, len(T), sum(m["result"] == "PASS" for m in T), np.mean([m["t"] for m in T])))


if __name__ == "__main__":
    main(sys.argv[1:])
