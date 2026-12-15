"""Batch 112: JB-1 WITHOUT THE 3-TRADES-A-DAY CAP.
Jose, Tue 15 Dec 2026 about 09:00 ET: "test jb-1 without the 3 trade cap". The cap (MAX_ENTRIES = 3 in
research/jb1_bb.py) was Claude's choice when the card was written on 10 Dec; it has never been tested against
anything else. Research only: no orders, no broker calls, nothing here changes trader-desk/, jb1_bb.py, a card or a
trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

ENGINE: batch 108's sim_desk (unchanged) with the P400 exit as live (each line its own +$400 take; $100 risk at the
card's stop; at +$200 lock +$100 then trail 0.5%; flat 15:54), gate LIVE (Rule One; for JB-1 card_filter gives F4),
$750 daily loss limit on new entries, 1 cent a share a side.
JB-1 SIGNALS: batch 109's jb_events (unchanged): Bollinger 20/2 population std on the day's 1-minute bars from
09:30, close beyond the band with the middle band sloping the same way, entry at the next bar's open, stop middle
band +/- 0.10 capped at 0.25%, no entry when the entry bar starts at or after 15:30, one open at a time.
THE ONLY THING THAT CHANGES is the number of JB-1 entries allowed a day:
  CAP3 (as live, the baseline), CAP5, CAP10, NOCAP (no limit).
Two settings, each run for every variant:
  DESK  = today's desk: batch 108's ten lines + JB-1, all in one account (the $750 limit is shared).
  ALONE = JB-1 on its own in the account.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end, one run.
PASS RULE (frozen, on the DESK setting): a variant PASSES when the desk total $ beats CAP3's in EACH of dev, check
  and hold-out AND its full-sample max drawdown is at most CAP3's. Among passing variants, the highest hold-out total
  is named. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference
  vs CAP3, blocks of 20 trade days, 1,000 draws, seed 112; share of draws ahead (full sample and hold-out);
  under 0.90 is flagged "could be luck".
ALSO REPORTED (information): JB-1's own trades, win rate, total, drawdown, per period, for each variant and setting;
  JB-1 ALONE under NOCAP split by entry number of the day (1st, 2nd, 3rd, 4th, 5th, 6th and later): trades, won %,
  total $, avg $ a trade; how many days JB-1 would have wanted a 4th entry.
A PASS here is evidence only: jb1_bb.py keeps MAX_ENTRIES = 3 until Jose or Major decide, and any change goes in as
a new card version.
Usage: python3 -I research/run_batch112.py > trader/research/batch112_out.txt

AMENDMENTS: none.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch108 as b108  # noqa: E402
import run_batch108d as b108d  # noqa: E402
import run_batch109 as b109  # noqa: E402

b107, b105, b106, b95, b88 = b108.b107, b108.b105, b108.b106, b108.b95, b108.b88
PERIODS = b108.PERIODS
VARIANTS = {"CAP3": 3, "CAP5": 5, "CAP10": 10, "NOCAP": None}
SEED, NBOOT = 112, 1000
JB1 = "v-qqq-jb1-bb"


def capped_gate(gate, cap):
    n = {}

    def g(card, D, E, side):
        key = (D["d"], card["cid"])
        if card["src"] in ("jb1", "jb2") and cap is not None and n.get(key, 0) >= cap:
            return False
        ok = gate(card, D, E, side)
        if ok and card["src"] in ("jb1", "jb2"):
            n[key] = n.get(key, 0) + 1
        return ok
    return g


def per(rows):
    return [sum(r[3] for r in rows if b105.in_p(r[0], p)) for p in PERIODS]


def line_stats(rows):
    p = [r[3] for r in rows]
    w = [x for x in p if x > 0]
    n = len(p) or 1
    q = per(rows)
    return "trades %5d | won %5.1f%% | total $%+8.0f | avg $%+6.2f | own maxDD $%6.0f | dev $%+7.0f check $%+7.0f" \
        " hold $%+7.0f" % (len(p), 100.0 * len(w) / n, sum(p), sum(p) / n, b108d.maxdd(p), q[0], q[1], q[2])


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
    desk = [c for c in b107.CARDS if c.get("desk", True)] + jb1
    print("Batch 112: JB-1 entries-a-day cap, CAP3 (live) vs CAP5, CAP10, NOCAP. P400, gate LIVE, $750 limit.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    res = {}
    for v, cap in VARIANTS.items():
        res[(v, "DESK")] = b108.sim_desk(desk, capped_gate(gate, cap), DAYS, "P400")
        res[(v, "ALONE")] = b108.sim_desk(jb1, capped_gate(gate, cap), DAYS, "P400")
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    base = res[("CAP3", "DESK")]
    bd = b108.daily(base, dates)
    bp = per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    rng = np.random.default_rng(SEED)
    print()
    print("DESK (ten lines + JB-1)")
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
    print()
    print("JB-1's OWN TRADES")
    for setting in ("DESK", "ALONE"):
        for v in VARIANTS:
            rows = [r for r in res[(v, setting)] if r[6] == JB1]
            print("   %-5s %-6s %s" % (setting, v, line_stats(rows)))
    print()
    rows = sorted([r for r in res[("NOCAP", "ALONE")] if r[6] == JB1], key=lambda r: (r[0], r[1]))
    k, last = 0, None
    buckets = {}
    want4 = set()
    for r in rows:
        k = k + 1 if r[0] == last else 1
        last = r[0]
        b = min(k, 6)
        buckets.setdefault(b, []).append(r[3])
        if k >= 4:
            want4.add(r[0])
    print("JB-1 ALONE, NOCAP, by entry number of the day")
    for b in sorted(buckets):
        xs = buckets[b]
        print("   %-12s trades %5d | won %5.1f%% | total $%+8.0f | avg $%+6.2f" % (
            ("entry %d" % b) if b < 6 else "entry 6+", len(xs), 100.0 * sum(1 for x in xs if x > 0) / len(xs),
            sum(xs), sum(xs) / len(xs)))
    print("   days with a 4th or later entry: %d of %d trade days" % (len(want4), len(DAYS)))
    print()
    print("VERDICT (frozen rule): " + (("passing: %s; highest hold-out: %s" % (
        ", ".join(passing), max(passing, key=lambda v: per(res[(v, "DESK")])[2]))) if passing
        else "no variant passes: keep the cap of 3"))


if __name__ == "__main__":
    main()
