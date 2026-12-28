#!/usr/bin/env python3
"""CHART TESTS (Jose, 28 Dec 2026: "retest everything with the charts and give me a comparison against your blind analysis").
Old trade moments, each drawn only up to the entry minute, no date, no price, no name. A fresh reader says TAKE or SKIP; the answers are locked before any result is opened.
  chart_test.py build FAMILY [N] [RANDOM]     picks N moments (seed 1) before July 2020 and mixes in RANDOM ones; draws sheets of four; the key stays in _keys/, never shown to a reader
  chart_test.py lock FAMILY                   checks every chart has one answer and stores the fingerprint; answers can't change after it
  chart_test.py score FAMILY                  opens the results: BLIND (all) beside TAKEN and SKIPPED, and the random charts apart
  confirm days: build FAMILY N RANDOM --later uses July 2020 to 24 Dec 2024 (once per family, only after a pass)
A family is a name in chart_families.py: moments(days, i) -> [(k, side, stop, take, hold)], EXTRA lines to draw, and its lesson page lessons/FAMILY.md.
RESULTS: entry at the next minute's open; own exit (stop, target, hold, 15:54) and the 1R bank beside it. R = distance to the stop. Costs 3 cents a share for the round trip at 675, as a share of price;
1 cent shown too. A minute that touches both counts as the stop. ERRORS BY DAY. PASS MARK, fixed before any reader: taken beat skipped by Z errors or more AND taken earn after 3 cents; Z rises with the
number of families tried tonight (chance of one false pass among all of them held at 5 in 100)."""
import hashlib
import json
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "cards")]
import lab  # noqa: E402

BASE = os.environ.get("CHARTS_DIR") or os.path.join(lab.OUT, "charts")
C3, C1, PER = .03 / 675, .01 / 675, 4


def p(fam, *x):
    d = os.path.join(BASE, fam)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, *x)


def key(fam):
    os.makedirs(os.path.join(BASE, "_keys"), exist_ok=True)
    return os.path.join(BASE, "_keys", fam + ".json")


def result(D, k, s, stop, take, hold):
    """In at the open of minute k. -> (R own exit, R with the 1R bank, risk as a share of price) before costs, or None."""
    px = float(D.o[k])
    risk = s * (px - stop)
    if risk < 2e-5 * px or (take is not None and s * (take - px) <= 0):
        return None
    last = min(384, k + hold if hold else 384)
    o, h, l = (np.asarray(x[k:last], float) for x in (D.o, D.h, D.l))
    first = lambda x: int(x.argmax()) if x.any() else 999
    b = first((l <= stop) if s > 0 else (h >= stop))
    lost = min(s * (stop - px), s * (float(o[b]) - px)) if b < 999 else 0
    end = s * (float(D.o[last]) - px)
    out = []
    for goal in (take, px + s * risk if take is None else px + s * min(risk, s * (take - px))):
        g = 999 if goal is None else first((h >= goal) if s > 0 else (l <= goal))
        out.append((lost if b <= g and b < 999 else s * (goal - px) if g < 999 else end) / risk)
    return out[0], out[1], risk / px


def ema(c, n):
    a, e = 2 / (n + 1), [float(c[0])]
    for x in c[1:]:
        e.append(e[-1] + a * (float(x) - e[-1]))
    return np.array(e)


def draw(ax, av, D, prev, k, s, stop, take, extra, name):
    """The day up to the close of minute k-1 (the entry is the next open), at most the last 150 minutes; heights in usual candles, so no price can be read."""
    n, a = k, max(0, k - 150)
    o, h, l, c, v = (np.asarray(x[:n], float) for x in (D.o, D.h, D.l, D.c, D.v))
    x = np.arange(n)
    up = c >= o
    for m, col in ((up, "#1a8f5a"), (~up, "#c8372d")):
        m = m & (x >= a)
        ax.vlines(x[m], l[m], h[m], color=col, lw=.8)
        ax.bar(x[m], np.maximum(abs(c - o), c[-1] * 1e-5)[m], bottom=np.minimum(o, c)[m], width=.75, color=col)
        av.bar(x[m], v[m], width=.75, color=col)
    ax.plot(x[a:], ema(c, 9)[a:], color="#f08c00", lw=1)
    ax.plot(x[a:], ema(c, 21)[a:], color="#3b5bdb", lw=1)
    lo, hi = l[a:].min(), h[a:].max()
    room = .35 * (hi - lo)                                               # a far stop or target is named at the edge, so the candles stay readable
    far = lambda y: "" if lo0 <= y <= hi0 else " (%.1f times this range away)" % (abs(y - c[-1]) / (hi - lo))
    lo0, hi0 = lo - room, hi + room
    at = lambda y: min(max(y, lo0), hi0)
    tag, tag2 = "stop" + far(stop), None if take is None else "target" + far(take)
    ys, yt = at(stop), None if take is None else at(take)
    lo, hi = min(lo, ys, yt if yt is not None else ys), max(hi, ys, yt if yt is not None else ys)
    pad = .06 * (hi - lo)
    ax.set_ylim(lo - pad, hi + pad)
    for label, y, col in extra(D, prev, k):
        if np.ndim(y):
            ax.plot(x[a:], np.asarray(y, float)[a:n], color=col, lw=.9)
            ax.text(x[-1] + 1, float(np.asarray(y, float)[n - 1]), label, fontsize=6, color=col, va="center")
        elif lo - pad < y < hi + pad:
            ax.axhline(y, color=col, lw=.8, ls="--")
            ax.text(a, y, label, fontsize=6, color=col, va="bottom")
    ax.axhline(ys, color="#c8372d", lw=.8, ls=":")
    ax.text(n + 14, ys, tag, fontsize=6, color="#c8372d", ha="right", va="bottom")
    if take is not None:
        ax.axhline(yt, color="#1a8f5a", lw=.8, ls=":")
        ax.text(n + 14, yt, tag2, fontsize=6, color="#1a8f5a", ha="right", va="bottom")
    ax.annotate("BUY?" if s > 0 else "SELL?", (n, c[-1]), (n + 9, c[-1]), fontsize=8, weight="bold", va="center", ha="center", arrowprops=dict(arrowstyle="->", lw=.8))
    ax.set_xlim(a - 2, n + 16)
    ax.set_title("chart %s" % name, fontsize=9, weight="bold")
    for z in (ax, av):
        z.set_yticks([])
        z.set_xticks([t for t in range(a - a % 30, n, 30) if t >= a])
        z.set_xticklabels([])
        z.grid(axis="x", alpha=.25)
    av.set_xlim(ax.get_xlim())


