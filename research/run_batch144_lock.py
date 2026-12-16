"""Batch 144: AN EARLIER PROFIT LOCK. Would a protection step below +$200 have kept more of the open profit?
Jose, Wed 16 Dec 2026 ~11:28 ET: "I'm seeing us reaching 100, 130, but then the market goes against us and then we're
losing money again. When is the bit that you actually keep the 100? ... When do you actually take the profit?"
Major's keeper (trader-desk/MAJOR_RULE.md, trail_watch.py) does nothing below +$200 open profit: the stop stays at the
line's -$100 stop. At +$200 it locks +$100 and trails 0.5% behind the best price; each line takes its own +$400.
QUESTION: does an extra protection step at +$100 or +$150 make the desk more money than the current rule?
Research only: no orders, no broker calls in the backtest (the `today` mode reads QQQ bars only), no change to
trader-desk/ (desk.py, trail_watch.py), research/jb1_bb.py, a card file, a live rule or a scheduled task. EVERYTHING
BELOW WAS WRITTEN AND COMMITTED BEFORE THE FIRST FULL RUN. Before the commit the code was only run with B144_SMOKE=1
(crash check, counts only, no $). Any later change is added below as a labelled AMENDMENT, committed before a re-run.

ENGINE, DATA, DESK, GATE, PERIODS: batch 139's G4BASE, imported, unchanged (run_batch137.prepare: run_batch88.load
  cached QQQ 1-minute bars, trade days 2016-04-01..2026-12-10, TQQQ bars aligned to the QQQ minutes; the ten desk lines
  with no daily trade limits + JB-1, NEWBASE's gate with G4 on JB-1 = run_batch139.arm_gate(..., "G4BASE", {JB1}, {}),
  the desk now live as JB-1 v7). The engine is batch 108's sim_desk with batch 131's replacements (= run_batch131.sim),
  rebuilt here from the same source with the same replacements plus the step below: $100 risk at the line's own stop,
  shares = floor(100 / |entry - stop|), each line its own take (+$400, P400), at +$200 open profit lock +$100 then trail
  0.5% behind the best price (the tighter of the two), the $750 daily loss limit on new entries, flat at the open of
  the 15:54 minute, 1 cent a share a side.
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
  OPEN PROFIT = the keeper's measure: side x (best price - entry) x shares, before costs, where the best price is the
  best high (long) / low (short) of the minutes already completed while the trade was open (the entry minute
  included, the exit minute not).

FILL RULES (the engine's, unchanged; they also hold for every new step): each minute, in this order: at the open the
  15:54 flatten, a signal exit, an open through the stop (fills at the OPEN, i.e. the stop or worse on a gap), the take
  at the open; then new entries; then a low / high through the stop fills AT the stop; then the take; and only then
  the best price moves and the keeper (arm, trail, and the new step) sets the stop FOR THE NEXT MINUTE. A step that
  arms in a minute is therefore never judged on that same minute's high / low: the first test of the new stop is the
  next minute's open (gap: fill at the open), then its high / low. When one minute reaches both the stop and the take
  the stop is assumed hit first.

VARIANTS (each on top of the current rule; the arm at +$200 / lock +$100 / 0.5% trail / take and the stop only ever
  move in the trade's favour; every number is fixed here, no tuning):
  BASE       the current rule (P400): arm +$200 -> lock +$100, trail 0.5%, take +$400 per line.
  BE100      at +$100 open profit the stop moves to breakeven: entry + / - 2 x the cost a share (entry plus the
             round-trip cost, rounded to the cent toward the price, so a fill there is about $0 after costs).
  L50at100   at +$100 open profit the stop moves to lock +$50 (entry + / - 50 / shares, rounded toward the price).
  L100at150  at +$150 open profit the stop moves to lock +$100 (the keeper's own lock price); the 0.5% trail still
             starts at +$200 as now.
  T100       at +$100 open profit a trail starts: each minute the stop = the tighter of 0.5% behind the best price and
             $100 behind the best price (best - / + 100 / shares), rounded toward the price; nothing else changes
             (the +$200 arm still applies; the tightest stop wins).
  TP200      take +$200 per line (batch 108 / 119's P200), no step. Re-run for reference on this desk.
  Exit label "step" = a stop exit after a step moved the stop and before the +$200 arm (counted apart from "stop"
  and "trail").

PASS RULE (frozen, all four needed, each against BASE on the same desk):
  (1) the desk total $ beats BASE's in EACH of dev, check and hold-out;
  (2) LUCK: moving block bootstrap of the day-by-day desk difference vs BASE (blocks of 20 trade days, 1,000 draws,
      run_batch108.boot_share, seed 144, one generator drawn in the variant order above, full sample then hold-out per
      variant): the full-sample share of draws with the variant ahead is >= 0.95;
  (3) COSTS: with the cost doubled (2 cents a share a side, the BE100 breakeven moved to the doubled cost) for every
      run, the variant's desk total is > 0 AND above BASE's desk total at the same doubled cost (full sample);
  (4) reported per line (the rule is on the desk; the per-line table is printed for every variant).
  Max drawdown (desk trades in entry order, run_batch108d.maxdd) is reported, not part of the rule.
REPRODUCTION CHECKS (printed first; FAILED CHECK and stop if any fails): (a) this engine's BASE equals
  run_batch131.sim on the same desk, gate and days trade for trade ($ within 1e-6); (b) BASE equals batch 139's G4BASE
  row in trader/research/batch139_out.txt (trades equal; total, max DD, dev, check, hold each within $1). The reference
  figures are read from that file (outside git); none is written here.
REPORTED: (0) checks; (1) BASE "+$100 then a loss": trades whose open profit reached +$100 and that ended below $0
  after costs (count, share of all trades, share of the trades that reached +$100, average $ of those trades, by
  line, by period), plus how every trade that reached +$100 ended (exit label, average $), and the same for trades
  that reached +$100 but not +$200 (the zone the keeper does not protect now); the same counts per variant;
  (2) desk table: trades, won %, total, max DD, dev / check / hold, exit mix, bootstrap full / hold, 2x-cost total and
  2x-cost margin over BASE, PASS / FAIL with the failing criteria; (3) per line: n, $, dev / check / hold, change vs
  BASE, per variant; (4) verdict.
A PASS is evidence only: nothing is approved here; a keeper change goes live only if Jose or Major decide.

TODAY (mode `today`, information, no rule): the real JB-1 short of Wed 16 Dec 2026 (74 QQQ @630.399219 filled
  11:02:04 ET, stop 632.13, keeper record in trader/desk/trail_log.jsonl). QQQ 1-minute IEX bars from Alpaca
  (data.alpaca.markets, feed iex, read only) from 11:02 ET to the last closed minute, saved to the scratchpad. Each
  variant's keeper is walked over those bars with the engine's minute order (entry minute 11:02, $ on 74 shares, 1 cent
  a side): when a step or the arm fires, the stop, and the exit if any, else the trade marked at the last close.

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch144_lock.py > trader/research/batch144_out.txt
       B144_SMOKE=1 RESEARCH_DATA=<data dir> python3 -I research/run_batch144_lock.py   (crash check, counts only)
       APCA_API_KEY_ID=placeholder APCA_API_SECRET_KEY=placeholder python3 -I research/run_batch144_lock.py today

AMENDMENTS:
  A1 (Wed 16 Dec 2026 ~11:50 ET, written after the first full run, committed before the re-run): one extra variant,
     TP100 = take +$100 per line, no step (everything else as BASE), because Jose set the live keeper to a +$100 take
     per line at ~11:42 ET ("instead of 400, it's 100. Every time we are plus 100 in the trade, you bank it"). Judged
     by the same frozen pass rule vs BASE; it is drawn LAST from the bootstrap generator, so the first run's figures
     for the other variants are unchanged. Counted as an extra variant.
"""
import datetime as dt
import inspect
import json
import math
import multiprocessing as mp
import os
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch139 as b139  # noqa: E402

