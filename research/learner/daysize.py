#!/usr/bin/env python3
"""DAY-SIZE FORECAST (27 Dec 2026 UTC; Jose: "has 4 done predictions maths learning that might help ?"). A measurement plus
one check on the live cards. Written and committed before any result; it changes no card.

TARGET: QQQ's range 09:30 to 16:00 as % of the open, in logs. KNOWN AT 09:30 ONLY: yesterday's range, the average range of
the last 5 and 20 sessions (Corsi 2009, the HAR model), pre-market volume 04:00-09:29 against its own 20-day average, and
the size of the overnight gap. Plain least squares, refitted each 1 January on all earlier years (first forecast 2018).
QUESTIONS, fixed: Q1 does it beat the simple guess "the average of the last 14 days" (scaled by the same past years)?
Out-of-sample R2 above 0 and lower error in every one of 2018-20, 2021-24, 2025-26. Q2 does an 80% band (from past
errors) hold about 80% of days? Q3 for each live W4 card: do trades earn more on days forecast to be larger? The cards
need a 1% move to bank, so the prediction is YES; rank correlation of forecast range with R, one-sided p by 5,000
shuffles, and the same sign in both halves (2018-22, 2023-26). Holds only at p < 0.05 (2 cards tested, 1 variable). A
HOLDS is a lead for a new card version, never a change. Usage: LEARNER_DATA=folder daysize.py            the test; also saves the weights fitted on all days
       daysize.py today [YYYY-MM-DD]             the forecast after 09:30 (fetches its own bars; information only)"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import lab  # noqa: E402


def premarket():
    out = {}
    for y in range(2016, 2028):
        p = os.path.join(lab.DATA, "QQQ-1min-%d.json" % y)
        if not os.path.exists(p):
            continue
        a = np.array([[r[0], r[5]] for r in json.load(open(p))], float)
        for u in np.unique(a[:, 0] // 86400):
            m = a[:, 0] // 86400 == u
            z = dt.datetime.fromtimestamp(u * 86400 + 57600, lab.NY)
            k = (a[m, 0] + z.utcoffset().total_seconds()) % 86400 // 60
            out[z.date()] = a[m, 1][(k >= 240) & (k < 570)].sum()
    return out


SAVE = os.path.join(lab.OUT, "daysize.json")


def today(day):
    """Same inputs, from Alpaca's SIP minute bars of the last 45 days. Stops rather than guess when bars are missing."""
    t0 = dt.datetime.combine(day, dt.time(9, 30), lab.NY)
    end = min(dt.datetime.now(lab.NY), t0 + dt.timedelta(minutes=2))
    if end < t0 + dt.timedelta(minutes=1):
        raise SystemExit("too early: the forecast needs the 09:30 open")
    q = {"timeframe": "1Min", "start": (t0 - dt.timedelta(days=45)).isoformat(), "end": end.isoformat(), "adjustment": "split",
         "feed": "sip", "limit": 10000}
    D, tok = {}, None
    while True:
        u = "https://data.alpaca.markets/v2/stocks/QQQ/bars?" + urllib.parse.urlencode(dict(q, **({"page_token": tok} if tok else {})))
        for n in range(5):
            try:
                z = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={
                    "APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}), timeout=30))
                break
            except OSError as e:
                if n == 4:
                    raise SystemExit("no forecast: bars not available (%s)" % e)
                time.sleep(3)
        for b in z.get("bars") or []:
            t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(lab.NY)
            k = t.hour * 60 + t.minute
            x = D.setdefault(t.date(), [0.0, []])
            if 240 <= k < 570:
                x[0] += b["v"]
            elif 570 <= k < 960:
                x[1].append((k, b["o"], b["h"], b["l"], b["c"]))
        tok = z.get("next_page_token")
        if not tok:
            break
    if day not in D or not D[day][1] or D[day][1][0][0] != 570:
        raise SystemExit("no forecast: today's 09:30 bar is not there")
    P = [D[d] for d in sorted(D) if d < day and len(D[d][1]) >= 300 and not lab.early_close(d)][-20:]
    last = max(d for d in D if d < day and D[d][1])
    if len(P) < 20:
        raise SystemExit("no forecast: only %d full earlier days" % len(P))
    r = np.array([(max(b[2] for b in p[1]) - min(b[3] for b in p[1])) / p[1][0][1] for p in P])
    o, vol = D[day][1][0][1], D[day][0] / np.mean([p[0] for p in P])
    x = [1, np.log(r[-1]), np.log(r[-5:].mean()), np.log(r.mean()), np.log(max(vol, 1e-3)), 100 * abs(o / P[-1][1][-1][4] - 1)]
    w = json.load(open(SAVE))
    f = float(np.dot(w["w"], x))
    a, m, b = (100 * float(np.exp(f + e)) for e in (w["lo"], 0.0, w["hi"]))
    mid = 100 * float(np.median(r))
    word = "BIG" if m > 1.25 * mid else "SMALL" if m < 0.8 * mid else "NORMAL"
    print("DAY SIZE %s: %s day expected. Low to high about %.1f%% ($%.2f), likely %.1f%% to %.1f%%. A usual day lately: "
          "%.1f%%. Pre-market volume %.1f times normal. Size only: not direction, not chop. (last earlier day %s)" % (
              day, word, m, m / 100 * o, a, b, mid, vol, last))


def main():
    pv, days = premarket(), C.load("QQQ", lab.DATA)
    r = np.array([(d.h.max() - d.l.min()) / d.o[0] for d in days])
    v = np.array([max(1.0, pv.get(d.date, 1.0)) for d in days])
    i = np.arange(20, len(days))
    m = lambda x, n: np.array([x[j - n:j].mean() for j in i])  # noqa: E731
    gap = np.array([abs(days[j].o[0] / days[j - 1].c[-1] - 1) for j in i])
    X = np.column_stack([np.ones(len(i)), np.log(r[i - 1]), np.log(m(r, 5)), np.log(m(r, 20)), np.log(v[i] / m(v, 20)), 100 * gap])
    y, base, yr = np.log(r[i]), np.log(m(r, 14)), np.array([days[j].date.year for j in i])
    F, B, lo, hi = (np.full(len(i), np.nan) for _ in range(4))
    for Y in range(2018, yr.max() + 1):
        a, b = yr < Y, yr == Y
        w = np.linalg.lstsq(X[a], y[a], rcond=None)[0]
        e = y[a] - X[a] @ w
        F[b], B[b] = X[b] @ w, base[b] + (y[a] - base[a]).mean()
        lo[b], hi[b] = X[b] @ w + np.quantile(e, 0.1), X[b] @ w + np.quantile(e, 0.9)
    print("weights (last fit): yesterday %.2f, 5 days %.2f, 20 days %.2f, pre-market volume %.2f, gap %.2f" % tuple(w[1:]))
    for a, b in ((2018, 2020), (2021, 2024), (2025, 2026), (2018, 2026)):
        q = (yr >= a) & (yr <= b)
        s = lambda f: 1 - ((y[q] - f[q]) ** 2).sum() / ((y[q] - y[q].mean()) ** 2).sum()  # noqa: E731
        print("%d-%d %4d days | R2 forecast %.2f, 14-day average %.2f | typical miss %.0f%% against %.0f%% | in the 80%% band %.0f%%" % (
            a, b, q.sum(), s(F), s(B), 100 * np.median(abs(np.exp(y[q] - F[q]) - 1)),
            100 * np.median(abs(np.exp(y[q] - B[q]) - 1)), 100 * np.mean((y[q] >= lo[q]) & (y[q] <= hi[q]))))
    w = np.linalg.lstsq(X, y, rcond=None)[0]
    json.dump({"w": list(w), "lo": float(np.quantile(y - X @ w, 0.1)), "hi": float(np.quantile(y - X @ w, 0.9)),
               "to": str(days[-1].date)}, open(SAVE, "w"))
    if "--show" in sys.argv:                                    # the last days with these weights, to check `today`
        for n in range(-4, 0):
            print(days[i[n]].date, "forecast %.2f%%, was %.2f%%" % (100 * np.exp(X[n] @ w), 100 * r[i[n]]))
    f = {days[j].date.isoformat(): float(np.exp(F[n])) for n, j in enumerate(i) if not np.isnan(F[n])}
    rk, rng = lambda x: np.argsort(np.argsort(x)), np.random.default_rng(27)  # noqa: E731
    for c in C.LIVE:
        T = [t for t in C.trades(c, days) if t["date"] in f]
        x, R = np.array([f[t["date"]] for t in T]), np.array([t["R"] for t in T])
        h = np.array([t["date"] < "2023" for t in T])
        rho, p = C.shuffle(rk(x), R, rng)
        halves = [float(np.corrcoef(rk(x[z]), R[z])[0, 1]) for z in (h, ~h)]
        q = np.quantile(x, [1 / 3, 2 / 3])
        print("%s: %d trades | link %+.3f, p %.3f, halves %+.3f %+.3f -> %s" % (
            c, len(T), rho, p, *halves, "HOLDS" if p < 0.05 and min(halves) > 0 else "NOT SUPPORTED"))
        for n, z in (("small", x <= q[0]), ("middle", (x > q[0]) & (x <= q[1])), ("big", x > q[1])):
            print("   %-6s days (forecast %.1f%%): %d trades, %+.3f R each, won %.0f%%" % (
                n, 100 * x[z].mean(), z.sum(), R[z].mean(), 100 * np.mean(R[z] > 0)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["today"]:
        today(dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.datetime.now(lab.NY).date())
    else:
        main()
