"""Strategy batch 34: J. Welles Wilder's own systems on QQQ intraday (Jose, 5 Dec 2026: "ok test 4 and 5
next"; test 5 of the report "Classic traders and their indicators", its rules #16 and #17).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: Wilder, "New Concepts in Technical Trading Systems" (1978), read in a scanned text (Verified,
per the research notes): the Volatility System uses a 7-period average true range times a constant of
about 3.0 (2.8 to 3.1), enters and reverses on the close and is always in the market; the Parabolic
SAR's acceleration factor starts at .02, rises .02 with each new extreme and never exceeds .20; DMI uses
14 periods and Wilder advised trading only in the direction of DMI; trend systems only when ADXR is
high (below 20, don't use them). Wilder wrote all of this for DAILY bars. Putting it on 5- and 30-minute
bars is our port (Judgment). Schulmeister (Reported) found gross profits for such rules on 30-minute
bars up to 2007; the data-snooping studies found none after costs on 5-minute SPY bars (Reported).

Bars: QQQ 1-minute SIP bars 2016-2026 grouped into 5-minute and 30-minute bars from 09:30. The
indicators run continuously across days on regular-session bars; the first bar of each day uses its own
high - low as its true range and has no directional movement (the overnight gap is left out:
Judgment). Wilder smoothing: S = S + (x - S) / n. The first 20 sessions only warm up.

V   Volatility System + Wilder's filters (the report's rule #16). ATR(7); ARC = 3.0 x ATR; SIC = the
    highest close since the system went long (lowest since it went short). At each bar's close: long
    and close < SIC - ARC (both as of the previous bar) -> the system reverses to short; short and
    close > SIC + ARC -> reverses to long. Real trades: at a reversal whose bar closes by 15:30, any open
    real position closes and a new one opens on the system's new side IF DMI agrees (+DI(14) > -DI(14) for
    a long, the opposite for a short, as of that bar's close), both at the next 1-minute bar's open. A
    reversal after 15:30 only closes. Days on which QQQ's daily ADXR(14) at yesterday's close is below 20
    are skipped. Flat at the last bar's close. V5 = 5-minute bars, V30 = 30-minute bars.
P   Parabolic SAR + DMI (the report's rule #17). Standard Wilder SAR on the bars (AF .02, step .02, cap
    .20; the SAR may not enter the last two bars' range; at a reversal the new SAR = the old extreme
    point). A bar trading through the SAR reverses the system AT the SAR (at the bar's open if it opens
    beyond). Real trades: a reversal inside a bar that starts between 10:00 and 14:30 opens a real
    position on the new side if DMI(14) agreed as of the previous bar's close; the next reversal closes
    it (at the SAR, and may open the other side under the same conditions); else flat at the last bar's
    close. P5 = 5-minute bars, P30 = 30-minute bars.
Size 1x of $100,000, long and short (QQQ). Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each
side (also 2 cents).
Control for each line: C-coin, the same entry and exit times and prices with a random side (seed 34).
Information: the pure systems without DMI and ADXR filters; P with the ADXR filter; long and short legs.
Travel: each line on SPY.

Gates for V5, V30, P5, P30, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its coin control on total return and t (1 cent); positive at 2 cents.
 G4  positive on SPY (1 cent).
Decision rules:
 D1  A line passing G1-G4 is proposed to Jose as a new QQQ shadow card.
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above its coin control: failed, kept with its cause.
 The four lines count as four ideas in the tally; information lines do not.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
WARM = 20


def group(d, b1, minutes):
    """1-minute bars -> [o, h, l, c, first 1-min index, last 1-min index, start offset, end offset]."""
    t0 = cm.ts_at(d, "09:30")
    out, key = [], None
    for i, b in enumerate(b1):
        k = (b[0] - t0) // (60 * minutes)
        if k != key:
            out.append([b[1], b[2], b[3], b[4], i, i, (b[0] - t0) // 60, 0])
            key = k
        else:
            x = out[-1]
            x[1], x[2], x[3], x[5] = max(x[1], b[2]), min(x[2], b[3]), b[4], i
    for x in out:
        x[7] = (b1[x[5]][0] - t0) // 60 + 1
    return out


class DMI:
    """Wilder's +DI / -DI (14) and ATR(n_atr) on a stream of bars."""

    def __init__(self, n=14, n_atr=7):
        self.n, self.na = n, n_atr
        self.tr = self.atr = self.p = self.m = None
        self.prev = None
        self.count = 0

    def update(self, h, lo, c, first):
        if self.prev is None or first:
            tr, pdm, mdm = h - lo, 0.0, 0.0
        else:
            ph, pl, pc = self.prev
            tr = max(h - lo, abs(h - pc), abs(lo - pc))
            up, dn = h - ph, pl - lo
            pdm = up if up > dn and up > 0 else 0.0
            mdm = dn if dn > up and dn > 0 else 0.0
        if self.tr is None:
            self.tr, self.atr, self.p, self.m = tr, tr, pdm, mdm
        else:
            self.tr += (tr - self.tr) / self.n
            self.atr += (tr - self.atr) / self.na
            self.p += (pdm - self.p) / self.n
            self.m += (mdm - self.m) / self.n
        self.prev = (h, lo, c)
        self.count += 1

    def di(self):
        if not self.tr:
            return 0.0, 0.0
        return 100 * self.p / self.tr, 100 * self.m / self.tr


