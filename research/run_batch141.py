"""Batch 141: CHOP-DAY SWITCH-ON LINES UNDER SIMULATED CHOP CALLS. If Jose or Major declare a day choppy at a call
time, which candidate line(s), switched on only after the call, add money to the live desk, and how good must the calls
be? Research only (backtest): no orders, no broker calls, no download, nothing here changes trader-desk/,
research/jb1_bb.py, research/chop_scoreboard*.py, a card in force or a scheduled task.

Jose, Tue 15 Dec 2026: "I want you working hard to look at every strategy we have that we've checked. I want you to
mathematically go through every single one to see which one can help us to do these choppy days." The chop-day
scoreboard (research/chop_scoreboard.py, pre-registered; runners chop_scoreboard_p1/p2/p3.py; outputs outside git in
trader/research/chop_scoreboard_p1.txt, _p2.txt, _p3.txt) scored about 2,000 lines on hindsight CHOP days and found
about 90 passes, all fades / counter-moves. On the live desk choppy days are DECLARED (trader-desk/desk.py
CHOP_DAYS); no automatic detector works (batches 130, 132, 140). This batch asks what a declared day is worth.

EVERYTHING BELOW (candidates, modes, draws, policies, statistics, pass rule) WAS WRITTEN AND COMMITTED BEFORE ANY
BATCH-141 RESULT EXISTED. Before the commit the code was only run with B141_SMOKE=1 (crash check: counts only, no $).
Any later change is added at the end as a labelled AMENDMENT, committed before the re-run.

ENGINE, DATA, DESK, PERIODS (reused, not invented):
  Days and engine: run_batch137.prepare (run_batch88.load, cached RESEARCH_DATA QQQ 1-minute bars; trade days =
    run_batch107.build_days, 2016-04-01..2026-12-10) and run_batch131.sim, mode P400 ($100 risk at the line's stop,
    each line its own +$400 take, at +$200 lock +$100 then trail 0.5%, $750 daily limit, flat at 15:54).
  G4BASE (the desk live from 16 Dec, JB-1 v7) = NEWBASE with G4 on JB-1 = run_batch131.sim(cards,
    run_batch137.gated(ngate, run_batch137.RT(trend, DR), "G4"), DAYS, "P400"), exactly as batches 137 / 139.
  REPRODUCTION CHECK (printed first; FAILED CHECK and stop if it fails): G4BASE must equal batch 137's G4 desk row in
    trader/research/batch137_out.txt (run_batch133.ref_row + run_batch131.same_as: trades equal, total, max drawdown,
    dev, check, hold each within $1). Also printed: the count and total of the G4 DESK rows of
    trader/research/chop_trades/p3_137.csv (the trades the scoreboard scored). No figure is written in this file.
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..end (run_batch108.PERIODS).
  DAY LABELS: trader/research/day_labels.csv via chop_scoreboard.load_labels (frozen there): CHOP (hindsight choppy
    day: |close - open| / range <= 0.30 and the close in the middle 60% of the range) and RT11 (the real-time stand-in
    known at 11:00). Calendar = the G4BASE trade days (DAYS); candidate trades on other days are dropped (counted).

CANDIDATES (chosen BEFORE any batch-141 run, from the scoreboard outputs, by DEV-period figures only):
  Rule. (a) Every scoreboard PASS is put in a family (same entry idea); exact duplicates are dropped. (b) Each family
  keeps ONE version: among its passing versions, the one with the best DEV-period (2016-2021) CHOP-day value per
  trade. Versions are compared in one unit: if the family has passing versions in $ at the desk's $100 risk ($100R),
  only those are compared; otherwise its bp / own-sizing versions. A version without a stop cannot be sized at $100
  risk and is not eligible (that is why b44 keeps FH_k1, not FH_nostop). (c) A family is kept only if its chosen
  version can run at the desk's $100 risk with a stop: $100R lines as scored; bp lines are converted only if the
  family's own code has a stop (shares = floor(100 / |entry - stop|), $0.0035 a share and 1 cent each side:
  chop_scoreboard_p2.usd_r, the desk rule); otherwise "not convertible".
  KEPT (14), id: family -> chosen version (source of the per-trade list, entry time):
    IBX   135 B failed initial-balance break -> "135|B|pub135 alone" (chop_trades/p3_135.csv, $100R, desk sim alone)
    IBF   b81 I initial-balance failure -> "b81 I failure on inside-value days" (chop_trades/p2_b81.csv, $100R)
    FBY   129 FBY failed break of yesterday's level -> "129|FBY-POC|fail129" (p3_129.csv, $100R, in the NEWBASE desk);
          FBY-NOISE also passed, lower dev
    LBF   129 LBF look below and fail -> "129|LBF3|fail129" (p3_129.csv, $100R)
    TS    129 TS Turtle Soup -> "129|TS-VWAP|fail129" (p3_129.csv, $100R)
    BDIV  134 breadth divergence -> "134|B-DIV|breadth134" (p3_134.csv, $100R; the scoreboard's trades, no breadth
          download needed)
    CFADE 116 CHOP-FADE -> "116|FADE-XONLY|CHOP-FADE" (p3_116.csv, $100R); FADE+CB-XONLY has the same trades (dropped)
    ORC   b79 ORC-1 opening reverse counter-trade -> "b79 ORC-1 D 0.75% N 3 any T open Q none" (p2_b79.csv, $100R)
    M     M top short (b64 E1 / E2F and the v-qqq-m-touch-short card, the same touch idea) -> "b64 M E1 drop 0.20%
          filter A" ($100R; p2_b64.csv has no entry time, so rebuilt here with run_batch64.collect and
          chop_scoreboard_p2's conversion; entry time = the 5-minute bar after the signal bar, 09:30 + 5 x (i + 1))
    REJ   reject short (b94 / b95 / batches 105-106) -> "105 L1n" (own sizing in p3_105-106.csv; none of its passing
          versions is in $100R). Converted to $100R by matching each 105 L1n trade (date, side, entry time) to the same
          trade of "b94 v-qqq-reject-short A" in p2_b94.csv ($100R from the card's stop, batch 94 costs; 105 NONE =
          b94 A). Unmatched trades are counted and dropped.
    F1T   b2 F1t big-drop bounce 1.5% to the prior close (bp; own stop: the day's low so far - 1 cent) -> $100R from
          run_batch2.bounce(days, prev, 0.015, "target"); entry time from the bar index the batch passes to its sim
    C45T  b17 Card 45t failed ORB-break fade with a 2R target (bp; own stop beyond the break extreme) -> $100R from
          run_batch17.card45(days, target_r=2.0); entry time as F1T
    P4F   b19 P4f Camarilla H3 / L3 fade (bp; own stop at H4 / L4) -> $100R from run_batch19.camarilla(days, prev,
          "fade"); entry time as F1T
    FH    b44 sharp-first-hour fade -> FH_k1 (bp; own stop first-hour low x 0.999 / high x 1.001) -> $100R from
          run_batch44.signals(days, 1.0) and run_batch44.trade; entry 10:30 (no trade if the entry is at or past the
          stop)
  NOT KEPT, with the reason:
    card40 (b17 C40 = MIX-A member card40, every filter version): no stop in the family's code (1x, exit at VWAP or
      the close): not convertible.
    b17 C43 lunch reversal, b21 T2 hourly reversal, b21 T5 QQQ-vs-SPY spread fade, b23 W1 / W1h volume-gap fade,
      b51 VS VIX-settlement fade: no stop in the family's code (time or signal exits only): not convertible.
    b102 flip move to 15:55 (gross, information): a per-day measurement, not a line with a stop: not convertible.
    vol-control close flow (b76 lag 1 / lag 2, v-qqq-vc-lag1 and its filters, 107 Lag-1 alone): Lag-1 is already a
      G4BASE line; a second copy on called days would double one signal (14 Dec lesson: a copy is not a new line).
  The per-version dev figures used for the choice are in the scoreboard outputs (outside git); none is written here.
  Each candidate is added as ITS OWN LINE next to the desk: its trades as scored (or converted), $100 risk, no shared
  position or $750 limit with the desk lines (additive). Candidates are judged one at a time, never summed.

SIMULATED CALLS (per call time C, on the DAYS calendar):
  C in {11:00, 12:00}. On a called day only candidate entries at or after C count (entry minute >= C); a candidate
  never trades on an uncalled day.
  ORACLE: called days = hindsight CHOP days (upper bound, not tradable). Both C.
  RT: called days = RT11 days (RT11 = 1), C = 11:00 only (the real-time stand-in).
  ACCURACY p in {0.20, 0.30, 0.40, 0.50, 0.70}: 500 random draws per p, numpy default_rng(141), drawn in p order,
    each draw stratified by period in the order dev, check, hold: with n = the period's CHOP days in DAYS, k =
    floor(p x n + 0.5) CHOP days and n - k non-CHOP days of that period are drawn without replacement (so a share p
    of called days are CHOP days and the number of called days equals the number of CHOP days). The same draws
    serve every candidate, both C and both policies. Reported: mean and 10th / 90th percentile over the draws.
  DESK POLICIES on called days, each with and without the candidate:
    KEEP    the desk trades as now (G4BASE unchanged).
    SITOUT  no new desk entries at or after C on called days: G4BASE trades entered at or after C on a called day are
            removed. Exact for this engine: entries before C and their exits are unchanged (check exits still close),
            only later entries go.
  So per mode: SITOUT alone, KEEP + candidate, SITOUT + candidate, each vs G4BASE.
FOR EACH CANDIDATE AND MODE: candidate trades and $ after C on called days (dev / check / hold / all); desk +
  candidate vs G4BASE by period (KEEP + candidate = the candidate's own $; SITOUT + candidate); max drawdown vs
  G4BASE's; and the BREAK-EVEN ACCURACY p*. MAX DRAWDOWN: run_batch108d.maxdd's walk (from 0) over trades in entry
  order (date, entry minute; desk rows first in the sim's order, then candidate rows); G4BASE's drawdown is taken in
  the same order (its sim-order value is shown in the reproduction check). For the random modes: mean over draws.
  BREAK-EVEN p*, per period and C: from the mean candidate $ at each grid p: if the mean is > 0 at p = 0.20 and at
  every higher grid p, p* = "<= 0.20"; otherwise the first grid interval where the mean goes from <= 0 to > 0 and
  stays > 0 at every higher grid p, linearly interpolated; if the mean is <= 0 at p = 0.70, p* = "> 0.70"; a mean
  that is > 0 low and <= 0 at 0.70 (falls with p) gives no p*. Also printed (information): the analytic p* from the
  candidate's mean $ per CHOP day and per non-CHOP day of the period, m_n / (m_n - m_c). The same p* is reported
  for SITOUT alone (information).
PASS RULE (frozen), judged per call time C in {11:00, 12:00}: a candidate is "usable on a declared choppy day" at C if
  (1) at p = 0.30 its mean addition to G4BASE (the candidate's own $ after C on called days) is > 0 in dev, check
      and hold;
  (2) its break-even accuracy p* <= 0.30 ("<= 0.20" counts) in each of dev, check and hold;
  (3) in RT mode (C = 11:00) its addition is > 0 in dev, check and hold (the same RT check for both C).
LUCK CONTROL (reported, not part of the rule): moving block bootstrap (run_batch108.boot_share: blocks of 20 trade
  days, 1,000 draws) of the full-sample day-by-day RT-mode addition: one generator numpy default_rng([141, 2]), drawn
  first for SITOUT alone, then per candidate in list order for KEEP + candidate and SITOUT + candidate.
MULTIPLE TESTING: about 2,000 lines were screened by the scoreboard and 14 candidates x 2 call times are judged here.
  ANY PASS IS A CANDIDATE FOR LIVE SHADOW ONLY, NEVER APPROVAL; a line goes live only on Jose's or Major's word.
REPRODUCTION OF THE CANDIDATE LISTS (printed before the results): for every candidate the full-sample CHOP-day trade
  count and $ (chop_scoreboard.score over all its trades, before the DAYS cut) next to the scoreboard's printed
  figures (parsed from chop_scoreboard_p2.txt / _p3.txt at run time); the converted bp lines: trade count and sides vs
  their per-trade file in chop_trades (p1_*_ret.csv); REJ: matched / unmatched trades.
OUTPUT: trader/research/batch141_out.txt (outside git).
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch141.py > trader/research/batch141_out.txt
       B141_SMOKE=1 RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch141.py   (crash check, counts only)

AMENDMENTS: none.
"""
import contextlib
import csv
import datetime as dt
import math
import os
import re
import sys
from collections import defaultdict
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chop_scoreboard as cs  # noqa: E402
import run_batch137 as b137  # noqa: E402

