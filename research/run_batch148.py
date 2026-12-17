"""Batch 148: the trader's EMA cards on QQQ, same day, to choose a strategy for window 4 (the EMA paper account).
Pre-registration: research/batch148_prereg.md (committed and pushed before this code was written or run).
Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/, a card, a
scheduled task or a live runner. Results go to trader/research/ (outside git).

Cards (fixed in the pre-registration): E1 (control), E1-200, E7, E3, E5, E4, E8, E2; each OWN (the card's own exit)
and T100 (plus the +$100 take per line); 1, 2 and 3 cents a share a side. Baseline for the pass rule: JB1-V7 from
batch 145's engine (run_batch145.run_job) unchanged; control for every card: E1 (same exit mode, same cost).
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch148.py > trader/research/batch148_out.txt
       B148_SMOKE=1 ... (a few months, no JB-1 baseline, crash check only)
"""
import bisect
import datetime as dt
import math
import multiprocessing as mp
import os
import random
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import run_batch88 as b88  # noqa: E402

_LOADED = {}
_orig_load = b88.load


def _cached_load():
    if "days" not in _LOADED:
        _LOADED["days"] = _orig_load()
    return _LOADED["days"]


b88.load = _cached_load

SEED = 148
RISK, DAY_LIMIT, TAKE = 100.0, 750.0, 100.0
BP = 200000.0                    # buying-power cap on a line's notional (Judgment, pre-registered)
FLAT_M = 954                     # 15:54
COSTS = (0.01, 0.02, 0.03)
PASS_COST = 0.02
IS_P = (dt.date(2016, 1, 1), dt.date(2022, 12, 31))
OOS_P = (dt.date(2023, 1, 1), dt.date(2099, 1, 1))
H1_P = (dt.date(2016, 1, 1), dt.date(2020, 12, 31))
H2_P = (dt.date(2021, 1, 1), dt.date(2099, 1, 1))
FULL_P = (dt.date(2000, 1, 1), dt.date(2099, 1, 1))
PERIODS = (("FULL", FULL_P), ("IS", IS_P), ("OOS", OOS_P), ("16-20", H1_P), ("21-26", H2_P))
OOS_YEARS = (2023, 2024, 2025, 2026)
NCHK = 40
CARDS = ("E1", "E1-200", "E7", "E3", "E5", "E4", "E8", "E2")
MODES = ("OWN", "T100")
NLINES = len(CARDS) * len(MODES)
BOOT_NEED = 1.0 - 0.05 / NLINES
REPEAT = {"E8": "REPEAT of C6 (batch 71 EMA9 x VWAP)",
          "E4": "partial repeat of C35 (batch 120 EB), C4 (batch 65 S23-3), C40 (F1 dip)",
          "E2": "partial repeat of C35 / C4 / C40 (pullback to the 20 EMA)",
          "E5": "partial repeat of C40 (pullback in a rising EMA stack)"}
# fill windows (minute of day, [lo, hi)); None = only the signal windows and the 15:54 flat apply
WIN = {"E3": ((570, 750), (900, 954)), "E4": ((600, 720),), "E5": ((600, 690), (840, 930))}
MAXTR = {"E4": 1}


# ---------------------------------------------------------------- EMA, bars, VWAP (section 2 of the card document)

class EMA:
    """alpha 2 / (n + 1), seed = simple mean of the first n closes, usable from the 3n-th value on."""

    def __init__(self, n):
        self.n, self.a = n, 2.0 / (n + 1)
        self.buf, self.val, self.cnt = [], None, 0

    def push(self, c):
        self.cnt += 1
        if self.val is None:
            self.buf.append(c)
            if len(self.buf) == self.n:
                self.val = sum(self.buf) / self.n
        else:
            self.val = self.a * c + (1.0 - self.a) * self.val
        return self.val if self.cnt >= 3 * self.n else None

    def state(self):
        return (list(self.buf), self.val, self.cnt)

    def restore(self, s):
        self.buf, self.val, self.cnt = list(s[0]), s[1], s[2]


def vwap_line(bars):
    """The desk's session VWAP (desk_index.vwap_line): cumulative typical price x volume."""
    pv = vv = 0.0
    out = []
    for b in bars:
        pv += (b["h"] + b["l"] + b["c"]) / 3.0 * b["v"]
        vv += b["v"]
        out.append(pv / vv if vv else b["c"])
    return out


def buckets(bars, w):
    """Point-in-time buckets of w minutes from 09:30 (empty buckets skipped). T = clock end (minute of day)."""
    out, cur = [], None
    for j, x in enumerate(bars):
        bk = (x["m"] - 570) // w
        if cur is None or cur["bk"] != bk:
            if cur is not None:
                out.append(cur)
            cur = {"bk": bk, "T": min(570 + w * (bk + 1), 960), "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"],
                   "v": x["v"], "j1": j}
        else:
            cur["h"] = max(cur["h"], x["h"])
            cur["l"] = min(cur["l"], x["l"])
            cur["c"] = x["c"]
            cur["v"] += x["v"]
            cur["j1"] = j
    if cur is not None:
        out.append(cur)
    return out


