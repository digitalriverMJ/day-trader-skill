"""Batch 139: THE G4 DAY-DIRECTION GATE ON THE DESK'S OTHER LINES. Does the gate that now runs on JB-1 help the rest?
Jose's standing principle (Tue 15 Dec 2026): "we only buy when the market is going up, not when it's going down";
"only do shorts in a down trend". Batch 137 (research/run_batch137.py, pre-registered 6843c1f) found the G4 gate on
JB-1 passes the frozen pass rule; batch 138 (research/run_batch138.py, 1f56222) found 5 of 7 neighbours pass and
that the "above / below the day's 09:30 open" condition carries it. Jose made it live on JB-1 from 16 Dec ("JB-1 v7").
QUESTION: does the same G4 gate help the desk's OTHER lines, one at a time, all together, or as the open condition
alone?
Research only: no orders, no broker calls, no download (cached research data only), nothing here changes
trader-desk/, trail_watch.py, research/jb1_bb.py, a card file, a live rule or a scheduled task. EVERYTHING BELOW WAS
WRITTEN AND COMMITTED BEFORE THE FIRST FULL RUN. Before the commit the code was only run with B139_SMOKE=1 (crash
check, counts only, no $). Any later change is added below as a labelled AMENDMENT, committed separately before the
re-run.

ENGINE, DATA, DESK, PERIODS: batch 137's, imported, unchanged (run_batch137.prepare: run_batch88.load cached QQQ
  1-minute bars, trade days 2016-04-01..2026-12-10, TQQQ bars aligned to the QQQ minutes; run_batch131.sim = sim_desk120
  with the P400 keeper: $100 risk at the line's stop, each line its own +$400 take, at +$200 lock +$100 then trail
  0.5%, $750 daily loss limit on new entries, flat at the open of the 15:54 minute, 1 cent a share a side).
  NEWBASE: batch 133 / 137's NEWBASE (the ten desk lines with no daily trade limits + JB-1 v6, live_gate, JB-1 off
  while the XONLY CHOP read is on).
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
COMPARISON DESK G4BASE = NEWBASE with G4 on JB-1 = batch 137's G4 desk (run_batch137.gated(ngate, RT, "G4")), the
  desk now live (JB-1 v7).
G4 (exactly batch 137's code, run_batch137.RT.day_dir, not re-written): at the entry minute E (closed data only) a
  long is allowed only if the last closed 1-minute close is above the day's open (09:30 bar open) AND above the session
  VWAP (run_batch95.Trend vw) AND the last completed 5-minute EMA50 (run_batch95.Trend, alpha 2/51; batch 138 found
  batch 137's text called it EMA20) is above the one before it; a short the mirror. TQQQ lines read G4 on QQQ (the
  sim passes the QQQ day and the QQQ-aligned minute to the gate), as the live gate does.
OPEN (for OPEN-ALL only): the open part of G4 alone: last closed 1-minute close above the day's open for a long, below
  for a short (the same reads as G4's open part).
Each condition is an extra ENTRY gate, checked before NEWBASE's own gate, in the same place batch 137 put G4 on JB-1;
  if it fails the line takes no entry on that signal (a later signal may enter; for the band-order line Card 46C a
  refused side stays refused for the day, as any gate refusal in this engine). Exits are untouched.
REPRODUCTION CHECK (printed first, G4BASE checked before any arm is run; FAILED CHECK and stop if any fails):
  (a) NEWBASE: batch 133's NEWBASE row (read from trader/research/batch133_out.txt; trades equal, total, max DD, dev,
      check, hold each within $1) and HANDOVER.md's NEWBASE total and max DD (within $1). Expected 18,171 trades,
      +100,589, DD 13,530 as recorded in HANDOVER.md.
  (b) G4BASE: batch 137's G4 desk row (read from trader/research/batch137_out.txt, same tolerance) and its G4 JB-1
      line (JB-1 trades equal, JB-1 $ within $1). Expected 15,867 trades, +109,333, DD 11,170.
  The reference figures are read from those files (outside git); none is written in this script.

ARMS (each on top of G4BASE: JB-1 keeps G4 in every arm; one value per parameter, no tuning):
  L-<line>  G4 on ONE other line. One arm per NEWBASE line other than JB-1, listed from the code (run_batch107.CARDS
            with desk true; Card 46 is not in NEWBASE): L-C2 Card 2, L-CTL Control, L-V1 Mauricio v1, L-O1 O1,
            L-46C Card 46C, L-C2MP-Q Card 2 MP QQQ, L-O1MP-Q O1 MP QQQ, L-C2MP-T Card 2 MP TQQQ, L-O1MP-T O1 MP TQQQ,
            L-LAG1 Lag-1 (10 arms; the script asserts the list is exactly these ten lines).
  ALL       G4 on every line (JB-1 and the ten).
  OPEN-ALL  the OPEN condition only on each of the ten other lines (JB-1 keeps G4 as in G4BASE), nothing else.
PASS RULE (frozen, batch 115 / 137's, against G4BASE): an arm PASSES only if its desk total $ beats G4BASE's in EACH
  of dev, check and hold-out AND its full-sample max drawdown (desk trades in entry order, run_batch108d.maxdd) is no
  worse than G4BASE's. Nothing is chosen on check or hold. The failing criteria are printed.
LUCK CONTROL (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs G4BASE,
  blocks of 20 trade days, 1,000 draws (run_batch108.boot_share), seed 139, one generator drawn in arm order (the ten
  L- arms in the order above, then ALL, then OPEN-ALL; full sample then hold-out per arm). About 86 variants were
  tried in the programme before this batch (79 to batch 137, plus batch 138's 7 neighbours counted to be safe); these
  12 arms raise it to about 98. A pass with a full-sample bootstrap under 0.99 is flagged "could be luck".
REPORTED: (0) reproduction checks; (1) G4BASE per line (n, won %, $, dev / check / hold), as the "before" figures;
  (2) per arm: the gated line's own trades and $ before (G4BASE) and after (the arm), by period, and the signals the
  new condition refused; for ALL and OPEN-ALL every line before / after; desk table vs G4BASE: trades, won %, total,
  max DD, dev / check / hold, PASS / fail with the failing criteria, bootstrap full / hold; desk differences by period
  and in max DD; (3) verdict and variant count.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch139.py > trader/research/batch139_out.txt
       B139_SMOKE=1 RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch139.py   (crash check only;
       B139_SMOKE=late uses 2025-01..02 so the TQQQ lines are exercised)

AMENDMENTS: none.
"""
import bisect
import contextlib
import datetime as dt
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch137 as b137  # noqa: E402
import run_batch138 as b138  # noqa: E402

