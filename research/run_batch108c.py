"""Batch 108c: AMENDMENT to batch 108 (the keeper's take-profit). One extra variant: +$350 take PER CARD.
Jose, 14 Dec 2026: "Try 350". Research only: no orders, no broker calls, nothing here changes trader-desk/, the
keeper, a card or a trigger. Batch 108 (research/run_batch108.py) and its amendment 108b (research/run_batch108b.py),
their rules, their code and their verdicts stand as they are and are not edited. This file is a separate, labelled
AMENDMENT, counted as an extra variant (batch 108 tested 5 variants against S200, 108b added P250; with P350 the
count is 7).
THIS AMENDMENT WAS WRITTEN AND COMMITTED BEFORE ANY P350 RESULT WAS COMPUTED OR LOOKED AT.

THE AMENDMENT (frozen here):
  ENGINE, DATA, DESK, GATE, LIMITS: exactly as batch 108, imported from run_batch108 (sim_desk, the LIVE gate, the
      desk-wide set of lines Card 2, Control, Mauricio v1, O1, Card 46C, Card 2 MP QQQ, O1 MP QQQ, Card 2 MP TQQQ,
      O1 MP TQQQ, Lag-1 all together in one account minute by minute, the $750 daily loss limit on new entries,
      the 4-loser rule, costs 1 cent a share a side, trade days 2016..2026 from batch 107's build_days).
  NEW VARIANT P350: +$350 take PER LINE (per card: each card on QQQ and each card on TQQQ is its own line). When a
      line's own open P&L reaches +$350 (take price = entry +/- $350 / shares) that line alone closes at that price
      (at the open if the open is beyond it). Everything else is exactly as P300 / P400 in batch 108: the $100-risk
      stop leg; below the take the per-line arm at +$200 (the line's P&L at its best price on its original shares
      >= +$200): stop to the tighter of the lock at +$100 (entry +/- $100 / shares, cents toward the entry) and
      0.5% behind the best price, set from the next minute and only ever tightened; the WANT lines' signal exits;
      the 15:54 flatten (Lag-1 market on close). Minute order as batch 108. Implemented as one more entry in
      run_batch108.MODES: {"shared": False, "take": 350.0, "half": False}.
  RE-RUN FOR THE TABLE: S200, P200, P300, P400, PNONE with batch 108's code unchanged and P250 with batch 108b's
      entry (P200T is not re-run). A CHECK line compares their n and total $ with trader/research/batch108_out.txt
      and trader/research/batch108b_out.txt (read at run time; a difference is printed as a FAILED CHECK).
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end, all in one run.
  PASS RULE (batch 108's, unchanged): P350 PASSES when its total $ is greater than S200's in EACH of dev, check and
      hold-out, AND its full-sample max drawdown (cumulative $ of the trades in entry order) is at most 1.25 x
      S200's. Batch 108's selection rule is applied to the enlarged set for information: among all passing variants
      the one with the highest hold-out total $. This amendment does not by itself change any live setting.
  BOOTSTRAP: the day-by-day $ difference (days without trades count 0) over every trade day, moving blocks of 20
      consecutive trade days, 1,000 draws, seed 108; a FRESH generator (seed 108) for every comparison, so every
      comparison uses the same draws. Printed: the share of draws whose summed difference is > 0 (full sample, the
      frozen figure) and, for information, hold-out days only. Comparisons: every variant vs S200 (a passing P350
      with a full-sample share under 0.90 is flagged "could be luck"); and, because the levels are close,
      P350 vs P300 and P350 vs P400 (share of draws with P350 ahead), full sample and hold-out, plus dev and check
      for information.
  REPORT: one table with S200, P200, P250, P300, P350, P400, PNONE (n, avg $, total $, max DD, DD x S200, dev /
      check / hold-out totals, beats d/c/h and PASS / fail, bootstrap vs S200 full and hold-out); P350 vs P300 and
      vs P400: difference per period and the bootstrap shares; per line totals (n / avg / total and per period) for
      P300, P350, P400; how trades end (take / trail / stop / flat 15:54 / signal / close) for every variant.
  Today's replay is not repeated (batch 108's replay had no line reach +$200).

Usage: python3 -I research/run_batch108c.py > trader/research/batch108c_out.txt
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import run_batch108 as b108  # noqa: E402
import run_batch108b as b108b  # noqa: E402,F401  (registers P250 in b108.MODES)

b107, b105, b106, b95, b88 = b108.b107, b108.b105, b108.b106, b108.b95, b108.b88
PERIODS, in_p, per_tot, daily = b108.PERIODS, b108.in_p, b108.per_tot, b108.daily
assert b108.MODES["P250"] == {"shared": False, "take": 250.0, "half": False}
b108.MODES["P350"] = {"shared": False, "take": 350.0, "half": False}
ORDER = ("S200", "P200", "P250", "P300", "P350", "P400", "PNONE")
OLD = {"batch108_out.txt": ("S200", "P200", "P300", "P400", "PNONE"),
       "batch108b_out.txt": ("S200", "P200", "P250", "P300", "P400", "PNONE")}
SEED = b108.SEED
OUTDIR = os.path.join(REPO, "trader", "research")
ENDS = ("take", "trail", "stop", "flat", "signal", "close")


def boot(diff):
    return b108.boot_share(diff, np.random.default_rng(SEED))


def check_old(res):
    for fn, olds in OLD.items():
        try:
            txt = open(os.path.join(OUTDIR, fn)).read()
        except OSError:
            print("CHECK vs %s: file not found, skipped" % fn)
            continue
        sec = txt.split("MAIN TABLE", 1)[-1]
        bad = []
        for v in olds:
            m = re.search(r"^\s+%s\s+(\d+)\s+[-+][\d.]+\s+([-+]\d+)" % v, sec, re.M)
            n, tot = len(res[v]), sum(r[3] for r in res[v])
            if not m or int(m.group(1)) != n or int(m.group(2)) != int(round(tot)):
                bad.append(v)
        print("CHECK vs %s (n and total $ of %s): %s" % (
            fn, ", ".join(olds), "all equal" if not bad else "FAILED CHECK for " + ", ".join(bad)))


def main():
    days = b88.load()
    print("Batch 108c (AMENDMENT to batch 108): +$350 take per card. Rules committed before the run.")
    sys.stdout.flush()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _ = b107.build_days(days)
    print("Trade days %d (%s..%s); TQQQ days %d" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"],
                                                    sum(1 for D in DAYS if D["TQ"] is not None)))
    gate = b107.Gates(lines, trend, v2).fn(b108.GATE)
    dcards = [c for c in b107.CARDS if c.get("desk", True)]
    res = {}
    for v in ORDER:
        res[v] = b108.sim_desk(dcards, gate, DAYS, v)
        sys.stdout.flush()
    check_old(res)
    print()

    dates = [D["d"] for D in DAYS]
    hold = np.array([in_p(d, PERIODS[2]) for d in dates])
    pmask = [np.array([in_p(d, p) for d in dates]) for p in PERIODS]
    dly = {v: daily(res[v], dates) for v in ORDER}
    print("DESK-WIDE, ALL LINES TOGETHER, gate LIVE, $750 daily loss limit (block stats per variant)")
    S = {}
    for v in ORDER:
        a, per = b105.block(v, res[v])
        S[v] = {"a": a, "tot": per_tot(res[v])}
    print()
    sb = S["S200"]
    print("MAIN TABLE (total $ per period; DD = full-sample max drawdown, trades in entry order; beats = total > S200 in"
          " dev / check / hold; boot = share of 1,000 block-bootstrap draws with the variant ahead of S200)")
    print("   %-6s %6s %8s %10s %8s %6s | %9s %9s %9s | %-11s %-4s | %6s %6s" % (
        "", "n", "avg $", "total $", "maxDD $", "DD x", "dev $", "check $", "hold $", "beats d/c/h", "", "boot",
        "boot-h"))
    passing = []
    for v in ORDER:
        s = S[v]
        ddx = s["a"]["dd"] / sb["a"]["dd"] if sb["a"]["dd"] else float("nan")
        head = "   %-6s %6d %+8.2f %+10.0f %8.0f %6.2f | %+9.0f %+9.0f %+9.0f" % (
            v, s["a"]["n"], s["a"]["avg"], s["a"]["total"], s["a"]["dd"], ddx, *s["tot"])
        if v == "S200":
            print(head + " | (baseline)")
            continue
        beats = [s["tot"][i] > sb["tot"][i] for i in range(3)]
        ok = all(beats) and s["a"]["dd"] <= b108.DD_MAX * sb["a"]["dd"]
        diff = dly[v] - dly["S200"]
        s.update(ok=ok, beats=beats, boot=boot(diff), booth=boot(diff[hold]))
        if ok:
            passing.append(v)
        print(head + " | %-11s %-4s | %6.3f %6.3f" % ("/".join("Y" if b else "n" for b in beats),
                                                     "PASS" if ok else "fail", s["boot"], s["booth"]))
    print()

    print("P350 vs THE NEIGHBOURS (difference P350 minus the other, $; boot = share of 1,000 block-bootstrap draws with"
          " P350 ahead)")
    print("   %-12s %9s %9s %9s %9s | %6s %6s %6s %6s" % ("", "full $", "dev $", "check $", "hold $", "boot", "b-dev",
                                                       "b-chk", "b-hold"))
    for o in ("P300", "P400", "S200", "P200", "P250", "PNONE"):
        diff = dly["P350"] - dly[o]
        d = [S["P350"]["a"]["total"] - S[o]["a"]["total"]] + [S["P350"]["tot"][i] - S[o]["tot"][i] for i in range(3)]
        bs = [boot(diff)] + [boot(diff[m]) for m in pmask]
        print("   P350 vs %-5s %+9.0f %+9.0f %+9.0f %+9.0f | %6.3f %6.3f %6.3f %6.3f%s" % (
            o, *d, *bs, "   (frozen comparisons)" if o in ("P300", "P400") else "   (information)"))
    print()

    print("HOW TRADES END (count and share of trades by the last exit; flat = the 15:54 flatten; close = Lag-1 market"
          " on close)")
    print("   %-6s %6s | %s" % ("", "n", " | ".join("%-13s" % k for k in ENDS)))
    for v in ORDER:
        c, _, n = b108.exit_mix(res[v])
        print("   %-6s %6d | %s" % (v, len(res[v]), " | ".join("%5d %5.1f%%  " % (c.get(k, 0), 100.0 * c.get(k, 0) / n)
                                                              for k in ENDS)))
    print()

    show = ("P300", "P350", "P400")
    print("PER LINE INSIDE THE JOINT RUN (n / avg $ / total $)")
    print("   %-16s %s | %-10s %-10s" % ("line", " | ".join("%-22s" % v for v in show), "350-300 $", "350-400 $"))
    for c in dcards:
        cells, tt = [], {}
        for v in show:
            xs = [r[3] for r in res[v] if r[6] == c["cid"]]
            tt[v] = sum(xs)
            cells.append("%5d %+6.2f %+9.0f" % (len(xs), sum(xs) / len(xs) if xs else 0.0, sum(xs)))
        print("   %-16s %s | %+10.0f %+10.0f" % (c["name"], " | ".join(cells), tt["P350"] - tt["P300"],
                                                 tt["P350"] - tt["P400"]))
    print("   per line per period (total $ dev / check / hold):")
    for c in dcards:
        cells = []
        for v in show:
            cells.append("%+6.0f %+6.0f %+6.0f" % tuple(per_tot([r for r in res[v] if r[6] == c["cid"]])))
        print("   %-16s %s" % (c["name"], " | ".join(cells)))
    print()

    s = S["P350"]
    why = ["%s %+.0f <= S200 %+.0f" % (p[0], s["tot"][i], sb["tot"][i]) for i, p in enumerate(PERIODS)
           if not s["beats"][i]]
    if s["a"]["dd"] > b108.DD_MAX * sb["a"]["dd"]:
        why.append("max DD %.0f > 1.25 x %.0f" % (s["a"]["dd"], sb["a"]["dd"]))
    print("VERDICT (frozen rule, P350 vs S200)")
    print("   P350   %s%s; bootstrap share ahead of S200 %.3f%s" % (
        "PASS" if s["ok"] else "FAIL", "" if s["ok"] else " (" + "; ".join(why) + ")", s["boot"],
        " (could be luck)" if s["ok"] and s["boot"] < b108.LUCK_FLAG else ""))
    if passing:
        best = max(passing, key=lambda v: S[v]["tot"][2])
        print("   INFORMATION, batch 108's selection rule on the enlarged set (P200T not re-run): highest hold-out total"
              " among the passing variants = %s (%s)" % (best, ", ".join("%s %+.0f" % (v, S[v]["tot"][2])
                                                                         for v in passing)))


if __name__ == "__main__":
    main()