class Series:
    """One timeframe, continuous across sessions (no 09:30 reset)."""

    def __init__(self, w, ns):
        self.w, self.ns = w, ns
        self.d, self.T, self.o, self.h, self.l, self.c, self.v, self.vw = [], [], [], [], [], [], [], []
        self.E = {n: EMA(n) for n in ns}
        self.e = {n: [] for n in ns}
        self.dstart, self.dend = {}, {}

    def add(self, d, bars, now_m=None):
        vwl = vwap_line(bars)
        for b in buckets(bars, self.w):
            if now_m is not None and b["T"] > now_m:
                break
            if d not in self.dstart:
                self.dstart[d] = len(self.c)
            self.d.append(d)
            self.T.append(b["T"])
            self.o.append(b["o"])
            self.h.append(b["h"])
            self.l.append(b["l"])
            self.c.append(b["c"])
            self.v.append(b["v"])
            self.vw.append(vwl[b["j1"]])
            for n in self.ns:
                self.e[n].append(self.E[n].push(b["c"]))
            self.dend[d] = len(self.c)

    def mark(self):
        return len(self.c), {n: self.E[n].state() for n in self.ns}

    def rollback(self, mk):
        k, st = mk
        for arr in (self.d, self.T, self.o, self.h, self.l, self.c, self.v, self.vw):
            del arr[k:]
        for n in self.ns:
            del self.e[n][k:]
            self.E[n].restore(st[n])
        for dd in [x for x, i in self.dstart.items() if i >= k]:
            del self.dstart[dd]
            self.dend.pop(dd, None)

    def last_at(self, d, Tq):
        """Index of the last bar CLOSED by minute Tq of day d (today's bars with T <= Tq, else the last earlier one)."""
        i0 = self.dstart.get(d)
        if i0 is None:
            k = len(self.c) - 1
            while k >= 0 and self.d[k] > d:
                k -= 1
            return k
        i1 = self.dend.get(d, len(self.c))
        return bisect.bisect_right(self.T, Tq, i0, i1) - 1

    def today(self, d):
        i0 = self.dstart.get(d)
        return range(0) if i0 is None else range(i0, self.dend.get(d, len(self.c)))


def new_series():
    return Series(5, (8, 9, 20, 21, 50, 200)), Series(15, (9, 20)), Series(60, (8, 21))


class View:
    def __init__(self, S5, S15, S60, d, day1, prevH, prevL):
        self.S5, self.S15, self.S60, self.d, self.day1, self.prevH, self.prevL = S5, S15, S60, d, day1, prevH, prevL


# ---------------------------------------------------------------- the cards (events at a 5-minute close)

def cdown(x):
    return math.floor(x * 100 + 1e-6) / 100.0


def cup(x):
    return math.ceil(x * 100 - 1e-6) / 100.0


def stopr(x, side):
    """Stop rounded to the cent away from the entry."""
    return cdown(x) if side > 0 else cup(x)


def rising(e, g, k=3):
    return g - k >= 0 and e[g] is not None and e[g - k] is not None and e[g] > e[g - k]


def falling(e, g, k=3):
    return g - k >= 0 and e[g] is not None and e[g - k] is not None and e[g] < e[g - k]


def ev_new():
    return {"x": {}, "o": None, "sw": {}}


def ev_clean(ev):
    return ev if (ev["x"] or ev["o"] or ev["sw"]) else None


def card_e1(V, g, kind):
    """E1, E1-200, E7 (signal at the close of 5-minute bar g)."""
    S = V.S5
    if g < 1:
        return None
    e9, e20 = S.e[9], S.e[20]
    if None in (e9[g], e20[g], e9[g - 1], e20[g - 1]):
        return None
    ev = ev_new()
    T, c, h, lo = S.T[g], S.c[g], S.h[g], S.l[g]
    xdn = e9[g] < e20[g] and e9[g - 1] >= e20[g - 1]
    xup = e9[g] > e20[g] and e9[g - 1] <= e20[g - 1]
    if xdn:
        ev["x"][1] = "cross"
    if xup:
        ev["x"][-1] = "cross"
    wend = 930 if kind == "E7" else 900
    if S.d[g - 1] == S.d[g] and 585 <= T <= wend:
        for side, ok in ((1, xup and c > e20[g]), (-1, xdn and c < e20[g])):
            if not ok:
                continue
            if kind == "E1-200":
                e200 = S.e[200][g]
                if e200 is None or not (side * (c - e200) > 0):
                    continue
            if kind == "E7":
                if not (side * (c - S.vw[g]) > 0):
                    continue
            level = cup(h + 0.01) if side > 0 else cdown(lo - 0.01)
            stop = stopr(lo - 0.01 if side > 0 else h + 0.01, side)
            if kind == "E7":
                hard = stopr(level * (1 - 0.01 * side), side)
                stop = max(stop, hard) if side > 0 else min(stop, hard)
            ev["o"] = (side, "stop", level, stop, T + 5, (), 0.0)
    return ev_clean(ev)


def card_e8(V, g):
    S = V.S5
    if g < 1 or S.d[g - 1] != S.d[g]:
        return None
    e9 = S.e[9]
    if e9[g] is None or e9[g - 1] is None:
        return None
    ev = ev_new()
    T = S.T[g]
    up = e9[g] > S.vw[g] and e9[g - 1] <= S.vw[g - 1]
    dn = e9[g] < S.vw[g] and e9[g - 1] >= S.vw[g - 1]
    if dn:
        ev["x"][1] = "cross"
    if up:
        ev["x"][-1] = "cross"
    if 580 <= T <= 930:
        if up:
            ev["o"] = (1, "mkt", None, stopr(S.l[g] - 0.01, 1), T, (), 0.0)
        elif dn:
            ev["o"] = (-1, "mkt", None, stopr(S.h[g] + 0.01, -1), T, (), 0.0)
    return ev_clean(ev)