b131, b133 = b137.b131, b137.b133
b108, b108d, b105 = b137.b108, b137.b108d, b137.b105
PERIODS = b108.PERIODS
PN = ("dev", "check", "hold")
NY = ZoneInfo("America/New_York")
OUT = os.path.join(cs.OUT)
CT = os.path.join(OUT, "chop_trades")
B137_OUT = os.path.join(OUT, "batch137_out.txt")
SEED = 141
NDRAW = 500
PGRID = (0.20, 0.30, 0.40, 0.50, 0.70)
CALLS = (660, 720)          # 11:00, 12:00 as minutes of the day
MODE = "P400"
SMOKE = bool(os.environ.get("B141_SMOKE"))

CANDS = [
    ("IBX", "135 failed IB break", ("p3", "p3_135.csv", "B", "pub135 alone")),
    ("IBF", "b81 I initial-balance failure", ("p2", "p2_b81.csv", "b81 I failure on inside-value days")),
    ("FBY", "129 FBY failed break of yesterday's level", ("p3", "p3_129.csv", "FBY-POC", "fail129")),
    ("LBF", "129 LBF look below and fail", ("p3", "p3_129.csv", "LBF3", "fail129")),
    ("TS", "129 TS Turtle Soup", ("p3", "p3_129.csv", "TS-VWAP", "fail129")),
    ("BDIV", "134 breadth divergence", ("p3", "p3_134.csv", "B-DIV", "breadth134")),
    ("CFADE", "116 CHOP-FADE", ("p3", "p3_116.csv", "FADE-XONLY", "CHOP-FADE")),
    ("ORC", "b79 ORC-1", ("p2", "p2_b79.csv", "b79 ORC-1 D 0.75% N 3 any T open Q none")),
    ("M", "M top short (b64 E1)", ("b64", "E1", 0.002, "A")),
    ("REJ", "reject short (105 L1n -> b94 A $100R)", ("rej",)),
    ("F1T", "b2 F1t big-drop bounce 1.5%", ("bp", "F1T")),
    ("C45T", "b17 C45t failed ORB-break fade 2R", ("bp", "C45T")),
    ("P4F", "b19 P4f Camarilla fade", ("bp", "P4F")),
    ("FH", "b44 FH_k1 sharp-first-hour fade", ("bp", "FH")),
]
SCORE_NAME = {"IBX": ("p3", "135|B|pub135 alone"), "IBF": ("p2", "b81 I failure on inside-value days"),
              "FBY": ("p3", "129|FBY-POC|fail129"), "LBF": ("p3", "129|LBF3|fail129"),
              "TS": ("p3", "129|TS-VWAP|fail129"), "BDIV": ("p3", "134|B-DIV|breadth134"),
              "CFADE": ("p3", "116|FADE-XONLY|CHOP-FADE"), "ORC": ("p2", "b79 ORC-1 D 0.75% N 3 any T open Q none"),
              "M": ("p2", "b64 M E1 drop 0.20% filter A")}
