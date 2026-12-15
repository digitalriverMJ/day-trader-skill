"""Batch 137: DOES JB-1 WORK ON TREND DAYS? JB-1 by day type (hindsight) and five real-time trend-day gates on JB-1.
Jose, Tue 15 Dec 2026 (~16:30 ET), on the open decision about JB-1 after batch 133: "Jb- 1 works on trending days".
JB-1 is the desk's 1-minute Bollinger(20, 2) break line (research/jb1_bb.py, batch 109's jb_events). Inside the desk
sim over 2016-2026 it is about flat and is the main source of NEWBASE's worst drawdown (batch 133). Two questions:
  (a) does his claim hold: does JB-1 make money on trend days and lose on non-trend days (Part 1, hindsight)?
  (b) can the trend day be known EARLY ENOUGH, in real time, to gate JB-1 profitably (Part 2, five gates)?
Research only: no orders, no broker calls, no download (cached research data only), nothing here changes
trader-desk/, trail_watch.py, research/jb1_bb.py, a card file or a scheduled task. THESE DAY TYPES, GATES, ONE VALUE
PER PARAMETER, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Before the commit the code
was only run with B137_SMOKE=1 (counts only, no $). Any later change is added below as a labelled AMENDMENT, committed
separately before the re-run.

ENGINE, DATA, DESK, PERIODS (reused, not invented):
  Data and days: run_batch133.prepare's steps (run_batch88.load, cached RESEARCH_DATA QQQ 1-minute bars; trade days =
    run_batch107.build_days, 2016-04-01..2026-12-10; JB-1 events = run_batch109.jb_events; the CHOP read; batch 131's
    events), repeated here so that the trend object and the gate reads are kept for the splits. No new download.
  Engine: run_batch131.sim (batch 108's sim_desk with the batch 120 / 128 / 131 replacements = sim_desk120 with the P400
    keeper: $100 risk at the line's stop, each line its own +$400 take, at +$200 lock +$100 then trail 0.5%, $750 daily
    loss limit on new entries, flat at the open of the 15:54 minute, 1 cent a share a side). Trade rows (date, entry
    time E, side, $, key, exit, card id, half).
  NEWBASE: batch 131 / 133's NEWBASE: batch 108's ten lines with no daily trade limits (run_batch119.no_limit) + JB-1
    v6, P400, batch 115's live_gate; JB-1 takes no new entry while the XONLY CHOP read is on
    (run_batch116.make_gate(block="XONLY", scope="jb")).
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
REPRODUCTION CHECK (printed first; FAILED CHECK and stop if either fails): NEWBASE with this engine must give
  (a) the NEWBASE row of trader/research/batch133_out.txt (trades equal; total, max drawdown, dev, check, hold each
      within $1), which is 18,171 trades, total +100,589, max drawdown 13,530 as recorded in HANDOVER.md;
  (b) the NEWBASE total and max drawdown written in trader/desk/HANDOVER.md's batch 133 line, each within $1.
  The figures are read from those files (outside git); none is written in this script.

DAY READS (all from the regular-session 1-minute bars of run_batch88.load, 09:30..15:59; the day's open = the 09:30
bar's open, close = the last bar's close, high / low over the session):
  T1 TREND DAY (published definition, tradingdecisionslab): the close is in the top 10% of the day's range (close >=
    low + 0.9 x range: UP) or the bottom 10% (close <= low + 0.1 x range: DOWN), AND the day's range is >= the median
    range of the 60 previous sessions in the data (earlier days only, early closes included). Fewer than 60 previous
    sessions: no T1 read (counted apart). Direction = the end it closed at.
  T2 TREND DAY (simpler): |close - open| / (high - low) >= 0.6. Direction = sign(close - open).
  DAY READ at each JB-1 entry: the desk's DAY read (desk.py trend_read DAY, rebuilt as run_batch105.Lines.state DAY)
    and the F1 filter (run_batch95.Trend F1), both as the sim's gate already reads them at the entry time E
    (run_batch107.Gates.reads: "DAYr" and f[0]). With = the read equals the trade's side, against = the opposite side,
    neutral = 0. (The live gate already drops JB-1 entries against DAY, so "against DAY" is expected to be empty.)

PART 1, INFORMATION (hindsight, not tradable, no pass rule). JB-1's own trades inside NEWBASE (card v-qqq-jb1-bb),
  split by T1, by T2, by the DAY read and by F1. For each split, per period (dev, check, hold, all) and per year: count,
  won %, $ total, $ per trade, longs (n, $), shorts (n, $); for T1 and T2 trend days also with-trend vs against-trend
  trades (n, $, $ per trade). Also: the number and share of trade days that are T1 / T2 trend days, and, as
  information on question (b), the share of T1 trend days among days whose first hour (09:30..10:29) range is
  >= 1.0 x and >= 1.5 x its 60-session median (the G1 / G2 condition) vs all days.

PART 2, PRE-REGISTERED REAL-TIME GATES on JB-1 only (the ten other lines and every other rule as NEWBASE). Each gate
  is an extra condition read at the JB-1 entry minute (the open of bar jj, time E) from CLOSED data only: 1-minute bars
  before jj, 5-minute bars completed by E. If the condition fails, JB-1 takes no entry on that signal (a later JB-1
  signal may enter). Otherwise NEWBASE's gate decides as before. One value per parameter, no tuning.
  FIRST HOUR: the 1-minute bars 09:30..10:29 of the day; FH range = their high - low; FH median = median FH range of the
    60 previous sessions in the data (early closes included; fewer than 60: the gate is closed).
  G1  entry minute >= 10:30 AND FH range >= 1.0 x FH median (wide first hour = higher trend-day odds, about 31% vs 18%
      base on NQ per the published note).
  G2  the same with >= 1.5 x FH median.
  G3  JB-1 only with the trend: entry minute >= 10:30, and for a long either the last closed 1-minute close is above
      the first-hour high, or "the 10:30 close" (the close of the 10:29 bar, the last first-hour close, i.e. the price
      at 10:30) is in the top 20% of the day's range so far (the first-hour range: close >= FH low + 0.8 x FH range).
      Short mirror: last close below the first-hour low, or the 10:29 close <= FH low + 0.2 x FH range. Otherwise no
      JB-1 entry.
  G4  JB-1 only in the direction of the day so far: long only if the last closed 1-minute close is above the day's open
      AND above the session VWAP (run_batch95.Trend's VWAP through that bar, typical price x volume, the F2 VWAP) AND the
      5-minute EMA20 is rising (run_batch95.Trend's continuous 5-minute EMA20, the F2 EMA: the last completed value >
      the one before it). Short mirror (below open, below VWAP, EMA20 falling). Any time of day.
  G5  G1 AND G4.
PASS RULE (frozen, batch 115's): a gate PASSES only if its desk total $ beats NEWBASE's in EACH of dev, check and
  hold-out AND its full-sample max drawdown (desk trades in entry order, run_batch108d.maxdd) is no worse than
  NEWBASE's. Nothing is chosen on check or hold; there is nothing to choose (one value per parameter). The failing
  criteria are printed.
LUCK CONTROL (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs NEWBASE,
  blocks of 20 trade days, 1,000 draws (run_batch108.boot_share), seed 137, one generator drawn in gate order G1..G5
  (full sample then hold-out per gate); share of draws ahead. A pass under 0.90 is flagged "could be luck".
REPORTED, in this order: (0) reproduction checks; (1) Part 1 tables; (2) per gate: JB-1 signals refused by the new
  condition, JB-1 trades, won %, $, $ per trade, dev / check / hold, and the share of its trades on T1 trend days vs
  NEWBASE's JB-1; desk table vs NEWBASE: trades, won %, total, max drawdown, dev / check / hold, PASS / fail with the
  failing criteria, bootstrap full / hold, and the desk differences by period and in max drawdown; (3) verdict and
  variant count.
MULTIPLE TESTING: about 74 variants were tried in the programme before this batch (batches 126-136). These 5 gates
  raise it to about 79. A pass is taken seriously only with a full-sample bootstrap well above 0.99 (about 0.05 / 79
  from 1, so about 0.999).
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch137.py > trader/research/batch137_out.txt
       B137_SMOKE=1 RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch137.py   (counts only, 2016-04..06)

AMENDMENTS: none.
"""
import bisect
import contextlib
import datetime as dt
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch133 as b133  # noqa: E402