def card_e3(V, g):
    S = V.S5
    e8, e21 = S.e[8], S.e[21]
    ev = ev_new()
    T = S.T[g]
    # swing trail info (a swing at bar g-1, known at g's close)
    if g >= 2:
        if S.l[g - 1] < S.l[g - 2] and S.l[g - 1] < S.l[g]:
            ev["sw"][1] = (stopr(S.l[g - 1] - 0.01, 1), S.T[g - 1])
        if S.h[g - 1] > S.h[g - 2] and S.h[g - 1] > S.h[g]:
            ev["sw"][-1] = (stopr(S.h[g - 1] + 0.01, -1), S.T[g - 1])
    for side in (1, -1):
        def zone(i):
            if e8[i] is None or e21[i] is None:
                return False
            return (S.c[i] <= e8[i] and S.c[i] >= e21[i]) if side > 0 else (S.c[i] >= e8[i] and S.c[i] <= e21[i])
        r = 0
        while r < 5 and g - r >= 0 and zone(g - r):
            r += 1
        if not (2 <= r <= 4):
            continue
        s = g - r
        if s - 3 < 0 or None in (e8[s], e21[s], e8[s - 3], e21[s - 3]):
            continue
        gap, gap3 = side * (e8[s] - e21[s]), side * (e8[s - 3] - e21[s - 3])
        trend = rising if side > 0 else falling
        if not (gap > 0 and trend(e8, s) and trend(e21, s) and gap > gap3):
            continue
        zb = range(s + 1, g + 1)
        if side > 0:
            level = cup(max(S.h[i] for i in zb) + 0.01)
            stop = stopr(min(min(S.l[i] for i in zb), e21[g]) - 0.01, 1)
        else:
            level = cdown(min(S.l[i] for i in zb) - 0.01)
            stop = stopr(max(max(S.h[i] for i in zb), e21[g]) + 0.01, -1)
        R = abs(level - stop)
        k60 = V.S60.last_at(V.d, T)
        if k60 >= 0 and V.S60.e[8][k60] is not None and V.S60.e[21][k60] is not None:
            a, b = V.S60.e[8][k60], V.S60.e[21][k60]
            if side > 0:
                edge = min(a, b)
                if level < edge and edge - level < 2 * R:
                    continue
            else:
                edge = max(a, b)
                if level > edge and level - edge < 2 * R:
                    continue
        ev["o"] = (side, "stop", level, stop, T + 5, (), 0.0)
    return ev_clean(ev)


def card_e5_exit(V, g):
    S = V.S5
    e21 = S.e[21][g]
    if e21 is None:
        return None
    ev = ev_new()
    if S.c[g] < e21:
        ev["x"][1] = "close<EMA21"
    if S.c[g] > e21:
        ev["x"][-1] = "close>EMA21"
    return ev_clean(ev)


def e5_setup(S, k, side):
    if k < 3:
        return False
    e9, e21, e50 = S.e[9][k], S.e[21][k], S.e[50][k]
    if None in (e9, e21, e50):
        return False
    tr = rising if side > 0 else falling
    stack = (e9 > e21 > e50) if side > 0 else (e9 < e21 < e50)
    above = side * (S.c[k] - e21) > 0 and side * (S.c[k] - e50) > 0
    return stack and above and tr(S.e[9], k) and tr(S.e[21], k) and tr(S.e[50], k)


def card_e5_trig(V, i):
    """1-minute trigger at bar i (known at the open of bar i + 1)."""
    B = V.day1
    if i < 20:
        return None
    bi = B[i]
    body = bi["c"] - bi["o"]
    if body == 0:
        return None
    side = 1 if body > 0 else -1
    S = V.S5
    cache = {}

    def lv(b):
        if b not in cache:
            cache[b] = S.last_at(V.d, B[b]["m"])
        return cache[b]

    def e21(b):
        k = lv(b)
        return S.e[21][k] if k >= 0 else None

    def avgv(b):
        return sum(B[q]["v"] for q in range(b - 20, b)) / 20.0 if b >= 20 else float("inf")

    ei = e21(i)
    if ei is None or not side * (bi["c"] - ei) > 0 or not bi["v"] > avgv(i):
        return None
    ki = lv(i)
    if not e5_setup(S, ki, side):
        return None

    def cand(b):
        eb = e21(b)
        x = B[b]
        return eb is not None and side * (x["c"] - x["o"]) > 0 and side * (x["c"] - eb) > 0 and x["v"] > avgv(b) \
            and e5_setup(S, lv(b), side)

    fired = None
    a = i - 1
    while a >= 0 and bi["m"] - B[a]["m"] <= 5:
        ea = e21(a)
        xa = B[a]
        armed = ea is not None and ((xa["l"] <= ea and xa["c"] >= ea) if side > 0 else (xa["h"] >= ea and xa["c"] <= ea))
        if armed:
            ok = True
            for b in range(a + 1, i):
                eb = e21(b)
                if eb is None or side * (B[b]["c"] - eb) < 0 or cand(b):
                    ok = False
                    break
            if ok:
                fired = a
                break
        a -= 1
    if fired is None:
        return None
    ext = min(B[q]["l"] for q in range(fired, i + 1)) if side > 0 else max(B[q]["h"] for q in range(fired, i + 1))
    sw = stopr(ext - 0.01 * side, side)
    s50 = stopr(S.e[50][ki], side)
    stop = max(sw, s50) if side > 0 else min(sw, s50)
    ev = ev_new()
    ev["o"] = (side, "mkt", None, stop, None, (), 0.0)
    return ev


def card_e4(V, g):
    S = V.S5
    T = S.T[g]
    if not (605 <= T <= 715) or g < 2 or S.d[g - 2] != S.d[g]:
        return None
    orb = [x for x in V.day1 if x["m"] < 600]
    if not orb:
        return None
    ORH, ORL = max(x["h"] for x in orb), min(x["l"] for x in orb)
    e20 = S.e[20]
    if None in (e20[g], e20[g - 1]):
        return None
    c, o = S.c[g], S.o[g]
    ev = ev_new()
    if c > ORH and (S.l[g - 1] <= e20[g - 1] or S.l[g] <= e20[g]) and c > e20[g] and c > o:
        stop = stopr(min(S.l[g - 2], S.l[g - 1], S.l[g]) - 0.01, 1)
        ev["o"] = (1, "mkt", None, stop, T, (V.prevH,) if V.prevH is not None else (), 2.0)
    elif c < ORL and (S.h[g - 1] >= e20[g - 1] or S.h[g] >= e20[g]) and c < e20[g] and c < o:
        stop = stopr(max(S.h[g - 2], S.h[g - 1], S.h[g]) + 0.01, -1)
        ev["o"] = (-1, "mkt", None, stop, T, (V.prevL,) if V.prevL is not None else (), 2.0)
    return ev_clean(ev)


