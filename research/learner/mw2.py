#!/usr/bin/env python3
"""M AND W, STUDY 2: anywhere in the day, on 1-, 3- and 5-minute charts (W4, 27 Dec 2026; Jose: "maybe the M is on the 1 minute window, not on the 5 ...
retest them, adjust, change"). Fixed before any result. Not a strategy test: no stop, no cost, no trade.
SHAPE, from the sources (Osler and Chang 1995 for swings and timing; TLAP for equality that grows with the pattern; both read by W4's researchers):
  SWING   a high becomes a top only when a FINISHED bar closes CUT below it; mirror for bottoms. When it happened and when it became known are both kept.
  CUT     c x the usual size of one bar on THAT chart (mean high minus low of n-minute bars over the 14 sessions before today). So the shape keeps the same number of
          bars on each chart, which is what a trader sees; on a bigger chart it is bigger and slower.
  M       top H1, bottom L (the neck), top H2, with H1 and H2 no further apart than 25% of the depth (their average minus L).
  LEGS    Jose, 27 Dec, typed in window 4 before any result: "it's not only one candle that forms the peak. Sometimes it's various, going up, going down ... the first
          formation going up of various candles, then going down various candles, then it goes up various candles, and that's when on the M the short is made."
          So each of the three legs (up to H1, down to L, up to H2) takes at least 3 bars of that chart; candles against the leg are allowed, as swings do.
  TURN    Jose's short: the second top has just become known (a finished bar closed CUT below it). The earliest honest moment to act at the second peak.
  BREAK   the first finished bar that closes below the neck, no later after H2 than H2 came after H1. By then H2 is always already known. Both
          markers are judged. W is the same code on the day turned upside down.
CONTEXT  all | reversal: the swing before H1 started at or below the neck (a rise led into the M) | flag: the break is on the trend side already (M: below yesterday's
          close and below VWAP), Brooks' bear flag; for a W his bull flag.
VERSIONS 3 charts x 2 cuts (2 and 3 bars; 5 was dropped from the counts alone, too rare) x 3 contexts x 2 markers = 36 for M and 36 for W. Every one is printed. No other version may be looked at.
MEASURE  as study 1 (mw_study.py): the first event a day from 10:00, the next 60 minutes against the 10 nearest look-alike days at the same minute (six features; for flag, same trend side),
          in ATR14, + = the pattern's way, 200-draw placebo spread.
WORKSHOP 2016-20 only; 2021-24 is not loaded. Pick for M and for W the version with the highest corrected t among those with at least 100 days. If it is under 1.5, STOP: 2021-24
          stays closed for that side.
FINAL    2021-24, once, for the frozen version(s) written in FROZEN below and committed. INFORMATION only if corrected t >= 2.24 (two looks, one-sided 2.5% in all), at least 2 bp,
          and above zero on 2 of SPY, IWM and DIA in the same years. Look-alikes come from the same years only.
Known: the desk's M tests already ran on 2016-2026, so for M even 2021-24 is not fully fresh. Family count: 154 M tries + 8 cells + these 72 versions.
Usage: mw2.py test | counts | workshop | final"""
import multiprocessing as mp
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import credibility as C  # noqa: E402
import lab  # noqa: E402
import mw_study as S  # noqa: E402
import mw_tracker as T1  # noqa: E402

CHARTS, CUTS, CONTEXTS, EQUAL = (1, 3, 5), (2, 3), ("all", "reversal", "flag"), 0.25
LEG, MARKS = 3, ("TURN", "BREAK")
FROZEN = {1: "3-min cut 3 TURN reversal"}   # M only, from the 2016-20 workshop (corrected t 1.65, best of 36); W: best 0.48, STOP


class Swings:
    """Feed finished n-minute bars. .sw = known swings [kind, price, bar it happened, bar it became known]. feed() returns the markers reached on this bar."""

    def __init__(self, side, cut):
        self.s, self.cut, self.i, self.sw, self.d, self.used = side, cut, -1, [], 0, None

    def feed(self, h, l, c):
        s = self.s
        H, L, X = (h, l, c) if s > 0 else (-l, -h, -c)
        self.i += 1
        i = self.i
        if i == 0:
            self.hi, self.hi_i, self.lo, self.lo_i = H, 0, L, 0
            return []
        if self.d >= 0 and H > self.hi:
            self.hi, self.hi_i = H, i
        if self.d <= 0 and L < self.lo:
            self.lo, self.lo_i = L, i
        if self.d >= 0 and X <= self.hi - self.cut:
            self.sw.append(("H", self.hi, self.hi_i, i))
            self.d, self.lo, self.lo_i = -1, L, i
        elif self.d <= 0 and X >= self.lo + self.cut:
            self.sw.append(("L", self.lo, self.lo_i, i))
            self.d, self.hi, self.hi_i = 1, H, i
        w, out = self.sw, []
        if len(w) < 3 or w[-1][0] != "H" or w[-3][0] != "H":
            return out
        h1, lo, h2 = w[-3], w[-2], w[-1]
        start = w[-4][2] if len(w) > 3 else 0
        depth = (h1[1] + h2[1]) / 2 - lo[1]
        if min(h1[2] - start, lo[2] - h1[2], h2[2] - lo[2]) < LEG or abs(h1[1] - h2[1]) > EQUAL * depth:
            return out
        e = dict(i=i, h1=h1[2], lo=lo[2], h2=h2[2], known=h2[3], top=s * h1[1], neck=s * lo[1], depth=depth, led=len(w) > 3 and w[-4][1] <= lo[1])
        if h2[3] == i:
            out.append(dict(e, what="TURN"))
        if X < lo[1] and self.used != h2[2]:
            self.used = h2[2]                                      # one break for each second top
            if i - h2[2] <= h2[2] - h1[2]:
                out.append(dict(e, what="BREAK"))
        return out


