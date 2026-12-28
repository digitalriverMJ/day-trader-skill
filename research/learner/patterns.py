#!/usr/bin/env python3
"""PATTERN WATCHER (Jose, 28 Dec 2026: "it has to be able to recognise patterns"; "i want 4 looking at it learning"). Names five patterns on QQQ as they form, by code, and logs what QQQ did
15, 30 and 60 minutes later. It sends no order. M and W stay closed as cards; this only watches and counts. Sizes were chosen as round numbers before any look, in parts of G = the average
day's range of the last 20 days in dollars, or of the pattern's own height; the turn that marks a top or dip is a move of 0.12 G.
 M / W      top, dip, second top within a quarter of the height of the first: FORMING once price has come a quarter of the height off the second top; COMPLETE: a close below the dip; BROKEN: a price
            above the higher top; else ends after 120 minutes. W is the mirror.
 RANGE      the last 60 minutes stayed within 0.25 G: FORMING; COMPLETE: a close outside (up or down); no broken state.
 PULLBACK   a leg of 0.30 G or more gives 30 to 60% back: FORMING; COMPLETE: beyond the leg's end again; BROKEN: more than 80% given back.
 SQUEEZE    the Bollinger bands (20 five-minute closes, 2 deviations) are narrower than 0.15 G: FORMING; COMPLETE: a five-minute close outside them.
CHART SIZES (added 28 Dec 12:40, Jose drew a small M on the one-minute chart that this watcher was too coarse to see): M, W and PULLBACK are also followed on 1-, 3- and 5-minute candles. There the
turn that marks a top or dip is twice the average of today's last 60 candles of that size (the last 20 days' average until there are 20 today), all other sizes in the same proportion, times counted in candles. Chart "day" is the wide view above.
Side of a pattern: M down, W up, range and squeeze the way of the break, pullback the way of the leg.
Usage: patterns.py run | past | day YYYY-MM-DD"""
import collections
import datetime as dt
import json
import os
import sys
import time
import urllib.request

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab  # noqa: E402

OUT = os.path.join(lab.OUT, "patterns")


SIZES = (1, 3, 5)


def scale(prev, n):
    """G for candles of n minutes: its 0.12 is twice the usual high-low range of such a candle, in parts of the day's open."""
    x = [np.mean(d.h[:384].reshape(-1, n).max(1) - d.l[:384].reshape(-1, n).min(1)) / d.o[0] if n in (1, 3) else np.mean([d.h[i:i + n].max() - d.l[i:i + n].min() for i in range(0, 380, n)]) / d.o[0] for d in prev[-20:]]
    return 2 * float(np.mean(x)) / .12


