#!/usr/bin/env python3
"""THE IDEA BRAIN (window 4; Jose, 27 Dec 2026: "let's start creating that self-learning loop ... extremely important for
the brain and window 4"). Four parts, after the two papers Jose shared as videos (a memory that recalls a path; four
faculties in a row), used as a way of working and not as a price model:
  MEMORY        idea_memory.jsonl: every idea ever tested, tagged, with its strength t and its verdict (notebook, not in git)
  IMAGINATION   the nightly question loop (idea_loop.md); `lenses` says how many ideas each kind of question gets
  UNDERSTANDING `recall`: which past ideas is this one like, and how did they end?
  REASON        `judge`: chance of a pass and likely strength, pulled hard towards the average
It learns: `guess` is written BEFORE a test, `result` after it, and `check` asks whether the judge's guesses about ideas it
has not seen beat the plain average. Until they do, the judge says UNPROVEN and only orders ideas. It picks what to test first. It can
never pass a card, change a gate, add a try or touch a trade.
Usage: idea_brain.py book | recall "words" [tags] | judge tags | lenses [N] | check | show
       idea_brain.py guess ID LENS PCT "one line" tags | [parent=ID] | result ID PASS | result ID FAIL T WHY "BROKE" "LEARNED" "NEXT"
       idea_brain.py lesson ID "BROKE" "LEARNED" "NEXT"  |  curve      (the learning curve: what each failure taught, and whether ideas born from failures do better)
       idea_brain.py closed ID T "one line" "BROKE" "LEARNED" "NEXT" tags [parent=ID]     (stopped at `lab.py basics`, no guess was written: memory only, never scored)
       idea_brain.py parked ID WHY "one line" tags    (set aside without a verdict: the critic sees it, no average and no judge counts it)
`book` prints every old test, ours and the desk's, for a fresh agent to READ and match by cause. `recall` only matches words: when 24 old
tests were described in new words (27 Dec), a reader found nearly all of them and the word search almost none. Never call an idea new from `recall` alone.
WHY of a FAIL: MONEY lost after costs, TIMING random minutes did as well, COPY of a card, FEW trades, CONTROL a plain version did as well
Tags: origin=SOURCE|INVENTED|SURPRISE clock=OPEN|TEN|MIDDAY|LATE act=WITH|AGAINST|CLOCK|MODEL days=ALL|STATE|CALENDAR"""
import datetime as dt
import json
import math
import os
import random
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.path.join(HERE, "..", "..", "trader", "research", "learner")
MEM, CARD = os.path.join(BOOK, "idea_memory.jsonl"), os.path.join(BOOK, "idea_scorecard.jsonl")
LESS = os.path.join(BOOK, "idea_lessons.jsonl")
CLOSED_TO = 88                      # the first rows of the memory: everything tested or closed before the night of 28 Dec 2026
KEYS = {"origin": ("SOURCE", "INVENTED", "SURPRISE"), "clock": ("OPEN", "TEN", "MIDDAY", "LATE"),
        "act": ("WITH", "AGAINST", "CLOCK", "MODEL"), "days": ("ALL", "STATE", "CALENDAR")}
USED = ("clock", "act", "days")     # not origin: ideas found in our own data look strong because they were found there
LENSES = ("FLIP", "BORROW", "CLOCK", "REMOVE", "CROWD", "STAND_ASIDE")
FROZEN = "2026-12-27"      # tags in use (USED) and PULL are fixed from here; the judge is scored only on ideas tested after it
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


def lessons():
    """THE LEARNING CURVE (Jose, 28 Dec 2026 UTC: "you are missing the most important step the learning curve"): for each failed idea three plain lines. The last one counts."""
    return {x["id"]: x for x in rows(LESS)}


def learn(i, broke, learned, nxt, parent=None):
    """BROKE: the part that failed, with the number that shows it. LEARNED: what it says about the market or the people. NEXT: one repair, or 'none, because ...'."""
    if any(len(x.split()) < 3 for x in (broke, learned, nxt)) and "not known" not in broke + learned:
        raise SystemExit("refused: a fail needs three plain lines, BROKE, LEARNED and NEXT ('not known' is allowed, empty is not)")
    with open(LESS, "a") as f:
        f.write(json.dumps({"id": i, "broke": broke, "learned": learned, "next": nxt, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}) + "\n")


