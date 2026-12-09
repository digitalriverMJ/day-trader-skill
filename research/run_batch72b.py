"""Strategy batch 72b: S21-1b variants read from the reel's chart frames (Jose sent 5 frames on 8 Dec 2026, evening).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN, and before any batch 72 result was seen.

Why (Reported: screenshots of the traderdrysdale "VWAP bounce" reel; the charts are Nasdaq-100 futures, 5-minute):
the frames agree with batch 72 on range days (inside the bands: no trade), acceptance (several closes beyond a band),
the sign of weakness (a red candle closing below VWAP; the entry comes after it closes) and the stop (just beyond
that candle). Two things differ from batch 72's fixed rules:
1. Target. He says "and I ride it"; in the long example the profit box runs to about 4R, past the day's high so far,
   so the trade is held, not closed at the old extreme. Variant RIDE: no target; exit at the stop or at the open of
   the 15:55 minute.
2. Touch. In two frames the pullback stops a hair short of VWAP. Variant NEAR: the test counts when the 5-minute bar
   comes within 0.25 x sd of VWAP (short: high >= VWAP - 0.25 sd; long: low <= VWAP + 0.25 sd); the sign of weakness
   (strength) still has to close below (above) VWAP.
Variant BOTH: RIDE and NEAR together.
Everything else exactly as batch 72: 5-minute bars, VWAP +/- k x sd with k in {1, 2} chosen on 2016-2022 only for each
variant (highest t at 1 cent, at least 40 trades there), three closes in a row beyond a band, first test only, the
touch bar or the next two, entries 10:00 to 15:30, stop 1 cent beyond the signal bar, stop first in a shared minute,
one trade a day, costs, random control at or after the signal with the same stop distance (and the same target
distance; RIDE has none), SPY travel, G6, D1 / D2 / D3. Batch 72's own result is not changed by this file.
Every number above is Judgment. Prior (Judgment): low.
"""
import bisect
import os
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
import run_batch72 as b72  # noqa: E402

TOL = 0.25
FAR = 1e9
VARS = (("RIDE", False, True), ("NEAR", True, False), ("BOTH", True, True))


def day_trade(d, bars, k, near, ride):
    b5 = b64.five_min(bars)
    vw, sd = b72.bands(b5)
    ts1 = [x[0] for x in bars]
    ek = b65.exit_index(bars, d, 1)
    t10, t1530 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    tol = TOL if near else 0.0
    trend, run_u, run_d = 0, 0, 0
    touch = None
    for i in range(len(b5)):
        x = b5[i]
        c = x[4]
        run_u = run_u + 1 if c > vw[i] + k * sd[i] else 0
        run_d = run_d + 1 if c < vw[i] - k * sd[i] else 0
        if run_u >= 3 and trend != 1:
            trend, touch = 1, None
            continue
        if run_d >= 3 and trend != -1:
            trend, touch = -1, None
            continue
        if trend == 0:
            continue
        if touch is None:
            if (trend < 0 and x[2] >= vw[i] - tol * sd[i]) or (trend > 0 and x[3] <= vw[i] + tol * sd[i]):
                touch = i
            else:
                continue
        if i > touch + 2:
            return None
        sig = (c < x[1] and c < vw[i]) if trend < 0 else (c > x[1] and c > vw[i])
        if not sig:
            continue
        t_sig = x[0] + 300
        e = bisect.bisect_left(ts1, t_sig)
        if e >= ek or not (t10 <= ts1[e] <= t1530):
            return None
        px = bars[e][1]
        if trend < 0:
            stop = x[2] + 0.01
            R = stop - px
            if R <= 0:
                return None
            tgt = -FAR if ride else min(min(y[3] for y in b5[:i + 1]), px - R)
        else:
            stop = x[3] - 0.01
            R = px - stop
            if R <= 0:
                return None
            tgt = FAR if ride else max(max(y[2] for y in b5[:i + 1]), px + R)
        xx, how, _xj = b72.manage(bars, e, trend, px, stop, tgt, ek)
        return {"e": e, "px": px, "x": xx, "how": how, "side": trend, "stop": stop, "tgt": tgt, "t": t_sig}
    return None


def run(sym, k, near, ride):
    days, _prev = ie.load(sym)
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        alld.append(d)
        a = day_trade(d, bars, k, near, ride)
        if a:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld


def main():
    for tag, near, ride in VARS:
        V = {k: run("QQQ", k, near, ride) for k in (1, 2)}
        alld = V[1][2]
        print("\n==== %s (near %s, ride %s): versions, 2016-2022 only, 1 cent" % (tag, near, ride))
        best = None
        for k in (1, 2):
            res = V[k][0]
            n_a = sum(len(v) for d, v in res.items() if d.year < 2023)
            sa = b64.qstats(res, alld)[2]
            print("  band %d sd | trades 2016-22 %4d (all %4d) | total %+6.1f%% t %5.2f"
                  % (k, n_a, sum(len(v) for v in res.values()), sa.get("total_pct", 0.0), sa.get("t", 0.0)))
            if n_a >= 40 and sa and (best is None or sa["t"] > best[1]):
                best = (k, sa["t"])
        if best is None:
            print("  no version with 40+ trades in 2016-2022")
            continue
        k = best[0]
        res, tr, _a = V[k]
        name = "S21-1b %s, first test, band %d sd" % (tag, k)
        print("-- chosen: %s" % name)
        line = b47.show_1x(name, res, alld)
        ctl = b72.control(tr, alld)
        hits = [a for _b, tl in tr.values() for a in tl]
        print("  exits: target %.0f%% | stop %.0f%% | 15:55 %.0f%%"
              % tuple(sum(1 for a in hits if a["how"] == h) / len(hits) * 100 for h in ("target", "stop", "time")))
        sres, _t, sdays = run("SPY", k, near, ride)
        sp = b47.show_1x("  SPY travel: same rule", sres, sdays)
        g6 = cs.g6(name, res)
        b48.verdict(name, line, ctl, sp[0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
