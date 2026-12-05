"""Strategy batch 48: order-flow filters (step 1, from 1-minute bars) and Camarilla on 5-minute closes.
Jose, 5 Dec 2026: "YES OF + Camarilla". Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Four gated lines, each judged on its own.

Data: QQQ and SPY 1-minute SIP bars 2016-2026 and their daily files. Costs: $0.0035 a share + 1 cent
slippage each side (also 2 cents). Flat every night. Every setting below is fixed now; nothing is tuned.

Order flow from bars (estimate, not real trade data). Bulk volume classification (Easley, Lopez de Prado
and O'Hara, "Flow toxicity and liquidity in a high-frequency world", Review of Financial Studies 2012):
for minute i, dP = close[i] - close[i-1] (the first minute: close - open); s = the standard deviation of
yesterday's 1-minute close-to-close changes; signed flow f[i] = volume[i] x (2 Phi(dP / s) - 1), where Phi
is the normal CDF (+volume = all buying, -volume = all selling). Only minutes that have CLOSED before the
decision are used (no look-ahead).

OF-1  Card 46 + net flow. Card 46 exactly as in batch 47 (run_batch47.stretch_trades with nr_gate: armed
      after an NR4, NR7 or inside day; bands = open +/- the 10-day stretch; first touch before 10:30; stop
      at the other band, trailing 1R; flat at 15:59; 1% risk, at most 4x). The first touch is TAKEN only
      when the net flow of the closed minutes before the touch minute (09:30 up to the minute before) has
      the trade's sign (> 0 long, < 0 short). Otherwise no trade that day (a touch in the first minute
      has no flow: no trade).
      Flipped control OF-1x: taken only when that flow has the OPPOSITE sign.
OF-2  Card 46 + "whale" minute. The first touch is TAKEN only when, among the up to 5 closed minutes
      before the touch minute, at least one has volume >= 2x the average volume of the same minute of
      the day over the previous 10 sessions AND signed flow with the trade's sign.
      Flipped control OF-2x: such a big minute exists but with the opposite sign (and none with the
      trade's sign).
OF-3  Card 2 + net flow. Card 2 as in the research engine (index_engine.card2_targets: checks at 10:00,
      10:30, ...; long above the upper band and VWAP, short below the lower band and VWAP; change at the
      next minute's open; flat at the close; 1x). At each check the wanted position is KEPT only when the
      net flow of the 30 closed minutes ending with the check minute has its sign; otherwise flat until
      the next check.
      Flipped control OF-3x: kept only when that flow has the opposite sign.
CAM5  Camarilla breakout on 5-minute closes (batch 19 P4b, the source's ES test used 5-minute bars; the
      bar-size audit of 5 Dec 2026 found we had used 1-minute closes). H3 = C + 1.1(H - L)/4,
      H4 = C + 1.1(H - L)/2, L3, L4 mirror, from yesterday's session bars (dividend subtracted), only days
      that open between L3 and H3. The first CLOCK-ALIGNED 5-minute bar (09:30-09:34, 09:35-09:39, ...)
      closing above H4 -> long at the next minute's open, stop 1 cent below H3 (watched every minute);
      first closing below L4 -> short, stop 1 cent above L3. One a day, held to the close (15:59; 12:59
      on early closes). Risk 1% of the account, at most 4x. Signals only before 15:00 (batch 19's cutoff).
      Control CAM5c: the same entries and stop distances, coin-flip direction (seed 48).
      Information: batch 19's P4b (1-minute closes) re-printed beside it.

Gates for OF-1, OF-2, OF-3 and CAM5, written before the run:
 G1  t >= 3 over 2016-2026 at 1 cent (daily account returns, every day counted).
 G2  2023-2026 positive with t >= 2.
 G3  beats its control on total return and t (1 cent); positive at 2 cents. For OF-1..3 the control is the
     flipped filter AND the line must have a higher t than the plain card (Card 46 or Card 2) it filters.
 G4  the SPY travel line positive at 1 cent.
 G6  positive at 2x commission + 2 cents; break-even slippage reported.
 G5  (only for a line passing G1-G4 and G6) the shuffle test, p <= 0.05, on a weekend night.
Decision rules: D1 passing: PROPOSED to Jose as a new shadow variant (nothing more). D2 positive at
1 cent but missing a gate: near miss, recorded. D3 not positive, or not above its control: failed, kept
with its cause. Step 2 (real trade data) only if an OF line is D1.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch19 as b19  # noqa: E402
import run_batch3 as b3  # noqa: E402
import run_batch47 as b47  # noqa: E402

SPIKE_X, SPIKE_LOOKBACK, SPIKE_WINDOW = 2.0, 10, 5
FLOW_WINDOW_C2 = 30


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def flow_tables(days):
    """{date: (signed flow per minute, minute-of-day volume ratio per minute)} using only past information
    for the scale (yesterday's sigma, the previous 10 sessions' same-minute volume)."""
    out, prev_sig, vol_hist = {}, None, []
    for d, bars in days:
        t0 = bars[0][0]
        mins = [(b[0] - t0) // 60 for b in bars]
        if prev_sig:
            f = []
            for i, b in enumerate(bars):
                dp = b[4] - (bars[i - 1][4] if i else b[1])
                f.append(b[5] * (2 * phi(dp / prev_sig) - 1))
        else:
            f = None
        ratio = None
        if len(vol_hist) >= SPIKE_LOOKBACK:
            avg = {}
            for h in vol_hist[-SPIKE_LOOKBACK:]:
                for m, v in h.items():
                    avg.setdefault(m, []).append(v)
            ratio = [b[5] / (sum(avg[m]) / len(avg[m])) if m in avg and sum(avg[m]) > 0 else 0.0
                     for m, b in zip(mins, bars)]
        out[d] = (f, ratio)
        ch = [bars[i][4] - bars[i - 1][4] for i in range(1, len(bars))]
        if len(ch) > 30:
            mu = sum(ch) / len(ch)
            prev_sig = math.sqrt(sum((x - mu) ** 2 for x in ch) / (len(ch) - 1)) or None
        vol_hist.append({m: b[5] for m, b in zip(mins, bars)})
        vol_hist = vol_hist[-SPIKE_LOOKBACK:]
    return out


def of1_ok(days, ft, flip=False):
    dates_by_bars = {id(b): d for d, b in days}

    def ok(side, i, bars, k):
        f = ft.get(dates_by_bars.get(id(bars)), (None, None))[0]
        if f is None or k == 0:
            return False
        net = sum(f[:k])
        return (net * side < 0) if flip else (net * side > 0)
    return ok


def of2_ok(days, ft, flip=False):
    dates_by_bars = {id(b): d for d, b in days}

    def ok(side, i, bars, k):
        f, ratio = ft.get(dates_by_bars.get(id(bars)), (None, None))
        if f is None or ratio is None or k == 0:
            return False
        big = [j for j in range(max(0, k - SPIKE_WINDOW), k) if ratio[j] >= SPIKE_X]
        with_side = any(f[j] * side > 0 for j in big)
        against = any(f[j] * side < 0 for j in big)
        return (against and not with_side) if flip else with_side
    return ok


def card2_flow(days, prev, ft, mode):
    """Card 2 at 1x (index_engine conventions). mode None = plain card; 'with' = OF-3; 'flip' = OF-3x.
    Returns {date: [(entry, exit, size)]}."""
    hist, res = [], {}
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
            f = ft.get(d, (None, None))[0]
            if mode:
                cur = 0.0
                out = []
                for i, b in enumerate(bars):
                    m = (b[0] - t0) // 60 + 1
                    if m >= 30 and m % 30 == 0:
                        want = tg[i]
                        if want and f is not None:
                            net = sum(f[max(0, i + 1 - FLOW_WINDOW_C2):i + 1])
                            agree = net * want > 0
                            cur = want if (agree if mode == "with" else (net * want < 0)) else 0.0
                        else:
                            cur = 0.0
                    out.append(cur)
                tg = out
            res[d] = ie.run_positions(bars, tg, "next_open")
        hist.append(moves)
    return res


def camarilla5(days, prev, coin=False, seed=48):
    rng = random.Random(seed)
    res = {}
    for d, bars, (O, H, L, C), _, _ in b19.with_prior(days, prev):
        R = H - L
        h3, h4, l3, l4 = C + 1.1 * R / 4, C + 1.1 * R / 2, C - 1.1 * R / 4, C - 1.1 * R / 2
        if not (l3 < bars[0][1] < h3):
            continue
        t930, t_end = cm.ts_at(d, "09:30"), cm.ts_at(d, b19.CUTOFF)
        end = b3.last_i(d, bars)
        for k in range(0, end):
            b = bars[k]
            if b[0] >= t_end:
                break
            if ((b[0] - t930) // 60) % 5 != 4:
                continue                       # not the last minute of a clock-aligned 5-minute bar
            c = b[4]
            if c > h4 or c < l4:
                side = 1 if c > h4 else -1
                entry = bars[k + 1][1]
                stop = h3 - 0.01 if side > 0 else l3 + 0.01
                if (entry - stop) * side <= 0.01:
                    break
                b19.finish(res, d, bars, k + 1, side, entry, stop, None, coin, rng)
                break
    return {d: [v] for d, v in res.items()}


def verdict(tag, line, ctl, travel_ok, g6_ok, plain=None):
    f, b, _a = line[0.01]
    g1 = f["t"] >= 3
    g2 = b["total_pct"] > 0 and b["t"] >= 2
    g3 = (f["total_pct"] > ctl[0.01][0]["total_pct"] and f["t"] > ctl[0.01][0]["t"] and line[0.02][0]["total_pct"] > 0
          and (plain is None or f["t"] > plain[0.01][0]["t"]))
    if g1 and g2 and g3 and travel_ok and g6_ok:
        v = "D1 PASS: propose to Jose as a new shadow variant (G5 shuffle test still to run)"
    elif f["total_pct"] <= 0 or f["total_pct"] <= ctl[0.01][0]["total_pct"]:
        v = "D3 FAIL"
    else:
        v = "D2 near miss: recorded, not proposed"
    print("  %s: G1 %s | G2 %s | G3 %s | G4 %s | G6 %s -> %s"
          % tuple([tag] + ["pass" if x else "FAIL" for x in (g1, g2, g3, travel_ok, g6_ok)] + [v]))


def main():
    L, R = {}, {}
    for sym in ("QQQ", "SPY"):
        days, prev = ie.load(sym)
        daily = b47.daily_rows(sym)
        alld = [d for d, _ in days]
        ft = flow_tables(days)
        nr = b47.nr_gate(daily)
        print("\n==== %s 1-minute, %s to %s, %d days" % (sym, alld[0], alld[-1], len(alld)))
        r = {}
        r["OF1"] = b47.stretch_trades(days, daily, nr, of1_ok(days, ft))
        r["OF2"] = b47.stretch_trades(days, daily, nr, of2_ok(days, ft))
        r["OF3"] = card2_flow(days, prev, ft, "with")
        r["CAM5"] = camarilla5(days, prev)
        L["OF1", sym] = b47.show_risk("OF-1 Card 46 + net flow", r["OF1"], alld)
        L["OF2", sym] = b47.show_risk("OF-2 Card 46 + whale minute", r["OF2"], alld)
        L["OF3", sym] = b47.show_1x("OF-3 Card 2 + 30-minute net flow", r["OF3"], alld)
        L["CAM5", sym] = b47.show_risk("CAM5 Camarilla breakout, 5-minute closes", r["CAM5"], alld)
        if sym == "QQQ":
            R.update(r)
            L["C46"] = b47.show_risk("  plain Card 46", b47.stretch_trades(days, daily, nr), alld)
            L["OF1x"] = b47.show_risk("  control OF-1x: flow against", b47.stretch_trades(days, daily, nr, of1_ok(days, ft, True)), alld)
            L["OF2x"] = b47.show_risk("  control OF-2x: whale against", b47.stretch_trades(days, daily, nr, of2_ok(days, ft, True)), alld)
            L["C2"] = b47.show_1x("  plain Card 2 (research engine, 1x)", card2_flow(days, prev, ft, None), alld)
            L["OF3x"] = b47.show_1x("  control OF-3x: flow against", card2_flow(days, prev, ft, "flip"), alld)
            L["CAM5c"] = b47.show_risk("  control CAM5c: coin flip", camarilla5(days, prev, coin=True), alld)
            b47.show_risk("  info batch 19 P4b, 1-minute closes",
                          {d: [v] for d, v in b19.camarilla(days, prev, "break").items()}, alld)
            n46 = len(b47.stretch_trades(days, daily, nr))
            print("  info: trades kept of plain Card 46's %d: OF-1 %d, OF-2 %d" % (n46, len(r["OF1"]), len(r["OF2"])))
    print("\n==== G6 cost stress (QQQ)")
    g6 = {k: cs.g6(k, R[k]) for k in ("OF1", "OF2", "OF3", "CAM5")}
    print("\n==== gates")
    sp = lambda k: L[k, "SPY"][0.01][0]["total_pct"] > 0  # noqa: E731
    verdict("OF-1", L["OF1", "QQQ"], L["OF1x"], sp("OF1"), g6["OF1"], L["C46"])
    verdict("OF-2", L["OF2", "QQQ"], L["OF2x"], sp("OF2"), g6["OF2"], L["C46"])
    verdict("OF-3", L["OF3", "QQQ"], L["OF3x"], sp("OF3"), g6["OF3"], L["C2"])
    verdict("CAM5", L["CAM5", "QQQ"], L["CAM5c"], sp("CAM5"), g6["CAM5"])


if __name__ == "__main__":
    main()
