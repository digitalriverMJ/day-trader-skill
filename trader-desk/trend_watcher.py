"""THE WATCHER: a trend watcher for QQQ (Jose, 14 Dec 2026: "an agent who is just called
the watcher ... his only job is to start calculating trends in the day").

Alerts only. It places no orders and changes no rule. Every minute it reads:
  1. the trend reads the live gate uses (desk.trend_read: DAY, OPEN, F1, F2, F4), and
  2. the trend-turn reading (research/trend_turn_watch.py): a new up trend FORMING after the
     day low (rising lows under a ceiling) or a new down trend after the day high, and when
     it is CONFIRMED (close through the ceiling / floor).
It prints a line only when something changes, plus a TREND REPORT every 15 minutes (Jose, 14 Dec
2026 ~14:50: "every 15 minutes ... an update of ... where the trend is going"), and logs every line to
trader/desk/watcher.jsonl.

TREND REPORT (information only, untested; batch 104 scores this kind of read): a zigzag on today's
1-minute closes at two sizes. INTERMEDIATE trend: it turns only after a move of 0.25 x ADR20 against it;
DAY trend: 0.50 x ADR20 (ADR20 = mean high - low of the last 20 sessions). A small dip under a line
that is taken back (Jose's false break, 14 Dec 14:30) does not turn it. Each report names the price
that WOULD turn the trend.

Usage: python3 trend_watcher.py [--until HH:MM] [--every 60]
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "research"))

import desk  # noqa: E402
import trend_turn_watch as turn  # noqa: E402

LOG = os.path.join(ROOT, "trader", "desk", "watcher.jsonl")
KEYS = ("DAY", "OPEN", "F1", "F2", "F4")


def verdict(r):
    """One plain word for Jose: what the day says now."""
    votes = [r[k] for k in ("DAY", "F1", "F2")]
    if all(v == "UP" for v in votes):
        return "BUYERS in control: longs only"
    if all(v == "DOWN" for v in votes):
        return "SELLERS in control: shorts only"
    return "MIXED: the reads disagree, the gate lets no new trade through on a check against it"


def candles(b, n=20, prev=None):
    """Jose's candle count (14 Dec 2026): over the last n one-minute bars, count green vs red
    candles. BUYERS = 5+ more greens, SELLERS = 5+ more reds, else EVEN. Body sizes are shown too.
    On 14 Dec it said BUYERS at 11:20-11:30 although price then fell (small greens, big reds), and
    BUYERS at 12:50 after the low (right). Information only until tested."""
    w = b[-n:]
    g = [x for x in w if x["c"] > x["o"]]
    r = [x for x in w if x["c"] < x["o"]]
    gb = sum(x["c"] - x["o"] for x in g)
    rb = sum(x["o"] - x["c"] for x in r)
    d = len(g) - len(r)
    # buffer: once BUYERS it stays until the lead falls to +1 or less (mirror for SELLERS)
    if d >= 5 or (prev == "BUYERS" and d > 1):
        st = "BUYERS"
    elif d <= -5 or (prev == "SELLERS" and d < -1):
        st = "SELLERS"
    else:
        st = "EVEN"
    return st, len(g), len(r), round(gb, 2), round(rb, 2)


def votes(b, r, side):
    """Jose 14 Dec 2026: decide with everything together. Witnesses for a turn to side (+1 up, -1 down),
    counted from the day low (up) or high (down): candle count, candle size (bodies), volume,
    the DAY read, and price vs VWAP. Returns (yes votes, total, detail)."""
    k = (min(range(len(b)), key=lambda i: b[i]["l"]) if side > 0 else max(range(len(b)), key=lambda i: b[i]["h"]))
    s = b[k:]
    g = [x for x in s if x["c"] > x["o"]]
    d = [x for x in s if x["c"] < x["o"]]
    up, dn = (g, d) if side > 0 else (d, g)
    det = {
        "count": len(up) > len(dn),
        "size": sum(abs(x["c"] - x["o"]) for x in up) > sum(abs(x["c"] - x["o"]) for x in dn),
        "volume": sum(x["v"] for x in up) > sum(x["v"] for x in dn),
        "day read": r["DAY"] == ("UP" if side > 0 else "DOWN"),
        "vwap": (r["last"] > r["vwap"]) if side > 0 else (r["last"] < r["vwap"]),
    }
    return sum(det.values()), len(det), det


def adr20():
    """Mean session high - low of the last 20 completed sessions (15-minute SIP bars)."""
    import datetime as _dt
    today = desk.core.now_ny().date()
    got = desk.data.alpaca_bars(["QQQ"], today - _dt.timedelta(days=35), today - _dt.timedelta(days=1),
                                seconds=900, feed="sip").get("QQQ") or []
    rng = []
    for d in desk.core.days_in(got)[-20:]:
        day = desk.core.regular(got, d)
        if day:
            rng.append(max(x["h"] for x in day) - min(x["l"] for x in day))
    return sum(rng) / len(rng) if rng else None


def zigzag(b, R):
    """Live zigzag on 1-minute closes. Returns dict(dir, since, pivot, pivot_time, best, flip)."""
    if not b or not R:
        return None
    hi = lo = b[0]["c"]
    hi_t = lo_t = b[0]["hm"]
    d, piv, piv_t = None, None, None
    for x in b:
        c = x["c"]
        if d is None:
            if c > hi:
                hi, hi_t = c, x["hm"]
            if c < lo:
                lo, lo_t = c, x["hm"]
            if c - lo >= R:
                d, piv, piv_t, hi, hi_t = "UP", lo, lo_t, c, x["hm"]
            elif hi - c >= R:
                d, piv, piv_t, lo, lo_t = "DOWN", hi, hi_t, c, x["hm"]
        elif d == "UP":
            if c > hi:
                hi, hi_t = c, x["hm"]
            if hi - c >= R:
                d, piv, piv_t, lo, lo_t = "DOWN", hi, hi_t, c, x["hm"]
        else:
            if c < lo:
                lo, lo_t = c, x["hm"]
            if c - lo >= R:
                d, piv, piv_t, hi, hi_t = "UP", lo, lo_t, c, x["hm"]
    if d is None:
        return {"dir": "NONE", "up_at": round(lo + R, 2), "down_at": round(hi - R, 2)}
    best = hi if d == "UP" else lo
    return {"dir": d, "pivot": round(piv, 2), "pivot_time": piv_t, "best": round(best, 2),
            "flip": round(best - R if d == "UP" else best + R, 2)}


def zz_text(name, z):
    if not z:
        return "%s n/a" % name
    if z["dir"] == "NONE":
        return "%s NOT SET YET (UP above %.2f, DOWN below %.2f)" % (name, z["up_at"], z["down_at"])
    return "%s %s since the %s %.2f at %s, %s so far %.2f, turns %s only %s %.2f" % (
        name, z["dir"], "low" if z["dir"] == "UP" else "high", z["pivot"], z["pivot_time"],
        "best" if z["dir"] == "UP" else "lowest", z["best"], "DOWN" if z["dir"] == "UP" else "UP",
        "below" if z["dir"] == "UP" else "above", z["flip"])


def say(text, rec):
    print(text, flush=True)
    try:
        with open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="15:55")
    ap.add_argument("--every", type=int, default=60)
    a = ap.parse_args()
    last = {}
    said_turn = set()
    last_summary = ""
    last_candles = None
    try:
        adr = adr20()
    except Exception as e:  # the report still runs without the zigzag lines
        adr = None
        print("WATCHER data error (ADR20): %s" % e, flush=True)
    # do not repeat a turn already reported today (e.g. after a restart)
    try:
        today = turn.ny_now().strftime("%Y-%m-%d")
        for line in open(LOG):
            x = json.loads(line)
            if x.get("kind") == "turn" and x.get("date", today) == today:
                said_turn.add((x["dir"], x["extreme_time"], "forming" if x["stage"] == "FORMING" else "confirmed"))
    except (OSError, ValueError, KeyError):
        pass
    print("THE WATCHER started (alerts only, no orders)", flush=True)
    while turn.ny_now().strftime("%H:%M") < a.until:
        try:
            r = desk.trend_read("QQQ")
            now = {k: r[k] for k in KEYS}
            hm = r["time"]
            changed = [k for k in KEYS if last and last.get(k) != now[k]]
            if not last:
                say("WATCHER %s: QQQ %.2f, VWAP %.2f | %s | %s" % (
                    hm, r["last"], r["vwap"], " ".join("%s %s" % (k, now[k]) for k in KEYS), verdict(r)),
                    {"time": hm, "kind": "start", "last": r["last"], **now})
            elif changed:
                say("WATCHER %s: trend change %s (QQQ %.2f) | now %s" % (
                    hm, ", ".join("%s %s->%s" % (k, last[k], now[k]) for k in changed), r["last"], verdict(r)),
                    {"time": hm, "kind": "change", "last": r["last"], "changed": changed, **now})
            last = now
            b = turn.bars("QQQ")
            cs = candles(b, prev=last_candles)
            if cs[0] != last_candles:
                say("WATCHER %s: candle count %s (last 20 one-minute candles: %d green, %d red; bodies green %.2f vs red %.2f)" % (
                    hm, cs[0], cs[1], cs[2], cs[3], cs[4]),
                    {"time": hm, "kind": "candles", "state": cs[0], "green": cs[1], "red": cs[2], "gbody": cs[3], "rbody": cs[4]})
                last_candles = cs[0]
            for side, name in ((1, "UP"), (-1, "DOWN")):
                t = turn.read(b, side)
                if not t:
                    continue
                for flag, word in (("forming", "FORMING"), ("confirmed", "CONFIRMED")):
                    key = (name, t["extreme_time"], flag)
                    if t[flag] and t["steps"] >= 3 and key not in said_turn:
                        said_turn.add(key)
                        n, tot, det = votes(b, r, side)
                        say("WATCHER %s: new %s trend %s | %d steps since the day %s %.2f (%s) | %s %.2f | last %.2f | stop idea %.2f | witnesses %d of %d: %s" % (
                            t["time"], name, word, t["steps"], "low" if side > 0 else "high", t["extreme"],
                            t["extreme_time"], "ceiling" if side > 0 else "floor", t["ceiling"], t["last"],
                            t["stop_idea"], n, tot, ", ".join("%s %s" % (k2, "yes" if v else "no") for k2, v in det.items())),
                            {"date": turn.ny_now().strftime("%Y-%m-%d"), "time": t["time"], "kind": "turn", "dir": name, "stage": word, "votes": n, "of": tot, **t})
            if hm[-2:] in ("00", "15", "30", "45") and hm != last_summary:
                last_summary = hm
                zi = zigzag(b, 0.25 * adr) if adr else None
                zd = zigzag(b, 0.50 * adr) if adr else None
                say("WATCHER %s TREND REPORT: QQQ %.2f, VWAP %.2f (%s) | %s | %s | candles %s %d green %d red | reads %s | %s" % (
                    hm, r["last"], r["vwap"], "above" if r["last"] > r["vwap"] else "below",
                    zz_text("INTERMEDIATE", zi), zz_text("DAY", zd), cs[0], cs[1], cs[2],
                    " ".join("%s %s" % (k, now[k]) for k in KEYS), verdict(r)),
                    {"time": hm, "kind": "report", "last": r["last"], "vwap": r["vwap"], "adr20": adr,
                     "intermediate": zi, "day": zd, "candles": cs[0], **now})
        except Exception as e:  # keep watching on a data error
            print("WATCHER data error: %s" % e, flush=True)
        time.sleep(a.every)
    print("THE WATCHER ended", flush=True)


if __name__ == "__main__":
    main()
