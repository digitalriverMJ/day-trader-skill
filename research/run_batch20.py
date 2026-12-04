"""Strategy batch 20: "look everywhere" sweep, stock ideas (Jose, 4 Dec 2026). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. 1-minute SIP bars 2016-2026 for 13 Nasdaq stocks and QQQ.
Stocks are long only (QQQ may be shorted as a hedge).

Sources (Reported, from search summaries; the paper sites are blocked here; details marked J are mine):
  S1 "Tug of war": Lou, Polk & Skouras, J. Financial Economics 2019. Stocks with high past-month intraday
     (open-to-close) returns keep earning high intraday returns; intraday alpha 1.35%/month, t 4.86, gross,
     broad universe. Found by three of the four search helpers.
  S2 Intraday betting against beta: Hendershott, Livdan & Rosch, JFE 2020 ("A tale of night and day");
     Insana, IRFA 2023. Beta is negatively related to returns while the market is open.
  S3 Stock-minus-QQQ residual reversal: the Avellaneda-Lee statistical-arbitrage tradition (a QuantConnect
     backtest; no intraday results with costs found).
  S4 One-minute extreme-move reversal: Q. Rev. Economics & Finance 2021 (Nasdaq-100 stocks: 31% of an
     extreme 1-minute move reverses the next minute; lasts 15-20 minutes); Zawadowski, Kertesz & Andor 2004
     (profits barely clear costs).

Universe (13): AAPL MSFT AMZN GOOGL META NVDA TSLA AMD INTC GILD CMCSA CSCO AMGN. Caution: chosen in 2026,
so it holds survivors; each rule is judged against a control drawn from the same 13.
oc(s, d) = the stock's 15:59 close / its 09:30 open - 1 (regular session; splits happen overnight so they
do not touch oc). A day's result = the sum of its trades.

S1 (J port): each day rank the stocks by the sum of their oc over the previous 20 trading days (each needs
   20 days); buy the top 3 at the 09:30 open, 1/3 of the account each, sell at the 15:59 close.
   S1h: S1 plus a 1x QQQ short open-to-close (hedged). S1b: the bottom 3 instead (contrast).
   Control S1c: all 13 stocks, 1/13 each, open to close every day.
S2 (J port): beta = cov(oc_stock, oc_QQQ) / var(oc_QQQ) over the previous 60 days. Each day buy the 3
   lowest-beta stocks at the open (1/3 each) and short QQQ at the open for (their average beta) x 1; all
   out at the close. Control S2x: the 3 highest-beta stocks with the same hedge rule.
S3 (J port): beta as in S2; sigma = standard deviation of the residual oc_stock - beta x oc_QQQ over the
   previous 60 days. From 10:00 to 15:00, each minute: res = (stock close / stock 09:30 open - 1)
   - beta x (QQQ close at that minute / QQQ 09:30 open - 1); z = res / (sigma x sqrt(minutes since 09:30
   / 390)). z < -2 -> buy the stock at the next minute's open, 1/13 of the account; out at the next minute's
   open after z >= 0, else at the 15:59 close. One trade per stock per day.
   Control S3m: the same with z > +2 -> buy (following the move instead of fading it).
S4 (J port): r = the minute's close / the previous minute's close - 1; s1 = standard deviation of all such
   1-minute returns over the previous 5 days (the first minute of each day excluded); v5 = the average
   minute volume over the previous 5 days. From 09:45 to 15:30, the first minute with r < -4 s1 and volume
   >= 3 v5 -> buy at the next minute's open, 1/13 of the account; stop 1 cent below the shock minute's low;
   out at the close of the 15th minute after entry (or the day's close). One a stock a day. Split days and
   the 5 days after are skipped (the volume average is wrong there).
   Control S4c: the same after an UP shock (r > +4 s1, same volume rule), buy.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its control.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch11 as b11  # noqa: E402
import run_qqq_more as rq  # noqa: E402

STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")
COSTS = rq.COSTS[:2]


def oc_table(days):
    return {d: (bars[0][1], bars[b3.last_i(d, bars)][4]) for d, bars in days}


def beta_sigma(xs, ys):
    """beta of xs on ys and the residual standard deviation."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    vy = sum((y - my) ** 2 for y in ys)
    if vy <= 0:
        return None, None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vy
    res = [x - b * y for x, y in zip(xs, ys)]
    mr = sum(res) / n
    return b, math.sqrt(sum((r - mr) ** 2 for r in res) / (n - 1))