b133, b131, b123 = b137.b133, b137.b131, b137.b123
b108, b108d, b112, b107, b105 = b137.b108, b137.b108d, b137.b112, b137.b107, b137.b105
PERIODS = b108.PERIODS
PNAMES = ("dev", "check", "hold")
SEED = 139
MODE = b137.MODE
JB1 = b137.JB1
B133_OUT = b137.B133_OUT
B137_OUT = b138.B137_OUT
PROGRAMME_BEFORE = 86
BOOT_SERIOUS = 0.99

SHORT = {
    "i2-noise-band-qqq": "C2",
    "i2c-noise-band-qqq-control": "CTL",
    "v-qqq-mauricio-v1": "V1",
    "v-qqq-o1": "O1",
    "i46c-narrow-range-orb-qqq-reentry": "46C",
    "v-qqq-card2-mp": "C2MP-Q",
    "v-qqq-o1-mp": "O1MP-Q",
    "v-tqqq-card2-mp": "C2MP-T",
    "v-tqqq-o1-mp": "O1MP-T",
    "v-qqq-vc-lag1": "LAG1",
}


def arms_for(cards):
    """[(arm name, G4 cids, OPEN cids)] in the registered order; the first entry is G4BASE."""
    others = [c["cid"] for c in cards if c["cid"] != JB1]
    assert others == list(SHORT), others
    arms = [("G4BASE", {JB1}, set())]
    for cid in others:
        arms.append(("L-" + SHORT[cid], {JB1, cid}, set()))
    arms.append(("ALL", {JB1} | set(others), set()))
    arms.append(("OPEN-ALL", {JB1}, set(others)))
    return arms


REFUSED = {}
CALLS = Counter()


def open_ok(trend, D, E, side):
    """G4's open part alone: last closed 1-minute close above (long) / below (short) the day's open."""
    T = trend.D.get(D["d"])
    if T is None:
        return False
    n = bisect.bisect_right(T["ts"], E - 60)
    if not n:
        return False
    c = T["c"][n - 1]
    return c > T["o0"] if side > 0 else c < T["o0"]


