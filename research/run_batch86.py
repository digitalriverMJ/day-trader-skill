"""Batch 86: overnight QQQ card (ON), first formal test.

Rules fixed 10 Dec 2026 about 17:10 New York, BEFORE this run (Jose: "Should I add an
overnight QQQ card to the tests?" -> "do it now").

Prior look, disclosed: an exploratory check earlier on 10 Dec (daily bars, not a card)
already showed all nights 2016-2026 averaging about +0.05% (t about 2.9) and the last two
years weaker (t about 1.4). So ON-1 below is NOT a clean out-of-sample test; ON-XW and
ON-DN were not looked at before.

Trade: buy 74 QQQ at the official close (market-on-close) of day d, sell at the official
open (market-on-open) of the next trading day. Long only. No stop (the gap cannot be
stopped); report the worst night.
Variants:
  ON-1   every trading night.
  ON-XW  only nights where the next session is the next calendar day (no weekends or
         holidays held).
  ON-DN  only after a down day session (day d close below day d open).
Data: Alpaca SIP daily bars, QQQ. Returns from dividend-adjusted bars (adjustment=all,
so an ex-dividend gap is not counted as a loss); dollars = 74 x raw close x return.
Costs: 1 cent a share each side (1.48 dollars a round trip on 74).
Sample: nights from 2016-01-04 to the last full night in the data.
Gates (all four needed):
  G1 t >= 2 at 1 cent a side over the whole sample.
  G2 positive total in both halves: 2016-2020 and 2021 to the end.
  G3 positive total at 5 cents a side (auction slippage).
  G4 positive total over the last two years (nights from 2024-12-03).
A pass makes the card a candidate only. Not approved, and holding overnight on paper needs
Jose's separate yes (the desk is same-day only).
Output: trader/research/batch86_out.txt (outside git).
"""
import datetime as dt
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "trader", "research", "batch86_out.txt")
CACHE = os.environ.get("B86_CACHE", "/tmp/b86_qqq_daily.json")
SH = 74


def load():
    if os.path.exists(CACHE):
        return json.load(open(CACHE))
    d = {}
    for adj in ("raw", "all"):
        rows = apx.bars(["QQQ"], "1Day", "2015-12-01T00:00:00Z", "2026-12-10T21:05:00Z", adjustment=adj)["QQQ"]
        d[adj] = [[r["t"][:10], r["o"], r["c"]] for r in rows]
    json.dump(d, open(CACHE, "w"))
    return d


def stats(p):
    n = len(p)
    if n < 2:
        return n, 0.0, 0.0, 0.0
    m = sum(p) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in p) / (n - 1))
    return n, sum(p), m, (m / (sd / math.sqrt(n)) if sd else 0.0)


def main():
    d = load()
    raw = {r[0]: r for r in d["raw"]}
    adj = d["all"]
    nights = []
    for i in range(len(adj) - 1):
        day, o, c = adj[i]
        nday, no, _ = adj[i + 1]
        if day < "2016-01-04":
            continue
        r = no / c - 1
        dollars = SH * raw[day][2] * r
        nxt = (dt.date.fromisoformat(nday) - dt.date.fromisoformat(day)).days == 1
        nights.append({"d": day, "r": r, "usd": dollars, "next_day": nxt, "down": c < o})
    sets = {"ON-1": nights, "ON-XW": [x for x in nights if x["next_day"]],
            "ON-DN": [x for x in nights if x["down"]]}
    lines = [f"Batch 86 overnight QQQ, nights {nights[0]['d']} to {nights[-1]['d']}, 74 shares"]
    for k, s in sets.items():
        p1 = [x["usd"] - 2 * 0.01 * SH for x in s]
        p5 = [x["usd"] - 2 * 0.05 * SH for x in s]
        n, tot, m, t = stats(p1)
        h1 = sum(v for x, v in zip(s, p1) if x["d"] < "2021-01-01")
        h2 = sum(v for x, v in zip(s, p1) if x["d"] >= "2021-01-01")
        last2 = [v for x, v in zip(s, p1) if x["d"] >= "2024-12-03"]
        n2, tot2, _, t2 = stats(last2)
        eq, peak, dd = 0.0, 0.0, 0.0
        for v in p1:
            eq += v
            peak = max(peak, eq)
            dd = min(dd, eq - peak)
        worst = min(s, key=lambda x: x["usd"])
        won = sum(1 for v in p1 if v > 0) / n
        g = [t >= 2, h1 > 0 and h2 > 0, sum(p5) > 0, tot2 > 0]
        yrs = {}
        for x, v in zip(s, p1):
            yrs[x["d"][:4]] = yrs.get(x["d"][:4], 0.0) + v
        lines += [f"\n{k}: n {n}, total {tot:+,.0f}, avg {m:+.2f}/night, t {t:.2f}, won {won:.0%}",
                  f"  halves 2016-20 {h1:+,.0f} | 2021-end {h2:+,.0f}; at 5c a side {sum(p5):+,.0f}",
                  f"  last 2y n {n2} total {tot2:+,.0f} t {t2:.2f}; max drawdown {dd:,.0f}; worst night {worst['d']} {worst['usd']:+,.0f}",
                  "  by year " + " ".join(f"{y}:{v:+,.0f}" for y, v in sorted(yrs.items())),
                  f"  gates G1 {'pass' if g[0] else 'fail'} G2 {'pass' if g[1] else 'fail'} G3 {'pass' if g[2] else 'fail'} "
                  f"G4 {'pass' if g[3] else 'fail'} -> {'PASS' if all(g) else 'NO PASS'}"]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