BP_REF = {"F1T": ("p1_B13_ret.csv", "b2_F1t_1.5"), "C45T": ("p1_B31_ret.csv", "b17_C45t"),
          "P4F": ("p1_B33_ret.csv", "b19_P4f"), "FH": ("p1_B47_ret.csv", "b44_FH_k1")}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def tmin(s):
    if not s:
        return None
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def emin(E):
    t = dt.datetime.fromtimestamp(E, NY)
    return t.hour * 60 + t.minute


# ---------------------------------------------------------------- candidate trade lists: (date, side, minute, usd)


def from_p3(fn, variant, line):
    out = []
    with open(os.path.join(CT, fn)) as f:
        for r in csv.DictReader(f):
            if r["variant"] == variant and r["line"] == line:
                out.append((dt.date.fromisoformat(r["date"]), int(r["side"]), tmin(r["entry_time"]), float(r["usd"])))
    return out


def from_p2(fn, line):
    out = []
    with open(os.path.join(CT, fn)) as f:
        for r in csv.DictReader(f):
            if r["line"] == line:
                out.append((dt.date.fromisoformat(r["date"]), int(r["side"]), tmin(r["entry_time"]),
                            float(r["value"])))
    return out


def rebuild_m(style, D, filt):
    import chop_scoreboard_p2 as p2
    import run_batch64 as b64
    with contextlib.redirect_stdout(open(os.devnull, "w")):
        ctxs, _days, _prev = b64.contexts("QQQ")
    byd = {c["d"]: c for c in ctxs}
    res, tr = b64.collect(ctxs, D, style, "A")
    res = {d: v for d, v in res.items() if b64.filt_ok(byd[d], tr[d], filt)}
    out = []
    for d in sorted(res):
        e, x, size = res[d][0]
        t = tr[d]
        side = 1 if size > 0 else -1
        v = p2.usd_r(e, x, side, t["stop"])
        if v is not None:
            out.append((d, side, 570 + 5 * (t["i"] + 1), v))
    return out


