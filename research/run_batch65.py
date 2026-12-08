"""Strategy batch 65: five short ideas from the 8 Dec 2026 short-strategy search (S23-1 to S23-5). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close on 8 Dec 2026 at Jose's
request ("Run everything now"); G5 (shuffle) only for a line that reaches D1.

Sources (all Reported from search summaries; no page could be read here; every number is Judgment, set now):
  S23-1 green-to-red: therighttrader.com red-to-green page (the mirror). S23-2 wide-range reversal climax:
  Linda Raschke deck (studylib.net/doc/26985928). S23-3 Low 2 at the 20 EMA: Al Brooks (brookstradingcourse
  forum). S23-4 first red day: tradezella.com "first red day". S23-5 overbought-day short: tradingmarkets.com
  RSI(2) pages (multi-day there; same day here).
Data: QQQ (SPY for the travel test) 1-minute SIP bars 2016-2026. Early-close days skipped. Costs $0.0035 a
share + 1 cent each side (also 2 cents), 1x the account per trade. Previous close is dividend-adjusted.
Engine: a signal is read at a bar's close. Market entries fill at the next bar's open. Stop entries (S23-2,
S23-3) fill when a later bar (within the stated bars) trades through the level: at its open if it opens
beyond, else at the level; on that fill bar the stop counts as hit if the bar also reaches it
(conservative). Stop first if both stop and target are touched in one bar; target fills at the target or
the open if better. Out at the open of the 15:55 bar. Trades in a line are sequential.

S23-1 Green-to-red short (1-minute): open >= previous close x 1.002. From 09:35 to 11:30, the first 1-minute
  close below the previous close -> short next open. Stop: day's high so far + 1 cent. Target: the previous
  day's low if at least 2R below the entry, else 2R. One trade a day. Control S23-1r: random shorts on the
  same days (entry minute drawn 09:36-11:31, same stop and target distances in %, 20 seeds, mean). Info:
  mirror red-to-green long.
S23-2 Wide-range reversal climax (5-minute): Keltner upper = EMA(20) of closes + 1.5 x the mean true range
  of the last 20 bars, within the day (valid from the 21st bar). Setup: an up bar (close > open) whose range
  is the widest of the last 4 bars and whose high is above the upper band. Short stop entry 1 cent under
  the setup low, valid for the next 2 bars, entry only 10:00-15:30. Stop: setup high + 1 cent. Target: VWAP
  at the setup bar if at least 1R below the entry, else 2R. Control: the mirror (down bar below the lower
  band, long).
S23-3 Low 2 at the 20 EMA (5-minute): EMA(20) of closes within the day (valid from the 21st bar); with the
  EMA below its value 3 bars earlier and the close below VWAP. A pullback starts at the day's lowest low so
  far; each bar whose high is above the previous bar's high is an up-leg bar; after an up-leg bar, the
  first bar whose low is below the previous bar's low is a sell signal bar (L1, then L2). L2 counts only if
  its high is within 0.05% of the EMA or above it. Short stop entry 1 cent under the L2 bar's low, valid
  the next bar, entry 10:00-15:30. Stop: the pullback high + 1 cent. Target 2R. Count resets at a new day
  low. Control: the mirror (High 2 at a rising EMA above VWAP, long).
S23-4 First red day: S23-1 only after 3 or more up daily closes in a row, or when yesterday's close is at
  least 2 x ATR(14) above its 10-day average close. Control: S23-1 on the other days.
S23-5 Overbought-day short: yesterday's RSI(2) (Wilder, daily closes) above 95 -> short at the 09:30 open
  (first bar open), out at the open of the 15:55 bar, no stop. Control: the same short on every other day.
  Info: mirror (RSI(2) below 5, long).
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats its control and positive at 2 cents;
  G4 SPY positive; G6 positive at 2x commission + 2 cents. D1 / D2 / D3 as in batch 63.
Judgment notes written now: the short side fights QQQ's day-session drift; S23-1 and S23-4 are close to the
  gap-failure short (batch 46, D2) and expect few trades; S23-3 overlaps S21-4 (failed).
"""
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
import run_batch63 as b63  # noqa: E402
import run_batch64 as b64  # noqa: E402


