#!/usr/bin/env python3
"""THE DAY CALL: LONG or SHORT for the rest of the day, once a day at 10:00 (Jose, 27 Dec 2026 UTC: "it could predict if its a
long or short market depending on evrything else its learnt"). Written and committed before any result. One version. It
informs; it places nothing and changes no card.

WHAT IT KNOWS AT 10:00 (bars to 09:59 only; each clue has a sign, up is +, down is -; sizes are divided by the average
range of the last 14 days so that wild and calm years count the same):
  1 first five minutes, as a multiple of its own 20-day normal (cut at 3)     2 the same, only if it is 1 or more (impulse)
  3 the overnight gap, only if the first 15 minutes went the same way         4 the move from the 09:30 open to now
  5 the move from yesterday's close to now (big days keep going)              6 now against VWAP
  7 the average open-to-now move of SPY, IWM and DIA                          8 yesterday's open-to-close move
  9 monthly expiry day: -1 (the expiry-morning fade)
THE MATHS: a straight-line blend with credibility shrinkage. Before any data each clue is believed to do nothing, and all nine
together to explain about 1% of the rest-of-day move (ridge penalty 100 a clue on standardised data). No constant term, so
it can't simply learn "always long". Target: the move from the 10:00 open to the 15:54 open. Refitted every 1 January on
earlier years only; first call 2018. Chance of LONG = normal curve of forecast over its past error.

PASS needs all five, on calls it had never seen (2018 to 2026):
  C1 right on more than half of all days, one-sided p < 0.05.
  C2 following every call with $100 risk (lab engine: 1% stop, bank at +$100, out 15:54, costs) makes money in total and
     in each of 2018-20, 2021-24 and 2025-26.
  C3 it earns more than "always long" and more than the plain "follow clue 4" (whatever is up at 10:00).
  C4 strong calls (the strongest third, cut from past years) are right more often than the weak third.
  C5 the same method on SPY is right on more than half of the days too.
Honest limits: some clues were chosen because they worked on these same QQQ years, so a pass flatters; a near miss is a FAIL.
Usage: LEARNER_DATA=folder daycall.py            the test
       LEARNER_DATA=folder daycall.py fit        save the weights fitted on every day in the folder
       daycall.py today [YYYY-MM-DD] [iex|sip]   the call, from 10:00:10 on; adds it to the shadow log (information only)
       daycall.py score                          after the close: the shadow log against what happened"""
import datetime as dt
import json
import math
import os
import sys
import tempfile
import time
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import lab  # noqa: E402

K, PEN = 29, 100.0                                      # the 09:59 bar has closed; penalty per clue
NAMES = ["first 5 min", "impulse", "gap confirmed", "open to now", "close to now", "vs VWAP", "SPY IWM DIA", "yesterday", "expiry"]
expiry = lab.load_card(os.path.join(HERE, "cards", "w4_opex_fade.py")).expiry_day


def clues(m, days):
    """-> rows (index, date, clues, target) for market m."""
    at = {x: {d.date: d for d in days[x]} for x in C.MK if x != m}
    S, out = days[m], []
    for i in range(21, len(S)):
        D, P = S[i], S[i - 1]
        o, c, pc = D.o[0], D.c[K], P.c[-1]
        R = np.mean([(d.h.max() - d.l.min()) / d.o[0] for d in S[i - 14:i]])
        av = np.mean([abs(d.c[4] / d.o[0] - 1) for d in S[i - 20:i]])
        f5 = float(np.clip((D.c[4] / o - 1) / av, -3, 3)) if av > 0 else 0.0
        gap, f15 = o / pc - 1, D.c[14] / o - 1
        v = D.v[:K + 1]
        vw = ((D.h[:K + 1] + D.l[:K + 1] + D.c[:K + 1]) / 3 * v).sum() / max(1.0, v.sum())
        fam = [at[x][D.date].c[K] / at[x][D.date].o[0] - 1 for x in at if D.date in at[x]]
        out.append((i, D.date, [f5, f5 if abs(f5) >= 1 else 0.0, gap / R if gap * f15 > 0 else 0.0, (c / o - 1) / R,
                                (c / pc - 1) / R, (c / vw - 1) / R, (np.mean(fam) if fam else 0.0) / R,
                                (P.c[-1] / P.o[0] - 1) / R, -1.0 if expiry(D.date) else 0.0],
                    (D.o[lab.K_FLAT] / D.o[K + 1] - 1) / R))
    return out


