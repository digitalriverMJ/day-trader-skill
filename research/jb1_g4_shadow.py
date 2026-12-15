"""JB-1 with vs without the G4 day-direction gate: daily comparison replay (shadow, not a trade).

Jose, Tue 15 Dec 2026 ~16:50 ET: "Test g4 run on jb1". From Wed 16 Dec 2026 G4 is also in the live JB-1 gate
(JB-1 v7, trader-desk/desk.py JB1_G4_FROM, card research/cards/jb1-v7-g4.json). This tool is the daily COMPARISON
of that rule, pre-registered in research/cards/jb1-g4-compare-v1.json: the same day replayed twice, JB-1 without G4
(ALL) and JB-1 with G4 (G4), plus a tag on each real JB-1 paper trade.

It places NO orders and makes no broker order or account call. Only market-data GETs (QQQ 1-minute bars from
Alpaca's data API, SIP feed, IEX if SIP is refused; the feed used is printed and stored). It does not change
desk.py, trail_watch.py, research/jb1_bb.py, any card or any scheduled task.

G4 (exactly batch 137 / 138's code, run_batch137.RT.day_dir, imported): a JB-1 LONG is allowed only if the last
completed 1-minute close is above the day's 09:30 open AND above the session VWAP AND the last completed 5-minute
EMA50 (run_batch95.Trend, alpha 2/51, continuous across days, the F2 EMA) is above the one before it. Short the
mirror. The failing part (open / VWAP / EMA) is worked out here with the same reads and checked against day_dir.

REPLAY (as the research sim, batch 137's NEWBASE for JB-1):
  signals: run_batch109.jb_events (1-minute Bollinger(20, 2) close beyond the band with the middle band sloping the
    same way, entry at the next bar's open, stop middle band +/- 0.10 capped at 0.25%, no entry from 15:30);
  gate: NEWBASE's gate, run_batch115.live_gate (F2 on every line plus desk.card_filter as live) with JB-1 blocked
    while the XONLY chop read is on (run_batch116.make_gate), built from Alpaca bars of this day and about 45
    sessions before it (Trend, Lines, the chop averages warm up on them);
  exits and size: run_batch131.sim, mode P400, JB-1 ALONE (one JB-1 position at a time): $100 risk at the line's
    stop, +$400 take, at +$200 lock +$100 then trail 0.5%, flat at the open of the 15:54 minute, 1 cent a share a
    side, $750 day limit on new entries.
  The G4 run uses run_batch137.gated(that gate, RT, "G4"): G4 is read first, then the same gate.
REAL TRADES: JB-1's paper trades of the day from trader/desk/trail_log.jsonl (card v-qqq-jb1-bb, "add" then
  "closed" with a real exit price), each tagged allow / block by G4 at its entry minute (last completed bar = the
  minute before), with its real $ = side x (exit - entry) x qty, before costs.
OUTPUT: printed, and one JSON row per day in trader/desk/jb1_g4_shadow.jsonl (outside git), replacing any row for
  the same date. Every output says "shadow, not a trade".

Usage (keys are never printed or stored; the proxy injects the real ones):
  APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder python3 research/jb1_g4_shadow.py eod [--date YYYY-MM-DD] [--no-save]
  python3 research/jb1_g4_shadow.py status
"""
import argparse
import bisect
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "trader-desk"))
import run_batch137 as b137  # noqa: E402
import desk_core as core  # noqa: E402
import desk_data as data  # noqa: E402

b131 = b137.b131
b95, b105, b106, b107, b109 = b137.b95, b137.b105, b137.b106, b137.b107, b137.b109
b115, b116 = b131.b115, b131.b116
NY = ZoneInfo("America/New_York")
JB1 = b137.JB1
MODE = "P400"
START = "2026-12-16"
JUDGE_DAYS = 20
HIST_CAL_DAYS = 70          # calendar days of history fetched before the day (about 45 sessions)
TRAIL_LOG = os.path.join(ROOT, "trader", "desk", "trail_log.jsonl")
OUT = os.path.join(ROOT, "trader", "desk", "jb1_g4_shadow.jsonl")
CARD = "research/cards/jb1-g4-compare-v1.json"
LABEL = "shadow, not a trade"
SIDEW = {1: "long", -1: "short"}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


# ---------------------------------------------------------------- data


