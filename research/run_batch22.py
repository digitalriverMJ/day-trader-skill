"""Strategy batch 22: follow-up of a POST-HOC finding from batch 21 (4 Dec 2026). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. QQQ and SPY 1-minute SIP bars 2016-2026.

What happened: batch 21's pre-registered T5 (fade QQQ's divergence from SPY) lost (t -4.30). Its CONTROL
T5m (FOLLOW the divergence) made +220%, t 3.43, max drawdown 12.3%, but 2023+ only t 1.85 (fails the
2023+ gate). A control that does well is post-hoc: it was not the idea being tested. Under the program's
rules it needs its own pre-registered checks, written here before they run. Even if it passes, it stays
labelled post-hoc, and the proposal to Jose would be a paper shadow first, not a card.

F1  = T5m exactly: beta of QQQ's open-to-close return on SPY's over the previous 60 days; sigma = the
      residual's standard deviation. From 10:00 to 15:00 each minute z = ((QQQ close / QQQ 09:30 open - 1)
      - beta (SPY close / SPY 09:30 open - 1)) / (sigma sqrt(minutes since 09:30 / 390)). z > +2 -> long QQQ
      at the next minute's open; z < -2 -> short. Out at the next minute's open after z crosses back to 0,
      else at the 15:59 close. One trade a day, 1x.
F1d  the same, every fill one minute later (entry and the z-cross exit), a fill-realism check.
F1L / F1S  long trades only / short trades only.
F1-1.5 / F1-2.5  thresholds 1.5 and 2.5 (sensitivity: both must be positive; not a choice of threshold).
F1h  held to the close (no z-cross exit).
F2  travel: the same rule traded on SPY, using SPY's divergence from QQQ (beta of SPY on QQQ). Nearly the
    mirror image of F1, so a pass here is weak evidence; a fail would count against F1.
F3  is it only QQQ's own momentum? z = (QQQ close / open - 1) / (sigma_QQQ sqrt(minutes / 390)), sigma_QQQ =
    the standard deviation of QQQ's open-to-close returns over 60 days; |z| > 2 -> follow, same exit rule.
    F1 must beat F3 to show SPY adds anything.
F4  overlap with Card 2 (the live paper test): correlation of F1's and Card 2's daily results, and how
    often both trade the same day in the same direction at the close.
Gates (unchanged): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+
positive with t >= 2; beats its controls (F3, and the batch 21 fade); F1d stays positive; F2 not negative.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch20 as b20  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def follow(adays, bdays, thr=2.0, late=0, hold=False, own=False):
    """Trade `adays`' symbol in the direction of its divergence from `bdays`' symbol (or of its own move
    when own=True). Returns {date: [(entry, exit, side)]}."""
    bmap = dict(bdays)
    aoc, boc = b20.oc_table(adays), b20.oc_table(bdays)
    res = {}
    hist = []
    for d, bars in adays:
        bb = bmap.get(d)
        if bb and len(hist) >= 60:
            if own:
                xs = [h[0] for h in hist[-60:]]
                m = sum(xs) / 60
                beta, sig = 0.0, math.sqrt(sum((x - m) ** 2 for x in xs) / 59)
            else:
                beta, sig = b20.beta_sigma([h[0] for h in hist[-60:]], [h[1] for h in hist[-60:]])
            if beta is not None and sig and sig > 0:
                bclose = {x[0]: x[4] for x in bb}
                ao, bo = bars[0][1], bb[0][1]
                t10, t15 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:00")
                end = b3.last_i(d, bars)
                blast = bo
                side, k_in, k_out = 0, None, None
                for k in range(0, end - late):
                    t = bars[k][0]
                    blast = bclose.get(t, blast)
                    if t < t10:
                        continue
                    el = (t - bars[0][0]) / 60.0 + 1
                    z = ((bars[k][4] / ao - 1) - beta * (blast / bo - 1)) / (sig * math.sqrt(el / 390.0))
                    if k_in is None:
                        if t >= t15:
                            break
                        if abs(z) > thr:
                            side = 1 if z > 0 else -1
                            k_in = k + 1 + late
                    elif not hold and ((z <= 0) if side > 0 else (z >= 0)):
                        k_out = k + 1 + late
                        break
                if k_in is not None and k_in <= end:
                    x = bars[k_out][1] if k_out is not None and k_out <= end else bars[end][4]
                    res[d] = [(bars[k_in][1], x, float(side))]
        if d in aoc and d in boc:
            hist.append((aoc[d][1] / aoc[d][0] - 1, boc[d][1] / boc[d][0] - 1))
    return res


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb) if va and vb else 0.0


def main():
    qd, qprev = ie.load("QQQ")
    sd, _ = ie.load("SPY")
    alld = [d for d, _ in qd]
    print("QQQ and SPY %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    f1 = follow(qd, sd)
    for nm, res in (("F1 follow QQQ-vs-SPY, z 2", f1),
                    ("F1d one minute late", follow(qd, sd, late=1)),
                    ("F1L long trades only", {d: v for d, v in f1.items() if v[0][2] > 0}),
                    ("F1S short trades only", {d: v for d, v in f1.items() if v[0][2] < 0}),
                    ("F1-1.5 threshold 1.5", follow(qd, sd, thr=1.5)),
                    ("F1-2.5 threshold 2.5", follow(qd, sd, thr=2.5)),
                    ("F1h held to the close", follow(qd, sd, hold=True)),
                    ("F2 travel: SPY vs QQQ, on SPY", follow(sd, qd)),
                    ("F3 control: QQQ's own move", follow(qd, sd, own=True))):
        print("  %s: %d trades" % (nm, len(res)))
        b1.eq_line(nm, res, alld)
    print("\n== F4 overlap with Card 2")
    _, c2r, c2d = ie.card2_all(qd, qprev, 0.0035, 0.01)
    c2 = dict(zip(c2d, c2r))
    f1r = {d: ie.day_return(v, 0.0035, 0.01) for d, v in f1.items()}
    both = [d for d in alld if c2.get(d, 0.0) != 0.0 and d in f1r]
    print("  Card 2 trading days %d, F1 days %d, both %d" % (sum(1 for v in c2.values() if v), len(f1r), len(both)))
    print("  correlation of daily results (all days, 0 when flat): %.2f"
          % corr([c2.get(d, 0.0) for d in alld], [f1r.get(d, 0.0) for d in alld]))
    same = sum(1 for d in both if (c2[d] > 0) == (f1r[d] > 0))
    print("  on days both trade, same sign of result: %d of %d" % (same, len(both)))
    rest = {d: r for d, r in f1r.items() if c2.get(d, 0.0) == 0.0}
    rq.line("F1 on days Card 2 is flat", "$0.0035 + 1 cent", alld, rest)


if __name__ == "__main__":
    main()
