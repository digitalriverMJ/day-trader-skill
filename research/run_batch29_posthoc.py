"""Batch 29, POST-HOC information (written AFTER the first run of run_batch29.py; it decides nothing).

1. Where X4's market-on-close gain comes from: is Yahoo's close the official close (compared with the
   Alpaca daily close), and does the closing auction move in Card 2's direction on trades held to the
   close (signed official close / 15:59 bar close - 1)?
2. What the desk actually does: today's exit ticket went out at 15:54. Final exit at the 15:50 and 15:55
   bar opens (market, 1 cent) instead of the 15:59 close (12:50 / 12:55 on early closes).
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch29 as b  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def moc_source(sym, data):
    yc = b.yahoo_close(sym)
    rows = json.load(open(os.path.join(b.ROOT, "qqq", sym + "-daily.json")))
    al = {datetime.date.fromisoformat(r[0]): r[4] for r in rows}
    gaps = [abs(yc[d] - al[d]) for d, *_ in data if d in yc and d in al]
    signed = []
    for d, bars, _c, tg in data:
        tr, st = b.sim_day(bars, tg)
        if st["at_close"] and d in yc:
            side = 1 if tr[-1][2] > 0 else -1
            signed.append((d, side * (yc[d] / bars[-1][4] - 1)))
    xs = [x for _, x in signed]
    print("%s: |Yahoo close - Alpaca daily close| average %.4f, max %.4f (%d days)"
          % (sym, sum(gaps) / len(gaps), max(gaps), len(gaps)))
    print("%s: signed (official close / 15:59 close - 1), %d trades held to the close: avg %+.4f%% t %.2f; 2023+ t %.2f"
          % (sym, len(xs), 100 * sum(xs) / len(xs), rq.tstat(xs), rq.tstat([x for d, x in signed if d.year >= 2023])))


def early_exit(data, hhmm, early_hhmm):
    rets, dates, ntr = [], [], 0
    for d, bars, _c, tg in data:
        cut = cm.ts_at(d, early_hhmm if d in cm.EARLY else hhmm)
        k = next((i for i, x in enumerate(bars) if x[0] >= cut), len(bars) - 1)
        tr, st = b.sim_day(bars, tg)
        if st["at_close"]:
            e, _x, s, se, _sx = tr[-1]
            tr[-1] = (e, bars[k][1], s, se, 0.01)
        ntr += len(tr)
        rets.append(b.leg_return(tr))
        dates.append(d)
    b.show("final exit at the %s open (1 cent)" % hhmm, rets, dates, ntr)


def main():
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        data = c2.signals(days, prev)
        moc_source(sym, data)
        if sym == "QQQ":
            early_exit(data, "15:50", "12:50")
            early_exit(data, "15:55", "12:55")


if __name__ == "__main__":
    main()