b137, b131, b133 = b139.b137, b139.b131, b139.b133
b108, b108d, b112, b107, b105, b123 = b139.b108, b139.b108d, b139.b112, b139.b107, b139.b105, b139.b123
PERIODS = b108.PERIODS
PNAMES = ("dev", "check", "hold")
JB1 = b139.JB1
SEED = 144
BOOT_MIN = 0.95
OUT = os.path.join(b123.REPO, "trader", "research")
B139_OUT = os.path.join(OUT, "batch139_out.txt")
NY = ZoneInfo("America/New_York")
ORDER = ("BASE", "BE100", "L50at100", "L100at150", "T100", "TP200", "TP100")
TESTED = ORDER[1:]
LABELS = ("take", "trail", "step", "stop", "flat", "signal", "close", "time", "open (marked)")
SHORT = dict(b139.SHORT)
SHORT[JB1] = "JB-1"


# ---------------------------------------------------------------- the steps (one value per parameter)

def _cs(x, s):
    return b107.cents_stop(x, s)


def step_be100(l, s, cost):
    if s * (l["best"] - l["P"]) * l["q0"] >= 100.0:
        return _cs(l["P"] + s * 2 * cost, s)
    return None


def step_l50at100(l, s, cost):
    if s * (l["best"] - l["P"]) * l["q0"] >= 100.0:
        return _cs(l["P"] + s * 50.0 / l["q0"], s)
    return None


