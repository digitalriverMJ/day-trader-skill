"""Batch 138: SENSITIVITY OF THE JB-1 DAY-DIRECTION GATE G4 (batch 137). Information, not selection.
Batch 137 (research/run_batch137.py, pre-registered 6843c1f) found one JB-1 gate that passed the frozen pass rule:
G4 = JB-1 long only if the last closed 1-minute close is above the day's open AND above the session VWAP AND the
last completed 5-minute EMA is above the one before it; short the mirror. Its bootstrap share was low for the
number of tries in the programme, so it may be luck. This batch asks whether G4's result survives small changes to its parts
(a real effect should not hang on one exact setting). G4 STAYS THE CANDIDATE WHATEVER COMES OUT: nothing in this
batch may be picked as a replacement for G4, and no neighbour is "chosen" even if it does better.
Research only: no orders, no broker calls, no download (cached research data and files already in the scratchpad
only), nothing here changes trader-desk/, trail_watch.py, research/jb1_bb.py, a card file, a live rule or a scheduled
task. EVERYTHING BELOW WAS WRITTEN AND COMMITTED BEFORE THE FIRST FULL RUN. Before the commit the code was only run
with B138_SMOKE=1 (crash check, counts only, no $). Any later change is added below as a labelled AMENDMENT,
committed separately before the re-run.

NOTE ON G4's EMA (found while writing this batch, from the code, before any run): batch 137's text calls G4's EMA a
"5-minute EMA20", but the code it calls (run_batch95.Trend, the F2 EMA, e + 2/51 x (c - e)) is a 5-minute EMA50
(alpha 2 / (50 + 1)), the same EMA50 that desk.py's F2 uses. So G4 AS RUN uses the 5-minute EMA50. G4 is kept exactly
as run (batch 137's code, imported). The neighbours below are defined around what G4 really is:
  the caller's list asked for "N1 EMA10 instead of EMA20; N2 EMA50". EMA50 is G4 itself, not a neighbour, so N2 is
  the 5-minute EMA20 (the length batch 137's text named). N7 keeps the caller's 15-minute EMA20 (its span, about 300
  minutes, is close to the 5-minute EMA50's, about 250 minutes: the same trend read on a slower bar).

ENGINE, DATA, DESK, PERIODS: batch 137's, imported (run_batch137.prepare, b131.sim with P400 and the $750 limit,
  NEWBASE's gate ngate, run_batch137.RT and run_batch137.gated for G4 itself, run_batch137.day_reads for T1).
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
REPRODUCTION CHECK (printed first; FAILED CHECK and stop if any fails):
  (a) NEWBASE: trades, total, max drawdown, dev / check / hold as batch 133's NEWBASE row (read from
      trader/research/batch133_out.txt, each within $1) and HANDOVER.md's NEWBASE total and max DD;
  (b) G4 (batch 137's code, unchanged): the G4 desk row of trader/research/batch137_out.txt (trades equal; total,
      max DD, dev, check, hold each within $1) AND the G4 JB-1 line there (JB-1 trades equal, JB-1 $ within $1);
  (c) the EMA builder used for the neighbours, run with 5-minute bars and length 50, gives exactly run_batch95.Trend's
      EMA series (same end times, values equal), and during the G4 run the generic G4 condition below agrees with
      batch 137's RT.day_dir on every JB-1 signal call (mismatches must be 0).
  The reference figures are read from those files (outside git); none is written in this script.

NEIGHBOURS (each applied to JB-1 only, in the same place as G4: an extra condition read at the JB-1 entry minute E
  from closed data only, before NEWBASE's own gate; the ten other lines and every other rule as NEWBASE).
  OPEN = last closed 1-minute close above the day's open (09:30 bar open) for a long, below for a short.
  VWAP = last closed 1-minute close above the session VWAP (run_batch95.Trend's vw through that bar) for a long,
         below for a short.
  EMA(P, L) = the last completed P-minute EMA of length L (alpha 2 / (L + 1), continuous across days on
         regular-session P-minute closes, built exactly like run_batch95.Trend's EMA) above the one before it for a
         long, below for a short.
  G4 = OPEN and VWAP and EMA(5, 50)  (batch 137's code)
  N1 = OPEN and VWAP and EMA(5, 10)
  N2 = OPEN and VWAP and EMA(5, 20)
  N3 = OPEN and VWAP                 (drop the EMA condition)
  N4 = VWAP and EMA(5, 50)           (drop the open condition)
  N5 = OPEN and EMA(5, 50)           (drop the VWAP condition)
  N6 = VWAP only
  N7 = OPEN and VWAP and EMA(15, 20)
REPORTED for each neighbour (and G4 again for reference): JB-1 trades, won %, $, longs / shorts, dev / check / hold,
  refused signals; desk trades, total $, max DD, dev / check / hold, the differences vs NEWBASE by period and in max
  DD; PASS / fail under batch 137's frozen pass rule (desk total beats NEWBASE's in EACH of dev, check and hold AND
  full-sample max DD no worse than NEWBASE's), with the failing criteria; moving block bootstrap (run_batch108.
  boot_share, 20-day blocks, 1,000 draws) of the day-by-day desk difference vs NEWBASE, seed 138, one generator drawn
  in the order N1..N7 then G4 (full sample then hold-out for each). Then: how many of the 7 neighbours beat NEWBASE
  in all three periods (with and without the DD criterion).
G4 DETAIL (information): (i) per calendar year 2016..2026: G4's JB-1 trades and $, NEWBASE's JB-1 trades and $, G4
  desk $, NEWBASE desk $, the desk difference; count of years G4's desk is ahead. (ii) G4's JB-1 longs vs shorts per
  period vs NEWBASE's JB-1. (iii) JB-1 on T1 trend days vs non-trend days (batch 137's T1: close in the top / bottom
  10% of the day's range AND range >= the 60-session median) per period, for NEWBASE's JB-1 and G4's JB-1, and the
  change (G4 minus NEWBASE): does G4 mainly cut the non-trend-day losses? Also with-trend / against-trend on trend days.
15 DEC 2026 REPLAY (information; that day is not in the research data): if a Yahoo QQQ 1-minute file covering Tue
  15 Dec 2026 exists in the scratchpad from earlier batches (searched in this order: b121, b120, b119, b117, chopdl;
  the first that holds 15 Dec bars and covers the most of the day is used), rebuild OPEN, VWAP (typical price x
  volume from 09:30), the continuous 5-minute EMA50 / EMA20 / EMA10 and the 15-minute EMA20 from the regular-session
  bars in that file (all its days, so the EMAs are warmed up), and for each live JB-1 entry that day (09:56 short,
  10:51 long, 11:08 long, 11:55 long, 13:06 long, 14:08 long, 14:51 short, 15:07 long; E = that minute's start, the
  last closed bar = the minute before) say whether G4 (and each neighbour) would have allowed or blocked it and which
  part failed. Entries after the file's last bar: "no data". The live result of each entry is quoted from
  scratchpad/rev_2026-12-15.txt where it is listed. Yahoo bars are not the SIP bars the backtest uses (VWAP and the
  EMA can differ slightly). If no file holds 15 Dec bars, the output says so.
MULTIPLE TESTING: the neighbours are not new tries for selection (nothing is chosen), but they are reported with the
  programme count (about 79 before this batch).
A PASS is evidence only: nothing is approved here; a change goes live only if the owner or the reviewer decide.
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch138.py > trader/research/batch138_out.txt
       B138_SMOKE=1 RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch138.py   (crash check only)

AMENDMENTS: none.
"""
import bisect
import contextlib
import datetime as dt
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch137 as b137  # noqa: E402

