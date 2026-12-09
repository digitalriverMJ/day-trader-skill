"""Strategy batch 73: S26-1 Noon Curve and its first-hour sibling S6-2 (scout run 22, slot 6 third lap).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close.

Source (Reported, search snippets only; TradingView pages cannot be read here): the "Noon Curve" script, built
on NQ futures 1-minute data (2004 or 2008 to 2026). Window 08:00-12:00 New York; it tags which morning extreme
printed first and draws an afternoon "first-break" probability on each ("High First = bearish AM tendency;
Low First = bullish AM tendency"; conviction labels at 70% and 83%). No trade rule, stop, exit or costs in
the source. S6-2 (edgeful "first hour by rejection", scout run 6) is the same idea on the first hour.

QQQ translation (Judgment, every number fixed now; we have no 08:00-09:30 bars, so the window starts 09:30):
Data: QQQ 1-minute SIP bars 2016-2026 (SPY for travel). Early-close days skipped. 1x the account per trade.
N  (S26-1) Morning box = the 09:30-11:59 minutes: high H, low L. "High first" = the first minute that made H
   comes before the first minute that made L (and the mirror). The tendency is toward the extreme printed
   LAST: high first -> bearish -> a sell stop 1 cent below L; low first -> bullish -> a buy stop 1 cent above
   H. The order rests from the 12:00 minute until the 14:59 minute (no fill: no trade). A minute that opens
   beyond the level fills at its open, else at the level. Stop = the box midpoint (H + L) / 2, never moved;
   stop first if the entry minute also reaches it; a minute opening beyond the stop exits at its open. No
   target. Out at the open of the 15:55 minute. One trade a day.
F  (S6-2) The same rule on the first hour: box = 09:30-10:29, orders from 10:30 to 14:59, stop at the
   first-hour midpoint, out 15:55.
Controls and information (each line):
 plain   the same box, buy stop above H and sell stop below L together, the first to fill (a minute that
         reaches both with its open inside: the level nearer the open); same stop and exit. G3 requires the
         line to beat it on t (the order filter has to add something).
 random  for every trade, a random entry minute on the same day at or after its fill (before 15:00), same
         side, same stop distance in %, out 15:55; 20 seeds, mean. G3 requires beating it.
 mirror  information: the stop entry at the extreme printed FIRST instead.
 odds    information: on days where the plain line fills, how often the first break is on the side the
         order predicts (the source's own statistic; the source claims 70% or more on many days).
 size    information: the line split by morning range (% of the 09:30 open) in terciles, cut points fixed
         on 2016-2022 days only.
Costs $0.0035 a share + 1 cent each side (also 2 cents).
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats random and plain, positive at 2 cents;
  G4 SPY positive; G6 positive at 2x commission + 2 cents; G5 shuffle only for a D1 line (not in market hours).
  D1 / D2 / D3 as before. Stocks (long only) are not run in this batch.
Prior (Judgment): low. At noon price usually sits near the extreme printed last, so the source's first-break
odds are partly just distance; what matters here is whether the break follows through to the close. The
nearest tested idea (S10-1, batch 53, morning up then buy the afternoon) had no edge.
"""
import bisect
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402
import run_batch72 as b72  # noqa: E402

SEEDS = 20
FAR = 1e9
LINES = (("N", "12:00", "S26-1 Noon Curve, break of the extreme printed last"),
         ("F", "10:30", "S6-2 first hour, break of the extreme printed last"))


def box(d, bars, t_end):
    te = cm.ts_at(d, t_end)
    s0 = bisect.bisect_left([b[0] for b in bars], te)
    am = bars[:s0]
    if len(am) < 55 or s0 >= len(bars):
        return None
    H = max(b[2] for b in am)
    L = min(b[3] for b in am)
    iH = next(i for i, b in enumerate(am) if b[2] == H)
    iL = next(i for i, b in enumerate(am) if b[3] == L)
    return H, L, iH, iL, s0, am[0][1]


def stop_fill(b, side, lvl):
    o = b[1]
    if side > 0:
        if o >= lvl:
            return o
        if b[2] >= lvl:
            return lvl
    else:
        if o <= lvl:
            return o
        if b[3] <= lvl:
            return lvl
    return None


