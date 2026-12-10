"""M ALERT (Jose's M, 10 Dec 2026): ALERTS ONLY. It places no orders, it is not a card, not tested.

Jose, 10 Dec 2026 about 10:07 NY: "identify these M peaks when they start evolving ... advise us that a
second peak on an M move had hit, and that there's a possible sell trade."

Jose's reading of the M (unlike the batch 66b rule, the opening peak counts):
  First peak   a 5-minute bar (from 09:30) whose high is the day's high so far, followed by a 5-minute
               bar with a lower high.
  Armed        price then dips at least 0.20% below that peak (the neck = the lowest low since the peak).
  Second peak  a completed 1-minute bar, at least 10 minutes after the first peak, whose high comes
               within 0.10% below the first peak or pokes above it by at most 0.30%.
               -> ALERT "SECOND PEAK": possible short, with a suggested stop just above the higher peak
                  (+0.10%) and the measured target (neck minus the height of the M).
  Neck break   a completed 1-minute bar closing below the neck after the second-peak alert -> ALERT.
  Cancelled    a completed 5-minute bar closing more than 0.30% above the first peak (breakout).
After a cancel or a finished M, it looks for a new first peak.

  python3 m_alert.py [SYMBOL] [--until HH:MM] [--skip-past]   (--skip-past: on a restart, do not repeat earlier alerts)
Every 30 s reads today's 1-minute IEX bars (real time on the free plan). One line per alert.
Keys: placeholders only; the network proxy supplies the real ones.
"""
import datetime
import json
import sys
import time
import urllib.request
import zoneinfo

NY = zoneinfo.ZoneInfo("America/New_York")
HDR = {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}
DIP, NEAR, POKE, BREAK, GAP_MIN = 0.0020, 0.0010, 0.0030, 0.0030, 10


def bars_today(sym):
    day = datetime.datetime.now(NY).date()
    start = datetime.datetime.combine(day, datetime.time(9, 30), NY).astimezone(datetime.timezone.utc)
    u = ("https://data.alpaca.markets/v2/stocks/%s/bars?timeframe=1Min&feed=iex&limit=10000&start=%s"
         % (sym, start.strftime("%Y-%m-%dT%H:%M:%SZ")))
    out = []
    for b in json.load(urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=20))["bars"] or []:
        t = datetime.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        out.append((t, b["o"], b["h"], b["l"], b["c"]))
    now = datetime.datetime.now(NY)
    return [x for x in out if x[0] + datetime.timedelta(minutes=1) <= now]


def five(m1):
    out = {}
    for t, o, h, l, c in m1:
        k = t.replace(minute=t.minute - t.minute % 5, second=0)
        if k not in out:
            out[k] = [k, o, h, l, c]
        else:
            x = out[k]
            x[2], x[3], x[4] = max(x[2], h), min(x[3], l), c
    now = datetime.datetime.now(NY)
    return [v for k, v in sorted(out.items()) if k + datetime.timedelta(minutes=5) <= now]


def scan(sym, m1):
    """Return the list of (key, message) alerts for today so far."""
    f5 = five(m1)
    alerts, p1, p1t, neck, stage, dayhi = [], None, None, None, None, -1e18
    for j, (t, o, h, l, c) in enumerate(f5):
        if p1 is not None and stage in ("armed", "second", "neck") and c > p1 * (1 + BREAK):
            alerts.append((("cancel", p1t), "M cancelled: 5-min close %.2f is a breakout above the first peak %.2f" % (c, p1)))
            p1 = stage = None
        prev_dayhi = dayhi
        dayhi = max(dayhi, h)
        if p1 is None and j >= 1 and f5[j - 1][2] >= prev_dayhi and h < f5[j - 1][2]:
            p1, p1t, neck, stage = f5[j - 1][2], f5[j - 1][0], l, "p1"
            alerts.append((("p1", p1t), "first peak %.2f (%s bar); watching the dip" % (p1, p1t.strftime("%H:%M"))))
        if p1 is not None and stage == "p1":
            neck = min(neck, l)
            if stage == "p1" and p1 - neck >= DIP * p1:
                stage = "armed"
                alerts.append((("armed", p1t), "M ARMED: first peak %.2f, dip to %.2f; watching for a SECOND PEAK near %.2f" % (p1, neck, p1)))
    if p1 is None or stage not in ("armed", "second", "neck"):
        return alerts
    # 1-minute bars after the first peak's 5-minute bar
    hi2 = None
    for t, o, h, l, c in m1:
        if t < p1t + datetime.timedelta(minutes=5):
            continue
        if stage == "armed":
            if t < p1t + datetime.timedelta(minutes=GAP_MIN) or not (p1 * (1 - NEAR) <= h <= p1 * (1 + POKE)):
                neck = min(neck, l)
                continue
            if True:
                hi2, stage = h, "second"
                top = max(p1, h)
                stop = round(top * 1.001 + 0.005, 2)
                tgt = round(neck - (top - neck), 2)
                alerts.append((("second", p1t), "SECOND PEAK %s: high %.2f vs first peak %.2f, neck %.2f. POSSIBLE SHORT "
                               "(Jose's M, untested): stop above %.2f, measured target %.2f" % (t.strftime("%H:%M"), h, p1, neck, stop, tgt)))
        elif stage == "second" and c < neck:
            stage = "neck"
            alerts.append((("neck", p1t), "NECK BROKEN %s: close %.2f below the neck %.2f; measured target %.2f"
                           % (t.strftime("%H:%M"), c, neck, round(neck - (max(p1, hi2) - neck), 2))))
    return alerts


def main():
    args = sys.argv[1:]
    sym = args[0] if args and not args[0].startswith("--") else "QQQ"
    until = args[args.index("--until") + 1] if "--until" in args else "15:55"
    said = set()
    print("M ALERT %s started %s (alerts only, no orders, Jose's M, untested), until %s"
          % (sym, datetime.datetime.now(NY).strftime("%H:%M"), until), flush=True)
    first = True
    while datetime.datetime.now(NY).strftime("%H:%M") < until:
        try:
            for key, msg in scan(sym, bars_today(sym)):
                if key not in said:
                    said.add(key)
                    if first and "--skip-past" in args:
                        continue
                    print("M ALERT %s %s%s" % (sym, "(earlier today) " if first else "", msg), flush=True)
            first = False
        except Exception as e:  # keep watching
            print("M ALERT error: %s" % e, flush=True)
        time.sleep(30)
    print("M ALERT %s ended" % sym, flush=True)


if __name__ == "__main__":
    main()