def fetch_days(day):
    """({date: [bars t, m, o, h, l, c, v]} regular session as run_batch88.load, feed used, note)."""
    start = day - dt.timedelta(days=HIST_CAL_DAYS)
    note = ""
    try:
        got, feed = data.alpaca_bars(["QQQ"], start, day, 60, "sip"), "sip"
    except core.DeskError as e:
        note = "SIP refused (%s), IEX used" % e
        got, feed = data.alpaca_bars(["QQQ"], start, day, 60, "iex"), "iex"
    days = {}
    for r in got.get("QQQ") or []:
        t = dt.datetime.fromtimestamp(r["t"], NY)
        m = t.hour * 60 + t.minute
        if 570 <= m < 960:
            days.setdefault(t.date(), []).append({"t": r["t"], "m": m, "o": r["o"], "h": r["h"], "l": r["l"],
                                                  "c": r["c"], "v": r["v"] or 0})
    for d in days:
        days[d].sort(key=lambda x: x["t"])
    return days, feed, note


# ---------------------------------------------------------------- G4 with the failing part


def g4_parts(trend, d, E, side):
    """(list of failing parts, detail dict), read as run_batch137.RT.day_dir does."""
    T = trend.D.get(d)
    if T is None:
        return ["no data"], {}
    n = bisect.bisect_right(T["ts"], E - 60)
    k = bisect.bisect_right(trend.ema_end, E) - 1
    if not n or k < 1:
        return ["no data"], {}
    c, v, o0 = T["c"][n - 1], T["vw"][n - 1], T["o0"]
    e1, e0 = trend.ema[k], trend.ema[k - 1]
    fail = []
    if not (c > o0 if side > 0 else c < o0):
        fail.append("open")
    if not (c > v if side > 0 else c < v):
        fail.append("VWAP")
    if not (e1 > e0 if side > 0 else e1 < e0):
        fail.append("EMA")
    return fail, {"close": round(c, 4), "open": round(o0, 4), "vwap": round(v, 4), "ema50": round(e1, 4),
                  "ema50_before": round(e0, 4)}


# ---------------------------------------------------------------- real trades


def real_trades(day):
    """JB-1 paper trades opened on the day: [{opened, side, qty, entry, exit, why, sim}] (exit None if not closed)."""
    out, open_ = [], None
    try:
        f = open(TRAIL_LOG)
    except OSError:
        return out, "no trail log"
    with f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not str(e.get("t", "")).startswith(day.isoformat()):
                continue
            ev = e.get("event")
            if ev == "add" and e.get("card") == JB1:
                if open_ is not None:
                    out.append(open_)
                open_ = {"opened": e.get("opened") or e["t"], "side": int(e["side"]), "qty": int(e["qty"]),
                         "entry": float(e["entry"]), "exit": None, "why": None, "sim": bool(e.get("sim"))}
            elif open_ is not None and ev == "closed" and e.get("card") == JB1:
                if float(e.get("exit") or 0) > 0:
                    open_.update(exit=float(e["exit"]), why=e.get("why"))
                    out.append(open_)
                    open_ = None
            elif open_ is not None and ev == "take profit" and JB1 in (e.get("cards") or []) and e.get("price"):
                open_.update(exit=float(e["price"]), why="take profit (shared)")
                out.append(open_)
                open_ = None
    if open_ is not None:
        out.append(open_)
    return out, ""


# ---------------------------------------------------------------- the replay


