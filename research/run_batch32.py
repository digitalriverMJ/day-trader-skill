"""Strategy batch 32: the classic traders' trade management on Card 2 and Card 46 (Jose, 5 Dec 2026:
"Ok start 1-3", the top three tests of the report "Classic traders and their indicators").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.
Card 2 and Card 46 in the running 8-week test are NOT changed. Anything that passes becomes a separate
shadow variant, and only with Jose's yes.

Sources (labels as in the report): Livermore, Reminiscences ch. X, start with part of the line and add
only on a profit (Verified, Gutenberg 60979); Wyckoff 1922 pp.43-45 (Verified, Internet Archive); the
Turtles' extra unit every 1/2 N (Reported). Wyckoff 1910 pp.58, 63-64: the stop sits just beyond the
last "point of resistance" and is raised, never widened (Verified, Internet Archive). Wilder 1978,
Parabolic SAR: AF starts at .02, rises .02 with each new extreme, never above .20 (Verified, scanned
text); Bollinger and Lane used it as their exit (Reported). Time limit: Wyckoff's 1932 course, "Put a
time limit on your trades"; Gann's rule 6; Livermore (Verified / Reported as in the report). Every
translation to 1- and 5-minute QQQ bars below is Judgment.

Base: Card 2 exactly as tested (index_engine.card2_all; batch 29 X0: +191.4%, t 3.90, 2,338 trades).
Checks at 10:00, 10:30, ... 15:30 (the 1-minute bar whose close ends that half hour): long above the
upper band and VWAP, short below the lower band and VWAP, otherwise flat; every change at the next
minute's open; flat at the last bar's close; 1x of $100,000. Card 46 exactly as in run_card36_46
(card46_days and account: risk 1% at the stop, at most 4x).

P1  Add only to winners (Card 2). A new Card 2 position opens with ONE THIRD of the size (1/3x). At each
    later check where Card 2 still wants the same side AND the check bar's close is at least +0.30% from
    the first third's fill (in the trade's direction), one more third is bought (or sold short) at the
    next minute's open. At most two adds (1x in all). All thirds leave together on Card 2's own exit
    (flat or flip at a check, or the close). A flip starts again with one third.
    Control: Card 2 at the SAME AVERAGE EXPOSURE, i.e. a constant size s = P1's total exposure (the sum
    over 1-minute bars held of |size|) / Card 2's at 1x, so extra size alone cannot win.
    Information: thresholds +0.15% and +0.50% (each with its own matched control); Card 2 at 1/3x.
T1  Wyckoff's swing trail (Card 2). 5-minute bars from 09:30. A swing low is a 5-minute bar whose low is
    below the lows of the 5-minute bars on both sides; it is known once the bar after it has closed.
    (A swing high is the mirror.) At entry the stop is 1 cent under the latest known swing low of the day
    that is below the fill (longs; shorts mirror with swing highs, 1 cent above); if there is none,
    1 cent under the day's low so far (shorts: above the day's high). Each newly known swing low raises
    the stop to 1 cent under it if that is higher; the stop never moves back. A 1-minute bar trading at
    or through the stop exits at the stop, or at its open if it opens beyond it (also on the fill bar).
    Card 2's own exits (a check, the close) still apply. After a stop exit Card 2 may enter again at a
    later check (its own rule, with a fresh stop).
T2  Wilder's Parabolic SAR as the trailing stop (Card 2). On completed 5-minute bars. At entry:
    SAR = the lowest low of the last two completed 5-minute bars (longs; shorts: the highest high),
    EP = the high of the last completed 5-minute bar (shorts: its low), AF = 0.02. After each completed
    5-minute bar of the trade: if it set a new extreme, EP = that extreme and AF rises 0.02 (at most
    0.20); then SAR = SAR + AF x (EP - SAR), and the SAR may not be above the lows of the last two
    5-minute bars (shorts: below their highs). Exits and re-entry as in T1.
S2  Time stop on Card 2. R = one noise unit at the entry check: sigma(m) x the band's reference price
    (max(open, previous close - dividend) for longs, the min for shorts). If by the first check after
    the entry (30 minutes) the best price since the fill (1-minute highs for longs, lows for shorts)
    never reached entry + 0.5 R (shorts: - 0.5 R), the trade leaves at the next minute's open even if
    Card 2 still wants it, and that side is not entered again until a check where Card 2 wants
    something else. Information: the same test at the second check (60 minutes).
S46 Time stop on Card 46. R = the distance from the entry to its stop (the other band). If, over the 30
    one-minute bars starting with the entry bar, the best price never reached entry + 0.5 R (shorts:
    - 0.5 R) and the trade is still open, it leaves at the open of the next bar. Information: 15 and 60
    bars.
Costs on every leg: $0.0035/share (0.35 minimum) plus slippage of 1 cent (also 2 cents). QQQ and SPY
1-minute SIP bars 2016-2026 (ie.load).

Gates for each overlay (P1 against its exposure-matched control; T1, T2 and S2 against Card 2 at 1x;
S46 against Card 46), written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2 at 1 cent.
 G3  higher total return than its control in 2016-2022 AND in 2023-2026, at 1 cent AND at 2 cents, and a
     higher full-period t at 1 cent.
 G4  SPY travel: on SPY the overlay is positive and not worse than its control (total, 1 cent).
Decision rules:
 D1  An overlay passing G1-G4 is proposed to Jose as a SEPARATE shadow variant (labelled "from the
     classic-traders report"); Card 2 and Card 46 in the running test do not change.
 D2  Anything between D1 and D3 is a near miss: recorded, not proposed.
 D3  A lower total than its control at 1 cent over 2016-2026: failed, kept with its cause.
 The five overlays (P1, T1, T2, S2, S46) count as five ideas in the tally; information lines do not.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402
import run_card36_46 as rc  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)


# ------------------------------------------------------------ Card 2 signals and 5-minute bars

def signals(days, prev):
    """Per day: (d, bars, tg, sig, up, lo), Card 2's own rule (as card2_stop_target.signals)."""
    hist, out = [], []
    for d, bars in days:
        o, t0 = bars[0][1], bars[0][0]
        moves = {(b[0] - t0) // 60 + 1: abs(b[4] / o - 1) for b in bars}
        ds = d.isoformat()
        if len(hist) >= 14 and ds in prev:
            sig = {}
            for m in moves:
                vals = [h[m] for h in hist[-14:] if m in h]
                if len(vals) >= 10:
                    sig[m] = sum(vals) / len(vals)
            pc, div = prev[ds]
            tg = ie.card2_targets(bars, sig, pc, div)
            out.append((d, bars, tg, sig, max(o, pc - div), min(o, pc - div)))
        hist.append(moves)
    return out


def five_min(bars):
    """Completed 5-minute bars [(last 1-minute index, high, low)] and done[i] = the 5-minute bar that
    completes at the close of 1-minute bar i (else None)."""
    t0, n = bars[0][0], len(bars)
    out, done = [], [None] * n
    hi = lo = None
    for i, b in enumerate(bars):
        k = (b[0] - t0) // 300
        if i == 0 or (bars[i - 1][0] - t0) // 300 != k:
            hi, lo = b[2], b[3]
        else:
            hi, lo = max(hi, b[2]), min(lo, b[3])
        if i == n - 1 or (bars[i + 1][0] - t0) // 300 != k:
            out.append((i, hi, lo))
            done[i] = len(out) - 1
    return out, done


def swings(fb):
    """Swing lows / highs known at the close of 1-minute bar i: {i: [(level, kind)]}."""
    known = {}
    for q in range(1, len(fb) - 1):
        i_known = fb[q + 1][0]
        if fb[q][2] < fb[q - 1][2] and fb[q][2] < fb[q + 1][2]:
            known.setdefault(i_known, []).append((fb[q][2], "low"))
        if fb[q][1] > fb[q - 1][1] and fb[q][1] > fb[q + 1][1]:
            known.setdefault(i_known, []).append((fb[q][1], "high"))
    return known


# ------------------------------------------------------------ one day of Card 2 with an overlay

def sim_day(bars, tg, sig, up, lo, mode="base", size=1.0, thr=0.003, nth=1):
    """mode: base | pyr | swing | sar | time. Returns (trades [(entry, exit, signed size)],
    exposure (sum over bars held of |size|), exit kinds)."""
    n, t0 = len(bars), bars[0][0]
    mins = [(b[0] - t0) // 60 + 1 for b in bars]
    is_check = [i < n - 1 and mins[i] >= 30 and mins[i] % 30 == 0 for i in range(n)]
    fb, done, known = None, None, None
    if mode in ("swing", "sar"):
        fb, done = five_min(bars)
        known = swings(fb)
    unit = size / 3.0 if mode == "pyr" else size
    trades, kinds = [], {}
    units, side, stop, pend = [], 0, None, None
    first_e = entry_j = None
    lows_seen, highs_seen = [], []          # swing levels known so far (for T1's first stop)
    day_lo, day_hi = bars[0][3], bars[0][2]
    sar = ep = af = None
    best = rr = None
    nchk, blocked = 0, 0
    exposure = 0.0

    def close_all(px, how):
        nonlocal units, side, stop
        for e, s in units:
            trades.append((e, px, s))
        kinds[how] = kinds.get(how, 0) + 1
        units, side, stop = [], 0, None

    for j in range(n):
        o, h, l, c = bars[j][1], bars[j][2], bars[j][3], bars[j][4]
        # 1) orders decided at the close of bar j-1 fill at this open
        if pend is not None:
            act, pend = pend, None
            if act.get("close") and units:
                close_all(o, act["close"])
            if act.get("open"):
                sd = act["open"]
                units, side, first_e, entry_j = [(o, sd * unit)], sd, o, j
                nchk, best = 0, o
                stop = None
                if mode == "swing":
                    if sd > 0:
                        below = [v for v in lows_seen if v < o]
                        stop = (below[-1] if below else day_lo) - 0.01
                    else:
                        above = [v for v in highs_seen if v > o]
                        stop = (above[-1] if above else day_hi) + 0.01
                elif mode == "sar":
                    last2 = [x for x in fb if x[0] <= j - 1][-2:]
                    if sd > 0:
                        sar, ep = min(x[2] for x in last2), last2[-1][1]
                    else:
                        sar, ep = max(x[1] for x in last2), last2[-1][2]
                    af, stop = 0.02, sar
                elif mode == "time":
                    s = sig.get(mins[j - 1])
                    rr = (s or 0.0) * (up if sd > 0 else lo)
            if act.get("add"):
                units.append((o, side * unit))
        # 2) a stop inside this bar (also on the fill bar)
        if units and stop is not None:
            px = None
            if (side > 0 and o <= stop) or (side < 0 and o >= stop):
                px = o
            elif (side > 0 and l <= stop) or (side < 0 and h >= stop):
                px = stop
            if px is not None:
                close_all(px, "stop")
        # 3) bookkeeping at this bar's close
        if units:
            best = max(best, h) if side > 0 else min(best, l)
            exposure += sum(abs(s) for _, s in units)
        day_lo, day_hi = min(day_lo, l), max(day_hi, h)
        if known is not None and j in known:
            for lvl, kind in known[j]:
                (lows_seen if kind == "low" else highs_seen).append(lvl)
                if mode == "swing" and units:
                    if kind == "low" and side > 0 and lvl - 0.01 > stop:
                        stop = lvl - 0.01
                    if kind == "high" and side < 0 and lvl + 0.01 < stop:
                        stop = lvl + 0.01
        if mode == "sar" and units and done[j] is not None and j >= entry_j:
            q = done[j]
            qh, ql = fb[q][1], fb[q][2]
            if side > 0:
                if qh > ep:
                    ep, af = qh, min(0.20, af + 0.02)
                sar = min(sar + af * (ep - sar), ql, fb[q - 1][2])
            else:
                if ql < ep:
                    ep, af = ql, min(0.20, af + 0.02)
                sar = max(sar + af * (ep - sar), qh, fb[q - 1][1])
            stop = sar
        # 4) the last bar: flat at its close
        if j == n - 1:
            if units:
                close_all(c, "close")
            break
        # 5) Card 2's check at this bar's close
        if not is_check[j]:
            continue
        want = tg[j]
        wsd = 0 if want == 0 else (1 if want > 0 else -1)
        if mode == "time":
            if blocked and wsd == blocked:
                wsd = 0
            elif blocked:
                blocked = 0
            if units and j >= entry_j:
                nchk += 1
                if wsd == side and nchk == nth and side * (best - first_e) < 0.5 * rr:
                    pend, blocked = {"close": "time"}, side
                    continue
        if wsd != side:
            pend = {"close": "check" if units else None, "open": wsd or None}
        elif mode == "pyr" and units and len(units) < 3 and side * (c / first_e - 1) >= thr:
            pend = {"add": True}
    return trades, exposure, kinds


def run_c2(data, **kw):
    """{date: trades}, total exposure, exit kinds."""
    res, expo, kinds = {}, 0.0, {}
    for d, bars, tg, sig, up, lo in data:
        tr, ex, kd = sim_day(bars, tg, sig, up, lo, **kw)
        expo += ex
        for k, v in kd.items():
            kinds[k] = kinds.get(k, 0) + v
        if tr:
            res[d] = tr
    return res, expo, kinds


def per_day(res, slip):
    return {d: ie.day_return(v, COMM, slip) for d, v in res.items()}


# ------------------------------------------------------------ Card 46 with a time stop

def sim46(bars, k, side, entry, stop, end_i, tbars=None):
    """rc.sim with Card 46's 1R trail, plus a time stop after `tbars` bars counted from the entry bar."""
    r0, best = abs(entry - stop), entry
    for i in range(k, end_i + 1):
        o, h, lo = bars[i][1], bars[i][2], bars[i][3]
        if i > k and ((side > 0 and o <= stop) or (side < 0 and o >= stop)):
            return o, "gap"
        if (side > 0 and lo <= stop) or (side < 0 and h >= stop):
            return stop, "stop"
        best = max(best, h) if side > 0 else min(best, lo)
        if side > 0 and best - entry >= r0:
            stop = max(stop, best - r0)
        if side < 0 and entry - best >= r0:
            stop = min(stop, best + r0)
        if tbars and i == k + tbars - 1 and i < end_i and side * (best - entry) < 0.5 * r0:
            return bars[i + 1][1], "time"
    return bars[end_i][4], "close"


def card46_days(days, daily, tbars=None):
    """run_card36_46.card46_days with sim46 (tbars=None must give the same trades)."""
    drow = {r[0]: i for i, r in enumerate(daily)}
    out = {}
    for d, bars in days:
        i = drow.get(d.isoformat())
        if i is None or i < 12:
            continue
        y = daily[i - 1]

        def rng(r):
            return r[2] - r[3]
        nr4 = rng(y) <= min(rng(daily[k]) for k in range(i - 4, i))
        nr7 = rng(y) <= min(rng(daily[k]) for k in range(i - 7, i))
        inside = y[2] <= daily[i - 2][2] and y[3] >= daily[i - 2][3]
        if not (nr4 or nr7 or inside):
            continue
        stretch = sum(min(daily[k][2] - daily[k][1], daily[k][1] - daily[k][3]) for k in range(i - 10, i)) / 10
        if stretch <= 0:
            continue
        o = bars[0][1]
        upb, dnb = o + stretch, o - stretch
        t1030 = cm.ts_at(d, "10:30")
        for k, b in enumerate(bars):
            if b[0] >= t1030:
                break
            hu, hd = b[2] >= upb, b[3] <= dnb
            if hu and hd:
                break
            if hu or hd:
                side = 1 if hu else -1
                entry = max(upb, b[1]) if side > 0 else min(dnb, b[1])
                stop = dnb if side > 0 else upb
                last = len(bars) - 1
                t1559 = cm.ts_at(d, "15:59") if d not in cm.EARLY else cm.ts_at(d, "12:59")
                while last > 0 and bars[last][0] >= t1559:
                    last -= 1
                px, how = sim46(bars, k, side, entry, stop, last, tbars)
                out[d] = (side, entry, stop, px, how)
                break
    return out


def per_day46(res, slip):
    rets, dts, _ = rc.account(res, COMM, slip)
    return dict(zip(dts, rets))


# ------------------------------------------------------------ reporting and gates

def periods(per, alld):
    a = [d for d in alld if d.year <= 2022]
    b = [d for d in alld if d.year >= 2023]
    return (ie.stats([per.get(d, 0.0) for d in alld], alld), ie.stats([per.get(d, 0.0) for d in a], a),
            ie.stats([per.get(d, 0.0) for d in b], b))


def show(name, pers, alld, extra=""):
    """pers: {slip: {date: return}}. Prints one line per slippage; returns {slip: (full, 2016-22, 2023+)}."""
    out = {}
    for slip in SLIPS:
        f, a, b = periods(pers[slip], alld)
        out[slip] = (f, a, b)
        print("  %-46s %d c | days traded %4d | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2016-22 %+7.1f%% | 2023+ %+6.1f%% t %5.2f%s"
              % (name, round(slip * 100), len(pers[slip]), f["total_pct"], f["t"], f["max_dd_pct"],
                 a["total_pct"], b["total_pct"], b["t"], extra if slip == SLIPS[0] else ""))
    return out


def verdict(name, ov, ctl, spy_ov, spy_ctl):
    f1, _, b1 = ov[0.01]
    g1 = f1["t"] >= 3
    g2 = b1["total_pct"] > 0 and b1["t"] >= 2
    cells = [ov[s][p]["total_pct"] > ctl[s][p]["total_pct"] for s in SLIPS for p in (1, 2)]
    g3 = all(cells) and f1["t"] > ctl[0.01][0]["t"]
    g4 = spy_ov[0.01][0]["total_pct"] > 0 and spy_ov[0.01][0]["total_pct"] >= spy_ctl[0.01][0]["total_pct"]
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a separate shadow variant"
    elif f1["total_pct"] < ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL: lower total than its control at 1 cent"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  %s: G1 %s | G2 %s | G3 %s (cells %s) | G4 %s -> %s"
          % (name, "pass" if g1 else "FAIL", "pass" if g2 else "FAIL", "pass" if g3 else "FAIL",
             "".join("+" if x else "-" for x in cells), "pass" if g4 else "FAIL", v))
    return v


def card2_lines(sym, data, alld):
    """All Card 2 lines for one symbol. Returns {key: {slip: periods}}."""
    out = {}
    base, bexpo, bk = run_c2(data, mode="base")
    out["base"] = show("Card 2 as tested (1x)", {s: per_day(base, s) for s in SLIPS}, alld,
                       " | trades %d" % sum(len(v) for v in base.values()))
    if sym == "QQQ":
        third, _, _ = run_c2(data, mode="base", size=1 / 3.0)
        show("info: Card 2 at a constant 1/3x", {s: per_day(third, s) for s in SLIPS}, alld)
    for thr, key in ((0.003, "P1"), (0.0015, "P1-0.15"), (0.005, "P1-0.50")):
        if sym != "QQQ" and key != "P1":
            continue
        res, expo, kd = run_c2(data, mode="pyr", thr=thr)
        s = expo / bexpo
        ctl, _, _ = run_c2(data, mode="base", size=s)
        adds = sum(1 for v in res.values() for t in v) - sum(kd.values())
        lab = "P1 add to winners +%.2f%%" % (thr * 100) if key == "P1" else "info: P1 at +%.2f%%" % (thr * 100)
        out[key] = show(lab, {x: per_day(res, x) for x in SLIPS}, alld, " | adds %d" % adds)
        out[key + "-ctl"] = show("  control: Card 2 at %.3fx (same exposure)" % s,
                                 {x: per_day(ctl, x) for x in SLIPS}, alld)
    for mode, key, lab in (("swing", "T1", "T1 Wyckoff swing trail"), ("sar", "T2", "T2 Parabolic SAR trail")):
        res, _, kd = run_c2(data, mode=mode)
        out[key] = show(lab, {s: per_day(res, s) for s in SLIPS}, alld, " | exits %s" % kd)
    for nth, key in ((1, "S2"), (2, "S2-60")):
        if sym != "QQQ" and key != "S2":
            continue
        res, _, kd = run_c2(data, mode="time", nth=nth)
        lab = "S2 time stop, first check" if nth == 1 else "info: S2 at the second check (60 min)"
        out[key] = show(lab, {s: per_day(res, s) for s in SLIPS}, alld, " | exits %s" % kd)
    return out


def card46_lines(sym, days, daily, alld):
    out = {}
    base = card46_days(days, daily)
    if sym == "QQQ":
        ref = rc.card46_days(days, daily)
        print("  check: card46_days without a time stop equals run_card36_46: %s (%d trades)" % (ref == base, len(ref)))
    out["base"] = show("Card 46 as tested", {s: per_day46(base, s) for s in SLIPS}, alld)
    for tb, key in ((30, "S46"), (15, "S46-15"), (60, "S46-60")):
        if sym != "QQQ" and key != "S46":
            continue
        res = card46_days(days, daily, tb)
        hows = {}
        for v in res.values():
            hows[v[4]] = hows.get(v[4], 0) + 1
        lab = "S46 time stop, 30 bars" if key == "S46" else "info: S46 time stop, %d bars" % tb
        out[key] = show(lab, {s: per_day46(res, s) for s in SLIPS}, alld, " | exits %s" % hows)
    return out


def main():
    lines = {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        daily = json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))
        data = signals(days, prev)
        print("\n==== %s 1-minute, %s to %s, %d days (Card 2 signal days %d)" % (sym, alld[0], alld[-1], len(alld), len(data)))
        if sym == "QQQ":
            s, _, _ = ie.card2_all(days, prev, COMM, 0.01)
            print("  check: ie.card2_all total %+.1f%% t %.2f trades %d" % (s["total_pct"], s["t"], s["trades"]))
        print("\n== Card 2 overlays")
        c2 = card2_lines(sym, data, alld)
        print("\n== Card 46 time stop")
        c46 = card46_lines(sym, days, daily, alld)
        lines[sym] = (c2, c46)
    print("\n==== gates (G1 t>=3; G2 2023+ positive, t>=2; G3 beats control 2016-22 and 2023+ at 1 and 2 cents, and on t;"
          " G4 SPY positive and not worse than control)")
    q2, q46 = lines["QQQ"]
    s2, s46 = lines["SPY"]
    verdict("P1 add to winners", q2["P1"], q2["P1-ctl"], s2["P1"], s2["P1-ctl"])
    verdict("T1 swing trail", q2["T1"], q2["base"], s2["T1"], s2["base"])
    verdict("T2 Parabolic SAR", q2["T2"], q2["base"], s2["T2"], s2["base"])
    verdict("S2 time stop Card 2", q2["S2"], q2["base"], s2["S2"], s2["base"])
    verdict("S46 time stop Card 46", q46["S46"], q46["base"], s46["S46"], s46["base"])


if __name__ == "__main__":
    main()
