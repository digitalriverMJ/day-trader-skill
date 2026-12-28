"""Score the one-share M and W trades of one day after the close (mw_live_plan.md): python3 mw_score.py [YYYY-MM-DD]. Reads only.
Each trade against the same sell (or buy), same stop and target distance, at a random minute: every minute 10:00 to 15:29 of the day, and only the minutes after
the signal (an M can only complete after a fall, so the earlier minutes of the day are hindsight). No costs in either. All days add up in patterns/mw_scores.jsonl."""
import collections
import datetime as dt
import json
import os
import sys

import lab
import patterns as P

DESK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../trader/desk/learner_acct")
BOOK = os.path.join(P.OUT, "mw_scores.jsonl")


def run(B, k, side, down, up):
    """Dollars a share: in at the close of minute k, stop `down` away, target `up` away, else the close of 15:53. Stop first when one minute holds both."""
    e = B[k][2]
    for h, l, c in B[k + 1:384]:
        if side * ((l if side > 0 else h) - e) <= -down:
            return -down
        if side * ((h if side > 0 else l) - e) >= up:
            return up
    return side * (B[min(383, len(B) - 1)][2] - e)


def day(d):
    L = []
    for f in ("ledger_history.jsonl", "ledger.json"):
        f = os.path.join(DESK, f)
        if os.path.exists(f):
            L += [json.loads(x) for x in open(f)] if f.endswith("l") else [json.load(open(f))]
    T = {t["id"]: t for x in L for t in x.get("trades", [x] if "line" in x else []) if t["line"] in ("w4-mw-p1", "w4-peak-p1") and t["opened"][:10] == d and t["status"] == "closed"}
    if not T:
        return print(d, "no M or W trade closed")
    B, prev = P.bars(dt.date.fromisoformat(d)), [x for x in lab.load_year(int(d[:4])) if x.date.isoformat() < d]
    W = P.All(prev, B[0][2])
    for b in B:
        W.feed(*b)
    old = [json.loads(x) for x in open(BOOK)] if os.path.exists(BOOK) else []
    with open(BOOK, "a") as g:
        for t in T.values():
            if any(o["id"] == t["id"] and o["day"] == d for o in old):
                continue
            k = t["in_m"] - 571
            E = [e for e in W.said if e["what"] == "COMPLETE" and e["pattern"] in "MW" and e["chart"] != "day" and abs(e["k"] - k) <= 1]
            down, up = abs(t["entry"] - t["stop0"]), abs(t["take"] - t["entry"])
            paper = {}
            if "peak" in t["line"]:
                import numpy as np
                import types
                sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards"))
                import w4_peak
                X = np.array(B[:k + 1])
                c = w4_peak.calls(types.SimpleNamespace(k=k, h=X[:, 0], l=X[:, 1], c=X[:, 2]))
                if c and c[-1][0] == k:
                    a, b = ride(B, k, t["side"], t["stop0"], c[-1][3] + t["side"] * abs(c[-1][2] - c[-1][3]))
                    paper = {"ride_A": a, "ride_B": b}
            mean = lambda K: round(sum(run(B, i, t["side"], down, up) for i in K) / len(K), 3)
            g.write(json.dumps({"day": d, "id": t["id"], "chart": "peak" if "peak" in t["line"] else max((e["chart"] for e in E), default="?"), "pattern": "M" if t["side"] < 0 else "W", "usd": t["usd"],
                                "random_day": mean(range(29, 359)), "random_after": mean(range(k, max(k + 1, 359))), **paper}) + "\n")


def ride(B, k, side, stop, goal):
    """On paper, from the close of minute k. -> (A: stop, goal or the end; B: stop, or the first close on the wrong side of the 20-minute middle line once it was on the right side)."""
    e, A, X, was = B[k][2], None, None, False
    for i in range(k + 1, min(384, len(B))):
        h, l, c = B[i]
        mid = sum(b[2] for b in B[max(0, i - 19):i + 1]) / 20 if i >= 19 else c
        hit = side * ((l if side > 0 else h) - stop) <= 0
        if A is None:
            A = side * (stop - e) if hit else side * (goal - e) if side * ((h if side > 0 else l) - goal) >= 0 else None
        if X is None:
            X = side * (stop - e) if hit else side * (c - e) if was and side * (c - mid) < 0 else None
        was = was or side * (c - mid) > 0
    end = side * (B[min(383, len(B) - 1)][2] - e)
    return round(end if A is None else A, 2), round(end if X is None else X, 2)


def show():
    S = collections.defaultdict(list)
    for x in open(BOOK) if os.path.exists(BOOK) else []:
        x = json.loads(x)
        S[x["chart"], x["pattern"]].append(x)
        S["peak" if x["chart"] == "peak" else "done", "all"].append(x)
    for a, X in sorted(S.items()):
        s = lambda n: sum(x[n] for x in X)
        print("%-6s %-4s | %2d trades, %d won | $%+.2f | random minute that day $%+.2f, after the signal $%+.2f" % (*a, len(X), sum(x["usd"] > 0 for x in X), s("usd"), s("random_day"), s("random_after")))
        if any("ride_A" in x for x in X):
            print("            on paper, the full ride: A one height below the dip $%+.2f, B under the middle line $%+.2f" % tuple(sum(x.get(n, 0) for x in X) for n in ("ride_A", "ride_B")))


if __name__ == "__main__":
    day(sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(lab.NY).date().isoformat())
    show()
