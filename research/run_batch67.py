"""Strategy batch 67: five new strategies from the library Jose relayed on 8 Dec 2026 (S24-1 to S24-5). Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close at Jose's request ("run
batch 67 now as well"); G5 (shuffle) only for a line that reaches D1.

Source: a 17-strategy library Jose relayed (condensed rules, Reported; original sources not read). Only the
ones new to our ledger are tested here: #7 oversold bounce, #1 bull flag, #5 Bollinger squeeze, #9 gap-fill
fade, #2 red-to-green on stocks. Every number below is Judgment, set now. The "no news" part of #9 cannot be
tested here (no news history in the research files; QQQ has no single-company news) and is dropped.
Data: 1-minute SIP bars 2016-2026 for QQQ, SPY (travel) and 13 big Nasdaq stocks (AAPL MSFT NVDA AMZN GOOGL
META TSLA AMD INTC CSCO CMCSA AMGN GILD). The stock list was picked with hindsight (they are big today), which
flatters long results: a first look, not proof. Early-close days skipped. Costs $0.0035 a share + 1 cent each
side (also 2 cents). QQQ lines: 1x the account per trade. Stock lines: 1/13 of the account per trade (all 13
at once is at most 1x). Stocks long only; shorts only on QQQ. Out at the open of the 15:55 bar at the latest.
Engine: signals at a bar's close; market entries at the next bar's open; stop entries fill when a later bar
trades through the level (at the open if it opens beyond); stop first if stop and target are in one bar.

S24-1a Oversold bounce, 13 stocks (5-minute bars). Yesterday (daily): RSI(14) below 30, close at or below the
  lower Bollinger band (20, 2), close above the 200-day average. Today: the first 5-minute bar from 09:45 that
  makes a new day low, closes above its open and in the upper half of its range, with volume at least 1.5x the
  mean of today's earlier bars -> long next open (entry bar 09:50-14:00). Stop: that bar's low - 1 cent.
  Target: VWAP at the signal (skip if less than 1R above the entry). Time stop: 2 hours after the entry.
  Control: random longs on the same day at or after the signal (same distances, 20 seeds, mean).
S24-1b Oversold day, QQQ (Connors-style, the long mirror seen as information in batch 65, now with the
  200-day filter): yesterday's RSI(2) below 5 and close above the 200-day average -> long at the first bar's
  open, out at the 15:55 bar's open. Control: the same long on every other day above the 200-day average.
  Note: close to a result already seen (batch 65 information line), so it carries less weight.
S24-2 Intraday bull flag (5-minute), QQQ (S24-2a) and 13 stocks (S24-2b), long. Pole: bar p is the highest
  high of its last 6 bars; the pole low is the lowest low of those 6 bars, before p; pole height at least 3x
  the mean bar range of the (up to) 20 bars before the pole low (at least 5 of them); the pole bars' mean
  volume at least 1.5x the mean of those earlier bars. Flag: the 2 to 4 bars after p, all lows above the pole
  midpoint and all highs at or below the pole high. Entry: buy stop 1 cent above the flag high, valid for the
  next 2 bars, entry 10:00-15:30. Stop: flag low - 1 cent. Target: 2R. Each pole used once. Control: random
  longs at or after the signal.
S24-3 Bollinger squeeze (5-minute, bands 20, 2 on closes carried over across days), QQQ long and short
  (S24-3a) and 13 stocks long (S24-3b). Squeeze bar: BandWidth ((upper - lower) / middle) is the lowest of the
  last 390 bars (5 sessions). Signal: within 6 bars after a squeeze bar, the first close outside the bands
  (Bollinger: a close outside is a continuation) -> enter that way at the next open (10:00-15:30). Stop: the
  opposite band at the signal. Target: 2R. Control: the same band-close rule with no squeeze required.
S24-4 Small gap-fill fade, QQQ. Gap = open / previous close - 1, between 0.15% and 0.60% either way. Stall:
  for a gap up, the 09:30-09:44 high is no more than open + half the gap, and the 09:44 close is below the
  open -> short at the 09:45 open; stop 0.10% above the 09:30-09:44 high; target the previous close + 1 cent.
  Mirror for a gap down (long). Control: the same fade at 09:45 with no stall condition.
S24-5 Red-to-green, 13 stocks (1-minute), long. Open at least 0.20% below the previous close. From 09:35 to
  11:30, the first 1-minute close above the previous close with volume at least 1.5x the mean of the
  session's earlier minutes -> long next open. Stop: that bar's low - 1 cent. Target: yesterday's high if at
  least 1R above the entry, else 2R. Control: random longs at or after the signal.
Gates: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats its control and positive at 2 cents; G4
  QQQ lines: same rule positive on SPY; stock lines: positive (sum of net trade returns) in at least 9 of the
  13 stocks; G6 positive at 2x commission + 2 cents. D1 / D2 / D3 as in batch 63.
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
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402
import run_batch66 as b66  # noqa: E402

STOCKS = ("AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AMD", "INTC", "CSCO", "CMCSA", "AMGN", "GILD")
SEEDS = 20


def sma(v, n, i):
    return sum(v[i - n + 1:i + 1]) / n if i >= n - 1 else None


def bands(v, n, i, k=2.0):
    if i < n - 1:
        return None
    w = v[i - n + 1:i + 1]
    m = sum(w) / n
    sd = (sum((x - m) ** 2 for x in w) / n) ** 0.5
    return m - k * sd, m, m + k * sd


def net_ret(e, x, side):
    return side * (x - e) / e - 2 * (b47.COMM + 0.01) / e


class Line(object):
    def __init__(self, size):
        self.size, self.res, self.ctl, self.by_sym = size, {}, [dict() for _ in range(SEEDS)], {}

    def add(self, sym, d, e, x, side):
        self.res.setdefault(d, []).append((e, x, side * self.size))
        self.by_sym[sym] = self.by_sym.get(sym, 0.0) + net_ret(e, x, side)

    def add_ctl(self, s, d, e, x, side):
        self.ctl[s].setdefault(d, []).append((e, x, side * self.size))


def rand_ctl(line, s_idx_rng, b, d, k_sig, side, e, stop, tgt, ek, time_bars=None):
    """Random entries at or after bar k_sig (to 15:00), same % distances; adds to line.ctl for each seed."""
    t15 = cm.ts_at(d, "15:00")
    ks = [k for k in range(k_sig, len(b)) if b[k][0] <= t15 and k < ek]
    if not ks:
        return
    sd, td = abs(stop / e - 1), abs(tgt / e - 1)
    for s in range(SEEDS):
        k = s_idx_rng[s].choice(ks)
        px = b[k][1]
        st = px * (1 - sd) if side > 0 else px * (1 + sd)
        tg = px * (1 + td) if side > 0 else px * (1 - td)
        x, _j = b65.manage(b, k, side, px, st, tg, min(ek, k + time_bars) if time_bars else ek)
        line.add_ctl(s, d, px, x, side)


def first_k(b, d, hhmm):
    t = cm.ts_at(d, hhmm)
    return next((k for k, x in enumerate(b) if x[0] >= t), len(b))


# ------------------------------------------------------------------ S24-1a
def oversold_day(daily, ir):
    if ir is None or ir < 201:
        return False
    cl = [r[4] for r in daily[:ir]]
    rs = b66.rsi_series(cl[-60:], 14)[-1]
    bb = bands(cl, 20, len(cl) - 1)
    s200 = sma(cl, 200, len(cl) - 1)
    return rs is not None and rs < 30 and bb is not None and cl[-1] <= bb[0] and cl[-1] > s200


def s24_1a(d, b5):
    vw = ie.vwap_line(b5)
    ek = b65.exit_index(b5, d, 5)
    lo = b5[0][3]
    for i in range(1, len(b5) - 1):
        x = b5[i]
        newlow = x[3] < lo
        lo = min(lo, x[3])
        if i < 3 or not newlow:
            continue
        rng = x[2] - x[3]
        mv = sum(y[5] for y in b5[:i]) / i
        if not (x[4] > x[1] and rng > 0 and x[4] >= x[3] + rng / 2 and x[5] >= 1.5 * mv):
            continue
        e = i + 1
        if not (cm.ts_at(d, "09:50") <= b5[e][0] <= cm.ts_at(d, "14:00")):
            return None
        px = b5[e][1]
        stop, tgt = x[3] - 0.01, vw[i]
        if px <= stop or tgt - px < px - stop:
            return None
        xx, _j = b65.manage(b5, e, 1, px, stop, tgt, min(ek, e + 24))
        return (e, px, xx, stop, tgt, ek)
    return None


# ------------------------------------------------------------------ S24-2 bull flag
def bull_flag_signals(b):
    rng = [x[2] - x[3] for x in b]
    sig, used = {}, set()
    for i in range(8, len(b)):
        for p in range(i - 2, i - 5, -1):
            if p < 6 or p in used:
                continue
            w = range(p - 5, p + 1)
            if b[p][2] < max(b[k][2] for k in w):
                continue
            lk = min(w, key=lambda k: b[k][3])
            if lk >= p:
                continue
            ref = list(range(max(0, lk - 20), lk))
            if len(ref) < 5:
                continue
            mr = sum(rng[k] for k in ref) / len(ref)
            mvol = sum(b[k][5] for k in ref) / len(ref)
            plo, phi = b[lk][3], b[p][2]
            if mr <= 0 or phi - plo < 3 * mr:
                continue
            if sum(b[k][5] for k in range(lk, p + 1)) / (p - lk + 1) < 1.5 * mvol:
                continue
            flag = b[p + 1:i + 1]
            mid = (plo + phi) / 2
            if all(x[3] > mid for x in flag) and all(x[2] <= phi for x in flag):
                fh, fl = max(x[2] for x in flag), min(x[3] for x in flag)
                stop = fl - 0.01
                sig[i] = (1, fh + 0.01, stop, (lambda px, stop=stop: px + 2 * (px - stop)), 2)
                used.add(p)
                break
    return sig


def flag_trades(d, b):
    """Like run_batch65.stop_entry_trades but also returns the signal bar for the control."""
    sig = bull_flag_signals(b)
    ek = b65.exit_index(b, d, 5)
    lo_t, hi_t = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    out, i, n = [], 0, len(b)
    while i < n - 1:
        s = sig.get(i)
        if not s:
            i += 1; continue
        side, level, stop, tf_, valid = s
        filled = None
        for j in range(i + 1, min(i + 1 + valid, n)):
            if not (lo_t <= b[j][0] <= hi_t) or j >= ek:
                break
            if b[j][1] >= level:
                filled = (j, b[j][1])
            elif b[j][2] >= level:
                filled = (j, level)
            if filled:
                break
        if not filled:
            i += 1; continue
        j, px = filled
        if px <= stop:
            i = j + 1; continue
        tgt = tf_(px)
        x, k = b65.manage(b, j, 1, px, stop, tgt, ek, fill_bar_stop=True)
        out.append((j, px, x, stop, tgt, ek))
        i = k + 1
    return out


# ------------------------------------------------------------------ S24-3 squeeze
def squeeze_trades(d, b, hist_closes, allow_short, need_squeeze=True):
    closes = hist_closes + [x[4] for x in b]
    off = len(hist_closes)
    bb, bw = {}, {}
    for i in range(len(b)):
        g = off + i
        v = bands(closes, 20, g)
        if v:
            bb[i] = v
            bw[g] = (v[2] - v[0]) / v[1]
    # bandwidth history needs the previous days' widths too
    for g in range(max(19, off - 400), off):
        v = bands(closes, 20, g)
        if v:
            bw[g] = (v[2] - v[0]) / v[1]
    ek = b65.exit_index(b, d, 5)
    lo_t, hi_t = cm.ts_at(d, "10:00"), cm.ts_at(d, "15:30")
    out, i, n = [], 1, len(b)
    while i < n - 1:
        if i not in bb or (i - 1) not in bb:
            i += 1; continue
        lo_b, _m, up_b = bb[i]
        side = 1 if b[i][4] > up_b else (-1 if b[i][4] < lo_b else 0)
        if side < 0 and not allow_short:
            side = 0
        prev_in = bb[i - 1][0] <= b[i - 1][4] <= bb[i - 1][2]
        ok = side != 0 and prev_in
        if ok and need_squeeze:
            ok = False
            for k in range(max(0, i - 6), i):
                g = off + k
                win = [bw[h] for h in range(g - 389, g + 1) if h in bw]
                if len(win) >= 300 and bw.get(g) is not None and bw[g] <= min(win):
                    ok = True
                    break
        e = i + 1
        if not ok or not (lo_t <= b[e][0] <= hi_t) or e >= ek:
            i += 1; continue
        px = b[e][1]
        stop = lo_b if side > 0 else up_b
        r = (px - stop) if side > 0 else (stop - px)
        if r <= 0:
            i += 1; continue
        tgt = px + 2 * r if side > 0 else px - 2 * r
        x, k = b65.manage(b, e, side, px, stop, tgt, ek)
        out.append((e, px, x, side))
        i = k + 1
    return out


# ------------------------------------------------------------------ S24-4 gap fill (QQQ)
def gap_fill(d, bars, pc, stall=True):
    o = bars[0][1]
    g = o / pc - 1
    if not (0.0015 <= abs(g) <= 0.006):
        return None
    k45 = first_k(bars, d, "09:45")
    if k45 >= len(bars) - 1:
        return None
    w = bars[:k45]
    h15, l15, c15 = max(x[2] for x in w), min(x[3] for x in w), w[-1][4]
    ek = b65.exit_index(bars, d, 1)
    px = bars[k45][1]
    if g > 0:
        if stall and not (h15 <= o + 0.5 * (o - pc) and c15 < o):
            return None
        stop, tgt, side = h15 * 1.001, pc + 0.01, -1
        if tgt >= px or px >= stop:
            return None
    else:
        if stall and not (l15 >= o - 0.5 * (pc - o) and c15 > o):
            return None
        stop, tgt, side = l15 * 0.999, pc - 0.01, 1
        if tgt <= px or px <= stop:
            return None
    x, _k = b65.manage(bars, k45, side, px, stop, tgt, ek)
    return (px, x, side)


# ------------------------------------------------------------------ S24-5 red-to-green (stocks)
def r2g(d, bars, pc, yhigh):
    o = bars[0][1]
    if o > pc * 0.998:
        return None
    t0, t1 = cm.ts_at(d, "09:35"), cm.ts_at(d, "11:30")
    ek = b65.exit_index(bars, d, 1)
    vsum = 0.0
    for i, x in enumerate(bars[:-1]):
        if i > 0 and x[0] >= t0:
            if x[0] > t1:
                return None
            if x[4] > pc and x[5] >= 1.5 * vsum / i:
                e = i + 1
                px = bars[e][1]
                stop = x[3] - 0.01
                r = px - stop
                if r <= 0:
                    return None
                tgt = yhigh if yhigh is not None and yhigh - px >= r else px + 2 * r
                xx, _k = b65.manage(bars, e, 1, px, stop, tgt, ek)
                return (e, px, xx, stop, tgt, ek)
        vsum += x[5]
    return None


# ------------------------------------------------------------------ driver
def run_symbol(sym, L, is_index):
    days, prev = ie.load(sym)
    daily = b47.daily_rows(sym)
    drow = {r[0]: i for i, r in enumerate(daily)}
    cl_all = [r[4] for r in daily]
    rs2 = b65.rsi2(cl_all)
    rngs = [random.Random("b67-%s-%d" % (sym, s)) for s in range(SEEDS)]
    hist = []
    for d, bars in days:
        b5 = [list(x) for x in b64.five_min(bars)]
        if d in cm.EARLY or len(bars) < 300:
            hist = (hist + [x[4] for x in b5])[-420:]
            continue
        ds = d.isoformat()
        ir = drow.get(ds)
        pcx = prev.get(ds)
        pc = pcx[0] - pcx[1] if pcx else None
        if is_index:
            if ir is not None and ir >= 201 and rs2[ir - 1] is not None:
                above = cl_all[ir - 1] > sma(cl_all, 200, ir - 1)
                ek = b65.exit_index(bars, d, 1)
                if above and ek < len(bars):
                    key = "1b" if rs2[ir - 1] < 5 else "1bc"
                    L[key, sym].add(sym, d, bars[0][1], bars[ek][1], 1)
            if pc:
                t = gap_fill(d, bars, pc)
                if t:
                    L["4", sym].add(sym, d, t[0], t[1], t[2])
                t = gap_fill(d, bars, pc, stall=False)
                if t:
                    L["4c", sym].add(sym, d, t[0], t[1], t[2])
        else:
            if oversold_day(daily, ir):
                t = s24_1a(d, b5)
                if t:
                    e, px, xx, stop, tgt, ek = t
                    L["1a", "STK"].add(sym, d, px, xx, 1)
                    rand_ctl(L["1a", "STK"], rngs, b5, d, e, 1, px, stop, tgt, ek, time_bars=24)
            if pc and ir:
                t = r2g(d, bars, pc, daily[ir - 1][2])
                if t:
                    e, px, xx, stop, tgt, ek = t
                    L["5", "STK"].add(sym, d, px, xx, 1)
                    rand_ctl(L["5", "STK"], rngs, bars, d, e, 1, px, stop, tgt, ek)
        tag = sym if is_index else "STK"
        for j, px, xx, stop, tgt, ek in flag_trades(d, b5):
            L["2", tag].add(sym, d, px, xx, 1)
            rand_ctl(L["2", tag], rngs, b5, d, j, 1, px, stop, tgt, ek)
        for _e, px, xx, side in squeeze_trades(d, b5, hist, is_index):
            L["3", tag].add(sym, d, px, xx, side)
        for _e, px, xx, side in squeeze_trades(d, b5, hist, is_index, need_squeeze=False):
            L["3c", tag].add(sym, d, px, xx, side)
        hist = (hist + [x[4] for x in b5])[-420:]
    return [d for d, _ in days]


def ctl_line(line, alld, label):
    tots, ts = [], []
    for s in range(SEEDS):
        f = b64.qstats(line.ctl[s], alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % (label, SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def main():
    L = {}
    for key in ("1b", "1bc", "4", "4c", "2", "3", "3c"):
        for sym in ("QQQ", "SPY"):
            L[key, sym] = Line(1.0)
    for key in ("1a", "2", "3", "3c", "5"):
        L[key, "STK"] = Line(1.0 / len(STOCKS))
    alld = run_symbol("QQQ", L, True)
    spy_days = run_symbol("SPY", L, True)
    for sym in STOCKS:
        run_symbol(sym, L, False)
        print("  loaded %s" % sym, flush=True)
    print("\n==== QQQ lines, %s to %s" % (alld[0], alld[-1]))
    out = []
    for key, name, ckey in (("1b", "S24-1b QQQ oversold day (RSI2<5, above 200d), long", "1bc"),
                            ("2", "S24-2a bull flag, QQQ long", None),
                            ("3", "S24-3a Bollinger squeeze, QQQ long/short", "3c"),
                            ("4", "S24-4 small gap-fill fade with stall, QQQ", "4c")):
        line = b47.show_1x(name, L[key, "QQQ"].res, alld)
        if ckey:
            ctl = b47.show_1x("  control", L[ckey, "QQQ"].res, alld)
        else:
            ctl = ctl_line(L[key, "QQQ"], alld, "  control: random longs at/after the signal")
        sp = b47.show_1x("  SPY travel: same rule", L[key, "SPY"].res, spy_days)
        out.append((name, line, ctl, sp[0.01][0]["total_pct"] > 0, cs.g6(name, L[key, "QQQ"].res)))
    print("\n==== 13-stock lines (1/13 of the account per trade; hindsight list)")
    for key, name, ckey in (("1a", "S24-1a oversold bounce, 13 stocks long", None),
                            ("2", "S24-2b bull flag, 13 stocks long", None),
                            ("3", "S24-3b Bollinger squeeze, 13 stocks long", "3c"),
                            ("5", "S24-5 red-to-green, 13 stocks long", None)):
        ln = L[key, "STK"]
        line = b47.show_1x(name, ln.res, alld)
        if ckey:
            ctl = b47.show_1x("  control", L[ckey, "STK"].res, alld)
        else:
            ctl = ctl_line(ln, alld, "  control: random longs at/after the signal")
        pos = sum(1 for v in ln.by_sym.values() if v > 0)
        print("  positive in %d of %d stocks: %s" % (pos, len(ln.by_sym), ", ".join(
            "%s %+.1f%%" % (s, v * 100) for s, v in sorted(ln.by_sym.items()))))
        out.append((name, line, ctl, pos >= 9, cs.g6(name, ln.res)))
    print("\n==== gates (G5 only for a D1 line)")
    for name, line, ctl, travel, g6 in out:
        b48.verdict(name, line, ctl, travel, g6)


if __name__ == "__main__":
    main()
