"""Batch 104b: AMENDMENT to batch 104 (the Watcher training ground). Research only: no orders, no broker calls,
nothing here changes trader-desk/, a card, a trigger or a running process. The original batch 104 protocol, its
code (research/run_batch104.py) and its locked-test verdict stand as they are: batch 104 FAILED its pre-registered
rule and that FAIL is not edited or hidden. This file is a separate, labelled AMENDMENT, counted as an extra variant
(one re-scoring of the same two chosen detectors on the same locked test with one changed measure).

WHY. Batch 104 failed only on part (b) of its PASS rule, the median lag, because the chosen detector also had to beat
the coin flip B2. Batch 104's lag (section 2(b)) counts a call that is ALREADY standing in the leg's direction at the
true pivot as lag 0. A coin flip that happens to point the right way at the pivot (about half the legs) therefore
scores lag 0 without having detected anything, while a sticky detector that was right on the previous leg cannot
score 0 by construction. That is a flaw in the lag definition, not a property of detection. This amendment fixes the
definition. It was written and committed BEFORE any score under the new definition was computed or looked at.

THE AMENDMENT (frozen here):
  DATA, TRUTH, SCORED DAYS, PERIODS, S, AGREEMENT, FALSE FLIPS: exactly as batch 104 (imported from run_batch104).
  NEW LAG per true leg (start pivot s, end pivot e, direction d): the first NEW call in the leg's direction made
      AFTER the pivot = the first minute j with s < j <= e at which the call changes to d (call(j) = d and
      call(j-1) != d) and then stays d for 5 minutes (minutes j..j+4 of the same session, or to the session end;
      this hold is unchanged from batch 104). lag = minute(j) - minute(s). A call already standing at the pivot does
      NOT count; it only counts once it has left d and come back to d after the pivot.
  MISSED: no such j up to e (counted as infinitely late in the median and the 75th percentile over ALL legs, as
      batch 104; an infinite median never beats).
  OLD LAG: batch 104's lag (2(b)) is reported next to the new one for every row.
  DETECTORS: the two detectors already chosen by batch 104 and written to trader/research/watcher_v_next.json, read
      from that file, NO re-selection:
        INT: CP hold [ZZC k 0.7 x R_INT] & [ST1 ATR 14 mult 3.0]
        DAY: CP hold [ST1 ATR 14 mult 3.0] & [BWG-ZZ k 0.5 x R_DAY b 0.25 G 5]
      (the script stops if the file names anything else).
  BASELINES: B0, B1, B2 (20 seeds 104..123), B3 exactly as batch 104.
  PASS (per level), on the LOCKED TEST 2024-01-01..2026-12-02 only:
      (1) the chosen detector's S is above B3's S AND above the maximum S over the 20 B2 seeds;
      (2) its NEW median lag (all legs) is below B3's NEW median lag AND below the NEW median lag of every one of
          the 20 B2 seeds (i.e. it beats the luckiest seed on lag too);
      (3) its false flips per day are not above B3's.
      All three must hold. Comparisons are strict. B0 and B1 are reported for information only (they are not part
      of this amendment's rule).
  REPORTED per level: S, new and old median lag, new and old 75th percentile, missed share (new), false flips per
  day, for the chosen detector, B3, B0, B1, B2 seed 104 and the B2 luckiest values over the 20 seeds (highest S,
  lowest new and old median lag), plus every seed's new median lag. A check line compares the re-computed old-lag
  numbers with those batch 104 wrote to watcher_v_next.json.
  Nothing is written to watcher_v_next.json; the live Watcher is unchanged.

Usage: python3 -I research/run_batch104b.py > trader/research/batch104b_out.txt
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch104 as b104  # noqa: E402

EXPECT = {"INT": "CP hold [ZZC k 0.7 x R_INT] & [ST1 ATR 14 mult 3.0]",
          "DAY": "CP hold [ST1 ATR 14 mult 3.0] & [BWG-ZZ k 0.5 x R_DAY b 0.25 G 5]"}


def new_lag(S, T, call):
    """Amended lag per leg: first change TO d strictly after the start pivot, held HOLD minutes, up to the end pivot."""
    call = np.asarray(call, np.int8)
    N = S.N
    held = np.ones(N, bool)
    for k in range(1, b104.HOLD):
        sh = np.zeros(N, bool)
        sh[:-k] = (call[k:] == call[:-k]) | (S.D[k:] != S.D[:-k])
        held &= sh
    prev = np.empty(N, np.int8)
    prev[0] = 0
    prev[1:] = call[:-1]
    lag = np.full(len(T.ls), np.inf)
    for dirn in (1, -1):
        sel = np.flatnonzero(T.ld == dirn)
        if not len(sel):
            continue
        pos = np.flatnonzero((call == dirn) & (prev != dirn) & held)
        if not len(pos):
            continue
        k = np.searchsorted(pos, T.ls[sel], side="right")          # strictly after the pivot
        j = pos[np.minimum(k, len(pos) - 1)]
        ok = (k < len(pos)) & (j <= T.le[sel])
        jj = np.where(ok, j, T.ls[sel])
        lag[sel] = np.where(ok, S.M[jj] - S.M[T.ls[sel]], np.inf)
    return lag


def score(Bd, call, p="TEST"):
    r = Bd.score(call, [p])[p]
    lg = new_lag(Bd.S, Bd.T, call)[Bd.lm[p]]
    det = lg[np.isfinite(lg)]
    r["nlag_med"] = b104.qt(lg, 0.5)
    r["nlag_p75"] = b104.qt(lg, 0.75)
    r["nlag_det_med"] = b104.qt(det, 0.5) if len(det) else float("nan")
    r["nmissed"] = 1.0 - len(det) / max(len(lg), 1)
    return r


def fl(x):
    return b104.fmt_lag(x)


def row(name, r):
    return ("   %-62s S %.4f | NEW lag med %5s p75 %5s (detected med %5s, missed %4.1f%%) | OLD lag med %5s p75 %5s |"
            " false flips/day %.2f" % (name, r["S"], fl(r["nlag_med"]), fl(r["nlag_p75"]), fl(r["nlag_det_med"]),
                                       100 * r["nmissed"], fl(r["lag_med"]), fl(r["lag_p75"]), r["ff"]))


def main():
    t0 = time.time()
    with open(b104.OUT_JSON) as f:
        vn = json.load(f)
    chosen = {}
    for lvl in ("INT", "DAY"):
        sp = vn["levels"][lvl]["spec"]
        nm = b104.sname(sp)
        if nm != EXPECT[lvl] or vn["levels"][lvl]["detector"] != EXPECT[lvl]:
            sys.exit("watcher_v_next.json %s names %r, not the frozen %r" % (lvl, nm, EXPECT[lvl]))
        chosen[lvl] = sp
    days = b104.b88.load()
    S = b104.Series([(d, days[d]) for d in sorted(days) if d <= b104.END])
    b104.log("series: %d minutes, %d scored days (%.0f s)" % (S.N, S.scored.sum(), time.time() - t0))
    cx = b104.Ctx(S)
    B, seeds, _ = b104.baselines()
    print("Batch 104b: AMENDMENT to batch 104 (lag counted from the first NEW call after the pivot). LOCKED TEST"
          " %s..%s, the two batch 104 chosen detectors (no re-selection) and the baselines. The batch 104 FAIL"
          " stands; this is a separate pre-registered amendment.\n" % b104.PERIODS["TEST"])
    summary = []
    for lvl, frac, dmin in b104.LEVELS:
        T = b104.Truth(S, frac, dmin)
        Bd = b104.Board(S, T, lvl)
        rc = score(Bd, cx.calls(chosen[lvl]))
        rb = {k: score(Bd, cx.calls(B[k])) for k in ("B0", "B1", "B2", "B3")}
        rs = [score(Bd, cx.calls(sp)) for sp in seeds]
        b104.log("level %s scored" % lvl)
        js = vn["levels"][lvl]
        chk = [("chosen", rc, js["locked_test"])] + [(k, rb[k], js["baselines_test"][k]) for k in rb]
        bad = []
        for nm, r, old in chk:
            for f in ("S", "lag_med", "lag_p75", "ff"):
                ov = float(old[f])
                if not (r[f] == ov or abs(r[f] - ov) < 1e-9):
                    bad.append("%s %s" % (nm, f))
        print("=" * 30 + " LEVEL %s (truth R = %.2f x ADR20, legs >= %d min; %d legs, %d days) " % (
            lvl, frac, dmin, rc["n_legs"], rc["n_days"]) + "=" * 30)
        print("   check vs batch 104 (S, old lag med/p75, false flips): %s" % (
            "identical" if not bad else "DIFFERENT: " + ", ".join(bad)))
        print(row("CHOSEN " + b104.sname(chosen[lvl]), rc))
        for k in ("B3", "B0", "B1", "B2"):
            print(row(b104.sname(B[k]), rb[k]))
        sS = np.array([r["S"] for r in rs])
        sN = np.array([r["nlag_med"] for r in rs])
        sO = np.array([r["lag_med"] for r in rs])
        sN75 = np.array([r["nlag_p75"] for r in rs])
        sO75 = np.array([r["lag_p75"] for r in rs])
        ffm = min(r["ff"] for r in rs)
        print("   %-62s S %.4f | NEW lag med %5s p75 %5s | OLD lag med %5s p75 %5s | false flips/day %.2f" % (
            "B2 LUCKIEST of %d seeds (max S, min lag, each on its own)" % b104.N_SEEDS, sS.max(), fl(sN.min()),
            fl(sN75.min()), fl(sO.min()), fl(sO75.min()), ffm))
        print("   B2 per seed (104..123) NEW median lag: %s" % ", ".join(fl(x) for x in sN))
        print("   B2 per seed (104..123) OLD median lag: %s" % ", ".join(fl(x) for x in sO))
        print("   B2 per seed S: min %.4f median %.4f max %.4f" % (sS.min(), np.median(sS), sS.max()))
        b3 = rb["B3"]
        c1 = rc["S"] > b3["S"] and rc["S"] > sS.max()
        c2 = bool(np.isfinite(rc["nlag_med"]) and rc["nlag_med"] < b3["nlag_med"] and rc["nlag_med"] < sN.min())
        c3 = rc["ff"] <= b3["ff"]
        ok = c1 and c2 and c3
        print("   PASS 104b: (1) S above B3 and the B2 max %s (%.4f vs B3 %.4f, B2 max %.4f); (2) NEW median lag below"
              " B3 and every B2 seed %s (%s vs B3 %s, best seed %s); (3) false flips/day not above B3 %s (%.2f vs"
              " %.2f) -> %s\n" % (
                  "yes" if c1 else "NO", rc["S"], b3["S"], sS.max(), "yes" if c2 else "NO", fl(rc["nlag_med"]),
                  fl(b3["nlag_med"]), fl(sN.min()), "yes" if c3 else "NO", rc["ff"], b3["ff"],
                  "PASS" if ok else "FAIL"))
        summary.append("%s: %s | S %.4f (B3 %.4f, B2 max %.4f) | NEW median lag %s (B3 %s, best B2 seed %s) |"
                       " OLD median lag %s | false flips/day %.2f (B3 %.2f) | %s" % (
                           lvl, b104.sname(chosen[lvl]), rc["S"], b3["S"], sS.max(), fl(rc["nlag_med"]),
                           fl(b3["nlag_med"]), fl(sN.min()), fl(rc["lag_med"]), rc["ff"], b3["ff"],
                           "PASS" if ok else "FAIL"))
        sys.stdout.flush()
    print("SUMMARY (batch 104b amendment; the batch 104 verdict FAIL / FAIL is unchanged)")
    for s in summary:
        print(s)
    b104.log("done in %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