def arm_gate(base, rt, name, g4, op):
    REFUSED[name] = Counter()

    def fn(card, D, E, side):
        cid = card["cid"]
        CALLS[(name, card["sym"])] += 1
        if cid in g4 and not rt.day_dir(D, E, side):
            REFUSED[name][cid] += 1
            return False
        if cid in op and not open_ok(rt.trend, D, E, side):
            REFUSED[name][cid] += 1
            return False
        return base(card, D, E, side)
    return fn


# ---------------------------------------------------------------- helpers


def tot(rows):
    return sum(r[3] for r in rows)


def won(rows):
    return 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)


def line_txt(rows):
    p = b112.per(rows)
    return "n %5d won %5.1f%% $%+8.0f | dev %+8.0f check %+8.0f hold %+8.0f" % (
        len(rows), won(rows), tot(rows), p[0], p[1], p[2])


def of(rows, cid):
    return [r for r in rows if r[6] == cid]


def before_after(base, rows, cid, refused):
    a, b = of(base, cid), of(rows, cid)
    pa, pb = b112.per(a), b112.per(b)
    return ("   %-7s before n %5d $%+8.0f -> after n %5d $%+8.0f | change $%+8.0f (dev %+7.0f check %+7.0f hold %+7.0f)"
            " | refused %d" % (SHORT.get(cid, "JB-1"), len(a), tot(a), len(b), tot(b), tot(b) - tot(a),
                               pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2], refused))


# ---------------------------------------------------------------- run and report


def run_all(DAYS, cards, ngate, trend, DR, names=None, res=None):
    rt = b137.RT(trend, DR)
    res = {} if res is None else res
    for name, g4, op in arms_for(cards):
        if names is not None and name not in names:
            continue
        res[name] = b131.sim(cards, arm_gate(ngate, rt, name, g4, op), DAYS, MODE)
        print("   ran %s" % name)
        sys.stdout.flush()
    return res


def report(DAYS, nb, res, cards):
    arms = arms_for(cards)
    base = res["G4BASE"]
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    bd = b108.daily(base, dates)
    bp = b112.per(base)
    btot, bdd = tot(base), b108d.maxdd([r[3] for r in base])
    others = [c["cid"] for c in cards if c["cid"] != JB1]

    print("(1) G4BASE PER LINE (the 'before' figures; NEWBASE alongside)")
    for cid in [JB1] + others:
        print("   %-7s G4BASE %s || NEWBASE n %5d $%+8.0f" % (
            SHORT.get(cid, "JB-1"), line_txt(of(base, cid)), len(of(nb, cid)), tot(of(nb, cid))))
    print()

    print("(2) ARMS. Own line(s) before (G4BASE) and after (arm):")
    for name, g4, op in arms[1:]:
        gated = sorted((g4 | op) - {JB1}, key=others.index)
        print("   %s:" % name)
        for cid in gated + ([JB1] if name in ("ALL", "OPEN-ALL") else []):
            print("   " + before_after(base, res[name], cid, REFUSED[name][cid]))
    print()

    boots = {}
    for name, _g, _o in arms[1:]:
        diff = b108.daily(res[name], dates) - bd
        boots[name] = (b108.boot_share(diff, rng), b108.boot_share(diff[hmask], rng))
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s | failing" % (
        "desk", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " ref   |")
    print(b123.row("G4BASE", base)[2] + " base  |")
    summ = []
    for name, _g, _o in arms[1:]:
        rows = res[name]
        p, dd, head = b123.row(name, rows)
        fails = [PNAMES[i] for i in range(3) if not p[i] > bp[i]]
        if dd > bdd:
            fails.append("maxDD")
        ok = not fails
        bs, bh = boots[name]
        flag = "  could be luck" if ok and bs < BOOT_SERIOUS else ""
        print(head + " %-5s | %5.3f %5.3f | %s%s" % ("PASS" if ok else "fail", bs, bh, ", ".join(fails) or "-", flag))
        summ.append((name, ok, fails, p, dd, tot(rows), bs, bh))
    print()
    print("   differences vs G4BASE:")
    for name, ok, fails, p, dd, t, bs, bh in summ:
        print("   %-9s desk %+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | maxDD %+7.0f | %-4s%s | boot %.3f / %.3f" % (
            name, t - btot, p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], dd - bdd, "PASS" if ok else "fail",
            "" if ok else " (" + ", ".join(fails) + ")", bs, bh))
    print()
    passing = [s for s in summ if s[1]]
    total_n = PROGRAMME_BEFORE + len(summ)
    if passing:
        v = "passing: %s" % ", ".join("%s (boot %.3f%s)" % (s[0], s[6], ", could be luck" if s[6] < BOOT_SERIOUS
                                                            else "") for s in passing)
    else:
        v = "no arm passes"
    print("(3) VERDICT (frozen rule, %d arms vs G4BASE): %s. Nothing is approved by this batch; the desk stays as it is"
          " unless Jose or Major decide." % (len(summ), v))
    print("   Multiple testing: these %d arms raise the programme to about %d tries. A pass is more than 'could be luck'"
          " only with a full-sample bootstrap near %.2f or above." % (len(summ), total_n, BOOT_SERIOUS))
    return summ


