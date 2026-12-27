#!/usr/bin/env python3
"""THE 10:00 CALL WITH THE CARDS OF WINDOW 2 (QQQ TREND NO Watcher). Jose, 26 Dec 2026 evening New York time: "also test it as a
predictor for ( qqq trend no watcher ) cards", after "back test long , long days with low choppy waves". Written and committed
before any result. Backtest only: window 2 is frozen, nothing here changes it.

TRADES: window 2's 11 lines rebuilt over ten years by the desk's own engine (run_desk_chop_exit.py, W2 = every entry allowed, no
$750 limit), each trade with its own stop, exits and $100 bank. Judged at 1 cent a share a side; 2 cents and the version
without the $100 bank are shown.
CALL: research/learner/daycall.py, unchanged, walk-forward (weights from earlier years only), 2018 to 2026.
RULE TESTED (one): from 10:01 on, a line does not take a trade against the call. Trades before 10:01 are untouched. A refused
trade is simply removed; that a line might then have entered something else is not modelled, and is said with the result.

PASS needs all six:
  P1 the refused trades lost money after costs in total and in each of 2018-20, 2021-24 and 2025-26.
  P2 their daily total is below zero with t of -2 or lower.
  P3 the window's total with the rule beats 95% of 2,000 runs with the calls shuffled inside each year.
  P4 trades with the call earn more per trade than trades against it, in each of the three periods.
  P5 it beats the plain rule "do not trade against the way QQQ moved from 09:30 to 10:00".
  P6 the window makes more WITH the rule than without it, also without the $100 bank.
SHOWN, NOT JUDGED: each line (11 looks: only a t beyond 2.9 would mean anything); and Jose's smooth long days, that is long
trades when the call is LONG and the morning was smooth (|10:00 price - open| over the sum of the 1-minute moves 09:30 to
09:59, above its own median of the 60 days before), against all other long trades after 10:01.
Known against it: tests 120 to 149 found no trend or chop filter that helped these cards.

CORRECTION after the first run (rule and pass mark unchanged): the engine gives entry times as Unix seconds and the first run
read them as minutes of the day, so trades from before 10:01 were judged by a call that did not exist yet. Its PASS is void.

Usage: python3 research/daycall_w2.py trades P100|PNONE 1|2     rebuild and save the trades (minutes; run side by side)
       LEARNER_DATA=folder python3 research/daycall_w2.py test"""
import collections
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "trader", "research", "daycall_w2")
NY = ZoneInfo("America/New_York")
LAST_BEFORE = 601                                          # 10:01, minutes after midnight


def trades(mode, cost):
    sys.path.insert(0, HERE)
    import run_desk_chop_exit as R
    days, cards = R.b144.prepare()
    R.STATE.update(DAYS=days, cards=cards, dates=[d["d"] for d in days])
    rows = R.run("W2", mode, cost=int(cost), engine="b149")
    os.makedirs(OUT, exist_ok=True)
    json.dump([[r[0].isoformat(), int(r[1]), int(r[2]), float(r[3]), R.SHORT.get(r[6], r[6])] for r in rows],
              open(os.path.join(OUT, "%s_%s.json" % (mode, cost)), "w"))
    print(mode, cost, len(rows), "trades $%+.0f" % sum(r[3] for r in rows))


def load_trades(name, call):
    """Saved trades on days with a call, the entry time turned into New York minutes after midnight."""
    out = []
    for d, e, s, v, l in json.load(open(os.path.join(OUT, name + ".json"))):
        if d in call:
            t = dt.datetime.fromtimestamp(e, NY)
            assert t.date().isoformat() == d and 570 <= t.hour * 60 + t.minute < 960, (d, e)
            out.append((d, t.hour * 60 + t.minute, s, v, l))
    return out


def t_day(v, day):
    """t of the daily totals over the days that had such trades."""
    s = collections.defaultdict(float)
    for a, d in zip(v, day):
        s[d] += a
    x = np.array(list(s.values()))
    return x.mean() / x.std(ddof=1) * len(x) ** 0.5 if len(x) > 2 else float("nan")