b133, b131, b123 = b137.b133, b137.b131, b137.b123
b108, b108d, b112, b107, b105, b95 = b137.b108, b137.b108d, b137.b112, b137.b107, b137.b105, b137.b95
PERIODS = b108.PERIODS
PNAMES = ("dev", "check", "hold")
SEED = 138
MODE = b137.MODE
JB1 = b137.JB1
OUT = b137.OUT
B133_OUT = b137.B133_OUT
B137_OUT = os.path.join(OUT, "batch137_out.txt")
SCRATCH = os.environ.get("RESEARCH_SCRATCH", os.path.dirname(b137.b88.DATA))
PROGRAMME_BEFORE = 79

# name -> (OPEN, VWAP, EMA spec (P minutes, length) or None)
SPECS = {
    "G4": (True, True, (5, 50)),
    "N1": (True, True, (5, 10)),
    "N2": (True, True, (5, 20)),
    "N3": (True, True, None),
    "N4": (False, True, (5, 50)),
    "N5": (True, False, (5, 50)),
    "N6": (False, True, None),
    "N7": (True, True, (15, 20)),
}
NEIGH = ["N1", "N2", "N3", "N4", "N5", "N6", "N7"]
LIVE = [("09:56", -1), ("10:51", 1), ("11:08", 1), ("11:55", 1), ("13:06", 1), ("14:08", 1), ("14:51", -1),
        ("15:07", 1)]