def rebuild_rej():
    keep = from_p3("p3_105-106.csv", "105 L1n", "v-qqq-reject-short")
    a = defaultdict(list)
    for d, s, m, v in from_p2("p2_b94.csv", "b94 v-qqq-reject-short A"):
        a[(d, s, m)].append(v)
    out, miss = [], 0
    for d, s, m, _v in keep:
        if a.get((d, s, m)):
            out.append((d, s, m, a[(d, s, m)].pop(0)))
        else:
            miss += 1
    return out, len(keep), miss


@contextlib.contextmanager
def capture(mod, name, kpos):
    """Wrap mod.name to record the entry bar's timestamp (bars = arg 0, k = arg kpos) of every call."""
    orig = getattr(mod, name)
    got = []

    def wrap(*a, **k):
        got.append(a[0][a[kpos]][0])
        return orig(*a, **k)
    setattr(mod, name, wrap)
    try:
        yield got
    finally:
        setattr(mod, name, orig)


def rebuild_bp(kind):
    """$100R rows of a bp family with its own stop, from the batch's own code."""
    import chop_scoreboard_p2 as p2
    import index_engine as ie
    import run_batch1 as b1
    import run_batch3 as b3
    days, prev = ie.load("QQQ")
    res, ets = {}, []
    if kind == "F1T":
        import run_batch2 as b2
        with capture(b1, "sim", 1) as ets:
            res = b2.bounce(days, prev, 0.015, "target")
    elif kind == "C45T":
        import run_batch17 as b17
        with capture(b3, "sim_to", 1) as ets:
            res = b17.card45(days, target_r=2.0)
    elif kind == "P4F":
        import run_batch19 as b19
        with capture(b3, "sim_to", 1) as ets:
            res = b19.camarilla(days, prev, "fade")
    elif kind == "FH":
        import run_batch44 as b44
        bars_of = dict(days)
        out = []
        for d, (side, i0, lo, hi) in sorted(b44.signals(days, 1.0).items()):
            bars = bars_of[d]
            e, x, s = b44.trade(bars, side, i0, lo, hi, True)
            stop = lo * 0.999 if side > 0 else hi * 1.001
            if (side > 0 and e <= stop) or (side < 0 and e >= stop):
                continue
            v = p2.usd_r(e, x, side, stop)
            if v is not None:
                out.append((d, side, emin(bars[i0][0]), v))
        return out
    last = {}
    for ts in ets:
        last[dt.datetime.fromtimestamp(ts, NY).date()] = ts
    out = []
    for d in sorted(res):
        side, entry, stop, px, _how = res[d]
        v = p2.usd_r(entry, px, side, stop)
        if v is not None:
            out.append((d, side, emin(last[d]), v))
    return out


