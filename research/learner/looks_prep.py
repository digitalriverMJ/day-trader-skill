#!/usr/bin/env python3
"""Writes the five sides of each set look before its order (looks_plan.md). Runs beside the live trader, sends no order, ends after the last look.
Usage: looks_prep.py run | now HH:MM (prints one row for that look, writes nothing)"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402
import nyse_cal  # noqa: E402
import small_traders as R  # noqa: E402
from daily13 import BIG  # noqa: E402

KINDS = ("DAY", "GIANTS", "FEAR", "SMALL", "NEWS")
LOOKS = ("11:50", "12:30", "13:15", "14:00", "14:45")
DAY0, AHEAD, FRESH = dt.date(2026, 12, 28), 150, 15                                      # seconds before the look: the work starts, the prices are read
OUT = os.path.join(lab.OUT, "looks")
sgn = lambda x: 0 if x is None else (x > 0) - (x < 0)


def turn(day, i):
    n, d = 0, DAY0
    while d < day:
        n += nyse_cal.is_open(d) and not lab.early_close(d)
        d += dt.timedelta(1)
    return KINDS[(i + n) % 5]


def moves():
    """Move since the open of QQQ, the fear fund and the 13."""
    u = "https://data.alpaca.markets/v2/stocks/snapshots?feed=iex&symbols=" + ",".join(("QQQ", "VIXY") + BIG)
    with urllib.request.urlopen(urllib.request.Request(u, headers=R.HD), timeout=15) as r:
        s = json.load(r)
    today = dt.datetime.now(lab.NY).date().isoformat()
    return {k: x["latestTrade"]["p"] / x["dailyBar"]["o"] - 1 for k, x in s.items() if x["dailyBar"]["t"][:10] == today}


def small(day, at):
    """Small traders' lean towards a rise over the 30 minutes that ended 19 minutes before the look: TQQQ's less SQQQ's, average of the minutes."""
    a = (dt.datetime.combine(day, at) - dt.timedelta(minutes=49)).strftime("%H%M")
    L = []
    for s in ("TQQQ", "SQQQ"):
        x = [(m[2] - m[3]) / (m[2] + m[3]) for m in R.day("%s@%s+30" % (s, a), day) if m[2] + m[3] > 0]
        L.append(sum(x) / len(x) if len(x) >= 15 else None)
    return None if None in L else L[0] - L[1]


def news(day):
    """The side of the frozen morning read."""
    p = os.path.join(lab.OUT, "news_reads.md")
    t = open(p).read() if os.path.exists(p) else ""
    i = t.find("## %s" % day.strftime("%a %-d %b %Y"))
    x = t[i:].split("READ:", 1)[1].split("\n", 1)[0] if i >= 0 and "READ:" in t[i:] else ""
    return 1 if x.strip().startswith("UP") else -1 if x.strip().startswith("DOWN") else 0


def look(day, name, wait=None):
    """`wait`: the moment (New York) at which the prices are read; the slow small-trader records come first."""
    at, v = dt.time(*map(int, name.split(":"))), {}
    for k, f in (("SMALL", lambda: small(day, at)), ("NEWS", lambda: news(day))):
        try:
            v[k] = f()
        except (Exception, SystemExit) as e:
            print("LOOKS NOTE | %s %s: %r" % (name, k, e), flush=True)
    while wait and dt.datetime.now(lab.NY) < wait:
        time.sleep(.5)
    try:
        m = moves()
        g = [m[s] for s in BIG if s in m]
        v.update(DAY=m.get("QQQ"), FEAR=m.get("VIXY"), GIANTS=(sum(x > 0 for x in g) - sum(x < 0 for x in g)) if len(g) == 13 else None)
    except Exception as e:
        print("LOOKS NOTE | %s prices: %r" % (name, e), flush=True)
    sides = {"DAY": sgn(v.get("DAY")), "GIANTS": sgn(v.get("GIANTS")), "FEAR": -sgn(v.get("FEAR")), "SMALL": -sgn(v.get("SMALL")), "NEWS": sgn(v.get("NEWS"))}
    return {"look": name, "turn": turn(day, LOOKS.index(name)), "sides": sides, "values": {k: None if x is None else round(x, 5) for k, x in v.items()},
            "sure": .51, "at": dt.datetime.now(lab.NY).strftime("%H:%M:%S")}


def run():
    day = dt.datetime.now(lab.NY).date()
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, day.isoformat() + ".jsonl")
    for name in LOOKS:
        t = dt.datetime.combine(day, dt.time(*map(int, name.split(":"))), lab.NY)
        done = os.path.exists(p) and any(json.loads(x)["look"] == name for x in open(p))
        now = dt.datetime.now(lab.NY)
        if done or now > t - dt.timedelta(seconds=AHEAD - 30):
            continue
        while dt.datetime.now(lab.NY) < t - dt.timedelta(seconds=AHEAD):
            time.sleep(1)
        r = look(day, name, t - dt.timedelta(seconds=FRESH))
        if dt.datetime.now(lab.NY) >= t - dt.timedelta(seconds=2):
            print("LOOKS NOTE | %s: written too late, no trade" % name, flush=True)
            continue
        with open(p, "a") as f:
            f.write(json.dumps(r) + "\n")
        print("LOOKS %s | %s's turn: %s | all: %s" % (name, r["turn"], {1: "BUY", -1: "SELL", 0: "no side"}[r["sides"][r["turn"]]], r["sides"]), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run()
    else:
        print(json.dumps(look(dt.datetime.now(lab.NY).date(), sys.argv[2]), indent=1))