REPLAY_DAY = dt.date(2026, 12, 15)
REPLAY_FILES = ["b121/qqq_yahoo_1m_5d.json", "b120/qqq_yahoo_1m_5d.json", "b119/qqq_yahoo_1m_5d.json",
                "b117/qqq_yahoo_1m_1d.json", "chopdl/q2.json", "chopdl/q.json"]


# ---------------------------------------------------------------- EMA series (as run_batch95.Trend)


def ema_series(days, P, L):
    """(ends, values): continuous P-minute EMA(L) on regular-session P-minute closes, built as run_batch95.Trend."""
    a = 2.0 / (L + 1)
    ends, vals = [], []
    e = None
    for d in sorted(days):
        end = 780 if b95.di.is_early_close(d) else 960
        b = [x for x in days[d] if 570 <= x["m"] < end]
        if not b:
            continue
        t930 = b95.ts_min(d, 570)
        g = {}
        for x in b:
            g[(x["m"] - 570) // P] = x
        for k in sorted(g):
            c = g[k]["c"]
            e = c if e is None else e + a * (c - e)
            ends.append(t930 + 60 * P * k + 60 * P)
            vals.append(e)
    return ends, vals


class Cond(object):
    """Neighbour conditions at a JB-1 entry (closed data only), on run_batch95.Trend's per-day reads."""

    def __init__(self, trend, emas):
        self.trend, self.emas = trend, emas

    def ok(self, name, D, E, side):
        use_o, use_v, spec = SPECS[name]
        T = self.trend.D.get(D["d"])
        if T is None:
            return False
        n = bisect.bisect_right(T["ts"], E - 60)
        if not n:
            return False
        c, v = T["c"][n - 1], T["vw"][n - 1]
        if use_o and not (c > T["o0"] if side > 0 else c < T["o0"]):
            return False
        if use_v and not (c > v if side > 0 else c < v):
            return False
        if spec is not None:
            ends, vals = self.emas[spec]
            k = bisect.bisect_right(ends, E) - 1
            if k < 1:
                return False
            if not (vals[k] > vals[k - 1] if side > 0 else vals[k] < vals[k - 1]):
                return False
        return True


REFUSED = {}


def gated(base, cond, name):
    REFUSED[name] = 0

    def fn(card, D, E, side):
        if card["cid"] == JB1 and not cond.ok(name, D, E, side):
            REFUSED[name] += 1
            return False
        return base(card, D, E, side)
    return fn


class CheckRT(b137.RT):
    """batch 137's RT, unchanged; also counts disagreements with the generic G4 condition."""

    def __init__(self, trend, DR, cond):
        b137.RT.__init__(self, trend, DR)
        self.cond_ = cond
        self.calls = self.mis = 0

    def cond(self, g, D, E, side):
        a = b137.RT.cond(self, g, D, E, side)
        self.calls += 1
        if a != self.cond_.ok("G4", D, E, side):
            self.mis += 1
        return a


# ---------------------------------------------------------------- reference rows


def ref_jb1_g4(path):
    """(n, $) of the G4 JB-1 line in batch 137's output."""
    try:
        for ln in open(path):
            m = re.match(r"\s+G4\s+n\s+(\d+)\s+won\s+[\d.]+%\s+\$\s*([+-]\d+)", ln)
            if m:
                return int(m.group(1)), float(m.group(2))
    except OSError:
        return None
    return None


# ---------------------------------------------------------------- helpers


def pidx(d):
    for i, p in enumerate(PERIODS):
        if b105.in_p(d, p):
            return i
    return None


def tot(rows):
    return sum(r[3] for r in rows)


def short(rows):
    n = len(rows)
    return "n %5d $%+8.0f $/tr %+7.2f" % (n, tot(rows), tot(rows) / n if n else 0.0)


def won(rows):
    return 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)


