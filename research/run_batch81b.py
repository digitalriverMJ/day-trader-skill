"""Batch 81b: two complete rules from Trader Drysdale's public reels (Instinct's Instagram inventory and
reel transcripts of 9 Dec 2026, Reported) that our records have never tested. Jose, 10 Dec 2026: "and if
there's anything there else you can use ... positive evolution in our learning path".
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Two ideas, two gated lines,
two ideas in the tally. Same data, costs, sizing, controls, gates and value area as batch 81
(run_batch81.py, whose helpers are reused unchanged). Session VWAP = hlc3 from 09:30, including the bar.

F  Failed breakout back to yesterday's point of control (reel Df-SFTMJaKa, 20 Nov 2026, audio: "we open
   above yesterday's value, but price can't hold up there. It falls back below VWAP and back inside
   yesterday's value ... So, I sell it. Stop goes above the high that just failed. We're going to target
   yesterday's point of control"; the same idea as pack section 8.3). Plus its mirror for days opening
   below value (the reel shows the short only; the long is printed separately as information).
   Day opens above yesterday's VAH (short) or below yesterday's VAL (long). His "no trades in the first
   15 minutes" (reel DcMct1EJp8E): signals from the 09:45 bar. Signal: the first 1-minute bar, 09:45 to
   15:00, that closes BELOW the session VWAP AND BELOW yesterday's VAH (short; long: above VWAP and above
   VAL). Entry at the next bar's open. Stop = the session high so far (short) + 1 cent, or the session low
   so far (long) - 1 cent. Target = yesterday's POC. No trade if the entry is already at or past the
   POC. Out at the 15:55 open. One a day.
   info    short side only, long side only; target yesterday's far value edge instead of the POC.

M  The "Madonna" first test of the initial balance (reels Df2pC5-phBZ, 17 Nov, and DcJo9EOpZYa, 17 Aug,
   audio: "the very first time the initial balance high or low gets touched after the first hour ... we
   are expecting the rejection ... Touching the level alone isn't enough. I want to see rejection: a wick,
   a hold, a failure to close through it ... stop beyond the swing, target the IB midpoint").
   IB = 09:30-10:29 bars: IBH, IBL, midpoint IBM. From the 10:30 bar, the first bar whose high >= IBH or
   whose low <= IBL is the first test (if one bar reaches both, no trade). Rejection = that bar closes
   back inside (below IBH for a high test, above IBL for a low test); entry at the next bar's open AGAINST
   the test (high test -> short). A test bar that closes through the edge: no Madonna trade that day.
   Stop = that bar's high + 1 cent (short) or low - 1 cent (long). Target IBM. No trade if the entry is
   past IBM or if the test bar ends after 15:00. Out at the 15:55 open. One a day.
   info    his touch-decay claim ("second touch, lower probability; third touch, even lower"): the same
           rejection rule on the 2nd and on the 3rd test of an edge (a new test starts when a bar reaches
           the edge after a bar that did not), each its own information line, one trade a day each.

Controls: random entries as in batch 81 (20 seeds). Gates G1 t >= 3, G2 2023+ positive with t >= 2, G3
beats random and positive at 2 cents, G4 SPY, G6. D1 / D2 / D3 as before.
Prior (Judgment): low. Our band fades and the 80% rule lost (batches 63, 81 D, and Instinct's 9 Dec run);
F's target is close and its stop is the day's extreme, so it has a better geometry than a band fade.
M is a fade of the first-hour edge with the tightest stop in the pack.
"""
import bisect
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch65 as b65  # noqa: E402
import run_batch72 as b72  # noqa: E402
import run_batch81 as b81  # noqa: E402


def fb_trade(d, bars, va, side_want=0, target="poc"):
    loc = b81.where(bars[0][1], va)
    if loc == "inside":
        return None
    side = -1 if loc == "above" else 1
    if side_want and side != side_want:
        return None
    ek = b65.exit_index(bars, d, 1)
    i45 = b81.idx_at(bars, d, "09:45")
    t15 = cm.ts_at(d, "15:00")
    pv = vv = 0.0
    hi, lo = -1e9, 1e9
    for j, b in enumerate(bars):
        tp = (b[2] + b[3] + b[4]) / 3.0
        pv += tp * b[5]; vv += b[5]
        hi = max(hi, b[2]); lo = min(lo, b[3])
        if j < i45:
            continue
        if b[0] + 60 > t15 or j + 1 >= len(bars) or j + 1 >= ek:
            return None
        vw = pv / vv if vv else b[4]
        c = b[4]
        if side < 0 and not (c < vw and c < va["vah"]):
            continue
        if side > 0 and not (c > vw and c > va["val"]):
            continue
        e = j + 1; px = bars[e][1]
        stop = hi + 0.01 if side < 0 else lo - 0.01
        tgt = va["poc"] if target == "poc" else (va["val"] if side < 0 else va["vah"])
        if (tgt - px) * side <= 0 or (px - stop) * side <= 0:
            return None
        x, how, _xj = b72.manage(bars, e, side, px, stop, tgt, ek)
        return {"e": e, "px": px, "x": x, "how": how, "side": side, "stop": stop, "tgt": tgt}
    return None


