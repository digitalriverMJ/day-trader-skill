"""Card 2 and Card 46 on NVIDIA (NVDA) instead of QQQ. Asked by Jose on 4 Dec 2026. Research only:
the QQQ cards and the 8-week paper test are unchanged.

Data: NVDA 1-minute SIP bars 2016-01-04 .. 2026-12-02 (qqq_fetch.py with SYM=NVDA), raw prices so the
per-share costs are real. NVDA split 4:1 (20 Jul 2021) and 10:1 (10 Jun 2024): every look-back (previous
close, daily ranges, stretch) is put into the day's own share units first.
Rules exactly as the QQQ cards (index_engine.card2_all, run_card36_46.card46_days, card46_reentry):
  Card 2: noise band from the previous 14 days, checks at 10:00, 10:30, ... vs VWAP; 1x equity
          (and the paper's 2% volatility target, at most 4x).
  Card 46: armed after an NR4, NR7 or inside day; bands = open +/- 10-day stretch; first touch before
          10:30; stop at the other band; 1R trailing stop once 1R up; flat 15:59. 1% risk a trade, <= 4x.
  Card 46C: the same with re-entries before 10:30.
Stock rule (Jose): stock cards are LONG ONLY. Long+short lines are printed for reference only.
Controls (Judgment): Card 2 vs holding NVDA from the open to the close every day (1x);
  Card 46 vs buying the 09:30 open on the same armed days with the same stop distance, trail and close.
Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none).
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card46_reentry as cr  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_fabio_bootcamp as fb  # noqa: E402
import run_qqq_more as rq  # noqa: E402
import json  # noqa: E402

SPLITS = [(datetime.date(2021, 7, 20), 4.0), (datetime.date(2024, 6, 10), 10.0)]


def mult(d):
    """Shares today per share on 2016-01-01 (cumulative split factor in force on day d)."""
    m = 1.0
    for sd, f in SPLITS:
        if d >= sd:
            m *= f
    return m


def fix_prev(prev):
    """Previous close in today's share units."""
    out = {}
    for ds, (pc, div) in prev.items():
        d = cm.pdate(ds)
        y = d - datetime.timedelta(days=1)
        k = mult(d) / mult(y)
        out[ds] = (pc / k, div / k)
    return out


def card46(days, daily, until="10:30", max_trades=1, control=False):
    drow = {r[0]: i for i, r in enumerate(daily)}
    out = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 12:
            continue
        m = mult(d)
        loc = [[r[0]] + [x * mult(cm.pdate(r[0])) / m for x in r[1:5]] for r in daily[i - 12:i]]
        y = loc[-1]
        rng = lambda r: r[2] - r[3]  # noqa: E731
        nr4 = rng(y) <= min(rng(r) for r in loc[-4:])
        nr7 = rng(y) <= min(rng(r) for r in loc[-7:])
        inside = y[2] <= loc[-2][2] and y[3] >= loc[-2][3]
        if not (nr4 or nr7 or inside):
            continue
        stretch = sum(min(r[2] - r[1], r[1] - r[3]) for r in loc[-10:]) / 10
        if stretch <= 0:
            continue
        last = len(bars) - 1
        t1559 = cm.ts_at(d, "12:59" if d in cm.EARLY else "15:59")
        while last > 0 and bars[last][0] >= t1559:
            last -= 1
        o = bars[0][1]
        if control:
            px, how, _ = cr.sim_i(bars, 0, 1, o, o - 2 * stretch, last)
            out[d] = [(1, o, o - 2 * stretch, px, how)]
            continue
        up, dn = o + stretch, o - stretch
        t_until = cm.ts_at(d, until)
        trades, k = [], 0
        while k <= last and len(trades) < max_trades:
            b = bars[k]
            if b[0] >= t_until:
                break
            hu, hd = b[2] >= up, b[3] <= dn
            if hu and hd:
                break
            if not (hu or hd):
                k += 1
                continue
            side = 1 if hu else -1
            entry = max(up, b[1]) if side > 0 else min(dn, b[1])
            stop = dn if side > 0 else up
            px, how, kx = cr.sim_i(bars, k, side, entry, stop, last)
            trades.append((side, entry, stop, px, how))
            if how == "close":
                break
            k = kx + 1
        if trades:
            out[d] = trades
    return out


def trade_wins(res, long_only):
    ts = [t for v in res.values() for t in v if not long_only or t[0] > 0]
    w = sum(1 for t in ts if (t[3] - t[1]) * t[0] > 0.01)
    return len(ts), 100.0 * w / max(1, len(ts))


def main():
    days, prev = ie.load("NVDA")
    prev = fix_prev(prev)
    alld = [d for d, _ in days]
    daily = json.load(open(os.path.join(ie.ROOT, "qqq", "NVDA-daily.json")))
    print("NVDA %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))

    print("== Card 2 noise band on NVDA (1x equity unless said)")
    for lo in (False, True):
        for label, comm, slip in rq.COSTS:
            s, rets, dates = ie.card2_all(days, prev, comm, slip, long_only=lo)
            per = {d: r for d, r in zip(dates, rets) if r != 0.0}
            rq.line("Card 2 " + ("LONG ONLY" if lo else "long+short (ref)"), label, alld, per)
            if label == rq.COSTS[0][0]:
                print("      trades %d; by year: %s" % (s["trades"], s["by_year"]))
        s, rets, dates = ie.card2_all(days, prev, 0.0035, 0.01, long_only=lo, voltarget=True)
        per = {d: r for d, r in zip(dates, rets) if r != 0.0}
        rq.line("Card 2 vol-target " + ("LONG" if lo else "L+S"), "$0.0035 + 1 cent", alld, per)
    oc = {d: ie.day_return([(bars[0][1], bars[-1][4], 1.0)], 0.0035, 0.01) for d, bars in days}
    rq.line("control: hold NVDA open->close", "$0.0035 + 1 cent", alld, oc)
    print("      by year:", ie.stats([oc[d] for d in alld], alld)["by_year"])

    print("\n== Card 46 narrow-range ORB on NVDA (1% risk a trade)")
    for name, mx, lo_only in (("Card 46 LONG ONLY", 1, True), ("Card 46C LONG ONLY", 99, True),
                              ("Card 46 long+short (ref)", 1, False), ("Card 46C long+short (ref)", 99, False)):
        res = card46(days, daily, max_trades=mx)
        n, w = trade_wins(res, lo_only)
        print("  %s: %d trades, %.0f%% of trades win" % (name, n, w))
        for label, comm, slip in rq.COSTS:
            per, rs = fb.acct_multi(res, comm, slip, lo_only)
            s = rq.line(name, label, alld, per)
            if label == rq.COSTS[0][0]:
                print("      avg R %+.3f; by year: %s" % (sum(rs) / max(1, len(rs)), s["by_year"]))
    ctl = card46(days, daily, control=True)
    n, w = trade_wins(ctl, True)
    print("  control: buy the open on armed days, same stop/trail: %d trades, %.0f%% win" % (n, w))
    per, rs = fb.acct_multi(ctl, 0.0035, 0.01, True)
    s = rq.line("control 46: buy open, armed days", "$0.0035 + 1 cent", alld, per)
    print("      avg R %+.3f; by year: %s" % (sum(rs) / max(1, len(rs)), s["by_year"]))


if __name__ == "__main__":
    main()
