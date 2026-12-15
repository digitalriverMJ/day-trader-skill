"""Batch 114: FIX THE GATE GAP THAT LET JB-1 BUY IN A DOWN TREND.
Jose, Tue 15 Dec 2026 about 11:00 ET, after JB-1 bought 103 QQQ at 10:51 below VWAP with the Watcher's
intermediate trend DOWN (stopped out at 10:52): "but you made a buy in a down trend market why ?", then "needs to
be fixed i think". The live gate (desk.py trend_gate, Rule One) checks each line's own filter plus DAY (plus OPEN
before 10:30). JB-1, the control and Card 46 use F4 (first half hour vs yesterday's close, fixed from 10:00), and
F4 is skipped once DAY has a direction, so on 15 Dec only the jumpy 10-minute DAY read stood in the way.
Research only: no orders, no broker calls, nothing here changes trader-desk/, jb1_bb.py, a card or a trigger.
THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

ENGINE, SIGNALS, DESK, PERIODS: exactly batch 112's (batch 108's sim_desk, P400 exit, $750 daily loss limit, 1 cent
a share a side; batch 109's JB-1 signals; DESK = the ten lines + JB-1), with JB-1 at a cap of 3 entries a day (as
live, version 3). Everything is the same in every variant except the gate for the named lines.
VARIANTS (the gate for the named lines; every other line keeps the live gate):
  BASE      the live gate (baseline).
  J-SHORT   JB-1 takes shorts only (and the live gate).
  J-F2      JB-1's filter is F2 (VWAP + 5-minute EMA50) instead of F4: block when F2 or DAY (or OPEN before
            10:30) is against the trade. F2 is never skipped.
  J-F2A     JB-1 needs F2 to AGREE (F2 UP for a long, F2 DOWN for a short) on top of the live gate.
  J-INT     JB-1 also needs the Watcher v2 intermediate read (batch 106's V2, the version on trial) not against
            the trade, on top of the live gate.
  F4-F2     all three F4 lines (JB-1, the control, Card 46) use F2 instead of F4, as J-F2.
PASS RULE (frozen, DESK setting): a variant PASSES when the desk total $ beats BASE's in EACH of dev
  (2016-2021), check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown is at most BASE's.
  Among passing variants, the highest hold-out total is named. Luck control (reported, not in the rule): moving
  block bootstrap of the day-by-day desk difference vs BASE, blocks of 20 trade days, 1,000 draws, seed 114; share
  of draws ahead (full and hold-out); under 0.90 flagged "could be luck".
ALSO REPORTED (information): JB-1's own trades per variant, and BASE's JB-1 trades split into longs and shorts;
  the F4 lines' own totals under F4-F2.
A PASS here is evidence only: the live gate and jb1_bb.py stay as they are until Jose or Major decide; a change goes
in as a new card version.
Usage: python3 -I research/run_batch114.py > trader/research/batch114_out.txt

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
core = b107.core
PERIODS = b108.PERIODS
SEED, NBOOT = 114, 1000
JB1 = b112.JB1
VARIANTS = ["BASE", "J-SHORT", "J-F2", "J-F2A", "J-INT", "F4-F2"]


def make_gate(G, variant):
    base = G.fn("LIVE")

    def f2_live(card, D, E, side):
        r = G.reads(card["cid"], D["d"], E, side)
        t930 = core.ts_at(D["d"], "09:30")
        vals = {"F2": r["f"][1], "DAY": r["DAYr"], "OPEN": r["OPEN"]}
        checks = ["F2", "DAY"] + (["OPEN"] if E < t930 + 3600 else [])
        return not any(vals[k] == -side for k in checks)

    def g(card, D, E, side):
        cid = card["cid"]
        is_jb = cid == JB1
        if variant == "J-SHORT" and is_jb:
            return side == -1 and base(card, D, E, side)
        if variant == "J-F2" and is_jb:
            return f2_live(card, D, E, side)
        if variant == "J-F2A" and is_jb:
            r = G.reads(cid, D["d"], E, side)
            return r["f"][1] == side and base(card, D, E, side)
        if variant == "J-INT" and is_jb:
            r = G.reads(cid, D["d"], E, side)
            return r["INT"] != -side and base(card, D, E, side)
        if variant == "F4-F2" and b105.desk.card_filter(cid) == "F4":
            return f2_live(card, D, E, side)
        return base(card, D, E, side)
    return g


def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    G = b107.Gates(lines, trend, v2)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    desk = [c for c in b107.CARDS if c.get("desk", True)] + jb1
    f4ids = sorted(c["cid"] for c in desk if b105.desk.card_filter(c["cid"]) == "F4")
    print("Batch 114: gate fixes for JB-1 (and the F4 lines). P400, $750 limit, JB-1 cap 3.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    print("F4 lines: %s" % ", ".join(f4ids))
    res = {v: b108.sim_desk(desk, b112.capped_gate(make_gate(G, v), 3), DAYS, "P400") for v in VARIANTS}
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    base = res["BASE"]
    bd = b108.daily(base, dates)
    bp = b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    rng = np.random.default_rng(SEED)
    print()
    print("DESK (ten lines + JB-1)")
    print("%-8s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % ("var", "n", "total $", "maxDD", "dev $", "check $",
                                                               "hold $", "pass", "boot", "b-hold"))
    passing = []
    for v in VARIANTS:
        rows = res[v]
        p = b112.per(rows)
        dd = b108d.maxdd([r[3] for r in rows])
        if v == "BASE":
            print("%-8s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | %-5s |" % (v, len(rows), sum(r[3] for r in rows),
                                                                              dd, p[0], p[1], p[2], "base"))
            continue
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(v)
        print("%-8s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | %-5s | %5.3f %5.3f%s" % (
            v, len(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2], "PASS" if ok else "fail", bs, bh,
            "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("JB-1's OWN TRADES")
    for v in VARIANTS:
        print("   %-8s %s" % (v, b112.line_stats([r for r in res[v] if r[6] == JB1])))
    print()
    print("BASE JB-1 by side")
    for s, name in ((1, "longs"), (-1, "shorts")):
        print("   %-8s %s" % (name, b112.line_stats([r for r in base if r[6] == JB1 and r[2] == s])))
    print()
    print("F4 LINES' OWN TRADES, BASE vs F4-F2")
    for cid in f4ids:
        for v in ("BASE", "F4-F2"):
            print("   %-34s %-6s %s" % (cid, v, b112.line_stats([r for r in res[v] if r[6] == cid])))
    print()
    print("VERDICT (frozen rule): " + (("passing: %s; highest hold-out: %s" % (
        ", ".join(passing), max(passing, key=lambda v: b112.per(res[v])[2]))) if passing
        else "no variant passes: keep the live gate"))


if __name__ == "__main__":
    main()
