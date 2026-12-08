"""Strategy batch 66: the M strategy, part 2: the retest entry and RSI divergence. Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close on 8 Dec 2026 at Jose's
request (a worldwide sweep he relayed: Japan's modori-uri "sell the return", Germany's three entries with
the retest rated highest probability, RSI divergence at the second peak; all Reported, sources not read).

The M itself is exactly batch 64's (run_batch64.py docstring: P1, B0, Jose's neck rule, drop D, chop of at
least 30 minutes, second-peak touch within 0.05% of P1, breakout close above P1 + 0.40% ends the day), now
on tf-minute bars, tf in {5, 15}. On 15-minute bars: P1 starts 09:45 to 13:45, entry bars start 10:30 to
15:00, chop at least 2 bars. EXECUTION IS ON 1-MINUTE BARS for both (Germany's "enter on the smaller time
frame"): entry at the 1-minute open at the start of the next tf bar; stop first if stop and target are
touched in one minute; a minute opening beyond the stop exits at its open; out at the 15:55 minute's open.

ENTRIES (short):
  E2 confirmed (batch 64's): two red tf bars in a row, the first 0-2 bars after peak2's bar, the second
     closing below P1. Stop max(P1, peak2) x (1 + 0.10%), target neck + 1 cent. E2F the overshoot version.
  E4 retest ("modori-uri", NEW): after the touch, the first tf close below the frozen neck is the break.
     Then the first later bar whose high comes back to within 0.05% of the neck (or above it) and that
     closes below the neck is the retest: short at the next open. Stop: max(P1, peak2) x (1 + 0.10%) (all
     three markets: just above the second high). Target: neck - (P1 - neck) (measured move). No trade if,
     before the retest, any tf bar closes above the midpoint (P1 + neck) / 2 (the M failed) or the low
     reaches the target (the move happened without us). One shot a day.
  Every entry: skip if (entry - target) < (stop - entry) (Germany's CRV of at least 1).
FILTER R, RSI divergence (Japan): RSI(14), Wilder, on tf closes carried over from the previous session; the
  RSI at peak2's bar must be below the RSI at P1's bar. Filter A: none.
CANDIDATES AND CHOICE: group "retest" = E4 x tf {5, 15} x D {0.20, 0.30, 0.50%} x filter {A, R}; group
  "confirmed + RSI divergence" = {E2, E2F} x tf x D x filter R. For each group, the version with the
  highest t at 1 cent on 2016-2022 ONLY, with at least 40 trades in 2016-2022. 2023+ is never used to
  choose.
CONTROL (fixed after the batch 64-65 incident): for each trade, a random short on the same day at a random
  1-minute bar from the signal time to 15:00, with the same stop and target distances in %; 20 seeds, mean.
GATES: G1 t >= 3 at 1 cent; G2 2023+ positive with t >= 2; G3 beats the control and positive at 2 cents; G4
  SPY positive; G6 positive at 2x commission + 2 cents; G5 shuffle (100) for a D1 line (--g5).
Costs $0.0035 a share + 1 cent each side (also 2 cents), 1x the account, one trade a day per line.
Judgment notes written now: the retest often never comes on intraday QQQ, so trades may be few; the
  15-minute version will have fewer Ms.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as cm  # noqa: E402
import cost_stress as cs  # noqa: E402
import index_engine as ie  # noqa: E402
import permutation_test as pt  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402
import run_batch64 as b64  # noqa: E402

TOUCH, BREAK, PAD = 0.0005, 0.004, 0.001
E4_STOP = "peak2"  # batch 66 as run; batch 66b sets "retest" or "mid" (run_batch66b.py)
DROPS = (0.002, 0.003, 0.005)


def agg(bars, tf):
    t0, g = bars[0][0], {}
    for b in bars:
        k = (b[0] - t0) // (60 * tf)
        if k not in g:
            g[k] = [t0 + 60 * tf * k, b[1], b[2], b[3], b[4], b[5]]
        else:
            x = g[k]; x[2] = max(x[2], b[2]); x[3] = min(x[3], b[3]); x[4] = b[4]; x[5] += b[5]
    out, last = [], None
    for k in range(max(g) + 1):
        if k in g:
            last = g[k]; out.append(g[k])
        else:
            c = last[4]; out.append([t0 + 60 * tf * k, c, c, c, c, 0])
    return out


def rsi_series(closes, n=14):
    out = [None] * len(closes)
    if len(closes) <= n:
        return out
    gs = [max(closes[k] - closes[k - 1], 0) for k in range(1, n + 1)]
    ls = [max(closes[k - 1] - closes[k], 0) for k in range(1, n + 1)]
    ag, al = sum(gs) / n, sum(ls) / n
    out[n] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for k in range(n + 1, len(closes)):
        ch = closes[k] - closes[k - 1]
        ag = (ag * (n - 1) + max(ch, 0)) / n
        al = (al * (n - 1) + max(-ch, 0)) / n
        out[k] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def consts(tf):
    return {"p1a": 15 // tf, "p1b": 270 // tf - (1 if tf == 15 else 0), "ea": 60 // tf, "eb": 330 // tf,
            "chop": max(30 // tf, 2)}


def scan(b, D, style, tf, trace=None):
    """First signal of the day: dict(i, stop, tgt, p1k, pk2) or None. Execution is done by the caller.
    trace: optional list; the stages of the M are appended to it (used by the live shadow watcher only)."""
    ev = trace.append if trace is not None else (lambda _x: None)
    C = consts(tf)
    n = len(b)
    hi = [x[2] for x in b]
    dayhi, m = [], -1e18
    for x in hi:
        m = max(m, x); dayhi.append(m)
    p1k, armed, touch, fail_k, broke = None, False, None, None, None
    red = lambda y: y[4] < y[1]  # noqa: E731

    def sig(i, stop, tgt):
        e = i + 1
        if e >= n or not (C["ea"] <= e <= C["eb"]):
            return None
        px = b[e][1]
        if px >= stop or px <= tgt or (px - tgt) < (stop - px):
            return None
        return {"i": i, "stop": stop, "tgt": tgt, "p1k": p1k, "pk2": pk2}

    for i in range(n):
        x = b[i]
        k = i - 2
        if not armed and C["p1a"] <= k <= C["p1b"] and hi[k] >= dayhi[k] and hi[k + 1] < hi[k] and hi[k + 2] < hi[k]:
            p1k, P1, B0, fail_k, broke = k, hi[k], b64.base_b0(b, k), None, None
            neck = min(y[3] for y in b[k + 1:i + 1])
            touch = None
            if neck <= B0:
                p1k = None
                continue
            armed = (P1 - neck) >= D * P1
            ev((i, "P1", P1, neck))
            if armed:
                ev((i, "armed", P1, neck))
            continue
        if p1k is None:
            continue
        if not armed:
            if x[2] > P1:
                p1k = None
                continue
            neck = min(neck, x[3])
            if neck <= B0:
                p1k = None
                ev((i, "reset", P1, neck))
                continue
            armed = (P1 - neck) >= D * P1
            if armed:
                ev((i, "armed", P1, neck))
            continue
        if x[4] > P1 * (1 + BREAK):
            ev((i, "breakout", P1, neck))
            return None
        if touch is None:
            if x[2] >= P1 * (1 - TOUCH):
                if i - p1k < C["chop"]:
                    p1k, armed = None, False
                    continue
                touch, peak2, pk2 = i, x[2], i
                ev((i, "touch", P1, neck))
                continue
            neck = min(neck, x[3])
            if neck <= B0:
                p1k, armed = None, False
            continue
        if x[2] > peak2 and broke is None:
            peak2, pk2 = x[2], i
            fail_k = None
        if style == "E2":
            if pk2 <= i - 1 <= pk2 + 2 and red(b[i - 1]) and red(x) and x[4] < P1:
                s = sig(i, max(P1, peak2) * (1 + PAD), neck + 0.01)
                if s:
                    return s
        elif style == "E2F":
            if peak2 > P1 and fail_k is None and x[4] < P1:
                fail_k = i
            if fail_k is not None and i - 1 >= fail_k and red(b[i - 1]) and red(x) and x[4] < P1:
                s = sig(i, peak2 * (1 + PAD), neck + 0.01)
                if s:
                    return s
        elif style == "E4":
            tgt = neck - (P1 - neck)
            if broke is None:
                if x[4] < neck:
                    broke = i
                    ev((i, "break", P1, neck))
                continue
            if x[4] > (P1 + neck) / 2.0 or x[3] <= tgt:
                ev((i, "abort", P1, neck))
                return None
            if x[2] >= neck * (1 - TOUCH) and x[4] < neck:
                stop = {"peak2": max(P1, peak2) * (1 + PAD), "retest": x[2] * (1 + PAD),
                        "mid": (P1 + neck) / 2.0}[E4_STOP]
                return sig(i, stop, tgt)
    return None


def execute(bars1, d, t_entry, stop, tgt):
    t_exit = cm.ts_at(d, "15:55")
    e = next((k for k, x in enumerate(bars1) if x[0] >= t_entry), None)
    if e is None:
        return None
    px = bars1[e][1]
    if px >= stop or px <= tgt:
        return None
    for j in range(e, len(bars1)):
        x = bars1[j]
        if x[0] >= t_exit:
            return px, x[1], "time"
        if j > e and x[1] >= stop:
            return px, x[1], "stop"
        if x[2] >= stop:
            return px, stop, "stop"
        if x[3] <= tgt:
            return px, (min(x[1], tgt) if j > e else tgt), "target"
    return px, bars1[-1][4], "time"


def contexts(sym, tf):
    days, _prev = ie.load(sym)
    out, prev_closes = [], []
    for d, bars in days:
        bt = agg(bars, tf)
        if d not in cm.EARLY and len(bars) >= 300:
            closes = prev_closes[-30:] + [x[4] for x in bt]
            rs = rsi_series(closes)[len(prev_closes[-30:]):]
            out.append({"d": d, "bars": bars, "bt": bt, "rsi": rs})
        prev_closes = [x[4] for x in bt]
    return out, [d for d, _ in days], days


def collect(ctxs, D, style, tf, filt, mirror=False):
    res, tr = {}, {}
    for c in ctxs:
        bt = c["bt"]
        bars1 = c["bars"]
        if mirror:
            r = bt[0][1]
            bt = [[x[0], 2 * r - x[1], 2 * r - x[3], 2 * r - x[2], 2 * r - x[4], x[5]] for x in bt]
            bars1 = [(x[0], 2 * r - x[1], 2 * r - x[3], 2 * r - x[2], 2 * r - x[4], x[5]) for x in bars1]
        s = scan(bt, D, style, tf)
        if not s:
            continue
        if filt == "R":
            r1, r2 = c["rsi"][s["p1k"]], c["rsi"][s["pk2"]]
            if r1 is None or r2 is None:
                continue
            if mirror:
                r1, r2 = 100 - r1, 100 - r2
            if not (r2 < r1):
                continue
        t_entry = bt[s["i"]][0] + 60 * tf
        ex = execute(bars1, c["d"], t_entry, s["stop"], s["tgt"])
        if not ex:
            continue
        px, xx, how = ex
        if mirror:
            r = c["bt"][0][1]
            res[c["d"]] = [(2 * r - px, 2 * r - xx, 1.0)]
        else:
            res[c["d"]] = [(px, xx, -1.0)]
        tr[c["d"]] = {"entry": px, "exit": xx, "how": how, "stop": s["stop"], "tgt": s["tgt"], "t": t_entry}
    return res, tr


def control(ctxs, tr, alld, seeds=20):
    byd = {c["d"]: c for c in ctxs}
    tots, ts = [], []
    for s in range(seeds):
        rng = random.Random("b66-%d" % s)
        res = {}
        for d, t in tr.items():
            bars1 = byd[d]["bars"]
            t15 = cm.ts_at(d, "15:00")
            ks = [k for k, x in enumerate(bars1) if t["t"] <= x[0] <= t15]
            if not ks:
                continue
            k = rng.choice(ks)
            px = bars1[k][1]
            sd, td = t["stop"] / t["entry"] - 1, 1 - t["tgt"] / t["entry"]
            ex = execute(bars1, d, bars1[k][0], px * (1 + sd), px * (1 - td))
            if ex:
                res[d] = [(ex[0], ex[1], -1.0)]
        f = b64.qstats(res, alld)[0]
        tots.append(f["total_pct"]); ts.append(f["t"])
    mt, mtt = sum(tots) / seeds, sum(ts) / seeds
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random shorts at/after the signal", seeds, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


GROUPS = (("retest (modori-uri)", [("E4", f) for f in ("A", "R")]),
          ("confirmed + RSI divergence", [("E2", "R"), ("E2F", "R")]))


def main():
    C = {tf: contexts("QQQ", tf) for tf in (5, 15)}
    alld = C[5][1]
    print("==== QQQ %s to %s, %d days" % (alld[0], alld[-1], len(alld)))
    print("\n==== all versions, 2016-2022 only (the choosing period), 1 cent")
    cand = {}
    for gname, items in GROUPS:
        for st, f in items:
            for tf in (5, 15):
                for D in DROPS:
                    res, tr = collect(C[tf][0], D, st, tf, f)
                    n_a = sum(1 for d in res if d.year < 2023)
                    sa = b64.qstats(res, alld)[2]
                    cand[(gname, st, f, tf, D)] = (res, tr, n_a, sa)
                    print("  %-28s %-4s filter %s %2d-min drop %.2f%% | trades 2016-22 %4d | total %+6.1f%% t %5.2f"
                          % (gname, st, f, tf, D * 100, n_a, sa.get("total_pct", 0.0), sa.get("t", 0.0)))
    out = []
    S = {}
    for gname, _items in GROUPS:
        ok = [(k, v) for k, v in cand.items() if k[0] == gname and v[2] >= 40 and v[3]]
        if not ok:
            print("\n  group %s: no version with 40+ trades in 2016-2022" % gname)
            continue
        k, (res, tr, _n, _sa) = max(ok, key=lambda kv: kv[1][3]["t"])
        _g, st, f, tf, D = k
        name = "M %s: %s filter %s %d-min drop %.2f%%" % (gname, st, f, tf, D * 100)
        print("\n-- chosen: %s" % name)
        line = b47.show_1x(name, res, alld)
        ctl = control(C[tf][0], tr, alld)
        mres, _mt = collect(C[tf][0], D, st, tf, f, mirror=True)
        b47.show_1x("  info: mirror W long", mres, alld)
        n = max(len(tr), 1)
        print("  target first %.0f%%; stop %.0f%%; out at 15:55 %.0f%%"
              % tuple(sum(1 for t in tr.values() if t["how"] == h) / n * 100 for h in ("target", "stop", "time")))
        if tf not in S:
            S[tf] = contexts("SPY", tf)
        sres, _st = collect(S[tf][0], D, st, tf, f)
        sline = b47.show_1x("  SPY travel: same rule", sres, S[tf][1])
        g6 = cs.g6(name, res)
        out.append((name, line, ctl, sline[0.01][0]["total_pct"] > 0, g6))
    print("\n==== gates (G5 by --g5)")
    for name, line, ctl, travel, g6 in out:
        b48.verdict(name, line, ctl, travel, g6)


def g5(st, f, tf, D, n=100):
    ctxs, alld, days = contexts("QQQ", tf)
    keep = {c["d"]: c for c in ctxs}
    mean = lambda res: sum(ie.day_return(v, b47.COMM, 0.01) for v in res.values()) / len(alld)  # noqa: E731
    r0 = mean(collect(ctxs, D, st, tf, f)[0])
    null = []
    for s in range(n):
        rng = random.Random("b66g5-%d" % s)
        sh = []
        for d, bars in days:
            if d not in keep:
                continue
            b1 = pt.shuffle_tuples(bars, rng)
            c = dict(keep[d]); c["bars"] = b1; c["bt"] = agg(b1, tf)
            c["rsi"] = rsi_series([x[4] for x in c["bt"]]); sh.append(c)
        null.append(mean(collect(sh, D, st, tf, f)[0]))
    p = pt.p_value(r0, null)
    print("  G5 %s %s %d-min drop %.2f%%: p %.3f over %d shuffles -> %s" % (st, f, tf, D * 100, p, n, "pass" if p <= 0.05 else "FAIL"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--g5":
        g5(sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5]))
    else:
        main()
