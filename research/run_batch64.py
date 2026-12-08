"""Strategy batch 64: the M strategy (Jose's M-top short, S22), three entry points. Research only.
RULES WRITTEN AND COMMITTED BEFORE THE FIRST RUN OF THIS BATCH. Run after the close on 8 Dec 2026, so the
shuffle test (G5) may run (python3 run_batch64.py --g5 for the chosen lines).

Jose, 8 Dec 2026: "Come up with about 3 strategies for the M shorting strategy... 3 different entry points
and pick the best 3 in history". Base rules: research/scout/S22_M_TOP_RULES.md (committed before this
file). The shape and the neck and second-peak rules are Jose's (from his charts); every number is
Judgment, set now, before any result.

Data: QQQ (and SPY for the travel test) 1-minute SIP bars 2016-2026, rebuilt into 5-minute bars (bar k
starts 09:30 + 5k). Early-close days skipped. Costs $0.0035 a share + 1 cent each side (also 2 cents),
1x the account per trade, one trade a day per line.

THE M (shared by every entry), signals read at a 5-minute bar's close:
  P1: a bar k (start 09:45 to 14:00) whose high is the day's high so far, confirmed when bars k+1 and k+2
      both have lower highs (known at k+2's close). Before the drop is reached, a higher confirmed day-high
      peak replaces P1, and any bar trading above P1 cancels it until a new P1 is confirmed.
  B0: the start of the rally into P1 = the lowest low from the last swing high before P1 (a high above the
      two bars each side) up to P1; with no earlier swing high, the lowest low from the open to P1.
  Neck: the lowest low after P1. Jose's neck rule: if the neck goes to or below B0, it is not an M (reset).
  Drop: the M is armed once P1 - neck >= D x P1. D in {0.20%, 0.30%, 0.50%}.
  Second peak: once armed, the first bar whose high reaches P1 x (1 - 0.05%). If that comes less than 6
      bars (30 minutes) after P1, it is no M (reset). At that touch the neck is frozen (lowest low between
      the peaks). Peak2 = the highest high since the touch.
  Breakout: once armed, any 5-minute close above P1 x (1 + 0.40%) ends the day (no trade).
THE THREE ENTRY POINTS (short at the NEXT bar's open; that entry bar must start 10:30 to 15:00):
  E1 early (touch): at the close of the touch bar. Stop max(P1, its high) x (1 + 0.10%), target neck + 1c.
      One shot: if that signal cannot be taken, no E1 trade that day.
  E2 confirmed ("a sell and a sell"): two red 5-minute bars in a row (close < open), the first one 0 to 2
      bars after peak2's bar, the second closing below P1. Stop max(P1, peak2) x (1 + 0.10%), target neck
      + 1c. E2F (the M-F variant, also in group 2): peak2 must be above P1 (an overshoot); after the first
      close back below P1 (reset if a higher high follows), the first two red bars in a row with the second
      closing below P1. Stop peak2 x (1 + 0.10%), target neck + 1c.
  E3 late (neck break): after the touch, the first 5-minute close below the frozen neck. Stop halfway
      between the neck and P1, target neck - (P1 - neck) (the classic measured move). One shot.
  Every entry: skip if (entry - target) < (stop - entry), or the entry is already past the stop or target.
  Exit: stop first if both are touched in one bar; a bar opening beyond the stop exits at its open; target
  fills at the target (or the open if better); otherwise out at the open of the 15:55 bar.
FILTERS (from our history, S22 file): A none; B price at the signal close inside Card 2's noise band
  (range day, Card 2 flat); C volume of peak2's bar and its neighbours (known so far) below P1's three
  bars; D not a Card 46 armed day (NR4, NR7 or inside day); E = B + C + D.
SELECTION ("pick the best 3"): for each entry group (E1; E2 and E2F; E3) the version (entry x D x filter)
  with the highest t at 1 cent on 2016-2022 ONLY, with at least 50 trades in 2016-2022. The three chosen
  lines are then judged on everything, including 2023+ (never used to choose) and SPY.
GATES (as always): G1 t >= 3 at 1 cent over 2016-2026; G2 2023+ positive with t >= 2; G3 beats its
  control (random shorts: same days, same stop and target distances in %, entry bar drawn at random
  10:30-15:00, 20 seeds, mean) and positive at 2 cents; G4 same line positive on SPY; G6 positive at 2x
  commission + 2 cents; G5 shuffle test, 100 shuffles, p <= 0.05 (--g5). D1 all pass; D2 positive but
  misses a gate; D3 not positive or not above the control.
INFORMATION (no gate): the chosen E2 line without Jose's neck rule; each chosen line's mirror (the W
  double-bottom long, same rules on the day reflected around its open); Card 2 plain; Jose's "history
  book" of every E2 M (D 0.20%, no filter) by shape, 2016-2022 and 2023+ separately; M-P probability
  filter (S22 file): logistic regression on 5 inputs fitted on 2016-2022 E2 trades only (needs >= 150),
  trade when p x reward - (1 - p) x risk > round-trip cost; passes only if it beats plain E2 on 2023+.
Judgment notes written now: the selection among 15-30 versions per group flatters 2016-2022, so 2023+
and G5 carry the weight; short rules fight QQQ's upward day-session drift.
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
import permutation_test as pt  # noqa: E402
import run_batch47 as b47  # noqa: E402
import run_batch48 as b48  # noqa: E402

P1_FIRST, P1_LAST = 3, 54
E_FIRST, E_LAST, EXIT_K = 12, 66, 77
TOUCH, BREAK, PAD, CHOP = 0.0005, 0.004, 0.001, 6
DROPS = (0.002, 0.003, 0.005)
STYLES = ("E1", "E2", "E2F", "E3")
FILTERS = ("A", "B", "C", "D", "E")
GROUPS = (("early (touch)", ("E1",)), ("confirmed (two red)", ("E2", "E2F")), ("late (neck break)", ("E3",)))
RT_COST = 2 * (b47.COMM + 0.01)


def five_min(bars):
    t0, g = bars[0][0], {}
    for b in bars:
        k = (b[0] - t0) // 300
        if k not in g:
            g[k] = [t0 + 300 * k, b[1], b[2], b[3], b[4], b[5]]
        else:
            x = g[k]; x[2] = max(x[2], b[2]); x[3] = min(x[3], b[3]); x[4] = b[4]; x[5] += b[5]
    out, last = [], None
    for k in range(max(g) + 1):
        if k in g:
            last = g[k]; out.append(g[k])
        else:
            c = last[4]; out.append([t0 + 300 * k, c, c, c, c, 0])
    return out


def reflect(b5):
    r = b5[0][1]
    return [[x[0], 2 * r - x[1], 2 * r - x[3], 2 * r - x[2], 2 * r - x[4], x[5]] for x in b5]


def base_b0(b, k):
    hi = [x[2] for x in b]
    for s in range(k - 1, 1, -1):
        if s + 2 < len(b) and hi[s] > max(hi[s - 2], hi[s - 1], hi[s + 1], hi[s + 2]):
            return min(x[3] for x in b[s:k + 1])
    return min(x[3] for x in b[:k + 1])


def simulate(b, e, stop, tgt):
    n = len(b)
    for j in range(e, n):
        if j >= EXIT_K:
            return b[j][1], "time"
        o, h, lo = b[j][1], b[j][2], b[j][3]
        if o >= stop:
            return o, "stop"
        if h >= stop:
            return stop, "stop"
        if lo <= tgt:
            return min(o, tgt), "target"
    return b[-1][4], "time"


def scan(b, D, style, neck_rule=True):
    """First tradable M signal of the day for one entry style, as a dict, or None."""
    n = len(b)
    hi = [x[2] for x in b]
    dayhi, m = [], -1e18
    for x in hi:
        m = max(m, x); dayhi.append(m)
    p1k = None
    armed = False
    touch = None

    def vol(a, z):
        return sum(x[5] for x in b[max(a, 0):z + 1])

    def trade(i, stop, tgt, P1, B0, neck, pk2, peak2):
        e = i + 1
        if e >= n or not (E_FIRST <= e <= E_LAST):
            return None
        px = b[e][1]
        if px >= stop or px <= tgt or (px - tgt) < (stop - px):
            return None
        ex, how = simulate(b, e, stop, tgt)
        v1 = vol(p1k - 1, p1k + 1)
        feats = {"tod": i, "rally": (P1 - B0) / P1, "dip": (P1 - neck) / max(P1 - B0, 1e-9),
                 "chop": ((touch if touch is not None else i) - p1k) * 5, "over": peak2 / P1 - 1,
                 "volr": vol(pk2 - 1, min(pk2 + 1, i)) / v1 if v1 > 0 else 1.0,
                 "rng": (max(hi[:i + 1]) - min(x[3] for x in b[:i + 1])) / b[0][1]}
        return {"i": i, "entry": px, "exit": ex, "how": how, "stop": stop, "tgt": tgt, "f": feats}

    fail_k = None
    for i in range(n):
        if i >= EXIT_K:
            break
        x = b[i]
        k = i - 2
        if not armed and P1_FIRST <= k <= P1_LAST and hi[k] >= dayhi[k] and hi[k + 1] < hi[k] and hi[k + 2] < hi[k]:
            p1k, P1, B0, fail_k = k, hi[k], base_b0(b, k), None
            neck = min(y[3] for y in b[k + 1:i + 1])
            touch = None
            if neck_rule and neck <= B0:
                p1k = None
                continue
            armed = (P1 - neck) >= D * P1
            continue
        if p1k is None:
            continue
        if not armed:
            if x[2] > P1:
                p1k = None
                continue
            neck = min(neck, x[3])
            if neck_rule and neck <= B0:
                p1k = None
                continue
            armed = (P1 - neck) >= D * P1
            continue
        if x[4] > P1 * (1 + BREAK):
            return None
        if touch is None:
            if x[2] >= P1 * (1 - TOUCH):
                if i - p1k < CHOP:
                    p1k, armed = None, False
                    continue
                touch, peak2, pk2 = i, x[2], i
                if style == "E1":
                    return trade(i, max(P1, x[2]) * (1 + PAD), neck + 0.01, P1, B0, neck, pk2, peak2)
                continue
            neck = min(neck, x[3])
            if neck_rule and neck <= B0:
                p1k, armed = None, False
            continue
        if x[2] > peak2:
            peak2, pk2 = x[2], i
            fail_k = None
        red = lambda y: y[4] < y[1]  # noqa: E731
        if style == "E2":
            if i - 1 >= pk2 and i - 1 <= pk2 + 2 and red(b[i - 1]) and red(x) and x[4] < P1:
                t = trade(i, max(P1, peak2) * (1 + PAD), neck + 0.01, P1, B0, neck, pk2, peak2)
                if t:
                    return t
        elif style == "E2F":
            if peak2 > P1 and fail_k is None and x[4] < P1:
                fail_k = i
            if fail_k is not None and i - 1 >= fail_k and red(b[i - 1]) and red(x) and x[4] < P1:
                t = trade(i, peak2 * (1 + PAD), neck + 0.01, P1, B0, neck, pk2, peak2)
                if t:
                    return t
        elif style == "E3":
            if x[4] < neck:
                return trade(i, (P1 + neck) / 2.0, neck - (P1 - neck), P1, B0, neck, pk2, peak2)
    return None


def contexts(sym):
    days, prev = ie.load(sym)
    daily = b47.daily_rows(sym)
    drow = {r[0]: i for i, r in enumerate(daily)}
    nr = b47.nr_gate(daily)
    hist, out = [], []
    for d, bars in days:
        ds = d.isoformat()
        o, t0 = bars[0][1], bars[0][0]
        moves = {}
        for x in bars:
            moves[(x[0] - t0) // 60 + 1] = abs(x[4] / o - 1)
        if d not in cm.EARLY and len(bars) >= 300:
            sig = {}
            if len(hist) >= 14:
                for mm in range(5, 391, 5):
                    vals = [h[mm] for h in hist[-14:] if mm in h]
                    if len(vals) >= 10:
                        sig[mm] = sum(vals) / len(vals)
            ir = drow.get(ds)
            avg10, armed = None, None
            if ir is not None and ir >= 10:
                avg10 = sum((daily[j][2] - daily[j][3]) / daily[j][4] for j in range(ir - 10, ir)) / 10
                armed = nr(ir)
            out.append({"d": d, "b5": five_min(bars), "sig": sig, "pc": prev.get(ds), "avg10": avg10, "nr": armed})
        hist.append(moves)
    return out, days, prev


def band_ok(ctx, i):
    pc = ctx["pc"]
    if pc is None:
        return False
    b = ctx["b5"]
    o = b[0][1]
    p = pc[0] - pc[1]
    up, lo = max(o, p), min(o, p)
    s = ctx["sig"].get((i + 1) * 5)
    if s is None:
        return False
    return lo * (1 - s) <= b[i][4] <= up * (1 + s)


def filt_ok(ctx, t, f):
    okb = band_ok(ctx, t["i"])
    okc = t["f"]["volr"] < 1.0
    okd = ctx["nr"] is False
    return {"A": True, "B": okb, "C": okc, "D": okd, "E": okb and okc and okd}[f]


def collect(ctxs, D, style, f, neck_rule=True, mirror=False):
    res, tr = {}, {}
    for c in ctxs:
        b = reflect(c["b5"]) if mirror else c["b5"]
        t = scan(b, D, style, neck_rule)
        if not t or not filt_ok(c, t, f):
            continue
        if mirror:
            r = c["b5"][0][1]
            res[c["d"]] = [(2 * r - t["entry"], 2 * r - t["exit"], 1.0)]
        else:
            res[c["d"]] = [(t["entry"], t["exit"], -1.0)]
        tr[c["d"]] = t
    return res, tr


def qstats(res, alld, slip=0.01):
    per = {d: ie.day_return(v, b47.COMM, slip) for d, v in res.items()}
    a = [d for d in alld if d.year < 2023]
    bb = [d for d in alld if d.year >= 2023]
    return (ie.stats([per.get(d, 0.0) for d in alld], alld), ie.stats([per.get(d, 0.0) for d in bb], bb),
            ie.stats([per.get(d, 0.0) for d in a], a))


def random_control(ctxs, tr, alld, seeds=20):
    byd = {c["d"]: c for c in ctxs}
    tots, ts = [], []
    for s in range(seeds):
        rng = random.Random("b64-%d" % s)
        res = {}
        for d, t in tr.items():
            b = byd[d]["b5"]
            e = rng.randint(E_FIRST, min(E_LAST, len(b) - 1))
            px = b[e][1]
            sd, td = t["stop"] / t["entry"] - 1, 1 - t["tgt"] / t["entry"]
            ex, _h = simulate(b, e, px * (1 + sd), px * (1 - td))
            res[d] = [(px, ex, -1.0)]
        f = qstats(res, alld)[0]
        tots.append(f["total_pct"]); ts.append(f["t"])
    mt, mtt = sum(tots) / seeds, sum(ts) / seeds
    print("  %-50s 1 c | mean of %d seeds: total %+7.1f%% t %5.2f" % ("  control: random shorts, same days and distances", seeds, mt, mtt))
    return {0.01: ({"total_pct": mt, "t": mtt}, None, None)}


def history_book(tr):
    """Jose's M history book: E2 Ms (D 0.20%, no filter) by shape, 2016-2022 and 2023+ apart."""
    def net_bp(t):
        return ((t["entry"] - t["exit"]) - RT_COST) / t["entry"] * 1e4
    cuts = [("dip (share of the first rally)", "dip", [(0, .382, "shallow <38%"), (.382, .618, "middle 38-62%"), (.618, 9, "deep >62%")]),
            ("chop before the second peak", "chop", [(0, 61, "30-60 min"), (61, 121, "1-2 hours"), (121, 999, "over 2 hours")]),
            ("second peak vs the first", "over", [(-1, 0, "matched, below P1"), (0, .002, "above by 0-0.2%"), (.002, 1, "above by 0.2-0.4%")]),
            ("time of the signal", "tod", [(0, 30, "before 12:00"), (30, 54, "12:00-14:00"), (54, 99, "after 14:00")]),
            ("volume at peak 2 vs peak 1", "volr", [(0, 1, "weaker (lower)"), (1, 99, "stronger (higher)")])]
    print("\n==== Jose's M history book (E2 'a sell and a sell', drop 0.20%, no filter, QQQ, net of 1 cent costs)")
    print("  %-34s %-20s | %-26s | %-26s" % ("shape", "bucket", "2016-2022: n, target first, avg", "2023+: n, target first, avg"))
    for title, key, bk in cuts:
        for lo, hi_, lab in bk:
            row = []
            for per in ((2016, 2022), (2023, 2026)):
                xs = [t for d, t in tr.items() if per[0] <= d.year <= per[1] and lo <= t["f"][key] < hi_]
                if xs:
                    w = sum(1 for t in xs if t["how"] == "target") / len(xs) * 100
                    row.append("%4d, %3.0f%%, %+6.1f bp" % (len(xs), w, sum(net_bp(t) for t in xs) / len(xs)))
                else:
                    row.append("   0")
            print("  %-34s %-20s | %-26s | %-26s" % (title, lab, row[0], row[1]))
            title = ""
    allx = list(tr.values())
    print("  all E2 Ms: %d, target first %.0f%%, stop %.0f%%, out at 15:55 %.0f%%"
          % (len(allx), *(sum(1 for t in allx if t["how"] == h) / max(len(allx), 1) * 100 for h in ("target", "stop", "time"))))


