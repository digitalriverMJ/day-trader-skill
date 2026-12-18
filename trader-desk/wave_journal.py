#!/usr/bin/env python3
"""Wave journal: records every QQQ wave top of a day and what each short entry would have done.

Jose, 18 Dec 2026 ~11:17 ET: "watching them move so that we learn, so that the brain learns and adjusts
window 4 strategy." Window 4 = the short-side lab ("a shorting expert in different tactics in shorting").

Information only. It places no orders, reads only market data (Alpaca IEX 1-minute bars; the proxy adds
the keys) and writes only trader/desk/learn/wave_journal.jsonl. Every day after the 2026-12-10 hold
period is forward data no backtest has seen, so the journal is the live out-of-sample record for the
Card W4-1 study. Rules change only as a pre-registered card version, never from this file.

What it measures, causally (each decision uses only bars up to that minute):
  - a top candidate is the running high of the day's current climb; a new high replaces it;
  - a qualifying climb rose at least CLIMB_MIN (fraction) from the lowest low of the prior LOOKBACK
    minutes and holds at least MIN_GREENS green 2-minute candles;
  - entries tested on each top, until a new high cancels it:
      SIZE_m   first 1-min close at least m x (average green 2-min body of the climb) below the top
      BREAK1   first 1-min close below the low of the first red 2-min candle after the top
      RED2     close of the second red 2-min candle in a row after the top
      RED2S3   close of a small third 2-min candle (body <= SMALL of its range or <= half red 2's body)
               after RED2 that does not close above red 2's open
  - exits: stop at top + STOP_BUF, target 1R, else flat at 15:54. A minute that touches both counts
    as the stop (cautious).
Output fields per entry: time, price, R result, the red vs green size ratio and the climb's buyer
volume trend (last 2 green volumes vs the climb's average green volume, IEX only).
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "trader", "desk", "learn", "wave_journal.jsonl")
NY = ZoneInfo("America/New_York")
URL = "https://data.alpaca.markets/v2/stocks/%s/bars"

CLIMB_MIN = 0.0015
LOOKBACK = 30
MIN_GREENS = 3
SIZES = (1.0, 1.5, 2.0, 2.5)
SMALL = 0.35
STOP_BUF = 0.05
FLAT = dt.time(15, 54)


def fetch(sym, day):
    start = dt.datetime.combine(day, dt.time(9, 30), NY).astimezone(dt.timezone.utc)
    end = dt.datetime.combine(day, dt.time(16, 0), NY).astimezone(dt.timezone.utc)
    bars, tok = [], None
    while True:
        q = {"timeframe": "1Min", "start": start.isoformat().replace("+00:00", "Z"),
             "end": end.isoformat().replace("+00:00", "Z"), "feed": "iex", "limit": 10000}
        if tok:
            q["page_token"] = tok
        req = urllib.request.Request(URL % sym + "?" + urllib.parse.urlencode(q),
                                     headers={"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        bars += d.get("bars") or []
        tok = d.get("next_page_token")
        if not tok:
            break
    out = []
    for b in bars:
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        if dt.time(9, 30) <= t.time() < dt.time(16, 0):
            out.append({"t": t, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"]})
    return out


def two_min(bars):
    """2-minute candles keyed by the index of their last 1-minute bar (known only once that bar closes)."""
    groups = {}
    for i, b in enumerate(bars):
        m = b["t"].hour * 60 + b["t"].minute - 570
        groups.setdefault(m // 2, []).append(i)
    out = {}
    for k in sorted(groups):
        ix = groups[k]
        bs = [bars[i] for i in ix]
        out[ix[-1]] = {"o": bs[0]["o"], "h": max(b["h"] for b in bs), "l": min(b["l"] for b in bs),
                       "c": bs[-1]["c"], "v": sum(b["v"] for b in bs), "t": bs[0]["t"], "end": ix[-1]}
    return out


def simulate(bars, i, entry, stop):
    """Short from the close of bar i. Returns (R, exit reason, exit time)."""
    risk = stop - entry
    if risk <= 0:
        return None
    target = entry - risk
    for b in bars[i + 1:]:
        if b["t"].time() >= FLAT:
            return round((entry - b["o"]) / risk, 3), "flat", b["t"].strftime("%H:%M")
        if b["h"] >= stop:
            return -1.0, "stop", b["t"].strftime("%H:%M")
        if b["l"] <= target:
            return 1.0, "target", b["t"].strftime("%H:%M")
    last = bars[-1]
    return round((entry - last["c"]) / risk, 3), "end", last["t"].strftime("%H:%M")


def journal(day, sym="QQQ"):
    bars = fetch(sym, day)
    if len(bars) < 40:
        return []
    c2 = two_min(bars)
    rows, top = [], None

    def climb_stats(top_i):
        lo_i = min(range(max(0, top_i - LOOKBACK), top_i + 1), key=lambda k: bars[k]["l"])
        greens = [c for e, c in c2.items() if lo_i <= e <= top_i and c["c"] > c["o"]]
        return lo_i, greens

    for i, b in enumerate(bars):
        if b["t"].time() >= FLAT:
            break
        if top is None or b["h"] > top["px"]:
            lo_i, greens = climb_stats(i)
            climb = b["h"] - bars[lo_i]["l"]
            ok = climb >= CLIMB_MIN * b["h"] and len(greens) >= MIN_GREENS
            avg_g = sum(g["c"] - g["o"] for g in greens) / len(greens) if greens else None
            vavg = sum(g["v"] for g in greens) / len(greens) if greens else None
            vlast = sum(g["v"] for g in greens[-2:]) / max(1, len(greens[-2:])) if greens else None
            top = {"i": i, "px": b["h"], "t": b["t"], "ok": ok, "climb": climb, "low": bars[lo_i]["l"],
                   "greens": len(greens), "avg_green": avg_g,
                   "buyer_vol_fade": round(vlast / vavg, 3) if vavg else None, "fired": set(), "reds": []}
            # the bar that makes the top can close far below it (a shooting star): its close is known at the
            # end of the minute, so the size checks below may use it; candle checks wait for later candles
        if not top["ok"]:
            continue
        stop = round(top["px"] + STOP_BUF, 2)
        hits = []
        for m in SIZES:
            k = "SIZE_%.1f" % m
            if k not in top["fired"] and top["px"] - b["c"] >= m * top["avg_green"]:
                hits.append(k)
        cand = c2.get(i)
        if cand is not None and cand["end"] > top["i"] and cand["t"] > top["t"]:
            if cand["c"] < cand["o"]:
                top["reds"].append(cand)
            elif len(top["reds"]) < 2:
                top["reds"] = []
            reds = top["reds"]
            if len(reds) == 2 and "RED2" not in top["fired"]:
                hits.append("RED2")
            elif len(reds) >= 2 and "RED2S3" not in top["fired"] and cand is not reds[1]:
                body = abs(cand["c"] - cand["o"])
                rng = cand["h"] - cand["l"] or 1e-9
                r2 = reds[1]
                if (body <= SMALL * rng or body <= 0.5 * (r2["o"] - r2["c"])) and cand["c"] <= r2["o"]:
                    hits.append("RED2S3")
        if top["reds"] and "BREAK1" not in top["fired"] and b["c"] < top["reds"][0]["l"]:
            hits.append("BREAK1")
        for k in hits:
            top["fired"].add(k)
            res = simulate(bars, i, b["c"], stop)
            if not res:
                continue
            reds = top["reds"]
            rows.append({
                "day": day.isoformat(), "sym": sym, "entry": k, "t": b["t"].strftime("%H:%M"), "px": b["c"],
                "top": top["px"], "top_t": top["t"].strftime("%H:%M"), "climb": round(top["climb"], 3),
                "climb_low": top["low"], "greens": top["greens"],
                "avg_green": round(top["avg_green"], 3), "drop_at_entry": round(top["px"] - b["c"], 3),
                "red_bodies": [round(r["o"] - r["c"], 3) for r in reds[:3]],
                "red_vs_green": round(max([r["o"] - r["c"] for r in reds[:2]] or [0]) / top["avg_green"], 2),
                "buyer_vol_fade": top["buyer_vol_fade"], "stop": stop, "R": res[0], "exit": res[1],
                "exit_t": res[2], "feed": "iex", "source": "wave_journal.py"})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--day", default=None, help="YYYY-MM-DD (default: today, New York)")
    ap.add_argument("--save", action="store_true", help="append to trader/desk/learn/wave_journal.jsonl")
    a = ap.parse_args()
    day = dt.date.fromisoformat(a.day) if a.day else dt.datetime.now(NY).date()
    rows = journal(day)
    if a.save:
        old = set()
        if os.path.exists(OUT):
            for line in open(OUT):
                r = json.loads(line)
                old.add((r["day"], r["entry"], r["t"], r["top_t"]))
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "a") as f:
            for r in rows:
                if (r["day"], r["entry"], r["t"], r["top_t"]) not in old:
                    f.write(json.dumps(r) + "\n")
    print("Wave journal %s: %d short entries on qualifying tops (information only, no orders)" % (day, len(rows)))
    print("%-8s %-6s %-8s %-6s %-8s %5s %6s %6s %6s %s" % ("entry", "time", "price", "top_t", "top", "drop",
                                                          "r/g", "volfd", "R", "exit"))
    for r in rows:
        print("%-8s %-6s %-8.2f %-6s %-8.2f %5.2f %6.2f %6s %6.2f %s %s" % (
            r["entry"], r["t"], r["px"], r["top_t"], r["top"], r["drop_at_entry"], r["red_vs_green"],
            r["buyer_vol_fade"], r["R"], r["exit"], r["exit_t"]))
    by = {}
    for r in rows:
        by.setdefault(r["entry"], []).append(r["R"])
    for k in sorted(by):
        print("  %-8s n=%d  sum R %+.2f" % (k, len(by[k]), sum(by[k])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
