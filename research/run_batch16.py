"""Strategy batch 16 = library Card 27 (Jose, 4 Dec 2026: keep looking all day). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ and SPY 1-minute SIP bars 2016-2026.

Card 27, overnight return reversal in the first half-hour (Iwanaga & Sakemoto, "Intraday time series
reversal", 26 Nov 2025, SSRN 5807282; North American Journal of Economics and Finance, Sept 2026).
Reported (search summaries; the paper sites are blocked here): the overnight return (previous close to the
open) negatively predicts the first half-hour return of the S&P 500 ETF; stronger in market stress; weaker
after the 2010s and in the later pandemic phase; strongest on the long side (QuantSeeker recap). The
paper's own threshold is not available, so the sizes below are mine (Judgment), fixed before the run.

g = the 09:30 open / the previous close (dividend-adjusted) - 1.
Z1: every day with g != 0, trade AGAINST g at the 09:30 minute's open, out at the 09:59 minute's close. 1x.
Z2: only |g| >= 0.5%.   Z3: only |g| >= 1%.   Z1L: long side only (after a down gap), any size.
Z1d: Z1 entered one minute late (the 09:31 minute's open), a fill-realism check.
Z1v: Z1 split by the previous day's VIX close >= 20 vs < 20 (the paper: stronger in stress); counts as a
     filter only if the low-VIX part loses in BOTH 2016-2022 and 2023+.
Controls: Zc trade WITH the gap (Z1 reversed); Za always long 09:30-09:59.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its controls; must not fail on the other ETF (SPY is the paper's own market).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def first_half(days, prev, kind, thr=0.0, late=False):
    res = {}
    for d, bars in days:
        ds = d.isoformat()
        if ds not in prev:
            continue
        pc = prev[ds][0] - prev[ds][1]
        g = bars[0][1] / pc - 1
        i10 = rq.idx_at(bars, d, "10:00")
        if i10 is None or i10 < 20 or g == 0 or abs(g) < thr:
            continue
        side = -1.0 if g > 0 else 1.0
        if kind == "long" and side < 0:
            continue
        if kind == "with":
            side = -side
        if kind == "always":
            side = 1.0
        e = bars[1][1] if late else bars[0][1]
        res[d] = [(e, bars[i10 - 1][4], side)]
    return res


def main():
    vix = json.load(open(os.path.join(ie.ROOT, "vix_daily.json")))
    vkeys = sorted(vix)

    def vprev(d):
        ds = d.isoformat()
        lo, hi = 0, len(vkeys)
        while lo < hi:
            mid = (lo + hi) // 2
            if vkeys[mid] < ds:
                lo = mid + 1
            else:
                hi = mid
        return vix[vkeys[lo - 1]] if lo > 0 else None

    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("== %s %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        z1 = first_half(days, prev, "against")
        for nm, res in (("Z1 %s against the gap" % sym, z1),
                        ("Z2 %s |gap| >= 0.5%%" % sym, first_half(days, prev, "against", 0.005)),
                        ("Z3 %s |gap| >= 1%%" % sym, first_half(days, prev, "against", 0.01)),
                        ("Z1L %s long side only" % sym, first_half(days, prev, "long")),
                        ("Z1d %s one minute late" % sym, first_half(days, prev, "against", late=True)),
                        ("Zc %s control: with the gap" % sym, first_half(days, prev, "with")),
                        ("Za %s control: always long" % sym, first_half(days, prev, "always"))):
            b1.eq_line(nm, res, alld)
        per = {d: ie.day_return(v, 0.0035, 0.01) for d, v in z1.items()}
        vp = {d: vprev(d) for d in alld}
        b1.split_line("Z1v %s VIX >= 20" % sym, per, alld, lambda d: vp[d] is not None and vp[d] >= 20)
        b1.split_line("Z1v %s VIX < 20" % sym, per, alld, lambda d: vp[d] is not None and vp[d] < 20)
        print()


if __name__ == "__main__":
    main()