def smoke():
    if os.environ.get("B139_SMOKE") == "late":
        lo, hi = dt.date(2025, 1, 2), dt.date(2025, 2, 28)
    else:
        lo, hi = dt.date(2016, 4, 1), dt.date(2016, 6, 30)
    DAYS, cards, ngate, G, trend, DR = b137.prepare(lo, hi)
    print("SMOKE (crash check, counts only, %d days %s..%s)" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    print("   lines: %s" % ", ".join("%s (%s)" % (SHORT.get(c["cid"], "JB-1"), c["sym"]) for c in cards))
    print("   arms: %s" % ", ".join(a[0] for a in arms_for(cards)))
    nb = b131.sim(cards, ngate, DAYS, MODE)
    with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
        res = run_all(DAYS, cards, ngate, trend, DR)
    print("   NEWBASE trades %d" % len(nb))
    for name, _g, _o in arms_for(cards):
        print("   %-9s trades %d, refused %d" % (name, len(res[name]), sum(REFUSED[name].values())))
    bysym = Counter()
    for (_n, sym), v in CALLS.items():
        bysym[sym] += v
    print("   gate calls by symbol (all arms): %s" % dict(bysym))
    with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
        report(DAYS, nb, res, cards)
    print("   report code ran without error (output suppressed, no $ read)")


def main():
    DAYS, cards, ngate, G, trend, DR = b137.prepare()
    print("Batch 139: the G4 day-direction gate on the desk's other lines, vs G4BASE (NEWBASE + G4 on JB-1, live JB-1 v7).")
    print('Jose, 15 Dec 2026: "we only buy when the market is going up, not when it\'s going down"; "only do shorts in a'
          ' down trend".')
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run. Seed %d." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"], SEED))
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
    if not (ok and ok2):
        print("FAILED CHECK. STOP: NEWBASE does not reproduce; nothing else run.")
        return
    sys.stdout.flush()
    res = run_all(DAYS, cards, ngate, trend, DR, names={"G4BASE"})
    g4ref = b133.ref_row(B137_OUT, "G4")
    ok3, txt3 = b131.same_as(g4ref, res["G4BASE"])
    print("(0b) REPRODUCTION CHECK G4BASE vs batch 137's G4 desk row %s: %s -> %s" % (
        g4ref, txt3, "same" if ok3 else "FAILED CHECK"))
    jr = of(res["G4BASE"], JB1)
    jref = b138.ref_jb1_g4(B137_OUT)
    ok4 = jref is not None and len(jr) == jref[0] and abs(tot(jr) - jref[1]) <= 1
    print("(0b) REPRODUCTION CHECK G4BASE JB-1 vs batch 137's G4 JB-1 line %s: n %d $%+.0f -> %s" % (
        jref, len(jr), tot(jr), "same" if ok4 else "FAILED CHECK"))
    if not (ok3 and ok4):
        print("FAILED CHECK. STOP: G4BASE does not reproduce; nothing else reported.")
        return
    print()
    sys.stdout.flush()
    run_all(DAYS, cards, ngate, trend, DR, names={a[0] for a in arms_for(cards)[1:]}, res=res)
    print()
    report(DAYS, nb, res, cards)


if __name__ == "__main__":
    if os.environ.get("B139_SMOKE"):
        smoke()
    else:
        main()
