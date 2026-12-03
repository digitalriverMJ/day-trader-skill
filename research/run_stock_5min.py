"""Stock cards on 5-minute bars, LONG ONLY, on the NO-HINDSIGHT list: each day, the 100 most-traded
Nasdaq stocks by 14-day dollar volume known that morning (ROOT/top100_by_day.json, price > $5,
average volume > 1M shares). Nov 2021 - Dec 2026. Research only. Asked by Jose on 3 Dec 2026.

Card 28 end-of-day reversal (Baltussen, Da, Soebhag): sort by return from yesterday's close to 15:00;
  at 15:30 buy the losers (lowest fifth, and the 3 worst), sell at the close. Early-close days skipped.
Card 44 gap-up continuation (guanalyser): stocks opening > 0.44% above yesterday's close; buy at
  09:45 (after the first 15 minutes), sell at the close. All gaps, and gaps of 0.44%-5% only.
Card 39 prior-day high breakout (nocap.trade): opened below yesterday's high, first 5-minute close
  above it -> buy the next bar's open. ASSUMED (Judgment): stop at the signal bar's low, target 2R,
  else the close; entries until 15:00.
Fade extreme drops (Zawadowski, Andor & Kertesz 2006, Reported): a 30-minute drop of at least 2%
  that is at least 6x the stock's average 30-minute move at that time of day (previous 20 days);
  buy the next bar's open, sell at the close. Checked 10:00-15:00, one trade per stock per day.
Half-hour pattern (Heston, Korajczyk & Sadka 2010): at each half hour from 10:00, buy the fifth of
  stocks whose return in that same half hour was highest on average over the previous 20 days;
  sell 30 minutes later. Shown with and without costs.

Each day's result = equal-weight average of that day's trades (1x the account, split evenly).
Costs per trade: $0.0035 a share + 1 cent slippage, each side.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))
COMM, SLIP = 0.0035, 0.01
SPLIT = "2025-01-01"


def net(e, x):
    return (x - SLIP) / (e + SLIP) - 1 - 2 * COMM / e


def days_of(sym):
    by = collections.OrderedDict()
    for y in range(2021, 2027):
        p = os.path.join(ROOT, "s5", "%s-%d.json" % (sym, y))
        if not os.path.exists(p):
            continue
        try:
            rows = json.load(open(p))
        except ValueError:
            continue
        for b in rows:
            by.setdefault(cm.ny_date(b[0]).isoformat(), []).append(b)
    return by


def slot(d, b):
    return (b[0] - cm.ts_at(cm.pdate(d), "09:30")) // 300      # 0 = 09:30 bar, 6 = 10:00, 66 = 15:00, 72 = 15:30


def per_stock(sym, members):
    """Signals and outcomes for one stock on the days it is in the list."""
    days = days_of(sym)
    keys = list(days)
    out = {"c28": [], "c44": [], "c39": [], "fade": [], "hh": []}
    slot_abs = collections.deque(maxlen=20)      # per day: {slot: |30-min return|}
    hh_hist = collections.deque(maxlen=20)       # per day: {half-hour index: return}
    for i, d in enumerate(keys):
        bars = days[d]
        bs = {slot(d, b): b for b in bars}
        today_abs, today_hh = {}, {}
        for s in range(6, 78):
            if s in bs and s - 6 in bs:
                today_abs[s] = abs(bs[s - 1][4] / bs[s - 6][1] - 1) if s - 1 in bs else None
        for h in range(0, 13):
            a, z = 6 * h, 6 * h + 5
            if a in bs and z in bs:
                today_hh[h] = bs[z][4] / bs[a][1] - 1
        if i > 0 and d in members and sym in members[d] and len(bars) >= 70:
            prev = days[keys[i - 1]]
            pc, pdh = prev[-1][4], max(b[2] for b in prev)
            o, close = bars[0][1], bars[-1][4]
            early = cm.pdate(d) in cm.EARLY
            # Card 28
            if not early and 65 in bs and 72 in bs:
                out["c28"].append((d, bs[65][4] / pc - 1, net(bs[72][1], close)))
            # Card 44
            g = o / pc - 1
            if g > 0.0044 and 3 in bs:
                out["c44"].append((d, g, net(bs[3][1], close)))
            # Card 39
            if o < pdh:
                for k in range(len(bars) - 1):
                    b, nb = bars[k], bars[k + 1]
                    if slot(d, nb) > 66:
                        break
                    if b[4] > pdh:
                        e, stop = nb[1], b[3]
                        if e > stop:
                            r = e - stop
                            tgt, px = e + 2 * r, close
                            for c in bars[k + 1:]:
                                if c[3] <= stop:
                                    px = min(stop, c[1])
                                    break
                                if c[2] >= tgt:
                                    px = max(tgt, c[1]) if c is nb else tgt
                                    break
                            out["c39"].append((d, net(e, px), ((px - SLIP) - (e + SLIP) - 2 * COMM) / r))
                        break
            # Fade extreme drops
            if len(slot_abs) >= 10:
                for s in range(6, 67):
                    if s not in bs or s - 6 not in bs or s + 1 not in bs:
                        continue
                    hist = [x.get(s) for x in slot_abs if x.get(s)]
                    if len(hist) < 10:
                        continue
                    move = bs[s][4] / bs[s - 6][1] - 1
                    if move <= -0.02 and abs(move) >= 6 * sum(hist) / len(hist):
                        out["fade"].append((d, net(bs[s + 1][1], close)))
                        break
            # Half-hour pattern
            if len(hh_hist) >= 20:
                for h in range(1, 13):
                    if h in today_hh:
                        hist = [x[h] for x in hh_hist if h in x]
                        if len(hist) >= 15:
                            a = bs[6 * h][1]
                            g2 = today_hh[h]
                            out["hh"].append((d, h, sum(hist) / len(hist), g2, g2 - 2 * (SLIP + COMM) / a))
        slot_abs.append(today_abs)
        hh_hist.append(today_hh)
    return out


def tstat(xs):
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) or 1e-12
    return m / (sd / math.sqrt(n))


def summary(name, per_day, ntr):
    ds = sorted(per_day)
    rets = [per_day[d] for d in ds]
    if len(rets) < 3:
        print("  %-44s too few days" % name)
        return
    eq = pk = 1.0
    mdd = 0.0
    yrs = {}
    for r, d in zip(rets, ds):
        eq *= 1 + r
        pk = max(pk, eq)
        mdd = max(mdd, 1 - eq / pk)
        yrs.setdefault(d[:4], []).append(r)
    ho = [r for r, d in zip(rets, ds) if d >= SPLIT]
    by = " ".join("%s %+.0f%%" % (y, (math.prod(1 + x for x in v) - 1) * 100) for y, v in sorted(yrs.items()))
    print("  %-44s trades %6d days %4d avg/day %+.3f%% t %5.2f total %+8.1f%% maxDD %5.1f%% | 2025+ t %5.2f | %s" % (
        name, ntr, len(rets), 100 * sum(rets) / len(rets), tstat(rets), (eq - 1) * 100, mdd * 100, tstat(ho), by))


def main():
    members = {d: set(v) for d, v in json.load(open(os.path.join(ROOT, "top100_by_day.json"))).items()}
    names = sorted({s for v in members.values() for s in v})
    allr = {k: [] for k in ("c28", "c44", "c39", "fade", "hh")}
    missing = 0
    for s in names:
        if not os.path.exists(os.path.join(ROOT, "s5", "%s-2026.json" % s)):
            missing += 1
        o = per_stock(s, members)
        for k in allr:
            allr[k].extend((s,) + x for x in o[k])
    print("No-hindsight top-100 list, %d names (%d without 2026 files)\n" % (len(names), missing))

    def basket(rows, key_ret, pick=None):
        by = collections.defaultdict(list)
        for r in rows:
            by[r[1]].append(r)
        out, n = {}, 0
        for d, rs in by.items():
            if pick:
                rs = pick(rs)
            if rs:
                out[d] = sum(key_ret(r) for r in rs) / len(rs)
                n += len(rs)
        return out, n

    print("== Card 28 end-of-day reversal, long the losers 15:30 -> close")
    lo5 = lambda rs: sorted(rs, key=lambda r: r[2])[:max(3, len(rs) // 5)]
    summary("losers, lowest fifth", *basket(allr["c28"], lambda r: r[3], lo5))
    summary("3 worst losers", *basket(allr["c28"], lambda r: r[3], lambda rs: sorted(rs, key=lambda r: r[2])[:3]))
    summary("every stock 15:30 -> close (baseline)", *basket(allr["c28"], lambda r: r[3]))
    print("== Card 44 gap-up continuation, 09:45 -> close")
    summary("all gaps > 0.44%", *basket(allr["c44"], lambda r: r[3]))
    summary("gaps 0.44% to 5%", *basket([r for r in allr["c44"] if r[2] <= 0.05], lambda r: r[3]))
    print("== Card 39 prior-day high breakout (stop rule ASSUMED)")
    pd39, n39 = basket(allr["c39"], lambda r: r[2])
    summary("all breakouts, equal weight", pd39, n39)
    rs = [r[3] for r in allr["c39"]]
    if rs:
        print("      avg R %+.3f, win %.0f%%, trades %d" % (sum(rs) / len(rs), 100.0 * sum(1 for x in rs if x > 0) / len(rs), len(rs)))
    print("== Fade extreme drops, buy after the drop -> close")
    summary("all triggers, equal weight", *basket(allr["fade"], lambda r: r[2]))
    print("== Half-hour pattern, top fifth by same-half-hour history, hold 30 minutes")
    byslot = collections.defaultdict(list)
    for r in allr["hh"]:
        byslot[(r[1], r[2])].append(r)
    g, nt, cnt = collections.defaultdict(list), collections.defaultdict(list), 0
    for (d, h), rows in byslot.items():
        top = sorted(rows, key=lambda r: -r[3])[:max(3, len(rows) // 5)]
        bot = sorted(rows, key=lambda r: r[3])[:max(3, len(rows) // 5)]
        g[d].append(sum(r[4] for r in top) / len(top) - sum(r[4] for r in bot) / len(bot))
        nt[d].append(sum(r[5] for r in top) / len(top))
        cnt += len(top)
    summary("top fifth MINUS bottom fifth, no costs", {d: sum(v) / len(v) for d, v in g.items()}, cnt)
    summary("top fifth long only, WITH costs (12 trades/day)", {d: math.prod(1 + x for x in v) - 1 for d, v in nt.items()}, cnt)


if __name__ == "__main__":
    main()
