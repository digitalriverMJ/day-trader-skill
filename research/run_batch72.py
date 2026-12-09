"""Strategy batch 72: S21-1b "VWAP bounce, setup number four" (Trader Drysdale reel, relayed by Jose on 9 Dec 2026).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close.

Source (Reported, Instagram reel transcript and four chart screenshots; the account sells a free-strategy hook):
VWAP with one band above and one below. If price breaks beyond a band and is accepted there "candle after candle",
it is a trend day in that direction (only sells below, only buys above); inside the bands it is a range day and
there is no trade. On a trend day, wait for the FIRST pullback to VWAP, enter on the first sign of weakness
(strength for longs), stop just beyond that candle, ride it to new lows (highs). "Trend days only, first test
only." Same trader as S21-1 (batch 63, D3 FAIL), but batch 63 used 1-minute bars and took EVERY VWAP touch on a
trend day (plus a range-day fade). New here: one trade a day (the first test only), 5-minute candles (the reel's
charts show 5-minute candles), no range-day trades.

Every number below is Judgment, fixed now (the reel gives none):
Data: QQQ 1-minute SIP bars 2016-2026 (SPY for travel) rolled to 5-minute bars from 09:30; early-close days
skipped. Execution on 1-minute bars. VWAP from 09:30 on the 5-minute bars, price (high + low + close) / 3 weighted
by volume; sd = the volume-weighted standard deviation of that price around VWAP; band = VWAP +/- k x sd, k in
{1, 2} (the reel shows one band of unstated width; batch 63 used 2).
Acceptance: three 5-minute closes in a row beyond a band sets the day's direction (above the upper band: up; below
the lower band: down); until the trade is signalled, a later acceptance the other way replaces it.
First test (down day): the first 5-minute bar after the acceptance whose high reaches VWAP. Sign of weakness: in
that bar or the next two, the first bar that closes below its open and below VWAP -> short at the next 1-minute
open (the bar after it ends), entries 10:00 to 15:30. Stop: 1 cent above that bar's high. Target: the day's low
so far at the signal, or 1R below the entry if that is farther (at least 1R). No signal in those three bars: no
trade that day (first test only). Mirror for an up day (long). Stop first if stop and target are in one minute; a
minute opening beyond the stop exits at its open; flat at the 15:55 minute's open. One trade a day.
Choice: k chosen on 2016-2022 only (highest t at 1 cent, at least 40 trades there).
Costs $0.0035 a share + 1 cent each side (also 2 cents). 1x the account per trade.
Control (G3): for every trade, a random entry on the same day at or after its signal (to 15:30), same side, same
  stop and target distances in %; 20 seeds, mean. Information: "every test" (each VWAP touch on a trend day that
  shows the sign of weakness, one position at a time), to see whether "first test only" is what helps.
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats the control and positive at 2 cents; G4 SPY
  positive; G6 positive at 2x commission + 2 cents; G5 shuffle only for a D1 line. D1 / D2 / D3 as before.
Prior (Judgment): low; the every-touch version lost heavily in batch 63.
"""
import bisect
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402

SEEDS = 20


def bands(b5):
    pv = vv = p2 = 0.0
    vw, sd = [], []
    for x in b5:
        tp = (x[2] + x[3] + x[4]) / 3.0
        pv += tp * x[5]; p2 += tp * tp * x[5]; vv += x[5]
        m = pv / vv if vv else x[4]
        vw.append(m)
        sd.append(max(p2 / vv - m * m, 0.0) ** 0.5 if vv else 0.0)
    return vw, sd


def manage(bars1, e, side, px, stop, tgt, ek):
    """Returns (exit price, how, exit minute index)."""
    for j in range(e, len(bars1)):
        o, h, lo = bars1[j][1], bars1[j][2], bars1[j][3]
        if j >= ek:
            return o, "time", j
        if side < 0:
            if j > e and o >= stop:
                return o, "stop", j
            if h >= stop:
                return stop, "stop", j
            if lo <= tgt:
                return (min(o, tgt) if j > e else tgt), "target", j
        else:
            if j > e and o <= stop:
                return o, "stop", j
            if lo <= stop:
                return stop, "stop", j
            if h >= tgt:
                return (max(o, tgt) if j > e else tgt), "target", j
    return bars1[-1][4], "time", len(bars1) - 1


