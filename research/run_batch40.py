"""Strategy batch 40: combining weak QQQ lines, and their mirror images, into one account (Jose, 5 Dec
2026: "matching the ones that reach t 2.3 or t 2.5 ... to see if they work together in some
combination", "ok go ahead with the combination test", and "maybe our strategies work also in the
reverse market ... reversed").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. No new trading rule is
invented here: every member is a line we already tested, rebuilt trade by trade by pool_series.py
(which must reproduce each line's printed full-period numbers, or the line is left out).

Why a strict design (Judgment): with about 108 ideas tested, some lines reach t 2-2.5 by luck, so a
mix of the best-looking lines also looks good by luck; the walk-forward learner already showed that
choosing on past data did not improve Cards 2 or 46. So the members are chosen ONLY from 2016-2022
results by a fixed rule, and the mix is judged ONLY on 2023-2026.

The pool: every QQQ line that pool_series.build() returns (gated QQQ lines of batches 1-39, the named
QQQ lines of the near-miss inventory families, and the Card 2, Card 46 and O1 base lines), each as
written AND as its MIRROR (same entry and exit times and prices, opposite side; QQQ may be traded both
ways). Lines flagged incumbent (Card 2, Card 46, O1 and their variants) are marked.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return,
on each member's own trades scaled by its weight (so a mirror pays its own costs).

Selection (2016-01-01 to 2022-12-31 only, 1 cent, daily account returns, every day counted):
 S1  candidates: members with t >= 2.0 in 2016-2022.
 S2  greedy by that t, highest first: a candidate joins if the correlation of its 2016-2022 daily
     returns with every member already chosen is at most 0.5; at most 8 members.
 S3  weights: inverse of each member's 2016-2022 daily standard deviation, scaled to sum to 1; each
     member trades its own sizes times its weight (the mix never exceeds the largest member's size).
Lines (two answers):
 MIX-N  the near misses only: incumbents (Card 2, Card 46, O1 and their variants) left out of the pool.
 MIX-A  the whole pool, incumbents included.
Control: C-rand, 200 random picks (seed 40) of the same number of members from the same pool (mirrors
included), weighted the same way; their median 2023+ t.
Gates for each line, judged on 2023-01-01 to the end of the data:
 G1  2023+ positive with t >= 2 (1 cent).
 G2  2023+ t above Card 2 alone's 2023+ t (it must add to what already runs).
 G3  2023+ t above the median of C-rand.
 G4  2023+ positive at 2 cents.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a shadow mix (nothing more; no card changes).
 D2  Positive in 2023+ at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive in 2023+ at 1 cent: failed, kept with its cause.
 Two lines count as two ideas in the tally.
Information (no gates): the members chosen, their 2016-2022 t and weights, and whether each is a mirror;
the same mixes with equal weights; with the S1 threshold at 1.5; with mirrors left out of the pool (does
reversing add anything?); the 2016-2022 numbers of each mix (in-sample, for reference only).
"""
import datetime
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import index_engine as ie  # noqa: E402
import pool_series as ps  # noqa: E402

COMM = 0.0035
SPLIT = datetime.date(2023, 1, 1)
TMIN, RHO, KMAX = 2.0, 0.5, 8
NRAND, SEED = 200, 40


def tstat(xs):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) or 1e-12
    return m / (sd / math.sqrt(n))


def sd(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) or 1e-12


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = math.sqrt(sum((x - ma) ** 2 for x in a))
    vb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb or 1e-12)


def series(trades, days, slip, w=1.0):
    per = {d: ie.day_return([(e, x, s * w) for e, x, s in v], COMM, slip) for d, v in trades.items()}
    return [per.get(d, 0.0) for d in days]


def with_mirrors(pool, mirrors=True):
    out = {}
    for k, v in pool.items():
        out[k] = dict(v, mirror=False)
        if mirrors:
            out[k + "~mirror"] = dict(v, mirror=True,
                                      trades={d: [(e, x, -s) for e, x, s in t] for d, t in v["trades"].items()})
    return out


def select(pool, pre, tmin=TMIN):
    cands = []
    for k, v in pool.items():
        r = series(v["trades"], pre, 0.01)
        t = tstat(r)
        if t >= tmin:
            cands.append((t, k, r))
    cands.sort(key=lambda c: (-c[0], c[1]))
    chosen = []
    for t, k, r in cands:
        if len(chosen) >= KMAX:
            break
        if all(corr(r, r2) <= RHO for _t, _k, r2 in chosen):
            chosen.append((t, k, r))
    return chosen


