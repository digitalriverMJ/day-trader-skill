"""Batch 149: A SMALLER TAKE PER LINE, OR A DESK-WIDE TAKE, vs THE LIVE +$100 TAKE PER LINE.
The trader, Thu 17 Dec 2026 ~11:06 ET: the live desk sat on several hundred dollars of summed open profit for about an
hour while almost nothing was banked, because the take-profit is +$100 PER LINE (trader-desk/MAJOR_RULE.md, rule 5a)
and no single line reached +$100. He asked: "Maybe we should be taking money at $50", and whether a whole-account take
would bank more. He and the reviewer decide tonight.
QUESTION: does a +$50 or +$75 take per line, or a desk-wide take on the summed open profit, make the desk more money
than the live rule (take +$100 per line)?
Research only: no orders, no broker calls, no change to trader-desk/ (desk.py, trail_watch.py), a card file, a live
runner or a scheduled task. EVERYTHING BELOW WAS WRITTEN AND COMMITTED BEFORE THE FIRST FULL RUN. Before the commit the
code was only run with B149_SMOKE=1 (crash check, counts only, no $). Any later change is added below as a labelled
AMENDMENT, committed before a re-run.

ENGINE, DATA, DESK, GATE, PERIODS, COSTS, FILL RULES: exactly batch 144's (research/run_batch144_lock.py), imported:
  batch 139's G4BASE desk (run_batch144_lock.prepare = run_batch137.prepare: cached QQQ 1-minute bars, trade days
  2016-04-01..2026-12-10, TQQQ bars aligned to the QQQ minutes; the ten desk lines + JB-1; gate run_batch139.arm_gate
  (..., "G4BASE", {JB1}, {})). Engine = batch 108's sim_desk with batch 131's replacements and batch 144's step hooks
  (run_batch144_lock.B131_REPS + STEP_REPS, no step used here), plus the account-take hook below. $100 risk at each
  line's own stop (shares = floor(100 / |entry - stop|)), the keeper's +$200 arm / lock +$100 / 0.5% trail, the $750
  daily loss limit on new entries (desk realised $, as batch 144), flat at the open of the 15:54 minute, 1 cent a share
  a side. PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

REFERENCE: TP100 = take +$100 per line, no step (batch 144's TP100, the rule live today). Every variant is judged
  against TP100.
INFORMATION (not judged): P400 = batch 144's BASE (take +$400 per line, +$200 arm -> lock +$100, 0.5% trail).

VARIANTS (every number fixed here, no tuning):
  TP50          take +$50 per line (everything else as TP100).
  TP75          take +$75 per line (everything else as TP100).
  ACCT200       TP100 per line, PLUS a desk-wide take at +$200 (definition below).
  ACCT300       TP100 per line, PLUS a desk-wide take at +$300.
  ACCT500       TP100 per line, PLUS a desk-wide take at +$500.
  ACCT300_STOP  as ACCT300, but after an account take no new entries that day (bank and stop).
DESK-WIDE TAKE (ACCT, exactly): at the close of each minute j (after that minute's stops, takes and keeper moves), sum
  over every line still open: side x (that line's close of minute j - entry) x shares, before costs, in that line's own
  symbol (QQQ or TQQQ); a line whose own bar for minute j is missing counts at its last close seen while it was open
  (its entry price if none). Nothing else is added (no realised $). If the sum is >= +$X, every line open at that close
  is marked, and each marked line is closed at the OPEN of its next minute that has a bar, exit label "acct". In that
  minute the engine's order holds: the 15:54 flatten comes first (same price, label "flat"), then the account take,
  then the time / signal exit, a stop through the open and the take at the open. Lines may enter again later that day on
  their own next signal under the engine's usual re-entry rules (as after a take); a line that opens after the
  trigger is not marked. ACCT300_STOP: from the trigger on, no new entries that day for any line (the marked lines are
  still closed at the next open). The trigger is the same at doubled cost (it is measured before costs).

PASS RULE (batch 144's frozen rule, all four needed, each vs TP100 on the same desk):
  (1) the desk total $ beats TP100's in EACH of dev, check and hold-out;
  (2) LUCK: moving block bootstrap of the day-by-day desk difference vs TP100 (blocks of 20 trade days, 1,000 draws,
      run_batch108.boot_share, seed 149, one generator drawn in the variant order above, full sample then hold-out per
      variant; P400's information draws come after all six variants): the full-sample share >= 0.95;
  (3) COSTS: with the cost doubled (2 cents a share a side) for every run, the variant's desk total is > 0 AND above
      TP100's desk total at the same doubled cost (full sample);
  (4) per line: the per-line table is printed for every variant (the rule is on the desk).
  Reported, not part of the rule: max drawdown (desk trades in entry order, run_batch108d.maxdd), trades, won %, exit
  mix, account-take days.
REPRODUCTION CHECKS (printed first; FAILED CHECK and stop if any fails): (a) this engine's TP100 equals batch 144's
  engine (run_batch144_lock.run_job(("TP100", 1))) trade for trade ($ within 1e-6); (b) TP100 equals batch 144's TP100
  row in trader/research/batch144_out.txt (trades equal; total, max DD, dev, check, hold each within $1). The reference
  figures are read from that file (outside git); none is written here.
REPORTED: (0) checks; (1) desk table vs TP100 (+ P400 information row): trades, won %, total, max DD, dev / check /
  hold, bootstrap full / hold, 2x-cost total and margin over TP100, PASS / FAIL with the failing criteria; differences
  vs TP100, 2x-cost per period, exit mix, account-take days; (2) THE TRADER'S PAIN, for TP100, P400 and each variant:
  the days on which the desk's summed open profit (the ACCT measure above, at minute closes, computed for every run)
  reached +$200 / +$300 / +$500, and what those days then ended at (desk $ after costs: count, average, median, ended
  below $0, ended at +$100 or more); (3) per line: n, won %, $, dev / check / hold, change vs TP100, per variant;
  (4) verdict.
A PASS is evidence only: nothing is approved here; a take change goes live only if the trader or the reviewer decide.

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch149_take.py > trader/research/batch149_out.txt
       B149_SMOKE=1 RESEARCH_DATA=<data dir> python3 -I research/run_batch149_take.py   (crash check, counts only)
       B149_PROCS=<n> sets the worker count (default 4).

AMENDMENTS: none.
"""
import datetime as dt
import inspect
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch144_lock as b144  # noqa: E402

