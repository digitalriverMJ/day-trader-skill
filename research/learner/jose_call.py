#!/usr/bin/env python3
"""Write one trade on a pattern Jose names live; the running trader takes it at the next minute (card w4_jose.py), with every limit of the trader.
python3 research/learner/jose_call.py SELL|BUY STOP TARGET "why, in plain words" """
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards"))
import w4_jose as J  # noqa: E402

n = dt.datetime.now(ZoneInfo("America/New_York"))
side, stop, take, why = {"BUY": 1, "SELL": -1}[sys.argv[1]], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
if side * (take - stop) <= 0:
    raise SystemExit("REFUSED: the stop and the target are on the wrong sides")
k = n.hour * 60 + n.minute - 570
if k not in J.MINUTES:
    raise SystemExit("REFUSED: only from 10:00 to 15:28")
with open(os.path.join(J.BOOK, "jose_%s.jsonl" % n.date()), "a") as f:
    f.write(json.dumps({"at": n.strftime("%H:%M:%S"), "k": k, "side": side, "stop": stop, "take": take, "why": why}) + "\n")
print("written %s: one share at the next minute" % n.strftime("%H:%M:%S"))
