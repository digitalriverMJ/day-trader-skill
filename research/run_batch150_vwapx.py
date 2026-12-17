"""Batch 150: VWAP CROSSES IN THE FIRST 90 MINUTES AS A DAY-TYPE READ, from 11:00.
The trader, Thu 17 Dec 2026: on Wed 16 Dec QQQ chopped around its session VWAP (he counted 8 crosses in the first 90
minutes) and the live desk lost; on Thu 17 Dec it trended (0 crosses) and the desk made money.
QUESTION: is "how many times QQQ's 1-minute close crossed session VWAP between 09:30 and 11:00" a usable day-type read
that the desk should act on from 11:00 (no new entries on a choppy-looking morning)?
Research only: no orders, no broker calls, no change to trader-desk/ (desk.py, trail_watch.py), a card file, a live
runner or a scheduled task. EVERYTHING BELOW WAS WRITTEN AND COMMITTED BEFORE THE FIRST FULL RUN. Before the commit the
code was only run with B150_SMOKE=1 (crash check, counts only, no $). Any later change is added below as a labelled
AMENDMENT, committed before a re-run. Every variant is registered in trader-desk/trial_ledger.py (family batch150)
before the first full run.

ENGINE, DATA, DESK, GATE, PERIODS, COSTS, FILL RULES: exactly batch 149's (research/run_batch149_take.py), imported:
  batch 139's G4BASE desk (run_batch144_lock.prepare: cached QQQ 1-minute bars, trade days 2016-04-01..2026-12-10,
  TQQQ bars aligned to the QQQ minutes; the ten desk lines + JB-1; gate run_batch139.arm_gate(..., "G4BASE", {JB1}, {})).
  Engine = batch 108's sim_desk with batch 131's replacements, batch 144's step hooks (no step used) and batch 149's
  account-take hooks (no account take used), plus the entry block below. $100 risk at each line's own stop, take +$100
  per line (mode P100), the keeper's +$200 arm / lock +$100 / 0.5% trail, the $750 daily loss limit on new entries,
  flat at the open of the 15:54 minute, 1 cent a share a side.
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

THE READ (fixed here; not changed after registering):
  N90 = the number of times QQQ's 1-minute close changes side of the running session VWAP over the bars 09:30 to 10:59
  inclusive (minute of day 570..659), on the engine's own QQQ bars (D["B"], the same 1-minute data batch 149 uses).
  Running session VWAP at bar i = sum over bars 0..i of the day of (H + L + C) / 3 x volume, divided by the summed
  volume (the desk's desk_index.vwap_line; the bar's close if the summed volume is 0). Side of bar i = +1 if
  close > VWAP(i), -1 if close < VWAP(i), 0 if equal; a 0 keeps the previous side; a cross = a bar whose non-zero side
  differs from the last non-zero side before it. Missing minutes are simply absent (no fill-in). N90 is known only at
  11:00, so a rule acts only on entries at or after 11:00.

REFERENCE: REF = the batch 149 TP100 desk exactly as live (take +$100 per line, $100 risk, G4BASE). Every variant is
  judged against REF.

VARIANTS (exactly these six; every number fixed here, no tuning):
  ALL_K4, ALL_K6, ALL_K8   on days with N90 >= K (4, 6, 8), no new entry at or after 11:00 on ANY line.
  JB1_K4, JB1_K6, JB1_K8   the same, JB-1 only; the other lines unchanged.
  "No new entry at or after 11:00" = the engine's entry attempt is refused when the entry minute (the QQQ bar the
  engine enters on, D["B"][entry index]["m"]) is >= 660 (11:00), checked after the $750 limit and before the entry
  price, the gate and the line's own sizing. Open trades are managed as normal (stop, take, keeper, signal exit, 15:54
  flatten); a signal exit still closes the line but its same-minute re-entry is refused. Days with N90 < K are
  untouched. Nothing else changes.

PASS RULE (batch 149's frozen rule, copied exactly, all four needed, each vs REF on the same desk):
  (1) the desk total $ beats REF's in EACH of dev, check and hold-out;
  (2) LUCK: moving block bootstrap of the day-by-day desk difference vs REF (blocks of 20 trade days, 1,000 draws,
      run_batch108.boot_share, seed 150, one generator drawn in the variant order above, full sample then hold-out per
      variant): the full-sample share >= 0.95;
  (3) COSTS: with the cost doubled (2 cents a share a side) for every run, the variant's desk total is > 0 AND above
      REF's desk total at the same doubled cost (full sample);
  (4) per line: the per-line table is printed for every variant (the rule is on the desk).
  Reported, not part of the rule: max drawdown (desk trades in entry order, run_batch108d.maxdd), trades, won %, exit
  mix, blocked days and trades.
REPRODUCTION CHECKS (printed first; FAILED CHECK and stop if any fails): (a) this engine's REF equals batch 149's
  engine (run_batch149_take.run_job(("TP100", 1))) trade for trade ($ within 1e-6); (b) REF equals batch 149's TP100
  row in trader/research/batch149_out.txt (trades equal; total, max DD, dev, check, hold each within $1), which is
  20,742 trades and +46,534. The reference figures are read from that file (outside git); none is written here.
REPORTED: (0) checks; (1) N90 distribution over all trade days (count and share per value 0..12, 13+; per period;
  share of days >= 4 / 6 / 8); (2) INFORMATION, no pass / fail: REF's P&L split by N90 bucket (0-1, 2-3, 4-5, 6-7,
  8+) for entries before 11:00 and at / after 11:00: desk, per line, and desk at / after 11:00 per period;
  (3) desk table vs REF: trades, won %, total, max DD, dev / check / hold, bootstrap full / hold, 2x-cost total and
  margin over REF, PASS / FAIL with the failing criteria; differences vs REF, 2x-cost per period, exit mix, blocked
  days; (4) per line: n, won %, $, dev / check / hold, change vs REF, per variant; (5) verdict.
  Daily desk $ per variant (1 cent) are written to trader/research/batch150_daily/<name>.json ({date: $}) for
  trial_ledger.py result.
A PASS is evidence only ("passes the test"): nothing is approved here; a rule goes live only if the trader or the
reviewer decide and change the cards.

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch150_vwapx.py > trader/research/batch150_out.txt
       B150_SMOKE=1 RESEARCH_DATA=<data dir> python3 -I research/run_batch150_vwapx.py   (crash check, counts only)
       B150_PROCS=<n> sets the worker count (default 4).

AMENDMENTS: none.
"""
import datetime as dt
import inspect
import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch149_take as b149  # noqa: E402

