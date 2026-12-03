"""Index cards on one instrument (QQQ), long and short, 1-minute SIP bars.

Card 4 (engine calibration): VWAP Holy Grail, Zarattini and Aziz (SSRN 4631351).
  At each 1-minute close from 09:31: long if close > VWAP, short if below. Flip on the cross.
  Flat at the close. Fill at the signal minute's close (paper) or the next minute's open.
Card 2: Beat the Market noise band, Zarattini, Aziz and Barbon (SSRN 4824172).
  sigma(m) = mean over the previous 14 days of |close at minute m / day open - 1|.
  UB = max(open, prev close - dividend) * (1 + sigma); LB = min(...) * (1 - sigma).
  At 10:00, 10:30, ... (minute closes): long if close > UB and > VWAP, short if close < LB and
  < VWAP, otherwise flat. Change at the next minute's open. Flat at the close.
  Sizing: 1x full equity, and the paper's version: 2% daily volatility target, at most 4x.

Costs: commission per share each side (with a minimum per order) plus slippage per share each side.
Results are daily returns of the account (compounded), no interest on idle cash.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402

ROOT = os.environ.get("RESEARCH_DATA", os.path.join("trader", "research"))


def load(sym="QQQ", y0=2016, y1=2026):
    daily = json.load(open(os.path.join(ROOT, "qqq", sym + "-daily.json")))
    days = {}
    for y in range(y0, y1 + 1):
        p = os.path.join(ROOT, "qqq", "%s-1min-%d.json" % (sym, y))
        if not os.path.exists(p):
            continue
        for b in json.load(open(p)):
            d = cm.ny_date(b[0])
            days.setdefault(d, []).append(b)
    out = []
    for d in sorted(days):
        o_ts, c_ts = cm.ts_at(d, "09:30"), cm.ts_at(d, cm.close_hhmm(d))
        bars = [b for b in days[d] if o_ts <= b[0] < c_ts]
        if len(bars) < 300 and d not in cm.EARLY:
            continue
        if len(bars) < 150:
            continue
        out.append((d, bars))
    # previous close minus dividend, from the daily file
    prev = {}
    for i in range(1, len(daily)):
        r0, r1 = daily[i - 1], daily[i]
        div = 0.0
        if r0[6] and r1[6]:
            f = (r0[6] / r0[4]) / (r1[6] / r1[4])
            if f < 0.9999:
                div = r0[4] * (1 - f)
        prev[r1[0]] = (r0[4], div)
    return out, prev


def vwap_line(bars):
    pv = vv = 0.0
    out = []
    for b in bars:
        tp = (b[2] + b[3] + b[4]) / 3.0
        pv += tp * b[5]
        vv += b[5]
        out.append(pv / vv if vv else b[4])
    return out


def run_positions(bars, target, fill="next_open"):
    """target[i] = wanted position after minute i closes (-1, 0, 1, or a float size).
    Returns list of (entry_price, exit_price, size) trades for the day."""
    trades = []
    pos, entry = 0.0, None
    n = len(bars)
    for i in range(n):
        want = target[i]
        if i == n - 1:
            want = 0.0
        if want == pos:
            continue
        if fill == "close" or i == n - 1:
            px = bars[i][4]
        else:
            px = bars[i + 1][1]
        if pos != 0:
            trades.append((entry, px, pos))
        pos, entry = want, (px if want != 0 else None)
    return trades


def day_return(trades, comm, slip, equity=100000.0, min_comm=0.35):
    """Account return for the day. size = fraction of equity (1 = 1x)."""
    r = 0.0
    for e, x, size in trades:
        shares = abs(size) * equity / e
        side = 1 if size > 0 else -1
        gross = side * (x - e) * shares
        c = 2 * max(min_comm, comm * shares) + 2 * slip * shares
        r += (gross - c) / equity
    return r


def card4_targets(bars):
    vw = vwap_line(bars)
    return [1.0 if b[4] > v else -1.0 for b, v in zip(bars, vw)]


def card2_targets(bars, sig, prev_close, div, long_only=False, size=1.0):
    o = bars[0][1]
    pc = prev_close - div
    up, lo = max(o, pc), min(o, pc)
    vw = vwap_line(bars)
    t0 = bars[0][0]
    out, cur = [], 0.0
    for i, b in enumerate(bars):
        m = (b[0] - t0) // 60 + 1          # minute index at this bar's close
        if m >= 30 and m % 30 == 0:        # 10:00, 10:30, ...
            s = sig.get(m)
            if s is None:
                cur = 0.0
            else:
                ub, lb = up * (1 + s), lo * (1 - s)
                if b[4] > ub and b[4] > vw[i]:
                    cur = size
                elif b[4] < lb and b[4] < vw[i] and not long_only:
                    cur = -size
                else:
                    cur = 0.0
        out.append(cur)
    return out


def stats(rets, dates):
    n = len(rets)
    if n < 2:
        return {}
    m = sum(rets) / n
    sd = math.sqrt(sum((r - m) ** 2 for r in rets) / (n - 1)) or 1e-12
    eq, peak, mdd = 1.0, 1.0, 0.0
    for r in rets:
        eq *= 1 + r
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak)
    years = {}
    for r, d in zip(rets, dates):
        years.setdefault(d.year, []).append(r)
    by_year = {y: round((math.prod(1 + x for x in v) - 1) * 100, 1) for y, v in sorted(years.items())}
    return {"days": n, "total_pct": round((eq - 1) * 100, 1), "sharpe": round(m / sd * math.sqrt(252), 2),
            "t": round(m / (sd / math.sqrt(n)), 2), "max_dd_pct": round(mdd * 100, 1), "by_year": by_year}


def card2_all(days, prev, comm, slip, long_only=False, voltarget=False):
    hist = []      # list of {minute: |move|}
    rets, dates, ntr = [], [], 0
    daily_r = []   # 1x underlying daily returns for vol target
    for d, bars in days:
        o = bars[0][1]
        moves = {}
        t0 = bars[0][0]
        for b in bars:
            moves[(b[0] - t0) // 60 + 1] = abs(b[4] / o - 1)
        ds = d.isoformat()
        if len(hist) >= 14 and ds in prev:
            sig = {}
            for m in moves:
                vals = [h[m] for h in hist[-14:] if m in h]
                if len(vals) >= 10:
                    sig[m] = sum(vals) / len(vals)
            size = 1.0
            if voltarget and len(daily_r) >= 14:
                last = daily_r[-14:]
                mu = sum(last) / 14
                vol = math.sqrt(sum((x - mu) ** 2 for x in last) / 13) or 1e-9
                size = min(4.0, 0.02 / vol)
            pc, div = prev[ds]
            tg = card2_targets(bars, sig, pc, div, long_only, size)
            tr = run_positions(bars, tg, "next_open")
            ntr += len(tr)
            rets.append(day_return(tr, comm, slip))
            dates.append(d)
        hist.append(moves)
        if ds in prev:
            daily_r.append(bars[-1][4] / prev[ds][0] - 1)
    s = stats(rets, dates)
    s["trades"] = ntr
    return s, rets, dates


def card4_all(days, comm, slip, fill="close", start=None, end=None):
    rets, dates, ntr = [], [], 0
    for d, bars in days:
        if (start and d < start) or (end and d > end):
            continue
        tg = card4_targets(bars)
        tr = run_positions(bars, tg, fill)
        ntr += len(tr)
        rets.append(day_return(tr, comm, slip, equity=25000.0))
        dates.append(d)
    s = stats(rets, dates)
    s["trades"] = ntr
    return s


def buy_hold(days, start=None, end=None):
    first = last = None
    for d, bars in days:
        if (start and d < start) or (end and d > end):
            continue
        if first is None:
            first = bars[0][1]
        last = bars[-1][4]
    return round((last / first - 1) * 100, 1) if first else None
