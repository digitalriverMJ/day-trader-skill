"""Strategy batch 68: the "EMA VWAP cross" from a video transcript Jose pasted on 8 Dec 2026 (S25-1). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close; G5 (shuffle) only for a line
that reaches D1.

Source (Reported, video transcript, indicator source code not published; the presenter rebuilt it himself and says
his copy "doesn't look exactly like his"): 3-minute chart; enter when a candle breaks through and closes over
VWAP; exit when a candle closes through the EMA. The EMA length is not given. The presenter then optimized the
EMA, time frame, asset and session on the same history and picked a row by eye: that is in-sample selection and
is NOT repeated here. Every setting below is fixed now, before any run (Judgment): EMA 9 is the main line (the
most common EMA in this kind of video); EMA 21 is shown as information only and can not be chosen afterwards.
Our Card 4 (always-in 1-minute VWAP cross, Zarattini and Aziz) is the close relative already tested: it is our
calibration case that one cent of slippage kills. New here: 3-minute bars and the EMA exit.

Data: 1-minute SIP bars 2016-2026, QQQ (main) and SPY (travel). Early-close days skipped. 3-minute bars are built
from 09:30 (b66.agg). VWAP = session VWAP of the 3-minute bars (typical price x volume, from 09:30). EMA(n) on
3-minute closes, carried across days (regular session only).
S25-1 rules, per day:
  Long signal: 3-minute bar k (k >= 1, its close at 09:36 to 15:30) closes above its VWAP while bar k-1 closed at
  or below its VWAP (a fresh cross up). Short signal (QQQ shorts only): the mirror (fresh cross down).
  Entry at the open of the first 1-minute bar after bar k ends (the next 3-minute open), one position at a time.
  Exit: the first later 3-minute bar (k+1 or after) that closes below EMA(n) for a long (above for a short) ->
  out at the next 3-minute open on 1-minute bars; flat at the open of the 15:55 1-minute bar at the latest.
  After an exit a new trade needs a fresh VWAP cross (the same bar as the exit signal counts).
Lines: S25-1L long only, EMA 9 (what the video shows); S25-1B long and short, EMA 9. Information: the same with
  EMA 21, and the plain VWAP cross on 3-minute bars (exit on the opposite VWAP cross instead of the EMA).
Sizing: 1x the account per trade. Costs $0.0035 a share + 1 cent each side (also 2 cents).
Control (G3): for every trade, a random entry on the same day at or after its signal (at most 15:30), same side,
  held the same number of minutes (cut at 15:55); 20 seeds, mean.
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats its control and positive at 2 cents; G4 the
  same rule positive on SPY; G6 positive at 2x commission + 2 cents. D1 / D2 / D3 as in batch 63.
Not testable here: the presenter's prop-firm pass odds and "triple the risk" step. Tripling the size triples the
  drawdown and the loss per losing day with it; it does not change whether the rule has an edge.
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
import run_batch65 as b65  # noqa: E402
import run_batch66 as b66  # noqa: E402
import run_batch67 as b67  # noqa: E402

TF = 3
SEEDS = b67.SEEDS


def day_trades(d, bars, b3, emas, allow_short, mode):
    """mode: ("ema", None) or ("vwap", None). Returns list of (ei, xi, side) on 1-minute indices."""
    vw = ie.vwap_line(b3)
    ts1 = [x[0] for x in bars]
    ek = b65.exit_index(bars, d, 1)
    t_first, t_last = cm.ts_at(d, "09:36"), cm.ts_at(d, "15:30")
    out, pos, ei, side = [], 0, None, 0

    def next_open(k):
        return bisect.bisect_left(ts1, b3[k][0] + 60 * TF)

    for k in range(len(b3)):
        c = b3[k][4]
        if pos:
            if mode == "ema":
                hit = (c < emas[k]) if side > 0 else (c > emas[k])
            else:
                hit = (c < vw[k]) if side > 0 else (c > vw[k])
            if hit:
                xi = min(next_open(k), ek)
                if xi > ei:
                    out.append((ei, xi, side))
                pos = 0
        if k < 1:
            continue
        tclose = b3[k][0] + 60 * TF
        if pos or tclose < t_first or tclose > t_last:
            continue
        up = c > vw[k] and b3[k - 1][4] <= vw[k - 1]
        dn = c < vw[k] and b3[k - 1][4] >= vw[k - 1]
        if up or (dn and allow_short):
            e = next_open(k)
            if e < ek:
                pos, ei, side = 1, e, (1 if up else -1)
    if pos and ek > ei:
        out.append((ei, ek, side))
    return out


def run(sym, rngs_seed):
    days, _prev = ie.load(sym)
    ema = {9: None, 21: None}
    res = {}
    keys = [("L", 9), ("B", 9), ("L", 21), ("B", 21), ("LX", 0), ("BX", 0)]
    for kk in keys:
        res[kk] = b67.Line(1.0)
    rngs = [random.Random("b68-%s-%d" % (rngs_seed, s)) for s in range(SEEDS)]
    stats = {kk: [0, 0, 0] for kk in keys}  # trades, minutes held, days with a trade
    alld = []
    for d, bars in days:
        b3 = b66.agg(bars, TF)
        series = {}
        for n in (9, 21):
            a, e, s = 2.0 / (n + 1), ema[n], []
            for x in b3:
                e = x[4] if e is None else e + a * (x[4] - e)
                s.append(e)
            ema[n], series[n] = e, s
        if d in cm.EARLY or len(bars) < 300:
            continue
        alld.append(d)
        ek = b65.exit_index(bars, d, 1)
        t15 = cm.ts_at(d, "15:30")
        for kk in keys:
            who, n = kk
            mode = "vwap" if n == 0 else "ema"
            tr = day_trades(d, bars, b3, series.get(n), who.startswith("B"), mode)
            if tr:
                stats[kk][2] += 1
            for ei, xi, side in tr:
                res[kk].add(sym, d, bars[ei][1], bars[xi][1], side)
                stats[kk][0] += 1
                stats[kk][1] += xi - ei
                if kk in (("L", 9), ("B", 9)):
                    ks = [k for k in range(ei, ek) if bars[k][0] <= t15]
                    hold = xi - ei
                    for s in range(SEEDS):
                        k = rngs[s].choice(ks)
                        x = min(k + hold, ek)
                        res[kk].add_ctl(s, d, bars[k][1], bars[x][1], side)
    return res, stats, alld


NAMES = {("L", 9): "S25-1L VWAP cross in, EMA 9 out, 3-min, long only",
         ("B", 9): "S25-1B VWAP cross in, EMA 9 out, 3-min, long/short",
         ("L", 21): "info: same, EMA 21, long only",
         ("B", 21): "info: same, EMA 21, long/short",
         ("LX", 0): "info: plain VWAP cross 3-min (VWAP exit), long only",
         ("BX", 0): "info: plain VWAP cross 3-min (VWAP exit), long/short"}


def main():
    rq, sq, alld = run("QQQ", "QQQ")
    rs, _ss, spy_days = run("SPY", "SPY")
    print("==== QQQ 1-minute, %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    out = []
    for kk, name in NAMES.items():
        n, mins, dd = sq[kk]
        print("\n-- %s: %d trades on %d of %d days (%.1f a trading day), average hold %.0f minutes"
              % (name, n, dd, len(alld), n / max(len(alld), 1), mins / max(n, 1)))
        line = b47.show_1x(name, rq[kk].res, alld)
        if kk in (("L", 9), ("B", 9)):
            ctl = b67.ctl_line(rq[kk], alld, "  control: random entries at/after the signal, same hold")
            sp = b47.show_1x("  SPY travel: same rule", rs[kk].res, spy_days)
            out.append((name, line, ctl, sp[0.01][0]["total_pct"] > 0, cs.g6(name, rq[kk].res)))
    print("\n==== gates (G5 only for a D1 line)")
    for name, line, ctl, travel, g6 in out:
        b48.verdict(name, line, ctl, travel, g6)


if __name__ == "__main__":
    main()
