#!/usr/bin/env python3
"""Hand log: Jose's own choppy-day trades, scored like any card (Jose, Thu 17 Dec 2026 ~21:30 ET: "set up the hand
log for choppy days"; earlier: "humans make money with instinct on choppy days").

Jose trades by hand on a PAPER account of his choice. This tool places NO order and reads no account. It writes
down the plan and the reason BEFORE the entry, then the fill and the exit he reports, and scores the result from
QQQ / TQQQ 1-minute bars (Alpaca SIP via the proxy) like the trade table does for the cards.

  python3 hand_log.py plan --symbol QQQ --side long|short --entry 650.20 --stop 649.40 --qty 100 \
      --tag FADE_LOW --reason "third push into the low failed, fading" [--target 651.50] [--account PA31UCWGG]
        Writes the plan with the time now (New York) and the SEA at that moment: the last 60 minutes'
        straightness (1 = straight line), swings of 0.3%+ and whether price is boxed (no new high or low in the
        last 15 minutes). Prints the plan id. The plan must be logged BEFORE the entry; a plan logged after the
        fill time is kept and tagged LATE_LOG (never counted in the score).
  python3 hand_log.py fill --id H3 --price 650.18 [--time 10:42] [--qty 100]
  python3 hand_log.py exit --id H3 --price 651.10 [--time 11:05] --why "target" | "stop" | "felt it turn" ...
        Closes the trade: P&L, R (vs the planned stop), MAE / MFE from the bars, and adds one row to the trade
        table (window HAND, card hand-chop-jose) so the analyst, the weekly checks and the daily report see it.
  python3 hand_log.py cancel --id H3 --why "never filled"
  python3 hand_log.py status          open plans and trades
  python3 hand_log.py score           results: all, by tag, by day type, by sea at entry; t after 30 trades

Tags (pick one; free text goes in --reason): FADE_HIGH, FADE_LOW, FAILED_BREAKOUT_UP, FAILED_BREAKOUT_DOWN,
RANGE_BREAK_UP, RANGE_BREAK_DOWN, VWAP_FADE, OTHER.
Files (out of git): trader/desk/learn/hand_log.jsonl (append-only, hash-chained; --verify).
"""
import argparse
import datetime
import hashlib
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk_core as core  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "trader", "desk", "learn", "hand_log.jsonl")
LABELS = os.path.join(ROOT, "trader", "research", "day_labels.csv")
TAGS = ("FADE_HIGH", "FADE_LOW", "FAILED_BREAKOUT_UP", "FAILED_BREAKOUT_DOWN", "RANGE_BREAK_UP", "RANGE_BREAK_DOWN",
        "VWAP_FADE", "OTHER")
CARD = "hand-chop-jose"
GENESIS = "0" * 64
TOO_FEW = 30


# ---------------------------------------------------------------- the file

def read():
    out = []
    if os.path.exists(LOG):
        with open(LOG) as f:
            for line in f:
                if line.strip():
                    out.append(json.loads(line))
    return out


def _hash(prev, rec):
    body = json.dumps({k: v for k, v in rec.items() if k != "chain"}, sort_keys=True)
    return hashlib.sha256((prev + body).encode()).hexdigest()


def add(rec):
    rows = read()
    prev = rows[-1]["chain"] if rows else GENESIS
    rec["logged"] = core.now_ny().strftime("%Y-%m-%dT%H:%M:%S")
    rec["chain"] = _hash(prev, rec)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return rec


def verify():
    prev = GENESIS
    for i, r in enumerate(read()):
        if r.get("chain") != _hash(prev, r):
            print("BROKEN at line %d" % (i + 1))
            return 1
        prev = r["chain"]
    print("hand log: %d lines, chain intact" % len(read()))
    return 0


def trades():
    """{id: merged state} from the event lines."""
    st = {}
    for r in read():
        k = r["id"]
        if r["kind"] == "plan":
            st[k] = dict(r)
            st[k]["state"] = "planned"
        elif k in st:
            st[k].update({x: v for x, v in r.items() if x not in ("kind", "chain", "logged", "id")})
            st[k]["state"] = {"fill": "open", "exit": "closed", "cancel": "cancelled"}[r["kind"]]
            st[k][r["kind"] + "_logged"] = r["logged"]
    return st