def jb_line(name, jr, refused):
    lg = [r for r in jr if r[2] > 0]
    sh = [r for r in jr if r[2] < 0]
    p = b112.per(jr)
    return "   %-8s n %5d won %5.1f%% $%+8.0f | longs %5d $%+8.0f | shorts %5d $%+8.0f | dev / check / hold %+.0f / %+.0f" \
        " / %+.0f | refused %s" % (name, len(jr), won(jr), tot(jr), len(lg), tot(lg), len(sh), tot(sh), p[0], p[1],
                                   p[2], refused)


def spec_txt(name):
    o, v, s = SPECS[name]
    parts = (["open"] if o else []) + (["VWAP"] if v else []) + (["%d-min EMA%d" % s] if s else [])
    return " + ".join(parts)


# ---------------------------------------------------------------- 15 Dec replay


def load_replay():
    """(path, {date: [bar dicts t, m, o, h, l, c, v]}) from the best scratchpad Yahoo file, or (None, reason)."""
    best = None
    for rel in REPLAY_FILES:
        p = os.path.join(SCRATCH, rel)
        try:
            r = json.load(open(p))["chart"]["result"][0]
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            continue
        ts, q = r.get("timestamp") or [], r["indicators"]["quote"][0]
        days = {}
        for i, t in enumerate(ts):
            if q["close"][i] is None or q["open"][i] is None:
                continue
            ny = b95.core.ny_of_ts(t)
            m = ny.hour * 60 + ny.minute
            if not 570 <= m < 960:
                continue
            days.setdefault(ny.date(), []).append({"t": t - ny.second, "m": m, "o": q["open"][i], "h": q["high"][i],
                                                   "l": q["low"][i], "c": q["close"][i], "v": q["volume"][i] or 0})
        if REPLAY_DAY not in days:
            continue
        for d in days:
            days[d].sort(key=lambda x: x["t"])
        last = days[REPLAY_DAY][-1]["t"]
        if best is None or last > best[2]:
            best = (p, days, last)
    if best is None:
        return None, "no QQQ 1-minute file in the scratchpad holds Tue 15 Dec 2026 bars"
    return best[0], best[1]


def replay():
    print("(5) TUE 15 DEC 2026 REPLAY (information; not in the research data)")
    path, days = load_replay()
    if path is None:
        print("   %s: no replay." % days)
        return
    b = days[REPLAY_DAY]
    print("   file %s: %d regular-session bars on 15 Dec, %s..%s NY (days in file: %s)" % (
        path, len(b), b95.core.ny_of_ts(b[0]["t"]).strftime("%H:%M"), b95.core.ny_of_ts(b[-1]["t"]).strftime("%H:%M"),
        ", ".join(str(d) for d in sorted(days))))
    emas = {s: ema_series(days, *s) for s in {v[2] for v in SPECS.values() if v[2]}}
    o0 = b[0]["o"]
    ts, cl, vw = [], [], []
    pv = vv = 0.0
    for x in b:
        pv += (x["h"] + x["l"] + x["c"]) / 3.0 * x["v"]
        vv += x["v"]
        ts.append(x["t"])
        cl.append(x["c"])
        vw.append(pv / vv if vv else x["c"])
    pnl = {}
    try:
        for ln in open(os.path.join(SCRATCH, "rev_2026-12-15.txt")):
            m = re.match(r"\s+(\d\d:\d\d) v-qqq-jb1-bb\s+(long|short).*?->\s+[\d.]+\s+([+-][\d.]+)", ln)
            if m:
                pnl[m.group(1)] = float(m.group(3))
    except OSError:
        pass
    last_t = b[-1]["t"]
    print("   day open %.2f (Yahoo 09:30 bar open). Columns: last closed 1-min close, VWAP, 5-min EMA50 last / before,"
          " then allow / BLOCK for G4 and each neighbour" % o0)
    blocked = []
    for hm, side in LIVE:
        E = b95.core.ts_at(REPLAY_DAY, hm)
        live = pnl.get(hm)
        lt = "live $%+.2f" % live if live is not None else "live $ not in rev file"
        if E - 60 > last_t:
            print("   %s %-5s no data (file ends %s) | %s" % (hm, "long" if side > 0 else "short",
                                                             b95.core.ny_of_ts(last_t).strftime("%H:%M"), lt))
            continue
        n = bisect.bisect_right(ts, E - 60)
        c, v = cl[n - 1], vw[n - 1]
        res = []
        for name in ["G4"] + NEIGH:
            uo, uv, spec = SPECS[name]
            fail = []
            if uo and not (c > o0 if side > 0 else c < o0):
                fail.append("open")
            if uv and not (c > v if side > 0 else c < v):
                fail.append("VWAP")
            if spec:
                ends, vals = emas[spec]
                k = bisect.bisect_right(ends, E) - 1
                if k < 1 or not (vals[k] > vals[k - 1] if side > 0 else vals[k] < vals[k - 1]):
                    fail.append("EMA")
            res.append((name, fail))
        ends, vals = emas[(5, 50)]
        k = bisect.bisect_right(ends, E) - 1
        g4 = res[0][1]
        if g4:
            blocked.append((hm, live))
        print("   %s %-5s close %.2f VWAP %.2f EMA50 %.3f / %.3f | G4 %s | %s | %s" % (
            hm, "long" if side > 0 else "short", c, v, vals[k], vals[k - 1],
            "BLOCK (" + ", ".join(g4) + ")" if g4 else "allow",
            " ".join("%s %s" % (nm, "B" if f else "a") for nm, f in res[1:]), lt))
    known = [x for x in blocked if x[1] is not None]
    print("   G4 would have blocked %d of the replayable entries: %s; live $ of those blocked (where known) %+.2f" % (
        len(blocked), ", ".join(h for h, _ in blocked) or "none", sum(x[1] for x in known)))
    print()