FEATS = ("tod", "dip", "over", "volr", "rngr")


def mp_filter(ctxs, tr, alld):
    byd = {c["d"]: c for c in ctxs}
    rows = []
    for d, t in tr.items():
        a10 = byd[d]["avg10"]
        if not a10:
            continue
        f = dict(t["f"]); f["rngr"] = f["rng"] / a10
        rows.append((d, t, [f[k] for k in FEATS], 1.0 if t["how"] == "target" else 0.0))
    train = [r for r in rows if r[0].year < 2023]
    print("\n==== M-P probability filter (E2 line, fitted on 2016-2022 only): %d training Ms" % len(train))
    if len(train) < 150:
        print("  fewer than 150 Ms in 2016-2022: no model fitted (too few to learn from); see the history book")
        return None
    k = len(FEATS)
    mu = [sum(r[2][j] for r in train) / len(train) for j in range(k)]
    sd = [math.sqrt(sum((r[2][j] - mu[j]) ** 2 for r in train) / len(train)) or 1.0 for j in range(k)]
    z = lambda v: [1.0] + [(v[j] - mu[j]) / sd[j] for j in range(k)]  # noqa: E731
    import numpy as np
    X = np.array([z(r[2]) for r in train]); y = np.array([r[3] for r in train])
    w = np.zeros(k + 1)
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (p - y) + 0.1 * w
        H = (X.T * (p * (1 - p))) @ X + 0.1 * np.eye(k + 1)
        w -= np.linalg.solve(H, g)
    print("  weights (standardised): " + ", ".join("%s %+.2f" % (n_, v) for n_, v in zip(("const",) + FEATS, w)))
    res = {}
    for d, t, v, _y in rows:
        p = 1 / (1 + math.exp(-float(np.dot(w, z(v)))))
        rew, risk = t["entry"] - t["tgt"], t["stop"] - t["entry"]
        if p * rew - (1 - p) * risk > RT_COST:
            res[d] = [(t["entry"], t["exit"], -1.0)]
    return b47.show_1x("M-P: E2 traded only when the odds pay", res, alld)