class Watch:
    def __init__(self, G, n=0):
        """n = 0: the wide view, fed with minutes; else fed with finished candles of n minutes, M, W and PULLBACK only."""
        self.n = n
        self.G, self.z, self.P, self.live, self.said = G, .12 * G, [], {}, []
        self.H, self.L, self.C, self.dir, self.ext = [], [], [], 0, None

    def _turns(self, k, h, l):
        """Swing points as (minute, price, +1 top / -1 bottom); the last one is still open. -> True when a turn was confirmed."""
        if self.ext is None:
            self.hi, self.lo, self.ext = (k, h), (k, l), 0
            return False
        if self.dir == 0:
            self.hi, self.lo = max(self.hi, (k, h), key=lambda x: x[1]), min(self.lo, (k, l), key=lambda x: x[1])
            if self.hi[1] - self.lo[1] >= self.z:
                self.dir = 1 if self.hi[0] > self.lo[0] else -1
                self.P = [(self.lo[0], self.lo[1], -1)] if self.dir > 0 else [(self.hi[0], self.hi[1], 1)]
                self.ext = self.hi if self.dir > 0 else self.lo
            return False
        x = h if self.dir > 0 else l
        if self.dir * (x - self.ext[1]) > 0:
            self.ext = (k, x)
        back = self.ext[1] - l if self.dir > 0 else h - self.ext[1]
        if back >= self.z and k > self.ext[0]:
            self.P.append((self.ext[0], self.ext[1], self.dir))
            self.dir, self.ext = -self.dir, (k, l if self.dir > 0 else h)
            return True
        return False

    def _say(self, k, name, what, side, key, **v):
        e = dict({"k": k, "pattern": name, "what": what, "side": side, "price": self.C[-1], "key": key}, **{a: round(float(b), 2) for a, b in v.items()})
        self.said.append(e)
        return e

    def feed(self, h, l, c):
        self.H.append(h), self.L.append(l), self.C.append(c)
        if self.n and len(self.C) >= 20:                                                         # the ruler is today's own candle
            self.z = 2 * float(np.mean(np.array(self.H[-60:]) - np.array(self.L[-60:])))
            self.G = self.z / .12
        k, out = len(self.C) - 1, []
        self._turns(k, h, l)
        S = self.P + ([(self.ext[0], self.ext[1], self.dir)] if self.dir else [])                 # with the open end
        for key, p in list(self.live.items()):                                                   # follow what is forming
            s, w = p["side"], None
            if p["name"] in ("M", "W"):
                w = "COMPLETE" if s * (c - p["line"]) > 0 else "BROKEN" if s * ((h if s < 0 else l) - p["dead"]) < 0 else "LATE" if k - p["k"] > 120 else None
            elif p["name"] == "PULLBACK":
                w = "COMPLETE" if s * ((h if s > 0 else l) - p["line"]) > 0 else "BROKEN" if s * ((l if s > 0 else h) - p["dead"]) < 0 else "LATE" if k - p["k"] > 120 else None
            else:
                up, dn = c > p["hi"], c < p["lo"]
                if p["name"] == "SQUEEZE" and k % 5 != 4:
                    up = dn = False
                w, s = ("COMPLETE", 1 if up else -1) if up or dn else ("LATE", 0) if k - p["k"] > 120 else (None, 0)
            if w:
                out.append(self._say(k, p["name"], w, s, key))
                del self.live[key]
        if len(S) >= 3:
            for A, B, C2 in ([S[-3:]] + ([S[-4:-1]] if len(S) > 3 else [])):
                s, ht = -A[2], abs(A[1] - B[1])                                                  # M: A and C2 are tops -> side down
                key = "%s-%d" % ("M" if s < 0 else "W", A[0])
                if not any(e["key"] == key for e in self.said) and A[2] == C2[2] and abs(A[1] - C2[1]) <= .25 * ht and s * (c - C2[1]) >= .25 * ht and s * (c - B[1]) < 0:
                    self.live[key] = {"name": key[0], "side": s, "line": B[1], "dead": max(A[1], C2[1]) if s < 0 else min(A[1], C2[1]), "k": k}
                    out.append(self._say(k, key[0], "FORMING", s, key, first=A[1], middle=B[1], second=C2[1]))
        if len(S) >= 2:
            A, B = (S[-3], S[-2]) if len(S) > 2 else (S[-2], S[-1])                              # the last finished leg
            s, leg, key = B[2], abs(B[1] - A[1]), "P-%d" % B[0]
            back = s * (B[1] - c) / leg if leg else 0
            if leg >= .30 * self.G and .3 <= back <= .6 and not any(e["key"] == key for e in self.said):
                self.live[key] = {"name": "PULLBACK", "side": s, "line": B[1], "dead": B[1] - s * .8 * leg, "k": k}
                out.append(self._say(k, "PULLBACK", "FORMING", s, key, start=A[1], end=B[1]))
        if self.n:
            return out
        free = lambda n: not any(p["name"] == n for p in self.live.values()) and not any(e["pattern"] == n and k - e["k"] < 60 for e in self.said)
        if k >= 60 and free("RANGE"):
            hi, lo = max(self.H[-60:]), min(self.L[-60:])
            if hi - lo <= .25 * self.G:
                self.live["R-%d" % k] = {"name": "RANGE", "side": 0, "hi": hi, "lo": lo, "k": k}
                out.append(self._say(k, "RANGE", "FORMING", 0, "R-%d" % k, top=hi, bottom=lo))
        if k >= 99 and k % 5 == 4 and free("SQUEEZE"):
            x = np.array(self.C[4::5][-20:])
            if 4 * x.std() <= .15 * self.G:
                m, d = x.mean(), 2 * x.std()
                self.live["S-%d" % k] = {"name": "SQUEEZE", "side": 0, "hi": m + d, "lo": m - d, "k": k}
                out.append(self._say(k, "SQUEEZE", "FORMING", 0, "S-%d" % k, top=m + d, bottom=m - d))
        return out


def usual(prev):
    return float(np.mean([(d.h.max() - d.l.min()) / d.o[0] for d in prev[-20:]]))


def later(C, e, end=384):
    """QQQ's move in % 15, 30 and 60 minutes after the event, in the pattern's own direction (plain move when it has none)."""
    s = e["side"] or 1
    return {str(n): round(float(100 * s * (C[e["k"] + n] / e["price"] - 1)), 3) for n in (15, 30, 60) if e["k"] + n < min(len(C), end)}


class All:
    """The wide view and the three candle sizes together; fed with closed minutes. k in the events is the minute at whose close it was seen."""
    def __init__(self, prev, price):
        self.W = {0: Watch(usual(prev) * price)}
        self.W.update({n: Watch(scale(prev, n) * price, n) for n in SIZES})
        self.B, self.said = [], []

    def feed(self, h, l, c):
        self.B.append((h, l, c))
        k, out = len(self.B) - 1, []
        for n, w in self.W.items():
            if n > 1 and (k + 1) % n:
                continue
            b = self.B[-(n or 1):]
            out += [dict(e, k=k, chart="%d min" % n if n else "day") for e in w.feed(max(x[0] for x in b), min(x[1] for x in b), c)]
        self.said += out
        return out


def one(D, prev):
    W = All(prev, float(D.o[0]))
    for i in range(384):
        W.feed(float(D.h[i]), float(D.l[i]), float(D.c[i]))
    return [dict(e, later=later(D.c, e)) for e in W.said]


