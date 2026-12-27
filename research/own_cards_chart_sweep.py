#!/usr/bin/env python3
"""OUR OWN CARDS ON EVERY CHART SIZE (desk, 27 Dec 2026). Jose: "check each strategy in each chart size, 1 minute, 3 minute, 5 minute, and see where they
best fit in." WRITTEN AND COMMITTED BEFORE ANY RESULT. Research only: windows 1, 2 and 3 stay frozen; nothing here changes a live card.
Unlike chart_size_sweep.py (textbook signals, one shared exit) every card keeps ITS OWN entry, stop and exit rules. Only the chart size changes.
CARDS AND SIZES (live size marked *):
  JB-1    1* 3 5 15      Bollinger 20/2 on today's own bars, middle band moving that way, G4 gate (right side of the day's open and of VWAP, 5-minute EMA 50
                         moving that way), stop at the middle band -/+ 0.10 capped at 0.25%, bank at +1R, no entry from 15:30, out 15:54
  EMA E1, E1-200, E7, E3, E5, E4, E8, E2   1 3 5* 15    batch 148's own code (version OWN); its two higher charts scale along (3x and 12x), an entry order lives one bar
  Card 2, Mauricio v1, O1   1 3 5 15 30*   these read no candles: the size is how often they check. Band, stops and targets as in the original cards; $30,000 of stock
NOT HERE, because no chart size exists in the rule: Card 46 and 46C (touch of a fixed band), Lag-1, W4's impulse, expiry and smooth cards (clock times). M and W: window 4's study 2.
COSTS: 1 cent a share each side plus $20.65 per $1M sold.
STEP 1, workshop 2016-04 to 2020-12. A new size ADVANCES only if net > 0, day t >= 2.0, at least 100 trades, and it beats the card's own live size day by day with
t >= 1.65. At most the best 3 by t. New cells tried: 3 + 24 + 12 = 39; by luck about 1 reaches t 2.
STEP 2, 2021-01 to 24 Dec 2024, opened once and only for sizes that advanced: PASS = net > 0, t >= 1.65 / 2.0 / 2.13 for 1 / 2 / 3 cells, and better than the live size.
A PASS becomes a proposal for a NEW card in window 4's lab. KNOWN LIMIT: the live sizes were chosen after the desk had seen these years, so they start with a small head start.
AMENDMENT, 27 Dec, after the first run: O1 made no trades at any size, a fault of this script (it gave O1 bars without real dates, and O1's own code checks only on the
half hour whatever size it is given). Fixed below; no other card, gate or count changed. O1's result had not been seen. `step1 O1` runs one card alone.
Usage: own_cards_chart_sweep.py test | step1 [CARD] | step2 CARD/SIZE ...    (LEARNER_DATA = folder with QQQ-1min-YYYY.json)"""
import datetime as dt
import math
import multiprocessing as mp
import os
import sys
import types

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "trader-desk"), os.path.join(HERE, "learner")]
import chart_size_sweep as S  # noqa: E402
import desk_index as dix  # noqa: E402
import lab  # noqa: E402

EMAS = ("E1", "E1-200", "E7", "E3", "E5", "E4", "E8", "E2")
BAND = {"Card 2": {}, "Mauricio v1": dict(exit="stop_target", stop_pct=1.0, target_pct=2.0),
        "O1": dict(exit="band_stop_target", vwap=False, stop_sigma=0.24, stop_cap_pct=0.3, target_sigma=1.5, max_losses=4, last_check_min=360)}
SIZES = dict([("JB-1", (1, 3, 5, 15))] + [(e, (1, 3, 5, 15)) for e in EMAS] + [(b, (1, 3, 5, 15, 30)) for b in BAND])
LIVE = dict([("JB-1", 1)] + [(e, 5) for e in EMAS] + [(b, 30) for b in BAND])
W = {}


