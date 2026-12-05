"""Strategy batch 46: three scout candidates Jose picked to test (5 Dec 2026, "QQQ gap-failure short at
10:00 / Big-cap lead-lag / Buy the pullback after an opening-range break - test").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Three ideas, three
gated lines, each judged on its own; three ideas in the tally.

Data: 1-minute SIP bars 2016-2026 (QQQ, SPY, 13 large Nasdaq stocks), the daily files for previous
closes, dividends and the prior day's return. 1x of $100,000 unless noted, flat every night.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Early-close days are skipped by all three lines.

GF  QQQ morning gap failure short (scout P3-1; Quantified Strategies X thread and
    quantifiedstrategies.substack.com/p/gap-trading-strategies; rule from search snippets, Reported).
    Our translation (Judgment): prior day up (adjusted close to adjusted close > 0); today's 09:30 open
    >= previous close (dividend-adjusted) x 1.002; the first 5-minute bar (09:30-09:34) closes below its
    open; at 10:00 the 09:59 bar's close is <= today's open AND <= previous close x 1.002. Short at the
    10:00 bar's open, out at the last bar's close (the exit was not in the snippets; the sister rules
    exit at the close). No stop.
    Control C-gap: the same gap days (prior day up, gap >= 0.20%), short at 10:00 to the close with no
    failure checks. Travel: GF on SPY.
    Information: out at 12:00 instead; the second 5-minute bar (09:35-09:39) as "the 09:35 bar".

PB  QQQ 15-minute opening-range break, then the pullback entry (scout P4-3; github.com/dws-data/
    nas-orb-backtester, docs/NQ_ORB_15m_backtest_analysis_final.md, read by the scout helper).
    Range = the 09:30-09:44 bars, width W = high - low. Volume profile of those 15 bars: 30 equal price
    bins from low to high, each bar's volume spread evenly over the bins its high-low covers; POC = the
    fullest bin's middle; value area = 70% of the volume, grown from the POC by adding the fuller
    neighbouring bin; VAH = the value area's top edge. (Bin count, 70% and "the threshold is a share of
    W" are Judgment: the repo does not state them.)
    Break: the first 1-minute bar from 09:45 to 15:40 that closes above high + 0.10 W (long) or below
    low - 0.30 W (short); one break a day, whichever side comes first. Then the pullback: a limit at
    the VAH (long) or the POC (short), filled on a later bar up to 15:40 whose low <= VAH (long; fill at
    the lower of the bar's open and the VAH) or whose high >= POC (short; fill at the higher of the open
    and the POC). Stop at the range's far side (long: the range low; short: the range high); target 1R
    from the fill. A bar that touches both counts as the stop; a bar that opens beyond either fills at
    its open; out at the last bar's close otherwise. One trade a day.
    Control C-break: the same breaks entered at the next bar's open (no pullback), same stop rule, 1R.
    Travel: PB on SPY.
    Information: long leg, short leg; the 13 stocks long side only, 1/13 each.

LL  Big-cap lead-lag catch-up, stocks, long only (scout P4-1; github.com/AldoEZ/
    nasdaq100-lead-lag-backtest, configs/strategy.yaml and engine.py, read by the scout helper).
    Universe: the 13 stocks. Same-sector pairs by today's GICS sector (Judgment; sectors were
    reclassified in 2018, hindsight noted): IT = AAPL MSFT NVDA AMD INTC CSCO; communication = GOOGL
    META CMCSA; consumer discretionary = AMZN TSLA; health care = GILD AMGN. 20 pairs.
    Each day, a pair is live when the 60-day correlation of daily adjusted close-to-close returns (days
    before today only) is >= 0.5. Leader = the larger company; market caps are not in our data, so the
    leader is the name with the larger 20-day average dollar volume (close x volume, days before today)
    (Judgment, a proxy).
    SMA = the mean of the last 15 1-minute closes of today. At each bar close from 09:45 to 15:30: buy
    the follower at its next bar's open when the leader's close > its SMA x 1.006 AND the follower's
    close < its SMA x 1.002 AND the follower's price > $10 AND no position is open in that follower
    (a follower with two live leaders takes the higher-correlation one). Out at the follower's next bar
    open after the leader's close falls below its own SMA, else at the follower's last bar close.
    Re-entry the same day is allowed. No stop. Size 1/13 of the account per position.
    Control C-time: every LL trade repeated on the same follower and day with the same holding minutes
    but a random start minute between 09:46 and 15:30 (seed 46).
    Travel (no SPY analogue for a pair rule): G4 below asks for 2016-2022 positive as well.
    Information: QQQ as the leader of each big-five name (AAPL MSFT AMZN GOOGL META).

Gates for each of GF, PB and LL, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents.
 G4  GF and PB: the SPY travel line positive at 1 cent. LL: 2016-2022 positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above its control: failed, kept with its cause.
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
SEED = 46
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")
BIG5 = ("AAPL", "MSFT", "AMZN", "GOOGL", "META")
SECTORS = (("AAPL", "MSFT", "NVDA", "AMD", "INTC", "CSCO"), ("GOOGL", "META", "CMCSA"), ("AMZN", "TSLA"),
           ("GILD", "AMGN"))


def daily_rows(sym):
    return json.load(open(os.path.join(ie.ROOT, "qqq", sym + "-daily.json")))


def prior_up(sym):
    """iso -> True when the previous trading day's adjusted close rose."""
    rows = daily_rows(sym)
    out = {}
    for i in range(2, len(rows)):
        a, b = rows[i - 2][6], rows[i - 1][6]
        if a and b:
            out[rows[i][0]] = b > a
    return out


