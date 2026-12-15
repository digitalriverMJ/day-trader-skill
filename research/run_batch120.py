"""Batch 120: F2 BIG-MOVE OVERRIDE AND CHOP-OFF FOR JB-1, AND A CHOP EMA BOUNCE LINE.
Jose, Tue 15 Dec 2026 about 13:05 ET, after JB-1's longs at 13:01 and 13:02 (QQQ about 633.3-633.5) were blocked
by F2 DOWN in a choppy market: "sometimes there is market movements that go against the trend and we can earn
money on them, but they need to be big movements", and "It's a choppy market ... why is F2 coming in when it's a
choppy market?". Then his idea: "when it's a choppy market, we have to cancel F2 and we have to start riding with
the bounces ... it's bounced off an EMA, and then you do the buy". Research only: no orders, no broker calls,
nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card file or a trigger. THESE RULES, VARIANTS,
PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Any later change is added below as a
labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS: batches 115 / 116 / 119. Batch 108's sim_desk with the P400 exit as live now (commit
8d6399e, take-profit per line back to +$400): each line its own take at +$400 open profit; the keeper arm at +$200
(lock +$100, then trail 0.5%); $100 risk at the card's own stop, shares = floor(100 / |entry - stop|), stop rounded
to the cent toward the entry; 1 cent a share a side; flat at the open of the 15:54 minute; the $750 daily loss
limit on new entries, shared by every line. The engine used is batch 108's sim_desk with ONE line changed so a line
may carry its own take ("take" in the card; every live line has none and gets the desk's +$400): sim_desk120 is
built from batch 108's source by that one replacement, and a check runs it and batch 108's sim_desk on BASE and
prints any difference as a FAILED CHECK. Data: run_batch88.load (RESEARCH_DATA, as batches 88-119), trade days =
run_batch107.build_days, b107 Gates, no new download.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

BASE = the live desk now: batch 108's ten lines with no daily trade limits (batch 119's no_limit: O1 / O1 MP
max_losses 99, Card 46 max_trades 99 = Card 46C) + JB-1 v6 (batch 109's signals, 20-bar 2.0-std Bollinger band on
1-minute bars, no daily cap, filter F2), P400. GATE AS LIVE NOW = batch 115's live_gate: desk.card_filter as live
(JB-1 on F2) plus F2 against the side blocks a new entry on every line; with DAY on every line and OPEN before 10:30.
REPRODUCTION CHECK (printed first): BASE must equal batch 119's LIVE6-P400-L99 row (trades, total, max drawdown, read
from trader/research/batch119_out.txt). If it does not, the script prints FAILED CHECK and stops.

THE F2 OVERRIDE (variants 1-7). The override only relaxes F2: when F2 is against the side (F2 DOWN for a long, UP
for a short) and the variant's condition holds at the entry minute, the entry is judged by the live gate with F2
read as NEUTRAL: the card's filter if it is not F2 (F1, or F4 unless DAY is set, as desk.trend_gate), DAY, and
OPEN before 10:30 still apply exactly as now. When F2 is not against the side the live gate is used unchanged (a
check counts any disagreement between the rebuilt gate and the live gate there and prints it as a FAILED CHECK).
Exits are never gated. Reads (no look-ahead): the entry fills at the open of 1-minute bar i; the signal bar is
s = i - 1 (for JB-1 exactly its signal bar), the last bar closed at the entry minute. All bars are QQQ regular
session 1-minute bars of that day (09:30 on, filled minutes as batch 107); a window that would reach before 09:30
means the condition is false.
  BM25    JB-1 only. Long: (close[s] - min low of bars s-14..s) / that low >= 0.25%. Short: (max high of bars
          s-14..s - close[s]) / that high >= 0.25%.
  BM30    the same at 0.30%.
  BM40    the same at 0.40%.
  BMATR   JB-1 only. Long: close[s] - min low of bars s-29..s >= 2.0 x ATR14; short: max high of bars s-29..s -
          close[s] >= 2.0 x ATR14. ATR14 = simple mean of the true ranges of the last 14 completed 5-minute bars
          (QQQ, grouped from 09:30; a 5-minute bar is completed when its last minute closed by the entry minute);
          true range = max(high, previous 5-minute close) - min(low, previous 5-minute close), the day's first
          5-minute bar uses high - low; when today has fewer than 14 completed, the previous trade day's last
          5-minute bars fill in.
  BMVOL   JB-1 only. BM30 AND volume[s] >= 2 x the mean volume of bars s-20..s-1 (mean > 0).
  CHOPOFF JB-1 only. F2 is ignored while batch 116's CHOP flag is on at the entry minute: version X (batch 116's
          VWAP-cross version: VWAP crosses in the last 60 minutes >= 4 AND the 60-minute range <= 1.2 x its
          14-day average at that time; false before 10:30), computed by run_batch116.prep_chop unchanged.
  BM30-ALL BM30's condition, on every line that uses F2 (F2 is checked on every line, so every line), each read at
          that line's own entry minute from the QQQ bars.
INFORMATION ROWS (no pass rule): CHOPOFF-XONLY and CHOPOFF-F2 (batch 116's other two CHOP versions).

THE CHOP EMA BOUNCE LINE (variants 8-11; added to BASE as a NEW line, ids r-qqq-chop-eb*). Active only while batch
116's CHOP flag (version X) is on at the entry minute. Not gated at all: F2, F1, DAY and OPEN do not apply to it.
Entry minute from 10:00 to before 15:30 (CHOP is false before 10:30, so 10:30 in practice), before 15:54. $100
risk, the live keeper (+$200 lock +$100, trail 0.5%), take +$400 unless stated, flat 15:54, no daily trade limit,
the desk's $750 daily loss limit applies. One position at a time; re-entry allowed after an exit (from the minute
after the exit, as every desk line).
  Signal on a closed bar k (EMA = EMA20 of closes, alpha 2/21, including bar k, run continuously across the trade
  days in date order on the regular-session bars, seeded with the first close):
    long:  low[k] <= EMA[k] and close[k] > EMA[k] and close[k] > open[k];
    short: high[k] >= EMA[k] and close[k] < EMA[k] and close[k] < open[k].
  Entry: "at that close" is filled at the open of the next 1-minute bar (the first price after the close, as JB-1).
  Stop: low[k] - 0.05 for a long (high[k] + 0.05 for a short); the distance from close[k] is held between 0.05%
    and 0.25% of close[k] (a closer stop is widened to 0.05%, a wider one is capped at 0.25%), rounded to the cent
    toward the entry; no trade when the entry open is already at or beyond the stop.
  EB1       EMA20 on 1-minute bars, touch and close on 1-minute bars.
  EB5       EMA20 on 5-minute bars (grouped from 09:30); touch and close on the 5-minute bar; entry at the open of
            the first 1-minute bar after that 5-minute bar.
  EB1-T200  EB1 with its own take at +$200 (the other lines keep +$400).
  EB1-EDGE  EB1; a long only when close[k] is at or below the middle of the high-low range of the last 60 1-minute
            bars (k-59..k), a short only when at or above it.

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats BASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  BASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs
  BASE, blocks of 20 trade days, 1,000 draws, seed 120; share of draws ahead, full sample and hold-out; a pass under
  0.90 full sample is flagged "could be luck".
REPORTED per variant: trades, won %, desk total, max drawdown, dev / check / hold-out, bootstrap, PASS / fail;
  JB-1's own trades (line_stats); for the override variants the entries the override let through (count, their
  own total $ and won %, per line for BM30-ALL); for the EB lines the line's own trades (line_stats, longs / shorts,
  exits).
TODAY (15 Dec 2026): QQQ 1-minute bars from Yahoo's chart JSON, scratchpad/b120/qqq_yahoo_1m_5d.json ($B120_TODAY
  overrides; one request, never data.alpaca.markets during market hours), loaded as batch 116 (regular session,
  bars with a missing value skipped, the last bar dropped), missing minutes filled flat; history = the 80 research
  sessions before the first Yahoo day, then the Yahoo days. Printed: every JB-1 signal of the day with its entry
  minute, side, F2, the live gate's verdict and each override variant's condition and verdict (the 13:01 and 13:02
  longs among them), the CHOP reads; and each EB line alone on the day (signals and trades; open trades marked).
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: RESEARCH_DATA=... nice -n 10 python3 -I research/run_batch120.py > trader/research/batch120_out.txt

AMENDMENTS:
  A1 (before the first run, Tue 15 Dec 2026 about 13:15 ET). Commit e13243a put a new rule live while this batch
     was being written: in a choppy market F2 is cancelled on EVERY line, CHOP = batch 116's XONLY read (from 10:30,
     4 or more VWAP crosses in the last 60 closed 1-minute bars); DAY, OPEN before 10:30, F1 and F4 still apply.
     Added as an extra variant with the pass rule, vs the same BASE (the desk before e13243a):
       CHOPOFF-XONLY-ALL  F2 read as NEUTRAL on every line while CHOP XONLY is on at the entry minute (the
                          override above with scope every line and condition CHOP XONLY).
     Its entries let through are reported per line as for BM30-ALL; on 15 Dec it is shown with the others.
"""
import datetime as dt
import inspect
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch119 as b119  # noqa: E402

