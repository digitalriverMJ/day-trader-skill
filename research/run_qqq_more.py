"""More QQQ cards on 1-minute SIP bars, 2016-2026 (asked by Jose on 3 Dec 2026). Research only.

Fed-day reversal (Baglioni & Ribeiro, SSRN 4182628, from search summaries: Reported):
  on scheduled FOMC statement days, at 13:50 trade AGAINST QQQ's return since 13:50 the previous
  trading day; exit at the close. 1x equity.
Fed-morning drift (control, intraday slice of Lucca & Moench): long at the 09:30 open, out at 13:59.
Card 41 VWAP 5 closes: from 10:00, long after 5 straight 1-minute closes above VWAP, short after 5
  below; the opposite signal reverses; flat at 15:55. 1x equity.
Card 37 15-minute ORB: first break of the 09:30-09:44 range from 09:45 to 15:00, stop at the other
  side, ride to the close. Risk 1%, at most 4x (as Cards 36/46).
Card 38 first-hour breakout: same with the 09:30-10:29 range, entries 10:30-15:00.
Card 39 prior-day high/low: first 5-minute close above yesterday's high (day opened below it) ->
  long at the next 5-minute open; mirror for the low. ASSUMED (Judgment, not in the card): stop at
  the signal bar's low (short: high), target 2R, else the close; entries 09:35-15:00.
Costs: $0.0035 a share + 1 cent slippage per side unless shown. Within a minute that touches both
stop and target, the stop counts.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_card36_46 as rc  # noqa: E402

SPLIT = 2023
COSTS = [("$0.0035 + 1 cent", 0.0035, 0.01), ("$0.0035 + 2 cents", 0.0035, 0.02), ("no slippage", 0.0035, 0.0)]


def idx_at(bars, d, hhmm):
    t = cm.ts_at(d, hhmm)
    for k, b in enumerate(bars):
        if b[0] >= t:
            return k if b[0] < t + 300 else None
    return None


def last_before(bars, d, hhmm):
    t = cm.ts_at(d, hhmm)
    k = len(bars) - 1
    while k > 0 and bars[k][0] >= t:
        k -= 1
    return k


# ------------------------------------------------------------ whole-equity cards -> list of (date, trades)

def fed_reversal(days, fomc):
    out = {}
    for j in range(1, len(days)):
        d, bars = days[j]
        if d.isoformat() not in fomc:
            continue
        pd, pbars = days[j - 1]
        k, pk = idx_at(bars, d, "13:50"), idx_at(pbars, pd, "13:50")
        if k is None or pk is None:
            continue
        ret = bars[k][1] / pbars[pk][1] - 1
        side = -1.0 if ret > 0 else 1.0
        out[d] = [(bars[k][1], bars[-1][4], side)]
    return out


def fed_drift(days, fomc):
    out = {}
    for d, bars in days:
        if d.isoformat() in fomc:
            k = last_before(bars, d, "14:00")
            out[d] = [(bars[0][1], bars[k][4], 1.0)]
    return out


def card41(days):
    out = {}
    for d, bars in days:
        vw = ie.vwap_line(bars)
        t10 = cm.ts_at(d, "10:00")
        tflat = cm.ts_at(d, "15:54" if d not in cm.EARLY else "12:54")
        up = dn = 0
        cur, tgt = 0.0, []
        for i, b in enumerate(bars):
            up = up + 1 if b[4] > vw[i] else 0
            dn = dn + 1 if b[4] < vw[i] else 0
            if b[0] + 60 > t10:
                if up >= 5:
                    cur = 1.0
                elif dn >= 5:
                    cur = -1.0
            if b[0] >= tflat:
                cur = 0.0
            tgt.append(cur)
        out[d] = ie.run_positions(bars, tgt)
    return out


# ------------------------------------------------------------ risk-sized cards -> {date: (side, entry, stop, px, how)}

def range_breakout(days, minutes, start_hhmm):
    out = {}
    for d, bars in days:
        if len(bars) <= minutes:
            continue
        hi = max(b[2] for b in bars[:minutes])
        lo = min(b[3] for b in bars[:minutes])
        t_end = cm.ts_at(d, "15:00" if d not in cm.EARLY else "12:00")
        k0 = idx_at(bars, d, start_hhmm)
        if k0 is None or hi <= lo:
            continue
        for k in range(k0, len(bars)):
            b = bars[k]
            if b[0] >= t_end:
                break
            hu, hd = b[2] >= hi, b[3] <= lo
            if hu and hd:
                break
            if hu or hd:
                side = 1 if hu else -1
                entry = max(hi, b[1]) if side > 0 else min(lo, b[1])
                stop = lo if side > 0 else hi
                px, how = rc.sim(bars, k, side, entry, stop)
                out[d] = (side, entry, stop, px, how)
                break
    return out


def five_min(bars):
    """Aggregate 1-minute bars into 5-minute bars; keeps the index of each block's first minute."""
    out = []
    for k in range(0, len(bars) - 4, 5):
        blk = bars[k:k + 5]
        out.append((k, blk[0][1], max(b[2] for b in blk), min(b[3] for b in blk), blk[-1][4]))
    return out


