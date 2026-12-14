"""Batch 106: THE WATCHER V2 READ AS RULE NUMBER ONE'S TREND GATE on every QQQ trading card (Jose, 14 Dec 2026:
batch 104 trained a trend Watcher V2; does its read, used as the trend gate, improve the paper cards?).
This is a GATE on the EXISTING cards, not a new strategy: a long is blocked when the V2 read is DOWN, a short when
it is UP; exits are never touched. Research only: no orders, no broker calls (free market-data reads only), nothing
here changes trader-desk/, a card, a trigger or the live Watcher.
THESE RULES, PARAMETERS, PERIODS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

TRADES (reused unchanged, the batch 105 harness copied exactly). research/run_batch95.py is IMPORTED and its
routes are called unchanged, in its own order (desk route, batch 88/90/92 route, research route), so every
card's trades, sizing, costs and checks are exactly batch 95's (and batch 105's): Card 2 (i2) noise band, its
control, Mauricio v1, O1, Card 46 and 46C, the MIX-A line and its members, the MP lines (QQQ and TQQQ; TQQQ lines
are gated on QQQ at the same minute), the vc lag-1 line, M retest, JB1 / JB2, BB bounce, M touch short (off
paper), J2G bounce and reject short. Only its report() is replaced (by a collector), as batch 105 did, so the gate
is applied to the same rows (date, entry time E, side, $). QQQ data = run_batch88.load (research files
2016-01-04..2026-12-02 plus the 3-10 Dec 2026 extension), regular session 09:30-15:59.

THE V2 READ (research/run_batch104.py code IMPORTED: Series, det_zz, supertrend, ffill_events; the rules are the
two chosen detectors written to trader/research/watcher_v_next.json, checked against that file at start):
  INTERMEDIATE (V2 INT): CP hold of [ZZC k 0.7, R = 0.25 x ADR20] and [ST1 Supertrend on 1-minute bars, Wilder
    ATR 14, multiplier 3.0, hl2]: the read changes only when both say the same direction; otherwise the last
    agreed direction is kept.
  DAY (V2 DAY): CP hold of [ST1 (14, 3.0)] and [BWG-ZZ: zigzag-confirm k 0.5 on R = 0.50 x ADR20, a break needs a
    close b = 0.25 x ATR5 past the line and flips only with no close back over the line within G = 5 minutes].
  ADR20 = run_batch104.Series ADR (mean session high - low of the previous 20 trade days).
  PRIMARY FORM = AS THE LIVE WATCHER V2 COMPUTES IT: replayed each session from 09:30 over that session's bars
    only (the Supertrend is seeded with the session's first bar, the zigzag is per session as in det_zz, and the
    hold starts at NONE each morning). So before the first agreement of the day V2 has NO READ (NONE) and the
    entry is ALLOWED.
  ATR5 for the break-with-grace margin: the 5-minute ATR14 carried across days (run_batch99.ATR's definition:
    first 5-minute bar of a day uses its own high - low), but a 5-minute bucket counts as completed only at clock
    completion (the 1-minute bar of minute 570 + 5k + 4 closed), from run_batch104.Series.avail5. This is
    stricter than run_batch99.ATR (which closes a bucket at its last PRESENT bar, a few minutes of look-ahead when
    a bucket's last bars are missing); the number of minutes where the two differ is printed.
  READ AT ENTRY TIME E (the start of the minute in which the entry fills): the V2 call at the last 1-minute bar
    of that session closed by E (bar start + 60 s <= E). No bar of the session closed yet (an entry at 09:30):
    NONE (allowed).
  NO LOOK-AHEAD CHECK (explicit, before the results are printed): for 400 entries drawn at random (seed 106) the
    V2 INT and DAY reads are recomputed from scratch on a Series built from the 30 previous sessions plus ONLY the
    session's bars closed by E; every read must equal the full-series read (mismatches printed; any mismatch is
    reported as a FAILED CHECK at the top of the results).
  INFORMATION ONLY (not a tested variant, no pass counted): the same detectors as batch 104 SCORED them, on the
    continuous series (Supertrend and the hold carried across days, so yesterday's agreed trend is the read at
    09:30): kept / dropped per card for the INT and DAY gates.

THE VARIANTS (a dropped trade is not replaced; exits unchanged; side +1 long, -1 short):
  NONE      all trades (the baseline every variant is judged against; not a tested variant).
  LIVE      batch 105's live-gate replica, IMPORTED unchanged (run_batch105.live_keep on run_batch105.Lines
            DAY / OPEN reads and batch 95's Trend F1 / F2 / F4 at E).
  V2I       drop a long when V2 INT is DOWN, a short when it is UP; NONE allows.
  V2D       the same with V2 DAY.
  V2B       drop if V2 INT OR V2 DAY is against the trade.
  V2D+LIVE  kept iff V2D keeps it AND LIVE keeps it.
  Tested variants: LIVE, V2I, V2D, V2B, V2D+LIVE = 5 per card.

PERIODS (batch 105): dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end, all run
once in the same run. REPORT per card and variant: kept and dropped trades, avg $ a trade (the card's own sizing
and costs, as batch 95), t, total $, max drawdown of the cumulative $ curve (trades in entry order), per period,
long and short; and the DROPPED trades the same. A summary table per card gives total $ and max drawdown of the
kept trades against all trades.
PASS for a variant on a card (batch 105's rule, copied): in every period where the card has trades, the kept
trades' avg $ > all trades' avg $ (a period with trades but none kept fails); AND the dropped trades' full-sample
avg $ < 0 (no dropped trade = FAIL). A card whose trades lie in fewer periods (the TQQQ lines: hold-out only) is
judged on its periods.
DESK-WIDE: every card except the MIX-A members (they are inside the MIX-A line), pooled $ of different sizes; the
SAME pass rule is applied to the pooled rows (reported as the desk-wide PASS / FAIL), with total $ and max
drawdown.
LUCK CONTROL: 5 tested variants x ~27 cards. For each card and variant that drops k of n trades (0 < k < n),
200 random gates (seed 106) each drop k trades chosen uniformly at random and are judged by the same pass rule.
Printed: the expected number of passes by chance (the sum of the per-cell pass rates), the 95th percentile and
maximum of the chance pass count over the 200 draws (one random gate per cell per draw), and the share of draws
with at least the observed number of passes. Cells with nothing dropped or everything dropped fail by the rule and
have chance 0. Random gates ignore the correlation between variants (information).
INFORMATION (not tests): per card, avg $ of trades WITH the V2 read (read = side), AGAINST it, and with NO READ,
for INT and DAY.

TODAY'S REPLAY (14 Dec 2026): QQQ IEX 1-minute bars saved to scratchpad/b104/qqq_iex_1m_1214.json ($B106_TODAY;
the newer of the b104 / b105 files; only bars closed by the file time), 11 Dec bars scratchpad/b105/qqq_1m_1211.json
($B106_1211), and the 30 previous sessions of the research data for ADR20, the ATR and batch 105's reads.
Printed: the V2 INT and DAY changes through the day, the reads every 15 minutes, and for today's real card entries
(run_batch105.today_entries: trader/desk/paper_sim.json, approvals.jsonl, the MIX-A shadow) the V2 reads, the LIVE
reads and what each variant would have done (KEEP / drop), with the P&L where recorded.
Usage: python3 -I research/run_batch106.py > trader/research/batch106_out.txt

AMENDMENTS: none.
"""
import bisect
import datetime as dt
import json
import os
import random
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch95 as b95  # noqa: E402
import run_batch88 as b88  # noqa: E402
import run_batch105 as b105  # noqa: E402
import run_batch104 as b104  # noqa: E402
import desk  # noqa: E402

