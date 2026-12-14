"""Pre-market scanner: US stocks gapping up on heavy pre-market volume, with news and their daily EMA 6 / 20 / 50 / 200.

Jose, 13 Dec 2026: "a list of companies early in the morning before the bell rings that have outstanding volume
due to news or anything that will make that ticker explode up and will cross that 220 or 6 EMA"; 14 Dec: the EMAs are 200, 6, 20 and 50.
Information only. It places no orders; stocks are outside the test's trading scope (QQQ / TQQQ).

Data: Alpaca (keys injected by the proxy; placeholders here).
  Universe: active, tradable US equities on NASDAQ / NYSE / ARCA / AMEX / BATS, plain symbols; funds left out
  (names with ETF, ETN, Fund, Trust, leveraged / inverse issuers and similar words).
  Liquidity: last close >= $5 and 20-day average volume >= 500,000 shares (daily SIP bars).
  Pre-market: 15-minute SIP bars from 04:00 New York up to 16 minutes before now (the free plan has no SIP data
  from the last 15 minutes), so volume and price are about 15 minutes old.
  Kept: pre-market price >= 3% above the previous close AND pre-market volume >= 100,000 shares.
  Ranked by pre-market volume as a share of the 20-day average daily volume (relative volume).
  For the top 25: news since the previous close (16:00) (Alpaca news), daily EMA 6, 20, 50 and 200 of closes (about 2 years
  of daily bars), and where the pre-market price sits against each EMA.

Usage:
  python3 -I trader-desk/premarket_scan.py                 # now
  python3 -I trader-desk/premarket_scan.py --asof 2026-12-11T09:00   # replay a past morning (New York time)
Writes trader/desk/briefings/premarket_<date>_<HHMM>.md and prints the same table.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
TRADE = "https://paper-api.alpaca.markets/v2"
DATA = "https://data.alpaca.markets"
HDR = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
       "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "trader", "desk", "briefings")
EXCH = {"NASDAQ", "NYSE", "ARCA", "AMEX", "BATS"}
MIN_PRICE, MIN_ADV, MIN_GAP, MIN_PMVOL, TOP = 5.0, 500000, 0.03, 100000, 25


def get(url, tries=4):
    for k in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=60))
        except Exception:  # noqa: BLE001
            if k == tries - 1:
                raise
            time.sleep(2 * (k + 1))


def iso(t):
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def bars(symbols, tf, start, end, extra=None):
    """Multi-symbol stock bars, all pages. Returns {symbol: [bar, ...]}."""
    out = {}
    for i in range(0, len(symbols), 200):
        tok = None
        while True:
            q = {"symbols": ",".join(symbols[i:i + 200]), "timeframe": tf, "start": iso(start), "end": iso(end),
                 "limit": 10000, "feed": "sip", "adjustment": "split"}
            q.update(extra or {})
            if tok:
                q["page_token"] = tok
            js = get(DATA + "/v2/stocks/bars?" + urllib.parse.urlencode(q))
            for s, bs in (js.get("bars") or {}).items():
                out.setdefault(s, []).extend(bs)
            tok = js.get("next_page_token")
            if not tok:
                break
    return out


def universe():
    js = get(TRADE + "/assets?" + urllib.parse.urlencode({"status": "active", "asset_class": "us_equity"}))
    fund = ("ETF", "ETN", "FUND", "PROSHARES", "DIREXION", "LEVERAGED", "2X", "3X", "-1X", "-2X",
            "BULL", "BEAR", "INVERSE", "ISHARES", "SPDR", "INVESCO", "GRANITESHARES", "T-REX", "DEFIANCE",
            "TRADR", "LEVERAGE SHARES", "YIELDMAX", "ROUNDHILL", "VOLATILITY", "INDEX")
    return sorted(a["symbol"] for a in js if a.get("tradable") and a.get("exchange") in EXCH
                  and a["symbol"].isalpha() and a["symbol"].isupper()
                  and not any(w in (a.get("name") or "").upper() for w in fund))


def ema(vals, n):
    if len(vals) < n:
        return None
    e = sum(vals[:n]) / n
    k = 2.0 / (n + 1)
    for v in vals[n:]:
        e += k * (v - e)
    return e


def where(prev, px, e):
    if e is None:
        return "n/a"
    if prev < e <= px:
        return "CROSSING UP (%.2f)" % e
    if px >= e:
        return "above (%.2f)" % e
    return "below %.1f%% (%.2f)" % ((e / px - 1) * 100, e)


def news(symbols, start, end):
    out = {}
    for i in range(0, len(symbols), 25):
        q = {"symbols": ",".join(symbols[i:i + 25]), "start": iso(start), "end": iso(end), "limit": 50,
             "sort": "desc"}
        js = get(DATA + "/v1beta1/news?" + urllib.parse.urlencode(q))
        for n in js.get("news") or []:
            for s in n.get("symbols") or []:
                if s in symbols and s not in out:
                    out[s] = (n.get("headline") or "").replace("|", "/")[:110]
    return out


def main():
    asof = None
    if "--asof" in sys.argv:
        asof = dt.datetime.fromisoformat(sys.argv[sys.argv.index("--asof") + 1]).replace(tzinfo=NY)
    now = asof or dt.datetime.now(NY)
    day = now.date()
    pm_start = dt.datetime.combine(day, dt.time(4, 0), NY)
    pm_end = min(now - dt.timedelta(minutes=16), dt.datetime.combine(day, dt.time(9, 29), NY))
    t0 = time.time()
    syms = universe()
    D = bars(syms, "1Day", now - dt.timedelta(days=45), dt.datetime.combine(day, dt.time(0, 0), NY))
    liq = {}
    for s, bs in D.items():
        bs = [b for b in bs if dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY).date() < day]
        if len(bs) < 20:
            continue
        adv = sum(b["v"] for b in bs[-20:]) / 20.0
        if bs[-1]["c"] >= MIN_PRICE and adv >= MIN_ADV:
            liq[s] = (bs[-1]["c"], adv, bs[-1]["t"][:10])
    P = bars(sorted(liq), "15Min", pm_start, pm_end)
    rows = []
    for s, bs in P.items():
        if not bs:
            continue
        vol = sum(b["v"] for b in bs)
        px = bs[-1]["c"]
        prev, adv, pdate = liq[s]
        gap = px / prev - 1
        if gap >= MIN_GAP and vol >= MIN_PMVOL:
            rows.append({"s": s, "px": px, "prev": prev, "gap": gap, "vol": vol, "rvol": vol / adv, "adv": adv})
    rows.sort(key=lambda r: -r["rvol"])
    rows = rows[:TOP]
    top = [r["s"] for r in rows]
    if top:
        H = bars(top, "1Day", now - dt.timedelta(days=500), dt.datetime.combine(day, dt.time(0, 0), NY))
        last = max(dt.date.fromisoformat(liq[x][2]) for x in top)
        prev_close_t = dt.datetime.combine(last, dt.time(16, 0), NY)
        N = news(top, prev_close_t, now)
        for r in rows:
            cl = [b["c"] for b in H.get(r["s"], [])
                  if dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY).date() < day]
            r["e"] = {n: ema(cl, n) for n in (6, 20, 50, 200)}
            r["news"] = N.get(r["s"], "(no Alpaca headline since the last close)")
    lines = ["# Pre-market scan %s, as of %s New York" % (day, now.strftime("%H:%M")),
             "",
             "Pre-market data 04:00 to %s (SIP, about 15 minutes old). Universe %d stocks, %d liquid (close >= $5,"
             " 20-day avg volume >= 500k). Kept: up >= 3%% on >= 100k pre-market shares. Ranked by pre-market volume"
             " as %% of average daily volume. Information only, no orders. Run time %.0fs."
             % (pm_end.strftime("%H:%M"), len(syms), len(liq), time.time() - t0),
             "",
             "| # | Ticker | Pre-mkt price | Gap vs close | Pre-mkt vol | % of avg day | EMA 6 | EMA 20 | EMA 50"
             " | EMA 200 | Latest headline |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        lines.append("| %d | %s | %.2f | %+.1f%% | %s | %.0f%% | %s | %s | %s | %s | %s |" % (
            i, r["s"], r["px"], r["gap"] * 100, "{:,}".format(int(r["vol"])), r["rvol"] * 100,
            where(r["prev"], r["px"], r["e"][6]), where(r["prev"], r["px"], r["e"][20]),
            where(r["prev"], r["px"], r["e"][50]), where(r["prev"], r["px"], r["e"][200]), r["news"]))
    if not rows:
        lines.append("| - | none | | | | | | | | | |")
    lines += ["", "Daily EMAs of closes. CROSSING UP = closed below that EMA yesterday and is above it pre-market."]
    txt = "\n".join(lines) + "\n"
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "premarket_%s_%s.md" % (day, now.strftime("%H%M")))
    open(p, "w").write(txt)
    print(txt)
    print("written %s" % p)


if __name__ == "__main__":
    main()