def step_l100at150(l, s, cost):
    if s * (l["best"] - l["P"]) * l["q0"] >= 150.0:
        return l["lock"]
    return None


def step_t100(l, s, cost):
    if s * (l["best"] - l["P"]) * l["q0"] >= 100.0:
        tr = l["best"] * (1 - s * b108.TRAIL)
        td = l["best"] - s * 100.0 / l["q0"]
        return _cs(max(tr, td) if s > 0 else min(tr, td), s)
    return None


STEPS = {"BASE": None, "BE100": step_be100, "L50at100": step_l50at100, "L100at150": step_l100at150,
         "T100": step_t100, "TP200": None, "TP100": None}
MODE_OF = {v: {"TP200": "P200", "TP100": "P100"}.get(v, "P400") for v in ORDER}


# ---------------------------------------------------------------- the engine (batch 131's, plus the step)

B131_REPS = [
    ('tk = None if M["take"] is None else P + side * M["take"] / q',
     'tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q'),
    ('                if l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:\n',
     '                if l["c"].get("tmax") and b["m"] - l["B"][l["e"]]["m"] >= l["c"]["tmax"]:\n'
     '                    close(l, j, b["o"], "time")\n'
     '                elif l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:\n'),
    ('            c = l["c"]\n            if c.get("losers") and l["losers"] >= c["losers"]:\n',
     '            c = l["c"]\n            if c.get("maxtr") and l["ntr"] >= c["maxtr"]:\n                return\n'
     '            if c.get("linecap") is not None and -l["lreal"] >= c["linecap"] - 1e-9:\n'
     '                return\n'
     '            if c.get("losers") and l["losers"] >= c["losers"]:\n'),
    ('"losers": 0, "blocked": set()', '"losers": 0, "lreal": 0.0, "blocked": set()'),
    ('            if tot < 0:\n                l["losers"] += 1\n',
     '            l["lreal"] += tot\n            if tot < 0:\n                l["losers"] += 1\n'),
]
STEP_REPS = [
    ('best=P, armed=False, bank=0.0,', 'best=P, armed=False, stepped=False, bank=0.0,'),
    ('            if why == "stop" and l["armed"] and s * (l["S"] - l["lock"]) >= -1e-9:\n                why = "trail"\n',
     '            if why == "stop" and l["armed"] and s * (l["S"] - l["lock"]) >= -1e-9:\n                why = "trail"\n'
     '            elif why == "stop" and l["stepped"]:\n                why = "step"\n'),
    ('                         l["halfdone"]))',
     '                         l["halfdone"], s * (l["best"] - l["P"]) * l["q0"]))'),
    ('                if l["armed"]:\n                    tr = l["best"] * (1 - s * TRAIL)\n',
     '                if STEP is not None:\n'
     '                    new0 = STEP(l, s, COST)\n'
     '                    if new0 is not None and ((s > 0 and new0 > l["S"]) or (s < 0 and new0 < l["S"])):\n'
     '                        l["S"] = new0\n'
     '                        l["stepped"] = True\n'
     '                if l["armed"]:\n                    tr = l["best"] * (1 - s * TRAIL)\n'),
]


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    for old, new in B131_REPS + STEP_REPS:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk144(")
    ns = dict(vars(b108))
    ns["entry_px"] = b131.entry_px131
    ns["STEP"] = None
    ns["MODES"] = dict(ns["MODES"], P100={"shared": False, "take": 100.0, "half": False})
    exec(compile(src, "<sim_desk144>", "exec"), ns)
    return ns


NS = _build_engine()
STATE = {}


def run_job(job):
    """job = (variant, cost multiple) or ("CHECK131", 1). Runs in a forked worker on STATE."""
    v, mult = job
    if v == "CHECK131":
        return job, b131.sim(STATE["cards"], STATE["gate"], STATE["DAYS"], "P400")
    NS["COST"] = b107.COST * mult
    NS["STEP"] = STEPS[v]
    rows = NS["sim_desk144"](STATE["cards"], STATE["gate"], STATE["DAYS"], MODE_OF[v])
    return job, rows


def run_all(jobs, procs):
    if procs <= 1:
        return dict(run_job(j) for j in jobs)
    ctx = mp.get_context("fork")
    with ctx.Pool(procs) as pool:
        return dict(pool.imap_unordered(run_job, jobs))


def prepare(lo=None, hi=None):
    DAYS, cards, ngate, G, trend, DR = b137.prepare(lo, hi)
    rt = b137.RT(trend, DR)
    gate = b139.arm_gate(ngate, rt, "G4BASE", {JB1}, set())
    STATE.update(DAYS=DAYS, cards=cards, gate=gate)
    return DAYS, cards


# ---------------------------------------------------------------- reporting helpers

def tot(rows):
    return sum(r[3] for r in rows)


def won(rows):
    return 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)