def parent(a, M):
    """The failed idea a new one was mended from: parent=ID among the tags. -> (ID or None, the other words). Strategies closed before the night of
    28 Dec 2026 stay closed (Jose, 28 Dec 2026 UTC: "Not the old strategies that have already gone through this process")."""
    p = [x.split("=", 1)[1] for x in a if x.startswith("parent=")]
    if p and p[0] in {m["id"] for m in rows(MEM)[:CLOSED_TO] if m["result"] == "FAIL"}:
        raise SystemExit("refused: %s was closed before 28 Dec 2026 and stays closed; only Jose opens an old one" % p[0])
    if p and p[0] not in {m["id"] for m in M}:
        raise SystemExit("unknown parent " + p[0])
    return (p[0] if p else None), [x for x in a if not x.startswith("parent=")]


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


def desk_tests(name="desk_tests.jsonl"):
    """The desk's own tests (private repo, main, trader/brain/desk_tests.jsonl); None when they can't be read."""
    priv = os.environ.get("DESK_FILES", "/home/user/day-trader-desk-files")
    try:
        subprocess.run(["git", "-C", priv, "fetch", "-q", "origin", "main"], capture_output=True, timeout=60)
        r = subprocess.run(["git", "-C", priv, "show", "FETCH_HEAD:trader/brain/" + name], capture_output=True, text=True, timeout=30)
        return [json.loads(x) for x in r.stdout.splitlines() if x.strip()] or None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def recall_desk(text, D, n=6):
    """The desk's tests that share the rarest words with the idea (plural = singular), one line a family. Words only, not causes."""
    stem = lambda s: {w[:-1] if w.endswith("s") else w for w in words(s)}
    V, df, q, best = [stem(d["what"]) for d in D], {}, stem(text), {}
    for v in V:
        for w in v:
            df[w] = df.get(w, 0) + 1
    for d, v in zip(D, V):
        hit = q & v
        s = sum(math.log((1 + len(D)) / df[w]) for w in hit)
        k = d["batch"] if ":" in d["id"] else d["id"]
        if s > best.get(k, (0,))[0]:
            best[k] = (s, sorted(hit, key=lambda w: df[w]), d)
    return sorted(best.values(), key=lambda x: -x[0])[:n]


def book(M, D):
    """Every old test in one short line, to be read whole. The desk's day-condition sweep is one line: hundreds of near-identical rows."""
    W = lessons()
    L = ["%s | %s | %s %s%s" % (m["id"], m["what"], m["result"], m["why"] or "", " | BROKE %(broke)s | LEARNED %(learned)s | NEXT %(next)s" % W[m["id"]]
                                if m["id"] in W else "") for m in M]
    L += ["%s | %s | %s" % (d["id"], d["what"], d["verdict"][:110]) for d in D if ":" not in d["id"]]
    n = sum(":" in d["id"] for d in D)
    return L + ["day-cond | %d desk tests: does a card earn more on days picked by one condition (gap, VIX, yesterday's range, early move and so on) | see `recall`" % n]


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


def fresh(S, M, say=True):
    """The honest score: strength written down with the guess, BEFORE the test, against the result. Trust needs 10 or more."""
    G = [s for s in S if s.get("judge_t") is not None and s.get("t") is not None]
    if len(G) < 10:
        if say:
            print("since %s: %d fresh ideas scored; UNPROVEN until 10. Use the judge only to order ideas." % (FROZEN, len(G)))
        return False
    G = G[:min(50, len(G) // 10 * 10)]            # looked at only at 10, 20, 30, 40 and 50: checking after every idea finds luck
    d = np.array([(s["t"] - s["avg_t"]) ** 2 - (s["t"] - s["judge_t"]) ** 2 for s in G])
    z = d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))
    if say:
        print("since %s: %d fresh ideas, judge better than the average by %+.2f (z %.1f)" % (FROZEN, len(G), d.mean(), z))
    return z > 2.2                               # was 1.65 at any moment, which trusts a useless judge 15 to 20 times in 100 (desk, 27 Dec 2026)


