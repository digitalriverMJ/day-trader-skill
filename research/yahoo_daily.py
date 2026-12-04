"""Daily OHLC and adjusted closes from Yahoo's public chart JSON (query1.finance.yahoo.com), full history.
Usage: python3 yahoo_daily.py SYM [SYM ...]  ->  ROOT/yahoo/SYM.json = {date: [open, high, low, close, adjclose, volume]}.
Dates are New York trading dates. Data stays out of git. No personal information is sent."""
import datetime
import json
import os
import sys
import time
import urllib.request

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
URL = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=0&period2=%d&interval=1d"
       "&events=div%%7Csplit&includeAdjustedClose=true")


def fetch(sym):
    req = urllib.request.Request(URL % (sym, int(time.time())), headers={"User-Agent": "Mozilla/5.0 research-script"})
    doc = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))
    r = doc["chart"]["result"][0]
    off = r["meta"].get("gmtoffset", -18000)
    q, adj = r["indicators"]["quote"][0], r["indicators"]["adjclose"][0]["adjclose"]
    out = {}
    for i, t in enumerate(r["timestamp"]):
        row = [q["open"][i], q["high"][i], q["low"][i], q["close"][i], adj[i], q["volume"][i]]
        if None in row[:5]:
            continue
        d = datetime.datetime.utcfromtimestamp(t + off).date().isoformat()
        out[d] = row
    return out


def main(syms):
    os.makedirs(os.path.join(ROOT, "yahoo"), exist_ok=True)
    for s in syms:
        rows = fetch(s)
        json.dump(rows, open(os.path.join(ROOT, "yahoo", s + ".json"), "w"))
        ks = sorted(rows)
        print("%s: %d days, %s to %s" % (s, len(rows), ks[0], ks[-1]))
        time.sleep(1)


if __name__ == "__main__":
    main(sys.argv[1:])