def main_run():
    ctxs, days, prev = contexts("QQQ")
    alld = [d for d, _ in days]
    for c in ctxs:
        CTX[c["d"]] = c
    print("==== QQQ %s to %s, %d days, %d usable" % (alld[0], alld[-1], len(alld), len(ctxs)))
    cand = {}
    print("\n==== all versions, 2016-2022 only (the choosing period), 1 cent")
    for st in STYLES:
        for D in DROPS:
            base_res, base_tr = collect(ctxs, D, st, "A")
            for f in FILTERS:
                res = {d: v for d, v in base_res.items() if filt_ok(CTX[d], base_tr[d], f)}
                n_a = sum(1 for d in res if d.year < 2023)
                _f, _b, sa = qstats(res, alld)
                cand[(st, D, f)] = (res, {d: base_tr[d] for d in res}, n_a, sa)
                print("  %-4s drop %.2f%% filter %s | trades 2016-22 %4d | total %+6.1f%% t %5.2f"
                      % (st, D * 100, f, n_a, sa.get("total_pct", 0.0), sa.get("t", 0.0)))
    chosen = []
    for gname, sts in GROUPS:
        ok = [(k, v) for k, v in cand.items() if k[0] in sts and v[2] >= 50 and v[3]]
        if not ok:
            print("  group %s: no version with 50+ trades in 2016-2022" % gname)
            continue
        k, v = max(ok, key=lambda kv: kv[1][3]["t"])
        chosen.append((gname, k, v))
    print("\n==== the three chosen M strategies, judged on everything (2023+ was never used to choose)")
    spy_ctx = None
    out = []
    for gname, (st, D, f), (res, tr, _n, _sa) in chosen:
        name = "M %s: %s drop %.2f%% filter %s" % (gname, st, D * 100, f)
        print("\n-- %s" % name)
        line = b47.show_1x(name, res, alld)
        ctl = random_control(ctxs, tr, alld)
        mres, _mt = collect(ctxs, D, st, f, mirror=True)
        b47.show_1x("  info: mirror W long (double bottom)", mres, alld)
        if st in ("E2", "E2F"):
            nres, _nt = collect(ctxs, D, st, f, neck_rule=False)
            b47.show_1x("  info: same without Jose's neck rule", nres, alld)
        hw = sum(1 for t in tr.values() if t["how"] == "target") / max(len(tr), 1) * 100
        print("  target first %.0f%% of trades; stop %.0f%%; out at 15:55 %.0f%%"
              % (hw, sum(1 for t in tr.values() if t["how"] == "stop") / max(len(tr), 1) * 100,
                 sum(1 for t in tr.values() if t["how"] == "time") / max(len(tr), 1) * 100))
        if spy_ctx is None:
            spy_ctx, spy_days, _sp = contexts("SPY")
            spy_all = [d for d, _ in spy_days]
            for c in spy_ctx:
                CTX_SPY[c["d"]] = c
        sres, _st = collect(spy_ctx, D, st, f)
        sline = b47.show_1x("  SPY travel: same rule", sres, spy_all)
        g6 = cs.g6(name, res)
        out.append((name, st, D, f, line, ctl, sline[0.01][0]["total_pct"] > 0, g6))
    print("\n==== Card 2 plain (reference)")
    b47.show_1x("  control: Card 2 plain", b48.card2_flow(days, prev, {}, None), alld)
    _r, tr_book = collect(ctxs, 0.002, "E2", "A")
    history_book(tr_book)
    e2 = [c for c in chosen if c[1][0] in ("E2", "E2F")]
    if e2:
        _g, (st, D, _f), _v = e2[0]
        r0, t0 = collect(ctxs, D, st, "A")
        print("\n  plain %s drop %.2f%% (no filter), for M-P comparison" % (st, D * 100))
        b47.show_1x("  plain E2 line", r0, alld)
        mp_filter(ctxs, t0, alld)
    print("\n==== gates (G5 by --g5 after the close)")
    for name, st, D, f, line, ctl, travel, g6 in out:
        b48.verdict(name, line, ctl, travel, g6)
    return out


CTX, CTX_SPY = {}, {}


def g5(st, D, f, n=100):
    days, prev = ie.load("QQQ")
    ctxs, _d, _p = contexts("QQQ")
    alld = [d for d, _ in days]
    keep = {c["d"]: c for c in ctxs}
    real = collect(ctxs, D, st, f)[0]
    mean = lambda res: sum(ie.day_return(v, b47.COMM, 0.01) for v in res.values()) / len(alld)  # noqa: E731
    r0 = mean(real)
    null = []
    for s in range(n):
        rng = random.Random("b64g5-%d" % s)
        sh = []
        for d, bars in days:
            if d not in keep:
                continue
            c = dict(keep[d]); c["b5"] = five_min(pt.shuffle_tuples(bars, rng)); sh.append(c)
        null.append(mean(collect(sh, D, st, f)[0]))
    p = pt.p_value(r0, null)
    print("  G5 %s drop %.2f%% filter %s: real mean %.5f%%/day, p %.3f over %d shuffles -> %s"
          % (st, D * 100, f, r0 * 100, p, n, "pass" if p <= 0.05 else "FAIL"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--g5":
        g5(sys.argv[2], float(sys.argv[3]), sys.argv[4])
    else:
        main_run()