def run_f(days, va, side_want=0, target="poc"):
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d not in va or len(bars) < 300:
            continue
        alld.append(d)
        a = fb_trade(d, bars, va[d], side_want, target)
        if a:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld


def madonna_trade(d, bars, nth=1):
    i0 = b81.idx_at(bars, d, "10:30")
    if i0 < 50:
        return None
    H = max(b[2] for b in bars[:i0]); L = min(b[3] for b in bars[:i0]); M = (H + L) / 2.0
    ek = b65.exit_index(bars, d, 1)
    t15 = cm.ts_at(d, "15:00")
    # nth == 1: the first test of either edge decides the day. nth > 1: the nth test of an edge (counted
    # per edge; a test starts when a bar reaches the edge after a bar that did not); first such test only.
    cnt = {1: 0, -1: 0}
    prev = {1: False, -1: False}
    for j in range(i0, len(bars) - 1):
        b = bars[j]
        if b[0] + 60 > t15 or j + 1 >= ek:
            return None
        th, tl = b[2] >= H, b[3] <= L
        new = {1: th and not prev[1], -1: tl and not prev[-1]}
        prev = {1: th, -1: tl}
        if th and tl:
            if nth == 1:
                return None
            cnt[1] += new[1]; cnt[-1] += new[-1]
            continue
        for edge in (1, -1):
            if not new[edge]:
                continue
            cnt[edge] += 1
            k = (cnt[1] + cnt[-1]) if nth == 1 else cnt[edge]
            if k != nth:
                continue
            rejected = (b[4] < H) if edge > 0 else (b[4] > L)
            if not rejected:
                if nth == 1:
                    return None
                continue
            side = -edge
            e = j + 1; px = bars[e][1]
            stop = b[2] + 0.01 if edge > 0 else b[3] - 0.01
            if (M - px) * side <= 0 or (px - stop) * side <= 0:
                return None
            x, how, _xj = b72.manage(bars, e, side, px, stop, M, ek)
            return {"e": e, "px": px, "x": x, "how": how, "side": side, "stop": stop, "tgt": M}
        if nth == 1 and cnt[1] + cnt[-1] >= 1:
            return None
    return None


def run_m(days, nth=1):
    res, tr, alld = {}, {}, []
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        alld.append(d)
        a = madonna_trade(d, bars, nth)
        if a:
            res[d] = [(a["px"], a["x"], float(a["side"]))]
            tr[d] = (bars, [a])
    return res, tr, alld


def main():
    q, _p = ie.load("QQQ")
    s, _p = ie.load("SPY")
    print("==== QQQ %s to %s" % (q[0][0], q[-1][0]))
    vq, vs = b81.prior_va(q), b81.prior_va(s)

    print("\n==== F: failed breakout back inside yesterday's value and through VWAP, target yesterday's POC")
    fr, ft, fa = run_f(q, vq)
    sr, _t, sd = run_f(s, vs)
    b81.gate("F", "F failed breakout to yesterday's POC", fr, ft, fa, sr, sd)
    for lab, sw, tg in (("short only (his reel)", -1, "poc"), ("long only (mirror)", 1, "poc"),
                        ("target the far value edge", 0, "far")):
        r_, t_, _a = run_f(q, vq, sw, tg)
        b47.show_1x("  info: %s" % lab, r_, fa)
        b81.rstats(lab, t_)

    print("\n==== M: Madonna, first test of the initial balance edge after 10:30, rejection, target the midpoint")
    mr, mt, ma = run_m(q)
    sr, _t, sd = run_m(s)
    b81.gate("M", "M Madonna first IB test", mr, mt, ma, sr, sd)
    for k in (2, 3):
        r_, t_, _a = run_m(q, k)
        b47.show_1x("  info: touch decay, test number %d of an edge" % k, r_, ma)
        b81.rstats("test number %d" % k, t_)


if __name__ == "__main__":
    main()
