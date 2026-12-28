#!/usr/bin/env python3
"""Counts for trump_posts_plan.md: his posts by year and word group. No price is read here, and nothing imports one. The words are the plan's, unchanged.
An EVENT = a post with a side in market hours (09:35 to 14:50 New York, full sessions), none within 60 minutes after the event before it.
Usage: trump_count.py FILE.jsonl.gz [sample N OUT]    (sample: N in-office events with a side, text only, shuffled, for a reader who gets no dates)"""
import collections
import datetime as dt
import gzip
import json
import os
import random
import re
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nyse_cal as N  # noqa: E402

NY = ZoneInfo("America/New_York")
w = lambda s: re.compile(r"(?<!\w)(?:%s)(?!\w)" % "|".join(re.escape(x) for x in s.split("|")), re.I)
TOPIC = w("tariff|tariffs|duties|trade deal|trade war|China|Xi|Mexico|Canada|European Union|EU|imports|chip|chips|semiconductor|semiconductors|Nvidia|export controls")
THREAT = w("impose|increase|increased|raise|additional|effective|retaliate|retaliation|ban|terminate|cancel|will be charged")
PCT = re.compile(r"\d\s?%")
RELIEF = w("agreement|deal|pause|delay|delayed|postpone|suspend|exempt|exemption|good talks|great meeting|very well")
FED, MARKET = w("Federal Reserve|Fed|Powell|interest rate|interest rates"), w("stock market|Dow|Nasdaq|401k")
COMPANY = w("Apple|Amazon|Google|Facebook|Meta|Microsoft|Intel|Tesla")


def group(t):
    if TOPIC.search(t):
        a, b = bool(THREAT.search(t) or PCT.search(t)), bool(RELIEF.search(t))
        if a or b:
            return "MIXED" if a and b else "BAD" if a else "GOOD"
    return "FED" if FED.search(t) else "MARKET" if MARKET.search(t) else "COMPANY" if COMPANY.search(t) else "OTHER"


def full_session(d):
    early = (d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29) or (d.month == 12 and d.day == 24) or (d.month == 7 and d.day == 3)
    return N.is_open(d) and not early


def posts(f):
    for x in gzip.open(f, "rt"):
        r = json.loads(x)
        t = next(r[k] for k in ("time", "utc", "created_at", "time_utc", "t") if k in r)
        r["ny"] = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(NY)
        yield r


def term(d):
    return "2022-24 candidate" if d < dt.date(2025, 1, 20) else "%d in office" % d.year


def main(a):
    P = sorted(posts(a[0]), key=lambda r: r["ny"])
    C, E, kinds, last = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.Counter(), None
    ev = []
    for r in P:
        kinds[r.get("kind")] += 1
        if r.get("kind") != "own" or not (r.get("text") or "").strip():
            continue
        n, y, g = r["ny"], term(r["ny"].date()), group(r["text"])
        C[y]["all own"] += 1
        if not (full_session(n.date()) and dt.time(9, 35) <= n.time() <= dt.time(14, 50)):
            continue
        C[y]["hours"] += 1
        C[y][g] += 1
        if g in ("BAD", "GOOD") and (last is None or (n - last).total_seconds() >= 3600):
            last = n
            E[y][g] += 1
            ev.append(r)
    if len(a) > 1:
        S = [r for r in ev if r["ny"].date() >= dt.date(2025, 1, 20)]
        random.Random(28).shuffle(S)
        S = S[:int(a[2])]
        with open(a[3], "w") as f:
            f.writelines("P%02d. %s\n\n" % (i, " ".join(r["text"].split())[:900]) for i, r in enumerate(S, 1))
        with open(a[3] + ".key", "w") as f:
            json.dump({"P%02d" % i: group(r["text"]) for i, r in enumerate(S, 1)}, f)
        print("sample written:", len(S))
        return
    print(len(P), "posts", P[0]["ny"].date(), "to", P[-1]["ny"].date(), dict(kinds))
    K = ("all own", "hours", "BAD", "GOOD", "MIXED", "FED", "MARKET", "COMPANY", "OTHER")
    print("%-20s" % "", *("%8s" % k for k in K), "| events with a side: BAD GOOD")
    for y in sorted(C):
        print("%-20s" % y, *("%8d" % C[y][k] for k in K), "| %4d %4d" % (E[y]["BAD"], E[y]["GOOD"]))


if __name__ == "__main__":
    main(sys.argv[1:])