def of(rows, cid):
    return [r for r in rows if r[6] == cid]


def mix(rows):
    c = Counter(r[5] for r in rows)
    n = len(rows) or 1
    return " ".join("%s %d (%.1f%%)" % (k, c[k], 100.0 * c[k] / n) for k in LABELS if c[k])


def reached(rows, lo, hi=None):
    return [r for r in rows if r[8] >= lo - 1e-9 and (hi is None or r[8] < hi - 1e-9)]


def giveback(name, rows, cards, full=True):
    r100 = reached(rows, 100.0)
    bad = [r for r in r100 if r[3] < 0]
    print("   %-10s trades %6d | reached +$100: %5d (%.1f%% of trades) | then ended below $0: %5d (%.1f%% of all trades,"
          " %.1f%% of those reaching +$100), avg $%+.2f, total $%+.0f" % (
              name, len(rows), len(r100), 100.0 * len(r100) / (len(rows) or 1), len(bad),
              100.0 * len(bad) / (len(rows) or 1), 100.0 * len(bad) / (len(r100) or 1),
              tot(bad) / (len(bad) or 1), tot(bad)))
    if not full:
        return
    z = reached(rows, 100.0, 200.0)
    zb = [r for r in z if r[3] < 0]
    print("      reached +$100 but not +$200 (the zone the keeper does not protect now): %d trades, avg $%+.2f, total"
          " $%+.0f; ended below $0: %d, avg $%+.2f" % (len(z), tot(z) / (len(z) or 1), tot(z), len(zb),
                                                      tot(zb) / (len(zb) or 1)))
    print("      how the trades that reached +$100 ended (exit, n, avg $):")
    by = defaultdict(list)
    for r in r100:
        by[r[5]].append(r[3])
    for k in LABELS:
        if by[k]:
            print("         %-14s %5d  avg $%+8.2f" % (k, len(by[k]), sum(by[k]) / len(by[k])))
    print("      by period (reached +$100 / then below $0 / avg $ of those):")
    for i, p in enumerate(PERIODS):
        a = [r for r in r100 if b105.in_p(r[0], p)]
        b = [r for r in a if r[3] < 0]
        print("         %-6s %5d / %5d / $%+.2f" % (PNAMES[i], len(a), len(b), tot(b) / (len(b) or 1)))
    print("      by line (trades / reached +$100 / then below $0 / avg $ of those):")
    for c in cards:
        a = of(rows, c["cid"])
        x = reached(a, 100.0)
        b = [r for r in x if r[3] < 0]
        print("         %-7s %5d / %5d / %5d / $%+.2f" % (SHORT.get(c["cid"], c["cid"]), len(a), len(x), len(b),
                                                       tot(b) / (len(b) or 1)))