def calls(rows):
    """Walk forward -> (forecast, chance of long, strength against the past thirds: 0 weak, 1, 2 strong) and last weights."""
    X, y = np.array([r[2] for r in rows]), np.array([r[3] for r in rows])
    yr, F, Pr, G, w = np.array([r[1].year for r in rows]), np.full(len(y), np.nan), np.full(len(y), np.nan), np.zeros(len(y)), None
    y = np.clip(y, -2, 2)
    for Y in range(2018, yr.max() + 1):
        a, b = yr < Y, yr == Y
        sx, sy = np.sqrt((X[a] ** 2).mean(0)) + 1e-12, math.sqrt((y[a] ** 2).mean())
        A = X[a] / sx
        w = np.linalg.solve(A.T @ A + PEN * X.shape[1] * np.eye(X.shape[1]), A.T @ (y[a] / sy))
        past, now = A @ w, X[b] / sx @ w
        F[b], err = now, np.std(y[a] / sy - past)
        Pr[b] = [C.Phi(z / err) for z in now]
        G[b] = np.digitize(abs(now), np.quantile(abs(past), [1 / 3, 2 / 3]))
    return F, Pr, G, w


def trade(D, side):
    p = float(D.c[K])
    t = lab.fill(D, K + 1, {"side": side, "stop": p * (1 - side * 0.01), "take": None, "hold": None})
    return t["net"] if t else 0.0


