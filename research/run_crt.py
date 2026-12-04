"""Candle Range Theory, the 3-candle setup ("He Made $400,000 With Just 3 Candles", Mike Babayan / Nitro
Trades on IQCapital, YouTube; rules from the auto-captions: Reported). He trades NQ/ES futures; we use QQQ
1-minute SIP bars 2016-2026, regular hours only. Research only. Sent by Jose on 4 Dec 2026.
Claims (Reported, unverified): 70-80% wins at 1.5 reward:risk; "$350-400K" from it; sponsor: prop-firm
challenges.

Rules as stated: on 15-minute, 30-minute or 1-hour candles. C1: mark its high and low. C2 sweeps C1's low
  and its body closes back inside C1's range (long; mirror for shorts). C3 must break C2's high: enter
  there with a stop order (no break during C3 = setup over). Target = C1's high. Stop placed so that
  reward:risk = 1.5. Trade the FIRST setup of the New York session, 09:30-12:00, on whichever timeframe
  forms it first; 1-2 trades a day. "Rebreak" entry (higher win rate): wait for the 1-minute price to
  break C2's high, pull back below it, then break it again. Bias: after a key low is swept and reclaimed
  only longs; after a key high is swept and rejected only shorts. Skips Mondays.
Ours (Judgment): candles counted from 09:30 (futures hours start on the hour; QQQ has no night session);
  the fill is 1 cent past C2's extreme or the minute's open if it gapped through; the key levels for the
  bias are yesterday's high and low; one trade a day; if neither target nor stop, flat at the close.
  "1.5" read as reward = 1.5 x risk; also shown the other way (risk = 1.5 x reward).
Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none). Risk 1% of equity, at most 4x.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_profile_models as rpm  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def candles(bars, minutes):
    t0, out = bars[0][0], {}
    for k, b in enumerate(bars):
        out.setdefault((b[0] - t0) // (60 * minutes), []).append(k)
    res = []
    for s in sorted(out):
        idx = out[s]
        if len(idx) < minutes * 0.8:
            continue
        res.append((s, bars[idx[0]][1], max(bars[k][2] for k in idx), min(bars[k][3] for k in idx),
                    bars[idx[-1]][4], idx[0], idx[-1]))
    return res


def setups(bars, tfs, t_end):
    """All setups (time C2 closed, side, C1, C2, C3) with C2 closed before t_end."""
    out = []
    for tf in tfs:
        cs = candles(bars, tf)
        for j in range(len(cs) - 2):
            c1, c2, c3 = cs[j], cs[j + 1], cs[j + 2]
            if c2[0] != c1[0] + 1 or c3[0] != c2[0] + 1:
                continue
            if bars[c2[6]][0] + 60 > t_end:
                break
            lo_sweep = c2[3] < c1[3] and c1[3] < c2[4] < c1[2]
            hi_sweep = c2[2] > c1[2] and c1[3] < c2[4] < c1[2]
            if lo_sweep == hi_sweep:
                continue
            out.append((bars[c2[6]][0], tf, 1 if lo_sweep else -1, c1, c2, c3))
    out.sort(key=lambda x: (x[0], x[1]))
    return out


def entry_in(bars, side, lvl, c3, rebreak, t_end):
    """(index, fill) of the entry inside C3, or None."""
    broke, pulled = False, False
    for k in range(c3[5], c3[6] + 1):
        b = bars[k]
        if b[0] >= t_end:
            return None
        through = b[2] > lvl if side > 0 else b[3] < lvl
        if not rebreak:
            if through:
                return k, (max(lvl + 0.01, b[1]) if side > 0 else min(lvl - 0.01, b[1]))
            continue
        if not broke:
            broke = through
            if broke and ((side > 0 and b[4] < lvl) or (side < 0 and b[4] > lvl)):
                pulled = True
            continue
        if not pulled:
            if (side > 0 and b[3] < lvl) or (side < 0 and b[2] > lvl):
                pulled = True
                if (side > 0 and b[4] > lvl) or (side < 0 and b[4] < lvl):
                    continue                    # pulled back and re-broke inside one minute: ambiguous, wait
            continue
        if through:
            return k, (max(lvl + 0.01, b[1]) if side > 0 else min(lvl - 0.01, b[1]))
    return None


def crt_day(d, bars, prev, tfs=(15, 30, 60), rebreak=False, rr=1.5, inverse=False, bias=False, skip_mon=False):
    if len(bars) < 200 or (skip_mon and d.weekday() == 0):
        return None
    t_end = cm.ts_at(d, "12:00")
    pdh, pdl = max(b[2] for b in prev), min(b[3] for b in prev)
    for t_c2, tf, side, c1, c2, c3 in setups(bars, tfs, t_end):
        if bias:
            low_so_far = min(bars[k][3] for k in range(0, c2[6] + 1))
            high_so_far = max(bars[k][2] for k in range(0, c2[6] + 1))
            ok_long = low_so_far < pdl and c2[4] > pdl
            ok_short = high_so_far > pdh and c2[4] < pdh
            if (side > 0 and not ok_long) or (side < 0 and not ok_short):
                continue
        lvl = c2[2] if side > 0 else c2[3]
        e = entry_in(bars, side, lvl, c3, rebreak, t_end)
        if e is None:
            continue
        k, entry = e
        target = c1[2] if side > 0 else c1[3]
        reward = (target - entry) * side
        if reward <= 0.02:
            continue
        risk = reward * rr if inverse else reward / rr
        stop = entry - side * risk
        px, how = rpm.sim_be(bars, k, side, entry, stop, target, rpm.last_index(d, bars), 0)
        return side, entry, stop, px, how
    return None


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    runs = [
        ("CRT direct break, all 3 timeframes", {}),
        ("CRT rebreak, all 3 timeframes", dict(rebreak=True)),
        ("CRT direct, 15-minute only", dict(tfs=(15,))),
        ("CRT direct, 30-minute only", dict(tfs=(30,))),
        ("CRT direct, 1-hour only", dict(tfs=(60,))),
        ("CRT direct + bias (yesterday's level swept)", dict(bias=True)),
        ("CRT rebreak + bias + skip Mondays (full rules)", dict(rebreak=True, bias=True, skip_mon=True)),
        ("CRT direct, risk = 1.5 x reward (other reading)", dict(inverse=True)),
    ]
    for name, kw in runs:
        res = {}
        for i in range(1, len(days)):
            x = crt_day(days[i][0], days[i][1], days[i - 1][1], **kw)
            if x:
                res[days[i][0]] = x
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        wins = sum(1 for v in res.values() if (v[3] - v[1]) * v[0] > 0)
        print("== %s: %d trades, gross win rate %.0f%%, exits %s" % (name, len(res), 100.0 * wins / max(1, len(res)), hows))
        rq.run_risk(name[:10], res, alld)
        rq.run_risk(name[:10], res, alld, long_only=True)


if __name__ == "__main__":
    main()