def card_e2(V, g):
    S = V.S5
    e9, e20 = S.e[9], S.e[20]
    if g < 13 or e9[g] is None or e20[g] is None:
        return None
    ev = ev_new()
    T, c = S.T[g], S.c[g]
    if c < e9[g]:
        ev["x"][1] = "close<EMA9"
    if c > e9[g]:
        ev["x"][-1] = "close>EMA9"
    if not (585 <= T <= 930):
        return ev_clean(ev)
    k15 = V.S15.last_at(V.d, T)
    if k15 < 0 or V.S15.e[9][k15] is None or V.S15.e[20][k15] is None:
        return ev_clean(ev)
    f9, f20 = V.S15.e[9][k15], V.S15.e[20][k15]
    # tangled: sign changes of e9 - e20 over the last 12 bars
    sg = []
    for i in range(g - 11, g + 1):
        if e9[i] is None or e20[i] is None:
            return ev_clean(ev)
        sg.append(1 if e9[i] > e20[i] else (-1 if e9[i] < e20[i] else 0))
    flips = sum(1 for a, b in zip(sg, sg[1:]) if a != b)
    if flips >= 2:
        return ev_clean(ev)
    for side in (1, -1):
        tr = rising if side > 0 else falling
        if not (side * (e9[g] - e20[g]) > 0 and tr(e9, g) and tr(e20, g) and side * (f9 - f20) > 0):
            continue
        if not side * (c - e9[g]) > 0 or side * (c - S.vw[g]) < 0:
            continue
        r = 0
        while r < 13:
            i = g - 1 - r
            if i < 0 or e9[i] is None or e20[i] is None:
                break
            inz = (S.c[i] <= e9[i] and S.c[i] >= e20[i]) if side > 0 else (S.c[i] >= e9[i] and S.c[i] <= e20[i])
            if not inz:
                break
            r += 1
        if not (1 <= r <= 12):
            continue
        run = range(g - r, g + 1)
        if side > 0:
            level = cup(S.h[g] + 0.01)
            stop = stopr(min(S.l[i] for i in run) - 0.05, 1)
        else:
            level = cdown(S.l[g] - 0.01)
            stop = stopr(max(S.h[i] for i in run) + 0.05, -1)
        R = abs(level - stop)
        today = [x for x in V.day1 if x["m"] < T]
        if side > 0:
            lv = [max(x["h"] for x in today)] if today else []
            if V.prevH is not None:
                lv.append(V.prevH)
            if any(level < z < level + 2 * R for z in lv):
                continue
        else:
            lv = [min(x["l"] for x in today)] if today else []
            if V.prevL is not None:
                lv.append(V.prevL)
            if any(level - 2 * R < z < level for z in lv):
                continue
        ev["o"] = (side, "stop", level, stop, T + 5, (), 0.0)
    return ev_clean(ev)


def ev5(card, V, g):
    if card in ("E1", "E1-200", "E7"):
        return card_e1(V, g, card)
    if card == "E8":
        return card_e8(V, g)
    if card == "E3":
        return card_e3(V, g)
    if card == "E5":
        return card_e5_exit(V, g)
    if card == "E4":
        return card_e4(V, g)
    if card == "E2":
        return card_e2(V, g)
    raise ValueError(card)


def day_events(V, bars, cards=CARDS):
    """{card: {j: [events]}} for one day: 5-minute events at the first 1-minute open at/after the bucket's end,
    E5's 1-minute triggers at the next open."""
    S = V.S5
    out = {c: {} for c in cards}
    ms = [b["m"] for b in bars]
    for g in S.today(V.d):
        j = bisect.bisect_left(ms, S.T[g])
        if j >= len(bars):
            continue
        for c in cards:
            ev = ev5(c, V, g)
            if ev is not None:
                out[c].setdefault(j, []).append(ev)
    if "E5" in cards:
        for j in range(1, len(bars)):
            if not in_win("E5", bars[j]["m"]):
                continue
            ev = card_e5_trig(V, j - 1)
            if ev is not None:
                ev["o"] = ev["o"][:4] + (bars[j]["m"],) + ev["o"][5:]
                out["E5"].setdefault(j, []).append(ev)
    return out


# ---------------------------------------------------------------- the simulator (batch 108's fill order)

def in_win(card, m):
    w = WIN.get(card)
    return w is None or any(lo <= m < hi for lo, hi in w)