def load_cand(cid, src):
    note = ""
    if src[0] == "p3":
        rows = from_p3(src[1], src[2], src[3])
    elif src[0] == "p2":
        rows = from_p2(src[1], src[2])
    elif src[0] == "b64":
        rows = rebuild_m(src[1], src[2], src[3])
    elif src[0] == "rej":
        rows, n, miss = rebuild_rej()
        note = "105 L1n trades %d, matched to b94 A $100R %d, unmatched (dropped) %d" % (n, len(rows), miss)
    else:
        rows = rebuild_bp(src[1])
        fn, line = BP_REF[cid]
        ref = []
        with open(os.path.join(CT, fn)) as f:
            for r in csv.DictReader(f):
                if r["line"] == line:
                    ref.append((r["date"][:10], int(r["side"])))
        got = sorted((d.isoformat(), s) for d, s, _m, _v in rows)
        note = "rebuilt %d trades vs %s rows of %s: %d; same (date, side) multiset: %s" % (
            len(rows), fn, line, len(ref), "yes" if sorted(ref) == got else "NO")
    return rows, note


def printed_chop(cid):
    """(CHOP n, CHOP $ total) printed by the scoreboard for this candidate, or None."""
    if cid not in SCORE_NAME:
        return None
    pk, name = SCORE_NAME[cid]
    path = os.path.join(OUT, "chop_scoreboard_%s.txt" % pk)
    try:
        txt = open(path).read().splitlines()
    except OSError:
        return None
    for ln in txt:
        if pk == "p3":
            m = re.match(r"^\s*\d+\s+" + re.escape(name) + r"\s+(\d+)\s+([+-]?\d+)\s", ln)
            if m:
                return int(m.group(1)), float(m.group(2))
        else:
            m = re.match(r"^\s*\d+\s+" + re.escape(name) + r"\s+\d+\s+\S+\s+(\d+)\s+\S+\s+\S+\s+\S+\s+\S+\s+([+-]?\d+)\s",
                         ln)
            if m:
                return int(m.group(1)), float(m.group(2))
    return None


# ---------------------------------------------------------------- statistics


def maxdd_rows(V):
    """run_batch108d.maxdd's walk for each row of V (draws x trades)."""
    V = np.atleast_2d(V)
    if V.shape[1] == 0:
        return np.zeros(V.shape[0])
    cum = np.cumsum(V, axis=1)
    peak = np.maximum.accumulate(np.maximum(cum, 0.0), axis=1)
    return (peak - cum).max(axis=1)


def pstar(means):
    """Break-even accuracy from the mean $ at each grid p (registered rule). Returns (text, value or None)."""
    pos = [m > 0 for m in means]
    if all(pos):
        return "<=0.20", 0.20
    if not pos[-1]:
        return ">0.70", None
    j = len(pos) - 1
    while j > 0 and pos[j - 1]:
        j -= 1
    if j == 0:
        return "<=0.20", 0.20
    p0, p1, m0, m1 = PGRID[j - 1], PGRID[j], means[j - 1], means[j]
    v = p0 + (p1 - p0) * (0 - m0) / (m1 - m0) if m1 != m0 else p1
    return "%.2f" % v, v


