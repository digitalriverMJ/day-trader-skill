"""Live candle read for QQQ (Jose, 9 Dec 2026: "react to these live candles ... give us intelligence and feedback
... possible positions"). INFORMATION ONLY: it places no orders. The "idea" lines are not tested rules and not
approved; the paper lines keep their own rules.

  python3 live_tape.py [--until 15:55] [--since HH:MM]

Every 30 s reads today's QQQ 1-minute bars (Alpaca IEX feed, real time; IEX volume is a slice of the market)
and prints ONE line per event (each line is a Monitor event):
  OR15 break   first close above / below the 09:30-09:44 range (after 09:45)
  new high/low of the day (after 09:45; again only 0.15% further or 15 minutes later)
  VWAP cross   a close on the other side of VWAP after 10 or more bars on one side
  volume spike a bar with 3x the median volume of the last 20 bars and a body of at least 0.05%
  pullback / bounce  0.5% off the day's high or low (once per swing)
  every 30 minutes a short summary
Keys: placeholders only; the network proxy supplies the real ones.
"""
import datetime
import json
import os
import statistics
import sys
import time
import urllib.parse
import urllib.request
import zoneinfo

NY = zoneinfo.ZoneInfo("America/New_York")
HDR = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
       "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}


def fetch(day):
    start = datetime.datetime.combine(day, datetime.time(9, 30), NY)
    q = {"timeframe": "1Min", "start": start.isoformat(), "feed": "iex", "limit": 10000}
    req = urllib.request.Request("https://data.alpaca.markets/v2/stocks/QQQ/bars?" + urllib.parse.urlencode(q),
                                 headers=HDR)
    doc = json.load(urllib.request.urlopen(req, timeout=20))
    out = []
    for b in doc.get("bars") or []:
        t = datetime.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        out.append((t, b["o"], b["h"], b["l"], b["c"], b["v"]))
    return out


def hm(t):
    return t.strftime("%H:%M")


