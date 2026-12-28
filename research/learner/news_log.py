#!/usr/bin/env python3
"""THE NEWS LOG (plan: news_watch_plan.md; Jose, 27 Dec 2026, typed in window 4: "start the news log for window 4, of course"). NO ORDERS: it imports nothing
that can send one, the trader never reads its files, and it prints counts only until it is judged, once.
  collect          08:15 to 08:40 New York on a full session: fetch and save the headlines since the last session's 16:00, write the sheet for the reader
  freeze '{votes}' MODEL     before 08:40: save the ten votes of a fresh reader, the total and the lean. Written once, never changed
  fill             after the close (watch.py calls it): what QQQ did, and MISSED for a morning without a score
  status | judge   counts | the one verdict, refused before 250 scored sessions
  old N FOLDER     sheets of the N sessions before START, for the first median only: headlines, no prices, never judged
  oldscores FILE   their totals: {"YYYY-MM-DD": {votes}, ...}, written once, before the first real morning"""
import datetime as dt
import hashlib
import json
import os
import re
import statistics
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import nyse_cal as N  # noqa: E402

NAMES = ("NVDA", "MU", "GOOGL", "SPCX", "AAPL", "AMD", "TSLA", "MSFT", "META", "SNDK")
START, NEED, BACK, STEP = dt.date(2026, 12, 28), 250, 20, 1
HERE, BOX = lab.HERE, os.path.join(lab.OUT, "news_watch")
LOG, OUTC, OLD = (os.path.join(BOX, f) for f in ("log.jsonl", "outcomes.jsonl", "first_median.json"))
PRICE = re.compile(r"\b(shares?|stocks?|pre-?market|rall(y|ies|ied)|plunge[sd]?|surge[sd]?|jump(s|ed)?|slump(s|ed)?)\b", re.I)
MOVE = re.compile(r"\b(rises?|rose|falls?|fell|up|down|gains?|drops?|dropped|climbs?|climbed)\b.*\d\s?%", re.I)
BUSINESS = re.compile(r"\b(revenue|sales|profit|earnings|eps|margins?|deliveries|guidance|forecast|dividend|orders?|buyback|repurchase|split|prices)\b", re.I)


def rows(f):
    return [json.loads(x) for x in open(f) if x.strip()] if os.path.exists(f) else []


def add(f, r):
    os.makedirs(BOX, exist_ok=True)
    with open(f, "a") as g:
        g.write(json.dumps(r) + "\n")


def session(d):
    return N.is_open(d) and not lab.early_close(d)


def window(d):
    p = d - dt.timedelta(days=1)
    while not N.is_open(p):
        p -= dt.timedelta(days=1)
    return dt.datetime.combine(p, dt.time(16), lab.NY), dt.datetime.combine(d, dt.time(8, 15), lab.NY)


