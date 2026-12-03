"""Cards 2 and 46 together in one account (asked by Jose on 3 Dec 2026).

Reads the desk's index journal written by compare_desk.py (desk_index_journal.jsonl: every card,
every day, every trade after 1 cent + $0.0035 costs). No new trading rules are invented here.

Ways to combine:
  split      half the account runs Card 2, half runs Card 46 (re-split each morning)
  stacked    both cards at full size on the whole account (Card 2 1x + Card 46 up to 4x: can
             reach 5x, above Alpaca's 4x intraday limit; shown for reference only)
  split+agree  as split, but Card 2 skips a trade that starts after Card 46 entered and goes
             against it (the agreement idea, chosen on this data: not out-of-sample)
Hold-out: 2023-2026. Holding QQQ shown for reference.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "trader-desk"))
import desk_index as di  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
C2, C46 = "i2-noise-band-qqq", "i46-narrow-range-orb-qqq"
SPLIT = "2023-01-01"


def compound(rs):
    e = 1.0
    for r in rs:
        e *= 1 + r
    return e - 1


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb or 1e-12)


def worst_month(rets, dates):
    m = {}
    for r, d in zip(rets, dates):
        m.setdefault(d[:7], []).append(r)
    k = min(m, key=lambda x: compound(m[x]))
    return k, compound(m[k]) * 100


def main():
    rows = [json.loads(x) for x in open(os.path.join(ROOT, "desk_index_journal.jsonl"))]
    by = {}
    for r in rows:
        by.setdefault(r["date"], {})[r["card"]] = r
    dates = sorted(d for d in by if C2 in by[d] and C46 in by[d])
    r2, r46, agree, skipped = [], [], [], 0
    for d in dates:
        a, b = by[d][C2], by[d][C46]
        r2.append(a["ret"])
        r46.append(b["ret"])
        kept = a["trades"]
        if b["trades"]:
            t46 = b["trades"][0]
            kept = [t for t in a["trades"] if not (t["entry_t"] >= t46["entry_t"] and t["side"] == -t46["side"])]
            skipped += len(a["trades"]) - len(kept)
        agree.append(compound([t["ret"] for t in kept]))
    lines = {
        "Card 2 alone": r2,
        "Card 46 alone": r46,
        "Split 50/50": [0.5 * x + 0.5 * y for x, y in zip(r2, r46)],
        "Split 50/50 + agreement filter": [0.5 * x + 0.5 * y for x, y in zip(agree, r46)],
        "Stacked, both full size (up to 5x)": [x + y for x, y in zip(r2, r46)],
    }
    daily = json.load(open(os.path.join(ROOT, "qqq", "QQQ-daily.json")))
    adj = {r[0]: r[6] for r in daily}
    ks = [k for k in sorted(adj) if dates[0] <= k <= dates[-1]]
    qqq = [0.0] + [adj[ks[i]] / adj[ks[i - 1]] - 1 for i in range(1, len(ks))]
    years = sorted({d[:4] for d in dates})
    print("QQQ %s to %s, %d days. Per-day account returns after 1 cent + $0.0035 costs." % (dates[0], dates[-1], len(dates)))
    print("Correlation of daily results, Card 2 vs Card 46: %.2f" % corr(r2, r46))
    l46 = [i for i, x in enumerate(r46) if x < 0]
    print("On Card 46's %d losing days, Card 2 also lost on %.0f%%, made money on %.0f%%" % (
        len(l46), 100.0 * sum(1 for i in l46 if r2[i] < 0) / len(l46), 100.0 * sum(1 for i in l46 if r2[i] > 0) / len(l46)))
    print("Agreement filter skipped %d Card 2 trades.\n" % skipped)
    head = "%-36s %8s %7s %6s %6s %7s %8s %9s  %s" % ("", "total", "a year", "sharpe", "t", "max dd", "hold-out", "ho t", "worst month")
    print(head)
    yrs = len(dates) / 252.0
    for name, rs in list(lines.items()) + [("Holding QQQ (reference)", qqq)]:
        dd = dates if len(rs) == len(dates) else ks
        s = di.stats(rs, dd)
        ho = [r for r, d in zip(rs, dd) if d >= SPLIT]
        sh = di.stats(ho, [d for d in dd if d >= SPLIT])
        wm = worst_month(rs, dd)
        print("%-36s %+7.0f%% %+6.1f%% %6.2f %6.2f %6.1f%% %+7.0f%% %9.2f  %s %+.1f%%" % (
            name, s["total_pct"], ((1 + s["total_pct"] / 100) ** (1 / yrs) - 1) * 100, s["sharpe"], s["t"],
            s["max_dd_pct"], sh["total_pct"], sh["t"], wm[0], wm[1]))
    print("\nBy year:")
    print("%-36s " % "" + " ".join("%6s" % y for y in years))
    for name, rs in list(lines.items()) + [("Holding QQQ (reference)", qqq)]:
        dd = dates if len(rs) == len(dates) else ks
        s = di.stats(rs, dd)
        print("%-36s " % name + " ".join("%+5.0f%%" % s["by_year"].get(y, 0) for y in years))


if __name__ == "__main__":
    main()