core = b95.core
NY = ZoneInfo("America/New_York")
SCRATCH = b95.SCRATCH
TODAY = dt.date(2026, 12, 14)
PREV = dt.date(2026, 12, 11)
TODAY_FILE = os.environ.get("B106_TODAY", os.path.join(SCRATCH, "b104", "qqq_iex_1m_1214.json"))
PREV_FILE = os.environ.get("B106_1211", os.path.join(SCRATCH, "b105", "qqq_1m_1211.json"))
PERIODS = b105.PERIODS
VARIANTS = ("LIVE", "V2I", "V2D", "V2B", "V2D+LIVE")
INFO_V = ("cI", "cD")          # continuous-carry INT / DAY (information only)
DIRW = {1: "UP", -1: "DOWN", 0: "NONE"}
ST = (14, 3.0)
ZZ = {"INT": (0.25, 0.7, 0.0, 0), "DAY": (0.50, 0.5, 0.25, 5)}
SPEC = {"INT": {"fam": "CP", "a": {"fam": "ZZC", "lvl": "INT", "k": 0.7}, "b": {"fam": "ST1", "n": 14, "m": 3.0},
                "mode": "hold"},
        "DAY": {"fam": "CP", "a": {"fam": "ST1", "n": 14, "m": 3.0},
                "b": {"fam": "BWG-ZZ", "lvl": "DAY", "k": 0.5, "b": 0.25, "G": 5}, "mode": "hold"}}