b108, b108d, b112, b105, b123, b131, b133, b107 = (b144.b108, b144.b108d, b144.b112, b144.b105, b144.b123, b144.b131,
                                                    b144.b133, b144.b107)
PERIODS = b108.PERIODS
PNAMES = ("dev", "check", "hold")
SEED = 149
BOOT_MIN = 0.95
OUT = b144.OUT
B144_OUT = os.path.join(OUT, "batch144_out.txt")
REF = "TP100"
ORDER = ("TP100", "P400", "TP50", "TP75", "ACCT200", "ACCT300", "ACCT500", "ACCT300_STOP")
TESTED = ("TP50", "TP75", "ACCT200", "ACCT300", "ACCT500", "ACCT300_STOP")
# variant -> (engine mode, desk-wide take $ or None, no new entries after an account take)
CONF = {"TP100": ("P100", None, False), "P400": ("P400", None, False), "TP50": ("P50", None, False),
        "TP75": ("P75", None, False), "ACCT200": ("P100", 200.0, False), "ACCT300": ("P100", 300.0, False),
        "ACCT500": ("P100", 500.0, False), "ACCT300_STOP": ("P100", 300.0, True)}
LABELS = ("take", "acct", "trail", "step", "stop", "flat", "signal", "close", "time", "open (marked)")
PAIN = (200.0, 300.0, 500.0)
SHORT = b144.SHORT


# ---------------------------------------------------------------- the engine (batch 144's, plus the account take)