b116, b115, b112 = b119.b116, b119.b115, b119.b112
b108, b108d, b109 = b112.b108, b112.b108d, b112.b109
b107, b105, b106, b95, b88 = b112.b107, b112.b105, b112.b106, b112.b95, b112.b88
core, desk = b95.core, b107.desk
PERIODS = b108.PERIODS
SEED = 120
MODE = "P400"
JB1 = b112.JB1
hm = b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b120", "qqq_yahoo_1m_5d.json")
REPO = os.path.dirname(HERE)
B119_OUT = os.path.join(REPO, "trader", "research", "batch119_out.txt")

EMA_N = 20
EB_FIRST, EB_LAST = 600, 930
EB_MIN_PCT, EB_MAX_PCT, EB_PAD = 0.05, 0.25, 0.05
EB_CHOP = "X"
EB1 = {"cid": "r-qqq-chop-eb1", "name": "EB1", "kind": "enter", "src": "eb1", "stop": ("index",), "sym": "QQQ",
       "chopline": True}
EB5 = {"cid": "r-qqq-chop-eb5", "name": "EB5", "kind": "enter", "src": "eb5", "stop": ("index",), "sym": "QQQ",
       "chopline": True}
EBT = {"cid": "r-qqq-chop-eb1-t200", "name": "EB1-T200", "kind": "enter", "src": "eb1", "stop": ("index",),
       "sym": "QQQ", "chopline": True, "take": 200.0}
