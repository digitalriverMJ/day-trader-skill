"""Batch 80: BCS-1 Buying-Climax Short on QQQ (Jose's yes, 9 Dec 2026 about 13:55 NY).

Where it comes from: batch 79 (ORC-1) failed as a whole, but its short side after up drives was mildly
positive from 2023 (information only, post-hoc). Today's session showed the shape: a big opening buy,
a 10:05 candle on the day's biggest volume at the high, then the failure. Wyckoff calls that a buying
climax. This is a NEW card with its own rules, written before any run; the batch 79 split is not used
to pick anything here.

Rules, fixed before the first run (this file is committed before it is run):
  Data        QQQ 1-minute bars 2016-2026 (SPY for G4 travel), regular hours, early-close days
              skipped; 5-minute candles built from them (bar 0 starts 09:30). Shares batch 79's
              data, VWAP, 20-day same-slot volume averages, fills and exits (run_batch79 helpers).
  Climax      A 5-minute candle starting 09:30 to 10:25 that makes a new day high, whose high is at
              least D above the day's open (D in {0.35%, 0.50%}), and whose volume is at least V
              times the 20-day average of its time slot (V in {2, 3}). A later qualifying candle
              replaces the earlier one. Any later candle that goes above the climax high without
              itself qualifying cancels the climax for the day.
  Trigger     E in {low: the first 5-minute candle after the climax that CLOSES below the climax
              candle's low; red2: two candles in a row after the climax that both close red},
              with no new high above the climax high in between, on a candle starting 09:35 to
              11:25. One trade a day: the first trigger.
  Entry       SHORT at the open of the next 1-minute bar.
  Stop        0.05% above the climax high.
  Target      T in {half: halfway from the climax high back to the day's open; vwap: the day's VWAP
              at the trigger candle's close; r2: entry minus 2x the stop distance}. If the entry is
              already at or below the target, no trade.
  Quick exit  Q in {q2: out at the next 1-minute open after 2 completed 5-minute candles in a row
              closed green; none}.
  Time        Out at 15:55 at the latest. Stop first if a 1-minute bar touches both.
  Size/costs  1x (research engine); $0.0035 a share + 1 cent each side (also 2 cents); G6 2x
              commission + 2 cents.
  Choosing    Best t on 2016-2022 only (at least 40 trades there); 2023+ is the holdout. Controls:
              random entries (same days, same distances, same quick exit, between the trigger and
              11:30, 20 seeds) and the PLAIN version (the chosen rule with no volume test, V = 0):
              the climax must beat the plain version's t (G3), or the volume adds nothing.
              Gates G1-G4, G6, verdicts D1/D2/D3 as in batch 48.
  Info only   Last 15 trades of the chosen version; today's 9 Dec 2026 is outside the data.
"""
import bisect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cost_stress as cs  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch79 as b79  # noqa: E402

PAD = 0.0005
CLIMAX_LAST = 11  # candle starting 10:25
TRIG_FIRST, TRIG_LAST = 1, 23


def signal(c, D, V, E):
    b5, norm = c["b5"], c["norm"]
    o = b5[0][1]
    clx, hi = None, b5[0][2]
    reds = 0
    for i in range(len(b5)):
        x = b5[i]
        if i > TRIG_LAST:
            return None
        new_high = x[2] > hi if i > 0 else True
        if new_high:
            hi = x[2]
            vol_ok = V == 0 or (norm[i] is not None and x[5] >= V * norm[i])
            if i <= CLIMAX_LAST and x[2] >= o * (1 + D) and vol_ok:
                clx, reds = i, 0
                continue
            if clx is not None:
                clx = None
            continue
        if clx is None or i < TRIG_FIRST:
            continue
        reds = reds + 1 if x[4] < x[1] else 0
        fire = (x[4] < b5[clx][3]) if E == "low" else (reds >= 2)
        if fire:
            return {"i": i, "ext": b5[clx][2], "o": o, "vwap": c["vwap"][i]}
    return None


