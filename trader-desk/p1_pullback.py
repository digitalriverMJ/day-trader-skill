"""P1 "pullback in trend" signal for QQQ (paper line v-qqq-p1-pullback).

The rule is finalist F1 of research batch 103 (research/run_batch103.py, pre-registered metric search with a luck
control). Jose, 14 Dec 2026: "keep it as a shadow live paper trade". Untested live, NOT approved.

RULE (as batch 103 defined it; nothing tuned here):
  Decision times T = 10:30, 11:00, ... 15:00 New York. "At T" = at the close of the 1-minute bar labelled T.
  ATR       = 5-minute ATR14: simple mean of the last 14 true ranges of 5-minute bars, carried across days; the
              first 5-minute bar of a day uses its own high - low (batch 99 ATR). Value of the last completed
              5-minute bar.
  EMA20     = EMA(20) of 5-minute closes on one continuous series over the loaded days, seeded with the first
              close. ema_slope = (EMA20 of the last completed 5-minute bar - EMA20 three bars earlier) / ATR.
  candles20 = green - red over the last 20 one-minute bars up to T (green close > open, red close < open).
  CALL UP   when ema_slope >= +0.5469 and candles20 <= -2.
  CALL DOWN when ema_slope <= -0.5469 and candles20 >= +2.
  Only the FIRST call of the day counts (a call that is not traded is still used up).
  Trade: market at the next minute, stop = entry -/+ 1.5 x ATR (at T), $100 risk, flat by 15:55.

Data: prior days from Alpaca SIP 1-minute bars (warm-up for ATR and EMA20), today from Alpaca IEX 1-minute bars
(the desk's live feed). The research used SIP bars; small differences are expected.

Usage:  python3 p1_pullback.py check [--at HH:MM]   prints one JSON line and logs it to trader/desk/p1_log.jsonl
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import desk_core as core  # noqa: E402
import desk_data as data  # noqa: E402

LOG = os.path.join(os.path.dirname(HERE), "trader", "desk", "p1_log.jsonl")
SLOPE, CANDLES, STOP_ATR = 0.5469, 2, 1.5
TIMES = ["10:30", "11:00", "11:30", "12:00", "12:30", "13:00", "13:30", "14:00", "14:30", "15:00"]


def five(m1):
    return core.aggregate(m1, 300)


def state(day, t_ts):
    """ATR, ema_slope and candles20 at decision time t_ts (the open time of the bar labelled T)."""
    start = day - datetime.timedelta(days=16)
    prev = data.alpaca_bars(["QQQ"], start, day - datetime.timedelta(days=1), seconds=60, feed="sip").get("QQQ") or []
    today = core.regular(data.alpaca_bars(["QQQ"], day, day, seconds=60, feed="iex").get("QQQ") or [], day)
    days = core.days_in(prev)
    cut = t_ts + 60                                   # the bar labelled T closes here
    trs, e20, hist, atr = [], None, [], None
    for d in days + [day]:
        m1 = today if d == day else core.regular(prev, d)
        B = five(m1)
        if d == day:
            B = [b for b in B if b["t"] + 300 <= cut]
        pc = None
        for b in B:
            tr = b["h"] - b["l"] if pc is None else max(b["h"] - b["l"], abs(b["h"] - pc), abs(b["l"] - pc))
            pc = b["c"]
            trs.append(tr)
            if len(trs) > 14:
                trs.pop(0)
            atr = sum(trs) / len(trs)
            e20 = b["c"] if e20 is None else e20 + (b["c"] - e20) * 2 / 21
            hist.append(e20)
    m1 = [b for b in today if b["t"] <= t_ts]
    if len(hist) < 4 or not atr or len(m1) < 20:
        raise core.DeskError("not enough bars for P1 at this time")
    last20 = m1[-20:]
    cnt = sum(1 for b in last20 if b["c"] > b["o"]) - sum(1 for b in last20 if b["c"] < b["o"])
    return {"atr": round(atr, 4), "ema_slope": round((hist[-1] - hist[-4]) / atr, 4), "candles20": cnt,
            "last": m1[-1]["c"], "days_warmup": len(days)}


def called_today(day):
    if not os.path.exists(LOG):
        return None
    for line in open(LOG):
        try:
            x = json.loads(line)
        except ValueError:
            continue
        if x.get("date") == day.isoformat() and x.get("call") in ("UP", "DOWN"):
            return x
    return None


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("check")
    c.add_argument("--at", help="decision time HH:MM (default: the last :00/:30 at least one minute ago)")
    c.add_argument("--date")
    c.add_argument("--nolog", action="store_true")
    a = ap.parse_args()
    now = core.now_ny()
    day = core.parse_date(a.date) if a.date else now.date()
    if a.at:
        T = a.at
    else:
        x = now - datetime.timedelta(minutes=1)
        T = "%02d:%02d" % (x.hour, 30 if x.minute >= 30 else 0)
    out = {"date": day.isoformat(), "T": T}
    if T not in TIMES:
        out.update(call="NONE", why="not a P1 decision time (10:30..15:00 on the half hour)")
    else:
        prior = called_today(day)
        st = state(day, core.ts_at(day, T))
        out.update(st)
        if prior:
            out.update(call="NONE", why="P1 already called today at %s (%s); first call only" % (prior["T"], prior["call"]))
        elif st["ema_slope"] >= SLOPE and st["candles20"] <= -CANDLES:
            out.update(call="UP", stop_dist=round(STOP_ATR * st["atr"], 2), why="trend up strongly, last 20 minutes pulled back")
        elif st["ema_slope"] <= -SLOPE and st["candles20"] >= CANDLES:
            out.update(call="DOWN", stop_dist=round(STOP_ATR * st["atr"], 2), why="trend down strongly, last 20 minutes bounced")
        else:
            out.update(call="NONE", why="no pullback-in-trend")
    print(json.dumps(out))
    if not a.nolog:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a") as f:
            f.write(json.dumps(dict(out, logged=core.now_ny().isoformat(timespec="seconds"))) + "\n")


if __name__ == "__main__":
    main()