# ---------------------------------------------------------------- report


def report(DAYS, nb, res, DR):
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    np_ = b112.per(nb)
    ntot, ndd = tot(nb), b108d.maxdd([r[3] for r in nb])
    jbn = [r for r in nb if r[6] == JB1]

    print("(1) NEIGHBOURS OF G4 (JB-1 only). JB-1 lines:")
    print(jb_line("NEWBASE", jbn, "-"))
    for name in ["G4"] + NEIGH:
        print(jb_line(name, [r for r in res[name] if r[6] == JB1], REFUSED.get(name, "-")) + "  [%s]" % spec_txt(name))
    print()
    boots = {}
    for name in NEIGH + ["G4"]:
        diff = b108.daily(res[name], dates) - nbd
        boots[name] = (b108.boot_share(diff, rng), b108.boot_share(diff[hmask], rng))
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s | failing" % (
        "desk", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    summ = []
    for name in ["G4"] + NEIGH:
        rows = res[name]
        p, dd, head = b123.row(name, rows)
        fails = [PNAMES[i] for i in range(3) if not p[i] > np_[i]]
        all3 = not fails
        if dd > ndd:
            fails.append("maxDD")
        bs, bh = boots[name]
        print(head + " %-5s | %5.3f %5.3f | %s" % ("PASS" if not fails else "fail", bs, bh, ", ".join(fails) or "-"))
        summ.append((name, not fails, all3, fails, p, dd, tot(rows), bs, bh))
    print()
    print("   differences vs NEWBASE:")
    for name, ok, all3, fails, p, dd, t, bs, bh in summ:
        print("   %-3s desk %+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | maxDD %+7.0f | %-4s%s | boot %.3f / %.3f"
              " | %s" % (name, t - ntot, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], dd - ndd,
                         "PASS" if ok else "fail", "" if ok else " (" + ", ".join(fails) + ")", bs, bh, spec_txt(name)))
    nb3 = sum(1 for s in summ if s[0] != "G4" and s[2])
    npass = sum(1 for s in summ if s[0] != "G4" and s[1])
    print("   neighbours ahead of NEWBASE in all three periods: %d of %d; passing the full rule (with maxDD): %d of %d" %
          (nb3, len(NEIGH), npass, len(NEIGH)))
    print()

    g4 = res["G4"]
    jbg = [r for r in g4 if r[6] == JB1]
    print("(2) G4 YEAR BY YEAR (JB-1 own and desk vs NEWBASE)")
    print("   %4s | %-26s | %-26s | %10s %10s %9s" % ("year", "G4 JB-1", "NEWBASE JB-1", "G4 desk", "NB desk",
                                                     "desk diff"))
    ahead = 0
    years = list(range(2016, 2027))
    for y in years:
        a = [r for r in jbg if r[0].year == y]
        b = [r for r in jbn if r[0].year == y]
        gd = tot([r for r in g4 if r[0].year == y])
        nd = tot([r for r in nb if r[0].year == y])
        ahead += gd > nd
        print("   %4d | n %5d $%+9.0f        | n %5d $%+9.0f        | %+10.0f %+10.0f %+9.0f" % (
            y, len(a), tot(a), len(b), tot(b), gd, nd, gd - nd))
    print("   G4 desk ahead of NEWBASE in %d of %d years" % (ahead, len(years)))
    print()

    print("(3) G4 LONGS vs SHORTS (JB-1 own)")
    for pn, pi in (("dev", 0), ("check", 1), ("hold", 2), ("ALL", None)):
        for lab, sd in (("longs", 1), ("shorts", -1)):
            a = [r for r in jbg if r[2] == sd and (pi is None or pidx(r[0]) == pi)]
            b = [r for r in jbn if r[2] == sd and (pi is None or pidx(r[0]) == pi)]
            print("   %-5s %-6s G4 %s won %5.1f%% | NEWBASE %s won %5.1f%% | change $%+8.0f" % (
                pn, lab, short(a), won(a), short(b), won(b), tot(a) - tot(b)))
    print()

    print("(4) JB-1 ON T1 TREND DAYS vs NON-TREND DAYS (batch 137's T1), NEWBASE vs G4")
    for pn, pi in (("dev", 0), ("check", 1), ("hold", 2), ("ALL", None)):
        for lab, f in (("trend day", lambda r: bool(DR[r[0]]["T1"])), ("non-trend", lambda r: not DR[r[0]]["T1"])):
            a = [r for r in jbg if f(r) and (pi is None or pidx(r[0]) == pi)]
            b = [r for r in jbn if f(r) and (pi is None or pidx(r[0]) == pi)]
            ln = "   %-5s %-9s G4 %s | NEWBASE %s | change $%+8.0f (trades %+d)" % (
                pn, lab, short(a), short(b), tot(a) - tot(b), len(a) - len(b))
            if lab == "trend day":
                aw = [r for r in a if DR[r[0]]["T1"] == r[2]]
                aa = [r for r in a if DR[r[0]]["T1"] == -r[2]]
                bw = [r for r in b if DR[r[0]]["T1"] == r[2]]
                ba = [r for r in b if DR[r[0]]["T1"] == -r[2]]
                ln += " | with: G4 %s, NB %s | against: G4 %s, NB %s" % (short(aw), short(bw), short(aa), short(ba))
            print(ln)
    print()
    return summ


