"""Small Alpaca market-data client for the research runs (keys added by the cloud proxy).
Retries on 429 and 5xx. Standard library only."""
import datetime
import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://data.alpaca.markets/v2/stocks/bars"
HDR = {"APCA-API-KEY-ID": "via-proxy", "APCA-API-SECRET-KEY": "via-proxy", "Accept": "application/json"}
PAUSE = 0.32


def get(params, tries=8):
    url = BASE + "?" + urllib.parse.urlencode(params)
    wait = 2.0
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=60) as r:
                doc = json.loads(r.read().decode("utf-8", "replace"))
            time.sleep(PAUSE)
            return doc
        except urllib.error.HTTPError as e:
            code = e.code
            e.close()
            if code in (429, 500, 502, 503, 504) and k < tries - 1:
                time.sleep(wait)
                wait = min(wait * 2, 60)
                continue
            raise RuntimeError("HTTP %d for %s" % (code, params.get("timeframe")))
        except (urllib.error.URLError, OSError) as e:
            if k < tries - 1:
                time.sleep(wait)
                wait = min(wait * 2, 60)
                continue
            raise


def bars(symbols, timeframe, start, end, adjustment="raw", feed="sip"):
    """{sym: [raw alpaca rows]} across all pages. start/end are RFC3339 strings."""
    out = {}
    token = None
    while True:
        p = {"symbols": ",".join(symbols), "timeframe": timeframe, "start": start, "end": end,
             "limit": 10000, "adjustment": adjustment, "feed": feed}
        if token:
            p["page_token"] = token
        doc = get(p)
        for s, rows in (doc.get("bars") or {}).items():
            out.setdefault(s, []).extend(rows)
        token = doc.get("next_page_token")
        if not token:
            return out


def ts(t):
    """Alpaca RFC3339 'Z' time -> unix seconds."""
    d = datetime.datetime.strptime(t[:19], "%Y-%m-%dT%H:%M:%S")
    return int((d - datetime.datetime(1970, 1, 1)).total_seconds())
