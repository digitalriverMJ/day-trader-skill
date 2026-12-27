#!/usr/bin/env python3
"""Real-quote check of w4-opex-fade (a cost measurement, not a trial; same method as fill_check.py): short at the SIP bid
standing 5 seconds after 09:35:00, shares and levels from that price; a time exit pays the ask 5 seconds after 12:00:00;
stop and take exits stay on the minute bars at 1 cent a share. Quotes wider than 0.5% are skipped."""
import concurrent.futures as cf
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "learner")]
import credibility as C  # noqa: E402
import fill_check as F  # noqa: E402
import lab  # noqa: E402
import numpy as np  # noqa: E402

days = C.load("QQQ", lab.DATA)
T = lab.run(os.path.join(HERE, "learner", "cards", "w4_opex_fade.py"), days)
by = {d.date.isoformat(): d for d in days}
with cf.ThreadPoolExecutor(8) as p:
    Q = {(r["date"], r["k"]): r["q"].get(5) for r in p.map(lambda a: F.quotes(*a), [(t["date"], k) for t in T for k in (5, 150)])}
a, b, skip = [], [], 0
for t in T:
    e, z = Q[t["date"], 5], Q[t["date"], 150]
    if not e or not z or e[1] / e[0] > 1.005 or z[1] / z[0] > 1.005:
        skip += 1
        continue
    px, D = e[0], by[t["date"]]
    q = int(min(lab.RISK / (t["stop"] - px) + 1e-9, lab.MAX_NOTIONAL // px))
    j, x, why = lab.walk(D, 5, -1, t["stop"], px - lab.RISK / q, 145)
    x, c = (z[1], 0) if why == "time" else (x, 0.01)
    a.append(t["net"])
    b.append((px - x) * q - c * q - lab.FEE * q * px)
a, b = np.array(a), np.array(b)
ts = lambda v: v.mean() / (v.std(ddof=1) / len(v) ** 0.5)  # noqa: E731
print("%d trades (skipped %d) | lab $%+.0f t %.2f | real quotes $%+.0f t %.2f, $%+.2f each | exits %s" % (
    len(a), skip, a.sum(), ts(a), b.sum(), ts(b), b.mean(), {w: sum(t["why"] == w for t in T) for w in ("stop", "take", "time")}))