def manage(b, j, side, entry, stop, tgt, exit_k, fill_bar_stop=False):
    """Walk from bar j (the fill bar). Returns (exit price, bar index of the exit)."""
    for k in range(j, len(b)):
        if k >= exit_k:
            return b[k][1], k
        o, h, lo = b[k][1], b[k][2], b[k][3]
        if side < 0:
            if k > j and o >= stop:
                return o, k
            if h >= stop and (k > j or fill_bar_stop):
                return stop, k
            if lo <= tgt:
                return (min(o, tgt) if k > j else tgt), k
        else:
            if k > j and o <= stop:
                return o, k
            if lo <= stop and (k > j or fill_bar_stop):
                return stop, k
            if h >= tgt:
                return (max(o, tgt) if k > j else tgt), k
    return b[-1][4], len(b) - 1


def exit_index(b, d, step):
    t = cm.ts_at(d, "15:55")
    for k, x in enumerate(b):
        if x[0] >= t:
            return k
    return len(b)


# ------------------------------------------------------------------ S23-1 / S23-4 green-to-red (1-minute)
def g2r(d, bars, pc, ylow, yhigh, mirror=False):
    o = bars[0][1]
    if pc is None:
        return None
    if (not mirror and o < pc * 1.002) or (mirror and o > pc * 0.998):
        return None
    t0, t1 = cm.ts_at(d, "09:35"), cm.ts_at(d, "11:30")
    ek = exit_index(bars, d, 1)
    hi, lo = -1e9, 1e9
    for i, x in enumerate(bars[:-1]):
        hi, lo = max(hi, x[2]), min(lo, x[3])
        if x[0] < t0:
            continue
        if x[0] > t1:
            return None
        if (not mirror and x[4] < pc) or (mirror and x[4] > pc):
            e = i + 1
            px = bars[e][1]
            if not mirror:
                stop = hi + 0.01; r = stop - px
                if r <= 0:
                    return None
                tgt = ylow if ylow is not None and px - ylow >= 2 * r else px - 2 * r
                ex, _k = manage(bars, e, -1, px, stop, tgt, ek)
                return (px, ex, -1.0, stop, tgt)
            stop = lo - 0.01; r = px - stop
            if r <= 0:
                return None
            tgt = yhigh if yhigh is not None and yhigh - px >= 2 * r else px + 2 * r
            ex, _k = manage(bars, e, 1, px, stop, tgt, ek)
            return (px, ex, 1.0, stop, tgt)
    return None


# ------------------------------------------------------------------ 5-minute helpers
def ema(vals, n=20):
    out, e, a = [], None, 2.0 / (n + 1)
    for v in vals:
        e = v if e is None else e + a * (v - e)
        out.append(e)
    return out


def stop_entry_trades(d, b, signals, ek):
    """signals: {i: (side, level, stop, tgt_fn, valid)}; tgt_fn(entry) -> target. Sequential trades."""
    lo_t, hi_t = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    out, i, n = [], 0, len(b)
    while i < n - 1:
        s = signals.get(i)
        if not s:
            i += 1; continue
        side, level, stop, tgt_fn, valid = s
        filled = None
        for j in range(i + 1, min(i + 1 + valid, n)):
            if not (lo_t <= b[j][0] <= hi_t) or j >= ek:
                break
            o = b[j][1]
            if side < 0 and o <= level:
                filled = (j, o)
            elif side < 0 and b[j][3] <= level:
                filled = (j, level)
            elif side > 0 and o >= level:
                filled = (j, o)
            elif side > 0 and b[j][2] >= level:
                filled = (j, level)
            if filled:
                break
        if not filled:
            i += 1; continue
        j, px = filled
        if (side < 0 and px >= stop) or (side > 0 and px <= stop):
            i = j + 1; continue
        tgt = tgt_fn(px)
        ex, k = manage(b, j, side, px, stop, tgt, ek, fill_bar_stop=True)
        out.append((px, ex, float(side)))
        i = k + 1
    return out


