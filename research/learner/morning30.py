#!/usr/bin/env python3
"""The first half hour (09:30 to 09:59 New York) of the 13 big Nasdaq stocks and QQQ, one bar a session: open, close, shares, dollars. Built from
Alpaca's 30-minute bars (SIP, split-adjusted), kept outside git in lab.DATA/M30-<SYM>.json. A card may read a day's bar only once its minute 29 has
closed: `first(day, sym)` refuses earlier. The 13 were picked knowing who is big today (ten of them led in early 2016, AMD, NVDA and TSLA did not).
Usage: morning30.py download LASTYEAR | check"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

BIG = ("AAPL", "AMD", "AMGN", "AMZN", "CMCSA", "CSCO", "GILD", "GOOGL", "INTC", "META", "MSFT", "NVDA", "TSLA")
_C = {}


def table(sym):
    if sym not in _C:
        _C[sym] = json.load(open(os.path.join(lab.DATA, "M30-%s.json" % sym)))
    return _C[sym]


def first(day, sym, d=None):
    """[open, close, shares, dollars] of `sym` on date d (default: the day itself); None when there is no bar."""
    if day.k < 29 or d is not None and d > day.date:
        raise ValueError("the first half hour has not closed yet")
    return table(sym).get((d or day.date).isoformat())


def download(sym, last):
    hd = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID") or "placeholder", "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY") or "placeholder"}
    out, tok = {}, None
    while True:
        q = {"timeframe": "30Min", "start": "2016-01-01T00:00:00Z", "end": "%d-12-31T23:59:00Z" % last, "adjustment": "split", "feed": "sip", "limit": 10000}
        if tok:
            q["page_token"] = tok
        u = "https://data.alpaca.markets/v2/stocks/%s/bars?%s" % (sym, urllib.parse.urlencode(q))
        for i in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers=hd), timeout=60) as r:
                    d = json.load(r)
                break
            except OSError as e:
                if i == 4 or getattr(e, "code", 0) in (401, 403):
                    raise SystemExit("%s: %s" % (sym, e))
                time.sleep(2 ** i)
        for b in d.get("bars") or []:
            t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(lab.NY)
            if (t.hour, t.minute) == (9, 30):
                out[t.date().isoformat()] = [b["o"], b["c"], b["v"], b["v"] * b["vw"]]
        tok = d.get("next_page_token")
        if not tok:
            break
    json.dump(out, open(os.path.join(lab.DATA, "M30-%s.json" % sym), "w"))
    print(sym, len(out), min(out), max(out), flush=True)


def check():
    """QQQ's 30-minute bar against the lab's own 1-minute bars; gaps in the 13. No trade result."""
    Q = [d for d in lab.load()]
    T = table("QQQ")
    e = np.array([[T[d.date.isoformat()][2] / d.v[:30].sum() - 1, T[d.date.isoformat()][1] / d.c[29] - 1, T[d.date.isoformat()][0] / d.o[0] - 1] for d in Q if d.date.isoformat() in T])
    print("QQQ: %d of %d sessions; volume off by median %.2f%%, worst 1%% %.2f%%; close off by worst 1%% %.4f%%; open %.4f%%" % (
        len(e), len(Q), 100 * np.median(np.abs(e[:, 0])), 100 * np.quantile(np.abs(e[:, 0]), .99), 100 * np.quantile(np.abs(e[:, 1]), .99), 100 * np.quantile(np.abs(e[:, 2]), .99)))
    for s in BIG:
        miss = [d.date.isoformat() for d in Q if d.date.isoformat() not in table(s)]
        x = np.array([table(s)[d.date.isoformat()][0] for d in Q if d.date.isoformat() in table(s)])
        print(s, "missing", len(miss), miss[:3], "| largest day-to-day jump of the open %.0f%%" % (100 * np.abs(np.diff(np.log(x))).max()))


if __name__ == "__main__":
    if sys.argv[1] == "download":
        for s in ("QQQ",) + BIG:
            download(s, int(sys.argv[2]))
    else:
        check()