def start(upto):
    W["days"] = [d for d in lab.load() if d.date < upto]
    A = [np.array([getattr(d, f) for d in W["days"]], float) for f in "ohlcv"]
    W["A"] = A
    T0 = [int(dt.datetime(d.date.year, d.date.month, d.date.day, 9, 30, tzinfo=lab.NY).timestamp()) for d in W["days"]]
    W["dicts"] = [[{"t": T0[i] + 60 * k, "m": 570 + k, "o": o, "h": h, "l": l, "c": c, "v": v} for k, (o, h, l, c, v) in enumerate(zip(*(x[i].tolist() for x in A)))]
                  for i in range(len(W["days"]))]


def jb1_signals(A, n):
    """-> side at each closed n-minute bar and its stop level, (days, bars)."""
    O, H, L, C, V = A
    m = 390 // n
    c = C.reshape(len(C), m, n)[:, :, -1]
    w = np.lib.stride_tricks.sliding_window_view(c, 20, axis=1)
    mid, sd = np.full(c.shape, np.nan), np.full(c.shape, np.nan)
    mid[:, 19:], sd[:, 19:] = w.mean(2), w.std(2)
    prev = np.concatenate([np.full((len(c), 1), np.nan), mid[:, :-1]], 1)
    k = (np.arange(m) + 1) * n - 1
    vw = (np.cumsum((H + L + C) / 3 * V, 1) / np.maximum(np.cumsum(V, 1), 1))[:, k]
    e = S.ema(C[:, 4::5].ravel(), 50)
    up5 = np.r_[0.0, np.sign(np.diff(e))].reshape(len(C), 78)      # did the 5-minute EMA 50 rise on its last closed step
    j5 = (k + 1) // 5 - 1
    slope = np.where(j5 >= 0, up5[:, np.maximum(j5, 0)], 0)
    op = O[:, :1]
    side = np.where((c > mid + 2 * sd) & (mid > prev) & (c > op) & (c > vw) & (slope > 0), 1, 0)
    side = side - np.where((c < mid - 2 * sd) & (mid < prev) & (c < op) & (c < vw) & (slope < 0), 1, 0)
    return side, mid - 0.10 * side


def jb1(n):
    side, level = jb1_signals(W["A"], n)
    out = []
    for i, D in enumerate(W["days"]):
        free = 0
        for b in np.flatnonzero(side[i]):
            k = (b + 1) * n
            if k > lab.K_LAST_ENTRY - 1 or k < free:
                continue
            s, px = int(side[i, b]), float(D.o[k])
            dist = min(s * (px - level[i, b]), 0.0025 * px)
            r = S.money(D, k, s, dist, lab.COST) if dist > 0.02 else None
            if r:
                out.append((i, r[0]))
                free = r[1] + 1
    return out


def ema_module(n):
    """Batch 148's own code with its chart sizes changed and nothing else."""
    src = open(os.path.join(HERE, "run_batch148.py")).read()
    old = "return Series(5, (8, 9, 20, 21, 50, 200)), Series(15, (9, 20)), Series(60, (8, 21))"
    new = "return Series(%d, (8, 9, 20, 21, 50, 200)), Series(%d, (9, 20)), Series(%d, (8, 21))" % (n, 3 * n, 12 * n)
    for a, b, times in ((old, new, 1), ("T + 5,", "T + %d," % n, 3)):
        if src.count(a) != times:
            raise SystemExit("batch 148 changed: %r found %d times" % (a, src.count(a)))
        src = src.replace(a, b)
    M = types.ModuleType("b148_%d" % n)
    M.__file__ = os.path.join(HERE, "run_batch148.py")
    exec(compile(src, M.__file__, "exec"), M.__dict__)
    return M


def emas(n):
    M, days = ema_module(n), W["days"]
    X = M.new_series()
    for D, b in zip(days, W["dicts"]):
        for s in X:
            s.add(D.date, b)
    out = {c: [] for c in EMAS}
    for i, (D, b) in enumerate(zip(days, W["dicts"])):
        p = W["dicts"][i - 1] if i else None
        V = M.View(*X, D.date, b, max(x["h"] for x in p) if p else None, min(x["l"] for x in p) if p else None)
        ev = M.day_events(V, b)
        for c in EMAS:
            for r in M.sim_day(c, D.date, b, 384, ev[c], lab.COST, False):
                out[c].append((i, r[3] - r[6] * (r[8] if r[2] > 0 else r[5]) * lab.FEE))
    return out


