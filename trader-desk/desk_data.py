#!/usr/bin/env python3
"""Bars for trader-desk: Yahoo (free, live, about 60 days of 5-minute bars),
Alpaca's market data API (history back to about 2016, needs your Alpaca keys in
environment variables) and a local cache so a backtest never fetches a day twice.

Keys are read from APCA_API_KEY_ID / APCA_API_SECRET_KEY (or ALPACA_API_KEY /
ALPACA_SECRET_KEY, the names Alpaca's MCP server uses). They are never written to
a file, printed or put in a URL.
"""

import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402

UA = "Mozilla/5.0 (trader-desk; personal research)"
ALPACA_DATA = "https://data.alpaca.markets/v2/stocks/bars"
TIMEFRAMES = {60: "1Min", 300: "5Min", 900: "15Min"}
YAHOO_INTERVALS = {60: "1m", 300: "5m", 900: "15m"}
PAUSE = 0.4


def _get(url, headers):
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        code = e.code
        e.close()
        raise core.DeskError("%s answered HTTP %d" % (url.split("?")[0], code))
    except (urllib.error.URLError, OSError) as e:
        raise core.DeskError("could not reach %s: %s" % (url.split("?")[0], getattr(e, "reason", e)))


# ---------------------------------------------------------------- Yahoo

def parse_yahoo(doc):
    """Yahoo chart JSON v8 -> bars (null closes dropped)."""
    try:
        r = doc["chart"]["result"][0]
    except (KeyError, IndexError, TypeError):
        raise core.DeskError("Yahoo returned no chart")
    q = ((r.get("indicators") or {}).get("quote") or [{}])[0] or {}
    out = []
    for i, t in enumerate(r.get("timestamp") or []):
        def at(k):
            arr = q.get(k) or []
            return arr[i] if i < len(arr) else None
        c = at("close")
        if t is None or c is None:
            continue
        o, h, lo = at("open"), at("high"), at("low")
        out.append({"t": int(t), "o": float(c if o is None else o), "h": float(c if h is None else h),
                    "l": float(c if lo is None else lo), "c": float(c), "v": int(at("volume") or 0)})
    return out


def yahoo_bars(symbol, days=5, seconds=300):
    interval = YAHOO_INTERVALS.get(seconds)
    if not interval:
        raise core.DeskError("Yahoo intervals here: 60, 300 or 900 seconds")
    path = "/v8/finance/chart/%s?range=%dd&interval=%s&includePrePost=false" % (
        urllib.parse.quote(symbol.replace(".", "-")), days, interval)
    last = None
    for host in ("query2", "query1"):
        try:
            return parse_yahoo(_get("https://%s.finance.yahoo.com%s" % (host, path),
                                    {"User-Agent": UA, "Accept": "application/json"}))
        except core.DeskError as e:
            last = e
    raise last


# ---------------------------------------------------------------- Alpaca

def alpaca_keys():
    """The keys from the environment. In a cloud session whose network proxy adds the
    keys itself (saved as network secrets for data.alpaca.markets), set
    ALPACA_KEYS_VIA_PROXY=1: placeholders are sent and the proxy replaces them."""
    if os.environ.get("ALPACA_KEYS_VIA_PROXY") == "1":
        return "via-proxy", "via-proxy"
    kid = os.environ.get("APCA_API_KEY_ID") or os.environ.get("ALPACA_API_KEY")
    sec = os.environ.get("APCA_API_SECRET_KEY") or os.environ.get("ALPACA_SECRET_KEY")
    if not kid or not sec:
        raise core.DeskError("Alpaca history needs APCA_API_KEY_ID and APCA_API_SECRET_KEY in the "
                             "environment (paper keys are fine). Never paste keys in the chat.")
    return kid, sec


def _rfc(dt_utc):
    return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")


def alpaca_bars(symbols, start, end, seconds=300, feed="sip"):
    """{symbol: bars} for New York dates start..end inclusive. The free plan serves
    the full market (SIP) for anything older than 15 minutes."""
    tf = TIMEFRAMES.get(seconds)
    if not tf:
        raise core.DeskError("Alpaca timeframes here: 60, 300 or 900 seconds")
    kid, sec = alpaca_keys()
    headers = {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec, "Accept": "application/json"}
    s = core.eastern_to_utc(datetime.datetime.combine(start, core.OPEN))
    e = core.eastern_to_utc(datetime.datetime.combine(end, core.CLOSE))
    out = {sym: [] for sym in symbols}
    token = None
    while True:
        params = {"symbols": ",".join(symbols), "timeframe": tf, "start": _rfc(s), "end": _rfc(e),
                  "limit": 10000, "adjustment": "raw", "feed": feed}
        if token:
            params["page_token"] = token
        doc = _get(ALPACA_DATA + "?" + urllib.parse.urlencode(params), headers)
        for sym, rows in (doc.get("bars") or {}).items():
            for r in rows:
                t = datetime.datetime.strptime(r["t"][:19], "%Y-%m-%dT%H:%M:%S")
                out.setdefault(sym, []).append({"t": core.ts_of(t), "o": float(r["o"]), "h": float(r["h"]),
                                                "l": float(r["l"]), "c": float(r["c"]), "v": int(r["v"])})
        token = doc.get("next_page_token")
        if not token:
            break
        time.sleep(PAUSE)
    return out


