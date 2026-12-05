"""Strategy batch 38: the prior-day midpoint holds or fails ("The Architect", The Ticker, 1911)
(Strategy Scout run 2, slot 2, candidate S2-1; scheduled scout run under Jose's standing instruction to
keep finding and backtesting).
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Source: "The Architect", "The Stock Register: More Ideas From 'The Architect'", The Ticker 8(6),
October 1911, pp. 259-262, and "Indication of Volumes by Belt Line Rules", The Ticker 9(1), November
1911, pp. 28-29 (read in the archive.org text scans by the scout helper: Verified by the helper; the
fractions are OCR uncertain because page images were not reachable):
 "If market opens [3/8?]-point or more above the previous day's average (center), it should not break
 this average. If it does break previous day's average [1/8?] of a point, it should go as much below the
 previous day's average as it sold above the previous day's average, making same average."
 The "average (center)" is the middle of the day's range. Add-on: add to a long when the market opens
 above the previous day's "belt-line" and reacts to it (mirrored for shorts). Entry time, the hold
 trade's exit and the stops: not found. 1911 stocks traded at about 140-190, so 3/8 and 1/8 of a point
 are about 0.25% and 0.08% (Judgment).

Our translation (Judgment), QQQ 1-minute SIP bars 2016-2026, both sides, 1x of $100,000 per leg:
 M = (prior regular session's high + low) / 2, minus any dividend paid overnight. Early-close days
 skipped. A day qualifies if the 09:30 open >= M x (1 + G) ("up day") or <= M x (1 - G) ("down day");
 G = 0.25%, B = 0.08%. Signals from the 09:35 bar through the 14:00 bar; everything flat at the last
 bar's close.
 Up day, HOLD leg (long): buy limit at M x 1.0002, filled on the first bar whose low reaches it (at the
   bar's open if it opens below). Stop: sell at M x (1 - B) (at a bar's open if it opens below; if the
   entry bar itself reaches the stop, the stop is taken on that bar). Otherwise out at the close.
 Up day, FAIL leg (short): the first 1-minute CLOSE <= M x (1 - B) -> short at the next bar's open.
   Target = M - (the day's high so far - M) (buy back at the target, or at a bar's open if it opens
   beyond). Stop: a 1-minute close >= M x (1 + B) -> buy back at the next bar's open. Else the close.
 Down days: the mirror image (HOLD = short at M x 0.9998 with a stop at M x (1 + B); FAIL = long after a
   close >= M x (1 + B), target M + (M - the day's low so far), stop on a close <= M x (1 - B)).
 Each leg at most once a day; the two legs never overlap (the fail signal needs a close beyond the
 hold leg's stop).
Costs: $0.0035 a share (0.35 minimum) + 1 cent slippage each side (also 2 cents), via ie.day_return.

Control (written before the run): C-line, the same rule with the line moved to a random level
R = M + u x (open - M), u uniform in (-0.5, 0.5), one draw per day (seed 38); the qualifying days stay
the same. If the prior-day midpoint matters, the real line beats nearby random lines.
Travel: the same rule on SPY.
Information (no gates): the hold leg alone and the fail leg alone; a coin-side control; G in {0.15%,
0.40%} and B in {0.05%, 0.15%} (the OCR fractions are uncertain); the 13 large Nasdaq stocks, long legs
only (up-day hold and down-day fail), 1/13 of the account per trade, split days skipped.

Gates, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats C-line on total return and t (1 cent); positive at 2 cents.
 G4  the SPY travel line positive at 1 cent.
Decision rules:
 D1  Passing G1-G4: PROPOSED to Jose as a new QQQ shadow card (nothing more).
 D2  Positive at 1 cent but missing a gate: near miss, recorded, not proposed.
 D3  Not positive at 1 cent, or not above C-line: failed, kept with its cause.
 One idea in the tally.
FIX NOTE (5 Dec 2026, after the first run): the prior-close table is keyed by ISO date text, and the
first run looked it up with date objects, so the overnight dividend was never subtracted from M (about four
ex-dividend days a year). No rule changed; the batch was
rerun with the lookup fixed and both runs are reported.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM = 0.0035
SLIPS = (0.01, 0.02)
G0, B0 = 0.0025, 0.0008
EPS = 0.0002
SEED = 38
STOCKS = ("AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "AMD", "INTC", "GILD", "CMCSA", "CSCO", "AMGN")


def hold_leg(bars, i0, i1, line, side, stop):
    """Limit entry at line on the first touch in bars[i0..i1]; stop at stop; else out at the close."""
    for i in range(i0, i1 + 1):
        b = bars[i]
        if (side > 0 and b[3] <= line) or (side < 0 and b[2] >= line):
            e = min(b[1], line) if side > 0 else max(b[1], line)
            for k in range(i, len(bars)):
                c = bars[k]
                if side > 0:
                    if c[1] <= stop:
                        return e, c[1], side
                    if c[3] <= stop:
                        return e, stop, side
                else:
                    if c[1] >= stop:
                        return e, c[1], side
                    if c[2] >= stop:
                        return e, stop, side
            return e, bars[-1][4], side
    return None


def fail_leg(bars, i0, i1, m, side, trig, back):
    """side -1 (up day): short after a close <= trig; side +1 (down day): long after a close >= trig.
    Target mirrors the day's extreme so far about m; stop on a close back beyond `back`."""
    for i in range(i0, min(i1, len(bars) - 2) + 1):
        c = bars[i][4]
        if (side < 0 and c <= trig) or (side > 0 and c >= trig):
            if side < 0:
                tgt = m - (max(b[2] for b in bars[:i + 1]) - m)
            else:
                tgt = m + (m - min(b[3] for b in bars[:i + 1]))
            e = bars[i + 1][1]
            for k in range(i + 1, len(bars)):
                b = bars[k]
                if side < 0:
                    if b[1] <= tgt:
                        return e, b[1], side
                    if b[3] <= tgt:
                        return e, tgt, side
                    if b[4] >= back and k + 1 < len(bars):
                        return e, bars[k + 1][1], side
                else:
                    if b[1] >= tgt:
                        return e, b[1], side
                    if b[2] >= tgt:
                        return e, tgt, side
                    if b[4] <= back and k + 1 < len(bars):
                        return e, bars[k + 1][1], side
            return e, bars[-1][4], side
    return None


