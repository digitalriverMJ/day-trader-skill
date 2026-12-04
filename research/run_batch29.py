"""Strategy batch 29: Card 2's execution on QQQ (Jose, 4 Dec 2026: "test card 2 execution next").
Research only. RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH.

Card 2's signal is NOT changed here: every line uses the same 30-minute checks, the same band, the same
VWAP rule and the same long/short targets (card2_stop_target.signals). Only the way orders are filled
changes. Question: how much of Card 2's tested edge survives the way Jose actually trades it (each order
waits for his YES in chat), and could cheaper orders (limits, market-on-close) keep more of it?

Data: QQQ 1-minute bars 2016-2026 (ie.load); SPY as information. Costs: $0.0035/share (0.35 minimum)
on every leg, plus slippage per leg as stated (1 cent unless said otherwise); 1x; $100,000 equity.
Delays are counted in bars (as in stress_2_46.py); QQQ's 1-minute bars are almost complete.

X0  As tested: every change fills at the open of the bar after the check bar (market, 1 cent each leg);
    flat at the 15:59 bar's close. Must reproduce ie.card2_all exactly (+191.4%, t 3.90, 2,338 trades).
X1  Entries late, exits on time: the opening leg fills at the open d = 1, 2, 3, 5, 10 bars after X0's
    fill; closing legs on time. (What Jose's YES costs if exits had a standing OK.)
X3  Every order late (both legs at the same late open), d = 1, 2, 3, 5, 10. (Every order waits for a YES;
    d = 1-3 repeat stress_2_46 as a check.) The final flat-by-the-close exit stays on time in X1 and X3:
    it can be placed in advance.
X2  Limit entries at the signal: the limit price is the check bar's close; it fills at a bar's open if the
    open is at or better than the limit, otherwise at the limit if the bar trades THROUGH it by a cent
    (a touch is not a fill: queue position). Valid W = 1 or 5 bars. No entry slippage on a limit fill;
    exits stay market orders on time (1 cent). If unfilled:
      a) skip: stay flat; at the next check, if the target still differs from the position, a new limit
         goes out at that check's close;
      b) chase: a market order at the open of the bar after the window (1 cent).
X4  Market-on-close for a position still open at the end: the official close (Yahoo daily close) with no
    slippage, instead of the 15:59 bar's close with 1 cent. (MOC cutoff is 15:50; the last Card 2 check
    is 15:30, so the order can always be sent in time; early-close days use the 13:00 close.)
X5  Slippage of 0, 1, 2, 3, 4 and 5 cents a leg at X0's timing, and the break-even slippage (mean
    trade = 0) plus the slippage at which t falls to 3 and to 2.

Decision rules, written before the run (findings never change the running test; they feed week 8):
D1  If X3 at d = 5 has t (all days) below 2, propose to Jose a standing-approval option (one YES that
    covers the day's Card 2 orders). If X1 at d = 5 is still at t >= 2 while X3 is not, say that a
    standing OK for exits alone would be enough.
D2  Propose a limit-entry version only if it beats X0 on BOTH total return and t, with at least 80% of
    its limit orders filled. It would then be a new variant and still has to pass the usual gates
    (t >= 3; 2023+ positive with t >= 2; positive on SPY).
D3  Propose MOC for the final exit if X4's total return is no worse than X0's.
D4  Report the break-even slippage; no decision.
Information: trades that end at the close (share), the average gap between the 15:59 bar's close and
    Yahoo's official close, X0 / X3-5 / X2 on SPY.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card2_stop_target as c2  # noqa: E402
import index_engine as ie  # noqa: E402
import run_qqq_more as rq  # noqa: E402

ROOT = ie.ROOT
COMM, EQ, MINC = 0.0035, 100000.0, 0.35


def leg_return(trades, equity=EQ):
    """trades: (entry, exit, size, entry slip $/share, exit slip $/share)."""
    r = 0.0
    for e, x, size, se, sx in trades:
        shares = abs(size) * equity / e
        side = 1 if size > 0 else -1
        r += (side * (x - e) * shares - 2 * max(MINC, COMM * shares) - (se + sx) * shares) / equity
    return r


def limit_fill(bars, c, side, w):
    """Limit at bars[c] close, valid bars c+1 .. c+w. Returns (index, price) or None."""
    lim, n = bars[c][4], len(bars)
    for j in range(c + 1, min(c + 1 + w, n - 1)):
        o, h, lo = bars[j][1], bars[j][2], bars[j][3]
        if (side > 0 and o <= lim) or (side < 0 and o >= lim):
            return j, o
        if (side > 0 and lo <= lim - 0.01) or (side < 0 and h >= lim + 0.01):
            return j, lim
    return None


def sim_day(bars, tg, mode="X0", d=0, w=1, slip=0.01, close_px=None):
    """One day of Card 2 under an execution model. Returns (trades, stats dict)."""
    n = len(bars)
    trades, pos, entry, se = [], 0.0, None, 0.0
    st = {"orders": 0, "filled": 0, "at_close": 0}
    t0 = bars[0][0]
    checks = [i for i in range(n - 1) if ((bars[i][0] - t0) // 60 + 1) >= 30 and ((bars[i][0] - t0) // 60 + 1) % 30 == 0]
    busy_until = -1
    for c in checks:
        if c <= busy_until:
            continue
        want = tg[c]
        if want == pos:
            continue
        late_x = d if mode == "X3" else 0
        late_e = d if mode in ("X1", "X3") else 0
        jx = c + 1 + late_x
        if pos != 0:
            if jx >= n:
                break
            trades.append((entry, bars[jx][1], pos, se, slip))
            pos, entry = 0.0, None
        if want == 0:
            continue
        side = 1.0 if want > 0 else -1.0
        if mode in ("X2a", "X2b"):
            st["orders"] += 1
            f = limit_fill(bars, c, side, w)
            if f:
                st["filled"] += 1
                j, px, se = f[0], f[1], 0.0
            elif mode == "X2b":
                j = c + 1 + w
                if j >= n:
                    continue
                px, se = bars[j][1], slip
            else:
                continue
        else:
            j = c + 1 + late_e
            if j >= n:
                continue
            px, se = bars[j][1], slip
        pos, entry = want, px
        busy_until = j
    if pos != 0:
        st["at_close"] = 1
        if close_px is not None:
            trades.append((entry, close_px, pos, se, 0.0))
        else:
            trades.append((entry, bars[-1][4], pos, se, slip))
    return trades, st


def run(data, yclose=None, **kw):
    rets, dates, ntr, agg = [], [], 0, {"orders": 0, "filled": 0, "at_close": 0}
    for d, bars, _checks, tg in data:
        cp = None
        if yclose is not None:
            cp = yclose.get(d)
        tr, st = sim_day(bars, tg, close_px=cp, **kw)
        for k in agg:
            agg[k] += st[k]
        ntr += len(tr)
        rets.append(leg_return(tr))
        dates.append(d)
    return rets, dates, ntr, agg


def show(name, rets, dates, ntr, agg=None):
    s = ie.stats(rets, dates)
    traded = [r for r in rets if r != 0.0]
    ho = [(r, dt) for r, dt in zip(rets, dates) if dt.year >= rq.SPLIT]
    sh = ie.stats([r for r, _ in ho], [dt for _, dt in ho])
    extra = ""
    if agg and agg["orders"]:
        extra = " | limits filled %d/%d (%.0f%%)" % (agg["filled"], agg["orders"], 100.0 * agg["filled"] / agg["orders"])
    print("  %-40s trades %4d | total %+7.1f%% t %5.2f (traded days %5.2f) maxDD %5.1f%% | 2023+ %+6.1f%% t %5.2f%s"
          % (name, ntr, s["total_pct"], s["t"], rq.tstat(traded), s["max_dd_pct"], sh["total_pct"], sh["t"], extra))
    return s


def yahoo_close(sym):
    p = os.path.join(ROOT, "yahoo", sym + ".json")
    import datetime
    return {datetime.date.fromisoformat(k): v[3] for k, v in json.load(open(p)).items()}


def breakeven(data):
    """Mean daily return is linear in slippage: r(s) = r(0) - s * k. Solve r = 0, then t = 3 and t = 2."""
    r0, dates, _, _ = run(data, slip=0.0)
    r1, _, _, _ = run(data, slip=0.01)
    out = {"mean_zero": 0.01 * sum(r0) / max(1e-12, sum(r0) - sum(r1))}
    for target in (3.0, 2.0):
        lo, hi = 0.0, 0.10
        for _ in range(30):
            mid = (lo + hi) / 2
            rr = [a + (b - a) * mid / 0.01 for a, b in zip(r0, r1)]
            if ie.stats(rr, dates)["t"] > target:
                lo = mid
            else:
                hi = mid
        out["t%d" % target] = lo
    return out


def main(sym="QQQ"):
    days, prev = ie.load(sym)
    data = c2.signals(days, prev)
    print("%s 1-minute, %s to %s, %d signal days\n" % (sym, data[0][0], data[-1][0], len(data)))
    if sym == "QQQ":
        s, _, _ = ie.card2_all(days, prev, COMM, 0.01)
        print("  check: ie.card2_all total %+.1f%% t %.2f trades %d" % (s["total_pct"], s["t"], s["trades"]))
    yc = yahoo_close(sym)
    print("\n== X0 as tested")
    x0 = run(data)
    s0 = show("X0 as tested (1 cent)", *x0)
    print("      by year:", s0["by_year"])
    print("      trades held to the close: %d of %d days with a trade"
          % (x0[3]["at_close"], sum(1 for r in x0[0] if r != 0.0)))
    if sym != "QQQ":
        show("X3 every order 5 bars late", *run(data, mode="X3", d=5))
        show("X2a limit 1 bar, skip", *run(data, mode="X2a", w=1))
        show("X2b limit 5 bars, chase", *run(data, mode="X2b", w=5))
        return
    print("\n== X1 entries late, exits on time")
    for dl in (1, 2, 3, 5, 10):
        show("X1 entry %d bar(s) late" % dl, *run(data, mode="X1", d=dl))
    print("\n== X3 every order late (each order waits for a YES)")
    for dl in (1, 2, 3, 5, 10):
        show("X3 all orders %d bar(s) late" % dl, *run(data, mode="X3", d=dl))
    print("\n== X2 limit entries at the check bar's close (exits market, on time)")
    for w in (1, 5):
        show("X2a limit %d bar(s), unfilled -> skip" % w, *run(data, mode="X2a", w=w))
        show("X2b limit %d bar(s), unfilled -> chase" % w, *run(data, mode="X2b", w=w))
    print("\n== X4 market-on-close for the final exit (official close, no slippage)")
    show("X4 MOC final exit", *run(data, yclose=yc))
    gaps = []
    for d, bars, _c, _t in data:
        if d in yc:
            gaps.append(abs(yc[d] - bars[-1][4]))
    print("      |Yahoo close - 15:59 bar close|: average %.4f, median %.4f (%d days)"
          % (sum(gaps) / len(gaps), sorted(gaps)[len(gaps) // 2], len(gaps)))
    print("\n== X5 slippage per leg at X0's timing")
    for sl in (0.0, 0.01, 0.02, 0.03, 0.04, 0.05):
        show("X5 slippage %.0f cent(s) a leg" % (100 * sl), *run(data, slip=sl))
    be = breakeven(data)
    print("      break-even slippage a leg: mean = 0 at %.2f cents; t = 3 at %.2f cents; t = 2 at %.2f cents"
          % (100 * be["mean_zero"], 100 * be["t3"], 100 * be["t2"]))
    print("\n== 2 cents a leg (information)")
    show("X0 as tested, 2 cents", *run(data, slip=0.02))
    show("X3 all orders 5 bars late, 2 cents", *run(data, mode="X3", d=5, slip=0.02))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "QQQ")
