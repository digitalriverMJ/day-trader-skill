"""Batch 79: ORC-1 Opening Reverse Counter-trade (Jose's idea, 9 Dec 2026 about 13:20 NY).

Jose's words, in short: the day starts with a massive buy or sell; the first move overshoots; then
it swings back and starts chopping, "correcting the price for an unrealistic price where the market
started". Wait for the first massive move, then for 1, 2, 3 candles the other way; if momentum
kicks in, trade the counter move (short after a huge opening buy, buy after a huge opening sell);
get out as soon as 1, 2, 3 candles go against us.

Already tested and close, not the same: batch 44 faded a sharp FIRST HOUR from 10:30 to the close
(lost: sharp first hours tend to continue); batch 4 followed the opening drive; batch 1 gap fades.
ORC-1 enters earlier, on counter candles, stops at the drive's extreme and rides only the counter
move.

Rules, fixed before the first run (this file is committed before it is run):
  Data        QQQ 1-minute bars 2016-2026 (SPY for G4 travel), regular hours, early-close days
              skipped; 5-minute candles built from them (bar 0 starts 09:30).
  First move  The first time a 5-minute candle (starting 09:30 to 10:25) reaches D away from the
              day's open (high for up, low for down) sets the direction. D in {0.35%, 0.50%, 0.75%}.
              The drive's extreme is the highest high (up) or lowest low (down) since the open, and
              must have been made by a candle starting at or before 10:25.
  Turn        At the close of a 5-minute candle starting 09:40 to 11:25: the last N candles (N in
              {2, 3}) all closed against the drive (red after an up drive, green after a down
              drive), all came after the extreme's candle, and none made a new extreme.
              Volume variant "vol": those N candles' average volume is at least the 20-day average
              of the same time slots ("momentum kicking in"); "any": no volume test.
  Entry       Opposite the drive (short after an up drive, long after a down drive), at the open
              of the next 1-minute bar (the next 5-minute candle's open). One trade a day: the
              first turn only.
  Stop        0.05% beyond the drive's extreme (above it for a short, below for a long).
  Target      T in {half: halfway from the extreme back to the day's open; vwap: the day's VWAP
              at the signal candle's close; open: the day's open}. If the entry is already at or
              past the target, no trade that day.
  Quick exit  Q in {q2: exit at the next 1-minute open after 2 completed 5-minute candles in a
              row closed against us; none}.
  Time        Out at 15:55 at the latest. Stop first if a 1-minute bar touches both; a stop gap
              fills at the bar's open.
  Size        1x the account (research engine), costs $0.0035 a share + 1 cent each side (also
              2 cents); G6: 2x commission + 2 cents.
  Choosing    The version with the best t on 2016-2022 only (at least 40 trades there); 2023+ is
              the holdout. Control: same days, same side, entries at random minutes between the
              signal and 11:30 with the same stop and target distances and the same quick exit,
              mean of 20 seeds. Gates G1-G4, G6 and verdicts D1/D2/D3 as in batch 48.
  Info only   The chosen version split by direction (short after up drives, long after down
              drives), and its last 15 trades.
"""
import bisect
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402
import run_batch65 as b65  # noqa: E402

PAD = 0.0005
DRIVE_LAST = 11   # 5-minute candle starting 10:25
TURN_FIRST, TURN_LAST = 2, 23   # candles starting 09:40 .. 11:25
ENTRY_END = "11:30"
SEEDS = 20


def contexts(sym):
    days, _prev = ie.load(sym)
    out, slot = [], {}
    for d, bars in days:
        if d in cm.EARLY or len(bars) < 300:
            continue
        b5 = b64.five_min(bars)
        norms = [(sum(slot[i]) / len(slot[i]) if len(slot.get(i, [])) >= 10 else None) for i in range(len(b5))]
        vw, pv, vv = [], 0.0, 0.0
        for x in b5:
            pv += (x[2] + x[3] + x[4]) / 3 * x[5]
            vv += x[5]
            vw.append(pv / vv if vv else x[4])
        out.append({"d": d, "bars": bars, "b5": b5, "norm": norms, "vwap": vw,
                    "ts1": [x[0] for x in bars], "ek": b65.exit_index(bars, d, 1)})
        for i, x in enumerate(b5):
            slot[i] = (slot.get(i, []) + [x[5]])[-20:]
    return out, [d for d, _ in days if d not in cm.EARLY]