def main():
    days = {m: C.load(m, lab.DATA) for m in C.MK}
    res = {}
    for m in ("QQQ", "SPY"):
        rows = clues(m, days)
        F, P, G, w = calls(rows)
        z = ~np.isnan(F)
        y, s = np.array([r[3] for r in rows])[z], np.where(F[z] >= 0, 1, -1)
        g, p, yr = G[z], P[z], np.array([r[1].year for r in rows])[z]
        D = [days[m][r[0]] for r, k in zip(rows, z) if k]
        n, right = len(y), (s * y > 0)
        hit = right.mean()
        pv = 1 - C.Phi((hit - 0.5) * 2 * math.sqrt(n))
        res[m] = hit
        print("%s: %d days called | right %.1f%% (p %.3f) | LONG on %.0f%% of days | market up from 10:00 on %.1f%% | link %+.3f" % (
            m, n, 100 * hit, pv, 100 * (s > 0).mean(), 100 * (y > 0).mean(), np.corrcoef(F[z], y)[0, 1]))
        for k, a in enumerate(("weak", "middle", "strong")):
            q = g == k
            print("   %-6s calls %4d: right %.1f%%, it said %.1f%%" % (a, q.sum(), 100 * right[q].mean(), 100 * np.maximum(p, 1 - p)[q].mean()))
        if m == "SPY":
            continue
        net = np.array([trade(d, x) for d, x in zip(D, s)])
        lng = np.array([trade(d, 1) for d in D])
        mom = np.array([trade(d, 1 if d.c[K] >= d.o[0] else -1) for d in D])
        per = {"2018-20": yr <= 2020, "2021-24": (yr > 2020) & (yr <= 2024), "2025-26": yr > 2024}
        for a, v in (("the call", net), ("always long", lng), ("follow 10:00", mom)):
            print("   $100 risk, %-12s total $%+.0f, t %.2f | %s" % (a, v.sum(), v.mean() / v.std(ddof=1) * math.sqrt(n),
                                                                  ", ".join("%s $%+.0f" % (k, v[q].sum()) for k, q in per.items())))
        q = g == 2
        print("   strong calls only: %d trades $%+.0f, t %.2f" % (q.sum(), net[q].sum(), net[q].mean() / net[q].std(ddof=1) * math.sqrt(q.sum())))
        print("   weights now: " + ", ".join("%s %+.3f" % v for v in zip(NAMES, w)))
        gate = {"C1": hit > 0.5 and pv < 0.05, "C2": net.sum() > 0 and all(net[k].sum() > 0 for k in per.values()),
                "C3": net.sum() > max(lng.sum(), mom.sum()), "C4": right[g == 2].mean() > right[g == 0].mean()}
    gate["C5"] = res["SPY"] > 0.5
    print("GATES", " ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in gate.items()), "->", "PASS" if all(gate.values()) else "FAIL")


SAVE, LOG = os.path.join(lab.OUT, "daycall.json"), os.path.join(lab.OUT, "daycall_shadow.jsonl")


def fit():
    rows = clues("QQQ", {m: C.load(m, lab.DATA) for m in C.MK})
    X, y = np.array([r[2] for r in rows]), np.clip([r[3] for r in rows], -2, 2)
    sx, sy = np.sqrt((X ** 2).mean(0)) + 1e-12, math.sqrt((y ** 2).mean())
    A = X / sx
    w = np.linalg.solve(A.T @ A + PEN * X.shape[1] * np.eye(X.shape[1]), A.T @ (y / sy))
    past = A @ w
    json.dump({"w": list(w / sx), "err": float(np.std(y / sy - past)), "cut": list(np.quantile(abs(past), [1 / 3, 2 / 3])),
               "to": str(rows[-1][1])}, open(SAVE, "w"))
    for r, f in list(zip(rows, past))[-3:]:
        print(r[1], "forecast %+.4f" % f)


def bars(start, end, feed):
    out, tok = {m: [] for m in C.MK}, None
    while True:
        q = {"symbols": ",".join(C.MK), "timeframe": "1Min", "start": start.isoformat(), "end": end.isoformat(),
             "adjustment": "split", "feed": feed, "limit": 10000}
        if tok:
            q["page_token"] = tok
        for n in range(4):
            try:
                z = json.load(urllib.request.urlopen(urllib.request.Request(
                    "https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q),
                    headers={"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}), timeout=30))
                break
            except OSError as e:
                if getattr(e, "code", 0) == 403:
                    return None
                if n == 3:
                    raise SystemExit("no call: bars not available (%s)" % e)
                time.sleep(2)
        for m, v in (z.get("bars") or {}).items():
            out[m] += [[int(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).timestamp()), b["o"], b["h"], b["l"],
                        b["c"], b["v"]] for b in v]
        tok = z.get("next_page_token")
        if not tok:
            return out


def today(day, feed=None):
    """The tested code itself makes the call: today's bars to 09:59 are padded flat to a full session (check K1 shows that
    nothing after 09:59 is used). History is SIP; today is SIP when allowed, else IEX."""
    t0 = dt.datetime.combine(day, dt.time(9, 30), lab.NY)
    if dt.datetime.now(lab.NY) < t0 + dt.timedelta(minutes=30, seconds=5):
        raise SystemExit("too early: the call needs the 09:59 bar")
    if lab.early_close(day):
        raise SystemExit("no call on early-close days")
    H = bars(t0 - dt.timedelta(days=52), t0 - dt.timedelta(hours=10), "sip")
    used, N = "", None
    for f in ([feed] if feed else ["sip", "iex"]):
        N, used = bars(t0, t0 + dt.timedelta(minutes=29, seconds=59), f), f
        if N and all(v and v[0][0] == int(t0.timestamp()) for v in N.values()) and N["QQQ"][-1][0] == int(t0.timestamp()) + 1740:
            break
    else:
        raise SystemExit("no call: a bar between 09:30 and 09:59 is missing")
    with tempfile.TemporaryDirectory() as d:
        for m in C.MK:
            by = {}
            v = N[m]
            pad = [[int(t0.timestamp()) + 60 * k] + [v[-1][4]] * 4 + [0] for k in range(K + 1, 390)]
            for r in H[m] + v + pad:
                by.setdefault(dt.datetime.fromtimestamp(r[0], lab.NY).year, []).append(r)
            for y, r in by.items():
                json.dump(r, open(os.path.join(d, "%s-1min-%d.json" % (m, y)), "w"))
        r = clues("QQQ", {m: C.load(m, d) for m in C.MK})[-1]
    if r[1] != day:
        raise SystemExit("no call: today's session could not be built")
    z = json.load(open(SAVE))
    f = float(np.dot(z["w"], r[2]))
    p, g = C.Phi(abs(f) / z["err"]), int(np.digitize(abs(f), z["cut"]))
    top = sorted(((v * w, n) for v, w, n in zip(r[2], z["w"], NAMES)), key=lambda a: -abs(a[0]))[:3]
    out = {"date": str(day), "call": "LONG" if f >= 0 else "SHORT", "chance": round(p, 3), "strength": ["weak", "middle", "strong"][g],
           "f": round(f, 4), "feed": used, "why": ["%s %s" % (n, "up" if v > 0 else "down") for v, n in top]}
    print("DAY CALL %s 10:00: %s, chance %.0f%%, %s. Mostly from: %s. (%s, forecast %+.4f)" % (
        day, out["call"], 100 * p, out["strength"], ", ".join(out["why"]), used, f))
    return out


def score():
    n = right = 0
    net = 0.0
    for l in open(LOG):
        r = json.loads(l)
        t0 = dt.datetime.combine(dt.date.fromisoformat(r["date"]), dt.time(9, 30), lab.NY)
        b = bars(t0, t0 + dt.timedelta(hours=6, minutes=30), "sip")
        D = {int((x[0] - t0.timestamp()) // 60): x for x in b["QQQ"]} if b else {}
        if 384 not in D or 30 not in D or 29 not in D:
            print(r["date"], "not scored yet")
            continue
        s, x = (1 if r["call"] == "LONG" else -1), D[384][1] / D[30][1] - 1
        n, right, net = n + 1, right + (s * x > 0), net + s * x
        print("%s %s %.0f%%: QQQ %+.2f%% from 10:00 to 15:54, %s" % (r["date"], r["call"], 100 * r["chance"], 100 * x, "RIGHT" if s * x > 0 else "wrong"))
    print("DAY CALL shadow score: %d of %d right, %+.2f%% added up (no stop, no costs)" % (right, n, 100 * net))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["today"]:
        z = today(dt.date.fromisoformat(a[1]) if len(a) > 1 else dt.datetime.now(lab.NY).date(), a[2] if len(a) > 2 else None)
        if len(a) == 1 and not (os.path.exists(LOG) and any(json.loads(l)["date"] == z["date"] for l in open(LOG))):
            with open(LOG, "a") as f:
                f.write(json.dumps(z) + "\n")
    elif a == ["fit"]:
        fit()
    elif a == ["score"]:
        score()
    else:
        main()
