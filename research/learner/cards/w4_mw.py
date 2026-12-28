"""W4 line w4-mw: a completed M (sell) or W (buy) on the 1-, 3- or 5-minute chart, one share, to learn it live (mw_live_plan.md). Counted on old days: no better than random."""
import os as _os
import sys as _sys

_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import patterns as _P  # noqa: E402

ID = "w4-mw"
CHART = "clock rule: no chart size"
LOOKED = "first half"
WHY = "Jose, 28 Dec 2026: teach window 4 the M by trading it live. Plan and rule in mw_live_plan.md, written first; the count before July 2020 (patterns_count.py) found no edge. For one share only."
MINUTES = list(range(29, 359))
MOST = 6
_W = {}


def _watch(day):
    """The watcher of this day, fed up to day.k; kept between calls and fed only the new minutes."""
    key = day.date, float(day.o[0]), float(day.h[0])
    w = _W.get(key)
    if w is None or len(w.B) > day.k + 1:
        _W.clear()
        w = _W[key] = _P.All(day.prev, float(day.o[0]))
    for i in range(len(w.B), day.k + 1):
        w.feed(float(day.h[i]), float(day.l[i]), float(day.c[i]))
    return w


def signal(day):
    if day.k not in MINUTES or len(day.prev) < 20:
        return None
    w = _watch(day)
    E = [e for e in w.said if e["k"] <= day.k and e["what"] == "COMPLETE" and e["pattern"] in ("M", "W") and e["chart"] != "day" and e["k"] >= MINUTES[0]]
    N = [e for e in E if e["k"] == day.k]
    if not N or len({e["k"] for e in E}) > MOST:
        return None
    e = max(N, key=lambda x: x["chart"])
    f = next(x for x in w.said if x["chart"] == e["chart"] and x["key"] == e["key"] and x["what"] == "FORMING")
    s = e["side"]
    top = (max if s < 0 else min)(f["first"], f["second"])
    return {"side": s, "stop": round(top - s * .01, 2), "take": round(f["middle"] + s * abs(top - f["middle"]), 2), "hold": None, "state": "%s %s" % (e["chart"], e["pattern"])}
