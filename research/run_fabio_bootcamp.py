"""Volume-profile rules from Fabio Valentino's bootcamp (Pavlovic's retelling, days 1-8) and his "value
migration" model (IQCapital video), all sent by Jose on 4 Dec 2026. Rules from the auto-captions: Reported.
He trades Nasdaq futures with ORDER FLOW (big trades, delta, CVD), which we cannot see: only the profile
skeleton is tested, on QQQ 1-minute SIP bars 2016-2026. Research only. A failure does not disprove his full
method; a pass would not prove it.

Profile (as run_profile_models.py): each 1-minute bar's volume spread evenly over its high-low range; value
area = 70% of volume built outward from the point of control (POC).

T1 Locked value (bootcamp days 1-4): the daily bias comes from value migration; trade only with it, at
  yesterday's levels (VAH, POC, VAL), after a confirmation candle.
  Ours: bias up = yesterday's VAH, POC and VAL all above the day before's; down = all below; else no
  trade ("balance"). From 09:45 to 13:00, the first 5-minute candle that dips to one of yesterday's three
  levels and closes back above it, green (mirror for down) -> enter at the next minute's open. Stop 1 cent
  past that candle; target 2R; stop to break-even at 1R (and a no-break-even variant). Control: the same
  trade at the same levels without the bias.
T2 Stacked profiles (bootcamp days 5-6): when several days' value areas overlap, the merged area is one
  big balance; an open outside it should run in that direction.
  Ours: stacked = the last three days' value areas overlap in a chain; merged area = lowest VAL to highest
  VAH. Open above it -> long at 09:31, stop 1 cent inside the merged VAH, hold to the close (mirror below).
  Control: days not stacked, the same trade against yesterday's value area only.
T3 Value migration (IQCapital): on 5-minute candles, each candle's own profile. A green candle whose POC is
  above the previous candle's POC -> a buy limit at its VAH, stop 1 cent under its VAL, target 1R (mirror
  for shorts). Ours: the limit lives for the next 5 minutes only; one position at a time; signals 09:35 to
  15:30; flat at the close; 1-basis-point bins (0.05% is too coarse for 5 minutes). With and without the
  T1 daily bias as a filter. Variant: the limit at the candle's POC ("put my position at the value area").
ASSUMED (Judgment): everything after "Ours"; risk 1% of equity a trade, at most 4x; in T3 a day's trades are
  summed. Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_profile_models as rpm  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def prof(bars, frac):
    """(POC, VAH, VAL) with bins of `frac` of the first open."""
    step = bars[0][1] * frac
    vol = {}
    for b in bars:
        lo, hi, v = int(b[3] / step), int(b[2] / step), b[5]
        n = hi - lo + 1
        for k in range(lo, hi + 1):
            vol[k] = vol.get(k, 0.0) + v / n
    if not vol or sum(vol.values()) <= 0:
        return None
    poc = max(vol, key=vol.get)
    total, inside = sum(vol.values()), vol[poc]
    a = z = poc
    while inside < 0.7 * total:
        up, dn = vol.get(z + 1, 0.0), vol.get(a - 1, 0.0)
        if up == 0 and dn == 0:
            break
        if up >= dn:
            z += 1
            inside += up
        else:
            a -= 1
            inside += dn
    return (poc + 0.5) * step, (z + 1) * step, a * step


def migration(y, yy):
    if y[0] > yy[0] and y[1] > yy[1] and y[2] > yy[2]:
        return 1
    if y[0] < yy[0] and y[1] < yy[1] and y[2] < yy[2]:
        return -1
    return 0


def overlap(a, b):
    return a[2] < b[1] and b[2] < a[1]


def fives(bars):
    t0, out = bars[0][0], {}
    for k, b in enumerate(bars):
        out.setdefault((b[0] - t0) // 300, []).append(k)
    return out


def t1(d, bars, y, yy, use_bias, be_r):
    bias = migration(y, yy)
    if use_bias and bias == 0:
        return None
    sides = [bias] if use_bias else [1, -1]
    t_to = cm.ts_at(d, "13:00")
    five = fives(bars)
    for s in sorted(five):
        idx = five[s]
        if s < 3:
            continue
        if bars[idx[-1]][0] + 60 > t_to or idx[-1] + 1 >= len(bars):
            return None
        o, c = bars[idx[0]][1], bars[idx[-1]][4]
        h, lo = max(bars[k][2] for k in idx), min(bars[k][3] for k in idx)
        for side in sides:
            hit = any(lo <= v < c for v in y) and c > o if side > 0 else any(c < v <= h for v in y) and c < o
            if not hit:
                continue
            k = idx[-1] + 1
            entry = bars[k][1]
            stop = lo - 0.01 if side > 0 else h + 0.01
            if (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
                return None
            r = abs(entry - stop)
            px, how = rpm.sim_be(bars, k, side, entry, stop, entry + side * 2 * r, rpm.last_index(d, bars), be_r)
            return side, entry, stop, px, how
    return None


def t2(d, bars, p3, stacked_only):
    y, yy, yyy = p3
    stacked = overlap(y, yy) and overlap(yy, yyy)
    if stacked != stacked_only:
        return None
    hi, lo = (max(y[1], yy[1], yyy[1]), min(y[2], yy[2], yyy[2])) if stacked else (y[1], y[2])
    o = bars[0][1]
    side = 1 if o > hi else (-1 if o < lo else 0)
    if not side or len(bars) < 2:
        return None
    entry = bars[1][1]
    stop = hi - 0.01 if side > 0 else lo + 0.01
    if (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
        return None
    px, how = rpm.sim_be(bars, 1, side, entry, stop, entry + side * 1e9, rpm.last_index(d, bars), 0)
    return side, entry, stop, px, how


def t3(d, bars, bias, at_poc=False):
    five = fives(bars)
    keys = sorted(five)
    end_i = rpm.last_index(d, bars)
    t_last = cm.ts_at(d, "15:30")
    trades, free_from, prev = [], 0, None
    for n, s in enumerate(keys):
        idx = five[s]
        cur = prof([bars[k] for k in idx], 0.0001)
        if prev is None or cur is None or n + 1 >= len(keys):
            prev = cur
            continue
        p_prev, prev = prev, cur
        if idx[0] < free_from or bars[idx[-1]][0] + 60 > t_last:
            continue
        o, c = bars[idx[0]][1], bars[idx[-1]][4]
        side = 1 if (cur[0] > p_prev[0] and c > o) else (-1 if (cur[0] < p_prev[0] and c < o) else 0)
        if not side or (bias is not None and side != bias):
            continue
        lvl = cur[0] if at_poc else (cur[1] if side > 0 else cur[2])
        stop = cur[2] - 0.01 if side > 0 else cur[1] + 0.01
        fill = None
        for k in five[keys[n + 1]]:
            b = bars[k]
            if k > end_i:
                break
            if side > 0 and b[3] <= lvl:
                fill = (k, min(lvl, b[1]))
                break
            if side < 0 and b[2] >= lvl:
                fill = (k, max(lvl, b[1]))
                break
        if fill is None:
            continue
        k, entry = fill
        if abs(entry - stop) < 0.01 or (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
            continue                     # a fill within a cent of the stop is no trade
        r = abs(entry - stop)
        px, how = rpm.sim_be(bars, k, side, entry, stop, entry + side * r, end_i, 0)
        trades.append((side, entry, stop, px, how))
        j = k
        while j < end_i and not ((side > 0 and (bars[j][3] <= stop or bars[j][2] >= entry + r)) or
                                 (side < 0 and (bars[j][2] >= stop or bars[j][3] <= entry - r))):
            j += 1
        free_from = j + 1
    return trades


def acct_multi(res, comm, slip, long_only):
    per, rs = {}, []
    for d, trades in res.items():
        for side, entry, stop, px, how in trades:
            if long_only and side < 0:
                continue
            e, x = entry + side * slip, px - side * slip
            rps = abs(entry - stop)
            shares = min(4.0 / e, 0.01 / rps)
            per[d] = per.get(d, 0.0) + side * (x - e) * shares - 2 * comm * shares
            rs.append((side * (x - e) - 2 * comm) / rps)
    return per, rs


def exits(res):
    hows = {}
    for v in res.values():
        hows[v[4]] = hows.get(v[4], 0) + 1
    return hows


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    P = [prof(bars, 0.0005) if len(bars) >= 200 else None for _, bars in days]
    ok = lambda i: all(P[j] is not None for j in range(i - 3, i)) and len(days[i][1]) >= 200  # noqa: E731

    for name, use_bias, be_r in (("T1 locked value + bias, BE at 1R", True, 1.0),
                                 ("T1 locked value + bias, no BE", True, 0),
                                 ("T1 control: same levels, no bias", False, 1.0)):
        res = {}
        for i in range(3, len(days)):
            if ok(i):
                x = t1(days[i][0], days[i][1], P[i - 1], P[i - 2], use_bias, be_r)
                if x:
                    res[days[i][0]] = x
        print("== %s: %d trades, exits %s" % (name, len(res), exits(res)))
        rq.run_risk(name[:8], res, alld)
        rq.run_risk(name[:8], res, alld, long_only=True)

    bias_days = sum(1 for i in range(3, len(days)) if ok(i) and migration(P[i - 1], P[i - 2]))
    print("   days with a migration bias: %d of %d" % (bias_days, sum(1 for i in range(3, len(days)) if ok(i))))

    for name, st in (("T2 stacked, open outside merged value", True), ("T2 control: not stacked, outside yesterday's value", False)):
        res = {}
        for i in range(3, len(days)):
            if ok(i):
                x = t2(days[i][0], days[i][1], (P[i - 1], P[i - 2], P[i - 3]), st)
                if x:
                    res[days[i][0]] = x
        bars_of = dict(days)
        ran = sum(1 for dd, v in res.items() if (bars_of[dd][-1][4] - v[1]) * v[0] > 0)
        print("== %s: %d trades, closed further in that direction than the 09:31 open on %.0f%%, exits %s"
              % (name, len(res), 100.0 * ran / max(1, len(res)), exits(res)))
        rq.run_risk(name[:8], res, alld)
        rq.run_risk(name[:8], res, alld, long_only=True)

    for name, filt, at_poc in (("T3 value migration, every signal", False, False),
                               ("T3 value migration + daily bias", True, False),
                               ("T3 entry at the candle POC instead", False, True)):
        res = {}
        for i in range(3, len(days)):
            if ok(i):
                b = migration(P[i - 1], P[i - 2]) if filt else None
                if filt and not b:
                    continue
                tr = t3(days[i][0], days[i][1], b, at_poc)
                if tr:
                    res[days[i][0]] = tr
        n = sum(len(v) for v in res.values())
        wins = sum(1 for v in res.values() for t in v if (t[3] - t[1]) * t[0] > 0)
        print("== %s: %d trades on %d days, gross win rate %.0f%%" % (name, n, len(res), 100.0 * wins / max(1, n)))
        for lo in (False, True):
            for label, comm, slip in rq.COSTS:
                per, rs = acct_multi(res, comm, slip, lo)
                rq.line(name[:8] + (" LONG" if lo else ""), label, alld, per)
                if label == rq.COSTS[0][0]:
                    print("      avg R a trade %+.3f over %d trades" % (sum(rs) / max(1, len(rs)), len(rs)))


if __name__ == "__main__":
    main()