def past():
    """Days before July 2020 only: a look, no trade rule. Every pattern against always being long at the same minutes."""
    Q = [d for d in lab.load() if d.date < lab.HALF]
    S, B = collections.defaultdict(lambda: collections.defaultdict(list)), collections.defaultdict(lambda: collections.defaultdict(list))
    for i in range(20, len(Q)):
        for e in one(Q[i], Q[i - 20:i]):
            for n, x in e["later"].items():
                S[e["chart"], e["pattern"], e["what"]][n].append(x)
                B[e["chart"], e["pattern"], e["what"]][n].append(x * (e["side"] or 1))
    print("%d days | average move in the pattern's direction, in hundredths of a percent, with its error; cost of a trade is about 1" % (len(Q) - 20))
    for key in sorted(S):
        print("%-5s %-9s %-9s %6d | " % (key + (len(S[key]["15"]),)) + " | ".join("%s min %+5.1f (%.1f) up-rate %.0f%%" % (n, 100 * np.mean(S[key][n]), 100 * np.std(S[key][n]) / len(S[key][n]) ** .5,
              100 * np.mean(np.array(S[key][n]) > 0)) for n in ("15", "30", "60")))


def bars(day):
    """Today's closed minutes from the free feed, 09:30 on, holes filled flat."""
    t0 = dt.datetime.combine(day, dt.time(9, 30), lab.NY)
    u = "https://data.alpaca.markets/v2/stocks/QQQ/bars?timeframe=1Min&feed=iex&limit=1000&start=" + t0.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with urllib.request.urlopen(urllib.request.Request(u, headers={"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"}), timeout=20) as r:
        R = {int((dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")) - t0).total_seconds() // 60): b for b in json.load(r).get("bars") or []}
    now, out, last = int((dt.datetime.now(lab.NY) - t0).total_seconds() // 60), [], None
    for k in range(min(now, 390)):
        b = R.get(k)
        last = b["c"] if b else last
        if last is not None:
            out.append((b["h"], b["l"], b["c"]) if b else (last, last, last))
    return out


def run():
    """Live: every closed minute until 15:54, then the outcomes. Lines go to patterns/<day>.jsonl; no order is ever sent. CALLS (patterns/calls_<day>.json) are named patterns with two prices to watch."""
    day = dt.datetime.now(lab.NY).date()
    os.makedirs(OUT, exist_ok=True)
    prev = [d for y in (day.year - 1, day.year) for d in lab.load_year(y) if d.date < day]
    f, calls = os.path.join(OUT, "%s.jsonl" % day), os.path.join(OUT, "calls_%s.json" % day)
    W, seen, told = None, 0, set()
    hm = lambda k: "%02d:%02d" % divmod(571 + k, 60)
    while True:
        try:
            B = bars(day)
        except Exception as e:
            print("PATTERN NOTE | bars: %r" % e, flush=True)
            time.sleep(20)
            continue
        if B and W is None:
            W = All(prev, B[0][2])
        while W and seen < len(B):
            for e in W.feed(*B[seen]):
                e["by"] = hm(e["k"])
                print("PATTERN %s | %s chart | %s %s at %.2f %s" % (e["by"], e["chart"], e["pattern"], e["what"], e["price"], {a: e[a] for a in ("first", "middle", "second", "top", "bottom") if a in e}), flush=True)
            for c in json.load(open(calls)) if os.path.exists(calls) else []:
                h, l, x = B[seen]
                w = "COMPLETE" if c["side"] * (x - c["line"]) > 0 else "DEAD" if c["side"] * ((h if c["side"] < 0 else l) - c["dead"]) < 0 else None
                if w and c["name"] not in told and hm(seen) > c["written"]:
                    told.add(c["name"])
                    print("CALL %s | %s: %s at %.2f" % (hm(seen), c["name"], w, x), flush=True)
            seen += 1
        now = dt.datetime.now(lab.NY)
        if now.time() >= dt.time(15, 56):
            C = [b[2] for b in B]
            with open(f, "w") as g:
                for e in W.said if W else []:
                    g.write(json.dumps(dict(e, later=later(C, e))) + "\n")
            for c in json.load(open(calls)) if os.path.exists(calls) else []:
                if c["name"] not in told:
                    print("CALL 15:54 | %s: NEITHER by the end of the day, %.2f" % (c["name"], C[-1]), flush=True)
            return
        time.sleep(62 - now.second if now.second > 4 else 5)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run()
    elif sys.argv[1] == "past":
        past()
    elif sys.argv[1] == "day":
        d = dt.date.fromisoformat(sys.argv[2])
        Y = [x for y in (d.year - 1, d.year) for x in lab.load_year(y)]
        i = [x.date for x in Y].index(d)
        for e in one(Y[i], Y[i - 20:i]):
            print("%02d:%02d" % divmod(570 + e["k"] + 1, 60), {a: b for a, b in e.items() if a != "k"})