ACCT_REPS = [
    ('        evs = sorted(evb)\n        realised = 0.0\n',
     '        evs = sorted(evb)\n        realised = 0.0\n        acctst = {"stop": False}\n'),
    ('best=P, armed=False, stepped=False, bank=0.0,',
     'best=P, armed=False, stepped=False, acct=False, lc=P, bank=0.0,'),
    ('            if max(0.0, -realised) + RISK > DAY_LIMIT:\n                return\n',
     '            if acctst["stop"]:\n                return\n'
     '            if max(0.0, -realised) + RISK > DAY_LIMIT:\n                return\n'),
    ('                if b is None or j <= l["e"]:\n                    continue\n',
     '                if b is None or j <= l["e"]:\n                    continue\n'
     '                if l["acct"]:\n                    close(l, j, b["o"], "acct")\n                    continue\n'),
    ('            if j == n - 1:\n                for l in L:\n                    if l["pos"]:\n',
     '            opn = [l for l in L if l["pos"]]\n'
     '            if opn:\n'
     '                tot_o = 0.0\n'
     '                for l in opn:\n'
     '                    b = l["B"][j]\n'
     '                    if b is not None:\n'
     '                        l["lc"] = b["c"]\n'
     '                    tot_o += l["side"] * (l["lc"] - l["P"]) * l["q"]\n'
     '                if tot_o > DMAX.get(D["d"], -1e18):\n'
     '                    DMAX[D["d"]] = tot_o\n'
     '                if ACCT is not None and tot_o >= ACCT - 1e-9:\n'
     '                    for l in opn:\n'
     '                        l["acct"] = True\n'
     '                    if ACCT_STOPDAY:\n'
     '                        acctst["stop"] = True\n'
     '            if j == n - 1:\n                for l in L:\n                    if l["pos"]:\n'),
]


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    for old, new in b144.B131_REPS + b144.STEP_REPS + ACCT_REPS:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk149(")
    ns = dict(vars(b108))
    ns["entry_px"] = b131.entry_px131
    ns["STEP"] = None
    ns["ACCT"] = None
    ns["ACCT_STOPDAY"] = False
    ns["DMAX"] = {}
    ns["MODES"] = dict(ns["MODES"], P100={"shared": False, "take": 100.0, "half": False},
                       P75={"shared": False, "take": 75.0, "half": False},
                       P50={"shared": False, "take": 50.0, "half": False})
    exec(compile(src, "<sim_desk149>", "exec"), ns)
    return ns


NS = _build_engine()


def run_job(job):
    """job = (variant, cost multiple) or ("CHECK144", 1). Runs in a forked worker on batch 144's STATE."""
    v, mult = job
    S = b144.STATE
    if v == "CHECK144":
        return job, (b144.run_job(("TP100", 1))[1], {})
    mode, acct, stopday = CONF[v]
    NS["COST"] = b107.COST * mult
    NS["ACCT"] = acct
    NS["ACCT_STOPDAY"] = stopday
    NS["DMAX"] = {}
    rows = NS["sim_desk149"](S["cards"], S["gate"], S["DAYS"], mode)
    return job, (rows, dict(NS["DMAX"]))


def run_all(jobs, procs):
    if procs <= 1:
        return dict(run_job(j) for j in jobs)
    ctx = b144.mp.get_context("fork")
    with ctx.Pool(procs) as pool:
        return dict(pool.imap_unordered(run_job, jobs))


# ---------------------------------------------------------------- reporting

tot, won, of, = b144.tot, b144.won, b144.of


def mix(rows):
    c = Counter(r[5] for r in rows)
    n = len(rows) or 1
    return " ".join("%s %d (%.1f%%)" % (k, c[k], 100.0 * c[k] / n) for k in LABELS if c[k])


def pain(name, dmax, daily, dates):
    ix = {d: i for i, d in enumerate(dates)}
    parts = []
    for x in PAIN:
        ds = [d for d, m in dmax.items() if m >= x - 1e-9]
        e = np.array([daily[ix[d]] for d in ds]) if ds else np.zeros(0)
        if len(e):
            parts.append("+$%d: %4d days (%4.1f%%) end avg $%+6.0f med $%+6.0f, <$0 %3d (%4.1f%%), >=+$100 %3d (%4.1f%%)"
                         % (x, len(e), 100.0 * len(e) / len(dates), e.mean(), np.median(e), (e < 0).sum(),
                            100.0 * (e < 0).mean(), (e >= 100).sum(), 100.0 * (e >= 100).mean()))
        else:
            parts.append("+$%d: 0 days" % x)
    print("   %-13s %s" % (name, ("\n   %-13s " % "").join(parts)))


def report(DAYS, cards, res):
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    R = {k: v[0] for k, v in res.items()}
    ref, ref2 = R[(REF, 1)], R[(REF, 2)]
    rp, rt, rt2 = b112.per(ref), tot(ref), tot(ref2)
    rd = b108.daily(ref, dates)
    rdd = b108d.maxdd([r[3] for r in ref])

    print("(1) DESK TABLE vs TP100 (the live rule; 1 cent a side; 2x = 2 cents a side, every run)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s | %10s %9s | failing" % (
        "desk", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold", "2x total",
        "2x vs ref"))
    print(b123.row(REF, ref)[2] + " ref   |             | %+10.0f %9s |" % (rt2, ""))
    summ = []
    for v in TESTED + ("P400",):
        rows, rows2 = R[(v, 1)], R[(v, 2)]
        p, dd, head = b123.row(v, rows)
        diff = b108.daily(rows, dates) - rd
        bs, bh = b108.boot_share(diff, rng), b108.boot_share(diff[hmask], rng)
        t2 = tot(rows2)
        fails = [PNAMES[i] for i in range(3) if not p[i] > rp[i]]
        if bs < BOOT_MIN:
            fails.append("boot %.3f < %.2f" % (bs, BOOT_MIN))
        if not t2 > 0:
            fails.append("2x total <= 0")
        if not t2 > rt2:
            fails.append("2x below TP100")
        ok = not fails
        verdict = ("PASS" if ok else "FAIL") if v != "P400" else "info"
        print(head + " %-5s | %5.3f %5.3f | %+10.0f %+9.0f | %s" % (verdict, bs, bh, t2, t2 - rt2,
                                                                  ", ".join(fails) or "-"))
        summ.append((v, ok, fails, p, dd, tot(rows), bs, bh, t2))
    print()
    print("   differences vs TP100:")
    for v, ok, fails, p, dd, t, bs, bh, t2 in summ:
        print("   %-13s desk %+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | maxDD %+7.0f | 2x %+8.0f | %s" % (
            v, t - rt, p[0] - rp[0], p[1] - rp[1], p[2] - rp[2], dd - rdd, t2 - rt2,
            ("PASS" if ok else "FAIL") if v != "P400" else "info"))
    print("   2x-cost desk per period (dev / check / hold):")
    for v in ORDER:
        p2 = b112.per(R[(v, 2)])
        print("   %-13s %+9.0f %+9.0f %+9.0f | total %+9.0f" % (v, p2[0], p2[1], p2[2], tot(R[(v, 2)])))
    print("   exit mix (share of trades by last exit):")
    for v in ORDER:
        print("   %-13s %s" % (v, mix(R[(v, 1)])))
    print("   account-take days (days with at least one 'acct' exit; trade days %d):" % len(dates))
    for v in ORDER:
        if CONF[v][1] is not None:
            ad = {r[0] for r in R[(v, 1)] if r[5] == "acct"}
            print("   %-13s %5d days (%.1f%%), %d acct exits" % (
                v, len(ad), 100.0 * len(ad) / len(dates), sum(1 for r in R[(v, 1)] if r[5] == "acct")))
    print()

    print("(2) THE TRADER'S PAIN: days the desk's summed open profit (minute closes, before costs) reached +$200 / +$300"
          " / +$500, and what those days ended at (desk $ after costs)")
    for v in ORDER:
        pain(v, res[(v, 1)][1], b108.daily(R[(v, 1)], dates), dates)
    print()

    print("(3) PER LINE INSIDE THE DESK (n, won %, $, dev / check / hold; change vs TP100)")
    for c in cards:
        cid = c["cid"]
        a = of(ref, cid)
        pa = b112.per(a)
        print("   %-7s %-13s n %5d won %5.1f%% $%+8.0f | dev %+8.0f check %+8.0f hold %+8.0f" % (
            SHORT.get(cid, cid), REF, len(a), won(a), tot(a), pa[0], pa[1], pa[2]))
        for v in ORDER[1:]:
            b = of(R[(v, 1)], cid)
            pb = b112.per(b)
            print("   %-7s %-13s n %5d won %5.1f%% $%+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | change $%+7.0f"
                  " (%+6.0f %+6.0f %+6.0f)" % ("", v, len(b), won(b), tot(b), pb[0], pb[1], pb[2], tot(b) - tot(a),
                                              pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]))
    print()
    judged = [s for s in summ if s[0] != "P400"]
    passing = [s[0] for s in judged if s[1]]
    print("(4) VERDICT (frozen rule, %d variants vs TP100): %s" % (
        len(judged), ("PASS: " + ", ".join(passing)) if passing else "no variant passes; keep the +$100 take per line"))
    for v, ok, fails, p, dd, t, bs, bh, t2 in judged:
        print("   %-13s %s%s" % (v, "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(fails) + ")"))
    print("   Nothing is approved by this batch; a take change goes live only if the trader or the reviewer decide.")


def main(smoke=False):
    procs = int(os.environ.get("B149_PROCS", "4"))
    if smoke:
        lo, hi = (dt.date(2025, 1, 2), dt.date(2025, 2, 28)) if smoke == "late" else (dt.date(2016, 4, 1),
                                                                                      dt.date(2016, 6, 30))
        DAYS, cards = b144.prepare(lo, hi)
    else:
        DAYS, cards = b144.prepare()
    print("Batch 149: take +$50 / +$75 per line and desk-wide takes (ACCT200 / 300 / 500, ACCT300_STOP) vs TP100 (the"
          " live +$100 take per line), P400 for information, on G4BASE. Trade days %d (%s..%s). Rules committed before"
          " the run. Seed %d." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"], SEED))
    sys.stdout.flush()
    jobs = [("CHECK144", 1)] + [(v, m) for m in (1, 2) for v in ORDER]
    res = run_all(jobs, procs)
    if smoke:
        print("SMOKE (counts only): lines %s" % ", ".join(SHORT.get(c["cid"], c["cid"]) for c in cards))
        for j in jobs:
            rows, dmax = res[j]
            print("   %-13s x%d trades %d days-with-open-lines %d exits %s" % (
                j[0], j[1], len(rows), len(dmax), dict(Counter(r[5] for r in rows))))
        return
    a = sorted((r[0], r[1], r[2], round(r[3], 6), r[4], r[5]) for r in res[("CHECK144", 1)][0])
    b = sorted((r[0], r[1], r[2], round(r[3], 6), r[4], r[5]) for r in res[(REF, 1)][0])
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    ok1 = nd == 0
    print("(0a) CHECK engine TP100 vs batch 144's engine TP100: %d vs %d trades, %d differ -> %s" % (
        len(b), len(a), nd, "same" if ok1 else "FAILED CHECK"))
    ref = b133.ref_row(B144_OUT, "TP100")
    ok2, txt = b131.same_as(ref, res[(REF, 1)][0])
    print("(0b) CHECK TP100 vs batch 144's TP100 row %s: %s -> %s" % (ref, txt, "same" if ok2 else "FAILED CHECK"))
    if not (ok1 and ok2):
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    report(DAYS, cards, res)


if __name__ == "__main__":
    if os.environ.get("B149_SMOKE"):
        main(smoke=os.environ.get("B149_SMOKE"))
    else:
        main()
