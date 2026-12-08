"""M retest shadow watcher (Jose, 8 Dec 2026: "yes set up the M retest shadow watcher for tomorrow").
SHADOW ONLY: it places no orders and changes no card or rule. It watches QQQ for the exact rule that was
best in batch 66b (research/run_batch66b.py): the M on 5-minute bars, drop 0.20%, Jose's neck rule, the
retest entry (modori-uri) with the stop 0.10% above the retest bar and the measured-move target, no
filter. Status of that rule: D2 near miss, NOT approved, NOT a card.

  python3 m_shadow_watch.py live [--until 15:55] [--since HH:MM]
      Every 30 s reads today's QQQ 1-minute IEX bars (real time on the free plan), rebuilds 5-minute bars
      and prints ONE line per new stage of the M: first peak, M armed (dip deep enough), second peak
      touched, neck broken (get ready), SIGNAL (shadow short at the next 5-minute open, with stop and
      target), or cancelled (breakout, neck rule, failed). Each line is a Monitor event.
  python3 m_shadow_watch.py eod [YYYY-MM-DD]
      After 16:15 New York: re-runs the day on the full-market (SIP) 1-minute bars with batch 66b's own
      code and appends the official shadow result (or "no signal") to trader/desk/m_shadow.jsonl
      (gitignored). Live IEX alerts can differ slightly from the SIP result; the SIP result is the record.

Keys: placeholders only (APCA_API_KEY_ID / APCA_API_SECRET_KEY); the network proxy supplies the real ones.
"""
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import run_batch66 as b66  # noqa: E402

NY = zoneinfo.ZoneInfo("America/New_York")
D, TF, STYLE = 0.002, 5, "E4"
b66.E4_STOP = "retest"
LOG = os.path.join(os.path.dirname(HERE), "trader", "desk", "m_shadow.jsonl")
HDR = {"APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
       "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")}


def fetch(day, feed):
    start = datetime.datetime.combine(day, datetime.time(9, 30), NY)
    end = datetime.datetime.combine(day, datetime.time(16, 0), NY)
    out, token = [], None
    while True:
        q = {"timeframe": "1Min", "start": start.isoformat(), "end": end.isoformat(), "feed": feed,
             "limit": 10000, "adjustment": "raw"}
        if token:
            q["page_token"] = token
        req = urllib.request.Request("https://data.alpaca.markets/v2/stocks/QQQ/bars?" + urllib.parse.urlencode(q),
                                     headers=HDR)
        doc = json.load(urllib.request.urlopen(req, timeout=20))
        for b in doc.get("bars") or []:
            t = datetime.datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
            out.append((int(t.timestamp()), b["o"], b["h"], b["l"], b["c"], b["v"]))
        token = doc.get("next_page_token")
        if not token:
            return out


def anchored(bars, day):
    """Make sure the first bar starts at 09:30 so 5-minute buckets line up with the backtest."""
    t930 = cm.ts_at(day, "09:30")
    bars = [b for b in bars if b[0] >= t930]
    if bars and bars[0][0] > t930:
        o = bars[0][1]
        bars = [(t930, o, o, o, o, 0)] + bars
    return bars


def hm(ts):
    return datetime.datetime.fromtimestamp(ts, NY).strftime("%H:%M")


def live(until, since="09:30"):
    """since: print only stages whose 5-minute bar closed at or after this time (for a restart)."""
    day = datetime.datetime.now(NY).date()
    said = set()
    print("M SHADOW watch started %s (shadow only, no orders), until %s" % (datetime.datetime.now(NY).strftime("%H:%M"), until), flush=True)
    while True:
        now = datetime.datetime.now(NY)
        if now.strftime("%H:%M") >= until:
            print("M SHADOW watch ended %s" % now.strftime("%H:%M"), flush=True)
            return
        try:
            bars = anchored(fetch(day, "iex"), day)
            if bars:
                bt = b66.agg(bars, TF)
                done = [x for x in bt if x[0] + 60 * TF <= now.timestamp()]
                if len(done) >= 3:
                    last = done[-1]
                    probe = done + [[last[0] + 60 * TF, last[4], last[4], last[4], last[4], 0]]
                    trace = []
                    s = b66.scan(probe, D, STYLE, TF, trace)
                    for ev in trace:
                        i, kind, p1, neck = ev
                        if i >= len(done) or (i, kind) in said:
                            continue
                        said.add((i, kind))
                        t = hm(done[i][0] + 60 * TF)
                        if t < since:
                            continue
                        msg = {"P1": "first peak %.2f (neck so far %.2f)" % (p1, neck),
                               "armed": "M ARMED: first peak %.2f, dip to %.2f is deep enough; watching for the second peak" % (p1, neck),
                               "touch": "SECOND PEAK touched %.2f area; neck %.2f. Next: a 5-min close below the neck" % (p1, neck),
                               "break": "NECK BROKEN below %.2f. GET READY: shadow short if price comes back to %.2f and a 5-min bar closes below it; target %.2f"
                                        % (neck, neck, neck - (p1 - neck)),
                               "breakout": "M cancelled: breakout above %.2f" % (p1 * 1.004),
                               "reset": "M cancelled: dip went below the start of the first rally (Jose's neck rule)",
                               "abort": "M cancelled: no retest (price recovered past the M midpoint or reached the target first)"}[kind]
                        print("M SHADOW %s (5-min bar closed): %s" % (t, msg), flush=True)
                    if s and s["i"] == len(done) - 1 and (s["i"], "SIG") not in said and hm(done[-1][0] + 60 * TF) >= since:
                        said.add((s["i"], "SIG"))
                        print("M SHADOW %s SIGNAL: retest held below the neck. SHADOW SHORT QQQ at the next 5-min open (~%.2f); stop %.2f, target %.2f, out by 15:55. No order placed."
                              % (hm(done[-1][0] + 60 * TF), done[-1][4], s["stop"], s["tgt"]), flush=True)
        except Exception as e:  # keep watching
            print("ERR %s" % e, file=sys.stderr, flush=True)
        time.sleep(30)


def eod(day):
    bars = anchored(fetch(day, "sip"), day)
    rec = {"date": day.isoformat(), "rule": "batch 66b M retest, 5-min, drop 0.20%, stop retest, filter A",
           "source": "shadow only, SIP 1-minute bars, no order", "logged_at": datetime.datetime.now(NY).isoformat(timespec="seconds")}
    if day in cm.EARLY or len(bars) < 300:
        rec["result"] = "skipped (early close or missing bars)"
    else:
        ctx = {"d": day, "bars": bars, "bt": b66.agg(bars, TF), "rsi": [None] * 100}
        res, tr = b66.collect([ctx], D, STYLE, TF, "A")
        if not tr:
            rec["result"] = "no signal"
        else:
            t = tr[day]
            rec.update({"result": "shadow trade", "entry_time": hm(t["t"]), "entry": round(t["entry"], 4),
                        "exit": round(t["exit"], 4), "how": t["how"], "stop": round(t["stop"], 4),
                        "target": round(t["tgt"], 4),
                        "pnl_per_share_after_costs": round(t["entry"] - t["exit"] - 2 * (0.0035 + 0.01), 4)})
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "live":
        a = sys.argv[2:]
        opt = {a[k]: a[k + 1] for k in range(0, len(a) - 1, 2)}
        live(opt.get("--until", "15:55"), opt.get("--since", "09:30"))
    elif len(sys.argv) > 1 and sys.argv[1] == "eod":
        d = datetime.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else datetime.datetime.now(NY).date()
        eod(d)
    else:
        print(__doc__)