def check(M, say=True, n=200):
    """The seed only (tagged after the results, so it flatters): judge against average, compared with shuffled results."""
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
    T = [m for m in M if m["t"] is not None]              # studies and ideas without a strength: recall only
    c = a[0] if a else "show"
    if c == "recall":
        for s, m in recall(a[1], tags(a[2:]), M):
            print("%.2f %-22s %-4s %-12s t %s  %s" % (s, m["id"], m["result"], m["why"] or "", "%+.1f" % m["t"] if m["t"] is not None else "  - ", m["what"]))
            if m["id"] in lessons():
                print("       BROKE   %(broke)s\n       LEARNED %(learned)s\n       NEXT    %(next)s" % lessons()[m["id"]])
        D = desk_tests()
        print("THE DESK'S OWN TESTS, by shared words (search again with other words for the same cause):" if D
              else "WARNING: the desk's tests could not be read; look in trader/brain/ on the private repo's main before calling an idea new")
        for s, hit, d in recall_desk(a[1], D or []):
            print("%5.1f %-14s [%s] %s => %s" % (s, d["id"][:14], ", ".join(hit[:5]), d["what"][:230], d["verdict"][:110]))
        H = [{"id": "%s%s %s" % ("OUR NOTE on " if str(h["who"]).startswith("desk ") else "", str(h["set"]).split()[0], h["file"]), "batch": h["set"], "what": h["rule"], "verdict": "%s; costs %s; who pays: %s" % (
            h["claimed"], h["costs"], h["who_pays"])} for h in desk_tests("heard_rules.jsonl") or []]
        print("HEARD IN VIDEOS (claims by strangers, never evidence):" if H else "no video rules in the brain yet")
        for s, hit, d in recall_desk(a[1], H, 4):
            print("%5.1f %-14s [%s] %s => %s" % (s, d["id"], ", ".join(hit[:5]), d["what"][:230], d["verdict"][:160]))
    elif c == "book":
        D = desk_tests()
        print("\n".join(book(M, D or [])))
        if not D:
            raise SystemExit("WARNING: the desk's tests could not be read, so this book is NOT complete")
    elif c == "judge":
        t, p = judge(tags(a[1:]), T)
        print("likely strength t %+.1f (average %+.1f), %s | chance of a pass: use the average, %.0f%%" % (
            t, np.mean([m["t"] for m in T]), "trusted" if fresh(S, T, False) else "UNPROVEN, for ordering only",
            100 * (sum(m["result"] == "PASS" for m in T) + 1) / (len(T) + 1 / BASE)))
    elif c == "lenses":
        print(lenses(int(a[1]) if len(a) > 1 else 18, S))
    elif c == "check":
        check([m for m in T if m.get("seed")])
        fresh(S, T)
        g = [s for s in S if s.get("guess") is not None and s.get("result")]
        if g:
            print("My own guesses: %d, average error %.3f; always saying 1 in 8: %.3f" % (len(g), *(np.mean([
                ((s["result"] == "PASS") - x(s)) ** 2 for s in g]) for x in (lambda s: s["guess"] / 100, lambda s: BASE))))
        g = [x for x in g if x.get("t") is not None]
        if len(g) > 4:                                        # information only: passes are too rare to show skill, the order of strengths is not
            rk = lambda v: np.array([sum(b < a for b in v) + (sum(b == a for b in v) - 1) / 2 for a in v])
            x, y, r = rk([q["guess"] for q in g]), rk([q["t"] for q in g]), np.random.default_rng(1)
            k = np.corrcoef(x, y)[0, 1]
            print("Do ideas I rate higher come out stronger? rank agreement %+.2f on %d ideas (0 = no); by luck this high %.1f%% of the time" % (
                k, len(g), 100 * np.mean([np.corrcoef(x, r.permutation(y))[0, 1] >= k for _ in range(4000)])))
    elif c == "guess":
        par, rest = parent(a[5:], M)
        z = tags(rest)
        if set(z) != set(KEYS) or a[2] not in LENSES + ("SURPRISE", "SOURCE") or any(s.get("id") == a[1] for s in S):
            raise SystemExit("refused: give all four tags and a known lens, and guess once per idea")
        with open(CARD, "a") as f:
            f.write(json.dumps(dict(z, id=a[1], lens=a[2], guess=float(a[3]), what=a[4], parent=par, result=None, judge_t=round(judge(z, T)[0], 3),
                                    avg_t=round(float(np.mean([m["t"] for m in T])), 3),
                                    at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))) + "\n")
        print("guess written:", a[1], a[3] + "%")
    elif c == "result":
        s = [s for s in S if s.get("id") == a[1]]
        if len(s) != 1 or s[0]["result"] or a[2] not in ("PASS", "FAIL") or (a[2] == "FAIL" and len(a) < 8):
            raise SystemExit("refused: needs one open guess, a result is written once, and a FAIL needs WHY and its three lines: BROKE, LEARNED, NEXT")
        if a[2] == "FAIL":
            learn(a[1], *a[5:8])
        s[0].update(result=a[2], t=float(a[3]))
        with open(CARD, "w") as f:
            f.writelines(json.dumps(x) + "\n" for x in S)
        with open(MEM, "a") as f:
            f.write(json.dumps(dict({k: s[0][k] for k in KEYS}, id=a[1], family=a[1], what=s[0]["what"], parent=s[0].get("parent"), t=float(a[3]), result=a[2],
                                    why=a[4] if a[2] == "FAIL" else None)) + "\n")
        print("remembered")
    elif c == "closed":
        par, rest = parent(a[7:], M)
        z = tags(rest)
        if set(z) != set(KEYS) or any(m["id"] == a[1] and m["result"] != "PARKED" for m in M) or any(s.get("id") == a[1] for s in S):
            raise SystemExit("refused: give all four tags, once per idea, and only for an idea without a guess")
        learn(a[1], *a[4:7])
        with open(MEM, "a") as f:
            f.write(json.dumps(dict(z, id=a[1], family=a[1], what=a[3], parent=par, t=float(a[2]), result="FAIL", why="MONEY", stage="basics")) + "\n")
        print("remembered (stopped at basics)")
    elif c == "parked":
        z = tags(a[4:])
        if set(z) != set(KEYS) or any(m["id"] == a[1] for m in M):
            raise SystemExit("refused: give all four tags, once per idea, and only for an idea not in the memory yet")
        with open(MEM, "a") as f:                                 # t stays empty, so averages, judge and pass rates never see it
            f.write(json.dumps(dict(z, id=a[1], family=a[1], what=a[3], t=None, result="PARKED", why=a[2])) + "\n")
        print("remembered (parked, no verdict)")
    elif c == "lesson":
        if a[1] not in {m["id"] for m in M if m["result"] == "FAIL"}:
            raise SystemExit("refused: a lesson belongs to a failed idea in the memory")
        learn(a[1], *a[2:5])
        print("learned from", a[1])
    elif c == "curve":                                            # do ideas born from failures do better than fresh ones?
        F, W = [m for m in M if m["result"] == "FAIL"], lessons()
        print("%d failures, %d with their three lines, %d name a repair (those closed before 28 Dec 2026 are for looking up only) | missing: %s" % (len(F), sum(m["id"] in W for m in F), sum(
            m["id"] in W and not W[m["id"]]["next"].lower().startswith("none") for m in F), ", ".join(m["id"] for m in F if m["id"] not in W) or "none"))
        for nm, Q in (("born from a failure", [m for m in T if m.get("parent")]), ("fresh", [m for m in T if not m.get("parent") and not m.get("seed")])):
            print("%-20s %3d tested, %d passed, average t %s" % (nm, len(Q), sum(m["result"] == "PASS" for m in Q), "%+.2f" % np.mean([m["t"] for m in Q]) if Q else "-"))
    else:
        for k, vs in KEYS.items():
            for v in vs:
                Q = [m for m in T if m[k] == v]
                if Q:
                    print("%-7s %-9s %2d ideas, %d passed, average t %+.1f" % (k, v, len(Q), sum(m["result"] == "PASS" for m in Q), np.mean([m["t"] for m in Q])))


if __name__ == "__main__":
    main(sys.argv[1:])
