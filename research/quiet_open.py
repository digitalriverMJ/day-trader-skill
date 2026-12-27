#!/usr/bin/env python3
"""Quiet-open test. Rules: research/quiet_open_prereg.md. No orders. Usage: quiet_open.py register | run
Bars: LEARNER_DATA (see research/learner/lab.py). Output stays outside git: trader/research/quiet_open_out.txt"""
import collections
import csv
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(HERE, "learner"), os.path.join(REPO, "trader-desk")]
import lab  # noqa: E402

RES = os.path.join(REPO, "trader", "research")
START, END, SEED, DRAWS, BLOCK = "2016-05-02", "2026-12-02", 20261226, 2000, 20
PERIODS = (("dev", "0", "2021-12-31"), ("check", "2022-01-01", "2023-12-31"), ("hold", "2024-01-01", "9"))
BATCH = FAMILY = "quiet-open"


def day_labels():
    days = lab.load(sealed=True)
    m = [abs(float(d.c[4]) / float(d.o[0]) - 1.0) for d in days]
    out = collections.OrderedDict()
    for i in range(20, len(days)):
        k = days[i].date.isoformat()
        if START <= k <= END:
            out[k] = m[i] / (sum(m[i - 20:i]) / 20)
    return out


def card_days(cal):
    usd, n = collections.defaultdict(lambda: collections.defaultdict(float)), collections.defaultdict(collections.Counter)
    left = 0
    for f, card, time, val, group in (("newbase_trades.csv", "line", "entry_time", "usd", "desk-all"),
                                      ("batch148_trades.csv", "card", "time", "pnl_2c", "ema-all")):
        with open(os.path.join(RES, f)) as fh:
            for r in csv.DictReader(fh):
                if r.get("mode", "OWN") != "OWN" or r[time] < "09:35":
                    continue
                if r["date"] not in cal:
                    left += 1
                    continue
                for c in (group, r[card]):
                    usd[c][r["date"]] += float(r[val])
                    n[c][r["date"]] += 1
    return usd, n, left


def welch(x, q):
    a, b = x[q], x[~q]
    return (a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def names():
    out = []
    for f, c in (("newbase_trades.csv", "line"), ("batch148_trades.csv", "card")):
        with open(os.path.join(RES, f)) as fh:
            out += sorted({r[c] for r in csv.DictReader(fh)})
    return ["desk-all", "ema-all"] + out


def main(cmd):
    import trial_ledger as tl
    if cmd == "register":
        pre = subprocess.run(["git", "log", "-1", "--format=%h", "--", "research/quiet_open_prereg.md"], cwd=REPO,
                             capture_output=True, text=True).stdout.strip()
        for c in names():
            tl.register(BATCH, c, FAMILY, "%s loses on quiet-open days: sit them out" % c, origin="ai", settings=1,
                        window="DESK", commit=pre)
        return print("registered", len(names()), "prereg", pre)
    lab_days = day_labels()
    D = list(lab_days)
    ratio = np.array([lab_days[d] for d in D])
    q, yr = ratio < 1.0, np.array([d[:4] for d in D])
    usd, cnt, left = card_days(set(D))
    rng = np.random.default_rng(SEED)
    st = rng.integers(0, len(D), (DRAWS, math.ceil(len(D) / BLOCK)))
    BI = ((st[:, :, None] + np.arange(BLOCK)) % len(D)).reshape(DRAWS, -1)[:, :len(D)]
    RQ = np.zeros((DRAWS, len(D)), bool)
    for y in np.unique(yr):
        ix = np.flatnonzero(yr == y)
        k = int(q[ix].sum())
        for j in range(DRAWS):
            RQ[j, rng.choice(ix, k, replace=False)] = True
    L = ["QUIET-OPEN TEST (research/quiet_open_prereg.md)", "%d days %s..%s, quiet %d, strong %d; %d trades outside the "
         "calendar left out" % (len(D), D[0], D[-1], q.sum(), (~q).sum(), left)]
    for c in names():
        x = np.array([usd[c].get(d, 0.0) for d in D])
        k = np.array([cnt[c].get(d, 0) for d in D])
        dd, tot = [], []
        for _, a, b in PERIODS:
            m = np.array([a <= d <= b for d in D])
            dd.append(x[m & q].mean() - x[m & ~q].mean())
            tot.append(x[m & q].sum())
        diff = x[q].mean() - x[~q].mean()
        X, Q = x[BI], q[BI]
        bd = (X * Q).sum(1) / Q.sum(1) - (X * ~Q).sum(1) / (~Q).sum(1)
        t, bt = welch(x, q), diff / bd.std(ddof=1)
        beat = float(np.mean(x[q].sum() < RQ @ x))
        ok = max(dd) < 0 and max(tot) < 0 and t <= -3 and bt <= -3 and beat >= 0.95
        thirds = np.quantile(ratio, [1 / 3, 2 / 3])
        g = np.digitize(ratio, thirds)
        L.append("%-15s %s | quiet $%+.0f (%d tr, $%+.2f each) strong $%+.0f (%d tr, $%+.2f each) | D/day %+.2f by period %s "
                 "| quiet total by period %s | t %.2f boot %.2f | beats %.0f%% random | $/trade by thirds %s" % (
                     c, "PASS" if ok else "FAIL", x[q].sum(), k[q].sum(), x[q].sum() / max(1, k[q].sum()), x[~q].sum(),
                     k[~q].sum(), x[~q].sum() / max(1, k[~q].sum()), diff, "/".join("%+.1f" % v for v in dd),
                     "/".join("%+.0f" % v for v in tot), t, bt, 100 * beat,
                     "/".join("%+.2f" % (x[g == i].sum() / max(1, k[g == i].sum())) for i in range(3))))
        tl.result(tl.trial_id(BATCH, c), list(x[~q].mean() - x[q]), "PASS" if ok else "FAIL",
                  dates=[d for d, z in zip(D, q) if z], note="D %+.2f/day, t %.2f, boot %.2f" % (diff, t, bt))
    print("\n".join(L))
    with open(os.path.join(RES, "quiet_open_out.txt"), "w") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