b144 = b149.b144
b108, b108d, b112, b105, b123, b131, b133, b107 = (b144.b108, b144.b108d, b144.b112, b144.b105, b144.b123, b144.b131,
                                                    b144.b133, b144.b107)
PERIODS = b108.PERIODS
PNAMES = ("dev", "check", "hold")
SEED = 150
BOOT_MIN = 0.95
OUT = b144.OUT
B149_OUT = os.path.join(OUT, "batch149_out.txt")
DAILY_DIR = os.path.join(OUT, "batch150_daily")
JB1 = b144.JB1
REF = "REF"
TESTED = ("ALL_K4", "ALL_K6", "ALL_K8", "JB1_K4", "JB1_K6", "JB1_K8")
ORDER = (REF,) + TESTED
# variant -> (K or None, lines blocked: None = all lines)
CONF = {REF: (None, None), "ALL_K4": (4, None), "ALL_K6": (6, None), "ALL_K8": (8, None),
        "JB1_K4": (4, {JB1}), "JB1_K6": (6, {JB1}), "JB1_K8": (8, {JB1})}
T11 = 660
BUCKETS = (("0-1", 0, 1), ("2-3", 2, 3), ("4-5", 4, 5), ("6-7", 6, 7), ("8+", 8, 10 ** 6))
LABELS = ("take", "trail", "stop", "flat", "signal", "close", "time", "open (marked)")
SHORT = b144.SHORT


# ---------------------------------------------------------------- the read

def n90(bars):
    """VWAP side changes of the 1-minute close over 09:30..10:59 (see the docstring)."""
    pv = vv = 0.0
    last = 0
    n = 0
    for b in bars:
        if b["m"] >= T11:
            break
        pv += (b["h"] + b["l"] + b["c"]) / 3.0 * b["v"]
        vv += b["v"]
        vw = pv / vv if vv else b["c"]
        s = 1 if b["c"] > vw else (-1 if b["c"] < vw else 0)
        if s == 0:
            continue
        if last and s != last:
            n += 1
        last = s
    return n


# ---------------------------------------------------------------- the engine (batch 149's, plus the entry block)