def replay(day):
    days, feed, note = fetch_days(day)
    if day not in days:
        return {"error": "no QQQ regular-session bars on %s (weekend, holiday or not yet available)" % day}
    if b95.di.is_early_close(day):
        return {"error": "early close day: the research sim does not trade early closes, nothing replayed"}
    bars = days[day]
    prior = sorted(d for d in days if d < day)
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    F = next((i for i, b in enumerate(bars) if b["m"] >= 954), None)
    D = {"d": day, "B": bars, "TQ": None, "F": F if F is not None else len(bars), "n": len(bars), "ev": {},
         "chk": {}, "replay": F is None}
    b109.jb_events(D)
    b116.prep_chop(days, [D], trend)
    card = [c for c in b109.JB if c["cid"] == JB1][0]
    rt = b137.RT(trend, {})
    logs = {"ALL": [], "G4": []}
    rows = {"ALL": b131.sim([card], ngate, [D], MODE, logs["ALL"]),
            "G4": b131.sim([card], b137.gated(ngate, rt, "G4"), [D], MODE, logs["G4"])}
    sig = []
    mism = 0
    for g, side, stop in D["ev"]["jb1"]:
        e = g + 1
        E = bars[e]["t"]
        fail, det = g4_parts(trend, day, E, side)
        if (not fail) != rt.day_dir(D, E, side):
            mism += 1
        base_ok = ngate(card, D, E, side)
        r = G.reads(JB1, day, E, side)
        chop = bool(D["chop"]["XONLY"][b116.T_of(D, E) - 570])
        against = [n for n, v in (("F2", r["f"][1]), ("DAY", r["DAYr"]), ("OPEN", r["OPEN"])) if v == -side]
        if chop:
            against.append("chop read")
        s = {"time": hm(bars[e]["m"]), "signal_bar": hm(bars[g]["m"]), "side": side, "stop": round(stop, 4),
             "g4": "allow" if not fail else "block", "g4_fail": fail, "g4_reads": det,
             "desk_gate": "allow" if base_ok else "block", "desk_gate_against": against}
        for run in ("ALL", "G4"):
            t = next((x for x in logs[run] if x["e"] == e), None)
            if t is not None:
                s[run] = {"what": "entered", "qty": t["q"], "entry": round(t["P"], 4), "stop": round(t["S0"], 2),
                          "exit_time": hm(bars[t["j"]]["m"]), "exit": round(t["x"], 4), "why": t["why"],
                          "usd": round(t["pnl"], 2)}
                continue
            if run == "G4" and fail:
                what = "blocked by G4 (%s)" % ", ".join(fail)
            elif not base_ok:
                what = "blocked by desk gate"
            elif any(x["e"] < e <= x["j"] for x in logs[run]):
                what = "JB-1 already in a trade"
            else:
                what = "no entry (size or day limit)"
            s[run] = {"what": what}
        sig.append(s)
    tot = {run: {"trades": len(rows[run]), "usd": round(sum(r[3] for r in rows[run]), 2),
                 "won": sum(1 for r in rows[run] if r[3] > 0)} for run in ("ALL", "G4")}
    reals, rnote = real_trades(day)
    real = []
    for t in reals:
        ts = int(dt.datetime.fromisoformat(t["opened"]).timestamp())
        E = ts - ts % 60
        fail, det = g4_parts(trend, day, E, t["side"])
        usd = None if t["exit"] is None else round(t["side"] * (t["exit"] - t["entry"]) * t["qty"], 2)
        match = any(s["time"] == hm(dt.datetime.fromtimestamp(E, NY).hour * 60 + dt.datetime.fromtimestamp(E, NY).minute)
                    and s["side"] == t["side"] for s in sig)
        real.append({"time": t["opened"][11:19], "side": t["side"], "qty": t["qty"], "entry": round(t["entry"], 4),
                     "exit": t["exit"], "why": t["why"], "usd": usd, "sim_fill": t["sim"],
                     "g4": "allow" if not fail else "block", "g4_fail": fail, "replay_signal_same_minute": match})
    rk = [x for x in real if x["usd"] is not None]
    rsum = {"trades": len(real), "usd": round(sum(x["usd"] for x in rk), 2),
            "allowed_usd": round(sum(x["usd"] for x in rk if x["g4"] == "allow"), 2),
            "blocked_usd": round(sum(x["usd"] for x in rk if x["g4"] == "block"), 2),
            "blocked_n": sum(1 for x in real if x["g4"] == "block"), "note": rnote}
    return {"date": day.isoformat(), "label": LABEL, "card": CARD, "feed": feed, "feed_note": note,
            "bars": len(bars), "first_bar": hm(bars[0]["m"]), "last_bar": hm(bars[-1]["m"]),
            "history_sessions": len(prior), "day_complete": F is not None, "g4_check_mismatches": mism,
            "signals": sig, "totals": tot, "real": real, "real_totals": rsum,
            "written": core.now_ny().isoformat(timespec="seconds")}


# ---------------------------------------------------------------- printing


def fmt_run(x):
    if x["what"] != "entered":
        return x["what"]
    return "%d @%.2f -> %s %.2f %s $%+.2f" % (x["qty"], x["entry"], x["exit_time"], x["exit"], x["why"], x["usd"])


