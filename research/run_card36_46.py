"""Cards 36 and 46 on QQQ 1-minute SIP bars, 2016-2026.

Card 36 (Zarattini and Aziz 2023, SSRN 4416622): first 5-minute bar up -> long at the 09:35 open,
down -> short, doji -> none. Stop at the first bar's low (long) / high (short). Target +10R.
Else flat at the close. Paper sizing: risk 1% of equity, at most 4x leverage.

Card 46 (Crabel narrow range, Ewan Li rule): armed if yesterday was NR4, NR7 or an inside day.
stretch = mean over the previous 10 sessions of min(high - open, open - low).
Bands = today's open +/- stretch. 09:30-10:29: first touch of a band enters (long upper, short lower).
Stop = the other band (1R = 2 x stretch). Once 1R in profit the stop trails 1R behind the best price.
Flat at 15:59. Sizing: risk 1% of equity, at most 4x (not stated in the card; same as Card 36).

Within a minute that touches both stop and target, the stop counts. Gaps through the stop fill at the open.
"""
import datetime
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

D = datetime.date


def sim(bars, start_i, side, entry, stop, target=None, trail_r=None, end_i=None):
    """Walk minutes from start_i (entry filled at `entry` during/at start of bar start_i)."""
    r0 = abs(entry - stop)
    best = entry
    end_i = len(bars) - 1 if end_i is None else end_i
    for k in range(start_i, end_i + 1):
        o, h, l, c = bars[k][1], bars[k][2], bars[k][3], bars[k][4]
        if k > start_i:
            if (side > 0 and o <= stop) or (side < 0 and o >= stop):
                return o, "gap"
        if (side > 0 and l <= stop) or (side < 0 and h >= stop):
            return stop, "stop"
        if target is not None and ((side > 0 and h >= target) or (side < 0 and l <= target)):
            return target, "target"
        if trail_r is not None:
            best = max(best, h) if side > 0 else min(best, l)
            if side > 0 and best - entry >= r0:
                stop = max(stop, best - r0)
            if side < 0 and entry - best >= r0:
                stop = min(stop, best + r0)
    return bars[end_i][4], "close"


def card36_day(bars):
    if len(bars) < 10:
        return None
    o, c = bars[0][1], bars[4][4]
    lo = min(b[3] for b in bars[:5])
    hi = max(b[2] for b in bars[:5])
    if c == o:
        return None
    side = 1 if c > o else -1
    entry = bars[5][1]
    stop = lo if side > 0 else hi
    if (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
        return None
    r = abs(entry - stop)
    px, how = sim(bars, 5, side, entry, stop, target=entry + side * 10 * r)
    return side, entry, stop, px, how


def card46_days(days, daily):
    drow = {r[0]: i for i, r in enumerate(daily)}
    out = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 12:
            continue
        y = daily[i - 1]
        rng = lambda r: r[2] - r[3]
        nr4 = rng(y) <= min(rng(daily[k]) for k in range(i - 4, i))
        nr7 = rng(y) <= min(rng(daily[k]) for k in range(i - 7, i))
        inside = y[2] <= daily[i - 2][2] and y[3] >= daily[i - 2][3]
        if not (nr4 or nr7 or inside):
            continue
        stretch = sum(min(daily[k][2] - daily[k][1], daily[k][1] - daily[k][3]) for k in range(i - 10, i)) / 10
        if stretch <= 0:
            continue
        o = bars[0][1]
        up, dn = o + stretch, o - stretch
        t1030 = cm.ts_at(d, "10:30")
        res = None
        for k, b in enumerate(bars):
            if b[0] >= t1030:
                break
            hu, hd = b[2] >= up, b[3] <= dn
            if hu and hd:
                break  # both bands in one minute: order unknown, skip the day
            if hu or hd:
                side = 1 if hu else -1
                entry = max(up, b[1]) if side > 0 else min(dn, b[1])
                stop = dn if side > 0 else up
                last = len(bars) - 1
                t1559 = cm.ts_at(d, "15:59") if d not in cm.EARLY else cm.ts_at(d, "12:59")
                while last > 0 and bars[last][0] >= t1559:
                    last -= 1
                px, how = sim(bars, k, side, entry, stop, trail_r=True, end_i=last)
                res = (side, entry, stop, px, how)
                break
        if res:
            out[d] = res
    return out


def account(results, comm, slip, risk=0.01, lev=4.0):
    eq = 1.0
    rets, dates, rs = [], [], []
    for d in sorted(results):
        side, entry, stop, px, how = results[d]
        e, x = entry + side * slip, px - side * slip
        rps = abs(entry - stop)
        shares = min(lev / e, risk / rps)
        pnl = side * (x - e) * shares - 2 * comm * shares
        rets.append(pnl)
        dates.append(d)
        rs.append((side * (x - e) - 2 * comm) / rps)
    return rets, dates, rs


def report(name, results, days_all):
    hows = {}
    for v in results.values():
        hows[v[4]] = hows.get(v[4], 0) + 1
    print("==", name, "trades", len(results), "exits", hows)
    alld = [d for d, _ in days_all]
    for label, comm, slip in [("no slippage, $0.0005/sh", 0.0005, 0.0), ("$0.0035 + $0.001", 0.0035, 0.001),
                              ("$0.0035 + 1 cent", 0.0035, 0.01), ("$0.0035 + 2 cents", 0.0035, 0.02)]:
        for lo in (False, True):
            res = {d: v for d, v in results.items() if not lo or v[0] > 0}
            r, dts, rs = account(res, comm, slip)
            full = dict(zip(dts, r))
            daily = [full.get(d, 0.0) for d in alld]
            s = ie.stats(daily, alld)
            oos = [full.get(d, 0.0) for d in alld if d >= D(2024, 1, 1)]
            so = ie.stats(oos, [d for d in alld if d >= D(2024, 1, 1)])
            win = sum(1 for x in rs if x > 0) / len(rs) if rs else 0
            print("  %-26s %s | trades %4d win %2.0f%% avgR %+.3f | total %+.1f%% sharpe %.2f t %.2f maxDD %.1f%% | 2024+ %+.1f%% t %.2f"
                  % (label, "LONG-ONLY " if lo else "long+short", len(rs), win * 100, sum(rs) / max(1, len(rs)),
                     s["total_pct"], s["sharpe"], s["t"], s["max_dd_pct"], so["total_pct"], so["t"]))
            if label.startswith("$0.0035 + $0.001") and not lo:
                print("     by year:", s["by_year"])


if __name__ == "__main__":
    days, prev = ie.load()
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    r36 = {}
    for d, bars in days:
        x = card36_day(bars)
        if x:
            r36[d] = x
    report("CARD 36 QQQ 5-min opening bias", r36, days)
    report("CARD 46 QQQ NR4/NR7/inside ORB", card46_days(days, daily), days)