def test():
    sys.path.insert(0, os.path.join(HERE, "learner"))
    import credibility as C
    import daycall as Q
    days = {m: C.load(m, os.environ["LEARNER_DATA"]) for m in C.MK}
    rows = Q.clues("QQQ", days)
    F = Q.calls(rows)[0]
    er = {}
    for d in days["QQQ"]:
        c = np.concatenate([[d.o[0]], d.c[:30]])
        er[str(d.date)] = abs(c[-1] - c[0]) / max(1e-9, abs(np.diff(c)).sum())
    ds = list(er)
    med = {d: np.median([er[x] for x in ds[i - 60:i]]) for i, d in enumerate(ds) if i >= 60}
    up = {str(d.date): 1 if d.c[29] >= d.o[0] else -1 for d in days["QQQ"]}
    call = {str(r[1]): (1 if f >= 0 else -1) for r, f in zip(rows, F) if not np.isnan(f)}
    PER = (("2018-20", "2018", "2021"), ("2021-24", "2021", "2025"), ("2025-26", "2025", "2027"))
    gain = {}
    for name in ("P100_1", "P100_2", "PNONE_1"):
        T = load_trades(name, call)
        D, S, V, L = np.array([r[0] for r in T]), np.array([r[2] for r in T]), np.array([r[3] for r in T]), np.array([r[4] for r in T])
        late = np.array([r[1] >= LAST_BEFORE for r in T])
        c = np.array([call[d] for d in D])
        w, a = late & (S == c), late & (S != c)
        per = [(D >= x) & (D < y) for _, x, y in PER]
        plain = late & (S != np.array([up[d] for d in D]))
        gain[name] = -V[a].sum()
        print("\n%s: %d trades on %d days with a call, $%+.0f | before 10:01: %d, $%+.0f" % (
            name, len(T), len(set(D)), V.sum(), (~late).sum(), V[~late].sum()))
        for lab, q in (("WITH the call", w), ("AGAINST it", a)):
            print("  %-14s %5d trades, won %.0f%%, $%+.0f, $%+.2f a trade, t %.2f | %s" % (lab, q.sum(), 100 * (V[q] > 0).mean(), V[q].sum(), V[q].mean(),
                  t_day(V[q], D[q]), ", ".join("%s $%+.0f ($%+.2f)" % (p[0], V[q & m].sum(), V[q & m].mean()) for p, m in zip(PER, per))))
        print("  window total: as it is $%+.0f, with the rule $%+.0f, with 'follow 09:30 to 10:00' $%+.0f" % (V.sum(), V.sum() - V[a].sum(), V.sum() - V[plain].sum()))
        if name != "P100_1":
            continue
        dd = sorted(set(D))
        ix = {d: i for i, d in enumerate(dd)}
        lo, sh = np.zeros(len(dd)), np.zeros(len(dd))
        for d, s, v, z in zip(D, S, V, late):
            if z:
                (lo if s > 0 else sh)[ix[d]] += v
        cc, yy = np.array([call[d] for d in dd]), np.array([d[:4] for d in dd])
        real = np.where(cc > 0, lo, sh).sum()
        rng, R = np.random.default_rng(12), []
        for _ in range(2000):
            q = cc.copy()
            for y in set(yy):
                q[yy == y] = rng.permutation(q[yy == y])
            R.append(np.where(q > 0, lo, sh).sum())
        beat = np.mean(np.array(R) < real)
        print("  the call beats %.1f%% of shuffled calls (kept trades: real $%+.0f, shuffled average $%+.0f)" % (100 * beat, real, np.mean(R)))
        g = {"P1": V[a].sum() < 0 and all(V[a & m].sum() < 0 for m in per), "P2": t_day(V[a], D[a]) <= -2, "P3": beat >= 0.95,
             "P4": all(V[w & m].mean() > V[a & m].mean() for m in per), "P5": V[a].sum() < V[plain].sum()}
        print("  each line, $ a trade with / against the call (t of the against trades):")
        for l in sorted(set(L)):
            x, y = V[w & (L == l)], V[a & (L == l)]
            if len(x) and len(y):
                print("    %-7s %5d / %5d trades, $%+.2f / $%+.2f (t %.1f)" % (l, len(x), len(y), x.mean(), y.mean(), t_day(y, D[a & (L == l)])))
        sm = np.array([d in med and er[d] > med[d] for d in D])
        print("  Jose's smooth long days (trades from 10:01):")
        for lab, q in (("long, call LONG, smooth", (S > 0) & w & sm), ("long, call LONG, choppy", (S > 0) & w & ~sm),
                       ("long, call SHORT", (S > 0) & a), ("short, call SHORT, smooth", (S < 0) & w & sm),
                       ("short, call SHORT, choppy", (S < 0) & w & ~sm), ("short, call LONG", (S < 0) & a)):
            print("    %-26s %5d trades on %4d days, won %.0f%%, $%+.0f, $%+.2f a trade, t %.2f | %s" % (lab, q.sum(), len(set(D[q])), 100 * (V[q] > 0).mean(),
                  V[q].sum(), V[q].mean(), t_day(V[q], D[q]), ", ".join("%s $%+.0f" % (p[0], V[q & m].sum()) for p, m in zip(PER, per))))
    g["P6"] = gain["P100_1"] > 0 and gain["PNONE_1"] > 0
    print("\nGATES", " ".join("%s %s" % (k, "ok" if v else "FAIL") for k, v in g.items()), "->", "PASS" if all(g.values()) else "FAIL")


if __name__ == "__main__":
    test() if sys.argv[1] == "test" else trades(sys.argv[2], sys.argv[3])