def apstar(mc, mn):
    """Analytic break-even share of CHOP days: mean $ per CHOP day mc, per non-CHOP day mn (information)."""
    if not (mc == mc and mn == mn) or mc <= mn:
        return "none"
    v = mn / (mn - mc)
    return "<=0" if v <= 0 else (">=1" if v >= 1 else "%.2f" % v)


# ---------------------------------------------------------------- main computation


def run(DAYS, g4, cands, out):
    w = out
    dates = [D["d"] for D in DAYS]
    N = len(dates)
    ix = {d: i for i, d in enumerate(dates)}
    L = cs.load_labels()
    chop = np.array([bool(L[d]["CHOP"]) if d in L else False for d in dates])
    rt = np.array([L[d]["RT11"] == 1 if d in L else False for d in dates])
    per = np.array([b137.pidx(d) for d in dates])
    pmask = [per == k for k in range(3)]
    w("CALENDAR: %d trade days %s..%s; CHOP days %s; RT11 days %s; CHOP share of RT11 days %s" % (
        N, dates[0], dates[-1], " / ".join("%s %d" % (PN[k], int(chop[pmask[k]].sum())) for k in range(3)),
        " / ".join("%s %d" % (PN[k], int(rt[pmask[k]].sum())) for k in range(3)),
        " / ".join("%s %.1f%%" % (PN[k], 100.0 * (chop & rt)[pmask[k]].sum() / max(1, rt[pmask[k]].sum()))
                   for k in range(3))))

    # desk trades in entry order
    drow = sorted([(ix[r[0]], emin(r[1]), j, r[3]) for j, r in enumerate(g4) if r[0] in ix])
    d_day = np.array([x[0] for x in drow])
    d_min = np.array([x[1] for x in drow])
    d_val = np.array([x[3] for x in drow])
    base_dd = float(maxdd_rows(d_val)[0])
    base_per = [float(d_val[per[d_day] == k].sum()) for k in range(3)]
    w("G4BASE in entry order: %d trades, $%+.0f, max drawdown %.0f (dev %+.0f check %+.0f hold %+.0f)" % (
        len(d_val), d_val.sum(), base_dd, *base_per))
    w("")

    # draws
    rng = np.random.default_rng(SEED)
    draws = {}
    for p in PGRID:
        M = np.zeros((NDRAW, N), dtype=bool)
        for k in range(NDRAW):
            for q in range(3):
                ic = np.flatnonzero(pmask[q] & chop)
                inn = np.flatnonzero(pmask[q] & ~chop)
                n = len(ic)
                kc = int(math.floor(p * n + 0.5))
                M[k, rng.choice(ic, kc, replace=False)] = True
                M[k, rng.choice(inn, n - kc, replace=False)] = True
        draws[p] = M
    modes = [("ORACLE", 660, chop[None, :]), ("ORACLE", 720, chop[None, :]), ("RT", 660, rt[None, :])]
    for C in CALLS:
        for p in PGRID:
            modes.append(("p=%.2f" % p, C, draws[p]))

    def dsum(v, after):
        a = np.zeros(N)
        np.add.at(a, d_day[after], v[after])
        return a

    desk_after = {C: dsum(d_val, d_min >= C) for C in CALLS}
    desk_nafter = {C: dsum(np.ones(len(d_val)), d_min >= C) for C in CALLS}

    def per_stats(Mx, v):
        """[(mean, p10, p90) per period] + all of the summed day vector v over called masks Mx (draws x N)."""
        res = []
        for k in range(3):
            s = (Mx[:, pmask[k]].astype(float) @ v[pmask[k]])
            res.append((float(s.mean()), float(np.percentile(s, 10)), float(np.percentile(s, 90))))
        s = Mx.astype(float) @ v
        res.append((float(s.mean()), float(np.percentile(s, 10)), float(np.percentile(s, 90))))
        return res

    def fmt3(st, rnd=False):
        if rnd:
            return " ".join("%s %+7.0f [%+6.0f %+6.0f]" % (nm, a, b, c) for nm, (a, b, c) in zip(PN + ("all",), st))
        return " ".join("%s %+7.0f" % (nm, a) for nm, (a, _b, _c) in zip(PN + ("all",), st))

    def dd_for(Mx, C, c_day=None, c_min=None, c_val=None, sit=False):
        """Mean max drawdown over draws of (desk with policy) + candidate, entry order."""
        called_d = Mx[:, d_day] & (d_min >= C)[None, :]
        dv = np.broadcast_to(d_val, called_d.shape) * (~called_d if sit else 1)
        if c_val is None or len(c_val) == 0:
            return float(maxdd_rows(dv).mean())
        cv = c_val[None, :] * (Mx[:, c_day] & (c_min >= C)[None, :])
        key = np.concatenate([d_day * 2000 + d_min * 2, c_day * 2000 + c_min * 2 + 1])
        sub = np.concatenate([np.arange(len(d_val)), np.arange(len(c_val))])
        order = np.lexsort((sub, key))
        V = np.concatenate([dv, cv], axis=1)[:, order]
        return float(maxdd_rows(V).mean())

    # SITOUT alone
    w("=" * 120)
    w("SITOUT ALONE (no new desk entries at or after C on called days; no candidate). Addition vs G4BASE = minus the"
      " removed trades' $")
    sit_rows = {}
    for name, C, Mx in modes:
        rem_n = per_stats(Mx, desk_nafter[C])
        add = per_stats(Mx, -desk_after[C])
        dd = dd_for(Mx, C, sit=True)
        sit_rows[(name, C)] = add
        rnd = Mx.shape[0] > 1
        w("   %-7s C %s | removed desk trades %6.0f | addition %s | maxDD %.0f (G4BASE %.0f, %+.0f)" % (
            name, hm(C), rem_n[3][0], fmt3(add, rnd), dd, base_dd, dd - base_dd))
    for C in CALLS:
        ps = []
        for k in range(3):
            ps.append(pstar([sit_rows[("p=%.2f" % p, C)][k][0] for p in PGRID])[0])
        mc = [desk_after[C][pmask[k] & chop].mean() for k in range(3)]
        mn = [desk_after[C][pmask[k] & ~chop].mean() for k in range(3)]
        w("   SITOUT break-even accuracy C %s: p* dev %s check %s hold %s | analytic %s" % (
            hm(C), *ps, " / ".join(apstar(-mc[k], -mn[k]) for k in range(3))))
    rng_b = np.random.default_rng([SEED, 2])
    sit_rt = -desk_after[660] * rt
    w("   SITOUT RT bootstrap (full sample, share of draws > 0): %.3f" % b108.boot_share(sit_rt, rng_b))
    w("")

    # candidates
    summary = []
    for cid, label, rows, note in cands:
        w("=" * 120)
        inside = [r for r in rows if r[0] in ix]
        c_day = np.array([ix[r[0]] for r in inside], dtype=int)
        c_min = np.array([r[2] if r[2] is not None else -1 for r in inside], dtype=int)
        c_val = np.array([r[3] for r in inside], dtype=float)
        w("%s  %s: %d trades (%d on DAYS, %d outside dropped; no entry time %d); entries at/after 11:00 %d, 12:00 %d" % (
            cid, label, len(rows), len(inside), len(rows) - len(inside), int((c_min < 0).sum()),
            int((c_min >= 660).sum()), int((c_min >= 720).sum())))
        if note:
            w("   " + note)
        res = {}
        for name, C, Mx in modes:
            a = c_min >= C
            cv = np.zeros(N)
            np.add.at(cv, c_day[a], c_val[a])
            cn = np.zeros(N)
            np.add.at(cn, c_day[a], 1.0)
            st = per_stats(Mx, cv)
            nn = per_stats(Mx, cn)
            sc = per_stats(Mx, cv - desk_after[C])
            res[(name, C)] = st
            rnd = Mx.shape[0] > 1
            ddk = dd_for(Mx, C, c_day, c_min, c_val, sit=False)
            dds = dd_for(Mx, C, c_day, c_min, c_val, sit=True)
            w("   %-7s C %s | cand n %6.1f | cand $ = KEEP+cand addition %s" % (name, hm(C), nn[3][0], fmt3(st, rnd)))
            w("   %-7s         | SITOUT+cand addition %s | maxDD KEEP+cand %+.0f, SITOUT+cand %+.0f vs G4BASE" % (
                "", fmt3(sc, rnd), ddk - base_dd, dds - base_dd))
            if name == "RT":
                res["rt_vec"] = cv
                res["rt_sit_vec"] = cv - desk_after[C]
        verdict = []
        for C in CALLS:
            a = c_min >= C
            cv = np.zeros(N)
            np.add.at(cv, c_day[a], c_val[a])
            ps, pv = [], []
            for k in range(3):
                t, v = pstar([res[("p=%.2f" % p, C)][k][0] for p in PGRID])
                ps.append(t)
                pv.append(v)
            an = [apstar(cv[pmask[k] & chop].mean(), cv[pmask[k] & ~chop].mean()) for k in range(3)]
            c1 = all(res[("p=0.30", C)][k][0] > 0 for k in range(3))
            c2 = all(v is not None and v <= 0.30 for v in pv)
            c3 = all(res[("RT", 660)][k][0] > 0 for k in range(3))
            why = [x for x, ok in (("(1) p=0.30 not > 0 in every period", c1), ("(2) p* > 0.30 in a period", c2),
                                   ("(3) RT not > 0 in every period", c3)) if not ok]
            ok = c1 and c2 and c3
            verdict.append((C, ok, ps, why))
            w("   C %s break-even accuracy p*: dev %s check %s hold %s | analytic %s | %s" % (
                hm(C), *ps, " / ".join(an), "PASS (usable: live shadow candidate only)" if ok else
                "fail: " + "; ".join(why)))
        b1 = b108.boot_share(res["rt_vec"], rng_b)
        b2 = b108.boot_share(res["rt_sit_vec"], rng_b)
        rtv = res[("RT", 660)]
        w("   RT bootstrap (full sample, share of draws > 0): KEEP+cand %.3f, SITOUT+cand %.3f" % (b1, b2))
        summary.append((cid, verdict, rtv, b1))
        w("")

    w("=" * 120)
    w("SUMMARY (pass rule frozen; per call time; RT = candidate $ on RT11 days after 11:00, by period)")
    for cid, verdict, rtv, b1 in summary:
        w("   %-6s RT dev %+7.0f check %+7.0f hold %+7.0f (boot %.3f) | %s" % (
            cid, rtv[0][0], rtv[1][0], rtv[2][0], b1, " | ".join(
                "C %s p* %s/%s/%s %s" % (hm(C), *ps, "PASS" if ok else "fail") for C, ok, ps, _w in verdict)))
    n_pass = sum(1 for _c, v, _r, _b in summary for _C, ok, _p, _w in v if ok)
    w("PASSES: %d of %d (candidate x call time). Any pass is a candidate for live SHADOW only, never approval; "
      "about 2,000 lines were screened before this batch." % (n_pass, 2 * len(summary)))
    w("SITOUT alone at p = 0.30 (C 11:00): %s" % fmt3(sit_rows[("p=0.30", 660)], True))
    w("SITOUT alone RT (C 11:00): %s" % fmt3(sit_rows[("RT", 660)]))