def weights(chosen, equal=False):
    if not chosen:
        return {}
    inv = {k: (1.0 if equal else 1.0 / sd(r)) for _t, k, r in chosen}
    tot = sum(inv.values())
    return {k: v / tot for k, v in inv.items()}


def mix(pool, w, days, slip):
    out = [0.0] * len(days)
    for k, wk in w.items():
        for i, r in enumerate(series(pool[k]["trades"], days, slip, wk)):
            out[i] += r
    return out


def summary(xs, days):
    s = ie.stats(xs, days)
    return s["total_pct"], s["t"], s["max_dd_pct"]


def run_line(name, pool, pre, post, card2_post_t, tmin=TMIN, equal=False, gated=True):
    chosen = select(pool, pre, tmin)
    w = weights(chosen, equal)
    print("\n== %s: %d candidates chosen (pool %d)" % (name, len(chosen), len(pool)))
    for t, k, _r in chosen:
        print("   %-52s pre-2023 t %5.2f weight %.3f%s%s" % (pool[k]["label"][:52], t, w[k],
              " MIRROR" if pool[k]["mirror"] else "", " incumbent" if pool[k].get("incumbent") else ""))
    if not w:
        print("   no member reached the threshold")
        return None
    res = {}
    for slip in (0.01, 0.02):
        a = summary(mix(pool, w, pre, slip), pre)
        b = summary(mix(pool, w, post, slip), post)
        res[slip] = b
        print("   %d c | 2016-22 (in-sample) %+7.1f%% t %5.2f dd %4.1f%% | 2023+ %+7.1f%% t %5.2f dd %4.1f%%"
              % (round(slip * 100), a[0], a[1], a[2], b[0], b[1], b[2]))
    if not gated:
        return res
    rng = random.Random(SEED)
    keys = sorted(pool)
    ts = []
    for _ in range(NRAND):
        pick = rng.sample(keys, len(chosen))
        rr = [(0.0, k, series(pool[k]["trades"], pre, 0.01)) for k in pick]
        ts.append(summary(mix(pool, weights(rr, equal), post, 0.01), post)[1])
    ts.sort()
    med = ts[len(ts) // 2]
    b1, b2 = res[0.01], res[0.02]
    g1 = b1[0] > 0 and b1[1] >= 2
    g2 = b1[1] > card2_post_t
    g3 = b1[1] > med
    g4 = b2[0] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a shadow mix"
    elif b1[0] > 0:
        v = "D2 near miss: recorded, not proposed"
    else:
        v = "D3 FAIL"
    print("   control C-rand median 2023+ t %.2f (10th %.2f, 90th %.2f); Card 2 alone 2023+ t %.2f"
          % (med, ts[len(ts) // 10], ts[(9 * len(ts)) // 10], card2_post_t))
    print("   %s: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % (name, "pass" if g1 else "FAIL", "pass" if g2 else "FAIL", "pass" if g3 else "FAIL",
             "pass" if g4 else "FAIL", v))
    return res


def main():
    base = ps.build()
    days = ps.qqq_days()
    pre = [d for d in days if d < SPLIT]
    post = [d for d in days if d >= SPLIT]
    print("pool_series: %d lines rebuilt (%d incumbent); QQQ days %s to %s (%d before 2023, %d from 2023)"
          % (len(base), sum(1 for v in base.values() if v.get("incumbent")), days[0], days[-1], len(pre), len(post)))
    c2 = series(base["card2"]["trades"], post, 0.01)
    card2_post_t = tstat(c2)
    full = with_mirrors(base)
    near = {k: v for k, v in full.items() if not v.get("incumbent")}
    run_line("MIX-N near misses only", near, pre, post, card2_post_t)
    run_line("MIX-A whole pool", full, pre, post, card2_post_t)
    print("\n==== information")
    run_line("info: MIX-N equal weights", near, pre, post, card2_post_t, equal=True, gated=False)
    run_line("info: MIX-A equal weights", full, pre, post, card2_post_t, equal=True, gated=False)
    run_line("info: MIX-N threshold t >= 1.5", near, pre, post, card2_post_t, tmin=1.5, gated=False)
    run_line("info: MIX-A threshold t >= 1.5", full, pre, post, card2_post_t, tmin=1.5, gated=False)
    nm = {k: v for k, v in with_mirrors(base, mirrors=False).items() if not v.get("incumbent")}
    run_line("info: MIX-N without mirrors", nm, pre, post, card2_post_t, gated=False)
    run_line("info: MIX-A without mirrors", with_mirrors(base, mirrors=False), pre, post, card2_post_t, gated=False)


if __name__ == "__main__":
    main()
