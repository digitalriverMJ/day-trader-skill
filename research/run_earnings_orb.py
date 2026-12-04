"""Opening-range break on the first day after earnings ("3 ORB Trading Strategies That Made Me Millions",
TheOneLanceB, YouTube; rules from the auto-captions: Reported). Use case 2, "continuation": a stock gaps
on earnings, builds an opening range, and the break higher is the entry. LONG ONLY (stock cards are long
only; his exhaustion-gap shorts are not tested). Research only. Sent by Jose on 4 Dec 2026.

Rules as stated: range = wick high and low of the first 30 minutes "or so"; trade the break; in-play
  stocks only (exceptional volume, fresh catalyst); volume expansion on the break; market context
  (avoid longs in a steady downtrend). He gives no stop, target or exit.
Ours (Judgment): earnings = an 8-K with Item 2.02 on SEC EDGAR (sec_earnings_fetch.py); filed after 16:00
  -> the next session, before 09:30 -> that day, during the session -> skipped. Only stocks on the
  no-hindsight top-100 list that morning (Nov 2021 - Dec 2026). 5-minute bars. Range 09:30-10:00 (also
  09:30-09:45). Entry: the first 5-minute bar closing above the range high, by 12:00 -> buy the next bar's
  open. Stop at the range low (also: the range midpoint). Exit at the close (also: 2R target).
  Filters: gap of at least 3% either way; volume = the breakout bar's volume above the opening-range
  bars' average; market = QQQ closed yesterday above its 50-day average.
  Control: the same rule on the same stocks' non-earnings days.
Costs: $0.0035 a share + 1 cent slippage, each side. Each day's result = equal-weight average of that
  day's trades at 1x the account; also the average R a trade (R = entry - stop).
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import run_stock_5min as rs  # noqa: E402

ROOT = rs.ROOT
COMM, SLIP = rs.COMM, rs.SLIP


def reaction_days(rows, keys):
    out = set()
    for fd, t in rows:
        if t >= "16:00:00":
            nxt = next((k for k in keys if k > fd), None)
            if nxt:
                out.add(nxt)
        elif t < "09:30:00":
            out.add(fd)
    return out


def trade(d, bars, prev_close, rng_slots, stop_mode, target_r, f):
    bs = {rs.slot(d, b): b for b in bars}
    if any(s not in bs for s in range(rng_slots)):
        return None
    hi = max(bs[s][2] for s in range(rng_slots))
    lo = min(bs[s][3] for s in range(rng_slots))
    rvol = sum(bs[s][5] for s in range(rng_slots)) / rng_slots
    gap = bs[0][1] / prev_close - 1
    if f.get("gap") and abs(gap) < f["gap"]:
        return None
    last = max(bs)
    for s in range(rng_slots, 30):                       # signal bars up to the 11:55 bar (closes 12:00)
        if s not in bs or s + 1 not in bs:
            continue
        b = bs[s]
        if b[4] <= hi:
            continue
        if f.get("vol") and b[5] <= rvol:
            return None
        entry = bs[s + 1][1]
        stop = lo if stop_mode == "low" else (hi + lo) / 2
        if entry <= stop:
            return None
        r = entry - stop
        tgt = entry + target_r * r if target_r else None
        px = bs[last][4]
        for k in range(s + 1, last + 1):
            if k not in bs:
                continue
            o, h, l = bs[k][1], bs[k][2], bs[k][3]
            if k > s + 1 and o <= stop:
                px = o
                break
            if l <= stop:
                px = stop
                break
            if tgt and h >= tgt:
                px = tgt
                break
        net = rs.net(entry, px)
        R = ((px - SLIP) - (entry + SLIP) - 2 * COMM) / r
        return d, net, R
    return None


def tstat(xs):
    n = len(xs)
    if n < 3:
        return 0.0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return m / (sd / math.sqrt(n)) if sd else 0.0


def report(name, trades):
    if not trades:
        print("  %-52s no trades" % name)
        return
    per = collections.defaultdict(list)
    for d, net, R in trades:
        per[d].append(net)
    eq, peak, dd = 1.0, 1.0, 0.0
    for d in sorted(per):
        eq *= 1 + sum(per[d]) / len(per[d])
        peak = max(peak, eq)
        dd = max(dd, 1 - eq / peak)
    Rs = [t[2] for t in trades]
    late = [t[2] for t in trades if t[0] >= rs.SPLIT]
    print("  %-52s trades %5d win %3.0f%% avg %+.3f%% avgR %+.3f t(R) %5.2f | account %+7.1f%% maxDD %5.1f%% | %s+ avgR %+.3f t %5.2f (%d)"
          % (name, len(trades), 100.0 * sum(1 for t in trades if t[1] > 0) / len(trades),
             100 * sum(t[1] for t in trades) / len(trades), sum(Rs) / len(Rs), tstat(Rs),
             100 * (eq - 1), 100 * dd, rs.SPLIT[:4], sum(late) / max(1, len(late)), tstat(late), len(late)))


def main():
    top = json.load(open(os.path.join(ROOT, "top100_by_day.json")))
    earn = json.load(open(os.path.join(ROOT, "sec", "earnings.json")))
    qd = json.load(open(os.path.join(ROOT, "qqq", "QQQ-daily.json")))
    risk_on = {}
    for i in range(50, len(qd)):
        if i + 1 < len(qd):
            risk_on[qd[i + 1][0]] = qd[i][4] > sum(r[4] for r in qd[i - 49:i + 1]) / 50
    members = collections.defaultdict(set)
    for d, syms in top.items():
        for s in syms:
            members[s].add(d)
    variants = [
        ("A 30-min range, stop range low, hold to close", dict(rng=6, stop="low", tr=None, f={})),
        ("B 30-min range, stop midpoint, hold to close", dict(rng=6, stop="mid", tr=None, f={})),
        ("C 30-min range, stop range low, 2R target", dict(rng=6, stop="low", tr=2, f={})),
        ("D 15-min range, stop range low, hold to close", dict(rng=3, stop="low", tr=None, f={})),
        ("E A + gap of 3%+ either way", dict(rng=6, stop="low", tr=None, f={"gap": 0.03})),
        ("F A + volume on the break", dict(rng=6, stop="low", tr=None, f={"vol": True})),
        ("G A + QQQ above its 50-day", dict(rng=6, stop="low", tr=None, f={"mkt": True})),
        ("H A + gap 3% + volume + QQQ (all his filters)", dict(rng=6, stop="low", tr=None,
                                                             f={"gap": 0.03, "vol": True, "mkt": True})),
    ]
    res = {v[0]: {"earn": [], "ctrl": []} for v in variants}
    n_earn = 0
    for sym in sorted(members):
        days = rs.days_of(sym)
        keys = list(days)
        edays = reaction_days(earn.get(sym, []), keys)
        for i in range(1, len(keys)):
            d = keys[i]
            if d not in members[sym]:
                continue
            is_e = d in edays
            n_earn += is_e
            prev_close = days[keys[i - 1]][-1][4]
            for name, v in variants:
                if v["f"].get("mkt") and not risk_on.get(d):
                    continue
                x = trade(d, days[d], prev_close, v["rng"], v["stop"], v["tr"], v["f"])
                if x:
                    res[name]["earn" if is_e else "ctrl"].append(x)
    print("symbols with SEC earnings dates: %d of %d; earnings reaction days on the list: %d\n"
          % (sum(1 for s in members if earn.get(s)), len(members), n_earn))
    for name, _ in variants:
        print("== " + name)
        report("earnings days", res[name]["earn"])
        report("control: other days, same stocks", res[name]["ctrl"])


if __name__ == "__main__":
    main()
