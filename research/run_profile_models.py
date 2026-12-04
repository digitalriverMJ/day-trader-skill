"""Volume-profile skeleton of Fabio Valentino's two models ("Trading LIVE with a World TOP Ranked Scalper",
Chart Fanatics, YouTube; rules from the auto-captions: Reported). He trades Nasdaq futures with ORDER FLOW:
big aggressive trades (30+ contracts a minute), delta, cumulative volume delta, low-volume nodes. We do not
have futures tick data with the buyer/seller side, so his TRIGGER cannot be tested here. This tests only
the profile skeleton he hangs it on, on QQQ 1-minute SIP bars 2016-2026. Research only. Sent by Jose on
4 Dec 2026. A failure here does NOT disprove his full model; a pass would not prove it either.

Profile: each 1-minute bar's volume spread evenly over its high-low range, in bins of 0.05% of price.
Value area = the 70% of the day's volume around the point of control (POC), built outward from the POC.

Model 1, trend ("out of balance", New York session), as stated: the market leaves balance (yesterday's
  value area), you never take the first drive, you wait for the retest and a full-body 1-minute candle
  closing back beyond the level, stop just past the aggression, risk-free fast, 1:2.5 minimum.
  Ours: open inside yesterday's value area. From 09:45 to 13:00: a 1-minute close above the value area
  high (VAH) = the first drive (not traded). Then a pullback touching the VAH, then the first 1-minute
  candle that closes up, above the VAH and above the previous minute's high -> enter at the next open.
  Stop 1 cent under the pullback's low. Target 2.5R; stop to break-even at 1R (variant: no break-even).
  A close back below the value area low (VAL) cancels. Mirror for shorts at the VAL.
Model 2, mean reversion (he uses it in LONDON and in summer compression, and says it fails in the New York
  session; tested here on New York hours anyway, since that is all QQQ trades): price pokes outside
  yesterday's value area, then closes back inside (failed auction) -> enter at the next open toward the
  POC; stop 1 cent past the poke's extreme; target the POC; skipped if the POC is less than 1R away.
  Shown for all months and for May-August only.
ASSUMED (Judgment): everything above that says "ours"; one trade a day; flat at the close; risk 1% a trade,
  at most 4x. Costs: $0.0035 a share + 1 cent slippage per side (also 2 cents and none).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402


def profile(bars):
    px = bars[0][1]
    step = px * 0.0005
    vol = {}
    for b in bars:
        lo, hi, v = int(b[3] / step), int(b[2] / step), b[5]
        n = hi - lo + 1
        for k in range(lo, hi + 1):
            vol[k] = vol.get(k, 0.0) + v / n
    if not vol:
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
    return (poc + 0.5) * step, (z + 1) * step, a * step          # POC, VAH, VAL


def sim_be(bars, i, side, entry, stop, target, end_i, be_r):
    r = abs(entry - stop)
    moved = False
    for k in range(i, end_i + 1):
        o, h, l = bars[k][1], bars[k][2], bars[k][3]
        if k > i and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o, "gap"
        if (side > 0 and l <= stop) or (side < 0 and h >= stop):
            return stop, ("breakeven" if moved else "stop")
        if (side > 0 and h >= target) or (side < 0 and l <= target):
            return target, "target"
        if be_r and not moved and ((side > 0 and h >= entry + be_r * r) or (side < 0 and l <= entry - be_r * r)):
            stop, moved = entry, True
    return bars[end_i][4], "close"


def last_index(d, bars):
    end_i = len(bars) - 1
    t1559 = cm.ts_at(d, "12:59" if d in cm.EARLY else "15:59")
    while end_i > 0 and bars[end_i][0] >= t1559:
        end_i -= 1
    return end_i


def model1(d, bars, prof, be_r):
    poc, vah, val = prof
    o = bars[0][1]
    if not (val < o < vah):
        return None
    t_from, t_to = cm.ts_at(d, "09:45"), cm.ts_at(d, "13:00")
    side, touched, plow = 0, False, None
    for k in range(1, len(bars) - 1):
        b = bars[k]
        if b[0] < t_from:
            continue
        if b[0] >= t_to:
            return None
        if side == 0:
            if b[4] > vah:
                side = 1
            elif b[4] < val:
                side = -1
            continue
        lvl = vah if side > 0 else val
        if (side > 0 and b[4] < val) or (side < 0 and b[4] > vah):
            return None
        if not touched:
            if (side > 0 and b[3] <= lvl) or (side < 0 and b[2] >= lvl):
                touched, plow = True, (b[3] if side > 0 else b[2])
            continue
        plow = min(plow, b[3]) if side > 0 else max(plow, b[2])
        up = b[4] > b[1] and b[4] > lvl and b[4] > bars[k - 1][2]
        dn = b[4] < b[1] and b[4] < lvl and b[4] < bars[k - 1][3]
        if (side > 0 and up) or (side < 0 and dn):
            entry = bars[k + 1][1]
            stop = plow - 0.01 if side > 0 else plow + 0.01
            if (side > 0 and entry <= stop) or (side < 0 and entry >= stop):
                return None
            r = abs(entry - stop)
            px, how = sim_be(bars, k + 1, side, entry, stop, entry + side * 2.5 * r, last_index(d, bars), be_r)
            return side, entry, stop, px, how
    return None


def model2(d, bars, prof, be_r):
    poc, vah, val = prof
    o = bars[0][1]
    if not (val < o < vah):
        return None
    t_from, t_to = cm.ts_at(d, "09:45"), cm.ts_at(d, "15:00")
    side, ext = 0, None
    for k in range(1, len(bars) - 1):
        b = bars[k]
        if b[0] >= t_to:
            return None
        if side == 0:
            if b[0] < t_from:
                continue
            if b[3] < val:
                side, ext = 1, b[3]          # poked below: a buy when it comes back
            elif b[2] > vah:
                side, ext = -1, b[2]
            else:
                continue
        ext = min(ext, b[3]) if side > 0 else max(ext, b[2])
        back = (side > 0 and b[4] > val and b[4] > b[1]) or (side < 0 and b[4] < vah and b[4] < b[1])
        if back:
            entry = bars[k + 1][1]
            stop = ext - 0.01 if side > 0 else ext + 0.01
            r = abs(entry - stop)
            if r <= 0 or (poc - entry) * side < r:
                return None
            px, how = sim_be(bars, k + 1, side, entry, stop, poc, last_index(d, bars), be_r)
            return side, entry, stop, px, how
    return None


def main():
    days, _ = ie.load()
    alld = [d for d, _ in days]
    profs, prev = {}, None
    for d, bars in days:
        if prev is not None:
            profs[d] = prev
        prev = profile(bars)
    runs = [("Fabio 1 trend, break-even at 1R", model1, 1.0, None),
            ("Fabio 1 trend, no break-even", model1, 0, None),
            ("Fabio 2 reversion to POC, break-even at 1R", model2, 1.0, None),
            ("Fabio 2 reversion to POC, no break-even", model2, 0, None),
            ("Fabio 2 reversion, May-August only", model2, 1.0, (5, 6, 7, 8))]
    for name, fn, be_r, months in runs:
        res = {}
        for d, bars in days:
            if d in profs and len(bars) >= 200 and (months is None or d.month in months):
                x = fn(d, bars, profs[d], be_r)
                if x:
                    res[d] = x
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        print("== %s: %d trades, exits %s" % (name, len(res), hows))
        rq.run_risk(name[:8], res, alld)
        rq.run_risk(name[:8], res, alld, long_only=True)


if __name__ == "__main__":
    main()