def card39(days, daily):
    drow = {r[0]: i for i, r in enumerate(daily)}
    out = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if not i:
            continue
        pdh, pdl = daily[i - 1][2], daily[i - 1][3]
        o = bars[0][1]
        t_end = cm.ts_at(d, "15:00" if d not in cm.EARLY else "12:00")
        fb = five_min(bars)
        for j in range(len(fb) - 1):
            k, bo, bh, bl, bc = fb[j]
            nk = fb[j + 1][0]
            if bars[nk][0] >= t_end:
                break
            side = 0
            if o < pdh and bc > pdh:
                side, stop = 1, bl
            elif o > pdl and bc < pdl:
                side, stop = -1, bh
            if side:
                entry = bars[nk][1]
                if (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
                    break
                r = abs(entry - stop)
                px, how = rc.sim(bars, nk, side, entry, stop, target=entry + side * 2 * r)
                out[d] = (side, entry, stop, px, how)
                break
    return out


# ------------------------------------------------------------ reporting

def tstat(xs):
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) or 1e-12
    return m / (sd / math.sqrt(n))


def line(name, label, alld, per_day):
    """per_day: {date: account return}. Prints full-period and 2023+ figures."""
    tr = [per_day[d] for d in sorted(per_day)]
    daily = [per_day.get(d, 0.0) for d in alld]
    s = ie.stats(daily, alld)
    ho = [per_day[d] for d in sorted(per_day) if d.year >= SPLIT]
    sh = ie.stats([per_day.get(d, 0.0) for d in alld if d.year >= SPLIT], [d for d in alld if d.year >= SPLIT])
    print("  %-34s %-18s trades %4d win %3.0f%% avg %+.3f%% | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+6.1f%% t %5.2f (%d)"
          % (name, label, len(tr), 100.0 * sum(1 for x in tr if x > 0) / max(1, len(tr)), 100 * sum(tr) / max(1, len(tr)),
             s["total_pct"], tstat(tr), s["max_dd_pct"], sh["total_pct"], tstat(ho), len(ho)))
    return s


def run_equity(name, res, alld, long_only=False):
    for label, comm, slip in COSTS:
        pdays = {}
        for d, trades in res.items():
            tt = [t for t in trades if not long_only or t[2] > 0]
            if tt:
                pdays[d] = ie.day_return(tt, comm, slip)
        s = line(name + (" LONG" if long_only else ""), label, alld, pdays)
        if label == COSTS[0][0]:
            print("      by year:", s["by_year"])


def run_risk(name, res, alld, long_only=False):
    for label, comm, slip in COSTS:
        r = {d: v for d, v in res.items() if not long_only or v[0] > 0}
        rets, dts, rs = rc.account(r, comm, slip)
        s = line(name + (" LONG" if long_only else ""), label, alld, dict(zip(dts, rets)))
        if label == COSTS[0][0]:
            print("      by year:", s["by_year"], " avg R %+.3f" % (sum(rs) / max(1, len(rs))))


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    fomc = set(json.load(open(os.path.join(ie.ROOT, "fomc.json"))))
    print("QQQ %s to %s, %d days; %d FOMC statement days in range\n" % (alld[0], alld[-1], len(alld),
                                                                     sum(1 for d in alld if d.isoformat() in fomc)))
    print("== Fed-day reversal (13:50 -> close, against the last 24 hours)")
    fr = fed_reversal(days, fomc)
    run_equity("Fed-day reversal", fr, alld)
    run_equity("Fed-day reversal", fr, alld, long_only=True)
    print("== Fed-morning drift (control: long 09:30 -> 13:59 on FOMC days)")
    run_equity("Fed-morning drift", fed_drift(days, fomc), alld)
    print("== Card 41 VWAP 5 closes")
    c41 = card41(days)
    run_equity("Card 41", c41, alld)
    print("== Card 37 15-minute ORB to the close")
    run_risk("Card 37", range_breakout(days, 15, "09:45"), alld)
    print("== Card 38 first-hour breakout")
    run_risk("Card 38", range_breakout(days, 60, "10:30"), alld)
    print("== Card 39 prior-day high/low, 5-minute close, stop at signal bar, 2R (stop rule ASSUMED)")
    c39 = card39(days, daily)
    run_risk("Card 39", c39, alld)
    run_risk("Card 39", c39, alld, long_only=True)


if __name__ == "__main__":
    main()
