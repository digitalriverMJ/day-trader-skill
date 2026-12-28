"""Looking tests: does a reader who SEES the chart pick the good trades out of a rule's signals? (Jose, 28 Dec 2026)

  look.py make FAMILY[@MINUTES] N RANDOM OUTDIR KEYFILE [SKIPKEY ...]   draw N signals and RANDOM random moments, four charts a sheet
  look.py score KEYFILE ANSWERS.jsonl [...]                   blind beside looking, on the same moments

Old days only (2016 to 2024; 2025 on stays sealed). A chart shows the last 110 candles (1, 3 or 5 minutes each) up to the signal minute, the
20-minute bands, EMA 9 and 21, VWAP, volume and the stop. No date, no clock, no price, no family name, nothing after the signal.
Entry = the next minute's open. The rules are written for a SELL; a buy is the same thing upside down. Plan: PLAN.md.
"""
import glob
import json
import os
import pickle
import random
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "learner"))
import lab  # noqa: E402

COST, LAST, SHOW = .03 / 675, 358, 110     # 3 cents a round trip at QQQ 675; last entry 15:29; candles on a picture


def days():
    """The old days, kept ready in the temp folder so each family doesn't read ten years again."""
    f = os.path.join(tempfile.gettempdir(), "look_days.pkl")
    if not os.path.exists(f):
        D = lab.load()
        assert max(d.date for d in D).year <= 2024
        pickle.dump(D, open(f + str(os.getpid()), "wb"))
        os.replace(f + str(os.getpid()), f)
    return pickle.load(open(f, "rb"))


def flip(d, s):
    A = [np.asarray(x, float) for x in (d.o, d.h, d.l, d.c)]
    return A if s < 0 else [2000 - A[0], 2000 - A[2], 2000 - A[1], 2000 - A[3]]


def ema(x, n):
    out, a = np.empty(len(x)), 2 / (n + 1)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def bands(c):
    m = np.full(len(c), np.nan)
    s = m.copy()
    for i in range(19, len(c)):
        w = c[i - 19:i + 1]
        m[i], s[i] = w.mean(), w.std()
    return m, m + 2 * s, m - 2 * s


def bigger(A, v, n):
    """n-minute candles from one-minute ones (counted from the open; a last part candle is left out)."""
    if n == 1:
        return list(A) + [v]
    m = len(v) // n * n
    o, h, l, c = (x[:m].reshape(-1, n) for x in A)
    return [o[:, 0], h.max(1), l.min(1), c[:, -1], v[:m].reshape(-1, n).sum(1)]


