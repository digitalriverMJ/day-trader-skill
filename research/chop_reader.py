"""MARKET READER (chop reader v1): is the market a rough sea or a calm sea with a current right now? (shadow, info only)
Jose, Wed 23 Dec 2026: "I need you to start learning to read if it's a choppy market, if it's a good market to trade",
and "feeding data from all the windows into the brain".

What it is: every 30 minutes (10:00 .. 15:30 New York) it reads the QQQ 1-minute bars known at that moment and writes
ONE label to trader/desk/learn/chop_reads.jsonl. Each night `score` joins those labels with every window's real paper
trades in the trade table (trader/desk/learn/trade_table.jsonl) and shows which label the money was made or lost in.
It places no orders, calls no account, changes no card, gate or schedule. It is a shadow measurement, never a filter.
Earlier real-time chop detectors (batches 116, 130, 132) did not pass on 10 years of data, so this reader is scored
FORWARD on our own live trades before anyone may ask for it to become a filter (that would be a new card version,
pre-registered, for Jose and Major).

THE RULE (pre-registered: written and committed before any trade was scored with it; a change is a new version):
  Bars: QQQ regular-session 1-minute bars, 09:30 onward, only bars that ENDED before the read time.
  Window: the last 60 bars (fewer after the open: all bars since 09:30; under 20 bars: no read).
  eff60   = |last close - close 60 bars earlier (or the first open)| / sum of |close-to-close changes| in the window.
            1 = a straight line, 0 = went nowhere.
  x60     = VWAP crosses in the window: each bar's close vs the session VWAP through that bar; the first side is not
            a cross; a bar on the other side from the last counted side is a cross (batch 116's count).
  rng_x   = (session high - session low so far) / median of the same, at the same minute, over the 60 previous
            sessions in the desk cache (fewer than 20 sessions: blank). Recorded, not used in the label.
  LABEL:
    ROUGH   ("rough sea": zig-zag inside a range)   if eff60 <= 0.15 or x60 >= 6
    CURRENT ("calm sea with a current": one way)    if eff60 >= 0.35 and x60 <= 2   (direction: up or down)
    MIXED                                          otherwise
SCORING: each trade takes the LAST read at or before its entry time on the same day (no read yet: label PRE-10:00).
  Rows per label: trades, $, average R, share won. Under 30 trades a group is "too few to judge".
  Reads from `backfill` (days already traded, replayed from the cache) are kind "replay"; reads made live are kind
  "live". They are shown apart; only live reads count as the forward test.

Commands (run from the repo root):
  python3 research/chop_reader.py read [--date YYYY-MM-DD --at HH:MM]   one read now (live) or a replay read
  python3 research/chop_reader.py loop                                 live reads at each :00 and :30 until 15:30
  python3 research/chop_reader.py backfill --from YYYY-MM-DD --to YYYY-MM-DD
  python3 research/chop_reader.py score
Needs APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder ALPACA_KEYS_VIA_PROXY=1 for live reads (IEX feed).
"""
import datetime as dt
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trader-desk"))
import desk_data  # noqa: E402

VERSION = "chop-reader-v1"
LEARN = os.path.join("trader", "desk", "learn")
READS = os.path.join(LEARN, "chop_reads.jsonl")
TABLE = os.path.join(LEARN, "trade_table.jsonl")
CACHE = os.path.join("trader", "desk", "cache", "60", "QQQ")
READ_TIMES = [dt.time(h, m) for h in range(10, 16) for m in (0, 30)]
EFF_ROUGH, X_ROUGH, EFF_CURRENT, X_CURRENT = 0.15, 6, 0.35, 2
WORDS = {"ROUGH": "rough sea (zig-zag inside a range)", "CURRENT": "calm sea with a current",
         "MIXED": "mixed", "NONE": "no read (too few bars)"}

try:
    from zoneinfo import ZoneInfo
    NY = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover
    NY = None


def ny(ts):
    return dt.datetime.fromtimestamp(ts, NY)


