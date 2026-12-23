"""NEWS JUDGE v1: the desk's calls on news, and a price shock alarm (shadow, info only).
Major, Wed 23 Dec 2026: "act if they're according to what you believe is going to change ... it's a process of
learning. Most newses are not going to change the direction, but many, especially if they're political and it
affects the economy, might change the direction ... I want you to monitor that so we know if there's a sudden
downtrend or a burst where the market collapses."

Two parts, both information only (no orders, no account calls, no card or gate change):
1. CALLS. For each headline the desk reads, it writes ONE call before the move is known:
     DOWN (could push QQQ down now), UP (could push QQQ up now) or NONE (will not change the direction),
   with a strength 1..3 and a one-line reason. `score` later measures QQQ 5, 15, 30 and 60 minutes after each
   call (1-minute bars from the desk cache, close of the bar the call was made in = start) and shows how often
   the desk was right. That is the learning: calls are never edited after the fact.
2. SHOCK ALARM. Every 60 s it reads QQQ 1-minute bars (IEX) and prints one line when QQQ moves fast:
     SHOCK if |move over the last 5 bars| >= 0.50%  or  |move over the last 15 bars| >= 0.80%
   (close of the last bar vs the close 5 or 15 bars earlier). One line per direction per 15 minutes.
   Thresholds are pre-registered here; a change is a new version.
Acting on a call (exit or entry) is never done by this file. On the desk, exits and entries are made by the
window that owns the account, on Jose's or Major's own words or a pre-registered card version.

Commands (repo root; live reads need APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder
ALPACA_KEYS_VIA_PROXY=1):
  python3 research/news_judge.py call --at HH:MM --call DOWN|UP|NONE --strength 1..3 --headline "..." --why "..."
  python3 research/news_judge.py shock            (loop until 16:00 ET)
  python3 research/news_judge.py score
Files (outside git): trader/desk/learn/news_calls.jsonl, trader/desk/learn/news_shocks.jsonl
"""
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trader-desk"))
import desk_data  # noqa: E402

VERSION = "news-judge-v1"
NY = ZoneInfo("America/New_York")
LEARN = os.path.join("trader", "desk", "learn")
CALLS = os.path.join(LEARN, "news_calls.jsonl")
SHOCKS = os.path.join(LEARN, "news_shocks.jsonl")
CACHE = os.path.join("trader", "desk", "cache", "60", "QQQ")
FAST_BARS, FAST_PCT, SLOW_BARS, SLOW_PCT, QUIET_MIN = 5, 0.50, 15, 0.80, 15
HORIZONS = (5, 15, 30, 60)