def sim_day(card, d, bars, F, EV, cost, t100):
    """Rows (d, entry j, side, pnl, why, P, q, S0, x, risk, take, capped, entry minute)."""
    rows = []
    pos = None
    work = None
    realised = 0.0
    ntr = 0
    maxtr = MAXTR.get(card, 10 ** 6)

    def close(x, why):
        nonlocal pos, realised
        p = pos["s"] * (x - pos["P"]) * pos["q"] - 2 * cost * pos["q"]
        realised += p
        rows.append((d, pos["j"], pos["s"], p, why, pos["P"], pos["q"], pos["S0"], x, pos["risk"], pos["tk"],
                     pos["cap"], pos["m"]))
        pos = None

    def enter(j, P, o, ref, by_stop):
        nonlocal pos, ntr
        side, _k, _lv, S, _u, room, tgtR = o
        m = bars[j]["m"]
        if not in_win(card, m) or ntr >= maxtr:
            return False
        if max(0.0, -realised) + RISK > DAY_LIMIT:
            return False
        if not side * (P - S) > 0 or not side * (ref - S) > 0:
            return False
        q = int(math.floor(RISK / abs(ref - S) + 1e-9))
        qbp = int(math.floor(BP / P))
        cap = q > qbp
        q = min(q, qbp)
        if q < 1:
            return False
        R = abs(P - S)
        tk = None
        if tgtR:
            tgt = P + side * tgtR * R
            if any(side * (z - P) > 0 and side * (tgt - z) > 0 for z in room):
                return False
            tk = tgt
        if t100:
            t1 = P + side * TAKE / q
            tk = t1 if tk is None else (min(tk, t1) if side > 0 else max(tk, t1))
        pos = {"s": side, "P": P, "q": q, "S": S, "S0": S, "tk": tk, "j": j, "m": m, "risk": q * R, "cap": cap,
               "bystop": by_stop}
        ntr += 1
        return True

    for j in range(len(bars)):
        b = bars[j]
        m = b["m"]
        evs = EV.get(j, ())
        if pos is not None and j == F:
            close(b["o"], "flat")
        if j >= F:
            break
        # exits and trail at this open
        if pos is not None:
            why = None
            for ev in evs:
                if pos["s"] in ev["x"] and why is None:
                    why = ev["x"][pos["s"]]
                sw = ev["sw"].get(pos["s"])
                if sw is not None and sw[1] > pos["m"] and pos["s"] * (sw[0] - pos["S"]) > 0:
                    pos["S"] = sw[0]
            if why is not None:
                close(b["o"], "signal")
        if pos is not None:
            s = pos["s"]
            if s * (b["o"] - pos["S"]) <= 0:
                close(b["o"], "stop")
            elif pos["tk"] is not None and s * (b["o"] - pos["tk"]) >= 0:
                close(b["o"], "take")
        # new orders at this open (the last one wins)
        for ev in evs:
            o = ev["o"]
            if o is None:
                continue
            if o[1] == "mkt":
                work = None
                if pos is None:
                    enter(j, b["o"], o, b["o"], False)
            else:
                work = o if pos is None else None
        if pos is not None:
            work = None
        # a working stop order
        if pos is None and work is not None:
            if m >= work[4]:
                work = None
            else:
                side, lv = work[0], work[2]
                hit = (b["h"] >= lv) if side > 0 else (b["l"] <= lv)
                if hit:
                    P = max(lv, b["o"]) if side > 0 else min(lv, b["o"])
                    o = work
                    work = None
                    enter(j, P, o, lv, True)
        # inside the bar
        if pos is not None:
            s = pos["s"]
            if (s > 0 and b["l"] <= pos["S"]) or (s < 0 and b["h"] >= pos["S"]):
                close(pos["S"], "stop")
            elif not (pos["bystop"] and pos["j"] == j) and pos["tk"] is not None and \
                    ((s > 0 and b["h"] >= pos["tk"]) or (s < 0 and b["l"] <= pos["tk"])):
                close(pos["tk"], "take")
    if pos is not None:
        close(bars[-1]["c"], "end")
    return rows


# ---------------------------------------------------------------- shared state for workers

G = {}


def sim_job(job):
    card, mode, cost = job
    rows = []
    for d in G["dates"]:
        bars = G["days"][d]
        F = next((i for i, x in enumerate(bars) if x["m"] >= FLAT_M), len(bars))
        rows += sim_day(card, d, bars, F, G["EV"][card].get(d, {}), cost, mode == "T100")
    return job, rows


def events_job(dlist):
    out = {}
    S5, S15, S60 = G["S"]
    for d in dlist:
        V = View(S5, S15, S60, d, G["days"][d], *G["prev"][d])
        out[d] = day_events(V, G["days"][d])
    return out


def brute_day(d):
    """Causal check: every event recomputed from the raw 1-minute bars visible at each minute."""
    srt = G["srt"]
    k = srt.index(d)
    S5, S15, S60 = new_series()
    for p in srt[:k]:
        for S in (S5, S15, S60):
            S.add(p, G["days"][p])
    marks = [S.mark() for S in (S5, S15, S60)]
    prevd = srt[k - 1] if k else None
    prevH = max(x["h"] for x in G["days"][prevd]) if prevd else None
    prevL = min(x["l"] for x in G["days"][prevd]) if prevd else None
    bars = G["days"][d]
    out = {c: {} for c in CARDS}
    for j in range(len(bars)):
        m = bars[j]["m"]
        vis = bars[:j]
        for S, mk in zip((S5, S15, S60), marks):
            S.rollback(mk)
            S.add(d, vis, now_m=m)
        V = View(S5, S15, S60, d, vis, prevH, prevL)
        mprev = bars[j - 1]["m"] if j else -1
        newg = [g for g in S5.today(d) if mprev < S5.T[g] <= m]
        for c in CARDS:
            evs = [ev for ev in (ev5(c, V, g) for g in newg) if ev is not None]
            if c == "E5" and j >= 1 and in_win("E5", m):
                ev = card_e5_trig(V, j - 1)
                if ev is not None:
                    ev["o"] = ev["o"][:4] + (m,) + ev["o"][5:]
                    evs.append(ev)
            if evs:
                out[c][j] = evs
    return d, out, len(bars)


def same_ev(a, b):
    def norm(x):
        if isinstance(x, float):
            return round(x, 9)
        if isinstance(x, (list, tuple)):
            return tuple(norm(y) for y in x)
        if isinstance(x, dict):
            return tuple(sorted((k, norm(v)) for k, v in x.items()))
        return x
    return norm(a) == norm(b)


# ---------------------------------------------------------------- measures

def in_(d, p):
    return p[0] <= d <= p[1]


def maxdd_arr(a):
    cum = np.cumsum(a)
    peak = np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]
    return float(np.max(peak - cum)) if len(a) else 0.0


def daily(rows, dates):
    ix = {d: i for i, d in enumerate(dates)}
    a = np.zeros(len(dates))
    for r in rows:
        if r[0] in ix:
            a[ix[r[0]]] += r[3]
    return a


def tstat(xs):
    xs = np.asarray(xs, float)
    if len(xs) < 2:
        return 0.0
    sd = xs.std(ddof=1)
    return float(xs.mean() / (sd / math.sqrt(len(xs)))) if sd > 0 else 0.0


