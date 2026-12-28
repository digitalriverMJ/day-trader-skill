#!/usr/bin/env python3
"""The eye gate's answers (trader.py asks, window 4 looks at the live chart and answers).
gate.py TAKE|SKIP "ID" "what the picture shows"            answer one ASK (the id is printed in the ASK line)
gate.py pre LINE BUY|SELL|BOTH|NONE "what the picture shows"   a look in the 15 minutes before a set-time entry: which side may go
gate.py score [YYYY-MM-DD]                                  every ASK of the day: taken in money, skipped on paper to its normal exit, in R"""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.environ.get("LOOKS_DIR") or os.path.join(HERE, "../../trader/research/learner/looks")


def path(day):
    return os.path.join(BOOK, "gate_%s.jsonl" % day)


def read(day):
    return [json.loads(x) for x in open(path(day))] if os.path.exists(path(day)) else []


def paper(B, q):
    """A skipped trade from the close of the ASK minute to its stop, bank (1R at most), time or 15:54, in R before costs."""
    s, stop, hold = q["s"]["side"], q["s"]["stop"], q["s"].get("hold")
    e = B[q["k"]][2]
    risk = s * (e - stop)
    if risk <= 0:
        return None
    goal = risk if q["s"].get("take") is None else min(risk, s * (q["s"]["take"] - e))
    last = min(383, len(B) - 1, q["k"] + hold if hold else 999)
    for h, l, c in B[q["k"] + 1:last + 1]:
        if s * ((l if s > 0 else h) - stop) <= 0:
            return -1.0
        if s * ((h if s > 0 else l) - e) >= goal:
            return goal / risk
    return s * (B[last][2] - e) / risk


if __name__ == "__main__":
    a, n = sys.argv, dt.datetime.now(ZoneInfo("America/New_York"))
    k = n.hour * 60 + n.minute - 570
    if a[1] == "score":
        sys.path.insert(0, HERE)
        import patterns as P
        d = a[2] if len(a) > 2 else str(n.date())
        L = json.load(open(os.path.join(HERE, "../../trader/desk/learner_acct/ledger.json")))
        B = P.bars(dt.date.fromisoformat(d))
        for q in L.get("asks", []) if L["date"] == d else []:
            print("%s %-18s %-4s %-7s on paper %s R | %s" % (q["at"], q["line"], "BUY" if q["s"]["side"] > 0 else "SELL", q["do"], "%+.2f" % (paper(B, q) or 0), q.get("why")))
    else:
        if a[1] == "pre":
            x = {"pre": a[2], "k": k, "sides": {"BUY": [1], "SELL": [-1], "BOTH": [1, -1], "NONE": []}[a[3]], "why": a[4]}
        elif a[1] in ("TAKE", "SKIP"):
            x = {"id": a[2], "do": a[1], "why": a[3]}
        else:
            raise SystemExit(__doc__)
        with open(path(n.date()), "a") as f:
            f.write(json.dumps(dict(x, at=n.strftime("%H:%M:%S"))) + "\n")
        print("written", n.strftime("%H:%M:%S"), x)
