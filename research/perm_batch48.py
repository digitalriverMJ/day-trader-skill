"""G5 shuffle test for batch 48's OF-2 (Card 46 + whale minute), the only line that passed G1-G4 and G6.
As written in run_batch48.py: p <= 0.05, run on a weekend. The null world is permutation_test.py's: each
day's 1-minute bars after the first are put in a random order (each keeps its own gap, shape and volume),
so the open, the close, the daily file (and so Card 46's arming and stretch) are unchanged, but any
intraday pattern, including where the big-volume minutes fall, is gone. Flow and volume tables are rebuilt
from the shuffled bars. Statistic: mean daily account return at 1 cent (1% risk, at most 4x), all days.

    RESEARCH_DATA=... python3 perm_batch48.py [n_shuffles] [seed]
Numbers print to the screen only.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import index_engine as ie  # noqa: E402
import permutation_test as pt  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_fabio_bootcamp as fb  # noqa: E402


def stat(days, daily, alld):
    ft = b48.flow_tables(days)
    res = b47.stretch_trades(days, daily, b47.nr_gate(daily), b48.of2_ok(days, ft))
    per = fb.acct_multi(res, b47.COMM, 0.01, False)[0]
    return sum(per.get(d, 0.0) for d in alld) / len(alld), len(res)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 48
    days, _prev = ie.load("QQQ")
    daily = b47.daily_rows("QQQ")
    alld = [d for d, _ in days]
    real, nt = stat(days, daily, alld)
    print("real OF-2: mean %+.5f%%/day, %d trades" % (real * 100, nt), flush=True)
    null = []
    for k in range(n):
        sh = [(d, pt.shuffle_tuples(bars, random.Random("%d-%d-%s" % (seed, k, d.isoformat())))) for d, bars in days]
        m, _ = stat(sh, daily, alld)
        null.append(m)
        if (k + 1) % 20 == 0 or k + 1 == n:
            p = pt.p_value(real, null)
            xs = sorted(null)
            print("after %d shuffles: shuffles mean %+.5f%%, 95th pct %+.5f%%, max %+.5f%% | p %.3f %s"
                  % (k + 1, sum(xs) / len(xs) * 100, xs[int(0.95 * (len(xs) - 1))] * 100, xs[-1] * 100, p,
                     "G5 pass" if p <= 0.05 else "G5 FAIL"), flush=True)


if __name__ == "__main__":
    main()
