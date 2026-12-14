"""EMA burst alerts on US stocks (card research/cards/stock-ema-burst-v1.json). ALERTS ONLY, no orders.

Jose, 14 Dec 2026: EMA 6, 20, 50 and 200; stocks whose lines cross while the stock moves on heavy volume,
"the minute they start exploding".

Stage A (movers): up >= 3% on the day and day volume >= 2x its normal pace; the 40 strongest go to stage B.
Stage B (signal, latest COMPLETED 5-minute bar): EMA 6 crossed above EMA 20 within the last 3 bars, close above
EMA 50 and EMA 200, bar volume >= 3x the previous 20 bars' average, bar closes up. One alert per stock per day.

Usage:
  python3 -I trader-desk/ema_burst.py live [--until 15:30]   # Alpaca IEX feed, real time, prints ALERT lines
  python3 -I trader-desk/ema_burst.py replay 2026-12-11      # SIP bars, a past day, with what happened after
  python3 -I trader-desk/ema_burst.py eod [YYYY-MM-DD]       # outcomes of the day's live alerts (after 16:20)
Alerts are logged to trader/desk/ema_burst.jsonl (outside git).
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import premarket_scan as pm  # noqa: E402

NY = pm.NY
LOG = os.path.join(os.path.dirname(HERE), "trader", "desk", "ema_burst.jsonl")
UP, PACE, TOPN, VOLX, CROSS_N = 0.03, 2.0, 40, 3.0, 3


def ts(b):
    return dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)


def rth(bs):
    return [b for b in bs if dt.time(9, 30) <= ts(b).time() < dt.time(16, 0)]


def liquid(day):
    syms = pm.universe()
    D = pm.bars(syms, "1Day", dt.datetime.combine(day, dt.time(0, 0), NY) - dt.timedelta(days=45),
                dt.datetime.combine(day, dt.time(0, 0), NY))
    liq = {}
    for s, bs in D.items():
        bs = [b for b in bs if ts(b).date() < day]
        if len(bs) < 20:
            continue
        adv = sum(b["v"] for b in bs[-20:]) / 20.0
        if bs[-1]["c"] >= pm.MIN_PRICE and adv >= pm.MIN_ADV:
            liq[s] = {"pc": bs[-1]["c"], "pv": bs[-1]["v"], "adv": adv}
    return liq


def ema_series(vals, n):
    out, e, k = [], None, 2.0 / (n + 1)
    for i, v in enumerate(vals):
        if i < n - 1:
            out.append(None)
            continue
        e = sum(vals[:n]) / n if i == n - 1 else e + k * (v - e)
        out.append(e)
    return out


def signal(bs):
    """bs: completed RTH 5-minute bars, oldest first. Returns a dict for an EXPLODING signal on the last bar."""
    if len(bs) < 205:
        return None
    c = [b["c"] for b in bs]
    E = {n: ema_series(c, n) for n in (6, 20, 50, 200)}
    i = len(bs) - 1
    crossed = any(E[6][j] > E[20][j] and E[6][j - 1] <= E[20][j - 1] for j in range(i - CROSS_N + 1, i + 1))
    v20 = sum(b["v"] for b in bs[i - 20:i]) / 20.0
    b = bs[i]
    if not (crossed and E[6][i] > E[20][i] and b["c"] > E[50][i] and b["c"] > E[200][i]
            and v20 > 0 and b["v"] >= VOLX * v20 and b["c"] > b["o"]):
        return None
    return {"bar": ts(b).strftime("%H:%M"), "close": b["c"], "volx": b["v"] / v20,
            "stacked": E[6][i] > E[20][i] > E[50][i] > E[200][i],
            "ema": {n: round(E[n][i], 4) for n in (6, 20, 50, 200)}}


def daily_ctx(syms, day, px):
    H = pm.bars(syms, "1Day", dt.datetime.combine(day, dt.time(0, 0), NY) - dt.timedelta(days=500),
                dt.datetime.combine(day, dt.time(0, 0), NY))
    out = {}
    for s in syms:
        cl = [b["c"] for b in H.get(s, []) if ts(b).date() < day]
        parts = []
        for n in (6, 20, 50, 200):
            e = pm.ema(cl, n)
            parts.append("D%d %s" % (n, "n/a" if e is None else ("above" if px[s] >= e else "below")))
        out[s] = ", ".join(parts)
    return out


def headline(s, day):
    try:
        N = pm.news([s], dt.datetime.combine(day - dt.timedelta(days=1), dt.time(16, 0), NY), dt.datetime.now(NY))
        return N.get(s, "no Alpaca headline")
    except Exception:  # noqa: BLE001
        return "news unavailable"


def fmt(s, day, sig, chg, pace, dctx, news):
    return ("ALERT %s %s %.2f (%+.1f%% on day, volume pace %.1fx) EMA6 crossed EMA20 on the %s bar, above EMA50/200,"
            " bar volume %.1fx%s | %s | %s" % (sig["at"], s, sig["close"], chg * 100, pace, sig["bar"], sig["volx"],
                                               ", STACKED 6>20>50>200" if sig["stacked"] else "", dctx, news))


# ---------------------------------------------------------------- live (IEX)

def snapshots(syms):
    out = {}
    for i in range(0, len(syms), 200):
        q = {"symbols": ",".join(syms[i:i + 200]), "feed": "iex"}
        js = pm.get(pm.DATA + "/v2/stocks/snapshots?" + urllib.parse.urlencode(q))
        out.update(js or {})
    return out


def live(until):
    day = dt.datetime.now(NY).date()
    liq = liquid(day)
    done = set()
    if os.path.exists(LOG):
        for line in open(LOG):
            r = json.loads(line)
            if r.get("date") == str(day):
                done.add(r["symbol"])
    print("ema_burst live %s: %d liquid stocks, alerts so far today %d" % (day, len(liq), len(done)), flush=True)
    end = dt.datetime.combine(day, until, NY)
    while dt.datetime.now(NY) < end:
        now = dt.datetime.now(NY)
        if now.time() < dt.time(9, 35):
            time.sleep(20)
            continue
        frac = max(1.0, (now - dt.datetime.combine(day, dt.time(9, 30), NY)).seconds / 60.0) / 390.0
        try:
            S = snapshots(sorted(liq))
        except Exception as e:  # noqa: BLE001
            print("data error %s, retrying" % e, flush=True)
            time.sleep(30)
            continue
        cand = []
        for s, sn in S.items():
            if s in done or not sn:
                continue
            lt, db, pdb = sn.get("latestTrade") or {}, sn.get("dailyBar") or {}, sn.get("prevDailyBar") or {}
            if not lt or not db or not pdb.get("v") or ts(db).date() != day:
                continue
            chg = lt["p"] / liq[s]["pc"] - 1
            pace = db["v"] / (pdb["v"] * frac)
            if chg >= UP and pace >= PACE:
                cand.append((pace, s, chg))
        cand = sorted(cand, reverse=True)[:TOPN]
        if cand:
            B = pm.bars([s for _, s, _ in cand], "5Min", now - dt.timedelta(days=7), now, {"feed": "iex"})
            hits = []
            for pace, s, chg in cand:
                bs = [b for b in rth(B.get(s, [])) if ts(b) + dt.timedelta(minutes=5) <= now]
                sig = signal(bs)
                if sig and ts(bs[-1]).date() == day:
                    sig["at"] = now.strftime("%H:%M")
                    hits.append((s, sig, chg, pace))
            if hits:
                ctx = daily_ctx([h[0] for h in hits], day, {h[0]: h[1]["close"] for h in hits})
                for s, sig, chg, pace in hits:
                    news = headline(s, day)
                    print(fmt(s, day, sig, chg, pace, ctx[s], news), flush=True)
                    done.add(s)
                    with open(LOG, "a") as f:
                        f.write(json.dumps({"date": str(day), "symbol": s, "alert_time": sig["at"], "bar": sig["bar"],
                                            "price": sig["close"], "day_change": round(chg, 4),
                                            "pace": round(pace, 2), "volx": round(sig["volx"], 2),
                                            "stacked": sig["stacked"], "ema5m": sig["ema"], "daily": ctx[s],
                                            "news": news, "feed": "iex", "label": "alert, not a trade"}) + "\n")
        nxt = (now + dt.timedelta(minutes=1)).replace(second=10, microsecond=0)
        time.sleep(max(5, (nxt - dt.datetime.now(NY)).total_seconds()))
    print("ema_burst live: stopped at %s, %d alerts today" % (until.strftime("%H:%M"), len(done)), flush=True)


# ---------------------------------------------------------------- replay and outcomes (SIP)

def after(bs, t0, px):
    """Price 15/30/60 min after the alert, at 15:55, and the best high after (percent from the alert price)."""
    out = {}
    for lbl, m in (("+15m", 15), ("+30m", 30), ("+60m", 60)):
        x = [b for b in bs if ts(b) >= t0 + dt.timedelta(minutes=m)]
        out[lbl] = (x[0]["o"] / px - 1) * 100 if x else None
    x = [b for b in bs if ts(b).time() >= dt.time(15, 55)]
    out["15:55"] = (x[0]["o"] / px - 1) * 100 if x else None
    x = [b for b in bs if ts(b) >= t0]
    out["best"] = (max(b["h"] for b in x) / px - 1) * 100 if x else None
    out["worst"] = (min(b["l"] for b in x) / px - 1) * 100 if x else None
    return out


def show_after(o):
    return "  ".join("%s %s" % (k, "n/a" if v is None else "%+.1f%%" % v) for k, v in o.items())


def replay(day):
    t0 = time.time()
    liq = liquid(day)
    start = dt.datetime.combine(day, dt.time(9, 30), NY)
    T = pm.bars(sorted(liq), "5Min", start, dt.datetime.combine(day, dt.time(16, 0), NY))
    T = {s: rth(bs) for s, bs in T.items()}
    print("Replay %s: %d liquid stocks, SIP 5-minute bars (%.0fs to load)" % (day, len(liq), time.time() - t0))
    hist, done, rows = {}, set(), []
    k = 2
    while True:
        now = start + dt.timedelta(minutes=5 * k)
        if now.time() > dt.time(15, 30):
            break
        frac = (5.0 * k) / 390.0
        cand = []
        for s, bs in T.items():
            if s in done:
                continue
            seen = [b for b in bs if ts(b) + dt.timedelta(minutes=5) <= now]
            if not seen or not liq[s]["pv"]:
                continue
            chg = seen[-1]["c"] / liq[s]["pc"] - 1
            pace = sum(b["v"] for b in seen) / (liq[s]["pv"] * frac)
            if chg >= UP and pace >= PACE:
                cand.append((pace, s, chg))
        cand = sorted(cand, reverse=True)[:TOPN]
        need = [s for _, s, _ in cand if s not in hist]
        if need:
            H = pm.bars(need, "5Min", start - dt.timedelta(days=7), start)
            for s in need:
                hist[s] = rth(H.get(s, []))
        for pace, s, chg in cand:
            bs = hist[s] + [b for b in T[s] if ts(b) + dt.timedelta(minutes=5) <= now]
            sig = signal(bs)
            if sig:
                done.add(s)
                rows.append((now, s, sig, chg, pace, after(T[s], now, sig["close"])))
        k += 1
    print("%d alerts\n" % len(rows))
    for now, s, sig, chg, pace, o in rows:
        print("%s %-5s %8.2f day %+5.1f%% pace %4.1fx bar vol %4.1fx%s\n        after: %s" % (
            now.strftime("%H:%M"), s, sig["close"], chg * 100, pace, sig["volx"], "  STACKED" if sig["stacked"] else "",
            show_after(o)))
    if rows:
        for key in ("+15m", "+30m", "+60m", "15:55"):
            v = [o[key] for *_, o in rows if o[key] is not None]
            if v:
                print("average %s: %+.2f%% (%d alerts, %d up)" % (key, sum(v) / len(v), len(v), sum(1 for x in v if x > 0)))


def eod(day):
    rows = [json.loads(x) for x in open(LOG)] if os.path.exists(LOG) else []
    rows = [r for r in rows if r["date"] == str(day)]
    if not rows:
        print("ema_burst %s: no alerts today" % day)
        return
    B = pm.bars(sorted({r["symbol"] for r in rows}), "1Min", dt.datetime.combine(day, dt.time(9, 30), NY),
                dt.datetime.combine(day, dt.time(16, 0), NY))
    for r in rows:
        t0 = dt.datetime.combine(day, dt.time(*map(int, r["alert_time"].split(":"))), NY)
        o = after(rth(B.get(r["symbol"], [])), t0, r["price"])
        print("%s %-5s alert %.2f | %s" % (r["alert_time"], r["symbol"], r["price"], show_after(o)))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "live"
    if mode == "live":
        u = sys.argv[sys.argv.index("--until") + 1] if "--until" in sys.argv else "15:30"
        live(dt.time(*map(int, u.split(":"))))
    elif mode == "replay":
        replay(dt.date.fromisoformat(sys.argv[2]))
    elif mode == "eod":
        eod(dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.datetime.now(NY).date())


if __name__ == "__main__":
    main()