SEED, NRAND, NCHECK = 106, 200, 400
hm = b105.hm
stats, in_p, fmt, fs = b105.stats, b105.in_p, b105.fmt, b105.fs


# ---------------------------------------------------------------- the V2 read

def causal_atr5(S):
    """5-minute ATR14 carried across days (first bar of a day: own high - low), at each 1-minute bar the value of
    the last CLOCK-COMPLETED 5-minute bucket (S.avail5). 0 before the first one."""
    n5 = len(S.h5)
    atr = np.zeros(n5)
    trs = []
    for j in range(n5):
        h, lo = S.h5[j], S.l5[j]
        if j == 0 or S.d5[j] != S.d5[j - 1]:
            tr = h - lo
        else:
            pc = S.c5[j - 1]
            tr = max(h - lo, abs(h - pc), abs(lo - pc))
        trs.append(tr)
        if len(trs) > 14:
            trs.pop(0)
        atr[j] = sum(trs) / len(trs)
    return S.map5(atr)


def v2_arrays(S):
    """Installs the causal ATR5 on S and returns {INT, DAY (per session), cI, cD (continuous), atr_diff}."""
    old = S.A0.copy()
    A = causal_atr5(S)
    diff = int(np.sum(np.abs(A - old) > 1e-9))
    S.A0 = A
    S.A = A
    st_sess = np.zeros(S.N, np.int8)
    for d in range(len(S.dates)):
        s, e = int(S.start[d]), int(S.end[d])
        if e > s:
            st_sess[s:e] = b104.supertrend(S.H[s:e], S.L[s:e], S.C[s:e], *ST)
    st_cont = b104.supertrend(S.H, S.L, S.C, *ST)
    out = {"atr_diff": diff}
    for lvl, (frac, k, b_, G) in ZZ.items():
        zz = b104.det_zz(S, frac, k, b_, G)
        a = np.where((zz == st_sess) & (zz != 0), zz, 0).astype(np.int8)
        v = np.zeros(S.N, np.int8)
        for d in range(len(S.dates)):
            s, e = int(S.start[d]), int(S.end[d])
            if e > s:
                v[s:e] = b104.ffill_events(a[s:e])
        out[lvl] = v
        ac = np.where((zz == st_cont) & (zz != 0), zz, 0).astype(np.int8)
        out["c" + lvl[0]] = b104.ffill_events(ac)
    return out