def print_day(r):
    print("JB-1 G4 comparison %s (%s). Card %s." % (r["date"], LABEL, CARD))
    print("QQQ 1-minute, feed %s%s: %d bars %s..%s, history %d sessions%s; G4 self-check mismatches %d." % (
        r["feed"].upper(), (" (" + r["feed_note"] + ")") if r["feed_note"] else "", r["bars"], r["first_bar"],
        r["last_bar"], r["history_sessions"], "" if r["day_complete"] else " (day not complete: open trades marked)",
        r["g4_check_mismatches"]))
    print("Signals (entry minute, side, G4 verdict, desk gate; then ALL = JB-1 without G4 | G4 = JB-1 with G4):")
    if not r["signals"]:
        print("   none")
    for s in r["signals"]:
        print("   %s %-5s G4 %-5s%s desk gate %s%s" % (
            s["time"], SIDEW[s["side"]], s["g4"], (" (" + ", ".join(s["g4_fail"]) + ")") if s["g4_fail"] else "",
            s["desk_gate"], (" (reads against the side: " + ", ".join(s["desk_gate_against"]) + ")") if s["desk_gate"] == "block"
            else ""))
        print("         ALL: %s" % fmt_run(s["ALL"]))
        print("         G4 : %s" % fmt_run(s["G4"]))
    a, g = r["totals"]["ALL"], r["totals"]["G4"]
    print("Day totals (%s): ALL %d trades $%+.2f | G4 %d trades $%+.2f | G4 minus ALL $%+.2f" % (
        LABEL, a["trades"], a["usd"], g["trades"], g["usd"], g["usd"] - a["usd"]))
    rt = r["real_totals"]
    print("Real JB-1 paper trades from trail_log (real $, before costs), tagged by G4:%s" % (
        " " + rt["note"] if rt["note"] else ""))
    if not r["real"]:
        print("   none")
    for x in r["real"]:
        print("   %s %-5s %3d @%.2f -> %s $%s | G4 %s%s | replay signal same minute: %s%s" % (
            x["time"], SIDEW[x["side"]], x["qty"], x["entry"], "%.2f" % x["exit"] if x["exit"] else "open",
            "%+.2f" % x["usd"] if x["usd"] is not None else "?", x["g4"],
            (" (" + ", ".join(x["g4_fail"]) + ")") if x["g4_fail"] else "", "yes" if x["replay_signal_same_minute"]
            else "no", " [simulated fill]" if x["sim_fill"] else ""))
    print("   real total $%+.2f | G4 would allow $%+.2f | G4 would block %d trade(s), $%+.2f (blocked loss = saved,"
          " blocked gain = given up)" % (rt["usd"], rt["allowed_usd"], rt["blocked_n"], rt["blocked_usd"]))
    if r["date"] >= START:
        print("   note: from %s the live JB-1 gate already includes G4 (desk.py JB1_G4_FROM); a real trade tagged block"
              " here means the live read (IEX) and this replay's read (%s) disagreed." % (START, r["feed"].upper()))


def save(r):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    keep = []
    if os.path.exists(OUT):
        with open(OUT) as f:
            for line in f:
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                if j.get("date") != r["date"]:
                    keep.append(j)
    keep.append(r)
    keep.sort(key=lambda j: j.get("date", ""))
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        for j in keep:
            f.write(json.dumps(j) + "\n")
    os.replace(tmp, OUT)


def status():
    rows = []
    if os.path.exists(OUT):
        with open(OUT) as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    print("JB-1 G4 comparison, running table since %s (%s). Card %s." % (START, LABEL, CARD))
    pre = [r for r in rows if r.get("date", "") < START and "totals" in r]
    cur = [r for r in rows if r.get("date", "") >= START and "totals" in r]
    if pre:
        print("Before the start date (not counted): %s" % ", ".join(r["date"] for r in pre))
    print("%-10s %4s | %5s %10s | %5s %10s | %10s | %5s %10s %10s" % (
        "date", "feed", "ALL n", "ALL $", "G4 n", "G4 $", "G4 - ALL", "real", "real $", "blocked $"))
    sums = [0, 0.0, 0, 0.0, 0, 0.0, 0.0]
    for r in cur:
        a, g, rt = r["totals"]["ALL"], r["totals"]["G4"], r["real_totals"]
        print("%-10s %4s | %5d %+10.2f | %5d %+10.2f | %+10.2f | %5d %+10.2f %+10.2f" % (
            r["date"], r["feed"], a["trades"], a["usd"], g["trades"], g["usd"], g["usd"] - a["usd"], rt["trades"],
            rt["usd"], rt["blocked_usd"]))
        for i, v in enumerate((a["trades"], a["usd"], g["trades"], g["usd"], rt["trades"], rt["usd"],
                               rt["blocked_usd"])):
            sums[i] += v
    print("%-10s %4s | %5d %+10.2f | %5d %+10.2f | %+10.2f | %5d %+10.2f %+10.2f" % (
        "TOTAL", "", sums[0], sums[1], sums[2], sums[3], sums[3] - sums[1], sums[4], sums[5], sums[6]))
    print("Days %d of %d before the review (JB-1 with G4 vs without, in $ at $100 risk). No rule change without"
          " Jose's or Major's written yes." % (len(cur), JUDGE_DAYS))


def main():
    ap = argparse.ArgumentParser(description="JB-1 with vs without G4, daily comparison replay (%s)" % LABEL)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eod")
    e.add_argument("--date")
    e.add_argument("--no-save", action="store_true")
    sub.add_parser("status")
    a = ap.parse_args()
    if a.cmd == "status":
        status()
        return 0
    day = core.parse_date(a.date) if a.date else core.now_ny().date()
    r = replay(day)
    if "error" in r:
        print("JB-1 G4 comparison %s (%s): %s" % (day, LABEL, r["error"]))
        return 1
    print_day(r)
    if not a.no_save:
        save(r)
        print("Saved to trader/desk/jb1_g4_shadow.jsonl (row for %s replaced)." % r["date"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