EBE = {"cid": "r-qqq-chop-eb1-edge", "name": "EB1-EDGE", "kind": "enter", "src": "eb1e", "stop": ("index",),
       "sym": "QQQ", "chopline": True}
EBS = (EB1, EB5, EBT, EBE)


# ---------------------------------------------------------------- the engine: batch 108's sim_desk, own take per line

def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    old = 'tk = None if M["take"] is None else P + side * M["take"] / q'
    new = 'tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q'
    assert src.count(old) == 1
    src = src.replace("def sim_desk(", "def sim_desk120(").replace(old, new)
    ns = dict(vars(b108))
    exec(compile(src, "<sim_desk120>", "exec"), ns)
    return ns["sim_desk120"]


sim_desk120 = _build_engine()


# ---------------------------------------------------------------- per-day reads

def prep_reads(DAYS):
    """D['tix'] (t -> index), D['tr5'] [(close minute, true range)], D['tr5p'] the previous day's last 14."""
    prev = []
    for D in DAYS:
        prep_day(D, prev)
        prev = [x[1] for x in D["tr5"]][-14:]


def prep_day(D, prev_tr):
    B = D["B"]
    D["tix"] = {b["t"]: i for i, b in enumerate(B) if b is not None}
    buckets = {}
    for b in B:
        if b is None or not (570 <= b["m"] < 960):
            continue
        q = (b["m"] - 570) // 5
        x = buckets.get(q)
        if x is None:
            buckets[q] = [b["h"], b["l"], b["c"]]
        else:
            x[0], x[1], x[2] = max(x[0], b["h"]), min(x[1], b["l"]), b["c"]
    tr, pc = [], None
    for q in sorted(buckets):
        h, lo, c = buckets[q]
        tr.append((575 + 5 * q, (h - lo) if pc is None else max(h, pc) - min(lo, pc)))
        pc = c
    D["tr5"], D["tr5p"] = tr, list(prev_tr)


def sig_index(D, E):
    i = D["tix"].get(E)
    if i is None or i < 1:
        return None
    return i - 1


def window(D, s, n):
    if s - n + 1 < 0:
        return None
    w = D["B"][s - n + 1:s + 1]
    if any(b is None or b["m"] < 570 for b in w):
        return None
    return w


