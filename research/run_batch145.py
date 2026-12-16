"""Batch 145: THE +$200 A DAY STUDY OF THE LIVE DESK. Pre-registration: research/batch145_prereg.md (committed before
this code ran). Jose, Wed 16 Dec 2026 ~14:07 ET: "The test is we need to be banking $200 a day ... start perfecting the
strategy we have now mathematically, start adjusting and see what works."
Research only: no orders, no broker calls, no downloads (cached data only), no change to trader-desk/, research/jb1_bb.py,
research/free_shadow_live.py, a card or a scheduled task. Results go to trader/research/ (outside git).

Engine: batch 144's (run_batch144_lock: batch 108's sim_desk with batch 131's replacements and the step hook, here with
no step), rebuilt from the same source with two more replacements: (1) BANKSTOP, no new entry once the day's realised
desk P&L reaches it (variant d); (2) every trade row also carries its exit minute index and symbol (check e).
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_batch145.py > trader/research/batch145_out.txt
       B145_SMOKE=1 ... (crash check on a few months, counts only)
"""
import datetime as dt
import inspect
import multiprocessing as mp
import os
import re
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch144_lock as b144  # noqa: E402

b139, b137, b131, b108, b107, b105, b115 = b144.b139, b144.b137, b144.b131, b144.b108, b144.b107, b144.b105, b144.b131.b115
b108d, b116 = b144.b108d, b144.b131.b116
JB1 = b144.JB1
SHORT = b144.SHORT
SEED = 145
OUT = b144.OUT
B144_OUT = os.path.join(OUT, "batch144_out.txt")
IS_P = (dt.date(2016, 1, 1), dt.date(2022, 12, 31))
OOS_P = (dt.date(2023, 1, 1), dt.date(2099, 1, 1))
TAKES = (100.0, 200.0, 400.0, None)
TNAME = {100.0: "+100", 200.0: "+200", 400.0: "+400", None: "none"}
GOAL = 200.0

BANK_REPS = [
    ('            if max(0.0, -realised) + RISK > DAY_LIMIT:\n                return\n',
     '            if max(0.0, -realised) + RISK > DAY_LIMIT:\n                return\n'
     '            if BANKSTOP is not None and realised >= BANKSTOP - 1e-9:\n                return\n'),
    ('                         l["halfdone"], s * (l["best"] - l["P"]) * l["q0"]))',
     '                         l["halfdone"], s * (l["best"] - l["P"]) * l["q0"], jj, l["c"]["sym"]))'),
]


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    for old, new in b144.B131_REPS + b144.STEP_REPS + BANK_REPS:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk145(")
    ns = dict(vars(b108))
    ns["entry_px"] = b131.entry_px131
    ns["STEP"] = None
    ns["BANKSTOP"] = None
    ns["MODES"] = dict(ns["MODES"], P100={"shared": False, "take": 100.0, "half": False})
    exec(compile(src, "<sim_desk145>", "exec"), ns)
    return ns


NS = _build_engine()
STATE = {}


def make_cards(spec):
    """spec: tuple of (cid, take) in desk order; take is a number or None (no take)."""
    by = {c["cid"]: c for c in STATE["cards"]}
    out = []
    for cid, tk in spec:
        c = dict(by[cid])
        c["take"] = tk
        out.append(c)
    return out


def make_gate(g):
    """g: 'live' | 'off' | 'b144' | ('off_for', frozenset of cids)."""
    if g == "live":
        return STATE["live"]
    if g == "b144":
        return STATE["g144"]
    if g == "off":
        return lambda card, D, E, side: True
    off = g[1]
    live = STATE["live"]
    return lambda card, D, E, side: True if card["cid"] in off else live(card, D, E, side)


def run_job(job):
    """job = (name, mult, spec, gate, bankstop)."""
    name, mult, spec, g, bank = job
    NS["COST"] = b107.COST * mult
    NS["STEP"] = None
    NS["BANKSTOP"] = bank
    rows = NS["sim_desk145"](make_cards(spec), make_gate(g), STATE["DAYS"], "P100")
    return (name, mult), rows


def run_all(jobs, procs):
    if procs <= 1:
        return dict(run_job(j) for j in jobs)
    ctx = mp.get_context("fork")
    with ctx.Pool(procs) as pool:
        return dict(pool.imap_unordered(run_job, jobs))


def prepare(lo=None, hi=None):
    DAYS, cards, ngate, G, trend, DR = b137.prepare(lo, hi)
    rt = b137.RT(trend, DR)
    base = b115.live_gate(G)
    STATE.update(DAYS=DAYS, cards=cards,
                 live=b139.arm_gate(base, rt, "LIVE145", {JB1}, set()),
                 g144=b139.arm_gate(ngate, rt, "G4BASE145", {JB1}, set()))
    return DAYS, cards


# ---------------------------------------------------------------- measures

def tot(rows):
    return sum(r[3] for r in rows)


def in_(d, p):
    return p[0] <= d <= p[1]


def maxdd_arr(a):
    cum = np.cumsum(a)
    peak = np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]
    return float(np.max(peak - cum)) if len(a) else 0.0


