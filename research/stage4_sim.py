"""Stage 4: simulate Card 3 (5-minute ORB on stocks in play) on 1-minute bars.
Long: buy-stop at the opening-range high from 09:35; fill at max(level, minute open) + slippage.
Short mirrors at the low. Stop = entry -/+ 10% of the 14-day ATR. Exit at the stop
(at the open if a minute gaps through it) or at the last minute's close.
Entry minute: 'pessimistic' counts a stop if that minute also touches it; 'optimistic' checks from the
next minute. Sizing (paper): risk 1% of equity per trade, notional at most 4x equity / 20.
Usage: stage4_sim.py [top_n] [split_date]   |   stage4_sim.py ambiguous   (before stage 5)"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))


def sim_one(p, bars, slip, pessimistic=True, tape=None):
    d = p["dir"]
    if d == 0 or not bars:
        return None
    level = p["orh"] if d > 0 else p["orl"]
    for i, b in enumerate(bars):
        hit = b[2] >= level if d > 0 else b[3] <= level
        if not hit:
            continue
        raw = max(level, b[1]) if d > 0 else min(level, b[1])
        entry = raw + d * slip
        stop = raw - d * 0.1 * p["atr"]
        exit_px, how = None, "close"
        start = i if pessimistic else i + 1
        if tape in ("ok", "none"):
            start = i + 1
        for k in range(start, len(bars)):
            bk = bars[k]
            if k > i and ((d > 0 and bk[1] <= stop) or (d < 0 and bk[1] >= stop)):
                exit_px, how = bk[1], "gap"
                break
            if (d > 0 and bk[3] <= stop) or (d < 0 and bk[2] >= stop):
                exit_px, how = stop, "stop"
                break
        if exit_px is None:
            exit_px = bars[-1][4]
        exit_px -= d * slip
        risk = abs(entry - stop)
        return {"entry": entry, "stop": stop, "exit": exit_px, "how": how, "t": b[0],
                "r": d * (exit_px - entry) / risk if risk > 0 else 0.0, "risk_ps": risk}
    return None


def run(top_n=20, split="2025-01-01", slip=0.0, comm=0.0005, pessimistic=True, long_only=False, use_tape=False):
    picks = json.load(open(os.path.join(ROOT, "picks.json")))
    tapes = json.load(open(os.path.join(ROOT, "ticks.json"))) if use_tape else {}
    eq = 1.0
    daily, dates, trades = [], [], []
    for d in sorted(picks):
        path = os.path.join(ROOT, "min1", d + ".json")
        if not os.path.exists(path):
            continue
        m1 = json.load(open(path))
        pnl = 0.0
        for p in picks[d][:top_n]:
            if long_only and p["dir"] < 0:
                continue
            res = sim_one(p, m1.get(p["sym"], []), slip, pessimistic, tapes.get("%s|%s" % (d, p["sym"])))
            if not res:
                continue
            # paper sizing on 1 unit of equity
            shares = min(0.01 / (0.1 * p["atr"]), (4.0 / 20) / res["entry"])
            gross = p["dir"] * (res["exit"] - res["entry"]) * shares
            cost = 2 * comm * shares
            pnl += gross - cost
            res.update(day=d, sym=p["sym"], dir=p["dir"], rvol=p["rvol"],
                       r_net=(gross - cost) / (shares * res["risk_ps"]) if res["risk_ps"] else 0)
            trades.append(res)
        daily.append(pnl)
        dates.append(cm.pdate(d))
    return daily, dates, trades


def summarize(daily, dates, trades, split):
    def block(rs, ds, tr):
        n = len(rs)
        if n < 2:
            return "n/a"
        m = sum(rs) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1)) or 1e-12
        eq, pk, mdd = 1.0, 1.0, 0.0
        for x in rs:
            eq *= 1 + x
            pk = max(pk, eq)
            mdd = max(mdd, 1 - eq / pk)
        rr = [t["r_net"] for t in tr]
        win = sum(1 for x in rr if x > 0) / len(rr) if rr else 0
        return ("days %d trades %d win %.0f%% avgR %+.3f total %+.1f%% sharpe %.2f t %.2f maxDD %.1f%%"
                % (n, len(rr), win * 100, sum(rr) / len(rr) if rr else 0, (eq - 1) * 100,
                   m / sd * math.sqrt(252), m / (sd / math.sqrt(n)), mdd * 100))
    ins = [(r, d) for r, d in zip(daily, dates) if d.isoformat() < split]
    oos = [(r, d) for r, d in zip(daily, dates) if d.isoformat() >= split]
    out = {"all": block(daily, dates, trades)}
    out["in_sample"] = block([x[0] for x in ins], [x[1] for x in ins], [t for t in trades if t["day"] < split])
    out["out_of_sample"] = block([x[0] for x in oos], [x[1] for x in oos], [t for t in trades if t["day"] >= split])
    years = {}
    for r, d in zip(daily, dates):
        years.setdefault(d.year, []).append(r)
    out["by_year_pct"] = {y: round((math.prod(1 + x for x in v) - 1) * 100, 1) for y, v in sorted(years.items())}
    return out


def find_ambiguous():
    """Entry minutes that touched both the breakout level and the stop, where the open was not
    already through the level: 1-minute bars cannot say which came first. -> ambiguous.json"""
    picks = json.load(open(os.path.join(ROOT, "picks.json")))
    out, n = {}, 0
    for d in sorted(picks):
        path = os.path.join(ROOT, "min1", d + ".json")
        if not os.path.exists(path):
            continue
        m1 = json.load(open(path))
        for p in picks[d]:
            bars = m1.get(p["sym"], [])
            r = sim_one(p, bars, 0.0, True)
            if not r:
                continue
            b = [x for x in bars if x[0] == r["t"]][0]
            side = p["dir"]
            level = p["orh"] if side > 0 else p["orl"]
            touched = b[3] <= r["stop"] if side > 0 else b[2] >= r["stop"]
            opened_past = b[1] >= level if side > 0 else b[1] <= level
            if touched and not opened_past:
                out.setdefault(d, []).append((p["sym"], r["t"]))
                n += 1
    json.dump(out, open(os.path.join(ROOT, "ambiguous.json"), "w"))
    print("ambiguous entry minutes:", n)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "ambiguous":
        find_ambiguous()
        sys.exit(0)
    top = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    split = sys.argv[2] if len(sys.argv) > 2 else "2025-01-01"
    for label, kw in [("TAPE: no slippage, $0.0005/sh", dict(slip=0.0, comm=0.0005, use_tape=True)),
                      ("TAPE: $0.0035/sh + 1 cent each side", dict(slip=0.01, comm=0.0035, use_tape=True)),
                      ("TAPE: $0.0035/sh + 2 cents each side", dict(slip=0.02, comm=0.0035, use_tape=True)),
                      ("TAPE LONG ONLY: no slippage, $0.0005/sh", dict(slip=0.0, comm=0.0005, use_tape=True, long_only=True)),
                      ("TAPE LONG ONLY: $0.0035/sh + 1 cent", dict(slip=0.01, comm=0.0035, use_tape=True, long_only=True)),
                      ("paper costs ($0.0005/sh), pessimistic", dict(slip=0.0, comm=0.0005)),
                      ("paper costs, optimistic entry minute", dict(slip=0.0, comm=0.0005, pessimistic=False)),
                      ("+1 cent slippage each side, pessimistic", dict(slip=0.01, comm=0.0035)),
                      ("LONG ONLY, +1 cent, pessimistic", dict(slip=0.01, comm=0.0035, long_only=True)),
                      ("LONG ONLY, paper costs, optimistic", dict(slip=0.0, comm=0.0005, long_only=True, pessimistic=False))]:
        dl, dt, tr = run(top, split, **kw)
        print("==", label, "top", top)
        for k, v in summarize(dl, dt, tr, split).items():
            print("  ", k, v)