def wrb(d, b, mirror=False):
    if len(b) < 30:
        return []
    cl = [x[4] for x in b]
    em = ema(cl)
    tr = [b[0][2] - b[0][3]] + [max(b[k][2], b[k - 1][4]) - min(b[k][3], b[k - 1][4]) for k in range(1, len(b))]
    vw = ie.vwap_line(b)
    sig = {}
    for i in range(20, len(b)):
        atr = sum(tr[i - 19:i + 1]) / 20.0
        x = b[i]
        rng = x[2] - x[3]
        if rng < max(y[2] - y[3] for y in b[i - 3:i + 1]):
            continue
        if not mirror and x[4] > x[1] and x[2] > em[i] + 1.5 * atr:
            lvl, stop, v = x[3] - 0.01, x[2] + 0.01, vw[i]
            sig[i] = (-1, lvl, stop, (lambda px, stop=stop, v=v: v if px - v >= (stop - px) else px - 2 * (stop - px)), 2)
        if mirror and x[4] < x[1] and x[3] < em[i] - 1.5 * atr:
            lvl, stop, v = x[2] + 0.01, x[3] - 0.01, vw[i]
            sig[i] = (1, lvl, stop, (lambda px, stop=stop, v=v: v if v - px >= (px - stop) else px + 2 * (px - stop)), 2)
    return stop_entry_trades(d, b, sig, exit_index(b, d, 5))


def low2(d, b, mirror=False):
    if len(b) < 30:
        return []
    if mirror:
        r = b[0][1]
        b = [[x[0], 2 * r - x[1], 2 * r - x[3], 2 * r - x[2], 2 * r - x[4], x[5]] for x in b]
    em = ema([x[4] for x in b])
    vw = ie.vwap_line(b)
    sig = {}
    daylo, count, upleg, pbhi = 1e18, 0, False, -1e18
    for i in range(len(b)):
        x = b[i]
        if x[3] < daylo:
            daylo, count, upleg, pbhi = x[3], 0, False, x[2]
            continue
        pbhi = max(pbhi, x[2])
        if i == 0:
            continue
        if x[2] > b[i - 1][2]:
            upleg = True
        if upleg and x[3] < b[i - 1][3]:
            count += 1
            upleg = False
            if count == 2 and i >= 23 and em[i] < em[i - 3] and x[4] < vw[i] and x[2] >= em[i] * (1 - 0.0005):
                stop = pbhi + 0.01
                sig[i] = (-1, x[3] - 0.01, stop, (lambda px, stop=stop: px - 2 * (stop - px)), 1)
    return stop_entry_trades(d, b, sig, exit_index(b, d, 5))


def low2_any(d, b, mirror=False):
    if not mirror:
        return low2(d, b)
    r = b[0][1]
    t = low2(d, b, mirror=True)
    return [(2 * r - e, 2 * r - x, 1.0) for e, x, _s in t]


# ------------------------------------------------------------------ daily helpers
def rsi2(closes):
    out, ag, al = [None] * len(closes), None, None
    for k in range(1, len(closes)):
        ch = closes[k] - closes[k - 1]
        g, lo = max(ch, 0.0), max(-ch, 0.0)
        if ag is None:
            if k >= 2:
                ag = (max(closes[1] - closes[0], 0) + g) / 2.0
                al = (max(closes[0] - closes[1], 0) + lo) / 2.0
        else:
            ag = (ag + g) / 2.0; al = (al + lo) / 2.0
        if ag is not None:
            out[k] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def first_red_ok(daily, i):
    if i < 20:
        return False
    ups = 0
    for k in range(i - 1, 0, -1):
        if daily[k][4] > daily[k - 1][4]:
            ups += 1
        else:
            break
    if ups >= 3:
        return True
    trs = [max(daily[k][2], daily[k - 1][4]) - min(daily[k][3], daily[k - 1][4]) for k in range(i - 14, i)]
    atr = sum(trs) / 14.0
    ma = sum(daily[k][4] for k in range(i - 10, i)) / 10.0
    return daily[i - 1][4] >= ma + 2 * atr


