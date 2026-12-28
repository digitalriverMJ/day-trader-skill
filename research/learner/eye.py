#!/usr/bin/env python3
"""Window 4's looks at the live chart (Jose, 28 Dec 2026: read the picture, not only numbers). Each look is written before its outcome and never changed.
eye.py look '{"trend":..,"forming":..,"lines":..,"ema":..,"volume":..,"kind":"TREND UP|TREND DOWN|CHOPPY","lean":"UP|DOWN|NONE","do":"TAKE|WAIT|SKIP","wrong_if":..}'   stamps the time and the live price
eye.py score [YYYY-MM-DD]   what price did 15, 30 and 60 minutes later; looks with a lean, taken against not taken; and the kind of market, eye against numbers:
    the next 45 minutes are a TREND when the net move is at least half of their high-low range, else CHOPPY (fixed 28 Dec 13:14, before the first one)"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import patterns as P  # noqa: E402
import quote_candles as C  # noqa: E402

F = os.path.join(P.OUT, "eye_looks.jsonl")
LOG = "/tmp/claude-0/s/559221174205/scratchpad/trader_%s.log"                    # where the number reader prints its state
NEED = ("kind", "trend", "forming", "lines", "ema", "volume", "lean", "do", "wrong_if")

if __name__ == "__main__":
    n = dt.datetime.now(lab.NY)
    if sys.argv[1] == "look":
        x = json.loads(sys.argv[2])
        if any(a not in x for a in NEED) or x["lean"] not in ("UP", "DOWN", "NONE") or x["kind"] not in ("TREND UP", "TREND DOWN", "CHOPPY") or x["do"] not in ("TAKE", "WAIT", "SKIP"):
            raise SystemExit("REFUSED: needs %s" % ", ".join(NEED))
        B = C.candles(n.date())
        k = max(B)
        M = [y.split("-> ")[1].split(" |")[0] for y in open(LOG % n.date()) if " MARKET | " in y] if os.path.exists(LOG % n.date()) else []
        x["numbers"] = M[-1] if M else None
        with open(F, "a") as f:
            f.write(json.dumps(dict(x, day=str(n.date()), at=n.strftime("%H:%M:%S"), k=k, px=round(B[k][3], 2))) + "\n")
        print("look written %s at %.2f: %s (numbers: %s), lean %s, %s" % (n.strftime("%H:%M"), B[k][3], x["kind"], x["numbers"], x["lean"], x["do"]))
    else:
        d = sys.argv[2] if len(sys.argv) > 2 else str(n.date())
        B, R, K = C.candles(dt.date.fromisoformat(d)), {}, {}
        num = {"CLIMBING": "TREND UP", "BREAKOUT UP": "TREND UP", "FALLING": "TREND DOWN", "BREAKOUT DOWN": "TREND DOWN"}
        for x in (json.loads(y) for y in open(F)):
            if x["day"] != d:
                continue
            s = {"UP": 1, "DOWN": -1, "NONE": 0}[x["lean"]]
            m = [round(B[x["k"] + a][3] - x["px"], 2) if x["k"] + a in B else None for a in (15, 30, 60)]
            print("%s %.2f lean %-4s %-4s | 15/30/60 min later: %s" % (x["at"][:5], x["px"], x["lean"], x["do"], m))
            Z = [B[a] for a in range(x["k"] + 1, x["k"] + 46) if a in B]
            if "kind" in x and len(Z) == 45:
                net, span = Z[-1][3] - x["px"], max(z[1] for z in Z) - min(z[2] for z in Z)
                real = "CHOPPY" if abs(net) < span / 2 else "TREND UP" if net > 0 else "TREND DOWN"
                for who, said in (("eye", x["kind"]), ("numbers", num.get(x["numbers"], "CHOPPY"))):
                    K.setdefault(who, []).append(said == real)
            for i, v in enumerate(m):
                if s and v is not None:
                    R.setdefault((x["do"], (15, 30, 60)[i]), []).append(s * v)
        for a, v in sorted(R.items()):
            print("%s after %d min: %d looks, right %d, %+.2f a share on average" % (*a, len(v), sum(y > 0 for y in v), sum(v) / len(v)))
        for who, v in K.items():
            print("kind of market, %s: right %d of %d" % (who, sum(v), len(v)))
