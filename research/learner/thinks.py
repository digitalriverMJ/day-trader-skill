#!/usr/bin/env python3
"""WINDOW 4 THINKS BY ITSELF (Jose, 28 Dec 2026: "how can we make 4 think by its self"). At every wake that matters (an entry, an exit, a new state of the market, a pattern called, news) one
short think is written BEFORE anything else, with odds, and scored 45 minutes later by code. A think never moves the written stop or exit of an open trade.
 look                         prints price, state, open trades, the last three thinks with their score, and what the idea memory knows about the words given
 write '{"why_now": "...", "see": "...", "up": 0.52, "wrong_if": "...", "lesson": "...", "trade": "none | ..."}'     up = my chance that QQQ is higher in 45 minutes
 exit '{"trade": "...", "right": "...", "luck": "...", "next_time": "..."}'                       after a trade is closed
 score                        fills the outcomes; my odds against 50/50 and against the reader's own side
Score: (up - what happened)^2, lower is better; 50/50 always gets 0.25. Under 50 thinks it says nothing yet."""
import datetime as dt
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import patterns as P  # noqa: E402

F = os.path.join(lab.OUT, "thinks.jsonl")
MUST = ("why_now", "see", "up", "wrong_if", "lesson", "trade")


def rows():
    return [json.loads(x) for x in open(F)] if os.path.exists(F) else []


def save(R):
    with open(F, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in R)


def now():
    """Today's closed minutes and the reader's state at the last five-minute mark."""
    d = dt.datetime.now(lab.NY).date()
    B, M = P.bars(d), lab.load_card(os.path.join(lab.HERE, "cards", "w4_reader.py"))
    import numpy as np
    D = lab.Day()
    D.date, D.k, D.prev = d, len(B) - 1, [x for y in (d.year - 1, d.year) for x in lab.load_year(y) if x.date < d][-260:]
    D.h, D.l, D.c = (np.array([b[i] for b in B], float) for i in range(3))
    D.o = np.concatenate([[B[0][2]], D.c[:-1]])
    k = max([m for m in M.MINUTES if m <= D.k], default=None)
    return d, B, M.state(D, k) if k else "too early", M.SIDE


def fill(R):
    d = dt.datetime.now(lab.NY).date()
    B = P.bars(d) if any(r["day"] == str(d) and r.get("later") is None and r["kind"] == "think" for r in R) else []
    for r in R:
        if r["kind"] == "think" and r.get("later") is None and r["day"] == str(d) and len(B) > min(r["k"] + 45, 383):
            r["later"] = round(B[min(r["k"] + 45, 383)][2] - r["price"], 2)
    return R


def main(a):
    R = fill(rows())
    save(R)
    if a[0] == "look":
        d, B, st, _ = now()
        c = [b[2] for b in B]
        hi, lo = max(b[0] for b in B), min(b[1] for b in B)
        print("QQQ %.2f | open %.2f high %.2f low %.2f | 30 min %+.2f | state %s" % (c[-1], c[0], hi, lo, c[-1] - c[max(0, len(c) - 31)], st))
        L = json.load(open(os.path.join(HERE_ACCT, "ledger.json")))
        for t in L["trades"]:
            print("  trade", t["line"], "SHORT" if t["side"] < 0 else "LONG", t["entry"], t["status"], t.get("usd"))
        for r in R[-3:]:
            print("  before:", {k: r.get(k) for k in ("at", "kind", "up", "see", "later", "next_time") if r.get(k) is not None})
        if len(a) > 1:
            print(subprocess.run([sys.executable, os.path.join(lab.HERE, "idea_brain.py"), "recall", a[1]], capture_output=True, text=True).stdout[:1500])
    elif a[0] == "write":
        x = json.loads(a[1])
        if [k for k in MUST if k not in x] or not 0 < x["up"] < 1:
            raise SystemExit("refused: needs " + ", ".join(MUST))
        d, B, st, side = now()
        R.append(dict(x, kind="think", day=str(d), at=dt.datetime.now(lab.NY).strftime("%H:%M:%S"), k=len(B) - 1, price=B[-1][2], state=st, reader=side.get(st, 0), later=None))
        save(R)
        print("written at %.2f, state %s" % (B[-1][2], st))
    elif a[0] == "exit":
        R.append(dict(json.loads(a[1]), kind="exit", day=str(dt.datetime.now(lab.NY).date()), at=dt.datetime.now(lab.NY).strftime("%H:%M:%S")))
        save(R)
        print("written")
    else:
        T = [r for r in R if r["kind"] == "think" and r.get("later")]
        up = [r["later"] > 0 for r in T]
        if T:
            print("%d thinks scored | mine %.3f | always 50/50 0.250 | side right %d of %d | QQQ rose %d of %d%s" % (len(T), sum((r["up"] - u) ** 2 for r, u in zip(T, up)) / len(T),
                  sum((r["up"] > .5) == u for r, u in zip(T, up) if r["up"] != .5), sum(r["up"] != .5 for r in T), sum(up), len(T), "" if len(T) >= 50 else " | under 50: says nothing yet"))
            S = [(r["reader"], u) for r, u in zip(T, up) if r["reader"]]
            print("the reader's own side in the same moments: right %d of %d" % (sum((s > 0) == u for s, u in S), len(S)))


HERE_ACCT = os.path.join(lab.ROOT, "trader", "desk", "learner_acct")
if __name__ == "__main__":
    main(sys.argv[1:])