# ---------------------------------------------------------------- main


def run_all(DAYS, cards, ngate, trend, DR, emas):
    cond = Cond(trend, emas)
    rt = CheckRT(trend, DR, cond)
    res = {"G4": b131.sim(cards, b137.gated(ngate, rt, "G4"), DAYS, MODE)}
    REFUSED["G4"] = b137.REFUSED["G4"]
    for name in NEIGH:
        res[name] = b131.sim(cards, gated(ngate, cond, name), DAYS, MODE)
    return res, rt


def smoke():
    DAYS, cards, ngate, G, trend, DR = b137.prepare(dt.date(2016, 4, 1), dt.date(2016, 6, 30))
    print("SMOKE (crash check, counts only, %d days %s..%s)" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    days = b137.b88.load()
    emas = {s: ema_series(days, *s) for s in {v[2] for v in SPECS.values() if v[2]}}
    same = emas[(5, 50)][0] == trend.ema_end and emas[(5, 50)][1] == trend.ema
    print("   EMA builder (5, 50) == run_batch95.Trend EMA: %s" % same)
    nb = b131.sim(cards, ngate, DAYS, MODE)
    res, rt = run_all(DAYS, cards, ngate, trend, DR, emas)
    print("   NEWBASE trades %d; G4 condition calls %d, mismatches vs generic %d" % (len(nb), rt.calls, rt.mis))
    for name in ["G4"] + NEIGH:
        print("   %s trades %d, JB-1 trades %d, refused %d" % (
            name, len(res[name]), sum(1 for r in res[name] if r[6] == JB1), REFUSED[name]))
    with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
        report(DAYS, nb, res, DR)
        replay()
    print("   report and replay code ran without error (output suppressed, no $ read)")


def main():
    DAYS, cards, ngate, G, trend, DR = b137.prepare()
    print("Batch 138: sensitivity of the JB-1 day-direction gate G4 (batch 137). Information, not selection: G4 stays")
    print("the candidate whatever comes out. P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    print("Note: G4's EMA as run is the 5-minute EMA50 (run_batch95.Trend, alpha 2/51); batch 137's text said EMA20.")
    sys.stdout.flush()
    nb = b131.sim(cards, ngate, DAYS, MODE)
    ref = b133.ref_row(B133_OUT, "NEWBASE")
    ok, txt = b131.same_as(ref, nb)
    print("(0a) REPRODUCTION CHECK NEWBASE vs batch 133's NEWBASE row %s: %s -> %s" % (
        ref, txt, "same" if ok else "FAILED CHECK"))
    ntot, ndd = tot(nb), b108d.maxdd([r[3] for r in nb])
    hv = b137.handover_newbase()
    ok2 = hv is not None and abs(ntot - hv[0]) <= 1 and abs(ndd - hv[1]) <= 1
    print("(0a) REPRODUCTION CHECK NEWBASE vs HANDOVER.md (total, maxDD) %s: $%+.0f, maxDD %.0f -> %s" % (
        hv, ntot, ndd, "same" if ok2 else "FAILED CHECK"))
    days = b137.b88.load()
    emas = {s: ema_series(days, *s) for s in {v[2] for v in SPECS.values() if v[2]}}
    ok5 = emas[(5, 50)][0] == trend.ema_end and emas[(5, 50)][1] == trend.ema
    print("(0c) REPRODUCTION CHECK EMA builder (5-min, length 50) == run_batch95.Trend EMA (%d values): %s" % (
        len(trend.ema), "same" if ok5 else "FAILED CHECK"))
    if not (ok and ok2 and ok5):
        print("FAILED CHECK. STOP: nothing else run.")
        return
    sys.stdout.flush()
    res, rt = run_all(DAYS, cards, ngate, trend, DR, emas)
    g4ref = b133.ref_row(B137_OUT, "G4")
    ok3, txt3 = b131.same_as(g4ref, res["G4"])
    print("(0b) REPRODUCTION CHECK G4 vs batch 137's G4 desk row %s: %s -> %s" % (
        g4ref, txt3, "same" if ok3 else "FAILED CHECK"))
    jr = [r for r in res["G4"] if r[6] == JB1]
    jref = ref_jb1_g4(B137_OUT)
    ok4 = jref is not None and len(jr) == jref[0] and abs(tot(jr) - jref[1]) <= 1
    print("(0b) REPRODUCTION CHECK G4 JB-1 vs batch 137's G4 JB-1 line %s: n %d $%+.0f -> %s" % (
        jref, len(jr), tot(jr), "same" if ok4 else "FAILED CHECK"))
    ok6 = rt.mis == 0 and rt.calls > 0
    print("(0c) REPRODUCTION CHECK generic G4 condition vs batch 137's RT.day_dir: %d calls, %d mismatches -> %s" % (
        rt.calls, rt.mis, "same" if ok6 else "FAILED CHECK"))
    if not (ok3 and ok4 and ok6):
        print("FAILED CHECK. STOP: G4 does not reproduce; nothing else reported.")
        return
    print()
    sys.stdout.flush()
    summ = report(DAYS, nb, res, DR)
    replay()
    print("(6) SUMMARY: sensitivity only. G4 stays the candidate; no neighbour is chosen. Programme count about %d "
          "before this batch (neighbours are not selection tries). Nothing changes live unless the owner or the reviewer decide."
          % PROGRAMME_BEFORE)
    print("   " + "; ".join("%s %s" % (s[0], "PASS" if s[1] else "fail") for s in summ))


if __name__ == "__main__":
    if os.environ.get("B138_SMOKE"):
        smoke()
    else:
        main()