def measures(rows, dates, mask):
    a = b108.daily(rows, dates)[mask]
    nd = int(mask.sum())
    sel = set(np.array(dates)[mask])
    n = sum(1 for r in rows if r[0] in sel)
    return {"mean": float(a.mean()) if nd else 0.0, "ge": float((a >= GOAL - 1e-9).mean()) if nd else 0.0,
            "le": float((a <= -GOAL + 1e-9).mean()) if nd else 0.0, "worst": float(a.min()) if nd else 0.0,
            "dd": maxdd_arr(a), "tpd": n / (nd or 1), "tot": float(a.sum()), "nd": nd,
            "med": float(np.median(a)) if nd else 0.0, "tdays": float((a != 0).mean()) if nd else 0.0}


HDR = ("%-26s %-4s | %8s %8s %7s %7s %8s %8s %6s %9s" % ("", "", "$/day", "median", ">=+200", "<=-200", "worst",
                                                         "maxDD", "tr/day", "total $"))


def mline(name, tag, m):
    return "%-26s %-4s | %+8.2f %+8.2f %6.1f%% %6.1f%% %+8.0f %8.0f %6.2f %+9.0f" % (
        name, tag, m["mean"], m["med"], 100 * m["ge"], 100 * m["le"], m["worst"], m["dd"], m["tpd"], m["tot"])


def block(name, r1, r2, dates, masks):
    for tag, mk in (("FULL", masks["full"]), ("IS", masks["is"]), ("OOS", masks["oos"])):
        print(mline(name, tag, measures(r1, dates, mk)))
        print(mline("", tag + "2x", measures(r2, dates, mk)))


def opposite_overlaps(rows):
    """Trades open at the same minute as another line's trade on the other side of the same symbol."""
    by = defaultdict(list)
    for r in rows:
        by[(r[0], r[10])].append((r[4][2], r[9], r[2], r[6]))
    hit, pairs, days = set(), 0, set()
    for (d, sym), xs in by.items():
        for i in range(len(xs)):
            for k in range(i + 1, len(xs)):
                e1, x1, s1, c1 = xs[i]
                e2, x2, s2, c2 = xs[k]
                if s1 != s2 and c1 != c2 and e1 < x2 and e2 < x1:
                    pairs += 1
                    hit.add((d, sym, i))
                    hit.add((d, sym, k))
                    days.add(d)
    return len(hit), pairs, len(days)


def ref_tp100():
    try:
        txt = open(B144_OUT).read()
    except OSError:
        return None
    m = re.search(r"^TP100\s+(\d+)\s+[\d.]+\s+([+-]\d+)\s+(\d+)\s+\|", txt, re.M)
    return None if not m else (int(m.group(1)), float(m.group(2)), float(m.group(3)))


def line_is(rows, cid, dates_is):
    return sum(r[3] for r in rows if r[6] == cid and in_(r[0], IS_P))


def has_is(rows, cid):
    return any(r[6] == cid and in_(r[0], IS_P) for r in rows)


# ---------------------------------------------------------------- main