def build(sym):
    days, prev = ie.load(sym)
    daily = b47.daily_rows(sym)
    drow = {r[0]: i for i, r in enumerate(daily)}
    rs = rsi2([r[4] for r in daily])
    R = {k: {} for k in ("G", "Gm", "W", "Wm", "L", "Lm", "F", "Fc", "O", "Oc", "Om")}
    G_tr = {}
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        ds = d.isoformat()
        ir = drow.get(ds)
        pc = prev.get(ds)
        p = pc[0] - pc[1] if pc else None
        ylow = daily[ir - 1][3] if ir else None
        yhigh = daily[ir - 1][2] if ir else None
        t = g2r(d, bars, p, ylow, yhigh)
        if t:
            R["G"][d] = [t[:3]]; G_tr[d] = t
            if ir and first_red_ok(daily, ir):
                R["F"][d] = [t[:3]]
            else:
                R["Fc"][d] = [t[:3]]
        tm = g2r(d, bars, p, ylow, yhigh, mirror=True)
        if tm:
            R["Gm"][d] = [tm[:3]]
        b5 = [list(x) for x in b64.five_min(bars)]
        for key, f in (("W", lambda: wrb(d, b5)), ("Wm", lambda: wrb(d, b5, True)),
                       ("L", lambda: low2_any(d, b5)), ("Lm", lambda: low2_any(d, b5, True))):
            tt = f()
            if tt:
                R[key][d] = tt
        if ir and ir >= 3 and rs[ir - 1] is not None:
            ek = exit_index(bars, d, 1)
            if ek < len(bars):
                o, x = bars[0][1], bars[ek][1]
                if rs[ir - 1] > 95:
                    R["O"][d] = [(o, x, -1.0)]
                else:
                    R["Oc"][d] = [(o, x, -1.0)]
                if rs[ir - 1] < 5:
                    R["Om"][d] = [(o, x, 1.0)]
    return R, G_tr, days


def random_g2r(days, G_tr, alld, seeds=20):
    byd = dict(days)
    tots, ts = [], []
    for s in range(seeds):
        rng = random.Random("b65-%d" % s)
        res = {}
        for d, t in G_tr.items():
            bars = byd[d]
            t0, t1 = cm.ts_at(d, "09:36"), cm.ts_at(d, "11:31")
            ks = [k for k, x in enumerate(bars) if t0 <= x[0] <= t1]
            e = rng.choice(ks)
            px = bars[e][1]
            sd, td = t[3] / t[0] - 1, 1 - t[4] / t[0]
            ex, _k = manage(bars, e, -1, px, px * (1 + sd), px * (1 - td), exit_index(bars, d, 1))
            res[d] = [(px, ex, -1.0)]
        f = b64.qstats(res, alld)[0]
        tots.append(f["total_pct"]); ts.append(f["t"])
    mt, mtt = sum(tots) / seeds, sum(ts) / seeds
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control S23-1r: random shorts, same days", seeds, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


NAMES = {"G": "S23-1 green-to-red short", "Gm": "  info: mirror red-to-green long",
         "W": "S23-2 wide-range reversal climax short", "Wm": "  control: mirror long",
         "L": "S23-3 Low 2 at the 20 EMA short", "Lm": "  control: mirror High 2 long",
         "F": "S23-4 first red day (green-to-red, filtered)", "Fc": "  control: green-to-red on the other days",
         "O": "S23-5 overbought-day short (RSI2 > 95)", "Oc": "  control: same short on every other day",
         "Om": "  info: mirror (RSI2 < 5, long)"}


def main():
    L, RQ, ctl_g = {}, None, None
    for sym in ("QQQ", "SPY"):
        R, G_tr, days = build(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        for k in NAMES:
            if sym == "SPY" and k not in ("G", "W", "L", "F", "O"):
                continue
            L[k, sym] = b47.show_1x(NAMES[k], R[k], alld)
            if sym == "QQQ" and k == "G":
                ctl_g = random_g2r(days, G_tr, alld)
        if sym == "QQQ":
            RQ = R
    print("\n==== G6 cost stress (QQQ)")
    g6 = {k: cs.g6(k, RQ[k]) for k in ("G", "W", "L", "F", "O")}
    print("\n==== gates (G5 only for a D1 line)")
    for k, ctl in (("G", ctl_g), ("W", L["Wm", "QQQ"]), ("L", L["Lm", "QQQ"]), ("F", L["Fc", "QQQ"]), ("O", L["Oc", "QQQ"])):
        b48.verdict(NAMES[k], L[k, "QQQ"], ctl, L[k, "SPY"][0.01][0]["total_pct"] > 0, g6[k])


if __name__ == "__main__":
    main()