def day_trades(d, bars, k, every):
    b5 = b64.five_min(bars)
    vw, sd = bands(b5)
    ts1 = [x[0] for x in bars]
    ek = b65.exit_index(bars, d, 1)
    t10, t1530 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    trend, run_u, run_d = 0, 0, 0
    touch = None
    busy_until = -1
    out = []
    for i in range(len(b5)):
        x = b5[i]
        c = x[4]
        if not out or every:
            run_u = run_u + 1 if c > vw[i] + k * sd[i] else 0
            run_d = run_d + 1 if c < vw[i] - k * sd[i] else 0
            if run_u >= 3 and trend != 1:
                trend, touch = 1, None
                continue
            if run_d >= 3 and trend != -1:
                trend, touch = -1, None
                continue
        if trend == 0 or (out and not every):
            continue
        if touch is None:
            if (trend < 0 and x[2] >= vw[i]) or (trend > 0 and x[3] <= vw[i]):
                touch = i
            else:
                continue
        if i > touch + 2:
            if not every:
                return out
            touch = None
            continue
        sig = (c < x[1] and c < vw[i]) if trend < 0 else (c > x[1] and c > vw[i])
        if not sig:
            continue
        t_sig = x[0] + 300
        e = bisect.bisect_left(ts1, t_sig)
        touch = None
        if e >= ek or e <= busy_until or not (t10 <= ts1[e] <= t1530):
            if not every:
                return out
            continue
        px = bars[e][1]
        side = trend
        if side < 0:
            stop = x[2] + 0.01
            R = stop - px
            if R <= 0:
                if not every:
                    return out
                continue
            tgt = min(min(y[3] for y in b5[:i + 1]), px - R)
        else:
            stop = x[3] - 0.01
            R = px - stop
            if R <= 0:
                if not every:
                    return out
                continue
            tgt = max(max(y[2] for y in b5[:i + 1]), px + R)
        xx, how, xj = manage(bars, e, side, px, stop, tgt, ek)
        out.append({"e": e, "px": px, "x": xx, "how": how, "side": side, "stop": stop, "tgt": tgt, "t": t_sig})
        if every:
            busy_until = xj
        else:
            return out
    return out


def run(sym, k, every=False):
    days, _prev = ie.load(sym)
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        alld.append(d)
        t = day_trades(d, bars, k, every)
        if t:
            res[d] = [(a["px"], a["x"], float(a["side"])) for a in t]
            tr[d] = (bars, t)
    return res, tr, alld


def control(tr, alld):
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b72-%d" % s)
        res = {}
        for d, (bars, tl) in tr.items():
            ts1 = [x[0] for x in bars]
            ek = b65.exit_index(bars, d, 1)
            z = min(bisect.bisect_right(ts1, cm.ts_at(d, "15:30")), ek)
            out = []
            for a in tl:
                st = bisect.bisect_left(ts1, a["t"])
                if st >= z:
                    continue
                kk = rng.randrange(st, z)
                px = bars[kk][1]
                sd, td = abs(a["stop"] / a["px"] - 1), abs(a["tgt"] / a["px"] - 1)
                sgn = a["side"]
                stop = px * (1 + sd) if sgn < 0 else px * (1 - sd)
                tgt = px * (1 - td) if sgn < 0 else px * (1 + td)
                out.append((px, manage(bars, kk, sgn, px, stop, tgt, ek)[0], float(sgn)))
            if out:
                res[d] = out
        f = b64.qstats(res, alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random entries at/after the signal", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def main():
    V = {k: run("QQQ", k) for k in (1, 2)}
    alld = V[1][2]
    print("==== QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    print("\n==== versions, 2016-2022 only, 1 cent")
    best = None
    for k in (1, 2):
        res = V[k][0]
        n_a = sum(len(v) for d, v in res.items() if d.year < 2023)
        sa = b64.qstats(res, alld)[2]
        nl = sum(1 for v in res.values() for t in v if t[2] > 0)
        print("  band %d sd | trades 2016-22 %4d (all %4d; %d long, %d short) | total %+6.1f%% t %5.2f"
              % (k, n_a, sum(len(v) for v in res.values()), nl, sum(len(v) for v in res.values()) - nl,
                 sa.get("total_pct", 0.0), sa.get("t", 0.0)))
        if n_a >= 40 and sa and (best is None or sa["t"] > best[1]):
            best = (k, sa["t"])
    if best is None:
        print("  no version with 40+ trades in 2016-2022")
        return
    k = best[0]
    res, tr, _a = V[k]
    name = "S21-1b VWAP bounce, first test only, trend days, 5-min, band %d sd" % k
    print("\n-- chosen: %s" % name)
    line = b47.show_1x(name, res, alld)
    ctl = control(tr, alld)
    hits = [a for _b, tl in tr.values() for a in tl]
    print("  exits: target %.0f%% | stop %.0f%% | 15:55 %.0f%%"
          % tuple(sum(1 for a in hits if a["how"] == h) / len(hits) * 100 for h in ("target", "stop", "time")))
    b47.show_1x("  info: every test on trend days (5-min)", run("QQQ", k, every=True)[0], alld)
    sres, _t, sdays = run("SPY", k)
    sp = b47.show_1x("  SPY travel: same rule", sres, sdays)
    g6 = cs.g6(name, res)
    print("\n==== gates (G5 only for a D1 line)")
    b48.verdict(name, line, ctl, sp[0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
