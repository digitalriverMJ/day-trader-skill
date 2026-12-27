#!/usr/bin/env python3
"""Controls for card w4-jb1-call (fixed before any look). Older years 2018 to 2024-12-25, lab engine, full costs.
 A) the same FIRST JB-1 signal decided at 10:01 or later, either side, every day: no call, no smoothness; JB-1 stop, 1R, 15:54.
 B) on the card's own trade days, enter at the 10:00 open in the call's direction; stop 0.25% (JB-1's cap), 1R, 15:54.
The card must beat both in $ a trade. Also: the card's split by whether w4-open-impulse traded that day, and by side."""
import os, sys, math, datetime as dt
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab  # noqa: E402
CP = os.path.join(HERE, "cards", "w4_jb1_call.py")
M = lab.load_card(CP)


def st(v):
    v = np.array(v, float)
    return "n %4d net $%+7.0f $%+6.2f a trade t %+.2f" % (len(v), v.sum(), v.mean(), v.mean() / v.std(ddof=1) * math.sqrt(len(v))) if len(v) > 1 else "n %d" % len(v)


def main():
    days = [d for d in lab.load() if d.date >= dt.date(2018, 1, 1) or True]
    T = [t for t in lab.run(CP, days) if t["date"] >= "2018-01-01"]
    tab = M._table()
    A, B = [], []
    cd = {t["date"] for t in T}
    for i, D in enumerate(days):
        if D.date < dt.date(2018, 1, 1) or D.date not in tab:
            continue
        for k in range(M.K + 1, 360):
            s, m = M.jb(D.c, k)
            if s:
                p = float(D.c[k])
                stop = m - s * M.OFF
                if s * (p - stop) > M.CAP * p:
                    stop = p * (1 - s * M.CAP)
                t = lab.fill(D, k + 1, {"side": s, "stop": stop, "take": None, "hold": None})
                if t:
                    A.append(t["net"])
                break
        if D.date.isoformat() in cd:
            s = 1 if tab[D.date] >= 0 else -1
            p = float(D.c[M.K])
            t = lab.fill(D, M.K + 1, {"side": s, "stop": p * (1 - s * M.CAP), "take": None, "hold": None})
            if t:
                B.append(t["net"])
    imp = {t["date"] for t in lab.run(os.path.join(HERE, "cards", "w4_open_impulse.py"), days)}
    c = [t["net"] for t in T]
    print("CARD        ", st(c), "| 2018-20 $%+.0f | 2021-24 $%+.0f" % (sum(t["net"] for t in T if t["date"] < "2021"), sum(t["net"] for t in T if t["date"] >= "2021")))
    print("A first JB-1", st(A))
    print("B 10:00 call", st(B))
    print("card longs  ", st([t["net"] for t in T if t["side"] > 0]), "| shorts", st([t["net"] for t in T if t["side"] < 0]))
    print("card, opening card traded", st([t["net"] for t in T if t["date"] in imp]), "| sat out", st([t["net"] for t in T if t["date"] not in imp]))
    print("beats both controls:", np.mean(c) > max(np.mean(A), np.mean(B)))


if __name__ == "__main__":
    main()
