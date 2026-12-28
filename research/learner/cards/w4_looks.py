"""W4 line w4-looks: the set looks (looks_plan.md). One share, untested, to learn which kind of reason works. Reads the side that looks_prep.py wrote before."""
import json as _json
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import ideas10 as _I  # noqa: E402
import lab as _lab  # noqa: E402

ID = "w4-looks"
CHART = "clock rule: no chart size"
LOOKED = "none"
WHY = "Window 4's set looks, research/learner/looks_plan.md. NOT TESTED; one share only, under practice in live.json."
LOOKS = {139: "11:50", 179: "12:30", 224: "13:15", 269: "14:00", 314: "14:45"}               # decided when this minute has closed
MINUTES = sorted(LOOKS)


def row(date, k):
    p = _os.path.join(_os.environ.get("LOOKS_DIR") or _os.path.join(_lab.OUT, "looks"), date.isoformat() + ".jsonl")
    R = [_json.loads(x) for x in open(p)] if _os.path.exists(p) else []
    R = [r for r in R if r["look"] == LOOKS[k]]
    return R[0] if R else None                          # the first one written counts; nothing is changed later


def signal(day):
    if day.k not in LOOKS or len(day.prev) < 20:
        return None
    r = row(day.date, day.k)
    side = r and r["sides"].get(r["turn"])
    if not side:
        return None
    import numpy as np
    u = max(.003, float(np.mean([(d.h.max() - d.l.min()) / d.o[0] for d in day.prev[-20:]])) / 4)
    p = float(day.c[day.k])
    return {"side": side, "stop": p * (1 - side * u), "take": None, "hold": 35}