def signals(fam, o, h, l, c, v, prev, size=1):
    """[(minute k, stop)] for a sell: known at the close of minute k. prev = yesterday's (high, low) the same way up."""
    n, out = min(len(c), 390), []
    unit = np.array([np.mean(h[max(0, k - 59):k + 1] - l[max(0, k - 59):k + 1]) for k in range(n)])
    e9, e21, e50 = ema(c, 9), ema(c, 21), ema(c, 50)
    vw = np.cumsum((h + l + c) / 3 * v) / np.maximum(1, np.cumsum(v))
    m, up, lo = bands(c)
    seen = set()
    for k in range(30 if size == 1 else 20, min(n - 2, (LAST + 1) // size - 1)):
        u, hi10 = unit[k], h[k - 9:k + 1].max()
        if fam == "m":                      # Jose's M (upside down: the W): sold when price turns down from a lower second peak
            gap, z = {1: (10, 2 * u), 3: (6, 1.2 * u), 5: (5, u)}[size]      # candles between the peaks, size of a real turn
            a = max(0, k - 60)
            i = a + int(np.argmax(h[a:k + 1]))
            if k < i + gap + 1 or i < 5:
                continue
            j = i + gap + int(np.argmax(h[i + gap:k + 1]))
            top, dip, sec = h[i], l[i:j].min(), h[j]
            if (1 <= k - j <= 5 and dip < c[k] <= sec - z and sec < top and top - dip >= 2 * z and sec - dip >= (top - dip) * 2 / 3
                    and top - l[max(0, i - 30):i].min() >= top - dip and (i, j) not in seen):
                seen.add((i, j))
                out.append((k, top))
        elif fam == "m-early":              # the calculated guess: price is back near the first peak, first candle against it, stop just over
            gap, z = {1: (10, 2 * u), 3: (6, 1.2 * u), 5: (5, u)}[size]
            a = max(0, k - 60)
            i = a + int(np.argmax(h[a:k + 1]))
            if k < i + gap or i < 5 or i in seen:
                continue
            j = i + gap + int(np.argmax(h[i + gap:k + 1]))
            top, dip, sec = h[i], l[i:j + 1].min(), h[j]
            if (k - j <= 1 and c[k] < o[k] and sec - c[k] < z and sec < top and top - dip >= 2 * z and sec - dip >= (top - dip) * 2 / 3
                    and top - l[max(0, i - 30):i].min() >= top - dip):
                seen.add(i)
                out.append((k, sec))
        elif fam == "average-cross":        # EMA 9 crosses under EMA 21
            if e9[k] < e21[k] and e9[k - 1] >= e21[k - 1]:
                out.append((k, hi10))
        elif fam == "average-touch":        # downtrend (9 under 21 under 50), price comes up to the 21 and closes back under it
            if e9[k] < e21[k] < e50[k] and h[k] >= e21[k] > c[k] and c[k] < o[k] and (h[k - 5:k] < e21[k - 5:k]).all():
                out.append((k, h[k - 4:k + 1].max()))
        elif fam == "vwap-bounce":          # under VWAP for 20 minutes, comes up to it, closes back under
            if h[k] >= vw[k] > c[k] and c[k] < o[k] and (h[k - 20:k] < vw[k - 20:k]).all():
                out.append((k, h[k - 4:k + 1].max()))
        elif fam == "vwap-cross":           # over VWAP for 20 minutes, closes under it
            if c[k] < vw[k] and (c[k - 20:k] > vw[k - 20:k]).all():
                out.append((k, hi10))
        elif fam == "bollinger-break":      # first close under the lower band in 20 minutes
            if c[k] < lo[k] and k >= 40 and (c[k - 20:k] >= lo[k - 20:k]).all():
                out.append((k, m[k]))
        elif fam == "bollinger-fade":       # closed over the upper band, now closes back inside with a down candle
            if k >= 40 and c[k - 1] > up[k - 1] and c[k] < up[k] and c[k] < o[k]:
                out.append((k, hi10))
        elif fam == "opening-range-break":  # first close under the first 15 minutes' low
            if c[k] < l[:15].min() and (c[15:k] >= l[:15].min()).all():
                out.append((k, (h[:15].max() + l[:15].min()) / 2))
        elif fam == "fake-break":           # a high at least 30 minutes old is broken, and within 5 minutes price closes back under it
            old = h[:k - 34].max() if k > 40 else None
            if old and h[k - 34:k - 4].max() < old < h[k - 4:k + 1].max() and c[k] < old and (c[k - 4:k] > old).any():
                out.append((k, h[k - 4:k + 1].max()))
        elif fam == "level-bounce" and prev:  # comes up to yesterday's high or low from below and closes back under
            for y in prev:
                if h[k] >= y > c[k] and c[k] < o[k] and (h[k - 20:k] < y).all():
                    out.append((k, h[k]))
                    break
        elif fam == "level-break" and prev:   # closes under yesterday's low or high after 20 minutes over it
            for y in prev:
                if c[k] < y and (c[k - 20:k] > y).all():
                    out.append((k, hi10))
                    break
    return [(k, max(s, c[k] + unit[k]) + .01) for k, s in out], unit


def result(o, h, l, c, k, stop, s):
    """R before costs of a sell at the open of k+1: banked at one times the risk, and ridden to 15:54. And risk over price."""
    e, end, px = k + 1, min(len(c) - 1, 384), o[k + 1]
    risk, real = stop - px, px if s < 0 else 2000 - px        # a buy is upside down: costs go by the real price
    if risk <= real * 5e-5:
        return None
    got = {}
    for name, take in (("bank", px - risk), ("ride", -1e9)):
        r = (px - o[end]) / risk
        for j in range(e, end):
            if h[j] >= stop:
                r = (px - max(stop, o[j])) / risk
                break
            if l[j] <= take:
                r = 1.0
                break
        got[name] = r
    return got["bank"], got["ride"], risk / real


def draw(ax, av, o, h, l, c, v, k, stop, s, name):        # k = last candle shown
    a = max(0, k - SHOW + 1)
    m, up, lo = bands(c[:k + 1])
    e9, e21 = ema(c[:k + 1], 9), ema(c[:k + 1], 21)
    vw = np.cumsum(((h + l + c) / 3 * v)[:k + 1]) / np.maximum(1, np.cumsum(v[:k + 1]))
    f = (lambda x: x) if s < 0 else (lambda x: 2000 - x)      # draw a buy the right way up
    X = np.arange(a, k + 1)
    cap = 4 * np.median(v[a:k + 1])                           # one odd print must not flatten the volume
    for i in X:
        col = "#2e8b72" if f(c[i]) >= f(o[i]) else "#e0383e"
        ax.plot([i, i], [f(l[i]), f(h[i])], color=col, lw=.8)
        ax.bar(i, max(abs(c[i] - o[i]), 1e-3), bottom=min(f(o[i]), f(c[i])), color=col, width=.7)
        av.bar(i, min(v[i], cap), color=col, width=.7)
    for y, col, st, w in ((m, "#3b63f0", "-", .7), (up, "#999999", "-", .6), (lo, "#999999", "-", .6), (e9, "#e69500", "-", .8),
                          (e21, "#7b2ff7", "-", .8), (vw, "black", ":", 1)):
        ax.plot(X, f(y[a:k + 1]), color=col, ls=st, lw=w)
    ax.axhline(f(stop), color="#e0383e", ls="--", lw=.8)
    ax.text(a, f(stop), "stop", color="#e0383e", fontsize=7, va="bottom")
    lo_, hi_ = f(l[a:k + 1]), f(h[a:k + 1])
    y0, y1 = min(lo_.min(), hi_.min(), f(stop)), max(lo_.max(), hi_.max(), f(stop))
    ax.set_ylim(y0 - .06 * (y1 - y0), y1 + .08 * (y1 - y0))
    ax.set_title("%s   %s NOW?" % (name, "SELL" if s < 0 else "BUY"), fontsize=11, loc="left", weight="bold")
    for x in (ax, av):
        x.set_xlim(a - 1, k + 6)
        x.set_xticks([])
        x.set_yticks([])


def make(fam, n, nr, outdir, key, skips):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    D, rng = days(), random.Random("look-" + fam + str(len(skips)))
    fam, size = fam.split("@")[0], int((fam + "@1").split("@")[1])
    assert max(d.date for d in D).year <= 2024
    used = {(r["day"], r["side"]) for f in skips for r in map(json.loads, open(f))}
    pool, every = [], []
    for i in range(1, len(D)):
        d = D[i]
        if len(d.c) < 385:
            continue
        for s in (-1, 1):
            A = flip(d, s)
            P = flip(D[i - 1], s)
            sig, _ = signals(fam, *bigger(A, np.asarray(d.v, float), size), (P[1].max(), P[2].min()), size)
            got = []
            for k, stop in sig:
                k = (k + 1) * size - 1                         # the minute the candle closes
                r = result(*A, k, stop, s)
                if r:
                    got.append((i, s, k, stop, r))
            every += got
            if got and (str(d.date), s) not in used:
                pool.append(rng.choice(got))                   # at most one a day and side, so trades don't share a move
    rng.shuffle(pool)
    pick = [("signal",) + p for p in pool[:n]]
    while sum(p[0] == "random" for p in pick) < nr:            # random moments with the same kind of stop
        i, k = rng.randrange(1, len(D)), rng.randrange(40 if size == 1 else 20 * size, LAST) // size * size + size - 1
        if len(D[i].c) < 385 or k >= LAST:
            continue
        q = rng.choice(pool)
        A = flip(D[i], q[1])
        stop = A[3][k] + q[4][2] * float(D[i].c[k])
        r = result(*A, k, stop, q[1])
        if r:
            pick.append(("random", i, q[1], k, stop, r))
    rng.shuffle(pick)
    os.makedirs(outdir, exist_ok=True)
    with open(key, "w") as f:
        for j, (what, i, s, k, stop, r) in enumerate(pick):
            f.write(json.dumps(dict(n=j + 1, what=what, family="%s@%d" % (fam, size), day=str(D[i].date), side=s, k=int(k), bank=round(float(r[0]), 4),
                                    ride=round(float(r[1]), 4), risk=round(float(r[2]), 7))) + "\n")
    for p in range(0, len(pick), 4):
        fig, ax = plt.subplots(4, 2, figsize=(15, 11), dpi=100, height_ratios=(5, 1, 5, 1))
        for q in range(4):
            a, b = ax[2 * (q // 2)][q % 2], ax[2 * (q // 2) + 1][q % 2]
            if p + q < len(pick):
                _, i, s, k, stop, _r = pick[p + q]
                draw(a, b, *bigger(flip(D[i], s), np.asarray(D[i].v, float), size), (k + 1) // size - 1, stop, s,
                     "Chart %d  (%d-minute candles)" % (p + q + 1, size))
            else:
                a.axis("off"), b.axis("off")
        plt.subplots_adjust(.01, .01, .99, .96, .02, .13)
        plt.savefig(os.path.join(outdir, "sheet_%03d.png" % (p // 4 + 1)))
        plt.close(fig)
    net = np.array([x[4][0] - COST / x[4][2] for x in every])
    print("%s@%d: %d signals on %d days, %d drawn + %d random, %d sheets" % (fam, size, len(every), len(D), min(n, len(pool)), nr, -(-len(pick) // 4)))
    return net


def line(name, R):
    if not R:
        return "%-22s none" % name
    b = np.array([r["bank"] - COST / r["risk"] for r in R])
    d = np.array([r["ride"] - COST / r["risk"] for r in R])
    return "%-22s %4d trades, won %2.0f%%, %+.3f R each after costs (bank), %+.3f (ride)" % (
        name, len(R), 100 * np.mean([r["bank"] > 0 for r in R]), b.mean(), d.mean())


def score(key, files):
    K = {r["n"]: r for r in map(json.loads, open(key))}
    A = {}
    for f in files:
        for a in map(json.loads, open(f)):
            if a["n"] in A or a["n"] not in K or a["answer"] not in ("TAKE", "SKIP"):
                raise SystemExit("bad answer line: %s" % a)
            A[a["n"]] = a
    print("%d charts, %d answers%s" % (len(K), len(A), "" if len(A) == len(K) else "  MISSING " + str(sorted(set(K) - set(A))[:20])))
    S = [K[n] for n in A if K[n]["what"] == "signal"]
    T, N = ([r for r in S if A[r["n"]]["answer"] == w] for w in ("TAKE", "SKIP"))
    print(line("BLIND, every signal", S)), print(line("LOOKING, taken", T)), print(line("LOOKING, skipped", N))
    Z = [K[n] for n in A if K[n]["what"] == "random"]
    print(line("random moments, taken", [r for r in Z if A[r["n"]]["answer"] == "TAKE"]))
    print(line("random, skipped", [r for r in Z if A[r["n"]]["answer"] == "SKIP"]))
    for m in ("bank", "ride"):
        t, n = (np.array([r[m] - COST / r["risk"] for r in q]) for q in (T, N))
        if len(t) > 9 and len(n) > 9:
            e = (t.var(ddof=1) / len(t) + n.var(ddof=1) / len(n)) ** .5
            print("%s: taken minus skipped %+.3f R = %.1f errors; taken itself %.1f errors over zero" % (m, t.mean() - n.mean(), (t.mean() - n.mean()) / e, t.mean() / (t.std(ddof=1) / len(t) ** .5)))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "make":
        make(a[1], int(a[2]), int(a[3]), a[4], a[5], a[6:])
    else:
        score(a[1], [f for x in a[2:] for f in sorted(glob.glob(x))])