# ---------------------------------------------------------------- bars and the sea

def day_bars(symbol, day):
    import desk_data as data
    b = data.alpaca_bars([symbol], day, day, 60).get(symbol, [])
    return core.regular(b, day)


def minute(ts):
    t = core.ny_of_ts(ts)
    return t.hour * 60 + t.minute


def sea_at(bars, hhmm):
    """Straightness, swings of 0.3%+ and boxed, over the 60 minutes before hhmm (bars that already closed)."""
    m = int(hhmm[:2]) * 60 + int(hhmm[3:])
    w = [b for b in bars if m - 60 <= minute(b["t"]) < m]
    if len(w) < 15:
        return {"note": "under 15 minutes of bars before the plan"}
    cl = [b["c"] for b in w]
    path = sum(abs(cl[i] - cl[i - 1]) for i in range(1, len(cl))) or 1e-9
    er = abs(cl[-1] - cl[0]) / path
    n, d, hi, lo = 0, 0, cl[0], cl[0]
    for p in cl[1:]:
        hi, lo = max(hi, p), min(lo, p)
        if d != -1 and p <= hi * 0.997:
            n, d, hi, lo = n + 1, -1, p, p
        elif d != 1 and p >= lo * 1.003:
            n, d, hi, lo = n + 1, 1, p, p
    H, L = max(b["h"] for b in w), min(b["l"] for b in w)
    last15 = w[-15:]
    boxed = max(b["h"] for b in last15) < H and min(b["l"] for b in last15) > L
    rough = er < 0.10 and n >= 2
    return {"straightness": round(er, 3), "swings_0_3pct": n, "boxed": boxed, "window_min": len(w),
            "sea": "ROUGH" if rough else ("CALM_CURRENT" if er >= 0.25 else "MIXED")}


def day_label(day):
    if not os.path.exists(LABELS):
        return None
    import csv
    for r in csv.DictReader(open(LABELS)):
        if r["date"] == day:
            if r.get("CHOP") == "1":
                return "CHOP"
            return "TREND" if r.get("T2") in ("1", "-1") else "MIXED"
    return None


# ---------------------------------------------------------------- commands

def cmd_plan(a):
    if a.tag not in TAGS:
        raise SystemExit("refused: --tag must be one of %s" % ", ".join(TAGS))
    side = 1 if a.side == "long" else -1
    if (a.stop - a.entry) * side >= 0:
        raise SystemExit("refused: the stop must be below the entry for a long, above it for a short")
    now = core.now_ny()
    n = sum(1 for r in read() if r["kind"] == "plan") + 1
    rec = {"kind": "plan", "id": "H%d" % n, "day": now.date().isoformat(), "time": now.strftime("%H:%M"),
           "symbol": a.symbol.upper(), "side": side, "entry_plan": a.entry, "stop": a.stop, "target": a.target,
           "qty": a.qty, "risk_usd": round(abs(a.entry - a.stop) * a.qty, 2), "tag": a.tag, "reason": a.reason,
           "account": a.account}
    try:
        rec["sea"] = sea_at(day_bars(rec["symbol"], now.date()), rec["time"])
    except Exception as e:  # the plan is kept even if the bars cannot be read
        rec["sea"] = {"note": "bars not read: %s" % e}
    add(rec)
    print("%s logged %s %s %s %d @ %.2f stop %.2f (risk $%.2f) tag %s | sea: %s" % (
        rec["id"], rec["time"], rec["symbol"], a.side, a.qty, a.entry, a.stop, rec["risk_usd"], a.tag,
        rec["sea"].get("sea", rec["sea"].get("note"))))


def _get(i):
    st = trades()
    if i not in st:
        raise SystemExit("refused: no plan %s" % i)
    return st[i]


