#!/usr/bin/env python3
"""NOON STUDY: should a trade that is losing at noon be closed? (Jose, 27 Dec 2026: "do the noon study now".) One rule, one clock time, one
version, written and committed before any look. A study on paired trades, not a card: no live card, size or exit changes from it.

THE NUMBER THAT DECIDES: trades still open and losing at the 11:59 close (sold there they would be under zero after costs). GAIN = what the trade
makes when sold at the 12:00 open, less what it makes with its normal exit, in R ($100 risk). Above zero = closing helps. Same entry, same shares.
CARDS w4-open-impulse, w4-smooth-up, desk-smooth-down, w4-gap-confirm-0945, all as the lab traded them. They fire together, so the errors are
by DAY (all of a day's gains added up).
WHY IT COULD WORK: a trade under water at noon stands against the day, and a moved day goes on a little. WHY NOT: pure luck gives exactly zero,
and an earlier study said late moves are small against the noise.
WHAT IS NEW: exit_test.py changed WINNERS (lock and run after +1R); the desk's S2 (a time stop on Card 2) and C81 (earlier locks) were other cards or
winners too. None closed LOSERS of these cards by the clock.
FIRST  days before 1 July 2020: goes on only if the average gain is above zero, also after 1 extra cent a share, with t by day of 1 or more.
SECOND 1 July 2020 to 25 Dec 2024, once, only after that. HELPS needs all: gain above zero in this half too; t by day of 2 or more over all
       older years; better than 97.5% of made-up afternoons; above zero on two of SPY, IWM and DIA. Sealed years stay shut.
MADE-UP AFTERNOONS: the same trades and mornings; from 12:00 every minute's direction is a coin toss, shared by all cards of the day.
SHOWN, NOT JUDGED: the same number for trades WINNING at noon (is it the loss, or do all trades drift?); each card; day types, known only
afterwards (choppy = ends under a third of its range from the open, trend = over two thirds); average, worst drop and losing days with and without.
KNOWN WEAKNESS: the cards were chosen because holding them to their normal exit paid on these same years, which leans the study against closing.
Usage: noon_study.py first|second"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import credibility as C  # noqa: E402
import lab  # noqa: E402

CARDS = ("w4_open_impulse", "w4_smooth_up", "desk_smooth_down", "w4_gap_confirm_0945")
NOON, WORLDS = 150, 400                                                       # bar 150 opens at 12:00


def net(t, x):
    q, s, p = t["q"], t["side"], t["px"]
    return s * (x - p) * q - 2 * lab.COST * q - lab.FEE * q * (x if s > 0 else p)


def pairs(T, days):
    """Trades open at the 11:59 close -> (trade, day, losing?, gain in dollars)."""
    D = {d.date.isoformat(): d for d in days}
    out = []
    for t in T:
        d = D.get(t["date"])
        if d is None or t["k"] >= NOON or t["j"] < NOON:
            continue
        out.append((t, d, net(t, float(d.c[NOON - 1])) < 0, net(t, float(d.o[NOON])) - t["net"]))
    return out


def by_day(P):
    g = {}
    for t, d, l, x in P:
        g[t["date"]] = g.get(t["date"], 0) + x
    return np.array(list(g.values()))


def line(P):
    if len(P) < 5:
        return "%d trades" % len(P)
    v = by_day(P)
    return "%4d trades on %3d days, gain from closing %+.3f R a trade, t by day %+.2f" % (
        len(P), len(v), np.mean([x for *_, x in P]) / 100, v.mean() / (v.std(ddof=1) / len(v) ** .5))


def tby(P):
    v = by_day(P)
    return v.mean() / (v.std(ddof=1) / len(v) ** .5)


def made_up(P, seed=12):
    """Average gain per trade in WORLDS made-up afternoons."""
    r, days = np.random.default_rng(seed), {}
    for t, d, l, x in P:
        days.setdefault(t["date"], (d, []))[1].append(t)
    tot = np.zeros(WORLDS)
    for d, T in days.values():
        o, h, lo, c = (np.log(getattr(d, f)[NOON:]) for f in "ohlc")
        gap = np.r_[0, o[1:] - c[:-1]]
        for w in range(WORLDS):
            s, g = r.choice((-1, 1), len(o)), r.choice((-1, 1), len(o))
            body = (c - o) * s
            st = o[0] + np.cumsum(gap * g) + np.cumsum(body) - body
            up, dn = np.where(s > 0, h - o, o - lo), np.where(s > 0, lo - o, o - h)
            X = lab.Day()
            for f, a in zip("ohlc", (st, st + up, st + dn, st + body)):
                setattr(X, f, np.concatenate([getattr(d, f)[:NOON], np.exp(a)]))
            for t in T:
                x = lab.walk(X, NOON, t["side"], t["stop"], t["take"], None)[1]
                tot[w] += net(t, float(d.o[NOON])) - net(t, x)
    return tot / len(P) / 100


def account(T, P):
    """Day results with the normal exits and with losers closed at noon."""
    a = {}
    for t in T:
        a[t["date"]] = a.get(t["date"], 0) + t["net"]
    b = dict(a)
    for t, d, l, x in P:
        if l:
            b[t["date"]] += x
    for nm, v in (("normal exit", a), ("noon close ", b)):
        v = np.array([v[k] for k in sorted(v)])
        print("  %s: a day %+.1f | worst drop $%.0f | a losing day %.0f, %.0f%% of days | worst day %.0f" % (
            nm, v.mean(), lab.drawdown(v), v[v < 0].mean(), 100 * (v < 0).mean(), v.min()))


def kind(d):
    x = abs(float(d.c[-1] - d.o[0])) / float(d.h.max() - d.l.min())
    return "choppy" if x < 1 / 3 else "trend" if x > 2 / 3 else "between"


def show(T, days, title):
    P = pairs(T, days)
    L, W = [p for p in P if p[2]], [p for p in P if not p[2]]
    print(title, "| %d trades, %d open at noon, %d of them losing" % (len(T), len(P), len(L)))
    print("  LOSING at noon :", line(L))
    print("  winning at noon:", line(W))
    M = made_up(L)
    real = np.mean([x for *_, x in L]) / 100
    print("  made-up afternoons: average %+.3f, luck +/- %.3f | real beats %.1f%% of them" % (M.mean(), M.std(), 100 * (M < real).mean()))
    for c in CARDS:
        print("   card", c, line([p for p in L if p[0]["card"] == c]))
    for y in ("choppy", "between", "trend"):
        print("   day ", y, line([p for p in L if kind(p[1]) == y]))
    print("   how the losers ended normally:", {w: sum(p[0]["why"] == w for p in L) for w in ("stop", "flat", "take")},
          "| came back above zero: %.0f%%" % (100 * np.mean([p[0]["net"] > 0 for p in L])))
    account(T, P)
    return L, real, 100 * (M < real).mean()


def trades(days):
    out = []
    for c in CARDS:
        for t in lab.run(os.path.join(lab.HERE, "cards", c + ".py"), days):
            out.append(dict(t, card=c))
    return out


def main(part):
    Q = [d for d in lab.load() if d.date < lab.SEALED_FROM]
    T, h = trades(Q if part == "second" else [d for d in Q if d.date < lab.HALF]), lab.HALF.isoformat()
    L, real, _ = show([t for t in T if t["date"] < h], Q, "FIRST, before July 2020")
    extra = np.mean([x - lab.COST * t["q"] for t, d, l, x in L])
    go = real > 0 and extra > 0 and tby(L) >= 1
    print("  -> %s" % ("goes on to the second half" if go else "STOP: closing losers at noon does not help; the second half stays unopened"))
    if part != "second" or not go:
        return
    _, r2, _ = show([t for t in T if t["date"] >= h], Q, "SECOND, July 2020 to Dec 2024")
    LL, _, b = show(T, Q, "ALL OLDER YEARS")
    n = 0
    for s in ("SPY", "IWM", "DIA"):
        O = [d for d in C.load(s, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM]
        X = [p for p in pairs(trades(O), O) if p[2]]
        print(" ", s, line(X))
        n += np.mean([x for *_, x in X]) > 0
    g = {"second half above zero": r2 > 0, "t 2 or more": tby(LL) >= 2, "beats 97.5% of made-up": b >= 97.5, "two of three funds": n >= 2}
    print("VERDICT", "HELPS" if all(g.values()) else "DOES NOT HELP ENOUGH", {k: bool(v) for k, v in g.items()})


if __name__ == "__main__":
    main(sys.argv[1])
