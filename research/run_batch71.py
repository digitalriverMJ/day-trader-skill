"""Strategy batch 71: S25-2 the EMA 9 / VWAP line cross from a third video Jose pasted (9 Dec 2026). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close.

Source (Reported, short-video transcript; the account's results are not verifiable and it sells a membership):
VWAP anchored to the session with source OHLC4; EMA length 9. When the EMA 9 crosses above VWAP (VWAP crosses
below the EMA), take calls; when it crosses below, take puts. Stop: a candle breaks through the EMA 9 (or -30% on
the option). No time frame and no other exit are given. Options are out of scope, so the signal is tested on QQQ
shares, long (calls) and short (puts). New versus batch 68 (S25-1): the ENTRY is the two lines crossing, not a
candle crossing VWAP; the exit is the same idea (a close through the EMA).

Data: QQQ 1-minute SIP bars 2016-2026 (SPY for travel), early-close days skipped. Bars of tf minutes built from
09:30 (b66.agg), tf in {3, 5} (the video gives none; 3 is the time frame of the related videos, 5 the common
default; Judgment). VWAP = session VWAP of the tf bars with price (open + high + low + close) / 4. EMA 9 on tf
closes, carried across days.
Rules per day: signal at tf bar k (k >= 1, its close at 09:36 to 15:30): long when EMA9(k) > VWAP(k) and
  EMA9(k-1) <= VWAP(k-1); short when EMA9(k) < VWAP(k) and EMA9(k-1) >= VWAP(k-1). Entry at the next tf open on
  1-minute bars, one position at a time. Exit: the first later tf bar (k+1 or after) that closes below the EMA 9
  (a long) or above it (a short) ("a candle breaks through the EMA 9", read as a close; Judgment), out at the
  next tf open; flat at the 15:55 minute's open. After an exit a new trade needs a fresh line cross.
Lines: S25-2B long and short (calls and puts, as the video); information: long only. Version (tf) chosen on
  2016-2022 only, highest t at 1 cent with at least 40 trades there.
Costs $0.0035 a share + 1 cent each side (also 2 cents). 1x the account per trade.
Control (G3): for every trade, a random entry on the same day at or after its signal (at most 15:30), same side,
  held the same number of minutes (cut at 15:55); 20 seeds, mean.
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats the control and positive at 2 cents; G4 SPY
  positive; G6 positive at 2x commission + 2 cents; G5 shuffle only for a D1 line. D1 / D2 / D3 as before.
Prior (Judgment): low. The 1-minute VWAP cross (Card 4) and the 3-minute candle cross with an EMA exit (batch 68)
  both failed; the line cross is a slower version of the same trend signal.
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
import run_batch66 as b66  # noqa: E402
import run_batch67 as b67  # noqa: E402

SEEDS = b67.SEEDS


def vwap4(bt):
    pv = vv = 0.0
    out = []
    for x in bt:
        pv += (x[1] + x[2] + x[3] + x[4]) / 4.0 * x[5]
        vv += x[5]
        out.append(pv / vv if vv else x[4])
    return out


def day_trades(d, bars, bt, ema, tf, allow_short):
    vw = vwap4(bt)
    ts1 = [x[0] for x in bars]
    ek = b65.exit_index(bars, d, 1)
    t_first, t_last = cm.ts_at(d, "09:36"), cm.ts_at(d, "15:30")
    out, pos, ei, side = [], 0, None, 0
    for k in range(len(bt)):
        c = bt[k][4]
        if pos:
            if (c < ema[k]) if side > 0 else (c > ema[k]):
                xi = min(bisect.bisect_left(ts1, bt[k][0] + 60 * tf), ek)
                if xi > ei:
                    out.append((ei, xi, side))
                pos = 0
        if k < 1 or pos:
            continue
        tclose = bt[k][0] + 60 * tf
        if tclose < t_first or tclose > t_last:
            continue
        up = ema[k] > vw[k] and ema[k - 1] <= vw[k - 1]
        dn = ema[k] < vw[k] and ema[k - 1] >= vw[k - 1]
        if up or (dn and allow_short):
            e = bisect.bisect_left(ts1, tclose)
            if e < ek:
                pos, ei, side = 1, e, (1 if up else -1)
    if pos and ek > ei:
        out.append((ei, ek, side))
    return out


def run(sym, tf):
    days, _prev = ie.load(sym)
    e9 = None
    lines = {"B": b67.Line(1.0), "L": b67.Line(1.0)}
    rngs = [random.Random("b71-%s-%d-%d" % (sym, tf, s)) for s in range(SEEDS)]
    alld, ntr, mins = [], {"B": 0, "L": 0}, {"B": 0, "L": 0}
    a = 2.0 / 10
    for d, bars in days:
        bt = b66.agg(bars, tf)
        ema = []
        for x in bt:
            e9 = x[4] if e9 is None else e9 + a * (x[4] - e9)
            ema.append(e9)
        if d in cm.EARLY or len(bars) < 300:
            continue
        alld.append(d)
        ek = b65.exit_index(bars, d, 1)
        t15 = cm.ts_at(d, "15:30")
        for key, short in (("B", True), ("L", False)):
            for ei, xi, side in day_trades(d, bars, bt, ema, tf, short):
                lines[key].add(sym, d, bars[ei][1], bars[xi][1], side)
                ntr[key] += 1
                mins[key] += xi - ei
                ks = [k for k in range(ei, ek) if bars[k][0] <= t15]
                for s in range(SEEDS):
                    k = rngs[s].choice(ks)
                    lines[key].add_ctl(s, d, bars[k][1], bars[min(k + xi - ei, ek)][1], side)
    return lines, alld, ntr, mins


def main():
    R = {tf: run("QQQ", tf) for tf in (3, 5)}
    alld = R[3][1]
    print("==== QQQ 1-minute, %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    print("\n==== versions (long and short), 2016-2022 only, 1 cent")
    best = None
    for tf in (3, 5):
        res = R[tf][0]["B"].res
        n_a = sum(len(v) for d, v in res.items() if d.year < 2023)
        sa = b64.qstats(res, alld)[2]
        print("  %d-minute | trades 2016-22 %5d (all %5d, %.1f a day, average hold %.0f minutes) | total %+7.1f%% t %5.2f"
              % (tf, n_a, R[tf][2]["B"], R[tf][2]["B"] / len(alld), R[tf][3]["B"] / max(R[tf][2]["B"], 1),
                 sa.get("total_pct", 0.0), sa.get("t", 0.0)))
        if n_a >= 40 and sa and (best is None or sa["t"] > best[1]):
            best = (tf, sa["t"])
    if best is None:
        print("  no version with 40+ trades in 2016-2022")
        return
    tf = best[0]
    name = "S25-2B EMA9 / VWAP(OHLC4) line cross, %d-min, long/short" % tf
    print("\n-- chosen: %s" % name)
    L = R[tf][0]
    line = b47.show_1x(name, L["B"].res, alld)
    ctl = b67.ctl_line(L["B"], alld, "  control: random entries at/after the signal, same hold")
    b47.show_1x("  info: long only (calls only)", L["L"].res, alld)
    other = 5 if tf == 3 else 3
    b47.show_1x("  info: the other time frame (%d-min), long/short" % other, R[other][0]["B"].res, alld)
    S, sdays, _n, _m = run("SPY", tf)
    sp = b47.show_1x("  SPY travel: same rule", S["B"].res, sdays)
    g6 = cs.g6(name, L["B"].res)
    print("\n==== gates (G5 only for a D1 line)")
    b48.verdict(name, line, ctl, sp[0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
