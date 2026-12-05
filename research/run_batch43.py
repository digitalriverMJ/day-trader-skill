"""Strategy batch 43: at one o'clock, below yesterday's close and dull: buy ("The Architect", The
Ticker, 1911) (Strategy Scout run 2, candidate S2-5; Jose, 5 Dec 2026: "ok meanwhile test the next scout
candidate").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: "The Architect", The Ticker 8(6), October 1911, p. 262 (archive.org text scan, read by the scout
helper: Verified by the helper): "If at 1 o'clock stocks are lower than previous day's close, and the
market is inactive and dull, it is a sign that stocks will have a good move-up." The meaning of "dull",
the size of the move, the exit and the stop: not found.

Our translation (Judgment). QQQ 1-minute SIP bars 2016-2026, LONG only (the rule is a buy), 1x of
$100,000. Prior close net of any dividend (as Card 2). Early-close days skipped.
OC  (the gated line) At 13:00: the 12:59 bar's close is below the prior close, AND the day is dull: the
    11:00-12:59 volume is below its median of the previous 20 days AND the 11:00-12:59 range (high - low,
    as a share of the 11:00 bar's open) is below its median of the previous 20 days. Buy at the 13:00
    bar's open. Stop: the day's low so far x 0.999 (out at the stop, or at a bar's open if it opens below).
    Otherwise out at the last bar's close.
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.
Control: C-any, the same entry, stop and exit on EVERY day that is below the prior close at 13:00 (no
dull filter): the question is whether "dull" adds value.
Travel: OC on SPY.
Information (no gates): 12:30 entry (three hours after the open, as in 1911's 10:00 open) with the
windows 10:30-12:29; no stop; volume test only; range test only; dull days ABOVE the prior close; always
long 13:00 to the close (reference); the 13 large Nasdaq stocks, each tested on itself, 1/13 each.

Gates for OC, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats C-any on mean net return per trade AND on t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new QQQ shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above C-any per trade: failed, kept with its cause.
 One idea in the tally.
FIX NOTE (5 Dec 2026, after the first run): the prior-close table is keyed by ISO date text, and the
first run looked it up with date objects, so no prior close was found and the run made no trades. No rule changed; the batch was
rerun with the lookup fixed and both runs are reported.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
LOOK = 20
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def run(days, prev, entry="13:00", win="11:00", mode="oc", use_stop=True, size=1.0, guard=False):
    """mode: 'oc' (below and dull), 'any' (below), 'vol' (below, volume test), 'rng' (below, range test),
    'above' (above and dull), 'always' (every day)."""
    res = {}
    hv, hr = [], []
    pclose = None
    for d, bars in days:
        if d in cm.EARLY:
            pclose = bars[-1][4]
            continue
        te, tw = cm.ts_at(d, entry), cm.ts_at(d, win)
        wbars = [b for b in bars if tw <= b[0] < te]
        ib = [i for i, b in enumerate(bars) if b[0] >= te]
        pc = prev.get(d.isoformat())
        ok = bool(wbars) and bool(ib) and ib[0] > 0 and pc is not None
        if ok:
            vol = sum(b[5] for b in wbars)
            rng = (max(b[2] for b in wbars) - min(b[3] for b in wbars)) / wbars[0][1]
            c0 = pc[0] - (pc[1] or 0.0)
            if guard and pclose and not 0.6 < bars[0][1] / pclose < 1.6:
                ok = False
        if ok and len(hv) >= LOOK:
            last = bars[ib[0] - 1][4]
            dull_v = vol < median(hv[-LOOK:])
            dull_r = rng < median(hr[-LOOK:])
            below = last < c0
            want = {"oc": below and dull_v and dull_r, "any": below, "vol": below and dull_v,
                    "rng": below and dull_r, "above": (not below) and dull_v and dull_r,
                    "always": True}[mode]
            if want:
                i0 = ib[0]
                e = bars[i0][1]
                stop = min(b[3] for b in bars[:i0]) * 0.999
                x = bars[-1][4]
                if use_stop:
                    for b in bars[i0:]:
                        if b[1] <= stop:
                            x = b[1]
                            break
                        if b[3] <= stop:
                            x = stop
                            break
                res[d] = [(e, x, size)]
        if ok:
            hv.append(vol)
            hr.append(rng)
        pclose = bars[-1][4]
    return res


def show(name, res, alld):
    out = {}
    ntr = sum(len(v) for v in res.values())
    for slip in SLIPS:
        per = {d: ie.day_return(v, COMM, slip) for d, v in res.items()}
        daily = [per.get(d, 0.0) for d in alld]
        f = ie.stats(daily, alld)
        b = [d for d in alld if d.year >= 2023]
        sb = ie.stats([per.get(d, 0.0) for d in b], b)
        mpt = sum(per.values()) / max(1, ntr)
        out[slip] = (f, sb, mpt)
        print("  %-46s %d c | trades %4d | per trade %+6.3f%% | total %+7.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), ntr, mpt * 100, f["total_pct"], f["t"], f["max_dd_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def main():
    lines = {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        lines[sym] = show("OC 1 p.m., below the prior close and dull: buy", run(days, prev), alld)
        if sym == "QQQ":
            lines["ctl"] = show("  control C-any: every day below at 13:00", run(days, prev, mode="any"), alld)
            show("  info: 12:30 entry, 10:30-12:29 window", run(days, prev, "12:30", "10:30"), alld)
            show("  info: no stop", run(days, prev, use_stop=False), alld)
            show("  info: volume test only", run(days, prev, mode="vol"), alld)
            show("  info: range test only", run(days, prev, mode="rng"), alld)
            show("  info: dull days ABOVE the prior close", run(days, prev, mode="above"), alld)
            show("  info: always long 13:00 to the close", run(days, prev, mode="always", use_stop=False), alld)
            qdays = alld
    per = {}
    for s in STOCKS:
        days, prev = ie.load(s)
        for d, v in run(days, prev, size=1.0 / 13, guard=True).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks, each on itself, 1/13 each")
    show("  info: 13 stocks", per, qdays)
    f, b, m = lines["QQQ"][0.01]
    cf, _cb, cmt = lines["ctl"][0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = m > cmt and f["t"] > cf["t"] and lines["QQQ"][0.02][0]["total_pct"] > 0
    g4 = lines["SPY"][0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a new QQQ shadow card"
    elif f["total_pct"] <= 0 or m <= cmt:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  OC: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