BLOCK_REPS = [
    ('            D["_istop"] = istop\n',
     '            if BLK is not None and D["d"] in BLK[0] and (BLK[1] is None or c["cid"] in BLK[1]) \\\n'
     '                    and D["B"][jj]["m"] >= BLK_T:\n'
     '                return\n'
     '            D["_istop"] = istop\n'),
]


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    for old, new in b144.B131_REPS + b144.STEP_REPS + b149.ACCT_REPS + BLOCK_REPS:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk150(")
    ns = dict(vars(b108))
    ns["entry_px"] = b131.entry_px131
    ns["STEP"] = None
    ns["ACCT"] = None
    ns["ACCT_STOPDAY"] = False
    ns["DMAX"] = {}
    ns["BLK"] = None
    ns["BLK_T"] = T11
    ns["MODES"] = dict(ns["MODES"], P100={"shared": False, "take": 100.0, "half": False})
    exec(compile(src, "<sim_desk150>", "exec"), ns)
    return ns


NS = _build_engine()
N90 = {}


def blocked_days(k):
    return frozenset(d for d, x in N90.items() if x >= k)


def run_job(job):
    """job = (variant, cost multiple) or ("CHECK149", 1). Runs in a forked worker on batch 144's STATE."""
    v, mult = job
    S = b144.STATE
    if v == "CHECK149":
        return job, b149.run_job(("TP100", 1))[1][0]
    k, cids = CONF[v]
    NS["COST"] = b107.COST * mult
    NS["ACCT"] = None
    NS["ACCT_STOPDAY"] = False
    NS["DMAX"] = {}
    NS["BLK"] = None if k is None else (blocked_days(k), cids)
    rows = NS["sim_desk150"](S["cards"], S["gate"], S["DAYS"], "P100")
    return job, rows


def run_all(jobs, procs):
    if procs <= 1:
        return dict(run_job(j) for j in jobs)
    ctx = b144.mp.get_context("fork")
    with ctx.Pool(procs) as pool:
        return dict(pool.imap_unordered(run_job, jobs))


# ---------------------------------------------------------------- reporting

tot, won, of = b144.tot, b144.won, b144.of


def mix(rows):
    c = Counter(r[5] for r in rows)
    n = len(rows) or 1
    return " ".join("%s %d (%.1f%%)" % (k, c[k], 100.0 * c[k] / n) for k in LABELS if c[k])


def bucket(x):
    for name, lo, hi in BUCKETS:
        if lo <= x <= hi:
            return name
    return None


def entry_min(r, DD):
    """Minute of day of the trade's entry bar (row key = (cid, d, entry index, side))."""
    return DD[r[0]]["B"][r[4][2]]["m"]


def pidx(d):
    for i, p in enumerate(PERIODS):
        if b105.in_p(d, p):
            return i
    return None


def report_n90(dates):
    print("(1) N90 DISTRIBUTION (QQQ 1-minute close vs running session VWAP, side changes 09:30..10:59), trade days %d"
          % len(dates))
    xs = [N90[d] for d in dates]
    c = Counter(min(x, 13) for x in xs)
    print("   " + "  ".join("%s:%d (%.1f%%)" % ("13+" if v == 13 else str(v), c[v], 100.0 * c[v] / len(xs))
                            for v in range(14) if c[v]))
    print("   mean %.2f, median %.1f, max %d" % (np.mean(xs), np.median(xs), max(xs)))
    for k in (4, 6, 8):
        print("   days with N90 >= %d: %4d (%.1f%%)  | per period: %s" % (
            k, sum(1 for x in xs if x >= k), 100.0 * sum(1 for x in xs if x >= k) / len(xs),
            "  ".join("%s %d/%d (%.1f%%)" % (PNAMES[i], sum(1 for d in dates if pidx(d) == i and N90[d] >= k),
                                              sum(1 for d in dates if pidx(d) == i),
                                              100.0 * sum(1 for d in dates if pidx(d) == i and N90[d] >= k)
                                              / max(1, sum(1 for d in dates if pidx(d) == i)))
                      for i in range(3))))
    bc = Counter(bucket(x) for x in xs)
    print("   buckets: " + "  ".join("%s %d (%.1f%%)" % (b[0], bc[b[0]], 100.0 * bc[b[0]] / len(xs)) for b in BUCKETS))
    print()


def report_buckets(ref, cards, DD, dates):
    print("(2) INFORMATION (no pass / fail): REF's P&L by N90 bucket, entries BEFORE 11:00 vs AT / AFTER 11:00"
          " (n trades, $, $ per day of the bucket)")
    nd = Counter(bucket(N90[d]) for d in dates)

    def line(name, rows):
        parts = []
        for bname, _lo, _hi in BUCKETS:
            pre = [r for r in rows if bucket(N90[r[0]]) == bname and entry_min(r, DD) < T11]
            post = [r for r in rows if bucket(N90[r[0]]) == bname and entry_min(r, DD) >= T11]
            parts.append("%-3s pre n%5d $%+8.0f ($%+5.1f/d) | post n%5d $%+8.0f ($%+5.1f/d)" % (
                bname, len(pre), tot(pre), tot(pre) / max(1, nd[bname]), len(post), tot(post),
                tot(post) / max(1, nd[bname])))
        print("   %-7s %s" % (name, ("\n   %-7s " % "").join(parts)))

    line("DESK", ref)
    for c in cards:
        line(SHORT.get(c["cid"], c["cid"]), of(ref, c["cid"]))
    print("   DESK at / after 11:00 by period (n, $) per bucket:")
    for i in range(3):
        parts = []
        for bname, _lo, _hi in BUCKETS:
            post = [r for r in ref if pidx(r[0]) == i and bucket(N90[r[0]]) == bname and entry_min(r, DD) >= T11]
            parts.append("%s n%5d $%+8.0f" % (bname, len(post), tot(post)))
        print("   %-6s %s" % (PNAMES[i], " | ".join(parts)))
    print("   DESK at / after 11:00 on days N90 >= 6, per period: %s" % "  ".join(
        "%s $%+.0f" % (PNAMES[i], tot([r for r in ref if pidx(r[0]) == i and N90[r[0]] >= 6
                                       and entry_min(r, DD) >= T11])) for i in range(3)))
    print()


def write_daily(name, rows, dates):
    os.makedirs(DAILY_DIR, exist_ok=True)
    a = b108.daily(rows, dates)
    with open(os.path.join(DAILY_DIR, name + ".json"), "w") as f:
        json.dump({d.isoformat(): round(float(x), 6) for d, x in zip(dates, a)}, f)


def report(DAYS, cards, res):
    dates = [D["d"] for D in DAYS]
    DD = {D["d"]: D for D in DAYS}
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    R = res
    ref, ref2 = R[(REF, 1)], R[(REF, 2)]
    rp, rt, rt2 = b112.per(ref), tot(ref), tot(ref2)
    rd = b108.daily(ref, dates)
    rdd = b108d.maxdd([r[3] for r in ref])
    for v in ORDER:
        write_daily(v, R[(v, 1)], dates)

    report_n90(dates)
    report_buckets(ref, cards, DD, dates)

    print("(3) DESK TABLE vs REF (TP100, the live rule; 1 cent a side; 2x = 2 cents a side, every run)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s | %10s %9s | failing" % (
        "desk", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold", "2x total",
        "2x vs ref"))
    print(b123.row(REF, ref)[2] + " ref   |             | %+10.0f %9s |" % (rt2, ""))
    summ = []
    for v in TESTED:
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
            fails.append("2x below REF")
        ok = not fails
        print(head + " %-5s | %5.3f %5.3f | %+10.0f %+9.0f | %s" % ("PASS" if ok else "FAIL", bs, bh, t2, t2 - rt2,
                                                                  ", ".join(fails) or "-"))
        summ.append((v, ok, fails, p, dd, tot(rows), bs, bh, t2))
    print()
    print("   differences vs REF:")
    for v, ok, fails, p, dd, t, bs, bh, t2 in summ:
        print("   %-8s desk %+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | maxDD %+7.0f | 2x %+8.0f | %s" % (
            v, t - rt, p[0] - rp[0], p[1] - rp[1], p[2] - rp[2], dd - rdd, t2 - rt2, "PASS" if ok else "FAIL"))
    print("   2x-cost desk per period (dev / check / hold):")
    for v in ORDER:
        p2 = b112.per(R[(v, 2)])
        print("   %-8s %+9.0f %+9.0f %+9.0f | total %+9.0f" % (v, p2[0], p2[1], p2[2], tot(R[(v, 2)])))
    print("   exit mix (share of trades by last exit):")
    for v in ORDER:
        print("   %-8s %s" % (v, mix(R[(v, 1)])))
    print("   blocked days and trades removed vs REF (1 cent):")
    for v in TESTED:
        k, cids = CONF[v]
        bd = blocked_days(k)
        print("   %-8s days N90 >= %d: %4d (%.1f%%) | trades %6d vs REF %6d (%+d)" % (
            v, k, len(bd), 100.0 * len(bd) / len(dates), len(R[(v, 1)]), len(ref), len(R[(v, 1)]) - len(ref)))
    print()

    print("(4) PER LINE INSIDE THE DESK (n, won %, $, dev / check / hold; change vs REF)")
    for c in cards:
        cid = c["cid"]
        a = of(ref, cid)
        pa = b112.per(a)
        print("   %-7s %-8s n %5d won %5.1f%% $%+8.0f | dev %+8.0f check %+8.0f hold %+8.0f" % (
            SHORT.get(cid, cid), REF, len(a), won(a), tot(a), pa[0], pa[1], pa[2]))
        for v in TESTED:
            b = of(R[(v, 1)], cid)
            pb = b112.per(b)
            print("   %-7s %-8s n %5d won %5.1f%% $%+8.0f | dev %+8.0f check %+8.0f hold %+8.0f | change $%+7.0f"
                  " (%+6.0f %+6.0f %+6.0f)" % ("", v, len(b), won(b), tot(b), pb[0], pb[1], pb[2], tot(b) - tot(a),
                                              pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]))
    print()
    passing = [s[0] for s in summ if s[1]]
    print("(5) VERDICT (frozen rule, %d variants vs REF): %s" % (
        len(summ), ("PASS: " + ", ".join(passing)) if passing else "no variant passes the test"))
    for v, ok, fails, p, dd, t, bs, bh, t2 in summ:
        print("   %-8s %s%s" % (v, "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(fails) + ")"))
    print("   Nothing is approved by this batch; a rule goes live only if the trader or the reviewer decide.")
    print("   Daily desk $ per variant: %s/<name>.json" % DAILY_DIR)


def main(smoke=False):
    procs = int(os.environ.get("B150_PROCS", "4"))
    if smoke:
        lo, hi = (dt.date(2025, 1, 2), dt.date(2025, 2, 28)) if smoke == "late" else (dt.date(2016, 4, 1),
                                                                                      dt.date(2016, 6, 30))
        DAYS, cards = b144.prepare(lo, hi)
    else:
        DAYS, cards = b144.prepare()
    for D in DAYS:
        N90[D["d"]] = n90(D["B"])
    print("Batch 150: N90 (QQQ close vs session VWAP side changes 09:30..10:59) as a day-type read; ALL_K4/6/8 and"
          " JB1_K4/6/8 (no new entries at or after 11:00 when N90 >= K) vs REF (TP100, the live desk) on G4BASE."
          " Trade days %d (%s..%s). Rules committed before the run. Seed %d." % (
              len(DAYS), DAYS[0]["d"], DAYS[-1]["d"], SEED))
    sys.stdout.flush()
    jobs = [("CHECK149", 1)] + [(v, m) for m in (1, 2) for v in ORDER]
    res = run_all(jobs, procs)
    if smoke:
        print("SMOKE (counts only): lines %s" % ", ".join(SHORT.get(c["cid"], c["cid"]) for c in cards))
        print("   N90 values: %s" % dict(sorted(Counter(N90.values()).items())))
        for j in jobs:
            rows = res[j]
            print("   %-8s x%d trades %d exits %s" % (j[0], j[1], len(rows), dict(Counter(r[5] for r in rows))))
        return
    a = sorted((r[0], r[1], r[2], round(r[3], 6), r[4], r[5]) for r in res[("CHECK149", 1)])
    b = sorted((r[0], r[1], r[2], round(r[3], 6), r[4], r[5]) for r in res[(REF, 1)])
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    ok1 = nd == 0
    print("(0a) CHECK engine REF vs batch 149's engine TP100: %d vs %d trades, %d differ -> %s" % (
        len(b), len(a), nd, "same" if ok1 else "FAILED CHECK"))
    ref = b133.ref_row(B149_OUT, "TP100")
    ok2, txt = b131.same_as(ref, res[(REF, 1)])
    print("(0b) CHECK REF vs batch 149's TP100 row %s: %s -> %s" % (ref, txt, "same" if ok2 else "FAILED CHECK"))
    if not (ok1 and ok2):
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    print()
    report(DAYS, cards, res)


if __name__ == "__main__":
    if os.environ.get("B150_SMOKE"):
        main(smoke=os.environ.get("B150_SMOKE"))
    else:
        main()