def load_day(day):
    p = os.path.join(CACHE, day.isoformat() + ".json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def cached_days():
    out = []
    for n in sorted(os.listdir(CACHE)) if os.path.isdir(CACHE) else []:
        if n.endswith(".json") and not n.startswith("_"):
            out.append(dt.date.fromisoformat(n[:-5]))
    return out


def live_bars(day):
    rows = desk_data.alpaca_bars(["QQQ"], day, day, seconds=60, feed="iex").get("QQQ", [])
    return [b for b in rows if dt.time(9, 30) <= ny(b["t"]).time() < dt.time(16, 0)]


def known(bars, day, at):
    """Bars that ended before `at` (a 1-minute bar stamped t ends at t + 60 s)."""
    cut = dt.datetime.combine(day, at, NY).timestamp()
    return [b for b in bars if b["t"] + 60 <= cut and ny(b["t"]).time() >= dt.time(9, 30)]


def vwap_crosses(bars):
    pv = vol = 0.0
    sides = []
    for b in bars:
        typ = (b["h"] + b["l"] + b["c"]) / 3.0
        pv += typ * b["v"]
        vol += b["v"]
        vw = pv / vol if vol else b["c"]
        sides.append(1 if b["c"] > vw else (-1 if b["c"] < vw else 0))
    return sides


def range_so_far(bars):
    return max(b["h"] for b in bars) - min(b["l"] for b in bars)


def rng_median(day, at, n_minutes):
    prev = [d for d in cached_days() if d < day][-60:]
    vals = []
    for d in prev:
        b = load_day(d) or []
        b = [x for x in b if ny(x["t"]).time() >= dt.time(9, 30)][:n_minutes]
        if len(b) == n_minutes:
            vals.append(range_so_far(b))
    return statistics.median(vals) if len(vals) >= 20 else None


def read_at(bars, day, at, kind):
    k = known(bars, day, at)
    row = {"version": VERSION, "kind": kind, "day": day.isoformat(), "at": at.strftime("%H:%M"), "bars": len(k)}
    if len(k) < 20:
        row.update(label="NONE")
        return row
    w = k[-60:]
    first = w[0]["o"] if len(k) <= 60 else k[-61]["c"]
    path = sum(abs(w[i]["c"] - (w[i - 1]["c"] if i else first)) for i in range(len(w)))
    eff = abs(w[-1]["c"] - first) / path if path else 0.0
    sides = vwap_crosses(k)[-len(w):]
    x, last = 0, 0
    for s in sides:
        if s == 0:
            continue
        if last and s != last:
            x += 1
        last = s
    med = rng_median(day, at, len(k))
    rng = range_so_far(k)
    if eff <= EFF_ROUGH or x >= X_ROUGH:
        lab = "ROUGH"
    elif eff >= EFF_CURRENT and x <= X_CURRENT:
        lab = "CURRENT"
    else:
        lab = "MIXED"
    row.update(label=lab, eff60=round(eff, 3), x60=x, rng=round(rng, 2),
               rng_x=(round(rng / med, 2) if med else None), price=w[-1]["c"],
               drift=("up" if w[-1]["c"] > first else "down"))
    return row


def append(row):
    os.makedirs(LEARN, exist_ok=True)
    old = []
    if os.path.exists(READS):
        with open(READS) as f:
            old = [json.loads(l) for l in f if l.strip()]
    key = (row["kind"], row["day"], row["at"], row["version"])
    old = [r for r in old if (r["kind"], r["day"], r["at"], r["version"]) != key]
    old.append(row)
    old.sort(key=lambda r: (r["day"], r["at"], r["kind"]))
    with open(READS, "w") as f:
        for r in old:
            f.write(json.dumps(r, sort_keys=True) + "\n")


def say(row):
    if row["label"] == "NONE":
        return "%s %s: no read (%d bars)" % (row["day"], row["at"], row["bars"])
    lab = WORDS[row["label"]] + (" " + row["drift"] if row["label"] == "CURRENT" else "")
    return ("%s %s QQQ %.2f: %s | straightness %.2f (1 = straight line), VWAP crosses %d in the last hour, "
            "range so far %.2f%s [%s]") % (row["day"], row["at"], row["price"], lab.upper(), row["eff60"],
                                          row["x60"], row["rng"],
                                          (" = %.2f x normal" % row["rng_x"]) if row["rng_x"] else "", row["kind"])


def cmd_read(args):
    day = dt.date.fromisoformat(args[args.index("--date") + 1]) if "--date" in args else dt.datetime.now(NY).date()
    if "--at" in args:
        h, m = args[args.index("--at") + 1].split(":")
        at, kind = dt.time(int(h), int(m)), "replay"
        bars = load_day(day) or []
    else:
        now = dt.datetime.now(NY)
        at = now.time().replace(second=0, microsecond=0)
        kind = "live" if at in READ_TIMES else "live-adhoc"  # ad-hoc reads are shown, never scored
        bars = live_bars(day)
    row = read_at(bars, day, at, kind)
    append(row)
    print(say(row))


def cmd_loop(_args):
    day = dt.datetime.now(NY).date()
    for at in READ_TIMES:
        target = dt.datetime.combine(day, at, NY) + dt.timedelta(seconds=5)
        wait = (target - dt.datetime.now(NY)).total_seconds()
        if wait < -120:
            continue
        if wait > 0:
            time.sleep(wait)
        try:
            row = read_at(live_bars(day), day, at, "live")
            append(row)
            print(say(row), flush=True)
        except Exception as e:  # keep reading; report the exact error
            print("%s %s READ FAILED: %r" % (day, at.strftime("%H:%M"), e), flush=True)


def cmd_backfill(args):
    a = dt.date.fromisoformat(args[args.index("--from") + 1])
    b = dt.date.fromisoformat(args[args.index("--to") + 1])
    n = 0
    for d in cached_days():
        if a <= d <= b:
            bars = load_day(d) or []
            for at in READ_TIMES:
                append(read_at(bars, d, at, "replay"))
                n += 1
    print("backfill: %d replay reads written to %s" % (n, READS))


def cmd_score(_args):
    reads = [json.loads(l) for l in open(READS)] if os.path.exists(READS) else []
    trades = [json.loads(l) for l in open(TABLE)] if os.path.exists(TABLE) else []
    for kind in ("live", "replay"):
        byday = {}
        for r in reads:
            if r["kind"] == kind:
                byday.setdefault(r["day"], []).append(r)
        groups, per_win = {}, {}
        for t in trades:
            rs = byday.get(t.get("day"))
            if not rs:
                continue
            hhmm = t["opened"][11:16]
            lab = "PRE-10:00"
            for r in sorted(rs, key=lambda r: r["at"]):
                if r["at"] <= hhmm:
                    lab = r["label"] + ((" " + r.get("drift", "")) if r["label"] == "CURRENT" else "")
            g = groups.setdefault(lab, [])
            g.append(t)
            per_win.setdefault((lab, t["window"]), []).append(t)
        if not groups:
            print("%s reads: none joined to trades yet" % kind)
            continue
        days = sorted(byday)
        print("== %s reads (%s .. %s, %d days) joined to the trade table, all windows" % (kind, days[0], days[-1],
                                                                                         len(days)))
        print("%-14s %6s %10s %8s %7s" % ("market read", "trades", "$", "avg R", "won"))
        for lab in sorted(groups):
            g = groups[lab]
            usd = sum(float(x.get("pnl_usd") or 0) for x in g)
            rr = [float(x["R"]) for x in g if x.get("R") is not None]
            won = sum(1 for x in g if float(x.get("pnl_usd") or 0) > 0)
            print("%-14s %6d %+10.2f %+8.3f %6.0f%%%s" % (lab, len(g), usd, statistics.mean(rr) if rr else 0,
                                                       100.0 * won / len(g),
                                                       "   (too few to judge, under 30)" if len(g) < 30 else ""))
        print("  by window:")
        for (lab, w) in sorted(per_win):
            g = per_win[(lab, w)]
            print("    %-14s %-3s %4d trades %+9.2f $" % (lab, w, len(g),
                                                        sum(float(x.get("pnl_usd") or 0) for x in g)))
    print("Shadow measurement only: nothing is blocked or changed. A filter would be a new pre-registered card "
          "version for Jose and Major.")


def main(argv):
    cmds = {"read": cmd_read, "loop": cmd_loop, "backfill": cmd_backfill, "score": cmd_score}
    if not argv or argv[0] not in cmds:
        print(__doc__)
        return 2
    cmds[argv[0]](argv[1:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