def cmd_fill(a):
    t = _get(a.id)
    if t["state"] != "planned":
        raise SystemExit("refused: %s is %s" % (a.id, t["state"]))
    tm = a.time or core.now_ny().strftime("%H:%M")
    late = tm < t["time"]
    add({"kind": "fill", "id": a.id, "fill": a.price, "fill_time": tm, "qty": a.qty or t["qty"],
         "late_log": late})
    print("%s filled %.2f at %s%s" % (a.id, a.price, tm, "  LATE_LOG: the plan was written after the fill, "
                                      "kept but never counted" if late else ""))


def cmd_exit(a):
    t = _get(a.id)
    if t["state"] != "open":
        raise SystemExit("refused: %s is %s (fill it first)" % (a.id, t["state"]))
    tm = a.time or core.now_ny().strftime("%H:%M")
    side, qty, fill = t["side"], t["qty"], t["fill"]
    pnl = round((a.price - fill) * side * qty, 2)
    risk = abs(fill - t["stop"]) * qty or 1e-9
    rec = {"kind": "exit", "id": a.id, "exit": a.price, "exit_time": tm, "why": a.why, "pnl_usd": pnl,
           "R": round(pnl / risk, 3)}
    try:
        b = day_bars(t["symbol"], datetime.date.fromisoformat(t["day"]))
        m0, m1 = int(t["fill_time"][:2]) * 60 + int(t["fill_time"][3:]), int(tm[:2]) * 60 + int(tm[3:])
        w = [x for x in b if m0 <= minute(x["t"]) <= m1]
        if w:
            best = max(x["h"] for x in w) if side == 1 else min(x["l"] for x in w)
            worst = min(x["l"] for x in w) if side == 1 else max(x["h"] for x in w)
            rec["mfe_usd"] = round(max(0.0, (best - fill) * side * qty), 2)
            rec["mae_usd"] = round(max(0.0, (fill - worst) * side * qty), 2)
            rec["mfe_R"] = round(rec["mfe_usd"] / risk, 3)
            rec["mae_R"] = round(rec["mae_usd"] / risk, 3)
    except Exception as e:
        rec["bars_note"] = "bars not read: %s" % e
    add(rec)
    t = _get(a.id)
    print("%s closed %.2f at %s: %+.2f $, %+.2f R (%s)" % (a.id, a.price, tm, pnl, rec["R"], a.why))
    if not t.get("late_log"):
        to_trade_table(t)


def to_trade_table(t):
    import trade_table as tt
    lab = day_label(t["day"])
    sea = t.get("sea") or {}
    tags = ["HAND", "TAG_" + t["tag"], "SEA_" + sea.get("sea", "UNKNOWN")]
    tags.append("WIN" if t["pnl_usd"] > 0 else "LOSS")
    m = int(t["fill_time"][:2]) * 60 + int(t["fill_time"][3:]) - 570
    row = {"trade_id": "HAND|%s|%s|%s|%s" % (t["day"], t["symbol"], t["id"], t["fill_time"]), "window": "HAND",
           "account": t.get("account"), "card": CARD, "line": CARD, "source": "paper", "symbol": t["symbol"],
           "day": t["day"], "side": t["side"], "qty": t["qty"], "entry_px": t["fill"], "exit_px": t["exit"],
           "stop_px": t["stop"], "planned_risk_usd": t["risk_usd"],
           "fill_risk_usd": round(abs(t["fill"] - t["stop"]) * t["qty"], 2), "pnl_usd": t["pnl_usd"], "R": t["R"],
           "mfe_usd": t.get("mfe_usd"), "mae_usd": t.get("mae_usd"), "mfe_R": t.get("mfe_R"), "mae_R": t.get("mae_R"),
           "exit_why": t["why"], "exit_code": "MANUAL", "min_since_open": m, "tags": tags,
           "hand_reason": t["reason"], "hand_tag": t["tag"], "sea_at_plan": sea, "day_label": lab,
           "opened": "%sT%s" % (t["day"], t["fill_time"]), "closed": "%sT%s" % (t["day"], t["exit_time"])}
    new, total = tt.append([row])
    print("trade table: %s (now %d rows)" % ("added" if new else "already there", total))