b131 = b133.b131
b123, b120 = b131.b123, b131.b120
b119, b116, b115, b112 = b131.b119, b131.b116, b131.b115, b131.b112
b108, b108d, b109 = b131.b108, b131.b108d, b131.b109
b107, b106, b105, b95, b88 = b131.b107, b131.b106, b131.b105, b131.b95, b131.b88
PERIODS = b108.PERIODS
PNAMES = ("dev", "check", "hold")
SEED = 137
MODE = "P400"
JB1 = b131.JB1
OUT = os.path.join(b123.REPO, "trader", "research")
B133_OUT = os.path.join(OUT, "batch133_out.txt")
HANDOVER = os.path.join(b123.REPO, "trader", "desk", "HANDOVER.md")
GATES = ["G1", "G2", "G3", "G4", "G5"]
PROGRAMME_BEFORE = 74
MED_N = 60
FH_END = 630            # 10:30: first hour = minutes 570..629
T1_TOP = 0.10
T2_BODY = 0.6
G3_TOP = 0.20

# ---------------------------------------------------------------- day reads


def day_reads(days):
    """{date: {...}} with T1, T2, first-hour range and its 60-session median, from every session in the data."""
    out = {}
    rngs, fhs = [], []
    for d in sorted(days):
        b = days[d]
        if not b:
            continue
        o, c = b[0]["o"], b[-1]["c"]
        hi, lo = max(x["h"] for x in b), min(x["l"] for x in b)
        R = hi - lo
        fb = [x for x in b if x["m"] < FH_END]
        fh = None
        if fb:
            fh = {"h": max(x["h"] for x in fb), "l": min(x["l"] for x in fb), "c": fb[-1]["c"]}
            fh["r"] = fh["h"] - fh["l"]
        r = {"o": o, "c": c, "h": hi, "l": lo, "R": R, "fh": fh, "T1": None, "T2": 0, "fhmed": None}
        if len(rngs) >= MED_N and R > 0:
            med = float(np.median(rngs[-MED_N:]))
            t = 0
            if R >= med:
                if c >= lo + (1 - T1_TOP) * R:
                    t = 1
                elif c <= lo + T1_TOP * R:
                    t = -1
            r["T1"] = t
        if R > 0 and abs(c - o) / R >= T2_BODY:
            r["T2"] = 1 if c > o else -1
        if len(fhs) >= MED_N:
            r["fhmed"] = float(np.median(fhs[-MED_N:]))
        out[d] = r
        rngs.append(R)
        if fh is not None:
            fhs.append(fh["r"])
    return out


