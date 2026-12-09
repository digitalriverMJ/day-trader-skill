"""Strategy batch 72c: S21-1c "first pullback to the band" (traderdrysdale frame Jose sent on 8 Dec 2026, evening).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source (Reported, one chart frame and its caption; "15 years trading. This setup has made m..." then "Wait for
acceptance outside the VWAP band. Look for the first pullback. Define the risk before entering."): the chart
(Nasdaq-100 futures, 5-minute) shows VWAP with +1 sigma and -1 sigma bands; price closes above +1 sigma for
several bars, then pulls back to the +1 sigma band (not to VWAP); a green candle bounces off the band; long at
about its close, stop just below the band and the candle's low, a profit box of about 5R above; "1%" account
risk is shown. What is new against batches 63, 72 and 72b: the pullback is to the band edge, not to VWAP.

QQQ translation (Judgment, every number fixed now):
Data: QQQ 1-minute SIP bars 2016-2026 (SPY for travel) rolled to 5-minute bars from 09:30; early-close days
skipped; execution on 1-minute bars. VWAP and the volume-weighted sd as in batch 72 (run_batch72.bands); band =
VWAP +/- 1 sd (the frame shows 1 sigma; no other width is tried).
Acceptance: three 5-minute closes in a row above the upper band (up day) or below the lower band (down day);
until the trade is signalled, a later acceptance the other way replaces it.
First pullback (up day): the first 5-minute bar after the acceptance whose low reaches the upper band. Sign of
strength: in that bar or the next two, the first bar that closes above its open and above the upper band -> buy
at the next 1-minute open (the bar after it ends), entries 10:00 to 15:30. Stop: 1 cent below that bar's low.
Mirror for a down day (short; touch = high reaches the lower band; red close below the lower band; stop 1 cent
above the bar's high). No signal in those three bars: no trade that day (first pullback only). One trade a day.
Exit versions, fixed now, one chosen on 2016-2022 only (highest t at 1 cent, at least 40 trades there):
  T5    target 5R from the entry (the frame's profit box), else out at the 15:55 minute's open;
  RIDE  no target, out at the stop or the 15:55 minute's open.
Stop first when stop and target share a minute; a minute opening beyond the stop exits at its open.
Sizing: 1x the account per trade, not the frame's 1% risk (with stops this tight, 1% risk would need several
times the account; Judgment). Costs $0.0035 a share + 1 cent each side (also 2 cents).
Control (G3): for every trade, a random entry on the same day at or after its signal (to 15:30), same side, same
stop and target distances in %; 20 seeds, mean (run_batch72.control).
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats the control and positive at 2 cents; G4 SPY
positive; G6 positive at 2x commission + 2 cents; G5 shuffle only for a D1 line. D1 / D2 / D3 as before.
Prior (Judgment): low; every VWAP-pullback version so far had no edge after costs.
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

K = 1.0
FAR = 1e9
VERSIONS = (("T5", False), ("RIDE", True))


def day_trade(d, bars, ride):
    b5 = b64.five_min(bars)
    vw, sd = b72.bands(b5)
    ts1 = [x[0] for x in bars]
    ek = b65.exit_index(bars, d, 1)
    t10, t1530 = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    trend, run_u, run_d = 0, 0, 0
    touch = None
    for i in range(len(b5)):
        x = b5[i]
        c = x[4]
        up, dn = vw[i] + K * sd[i], vw[i] - K * sd[i]
        run_u = run_u + 1 if c > up else 0
        run_d = run_d + 1 if c < dn else 0
        if run_u >= 3 and trend != 1:
            trend, touch = 1, None
            continue
        if run_d >= 3 and trend != -1:
            trend, touch = -1, None
            continue
        if trend == 0:
            continue
        if touch is None:
            if (trend > 0 and x[3] <= up) or (trend < 0 and x[2] >= dn):
                touch = i
            else:
                continue
        if i > touch + 2:
            return None
        sig = (c > x[1] and c > up) if trend > 0 else (c < x[1] and c < dn)
        if not sig:
            continue
        t_sig = x[0] + 300
        e = bisect.bisect_left(ts1, t_sig)
        if e >= ek or not (t10 <= ts1[e] <= t1530):
            return None
        px = bars[e][1]
        if trend > 0:
            stop = x[3] - 0.01
            R = px - stop
            if R <= 0:
                return None
            tgt = FAR if ride else px + 5 * R
        else:
            stop = x[2] + 0.01
            R = stop - px
            if R <= 0:
                return None
            tgt = -FAR if ride else px - 5 * R
        xx, how, _xj = b72.manage(bars, e, trend, px, stop, tgt, ek)
        return {"e": e, "px": px, "x": xx, "how": how, "side": trend, "stop": stop, "tgt": tgt, "t": t_sig}
    return None


def run(days, ride):
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        alld.append(d)
        a = day_trade(d, bars, ride)
        if a:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld


def main():
    q, _p = ie.load("QQQ")
    V = {tag: run(q, ride) for tag, ride in VERSIONS}
    alld = V["T5"][2]
    print("==== QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    print("\n==== versions, 2016-2022 only, 1 cent")
    best = None
    for tag, _ride in VERSIONS:
        res = V[tag][0]
        n_a = sum(len(v) for d, v in res.items() if d.year < 2023)
        sa = b64.qstats(res, alld)[2]
        nl = sum(1 for v in res.values() for t in v if t[2] > 0)
        print("  %-4s | trades 2016-22 %4d (all %4d; %d long, %d short) | total %+6.1f%% t %5.2f"
              % (tag, n_a, sum(len(v) for v in res.values()), nl, sum(len(v) for v in res.values()) - nl,
                 sa.get("total_pct", 0.0), sa.get("t", 0.0)))
        if n_a >= 40 and sa and (best is None or sa["t"] > best[1]):
            best = (tag, sa["t"])
    if best is None:
        print("  no version with 40+ trades in 2016-2022")
        return
    tag = best[0]
    ride = dict(VERSIONS)[tag]
    res, tr, _a = V[tag]
    name = "S21-1c first pullback to the 1 sd band, %s" % tag
    print("\n-- chosen: %s" % name)
    line = b47.show_1x(name, res, alld)
    ctl = b72.control(tr, alld)
    hits = [a for _b, tl in tr.values() for a in tl]
    print("  exits: target %.0f%% | stop %.0f%% | 15:55 %.0f%%"
          % tuple(sum(1 for a in hits if a["how"] == h) / len(hits) * 100 for h in ("target", "stop", "time")))
    other = [t for t, _r in VERSIONS if t != tag][0]
    b47.show_1x("  info: the other exit (%s)" % other, V[other][0], alld)
    s, _p = ie.load("SPY")
    sres, _t, sdays = run(s, ride)
    sp = b47.show_1x("  SPY travel: same rule", sres, sdays)
    g6 = cs.g6(name, res)
    print("\n==== gates (G5 only for a D1 line)")
    b48.verdict(name, line, ctl, sp[0.01][0]["total_pct"] > 0, g6)


if __name__ == "__main__":
    main()
