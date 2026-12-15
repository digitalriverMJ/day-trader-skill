"""Batch 133: THE F1 DIP LINE AS A REPLACEMENT FOR JB-1, NOT AN ADDITION (bounce programme, information for Jose
and Major).
Background: batch 131 (run_batch131.py, output trader/research/batch131_out.txt, outside git) added batch 103's F1
rule as an entry line (card r-qqq-f1dip131, keeper exit, every day) to NEWBASE. Every variant beat NEWBASE in dev,
check and hold-out but failed the max-drawdown rule, because the F1 line loses in the same stretches as the desk, and
NEWBASE's worst stretch is mostly JB-1. Batch 116 found the desk without JB-1 (NOJB) was its best desk. This batch
asks one question: does the F1 dip line work better as a REPLACEMENT for JB-1 than as an addition? JB-1 is Jose's
card and stays live as it is unless Jose or Major decide; nothing here changes it.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, research/jb1_bb.py, a
card file or a scheduled task. THESE DESKS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST
RUN. Any later change is added below as a labelled AMENDMENT, committed before the re-run.

ENGINE, DATA, PERIODS: batch 131's, imported, not copied (run_batch131.sim, which is batch 108's sim_desk with the
batch 120 / 128 / 131 additions; run_batch131.all_events for the F1 signals; data run_batch88.load, cached, no new
download; trade days run_batch107.build_days). P400, the desk's $750 daily limit, $100 risk a trade unless the card
says otherwise. PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

THE FIVE DESKS (exactly these; pre-registered):
  1. NEWBASE            reference: batch 131's NEWBASE (batch 108's ten lines with no daily trade limits, run_batch119
                        .no_limit, + JB-1 v6, P400, batch 115's live_gate; JB-1 takes no new entry while the XONLY
                        CHOP read is on: run_batch116.make_gate(block="XONLY", scope="jb")).
  2. NOJB               NEWBASE with JB-1 removed entirely (the ten lines, same gate). The XONLY chop block acts only
                        on JB-1, so without JB-1 it does nothing.
  3. NOJB+F1            NOJB plus batch 131's F1-REPRO line (card run_batch131.card(F1-REPRO): $100 risk, both
                        sides, at most 2 entries a day), gated as in batch 131 (run_batch120.chopline_gate: the F1
                        line is not gated by Rule One; the other lines are gated exactly as in NOJB).
  4. NOJB+F1-LONG-HALF  NOJB plus batch 131's F1-LONG-HALF line (longs only, $50 risk), same gating as desk 3.
  5. NEWBASE+F1-REPRO   reference: batch 131's F1-REPRO desk (NEWBASE plus the F1-REPRO line, chopline_gate).

REPRODUCTION CHECKS (printed first; if either fails the script prints FAILED CHECK and stops):
  (a) desk 1 must give batch 131's NEWBASE row (trades equal; total, max drawdown, dev, check and hold-out each within
      $1), read from trader/research/batch131_out.txt. Run before any other desk.
  (b) desk 5 must give batch 131's F1-REPRO row the same way. Run second; if it fails, desks 2-4 are not run.
  (c) INFORMATION, not a stop: desk 2 against batch 116's NOJB row (trader/research/batch116_out.txt). Expected to
      match: batch 116's NOJB was the ten lines with batch 115's live gate, P400, $750, and the XONLY chop block that
      NEWBASE adds touches only JB-1. A difference can come only from run_batch119.no_limit (batch 116 used the ten
      lines as they were, with the O1 loser limit); if it differs, the output says so and gives both rows.

PASS RULE (frozen, batch 115's, unchanged): a desk PASSES when its total $ beats NEWBASE's in EACH of dev, check and
  hold-out AND its full-sample max drawdown (desk trades in entry order, run_batch108d.maxdd) is at most NEWBASE's.
  Judged for desks 2, 3 and 4 (desk 5 is a reference and is reported against the same rule).
INFORMATION (same rule, not the pass rule): desks 3 and 4 against NOJB (does F1 add to a desk without JB-1?).
LUCK CONTROL (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference, blocks of 20
  trade days, 1,000 draws (run_batch108.boot_share), seed 133, ONE generator drawn in this order: desks 2, 3, 4, 5 vs
  NEWBASE (full sample then hold-out for each), then desks 3, 4 vs NOJB (full then hold-out). Share of draws ahead.
  A pass under 0.90 is flagged "could be luck". Desk 5's bootstrap will differ from batch 131's (seed 131 there).

REPORTED, in this order: (1) reproduction checks; (2) desk table: trades, won %, total, max drawdown, dev / check /
  hold, PASS / fail, bootstrap full / hold; (3) per desk: desk $, max drawdown with its peak date and trough date,
  dev / check / hold difference vs NEWBASE, the F1 line's own trades and $ (longs / shorts) where present, and what
  the ten lines made vs their NEWBASE total (the $750 limit links the lines); (4) desks 3 and 4 against NOJB with
  the same rule (information) and bootstrap; (5) year by year for desks 2, 3 and 4: desk vs NEWBASE, NEWBASE's JB-1
  $ that year, the F1 line's $ that year, desk vs NOJB; (6) WORST DRAWDOWN anatomy: NEWBASE's worst stretch with each
  line's $ in it; for desks 2, 3 and 4 their own worst stretch (peak to trough in entry order) with each line's $ in
  it and NEWBASE's $ over the same dates, and each desk's $ over NEWBASE's worst dates; (7) verdict with the
  multiple-testing count.

MULTIPLE TESTING: about 52 variants were tried in the bounce programme before this batch (batches 126:10, 127:10,
  128:14, 129:10, 131:8). Desks 2, 3 and 4 are 3 new desks (desk 2 also repeats batch 116's NOJB), raising the count
  to about 55. A pass among about 55 tries needs a full-sample bootstrap well above 0.99 (about 0.999, 0.05 / 55) to
  be taken seriously; the output says so.
CODE CHECK BEFORE THE FIRST RUN: B133_SMOKE=1 runs the five desks on 2016-04..2016-09 and prints only trade counts,
  JB-1 trades in the NOJB desks (must be 0), F1 line trades per desk and F1 shorts in desk 4 (must be 0); no $.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide, and a new line
  goes to SHADOW first.
Usage: nice -n 10 python3 -I research/run_batch133.py > trader/research/batch133_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch131 as b131  # noqa: E402

b128, b123, b120 = b131.b128, b131.b123, b131.b120
b119, b116, b115, b112 = b131.b119, b131.b116, b131.b115, b131.b112
b108, b108d, b109 = b131.b108, b131.b108d, b131.b109
b107, b105, b106, b95, b88 = b131.b107, b131.b105, b131.b106, b131.b95, b131.b88
PERIODS = b108.PERIODS
SEED = 133
MODE = b131.MODE
JB1 = b131.JB1
CID = b131.CID
OUT = os.path.join(b123.REPO, "trader", "research")
B131_OUT = os.path.join(OUT, "batch131_out.txt")
B116_OUT = os.path.join(OUT, "batch116_out.txt")
PROGRAMME_BEFORE = 52
NEW_DESKS = 3

F1_REPRO = b131.card(b131.VARIANTS[0])
F1_LONG_HALF = b131.card(b131.VARIANTS[3])
assert F1_REPRO["name"] == "F1-REPRO" and F1_LONG_HALF["name"] == "F1-LONG-HALF"

DESKS = ["NEWBASE", "NOJB", "NOJB+F1", "NOJB+F1-LONG-HALF", "NEWBASE+F1-REPRO"]


def desk_spec(ten, jb1, ngate, cg):
    """name -> (cards, gate)"""
    return {
        "NEWBASE": (ten + jb1, ngate),
        "NOJB": (list(ten), ngate),
        "NOJB+F1": (ten + [F1_REPRO], cg),
        "NOJB+F1-LONG-HALF": (ten + [F1_LONG_HALF], cg),
        "NEWBASE+F1-REPRO": (ten + jb1 + [F1_REPRO], cg),
    }


def ref_row(path, name):
    """(n, total, maxDD, dev, check, hold) of the row `name` in a desk table (batch 131 or batch 116 layout)."""
    try:
        for ln in open(path):
            if not ln.startswith(name + " "):
                continue
            x = re.split(r"\s+", ln.strip())
            if x[1].isdigit():
                i = 1
            elif len(x) > 2 and x[2].isdigit():
                i = 2
            else:
                continue
            return int(x[i]), float(x[i + 2]), float(x[i + 3]), float(x[i + 5]), float(x[i + 6]), float(x[i + 7])
    except OSError:
        return None
    return None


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
    cg = b120.chopline_gate(ngate)
    names = {c["cid"]: c.get("name", c["cid"]) for c in ten + jb1}
    names[CID] = "F1 line"
    return DAYS, desk_spec(ten, jb1, ngate, cg), names


def smoke():
    DAYS, spec, _names = prepare(dt.date(2016, 4, 1), dt.date(2016, 9, 30))
    print("SMOKE (code check, counts only, 2016-04..2016-09, %d days)" % len(DAYS))
    for nm in DESKS:
        cards, g = spec[nm]
        rows = b131.sim(cards, g, DAYS, MODE)
        fr = [r for r in rows if r[6] == CID]
        print("   %-20s trades %5d | JB-1 trades %4d | F1 line trades %4d (shorts %d)" % (
            nm, len(rows), sum(1 for r in rows if r[6] == JB1), len(fr), sum(1 for r in fr if r[2] < 0)))


def compare(rows, ref_rows, ref_dd):
    p, ddv = b112.per(rows), b108d.maxdd([r[3] for r in rows])
    rp = b112.per(ref_rows)
    return all(p[i] > rp[i] for i in range(3)) and ddv <= ref_dd


def main():
    DAYS, spec, names = prepare()
    print("Batch 133: the F1 dip line as a REPLACEMENT for JB-1 (desks without JB-1, with and without F1) vs NEWBASE.")
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    res = {}
    for nm, label in (("NEWBASE", "(1a)"), ("NEWBASE+F1-REPRO", "(1b)")):
        cards, g = spec[nm]
        res[nm] = b131.sim(cards, g, DAYS, MODE)
        refname = "NEWBASE" if nm == "NEWBASE" else "F1-REPRO"
        ref = ref_row(B131_OUT, refname)
        ok, txt = b131.same_as(ref, res[nm])
        print("%s REPRODUCTION CHECK %s vs batch 131 %s %s: %s -> %s" % (
            label, nm, refname, ref, txt, "same" if ok else "FAILED CHECK"))
        sys.stdout.flush()
        if not ok:
            print("STOP: %s does not reproduce batch 131's %s row; desks 2-4 not run." % (nm, refname))
            return
    for nm in ("NOJB", "NOJB+F1", "NOJB+F1-LONG-HALF"):
        cards, g = spec[nm]
        res[nm] = b131.sim(cards, g, DAYS, MODE)
        print("   ran %s" % nm)
        sys.stdout.flush()
    ref = ref_row(B116_OUT, "NOJB")
    ok, txt = b131.same_as(ref, res["NOJB"])
    print("(1c) INFORMATION: NOJB vs batch 116's NOJB row %s: %s -> %s" % (
        ref, txt, "same" if ok else "DIFFERS (see the docstring: only run_batch119.no_limit can explain it)"))
    print()

    nb = res["NEWBASE"]
    nj = res["NOJB"]
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    jtot, jdd = sum(r[3] for r in nj), b108d.maxdd([r[3] for r in nj])
    jp = b112.per(nj)
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd, njd = b108.daily(nb, dates), b108.daily(nj, dates)
    boots, passing = {}, []
    judged = ["NOJB", "NOJB+F1", "NOJB+F1-LONG-HALF", "NEWBASE+F1-REPRO"]
    print("(2) DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "desk", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    for nm in judged:
        rows = res[nm]
        _p, _d, head = b123.row(nm, rows)
        ok = compare(rows, nb, ndd)
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        boots[nm] = (bs, bh)
        if ok and nm != "NEWBASE+F1-REPRO":
            passing.append(nm)
        print(head + " %-5s | %5.3f %5.3f%s%s" % (
            "PASS" if ok else "fail", bs, bh, "  could be luck" if ok and bs < 0.90 else "",
            "  (reference)" if nm == "NEWBASE+F1-REPRO" else ""))
    sys.stdout.flush()
    print()
    print("(3) PER DESK: desk $, max drawdown and when, difference vs NEWBASE, the F1 line, the ten lines")
    ndd_, nd0, nd1, nst = b131.stretch(nb)
    ten_nb = sum(r[3] for r in nb if r[6] not in (JB1, CID))
    jb_nb = [r for r in nb if r[6] == JB1]
    print("   NEWBASE: desk $%+.0f | maxDD %.0f (peak %s, trough %s) | JB-1 %d trades $%+.0f (dev / check / hold"
          " %+.0f / %+.0f / %+.0f) | ten lines $%+.0f" % (
              ntot, ndd_, nd0, nd1, len(jb_nb), sum(r[3] for r in jb_nb), *b112.per(jb_nb), ten_nb))
    for nm in judged:
        rows = res[nm]
        p = b112.per(rows)
        dd, d0, d1, _st = b131.stretch(rows)
        fr = [r for r in rows if r[6] == CID]
        jr = [r for r in rows if r[6] == JB1]
        ten_d = sum(r[3] for r in rows if r[6] not in (JB1, CID))
        print("   %-20s desk $%+8.0f | maxDD %6.0f (peak %s, trough %s; vs NEWBASE %+.0f) | vs NEWBASE dev %+.0f"
              " check %+.0f hold %+.0f | boot %.3f / hold %.3f" % (
                  nm, sum(r[3] for r in rows), dd, d0, d1, dd - ndd, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2],
                  boots[nm][0], boots[nm][1]))
        print("   %-20s JB-1 trades %d $%+.0f | F1 line trades %d, won %.1f%%, $%+.0f (longs $%+.0f, shorts $%+.0f;"
              " dev / check / hold %+.0f / %+.0f / %+.0f) | ten lines $%+.0f (vs NEWBASE's ten %+.0f)" % (
                  "", len(jr), sum(r[3] for r in jr), len(fr), b120.won(fr), sum(r[3] for r in fr),
                  sum(r[3] for r in fr if r[2] > 0), sum(r[3] for r in fr if r[2] < 0), *b112.per(fr), ten_d,
                  ten_d - ten_nb))
    print()
    print("(4) INFORMATION: desks 3 and 4 vs NOJB (same rule: beats NOJB in dev, check and hold AND maxDD <= NOJB's)")
    print("   NOJB: desk $%+.0f | maxDD %.0f | dev %+.0f check %+.0f hold %+.0f" % (jtot, jdd, *jp))
    for nm in ("NOJB+F1", "NOJB+F1-LONG-HALF"):
        rows = res[nm]
        p = b112.per(rows)
        dd = b108d.maxdd([r[3] for r in rows])
        ok = compare(rows, nj, jdd)
        diff = b108.daily(rows, dates) - njd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        print("   %-20s vs NOJB: desk %+.0f | maxDD %.0f (vs NOJB %+.0f) | dev %+.0f check %+.0f hold %+.0f | boot"
              " %.3f / hold %.3f | %s" % (nm, sum(r[3] for r in rows) - jtot, dd, dd - jdd, p[0] - jp[0],
                                         p[1] - jp[1], p[2] - jp[2], bs, bh, "PASS" if ok else "fail"))
    print()
    years = sorted({d.year for d in dates})
    print("(5) YEAR BY YEAR (desk vs NEWBASE; NEWBASE's JB-1 $; the F1 line's $; desk vs NOJB)")
    for nm in ("NOJB", "NOJB+F1", "NOJB+F1-LONG-HALF"):
        rows = res[nm]
        print("   %s" % nm)
        for y in years:
            yt = lambda rs: sum(r[3] for r in rs if r[0].year == y)
            fy = [r for r in rows if r[6] == CID and r[0].year == y]
            print("   %d  desk $%+8.0f | vs NEWBASE $%+7.0f | NEWBASE's JB-1 $%+7.0f | F1 line %3d trades $%+7.0f |"
                  " vs NOJB $%+7.0f" % (y, yt(rows), yt(rows) - yt(nb), yt(jb_nb), len(fy),
                                       sum(r[3] for r in fy), yt(rows) - yt(nj)))
    print()
    print("(6) WORST DRAWDOWN ANATOMY (peak to trough in entry order; each line's $ in the stretch, (trades))")
    print("   NEWBASE: maxDD %.0f, %s .. %s" % (ndd_, nd0, nd1))
    print("      lines: %s" % b131.fmt_lines(b131.by_line(nst, names)))
    for nm in ("NOJB", "NOJB+F1", "NOJB+F1-LONG-HALF"):
        dd, d0, d1, st = b131.stretch(res[nm])
        nbs = [r for r in nb if d0 <= r[0] <= d1]
        print("   %s: maxDD %.0f, %s .. %s; NEWBASE over the same dates $%+.0f (JB-1 in it $%+.0f)" % (
            nm, dd, d0, d1, sum(r[3] for r in nbs), sum(r[3] for r in nbs if r[6] == JB1)))
        print("      lines: %s" % b131.fmt_lines(b131.by_line(st, names)))
        nwin = [r for r in res[nm] if nd0 <= r[0] <= nd1]
        print("      over NEWBASE's worst dates (%s .. %s): desk $%+.0f (NEWBASE $%+.0f), F1 line $%+.0f" % (
            nd0, nd1, sum(r[3] for r in nwin), sum(r[3] for r in nb if nd0 <= r[0] <= nd1),
            sum(r[3] for r in nwin if r[6] == CID)))
    print()
    total_n = PROGRAMME_BEFORE + NEW_DESKS
    if passing:
        v = "passing: %s" % ", ".join("%s (boot %.3f%s)" % (
            n, boots[n][0], ", could be luck" if boots[n][0] < 0.90 else "") for n in passing)
    else:
        v = "no desk passes"
    print("(7) VERDICT (frozen rule, desks 2-4 vs NEWBASE): %s. Nothing is approved by this batch; JB-1 stays as it"
          " is unless Jose or Major decide." % v)
    print("   Multiple testing: these %d new desks raise the bounce programme to about %d tries (desk 2 also repeats"
          " batch 116's NOJB). A pass among about %d tries needs a full-sample bootstrap well above 0.99 (about"
          " 0.999, 0.05 / %d) to be taken seriously; a pass below that is treated as a likely lucky winner." % (
              NEW_DESKS, total_n, total_n, total_n))


if __name__ == "__main__":
    if os.environ.get("B133_SMOKE"):
        smoke()
    else:
        main()