# ---------------------------------------------------------------- the gates


class RT(object):
    """Real-time reads at a JB-1 entry (closed data only)."""

    def __init__(self, trend, DR):
        self.trend, self.DR = trend, DR
        self.tix = {}

    def idx(self, D, E):
        d = D["d"]
        m = self.tix.get(d)
        if m is None:
            m = {b["t"]: i for i, b in enumerate(D["B"]) if b is not None}
            self.tix[d] = m
        return m.get(E)

    def last_close(self, D, jj):
        for i in range(jj - 1, -1, -1):
            if D["B"][i] is not None:
                return D["B"][i]["c"]
        return None

    def wide(self, D, E, k):
        r = self.DR.get(D["d"])
        jj = self.idx(D, E)
        if r is None or jj is None or r["fh"] is None or r["fhmed"] is None:
            return False
        if D["B"][jj]["m"] < FH_END:
            return False
        return r["fh"]["r"] >= k * r["fhmed"]

    def with_fh(self, D, E, side):
        r = self.DR.get(D["d"])
        jj = self.idx(D, E)
        if r is None or jj is None or r["fh"] is None or D["B"][jj]["m"] < FH_END:
            return False
        fh = r["fh"]
        lc = self.last_close(D, jj)
        if lc is None:
            return False
        if side > 0:
            return lc > fh["h"] or (fh["r"] > 0 and fh["c"] >= fh["l"] + (1 - G3_TOP) * fh["r"])
        return lc < fh["l"] or (fh["r"] > 0 and fh["c"] <= fh["l"] + G3_TOP * fh["r"])

    def day_dir(self, D, E, side):
        T = self.trend.D.get(D["d"])
        if T is None:
            return False
        n = bisect.bisect_right(T["ts"], E - 60)
        if not n:
            return False
        c, v = T["c"][n - 1], T["vw"][n - 1]
        k = bisect.bisect_right(self.trend.ema_end, E) - 1
        if k < 1:
            return False
        e1, e0 = self.trend.ema[k], self.trend.ema[k - 1]
        if side > 0:
            return c > T["o0"] and c > v and e1 > e0
        return c < T["o0"] and c < v and e1 < e0

    def cond(self, g, D, E, side):
        if g == "G1":
            return self.wide(D, E, 1.0)
        if g == "G2":
            return self.wide(D, E, 1.5)
        if g == "G3":
            return self.with_fh(D, E, side)
        if g == "G4":
            return self.day_dir(D, E, side)
        if g == "G5":
            return self.wide(D, E, 1.0) and self.day_dir(D, E, side)
        raise ValueError(g)


