#!/usr/bin/env python3
"""Rehearse window 4's trader with several cards at once, on past days when many lines are open together.
Inside each minute the price goes open, low, high, close (or open, high, low, close on a falling minute).
A day is ok when: the trader ends normally, every trade is closed, the broker ends flat with no order left, no ALERT, and every
trade has the side the lab says and is there if the lab has it. Nothing leaves this machine; no real order can be sent.
PRACTICE=card.py,card.py adds the one-share practice lines. COPIES=1 adds the $100 copy of every card (learner-v1.md, amendment 2).
EYE_TEST=1 turns the eye gate on (answers from LOOKS_DIR/gate_<day>.jsonl); lines then trade less than the lab, so PROBLEM is expected and the output is printed.
Usage: LEARNER_DATA=folder rehearse.py DAYS CANCEL_DELAY card.py card.py ...     (DAYS = how many, or dates with commas)"""
import collections
import contextlib
import datetime as dt
import io
import json
import os
import sys

import practice_broker as h
from practice_broker import T, go, lab, led, setup, ts

want, delay, cards = sys.argv[1], float(sys.argv[2]), [os.path.join(T.HERE, "cards", os.path.basename(c)) for c in sys.argv[3:]]
h.CARDS[:] = cards
T.LIVE = os.path.join(h.S, "live_rehearsal.json")
names, copies = [os.path.basename(c) for c in cards], os.environ.get("COPIES") == "1"
prac = [c for c in os.environ.get("PRACTICE", "").split(",") if c]
json.dump(dict({"cards": names, "practice": prac, "practice_on": bool(prac), "eye_gate": bool(os.environ.get("EYE_TEST"))}, **({"copies_100": names} if copies else {})), open(T.LIVE, "w"))
T.fresh = lambda M, day: True
lab.committed = lambda p: True
year = [d for y in (2024, 2025, 2026) for d in h.load_year(y)]
exp = collections.defaultdict(dict)
for c in cards:
    for t in lab.run(c, year):
        exp[t["date"]][lab.load_card(c).ID] = t
        if copies:
            exp[t["date"]][lab.load_card(c).ID + T.COPY_END] = t
for c in prac:
    for t in lab.run(os.path.join(T.HERE, "cards", c), year):
        exp[t["date"]][lab.load_card(os.path.join(T.HERE, "cards", c)).ID + T.PRACTICE_END] = t


def together(X):
    return max(sum(a["k"] <= t["k"] < a["j"] for a in X.values()) for t in X.values())


by = {d.date.isoformat(): d for d in year if d.date.year == 2026}
if want.isdigit():
    top = max(together(exp[d]) for d in by if exp[d])
    pool = [d for d in by if exp[d] and together(exp[d]) == top]
    pick = []
    for why in ("stop", "take", "flat"):                                 # make sure every way out is met
        pick += [d for d in pool if any(t["why"] == why for t in exp[d].values()) and d not in pick][:max(1, int(want) // 3)]
    days = sorted((pick + [d for d in pool if d not in pick])[:int(want)])
else:
    days = want.split(",")
bad, seen = 0, collections.Counter()
for d in days:
    D, t0 = by[d], ts(dt.date.fromisoformat(d), "09:30:00")

    def path(t, D=D, t0=t0):
        k = int(min(389, max(0, (t - t0) // 60)))
        f = min(1, max(0, (t - t0 - 60 * k) / 60)) * 3
        P = [D.o[k], D.l[k], D.h[k], D.c[k]] if D.c[k] >= D.o[k] else [D.o[k], D.h[k], D.l[k], D.c[k]]
        i = min(2, int(f))
        return float(P[i] + (P[i + 1] - P[i]) * (f - i))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        b = setup(D.date, path, name="reh", cancel_delay=delay)
        rc = go()
    L = led()["trades"]
    left = b.pos["QQQ"], [o["status"] for o in b.orders.values() if o["status"] in ("new", "accepted", "pending_cancel")]
    got = {t["line"]: t for t in L}
    same = set(got) == set(exp[d]) and all(got[a]["side"] == exp[d][a]["side"] for a in got)
    ok = rc == 0 and left == (0, []) and all(t["status"] == "closed" for t in L) and same and "ALERT" not in out.getvalue()
    bad += not ok
    seen.update(t["why"] for t in exp[d].values())
    print("%s %s | open together %d | %s" % (d, "ok" if ok else "PROBLEM", together(exp[d]) if exp[d] else 0, "; ".join("%s %s %s sh %s-%s %s (lab %s)" % (
        t["line"][3:], "long" if t["side"] > 0 else "short", t["qty"], t.get("in_m"), t.get("out_m"), str(t.get("why") or t.get("exit_why"))[:24],
        exp[d].get(t["line"], {}).get("why")) for t in L)), flush=True)
    if not ok:
        print("   rc %s, left %s, lab expected %s\n%s" % (rc, left, {a: (t["side"], t["why"]) for a, t in exp[d].items()}, out.getvalue()[-(99999 if os.environ.get("EYE_TEST") else 2500):]))
print("%d days, cancel delay %g s, problems %d | lab exits met: %s" % (len(days), delay, bad, dict(seen)))
sys.exit(1 if bad else 0)
