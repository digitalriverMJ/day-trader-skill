#!/usr/bin/env python3
"""THE OPEN BREAKOUT, its author's rule to the letter (Petr Podhajsky, LinkedIn, 23 Sep 2026; REPORTED, on Nasdaq futures 2018 to 2026). One counted try.
Jose, in the desk chat, 28 Dec 2026 UTC: "yes, test the open breakout in window 4". Written and committed before its run.
HIS RULE: TR = true range of the previous full session. Buy stop at the open + 0.25 TR, sell stop at the open - 0.25 TR, live 09:30 to 13:00. Stop 0.25 TR from
the entry (1R). After a completed bar has reached +0.50 TR (2R) the stop moves to the entry from the next bar. Out at the stop, or at 15:55. No profit target,
no trailing. After a stop-out a level works again once price comes through it from the other side; at most 3 entries a day, long and short together. No filter.
OURS, because this is our lab: QQQ instead of the future, 1-minute bars of regular hours, the lab's days, $100 risk a trade (his is 1% of a growing account), the
lab's costs (and doubled ones as the stress). lab.py can't follow orders at a level, so this is a program of its own; lab.py and its cards are untouched.
WHAT ONE BAR CAN'T TELL, decided against the rule: in the bar of the entry the stop counts as hit when the bar closes beyond it, or when it opened on the good side
of the stop and touched it (the touch may have come first). A stop is filled at its price or at the bar's open, whichever is worse; so is an entry.
MARKS (those of `lab.py basics`): days before 1 July 2020 only, 45 trades or more, money left after doubled costs. A fail closes it. A pass is no card: it would
need a program for the full test, and Jose's word. READ THE RESULT WITH THIS: it is close to w4-williams-vb (half of yesterday's range, FAILED: copy of JB-1), and
"no profit target" does not fit the desk's bank at +$100 a line, so no number here can become a live card as it stands.
Usage: open_breakout.py selftest | run"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

ID, F, LAST, FLAT, MOST = "w4-open-breakout", .25, 210, 385, 3               # orders live in minutes 0 to 209; out at the open of 15:55


def day_trades(D, w):
    """All trades of one day. w = 0.25 TR in dollars."""
    o, h, l, c, op = D.o, D.h, D.l, D.c, float(D.o[0])
    lev, out, pos, k = {1: op + w, -1: op - w}, [], None, 0
    while k < FLAT:
        if pos is None:
            if len(out) >= MOST or k >= LAST:
                break
            last = op if k == 0 else float(c[k - 1])
            hit = [s for s in (1, -1) if s * (lev[s] - last) > 0 and (h[k] >= lev[1] if s > 0 else l[k] <= lev[-1])]
            if hit:
                s = min(hit, key=lambda x: abs(lev[x] - o[k]))                # both in one minute: the nearer one first
                px = max(lev[1], o[k]) if s > 0 else min(lev[-1], o[k])
                pos = {"s": s, "k": k, "px": float(px), "stop": float(px) - s * w, "even": False}
                bad = l[k] if s > 0 else h[k]
                if s * (c[k] - pos["stop"]) <= 0 or (s * (o[k] - pos["stop"]) > 0 and s * (bad - pos["stop"]) <= 0):
                    out.append((pos, k, pos["stop"], "stop"))
                    pos = None
                elif s * ((h[k] if s > 0 else l[k]) - pos["px"]) >= 2 * w:
                    pos["stop"], pos["even"] = pos["px"], True
            k += 1
            continue
        s = pos["s"]
        if s * ((l[k] if s > 0 else h[k]) - pos["stop"]) <= 0:
            x = min(pos["stop"], o[k]) if s > 0 else max(pos["stop"], o[k])
            out.append((pos, k, float(x), "even" if pos["even"] else "stop"))
            pos = None
        elif not pos["even"] and s * ((h[k] if s > 0 else l[k]) - pos["px"]) >= 2 * w:
            pos["stop"], pos["even"] = pos["px"], True                        # from the next bar
        k += 1
    if pos:
        out.append((pos, FLAT, float(o[FLAT]), "flat"))
    T = []
    for n, (p, j, x, why) in enumerate(out, 1):
        q = int(min(math.floor(lab.RISK / w + 1e-9), lab.MAX_NOTIONAL // p["px"]))
        if q < 1:
            continue
        g, sold = p["s"] * (x - p["px"]) * q, q * (x if p["s"] > 0 else p["px"])
        T.append({"date": D.date.isoformat(), "k": p["k"], "j": j, "side": p["s"], "n": n, "q": q, "px": p["px"], "x": x, "why": why, "gross": g,
                  "net": g - 2 * lab.COST * q - lab.FEE * sold, "net2": g - 2 * lab.STRESS * q - lab.FEE * sold})
    return T


def true_range(P):
    return float(max(P[-1].h.max(), P[-2].c[-1]) - min(P[-1].l.min(), P[-2].c[-1]))


def selftest():
    import datetime as dt

    def made(path):
        """A day whose minutes run in straight lines through (minute, price)."""
        D = lab.Day()
        D.date, D.k, D.prev = dt.date(2019, 5, 6), 389, None
        x = np.interp(np.arange(391), *zip(*path))
        D.o, D.c = x[:-1], x[1:]
        D.h, D.l, D.v = np.maximum(D.o, D.c), np.minimum(D.o, D.c), np.ones(390)
        return D
    show = lambda path: [(t["side"], round(t["px"], 2), round(t["x"], 2), t["why"]) for t in day_trades(made(path), 1.0)]
    a = [("up all day: held to 15:55", show([(0, 100), (390, 139)]), [(1, 101.0, 138.5, "flat")]),
         ("up 1, back to the open: stopped", show([(0, 100), (20, 101.5), (60, 99.5), (390, 99.5)]), [(1, 101.0, 100.0, "stop")]),
         ("reaches 2R, comes back: out at the entry", show([(0, 100), (40, 103.5), (80, 100.5), (390, 100.5)]), [(1, 101.0, 101.0, "even")]),
         ("three entries, then no more", len(show([(0, 100), (10, 101.5), (30, 98.5), (50, 101.5), (70, 98.5), (90, 101.5), (390, 101.5)])), 3),
         ("nothing after 13:00", show([(0, 100), (215, 100.5), (390, 110)]), []),
         ("fall: short", show([(0, 100), (390, 61)]), [(-1, 99.0, 61.5, "flat")])]
    for n, got, want in a:
        print("ok  " if got == want else "BAD ", n, got if got != want else "")
    print("selftest", "ALL OK" if all(g == w for _, g, w in a) else "FAILED")


def run():
    if any(r["id"] == ID for r in lab.rows()):
        raise SystemExit("refused: %s had its one try" % ID)
    me = os.path.abspath(__file__)
    lab.append({"kind": "try", "id": ID, "sha": lab.sha(me), "why": __doc__[:900], "looked": "all years"})
    Q = [d for d in lab.load() if d.date < lab.HALF]
    T, W = [], {}
    for i in range(2, len(Q)):
        W[Q[i].date.isoformat()] = w = F * true_range(Q[i - 2:i])
        if w >= .02:
            T += day_trades(Q[i], w)
    r = lab.show(ID + " BASICS, before %s only" % lab.HALF, T, Q, lab.tries())
    g = {"B1 enough trades": r["trades"] >= lab.BASICS_N, "B2 money after doubled costs": r["stress"] > 0}
    lab.append({"kind": "basics", "id": ID, "sha": lab.sha(me), "pass": all(g.values()), "gates": g, "res": r})
    print("  marks:", " | ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in g.items()))
    s = lambda n, X: print("  %-28s %5d trades  %+.3f R a trade  net $%+.0f" % (n, len(X), sum(t["net"] for t in X) / 100 / max(1, len(X)), sum(t["net"] for t in X)))
    s("before any cost", [dict(t, net=t["gross"]) for t in T])
    for n, f in (("buys", lambda t: t["side"] > 0), ("sells", lambda t: t["side"] < 0), ("first entry of the day", lambda t: t["n"] == 1), ("second and third", lambda t: t["n"] > 1)):
        s(n, [t for t in T if f(t)])
    for y in range(2016, 2021):
        s(str(y), [t for t in T if t["date"][:4] == str(y)])
    mid = float(np.median([W[t["date"]] / t["px"] for t in T]))
    s("wide days before (upper half)", [t for t in T if W[t["date"]] / t["px"] > mid])
    s("narrow days before", [t for t in T if W[t["date"]] / t["px"] <= mid])
    print("  ways out:", {w: sum(t["why"] == w for t in T) for w in ("stop", "even", "flat")}, "| days traded", len({t["date"] for t in T}), "of", len(Q))
    v = [(sh, ch) for c, (sh, ch) in lab.overlap(T).items() if c == "jb1"]
    print("  shared with JB-1 (same half hour and side): %.0f%% (chance %.0f%%)" % (100 * v[0][0], 100 * v[0][1]) if v else "")


if __name__ == "__main__":
    {"selftest": selftest, "run": run}[sys.argv[1]]()