def ret(e, x, size, comm, slip):
    return ie.day_return([(e, x, size)], comm, slip)


def cross_section(oc, qoc, alld):
    """Return {name: {cost label: {date: account return}}} for S1, S1h, S1b, S1c, S2, S2x."""
    out = {k: {lab: {} for lab, _, _ in COSTS} for k in ("S1", "S1h", "S1b", "S1c", "S2", "S2x")}
    hist = {s: [] for s in STOCKS}          # (date, oc)
    qhist = []                              # (date, oc)
    for d in alld:
        if d not in qoc:
            continue
        here = [s for s in STOCKS if d in oc[s]]
        mom, beta = {}, {}
        for s in here:
            h = hist[s]
            if len(h) >= 20:
                mom[s] = sum(r for _, r in h[-20:])
            if len(h) >= 60 and len(qhist) >= 60:
                qd = dict(qhist[-90:])
                pairs = [(r, qd[dd]) for dd, r in h[-60:] if dd in qd]
                if len(pairs) >= 50:
                    b, _ = beta_sigma([p[0] for p in pairs], [p[1] for p in pairs])
                    if b is not None:
                        beta[s] = b
        qo, qc = qoc[d]
        for lab, comm, slip in COSTS:
            if len(mom) >= 10:
                rank = sorted(mom, key=lambda s: mom[s])
                top, bot = rank[-3:], rank[:3]
                r_top = sum(ret(*oc[s][d], 1 / 3, comm, slip) for s in top)
                out["S1"][lab][d] = r_top
                out["S1h"][lab][d] = r_top + ret(qo, qc, -1.0, comm, slip)
                out["S1b"][lab][d] = sum(ret(*oc[s][d], 1 / 3, comm, slip) for s in bot)
                out["S1c"][lab][d] = sum(ret(*oc[s][d], 1 / 13, comm, slip) for s in here)
            if len(beta) >= 10:
                rank = sorted(beta, key=lambda s: beta[s])
                for nm, pick in (("S2", rank[:3]), ("S2x", rank[-3:])):
                    hb = sum(beta[s] for s in pick) / 3
                    out[nm][lab][d] = (sum(ret(*oc[s][d], 1 / 3, comm, slip) for s in pick)
                                       + ret(qo, qc, -hb, comm, slip))
        for s in here:
            o, c = oc[s][d]
            hist[s].append((d, c / o - 1))
        qhist.append((d, qc / qo - 1))
    return out


def residual_trades(sym, days, qdays_map, qoc, follow=False):
    """S3: {date: [(e, x, size)]} for one stock."""
    res = {}
    hist, qhist = [], {}
    for d, bars in days:
        qb = qdays_map.get(d)
        ready = len(hist) >= 60
        if ready and qb:
            pairs = [(r, qhist[dd]) for dd, r in hist[-60:] if dd in qhist]
            b, sig = beta_sigma([p[0] for p in pairs], [p[1] for p in pairs]) if len(pairs) >= 50 else (None, None)
            if b is not None and sig and sig > 0:
                qclose = {x[0]: x[4] for x in qb}
                qo = qb[0][1]
                so = bars[0][1]
                t10, t15 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:00")
                end = b3.last_i(d, bars)
                qlast = qo
                k_in = k_out = None
                for k in range(0, end):
                    t = bars[k][0]
                    qlast = qclose.get(t, qlast)
                    if t < t10:
                        continue
                    el = (t - bars[0][0]) / 60.0 + 1
                    z = ((bars[k][4] / so - 1) - b * (qlast / qo - 1)) / (sig * math.sqrt(el / 390.0))
                    if k_in is None:
                        if t >= t15:
                            break
                        if (z > 2.0) if follow else (z < -2.0):
                            k_in = k + 1
                    elif (z <= 0.0) if follow else (z >= 0.0):
                        k_out = k + 1
                        break
                if k_in is not None:
                    x = bars[k_out][1] if k_out is not None else bars[end][4]
                    res[d] = [(bars[k_in][1], x, 1 / 13)]
        if d in qoc:
            o, c = bars[0][1], bars[b3.last_i(d, bars)][4]
            hist.append((d, c / o - 1))
            qo_, qc_ = qoc[d]
            qhist[d] = qc_ / qo_ - 1
    return res


