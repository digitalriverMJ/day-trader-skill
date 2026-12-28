"""W4 line w4-jose: one share on a pattern Jose names live, only when window 4 looks at once and agrees (jose_call.py writes side, stop and exit first). Plan: mw_live_plan.md, third line."""
import json
import os

ID = "w4-jose"
CHART = "clock rule: no chart size"
LOOKED = "nothing: live calls only"
WHY = "Jose, 28 Dec 2026: 'and i also sais when it was happening'. A call from Jose is a reason to look, not an order; for one share only, scored apart."
MINUTES = list(range(29, 359))
HERE = os.path.dirname(os.path.abspath(__file__))
BOOK = os.environ.get("LOOKS_DIR") or os.path.join(HERE, "../../../trader/research/learner/looks")
_USED = set()


def written(date):
    """The trades written today, each with its own key; the trader's main loop takes a new one within seconds."""
    f = os.path.join(BOOK, "jose_%s.jsonl" % date.isoformat())
    if not os.path.exists(f):
        return []
    return [("%s|written %d" % (ID, i), x) for i, x in enumerate(json.loads(y) for y in open(f)) if "t" in x]


def signal(day):
    f = os.path.join(BOOK, "jose_%s.jsonl" % day.date.isoformat())
    if day.k not in MINUTES or not os.path.exists(f):
        return None
    for i, x in enumerate(open(f)):
        x = json.loads(x)
        if "t" not in x and (f, i) not in _USED and x["k"] <= day.k <= x["k"] + 2:
            _USED.add((f, i))
            c = float(day.c[-1])
            if x.get("px") and x["side"] * (c - x["px"]) > .25 * abs(x["px"] - x["stop"]):       # price ran away while the order waited
                print("W4 TOO LATE | %s | decided at %.2f, now %.2f: not taken" % (ID, x["px"], c), flush=True)
                return None
            return {"side": x["side"], "stop": x["stop"], "take": x["take"], "hold": None, "state": "Jose: " + x["why"][:60]}
    return None