def daily_adxr(rows, n=14):
    """{date: ADXR(14) at that day's close} from daily [date, o, h, l, c, ...] rows (Wilder)."""
    out, adx_hist = {}, []
    tr_s = p_s = m_s = adx = None
    for i in range(1, len(rows)):
        h, lo, pc = rows[i][2], rows[i][3], rows[i - 1][4]
        ph, pl = rows[i - 1][2], rows[i - 1][3]
        tr = max(h - lo, abs(h - pc), abs(lo - pc))
        up, dn = h - ph, pl - lo
        pdm = up if up > dn and up > 0 else 0.0
        mdm = dn if dn > up and dn > 0 else 0.0
        if tr_s is None:
            tr_s, p_s, m_s = tr, pdm, mdm
        else:
            tr_s += (tr - tr_s) / n
            p_s += (pdm - p_s) / n
            m_s += (mdm - m_s) / n
        pdi, mdi = 100 * p_s / tr_s, 100 * m_s / tr_s
        dx = 100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi else 0.0
        adx = dx if adx is None else adx + (dx - adx) / n
        adx_hist.append(adx)
        if len(adx_hist) > 2 * n:
            out[rows[i][0]] = (adx + adx_hist[-1 - n]) / 2
    return out


def ok_days(days, rows, floor):
    """{date: True if yesterday's ADXR >= floor} (no filter -> None)."""
    if floor is None:
        return None
    adxr = daily_adxr(rows)
    order = [r[0] for r in rows]
    prev = {order[i]: order[i - 1] for i in range(1, len(order))}
    return {d: adxr.get(prev.get(d.isoformat()), 0.0) >= floor for d, _ in days}


def run_v(days, minutes, use_dmi=True, okd=None, C=3.0):
    """Volatility System. Returns {date: [(entry, exit, side)]}."""
    res = {}
    ind = DMI(14, 7)
    side, sic = 0, None
    for di_, (d, b1) in enumerate(days):
        bb = group(d, b1, minutes)
        day_ok = di_ >= WARM and (okd is None or okd.get(d, False))
        real, real_e, trades = 0, None, []
        for q, x in enumerate(bb):
            h, lo, c = x[1], x[2], x[3]
            rev = 0
            if side > 0 and c < sic - C * ind.atr:
                rev = -1
            elif side < 0 and c > sic + C * ind.atr:
                rev = 1
            ind.update(h, lo, c, q == 0)
            if side == 0:
                if ind.count >= 7:
                    side, sic = 1, c
                continue
            if rev:
                side, sic = rev, c
            else:
                sic = max(sic, c) if side > 0 else min(sic, c)
            nxt = x[5] + 1
            if rev and day_ok and nxt < len(b1):
                px = b1[nxt][1]
                if real:
                    trades.append((real_e, px, real))
                    real = 0
                pdi, mdi = ind.di()
                if x[7] <= 360 and (not use_dmi or (rev > 0 and pdi > mdi) or (rev < 0 and mdi > pdi)):
                    real, real_e = rev, px
        if real:
            trades.append((real_e, b1[-1][4], real))
        if trades:
            res[d] = trades
    return res