REFUSED = {}


def gated(base, rt, g):
    REFUSED[g] = 0

    def fn(card, D, E, side):
        if card["cid"] == JB1 and not rt.cond(g, D, E, side):
            REFUSED[g] += 1
            return False
        return base(card, D, E, side)
    return fn


# ---------------------------------------------------------------- setup (run_batch133.prepare's steps, keeping reads)


def prepare(lo=None, hi=None):
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    if lo is not None:
        DAYS = [D for D in DAYS if lo <= D["d"] <= hi]
    for D in DAYS:
        b109.jb_events(D)
    b116.prep_chop(days, DAYS, trend)
    b131.all_events(DAYS, days)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    DR = day_reads(days)
    return DAYS, ten + jb1, ngate, G, trend, DR


def handover_newbase():
    """(total, maxDD) of NEWBASE as written in HANDOVER.md's batch 133 line (as run_batch136)."""
    try:
        txt = open(HANDOVER).read()
    except OSError:
        return None
    m = re.search(r"Batch 133 \(F1 dip-buy instead of JB-1\).*?\(vs NEWBASE \+([\d,]+)\), max DD [\d,]+ \(vs ([\d,]+)\)",
                  txt)
    if not m:
        return None
    return float(m.group(1).replace(",", "")), float(m.group(2).replace(",", ""))


# ---------------------------------------------------------------- reporting helpers


def pidx(d):
    for i, p in enumerate(PERIODS):
        if b105.in_p(d, p):
            return i
    return None


def st_(rows):
    n = len(rows)
    tot = sum(r[3] for r in rows)
    return n, (100.0 * sum(1 for r in rows if r[3] > 0) / n if n else 0.0), tot, (tot / n if n else 0.0)


def fmt(rows):
    n, w, tot, a = st_(rows)
    lg = [r for r in rows if r[2] > 0]
    sh = [r for r in rows if r[2] < 0]
    return "n %5d won %5.1f%% $%+9.0f $/tr %+7.2f | longs %5d $%+8.0f | shorts %5d $%+8.0f" % (
        n, w, tot, a, len(lg), sum(r[3] for r in lg), len(sh), sum(r[3] for r in sh))


def fmt_short(rows):
    n, _w, tot, a = st_(rows)
    return "n %5d $%+8.0f $/tr %+7.2f" % (n, tot, a)


def split_table(title, jb, key, labels, with_trend=False, dirf=None):
    """key(row) -> label; dirf(row) -> day direction (+1 / -1 / 0) for with / against."""
    print("   %s" % title)
    groups = [("dev", lambda r: pidx(r[0]) == 0), ("check", lambda r: pidx(r[0]) == 1),
              ("hold", lambda r: pidx(r[0]) == 2), ("ALL", lambda r: True)]
    for pn, pf in groups:
        for lab in labels:
            sel = [r for r in jb if pf(r) and key(r) == lab]
            line = "      %-5s %-16s %s" % (pn, lab, fmt(sel))
            if with_trend and lab.startswith("trend"):
                w = [r for r in sel if dirf(r) == r[2]]
                a = [r for r in sel if dirf(r) == -r[2]]
                line += " | with %s | against %s" % (fmt_short(w), fmt_short(a))
            print(line)
    print("      by year:")
    years = sorted({r[0].year for r in jb})
    for y in years:
        parts = []
        for lab in labels:
            sel = [r for r in jb if r[0].year == y and key(r) == lab]
            parts.append("%s %s" % (lab, fmt_short(sel)))
        print("      %d  %s" % (y, " || ".join(parts)))


