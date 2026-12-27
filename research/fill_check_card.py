#!/usr/bin/env python3
"""Real-quote check of any W4 card that ends flat at 15:54 (a cost measurement, not a trial; same method as fill_check.py): the
entry pays the SIP quote standing 5 or 10 seconds after the entry minute starts, shares and the $100 bank follow from that
price; a 15:54 exit takes the quote the same seconds after 15:54:00; stop and bank exits stay on the minute bars at 1 cent a
share. Quotes wider than 0.5% are skipped.   Usage: LEARNER_DATA=folder fill_check_card.py CARDFILE"""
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
T = lab.run(sys.argv[1], days)
by = {d.date.isoformat(): d for d in days}
need = sorted({(t["date"], k) for t in T for k in ([t["k"], 384] if t["why"] == "flat" else [t["k"]])})
print(len(T), "trades,", len(need), "quotes to fetch", flush=True)
with cf.ThreadPoolExecutor(8) as p:
    Q = {(r["date"], r["k"]): r["q"] for r in p.map(lambda a: F.quotes(*a), need)}
ts = lambda v: v.mean() / (v.std(ddof=1) / len(v) ** 0.5)  # noqa: E731
for late in (5, 10):
    a, b, d8, skip = [], [], [], 0
    for t in T:
        s, D = t["side"], by[t["date"]]
        e, z = Q[t["date"], t["k"]].get(late), Q.get((t["date"], 384), {}).get(late)
        if not e or e[1] / e[0] > 1.005:
            skip += 1
            continue
        px = e[1] if s > 0 else e[0]
        q = int(min(lab.RISK / (s * (px - t["stop"])) + 1e-9, lab.MAX_NOTIONAL // px))
        j, x, why = lab.walk(D, t["k"], s, t["stop"], px + s * lab.RISK / q, None)
        c = 0.01
        if why == "flat" and z and z[1] / z[0] <= 1.005:
            x, c = (z[0] if s > 0 else z[1]), 0
        a.append(t["net"])
        b.append(s * (x - px) * q - c * q - lab.FEE * q * (x if s > 0 else px))
        d8.append(t["date"])
    a, b, yr = np.array(a), np.array(b), np.array([int(x[:4]) for x in d8])
    print("+%d s: %d trades (skipped %d) | lab $%+.0f t %.2f | real quotes $%+.0f t %.2f, $%+.2f each | %s" % (
        late, len(a), skip, a.sum(), ts(a), b.sum(), ts(b), b.mean(), " ".join("%d $%+.0f" % (y, b[yr == y].sum()) for y in np.unique(yr))))
