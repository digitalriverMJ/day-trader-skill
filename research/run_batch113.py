"""Batch 113: JB-1 WITH A CAP OF 1 AND 2 ENTRIES A DAY.
Jose, Tue 15 Dec 2026 about 09:20 ET: "test jb-1 with cap 1 and 2".
WHY: batch 112 (research/run_batch112.py) found every looser cap worse than 3, and its split by entry number showed
the first JB-1 trade of the day carrying all the profit. That split was an observation, not a pre-registered rule,
so the idea was SEEN IN THE DATA FIRST: treat any pass here with extra care (same data, same years).
Research only: no orders, no broker calls, nothing here changes trader-desk/, jb1_bb.py, a card or a trigger.
THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

ENGINE, SIGNALS, DESK, SETTINGS, PERIODS: exactly batch 112's (imported from run_batch112.py, unchanged): batch 108's
sim_desk, P400 exit, gate LIVE, $750 daily loss limit, 1 cent a share a side; batch 109's JB-1 signals; DESK = the
ten lines + JB-1, ALONE = JB-1 on its own.
VARIANTS: CAP3 (as live, the baseline), CAP1, CAP2.
INFORMATION ROW (not in the pass rule): NOJB = the ten lines without JB-1.
PASS RULE (frozen, DESK setting, same as batch 112): a variant PASSES when the desk total $ beats CAP3's in EACH of
  dev, check and hold-out AND its full-sample max drawdown is at most CAP3's. Among passing variants, the highest
  hold-out total is named. Luck control: moving block bootstrap of the day-by-day desk difference vs CAP3, blocks
  of 20 trade days, 1,000 draws, seed 113; share of draws ahead (full and hold-out); under 0.90 flagged.
A PASS here is evidence only: jb1_bb.py keeps MAX_ENTRIES = 3 until Jose or Major decide; a change is a new card
version.
Usage: python3 -I research/run_batch113.py > trader/research/batch113_out.txt

AMENDMENTS: none.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch112 as b112  # noqa: E402

b108, b108d, b109 = b112.b108, b112.b108d, b112.b109
b107, b105, b106, b95, b88 = b112.b107, b112.b105, b112.b106, b112.b95, b112.b88
PERIODS = b112.PERIODS
VARIANTS = {"CAP3": 3, "CAP1": 1, "CAP2": 2}
SEED = 113
JB1 = b112.JB1
per = b112.per


def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    gate = b107.Gates(lines, trend, v2).fn(b108.GATE)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = [c for c in b107.CARDS if c.get("desk", True)]
    desk = ten + jb1
    print("Batch 113: JB-1 cap CAP3 (live) vs CAP1, CAP2. P400, gate LIVE, $750 limit. Rules committed before the run.")
    print("Trade days %d (%s..%s)" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    res = {}
    for v, cap in VARIANTS.items():
        res[(v, "DESK")] = b108.sim_desk(desk, b112.capped_gate(gate, cap), DAYS, "P400")
        res[(v, "ALONE")] = b108.sim_desk(jb1, b112.capped_gate(gate, cap), DAYS, "P400")
    nojb = b108.sim_desk(ten, b112.capped_gate(gate, 3), DAYS, "P400")
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    base = res[("CAP3", "DESK")]
    bd = b108.daily(base, dates)
    bp = per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    rng = np.random.default_rng(SEED)
    print()
    print("DESK")
    print("%-6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % ("var", "n", "total $", "maxDD", "dev $", "check $",
                                                             "hold $", "pass", "boot", "b-hold"))
    passing = []
    for v in VARIANTS:
        rows = res[(v, "DESK")]
        p = per(rows)
        dd = b108d.maxdd([r[3] for r in rows])
        if v == "CAP3":
            print("%-6s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | %-5s |" % (v, len(rows), sum(r[3] for r in rows),
                                                                            dd, p[0], p[1], p[2], "base"))
            continue
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(v)
        print("%-6s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | %-5s | %5.3f %5.3f%s" % (
            v, len(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2], "PASS" if ok else "fail", bs, bh,
            "  could be luck" if ok and bs < 0.90 else ""))
    p = per(nojb)
    print("%-6s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | info (ten lines, no JB-1)" % (
        "NOJB", len(nojb), sum(r[3] for r in nojb), b108d.maxdd([r[3] for r in nojb]), p[0], p[1], p[2]))
    print()
    print("JB-1's OWN TRADES")
    for setting in ("DESK", "ALONE"):
        for v in VARIANTS:
            rows = [r for r in res[(v, setting)] if r[6] == JB1]
            print("   %-5s %-6s %s" % (setting, v, b112.line_stats(rows)))
    print()
    print("JB-1 ALONE, YEAR BY YEAR ($)")
    years = sorted({str(d)[:4] for d in dates})
    print("   %-6s " % "var" + " ".join("%7s" % y for y in years))
    for v in VARIANTS:
        rows = [r for r in res[(v, "ALONE")] if r[6] == JB1]
        print("   %-6s " % v + " ".join("%+7.0f" % sum(r[3] for r in rows if str(r[0])[:4] == y) for y in years))
    print()
    print("VERDICT (frozen rule): " + (("passing: %s; highest hold-out: %s" % (
        ", ".join(passing), max(passing, key=lambda v: per(res[(v, "DESK")])[2]))) if passing
        else "no variant passes: keep the cap of 3"))


if __name__ == "__main__":
    main()