def info_part1(DAYS, jb, G, DR):
    print("(1) PART 1, INFORMATION (hindsight, not tradable, no pass rule): JB-1's own trades inside NEWBASE by day type")
    n = len(DAYS)
    t1 = [D for D in DAYS if DR[D["d"]]["T1"]]
    t1none = [D for D in DAYS if DR[D["d"]]["T1"] is None]
    t2 = [D for D in DAYS if DR[D["d"]]["T2"]]
    print("   trade days %d | T1 trend days %d (%.1f%%; up %d, down %d; no T1 read %d) | T2 trend days %d (%.1f%%;"
          " up %d, down %d)" % (n, len(t1), 100.0 * len(t1) / n, sum(1 for D in t1 if DR[D["d"]]["T1"] > 0),
                               sum(1 for D in t1 if DR[D["d"]]["T1"] < 0), len(t1none), len(t2), 100.0 * len(t2) / n,
                               sum(1 for D in t2 if DR[D["d"]]["T2"] > 0), sum(1 for D in t2 if DR[D["d"]]["T2"] < 0)))
    for k in (1.0, 1.5):
        sel = [D for D in DAYS if DR[D["d"]]["fh"] and DR[D["d"]]["fhmed"] and
               DR[D["d"]]["fh"]["r"] >= k * DR[D["d"]]["fhmed"]]
        for pn, pi in (("dev", 0), ("check", 1), ("hold", 2), ("ALL", None)):
            ss = [D for D in sel if pi is None or pidx(D["d"]) == pi]
            aa = [D for D in DAYS if pi is None or pidx(D["d"]) == pi]
            print("   first hour >= %.1f x median, %-5s: %4d days, T1 trend share %5.1f%% (all days %5.1f%%), T2 share"
                  " %5.1f%% (all %5.1f%%)" % (
                      k, pn, len(ss), 100.0 * sum(1 for D in ss if DR[D["d"]]["T1"]) / (len(ss) or 1),
                      100.0 * sum(1 for D in aa if DR[D["d"]]["T1"]) / (len(aa) or 1),
                      100.0 * sum(1 for D in ss if DR[D["d"]]["T2"]) / (len(ss) or 1),
                      100.0 * sum(1 for D in aa if DR[D["d"]]["T2"]) / (len(aa) or 1)))

    def lab_t(key):
        def f(r):
            v = DR[r[0]][key]
            if v is None:
                return "no read"
            return "trend day" if v else "non-trend day"
        return f

    def lab_read(ix):
        def f(r):
            rd = G.reads(JB1, r[0], r[1], r[2])
            v = rd["DAYr"] if ix is None else rd["f"][ix]
            return "with" if v == r[2] else ("against" if v == -r[2] else "neutral")
        return f
    print("   JB-1 in NEWBASE: %s" % fmt(jb))
    split_table("T1 (close in the top / bottom 10%% of the range AND range >= 60-session median)", jb, lab_t("T1"),
                ["trend day", "non-trend day", "no read"], True, lambda r: DR[r[0]]["T1"])
    split_table("T2 (|close - open| / range >= 0.6)", jb, lab_t("T2"), ["trend day", "non-trend day"], True,
                lambda r: DR[r[0]]["T2"])
    split_table("DAY read at entry (desk.py trend_read DAY, as the sim's gate reads it)", jb, lab_read(None),
                ["with", "neutral", "against"])
    split_table("F1 at entry (as the sim's gate reads it)", jb, lab_read(0), ["with", "neutral", "against"])
    print()


# ---------------------------------------------------------------- main


