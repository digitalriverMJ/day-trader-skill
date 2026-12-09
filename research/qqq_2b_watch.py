"""QQQ 2B top watch (third push over the first peak, then failure). SIGNAL ONLY, no orders.

Asked by Jose on 9 Dec 2026 at about 11:09 NY: today's QQQ made a first peak, a choppy
lower second push, and "usually the next peak passes the first peak, and that's when the M
shorting sometimes comes into play". This watch says when that happens. Rules fixed before
the first run:
  Peak 1      The day's high when the watch starts (passed with --peak).
  Overthrow   A completed 1-minute bar whose high is above peak 1.
  2B signal   Within 15 minutes of the first overthrow bar, a completed 1-minute bar CLOSES
              back below peak 1. Signal: short idea at that close, stop 0.10 above the
              overthrow high, first target today's VWAP, second target the neck (--neck).
  Also said   Break of the chop low (--chop-low) on a 1-minute close: lower high confirmed.
              A 1-minute close below VWAP, and a 1-minute close below the neck.
  Expiry      An overthrow that holds above peak 1 for 15 minutes is a real breakout: the
              2B idea is dead for the day (said once).
"""
import argparse
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

NY, UTC = ZoneInfo("America/New_York"), ZoneInfo("UTC")


def bars():
    d = datetime.now(NY)
    start = d.replace(hour=9, minute=30, second=0, microsecond=0).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = urllib.request.Request(
        "https://data.alpaca.markets/v2/stocks/QQQ/bars?timeframe=1Min&start=%s&limit=1000&feed=iex" % start,
        headers={"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
                 "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")})
    with urllib.request.urlopen(r, timeout=20) as f:
        out = []
        for b in json.loads(f.read().decode()).get("bars") or []:
            b["ny"] = datetime.strptime(b["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).astimezone(NY)
            out.append(b)
        return out


def say(m):
    print("QQQ 2B %s %s" % (datetime.now(NY).strftime("%H:%M:%S"), m), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--peak", type=float, required=True)
    ap.add_argument("--neck", type=float, required=True)
    ap.add_argument("--chop-low", type=float, required=True)
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", default="15:30")
    a = ap.parse_args()
    say("watching: peak 1 %.2f, neck %.2f, chop low %.2f. Signal only." % (a.peak, a.neck, a.chop_low))
    seen, said = set(), set()
    over_t, over_hi = None, None
    end = datetime.now(NY).replace(hour=int(a.until[:2]), minute=int(a.until[3:]), second=0)
    while datetime.now(NY) < end:
        try:
            bb = bars()
            now = datetime.now(NY)
            pv = v = 0.0
            for b in bb:
                pv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
                v += b["v"]
                b["vwap"] = pv / v if v else b["c"]
            for b in bb:
                if b["ny"] + timedelta(minutes=1) > now or b["t"] in seen:
                    continue
                seen.add(b["t"])
                hm = b["ny"].strftime("%H:%M")
                if hm < a.since:
                    continue
                if b["h"] > a.peak and over_t is None and "dead" not in said:
                    over_t, over_hi = b["ny"], b["h"]
                    say("OVERTHROW %s: high %.2f is above peak 1 %.2f. Watching 15 minutes for a close back below %.2f (2B)."
                        % (hm, b["h"], a.peak, a.peak))
                if over_t is not None:
                    over_hi = max(over_hi, b["h"])
                    if b["c"] < a.peak and b["ny"] - over_t <= timedelta(minutes=15):
                        say("2B SIGNAL %s: closed %.2f back below peak 1 %.2f. Short idea at %.2f, stop %.2f, target 1 VWAP %.2f, target 2 neck %.2f. Signal only, no order."
                            % (hm, b["c"], a.peak, b["c"], over_hi + 0.10, b["vwap"], a.neck))
                        over_t = None
                        said.add("dead")
                    elif b["ny"] - over_t > timedelta(minutes=15):
                        say("BREAKOUT HELD %s: 15 minutes above peak 1 %.2f (high %.2f). 2B idea is off for today."
                            % (hm, a.peak, over_hi))
                        over_t = None
                        said.add("dead")
                if b["c"] < a.chop_low and "chop" not in said:
                    said.add("chop")
                    say("LOWER HIGH CONFIRMED %s: closed %.2f below the chop low %.2f." % (hm, b["c"], a.chop_low))
                if b["c"] < b["vwap"] and "vwap" not in said:
                    said.add("vwap")
                    say("BELOW VWAP %s: closed %.2f under VWAP %.2f." % (hm, b["c"], b["vwap"]))
                if b["c"] < a.neck and "neck" not in said:
                    said.add("neck")
                    say("NECK BROKEN %s: closed %.2f under the neck %.2f." % (hm, b["c"], a.neck))
        except Exception as e:
            say("problem: %r" % (e,))
        time.sleep(30)
    say("stopped")


if __name__ == "__main__":
    main()