def band_day(name, n, *a):
    """desk_index's own code; for O1 the fixed half-hour check follows the size, nothing else."""
    if name == "O1":
        if "o1" not in W:
            src, a0 = open(dix.__file__).read(), "m <= last_check and m % 30 == 0 and s:"
            assert src.count(a0) == 1
            M = types.ModuleType("desk_index_sizes")
            M.__file__ = dix.__file__
            exec(compile(src.replace(a0, 'm <= last_check and m % int(p["check_every_min"]) == 0 and s:'), dix.__file__, "exec"), M.__dict__)
            W["o1"] = M
        return W["o1"].noise_band_day({"params": dict(BAND[name], check_every_min=n, check_offset_min=0, sigma_days=14, sigma_min_days=10)}, *a)
    return dix.noise_band_day({"params": dict(BAND[name], check_every_min=n, check_offset_min=0, sigma_days=14, sigma_min_days=10)}, *a)


def band(name, n):
    out, hist = [], []
    for i, b in enumerate(W["dicts"]):
        if len(hist) >= 14:
            for t in band_day(name, n, b, hist[-14:], W["dicts"][i - 1][-1]["c"])[0]:
                q = math.floor(30000 / t["entry"])
                out.append((i, q * (t["side"] * (t["exit"] - t["entry"]) - 2 * lab.COST) - q * (t["exit"] if t["side"] > 0 else t["entry"]) * lab.FEE))
        hist.append(dix.moves(b))
    return out


def job(a):
    kind, n = a
    if kind == "EMA":
        return [((c, n), T) for c, T in emas(n).items()]
    return [((kind, n), jb1(n) if kind == "JB-1" else band(kind, n))]


def run(jobs):
    with mp.Pool(4) as p:
        return dict(x for part in p.map(job, jobs, chunksize=1) for x in part)


def daily(T, lo=None):
    a, seen = np.zeros(len(W["days"])), np.zeros(len(W["days"]), bool)
    for i, p in T:
        a[i] += p
        seen[i] = True
    if lo:
        k = np.array([d.date >= lo for d in W["days"]])
        a, seen = a[k], seen[k]
    return a, seen


def t(x):
    return x.mean() / x.std(ddof=1) * math.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else 0.0


def row(R, c, n, lo=None):
    a, s = daily(R[c, n], lo)
    b, s0 = daily(R[c, LIVE[c]], lo)
    u = s | s0
    N = sum(1 for i, _ in R[c, n] if not lo or W["days"][i].date >= lo)
    return dict(card=c, n=n, trades=N, net=a.sum(), each=a.sum() / max(N, 1), t=t(a[s]), live=n == LIVE[c], tv=t((a - b)[u]) if n != LIVE[c] else 0.0)


def show(r):
    print("%-12s %3d%s %7d %10.0f %9.2f %7.2f %9.2f" % (r["card"], r["n"], "*" if r["live"] else " ", r["trades"], r["net"], r["each"], r["t"], r["tv"]))


ALL = [("EMA", n) for n in (1, 3, 5, 15)] + [("JB-1", n) for n in (1, 3, 5, 15)] + [(b, n) for b in BAND for n in (1, 3, 5, 15, 30)]


