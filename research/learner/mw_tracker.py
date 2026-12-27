#!/usr/bin/env python3
"""THE M AND W TRACKER (W4, 27 Dec 2026). Jose: "pattern recognition, where you can see when a position starts and you follow it, if
it reaches certain markers". It is fed one closed 1-minute bar at a time and can't see any later bar. A W is the same code on the
day turned upside down. It reports markers; it says nothing about profit and places nothing.
MARKERS, in order (M; W is the mirror), sizes in ATR14 = mean true range of the 14 sessions before today:
  PULLBACK  price has dropped 0.10 ATR14 or more below the day's high SO FAR: that high is now the first top
  SECOND    a high back within 0.05% of the first top, 10 to 120 minutes after it: the neck (lowest low between) is fixed
  BREAK     the first close below the neck, within 60 minutes of SECOND
  RETEST    after the break price gets 0.05 ATR14 past the neck and then comes back to it (within 0.05%), within 60 minutes of BREAK
ENDS: BUSTED (a high more than 0.05% above the first top before the break), DEEP (a drop over 0.60 ATR14 before SECOND), LATE (out of time).
After an end, or after RETEST, it waits for the next new high of the day. The sizes are the desk's (trader-desk/m_journal.py, 18 Dec
2026), taken unchanged so that nothing here is tuned (the 0.05 for RETEST is W4's, set before any result: without it a "retest" came one
minute after almost every break); written fresh, not copied, so the two can check each other.
Usage: mw_tracker.py test            truncation, mirror and hand-made checks (no profits)
       mw_tracker.py show YYYY-MM-DD the markers of one day"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab  # noqa: E402

DMIN, DMAX, TOL, GMIN, GMAX, WAIT, AWAY = 0.10, 0.60, 0.0005, 10, 120, 60, 0.05
MARKERS = ("PULLBACK", "SECOND", "BREAK", "RETEST")


class Tracker:
    """side +1 = M (tops), -1 = W (bottoms). feed() returns the marker or end reached on this bar, or None. Events never change."""

    def __init__(self, side, atr):
        self.s, self.atr, self.i, self.hod = side, atr, -1, -1e18
        self.state, self.events = "NONE", []

    def _new(self, i, H):
        self.state, self.t1, self.H1, self.low = "DROP", i, H, 1e18

    def _say(self, what, **k):
        e = dict({"what": what, "k": self.i, "top": self.s * self.H1, "t1": self.t1}, **k)
        self.events.append(e)
        return e

    def feed(self, o, h, l, c):
        s = self.s
        H, L, C = (h, l, c) if s > 0 else (-l, -h, -c)
        self.i += 1
        i, tol, fresh = self.i, TOL * abs(H), H > self.hod
        self.hod = max(self.hod, H)
        st = self.state
        if st == "NONE":
            if fresh:
                self._new(i, H)
            return None
        if st in ("DROP", "ARMED"):
            if st == "ARMED" and H >= self.H1 - tol:
                gap = i - self.t1
                if gap > GMAX:
                    self.state = "NONE"
                    e = self._say("LATE")
                    if fresh:
                        self._new(i, H)
                    return e
                if H > self.H1 + tol:
                    e = self._say("BUSTED")
                    self._new(i, H)
                    return e
                if gap >= GMIN:
                    self.state, self.sec, self.neck = "SECOND", i, self.low
                    return self._say("SECOND", neck=s * self.neck)
                if H > self.H1:                                   # too soon: the same top; the drop must start again
                    self._new(i, H)
                else:
                    self.state, self.low = "DROP", 1e18
                return None
            if H > self.H1:
                self._new(i, H)
                return None
            self.low = min(self.low, L)
            if self.H1 - self.low > DMAX * self.atr:
                self.state = "NONE"
                return self._say("DEEP")
            if st == "DROP" and self.H1 - self.low >= DMIN * self.atr:
                self.state = "ARMED"
                return self._say("PULLBACK")
            return None
        if st == "SECOND":
            if H > self.H1 + tol:
                e = self._say("BUSTED")
                self._new(i, H)
                return e
            if C < self.neck:
                self.state, self.brk, self.away = "BREAK", i, L <= self.neck - AWAY * self.atr
                return self._say("BREAK", neck=s * self.neck)
            if i - self.sec >= WAIT:
                self.state = "NONE"
                return self._say("LATE")
            return None
        self.away = self.away or L <= self.neck - AWAY * self.atr      # BREAK: it must leave the neck before it can come back
        if self.away and i > self.brk and H >= self.neck - tol:
            self.state = "NONE"
            return self._say("RETEST", neck=s * self.neck)
        if i - self.brk >= WAIT:
            self.state = "NONE"
            return self._say("LATE")
        return None


def atr14(prev):
    if len(prev) < 15:
        return None
    P = prev[-15:]
    return float(np.mean([max(b.h.max(), a.c[-1]) - min(b.l.min(), a.c[-1]) for a, b in zip(P, P[1:])]))


def track(D, atr, side, upto=389):
    T = Tracker(side, atr)
    for k in range(upto + 1):
        T.feed(float(D.o[k]), float(D.h[k]), float(D.l[k]), float(D.c[k]))
    return T.events


def _day(px):
    class X:
        pass
    x, p = X(), np.interp(np.arange(390), *zip(*px))
    x.o = x.c = p
    x.h, x.l = p + 0.01, p - 0.01
    return x


def test():
    m = _day([(0, 100), (30, 102), (50, 101.5), (70, 102), (90, 101), (100, 101.49), (120, 100), (389, 99)])
    a = [(e["what"], e["k"]) for e in track(m, 2.0, 1)]
    assert [x for x, _ in a] == list(MARKERS), a
    w = _day([(0, 100)])
    w.o, w.c, w.h, w.l = -m.o, -m.c, -m.l, -m.h
    assert [(e["what"], e["k"]) for e in track(w, 2.0, -1)] == a
    b = _day([(0, 100), (30, 102), (50, 101.5), (75, 104), (389, 104)])
    assert [e["what"] for e in track(b, 2.0, 1)] == ["PULLBACK", "SECOND", "BUSTED"]
    print("1 ok: a drawn M ticks all four markers in order; the same day upside down is the same W; a new high busts it")
    days, n, cut = lab.load(), 0, 0
    pick = np.random.default_rng(3).choice(np.arange(20, len(days)), 150, replace=False)
    for i in pick:
        A = atr14(days[max(0, i - 20):i])
        for s in (1, -1):
            full = track(days[i], A, s)
            n += len(full)
            for k in sorted({e["k"] for e in full} | {60, 150, 240, 330}):
                assert track(days[i], A, s, k) == [e for e in full if e["k"] <= k], (days[i].date, s, k)
                cut += 1
    print("2 ok: %d real days, %d events, %d cuts of the day: no earlier marker ever changed" % (len(pick), n, cut))
    print("ALL OK")


def main(a):
    if a[:1] == ["test"]:
        return test()
    days = lab.load(True)
    i = [d.date.isoformat() for d in days].index(a[1])
    for s, nm in ((1, "M"), (-1, "W")):
        for e in track(days[i], atr14(days[max(0, i - 20):i]), s):
            print(nm, "%02d:%02d" % divmod(571 + e["k"], 60), e["what"], "top" if s > 0 else "bottom", "%.2f" % e["top"], "neck %.2f" % e["neck"] if "neck" in e else "")


if __name__ == "__main__":
    main(sys.argv[1:])