def bm(pct):
    def cond(D, E, side):
        s = sig_index(D, E)
        if s is None:
            return False
        w = window(D, s, 15)
        if w is None:
            return False
        c = D["B"][s]["c"]
        if side > 0:
            lo = min(b["l"] for b in w)
            return lo > 0 and (c - lo) / lo * 100.0 >= pct - 1e-12
        hi = max(b["h"] for b in w)
        return hi > 0 and (hi - c) / hi * 100.0 >= pct - 1e-12
    return cond


def atr14(D, m_e):
    xs = D["tr5p"] + [tr for cm_, tr in D["tr5"] if cm_ <= m_e]
    xs = xs[-14:]
    return sum(xs) / len(xs) if len(xs) == 14 else None


def bmatr(D, E, side):
    s = sig_index(D, E)
    if s is None:
        return False
    w = window(D, s, 30)
    if w is None:
        return False
    a = atr14(D, D["B"][s + 1]["m"])
    if not a:
        return False
    c = D["B"][s]["c"]
    mv = c - min(b["l"] for b in w) if side > 0 else max(b["h"] for b in w) - c
    return mv >= 2.0 * a - 1e-12


def bmvol(D, E, side):
    if not bm(0.30)(D, E, side):
        return False
    s = sig_index(D, E)
    w = window(D, s - 1, 20)
    if w is None:
        return False
    avg = sum(b["v"] for b in w) / 20.0
    return avg > 0 and D["B"][s]["v"] >= 2.0 * avg


def chop(ver):
    def cond(D, E, side):
        return bool(D["chop"][ver][b116.T_of(D, E) - 570])
    return cond


# ---------------------------------------------------------------- the gates

class Ovr(object):
    """The live gate with F2 relaxed when cond holds (scope 'jb' = JB-1 only, 'all' = every line)."""

    def __init__(self, G, base, cond, scope):
        self.G, self.base, self.cond, self.scope = G, base, cond, scope
        self.keys, self.chk, self.bad = set(), 0, 0

    def keep(self, cid, D, E, side, r, f2):
        flt = desk.card_filter(cid)
        f = r["f"]
        vals = {"F1": f[0], "F2": f2, "F4": f[3], "DAY": r["DAYr"], "OPEN": r["OPEN"]}
        Dl = self.G.lines.D.get(D["d"])
        t930 = Dl["t930"] if Dl else core.ts_at(D["d"], "09:30")
        checks = ([] if (flt == "F4" and vals["DAY"] != 0) else [flt]) + ["DAY"] + (["OPEN"] if E < t930 + 3600
                                                                                   else [])
        return not any(vals[k] == -side for k in checks)

    def __call__(self, card, D, E, side):
        if card.get("chopline"):
            return True
        r = self.G.reads(card["cid"], D["d"], E, side)
        if r["f"][1] != -side:
            ok = self.base(card, D, E, side)
            self.chk += 1
            self.bad += ok != self.keep(card["cid"], D, E, side, r, r["f"][1])
            return ok
        if self.scope == "jb" and card["cid"] != JB1:
            return False
        if self.cond is None or not self.cond(D, E, side):
            return False
        if not self.keep(card["cid"], D, E, side, r, 0):
            return False
        self.keys.add((D["d"], E, card["cid"]))
        return True


def chopline_gate(base):
    def g(card, D, E, side):
        if card.get("chopline"):
            return True
        return base(card, D, E, side)
    return g


# ---------------------------------------------------------------- the EMA bounce signals

def ema_day(B, st, key):
    """EMA20 of the closes of the bars B (dicts), continuing st[key]. Returns the list."""
    a = 2.0 / (EMA_N + 1)
    e = st.get(key)
    out = []
    for b in B:
        e = b["c"] if e is None else e + a * (b["c"] - e)
        out.append(e)
    st[key] = e
    return out


def eb_stop(side, ref, extreme):
    raw = extreme - side * EB_PAD
    dist = side * (ref - raw)
    dist = min(max(dist, ref * EB_MIN_PCT / 100.0), ref * EB_MAX_PCT / 100.0)
    return ref - side * dist


def eb_side(b, e):
    if b["l"] <= e < b["c"] and b["c"] > b["o"]:
        return 1
    if b["h"] >= e > b["c"] and b["c"] < b["o"]:
        return -1
    return 0