def report(DAYS, cards, res):
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    base, base2 = res[("BASE", 1)], res[("BASE", 2)]
    bp, bt, bt2 = b112.per(base), tot(base), tot(base2)
    bd = b108.daily(base, dates)

    print("(1) BASE: TRADES THAT REACHED +$100 OPEN PROFIT AND THEN ENDED AT A LOSS (after costs)")
    giveback("BASE", base, cards)
    print("   the same count under each variant:")
    for v in TESTED:
        giveback(v, res[(v, 1)], cards, full=False)
    print()

    print("(2) DESK TABLE vs BASE (1 cent a side; 2x = 2 cents a side, every run)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s | %10s %9s | failing" % (
        "desk", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold", "2x total",
        "2x vs B"))
    print(b123.row("BASE", base)[2] + " base  |             | %+10.0f %9s |" % (bt2, ""))
    summ = []
    for v in TESTED:
        rows, rows2 = res[(v, 1)], res[(v, 2)]
        p, dd, head = b123.row(v, rows)
        diff = b108.daily(rows, dates) - bd
        bs, bh = b108.boot_share(diff, rng), b108.boot_share(diff[hmask], rng)
        t2 = tot(rows2)
        fails = [PNAMES[i] for i in range(3) if not p[i] > bp[i]]
        if bs < BOOT_MIN:
            fails.append("boot %.3f < %.2f" % (bs, BOOT_MIN))
        if not t2 > 0:
            fails.append("2x total <= 0")
        if not t2 > bt2:
            fails.append("2x below BASE")
        ok = not fails
        print(head + " %-5s | %5.3f %5.3f | %+10.0f %+9.0f | %s" % (
            "PASS" if ok else "FAIL", bs, bh, t2, t2 - bt2, ", ".join(fails) or "-"))
        summ.append((v, ok, fails, p, dd, tot(rows), bs, bh, t2))
    print()
    bdd = b108d.maxdd([r[3] for r in base])
    print("   differences vs BASE:")
    for v, ok, fails, p, dd, t, bs, bh, t2 in summ:
        print("   %-10s desk %+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | maxDD %+7.0f | 2x %+8.0f | %s" % (
            v, t - bt, p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], dd - bdd, t2 - bt2, "PASS" if ok else "FAIL"))
    print("   2x-cost desk per period (dev / check / hold):")
    for v in ORDER:
        p2 = b112.per(res[(v, 2)])
        print("   %-10s %+9.0f %+9.0f %+9.0f | total %+9.0f" % (v, p2[0], p2[1], p2[2], tot(res[(v, 2)])))
    print("   exit mix (share of trades by last exit):")
    for v in ORDER:
        print("   %-10s %s" % (v, mix(res[(v, 1)])))
    print()

    print("(3) PER LINE INSIDE THE DESK (n, $, dev / check / hold; change vs BASE)")
    for c in cards:
        cid = c["cid"]
        a = of(base, cid)
        pa = b112.per(a)
        print("   %-7s BASE       n %5d won %5.1f%% $%+8.0f | dev %+8.0f check %+8.0f hold %+8.0f" % (
            SHORT.get(cid, cid), len(a), won(a), tot(a), pa[0], pa[1], pa[2]))
        for v in TESTED:
            b = of(res[(v, 1)], cid)
            pb = b112.per(b)
            print("   %-7s %-10s n %5d won %5.1f%% $%+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | change $%+7.0f"
                  " (%+6.0f %+6.0f %+6.0f)" % ("", v, len(b), won(b), tot(b), pb[0], pb[1], pb[2], tot(b) - tot(a),
                                              pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]))
    print()
    passing = [s[0] for s in summ if s[1]]
    print("(4) VERDICT (frozen rule, %d variants vs BASE): %s" % (
        len(summ), ("PASS: " + ", ".join(passing)) if passing else "no variant passes; keep the current keeper"))
    for v, ok, fails, p, dd, t, bs, bh, t2 in summ:
        print("   %-10s %s%s" % (v, "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(fails) + ")"))
    print("   Nothing is approved by this batch; a keeper change goes live only if Jose or Major decide.")


def main(smoke=False):
    procs = int(os.environ.get("B144_PROCS", "4"))
    if smoke:
        lo, hi = (dt.date(2025, 1, 2), dt.date(2025, 2, 28)) if smoke == "late" else (dt.date(2016, 4, 1),
                                                                                      dt.date(2016, 6, 30))
        DAYS, cards = prepare(lo, hi)
    else:
        DAYS, cards = prepare()
    print("Batch 144: an earlier profit lock (BE100, L50at100, L100at150, T100, TP200) vs BASE (the live keeper, P400)"
          " on G4BASE. Trade days %d (%s..%s). Rules committed before the run. Seed %d." % (
              len(DAYS), DAYS[0]["d"], DAYS[-1]["d"], SEED))
    sys.stdout.flush()
    jobs = [("CHECK131", 1)] + [(v, m) for m in (1, 2) for v in ORDER]
    res = run_all(jobs, procs)
    if smoke:
        print("SMOKE (counts only): lines %s" % ", ".join(SHORT.get(c["cid"], c["cid"]) for c in cards))
        for j in jobs:
            rows = res[j]
            print("   %-10s x%d trades %d exits %s" % (j[0], j[1], len(rows), dict(Counter(r[5] for r in rows))))
        return
    a = sorted((r[0], r[1], r[2], round(r[3], 6), r[4]) for r in res[("CHECK131", 1)])
    b = sorted((r[0], r[1], r[2], round(r[3], 6), r[4]) for r in res[("BASE", 1)])
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    ok1 = nd == 0
    print("(0a) CHECK engine BASE vs run_batch131.sim: %d vs %d trades, %d differ -> %s" % (
        len(b), len(a), nd, "same" if ok1 else "FAILED CHECK"))
    ref = b133.ref_row(B139_OUT, "G4BASE")
    ok2, txt = b131.same_as(ref, res[("BASE", 1)])
    print("(0b) CHECK BASE vs batch 139's G4BASE row %s: %s -> %s" % (ref, txt, "same" if ok2 else "FAILED CHECK"))
    if not (ok1 and ok2):
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    report(DAYS, cards, res)


# ---------------------------------------------------------------- today: the real JB-1 short

T_SIDE, T_Q, T_P, T_S = -1, 74, 630.399219, 632.13
T_ENTRY = dt.datetime(2026, 12, 16, 11, 2, tzinfo=NY)
SCR = os.path.join(b107.SCRATCH, "b144")


def fetch_today():
    os.makedirs(SCR, exist_ok=True)
    q = urllib.parse.urlencode({"timeframe": "1Min", "start": T_ENTRY.astimezone(dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"), "feed": "iex", "limit": 10000, "adjustment": "raw"})
    req = urllib.request.Request("https://data.alpaca.markets/v2/stocks/QQQ/bars?" + q, headers={
        "APCA-API-KEY-ID": os.environ.get("APCA_API_KEY_ID", "placeholder"),
        "APCA-API-SECRET-KEY": os.environ.get("APCA_API_SECRET_KEY", "placeholder")})
    with urllib.request.urlopen(req, timeout=30) as f:
        data = json.load(f)
    bars = data.get("bars") or []
    path = os.path.join(SCR, "qqq_iex_1m_1216_from1102.json")
    with open(path, "w") as f:
        json.dump(bars, f)
    now = dt.datetime.now(dt.timezone.utc)
    out = []
    for b in bars:
        t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00"))
        if t + dt.timedelta(minutes=1) <= now:
            out.append({"t": t.astimezone(NY), "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"]})
    return out, path


def walk(v, bars, cost=0.01):
    """One trade through the engine's minute order with variant v's keeper. Returns event lines and the result."""
    s, q, P = T_SIDE, T_Q, T_P
    l = {"P": P, "q0": q, "best": P, "lock": _cs(P + s * b108.LOCK / q, s)}
    S, armed, ev = T_S, False, []
    take = P + s * {"TP200": 200.0, "TP100": 100.0}.get(v, 400.0) / q
    for i, b in enumerate(bars):
        hm = b["t"].strftime("%H:%M")
        if i > 0 and s * (b["o"] - S) <= 0:
            return ev, (hm, b["o"], "stop at the open", s * (b["o"] - P) * q - 2 * cost * q)
        if i > 0 and s * (b["o"] - take) >= 0:
            return ev, (hm, b["o"], "take at the open", s * (b["o"] - P) * q - 2 * cost * q)
        if (s > 0 and b["l"] <= S) or (s < 0 and b["h"] >= S):
            return ev, (hm, S, "stop", s * (S - P) * q - 2 * cost * q)
        if (s > 0 and b["h"] >= take) or (s < 0 and b["l"] <= take):
            return ev, (hm, take, "take", s * (take - P) * q - 2 * cost * q)
        l["best"] = max(l["best"], b["h"]) if s > 0 else min(l["best"], b["l"])
        st = STEPS[v]
        if st is not None:
            n0 = st(l, s, cost)
            if n0 is not None and ((s > 0 and n0 > S) or (s < 0 and n0 < S)):
                ev.append("%s step: open profit at best $%+.0f, stop %.2f -> %.2f" % (
                    hm, s * (l["best"] - P) * q, S, n0))
                S = n0
        if not armed and s * (l["best"] - P) * q >= b108.ARM:
            armed = True
            ev.append("%s arm (+$200)" % hm)
        if armed:
            tr = l["best"] * (1 - s * b108.TRAIL)
            n1 = _cs(max(l["lock"], tr) if s > 0 else min(l["lock"], tr), s)
            if (s > 0 and n1 > S) or (s < 0 and n1 < S):
                ev.append("%s keeper: stop %.2f -> %.2f" % (hm, S, n1))
                S = n1
    b = bars[-1]
    return ev, (b["t"].strftime("%H:%M"), b["c"], "open, marked at the last close (stop %.2f)" % S,
                s * (b["c"] - P) * q - 2 * cost * q)


def today():
    bars, path = fetch_today()
    if not bars:
        print("no bars")
        return
    print("TODAY: real JB-1 short 74 QQQ @%.6f (11:02:04 ET), stop %.2f. QQQ 1-min IEX %s, %d closed bars %s..%s ET" % (
        T_P, T_S, path, len(bars), bars[0]["t"].strftime("%H:%M"), bars[-1]["t"].strftime("%H:%M")))
    best = min(b["l"] for b in bars)
    tb = min(bars, key=lambda b: b["l"])["t"].strftime("%H:%M")
    print("   best low %.2f at %s = open profit $%+.0f; levels on 74 shares: +$100 %.2f, +$150 %.2f, +$200 %.2f,"
          " +$400 %.2f" % (best, tb, (T_P - best) * T_Q, T_P - 100 / T_Q, T_P - 150 / T_Q, T_P - 200 / T_Q,
                           T_P - 400 / T_Q))
    print("   minutes (close, low, high, open profit at the low):")
    for b in bars:
        print("      %s c %.2f l %.2f h %.2f  $%+.0f" % (b["t"].strftime("%H:%M"), b["c"], b["l"], b["h"],
                                                       (T_P - b["l"]) * T_Q))
    for v in ORDER:
        ev, (hm, x, why, pnl) = walk(v, bars)
        print("   %-10s %s %.2f %s, $%+.2f%s" % (v, hm, x, why, pnl, "" if not ev else " | " + "; ".join(ev)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "today":
        today()
    elif os.environ.get("B144_SMOKE"):
        main(smoke=os.environ.get("B144_SMOKE"))
    else:
        main()