def stats(rows, dates, per):
    ds = [d for d in dates if in_(d, per)]
    rr = [r for r in rows if in_(r[0], per)]
    a = daily(rr, ds)
    p = np.array([r[3] for r in rr]) if rr else np.zeros(0)
    Rv = np.array([r[3] / r[9] for r in rr if r[9] > 0]) if rr else np.zeros(0)
    w, lz = p[p > 0], p[p <= 0]
    Rw = np.array([r[3] / r[9] for r in rr if r[9] > 0 and r[3] > 0])
    Rl = np.array([r[3] / r[9] for r in rr if r[9] > 0 and r[3] <= 0])
    n = len(rr)
    return {"n": n, "win": 100.0 * len(w) / n if n else 0.0, "aw": float(Rw.mean()) if len(Rw) else 0.0,
            "al": float(Rl.mean()) if len(Rl) else 0.0,
            "pf": float(w.sum() / -lz.sum()) if len(lz) and lz.sum() < 0 else float("inf") if len(w) else 0.0,
            "exp": float(p.mean()) if n else 0.0, "expR": float(Rv.mean()) if len(Rv) else 0.0,
            "tot": float(p.sum()), "day": float(a.mean()) if len(a) else 0.0, "dd": maxdd_arr(a),
            "t": tstat(p), "td": tstat(a), "nl": sum(1 for r in rr if r[2] > 0),
            "tl": sum(r[3] for r in rr if r[2] > 0), "ns": sum(1 for r in rr if r[2] < 0),
            "ts": sum(r[3] for r in rr if r[2] < 0), "cap": sum(1 for r in rr if r[11])}


HDR = "%-12s %-5s %-3s | %5s %5s %6s %6s %5s %8s %6s %9s %8s %7s %6s %6s | %5s %8s %5s %8s %4s" % (
    "line", "per", "c", "n", "win%", "avgWR", "avgLR", "PF", "$/trade", "R/tr", "total $", "$/day", "maxDD", "t",
    "t_day", "longs", "$", "shrts", "$", "cap")


def mline(name, tag, cost, m):
    pf = ("%5.2f" % m["pf"]) if m["pf"] != float("inf") else "  inf"
    return "%-12s %-5s %-3s | %5d %5.1f %+6.2f %+6.2f %s %+8.2f %+6.3f %+9.0f %+8.2f %7.0f %+6.2f %+6.2f | %5d %+8.0f" \
           " %5d %+8.0f %4d" % (name, tag, "%dc" % round(cost * 100), m["n"], m["win"], m["aw"], m["al"], pf, m["exp"],
                                m["expR"], m["tot"], m["day"], m["dd"], m["t"], m["td"], m["nl"], m["tl"], m["ns"],
                                m["ts"], m["cap"])


def years(rows):
    c, k = Counter(), Counter()
    for r in rows:
        c[r[0].year] += r[3]
        k[r[0].year] += 1
    return c, k


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


# ---------------------------------------------------------------- main