def sheet(job):
    fam, no, rows, later = job
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    F = DAYS["fam"]
    f = plt.figure(figsize=(15, 10.5))
    G = f.add_gridspec(2, 2, hspace=.12, wspace=.05, left=.01, right=.99, top=.97, bottom=.02)
    for j, r in enumerate(rows):
        g = G[j // 2, j % 2].subgridspec(2, 1, height_ratios=[5, 1], hspace=.03)
        i = r["i"]
        draw(f.add_subplot(g[0]), f.add_subplot(g[1]), DAYS["Q"][i], DAYS["Q"][max(0, i - 20):i], r["k"], r["side"], r["stop"], r["take"], F.EXTRA, r["name"])
    f.savefig(p(fam, "sheet_%03d.png" % no), dpi=100)
    plt.close(f)


DAYS = {}


def days(later):
    return [d for d in lab.load() if (d.date >= lab.HALF) == later]


def build(fam, n=100, m=50, later=False):
    import chart_families as CF
    import multiprocessing as mp
    full = fam + ("_later" if later else "")
    if os.path.exists(key(full)):
        raise SystemExit("REFUSED: %s was built before; one draw per family" % full)
    F, Q = CF.get(fam), days(later)
    DAYS.update(Q=Q, fam=F)
    with mp.get_context("fork").Pool(3) as pool:
        A = [x for r in pool.map(collect, [(a, min(len(Q), a + 40)) for a in range(20, len(Q), 40)], chunksize=1) for x in r]
    R = random.Random(1)
    own = R.sample(A, min(n, len(A)))
    rnd = []
    while A and len(rnd) < m:                                          # a random minute of a random day with the side and the distances of one of the family's own moments
        q, i = R.choice(own), R.randrange(20, len(Q))
        k = q["k"]
        D, E = Q[i], Q[q["i"]]
        u = usual(Q, i) / usual(Q, q["i"])
        px, e = float(D.o[k]), float(E.o[k])
        r = dict(q, i=i, stop=px + (q["stop"] - e) * u * px / e, take=None if q["take"] is None else px + (q["take"] - e) * u * px / e, random=True)
        if result(D, k, r["side"], r["stop"], r["take"], r["hold"]):
            rnd.append(r)
    X = own + rnd
    R.shuffle(X)
    for j, r in enumerate(X):
        r["name"] = "%03d" % (j + 1)
        r["date"] = str(Q[r["i"]].date)
    json.dump({"family": fam, "later": later, "found": len(A), "rows": X}, open(key(full), "w"))
    with mp.get_context("fork").Pool(3) as pool:
        pool.map(sheet, [(full, j // PER + 1, X[j:j + PER], later) for j in range(0, len(X), PER)], chunksize=2)
    print("%s: %d moments found on %d days, %d drawn, %d random mixed in, %d sheets in %s" % (full, len(A), len(Q) - 20, len(own), len(rnd), (len(X) + PER - 1) // PER, p(full)))


def usual(Q, i):
    return float(np.mean([(d.h.max() - d.l.min()) / d.o[0] for d in Q[i - 20:i]]))


def collect(r):
    out = []
    for i in range(*r):
        for k, s, stop, take, hold in DAYS["fam"].moments(DAYS["Q"], i):
            if 15 <= k <= 360 and result(DAYS["Q"][i], k, s, stop, take, hold):
                out.append({"i": i, "k": int(k), "side": int(s), "stop": float(stop), "take": None if take is None else float(take), "hold": hold, "random": False})
    return out


def answers(full):
    A = {}
    for f in sorted(x for x in os.listdir(p(full)) if x.startswith("answers_") and x.endswith(".jsonl")):
        for x in open(p(full, f)):
            if x.strip():
                x = json.loads(x)
                n = "%03d" % int(x["chart"])
                if n in A:
                    raise SystemExit("REFUSED: chart %s has two answers" % n)
                if x["do"] not in ("TAKE", "SKIP") or not str(x.get("why", "")).strip():
                    raise SystemExit("REFUSED: chart %s needs TAKE or SKIP and a why" % n)
                A[n] = x
    return A


def print_of(A):
    return hashlib.sha256(json.dumps(A, sort_keys=True).encode()).hexdigest()


def lock(full):
    A, K = answers(full), json.load(open(key(full)))
    miss = [r["name"] for r in K["rows"] if r["name"] not in A]
    if miss or len(A) != len(K["rows"]):
        raise SystemExit("REFUSED: %d charts without an answer %s" % (len(miss), miss[:10]))
    if os.path.exists(p(full, "lock")):
        raise SystemExit("REFUSED: locked before")
    open(p(full, "lock"), "w").write(print_of(A))
    print(full, "locked", print_of(A)[:16], "taken %d of %d" % (sum(x["do"] == "TAKE" for x in A.values()), len(A)))


def line(name, X, e):
    if not X:
        return "%-22s none" % name
    r = np.array([x["r"][e] for x in X])
    c = np.array([1 / x["r"][2] for x in X])
    return "%-22s %4d trades | won %3.0f%% | per $100 risked: no costs $%+6.1f, 1 cent $%+6.1f, 3 cents $%+6.1f" % (name, len(X), 100 * np.mean(r - C3 * c > 0), 100 * r.mean(), 100 * (r - C1 * c).mean(), 100 * (r - C3 * c).mean())


def gap(T, S, e):
    """Taken minus skipped after 3 cents, in errors, by day."""
    f = lambda X: np.array([x["r"][e] - C3 / x["r"][2] for x in X])
    a, b = f(T), f(S)
    err = 0
    for X, v in ((T, a), (S, b)):
        d = {}
        for x, y in zip(X, v - v.mean()):
            d[x["date"]] = d.get(x["date"], 0) + y
        err += sum(y * y for y in d.values()) / len(v) ** 2
    return a.mean() - b.mean(), (a.mean() - b.mean()) / err ** .5 if err else 0, a.mean()


def mark(families):
    return statistics.NormalDist().inv_cdf(1 - .05 / max(1, families))


def score(full, families):
    import chart_families as CF
    A, K = answers(full), json.load(open(key(full)))
    if not os.path.exists(p(full, "lock")) or open(p(full, "lock")).read() != print_of(A):
        raise SystemExit("REFUSED: not locked, or an answer changed after the lock")
    Q = days(K["later"])
    for r in K["rows"]:
        r["r"] = result(Q[r["i"]], r["k"], r["side"], r["stop"], r["take"], r["hold"])
        r["do"] = A[r["name"]]["do"]
    X, out = [r for r in K["rows"] if not r["random"]], []
    N = [r for r in K["rows"] if r["random"]]
    T, S = [r for r in X if r["do"] == "TAKE"], [r for r in X if r["do"] == "SKIP"]
    for e, title in ((0, "OWN EXIT"), (1, "1R BANK")):
        out += [title, line("BLIND, all", X, e), line("LOOKING, taken", T, e), line("LOOKING, skipped", S, e), line("random charts, taken", [r for r in N if r["do"] == "TAKE"], e),
                line("random charts, skipped", [r for r in N if r["do"] == "SKIP"], e)]
        if len(T) > 9 and len(S) > 9:
            g, z, a = gap(T, S, e)
            out.append("taken better than skipped by $%.1f per $100 = %+.1f errors (needs %.1f with %d families)%s" % (100 * g, z, mark(families), families, "" if e else " | " + ("PASS, now confirm on later days" if z >= mark(families) and a > 0 else "NO PASS")))
    F = CF.get(K["family"])                                              # blind on EVERY moment found, so a lucky sample shows at once
    DAYS.update(Q=Q, fam=F)
    ALL = [dict(m, r=result(Q[m["i"]], m["k"], m["side"], m["stop"], m["take"], m["hold"])) for m in collect((20, len(Q)))]
    out += ["EVERY MOMENT, not only the drawn ones", line("BLIND, own exit", ALL, 0), line("BLIND, 1R bank", ALL, 1)]
    print("\n".join(["%s | %d moments before the draw" % (full, K["found"])] + out))
    open(p(full, "result.txt"), "w").write("\n".join(out) + "\n")
    json.dump([dict(r, why=A[r["name"]]["why"]) for r in K["rows"]], open(p(full, "opened.json"), "w"))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if a[0] == "build":
        build(a[1], *(int(x) for x in a[2:4]), later="--later" in sys.argv)
    elif a[0] == "lock":
        lock(a[1])
    elif a[0] == "score":
        score(a[1], int(a[2]))
