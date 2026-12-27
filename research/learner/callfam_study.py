#!/usr/bin/env python3
"""Study for the call family (fixed before any look). Older years 2018 to 2024-12-25 only, lab engine, full costs.
For each parent (JB-1, Card 2, O1, Card 46), three modes with the identical template (callfam.py):
  call     = the card;  none = any side (no call);  morning = the 09:30-10:00 direction instead of the call.
PASS for a card (pre-registered): lab gates G1-G5 (`lab.py test`, G5 reported as it comes out); longs AND shorts each net > 0;
$ a trade above BOTH controls; one-sided p of the mean below 0.05/4 = 0.0125 (four looks). Also: overlap with
w4-smooth-up / desk-smooth-down, which trade every smooth morning in the 09:30-10:00 direction: the card's trades split
into 'same side as the morning' (overlapping) and 'opposite side' (what is left); and the opening card's days."""
import os, sys, math, datetime as dt
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab, callfam as F  # noqa: E402


def st(v):
    v = np.array(v, float)
    if len(v) < 2:
        return "n %d $%+.0f" % (len(v), v.sum())
    t = v.mean() / v.std(ddof=1) * math.sqrt(len(v))
    return "n %4d net $%+7.0f $%+6.2f a trade t %+.2f p %.4f" % (len(v), v.sum(), v.mean(), t, 1 - 0.5 * (1 + math.erf(t / math.sqrt(2))))


def run(days, parent, mode):
    out = []
    for i, D in enumerate(days):
        if D.date < dt.date(2018, 1, 1):
            continue
        prev = days[max(0, i - 260):i]
        for k in range(F.K, 360):
            s = F.signal(lab.cut(D, k, prev), parent, mode)
            if s:
                t = lab.fill(D, k + 1, s)
                if t:
                    t["morning"] = 1 if D.c[F.K] > D.o[0] else -1
                    out.append(t)
                break
    return out


def main():
    days = lab.load()
    imp = {t["date"] for t in lab.run(os.path.join(HERE, "cards", "w4_open_impulse.py"), days)}
    for name in ("jb1", "card2", "o1", "card46"):
        P = getattr(F, name)
        R = {m: run(days, P, m) for m in ("call", "none", "morning")}
        c = R["call"]
        v = [t["net"] for t in c]
        print("== w4-call-%s" % name)
        for m in ("call", "none", "morning"):
            print("   %-8s %s" % (m, st([t["net"] for t in R[m]])))
        print("   longs  %s\n   shorts %s" % (st([t["net"] for t in c if t["side"] > 0]), st([t["net"] for t in c if t["side"] < 0])))
        print("   2018-20 $%+.0f | 2021-24 $%+.0f" % (sum(t["net"] for t in c if t["date"] < "2021"), sum(t["net"] for t in c if t["date"] >= "2021")))
        print("   same side as the morning (overlaps smooth-up/down) %s\n   opposite side (what is left)                   %s" % (
            st([t["net"] for t in c if t["side"] == t["morning"]]), st([t["net"] for t in c if t["side"] != t["morning"]])))
        print("   opening card traded %s | sat out %s" % (st([t["net"] for t in c if t["date"] in imp]), st([t["net"] for t in c if t["date"] not in imp])))
        if len(v) > 1:
            t = np.mean(v) / np.std(v, ddof=1) * math.sqrt(len(v))
            p = 1 - 0.5 * (1 + math.erf(t / math.sqrt(2)))
            ok = (np.mean(v) > max(np.mean([x["net"] for x in R["none"]] or [0]), np.mean([x["net"] for x in R["morning"]] or [0]))
                  and sum(x["net"] for x in c if x["side"] > 0) > 0 and sum(x["net"] for x in c if x["side"] < 0) > 0 and p < 0.0125)
            print("   study part:", "PASS" if ok else "FAIL", "(lab gates judged separately)")


if __name__ == "__main__":
    main()