def main(smoke=False):
    procs = int(os.environ.get("B145_PROCS", "3"))
    if smoke:
        DAYS, cards = prepare(dt.date(2022, 10, 1), dt.date(2023, 2, 28))
    else:
        DAYS, cards = prepare()
    cids = [c["cid"] for c in cards]
    dates = [D["d"] for D in DAYS]
    masks = {"full": np.ones(len(dates), bool), "is": np.array([in_(d, IS_P) for d in dates]),
             "oos": np.array([in_(d, OOS_P) for d in dates])}
    print("Batch 145: the +$200 a day study of the live desk. Trade days %d (%s..%s); IS %d days, OOS %d days."
          " Pre-registered in research/batch145_prereg.md (commit d9500da). Seed %d." % (
              len(DAYS), dates[0], dates[-1], int(masks["is"].sum()), int(masks["oos"].sum()), SEED))
    sys.stdout.flush()
    live_spec = tuple((c, 100.0) for c in cids)

    # ---------------- stage 1: everything that needs no choice
    jobs = [("CHECK144", 1, live_spec, "b144", None), ("CHECK144", 2, live_spec, "b144", None)]
    # A1: every line at +200 / +400 / none with the gate off (1x), for JOINT's IS choice
    for tk in (200.0, None, 400.0):
        jobs.append(("OFFTAKE" + TNAME[tk].replace("+", ""), 1, tuple((c, tk) for c in cids), "off", None))
    for m in (1, 2):
        jobs += [("LIVE", m, live_spec, "live", None),
                 ("GATEOFF", m, live_spec, "off", None),
                 ("BANK200", m, live_spec, "live", GOAL)]
        for tk in (200.0, 400.0, None):
            jobs.append(("TAKE" + TNAME[tk].replace("+", ""), m, tuple((c, tk) for c in cids), "live", None))
        for c in cids:
            jobs.append(("ALONE " + c, m, ((c, 100.0),), "live", None))
    res = run_all(jobs, procs)
    if smoke:
        for k in sorted(res):
            print("SMOKE %-40s x%d trades %d exits %s" % (k[0], k[1], len(res[k]), dict(Counter(r[5] for r in res[k]))))

    # ---------------- (0) reproduction check
    ref = ref_tp100()
    chk = res[("CHECK144", 1)]
    if not smoke:
        from run_batch108d import maxdd
        cdd = maxdd([r[3] for r in chk])
        ok = ref is not None and len(chk) == ref[0] and abs(tot(chk) - ref[1]) <= 1 and abs(cdd - ref[2]) <= 1
        print("(0) CHECK engine with batch 144's gate and the +$100 take vs batch 144's TP100 row %s: %d trades, $%+.0f,"
              " maxDD %.0f -> %s" % (ref, len(chk), tot(chk), cdd, "same" if ok else "FAILED CHECK"))
        if not ok:
            print("FAILED CHECK. STOP: nothing else reported.")
            return
    print()

    live1, live2 = res[("LIVE", 1)], res[("LIVE", 2)]
    # ---------------- (1) LIVE vs the goal
    print("(1) LIVE DESK (as it runs today: 11 lines, Rule One + F2 + G4 on JB-1, no computed chop block, take +$100 per"
          " line, $750 limit, flat 15:54). Banked $ a day, every trade day counted (no-trade days = $0).")
    print(HDR)
    block("LIVE", live1, live2, dates, masks)
    m = measures(live1, dates, masks["oos"])
    print("   OOS days with any trade: %.1f%%. Goal +$200 a day: OOS mean is %.1f%% of the goal." % (
        100 * m["tdays"], 100 * m["mean"] / GOAL))
    print("   Batch 144 gate (JB-1 XONLY chop block) with the +$100 take, for reference:")
    block("B144-TP100", chk, res[("CHECK144", 2)], dates, masks)
    print()

    # ---------------- (2) per line alone and inside LIVE
    print("(2) EACH LINE ON ITS OWN (alone in the engine, LIVE gate, +$100 take, own $750 limit)")
    print(HDR)
    for c in cids:
        block("ALONE " + SHORT.get(c, c), res[("ALONE " + c, 1)], res[("ALONE " + c, 2)], dates, masks)
    print("   each line INSIDE the LIVE desk (n, total $, IS $, OOS $, OOS $/day; 2x OOS $):")
    for c in cids:
        a = [r for r in live1 if r[6] == c]
        a2 = [r for r in live2 if r[6] == c]
        iss = sum(r[3] for r in a if in_(r[0], IS_P))
        oos = sum(r[3] for r in a if in_(r[0], OOS_P))
        oos2 = sum(r[3] for r in a2 if in_(r[0], OOS_P))
        print("   %-8s n %5d $%+8.0f | IS $%+8.0f | OOS $%+8.0f ($%+6.2f/day) | 2x OOS $%+8.0f" % (
            SHORT.get(c, c), len(a), tot(a), iss, oos, oos / masks["oos"].sum(), oos2))
    print()

    # ---------------- (e) opposite sides at once
    nh, npairs, ndays = opposite_overlaps(live1)
    print("(e) CHECK: in the LIVE run, %d trades were open at the same minute as another line's trade on the OTHER side"
          " of the same symbol (%d pairs, on %d days). %s" % (
              nh, npairs, ndays, "The simulator already lets opposite-side cards trade at once (each line its own"
              " position; only the $750 limit is shared)." if nh else "No such overlap seen."))
    print()

    # ---------------- IS choices
    print("IS CHOICES (2016-04-01..2022-12-31, in-desk line totals at 1x)")
    drop = [c for c in cids if has_is(live1, c) and line_is(live1, c, None) < 0]
    print("   (a) DROP: lines with IS total < $0 in LIVE: %s" % (", ".join(SHORT.get(c, c) for c in drop) or "none"))
    for c in cids:
        print("       %-8s IS $%+8.0f%s" % (SHORT.get(c, c), line_is(live1, c, None),
                                         "" if has_is(live1, c) else " (no IS trades: kept)"))
    take_res = {100.0: live1, 200.0: res[("TAKE200", 1)], 400.0: res[("TAKE400", 1)], None: res[("TAKEnone", 1)]}
    pick = {}
    print("   (b) TAKE per line (IS $ at +100 / +200 / +400 / none -> pick; ties: the smaller take):")
    for c in cids:
        vals = [(line_is(take_res[tk], c, None), tk) for tk in TAKES]
        if not has_is(live1, c):
            pick[c] = 100.0
        else:
            best = max(v for v, _ in vals)
            pick[c] = [tk for v, tk in vals if v == best][0]
        print("       %-8s %s -> %s" % (SHORT.get(c, c), " / ".join("%+8.0f" % v for v, _ in vals), TNAME[pick[c]]))
    goff = res[("GATEOFF", 1)]
    offset = frozenset(c for c in cids if has_is(live1, c) and line_is(goff, c, None) > line_is(live1, c, None))
    print("   (c-card) gate OFF per line (IS $ gate on / off -> choice):")
    for c in cids:
        print("       %-8s %+8.0f / %+8.0f -> %s" % (SHORT.get(c, c), line_is(live1, c, None), line_is(goff, c, None),
                                                  "OFF" if c in offset else "on"))
    keep = [c for c in cids if c not in drop]
    # A1: JOINT, one IS choice per line over drop / take x gate
    offres = {100.0: goff, 200.0: res[("OFFTAKE200", 1)], 400.0: res[("OFFTAKE400", 1)], None: res[("OFFTAKEnone", 1)]}
    jkeep, jtake, joff = [], {}, set()
    print("   (A1 JOINT) per line, IS $ for take +100 / +200 / +400 / none, gate on | gate off -> choice (drop = $0):")
    for c in cids:
        on = [line_is(take_res[tk], c, None) for tk in TAKES]
        of_ = [line_is(offres[tk], c, None) for tk in TAKES]
        if not has_is(live1, c):
            ch = ("keep", 100.0, False)
        else:
            opts = [(on[0], 0, ("keep", 100.0, False))]
            rank = 1
            for i, tk in enumerate(TAKES):
                for off, vals in ((False, on), (True, of_)):
                    if (tk, off) == (100.0, False):
                        continue
                    opts.append((vals[i], rank, ("keep", tk, off)))
                    rank += 1
            opts.append((0.0, rank, ("drop", None, False)))
            best = max(v for v, _, _ in opts)
            ch = min((r, o) for v, r, o in opts if v == best)[1]
        if ch[0] == "keep":
            jkeep.append(c)
            jtake[c] = ch[1]
            if ch[2]:
                joff.add(c)
        print("       %-8s %s | %s -> %s" % (SHORT.get(c, c), " / ".join("%+7.0f" % x for x in on),
                                            " / ".join("%+7.0f" % x for x in of_),
                                            "DROP" if ch[0] == "drop" else "take %s, gate %s" % (
                                                TNAME[ch[1]], "OFF" if ch[2] else "on")))
    joff = frozenset(joff)
    print("   (f) COMBO: lines %s; takes %s; gate off on %s" % (
        ", ".join(SHORT.get(c, c) for c in keep), ", ".join("%s %s" % (SHORT.get(c, c), TNAME[pick[c]]) for c in keep),
        ", ".join(SHORT.get(c, c) for c in keep if c in offset) or "none"))
    print()
    sys.stdout.flush()

    jobs2 = []
    for m in (1, 2):
        jobs2 += [("DROP", m, tuple((c, 100.0) for c in keep), "live", None),
                  ("TAKE", m, tuple((c, pick[c]) for c in cids), "live", None),
                  ("GATECARD", m, live_spec, ("off_for", offset), None),
                  ("COMBO", m, tuple((c, pick[c]) for c in keep), ("off_for", offset), None),
                  ("JOINT", m, tuple((c, jtake[c]) for c in jkeep), ("off_for", joff), None)]
    res.update(run_all(jobs2, procs))

    # ---------------- (3) variants vs LIVE
    order = ["DROP", "TAKE", "TAKE200", "TAKE400", "TAKEnone", "GATEOFF", "GATECARD", "BANK200", "COMBO", "JOINT"]
    print("(3) VARIANTS (each block: FULL / IS / OOS at 1x and 2x)")
    print(HDR)
    block("LIVE", live1, live2, dates, masks)
    for v in order:
        block(v, res[(v, 1)], res[(v, 2)], dates, masks)
    print()
    lo = measures(live1, dates, masks["oos"])
    rng = np.random.default_rng(SEED)
    ld = b108.daily(live1, dates)
    print("(4) PASS GATES vs LIVE (P1 OOS $/day > LIVE's %+.2f; P2 OOS total at 2x > 0; P3 OOS maxDD <= 1.5 x LIVE's"
          " %.0f = %.0f). Boot = share of 1,000 block draws (20 days) of the OOS daily difference with the variant ahead."
          % (lo["mean"], lo["dd"], 1.5 * lo["dd"]))
    print("%-10s %9s %9s %9s %9s %10s | %-5s | %5s | %s" % ("variant", "OOS $/d", "IS $/d", "OOS 2x $", "OOS DD",
                                                           "OOS >=200", "pass", "boot", "failing"))
    print("%-10s %+9.2f %+9.2f %+9.0f %9.0f %9.1f%% | %-5s |" % (
        "LIVE", lo["mean"], measures(live1, dates, masks["is"])["mean"], measures(live2, dates, masks["oos"])["tot"],
        lo["dd"], 100 * lo["ge"], "base"))
    passed = []
    for v in order:
        r1, r2 = res[(v, 1)], res[(v, 2)]
        mo, mi, m2 = measures(r1, dates, masks["oos"]), measures(r1, dates, masks["is"]), measures(r2, dates, masks["oos"])
        bs = b108.boot_share((b108.daily(r1, dates) - ld)[masks["oos"]], rng)
        fails = []
        if not mo["mean"] > lo["mean"]:
            fails.append("P1")
        if not m2["tot"] > 0:
            fails.append("P2")
        if not mo["dd"] <= 1.5 * lo["dd"] + 1e-9:
            fails.append("P3")
        ok = not fails
        if ok:
            passed.append(v)
        print("%-10s %+9.2f %+9.2f %+9.0f %9.0f %9.1f%% | %-5s | %5.3f | %s" % (
            v, mo["mean"], mi["mean"], m2["tot"], mo["dd"], 100 * mo["ge"], "PASS" if ok else "FAIL", bs,
            ", ".join(fails) or "-"))
    print()
    print("(5) PER LINE INSIDE EACH VARIANT (OOS $ at 1x; - = line not in the desk)")
    print("%-10s " % "" + " ".join("%8s" % SHORT.get(c, c) for c in cids))
    for v in ["LIVE"] + order:
        rr = live1 if v == "LIVE" else res[(v, 1)]
        present = set(r[6] for r in rr)
        print("%-10s " % v + " ".join(
            "%+8.0f" % sum(r[3] for r in rr if r[6] == c and in_(r[0], OOS_P)) if c in present else "%8s" % "-"
            for c in cids))
    print()
    print("(6) VERDICT: %s. Variants judged: %d (plus the earlier programme's many tries on the same history)." % (
        ("PASS: " + ", ".join(passed)) if passed else "no variant passes", len(order)))
    best = max(order, key=lambda v: measures(res[(v, 1)], dates, masks["oos"])["mean"])
    bm = measures(res[(best, 1)], dates, masks["oos"])
    print("   Highest OOS $/day: %s %+.2f (goal +%.0f): %s." % (
        best, bm["mean"], GOAL, "goal reached" if bm["mean"] >= GOAL else "goal NOT reached"))
    print("   Nothing is approved by this batch; any live change is a new card version that Jose or Major decide.")


if __name__ == "__main__":
    main(smoke=bool(os.environ.get("B145_SMOKE")))