class V2(object):
    def __init__(self, day_list):
        self.S = b104.Series(day_list)
        self.v = v2_arrays(self.S)
        self.pos = {d: k for k, d in enumerate(self.S.dates)}
        self.ts = {}
        for k, (d, bars) in enumerate(day_list):
            self.ts[d] = [x["t"] for x in bars]

    def idx(self, d, E):
        k = self.pos.get(d)
        if k is None:
            return None, None
        n = bisect.bisect_right(self.ts[d], E - 60)
        return k, (int(self.S.start[k]) + n - 1 if n else None)

    def read(self, d, E):
        """{INT, DAY, cI, cD} at entry time E (closed bars only)."""
        k, i = self.idx(d, E)
        if k is None:
            return {"INT": 0, "DAY": 0, "cI": 0, "cD": 0}
        r = {"INT": 0, "DAY": 0}
        if i is not None:
            r["INT"], r["DAY"] = int(self.v["INT"][i]), int(self.v["DAY"][i])
        j = i if i is not None else int(self.S.start[k]) - 1       # continuous: yesterday's last bar at 09:30
        r["cI"] = int(self.v["cI"][j]) if j >= 0 else 0
        r["cD"] = int(self.v["cD"][j]) if j >= 0 else 0
        return r


def decisions(cid, E, side, st_, f, t930, v2):
    live = b105.live_keep(cid, st_, f, side, E, t930)
    vi, vd = v2["INT"] != -side, v2["DAY"] != -side
    return {"LIVE": live, "V2I": vi, "V2D": vd, "V2B": vi and vd, "V2D+LIVE": vd and live,
            "cI": v2["cI"] != -side, "cD": v2["cD"] != -side}


def check_spec():
    p = os.path.join(REPO, "trader", "research", "watcher_v_next.json")
    try:
        j = json.load(open(p))
        ok = all(j["levels"][lvl]["spec"] == SPEC[lvl] for lvl in SPEC)
        return "matches" if ok else "DIFFERS: %s" % {k: v["spec"] for k, v in j["levels"].items()}
    except (OSError, ValueError, KeyError) as e:
        return "not readable (%s)" % e