def trade_day(d, bars, t_end, mode):
    bx = box(d, bars, t_end)
    if not bx:
        return None
    H, L, iH, iL, s0, _o = bx
    if iH == iL:
        return None
    pred = -1 if iH < iL else 1
    ek = b65.exit_index(bars, d, 1)
    t15 = cm.ts_at(d, "15:00")
    mid = (H + L) / 2.0
    up, dn = H + 0.01, L - 0.01
    sides = (pred,) if mode == "with" else (-pred,) if mode == "mirror" else (1, -1)
    for j in range(s0, min(ek, len(bars))):
        b = bars[j]
        if b[0] >= t15:
            return None
        fills = [(s, stop_fill(b, s, up if s > 0 else dn)) for s in sides]
        fills = [(s, p) for s, p in fills if p is not None]
        if not fills:
            continue
        if len(fills) == 2:
            s, p = fills[0] if up - b[1] <= b[1] - dn else fills[1]
        else:
            s, p = fills[0]
        x, how, _xj = b72.manage(bars, j, s, p, mid, s * FAR, ek)
        return {"e": j, "px": p, "x": x, "how": how, "side": s, "stop": mid, "tgt": s * FAR,
                "pred": pred, "t": b[0]}
    return None


def run(days, t_end, mode):
    res, tr, alld, size = {}, {}, [], {}
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        alld.append(d)
        bx = box(d, bars, t_end)
        if bx:
            size[d] = (bx[0] - bx[1]) / bx[5]
        a = trade_day(d, bars, t_end, mode)
        if a:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld, size


def control(tr, alld):
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b73-%d" % s)
        res = {}
        for d, (bars, tl) in tr.items():
            a = tl[0]
            ts1 = [x[0] for x in bars]
            ek = b65.exit_index(bars, d, 1)
            z = min(bisect.bisect_left(ts1, cm.ts_at(d, "15:00")), ek)
            if a["e"] >= z:
                continue
            kk = rng.randrange(a["e"], z)
            px = bars[kk][1]
            sd = abs(a["stop"] / a["px"] - 1)
            sg = a["side"]
            stop = px * (1 - sd) if sg > 0 else px * (1 + sd)
            res[d] = [(px, b72.manage(bars, kk, sg, px, stop, sg * FAR, ek)[0], float(sg))]
        f = b64.qstats(res, alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random entries at/after the fill", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def main():
    q, _p = ie.load("QQQ")
    s, _p = ie.load("SPY")
    print("==== QQQ %s to %s" % (q[0][0], q[-1][0]))
    for tag, te, name in LINES:
        print("\n==== %s: box 09:30 to %s, orders %s to 15:00, stop at the box midpoint, out 15:55" % (tag, te, te))
        res, tr, alld, size = run(q, te, "with")
        line = b47.show_1x(name, res, alld)
        pres, ptr, _a, _s = run(q, te, "either")
        plain = b47.show_1x("  plain: first break either side", pres, alld)
        b47.show_1x("  info: mirror (extreme printed first)", run(q, te, "mirror")[0], alld)
        same = sum(1 for _b, tl in ptr.values() if tl[0]["side"] == tl[0]["pred"])
        print("  info: odds: the first break is on the predicted side on %.1f%% of %d days with a break"
              % (100.0 * same / len(ptr), len(ptr)))
        ctl = control(tr, alld)
        hits = [tl[0] for _b, tl in tr.values()]
        print("  exits: stop %.0f%% | 15:55 %.0f%% | trades long %d, short %d"
              % (100.0 * sum(1 for a in hits if a["how"] == "stop") / len(hits),
                 100.0 * sum(1 for a in hits if a["how"] == "time") / len(hits),
                 sum(1 for a in hits if a["side"] > 0), sum(1 for a in hits if a["side"] < 0)))
        cut = sorted(v for d, v in size.items() if d.year < 2023)
        c1, c2 = cut[len(cut) // 3], cut[2 * len(cut) // 3]
        for lab, lo, hi in (("small", -1.0, c1), ("middle", c1, c2), ("large", c2, 1e9)):
            sub = {d: v for d, v in res.items() if lo <= size.get(d, -9) < hi}
            f, b, a = b64.qstats(sub, alld)
            print("  info: size %-6s (%.2f%% to %.2f%%) | trades %4d | total %+6.1f%% t %5.2f | 2016-22 %+6.1f%% | 2023+ %+6.1f%%"
                  % (lab, max(lo, 0) * 100, min(hi, 1) * 100, len(sub), f.get("total_pct", 0.0), f.get("t", 0.0),
                     a.get("total_pct", 0.0), b.get("total_pct", 0.0)))
        sres, _t, sdays, _z = run(s, te, "with")
        sp = b47.show_1x("  SPY travel: same rule", sres, sdays)
        g6 = cs.g6(name, res)
        b48.verdict(name, line, ctl, sp[0.01][0]["total_pct"] > 0, g6, plain=plain)


if __name__ == "__main__":
    main()