def alpaca_daily(symbol, start, end, feed="sip"):
    """{iso date: {o, h, l, c, div}} official daily bars, with the cash dividend that went
    ex on each date (worked out from Alpaca's raw and dividend-adjusted closes)."""
    kid, sec = alpaca_keys()
    headers = {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec, "Accept": "application/json"}
    rows = {}
    for adj in ("raw", "dividend"):
        token = None
        while True:
            # Exact times, not bare dates: a bare end date on the same day reads as "now" and the
            # free plan refuses SIP data from the last 15 minutes (HTTP 403).
            s = core.eastern_to_utc(datetime.datetime.combine(start, datetime.time(0, 0)))
            e = core.eastern_to_utc(datetime.datetime.combine(end, core.CLOSE))
            params = {"symbols": symbol, "timeframe": "1Day", "start": _rfc(s),
                      "end": _rfc(e), "limit": 10000, "adjustment": adj, "feed": feed}
            if token:
                params["page_token"] = token
            doc = _get(ALPACA_DATA + "?" + urllib.parse.urlencode(params), headers)
            for r in (doc.get("bars") or {}).get(symbol, []):
                d = rows.setdefault(r["t"][:10], {})
                if adj == "raw":
                    d.update(o=float(r["o"]), h=float(r["h"]), l=float(r["l"]), c=float(r["c"]))
                else:
                    d["adj_c"] = float(r["c"])
            token = doc.get("next_page_token")
            if not token:
                break
            time.sleep(PAUSE)
    return with_dividends(rows)


def with_dividends(rows):
    """Add "div" to each day from the raw/adjusted close ratios (0.0 when nothing went ex)."""
    keys = sorted(k for k in rows if "c" in rows[k])
    out = {}
    for i, k in enumerate(keys):
        r = dict(rows[k])
        r["div"] = 0.0
        if i:
            p = rows[keys[i - 1]]
            if p.get("adj_c") and r.get("adj_c"):
                f = (p["adj_c"] / p["c"]) / (r["adj_c"] / r["c"])
                if f < 0.9999:
                    r["div"] = round(p["c"] * (1 - f), 4)
        r.pop("adj_c", None)
        out[k] = r
    return out


# ---------------------------------------------------------------- cache

class Cache(object):
    """trader/desk/cache/<seconds>/<SYMBOL>/<YYYY-MM-DD>.json, one regular session per file.
    _have.json lists every date already asked for, so empty days (holidays) are not refetched."""

    def __init__(self, root=os.path.join("trader", "desk", "cache"), seconds=300):
        self.root, self.seconds = root, seconds

    def _dir(self, sym):
        return os.path.join(self.root, str(self.seconds), sym.upper())

    def have(self, sym):
        return set(core.read_json(os.path.join(self._dir(sym), "_have.json"), []))

    def day(self, sym, day):
        return core.read_json(os.path.join(self._dir(sym), day.isoformat() + ".json"), None)

    def put(self, sym, bars, asked_days):
        d = self._dir(sym)
        by_day = {}
        for b in bars:
            by_day.setdefault(core.ny_of_ts(b["t"]).date(), []).append(b)
        for day, rows in by_day.items():
            core.write_json(os.path.join(d, day.isoformat() + ".json"), core.regular(rows, day))
        have = self.have(sym) | {x.isoformat() for x in asked_days}
        core.write_json(os.path.join(d, "_have.json"), sorted(have))

    def bars(self, sym, days):
        out = []
        for day in days:
            out.extend(self.day(sym, day) or [])
        return out


def date_range(start, end):
    d = start
    while d <= end:
        if d.weekday() < 5:
            yield d
        d += datetime.timedelta(days=1)


def ensure_history(cache, symbols, start, end, fetch=alpaca_bars, chunk_days=30):
    """Fill the cache for start..end from Alpaca, a month at a time. Returns days fetched."""
    fetched = 0
    want = list(date_range(start, end))
    for sym in symbols:
        missing = [d for d in want if d.isoformat() not in cache.have(sym)]
        while missing:
            block = missing[:chunk_days]
            missing = missing[chunk_days:]
            got = fetch([sym], block[0], block[-1], cache.seconds)
            cache.put(sym, got.get(sym, []), [d for d in want if block[0] <= d <= block[-1]])
            fetched += len(block)
            time.sleep(PAUSE)
    return fetched