def window(d, bars):
    t0, t1 = cm.ts_at(d, "09:35"), cm.ts_at(d, "14:00")
    idx = [i for i, b in enumerate(bars) if t0 <= b[0] <= t1]
    return (idx[0], idx[-1]) if idx else (None, None)


def run(days, prev, g=G0, bb=B0, legs=("hold", "fail"), line_fn=None, long_only=False, guard=False):
    """{date: [(entry, exit, side)]}. line_fn(d, m, open) -> the line used in place of m (control)."""
    res = {}
    for j in range(1, len(days)):
        d, bars = days[j]
        if d in cm.EARLY:
            continue
        pd_, pbars = days[j - 1]
        hi, lo = max(b[2] for b in pbars), min(b[3] for b in pbars)
        div = prev.get(d.isoformat(), (None, 0.0))[1] or 0.0
        m = (hi + lo) / 2 - div
        o = bars[0][1]
        if guard and not 0.6 < o / pbars[-1][4] < 1.6:
            continue
        if o >= m * (1 + g):
            up = True
        elif o <= m * (1 - g):
            up = False
        else:
            continue
        line = line_fn(d, m, o) if line_fn else m
        i0, i1 = window(d, bars)
        if i0 is None:
            continue
        trades = []
        if "hold" in legs and (up or not long_only):
            t = hold_leg(bars, i0, i1, line * (1 + EPS), 1, line * (1 - bb)) if up else \
                hold_leg(bars, i0, i1, line * (1 - EPS), -1, line * (1 + bb))
            if t:
                trades.append(t)
        if "fail" in legs and (not up or not long_only):
            t = fail_leg(bars, i0, i1, line, -1, line * (1 - bb), line * (1 + bb)) if up else \
                fail_leg(bars, i0, i1, line, 1, line * (1 + bb), line * (1 - bb))
            if t:
                trades.append(t)
        if trades:
            res[d] = trades
    return res


def random_line():
    rng = random.Random(SEED)
    memo = {}

    def fn(d, m, o):
        if d not in memo:
            memo[d] = rng.uniform(-0.5, 0.5)
        return m + memo[d] * (o - m)
    return fn


def coin(res):
    rng = random.Random(SEED)
    return {d: [(e, x, rng.choice((-1, 1))) for e, x, _s in v] for d, v in sorted(res.items())}


def show(name, res, alld, size=1.0):
    out = {}
    ntr = sum(len(v) for v in res.values())
    for slip in SLIPS:
        per = {d: ie.day_return([(e, x, size * s) for e, x, s in v], COMM, slip) for d, v in res.items()}
        daily = [per.get(d, 0.0) for d in alld]
        f = ie.stats(daily, alld)
        b = [d for d in alld if d.year >= 2023]
        sb = ie.stats([per.get(d, 0.0) for d in b], b)
        out[slip] = (f, sb)
        print("  %-48s %d c | days %4d trades %5d | total %+8.1f%% t %5.2f maxDD %5.1f%% | 2023+ %+7.1f%% t %5.2f"
              % (name, round(slip * 100), len(res), ntr, f["total_pct"], f["t"], f["max_dd_pct"],
                 sb["total_pct"], sb["t"]))
    return out


def main():
    lines = {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        alld = [d for d, _ in days]
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        res = run(days, prev)
        lines[sym] = show("MP prior-day midpoint, hold or fail", res, alld)
        if sym == "QQQ":
            lines["ctl"] = show("  control C-line: random line near M", run(days, prev, line_fn=random_line()), alld)
            show("  info: coin side", coin(res), alld)
            show("  info: hold leg only", run(days, prev, legs=("hold",)), alld)
            show("  info: fail leg only", run(days, prev, legs=("fail",)), alld)
            for g in (0.0015, 0.0025, 0.0040):
                for bb in (0.0005, 0.0008, 0.0015):
                    if (g, bb) != (G0, B0):
                        show("  info: G %.2f%% B %.2f%%" % (g * 100, bb * 100), run(days, prev, g, bb), alld)
            qdays = alld
    per = {}
    for s in STOCKS:
        days, prev = ie.load(s)
        for d, v in run(days, prev, long_only=True, guard=True).items():
            per.setdefault(d, []).extend(v)
    print("\n==== 13 stocks, long legs only, 1/13 per trade")
    show("  info: 13 stocks long legs", per, qdays, size=1.0 / 13)
    f, b = lines["QQQ"][0.01]
    ctl = lines["ctl"]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and lines["QQQ"][0.02][0]["total_pct"] > 0
    g4 = lines["SPY"][0.01][0]["total_pct"] > 0
    if g1 and g2 and g3 and g4:
        v = "D1 PASS: propose to Jose as a new QQQ shadow card"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("\n==== gates\n  MP: G1 %s | G2 %s | G3 %s | G4 %s -> %s"
          % tuple(["pass" if x else "FAIL" for x in (g1, g2, g3, g4)] + [v]))


if __name__ == "__main__":
    main()
