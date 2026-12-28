#!/usr/bin/env python3
"""Open, close and shares of each session for the 13 big Nasdaq stocks (Alpaca daily bars, SIP, split-adjusted), outside git in lab.DATA/D1-<SYM>.json;
and HYG's closes with payouts added back (D1ADJ-HYG.json).
gaps(day) gives today's opens against the last closes. Only today's OPEN is ever read for `day`, known once minute 0 has closed.
Usage: daily13.py download [SYMBOL ...] | check"""
import bisect
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
from morning30 import BIG  # noqa: E402

_C = {}


def table(sym):
    if sym not in _C:
        _C[sym] = json.load(open(os.path.join(lab.DATA, "D1-%s.json" % sym)))
    return _C[sym]


def gaps(day):
    """{sym: today's open over the close of the session before} or None when a bar is missing."""
    if day.k < 0 or not day.prev:
        return None
    t, out = day.date.isoformat(), {}
    for s in BIG:
        T = table(s)
        y = max((d for d in ((day.date - dt.timedelta(i)).isoformat() for i in range(1, 8)) if d in T), default=None)
        if t not in T or y is None:
            return None
        out[s] = T[t][0] / T[y][1] - 1
    return out


def back(day, sym, n):
    """The last n finished sessions of `sym` before `day`: [open, close, shares], oldest first, or None."""
    k = (sym, "days")
    if k not in _C:
        _C[k] = sorted(table(sym))
    i = bisect.bisect_left(_C[k], day.date.isoformat())
    return None if i < n else [table(sym)[d] for d in _C[k][i - n:i]]


def paid_closes(day, n):
    """The last n closes of HYG before `day`, with its monthly payouts added back (later payouts scale all of them alike, so only ratios may be used)."""
    if "HYG" not in _C:
        T = json.load(open(os.path.join(lab.DATA, "D1ADJ-HYG.json")))
        _C["HYG"] = sorted(T), T
    D, T = _C["HYG"]
    i = bisect.bisect_left(D, day.date.isoformat())
    return None if i < n or (day.date - dt.date.fromisoformat(D[i - 1])).days > 6 else [T[d] for d in D[i - n:i]]


def last_paid():
    """The last session in HYG's file."""
    p = os.path.join(lab.DATA, "D1ADJ-HYG.json")
    return max(json.load(open(p))) if os.path.exists(p) else None


def download(only=None):
    hd = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID") or "placeholder", "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY") or "placeholder"}
    end = dt.datetime.combine(dt.datetime.now(lab.NY).date(), dt.time(0), lab.NY).astimezone(dt.timezone.utc) - dt.timedelta(minutes=1)      # never today's unfinished bar
    for s in only or BIG + ("HYG",):
        q = {"timeframe": "1Day", "start": "2016-01-01T00:00:00Z", "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"), "adjustment": "all" if s == "HYG" else "split", "feed": "sip", "limit": 10000}
        with urllib.request.urlopen(urllib.request.Request("https://data.alpaca.markets/v2/stocks/%s/bars?%s" % (s, urllib.parse.urlencode(q)), headers=hd), timeout=60) as r:
            d = json.load(r)
        out = {b["t"][:10]: b["c"] if s == "HYG" else [b["o"], b["c"], b["v"]] for b in d["bars"]}
        json.dump(out, open(os.path.join(lab.DATA, "D1%s-%s.json" % ("ADJ" if s == "HYG" else "", s)), "w"))
        print(s, len(out), min(out), max(out), "more pages!" if d.get("next_page_token") else "", flush=True)


def check():
    """The daily open against the first half-hour bar's open (morning30.py), and missing sessions."""
    from morning30 import table as half
    for s in BIG:
        A, B = table(s), half(s)
        x = sorted(abs(A[d][0] / B[d][0] - 1) for d in A if d in B)
        print(s, "common days", len(x), "| open differs: 99%% of days under %.3f%%, worst %.2f%%" % (100 * x[int(.99 * len(x))], 100 * x[-1]), "| not in half-hour file", sum(d not in B for d in A if d >= "2016-04-01"))


if __name__ == "__main__":
    download(sys.argv[2:]) if sys.argv[1] == "download" else check()