def trade(c, D, V, E, T, q):
    s = signal(c, D, V, E)
    if not s:
        return None
    bars, ts1 = c["bars"], c["ts1"]
    t_entry = bars[0][0] + 300 * (s["i"] + 1)
    j0 = bisect.bisect_left(ts1, t_entry)
    if j0 >= c["ek"]:
        return None
    px = bars[j0][1]
    stop = s["ext"] * (1 + PAD)
    if px >= stop:
        return None
    tgt = {"half": s["ext"] - 0.5 * (s["ext"] - s["o"]), "vwap": s["vwap"], "r2": px - 2 * (stop - px)}[T]
    if px <= tgt:
        return None
    xx, how = b79.manage(c, j0, px, -1, stop, tgt, q)
    return {"entry": px, "exit": xx, "side": -1, "stop": stop, "tgt": tgt, "how": how, "j0": j0,
            "t": t_entry, "q": q, "d": c["d"]}


def collect(C, *args):
    res, tr = {}, {}
    for c in C:
        t = trade(c, *args)
        if t:
            res[c["d"]] = [(t["entry"], t["exit"], -1.0)]
            tr[c["d"]] = t
    return res, tr


def main():
    C, alld = b79.contexts("QQQ")
    S, sdays = b79.contexts("SPY")
    print("==== BCS-1 Buying-Climax Short: QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    versions = [(D, V, E, T, q) for D in (0.0035, 0.005) for V in (2, 3) for E in ("low", "red2")
                for T in ("half", "vwap", "r2") for q in ("q2", "none")]
    print("\n==== all %d versions, 2016-2022 only (the choosing period), 1 cent" % len(versions))
    best = None
    for v in versions:
        res, tr = collect(C, *v)
        n_a = sum(1 for d in res if d.year < 2023)
        sa = b64.qstats(res, alld)[2]
        label = "D %.2f%% V %d E %s T %s Q %s" % (v[0] * 100, v[1], v[2], v[3], v[4])
        print("  %-40s | trades 2016-22 %4d (all %4d) | total %+6.1f%% t %5.2f"
              % (label, n_a, len(res), sa.get("total_pct", 0.0), sa.get("t", 0.0)))
        if n_a >= 40 and sa and (best is None or sa["t"] > best[1]):
            best = (v, sa["t"], label, res, tr)
    if best is None:
        print("no version with 40+ trades in 2016-2022")
        return
    v, t_a, label, res, tr = best
    name = "BCS-1 " + label
    print("\n-- chosen: %s (2016-22 t %.2f)" % (name, t_a))
    line = b47.show_1x(name, res, alld)
    ctl = b79.control(C, tr, alld, "bcs1")
    pv = (v[0], 0, v[2], v[3], v[4])
    plain = b47.show_1x("  plain: same rule, no volume test", collect(C, *pv)[0], alld)
    n = max(len(tr), 1)
    print("  exits: target %.0f%% | stop %.0f%% | quick %.0f%% | 15:55 %.0f%%"
          % tuple(sum(1 for t in tr.values() if t["how"] == h) / n * 100 for h in ("target", "stop", "quick", "time")))
    sres, _s = collect(S, *v)
    sline = b47.show_1x("  SPY travel: same rule", sres, sdays)
    g6 = cs.g6(name, res)
    print("\n==== gates")
    b48.verdict(name, line, ctl, sline[0.01][0]["total_pct"] > 0, g6, plain)
    print("\n==== last 15 trades of the chosen version")
    for d in sorted(tr)[-15:]:
        t = tr[d]
        print("  %s short entry %.2f stop %.2f target %.2f exit %.2f (%s) %+.2f%%"
              % (d, t["entry"], t["stop"], t["tgt"], t["exit"], t["how"], -(t["exit"] / t["entry"] - 1) * 100))


if __name__ == "__main__":
    main()