def lookahead_check(days, v2, rows):
    """Recompute the read from a Series of the 30 previous sessions plus only the bars closed by E."""
    rng = random.Random(SEED)
    sample = rng.sample(rows, min(NCHECK, len(rows)))
    srt = sorted(days)
    bad, done = [], 0
    for d, E in sample:
        if d not in days:
            continue
        full = v2.read(d, E)
        k = srt.index(d)
        cut = [x for x in days[d] if x["t"] + 60 <= E]
        if not cut:
            mini = {"INT": 0, "DAY": 0}
        else:
            dl = [(q, [dict(x) for x in days[q]]) for q in srt[max(0, k - 30):k]] + [(d, [dict(x) for x in cut])]
            w = V2(dl)
            i = len(w.S.dates) - 1
            last = int(w.S.end[i]) - 1
            mini = {"INT": int(w.v["INT"][last]), "DAY": int(w.v["DAY"][last])}
        done += 1
        if mini["INT"] != full["INT"] or mini["DAY"] != full["DAY"]:
            bad.append((d, hm((E - core.ts_at(d, "09:30")) // 60 + 570), full, mini))
    return done, bad


# ---------------------------------------------------------------- analysis

def judge(rows_all, keep, drop):
    """Batch 105's pass rule. Returns (ok, reasons)."""
    bper = [stats([r[3] for r in rows_all if in_p(r[0], p)]) for p in PERIODS]
    kper = [stats([r[3] for r in keep if in_p(r[0], p)]) for p in PERIODS]
    da = stats([r[3] for r in drop])
    why, judged = [], 0
    for i, p in enumerate(PERIODS):
        if bper[i]["n"] == 0:
            continue
        judged += 1
        if kper[i]["n"] == 0 or not kper[i]["avg"] > bper[i]["avg"]:
            why.append("%s kept %+.2f <= all %+.2f" % (p[0], kper[i]["avg"], bper[i]["avg"]))
    if da["n"] == 0:
        why.append("nothing dropped")
    elif not da["avg"] < 0:
        why.append("dropped avg %+.2f >= 0" % da["avg"])
    return judged > 0 and not why, why


def fast_pass(pnl, per, drop_mask, bavg):
    """Vectorised pass rule for random gates. pnl float array, per int array (period index), drop_mask bool."""
    keep = ~drop_mask
    for i, ba in enumerate(bavg):
        if ba is None:
            continue
        m = keep & (per == i)
        if not m.any() or not pnl[m].mean() > ba:
            return False
    dm = drop_mask
    return bool(dm.any() and pnl[dm].mean() < 0)


SUMMARY = []


def analyse(cid, rows, lines, trend, v2, note=""):
    rows = sorted(rows, key=lambda r: (r[0], r[1]))
    dec = []
    for r in rows:
        st_ = lines.state(r[0], r[1])
        f = trend.get(r[0], r[1])
        D = lines.D.get(r[0])
        t930 = D["t930"] if D else core.ts_at(r[0], "09:30")
        rd = v2.read(r[0], r[1])
        dec.append((r, rd, decisions(cid, r[1], r[2], st_, f, t930, rd)))
    nl = sum(1 for r in rows if r[2] > 0)
    print("== %s: %d trades (%d long, %d short)%s" % (cid, len(rows), nl, len(rows) - nl, note))
    print("   %-16s %-66s | %-14s | %-14s | %-14s | %s" % ("", "full sample", "dev 16-21", "check 22-23",
                                                          "hold 24-26", "long / short (n avg)"))
    base, bper = b105.block("NONE (all)", rows)
    out = {"card": cid, "base": base, "rows": rows, "v": {}, "info": {}}
    for v in VARIANTS + INFO_V:
        keep = [r for r, _, k in dec if k[v]]
        drop = [r for r, _, k in dec if not k[v]]
        tag = v if v in VARIANTS else "info " + v
        ka, _ = b105.block(tag + " kept", keep)
        da, _ = b105.block(tag + " dropped", drop)
        ok, why = judge(rows, keep, drop)
        if v in VARIANTS:
            print("   %-16s %s%s" % (v + " ->", "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(why) + ")"))
            out["v"][v] = (ka, da, ok, [not k[v] for _, _, k in dec])
        else:
            print("   %-16s %s (information only, not counted)" % (tag + " ->", "would PASS" if ok else "would fail"))
            out["info"][v] = (ka, da, ok)
    print("   INFO V2 read at entry: WITH (read = side) / AGAINST / NO READ, n avg $")
    for lvl in ("INT", "DAY"):
        w = [r[3] for r, rd, _ in dec if rd[lvl] == r[2]]
        a = [r[3] for r, rd, _ in dec if rd[lvl] == -r[2]]
        z = [r[3] for r, rd, _ in dec if rd[lvl] == 0]
        print("     %-4s with %s   against %s   no read %s" % (lvl, fs(stats(w)), fs(stats(a)), fs(stats(z))))
    SUMMARY.append(out)
    print()
    return dec


def summary(all_dec):
    print("SUMMARY 1: PASS / FAIL per card and variant (k = kept avg $, d = dropped avg $, full sample)")
    print("%-34s %6s %9s | %s" % ("card", "n", "all avg", " | ".join("%-24s" % v for v in VARIANTS)))
    npass = 0
    for o in SUMMARY:
        b = o["base"]
        cells = []
        for v in VARIANTS:
            ka, da, ok, _ = o["v"][v]
            npass += ok
            cells.append("%-4s k%+7.2f d%+8.2f  " % ("PASS" if ok else "fail", ka["avg"], da["avg"]))
        print("%-34s %6d %+9.2f | %s" % (o["card"][:34], b["n"], b["avg"], " | ".join(cells)))
    print("passes: %d of %d card x variant cells\n" % (npass, len(SUMMARY) * len(VARIANTS)))
    print("SUMMARY 2: total $ / max drawdown $ of the kept trades vs all trades (dropped share in brackets)")
    print("%-34s %-20s | %s" % ("card", "ALL total / maxDD", " | ".join("%-26s" % v for v in VARIANTS)))
    for o in SUMMARY:
        b = o["base"]
        cells = []
        for v in VARIANTS:
            ka, da, ok, _ = o["v"][v]
            cells.append("%+9.0f / %7.0f (%3.0f%%)" % (ka["total"], ka["dd"], 100.0 * da["n"] / b["n"] if b["n"] else 0))
        print("%-34s %+9.0f / %8.0f | %s" % (o["card"][:34], b["total"], b["dd"], " | ".join(cells)))
    print()
    print("SUMMARY 3 (information only, not counted): batch 104's continuous-carry form (yesterday's agreed trend"
          " carries into the morning)")
    for o in SUMMARY:
        cells = ["%s %-10s k%+7.2f d%+8.2f" % (v, "would PASS" if o["info"][v][2] else "would fail",
                                               o["info"][v][0]["avg"], o["info"][v][1]["avg"]) for v in INFO_V]
        print("%-34s %s" % (o["card"][:34], " | ".join(cells)))
    print()
    desk_rows = [(r, rd, k) for cid, dec in all_dec if ":" not in cid for r, rd, k in dec]
    desk_rows.sort(key=lambda x: (x[0][0], x[0][1]))
    allr = [r for r, _, _ in desk_rows]
    print("DESK-WIDE (every card above except the MIX-A members; pooled $; the same pass rule)")
    print("   %-16s %-66s | %-14s | %-14s | %-14s | %s" % ("", "full sample", "dev 16-21", "check 22-23",
                                                          "hold 24-26", "long / short (n avg)"))
    b105.block("NONE (all)", allr)
    for v in VARIANTS + INFO_V:
        keep = [r for r, _, k in desk_rows if k[v]]
        drop = [r for r, _, k in desk_rows if not k[v]]
        tag = v if v in VARIANTS else "info " + v
        b105.block(tag + " kept", keep)
        b105.block(tag + " dropped", drop)
        ok, why = judge(allr, keep, drop)
        print("   %-16s %s%s%s" % (tag + " ->", "PASS" if ok else "FAIL", "" if ok else " (" + "; ".join(why) + ")",
                                   "" if v in VARIANTS else " (information only)"))
    print("   INFO desk-wide V2 read at entry: WITH / AGAINST / NO READ, n avg $")
    for lvl in ("INT", "DAY"):
        w = [r[3] for r, rd, _ in desk_rows if rd[lvl] == r[2]]
        a = [r[3] for r, rd, _ in desk_rows if rd[lvl] == -r[2]]
        z = [r[3] for r, rd, _ in desk_rows if rd[lvl] == 0]
        print("     %-4s with %s   against %s   no read %s" % (lvl, fs(stats(w)), fs(stats(a)), fs(stats(z))))
    print()
    return npass


def luck(npass):
    rng = np.random.default_rng(SEED)
    cells = []
    for o in SUMMARY:
        rows = o["rows"]
        pnl = np.array([r[3] for r in rows], float)
        per = np.array([next((i for i, p in enumerate(PERIODS) if in_p(r[0], p)), -1) for r in rows])
        bavg = [float(pnl[per == i].mean()) if (per == i).any() else None for i in range(len(PERIODS))]
        for v in VARIANTS:
            k = int(sum(o["v"][v][3]))
            cells.append((pnl, per, bavg, k))
    draws = np.zeros(NRAND, int)
    rate = []
    for pnl, per, bavg, k in cells:
        n = len(pnl)
        hits = np.zeros(NRAND, bool)
        if 0 < k < n:
            for s in range(NRAND):
                m = np.zeros(n, bool)
                m[rng.choice(n, k, replace=False)] = True
                hits[s] = fast_pass(pnl, per, m, bavg)
        draws += hits
        rate.append(hits.mean())
    print("LUCK CONTROL: %d cells (%d cards x %d tested variants); random gates dropping the same number of trades"
          % (len(cells), len(SUMMARY), len(VARIANTS)))
    print("   expected passes by chance %.2f; 95th percentile %d; max %d over %d draws; observed %d; share of draws"
          " with >= %d passes: %.3f" % (sum(rate), int(np.percentile(draws, 95)), int(draws.max()), NRAND, npass, npass,
                                         float((draws >= npass).mean())))
    print()


# ---------------------------------------------------------------- today's replay

def replay(days):
    print("TODAY'S REPLAY 14 Dec 2026 (QQQ IEX 1-minute, %s)" % TODAY_FILE)
    tb, asof = b105.load_bars(TODAY_FILE, TODAY)
    if not tb:
        print("   no file for today; replay skipped")
        return
    pb, _ = b105.load_bars(PREV_FILE, PREV)
    hist = sorted(d for d in days if d < PREV)[-30:]
    rd = {d: [dict(x) for x in days[d]] for d in hist}
    if pb:
        rd[PREV] = pb
    else:
        print("   no 11 Dec file: history ends 10 Dec")
    rd[TODAY] = tb
    L = b105.Lines(rd)
    T = b95.Trend(rd)
    W = V2([(d, rd[d]) for d in sorted(rd)])
    k = W.pos[TODAY]
    s, e = int(W.S.start[k]), int(W.S.end[k])
    print("   bars %d, last closed bar %s, file time %s NY; ADR20 (batch 104) %.2f: R INT %.2f (0.7R %.2f), R DAY %.2f"
          " (0.5R %.2f)" % (len(tb), hm(tb[-1]["m"]), dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S"),
                            W.S.adr[k], 0.25 * W.S.adr[k], 0.175 * W.S.adr[k], 0.5 * W.S.adr[k], 0.25 * W.S.adr[k]))
    for lvl in ("INT", "DAY", "cI", "cD"):
        v = W.v[lvl]
        ch = [(i, int(v[i])) for i in range(s, e) if v[i] != (v[i - 1] if i > s else 0 if lvl in ("INT", "DAY") else v[s - 1])]
        start = "" if lvl in ("INT", "DAY") else " (carried from 11 Dec: %s)" % DIRW[int(v[s - 1])]
        print("   V2 %-4s changes%s: %s" % ({"cI": "INT continuous (info)", "cD": "DAY continuous (info)"}.get(lvl, lvl),
                                           start, ", ".join("%s %s (%.2f)" % (hm(W.S.M[i]), DIRW[d], W.S.C[i])
                                                            for i, d in ch) or "none"))
    print("   READS every 15 minutes (closed bars only): V2 INT / V2 DAY | batch 105 DAY / OPEN")
    m = 585
    while m <= tb[-1]["m"] + 1:
        E = core.ts_at(TODAY, hm(m))
        r = W.read(TODAY, E)
        st_ = L.state(TODAY, E)
        print("   %s  V2 INT %-4s V2 DAY %-4s | DAY %-4s OPEN %-4s" % (hm(m), DIRW[r["INT"]], DIRW[r["DAY"]],
                                                                   DIRW[st_.get("DAY", 0)], DIRW[st_.get("OPEN", 0)]))
        m += 15
    print("\n   TODAY'S CARD ENTRIES and what each variant would have done (KEEP / drop):")
    tot = {v: 0.0 for v in ("NONE",) + VARIANTS}
    nk = {v: 0 for v in ("NONE",) + VARIANTS}
    for en in b105.today_entries():
        E = core.ts_at(TODAY, en["time"])
        st_ = L.state(TODAY, E)
        f = T.get(TODAY, E)
        r = W.read(TODAY, E)
        kd = decisions(en["card"], E, en["side"], st_, f, L.D[TODAY]["t930"], r)
        print("   %s %-26s %-5s [%s]%s" % (en["time"], en["card"][:26], "LONG" if en["side"] > 0 else "SHORT", en["src"],
                                           "" if en["pnl"] is None else " P&L $%+.2f" % en["pnl"]))
        print("         V2 INT %s V2 DAY %s (continuous INT %s DAY %s) | reads F1 %s F2 %s F4 %s DAY %s OPEN %s"
              " (filter %s) | %s" % (
                  DIRW[r["INT"]], DIRW[r["DAY"]], DIRW[r["cI"]], DIRW[r["cD"]], DIRW[f[0]], DIRW[f[1]], DIRW[f[3]],
                  DIRW[st_.get("DAY", 0)], DIRW[st_.get("OPEN", 0)], desk.card_filter(en["card"]),
                  "  ".join("%s %s" % (v, "KEEP" if kd[v] else "drop") for v in VARIANTS)))
        if en["pnl"] is not None:
            for v in ("NONE",) + VARIANTS:
                if v == "NONE" or kd[v]:
                    tot[v] += en["pnl"]
                    nk[v] += 1
    print("\n   Recorded P&L of today's entries that each variant keeps (entries with a recorded P&L only):")
    print("   " + " | ".join("%s %d $%+.2f" % (v, nk[v], tot[v]) for v in ("NONE",) + VARIANTS))


# ---------------------------------------------------------------- main

COLLECT = []


def collect(cid, rows, trend, h1=None, note=""):
    COLLECT.append((cid, rows, note))
    print("   (batch 106: %d trades collected for %s)\n" % (len(rows), cid))


def main():
    b95.report = collect                       # the only change to batch 95: its report becomes a collector
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    print("Batch 106: the Watcher V2 read as the trend gate on every QQQ card. Rules committed before the run.")
    print("Data QQQ 1-minute %s..%s. Trades: research/run_batch95.py routes, unchanged (batch 105 harness)." % (
        min(lines.D), max(lines.D)))
    print("V2 spec vs trader/research/watcher_v_next.json: %s\n" % check_spec())
    sys.stdout.flush()
    v2 = V2([(d, days[d]) for d in sorted(days)])
    print("V2 built: %d minutes, %d sessions; minutes where the clock-completed ATR5 differs from run_batch99.ATR: %d"
          "\n" % (v2.S.N, len(v2.S.dates), v2.v["atr_diff"]))
    print("TRADE GENERATION (batch 95 routes and their checks)\n")
    sys.stdout.flush()
    b95.desk_route(days, trend)
    sys.stdout.flush()
    b95.b88_route(days, trend)
    sys.stdout.flush()
    print("RESEARCH ROUTE\n")
    b95.vc_route(trend)
    b95.mretest_route(trend)
    b95.jb_route(trend)
    b95.bb_route(trend)
    b95.mtouch_route(trend)
    b95.new_cards_route(trend)
    sys.stdout.flush()
    ents = sorted(set((r[0], r[1]) for _, rows, _ in COLLECT for r in rows))
    done, bad = lookahead_check(days, v2, ents)
    print("\nNO LOOK-AHEAD CHECK: %d random entries recomputed from only the bars closed by E: %s" % (
        done, "all reads equal (PASSED)" if not bad else "%d MISMATCHES (FAILED CHECK)" % len(bad)))
    for d, t, a, b in bad[:20]:
        print("   %s %s full %s truncated %s" % (d, t, a, b))
    print("\nGATE RESULTS (columns: full sample | dev | check | hold-out | long / short; n avg $)\n")
    all_dec = []
    for cid, rows, note in COLLECT:
        dec = analyse(cid, rows, lines, trend, v2, note)
        all_dec.append((cid, dec))
        sys.stdout.flush()
    npass = summary(all_dec)
    luck(npass)
    sys.stdout.flush()
    replay(days)


if __name__ == "__main__":
    main()