def eb_events(D, st):
    """D['ev']['eb1'], ['eb1e'], ['eb5']: (last 1-minute index of the signal bar, side, stop); entry at index + 1.
    st carries the EMAs across days. Needs D['chop']."""
    B, F = D["B"], D["F"]
    idx = [i for i, b in enumerate(B) if b is not None and 570 <= b["m"] < 960]
    bars = [B[i] for i in idx]
    ch = D["chop"][EB_CHOP]

    def entry_ok(k):
        e = k + 1
        if e >= len(B) or e >= F or B[e] is None:
            return False
        me = B[e]["m"]
        return EB_FIRST <= me < EB_LAST and bool(ch[me - 570])

    e1 = ema_day(bars, st, "e1")
    ev1, eve = [], []
    for p, (i, b) in enumerate(zip(idx, bars)):
        side = eb_side(b, e1[p])
        if not side or not entry_ok(i):
            continue
        stop = eb_stop(side, b["c"], b["l"] if side > 0 else b["h"])
        ev1.append((i, side, stop))
        if p >= 59:
            w = bars[p - 59:p + 1]
            mid = (max(x["h"] for x in w) + min(x["l"] for x in w)) / 2.0
            if (side > 0 and b["c"] <= mid) or (side < 0 and b["c"] >= mid):
                eve.append((i, side, stop))
    groups = {}
    for i, b in zip(idx, bars):
        groups.setdefault((b["m"] - 570) // 5, []).append((i, b))
    five = []
    for q in sorted(groups):
        g = groups[q]
        five.append((g[-1][0], {"o": g[0][1]["o"], "h": max(x[1]["h"] for x in g), "l": min(x[1]["l"] for x in g),
                                "c": g[-1][1]["c"], "last_m": g[-1][1]["m"], "q": q}))
    e5 = ema_day([x[1] for x in five], st, "e5")
    ev5 = []
    for (i, b), e in zip(five, e5):
        if b["last_m"] != 574 + 5 * b["q"]:
            continue                      # an incomplete 5-minute bar (the day still trading)
        side = eb_side(b, e)
        if not side or not entry_ok(i):
            continue
        ev5.append((i, side, eb_stop(side, b["c"], b["l"] if side > 0 else b["h"])))
    D["ev"]["eb1"], D["ev"]["eb1e"], D["ev"]["eb5"] = ev1, eve, ev5


# ---------------------------------------------------------------- reporting helpers

def won(rows):
    return 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)


def row_line(name, rows):
    p = b112.per(rows)
    dd = b108d.maxdd([r[3] for r in rows])
    return p, dd, "%-14s %6d %6.1f %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f |" % (
        name, len(rows), won(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2])


def ref_b119():
    """(n, total, maxDD) of batch 119's LIVE6-P400-L99 row, or None."""
    try:
        for ln in open(B119_OUT):
            if ln.startswith("LIVE6-P400-L99"):
                x = re.split(r"\s+", ln.strip())
                return int(x[1]), float(x[3]), float(x[4])
    except OSError:
        return None
    return None


# ---------------------------------------------------------------- today

