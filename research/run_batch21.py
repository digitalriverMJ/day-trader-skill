"""Strategy batch 21: "look everywhere" sweep, QQQ timing ideas (Jose, 4 Dec 2026). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN. QQQ (and SPY) 1-minute SIP bars 2016-2026, VIX closes.

Sources (Reported, from search summaries; the sites are blocked here; J = my Judgment, fixed before the run):
  T1 "Day destroys the night": Lou, Polk & Skouras (NBER 2022; FMG DP961, 2026): smoothed past overnight
     market returns forecast later returns negatively, mainly through the daytime reversal (R^2 16%,
     t -5.4, quarterly). Smoothing not retrieved.
  T2 Hourly reversal after down hours: Bogousslavsky, LeBaron & Pontiff, "A century of market reversals"
     (ABFER 2024 slides): reversal after negative hours only, larger when expected volatility is high.
  T3 Narrow-CPR breakout: Quantsapp (India, Nifty futures, Oct 2025-Sep 2026: positive after costs, small).
  T4 Holy Grail / Expo Bounce: Raschke (Street Smarts); M. Seidl, TRADERS' (Germany). No statistics found.
  T5 QQQ-vs-SPY spread reversal: QuantStart's SPY/IWM intraday pairs idea; an open-source test found SPY/QQQ
     reversion grossed 2.34 bps a trade against 2.71 bps of its own costs.
  T6 Three lower hourly bars, buy at 10:30, out at the close: QuantifiedStrategies (WTI crude, 2000-2021).

T1: ov = today's 09:30 open / yesterday's close (dividend-adjusted) - 1. s = the average ov over the last N
    days including today (N = 60 for T1a, 250 for T1b). Thresholds = the 1/3 and 2/3 quantiles of s over
    the previous 500 days (needs 250). s in the top third -> short QQQ 09:30 open to 15:59 close; bottom
    third -> long; middle -> flat. 1x. Controls: T1r the reverse trades; T1c always long open to close.
T2: checkpoints 10:30, 11:30, 12:30, 13:30, 14:30 (early-close days skipped). r = the last 60 minutes'
    return (close of the minute before the checkpoint / open of the minute 60 minutes before - 1).
    sh = yesterday's VIX close / 100 / sqrt(252) / sqrt(6.5) (expected 1-hour move). r < -k sh -> buy at the
    checkpoint minute's open, sell at the close of the minute before the next hour (15:29 for 14:30). 1x per
    trade; a day is the sum. T2 k = 1, T2b k = 2. Controls: T2u buy after an UP hour (r > +k sh, k = 1);
    T2a buy every checkpoint hour, every day.
T3: from yesterday's H, L, C (dividend-adjusted): P = (H+L+C)/3, BC = (H+L)/2, TC = 2P - BC; top/bot = the
    higher/lower of TC and BC; width = (top - bot) / P. Narrow day = width at or below the 20th percentile
    of the previous 20 days' widths. From the 09:30 bar to the 14:55 bar, the first 5-minute close above top
    -> long at the next 5-minute bar's open; below bot -> short. Stop 1 cent beyond the breakout bar's far
    end (its low for a long). One trade, held to the close. Risk 1%, at most 4x.
    Controls: T3x the same rule on the other (not narrow) days; T3c coin flip on the narrow days.
T4: 5-minute bars, indicators run continuously across days: EMA(20) of closes; Wilder ADX(14), +DI, -DI.
    Setup on a 5-minute bar starting 10:00-14:55: ADX > 30 and rising (above the previous bar's), +DI > -DI
    and the bar's low <= EMA (long); mirror for a short. Entry: a stop order 1 cent beyond the setup bar's
    high (low for a short), live for the next two 5-minute bars, filled from 1-minute bars. Stop: 1 cent
    beyond the lowest low (highest high) of the last 5 five-minute bars including the setup bar. Target: the
    highest high (lowest low) of the 20 five-minute bars before the setup bar; skip if not beyond the entry.
    First trade of the day only; flat at the close. Risk 1%, at most 4x. Control T4c: coin flip, no target.
T5: beta of QQQ's open-to-close return on SPY's over the previous 60 days; sigma = the residual's standard
    deviation. From 10:00 to 15:00 each minute: z = ((QQQ close / QQQ open - 1) - beta (SPY close / SPY open
    - 1)) / (sigma sqrt(minutes since 09:30 / 390)). z < -2 -> long QQQ at the next minute's open; z > +2 ->
    short. Out at the next minute's open after z crosses 0, else at the close. One trade a day, 1x.
    Control T5m: follow instead (z > +2 -> long, z < -2 -> short), same exit rule mirrored.
T6: hourly bars from 09:30 (09:30, 10:30, ... 14:30; the last half hour is not used). Yesterday's 12:30,
    13:30, 14:30 bars and today's 09:30 bar: each of the last three has a lower high AND a lower low than the
    one before -> buy at the 10:30 minute's open, sell at the close. 1x. Control T6a: always long 10:30-close.
Gates: costs $0.0035/share + 1 cent each side (also 2 cents); t >= 3 over 2016-2026; 2023+ positive with
t >= 2; beats its controls; T1-T4 and T6 must not fail on SPY (run on SPY too).
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch1 as b1  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch17 as b17  # noqa: E402
import run_batch19 as b19  # noqa: E402
import run_batch20 as b20  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def overnight_terciles(days, prev, n, kind="trade"):
    res = {}
    ovs, ss = [], []
    for d, bars in days:
        ds = d.isoformat()
        if ds not in prev:
            continue
        pc = prev[ds][0] - prev[ds][1]
        ovs.append(bars[0][1] / pc - 1)
        if len(ovs) < n:
            continue
        s = sum(ovs[-n:]) / n
        past = ss[-500:]
        ss.append(s)
        if len(past) < 250:
            continue
        srt = sorted(past)
        lo, hi = srt[len(srt) // 3], srt[2 * len(srt) // 3]
        side = -1.0 if s > hi else 1.0 if s < lo else 0.0
        if kind == "reverse":
            side = -side
        elif kind == "always":
            side = 1.0
        if side:
            res[d] = [(bars[0][1], bars[b3.last_i(d, bars)][4], side)]
    return res


def vix_prev_fn():
    vix = json.load(open(os.path.join(ie.ROOT, "vix_daily.json")))
    keys = sorted(vix)

    def f(d):
        ds = d.isoformat()
        lo, hi = 0, len(keys)
        while lo < hi:
            mid = (lo + hi) // 2
            if keys[mid] < ds:
                lo = mid + 1
            else:
                hi = mid
        return vix[keys[lo - 1]] if lo > 0 else None
    return f


def hourly_reversal(days, vprev, k=1.0, kind="down"):
    res = {}
    for d, bars in days:
        if d in cm.EARLY:
            continue
        v = vprev(d)
        if not v:
            continue
        sh = v / 100 / math.sqrt(252) / math.sqrt(6.5)
        trades = []
        for hh in ("10:30", "11:30", "12:30", "13:30", "14:30"):
            h, m = map(int, hh.split(":"))
            i0 = rq.idx_at(bars, d, "%02d:%02d" % (h - 1, m))
            i1 = rq.idx_at(bars, d, hh)
            i2 = rq.idx_at(bars, d, "%02d:%02d" % (h + 1, m))
            if None in (i0, i1, i2) or not (i0 < i1 < i2):
                continue
            r = bars[i1 - 1][4] / bars[i0][1] - 1
            go = (kind == "always" or (kind == "down" and r < -k * sh) or (kind == "up" and r > k * sh))
            if go:
                trades.append((bars[i1][1], bars[i2 - 1][4], 1.0))
        if trades:
            res[d] = trades
    return res


def cpr(days, prev, narrow=True, coin=False, seed=41):
    rng = random.Random(seed)
    res = {}
    widths = []
    for d, bars, (O, H, L, C), _, _ in b19.with_prior(days, prev):
        P = (H + L + C) / 3
        BC = (H + L) / 2
        TC = 2 * P - BC
        top, bot = max(TC, BC), min(TC, BC)
        w = (top - bot) / P
        past = widths[-20:]
        widths.append(w)
        if len(past) < 20:
            continue
        is_narrow = w <= sorted(past)[3]
        if is_narrow != narrow:
            continue
        fb = b17.fives(bars)
        t_last = cm.ts_at(d, "14:55")
        for j, f in enumerate(fb):
            if f["t"] > t_last or j + 1 >= len(fb):
                break
            side = 1 if f["c"] > top else -1 if f["c"] < bot else 0
            if not side:
                continue
            k = fb[j + 1]["i0"]
            entry = bars[k][1]
            stop = f["l"] - 0.01 if side > 0 else f["h"] + 0.01
            if (entry - stop) * side <= 0.01:
                break
            b19.finish(res, d, bars, k, side, entry, stop, None, coin, rng)
            break
    return res


def holy_grail(days, coin=False, seed=42):
    rng = random.Random(seed)
    fb_all = []
    for n, (d, bars) in enumerate(days):
        for f in b17.fives(bars):
            f["n"] = n
            fb_all.append(f)
    ema, adx, pdi, mdi = [None] * len(fb_all), [None] * len(fb_all), [None] * len(fb_all), [None] * len(fb_all)
    a = 2 / 21.0
    e = fb_all[0]["c"]
    str_ = sp = sm = 0.0
    dxs = []
    ax = None
    for t, f in enumerate(fb_all):
        e = f["c"] if t == 0 else e + a * (f["c"] - e)
        ema[t] = e
        if t == 0:
            continue
        g = fb_all[t - 1]
        up, dn = f["h"] - g["h"], g["l"] - f["l"]
        pdm = up if (up > dn and up > 0) else 0.0
        mdm = dn if (dn > up and dn > 0) else 0.0
        tr = max(f["h"] - f["l"], abs(f["h"] - g["c"]), abs(f["l"] - g["c"]))
        if t <= 14:
            str_, sp, sm = str_ + tr, sp + pdm, sm + mdm
            if t < 14:
                continue
        else:
            str_, sp, sm = str_ - str_ / 14 + tr, sp - sp / 14 + pdm, sm - sm / 14 + mdm
        if str_ <= 0:
            continue
        p, m = 100 * sp / str_, 100 * sm / str_
        pdi[t], mdi[t] = p, m
        dx = 100 * abs(p - m) / (p + m) if p + m > 0 else 0.0
        if ax is None:
            dxs.append(dx)
            if len(dxs) == 14:
                ax = sum(dxs) / 14
        else:
            ax = (ax * 13 + dx) / 14
        adx[t] = ax
    res = {}
    by_day = {}
    for t, f in enumerate(fb_all):
        by_day.setdefault(f["n"], []).append(t)
    for n, (d, bars) in enumerate(days):
        ts = by_day.get(n, [])
        t10, t1455 = cm.ts_at(d, "10:00"), cm.ts_at(d, "14:55")
        end = b3.last_i(d, bars)
        for t in ts:
            f = fb_all[t]
            if f["t"] < t10:
                continue
            if f["t"] > t1455:
                break
            if adx[t] is None or adx[t - 1] is None or t < 20:
                continue
            if not (adx[t] > 30 and adx[t] > adx[t - 1]):
                continue
            if pdi[t] > mdi[t] and f["l"] <= ema[t]:
                side = 1
            elif mdi[t] > pdi[t] and f["h"] >= ema[t]:
                side = -1
            else:
                continue
            level = f["h"] + 0.01 if side > 0 else f["l"] - 0.01
            last5 = fb_all[t - 4:t + 1]
            stop = (min(x["l"] for x in last5) - 0.01) if side > 0 else (max(x["h"] for x in last5) + 0.01)
            prior = fb_all[t - 20:t]
            target = max(x["h"] for x in prior) if side > 0 else min(x["l"] for x in prior)
            # live for the next two 5-minute bars of the same day
            k0 = f["i1"] + 1
            nxt = [x for x in ts if x > t][:2]
            if not nxt or k0 > end:
                continue
            k1 = min(fb_all[nxt[-1]]["i1"], end)
            got = None
            for k in range(k0, k1 + 1):
                b = bars[k]
                if (side > 0 and b[2] >= level) or (side < 0 and b[3] <= level):
                    got = (k, max(b[1], level) if side > 0 else min(b[1], level))
                    break
            if not got:
                continue
            k, entry = got
            if (entry - stop) * side <= 0.01 or (target - entry) * side <= 0:
                continue
            b19.finish(res, d, bars, k, side, entry, stop, target, coin, rng)
            break
    return res


def spread_reversal(qdays, sdays, follow=False):
    smap = dict(sdays)
    qoc, soc = b20.oc_table(qdays), b20.oc_table(sdays)
    res = {}
    hist = []
    for d, bars in qdays:
        sb = smap.get(d)
        if sb and len(hist) >= 60:
            beta, sig = b20.beta_sigma([x[0] for x in hist[-60:]], [x[1] for x in hist[-60:]])
            if beta is not None and sig and sig > 0:
                sclose = {x[0]: x[4] for x in sb}
                qo, so = bars[0][1], sb[0][1]
                t10, t15 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:00")
                end = b3.last_i(d, bars)
                slast = so
                side, k_in, k_out = 0, None, None
                for k in range(0, end):
                    t = bars[k][0]
                    slast = sclose.get(t, slast)
                    if t < t10:
                        continue
                    el = (t - bars[0][0]) / 60.0 + 1
                    z = ((bars[k][4] / qo - 1) - beta * (slast / so - 1)) / (sig * math.sqrt(el / 390.0))
                    if k_in is None:
                        if t >= t15:
                            break
                        if abs(z) > 2.0:
                            side = (1 if z < 0 else -1) * (-1 if follow else 1)
                            k_in = k + 1
                    elif (z >= 0) if (side > 0) != follow else (z <= 0):
                        k_out = k + 1
                        break
                if k_in is not None:
                    x = bars[k_out][1] if k_out is not None else bars[end][4]
                    res[d] = [(bars[k_in][1], x, float(side))]
        if d in qoc and d in soc:
            hist.append((qoc[d][1] / qoc[d][0] - 1, soc[d][1] / soc[d][0] - 1))
    return res


def hourly_bars(d, bars):
    out = {}
    for hh in ("09:30", "10:30", "11:30", "12:30", "13:30", "14:30"):
        h, m = map(int, hh.split(":"))
        i0 = rq.idx_at(bars, d, hh)
        i1 = rq.idx_at(bars, d, "%02d:%02d" % (h + 1, m))
        if i0 is None or i1 is None or i1 <= i0:
            continue
        out[hh] = (max(b[2] for b in bars[i0:i1]), min(b[3] for b in bars[i0:i1]))
    return out


def three_lower(days, always=False):
    res = {}
    for n in range(1, len(days)):
        d, bars = days[n]
        yd, yb = days[n - 1]
        if d in cm.EARLY or yd in cm.EARLY:
            continue
        i = rq.idx_at(bars, d, "10:30")
        if i is None:
            continue
        if not always:
            hy, ht = hourly_bars(yd, yb), hourly_bars(d, bars)
            seq = [hy.get("12:30"), hy.get("13:30"), hy.get("14:30"), ht.get("09:30")]
            if None in seq:
                continue
            if not all(seq[j][0] < seq[j - 1][0] and seq[j][1] < seq[j - 1][1] for j in (1, 2, 3)):
                continue
        res[d] = [(bars[i][1], bars[b3.last_i(d, bars)][4], 1.0)]
    return res


def main():
    vprev = vix_prev_fn()
    loaded = {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        loaded[sym] = days
        alld = [d for d, _ in days]
        print("==== %s %s to %s, %d days\n" % (sym, alld[0], alld[-1], len(alld)))
        print("== T1 smoothed overnight return terciles (1x, open -> close)")
        for n in (60, 250):
            tag = "T1a" if n == 60 else "T1b"
            b1.eq_line("%s %s %d-day overnight" % (tag, sym, n), overnight_terciles(days, prev, n), alld)
            b1.eq_line("%s %s control: reverse" % (tag, sym), overnight_terciles(days, prev, n, "reverse"), alld)
        b1.eq_line("T1c %s control: always long" % sym, overnight_terciles(days, prev, 60, "always"), alld)
        print("== T2 hourly reversal after a down hour (1x per trade)")
        b1.eq_line("T2 %s down hour k=1" % sym, hourly_reversal(days, vprev, 1.0), alld)
        b1.eq_line("T2b %s down hour k=2" % sym, hourly_reversal(days, vprev, 2.0), alld)
        b1.eq_line("T2u %s control: up hour k=1" % sym, hourly_reversal(days, vprev, 1.0, "up"), alld)
        b1.eq_line("T2a %s control: every hour" % sym, hourly_reversal(days, vprev, 1.0, "always"), alld)
        print("== T3 narrow-CPR breakout (risk 1%, <= 4x)")
        b19.b17_show("T3 %s narrow CPR days" % sym, cpr(days, prev), alld)
        b19.b17_show("T3x %s control: other days" % sym, cpr(days, prev, narrow=False), alld)
        b19.b17_show("T3c %s control: coin flip" % sym, cpr(days, prev, coin=True), alld)
        print("== T4 Holy Grail (risk 1%, <= 4x)")
        b19.b17_show("T4 %s ADX/EMA pullback" % sym, holy_grail(days), alld)
        b19.b17_show("T4c %s control: coin flip" % sym, holy_grail(days, coin=True), alld)
        print("== T6 three lower hourly bars -> buy 10:30 (1x)")
        b1.eq_line("T6 %s three lower hours" % sym, three_lower(days), alld)
        b1.eq_line("T6a %s control: always long" % sym, three_lower(days, always=True), alld)
        print()
    qd = loaded["QQQ"]
    alld = [d for d, _ in qd]
    print("== T5 QQQ-vs-SPY spread reversal (1x, QQQ only)")
    b1.eq_line("T5 QQQ fade the spread", spread_reversal(qd, loaded["SPY"]), alld)
    b1.eq_line("T5m control: follow", spread_reversal(qd, loaded["SPY"], follow=True), alld)


if __name__ == "__main__":
    main()