def run_p(days, minutes, use_dmi=True, okd=None):
    """Parabolic SAR system. Returns {date: [(entry, exit, side)]}."""
    res = {}
    ind = DMI(14, 7)
    side = 0
    sar = ep = af = None
    ph = pl = None
    for di_, (d, b1) in enumerate(days):
        bb = group(d, b1, minutes)
        day_ok = di_ >= WARM and (okd is None or okd.get(d, False))
        real, real_e, trades = 0, None, []
        for q, x in enumerate(bb):
            o, h, lo = x[0], x[1], x[2]
            if side == 0:
                side, sar, ep, af = 1, lo, h, 0.02
                ind.update(h, lo, x[3], q == 0)
                ph, pl = h, lo
                continue
            pdi, mdi = ind.di()
            rev_px, new = None, 0
            if side > 0 and lo <= sar:
                rev_px, new = (o if o <= sar else sar), -1
            elif side < 0 and h >= sar:
                rev_px, new = (o if o >= sar else sar), 1
            if rev_px is not None:
                if day_ok:
                    if real:
                        trades.append((real_e, rev_px, real))
                        real = 0
                    if 30 <= x[6] <= 300 and (not use_dmi or (new > 0 and pdi > mdi) or (new < 0 and mdi > pdi)):
                        real, real_e = new, rev_px
                if new < 0:
                    sar, ep = max(ep, h, ph), lo
                else:
                    sar, ep = min(ep, lo, pl), h
                side, af = new, 0.02
            else:
                if side > 0:
                    if h > ep:
                        ep, af = h, min(0.20, af + 0.02)
                    sar = min(sar + af * (ep - sar), lo, pl)
                else:
                    if lo < ep:
                        ep, af = lo, min(0.20, af + 0.02)
                    sar = max(sar + af * (ep - sar), h, ph)
            ind.update(h, lo, x[3], q == 0)
            ph, pl = h, lo
        if real:
            trades.append((real_e, b1[-1][4], real))
        if trades:
            res[d] = trades
    return res


def coin(res, seed=34):
    rng = random.Random(seed)
    return {d: [(e, x, rng.choice((-1, 1))) for e, x, _s in v] for d, v in sorted(res.items())}


def legs(res, want):
    out = {d: [t for t in v if t[2] == want] for d, v in res.items()}
    return {d: v for d, v in out.items() if v}


def show(name, res, alld):
    out = {}
    ntr = sum(len(v) for v in res.values())
    for slip in SLIPS:
        per = {d: ie.day_return([(e, x, float(s)) for e, x, s in v], COMM, slip) for d, v in res.items()}
        daily = [per.get(d, 0.0) for d in alld]
        f = ie.stats(daily, alld)
        b = [d for d in alld if d.year >= 2023]
        a = [d for d in alld if d.year <= 2022]
        sb = ie.stats([per.get(d, 0.0) for d in b], b)
        sa = ie.stats([per.get(d, 0.0) for d in a], a)
        out[slip] = (f, sa, sb)
        print("  %-44s %d c | trades %5d | total %+8.1f%% t %5.2f maxDD %5.1f%% | 2016-22 %+8.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), ntr, f["total_pct"], f["t"], f["max_dd_pct"], sa["total_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def verdict(name, ov, ctl, spy):
    f, _, b = ov[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and ov[0.02][0]["total_pct"] > 0
    g4 = spy[0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose a new QQQ shadow card"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  %s: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % (name, "pass" if g1 else "FAIL", "pass" if g2 else "FAIL", "pass" if g3 else "FAIL",
             "pass" if g4 else "FAIL", v))


def main():
    out = {}
    for sym in ("QQQ", "SPY"):
        days, _ = ie.load(sym)
        alld = [d for d, _ in days]
        rows = json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))
        okd = ok_days(days, rows, 20)
        print("\n==== %s 1-minute, %s to %s, %d days; days with yesterday's ADXR >= 20: %d"
              % (sym, alld[0], alld[-1], len(alld), sum(1 for v in okd.values() if v)))
        lines = {}
        for key, fn, mins in (("V5", run_v, 5), ("V30", run_v, 30), ("P5", run_p, 5), ("P30", run_p, 30)):
            filt = okd if key.startswith("V") else None
            res = fn(days, mins, True, filt)
            print("\n== %s" % key)
            lines[key] = show("%s %s-minute, Wilder's filters" % ("Volatility System" if key[0] == "V" else "Parabolic + DMI", mins), res, alld)
            if sym == "QQQ":
                lines[key + "-coin"] = show("  control: same trades, random side", coin(res), alld)
                show("  info: long trades only", legs(res, 1), alld)
                show("  info: short trades only", legs(res, -1), alld)
                show("  info: pure system, no DMI/ADXR filter", fn(days, mins, False, None), alld)
                if key[0] == "P":
                    show("  info: with the ADXR >= 20 day filter", fn(days, mins, True, okd), alld)
        out[sym] = lines
    print("\n==== gates (G1 t>=3; G2 2023+ positive, t>=2; G3 beats coin on total and t, positive at 2 cents; G4 SPY positive)")
    for key in ("V5", "V30", "P5", "P30"):
        verdict(key, out["QQQ"][key], out["QQQ"][key + "-coin"], out["SPY"][key])


if __name__ == "__main__":
    main()
