"""THE WATCHER: a trend watcher for QQQ (Jose, 14 Dec 2026: "an agent who is just called
the watcher ... his only job is to start calculating trends in the day").

Alerts only. It places no orders and changes no rule. Every minute it reads:
  1. the trend reads the live gate uses (desk.trend_read: DAY, OPEN, F1, F2, F4), and
  2. the trend-turn reading (research/trend_turn_watch.py): a new up trend FORMING after the
     day low (rising lows under a ceiling) or a new down trend after the day high, and when
     it is CONFIRMED (close through the ceiling / floor).
It prints a line only when something changes, plus a short summary every 30 minutes, and
logs every line to trader/desk/watcher.jsonl.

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
            for side, name in ((1, "UP"), (-1, "DOWN")):
                t = turn.read(b, side)
                if not t:
                    continue
                for flag, word in (("forming", "FORMING"), ("confirmed", "CONFIRMED")):
                    key = (name, t["extreme_time"], flag)
                    if t[flag] and t["steps"] >= 3 and key not in said_turn:
                        said_turn.add(key)
                        say("WATCHER %s: new %s trend %s | %d steps since the day %s %.2f (%s) | %s %.2f | last %.2f | stop idea %.2f" % (
                            t["time"], name, word, t["steps"], "low" if side > 0 else "high", t["extreme"],
                            t["extreme_time"], "ceiling" if side > 0 else "floor", t["ceiling"], t["last"],
                            t["stop_idea"]),
                            {"time": t["time"], "kind": "turn", "dir": name, "stage": word, **t})
            if hm[-2:] in ("00", "30") and hm != last_summary:
                last_summary = hm
                say("WATCHER %s summary: QQQ %.2f, VWAP %.2f | %s | %s" % (
                    hm, r["last"], r["vwap"], " ".join("%s %s" % (k, now[k]) for k in KEYS), verdict(r)),
                    {"time": hm, "kind": "summary", "last": r["last"], **now})
        except Exception as e:  # keep watching on a data error
            print("WATCHER data error: %s" % e, flush=True)
        time.sleep(a.every)
    print("THE WATCHER ended", flush=True)


if __name__ == "__main__":
    main()
