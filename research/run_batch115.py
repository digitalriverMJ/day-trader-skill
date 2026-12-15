"""Batch 115: CAN JB-1 GET IN EARLIER?
Jose, Tue 15 Dec 2026 about 11:55 ET, after JB-1 came in half way through the 10:59-11:25 bounce and was stopped:
"can you fix it", then "test now". The live code now checks for a closed bar every 2 seconds (commit cc0f00b), so
the remaining delay is the signal itself: a 1-minute CLOSE outside a 20-bar, 2-std Bollinger band.
Research only: no orders, no broker calls, nothing here changes trader-desk/, jb1_bb.py, a card or a trigger.
THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

ENGINE, DESK, PERIODS: batch 112's (batch 108's sim_desk, P400 exit, $750 daily loss limit, 1 cent a share a side;
DESK = the ten lines + JB-1), with the gate AS LIVE NOW: Rule One with JB-1 on F2 (desk.py card_filter, v5) and F2
checked on every line (commit 0892102), and JB-1 with NO daily cap (v6).
JB-1 SIGNALS: batch 109's rule (close beyond the band with the middle band sloping the same way, entry at the next
bar's open, stop middle band +/- 0.10 capped at 0.25%, no entry when the entry bar starts at or after 15:30, one open
at a time), with only the band changed:
  LIVE6    20 bars, 2.0 std (as live, the baseline)
  BB10     10 bars, 2.0 std (a faster band)
  BB20S15  20 bars, 1.5 std (a narrower band, breaks sooner)
  BB10S15  10 bars, 1.5 std (both)
INFORMATION ROW (not in the pass rule): NOJB = the ten lines without JB-1, same gate.
NOT TESTED HERE: entry on a Watcher FORMING turn (the turn detector is not in this engine; batches 100-102 tested
Watcher turn entries and all failed).
PASS RULE (frozen, DESK): a variant PASSES when the desk total $ beats LIVE6's in EACH of dev (2016-2021), check
  (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown is at most LIVE6's. Among passing variants,
  the highest hold-out total is named. Luck control (reported): moving block bootstrap of the day-by-day desk
  difference vs LIVE6, blocks of 20 trade days, 1,000 draws, seed 115; under 0.90 flagged "could be luck".
ALSO REPORTED: JB-1's own trades per variant (count, won %, total, avg, drawdown, per period); the gate as live now
vs batch 114's BASE, for the record.
A PASS is evidence only: jb1_bb.py stays as it is until Jose or Major decide; a change goes in as a new card version.
Usage: python3 -I research/run_batch115.py > trader/research/batch115_out.txt

AMENDMENTS: none.
"""
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch112 as b112  # noqa: E402

b108, b108d, b109 = b112.b108, b112.b108d, b112.b109
b107, b105, b106, b95, b88 = b112.b107, b112.b105, b112.b106, b112.b95, b112.b88
PERIODS = b108.PERIODS
SEED = 115
JB1 = b112.JB1
VARIANTS = {"LIVE6": (20, 2.0), "BB10": (10, 2.0), "BB20S15": (20, 1.5), "BB10S15": (10, 1.5)}


def band(c, i, n, k):
    w = c[i - n + 1:i + 1]
    m = sum(w) / float(n)
    s = st.pstdev(w)
    return m + k * s, m, m - k * s


def jb_events(D, n, k):
    B = D["B"]
    k0 = next((i for i, b in enumerate(B) if b is not None and b["m"] >= 570), None)
    ev = []
    if k0 is not None:
        sub = B[k0:]
        if all(b is not None for b in sub):
            c = [b["c"] for b in sub]
            for i in range(n, len(sub) - 1):
                g = k0 + i
                if g + 1 >= D["F"]:
                    break
                if sub[i + 1]["m"] >= b109.LAST_ENTRY_M:
                    break
                u, m, lo = band(c, i, n, k)
                _, m0, _ = band(c, i - 1, n, k)
                side = -1 if (c[i] < lo and m < m0) else (1 if (c[i] > u and m > m0) else 0)
                if not side:
                    continue
                P = sub[i + 1]["o"]
                stop = min(m + 0.10, P * 1.0025) if side < 0 else max(m - 0.10, P * 0.9975)
                if abs(P - stop) <= 0.02 or side * (P - stop) <= 0:
                    continue
                ev.append((g, side, stop))
    D["ev"]["jb1"] = ev


def live_gate(G):
    base = G.fn("LIVE")   # desk.card_filter as live: JB-1 on F2

    def g(card, D, E, side):
        r = G.reads(card["cid"], D["d"], E, side)
        if r["f"][1] == -side:            # F2 on every line (commit 0892102)
            return False
        return base(card, D, E, side)
    return g


def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    G = b107.Gates(lines, trend, v2)
    gate = live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = [c for c in b107.CARDS if c.get("desk", True)]
    desk = ten + jb1
    print("Batch 115: JB-1 earlier signals (band length / width), gate as live now, no JB-1 cap. P400, $750 limit.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    res = {}
    for v, (n, k) in VARIANTS.items():
        for D in DAYS:
            jb_events(D, n, k)
        res[v] = b108.sim_desk(desk, b112.capped_gate(gate, None), DAYS, "P400")
    res["NOJB"] = b108.sim_desk(ten, gate, DAYS, "P400")
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    base = res["LIVE6"]
    bd = b108.daily(base, dates)
    bp = b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    rng = np.random.default_rng(SEED)
    print()
    print("DESK (ten lines + JB-1), gate as live now")
    print("%-8s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % ("var", "n", "total $", "maxDD", "dev $", "check $",
                                                               "hold $", "pass", "boot", "b-hold"))
    passing = []
    for v in list(VARIANTS) + ["NOJB"]:
        rows = res[v]
        p = b112.per(rows)
        dd = b108d.maxdd([r[3] for r in rows])
        if v in ("LIVE6", "NOJB"):
            print("%-8s %6d %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f | %-5s |" % (
                v, len(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2], "base" if v == "LIVE6" else "info"))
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
    print("VERDICT (frozen rule): " + (("passing: %s; highest hold-out: %s" % (
        ", ".join(passing), max(passing, key=lambda v: b112.per(res[v])[2]))) if passing
        else "no variant passes: keep JB-1's 20-bar, 2-std band"))


if __name__ == "__main__":
    main()
