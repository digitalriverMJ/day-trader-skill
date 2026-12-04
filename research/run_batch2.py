"""Strategy batch 2 (Jose, 4 Dec 2026). Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN.

Gates (all must pass): costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026;
2023+ hold-out positive with t >= 2; beats its control.

F. Big-drop bounce on QQQ, long only (Jose's NVIDIA-bounce idea, on the index). QQQ 1-minute SIP bars.
   The day qualifies when QQQ trades at least 1.5% below the previous close (dividend-adjusted) at any
   time between 09:30 and 11:00 (F2: 2.5%). On 5-minute bars from 09:45, the "low bar" is the 5-minute
   bar with the day's lowest low so far. After the day qualifies, the first 5-minute bar that closes
   above the low bar's high (without making a new low itself) is the turn: buy at the next 5-minute
   bar's open. Entries until 12:00. Stop = the day's low so far minus 1 cent.
   F1: ride to the close. F1t: target = the previous close, else the close. Risk 1% a trade, <= 4x.
   Control Fc: on the same days buy the 11:00 open, stop at the day's low so far minus 1 cent, close.
G. Calendar days for Cards 2 and 46 (no new rule; a filter counts only if it helps in BOTH 2016-2022
   and 2023+): options-expiry Fridays (third Friday), the last and the first trading day of a month,
   and the trading day before a market holiday (a weekday is skipped before the next session).
I. Card 46 (narrow-range opening band) on the five biggest Nasdaq stocks at the START of 2016 (no
   hindsight: AAPL, GOOGL, MSFT, AMZN, META), LONG ONLY (stock rule), each stock's own daily bars and
   bands; 1-minute SIP bars, raw prices with split-adjusted look-backs (AAPL 4:1 31 Aug 2020, AMZN 20:1
   6 Jun 2022, GOOGL 20:1 18 Jul 2022). One shared account: each trade risks 0.5% of equity, each
   position at most 0.8x equity (five at most 4x); a day's trades are summed.
   Control Ic: buy each stock's open on its armed days, same stop distance, trailing and close.
Same-minute rule: a minute touching the stop and the target counts as the stop.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_card36_46 as rc  # noqa: E402
import run_nvda_cards as nv  # noqa: E402
import run_qqq_more as rq  # noqa: E402

D = datetime.date
SPLITS = {"AAPL": [(D(2020, 8, 31), 4.0)], "AMZN": [(D(2022, 6, 6), 20.0)], "GOOGL": [(D(2022, 7, 18), 20.0)],
          "MSFT": [], "META": []}
BIG5 = ("AAPL", "GOOGL", "MSFT", "AMZN", "META")


def five(bars, t0):
    g = {}
    for k, b in enumerate(bars):
        g.setdefault((b[0] - t0) // 300, []).append(k)
    out = []
    for key in sorted(g):
        ks = g[key]
        out.append({"i0": ks[0], "i1": ks[-1], "h": max(bars[k][2] for k in ks), "l": min(bars[k][3] for k in ks),
                    "c": bars[ks[-1]][4]})
    return out


def bounce(days, prev, drop, mode):
    res = {}
    for d, bars in days:
        ds = d.isoformat()
        if ds not in prev:
            continue
        pc = prev[ds][0] - prev[ds][1]
        t11, t945, t12 = cm.ts_at(d, "11:00"), cm.ts_at(d, "09:45"), cm.ts_at(d, "12:00")
        qual = [k for k, b in enumerate(bars) if b[0] < t11 and b[3] <= pc * (1 - drop)]
        if not qual:
            continue
        q0 = qual[0]
        if mode == "control":
            i11 = rq.idx_at(bars, d, "11:00")
            if i11 is None:
                continue
            stop = min(b[3] for b in bars[:i11]) - 0.01
            px, how = b1.sim(bars, i11, 1, bars[i11][1], stop, None)
            res[d] = (1, bars[i11][1], stop, px, how)
            continue
        fb = five(bars, bars[0][0])
        low_bar = None
        for j, f in enumerate(fb):
            t = bars[f["i0"]][0]
            if low_bar is None or f["l"] < low_bar["l"]:
                low_bar = f
                continue
            if t < t945 or f["i1"] < q0:
                continue
            if t >= t12 or j + 1 >= len(fb):
                break
            if f["c"] > low_bar["h"]:
                k = fb[j + 1]["i0"]
                entry = bars[k][1]
                stop = min(b[3] for b in bars[:k]) - 0.01
                if entry - stop <= 0.01:
                    break
                px, how = b1.sim(bars, k, 1, entry, stop, pc if mode == "target" and pc > entry else None)
                res[d] = (1, entry, stop, px, how)
                break
    return res


def calendar_flags(alld):
    flags = {}
    for i, d in enumerate(alld):
        f = set()
        if d.weekday() == 4 and 15 <= d.day <= 21:
            f.add("opex Friday")
        if i + 1 < len(alld) and alld[i + 1].month != d.month:
            f.add("last day of month")
        if i > 0 and alld[i - 1].month != d.month:
            f.add("first day of month")
        if i + 1 < len(alld):
            nxt, wd = alld[i + 1], d + datetime.timedelta(days=1)
            while wd.weekday() >= 5:
                wd += datetime.timedelta(days=1)
            if nxt > wd:
                f.add("day before a holiday")
        flags[d] = f
    return flags


def big5(control=False):
    per, trades, per_sym = {}, 0, {}
    for sym in BIG5:
        days, prev = ie.load(sym)
        daily = json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))
        nv.SPLITS = SPLITS[sym]
        res = nv.card46(days, daily, control=control)
        mine = {}
        for d, ts in res.items():
            for side, entry, stop, px, how in ts:
                if side < 0:
                    continue
                e, x = entry + 0.01, px - 0.01
                rps = abs(entry - stop)
                sh = min(0.8 / e, 0.005 / rps)
                r = (x - e) * sh - 2 * 0.0035 * sh
                per[d] = per.get(d, 0.0) + r
                mine[d] = mine.get(d, 0.0) + r
                trades += 1
        per_sym[sym] = mine
    return per, trades, per_sym


def main():
    days, prev = ie.load()
    alld = [d for d, _ in days]
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))

    print("== F. Big-drop bounce on QQQ (long only, risk 1%, <= 4x)")
    for drop in (0.015, 0.025):
        for mode, nm in (("close", "F1 turn -> close"), ("target", "F1t turn -> prior close"), ("control", "Fc buy 11:00")):
            res = bounce(days, prev, drop, mode)
            hows = {}
            for v in res.values():
                hows[v[4]] = hows.get(v[4], 0) + 1
            print("  drop %.1f%% %s: %d trades, exits %s" % (drop * 100, nm, len(res), hows))
            rq.run_risk(("%.1f%% " % (drop * 100)) + nm[:24], res, alld)

    print("\n== G. Calendar days (Card 2, Card 46)")
    fl = calendar_flags(alld)
    s, rets, dates = ie.card2_all(days, prev, 0.0035, 0.01)
    c2 = {d: r for d, r in zip(dates, rets) if r != 0.0}
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    r46, d46, _ = rc.account(rc.card46_days(days, daily), 0.0035, 0.01)
    c46 = dict(zip(d46, r46))
    for nm, per in (("Card 2", c2), ("Card 46", c46)):
        b1.split_line(nm + " all days", per, alld, lambda d: True)
        for tag in ("opex Friday", "last day of month", "first day of month", "day before a holiday"):
            b1.split_line(nm + " " + tag, per, alld, lambda d, t=tag: t in fl[d])
            b1.split_line(nm + " NOT " + tag, per, alld, lambda d, t=tag: t not in fl[d])

    print("\n== I. Card 46 on AAPL, GOOGL, MSFT, AMZN, META (long only, 0.5% risk, <= 0.8x each)")
    for control in (False, True):
        per, n, per_sym = big5(control)
        nm = "Ic control: buy the open" if control else "I Card 46 big five"
        print("  %s: %d trades" % (nm, n))
        s = rq.line(nm, "$0.0035 + 1 cent", alld, per)
        print("      by year:", s["by_year"])
        if not control:
            for sym, m in per_sym.items():
                rq.line("   " + sym, "$0.0035 + 1 cent", alld, m)


if __name__ == "__main__":
    main()