def main(smoke=False):
    procs = int(os.environ.get("B148_PROCS", "3"))
    if smoke:
        days = _cached_load()
        lo, hi = dt.date(2022, 10, 1), dt.date(2023, 3, 31)
        dates = [d for d in sorted(days) if lo <= d <= hi and len(days[d]) >= 385 and days[d][-1]["m"] >= FLAT_M]
        b145 = b108 = None
        DAYS = None
    else:
        import run_batch145 as b145
        b137, b108, b115, b139 = b145.b137, b145.b108, b145.b115, b145.b139
        JB1 = b145.JB1
        DAYS, cards, ngate, Gt, trend, DR = b137.prepare(None, None)
        rt = b137.RT(trend, DR)
        base = b115.live_gate(Gt)
        b145.STATE.update(DAYS=DAYS, cards=cards, live=b139.arm_gate(base, rt, "LIVE148", {JB1}, set()),
                          g144=b139.arm_gate(ngate, rt, "G4BASE148", {JB1}, set()))
        days = _LOADED["days"]
        dates = [D["d"] for D in DAYS]
    srt = sorted(days)
    print("Batch 148: the trader's EMA cards on QQQ, same day (window 4). Trade days %d (%s..%s); IS %d days"
          " (to 2022-12-31), OOS %d days (2023-01-01..). Pre-registered in research/batch148_prereg.md (commit"
          " b8ad17e). Seed %d. Indicator history: %d sessions from %s. Costs 1, 2, 3 cents a share a side; pass rule"
          " at 2 cents.%s" % (len(dates), dates[0], dates[-1], sum(1 for d in dates if in_(d, IS_P)),
                              sum(1 for d in dates if in_(d, OOS_P)), SEED, len(srt), srt[0],
                              " SMOKE RUN (crash check only)." if smoke else ""))
    sys.stdout.flush()

    # full indicator build (continuous)
    S5, S15, S60 = new_series()
    for d in srt:
        for S in (S5, S15, S60):
            S.add(d, days[d])
    prev = {}
    for i, d in enumerate(srt):
        p = srt[i - 1] if i else None
        prev[d] = (max(x["h"] for x in days[p]), min(x["l"] for x in days[p])) if p else (None, None)
    G.update(days=days, dates=dates, srt=srt, S=(S5, S15, S60), prev=prev)

    # ---------------- (0a) EMA definition check
    print("(0) CHECKS")
    bad_ema = 0
    for S, name in ((S5, "5-min"), (S15, "15-min"), (S60, "60-min")):
        for n in S.ns:
            c = np.array(S.c[:max(3 * n + 50, 700)], float)
            ref = np.full(len(c), np.nan)
            ref[n - 1] = c[:n].mean()
            a = 2.0 / (n + 1)
            for t in range(n, len(c)):
                ref[t] = a * c[t] + (1 - a) * ref[t - 1]
            first = next(i for i, v in enumerate(S.e[n]) if v is not None)
            dif = max(abs(S.e[n][t] - ref[t]) for t in range(first, len(c)))
            ok = first == 3 * n - 1 and dif < 1e-9
            bad_ema += 0 if ok else 1
            print("   EMA %-6s n=%-3d first usable bar index %d (3n-1 = %d), max |diff| vs direct SMA-seeded formula"
                  " %.2e: %s" % (name, n, first, 3 * n - 1, dif, "OK" if ok else "FAILED"))
    if bad_ema:
        print("FAILED CHECK (EMA definition). STOP: nothing else reported.")
        return

    # ---------------- events (once per card and day)
    ctx = mp.get_context("fork")
    chunks = [dates[i::procs * 4] for i in range(procs * 4)]
    EVd = {}
    with ctx.Pool(procs) as pool:
        for part in pool.imap_unordered(events_job, chunks):
            EVd.update(part)
    EV = {c: {d: EVd[d][c] for d in dates} for c in CARDS}
    G["EV"] = EV

    # ---------------- (0b) causal check
    rng = random.Random(SEED)
    samp = sorted(rng.sample(dates, min(NCHK, len(dates))))
    with ctx.Pool(procs) as pool:
        chk = sorted(pool.imap_unordered(brute_day, samp))
    print("   CAUSAL CHECK: %d trade days (seed %d), every 1-minute open, the events each card acts on vs a brute-force"
          " recomputation from the raw 1-minute bars visible then (earlier sessions + today's bars before that"
          " minute; 5/15/60-minute buckets only once their clock end has passed; VWAP, opening range, prior-session"
          " levels rebuilt):" % (len(chk), SEED))
    tot_bad = tot_ev = 0
    for d, br, nb in chk:
        badc = []
        for c in CARDS:
            full = EV[c][d]
            js = set(full) | set(br[c])
            nbad = sum(1 for j in js if not same_ev(full.get(j, []), br[c].get(j, [])))
            tot_ev += sum(len(v) for v in full.values())
            if nbad:
                badc.append("%s %d" % (c, nbad))
        tot_bad += len(badc)
        print("   %s %3d minutes: %s" % (d, nb, ("MISMATCH " + ", ".join(badc)) if badc else "all cards SAME"))
    print("   -> %s (%d events compared)" % ("SAME at every minute" if tot_bad == 0 else "FAILED CHECK", tot_ev))
    if tot_bad:
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    armed = {c: sum(1 for d in dates if any(ev["o"] for evs in EV[c][d].values() for ev in evs)) for c in CARDS}
    print("   Days with at least one entry order or market signal: " + ", ".join("%s %d" % (c, armed[c]) for c in CARDS))
    print()
    sys.stdout.flush()

    # ---------------- simulations
    jobs = [(c, md, cs) for c in CARDS for md in MODES for cs in COSTS]
    with ctx.Pool(procs) as pool:
        R = dict(pool.imap_unordered(sim_job, jobs))
    if b145 is not None:
        spec = ((b145.JB1, 100.0),)
        bj = [("JB1-V7", m, spec, "live", None) for m in (1, 2)]
        res = b145.run_all(bj, procs)
        JBR = {0.01: res[("JB1-V7", 1)], 0.02: res[("JB1-V7", 2)]}
    else:
        JBR = None

    def nm(c, md):
        return "%s-%s" % (c, md)

    # ---------------- (1) results
    print("(1) RESULTS per line. R = net $ / planned risk (shares x |fill - initial stop|). PF = net wins / net losses."
          " $/day counts every trade day (no-trade days $0). maxDD = max drawdown of the daily cumulative P&L. t = per"
          " trade; t_day = of the daily P&L (information). cap = trades where the $200,000 buying-power cap bound.")
    print(HDR)
    for c in CARDS:
        for md in MODES:
            for tag, per in PERIODS:
                for cs in COSTS:
                    print(mline(nm(c, md) if (tag == "FULL" and cs == COSTS[0]) else "", tag, cs,
                                stats(R[(c, md, cs)], dates, per)))
            print()
    if JBR:
        for tag, per in PERIODS[:3]:
            for cs in (0.01, 0.02):
                rr = [(r[0], 0, r[2], r[3], "", 0, 0, 0, 0, 1.0, None, False, 0) for r in JBR[cs]]
                print(mline("JB1-V7" if (tag == "FULL" and cs == 0.01) else "", tag, cs, stats(rr, dates, per)))
        print()
    sys.stdout.flush()

    # ---------------- (2) years
    yrs = sorted(set(d.year for d in dates))
    print("(2) PER CALENDAR YEAR, total $ (trades), at 2 cents")
    print("%-12s " % "" + " ".join("%13s" % y for y in yrs))
    for c in CARDS:
        for md in MODES:
            cy, ky = years(R[(c, md, 0.02)])
            print("%-12s " % nm(c, md) + " ".join("%+7.0f(%4d)" % (cy[y], ky[y]) for y in yrs))
    print()

    # ---------------- (3) exits
    print("(3) EXIT MIX (2 cents, full), worst and best trade, longest holding")
    for c in CARDS:
        for md in MODES:
            rr = R[(c, md, 0.02)]
            mix = Counter(r[4] for r in rr)
            print("   %-12s %s | worst $%+.2f | best $%+.2f" % (nm(c, md), dict(mix), min((r[3] for r in rr), default=0),
                                                                max((r[3] for r in rr), default=0)))
    print()

    # ---------------- (4) versus E1
    print("(4) VERSUS E1 (same exit mode, same cost, same days). OOS $/day difference, t of the day-by-day difference,"
          " block bootstrap share (20-day blocks, 1,000 draws, seed %d) with the card ahead. Information." % SEED)
    rng2 = np.random.default_rng(SEED)
    oos_mask = np.array([in_(d, OOS_P) for d in dates])
    for md in MODES:
        for cs in COSTS:
            ref = daily(R[("E1", md, cs)], dates)
            parts = []
            for c in CARDS[1:]:
                diff = (daily(R[(c, md, cs)], dates) - ref)[oos_mask]
                bs = boot_share(diff, rng2)
                parts.append("%s %+.2f (t %+.2f, boot %.3f)" % (c, diff.mean(), tstat(diff), bs))
            print("   %-4s %dc: %s" % (md, round(cs * 100), "; ".join(parts)))
    print()
    sys.stdout.flush()

    # ---------------- (5) pass rule
    if JBR:
        jrows = [(r[0], 0, r[2], r[3], "", 0, 0, 0, 0, 1.0, None, False, 0) for r in JBR[PASS_COST]]
        jm = stats(jrows, dates, OOS_P)
    else:
        jm = {"day": float("-inf"), "dd": float("inf")}
    print("(5) FROZEN PASS RULE (all at 2 cents, OOS). Part A: P1 $/day > JB1-V7's %+.2f; P2 total > 0; P3 maxDD <="
          " JB1-V7's %.0f; P4 positive in >= 3 of 2023..2026; P5 >= 100 trades; P6 per-trade t >= 3.0. Part B: P7"
          " per-trade t >= 3.3; P8 block bootstrap share of the OOS daily P&L > 0 at least %.6f (0.05 / %d lines);"
          " P9 $/day above E1's (same exit mode)." % (jm["day"], jm["dd"], BOOT_NEED, NLINES))
    print("%-12s %6s %9s %9s %8s %7s %-24s %6s | %-5s | %s" % ("line", "OOS n", "$/day", "total", "maxDD", "t",
                                                           "years 2023..2026", "boot", "pass", "failing"))
    rng3 = np.random.default_rng(SEED + 1)
    verdict = {}
    e1day = {md: stats(R[("E1", md, PASS_COST)], dates, OOS_P)["day"] for md in MODES}
    for c in CARDS:
        for md in MODES:
            rr = R[(c, md, PASS_COST)]
            m2 = stats(rr, dates, OOS_P)
            cy, _ = years(rr)
            npos = sum(1 for y in OOS_YEARS if cy[y] > 0)
            bs = boot_share(daily(rr, dates)[oos_mask], rng3)
            f = []
            if not m2["day"] > jm["day"]:
                f.append("P1")
            if not m2["tot"] > 0:
                f.append("P2")
            if not m2["dd"] <= jm["dd"] + 1e-9:
                f.append("P3")
            if npos < 3:
                f.append("P4")
            if m2["n"] < 100:
                f.append("P5 (too few to judge)")
            if not m2["t"] >= 3.0:
                f.append("P6")
            if not m2["t"] >= 3.3:
                f.append("P7")
            if not bs >= BOOT_NEED:
                f.append("P8")
            if c != "E1" and not m2["day"] > e1day[md]:
                f.append("P9")
            verdict[(c, md)] = f
            print("%-12s %6d %+9.2f %+9.0f %8.0f %+7.2f %-24s %6.3f | %-5s | %s%s" % (
                nm(c, md), m2["n"], m2["day"], m2["tot"], m2["dd"], m2["t"],
                " ".join("%+.0f" % cy[y] for y in OOS_YEARS), bs, "PASS" if not f else "FAIL", ", ".join(f) or "-",
                ("   [%s]" % REPEAT[c]) if c in REPEAT else ""))
    print()

    # ---------------- (6) trade log and recent days
    path = os.path.join(REPO, "trader", "research", "batch148_trades.csv")
    if not smoke:
        with open(path, "w") as fh:
            fh.write("date,time,card,mode,symbol,direction,entry,stop,target,exit,R,pnl_2c,reason\n")
            for c in CARDS:
                for md in MODES:
                    for r in R[(c, md, PASS_COST)]:
                        fh.write("%s,%s,%s,%s,QQQ,%s,%.4f,%.2f,%s,%.4f,%.3f,%.2f,%s\n" % (
                            r[0], hm(r[12]), c, md, "long" if r[2] > 0 else "short", r[5], r[7],
                            "%.4f" % r[10] if r[10] is not None else "", r[8], r[3] / r[9] if r[9] else 0.0, r[3],
                            r[4]))
        print("(6) Every trade at 2 cents logged to trader/research/batch148_trades.csv (date, time, card, mode, symbol,"
              " direction, entry, initial stop, target, exit, R, $, reason).")
    print("   Trades on the last 3 trade days (OWN, 2 cents):")
    for d in dates[-3:]:
        for c in CARDS:
            for r in [r for r in R[(c, "OWN", 0.02)] if r[0] == d]:
                print("      %s %-6s %s %s %d @%.2f stop %.2f -> %.2f %s $%+.2f" % (
                    d, c, hm(r[12]), "long " if r[2] > 0 else "short", r[6], r[5], r[7], r[8], r[4], r[3]))
    print()
    passed = [nm(c, md) for (c, md), f in verdict.items() if not f]
    print("(7) VERDICT: %s. Lines judged: %d (plus the programme's earlier tries on the same history)." % (
        ("PASS: " + ", ".join(passed)) if passed else "no EMA line passes", NLINES))
    print("   Nothing is approved by this batch; any use in window 4 is a new card (shadow first) that the trader or"
          " the reviewer decide.")


def boot_share(diff, rng, block=20, nboot=1000):
    """Moving block bootstrap of the summed daily series (as run_batch108.boot_share): share of draws > 0."""
    N = len(diff)
    if N == 0:
        return float("nan")
    b = min(block, N)
    nb = -(-N // b)
    starts = rng.integers(0, N - b + 1, size=(nboot, nb))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]).reshape(nboot, -1)[:, :N]
    return float((diff[idx].sum(axis=1) > 0).mean())


if __name__ == "__main__":
    main(smoke=bool(os.environ.get("B148_SMOKE")))
