"""Trend-turn watcher (ALERTS ONLY, no orders). Jose's lesson, 14 Dec 2026.

Idea (untested, not a card): after the day's low, the sellers stop making new lows.
The lows step up along a rising line while the highs stall at a ceiling. That is a new
up trend forming. It is confirmed when a 1-minute bar CLOSES above the ceiling.
Mirror for a top: after the day's high, lower highs under a flat floor; confirmed on a
close below the floor.

FORMING  : >= 3 rising 5-minute lows since the day low (each above the one before),
           no new day low for >= 15 minutes, last price above the 20-minute average.
CONFIRMED: a 1-minute close above the ceiling (highest high since the day low,
           excluding the last 5 minutes). Stop idea: below the last higher low.

Usage: python3 trend_turn_watch.py [--until HH:MM] [--symbol QQQ]
"""
import argparse
import datetime as dt
import json
import time
import urllib.request

H = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}


def ny_now():
    return dt.datetime.utcnow() - dt.timedelta(hours=5)


def bars(sym):
    day = ny_now().strftime("%Y-%m-%d")
    u = ("https://data.alpaca.markets/v2/stocks/%s/bars?timeframe=1Min"
         "&start=%sT14:30:00Z&limit=10000&feed=iex" % (sym, day))
    r = urllib.request.Request(u, headers=H)
    b = json.load(urllib.request.urlopen(r, timeout=20)).get("bars") or []
    for x in b:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00")) - dt.timedelta(hours=5)
        x["hm"] = t.strftime("%H:%M")
    return b


def five(seg):
    return [(seg[i]["hm"], max(x["h"] for x in seg[i:i + 5]), min(x["l"] for x in seg[i:i + 5]))
            for i in range(0, len(seg), 5)]


def read(b, side):
    """side +1 = look for an up turn after the day low, -1 = down turn after the day high."""
    if len(b) < 40:
        return None
    if side > 0:
        k = min(range(len(b)), key=lambda i: b[i]["l"])
    else:
        k = max(range(len(b)), key=lambda i: b[i]["h"])
    seg = b[k:]
    if len(seg) < 15:
        return None
    m5 = five(seg)
    pts = [x[2] for x in m5] if side > 0 else [x[1] for x in m5]
    steps = 0
    for a, c in zip(pts, pts[1:]):
        if (c > a) if side > 0 else (c < a):
            steps += 1
    # count only the last run of steps
    run = 0
    for a, c in zip(pts[::-1][1:], pts[::-1]):
        if (c > a) if side > 0 else (c < a):
            run += 1
        else:
            break
    body = seg[:-5] if len(seg) > 5 else seg
    ceiling = max(x["h"] for x in body) if side > 0 else min(x["l"] for x in body)
    avg20 = sum(x["c"] for x in b[-20:]) / 20.0
    last = b[-1]
    forming = run + 1 >= 3 and ((last["c"] > avg20) if side > 0 else (last["c"] < avg20))
    confirmed = (last["c"] > ceiling) if side > 0 else (last["c"] < ceiling)
    # stop idea: the lower of the last two 5-minute lows (the last bar may still be forming)
    stop = (min(pts[-2:]) if side > 0 else max(pts[-2:])) if len(pts) else None
    return {"extreme_time": b[k]["hm"], "extreme": b[k]["l"] if side > 0 else b[k]["h"],
            "steps": run + 1, "ceiling": round(ceiling, 2), "last": last["c"],
            "time": last["hm"], "forming": forming, "confirmed": confirmed,
            "stop_idea": stop}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="15:55")
    ap.add_argument("--symbol", default="QQQ")
    a = ap.parse_args()
    said = set()
    print("trend-turn watch started (alerts only, no orders)", flush=True)
    while ny_now().strftime("%H:%M") < a.until:
        try:
            b = bars(a.symbol)
            for side, name in ((1, "UP"), (-1, "DOWN")):
                r = read(b, side)
                if not r:
                    continue
                key = (name, r["extreme_time"])
                if r["forming"] and key + ("F",) not in said:
                    said.add(key + ("F",))
                    print("FORMING %s turn %s: %d steps since the day %s %.2f at %s; %s %.2f; last %.2f; stop idea %.2f"
                          % (name, r["time"], r["steps"], "low" if side > 0 else "high", r["extreme"],
                             r["extreme_time"], "ceiling" if side > 0 else "floor", r["ceiling"],
                             r["last"], r["stop_idea"]), flush=True)
                if r["confirmed"] and r["steps"] >= 3 and key + ("C",) not in said:
                    said.add(key + ("C",))
                    print("CONFIRMED %s turn %s: close %.2f %s the %s %.2f; stop idea %.2f (alert only)"
                          % (name, r["time"], r["last"], "above" if side > 0 else "below",
                             "ceiling" if side > 0 else "floor", r["ceiling"], r["stop_idea"]), flush=True)
        except Exception as e:  # keep watching on a data error
            print("data error: %s" % e, flush=True)
        time.sleep(30)
    print("trend-turn watch ended", flush=True)


if __name__ == "__main__":
    main()