def smoke():
    DAYS, cards, ngate, G, trend, DR = prepare(dt.date(2016, 4, 1), dt.date(2016, 6, 30))
    print("SMOKE (code check, counts only, %d days %s..%s)" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    print("   T1 trend days %d, T2 trend days %d, no T1 read %d, no FH median %d" % (
        sum(1 for D in DAYS if DR[D["d"]]["T1"]), sum(1 for D in DAYS if DR[D["d"]]["T2"]),
        sum(1 for D in DAYS if DR[D["d"]]["T1"] is None), sum(1 for D in DAYS if DR[D["d"]]["fhmed"] is None)))
    nb = b131.sim(cards, ngate, DAYS, MODE)
    print("   NEWBASE trades %d, JB-1 trades %d" % (len(nb), sum(1 for r in nb if r[6] == JB1)))
    rt = RT(trend, DR)
    res = {}
    for g in GATES:
        rows = b131.sim(cards, gated(ngate, rt, g), DAYS, MODE)
        jr = [r for r in rows if r[6] == JB1]
        early = sum(1 for r in jr if (r[1] - b107.core.ts_at(r[0], "09:30")) // 60 + 570 < FH_END)
        print("   %s trades %d, JB-1 trades %d (before 10:30: %d), JB-1 refused by the gate %d, other lines %d" % (
            g, len(rows), len(jr), early, REFUSED[g], sum(1 for r in rows if r[6] != JB1)))
        res[g] = rows
    with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
        info_part1(DAYS, [r for r in nb if r[6] == JB1], G, DR)
        part2(DAYS, nb, res, DR)
    print("   Part 1 and Part 2 report code ran without error (output suppressed, no $ read)")


def main():
    DAYS, cards, ngate, G, trend, DR = prepare()
    print("Batch 137: JB-1 by day type (hindsight) and five real-time trend-day gates on JB-1, vs NEWBASE.")
    print('Jose, Tue 15 Dec 2026: "Jb- 1 works on trending days".')
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    nb = b131.sim(cards, ngate, DAYS, MODE)
    ref = b133.ref_row(B133_OUT, "NEWBASE")
    ok, txt = b131.same_as(ref, nb)
    print("(0a) REPRODUCTION CHECK NEWBASE vs batch 133's NEWBASE row %s: %s -> %s" % (
        ref, txt, "same" if ok else "FAILED CHECK"))
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    hv = handover_newbase()
    ok2 = hv is not None and abs(ntot - hv[0]) <= 1 and abs(ndd - hv[1]) <= 1
    print("(0b) REPRODUCTION CHECK NEWBASE vs HANDOVER.md's NEWBASE figures (total, maxDD) %s: $%+.0f, maxDD %.0f -> %s"
          % (hv, ntot, ndd, "same" if ok2 else "FAILED CHECK"))
    if not (ok and ok2):
        print("FAILED CHECK. STOP: NEWBASE does not reproduce; nothing else run.")
        return
    print()
    sys.stdout.flush()
    jb = [r for r in nb if r[6] == JB1]
    info_part1(DAYS, jb, G, DR)
    sys.stdout.flush()

    rt = RT(trend, DR)
    res = {}
    for g in GATES:
        res[g] = b131.sim(cards, gated(ngate, rt, g), DAYS, MODE)
        print("   ran %s" % g)
        sys.stdout.flush()
    print()
    part2(DAYS, nb, res, DR)


def part2(DAYS, nb, res, DR):
    jb = [r for r in nb if r[6] == JB1]
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    t1share = lambda rs: 100.0 * sum(1 for r in rs if DR[r[0]]["T1"]) / (len(rs) or 1)

    print("(2) PART 2, REAL-TIME GATES ON JB-1 (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("   JB-1 lines:")
    print("   (refused = JB-1 signal minutes the gate's condition turned away, before NEWBASE's own gate)")
    print("   %-8s %s | dev / check / hold %+.0f / %+.0f / %+.0f | on T1 trend days %.1f%% | refused -" % (
        "NEWBASE", fmt(jb), *b112.per(jb), t1share(jb)))
    for g in GATES:
        jr = [r for r in res[g] if r[6] == JB1]
        print("   %-8s %s | dev / check / hold %+.0f / %+.0f / %+.0f | on T1 trend days %.1f%% | refused %d" % (
            g, fmt(jr), *b112.per(jr), t1share(jr), REFUSED[g]))
    print()
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s | failing" % (
        "desk", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    verdict = []
    for g in GATES:
        rows = res[g]
        p, dd, head = b123.row(g, rows)
        fails = [PNAMES[i] for i in range(3) if not p[i] > np_[i]]
        if dd > ndd:
            fails.append("maxDD")
        ok = not fails
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        print(head + " %-5s | %5.3f %5.3f | %s%s" % ("PASS" if ok else "fail", bs, bh, ", ".join(fails) or "-",
                                                    "  could be luck" if ok and bs < 0.90 else ""))
        verdict.append((g, ok, fails, bs, bh, p, dd, sum(r[3] for r in rows)))
    print()
    print("   differences vs NEWBASE:")
    for g, ok, fails, bs, bh, p, dd, tot in verdict:
        print("   %-4s desk %+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | maxDD %+7.0f | %s%s" % (
            g, tot - ntot, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], dd - ndd, "PASS" if ok else "fail",
            "" if ok else " (" + ", ".join(fails) + ")"))
    print()
    passing = [v for v in verdict if v[1]]
    total_n = PROGRAMME_BEFORE + len(GATES)
    if passing:
        v = "passing: %s" % ", ".join("%s (boot %.3f%s)" % (x[0], x[3], ", could be luck" if x[3] < 0.90 else "")
                                      for x in passing)
    else:
        v = "no gate passes"
    print("(3) VERDICT (frozen rule, G1..G5 vs NEWBASE): %s. Nothing is approved by this batch; JB-1 stays as it is"
          " unless Jose or Major decide." % v)
    print("   Multiple testing: these %d gates raise the programme to about %d tries. A pass is taken seriously only"
          " with a full-sample bootstrap well above 0.99 (about 0.999)." % (len(GATES), total_n))


if __name__ == "__main__":
    if os.environ.get("B137_SMOKE"):
        smoke()
    else:
        main()