def signal(c, D, N, vol):
    b5 = c["b5"]
    o = b5[0][1]
    side = None
    for i in range(DRIVE_LAST + 1):
        if b5[i][2] >= o * (1 + D):
            side = 1
            break
        if b5[i][3] <= o * (1 - D):
            side = -1
            break
    if side is None:
        return None
    for i in range(TURN_FIRST, TURN_LAST + 1):
        if side == 1:
            xi = max(range(i + 1), key=lambda k: (b5[k][2], -k))
            ext = b5[xi][2]
        else:
            xi = min(range(i + 1), key=lambda k: (b5[k][3], k))
            ext = b5[xi][3]
        if xi > DRIVE_LAST or i - N + 1 <= xi:
            continue
        last = b5[i - N + 1:i + 1]
        against = all((x[4] < x[1]) if side == 1 else (x[4] > x[1]) for x in last)
        if not against:
            continue
        if vol:
            ns = c["norm"][i - N + 1:i + 1]
            if any(n is None for n in ns) or sum(x[5] for x in last) < sum(ns):
                continue
        return {"i": i, "side": side, "ext": ext, "o": o, "vwap": c["vwap"][i]}
    return None


def manage(c, j0, px, tside, stop, tgt, q):
    """tside: +1 long, -1 short. Returns (exit price, how)."""
    bars, ek, t0 = c["bars"], c["ek"], c["bars"][0][0]
    b5 = c["b5"]
    k0 = (bars[j0][0] - t0) // 300
    for j in range(j0, min(ek, len(bars))):
        o, h, lo = bars[j][1], bars[j][2], bars[j][3]
        if tside == -1:
            if h >= stop:
                return (max(o, stop), "stop")
            if lo <= tgt:
                return (min(o, tgt) if o < tgt else tgt, "target")
        else:
            if lo <= stop:
                return (min(o, stop), "stop")
            if h >= tgt:
                return (max(o, tgt) if o > tgt else tgt, "target")
        if q == "q2" and j + 1 < len(bars):
            k = (bars[j][0] - t0) // 300
            if (bars[j + 1][0] - t0) // 300 != k and k - 1 >= k0:
                a, b = b5[k - 1], b5[k]
                bad = all((x[4] > x[1]) if tside == -1 else (x[4] < x[1]) for x in (a, b))
                if bad and j + 1 < ek:
                    return (bars[j + 1][1], "quick")
    j = min(ek, len(bars)) - 1
    return (bars[min(ek, len(bars) - 1)][1] if ek < len(bars) else bars[j][4], "time")


def trade(c, D, N, vol, T, q):
    s = signal(c, D, N, vol)
    if not s:
        return None
    bars, ts1 = c["bars"], c["ts1"]
    t_entry = bars[0][0] + 300 * (s["i"] + 1)
    j0 = bisect.bisect_left(ts1, t_entry)
    if j0 >= c["ek"]:
        return None
    px = bars[j0][1]
    tside = -s["side"]
    stop = s["ext"] * (1 + PAD) if tside == -1 else s["ext"] * (1 - PAD)
    tgt = {"half": s["ext"] - 0.5 * (s["ext"] - s["o"]), "vwap": s["vwap"], "open": s["o"]}[T]
    if (tside == -1 and (px <= tgt or px >= stop)) or (tside == 1 and (px >= tgt or px <= stop)):
        return None
    xx, how = manage(c, j0, px, tside, stop, tgt, q)
    return {"entry": px, "exit": xx, "side": tside, "stop": stop, "tgt": tgt, "how": how, "j0": j0,
            "t": t_entry, "q": q, "d": c["d"]}


