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
            mean = lambda K: round(sum(run(B, i, t["side"], down, up) for i in K) / len(K), 3)
            g.write(json.dumps({"day": d, "id": t["id"], "chart": "peak" if "peak" in t["line"] else max((e["chart"] for e in E), default="?"), "pattern": "M" if t["side"] < 0 else "W", "usd": t["usd"],
                                "random_day": mean(range(29, 359)), "random_after": mean(range(k, max(k + 1, 359)))}) + "\n")


def show():
    S = collections.defaultdict(list)
    for x in open(BOOK) if os.path.exists(BOOK) else []:
        x = json.loads(x)
        S[x["chart"], x["pattern"]].append(x)
        S["peak" if x["chart"] == "peak" else "done", "all"].append(x)
    for a, X in sorted(S.items()):
        s = lambda n: sum(x[n] for x in X)
        print("%-6s %-4s | %2d trades, %d won | $%+.2f | random minute that day $%+.2f, after the signal $%+.2f" % (*a, len(X), sum(x["usd"] > 0 for x in X), s("usd"), s("random_day"), s("random_after")))


if __name__ == "__main__":
    day(sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(lab.NY).date().isoformat())
    show()
