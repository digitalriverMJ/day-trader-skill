#!/usr/bin/env python3
"""Write one trade on a pattern Jose names live; the running trader takes it within seconds (cards w4_jose.py, w4_picture.py), with every limit of the trader.
python3 research/learner/jose_call.py SELL|BUY STOP TARGET "why, in plain words" [--mine]      (--mine: my own read of the picture, card w4_picture.py, at most twelve a day; start the why with the strategy's name, e.g. FLAG:)"""
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards"))
import w4_jose as J  # noqa: E402

mine = "--mine" in sys.argv
with urllib.request.urlopen(urllib.request.Request("https://data.alpaca.markets/v2/stocks/QQQ/quotes/latest?feed=iex", headers={"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}), timeout=8) as r:
    q = json.load(r)["quote"]
px = round((q["bp"] + q["ap"]) / 2, 3)
n = dt.datetime.now(ZoneInfo("America/New_York"))
side, stop, take, why = {"BUY": 1, "SELL": -1}[sys.argv[1]], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
if side * (take - stop) <= 0 or side * (px - stop) <= .02:
    raise SystemExit("REFUSED: the stop and the target are on the wrong sides of %.2f" % px)
k = n.hour * 60 + n.minute - 570
if k not in J.MINUTES:
    raise SystemExit("REFUSED: only from 10:00 to 15:28")
f = os.path.join(J.BOOK, "%s_%s.jsonl" % ("picture" if mine else "jose", n.date()))
if mine and os.path.exists(f) and len(open(f).readlines()) >= 12:
    raise SystemExit("REFUSED: twelve picture trades today")
with open(f, "a") as f:
    f.write(json.dumps({"at": n.strftime("%H:%M:%S"), "t": round(n.timestamp(), 1), "k": k, "px": px, "side": side, "stop": stop, "take": take, "why": why}) + "\n")
print("written %s at %.2f: one share within seconds, unless price has run away or sits too close to the stop" % (n.strftime("%H:%M:%S"), px))