def main():
    args = sys.argv[1:]
    until = args[args.index("--until") + 1] if "--until" in args else "15:55"
    since = args[args.index("--since") + 1] if "--since" in args else None
    now = datetime.datetime.now(NY)
    day = now.date()
    stop_at = datetime.datetime.combine(day, datetime.time(*map(int, until.split(":"))), NY)
    quiet_until = datetime.datetime.combine(day, datetime.time(*map(int, since.split(":"))), NY) if since else None
    print("LIVE TAPE started %s, QQQ 1-minute candles, information only (no orders), until %s" % (hm(now), until),
          flush=True)
    st = {"or_up": False, "or_dn": False, "hi_evt": None, "lo_evt": None, "side": 0, "side_n": 0, "seen": None,
          "swing_hi": False, "swing_lo": False, "last_sum": None, "fails": 0}
    while datetime.datetime.now(NY) < stop_at:
        try:
            bars = fetch(day)
            st["fails"] = 0
        except Exception as e:  # noqa: BLE001
            st["fails"] += 1
            if st["fails"] in (3, 20):
                print("LIVE TAPE data problem (%s), retrying" % type(e).__name__, flush=True)
            time.sleep(30)
            continue
        # only closed bars
        cut = datetime.datetime.now(NY).replace(second=0, microsecond=0)
        bars = [b for b in bars if b[0] < cut]
        if not bars:
            time.sleep(30)
            continue
        cum_pv = cum_v = 0.0
        vw = []
        for b in bars:
            tp = (b[2] + b[3] + b[4]) / 3
            cum_pv += tp * b[5]
            cum_v += b[5]
            vw.append(cum_pv / cum_v if cum_v else b[4])
        start_i = 0 if st["seen"] is None else next((i for i, b in enumerate(bars) if b[0] > st["seen"]), len(bars))
        for i in range(start_i, len(bars)):
            t, o, h, l, c, v = bars[i]
            loud = quiet_until is None or t >= quiet_until
            out = []
            sub = bars[:i + 1]
            dh, dl = max(b[2] for b in sub), min(b[3] for b in sub)
            orb = [b for b in sub if b[0].time() < datetime.time(9, 45)]
            v_w = vw[i]
            if t.time() >= datetime.time(9, 45) and orb:
                orh, orl = max(b[2] for b in orb), min(b[3] for b in orb)
                if not st["or_up"] and c > orh:
                    st["or_up"] = True
                    out.append("OR15 BREAK UP: closed %.2f above the 09:30-09:44 high %.2f. Read: buyers in control. "
                               "Idea: long on a pullback that holds %.2f, stop under VWAP %.2f" % (c, orh, orh, v_w))
                if not st["or_dn"] and c < orl:
                    st["or_dn"] = True
                    out.append("OR15 BREAK DOWN: closed %.2f below the 09:30-09:44 low %.2f. Read: sellers in control. "
                               "Idea: short a bounce that fails under %.2f, stop above VWAP %.2f" % (c, orl, orl, v_w))
                prev_h = max(b[2] for b in sub[:-1]) if len(sub) > 1 else h
                prev_l = min(b[3] for b in sub[:-1]) if len(sub) > 1 else l
                if h > prev_h:
                    last = st["hi_evt"]
                    if last is None or h >= last[1] * 1.0015 or (t - last[0]).seconds >= 900:
                        st["hi_evt"] = (t, h)
                        st["swing_hi"] = False
                        out.append("NEW HIGH of the day %.2f (%+.2f%% from the open, %.2f%% above VWAP %.2f). Read: "
                                   "uptrend intact. Idea: no shorts against it; longs only on a dip toward VWAP"
                                   % (h, 100 * (h / bars[0][1] - 1), 100 * (c / v_w - 1), v_w))
                if l < prev_l:
                    last = st["lo_evt"]
                    if last is None or l <= last[1] * 0.9985 or (t - last[0]).seconds >= 900:
                        st["lo_evt"] = (t, l)
                        st["swing_lo"] = False
                        out.append("NEW LOW of the day %.2f (%+.2f%% from the open, %.2f%% below VWAP %.2f). Read: "
                                   "downtrend intact. Idea: no longs against it; shorts only on a bounce toward VWAP"
                                   % (l, 100 * (l / bars[0][1] - 1), 100 * (1 - c / v_w), v_w))
            side = 1 if c > v_w else -1
            if side == st["side"]:
                st["side_n"] += 1
            else:
                if st["side"] != 0 and st["side_n"] >= 10 and t.time() >= datetime.time(9, 45):
                    if side > 0:
                        out.append("VWAP RECLAIMED: closed %.2f above VWAP %.2f after %d bars below. Read: sellers "
                                   "losing grip. Idea: long only if the next bars hold above %.2f, stop below the day "
                                   "low %.2f" % (c, v_w, st["side_n"], v_w, dl))
                    else:
                        out.append("VWAP LOST: closed %.2f below VWAP %.2f after %d bars above. Read: buyers losing "
                                   "grip. Idea: take profits on longs; short only if it fails to get back above %.2f, "
                                   "stop above the day high %.2f" % (c, v_w, st["side_n"], v_w, dh))
                st["side"], st["side_n"] = side, 1
            if i >= 20:
                med = statistics.median(b[5] for b in bars[i - 20:i])
                if med > 0 and v >= 3 * med and abs(c - o) / o >= 0.0005:
                    out.append("VOLUME SPIKE %s: %s candle %.2f to %.2f on %.1fx normal volume. Read: a big player "
                               "%s" % (hm(t), "GREEN" if c > o else "RED", o, c, v / med,
                                       "buying" if c > o else "selling"))
            if not st["swing_hi"] and dh > 0 and c <= dh * 0.995 and t.time() >= datetime.time(9, 45):
                st["swing_hi"] = True
                out.append("PULLBACK: %.2f is 0.5%% off the day high %.2f. Read: the run is cooling. Idea: wait; a "
                           "long needs a higher low and a close back above %.2f" % (c, dh, max(v_w, c)))
            if not st["swing_lo"] and dl > 0 and c >= dl * 1.005 and t.time() >= datetime.time(9, 45):
                st["swing_lo"] = True
                out.append("BOUNCE: %.2f is 0.5%% off the day low %.2f. Read: sellers easing. Idea: wait; a short "
                           "needs a lower high and a close back below %.2f" % (c, dl, min(v_w, c)))
            if t.minute in (0, 30) and st["last_sum"] != t:
                st["last_sum"] = t
                trend = "UP" if c > v_w and c > bars[0][1] else ("DOWN" if c < v_w and c < bars[0][1] else "MIXED")
                out.append("SUMMARY %s: QQQ %.2f (%+.2f%% from the open %.2f), VWAP %.2f, day range %.2f-%.2f, "
                           "trend %s" % (hm(t), c, 100 * (c / bars[0][1] - 1), bars[0][1], v_w, dl, dh, trend))
            if loud:
                for s in out:
                    print("LIVE TAPE %s %s" % (hm(t), s), flush=True)
            st["seen"] = t
        time.sleep(30)
    print("LIVE TAPE ended %s" % hm(datetime.datetime.now(NY)), flush=True)


if __name__ == "__main__":
    main()
