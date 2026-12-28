#!/usr/bin/env python3
"""WHO BUYS IN THE FIRST 15 MINUTES: small traders' orders in QQQ, TQQQ and SQQQ, read from the public trade records (SIP, through Alpaca).
US brokers send small traders' orders to dealers outside the exchanges, who fill them a fraction of a cent better than the quote. Such a trade carries the
off-exchange mark (D) and a price with a fraction of a cent: just under a whole cent = a small trader bought, just over = sold, near the half = unknown and
left out (Boehmer, Jones, Zhang and Zhang, "Tracking retail investor activity", 2021; from memory). Later work says it finds about a third of such trades and gets the side
wrong for about one in four: a noisy count, not a census.
LIVE USE: our data plan shows these records 15 minutes late (403 before that, checked 28 Dec 2026), so 09:30-09:44 is known from 10:00 on; a card decides at 10:01.
KEPT per symbol, day and minute: shares and dollars bought and sold by small traders, all off-exchange shares, all shares. No later price is stored here.
Slow on purpose: the live trader shares the same data allowance.
Usage: small_traders.py download SYMBOL[@HHMM+MINUTES] [--from DATE] [--to 2020-07-01] | check SYMBOL"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

GAP, KEEP_FREE = .8, 110                      # seconds between requests; of the 200 a minute this many stay free for the trader
HD = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}
_C = {}


def path(sym):
    """`sym` may carry a window: "TQQQ@1230+30" = 30 minutes from 12:30. Without one: 15 minutes from 09:30."""
    return os.path.join(lab.DATA, "SMALL-%s.jsonl" % sym)


def window(sym):
    name, _, w = sym.partition("@")
    a, _, n = (w or "0930+15").partition("+")
    return name, dt.time(int(a[:2]), int(a[2:])), int(n)


def table(sym):
    if sym not in _C:
        _C[sym] = {r["date"]: r["m"] for r in map(json.loads, open(path(sym)))} if os.path.exists(path(sym)) else {}
    return _C[sym]


def page(sym, a, b, tok):
    q = {"start": a, "end": b, "feed": "sip", "limit": 10000}
    if tok:
        q["page_token"] = tok
    for i in range(6):
        time.sleep(GAP * 2 ** i if i else GAP)
        try:
            with urllib.request.urlopen(urllib.request.Request("https://data.alpaca.markets/v2/stocks/%s/trades?%s" % (sym, urllib.parse.urlencode(q)), headers=HD), timeout=60) as r:
                if int(r.headers.get("X-RateLimit-Remaining") or 200) < KEEP_FREE:
                    time.sleep(10)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SystemExit("%s: %s" % (sym, e))
            time.sleep(15)
        except OSError:
            pass
    raise SystemExit("gave up on %s %s" % (sym, a))


def day(sym, d):
    """One row a minute (15 from 09:30 when `sym` names no window): small buys, small sells, their dollars, off-exchange shares, all shares."""
    sym, start, n = window(sym)
    t0 = dt.datetime.combine(d, start, lab.NY).astimezone(dt.timezone.utc)
    f = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    M, tok = [[0, 0, 0., 0., 0, 0] for _ in range(n)], None
    while True:
        x = page(sym, f(t0), f(t0 + dt.timedelta(minutes=n, seconds=-1)), tok)
        for t in x.get("trades") or []:
            m = M[min(n - 1, max(0, (int(t["t"][11:13]) * 60 + int(t["t"][14:16])) - (t0.hour * 60 + t0.minute)))]
            m[5] += t["s"]
            if t["x"] != "D":
                continue
            m[4] += t["s"]
            z = round(t["p"] * 10000) % 100
            i = 0 if z > 60 else 1 if 0 < z < 40 else None
            if i is not None:
                m[i] += t["s"]
                m[2 + i] += t["s"] * t["p"]
        tok = x.get("next_page_token")
        if not tok:
            return M


def download(sym, to, since=dt.date(2016, 4, 1)):
    have = set(table(sym))
    D = [d.date for y in range(since.year, to.year + 1) for d in lab.load_year(y) if max(lab.FIRST_DAY, since) <= d.date < to]
    with open(path(sym), "a") as f:
        for n, d in enumerate(D):
            if d.isoformat() not in have:
                f.write(json.dumps({"date": d.isoformat(), "m": day(sym, d)}) + "\n")
                f.flush()
            if n % 100 == 0:
                print(sym, n, "of", len(D), d, flush=True)
    print(sym, "DONE", len(D), flush=True)


def check(sym):
    T = table(sym)
    for y in sorted({d[:4] for d in T}):
        R = [T[d] for d in T if d[:4] == y]
        s = [[sum(m[i] for m in r) for i in range(6)] for r in R]
        print(sym, y, len(R), "days | small traders are %.1f%% of all shares, off-exchange %.0f%% | buys %.0f%% of theirs | days with none: %d" % (
            100 * sum(x[0] + x[1] for x in s) / max(1, sum(x[5] for x in s)), 100 * sum(x[4] for x in s) / max(1, sum(x[5] for x in s)),
            100 * sum(x[0] for x in s) / max(1, sum(x[0] + x[1] for x in s)), sum(x[0] + x[1] == 0 for x in s)))


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "download":
        __import__("bulk").guard()
        when = lambda k, x: dt.date.fromisoformat(a[a.index(k) + 1]) if k in a else x
        download(a[2], when("--to", lab.HALF), when("--from", lab.FIRST_DAY))
    else:
        check(a[2])