def main():
    print("Batch 141: chop-day switch-on lines under simulated chop calls (research only; pre-registered).")
    print('Jose, 15 Dec 2026: "look at every strategy we have that we\'ve checked ... mathematically go through every'
          ' single one to see which one can help us to do these choppy days".')
    lo, hi = (dt.date(2016, 4, 1), dt.date(2016, 6, 30)) if SMOKE else (None, None)
    DAYS, cards, ngate, _G, trend, DR = b137.prepare(lo, hi)
    g4 = b131.sim(cards, b137.gated(ngate, b137.RT(trend, DR), "G4"), DAYS, MODE)
    if SMOKE:
        print("SMOKE: %d days, G4BASE trades %d" % (len(DAYS), len(g4)))
    else:
        ref = b133.ref_row(B137_OUT, "G4")
        ok, txt = b131.same_as(ref, g4)
        n = s = 0
        with open(os.path.join(CT, "p3_137.csv")) as f:
            for r in csv.DictReader(f):
                if r["variant"] == "G4" and r["line"] == "DESK":
                    n += 1
                    s += float(r["usd"])
        print("(0) REPRODUCTION CHECK G4BASE vs batch 137's G4 desk row %s: %s -> %s | p3_137.csv G4 DESK n %d $%+.0f" % (
            ref, txt, "same" if ok else "FAILED CHECK", n, s))
        if not ok:
            print("FAILED CHECK. STOP: G4BASE does not reproduce; nothing else run.")
            return
    sys.stdout.flush()
    L = cs.load_labels()
    cands = []
    for cid, label, src in CANDS:
        rows, note = load_cand(cid, src)
        if SMOKE:
            print("SMOKE: %s rows %d" % (cid, len(rows)))
        else:
            res = cs.score([(d, s, "", v) for d, s, _m, v in rows], L)
            got = (res[("CHOP", "ALL")]["n"], res[("CHOP", "ALL")]["tot"])
            ref = printed_chop(cid)
            extra = "scoreboard CHOP n / $ %s vs rebuilt %d / %+.0f -> %s" % (
                ref, got[0], got[1], "n/a" if ref is None else (
                    "same" if ref[0] == got[0] and abs(ref[1] - got[1]) <= 1 else "DIFFERS"))
            note = (note + "; " if note else "") + extra
            print("(0) %s %s" % (cid, note))
        cands.append((cid, label, rows, note))
    sys.stdout.flush()
    global NDRAW
    if SMOKE:
        NDRAW = 20
        with open(os.devnull, "w") as dn:
            run(DAYS, g4, cands, lambda s: print(s, file=dn))
        print("SMOKE: report code ran without error (output suppressed, no $ read)")
        return
    print()
    run(DAYS, g4, cands, print)


if __name__ == "__main__":
    main()