def bars(D, n):
    m = 390 // n
    f = lambda x: np.asarray(x, float)[:m * n].reshape(m, n)
    return f(D.h).max(1), f(D.l).min(1), f(D.c)[:, -1]


def breaks(D, n, cut, side, upto=389):
    """Every marker of the day. k = the minute bar whose close finished the chart bar."""
    H, L, X = bars(D, n)
    W, out = Swings(side, cut), []
    for i in range(min(len(X), (upto + 1) // n)):
        out += [dict(e, k=(i + 1) * n - 1) for e in W.feed(H[i], L[i], X[i])]
    return out


def size(prev, n):
    P = prev[-14:]
    return float(np.mean([(b[0] - b[1]).mean() for b in (bars(p, n) for p in P)])) if len(P) == 14 else None


def load(sym, y0, y1):
    return [d for d in C.load(sym, lab.DATA) if lab.FIRST_DAY <= d.date < lab.SEALED_FROM and y0 <= d.date.year <= y1]


def prepare(sym, y0, y1):
    """Study 1's table for these years only, with the first break a day of every version."""
    raw, keep = load(sym, y0, y1), S.C.load
    S.C.load = lambda *_: raw
    try:
        B = S.build(sym)
    finally:
        S.C.load = keep
    days, n_ = B["days"], len(B["days"])
    B["first"] = {}
    for n in CHARTS:
        Z = [size(days[max(0, i - 14):i], n) for i in range(n_)]
        for c in CUTS:
            for s in (1, -1):
                F = {(w, x): np.full(n_, 9999) for w in MARKS for x in CONTEXTS}
                for i, D in enumerate(days):
                    if Z[i] is None or not B["A"][i] > 0:
                        continue
                    for e in breaks(D, n, c * Z[i], s):
                        k = e["k"]
                        if k < S.K0:
                            continue
                        flag = s * (B["C"][i, k] - B["pc"][i]) < 0 and s * (B["C"][i, k] - B["vw"][i, k]) < 0
                        for x, ok in (("all", True), ("reversal", e["led"]), ("flag", flag)):
                            if ok and F[e["what"], x][i] == 9999:
                                F[e["what"], x][i] = k
                for w, x in F:
                    B["first"][s, "%d-min cut %d %s %s" % (n, c, w, x) + ("+" if x == "flag" else "")] = F[w, x]
    return B


def one(a):
    B, key = _B, a
    s, m = key
    F = B["first"][key]
    I = np.where(F <= S.K1)[0]
    if len(I) < 20:
        return key, len(I), None
    B["first"][s, m.split("+")[0]] = F                            # mw_study looks the marker up without its '+'
    val, T0 = S.measure(B, s, m, I, F[I], (S.H,))
    v, w = val[S.H], max(1.0, T0.std(ddof=1))
    bp = 1e4 * np.nanmedian(B["A"] / B["O"][:, 0])
    return key, len(I), (v.mean() * bp, S.t(v), S.t(v) / w, T0.std(ddof=1), 1.5 * w * v.std(ddof=1) / len(v) ** 0.5 * bp)


def table(sym, y0, y1, keys=None):
    global _B
    _B = prepare(sym, y0, y1)
    with mp.get_context("fork").Pool(4) as p:
        R = p.map(one, keys or list(_B["first"]), chunksize=1)
    for (s, m), n, r in R:
        print("%s %s %-28s days %4d" % (sym, "M" if s > 0 else "W", m, n), "" if r is None else "| %+5.1f bp  t %+.2f corrected %+.2f | placebo spread %.2f | 1.5 t is %.1f bp, 2.24 t is %.1f bp" % (r + (r[4] * 2.24 / 1.5,)))
    return R


def plumbing():
    """Does the scoring run and stay near zero when every event sits on a random day? Prints no real result."""
    B = prepare("QQQ", 2016, 2020)
    r, z = np.random.default_rng(8), []
    for (s, m), F in list(B["first"].items()):
        I = np.where(F <= S.K1)[0]
        if len(I) >= 100:
            G = np.full(len(F), 9999)
            J = r.choice(np.where(B["A"] > 0)[0], len(I), replace=False)
            G[J] = F[I]
            B["first"][s, m.split("+")[0]] = G
            v, _ = S.measure(B, s, m.split("+")[0], J, G[J], (S.H,))
            z.append(S.t(v[S.H]))
    print("plumbing: %d versions with events on random days, t mean %+.2f, spread %.2f" % (len(z), np.mean(z), np.std(z)))


def test():
    days, rng, n_, cut = load("QQQ", 2016, 2020), np.random.default_rng(4), 0, 0
    for i in rng.choice(np.arange(20, len(days)), 120, replace=False):
        for n in CHARTS:
            z = size(days[i - 14:i], n)
            for c in CUTS:
                for s in (1, -1):
                    E = breaks(days[i], n, c * z, s)
                    n_ += len(E)
                    for e in E:
                        assert e["h1"] + LEG <= e["lo"] <= e["h2"] - LEG and e["h2"] <= e["known"] <= e["i"]
                    for k in sorted({e["k"] + j for e in E for j in (-1, 0, 1)} | {59, 119, 239}):
                        assert breaks(days[i], n, c * z, s, k) == [e for e in E if e["k"] <= k], (days[i].date, n, c, s, k)
                        cut += 1
    print("1 ok: %d markers, %d cuts of the day on 3 chart sizes: no earlier marker ever changed, and every second top was known before it was used" % (n_, cut))
    D = next(d for i, d in enumerate(days[20:], 20) if len(breaks(d, 1, 2 * size(days[i - 14:i], 1), -1)) >= 2)
    z = 2 * size(days[days.index(D) - 14:days.index(D)], 1)
    a = [(e["k"], e["what"], e["neck"]) for e in breaks(D, 1, z, -1)]
    X = type("X", (), {})()
    X.h, X.l, X.c = -np.asarray(D.l, float), -np.asarray(D.h, float), -np.asarray(D.c, float)
    assert [(e["k"], e["what"], -e["neck"]) for e in breaks(X, 1, z, 1)] == a and len(a) > 1
    print("2 ok: a W is exactly an M on the day turned upside down\nALL OK")


def counts():
    days = load("QQQ", 2016, 2020)
    for n in CHARTS:
        Z = [size(days[max(0, i - 14):i], n) for i in range(len(days))]
        for c in CUTS:
            for s in (1, -1):
                A = [(e, D) for i, D in enumerate(days) if Z[i] for e in breaks(D, n, c * Z[i], s)]
                E, nb = [z for z in A if z[0]["what"] == "TURN"], len({D.date for e, D in A if e["what"] == "BREAK" and S.K0 <= e["k"] <= S.K1})
                gap, dep = np.array([(e["h2"] - e["h1"]) * n for e, _ in E]), np.array([1e4 * e["depth"] / abs(e["neck"]) for e, _ in E])
                nd = len({D.date for e, D in E if S.K0 <= e["k"] <= S.K1})
                print("TURN on %4d days, BREAK on %4d | %d-minute chart, cut %d bars, %s: %.1f a day | minutes between the two %s: usual %.0f (middle half %.0f to %.0f) | depth: usual %.2f%% | led into: %.0f%%" % (
                    nd, nb, n, c, "M" if s > 0 else "W", len(E) / len(days), "tops" if s > 0 else "bottoms", *np.percentile(gap, [50, 25, 75]), np.median(dep) / 100, 100 * np.mean([e["led"] for e, _ in E])))


def main(a):
    if a[:1] == ["test"]:
        test()
        plumbing()
    elif a[:1] == ["counts"]:
        counts()
    elif a[:1] == ["workshop"]:
        R = table("QQQ", 2016, 2020)
        for s, nm in ((1, "M"), (-1, "W")):
            Q = [r for r in R if r[0][0] == s and r[2] and r[1] >= 100]
            b = max(Q, key=lambda r: r[2][2])
            print("BEST %s of %d versions: %s, corrected t %+.2f -> %s" % (nm, len([r for r in R if r[0][0] == s]), b[0][1], b[2][2], "freeze it, commit, then `final`" if b[2][2] >= 1.5 else "under 1.5: STOP, 2021-24 stays closed for this side"))
    elif a[:1] == ["final"]:
        if not FROZEN or not lab.committed(os.path.abspath(__file__)):
            raise SystemExit("refused: freeze the version in FROZEN and commit first")
        for s, m in FROZEN.items():
            for sym in ("QQQ", "SPY", "IWM", "DIA"):
                table(sym, 2021, 2024, [(s, m)])


if __name__ == "__main__":
    main(sys.argv[1:])