def cmd_cancel(a):
    t = _get(a.id)
    if t["state"] not in ("planned", "open"):
        raise SystemExit("refused: %s is %s" % (a.id, t["state"]))
    add({"kind": "cancel", "id": a.id, "why": a.why})
    print("%s cancelled (%s); kept in the log" % (a.id, a.why))


def cmd_status(_a):
    st = trades()
    live = [t for t in st.values() if t["state"] in ("planned", "open")]
    print("hand log: %d plans, %d open or planned" % (len(st), len(live)))
    for t in live:
        print("  %s %s %s %s %s qty %s stop %.2f tag %s (%s)" % (t["id"], t["day"], t["time"], t["symbol"],
                                                              "long" if t["side"] == 1 else "short", t["qty"],
                                                              t["stop"], t["tag"], t["state"]))


def _line(name, xs):
    if not xs:
        return "  %-26s none" % name
    rs = [t["R"] for t in xs]
    t_ = (statistics.mean(rs) / (statistics.stdev(rs) / len(rs) ** 0.5)) if len(rs) > 2 and statistics.stdev(rs) else 0
    return "  %-26s n %3d  $ %+9.2f  avg R %+.2f  won %3.0f%%  t %+.2f%s" % (
        name, len(xs), sum(t["pnl_usd"] for t in xs), statistics.mean(rs), 100.0 * sum(r > 0 for r in rs) / len(rs),
        t_, "  (too few to judge)" if len(xs) < TOO_FEW else "")


def cmd_score(_a):
    done = [t for t in trades().values() if t["state"] == "closed" and not t.get("late_log")]
    late = [t for t in trades().values() if t["state"] == "closed" and t.get("late_log")]
    print("HAND TRADES (Jose), closed and logged before the entry: %d   (late logs kept, not counted: %d)" % (
        len(done), len(late)))
    print(_line("all", done))
    for key, name in (("tag", "tag"),):
        for v in sorted({t[key] for t in done}):
            print(_line("%s %s" % (name, v), [t for t in done if t[key] == v]))
    for v in ("ROUGH", "MIXED", "CALM_CURRENT"):
        xs = [t for t in done if (t.get("sea") or {}).get("sea") == v]
        if xs:
            print(_line("sea at plan %s" % v, xs))
    for v in ("CHOP", "TREND", "MIXED", None):
        xs = [t for t in done if day_label(t["day"]) == v]
        if xs:
            print(_line("day %s" % (v or "not labelled yet"), xs))
    print("Judged only after %d trades; the bar is the desk's: t >= 3 and positive in each half of the record." % TOO_FEW)


def main(argv=None):
    p = argparse.ArgumentParser(description="Jose's hand log for choppy days. Places no orders.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan")
    s.add_argument("--symbol", default="QQQ", choices=["QQQ", "TQQQ", "qqq", "tqqq"])
    s.add_argument("--side", required=True, choices=["long", "short"])
    s.add_argument("--entry", type=float, required=True)
    s.add_argument("--stop", type=float, required=True)
    s.add_argument("--target", type=float)
    s.add_argument("--qty", type=int, required=True)
    s.add_argument("--tag", required=True)
    s.add_argument("--reason", required=True)
    s.add_argument("--account")
    s = sub.add_parser("fill")
    s.add_argument("--id", required=True)
    s.add_argument("--price", type=float, required=True)
    s.add_argument("--time")
    s.add_argument("--qty", type=int)
    s = sub.add_parser("exit")
    s.add_argument("--id", required=True)
    s.add_argument("--price", type=float, required=True)
    s.add_argument("--time")
    s.add_argument("--why", required=True)
    s = sub.add_parser("cancel")
    s.add_argument("--id", required=True)
    s.add_argument("--why", required=True)
    sub.add_parser("status")
    sub.add_parser("score")
    sub.add_parser("verify")
    a = p.parse_args(argv)
    return {"plan": cmd_plan, "fill": cmd_fill, "exit": cmd_exit, "cancel": cmd_cancel, "status": cmd_status,
            "score": cmd_score, "verify": lambda _a: verify()}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
