#!/usr/bin/env python3
"""One-minute QQQ candles from the live quotes (middle of bid and ask), so window 4 can SEE the market (Jose, 28 Dec 2026: "you cant see the market in real time live"). The free feed's trades
are too few to draw a candle. One small request every 4 seconds; it steps back when Alpaca says too many. No order is ever sent.
quote_candles.py run | chart [minutes] [file.png]   (chart: the whole market's candles up to 16 minutes ago, then live quotes, then the feed's few trades, drawn lighter; 20-minute middle line with bands)"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import patterns as P  # noqa: E402

HD = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}
FILE = lambda d: os.path.join(P.OUT, "quotes_%s.jsonl" % d)


def run():
    d = dt.datetime.now(lab.NY).date()
    t0, now_k, X = dt.datetime.combine(d, dt.time(9, 30), lab.NY), None, []
    while dt.datetime.now(lab.NY).time() < dt.time(16, 0):
        wait = 4
        try:
            with urllib.request.urlopen(urllib.request.Request("https://data.alpaca.markets/v2/stocks/QQQ/quotes/latest?feed=iex", headers=HD), timeout=8) as r:
                q = json.load(r)["quote"]
            b, a, now = q["bp"], q["ap"], dt.datetime.now(lab.NY)
            k = int((now - t0).total_seconds() // 60)
            if k != now_k:
                if X and now_k is not None and now_k >= 0:
                    with open(FILE(d), "a") as f:
                        f.write(json.dumps({"k": now_k, "o": X[0], "h": max(X), "l": min(X), "c": X[-1], "n": len(X)}) + "\n")
                now_k, X = k, []
            if a > b > 0 and (a - b) / b < .0004:                                   # a wide quote of one exchange is no price
                X.append(round((a + b) / 2, 3))
        except urllib.error.HTTPError as e:
            print("QUOTES NOTE | %s" % e, flush=True)
            wait = 30 if e.code == 429 else 8
        except Exception as e:
            print("QUOTES NOTE | %r" % e, flush=True)
        time.sleep(wait)


def candles(d):
    """-> {minute: (o, h, l, c, from quotes?)}"""
    B, out, last = P.bars(d), {}, None
    for k, (h, l, c) in enumerate(B):
        out[k] = (last if last is not None else c, max(h, last or h), min(l, last or l), c, False)
        last = c
    t0 = dt.datetime.combine(d, dt.time(9, 30), lab.NY)                          # the whole market's candles, up to 16 minutes ago
    z = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    u = "https://data.alpaca.markets/v2/stocks/QQQ/bars?timeframe=1Min&feed=sip&limit=1000&start=%s&end=%s" % (z(t0), z(dt.datetime.now(lab.NY) - dt.timedelta(minutes=16)))
    with urllib.request.urlopen(urllib.request.Request(u, headers=HD), timeout=15) as r:
        for b in json.load(r).get("bars") or []:
            k = int((dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")) - t0).total_seconds() // 60)
            if 0 <= k < 390:
                out[k] = (b["o"], b["h"], b["l"], b["c"], True, b["v"])
    for x in open(FILE(d)) if os.path.exists(FILE(d)) else []:
        x = json.loads(x)
        if x["n"] >= 5 and not out.get(x["k"], (0,) * 5)[4]:
            out[x["k"]] = (x["o"], x["h"], x["l"], x["c"], True)
    return out


def chart(n=90, png="chart.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = dt.datetime.now(lab.NY).date()
    C = candles(d)
    K = sorted(C)
    c = np.array([C[k][3] for k in K])
    mid = np.array([c[max(0, i - 19):i + 1].mean() for i in range(len(c))])
    sd = np.array([c[max(0, i - 19):i + 1].std() for i in range(len(c))])
    S = slice(-n, None)
    f, (x, y) = plt.subplots(2, 1, figsize=(15, 9.5), sharex=True, height_ratios=[4, 1], gridspec_kw={"hspace": .04})
    for k in K[S]:
        o, h, l, e, q = C[k][:5]
        col = "#1a8f5a" if e >= o else "#c8372d"
        x.plot([k, k], [l, h], color=col, lw=1, alpha=1 if q else .5)
        x.bar(k, max(abs(e - o), .005), bottom=min(o, e), width=.7, color=col, alpha=1 if q else .5)
        if len(C[k]) > 5:
            y.bar(k, C[k][5] / 1000, width=.7, color=col)
    x.plot(K[S], mid[S], color="#555", lw=1.2)
    for s in (2, -2):
        x.plot(K[S], (mid + s * sd)[S], color="#999", lw=.8)
    x.set_xticks([k for k in K[S] if k % 10 == 0], ["%02d:%02d" % divmod(570 + k, 60) for k in K[S] if k % 10 == 0])
    x.yaxis.tick_right()
    y.yaxis.tick_right()
    y.grid(alpha=.2)
    y.set_ylabel("thousand shares, whole market\n(up to 16 minutes ago)")
    x.grid(alpha=.2)
    x.set_title("QQQ 1 minute, %s, last %.2f (pale candles: only the free feed's few trades)" % (dt.datetime.now(lab.NY).strftime("%d %b %H:%M"), c[-1]))
    f.savefig(png, dpi=80, bbox_inches="tight")
    print(png)


if __name__ == "__main__":
    run() if sys.argv[1] == "run" else chart(*([int(sys.argv[2])] if len(sys.argv) > 2 else [90]), *(sys.argv[3:4] or ["chart.png"]))