def collect(C, *args):
    res, tr = {}, {}
    for c in C:
        t = trade(c, *args)
        if t:
            res[c["d"]] = [(t["entry"], t["exit"], float(t["side"]))]
            tr[c["d"]] = t
    return res, tr


def control(C, tr, alld, tag):
    byd = {c["d"]: c for c in C}
    tots, ts = [], []
    for s in range(SEEDS):
        rng = random.Random("b79-%s-%d" % (tag, s))
        res = {}
        for d, t in tr.items():
            c = byd[d]
            a = t["j0"]
            z = min(bisect.bisect_left(c["ts1"], cm.ts_at(d, ENTRY_END)), c["ek"])
            if a >= z:
                continue
            k = rng.randrange(a, z)
            px = c["bars"][k][1]
            sd, td = t["stop"] / t["entry"] - 1, t["tgt"] / t["entry"] - 1
            xx, _h = manage(c, k, px, t["side"], px * (1 + sd), px * (1 + td), t["q"])
            res[d] = [(px, xx, float(t["side"]))]
        f = b64.qstats(res, alld)[0]
        tots.append(f.get("total_pct", 0.0)); ts.append(f.get("t", 0.0))
    mt, mtt = sum(tots) / SEEDS, sum(ts) / SEEDS
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random entries, same side and distances", SEEDS, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def main():
    C, alld = contexts("QQQ")
    S, sdays = contexts("SPY")
    print("==== ORC-1 Opening Reverse Counter-trade: QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    versions = [(D, N, vol, T, q) for D in (0.0035, 0.005, 0.0075) for N in (2, 3) for vol in (False, True)
                for T in ("half", "vwap", "open") for q in ("q2", "none")]
    print("\n==== all %d versions, 2016-2022 only (the choosing period), 1 cent" % len(versions))
    best = None
    for v in versions:
        res, tr = collect(C, *v)
        n_a = sum(1 for d in res if d.year < 2023)
        sa = b64.qstats(res, alld)[2]
        label = "D %.2f%% N %d %s T %s Q %s" % (v[0] * 100, v[1], "vol" if v[2] else "any", v[3], v[4])
        print("  %-40s | trades 2016-22 %4d (all %4d) | total %+6.1f%% t %5.2f"
              % (label, n_a, len(res), sa.get("total_pct", 0.0), sa.get("t", 0.0)))
        if n_a >= 40 and sa and (best is None or sa["t"] > best[1]):
            best = (v, sa["t"], label, res, tr)
    if best is None:
        print("no version with 40+ trades in 2016-2022")
        return
    v, t_a, label, res, tr = best
    name = "ORC-1 " + label
    print("\n-- chosen: %s (2016-22 t %.2f)" % (name, t_a))
    line = b47.show_1x(name, res, alld)
    ctl = control(C, tr, alld, "orc1")
    n = max(len(tr), 1)
    print("  exits: target %.0f%% | stop %.0f%% | quick %.0f%% | 15:55 %.0f%%"
          % tuple(sum(1 for t in tr.values() if t["how"] == h) / n * 100 for h in ("target", "stop", "quick", "time")))
    for sd, lab in ((-1, "shorts after up drives"), (1, "longs after down drives")):
        sub = {d: r for d, r in res.items() if tr[d]["side"] == sd}
        b47.show_1x("  info: %s" % lab, sub, alld)
    sres, _s = collect(S, *v)
    sline = b47.show_1x("  SPY travel: same rule", sres, sdays)
    g6 = cs.g6(name, res)
    print("\n==== gates")
    b48.verdict(name, line, ctl, sline[0.01][0]["total_pct"] > 0, g6)
    print("\n==== last 15 trades of the chosen version")
    for d in sorted(tr)[-15:]:
        t = tr[d]
        print("  %s %-5s entry %.2f stop %.2f target %.2f exit %.2f (%s) %+.2f%%"
              % (d, "short" if t["side"] == -1 else "long", t["entry"], t["stop"], t["tgt"], t["exit"], t["how"],
                 t["side"] * (t["exit"] / t["entry"] - 1) * 100))


if __name__ == "__main__":
    main()
