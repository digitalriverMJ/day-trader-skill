#!/usr/bin/env python3
"""Window 4's looks at the live chart (Jose, 28 Dec 2026: read the picture, not only numbers). Each look is written before its outcome and never changed.
eye.py look '{"trend":..,"forming":..,"lines":..,"ema":..,"volume":..,"lean":"UP|DOWN|NONE","do":"TAKE|WAIT|SKIP","wrong_if":..}'   stamps the time and the live price
eye.py score [YYYY-MM-DD]   what price did 15, 30 and 60 minutes later; looks with a lean, taken against not taken"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import patterns as P  # noqa: E402
import quote_candles as C  # noqa: E402

F = os.path.join(P.OUT, "eye_looks.jsonl")
NEED = ("trend", "forming", "lines", "ema", "volume", "lean", "do", "wrong_if")

if __name__ == "__main__":
    n = dt.datetime.now(lab.NY)
    if sys.argv[1] == "look":
        x = json.loads(sys.argv[2])
        if any(a not in x for a in NEED) or x["lean"] not in ("UP", "DOWN", "NONE") or x["do"] not in ("TAKE", "WAIT", "SKIP"):
            raise SystemExit("REFUSED: needs %s" % ", ".join(NEED))
        B = C.candles(n.date())
        k = max(B)
        with open(F, "a") as f:
            f.write(json.dumps(dict(x, day=str(n.date()), at=n.strftime("%H:%M:%S"), k=k, px=round(B[k][3], 2))) + "\n")
        print("look written %s at %.2f: %s, %s" % (n.strftime("%H:%M"), B[k][3], x["lean"], x["do"]))
    else:
        d = sys.argv[2] if len(sys.argv) > 2 else str(n.date())
        B, R = C.candles(dt.date.fromisoformat(d)), {}
        for x in (json.loads(y) for y in open(F)):
            if x["day"] != d:
                continue
            s = {"UP": 1, "DOWN": -1, "NONE": 0}[x["lean"]]
            m = [round(B[x["k"] + a][3] - x["px"], 2) if x["k"] + a in B else None for a in (15, 30, 60)]
            print("%s %.2f lean %-4s %-4s | 15/30/60 min later: %s" % (x["at"][:5], x["px"], x["lean"], x["do"], m))
            for i, v in enumerate(m):
                if s and v is not None:
                    R.setdefault((x["do"], (15, 30, 60)[i]), []).append(s * v)
        for a, v in sorted(R.items()):
            print("%s after %d min: %d looks, right %d, %+.2f a share on average" % (*a, len(v), sum(y > 0 for y in v), sum(v) / len(v)))
