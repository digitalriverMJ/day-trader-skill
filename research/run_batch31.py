"""Strategy batch 31: does batch 22's near miss travel to other benchmarks? (Jose, 4 Dec 2026: "keep
looking"). Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Background (Verified, our own runs): batch 21's control T5m, re-tested as batch 22's F1, follows QQQ when
its move since the open runs ahead of what SPY's move predicts (z > 2 from a 60-day beta and residual
sigma): +220%, t 3.43, 2016-2026, but 2023+ t 1.85 (fails that gate). It is POST-HOC (a control that did
well), the mirror trade on SPY lost (t -3.69) and it lost on days Card 2 was flat. Mechanism, if any
(Judgment): news specific to the Nasdaq giants keeps moving QQQ for hours. If that is real, QQQ's run
ahead of OTHER benchmarks should also continue; if F1 was luck in one pair, other pairs should not work.

G1  F1's rule exactly, benchmark IWM (Russell 2000 small caps): beta of QQQ's open-to-close return on
    IWM's over the previous 60 days, sigma = the residual's standard deviation. From 10:00 to 15:00 each
    minute z = ((QQQ close / QQQ 09:30 open - 1) - beta (IWM close / IWM 09:30 open - 1)) /
    (sigma sqrt(minutes since 09:30 / 390)); z > +2 -> long QQQ at the next minute's open, z < -2 ->
    short; out at the next minute's open after z crosses 0, else at the close. One trade a day, 1x.
G2  the same with DIA (the Dow 30) as the benchmark.
Fill check: G1d / G2d with every fill one minute later (must stay positive).
Controls (each G must beat both): F3 (QQQ's own move, no benchmark; batch 22: t 1.61) and C-coin (the
    same days, entry and exit minutes as G1, with a random side, seed 31; the same for G2).
Information: F1 (SPY) re-run as a check against batch 22; long / short legs; results on days Card 2 is
    flat; correlations of daily results with F1 and with Card 2; days when F1 and G1 (or G2) trade the same
    side. Travel to SPY is not re-run: batch 22's mirror trade on SPY already lost (that counts against
    the idea and is kept in mind).
Decision rules, written before the run:
D1  If G1 AND G2 each pass the gates (t >= 3 over 2016-2026; 2023+ positive with t >= 2; beat F3 and
    C-coin; one minute late still positive), propose to Jose a SHADOW variant of this family, labelled as
    coming from a post-hoc finding. Nothing is traded without his yes.
D2  If both are positive with t >= 2 but either misses a gate: the mechanism has support, F1 stays a near
    miss, nothing is proposed.
D3  If either is negative or below t 1: F1 is most likely specific to the SPY pair (luck); the family is
    closed and recorded with that cause.
Gates (unchanged): costs $0.0035/share + 1 cent each side (also 2 cents). QQQ, IWM and DIA 1-minute SIP
bars 2016-2026 (qqq_fetch.py with SYM=IWM and SYM=DIA).
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch22 as b22  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def coin(res, seed):
    rng = random.Random(seed)
    out = {}
    for d in sorted(res):
        e, x, _s = res[d][0]
        out[d] = [(e, x, rng.choice((-1.0, 1.0)))]
    return out


def daily(res, alld):
    r = {d: ie.day_return(v, 0.0035, 0.01) for d, v in res.items()}
    return [r.get(d, 0.0) for d in alld], r


def main():
    qd, qprev = ie.load("QQQ")
    bench = {s: ie.load(s)[0] for s in ("SPY", "IWM", "DIA")}
    alld = [d for d, _ in qd]
    print("QQQ %s to %s, %d days; benchmark days: %s\n"
          % (alld[0], alld[-1], len(alld), {s: len(v) for s, v in bench.items()}))
    f1 = b22.follow(qd, bench["SPY"])
    g1 = b22.follow(qd, bench["IWM"])
    g2 = b22.follow(qd, bench["DIA"])
    f3 = b22.follow(qd, bench["SPY"], own=True)
    runs = [("G1 follow QQQ-vs-IWM, z 2", g1),
            ("G1d one minute late", b22.follow(qd, bench["IWM"], late=1)),
            ("G1L long trades only", {d: v for d, v in g1.items() if v[0][2] > 0}),
            ("G1S short trades only", {d: v for d, v in g1.items() if v[0][2] < 0}),
            ("C-coin on G1's trades, random side", coin(g1, 31)),
            ("G2 follow QQQ-vs-DIA, z 2", g2),
            ("G2d one minute late", b22.follow(qd, bench["DIA"], late=1)),
            ("G2L long trades only", {d: v for d, v in g2.items() if v[0][2] > 0}),
            ("G2S short trades only", {d: v for d, v in g2.items() if v[0][2] < 0}),
            ("C-coin on G2's trades, random side", coin(g2, 31)),
            ("F3 control: QQQ's own move", f3),
            ("F1 check: QQQ-vs-SPY (batch 22)", f1)]
    for nm, res in runs:
        print("  %s: %d trades" % (nm, len(res)))
        b1.eq_line(nm, res, alld)
    print("\n== information: overlap")
    _, c2r, c2d = ie.card2_all(qd, qprev, 0.0035, 0.01)
    c2 = dict(zip(c2d, c2r))
    vf1, rf1 = daily(f1, alld)
    vc2 = [c2.get(d, 0.0) for d in alld]
    for nm, res in (("G1 (IWM)", g1), ("G2 (DIA)", g2)):
        v, r = daily(res, alld)
        print("  %s: correlation with F1 %.2f, with Card 2 %.2f" % (nm, b22.corr(v, vf1), b22.corr(v, vc2)))
        same = [d for d in res if d in f1 and res[d][0][2] == f1[d][0][2]]
        print("  %s: days also traded by F1 on the same side: %d of %d" % (nm, len(same), len(res)))
        rest = {d: x for d, x in r.items() if c2.get(d, 0.0) == 0.0}
        rq.line(nm + " on days Card 2 is flat", "$0.0035 + 1 cent", alld, rest)
        only = {d: x for d, x in r.items() if d not in f1}
        rq.line(nm + " on days F1 does not trade", "$0.0035 + 1 cent", alld, only)


if __name__ == "__main__":
    main()