def shock_trades(sym, days, up=False):
    """S4: {date: [(entry, exit, 1/13)]} for one stock."""
    res = {}
    alld = [d for d, _ in days]
    sidx = [alld.index(x) for x in b11.SPLIT_DAYS.get(sym, []) if x in alld]
    past = []   # per day: (count, sum, sum of squares) of 1-minute returns, mean minute volume
    for n, (d, bars) in enumerate(days):
        rets = [bars[k][4] / bars[k - 1][4] - 1 for k in range(1, len(bars))]
        near_split = any(0 <= n - i <= 5 for i in sidx)
        if len(past) >= 5 and not near_split:
            N = sum(p[0] for p in past[-5:])
            S = sum(p[1] for p in past[-5:])
            SS = sum(p[2] for p in past[-5:])
            s1 = math.sqrt(max(0.0, (SS - S * S / N) / (N - 1)))
            v5 = sum(p[3] for p in past[-5:]) / 5
            t0, t1 = cm.ts_at(d, "09:45"), cm.ts_at(d, "15:30")
            end = b3.last_i(d, bars)
            for k in range(1, end):
                t = bars[k][0]
                if t < t0:
                    continue
                if t >= t1:
                    break
                r = rets[k - 1]
                hit = (r > 4 * s1) if up else (r < -4 * s1)
                if hit and bars[k][5] >= 3 * v5:
                    ke = k + 1
                    entry = bars[ke][1]
                    stop = bars[k][3] - 0.01
                    if entry - stop <= 0.01:
                        break
                    px, how = b3.sim_to(bars, ke, min(ke + 14, end), 1, entry, stop, None)
                    res[d] = [(entry, px, 1 / 13)]
                    break
        past.append((len(rets), sum(rets), sum(x * x for x in rets), sum(b[5] for b in bars) / len(bars)))
    return res


def main():
    qdays, _ = ie.load("QQQ")
    alld = [d for d, _ in qdays]
    qoc = oc_table(qdays)
    qmap = dict(qdays)
    print("QQQ %s to %s, %d days\n" % (alld[0], alld[-1], len(alld)))
    oc = {}
    s3 = {"S3": {}, "S3m": {}}
    s4 = {"S4": {}, "S4c": {}}
    for sym in STOCKS:
        days, _ = ie.load(sym)
        oc[sym] = oc_table(days)
        for nm, kw in (("S3", False), ("S3m", True)):
            for d, tr in residual_trades(sym, days, qmap, qoc, follow=kw).items():
                s3[nm].setdefault(d, []).extend(tr)
        for nm, kw in (("S4", False), ("S4c", True)):
            for d, tr in shock_trades(sym, days, up=kw).items():
                s4[nm].setdefault(d, []).extend(tr)
        print("  loaded %s: %d days" % (sym, len(days)))
        del days
    print()
    cs = cross_section(oc, qoc, alld)
    labels = {"S1": "S1 top 3 by 20-day intraday ret", "S1h": "S1h top 3, QQQ hedge",
              "S1b": "S1b bottom 3 (contrast)", "S1c": "S1c control: all 13 equal",
              "S2": "S2 3 lowest beta, QQQ hedge", "S2x": "S2x control: 3 highest beta"}
    for k in ("S1", "S1h", "S1b", "S1c", "S2", "S2x"):
        for lab, _, _ in COSTS:
            s = rq.line(labels[k], lab, alld, cs[k][lab])
            if lab == COSTS[0][0]:
                print("      by year:", s["by_year"])
    for nm, title in (("S3", "S3 residual z < -2, buy"), ("S3m", "S3m control: z > +2, buy"),
                      ("S4", "S4 1-min down shock, buy"), ("S4c", "S4c control: up shock, buy")):
        res = s3.get(nm) or s4.get(nm) or {}
        print("  %s: %d trades on %d days" % (title, sum(len(v) for v in res.values()), len(res)))
        for lab, comm, slip in COSTS:
            per = {d: ie.day_return(v, comm, slip) for d, v in res.items()}
            s = rq.line(title, lab, alld, per)
            if lab == COSTS[0][0]:
                print("      by year:", s["by_year"])


if __name__ == "__main__":
    main()