def fetch(a, b):
    z = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out, tok = [], None
    while True:
        q = {"symbols": ",".join(NAMES + ("GOOG",)), "start": z(a), "end": z(b), "limit": 50, "sort": "asc"}
        if tok:
            q["page_token"] = tok
        r = urllib.request.Request("https://data.alpaca.markets/v1beta1/news?" + urllib.parse.urlencode(q),
                                   headers={"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
        with urllib.request.urlopen(r, timeout=40) as f:
            r = json.load(f)
        out += r["news"]
        tok = r.get("next_page_token")
        if not tok:
            return [{k: x.get(k) for k in ("id", "created_at", "updated_at", "source", "symbols", "headline")} for x in out]


def about_price(h):
    return not BUSINESS.search(h) and bool(PRICE.search(h) or MOVE.search(h))


def sheet(news):
    out, kept = [], 0
    for n in NAMES:
        H = [x["headline"].strip() for x in news if n in x["symbols"] or n == "GOOGL" and "GOOG" in x["symbols"]]
        H = [h for h in dict.fromkeys(H) if not about_price(h)]
        kept += len(H)
        out.append(n + "\n" + ("\n".join("- " + h for h in H) if H else "- (nothing)"))
    return "\n\n".join(out) + "\n", kept


def total(v):
    if set(v) != set(NAMES) or any(x not in (-1, 0, 1) for x in v.values()):
        raise SystemExit("refused: ten votes of -1, 0 or 1 are needed, one for each name")
    return sum(v.values())


def lean(x, m):
    """A lean is a step off the usual total AND on that side of zero itself: a morning without news is no lean, whatever is usual."""
    return 1 if x - m >= STEP and x > 0 else -1 if m - x >= STEP and x < 0 else 0


def before():
    """Totals of the mornings before today: the 20 old ones, then the log's own."""
    o = json.load(open(OLD)) if os.path.exists(OLD) else {}
    return [total(o[d]) for d in sorted(o)] + [r["total"] for r in rows(LOG) if r["state"] == "scored"]


def now():
    return dt.datetime.now(lab.NY)


def on_time():
    t = now()
    if not (session(t.date()) and t.date() >= START and dt.time(8, 15) <= t.time() < dt.time(8, 40)):
        raise SystemExit("refused: %s is not between 08:15 and 08:40 New York on a full session" % t.strftime("%a %d %b %H:%M"))
    if any(r["date"] == t.date().isoformat() for r in rows(LOG)):
        raise SystemExit("refused: today is already in the log")
    return t


def main(a):
    c = a[0] if a else "status"
    if c == "collect":
        t = on_time()
        news = fetch(*window(t.date()))
        s, kept = sheet(news)
        f = os.path.join(BOX, t.date().isoformat())
        os.makedirs(BOX, exist_ok=True)
        with open(f + "_headlines.json", "x") as g:
            json.dump({"fetched": now().isoformat(timespec="seconds"), "news": news}, g)
        with open(f + "_sheet.txt", "x") as g:
            g.write(s)
        print("%d headlines, %d on the sheet: %s_sheet.txt" % (len(news), kept, f))
    elif c == "freeze":
        t, v = on_time(), json.loads(a[1])
        x, f = total(v), os.path.join(BOX, t.date().isoformat())
        p, b = open(os.path.join(HERE, "news_log_prompt.txt"), "rb").read(), before()
        if not os.path.exists(f + "_sheet.txt") or len(b) < BACK:
            raise SystemExit("refused: collect first, and the first median needs %d mornings" % BACK)
        m = statistics.median(b[-BACK:])
        side = lean(x, m)
        add(LOG, {"date": t.date().isoformat(), "state": "scored", "at": now().isoformat(timespec="seconds"), "votes": v, "total": x, "median": m, "side": side,
                  "model": a[2], "prompt": hashlib.sha256(p).hexdigest()[:12], "sheet": hashlib.sha256(open(f + "_sheet.txt", "rb").read()).hexdigest()[:12]})
        print("frozen %s: total %+d, usual %+.1f -> %s" % (t.date(), x, m, {1: "LEAN UP", -1: "LEAN DOWN", 0: "NO LEAN"}[side]))
    elif c == "fill":
        days = [d for y in range(START.year - 1, now().year + 1) for d in lab.load_year(y)]
        have, done = {r["date"] for r in rows(LOG)}, {r["date"] for r in rows(OUTC)}
        for i, d in enumerate(days):
            k = d.date.isoformat()
            if d.date < START or k in done:
                continue
            if k not in have:
                add(LOG, {"date": k, "state": "missed"})
            g = [float(q.o[0] / p.c[-1] - 1) * 1e4 for p, q in zip(days[i - 21:i], days[i - 20:i + 1])]
            add(OUTC, {"date": k, "to_1200": float(d.o[150] / d.o[1] - 1) * 1e4, "to_1554": float(d.o[384] / d.o[1] - 1) * 1e4, "gap": g[-1],
                       "gap_size": min(3.0, abs(g[-1]) / (sum(abs(x) for x in g[:-1]) / (len(g) - 1)))})
        main(["status"])
    elif c == "status":
        R = rows(LOG)
        s = [r for r in R if r["state"] == "scored"]
        print("news log: %d of %d mornings scored (up %d, down %d, no lean %d), %d missed. No result is shown before the end" % (
            len(s), NEED, sum(r["side"] > 0 for r in s), sum(r["side"] < 0 for r in s), sum(r["side"] == 0 for r in s), len(R) - len(s)))
    elif c == "judge":
        import numpy as np
        O = {r["date"]: r for r in rows(OUTC)}
        s = [r for r in rows(LOG) if r["state"] == "scored" and r["date"] in O][:NEED]
        if len(s) < NEED:
            raise SystemExit("refused: %d of %d" % (len(s), NEED))
        if sum(r["side"] != 0 for r in s) < 50:
            raise SystemExit("CAN'T TELL: under 50 mornings with a lean. Closed")

        def news(S, key="to_1200"):
            g = np.array([O[r["date"]]["gap"] for r in S])
            X = np.c_[np.ones(len(S)), [r["side"] for r in S], np.sign(g), np.sign(g) * [O[r["date"]]["gap_size"] for r in S]]
            y = np.array([O[r["date"]][key] for r in S])
            b, *_ = np.linalg.lstsq(X, y, rcond=None)
            e = y - X @ b
            return b[1], (e @ e / (len(y) - 4) * np.linalg.inv(X.T @ X)[1, 1]) ** .5
        (n, e), h1, h2 = news(s), news(s[:NEED // 2])[0], news(s[NEED // 2:])[0]
        ok = n > 1 and n / e >= 1.65 and h1 > 0 and h2 > 0
        print("what the news adds to 12:00: %+.1f bp, error %.1f, halves %+.1f and %+.1f -> %s | shown only, to 15:54: %+.1f (error %.1f)" % (
            n, e, h1, h2, "PASS: a question for Jose and Major" if ok else "FAIL, closed", *news(s, "to_1554")))
    elif c == "old":
        d, n = START - dt.timedelta(days=1), 0
        os.makedirs(a[2], exist_ok=True)
        while n < int(a[1]):
            if session(d):
                s, kept = sheet(fetch(*window(d)))
                open(os.path.join(a[2], d.isoformat() + ".txt"), "w").write(s)
                n += 1
                print(d, kept)
            d -= dt.timedelta(days=1)
    elif c == "oldscores":
        o = json.load(open(a[1]))
        if rows(LOG) or os.path.exists(OLD) or len(o) != BACK or any(dt.date.fromisoformat(k) >= START for k in o):
            raise SystemExit("refused: %d old mornings, once, before the first real one" % BACK)
        t = [total(v) for v in o.values()]
        os.makedirs(BOX, exist_ok=True)
        json.dump(o, open(OLD, "w"), indent=1)
        print("first median %+.1f from totals %s" % (statistics.median(t), sorted(t)))


if __name__ == "__main__":
    main(sys.argv[1:])
