"""Batch 108d: INFORMATION ONLY. Per-card detail of batch 108's P400 variant (each line its own +$400 take) next to
S200 (the old shared +$200 take). Jose, 14 Dec 2026 evening: "Each strategy, every single strategy, separated,
showing the stop loss ... show me in exact detail each card and back tested with the new 400".
This is not a new test and has no pass rule: it re-runs batch 108's own sim_desk (research/run_batch108.py,
unchanged, gate LIVE, $750 daily loss limit, all lines together in one account) for S200 and P400 only, and prints
per line: its stop rule, trades, win rate, average win and loss, biggest win and loss, total $, the line's own max
drawdown (its trades in entry order), dollars per period (dev / check / hold-out), trades per exit type, and
the same line's S200 total. A CHECK line compares the desk totals with batch 108's printed figures.
Lines NOT in batch 107/108 (so not here): JB-1, JB-1x, JB-2 (they run from research/jb*_bb.py with their own
exit code) and the retired Watcher line.
Research only: no orders, no broker calls, nothing here changes trader-desk/, the keeper, a card or a trigger.
Usage: python3 -I research/run_batch108d.py > trader/research/batch108d_out.txt
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch108 as b108  # noqa: E402

b107, b105, b106, b95, b88 = b108.b107, b108.b105, b108.b106, b108.b95, b108.b88
PERIODS = b108.PERIODS
EXPECT = {"S200": 46169, "P400": 100678}


def stop_text(c):
    k = c["stop"]
    if k[0] == "pct":
        return "entry -/+ %.2f%%" % k[1]
    if k[0] == "abs":
        return "entry -/+ $%.2f" % k[1]
    if k[0] == "band":
        return "the other band (open -/+ stretch)"
    return "past the noise band, at most 0.3%"


def maxdd(pnls):
    peak = cum = dd = 0.0
    for p in pnls:
        cum += p
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dd


def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, cards_json = b107.build_days(days)
    print("Batch 108d: per-card detail of P400 (own +$400 take per line) vs S200 (shared +$200). Information only.")
    print("Trade days %d (%s..%s); TQQQ days %d" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"],
                                                    sum(1 for D in DAYS if D["TQ"] is not None)))
    gate = b107.Gates(lines, trend, v2).fn(b108.GATE)
    dcards = [c for c in b107.CARDS if c.get("desk", True)]
    res = {v: b108.sim_desk(dcards, gate, DAYS, v) for v in ("S200", "P400")}
    for v in res:
        tot = sum(r[3] for r in res[v])
        print("CHECK %s desk total $%+.0f vs batch 108 $%+d: %s" % (v, tot, EXPECT[v],
                                                                  "same" if abs(tot - EXPECT[v]) < 1 else "DIFFERS"))
    print("All lines: $100 risk at the stop (shares = floor(100 / stop distance)); at +$200 open profit the stop locks"
          " +$100, then trails 0.5% behind the best price; P400 takes the line's profit at +$400; flat 15:54"
          " (Lag-1: market on close); 1 cent a share a side costs.")
    print()
    for c in dcards:
        out = {}
        for v in ("S200", "P400"):
            rows = [r for r in res[v] if r[6] == c["cid"]]
            out[v] = rows
        rows = out["P400"]
        p = [r[3] for r in rows]
        w = [x for x in p if x > 0]
        lo = [x for x in p if x <= 0]
        n = len(p) or 1
        ex = {}
        for r in rows:
            ex[r[5]] = ex.get(r[5], 0) + 1
        per = [sum(r[3] for r in rows if b105.in_p(r[0], pp)) for pp in PERIODS]
        s200 = sum(r[3] for r in out["S200"])
        print("== %s (%s, %s)  stop: %s" % (c["name"], c["cid"], c["sym"], stop_text(c)))
        print("   P400: trades %d | won %d (%.1f%%) | avg win $%+.2f | avg loss $%+.2f | biggest win $%+.0f |"
              " biggest loss $%+.0f" % (len(p), len(w), 100.0 * len(w) / n, sum(w) / (len(w) or 1),
                                        sum(lo) / (len(lo) or 1), max(p or [0]), min(p or [0])))
        print("   P400: total $%+.0f | avg a trade $%+.2f | own max drawdown $%.0f | dev $%+.0f check $%+.0f hold $%+.0f"
              % (sum(p), sum(p) / n, maxdd(p), per[0], per[1], per[2]))
        print("   P400 exits: " + ", ".join("%s %d (%.1f%%)" % (k, ex.get(k, 0), 100.0 * ex.get(k, 0) / n)
                                            for k in ("take", "trail", "stop", "signal", "flat", "close")))
        print("   S200 (old shared +$200): trades %d total $%+.0f | change with P400 $%+.0f"
              % (len(out["S200"]), s200, sum(p) - s200))
        print()


if __name__ == "__main__":
    main()
