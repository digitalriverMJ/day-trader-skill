"""Batch 85: Jose's Bollinger cards JB-1 and JB-2 on QQQ, with his exit rule and a squeeze filter.
Jose, 10 Dec 2026: "yes start JB-1 on paper", "start JB-2 alongside JB-1"; lessons the same day:
small candles are not enough (wait for a big candle), thin bands chop, and "you can't pull us out of a
position just because it touched the line" (exit only on two strong candles through the other band).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Nothing here changes a
card or a running line.

Data
  QQQ 1-minute SIP bars (our files, 09:30-15:59 New York, regular sessions; early-close days skipped).
  Main sample: the last two years in the files, 2024-12-03 to 2026-12-02 (Y1 to 2025-12-02, Y2 after).
  Long check (information): 2016-01-04 to 2024-12-02, same rules.
  Bands: Bollinger 20, 2 (population standard deviation) on 1-minute closes of the same session only
  (first band at the 20th bar, 09:49). Middle band rising / falling = higher / lower than one bar before.
  Strong candle (as jb2_bb.py): body |close - open| >= 60% of its high-low range, and its range >= the mean
  range of the 20 bars before it (same session). Green if close > open, red if close < open.

Common rules
  Signal on a bar's close; entry at the OPEN of the next bar. 74 shares. One position at a time; max 3
  entries a day (a new signal can come from the bar after an exit); no new entry from 15:30; everything flat at the 15:54 bar's open. Stops are watched on
  every later bar: a bar trading through the stop fills at the stop, or at the bar's open if it opened
  beyond (gap). Take profits are limit orders: filled at the limit when a later bar trades through it
  (or at the open if it opened beyond). If one bar touches both, the STOP counts (worst case).
  Costs: 1 cent a share each side (also 0 and 2 cents). P&L in dollars for 74 shares.

Variants
  JB1      Card JB-1 as written 13:06: SHORT when close < lower band and middle falling; LONG when close >
           upper band and middle rising. Stop: middle band at the signal bar +0.10 (short) / -0.10 (long),
           but never more than 0.25% from the signal close. Target 2R from the entry price.
  JB1-100  JB-1 with the target Jose used: entry -/+ 100/74 (+$100).
  JB2      Card JB-2 as written 13:16: two strong candles of the same colour in a row, the second closing
           beyond the band, middle band sloping the same way. Stop as JB-1. Target +$100.
  JB1-SQ   JB1-100, skipping signals when the band width (upper - lower) at the signal bar is below 0.6 x
           the mean band width of the session so far (squeeze filter).
  JB1-JX   JB1-100 with Jose's exit instead of the price stop: a long exits at the next bar's open after
           two strong RED candles in a row, the second closing below the lower band (short: mirror). A
           safety stop stays at 0.4% from the entry. Target +$100, flat 15:54.
  JB2-JX   JB2 with Jose's exit as in JB1-JX.

Gates (same spirit as earlier batches, two-year sample)
  G1  total > 0 at 1 cent and t >= 2 (per-trade t-statistic) over the two years.
  G2  both years positive at 1 cent.
  G3  positive at 2 cents.
  G4  the long check 2016-2024 positive at 1 cent.
  Passing all four: PROPOSED to Jose as a candidate card version; missing any: recorded, kept with its
  cause. Comparisons Jose asked for (printed, not gated): JB2 vs JB1-100, JB1-SQ vs JB1-100, JB1-JX vs
  JB1-100, JB2-JX vs JB2; long side and short side apart.
"""
import json
import os
import statistics as st
import sys
import datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
DATA = os.environ.get("RESEARCH_DATA", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/nas")
SH = 74
MAIN = (dt.date(2024, 12, 3), dt.date(2026, 12, 2))
Y1_END = dt.date(2025, 12, 2)
LONG = (dt.date(2016, 1, 4), dt.date(2024, 12, 2))


def load():
    days = {}
    for y in range(2016, 2027):
        for r in json.load(open(os.path.join(DATA, "qqq", f"QQQ-1min-{y}.json"))):
            t = dt.datetime.fromtimestamp(r[0], NY)
            m = t.hour * 60 + t.minute
            if 570 <= m < 960:
                days.setdefault(t.date(), []).append({"m": m, "o": r[1], "h": r[2], "l": r[3], "c": r[4]})
    return {d: b for d, b in days.items() if len(b) >= 385 and b[-1]["m"] >= 954}


def prep(b):
    c = [x["c"] for x in b]
    n = len(b)
    up, mid, lo = [None] * n, [None] * n, [None] * n
    for i in range(19, n):
        w = c[i - 19:i + 1]
        mu = sum(w) / 20
        sd = st.pstdev(w)
        up[i], mid[i], lo[i] = mu + 2 * sd, mu, mu - 2 * sd
    strong = [None] * n
    for i in range(20, n):
        x = b[i]
        rg = x["h"] - x["l"]
        avg = sum(y["h"] - y["l"] for y in b[i - 20:i]) / 20
        if rg > 0 and abs(x["c"] - x["o"]) >= 0.6 * rg and rg >= avg:
            strong[i] = "g" if x["c"] > x["o"] else ("r" if x["c"] < x["o"] else None)
    return up, mid, lo, strong


def signal(var, b, i, up, mid, lo, strong, widths):
    if i < 20 or mid[i - 1] is None:
        return None
    x = b[i]
    rising, falling = mid[i] > mid[i - 1], mid[i] < mid[i - 1]
    if var.startswith("JB2"):
        if strong[i - 1] == "r" and strong[i] == "r" and x["c"] < lo[i] and falling:
            return -1
        if strong[i - 1] == "g" and strong[i] == "g" and x["c"] > up[i] and rising:
            return 1
        return None
    s = -1 if (x["c"] < lo[i] and falling) else (1 if (x["c"] > up[i] and rising) else None)
    if s and var == "JB1-SQ":
        day_avg = sum(widths) / len(widths)
        if up[i] - lo[i] < 0.6 * day_avg:
            return None
    return s


def run_day(var, b):
    up, mid, lo, strong = prep(b)
    trades, pos, entries, widths = [], None, 0, []
    jx = var.endswith("JX")
    n = len(b)
    for i in range(19, n):
        widths.append(up[i] - lo[i])
        m = b[i]["m"]
        if pos:  # manage on bar i (entered at an earlier bar's open)
            x = b[i]
            s, e, stop, tp = pos["s"], pos["e"], pos["stop"], pos["tp"]
            out = None
            if pos.get("exit_at") == i or m >= 954:
                out = x["o"]
            elif s == 1:
                if x["o"] <= stop:
                    out = x["o"]
                elif x["l"] <= stop:
                    out = stop
                elif x["o"] >= tp:
                    out = x["o"]
                elif x["h"] >= tp:
                    out = tp
            else:
                if x["o"] >= stop:
                    out = x["o"]
                elif x["h"] >= stop:
                    out = stop
                elif x["o"] <= tp:
                    out = x["o"]
                elif x["l"] <= tp:
                    out = tp
            if out is None and jx and i + 1 < n:
                if (s == 1 and strong[i - 1] == "r" and strong[i] == "r" and x["c"] < lo[i]) or \
                   (s == -1 and strong[i - 1] == "g" and strong[i] == "g" and x["c"] > up[i]):
                    pos["exit_at"] = i + 1
            if out is not None:
                trades.append((s, (out - e) * s))
                pos = None
            continue  # no new entry on a bar that managed or closed a position
        # entry: signal on bar i (from 09:49), filled at bar i+1's open, which must be before 15:30
        if entries < 3 and i + 1 < n and b[i + 1]["m"] < 930 and m >= 589:
            s = signal(var, b, i, up, mid, lo, strong, widths)
            if s:
                e = b[i + 1]["o"]
                ref = b[i]["c"]
                if jx:
                    stop = e * (1 - 0.004) if s == 1 else e * (1 + 0.004)
                else:
                    raw = mid[i] - 0.10 if s == 1 else mid[i] + 0.10
                    cap = ref * 0.0025
                    stop = max(raw, ref - cap) if s == 1 else min(raw, ref + cap)
                    if (s == 1 and stop >= e) or (s == -1 and stop <= e):
                        stop = e - 0.01 * s
                if var == "JB1":
                    tp = e + s * 2 * abs(e - stop)
                else:
                    tp = e + s * 100.0 / SH
                pos = {"s": s, "e": e, "stop": stop, "tp": tp}
                entries += 1
    return trades


def summarize(rows, cost):
    pnl = [r[2] * SH - 2 * cost * SH for r in rows]
    if not pnl:
        return "n 0"
    mu = st.mean(pnl)
    sd = st.pstdev(pnl) if len(pnl) > 1 else 0
    t = mu / (sd / len(pnl) ** 0.5) if sd else 0
    won = sum(1 for p in pnl if p > 0)
    return f"n {len(pnl):5d}  won {won / len(pnl):5.1%}  avg ${mu:7.2f}  total ${sum(pnl):10.2f}  t {t:5.2f}"


def main():
    days = load()
    variants = ["JB1", "JB1-100", "JB2", "JB1-SQ", "JB1-JX", "JB2-JX"]
    allrows = {}
    for v in variants:
        rows = []
        for d in sorted(days):
            for s, p in run_day(v, days[d]):
                rows.append((d, s, p))
        allrows[v] = rows
    for v in variants:
        rows = allrows[v]
        main_r = [r for r in rows if MAIN[0] <= r[0] <= MAIN[1]]
        y1 = [r for r in main_r if r[0] <= Y1_END]
        y2 = [r for r in main_r if r[0] > Y1_END]
        lng = [r for r in rows if LONG[0] <= r[0] <= LONG[1]]
        print(f"== {v}")
        for c in (0.0, 0.01, 0.02):
            print(f"   2y  cost {c * 100:.0f}c  {summarize(main_r, c)}")
        print(f"   Y1  1c     {summarize(y1, 0.01)}")
        print(f"   Y2  1c     {summarize(y2, 0.01)}")
        print(f"   long side 2y 1c  {summarize([r for r in main_r if r[1] == 1], 0.01)}")
        print(f"   short side 2y 1c {summarize([r for r in main_r if r[1] == -1], 0.01)}")
        print(f"   2016-2024 1c {summarize(lng, 0.01)}")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