def today_report(days, variants):
    path = os.environ.get("B120_TODAY") or TODAY_FILE
    print("15 DEC 2026 (Yahoo 1-minute, %s)" % path)
    if not os.path.exists(path):
        print("   no file: skipped")
        return
    yd = b116.load_yahoo(path)
    if TODAY not in yd:
        print("   the file has no bars for %s: skipped" % TODAY)
        return
    first = min(yd)
    last_research = max(days)
    comb = {d: [dict(x) for x in days[d]] for d in sorted(d for d in days if d < first)[-80:]}
    for d in sorted(yd):
        comb[d] = b107.fill_minutes(yd[d])
    trend = b95.Trend(comb)
    G = b107.Gates(b105.Lines(comb), trend, b106.V2([(d, comb[d]) for d in sorted(comb)]))
    live = b115.live_gate(G)
    hist, Rs, A = [], {}, {}
    for d in sorted(comb):
        A[d] = b116.avg_range(hist)
        Rs[d] = b116.range_by_T(comb[d])
        hist.append(Rs[d])
        hist = hist[-b116.AVG_N:]
    st, prev, Dt = {}, [], None
    for d in sorted(comb):
        bars = comb[d]
        n = len(bars)
        F = next((i for i, b in enumerate(bars) if b["m"] >= 954), n)
        over = F < n
        D = {"d": d, "B": bars, "TQ": None, "F": F if over else n, "n": n, "ev": {}, "chk": {},
             "replay": not over, "t930": core.ts_at(d, "09:30")}
        D["chop"], _det = b116.chop_reads(bars, Rs[d], A[d], b116.f2_series(trend, d))
        prep_day(D, prev)
        prev = [x[1] for x in D["tr5"]][-14:]
        eb_events(D, st)
        if d == TODAY:
            Dt = D
    D = Dt
    bars = D["B"]
    b109.jb_events(D)
    print("   %s: %d bars, last %s; research data ends %s; the day is %s" % (
        TODAY, len(bars), hm(bars[-1]["m"]), last_research, "over" if not D["replay"] else "NOT over"))
    print("   CHOP X %s | XONLY %s | F2 %s" % tuple(b116.intervals(D["chop"][v]) for v in ("X", "XONLY", "F2")))
    print("   JB-1 signals (entry minute, side, entry open, F2, live gate; then each override's condition / verdict):")
    for g, side, stop in D["ev"]["jb1"]:
        e = g + 1
        E = bars[e]["t"]
        r = G.reads(JB1, TODAY, E, side)
        card = {"cid": JB1, "kind": "enter"}
        ok = live(card, D, E, side)
        parts = []
        for name, cond, scope in variants:
            o = Ovr(G, live, cond, scope)
            parts.append("%s %s/%s" % (name, "Y" if (cond(D, E, side) if cond else False) else "-",
                                       "ENTER" if o(card, D, E, side) else "block"))
        print("      %s %s @%.2f stop %.2f | F2 %+d DAY %+d OPEN %+d | live %s | %s" % (
            hm(bars[e]["m"]), "L" if side > 0 else "S", bars[e]["o"], stop, r["f"][1], r["DAYr"], r["OPEN"],
            "ENTER" if ok else "block", ", ".join(parts)))
    s = next((i for i, b in enumerate(bars) if b["m"] == 780), None)
    if s is not None:
        print("   reads at the 13:00 signal bar (entry 13:01): " + "; ".join(
            "%s close %.2f, 15-bar low %.2f (%.3f%%), 30-bar low %.2f, ATR14(5m) %s, vol %d vs 20-bar avg %.0f" % (
                hm(bars[k]["m"]), bars[k]["c"], min(b["l"] for b in bars[k - 14:k + 1]),
                (bars[k]["c"] / min(b["l"] for b in bars[k - 14:k + 1]) - 1) * 100,
                min(b["l"] for b in bars[k - 29:k + 1]),
                "%.3f" % atr14(D, bars[k + 1]["m"]) if atr14(D, bars[k + 1]["m"]) else "n/a",
                bars[k]["v"], sum(b["v"] for b in bars[k - 20:k]) / 20.0) for k in (s, s + 1)))
    print("   EB lines alone on the day (open trades marked at the last bar):")
    for c in EBS:
        ev = D["ev"][c["src"]]
        log = []
        rows = sim_desk120([c], lambda *a: True, [D], MODE, log)
        print("      %-9s signals %d: %s" % (c["name"], len(ev), ", ".join(
            "%s %s" % (hm(bars[k + 1]["m"]), "L" if sd > 0 else "S") for k, sd, _s in ev) or "none"))
        print("      %-9s trades %d, $%+.0f" % ("", len(rows), sum(x[3] for x in rows)))
        for x in log:
            print("         %s %s %3d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
                hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                hm(bars[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    b116.prep_chop(days, DAYS, trend)
    prep_reads(DAYS)
    st = {}
    for D in DAYS:
        eb_events(D, st)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    print("Batch 120: F2 big-move override and chop-off for JB-1; chop EMA bounce line. Gate as live, P400, $750.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    mine = sim_desk120(base_cards, gate, DAYS, MODE)
    ref = b108.sim_desk(base_cards, gate, DAYS, MODE)
    norm = lambda rs: sorted((r[0], r[1], r[2], round(r[3], 6), r[5]) for r in rs)
    a, b = norm(mine), norm(ref)
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    print("ENGINE CHECK: sim_desk120 vs batch 108 sim_desk on BASE: %d vs %d trades, %d differ%s" % (
        len(a), len(b), nd, "" if nd == 0 else " (FAILED CHECK)"))
    r119 = ref_b119()
    tot, dd = sum(r[3] for r in mine), b108d.maxdd([r[3] for r in mine])
    same = r119 is not None and r119[0] == len(mine) and abs(r119[1] - round(tot)) <= 1 and abs(
        r119[2] - round(dd)) <= 1
    print("REPRODUCTION CHECK vs batch 119 LIVE6-P400-L99 %s: BASE %d trades, $%+.0f, maxDD %.0f -> %s" % (
        r119, len(mine), tot, dd, "same" if same else "FAILED CHECK"))
    if not same or nd:
        print("STOP: BASE does not reproduce; no variant run.")
        return
    print()
    sys.stdout.flush()
    OV = [("BM25", bm(0.25), "jb"), ("BM30", bm(0.30), "jb"), ("BM40", bm(0.40), "jb"), ("BMATR", bmatr, "jb"),
          ("BMVOL", bmvol, "jb"), ("CHOPOFF", chop("X"), "jb"), ("BM30-ALL", bm(0.30), "all"),
          ("CHOPOFF-XONLY-ALL", chop("XONLY"), "all")]
    INFO = [("CHOPOFF-XONLY", chop("XONLY"), "jb"), ("CHOPOFF-F2", chop("F2"), "jb")]
    res, ovr = {"BASE": mine}, {}
    for name, cond, scope in OV + INFO:
        o = Ovr(G, gate, cond, scope)
        res[name] = sim_desk120(base_cards, o, DAYS, MODE)
        ovr[name] = o
        print("   ran %s (rebuilt-gate check: %d reads, %d differ%s)" % (
            name, o.chk, o.bad, "" if not o.bad else " FAILED CHECK"))
        sys.stdout.flush()
    cg = chopline_gate(gate)
    for c in EBS:
        res[c["name"]] = sim_desk120(base_cards + [c], cg, DAYS, MODE)
        print("   ran %s" % c["name"])
        sys.stdout.flush()
    print()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    base = res["BASE"]
    bp = b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    bd = b108.daily(base, dates)
    order = [x[0] for x in OV] + [c["name"] for c in EBS] + [x[0] for x in INFO]
    print("DESK RESULTS vs BASE (pass = beats BASE in dev, check and hold AND maxDD <= BASE's)")
    print("%-14s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(row_line("BASE", base)[2] + " base  |")
    passing = []
    for name in order:
        rows = res[name]
        p, dd, head = row_line(name, rows)
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        info = name in dict((x[0], 1) for x in INFO)
        if ok and not info:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("info" if info else ("PASS" if ok else "fail"), bs, bh,
                                               "  could be luck" if ok and not info and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs BASE per period ($ dev / check / hold), and maxDD")
    for name in order:
        p = b112.per(res[name])
        print("   %-14s %+8.0f %+8.0f %+8.0f | maxDD %+6.0f" % (
            name, p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], b108d.maxdd([r[3] for r in res[name]]) - bdd))
    print()
    print("JB-1's OWN TRADES per variant")
    for name in ["BASE"] + order:
        print("   %-14s %s" % (name, b112.line_stats([r for r in res[name] if r[6] == JB1])))
    print()
    print("ENTRIES THE OVERRIDE LET THROUGH (F2 against, condition true, rest of the gate passed)")
    for name, _c, _s in OV + INFO:
        k = ovr[name].keys
        fr = [r for r in res[name] if (r[0], r[1], r[6]) in k]
        print("   %-14s let through %5d, traded %5d | %s" % (name, len(k), len(fr), b112.line_stats(fr)))
        if name in ("BM30-ALL", "CHOPOFF-XONLY-ALL"):
            by = {}
            for r in fr:
                by.setdefault(r[6], []).append(r)
            for cid in sorted(by):
                print("      %-22s %s" % (cid, b112.line_stats(by[cid])))
    print()
    print("THE EB LINES' OWN TRADES inside the desk")
    for c in EBS:
        fr = [r for r in res[c["name"]] if r[6] == c["cid"]]
        print("   %-9s %s" % (c["name"], b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-9s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-9s exits: %s | other lines vs BASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in res[c["name"]] if r[6] != c["cid"]) - sum(r[3] for r in base)))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days, OV + INFO)


if __name__ == "__main__":
    main()
