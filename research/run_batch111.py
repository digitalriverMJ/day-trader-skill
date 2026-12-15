"""Batch 111: CROWDING LIMIT. Should the desk stop several cards entering the same side at the same moment?
Jose, 14 Dec 2026 evening ("can you learn & adjust to these changes"), after batch 110's replay of 14 Dec: seven
cards went short in the same minute (12:30) near the day's low and one bounce stopped all of them (about -$700).
Research only: no orders, no broker calls, nothing here changes trader-desk/, the keeper, a card or a trigger.
THESE RULES, PARAMETERS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

ENGINE: batch 108's sim_desk (unchanged) with the P400 exit (each line its own +$400 take; $100 risk at the card's
stop; at +$200 lock +$100 then trail 0.5%; flat 15:54), gate LIVE (Rule One), $750 daily loss limit, 1 cent a share
a side. THE DESK = tomorrow's desk: batch 108's ten lines + JB-1 (batch 109's JB signals and 3-a-day cap).
BASELINE: that desk with no crowding limit.

THE LIMIT (added in front of the gate, so a blocked entry is simply not taken; the line may enter on a later signal):
  a new entry is refused when N or more entries ON THE SAME SIDE (long or short, any symbol, QQQ and TQQQ counted
  together) were already taken by the desk within the last W minutes, counting the same minute (entry times E with
  E_new - E < W x 60).
  VARIANTS: N1W1 (one entry per side per minute), N2W1, N3W1, N2W5, N3W5, N3W15.
PRIORITY inside one minute (who gets in first): the engine walks the lines in list order (the Card 46C break is
  walked after the other lines in each minute, as in batch 108). The list order is FIXED BY A RULE BEFORE THE RUN:
  the baseline's average $ a trade in the dev period 2016-2021 only, highest first (lines with no dev trades, the
  TQQQ lines, go last, in batch 107's list order). Printed in the output.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end, one run.
PASS RULE (frozen): a variant PASSES when its total $ beats the baseline's in EACH of dev, check and hold-out AND
  its full-sample max drawdown is at most the baseline's. Among passing variants, the highest hold-out total is
  named. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day difference vs the
  baseline, blocks of 20 trade days, 1,000 draws, seed 111; share of draws ahead (full sample and hold-out only);
  under 0.90 is flagged "could be luck".
A PASS here is evidence only: no card, gate or trigger changes without Jose's word.
REPORT per variant: n, total, max DD, per period totals, trades refused by the limit, per line totals.
Usage: python3 -I research/run_batch111.py > trader/research/batch111_out.txt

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
VARIANTS = {"N1W1": (1, 1), "N2W1": (2, 1), "N3W1": (3, 1), "N2W5": (2, 5), "N3W5": (3, 5), "N3W15": (3, 15)}
SEED, NBOOT = 111, 1000


def crowd_gate(inner, N, W, refused):
    taken = {}

    def g(card, D, E, side):
        xs = taken.setdefault((D["d"], side), [])
        if N is not None and sum(1 for e in xs if 0 <= E - e < W * 60) >= N:
            refused.append((D["d"], card["cid"]))
            return False
        ok = inner(card, D, E, side)
        if ok:
            xs.append(E)
        return ok
    return g


def run(cards, gate, DAYS, N, W):
    refused = []
    rows = b108.sim_desk(cards, b109.counted_gate(crowd_gate(gate, N, W, refused)), DAYS, "P400")
    return rows, refused


def per(rows):
    return [sum(r[3] for r in rows if b105.in_p(r[0], p)) for p in PERIODS]


def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    gate = b107.Gates(lines, trend, v2).fn(b108.GATE)
    jb1 = [c for c in b109.JB if c["cid"] == "v-qqq-jb1-bb"]
    cards0 = [c for c in b107.CARDS if c.get("desk", True)] + jb1
    print("Batch 111: crowding limit on tomorrow's desk (P400, gate LIVE, + JB-1). Rules committed before the run.")
    print("Trade days %d (%s..%s)" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    base0, _ = run(cards0, gate, DAYS, None, None)
    dev = b105.PERIODS[0]
    avg = {}
    for c in cards0:
        xs = [r[3] for r in base0 if r[6] == c["cid"] and b105.in_p(r[0], dev)]
        avg[c["cid"]] = (sum(xs) / len(xs)) if xs else None
    cards = sorted([c for c in cards0 if avg[c["cid"]] is not None], key=lambda c: -avg[c["cid"]]) + \
        [c for c in cards0 if avg[c["cid"]] is None]
    print("PRIORITY (dev avg $ a trade): " + ", ".join(
        "%s %s" % (c["name"], "%+.2f" % avg[c["cid"]] if avg[c["cid"]] is not None else "n/a") for c in cards))
    base, _ = run(cards, gate, DAYS, None, None)
    print("CHECK baseline in priority order vs list order: $%+.0f vs $%+.0f (no limit, so they should be equal)"
          % (sum(r[3] for r in base), sum(r[3] for r in base0)))
    dates = [D["d"] for D in DAYS]
    hold = PERIODS[2]
    hmask = np.array([b105.in_p(d, hold) for d in dates])
    bd = b108.daily(base, dates)
    bp = per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    print()
    print("%-8s %6s %10s %8s | %9s %9s %9s | %7s | %-5s | %5s %5s" % ("variant", "n", "total $", "maxDD", "dev $",
                                                                   "check $", "hold $", "refused", "pass", "boot",
                                                                   "b-hold"))
    print("%-8s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | %7s | %-5s |" % ("BASE", len(base), sum(r[3] for r in base),
                                                                         bdd, bp[0], bp[1], bp[2], "-", "-"))
    res = {}
    rng = np.random.default_rng(SEED)
    for v, (N, W) in VARIANTS.items():
        rows, refused = run(cards, gate, DAYS, N, W)
        p = per(rows)
        dd = b108d.maxdd([r[3] for r in rows])
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        res[v] = (rows, p, ok, refused)
        print("%-8s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | %7d | %-5s | %5.3f %5.3f%s" % (
            v, len(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2], len(refused), "PASS" if ok else "fail",
            bs, bh, "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("PER LINE total $ (BASE then each variant)")
    print("   %-15s %9s " % ("line", "BASE") + " ".join("%9s" % v for v in VARIANTS))
    for c in cards:
        print("   %-15s %+9.0f " % (c["name"], sum(r[3] for r in base if r[6] == c["cid"])) +
              " ".join("%+9.0f" % sum(r[3] for r in res[v][0] if r[6] == c["cid"]) for v in VARIANTS))
    passing = [v for v in VARIANTS if res[v][2]]
    print()
    print("VERDICT (frozen rule): " + (("passing: %s; highest hold-out: %s" % (
        ", ".join(passing), max(passing, key=lambda v: res[v][1][2]))) if passing else "no variant passes: keep no limit"))


if __name__ == "__main__":
    main()