def test():
    start(dt.date(2016, 9, 1))
    rng, A, c = np.random.default_rng(2), W["A"], 0
    keep = W["days"], W["dicts"]
    for n in (1, 3, 5, 15):
        a, al = jb1_signals(A, n)
        for _ in range(10):
            i, b = int(rng.integers(20, len(A[0]))), int(rng.integers(20, 390 // n))
            Z = [x[:i + 1].copy() for x in A]
            for x in Z:
                x[i, (b + 1) * n:] = rng.uniform(1, 1000, 390 - (b + 1) * n)
            z, zl = jb1_signals(Z, n)
            assert (z[:i] == a[:i]).all() and (z[i, :b + 1] == a[i, :b + 1]).all() and np.allclose(zl[i, 20:b + 1], al[i, 20:b + 1]), (n, i, b)
            c += 1
    print("1 ok: JB-1, %d wrecked futures, no earlier signal or stop changed" % c)
    c = 0
    for n in (1, 3, 5, 15):                       # EMA cards and band cards: wreck the last day after minute k; events and trades closed before k stay
        k = int(rng.integers(8, 20)) * 15
        last, cards = len(keep[0]) - 1, list(BAND)
        full = {x: v for x, v in zip(EMAS, [None] * 8)}
        def events():
            M = ema_module(n)
            X = M.new_series()
            for D, b in zip(*(W["days"], W["dicts"])):
                for s in X:
                    s.add(D.date, b)
            p = W["dicts"][last - 1]
            return M.day_events(M.View(*X, W["days"][last].date, W["dicts"][last], max(x["h"] for x in p), min(x["l"] for x in p)), W["dicts"][last])
        def checks():
            h = [dix.moves(b) for b in W["dicts"][last - 14:last]]
            return [[x for x in band_day(b, n, W["dicts"][last], h, W["dicts"][last - 1][-1]["c"])[2]] for b in cards]
        e1, c1 = events(), checks()
        bad = [dict(x) for x in keep[1][last]]
        for x in bad[k:]:
            v = float(rng.uniform(1, 1000))
            x.update(o=v, h=v, l=v, c=v)
        W["dicts"] = keep[1][:last] + [bad]
        e2, c2 = events(), checks()
        W["dicts"] = keep[1]
        for x in full:
            assert {j: v for j, v in e1[x].items() if j <= k} == {j: v for j, v in e2[x].items() if j <= k}, (x, n, k)
            c += 1
        for u, v in zip(c1, c2):
            z = W["dicts"][last][0]["t"] + 60 * k
            assert [x for x in u if x["t"] <= z] == [x for x in v if x["t"] <= z]
            c += 1
    print("2 ok: EMA and band cards, %d checks, a wrecked afternoon changed nothing before it" % c)


def main(a):
    if a[0] == "test":
        return test()
    head = "%-12s %4s %7s %10s %9s %7s %9s" % ("card", "size", "trades", "net $", "$ each", "t", "t vs live")
    if a[0] == "step1":
        start(S.SPLIT)
        R = run([x for x in ALL if len(a) < 2 or x[0] == a[1]])
        print(head)
        rows = [row(R, c, n) for c in SIZES for n in SIZES[c] if (c, n) in R]
        for r in rows:
            show(r)
        ok = sorted([r for r in rows if not r["live"] and r["net"] > 0 and r["t"] >= 2 and r["trades"] >= 100 and r["tv"] >= 1.65], key=lambda r: -r["t"])[:3]
        print("ADVANCE:", " ".join("'%s/%d'" % (r["card"], r["n"]) for r in ok) or "nothing. Step 2 stays shut.")
    if a[0] == "step2":
        start(lab.SEALED_FROM)
        P = [(x.split("/")[0], int(x.split("/")[1])) for x in a[1:]]
        kind = lambda c, n: ("EMA" if c in EMAS else c, n)
        R = run(sorted({kind(c, n) for c, n in P} | {kind(c, LIVE[c]) for c, _ in P}))
        print(head)
        for c, n in P:
            r = row(R, c, n, S.SPLIT)
            show(row(R, c, LIVE[c], S.SPLIT))
            show(r)
            print("  ", "PASS" if r["net"] > 0 and r["t"] >= (1.65, 2.0, 2.13)[len(P) - 1] and r["tv"] > 0 else "FAIL")


if __name__ == "__main__":
    main(sys.argv[1:] or ["test"])
