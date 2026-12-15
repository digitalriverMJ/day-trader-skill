"""Trade review: learn from every closed paper trade (Jose, Tue 15 Dec 2026: "find a way to learn where the
mistakes are and what you'll keep an eye out for the next time").

For each trade the keeper logged on a day (trader/desk/trail_log.jsonl: "add" then "closed" per card), it reads
that day's QQQ 1-minute bars and tags what went wrong or right, then appends one row per trade to
trader/desk/learn/trade_reviews.jsonl (outside git) and prints the day plus the running tally of every tag.

Tags (fixed rules, so the tally means the same thing every day):
  LATE        the move before the entry (entry vs the 30-minute low for a long, high for a short) was at least
              1.5 x the stop distance: the trade came in after the run.
  CHOP        4 or more VWAP crosses in the 60 minutes before the entry (the desk's CHOP read).
  GAVE_BACK   the trade was up at least +$150 at its best and still closed at a loss or near zero (< +$50).
  NO_ROOM     the trade never got +0.5 x its risk in its favour before it closed (wrong from the start).
  WIN / LOSS  the result.
Usage: python3 trade_review.py [--date YYYY-MM-DD] [--no-save]
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402
import desk_data as data  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAIL_LOG = os.path.join(ROOT, "trader", "desk", "trail_log.jsonl")
OUT = os.path.join(ROOT, "trader", "desk", "learn", "trade_reviews.jsonl")


def trades_on(day):
    opened, done = {}, []
    with open(TRAIL_LOG) as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not str(e.get("t", "")).startswith(day.isoformat()):
                continue
            if e.get("event") == "add":
                opened[e["card"]] = e
            elif e.get("event") == "closed" and e.get("card") in opened:
                a = opened.pop(e["card"])
                done.append(dict(a, exit=e["exit"], why=e.get("why"), closed=e["t"]))
    return done


def ts_of(iso):
    return int(datetime.datetime.fromisoformat(iso).timestamp())


def review(day):
    bars = core.regular(data.alpaca_bars(["QQQ"], day, day, seconds=60, feed="iex").get("QQQ") or [], day)
    vws = core.vwap_series(bars)
    rows = []
    for t in trades_on(day):
        if t.get("symbol", "QQQ") != "QQQ" or t.get("sim") or not t.get("exit") or float(t["exit"]) <= 0:
            continue                    # TQQQ, removed simulated trades and closes with no real exit price
        side, qty, entry, stop, exit_ = t["side"], t["qty"], t["entry"], t["stop"], t["exit"]
        t0, t1 = ts_of(t["opened"] if t.get("opened") else t["t"]), ts_of(t["closed"])
        before = [b for b in bars if t0 - 1800 <= b["t"] < t0]
        during = [b for b in bars if t0 <= b["t"] <= t1]
        stop_d = abs(entry - stop) or 0.01
        run = (entry - min(b["l"] for b in before)) if side == 1 else (max(b["h"] for b in before) - entry)
        run = max(run, 0.0) if before else 0.0
        best_px = (max(b["h"] for b in during) if side == 1 else min(b["l"] for b in during)) if during else entry
        best_usd = (best_px - entry) * side * qty
        pnl = (exit_ - entry) * side * qty
        risk = stop_d * qty
        # VWAP crosses in the 60 minutes before the entry
        side_v, crosses = None, 0
        for b, v in zip(bars, vws):
            if b["t"] >= t0:
                break
            s = 1 if b["c"] > v else (-1 if b["c"] < v else 0)
            if s and side_v is not None and s != side_v and b["t"] >= t0 - 3600:
                crosses += 1
            if s:
                side_v = s
        tags = ["WIN" if pnl > 0 else "LOSS"]
        if run >= 1.5 * stop_d:
            tags.append("LATE")
        if crosses >= 4:
            tags.append("CHOP")
        if best_usd >= 150 and pnl < 50:
            tags.append("GAVE_BACK")
        if best_usd < 0.5 * risk:
            tags.append("NO_ROOM")
        rows.append({"day": day.isoformat(), "card": t["card"], "opened": t.get("opened") or t["t"],
                     "side": side, "qty": qty, "entry": round(entry, 2), "stop": round(stop, 2),
                     "exit": round(exit_, 2), "why": t.get("why"), "pnl": round(pnl, 2),
                     "run_before": round(run, 2), "stop_dist": round(stop_d, 2), "late_ratio": round(run / stop_d, 2),
                     "best_usd": round(best_usd, 2), "vwap_crosses_60": crosses, "tags": tags})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args()
    day = core.parse_date(a.date) if a.date else core.now_ny().date()
    rows = review(day)
    print("Trade review %s: %d closed trade(s)" % (day, len(rows)))
    for r in rows:
        print("  %s %-14s %s %3d @%.2f -> %.2f  %+8.2f  run before %.2f vs stop %.2f (x%.1f)  best %+.0f  crosses %d  %s"
              % (r["opened"][11:16], r["card"], "long " if r["side"] == 1 else "short", r["qty"], r["entry"], r["exit"],
                 r["pnl"], r["run_before"], r["stop_dist"], r["late_ratio"], r["best_usd"], r["vwap_crosses_60"],
                 " ".join(r["tags"])))
    if not a.no_save and rows:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        seen = set()
        if os.path.exists(OUT):
            with open(OUT) as f:
                seen = {(j["card"], j["opened"]) for j in map(json.loads, f) if j}
        with open(OUT, "a") as f:
            for r in rows:
                if (r["card"], r["opened"]) not in seen:
                    f.write(json.dumps(r) + "\n")
    # running tally across every reviewed day: what keeps going wrong
    allrows = []
    if os.path.exists(OUT):
        with open(OUT) as f:
            allrows = [json.loads(x) for x in f if x.strip()]
    if allrows:
        print("Running tally (%d trades, %d days):" % (len(allrows), len({r["day"] for r in allrows})))
        for tag in ("LATE", "CHOP", "GAVE_BACK", "NO_ROOM"):
            sub = [r for r in allrows if tag in r["tags"]]
            if sub:
                print("  %-9s %3d trades, won %3.0f%%, total %+.2f" % (
                    tag, len(sub), 100.0 * sum(1 for r in sub if r["pnl"] > 0) / len(sub), sum(r["pnl"] for r in sub)))
        rest = [r for r in allrows if not set(r["tags"]) & {"LATE", "CHOP", "GAVE_BACK", "NO_ROOM"}]
        if rest:
            print("  %-9s %3d trades, won %3.0f%%, total %+.2f" % (
                "clean", len(rest), 100.0 * sum(1 for r in rest if r["pnl"] > 0) / len(rest), sum(r["pnl"] for r in rest)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
