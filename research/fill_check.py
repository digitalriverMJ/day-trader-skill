#!/usr/bin/env python3
"""Real-quote entry check for window 4's two live cards. A cost measurement, NOT a new trial: signals, stops, takes and
exits stay the lab's own; only the entry price changes. Fixed before any result (26 Dec 2026, New York):
  entry = the SIP ask (long) or bid (short) standing T seconds after the entry minute opens, T = 0, 2, 5, 10, 20;
  the entry side pays no extra cent (the spread is in the quote), the exit still pays 1 cent a share and the fees;
  shares, stop and 1R take come from lab.fill at that price. Quotes crossed or wider than 0.5% are skipped.
  Compared with the lab on the SAME trades. Headline T = 5 and 10 (the live runner's measured delay range).
Limit: after entry the walk still uses 1-minute bars; exits are not re-timed. LEARNER_DATA = bar folder.
Usage: fill_check.py get | run. Quotes and output stay outside git."""
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "learner"))
import lab  # noqa: E402

RES = os.path.join(os.path.dirname(HERE), "trader", "research")
OUT = os.path.join(RES, "fill_quotes.jsonl")
CARDS = ["w4_open_impulse.py", "w4_gap_confirm_0945.py"]
SECS, NY = (0, 2, 5, 10, 20), ZoneInfo("America/New_York")


def quotes(date, k):
    t0 = dt.datetime.fromisoformat(date).replace(hour=9, minute=30, tzinfo=NY) + dt.timedelta(minutes=k)
    t0 = t0.astimezone(dt.timezone.utc)
    f = lambda t: t.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"  # noqa: E731
    out, rows, tok = {}, [], ""
    u = ("https://data.alpaca.markets/v2/stocks/QQQ/quotes?feed=sip&limit=10000&start=%s&end=%s"
         % (f(t0 - dt.timedelta(seconds=5)), f(t0 + dt.timedelta(seconds=max(SECS)))))
    while tok is not None:                                  # one request a day instead of five: same quotes, 5x faster
        for n in range(12):
            try:
                rq = urllib.request.Request(u + (tok and "&page_token=" + tok), headers={
                    "APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
                d = json.load(urllib.request.urlopen(rq, timeout=30))
                break
            except (urllib.error.URLError, OSError):
                time.sleep(5)
        else:
            return {"date": date, "k": k, "q": {}}
        rows, tok = rows + (d.get("quotes") or []), d.get("next_page_token")
    for s in SECS:
        z = f(t0 + dt.timedelta(seconds=s))[:-1]            # quotes standing at that moment (text order = time order)
        q = [r for r in rows if r["t"].rstrip("Z").ljust(29, "0") <= z.ljust(29, "0")]
        out[s] = [q[-1]["bp"], q[-1]["ap"], q[-1]["t"]] if q else None
    return {"date": date, "k": k, "q": out}


def trades(days):
    return {c: lab.run(os.path.join(HERE, "learner", "cards", c), days) for c in CARDS}


def tstat(x):
    return x.mean() / x.std(ddof=1) * math.sqrt(len(x))


def main(cmd):
    days = lab.load(sealed=True)
    T = trades(days)
    if cmd == "get":
        have = {(r["date"], r["k"]) for r in map(json.loads, open(OUT))} if os.path.exists(OUT) else set()
        want = sorted({(t["date"], t["k"]) for c in T for t in T[c]} - have, reverse=True)
        print("wanted", len(want), flush=True)
        with cf.ThreadPoolExecutor(8) as ex, open(OUT, "a") as f:
            for r in ex.map(lambda a: quotes(*a), want):
                f.write(json.dumps(r) + "\n")
                f.flush()
        return print("done")
    Q = {(r["date"], r["k"]): r["q"] for r in map(json.loads, open(OUT))}
    by = {d.date.isoformat(): d for d in days}
    for c in CARDS:
        print("==", c, len(T[c]), "lab trades")
        for s in SECS:
            a, b, slip, skip = [], [], [], 0
            for t in T[c]:
                q = (Q.get((t["date"], t["k"])) or {}).get(str(s))
                if not q or q[0] <= 0 or q[1] < q[0] or q[1] / q[0] > 1.005:
                    skip += 1
                    continue
                D, k = by[t["date"]], t["k"]
                px, old = (q[1] if t["side"] > 0 else q[0]), float(D.o[k])
                D.o[k] = px
                n = lab.fill(D, k, {"side": t["side"], "stop": t["stop"], "take": None, "hold": t["hold"]})
                D.o[k] = old
                if not n:
                    skip += 1
                    continue
                a.append(t["net"])
                b.append(n["net"] + lab.COST * n["q"])
                slip.append(t["side"] * (px / old - 1) * 1e4)
            a, b = np.array(a), np.array(b)
            print("  +%2ds: %4d trades (skipped %d) | lab $%+.0f t %.2f | real quote $%+.0f t %.2f, $%+.2f each | "
                  "entry worse by %.2f bp mean, %.2f median" % (s, len(a), skip, a.sum(), tstat(a), b.sum(), tstat(b),
                                                                b.mean(), np.mean(slip), np.median(slip)))


if __name__ == "__main__":
    main(sys.argv[1])