def at(bars, d, hhmm):
    t = cm.ts_at(d, hhmm)
    for i, b in enumerate(bars):
        if b[0] >= t:
            return i if b[0] == t else None
    return None


# ---------------------------------------------------------------- GF
def gf(days, prev, up, control=False, exit_noon=False, second_bar=False):
    res = {}
    for d, bars in days:
        iso = d.isoformat()
        if d in cm.EARLY or iso not in prev or not up.get(iso):
            continue
        pc = prev[iso][0] - prev[iso][1]
        o = bars[0][1]
        if o < pc * 1.002:
            continue
        i10 = at(bars, d, "10:00")
        if i10 is None or i10 < 30:
            continue
        if not control:
            k = 5 if second_bar else 0
            fb = bars[k:k + 5]
            if len(fb) < 5 or fb[0][0] != cm.ts_at(d, "09:35" if second_bar else "09:30"):
                continue
            if not fb[-1][4] < fb[0][1]:
                continue
            c959 = bars[i10 - 1][4]
            if not (c959 <= o and c959 <= pc * 1.002):
                continue
        e = bars[i10][1]
        x = bars[-1][4]
        if exit_noon:
            i12 = at(bars, d, "12:00")
            if i12 is None:
                continue
            x = bars[i12][1]
        res[d] = [(e, x, -1.0)]
    return res


# ---------------------------------------------------------------- PB
def profile(rng_bars, nbins=30, va=0.70):
    lo = min(b[3] for b in rng_bars)
    hi = max(b[2] for b in rng_bars)
    if hi <= lo:
        return None
    w = (hi - lo) / nbins
    vol = [0.0] * nbins
    for b in rng_bars:
        i0 = min(nbins - 1, int((b[3] - lo) / w))
        i1 = min(nbins - 1, int((b[2] - lo) / w))
        share = b[5] / (i1 - i0 + 1)
        for i in range(i0, i1 + 1):
            vol[i] += share
    tot = sum(vol)
    if tot <= 0:
        return None
    p = max(range(nbins), key=lambda i: vol[i])
    a, z, got = p, p, vol[p]
    while got < va * tot and (a > 0 or z < nbins - 1):
        dn = vol[a - 1] if a > 0 else -1
        upv = vol[z + 1] if z < nbins - 1 else -1
        if upv >= dn:
            z += 1
            got += upv
        else:
            a -= 1
            got += dn
    return lo + (p + 0.5) * w, lo + (z + 1) * w        # POC, VAH


