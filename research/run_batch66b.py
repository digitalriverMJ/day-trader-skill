"""Strategy batch 66b: the retest entry (modori-uri) with a workable stop. Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH (8 Dec 2026, after the close).

Why: in batch 66 the retest entry (E4) made NO trades in any version. Cause (a rule-design error, logged as
an incident): entering at the broken neck with the stop above the second high and the measured-move
target makes the reward slightly SMALLER than the risk by construction, so the CRV >= 1 rule skipped
every signal. This is not a market result. The Korean note Jose relayed ("retest fixes the ratio") implies
a tighter stop. Two stops, fixed now, everything else exactly batch 66's E4 (run_batch66.py docstring):
  retest: 0.10% above the high of the retest bar (the bar that came back to the neck and closed below it).
  mid: halfway between the neck and P1 (as batch 64's neck-break entry).
Candidates: stop {retest, mid} x tf {5, 15} x D {0.20, 0.30, 0.50%} x filter {A, R}; the version with the
highest t at 1 cent on 2016-2022 only (at least 40 trades there) is judged on everything, with the fixed
random-short control (entries at or after the signal), SPY, costs and G6, as in batch 66. Because this is a
second attempt at the same entry, a pass would also need the G5 shuffle test before any proposal.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cost_stress as cs  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch66 as b66  # noqa: E402


def main():
    C = {tf: b66.contexts("QQQ", tf) for tf in (5, 15)}
    alld = C[5][1]
    print("==== QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    print("\n==== all versions, 2016-2022 only (the choosing period), 1 cent")
    cand = {}
    for stop in ("retest", "mid"):
        b66.E4_STOP = stop
        for f in ("A", "R"):
            for tf in (5, 15):
                for D in b66.DROPS:
                    res, tr = b66.collect(C[tf][0], D, "E4", tf, f)
                    n_a = sum(1 for d in res if d.year < 2023)
                    sa = b64.qstats(res, alld)[2]
                    cand[(stop, f, tf, D)] = (res, tr, n_a, sa)
                    print("  E4 stop %-6s filter %s %2d-min drop %.2f%% | trades 2016-22 %4d | total %+6.1f%% t %5.2f"
                          % (stop, f, tf, D * 100, n_a, sa.get("total_pct", 0.0), sa.get("t", 0.0)))
    ok = [(k, v) for k, v in cand.items() if v[2] >= 40 and v[3]]
    if not ok:
        print("\n  no version with 40+ trades in 2016-2022")
        return
    (stop, f, tf, D), (res, tr, _n, _sa) = max(ok, key=lambda kv: kv[1][3]["t"])
    b66.E4_STOP = stop
    name = "M retest (modori-uri): stop %s filter %s %d-min drop %.2f%%" % (stop, f, tf, D * 100)
    print("\n-- chosen: %s" % name)
    line = b47.show_1x(name, res, alld)
    ctl = b66.control(C[tf][0], tr, alld)
    mres, _m = b66.collect(C[tf][0], D, "E4", tf, f, mirror=True)
    b47.show_1x("  info: mirror W long", mres, alld)
    n = max(len(tr), 1)
    print("  target first %.0f%%; stop %.0f%%; out at 15:55 %.0f%%"
          % tuple(sum(1 for t in tr.values() if t["how"] == h) / n * 100 for h in ("target", "stop", "time")))
    S = b66.contexts("SPY", tf)
    sres, _s = b66.collect(S[0], D, "E4", tf, f)
    sline = b47.show_1x("  SPY travel: same rule", sres, S[1])
    g6 = cs.g6(name, res)
    print("\n==== gates (G5 by run_batch66.py --g5 with E4_STOP set)")
    b48.verdict(name, line, ctl, sline[0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