def arg(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def add(path, row):
    os.makedirs(LEARN, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")


def bars_today(day):
    rows = desk_data.alpaca_bars(["QQQ"], day, day, seconds=60, feed="iex").get("QQQ", [])
    return [b for b in rows if dt.time(9, 30) <= dt.datetime.fromtimestamp(b["t"], NY).time() < dt.time(16, 0)]


def cmd_call(args):
    now = dt.datetime.now(NY)
    c = arg(args, "--call", "").upper()
    if c not in ("DOWN", "UP", "NONE"):
        raise SystemExit("--call must be DOWN, UP or NONE")
    row = {"version": VERSION, "day": now.date().isoformat(), "at": arg(args, "--at", now.strftime("%H:%M")),
           "written": now.isoformat(timespec="seconds"), "call": c, "strength": int(arg(args, "--strength", "1")),
           "headline": arg(args, "--headline", ""), "why": arg(args, "--why", "")}
    add(CALLS, row)
    print("call saved: %s %s %s (%d) %s" % (row["day"], row["at"], c, row["strength"], row["headline"][:90]))


def cmd_shock(_args):
    day = dt.datetime.now(NY).date()
    last_sent = {}
    print("SHOCK WATCH %s: |5-bar move| >= %.2f%% or |15-bar move| >= %.2f%%, every 60 s until 16:00 ET" % (
        day, FAST_PCT, SLOW_PCT), flush=True)
    while dt.datetime.now(NY).time() < dt.time(16, 0):
        try:
            b = bars_today(day)
            if len(b) > SLOW_BARS:
                c = b[-1]["c"]
                f = 100.0 * (c / b[-1 - FAST_BARS]["c"] - 1)
                s = 100.0 * (c / b[-1 - SLOW_BARS]["c"] - 1)
                hit = abs(f) >= FAST_PCT or abs(s) >= SLOW_PCT
                side = "DOWN" if (f if abs(f) >= FAST_PCT else s) < 0 else "UP"
                t = dt.datetime.fromtimestamp(b[-1]["t"], NY)
                if hit and (side not in last_sent or (t - last_sent[side]).total_seconds() >= QUIET_MIN * 60):
                    last_sent[side] = t
                    row = {"version": VERSION, "day": day.isoformat(), "bar": t.strftime("%H:%M"), "side": side,
                           "px": c, "move5_pct": round(f, 3), "move15_pct": round(s, 3)}
                    add(SHOCKS, row)
                    print("SHOCK %s %s ET: QQQ %.2f, %+.2f%% in 5 min, %+.2f%% in 15 min" % (
                        side, row["bar"], c, f, s), flush=True)
        except Exception as e:  # keep watching; show the exact error
            print("SHOCK READ FAILED %s: %r" % (dt.datetime.now(NY).strftime("%H:%M:%S"), e), flush=True)
        time.sleep(60)
    print("SHOCK WATCH stopped at 16:00 ET", flush=True)


def load_day(day):
    p = os.path.join(CACHE, day + ".json")
    return json.load(open(p)) if os.path.exists(p) else None


def cmd_score(_args):
    calls = [json.loads(l) for l in open(CALLS)] if os.path.exists(CALLS) else []
    groups = {}
    print("%-10s %5s %-4s %s  %s" % ("day", "at", "call", " ".join("%7s" % ("%dm" % h) for h in HORIZONS),
                                     "headline"))
    for c in calls:
        bars = load_day(c["day"])
        if not bars:
            print("%s %s %-4s (no bars in the cache yet) %s" % (c["day"], c["at"], c["call"], c["headline"][:60]))
            continue
        hh, mm = map(int, c["at"].split(":"))
        idx = [i for i, b in enumerate(bars) if dt.datetime.fromtimestamp(b["t"], NY).time() <= dt.time(hh, mm)]
        if not idx:
            continue
        i0 = idx[-1]
        p0 = bars[i0]["c"]
        moves = []
        for h in HORIZONS:
            moves.append(100.0 * (bars[i0 + h]["c"] / p0 - 1) if i0 + h < len(bars) else None)
        print("%s %s %-4s %s  %s" % (c["day"], c["at"], c["call"],
                                     " ".join("%+6.2f%%" % m if m is not None else "      -" for m in moves),
                                     c["headline"][:60]))
        groups.setdefault(c["call"], []).append(moves)
    for k, rows in sorted(groups.items()):
        parts = []
        for j, h in enumerate(HORIZONS):
            v = [r[j] for r in rows if r[j] is not None]
            if not v:
                continue
            if k == "NONE":
                parts.append("%dm avg |move| %.2f%%" % (h, sum(abs(x) for x in v) / len(v)))
            else:
                right = sum(1 for x in v if (x < 0 if k == "DOWN" else x > 0))
                parts.append("%dm right %d/%d" % (h, right, len(v)))
        print("%s calls: %d. %s" % (k, len(rows), "; ".join(parts)))
    print("Info only. Under 30 calls of a kind: too few to judge.")


def main(argv):
    cmds = {"call": cmd_call, "shock": cmd_shock, "score": cmd_score}
    if not argv or argv[0] not in cmds:
        print(__doc__)
        return 2
    cmds[argv[0]](argv[1:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