def pb(days, control=False, want=None, size=1.0):
    res = {}
    for d, bars in days:
        if d in cm.EARLY:
            continue
        i45, i1540 = at(bars, d, "09:45"), at(bars, d, "15:40")
        if i45 is None or i1540 is None or i45 != 15:
            continue
        rb = bars[:15]
        hi, lo = max(b[2] for b in rb), min(b[3] for b in rb)
        W = hi - lo
        prof = profile(rb)
        if W <= 0 or prof is None:
            continue
        poc, vah = prof
        side, ib = 0, None
        for i in range(i45, i1540 + 1):
            c = bars[i][4]
            if c > hi + 0.10 * W:
                side, ib = 1, i
                break
            if c < lo - 0.30 * W:
                side, ib = -1, i
                break
        if not side or (want is not None and side != want) or ib + 1 >= len(bars):
            continue
        stop = lo if side > 0 else hi
        e, ie_ = None, None
        if control:
            e, ie_ = bars[ib + 1][1], ib + 1
        else:
            for i in range(ib + 1, i1540 + 1):
                b = bars[i]
                if side > 0 and b[3] <= vah:
                    e, ie_ = min(b[1], vah), i
                    break
                if side < 0 and b[2] >= poc:
                    e, ie_ = max(b[1], poc), i
                    break
        if e is None:
            continue
        r = (e - stop) * side
        if r <= 0:
            continue
        tgt = e + side * r
        x = bars[-1][4]
        for j in range(ie_, len(bars)):
            b = bars[j]
            if j > ie_:
                if (side > 0 and b[1] <= stop) or (side < 0 and b[1] >= stop):
                    x = b[1]
                    break
                if (side > 0 and b[1] >= tgt) or (side < 0 and b[1] <= tgt):
                    x = b[1]
                    break
            hit_s = b[3] <= stop if side > 0 else b[2] >= stop
            hit_t = b[2] >= tgt if side > 0 else b[3] <= tgt
            if hit_s:
                x = stop
                break
            if hit_t:
                x = tgt
                break
        res[d] = [(e, x, side * size)]
    return res


# ---------------------------------------------------------------- LL
def daily_info(sym):
    rows = daily_rows(sym)
    ret, dv = {}, {}
    for i in range(1, len(rows)):
        if rows[i][6] and rows[i - 1][6]:
            ret[rows[i][0]] = rows[i][6] / rows[i - 1][6] - 1
        dv[rows[i][0]] = rows[i][4] * rows[i][5]
    return [r[0] for r in rows], ret, dv


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    sa = sum((x - ma) ** 2 for x in a) ** 0.5
    sb = sum((y - mb) ** 2 for y in b) ** 0.5
    return sab / (sa * sb) if sa > 0 and sb > 0 else 0.0


def ll(minute, dinfo, pairs_fixed=None, coin=False):
    """minute: sym -> {date: bars}. pairs_fixed: list of (leader, follower) used every day (QQQ info)."""
    rng = random.Random(SEED)
    cal = dinfo[STOCKS[0]][0]
    pos_of = {iso: i for i, iso in enumerate(cal)}
    dates = sorted(set().union(*[set(m) for m in minute.values()]))
    res = {}
    for d in dates:
        iso = d.isoformat()
        if d in cm.EARLY or iso not in pos_of:
            continue
        k = pos_of[iso]
        if k < 61:
            continue
        hist = cal[k - 60:k]
        live = {}
        if pairs_fixed:
            for L, F in pairs_fixed:
                live[F] = (L, 1.0)
        else:
            for sec in SECTORS:
                for i in range(len(sec)):
                    for j in range(i + 1, len(sec)):
                        a, b = sec[i], sec[j]
                        ra = [dinfo[a][1].get(x) for x in hist]
                        rb = [dinfo[b][1].get(x) for x in hist]
                        if any(x is None for x in ra + rb):
                            continue
                        c = corr(ra, rb)
                        if c < 0.5:
                            continue
                        h20 = cal[k - 20:k]
                        da = sum(dinfo[a][2].get(x, 0) for x in h20)
                        db = sum(dinfo[b][2].get(x, 0) for x in h20)
                        L, F = (a, b) if da >= db else (b, a)
                        if F not in live or c > live[F][1]:
                            live[F] = (L, c)
        for F, (L, _c) in live.items():
            trades = []
            fb, lb = minute.get(F, {}).get(d), minute.get(L, {}).get(d)
            if not fb or not lb:
                continue
            fts = [b[0] for b in fb]
            fidx = {t: i for i, t in enumerate(fts)}
            t945, t1530 = cm.ts_at(d, "09:45"), cm.ts_at(d, "15:30")
            lcl = [b[4] for b in lb]
            lidx = {b[0]: i for i, b in enumerate(lb)}

            def sma(closes, i):
                return sum(closes[i - 14:i + 1]) / 15 if i >= 14 else None
            fcl = [b[4] for b in fb]
            open_i = None
            for i, b in enumerate(fb):
                t = b[0]
                li = lidx.get(t)
                if li is None or t < t945:
                    continue
                ls, fs = sma(lcl, li), sma(fcl, i)
                if ls is None or fs is None:
                    continue
                if open_i is None:
                    if t <= t1530 and lcl[li] > ls * 1.006 and fcl[i] < fs * 1.002 and fcl[i] > 10 \
                            and i + 1 < len(fb):
                        open_i = i + 1
                else:
                    if i >= open_i and lcl[li] < ls and i + 1 < len(fb):
                        trades.append((F, open_i, i + 1))
                        open_i = None
            if open_i is not None:
                trades.append((F, open_i, None))
            for (_f, a, z) in trades:
                n = len(fb)
                if coin:
                    hold = (z if z is not None else n) - a
                    lo_i = fidx.get(cm.ts_at(d, "09:46"))
                    hi_i = fidx.get(t1530)
                    if lo_i is None or hi_i is None:
                        continue
                    a = rng.randint(lo_i, hi_i)
                    z = a + hold if a + hold < n else None
                e = fb[a][1]
                x = fb[z][1] if z is not None else fb[-1][4]
                res.setdefault(d, []).append((e, x, 1.0 / 13))
    return res


