"""Strategy batch 1 (Jose asked for a strategy hunt on 4 Dec 2026). QQQ 1-minute SIP bars 2016-2026.
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN; nothing below was tuned on the results.

Gates (all must pass): costs $0.0035/share + 1 cent each side (also shown at 2 cents); t >= 3 over
2016-2026; 2023+ hold-out positive with t >= 2; beats its control.

A. Market intraday momentum (Gao, Han, Li & Zhou, JFE 2018, vol. 129: Reported, verified citation).
   r1 = return from the previous close (dividend-adjusted) to 10:00. At the start of the last half-hour
   (15:30; 12:30 on early-close days) go long if r1 > 0, short if r1 < 0; exit at the close. 1x equity.
   A2: trade only when r1 and r12 (the 15:00-15:30 return) have the same sign (the paper's second
   predictor).
B. Hedging-demand intraday momentum (Baltussen, Da, Lammers & Martens, JFE 2021, vol. 142: Reported,
   verified citation). r_rod = return from the previous close to 15:30. At 15:30 trade in its
   direction to the close. B1: any move; B2: only if |r_rod| >= 1%; B3: only if |r_rod| >= 2%.
C. Leveraged-ETF rebalancing (Judgment: the flows land in the last minutes, so a later entry):
   at 15:45 (12:45 early close) trade in the direction of the move since the previous close if it is
   at least 1%; exit at the close.
   Controls for A-C: always long the last half-hour; and a coin flip (fixed seed) for the direction.
D. Gaps on QQQ (classic; Judgment on the details). gap = 09:30 open / previous close - 1.
   D1 gap fade: 0.3% <= |gap| <= 1.5%: at the open trade against the gap; target = the previous close;
      stop = the same distance beyond the open (1:1); else out at the close. Risk 1%, at most 4x.
   D2 gap and go: |gap| >= 0.5% and at 10:00 price is still beyond the open in the gap's direction:
      enter with the gap at the 10:00 minute's open; stop = the day's extreme so far (low for an up gap);
      ride to the close. Risk 1%, at most 4x. Control D2c: the same without the 10:00 confirmation
      (enter at the open, stop at the previous close).
E. Fear filter for Cards 2 and 46 (VIX close of the previous day, known before the open; Yahoo ^VIX).
   Results split at VIX 20 and at VIX 25; a filter counts only if it helps in BOTH 2016-2022 and 2023+.
Same-minute rule: a minute touching the stop and the target counts as the stop.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def at_offset(d, mins_before_close):
    h, m = map(int, cm.close_hhmm(d).split(":"))
    t = h * 60 + m - mins_before_close
    return "%02d:%02d" % (t // 60, t % 60)


def last_part(days, prev, kind, mins=30, thr=0.0, seed=1):
    rng = random.Random(seed)
    res = {}
    for d, bars in days:
        ds = d.isoformat()
        if ds not in prev:
            continue
        pc = prev[ds][0] - prev[ds][1]
        ie_ = rq.idx_at(bars, d, at_offset(d, mins))
        i10 = rq.idx_at(bars, d, "10:00")
        if ie_ is None or i10 is None or ie_ < 2:
            continue
        r1 = bars[i10 - 1][4] / pc - 1
        rod = bars[ie_ - 1][4] / pc - 1
        side = 0
        if kind == "A1":
            side = (r1 > 0) - (r1 < 0)
        elif kind == "A2":
            i_h = rq.idx_at(bars, d, at_offset(d, 60))
            if i_h is None:
                continue
            r12 = bars[ie_ - 1][4] / bars[i_h - 1][4] - 1
            side = (r1 > 0) - (r1 < 0) if (r1 > 0) == (r12 > 0) and r1 != 0 and r12 != 0 else 0
        elif kind == "B":
            side = ((rod > 0) - (rod < 0)) if abs(rod) >= thr else 0
        elif kind == "long":
            side = 1
        elif kind == "coin":
            side = rng.choice((1, -1))
        if side:
            res[d] = [(bars[ie_][1], bars[-1][4], float(side))]
    return res


def sim(bars, k, side, entry, stop, target):
    for i in range(k, len(bars)):
        o, h, lo = bars[i][1], bars[i][2], bars[i][3]
        if i > k and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o, "gap"
        if (side > 0 and lo <= stop) or (side < 0 and h >= stop):
            return stop, "stop"
        if target is not None and ((side > 0 and h >= target) or (side < 0 and lo <= target)):
            return target, "target"
    return bars[-1][4], "close"


def gaps(days, prev, kind):
    res = {}
    for d, bars in days:
        ds = d.isoformat()
        if ds not in prev:
            continue
        pc = prev[ds][0] - prev[ds][1]
        o = bars[0][1]
        g = o / pc - 1
        sg = 1 if g > 0 else -1
        if kind == "D1" and 0.003 <= abs(g) <= 0.015:
            side, stop = -sg, o + sg * abs(o - pc)
            px, how = sim(bars, 0, side, o, stop, pc)
            res[d] = (side, o, stop, px, how)
        elif kind == "D2" and abs(g) >= 0.005:
            i10 = rq.idx_at(bars, d, "10:00")
            if i10 is None or (bars[i10 - 1][4] - o) * sg <= 0:
                continue
            entry = bars[i10][1]
            stop = min(b[3] for b in bars[:i10]) if sg > 0 else max(b[2] for b in bars[:i10])
            if (entry - stop) * sg <= 0.01:
                continue
            px, how = sim(bars, i10, sg, entry, stop, None)
            res[d] = (sg, entry, stop, px, how)
        elif kind == "D2c" and abs(g) >= 0.005:
            if (o - pc) * sg <= 0.01:
                continue
            px, how = sim(bars, 0, sg, o, pc, None)
            res[d] = (sg, o, pc, px, how)
    return res


def eq_line(name, res, alld, all_costs=False):
    for label, comm, slip in rq.COSTS if all_costs else rq.COSTS[:2]:
        per = {d: ie.day_return(v, comm, slip) for d, v in res.items()}
        s = rq.line(name, label, alld, per)
        if label == rq.COSTS[0][0]:
            print("      by year:", s["by_year"])


def split_line(name, per, alld, keep):
    """per: {date: return}; keep(date) -> bool. Prints 2016-2022 and 2023+ separately."""
    for lab, part in (("2016-2022", [d for d in alld if d.year < 2023]), ("2023+", [d for d in alld if d.year >= 2023])):
        xs = [per[d] for d in part if d in per and keep(d)]
        n = len(xs)
        m = sum(xs) / n if n else 0
        print("  %-40s %-9s trades %4d avg %+.3f%% t %5.2f" % (name, lab, n, 100 * m, rq.tstat(xs)))


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))

    print("== A. Market intraday momentum (first half-hour -> last half-hour)")
    eq_line("A1 sign of r1", last_part(days, prev, "A1"), alld, True)
    eq_line("A2 r1 and r12 agree", last_part(days, prev, "A2"), alld)
    print("\n== B. Hedging-demand momentum (prev close -> 15:30, ride to close)")
    for thr, nm in ((0.0, "B1 any move"), (0.01, "B2 |move| >= 1%"), (0.02, "B3 |move| >= 2%")):
        eq_line(nm, last_part(days, prev, "B", thr=thr), alld, thr == 0.01)
    print("\n== C. Leveraged-ETF rebalancing (15:45, |move| >= 1%)")
    eq_line("C 15:45 with the day's move", last_part(days, prev, "B", mins=15, thr=0.01), alld, True)
    print("\n== controls for A-C")
    eq_line("always long last 30 min", last_part(days, prev, "long"), alld)
    eq_line("coin flip last 30 min", last_part(days, prev, "coin"), alld)

    print("\n== D. Gaps (risk 1%, at most 4x)")
    for kind, nm in (("D1", "D1 gap fade to prior close"), ("D2", "D2 gap and go (10:00 confirm)"),
                     ("D2c", "D2c control: go at the open")):
        res = gaps(days, prev, kind)
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        print("  %s: %d trades, exits %s" % (nm, len(res), hows))
        rq.run_risk(nm[:28], res, alld)

    print("\n== E. VIX filter on Cards 2 and 46 (previous day's VIX close)")
    vix = json.load(open(os.path.join(ie.ROOT, "vix_daily.json")))
    vkeys = sorted(vix)

    def vprev(d):
        ds = d.isoformat()
        k = [x for x in vkeys if x < ds]
        return vix[k[-1]] if k else None
    vp = {d: vprev(d) for d in alld}
    s, rets, dates = ie.card2_all(days, prev, 0.0035, 0.01)
    c2 = {d: r for d, r in zip(dates, rets) if r != 0.0}
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    r46, d46, _ = rc.account(rc.card46_days(days, daily), 0.0035, 0.01)
    c46 = dict(zip(d46, r46))
    for nm, per in (("Card 2", c2), ("Card 46", c46)):
        split_line(nm + " all days", per, alld, lambda d: True)
        for lvl in (20, 25):
            split_line(nm + " VIX < %d" % lvl, per, alld, lambda d, lv=lvl: vp[d] is not None and vp[d] < lv)
            split_line(nm + " VIX >= %d" % lvl, per, alld, lambda d, lv=lvl: vp[d] is not None and vp[d] >= lv)


if __name__ == "__main__":
    main()
