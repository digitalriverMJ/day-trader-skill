"""Strategy batch 23: rules from Instinct's research file (Jose, 4 Dec 2026). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ and SPY 1-minute SIP bars 2016-2026; VIX daily
open/high/low/close from Yahoo (downloaded 4 Dec 2026; the close matches our VIX file to within 0.06).

Sources as Instinct labelled them (Read = it read the source; Summary; Guess). Thresholds marked "Guess"
are Instinct's or mine, fixed here before the run; results are "our reading" of each source.
G1 Gann, "Truth of the Stock Tape" (1923), Read: after a strong week closing strong, Monday opens strong and
   finishes the advance in the first hour, then reacts; mirror after a weak week. No numbers (Guess below).
V1 "Does VIX predict SPY? The early VIX gap" (mintedmoves.com, Aug 2026), Read: SPY 2016-2026, VIX gap
   <= -2.5% -> SPY up 58-80% of days; >= +5% -> down 60-75%; no costs, no out-of-sample.
W1 Mesfin (2026), arXiv 2605.11423, Read: volatility-volume-gap days on MNQ, fade; its own verdict FAIL
   (35 out-of-sample trades, T 1.26).
B1 Reddit r/algotrading (Oct 2026), Read: 20-bar high breakout on 15-minute bars, long only, ATR stop and
   target, NQ +92% over 3,201 trades, profit factor 1.09 after costs; ATR settings not published (Guess).
O1 OrderBlock's re-implementation of noise-band momentum on NQ (orderblock.net/nq), Read: Card 2's family
   with a stop and a target. A SEPARATE VARIANT for research; Card 2 itself does not change.

G1 Gann Monday fade (1x, no stop). "Monday" = the first trading day of a week. Last week's high H and low L
   (all its days), its last close C, and the close before it C0. Strong week: (C - L)/(H - L) >= 0.8 and
   C > C0; weak week: <= 0.2 and C < C0. Strong week AND today opens above C (dividend-adjusted) -> short at
   the 10:00 minute's open; weak week AND opens below C -> long. Out at the 15:59 close.
   G1n out at the 11:59 close instead; G1b entry at 10:30. Control G1c: coin flip on the same days.
V1 Early VIX gap (1x, no stop), from 1 Jul 2016: g = today's VIX open / yesterday's VIX close - 1.
   g <= -2.5% -> long QQQ; g >= +5% -> short; out at the 15:59 close. Entry at the 09:31 minute's open (one
   minute late on purpose, in case Yahoo's VIX open is the 09:30 print rather than the 03:15 one).
   V1o entry at the 09:30 open; V1L / V1S each leg alone. Controls: V1c coin flip on the same days;
   V1a always long 09:31-close from 1 Jul 2016.
W1 Volatility-volume-gap fade (1x, no stop): a = |09:59 close / 09:30 open - 1|; b = |09:30 open /
   yesterday's close (dividend-adjusted) - 1|; c = the first 5 minutes' volume as a z-score against the
   previous 20 days' first-5-minute volumes. A day qualifies when a, b and c are each above the 2/3 quantile
   of their own previous values (from day 60 on). Fade the first half-hour's direction at the 10:00 minute's
   open, out at the 15:59 close. W1h out after 60 minutes (the 10:59 close). Control W1c: follow instead.
B1 15-minute 20-bar breakout, long only (risk 1%, at most 4x): 15-minute bars from 09:30, indicators run
   across days; ATR = Wilder ATR(14) of 15-minute bars as of the previous bar. From the 09:45 bar to the
   15:00 bar, the first 1-minute bar whose high reaches the highest high of the previous 20 fifteen-minute
   bars (+1 cent) -> buy at that level (or the minute's open if above it); stop = entry - 1.5 ATR; target =
   entry + 3 ATR (Guess); first trade of the day only; flat at the close. Control B1c: coin-flip direction.
O1 Noise band with stop and target (risk 1% a trade, at most 4x): Card 2's sigma (average |move| from the
   open to that minute over the last 14 days) and lines (upper = max(open, yesterday's close) x (1 + sigma),
   lower = min(...) x (1 - sigma)); checks at 10:00, 10:30 ... 15:30 on that minute's close; NO VWAP
   condition (as OrderBlock describes it). Flat and close above upper -> long at the next minute's open;
   below lower -> short. Stop 0.24 sigma beyond the line (long: upper x (1 - 0.24 sigma)), its distance
   capped at 0.3% of entry (OrderBlock's 58.5 NQ points, Guess for QQQ); target entry x (1 + 1.5 sigma) for a
   long. Exits only at the stop, the target or the 15:59 close; after an exit, later checks may enter again;
   no new entry after 4 losing trades in a day. A day's result = the sum of its trades.
   Comparison: Card 2 itself (unchanged). Control O1c: O1 with coin-flip directions (stop and target
   mirrored).
Same-minute rule: a minute touching the stop and the target counts as the stop.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its control; must not fail on SPY.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch19 as b19  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def close_of(d, bars):
    return bars[b3.last_i(d, bars)][4]


def gann_monday(days, prev, entry="10:00", exit_hm=None, coin=False, seed=51):
    rng = random.Random(seed)
    weeks = []
    for d, bars in days:
        key = d.isocalendar()[:2]
        if not weeks or weeks[-1][0] != key:
            weeks.append((key, []))
        weeks[-1][1].append((d, bars))
    res = {}
    for w in range(2, len(weeks)):
        pw, ppw = weeks[w - 1][1], weeks[w - 2][1]
        d, bars = weeks[w][1][0]
        H = max(max(b[2] for b in bb) for _, bb in pw)
        L = min(min(b[3] for b in bb) for _, bb in pw)
        C = close_of(*pw[-1])
        C0 = close_of(*ppw[-1])
        if H <= L:
            continue
        pos = (C - L) / (H - L)
        ds = d.isoformat()
        pc = prev[ds][0] - prev[ds][1] if ds in prev else C
        o = bars[0][1]
        side = -1 if (pos >= 0.8 and C > C0 and o > pc) else 1 if (pos <= 0.2 and C < C0 and o < pc) else 0
        if not side:
            continue
        i = rq.idx_at(bars, d, entry)
        if i is None:
            continue
        if exit_hm:
            j = rq.idx_at(bars, d, exit_hm)
            if j is None or j <= i:
                continue
            x = bars[j - 1][4]
        else:
            x = close_of(d, bars)
        if coin:
            side = rng.choice((1, -1))
        res[d] = [(bars[i][1], x, float(side))]
    return res


def vix_gap(days, vix, kind="both", late=True, coin=False, seed=52):
    rng = random.Random(seed)
    keys = sorted(vix)
    pos = {k: n for n, k in enumerate(keys)}
    res = {}
    for d, bars in days:
        ds = d.isoformat()
        if ds < "2016-07-01" or ds not in pos or pos[ds] == 0:
            continue
        g = vix[ds][0] / vix[keys[pos[ds] - 1]][3] - 1
        side = 1 if g <= -0.025 else -1 if g >= 0.05 else 0
        if kind == "always":
            side = 1
        if not side or (kind == "long" and side < 0) or (kind == "short" and side > 0):
            continue
        i = rq.idx_at(bars, d, "09:31") if late else 0
        if i is None:
            continue
        if coin:
            side = rng.choice((1, -1))
        res[d] = [(bars[i][1], close_of(d, bars), float(side))]
    return res


def q23(xs):
    s = sorted(xs)
    return s[int(len(s) * 2 / 3)]


def vvg(days, prev, follow=False, hold=False):
    ha, hb, hc, fv = [], [], [], []
    res = {}
    for d, bars in days:
        ds = d.isoformat()
        i10, i935 = rq.idx_at(bars, d, "10:00"), rq.idx_at(bars, d, "09:35")
        if i10 is None or i935 is None or ds not in prev or i10 < 25:
            continue
        o = bars[0][1]
        r30 = bars[i10 - 1][4] / o - 1
        a = abs(r30)
        pc = prev[ds][0] - prev[ds][1]
        b = abs(o / pc - 1)
        v5 = sum(x[5] for x in bars[:i935])
        c = None
        if len(fv) >= 20:
            last = fv[-20:]
            m = sum(last) / 20
            sd = (sum((x - m) ** 2 for x in last) / 19) ** 0.5
            c = (v5 - m) / sd if sd > 0 else None
        fv.append(v5)
        if c is not None and len(hc) >= 60:
            if a > q23(ha) and b > q23(hb) and c > q23(hc) and r30 != 0:
                side = (1.0 if r30 > 0 else -1.0) * (1 if follow else -1)
                if hold:
                    j = rq.idx_at(bars, d, "11:00")
                    x = bars[j - 1][4] if j else close_of(d, bars)
                else:
                    x = close_of(d, bars)
                res[d] = [(bars[i10][1], x, side)]
        ha.append(a)
        hb.append(b)
        if c is not None:
            hc.append(c)
    return res


def fifteens(bars):
    t0 = bars[0][0]
    g = {}
    for k, b in enumerate(bars):
        g.setdefault((b[0] - t0) // 900, []).append(k)
    return [{"i0": ks[0], "i1": ks[-1], "t": bars[ks[0]][0], "o": bars[ks[0]][1],
             "h": max(bars[k][2] for k in ks), "l": min(bars[k][3] for k in ks), "c": bars[ks[-1]][4]}
            for _, ks in sorted(g.items())]


def breakout20(days, coin=False, seed=53):
    rng = random.Random(seed)
    allb = []
    for n, (d, bars) in enumerate(days):
        for f in fifteens(bars):
            f["n"] = n
            allb.append(f)
    atr = [None] * len(allb)
    a = None
    trs = []
    for t in range(1, len(allb)):
        f, g = allb[t], allb[t - 1]
        tr = max(f["h"] - f["l"], abs(f["h"] - g["c"]), abs(f["l"] - g["c"]))
        if a is None:
            trs.append(tr)
            if len(trs) == 14:
                a = sum(trs) / 14
        else:
            a = (a * 13 + tr) / 14
        atr[t] = a
    by_day = {}
    for t, f in enumerate(allb):
        by_day.setdefault(f["n"], []).append(t)
    res = {}
    for n, (d, bars) in enumerate(days):
        t945, t1500 = cm.ts_at(d, "09:45"), cm.ts_at(d, "15:00")
        end = b3.last_i(d, bars)
        for t in by_day.get(n, []):
            f = allb[t]
            if f["t"] < t945 or t < 21 or atr[t - 1] is None:
                continue
            if f["t"] > t1500:
                break
            level = max(x["h"] for x in allb[t - 20:t]) + 0.01
            got = None
            for k in range(f["i0"], min(f["i1"], end) + 1):
                if bars[k][2] >= level:
                    got = (k, max(bars[k][1], level))
                    break
            if not got:
                continue
            k, entry = got
            stop, target = entry - 1.5 * atr[t - 1], entry + 3.0 * atr[t - 1]
            if entry - stop <= 0.01:
                break
            b19.finish(res, d, bars, k, 1, entry, stop, target, False, rng)
            if coin:
                side = rng.choice((1, -1))
                dist = entry - stop
                px, how = b3.sim_to(bars, k, end, side, entry, entry - side * dist, entry + side * 2 * dist)
                res[d] = (side, entry, entry - side * dist, px, how)
            break
    return res


def sim_k(bars, k, end, side, entry, stop, target):
    for i in range(k, end + 1):
        o, h, lo = bars[i][1], bars[i][2], bars[i][3]
        if i > k and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o, i
        if (side > 0 and lo <= stop) or (side < 0 and h >= stop):
            return stop, i
        if (side > 0 and h >= target) or (side < 0 and lo <= target):
            return target, i
    return bars[end][4], end


def orderblock(days, prev, coin=False, seed=54):
    rng = random.Random(seed)
    hist = []
    res = {}
    for d, bars in days:
        o = bars[0][1]
        t0 = bars[0][0]
        moves = {(b[0] - t0) // 60 + 1: abs(b[4] / o - 1) for b in bars}
        ds = d.isoformat()
        if len(hist) >= 14 and ds in prev:
            sig = {}
            for m in moves:
                vals = [h[m] for h in hist[-14:] if m in h]
                if len(vals) >= 10:
                    sig[m] = sum(vals) / len(vals)
            pc = prev[ds][0] - prev[ds][1]
            up, lo = max(o, pc), min(o, pc)
            end = b3.last_i(d, bars)
            trades, losses, i = [], 0, 0
            while i < end:
                b = bars[i]
                m = (b[0] - t0) // 60 + 1
                s = sig.get(m)
                if losses < 4 and 30 <= m <= 360 and m % 30 == 0 and s:
                    ub, lb = up * (1 + s), lo * (1 - s)
                    side = 1 if b[4] > ub else -1 if b[4] < lb else 0
                    if side:
                        entry = bars[i + 1][1]
                        line = ub if side > 0 else lb
                        stop = line * (1 - side * 0.24 * s)
                        if (entry - stop) * side > 0.003 * entry:
                            stop = entry - side * 0.003 * entry
                        if (entry - stop) * side > 0.01:
                            dist = abs(entry - stop)
                            if coin:
                                side = rng.choice((1, -1))
                                stop = entry - side * dist
                            target = entry * (1 + side * 1.5 * s)
                            px, kx = sim_k(bars, i + 1, end, side, entry, stop, target)
                            size = min(4.0, 0.01 / (dist / entry))
                            trades.append((entry, px, side * size))
                            if (px - entry) * side < 0:
                                losses += 1
                            i = kx + 1
                            continue
                i += 1
            if trades:
                res[d] = trades
        hist.append(moves)
    return res


def main():
    vix = json.load(open(os.path.join(ie.ROOT, "vix_ohlc.json")))
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("==== %s %s to %s, %d days\n" % (sym, alld[0], alld[-1], len(alld)))
        print("== G1 Gann Monday fade (1x)")
        b1.eq_line("G1 %s Monday fade 10:00-close" % sym, gann_monday(days, prev), alld)
        b1.eq_line("G1n %s out at 12:00" % sym, gann_monday(days, prev, exit_hm="12:00"), alld)
        b1.eq_line("G1b %s entry 10:30" % sym, gann_monday(days, prev, entry="10:30"), alld)
        b1.eq_line("G1c %s control: coin flip" % sym, gann_monday(days, prev, coin=True), alld)
        print("== V1 early VIX gap (1x)")
        b1.eq_line("V1 %s VIX gap, 09:31 entry" % sym, vix_gap(days, vix), alld)
        b1.eq_line("V1o %s 09:30 entry" % sym, vix_gap(days, vix, late=False), alld)
        b1.eq_line("V1L %s long leg" % sym, vix_gap(days, vix, "long"), alld)
        b1.eq_line("V1S %s short leg" % sym, vix_gap(days, vix, "short"), alld)
        b1.eq_line("V1c %s control: coin flip" % sym, vix_gap(days, vix, coin=True), alld)
        b1.eq_line("V1a %s control: always long" % sym, vix_gap(days, vix, "always"), alld)
        print("== W1 volatility-volume-gap fade (1x)")
        b1.eq_line("W1 %s fade to the close" % sym, vvg(days, prev), alld)
        b1.eq_line("W1h %s fade, 60 minutes" % sym, vvg(days, prev, hold=True), alld)
        b1.eq_line("W1c %s control: follow" % sym, vvg(days, prev, follow=True), alld)
        print("== B1 15-minute 20-bar breakout, long only (risk 1%, <= 4x)")
        b19.b17_show("B1 %s 20-bar breakout" % sym, breakout20(days), alld)
        b19.b17_show("B1c %s control: coin flip" % sym, breakout20(days, coin=True), alld)
        print("== O1 noise band with stop and target (risk 1% a trade, <= 4x)")
        o1 = orderblock(days, prev)
        print("  O1 %s: %d trades on %d days" % (sym, sum(len(v) for v in o1.values()), len(o1)))
        b1.eq_line("O1 %s noise band, stop/target" % sym, o1, alld)
        b1.eq_line("O1c %s control: coin flip" % sym, orderblock(days, prev, coin=True), alld)
        _, c2r, c2d = ie.card2_all(days, prev, 0.0035, 0.01)
        rq.line("Card 2 %s itself (unchanged)" % sym, "$0.0035 + 1 cent", alld, dict(zip(c2d, c2r)))
        print()


if __name__ == "__main__":
    main()