# ---------------------------------------------------------------- report
def show(name, res, alld):
    out = {}
    ntr = sum(len(v) for v in res.values())
    for slip in SLIPS:
        per = {d: ie.day_return(v, COMM, slip) for d, v in res.items()}
        daily = [per.get(d, 0.0) for d in alld]
        f = ie.stats(daily, alld)
        b = [d for d in alld if d.year >= 2023]
        sb = ie.stats([per.get(d, 0.0) for d in b], b)
        a = [d for d in alld if d.year < 2023]
        sa = ie.stats([per.get(d, 0.0) for d in a], a)
        out[slip] = (f, sb, sa)
        print("  %-48s %d c | trades %5d | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2016-22 %+7.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), ntr, f["total_pct"], f["t"], f["max_dd_pct"], sa["total_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def verdict(tag, line, ctl, travel_ok):
    f, b, _a = line[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and line[0.02][0]["total_pct"] > 0
    g4 = travel_ok
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a new shadow card"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  %s: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple([tag] + ["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


def main():
    L = {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        up = prior_up(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        L["GF", sym] = show("GF gap failure short at 10:00", gf(days, prev, up), alld)
        L["PB", sym] = show("PB 15-min ORB break, pullback entry", pb(days), alld)
        if sym == "QQQ":
            qdays = alld
            L["GFc"] = show("  control C-gap: gap days, short at 10:00", gf(days, prev, up, control=True), alld)
            show("  info GF: out at 12:00", gf(days, prev, up, exit_noon=True), alld)
            show("  info GF: second 5-minute bar", gf(days, prev, up, second_bar=True), alld)
            L["PBc"] = show("  control C-break: enter the break bar's next open", pb(days, control=True), alld)
            show("  info PB: long leg", pb(days, want=1), alld)
            show("  info PB: short leg", pb(days, want=-1), alld)
            qqq_minute = dict(days)
    minute, dinfo, per = {}, {}, {}
    for s in STOCKS:
        days, _ = ie.load(s)
        minute[s] = dict(days)
        dinfo[s] = daily_info(s)
        for d, v in pb(days, want=1, size=1.0 / 13).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks")
    show("  info PB: 13 stocks long only, 1/13 each", per, qdays)
    L["LL"] = show("LL big-cap lead-lag catch-up, long only", ll(minute, dinfo), qdays)
    L["LLc"] = show("  control C-time: same trades, random start", ll(minute, dinfo, coin=True), qdays)
    minute["QQQ"] = qqq_minute
    show("  info LL: QQQ leads each big-five name", ll(minute, dinfo, pairs_fixed=[("QQQ", s) for s in BIG5]), qdays)
    print("\n==== gates")
    verdict("GF", L["GF", "QQQ"], L["GFc"], L["GF", "SPY"][0.01][0]["total_pct"] > 0)
    verdict("PB", L["PB", "QQQ"], L["PBc"], L["PB", "SPY"][0.01][0]["total_pct"] > 0)
    verdict("LL", L["LL"], L["LLc"], L["LL"][0.01][2]["total_pct"] > 0)


if __name__ == "__main__":
    main()
