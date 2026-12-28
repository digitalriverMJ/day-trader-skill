#!/usr/bin/env python3
"""Download 1-minute SIP bars (split-adjusted) for other ETFs into the learner's data folder (outside git), in the same
row format as lab.py data: [unix_ts, o, h, l, c, v]. Keys come from the environment proxy (placeholders here).
  python3 research/learner/xdata.py SPY IWM SMH XLK TLT HYG UUP VIXY [--from 2016 --to 2026]"""
import datetime as dt, json, os, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab  # noqa: E402

def download(sym, y0, y1):
    hd = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID") or "placeholder",
          "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY") or "placeholder"}
    for y in range(y0, y1 + 1):
        out = os.path.join(lab.DATA, "%s-1min-%d.json" % (sym, y))
        end = min(dt.datetime(y + 1, 1, 1), dt.datetime.utcnow() - dt.timedelta(minutes=20))
        rows, tok = [], None
        while True:
            q = {"timeframe": "1Min", "start": "%d-01-01T00:00:00Z" % y, "end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "adjustment": "split", "feed": "sip", "limit": 10000}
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
                        raise SystemExit("%s %d: %s" % (sym, y, e))
                    time.sleep(2 ** i)
            for b in d.get("bars") or []:
                t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
                rows.append([int(t.timestamp()), b["o"], b["h"], b["l"], b["c"], b["v"]])
            tok = d.get("next_page_token")
            if not tok:
                break
        json.dump(rows, open(out, "w"))
        print("%s %d: %d bars" % (sym, y, len(rows)), flush=True)

if __name__ == "__main__":
    __import__("bulk").guard()
    a = sys.argv[1:]
    y0 = int(a[a.index("--from") + 1]) if "--from" in a else 2016
    y1 = int(a[a.index("--to") + 1]) if "--to" in a else 2026
    for s in [x for x in a if not x.startswith("--") and not x.isdigit()]:
        download(s, y0, y1)
