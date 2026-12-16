"""Chop-day scoreboard, packet 3: batches 105-139 on the desk sim, scored with the pre-registered screen.

Research only: no orders, no broker calls, no downloads (cached data only). Nothing here changes a card, the
desk, research/jb1_bb.py or research/chop_scoreboard.py (the pre-registered harness; imported, not changed).

WHAT IT DOES. For every in-scope (QQQ / TQQQ same-day) family of batches 105-139 and every named variant the
batch itself ran, it rebuilds the per-trade list with the batch script's own code (its own sim, gate, cards and
event builders, called exactly as the batch's main() calls them; no new variants, nothing tuned), turns each
trade into (date, side, entry time, $) and runs it through chop_scoreboard.score / screen / headline.
Units: $ at the desk's $100 risk for every desk-sim and standalone line, except batches 105 and 106 (batch 95's
trade generator, each card at its own sizing), which are ranked in their own table.
Lines scored per variant:
  new line in the desk  the new line's own trades in the desk, and DESK (every desk trade);
                        plus the line ALONE where the batch ran it alone (112, 113, 119, 121, 123, 135, JB-1 v7).
  change on one line    that line in the desk, and DESK; against the batch's own base run (with / without).
  change on every line  DESK (and every line for batch 139's ALL / OPEN-ALL).
  Base runs (the "without" side) are scored as references, used for the CHOP-day difference, and not ranked.
Not scored (listed in the output with the reason): single-day replays, random-entry controls, and runs that are
exact duplicates of a run scored elsewhere.
One prepare in the parent process; each family then runs in a forked worker (fresh fork per family, so a family
that rewrites the JB-1 events cannot leak into another).

Usage:
  python3 -I research/chop_scoreboard_p3.py                 full packet -> trader/research/chop_scoreboard_p3.txt
  python3 -I research/chop_scoreboard_p3.py --smoke         2016-04..2016-06 only, output to the scratch folder
  python3 -I research/chop_scoreboard_p3.py --only 131,137  some families only (results cached per family)
  --jobs N (default 3), --fresh (ignore cached family results)
"""
import contextlib
import csv
import datetime as dt
import math
import multiprocessing as mp
import os
import pickle
import sys
import time
import traceback
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import chop_scoreboard as cs  # noqa: E402

NY = ZoneInfo("America/New_York")
OUT = os.path.join(REPO, "trader", "research")
SCRATCH = os.environ.get("P3_SCRATCH", os.path.join(
    "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad", "p3"))
SMOKE_LO, SMOKE_HI = dt.date(2016, 4, 1), dt.date(2016, 6, 30)

FAMILIES = ["105-106", "107", "108", "109", "111", "112-113", "114", "115", "116", "117", "118", "119", "120",
            "121", "122", "123", "124", "125", "126", "127", "128", "129", "131", "133", "134", "135", "136",
            "137", "138", "139"]
# longest first, so the pool finishes together
ORDER = ["105-106", "107", "116", "124", "128", "139", "119", "120", "117", "108", "126", "127", "129", "131",
         "123", "121", "135", "134", "136", "138", "137", "114", "112-113", "115", "122", "125", "133", "111",
         "109", "118"]

NOT_SCORED = [
    ("110", "one-day replay of the desk on a single session; no sample of trades to score"),
    ("104, 130, 132", "detector / labelling work with no QQQ or TQQQ trade list (outside the strategy scope)"),
    ("106 LIVE", "the same rule and trades as batch 105's LIVE (scored there)"),
    ("108b, 108c base modes", "re-runs of batch 108's modes; only their new modes P250 / P350 are scored (in 108)"),
    ("108 alone pooled", "each card alone under the LIVE gate = batch 107's LIVE alone lines (scored there)"),
    ("122 recoup trades", "the trades the recoup take closed are picked by their exit (an outcome), not a line; "
                          "batch 122 (a rule on every line) is scored on DESK"),
    ("113 CAP3", "the same run as batch 112's CAP3 (used as the base)"),
    ("114 BASE", "the same gate and desk as batch 112's CAP3 (used as the base)"),
    ("117 NOJB", "the same run as batch 115's NOJB (scored there)"),
    ("126-139 NEWBASE", "scored in phase 1 (trader/research/chop_scoreboard_newbase.txt); used here only as the base"),
    ("133 NEWBASE+F1-REPRO", "the same run as batch 131's F1-REPRO (scored there)"),
    ("135 E-PERM", "random-entry permutation control, not a strategy"),
    ("136 S3-PERM", "random-entry permutation control, not a strategy"),
    ("138 G4", "the same run as batch 137's G4 (scored there)"),
    ("139 G4BASE", "the same desk as batch 137's G4 (scored there as 137|G4); used here as the base of the arms"),
]

P = {}          # the parent's prepare, inherited by every forked worker
LAB = None


# ---------------------------------------------------------------- helpers

def hm_of_ts(E):
    return dt.datetime.fromtimestamp(E, NY).strftime("%H:%M")


def as_date(d):
    if isinstance(d, dt.datetime):
        return d.date()
    if isinstance(d, dt.date):
        return d
    return dt.date.fromisoformat(str(d)[:10])


def tr_desk(rows):
    """desk / card sim rows (d, E, side, pnl, ...) -> [(date, side, entry time, $)]"""
    return [(as_date(r[0]), r[2], hm_of_ts(r[1]), float(r[3])) for r in rows]


def of(rows, cid):
    return [r for r in rows if r[6] == cid]


class Fam(object):
    """Collects the scored lines of one family."""

    def __init__(self, fam):
        self.fam = fam
        self.items = []
        self.csv = []

    def key(self, variant, line):
        return "%s|%s|%s" % (self.fam, variant, line)

    def add(self, variant, line, trades, kind="desk", base=None, ref=False, note=""):
        if base is None:
            bkey = None
        elif base.count("|") == 1:
            bkey = base + "|" + line
        elif "|" in base:
            bkey = base
        else:
            bkey = self.key(base, line)
        trades = sorted(trades, key=lambda t: (t[0], t[2]))
        res = cs.score(trades, LAB)
        self.items.append({"key": self.key(variant, line), "fam": self.fam, "variant": variant, "line": line,
                           "kind": kind, "base": bkey, "ref": ref, "note": note, "res": res})
        for t in trades:
            self.csv.append([self.fam, variant, line, kind, t[0].isoformat(), t[1], t[2], "%.4f" % t[3]])

    def desk(self, variant, rows, cids=(), base=None, ref=False, note="", names=None, line_base=None):
        names = names or P["names"]
        self.add(variant, "DESK", tr_desk(rows), "desk", base, ref, note)
        for cid in cids:
            self.add(variant, names.get(cid, cid), tr_desk(of(rows, cid)), "desk",
                     base if line_base is None else line_base, ref, note)


# ---------------------------------------------------------------- prepare (parent)

def prepare(smoke=False):
    import run_batch133 as b133
    import run_batch137 as b137
    t0 = time.time()
    b88, b95, b105, b106, b107, b109 = b133.b88, b133.b95, b133.b105, b133.b106, b133.b107, b133.b109
    b115, b116, b119, b120, b131 = b133.b115, b133.b116, b133.b119, b133.b120, b133.b131
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    if smoke:
        DAYS = [D for D in DAYS if SMOKE_LO <= D["d"] <= SMOKE_HI]
    for D in DAYS:
        b109.jb_events(D)
    b116.prep_chop(days, DAYS, trend)
    b131.all_events(DAYS, days)
    b120.prep_reads(DAYS)
    G = b107.Gates(lines, trend, v2)
    live = G.fn("LIVE")                       # batch 108's GATE, used by batches 107-114
    lgate = b115.live_gate(G)                 # the live gate from batch 115 on
    jb1 = [c for c in b109.JB if c["cid"] == b133.JB1]
    ten4 = [c for c in b107.CARDS if c.get("desk", True)]
    ten = b119.no_limit(ten4)
    ngate = b116.make_gate(lgate, trend, block="XONLY", scope="jb")
    cg = b120.chopline_gate(ngate)
    DR = b137.day_reads(days)
    names = {c["cid"]: c.get("name", c["cid"]) for c in b107.CARDS + b109.JB}
    P.update(dict(days=days, trend=trend, lines=lines, v2=v2, DAYS=DAYS, G=G, live=live, lgate=lgate, jb1=jb1,
                  ten4=ten4, ten=ten, ngate=ngate, cg=cg, DR=DR, names=names, JB1=b133.JB1, smoke=smoke))
    # warm the gate memo before forking: the two base desks every family starts from
    b133.b108.sim_desk(ten4 + jb1, live, DAYS, "P400")
    nb = b131.sim(ten + jb1, ngate, DAYS, "P400")
    P["NEWBASE"] = nb
    return time.time() - t0


# ---------------------------------------------------------------- families (each runs in a worker)

def fam_105_106(F):
    import run_batch105 as b105
    import run_batch106 as b106
    b95 = b105.b95
    col = []
    b95.report = lambda cid, rows, trend, h1=None, note="": col.append((cid, rows, note))
    days, trend, lines, v2 = P["days"], P["trend"], P["lines"], P["v2"]
    b95.desk_route(days, trend)
    b95.b88_route(days, trend)
    for name in ("vc_route", "mretest_route", "jb_route", "bb_route", "mtouch_route", "new_cards_route"):
        getattr(b95, name)(trend)
    lo, hi = (SMOKE_LO, SMOKE_HI) if P["smoke"] else (dt.date(1900, 1, 1), dt.date(2999, 1, 1))
    for cid, rows, _note in col:
        rows = sorted([r for r in rows if lo <= as_date(r[0]) <= hi], key=lambda r: (r[0], r[1]))
        dec = []
        for r in rows:
            st_ = lines.state(r[0], r[1])
            f = trend.get(r[0], r[1])
            D = lines.D.get(r[0])
            t930 = D["t930"] if D else b105.core.ts_at(r[0], "09:30")
            k = b105.decisions(cid, r[0], r[1], r[2], st_, f, t930)
            k.update(b106.decisions(cid, r[1], r[2], st_, f, t930, v2.read(r[0], r[1])))
            dec.append((r, k))
        F.add("105 NONE", cid, tr_desk(rows), "own")
        for v in b105.VARIANTS:
            F.add("105 " + v, cid, tr_desk([r for r, k in dec if k[v]]), "own", "105 NONE")
        for v in b106.VARIANTS + b106.INFO_V:
            if v == "LIVE":
                continue
            F.add("106 " + v, cid, tr_desk([r for r, k in dec if k[v]]), "own", "105 NONE",
                  note="information only in batch 106" if v in b106.INFO_V else "")


def fam_107(F):
    import run_batch107 as b107
    G, DAYS = P["G"], P["DAYS"]
    for c in b107.CARDS:
        for v in b107.VARIANTS:
            rows, _a, _b = b107.sim_card(c, G.fn(v), DAYS)
            F.add(v, c["name"] + " alone", tr_desk(rows), "alone", None if v == "NONE" else "NONE")
    dcards = [c for c in b107.CARDS if c.get("desk", True)]
    for v in b107.VARIANTS:
        F.desk(v, b107.sim_desk(dcards, G.fn(v), DAYS), base=None if v == "NONE" else "NONE")


def fam_108(F):
    import run_batch108 as b108
    import run_batch108b  # noqa: F401  (registers P250)
    import run_batch108c  # noqa: F401  (registers P350)
    for v in list(b108.ORDER) + ["P250", "P350"]:
        F.desk(v, b108.sim_desk(P["ten4"], P["live"], P["DAYS"], v), base=None if v == "S200" else "S200")


def fam_109(F):
    import run_batch108 as b108
    import run_batch109 as b109
    dcards = P["ten4"] + b109.JB
    for v in ("S200", "P400"):
        rows = b108.sim_desk(dcards, b109.counted_gate(P["live"]), P["DAYS"], v)
        F.add(v, "DESK", tr_desk(rows), "desk", "108|%s|DESK" % v)
        for c in b109.JB:
            F.add(v, c["name"], tr_desk(of(rows, c["cid"])), "desk")


def fam_111(F):
    import run_batch105 as b105
    import run_batch111 as b111
    cards0 = P["ten4"] + P["jb1"]
    base0, _ = b111.run(cards0, P["live"], P["DAYS"], None, None)
    dev = b105.PERIODS[0]
    avg = {}
    for c in cards0:
        xs = [r[3] for r in base0 if r[6] == c["cid"] and b105.in_p(r[0], dev)]
        avg[c["cid"]] = (sum(xs) / len(xs)) if xs else None
    cards = sorted([c for c in cards0 if avg[c["cid"]] is not None], key=lambda c: -avg[c["cid"]]) + \
        [c for c in cards0 if avg[c["cid"]] is None]
    base, _ = b111.run(cards, P["live"], P["DAYS"], None, None)
    F.desk("BASE", base, ref=True)
    for v, (N, W) in b111.VARIANTS.items():
        rows, _ = b111.run(cards, P["live"], P["DAYS"], N, W)
        F.desk(v, rows, base="BASE")


def fam_112_113(F):
    import run_batch108 as b108
    import run_batch112 as b112
    jb1, JB1, DAYS = P["jb1"], P["JB1"], P["DAYS"]
    caps = [(v, c, "112") for v, c in b112.VARIANTS.items()] + [("CAP1", 1, "113"), ("CAP2", 2, "113")]
    for v, cap, b in caps:
        ref = v == "CAP3"
        base = None if ref else "CAP3"
        rows = b108.sim_desk(P["ten4"] + jb1, b112.capped_gate(P["live"], cap), DAYS, "P400")
        F.desk(v, rows, [JB1], base=base, ref=ref, note="batch " + b)
        alone = b108.sim_desk(jb1, b112.capped_gate(P["live"], cap), DAYS, "P400")
        F.add(v, "JB-1 alone", tr_desk(of(alone, JB1)), "alone", base, ref, "batch " + b)
    F.desk("NOJB", b108.sim_desk(P["ten4"], b112.capped_gate(P["live"], 3), DAYS, "P400"), base="CAP3",
           note="batch 113")


def fam_114(F):
    import run_batch105 as b105
    import run_batch108 as b108
    import run_batch112 as b112
    import run_batch114 as b114
    desk = P["ten4"] + P["jb1"]
    f4ids = sorted(c["cid"] for c in desk if b105.desk.card_filter(c["cid"]) == "F4")
    for v in b114.VARIANTS:
        rows = b108.sim_desk(desk, b112.capped_gate(b114.make_gate(P["G"], v), 3), P["DAYS"], "P400")
        if v == "BASE":
            F.desk(v, rows, [P["JB1"]] + f4ids, ref=True)
        else:
            F.desk(v, rows, f4ids if v == "F4-F2" else [P["JB1"]], base="BASE")


def fam_115(F):
    import run_batch108 as b108
    import run_batch112 as b112
    import run_batch115 as b115
    DAYS = P["DAYS"]
    for v, (n, k) in b115.VARIANTS.items():
        for D in DAYS:
            b115.jb_events(D, n, k)
        rows = b108.sim_desk(P["ten4"] + P["jb1"], b112.capped_gate(P["lgate"], None), DAYS, "P400")
        if v == "LIVE6":
            F.desk(v, rows, [P["JB1"]], ref=True)
        else:
            F.desk(v, rows, [P["JB1"]], base="LIVE6")
    F.desk("NOJB", b108.sim_desk(P["ten4"], P["lgate"], DAYS, "P400"), base="LIVE6")


def fam_116(F):
    import run_batch116 as b116
    ten, six, trend, base, DAYS = P["ten4"], P["ten4"] + P["jb1"], P["trend"], P["lgate"], P["DAYS"]
    JB1, FADE = P["JB1"], "r-qqq-chop-fade"
    fX, fXO = b116.fade_card("X"), b116.fade_card("XONLY")
    names = dict(P["names"], **{FADE: "CHOP-FADE"})
    SPEC = [
        ("NOJB", None, ten, {}, []),
        ("CB-X", "NOJB", ten, {"block": "X"}, []),
        ("CB-F2", "NOJB", ten, {"block": "F2"}, []),
        ("CB-XONLY", "NOJB", ten, {"block": "XONLY"}, []),
        ("FADE-X", "NOJB", ten + [fX], {}, [FADE]),
        ("FADE-G-X", "NOJB", ten + [fX], {"fade_gated": True}, [FADE]),
        ("FADE-XONLY", "NOJB", ten + [fXO], {}, [FADE]),
        ("FADE-G-XONLY", "NOJB", ten + [fXO], {"fade_gated": True}, [FADE]),
        ("FADE+CB-X", "NOJB", ten + [fX], {"block": "X"}, [FADE]),
        ("FADE+CB-XONLY", "NOJB", ten + [fXO], {"block": "XONLY"}, [FADE]),
        ("LIVE6", None, six, {}, [JB1]),
        ("CBJB-X", "LIVE6", six, {"block": "X", "scope": "jb"}, [JB1]),
        ("CBJB-XONLY", "LIVE6", six, {"block": "XONLY", "scope": "jb"}, [JB1]),
        ("CB-X-J", "LIVE6", six, {"block": "X"}, [JB1]),
        ("CB-F2-J", "LIVE6", six, {"block": "F2"}, [JB1]),
        ("CB-XONLY-J", "LIVE6", six, {"block": "XONLY"}, [JB1]),
    ]
    lbase = {"FADE-G-X": "FADE-X", "FADE-G-XONLY": "FADE-XONLY", "FADE+CB-X": "FADE-X",
             "FADE+CB-XONLY": "FADE-XONLY"}
    for name, b, cards, kw, cids in SPEC:
        rows = b116.sim_desk116(cards, b116.make_gate(base, trend, **kw), DAYS, "P400")
        ref = b is None
        F.add(name, "DESK", tr_desk(rows), "desk", b, ref)
        for cid in cids:
            F.add(name, names[cid], tr_desk(of(rows, cid)), "desk",
                  lbase.get(name, None if cid == FADE else b), ref)


def fam_117(F):
    import run_batch112 as b112
    import run_batch117 as b117
    DAYS = P["DAYS"]
    for v, V in b117.VARIANTS.items():
        for D in DAYS:
            b117.jb_events117(D, V)
        rows = b117.sim_desk117(P["ten4"] + P["jb1"], b112.capped_gate(P["lgate"], None), DAYS, "P400", V,
                                info={}, fills={})
        if v == "LIVE6":
            F.desk(v, rows, [P["JB1"]], ref=True)
        else:
            F.desk(v, rows, [P["JB1"]], base="LIVE6", line_base="PB50" if v == "PB50RC" else None)
    # PB50RC is PB50 plus RUNCAP's skip: its JB-1 line is also compared with PB50 (line_base above)


def fam_118(F):
    import run_batch118 as b118
    days = b118.load(b118.SIX_WARM, b118.TODAY)
    b118.prep_f2(days)
    sample = [D for D in days if b118.SIX_START <= D["d"] <= b118.END]
    note = "30-second JB-1 alone, six-month cache only (%s..%s): hold period only" % (b118.SIX_START, b118.END)
    for name in b118.VARIANTS:
        for gate in (False, True):
            tr, _blk = b118.run_all(sample, name, gate)
            nm = name + ("-F2" if gate else "")
            F.add(nm, "JB-1 alone", [(t["d"], t["side"], b118.hhmmss(t["e"])[:5], float(t["pnl"])) for t in tr],
                  "30s", name if gate else None, note=note)


def fam_119(F):
    import run_batch119 as b119
    days, DAYS = P["days"], P["DAYS"]
    hist = []
    for d in sorted(days):
        bb = b119.ie_style(d, days[d])
        if bb is not None:
            hist.append((d, bb))
    p5 = b119.p5_run(hist)
    del hist
    b119.add_new_events(DAYS, p5)
    gate = P["lgate"]
    base_cards = P["ten"] + P["jb1"]
    F.desk("BASE", b119.sim_desk119(base_cards, gate, DAYS, b119.MODE), ref=True)
    names = dict(P["names"], **{c["cid"]: c["name"] for c in b119.NEW})
    for name, extra in (("+P5", [b119.P5]), ("+FO", [b119.FO]), ("+RIDE", [b119.RIDE]), ("+ALL3", list(b119.NEW))):
        rows = b119.sim_desk119(base_cards + extra, b119.counting(gate, {}), DAYS, b119.MODE)
        F.add(name, "DESK", tr_desk(rows), "desk", "BASE")
        for c in extra:
            F.add(name, names[c["cid"]], tr_desk(of(rows, c["cid"])), "desk")
    for c in b119.NEW:
        for tag, g in (("UNGATED", b119.ungated), ("GATED", gate)):
            rows = b119.sim_desk119([c], b119.counting(g, {}), DAYS, b119.MODE)
            F.add(tag, c["name"] + " alone", tr_desk(rows), "alone", "UNGATED" if tag == "GATED" else None)


def fam_120(F):
    import run_batch120 as b120
    DAYS, G, gate = P["DAYS"], P["G"], P["lgate"]
    st = {}
    for D in DAYS:
        b120.eb_events(D, st)
    base_cards = P["ten"] + P["jb1"]
    JB1 = P["JB1"]
    F.desk("BASE", b120.sim_desk120(base_cards, gate, DAYS, b120.MODE), [JB1], ref=True)
    OV = [("BM25", b120.bm(0.25), "jb"), ("BM30", b120.bm(0.30), "jb"), ("BM40", b120.bm(0.40), "jb"),
          ("BMATR", b120.bmatr, "jb"), ("BMVOL", b120.bmvol, "jb"), ("CHOPOFF", b120.chop("X"), "jb"),
          ("BM30-ALL", b120.bm(0.30), "all"), ("CHOPOFF-XONLY-ALL", b120.chop("XONLY"), "all"),
          ("CHOPOFF-XONLY", b120.chop("XONLY"), "jb"), ("CHOPOFF-F2", b120.chop("F2"), "jb")]
    for name, cond, scope in OV:
        rows = b120.sim_desk120(base_cards, b120.Ovr(G, gate, cond, scope), DAYS, b120.MODE)
        F.desk(name, rows, [JB1], base="BASE",
               note="information only in batch 120" if name in ("CHOPOFF-XONLY", "CHOPOFF-F2") else "")
    cg = b120.chopline_gate(gate)
    names = dict(P["names"], **{c["cid"]: c["name"] for c in b120.EBS})
    for c in b120.EBS:
        rows = b120.sim_desk120(base_cards + [c], cg, DAYS, b120.MODE)
        F.add(c["name"], "DESK", tr_desk(rows), "desk", "BASE")
        F.add(c["name"], names[c["cid"]], tr_desk(of(rows, c["cid"])), "desk")


def fam_121(F):
    import run_batch121 as b121
    DAYS, gate = P["DAYS"], P["lgate"]
    b121.c3_events(DAYS)
    base_cards = P["ten"] + P["jb1"]
    F.desk("BASE", b121.sim(base_cards, gate, DAYS, b121.MODE), ref=True)
    cg = b121.gate_for(gate)
    lb = {"C3-1M-K15-VOL": "C3-1M-K15", "C3-1M-K15-GATED": "C3-1M-K15", "C3-5M-K15-GATED": "C3-5M-K15"}
    for v in b121.VARIANTS:
        c = b121.card_of(v)
        rows = b121.sim(base_cards + [c], cg, DAYS, b121.MODE)
        F.add(v[0], "DESK", tr_desk(rows), "desk", "BASE")
        F.add(v[0], "3-candle", tr_desk(of(rows, b121.CID)), "desk", lb.get(v[0]))
        alone = b121.sim([c], cg, DAYS, b121.MODE)
        F.add(v[0], "3-candle alone", tr_desk(alone), "alone", lb.get(v[0]))


def fam_122(F):
    import run_batch122 as b122
    base_cards = P["ten"] + P["jb1"]
    F.desk("BASE", b122.sim_desk122(base_cards, P["lgate"], P["DAYS"], b122.MODE), ref=True)
    for name, f in b122.VARIANTS:
        rows = b122.sim_desk122(base_cards, P["lgate"], P["DAYS"], b122.MODE, recoup=f)
        F.add(name, "DESK", tr_desk(rows), "desk", "BASE")


def fam_123(F):
    import run_batch120 as b120
    import run_batch123 as b123
    DAYS, gate = P["DAYS"], P["lgate"]
    b123.all_events(DAYS)
    base_cards = P["ten"] + P["jb1"]
    F.desk("BASE", b123.sim(base_cards, gate, DAYS, b123.MODE), [P["JB1"]], ref=True)
    cg = b120.chopline_gate(gate)
    cf = b123.chopfree_gate(gate)
    lb = {"SB100-CHOP": "SB100-ALL", "SB5M-CHOP": "SB5M-ALL", "SB100-CHOPDAY": "SB100-ALL",
          "SB100-CHOP-STRONG": "SB100-CHOP"}
    for v in b123.LINE_VARIANTS:
        c = b123.line_card(v)
        rows = b123.sim(base_cards + [c], cg, DAYS, b123.MODE)
        F.add(v[0], "DESK", tr_desk(rows), "desk", "BASE")
        F.add(v[0], "slow band", tr_desk(of(rows, b123.CID)), "desk", lb.get(v[0]))
        F.add(v[0], "slow band alone", tr_desk(b123.sim([c], cg, DAYS, b123.MODE)), "alone", lb.get(v[0]))
    jb_lb = {"JB1-SLOWCONF-CHOPFREE": "JB1-SLOWCONF"}
    for name, src, free in b123.JB_VARIANTS:
        c = b123.jb_card(P["jb1"][0], src)
        rows = b123.sim(P["ten"] + [c], cf if free else gate, DAYS, b123.MODE)
        F.desk(name, rows, [P["JB1"]], base="BASE", line_base=jb_lb.get(name, "BASE"))


def fam_124(F):
    import run_batch108 as b108
    import run_batch124 as b124
    DAYS, gate = P["DAYS"], P["lgate"]
    cards = P["ten"] + P["jb1"]
    F.desk("BASE", b108.sim_desk(cards, gate, DAYS, b124.MODE), [P["JB1"]], ref=True)
    lb = {"TOUCH-CHOPFREE": "TOUCH", "MIDX-CHOPFREE": "MIDX", "MIDX-STRONG-CHOPFREE": "MIDX-STRONG",
          "K15-TOUCH": "K15", "BB10-K15-TOUCH": "BB10"}
    for name, n, k, mode, chopfree, info in b124.VARIANTS:
        b124.set_events(DAYS, n, k, mode)
        g = b124.chopfree_gate(gate) if chopfree else gate
        rows = b108.sim_desk(cards, g, DAYS, b124.MODE)
        F.desk(name, rows, [P["JB1"]], base="BASE", line_base=lb.get(name, "BASE"),
               note="information only in batch 124" if info else "")


def _newline_family(F, mod, sim, cards_of, cid, label, events=None, lb=None):
    """A new line added to NEWBASE under the chopline gate: the line in the desk, and DESK vs NEWBASE."""
    if events is not None:
        events()
    for v in mod.VARIANTS:
        rows = sim(P["ten"] + P["jb1"] + [cards_of(v)], P["cg"], P["DAYS"], mod.MODE)
        F.add(v[0], "DESK", tr_desk(rows), "desk", "REF|NEWBASE")
        F.add(v[0], label, tr_desk(of(rows, cid)), "desk", (lb or {}).get(v[0]))


def fam_125(F):
    import run_batch120 as b120
    import run_batch125 as b125
    DAYS, gate = P["DAYS"], P["lgate"]
    b125.all_events(DAYS)
    base_cards = P["ten"] + P["jb1"]
    F.desk("BASE", b125.sim(base_cards, gate, DAYS, b125.MODE), ref=True)
    cg = b120.chopline_gate(gate)
    for v in b125.VARIANTS:
        rows = b125.sim(base_cards + [b125.card(v)], cg, DAYS, b125.MODE)
        F.add(v[0], "DESK", tr_desk(rows), "desk", "BASE")
        F.add(v[0], "mid strong", tr_desk(of(rows, b125.CID)), "desk")


def fam_126(F):
    import run_batch126 as b126
    _newline_family(F, b126, b126.sim, b126.card, b126.CID, "bounce126", lambda: b126.all_events(P["DAYS"]))


def fam_127(F):
    import run_batch127 as b127
    _newline_family(F, b127, b127.sim, b127.card, b127.CID, "bounce127", lambda: b127.all_events(P["DAYS"]))


def fam_128(F):
    import run_batch128 as b128
    _newline_family(F, b128, b128.sim, b128.card, b128.CID, "bounce128",
                    lambda: b128.all_events(P["DAYS"], P["days"]))


def fam_129(F):
    import run_batch129 as b129

    def ev():
        ctx = b129.day_context(P["days"])
        b129.all_events(P["DAYS"], ctx)
    _newline_family(F, b129, b129.sim, b129.card, b129.CID, "fail129", ev)


def fam_131(F):
    import run_batch131 as b131
    _newline_family(F, b131, b131.sim, b131.card, b131.CID, "F1 dip")


def fam_133(F):
    import run_batch131 as b131
    import run_batch133 as b133
    ten, ngate, cg, DAYS = P["ten"], P["ngate"], P["cg"], P["DAYS"]
    F.desk("NOJB", b131.sim(list(ten), ngate, DAYS, b133.MODE), base="REF|NEWBASE")
    for nm, c in (("NOJB+F1", b133.F1_REPRO), ("NOJB+F1-LONG-HALF", b133.F1_LONG_HALF)):
        rows = b131.sim(ten + [c], cg, DAYS, b133.MODE)
        F.add(nm, "DESK", tr_desk(rows), "desk", "NOJB")
        F.add(nm, "F1 dip", tr_desk(of(rows, b133.CID)), "desk", "131|F1-REPRO|F1 dip")


def fam_134(F):
    import run_batch128 as b128
    import run_batch131 as b131
    import run_batch134 as b134
    BR, _raw, _feeds = b134.build_breadth()
    for D in P["DAYS"]:
        b134.events(D, BR, b128)
    _newline_family(F, b134, b131.sim, b134.card, b134.CID, "breadth134")


def fam_135(F):
    import run_batch135 as b135
    DAYS = P["DAYS"]
    ctx = b135.day_context(P["days"])
    b135.all_events(DAYS, ctx)
    lb = {"B-LONG": "B", "B-SHORT": "B"}
    _newline_family(F, b135, b135.sim, b135.card, b135.CID, "pub135", lb=lb)
    for v in b135.VARIANTS:
        rows = b135.standalone(DAYS, v)
        tr = []
        Dm = {D["d"]: D for D in DAYS}
        for r in rows:
            m = Dm[r[0]]["B"][r[8]]["m"]
            tr.append((as_date(r[0]), r[1], "%02d:%02d" % (m // 60, m % 60), float(r[2])))
        F.add(v[0], "pub135 alone", tr, "alone", lb.get(v[0]))


def fam_136(F):
    import run_batch136 as b136
    DAYS, cg, JB1 = P["DAYS"], P["cg"], P["JB1"]
    b136.add_events(DAYS)
    nb_cards = P["ten"] + P["jb1"]
    for c in nb_cards:
        if c["sym"] == "TQQQ":
            b136.TQ_CIDS.add(c["cid"])
    for arm in ("O-ALL", "O-JB1", "O-NOJB1", "S3", "S4"):
        rows = b136.run(arm, b136.arm_cards(arm, nb_cards), cg, DAYS, [])
        if arm in ("S3", "S4"):
            F.add(arm, "DESK", tr_desk(rows), "desk", "REF|NEWBASE")
            F.add(arm, "streak136", tr_desk(of(rows, b136.CID)), "desk")
        elif arm == "O-JB1":
            F.desk(arm, rows, [JB1], base="REF|NEWBASE")
        else:
            F.desk(arm, rows, base="REF|NEWBASE")


def fam_137(F):
    import run_batch131 as b131
    import run_batch137 as b137
    cards, ngate, DAYS, JB1 = P["ten"] + P["jb1"], P["ngate"], P["DAYS"], P["JB1"]
    rt = b137.RT(P["trend"], P["DR"])
    for g in b137.GATES:
        rows = b131.sim(cards, b137.gated(ngate, rt, g), DAYS, b137.MODE)
        if g == "G4":
            F.desk(g, rows, [c["cid"] for c in cards], base="REF|NEWBASE",
                   note="G4 = batch 139's G4BASE, the live comparison desk")
        else:
            F.desk(g, rows, [JB1], base="REF|NEWBASE")
    F.add("NG", "JB-1 alone", tr_desk(of(b131.sim(P["jb1"], ngate, DAYS, b137.MODE), JB1)), "alone", ref=True)
    v7 = b131.sim(P["jb1"], b137.gated(ngate, rt, "G4"), DAYS, b137.MODE)
    F.add("v7", "JB-1 alone", tr_desk(of(v7, JB1)), "alone", "NG", note="JB-1 v7 = JB-1 with G4, alone")


def fam_138(F):
    import run_batch138 as b138
    emas = {s: b138.ema_series(P["days"], *s) for s in {v[2] for v in b138.SPECS.values() if v[2]}}
    res, _rt = b138.run_all(P["DAYS"], P["ten"] + P["jb1"], P["ngate"], P["trend"], P["DR"], emas)
    for name in b138.NEIGH:
        F.desk(name, res[name], [P["JB1"]], base="REF|NEWBASE", line_base="137|G4")


def fam_139(F):
    import run_batch139 as b139
    cards = P["ten"] + P["jb1"]
    cids = [c["cid"] for c in cards]
    res = b139.run_all(P["DAYS"], cards, P["ngate"], P["trend"], P["DR"])
    F.desk("G4BASE", res["G4BASE"], cids, ref=True)
    for name, g4, op in b139.arms_for(cards)[1:]:
        if name in ("ALL", "OPEN-ALL"):
            F.desk(name, res[name], cids, base="G4BASE")
        else:
            F.desk(name, res[name], sorted((g4 | op) - {P["JB1"]}), base="G4BASE")


FUNCS = {"105-106": fam_105_106, "107": fam_107, "108": fam_108, "109": fam_109, "111": fam_111,
         "112-113": fam_112_113, "114": fam_114, "115": fam_115, "116": fam_116, "117": fam_117, "118": fam_118,
         "119": fam_119, "120": fam_120, "121": fam_121, "122": fam_122, "123": fam_123, "124": fam_124,
         "125": fam_125, "126": fam_126, "127": fam_127, "128": fam_128, "129": fam_129, "131": fam_131,
         "133": fam_133, "134": fam_134, "135": fam_135, "136": fam_136, "137": fam_137, "138": fam_138,
         "139": fam_139}


# ---------------------------------------------------------------- workers

def res_path(fam):
    return os.path.join(SCRATCH, "res" + ("_smoke" if P.get("smoke") else ""), "p3_%s.pkl" % fam)


def csv_path(fam):
    d = os.path.join(SCRATCH, "chop_trades_smoke") if P.get("smoke") else os.path.join(OUT, "chop_trades")
    return os.path.join(d, "p3_%s.csv" % fam)


def worker(fam):
    t0 = time.time()
    F = Fam(fam)
    logp = os.path.join(SCRATCH, "logs", "p3_%s.log" % fam)
    os.makedirs(os.path.dirname(logp), exist_ok=True)
    err = None
    with open(logp, "w") as lg, contextlib.redirect_stdout(lg):
        try:
            FUNCS[fam](F)
        except Exception:
            err = traceback.format_exc()
            lg.write(err)
    if err is None:
        os.makedirs(os.path.dirname(csv_path(fam)), exist_ok=True)
        with open(csv_path(fam), "w", newline="") as f:
            cw = csv.writer(f)
            cw.writerow(["family", "variant", "line", "kind", "date", "side", "entry_time", "usd"])
            cw.writerows(F.csv)
        os.makedirs(os.path.dirname(res_path(fam)), exist_ok=True)
        with open(res_path(fam), "wb") as f:
            pickle.dump(F.items, f)
    return fam, time.time() - t0, err, len(F.items)


# ---------------------------------------------------------------- report

def fnum(x, f="%+8.2f"):
    return f % x if x == x else " " * (len(f % 0.0) - 3) + "n/a"


def row_text(i, it):
    r = it["res"]
    c = lambda pn: r[("CHOP", pn)]
    ok, why = cs.screen(r)
    return "%4s %-60s %5d %+9.0f %s %s %s | %s %6s %5.3f | %s | %s" % (
        i, it["key"][:60], c("ALL")["n"], c("ALL")["tot"], fnum(c("dev")["avg"]), fnum(c("check")["avg"]),
        fnum(c("hold")["avg"]), fnum(c("ALL")["avg"]), fnum(c("ALL")["t"], "%6.2f"), c("ALL")["boot"],
        fnum(r[("RT11", "ALL")]["avg"]), "PASS" if ok else "fail: " + "; ".join(why))


HEAD = "%4s %-60s %5s %9s %8s %8s %8s | %8s %6s %5s | %8s | %s" % (
    "rank", "family|variant|line", "n", "CHOP $", "dev", "check", "hold", "ALL", "t", "boot", "RT11", "screen")


def rank_key(it):
    a = it["res"][("CHOP", "ALL")]["avg"]
    return -a if a == a else math.inf


def report(items, nb_items, prep_s, fams_run, errors, smoke):
    by = {it["key"]: it for it in items + nb_items}
    ranked = [it for it in items if not it["ref"]]
    usd = sorted([it for it in ranked if it["kind"] != "own"], key=rank_key)
    own = sorted([it for it in ranked if it["kind"] == "own"], key=rank_key)
    L = []
    w = L.append
    DAYS = P["DAYS"]
    w("CHOP-DAY SCOREBOARD, PACKET 3: batches 105-139, each family's own code, scored with the pre-registered screen")
    w("(research/chop_scoreboard.py). Trade days %d (%s..%s)%s. Labels: %s." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"], " SMOKE RUN (code check only)" if smoke else "", cs.LABEL_CSV))
    w("Screen = CHOP $/trade > 0 in dev, check and hold, CHOP full-sample t >= 2, RT11 full-sample $/trade > 0.")
    w("$ per trade at the desk's $100 risk (desk sim and standalone lines); batches 105-106 at each card's own sizing")
    w("(batch 95's generator), ranked in their own table. CHOP $ = CHOP-day total, all periods. Prepare %.0f s." % prep_s)
    w("Per-trade lists: trader/research/chop_trades/p3_<family>.csv. Families run: %s." % ", ".join(fams_run))
    if errors:
        w("FAMILIES THAT FAILED TO RUN (listed again under not scored): %s" % ", ".join(sorted(errors)))
    w("")
    passes = [it for it in ranked if cs.screen(it["res"])[0]]
    w("COUNTS: %d lines scored and ranked (%d at $100 risk, %d at own sizing), %d base runs scored as references;"
      " %d PASS the screen. Not scored: %d entries (below)." % (
          len(ranked), len(usd), len(own), len(items) - len(ranked), len(passes), len(NOT_SCORED) + len(errors)))
    w("")
    w("KEY LINES")
    for k in ("137|G4|DESK", "137|G4|JB-1", "137|v7|JB-1 alone", "137|NG|JB-1 alone", "REF|NEWBASE|DESK",
              "REF|NEWBASE|JB-1"):
        if k in by:
            w("   " + cs.headline(k, by[k]["res"]))
    w("   (137|G4 = batch 139's G4BASE, NEWBASE with G4 on JB-1; 137|v7 = JB-1 v7 alone = JB-1 with G4, no other"
      " line; 137|NG = JB-1 alone under NEWBASE's gate)")
    w("")
    w("RANKED BY FULL-SAMPLE CHOP-DAY $/TRADE ($100 risk lines)")
    w(HEAD)
    for i, it in enumerate(usd, 1):
        w(row_text(i, it) + ("  [%s]" % it["note"] if it["note"] else ""))
    w("")
    w("RANKED BY FULL-SAMPLE CHOP-DAY $/TRADE (batches 105-106, each card at its own sizing; $ not comparable with"
      " the table above)")
    w(HEAD)
    for i, it in enumerate(own, 1):
        w(row_text(i, it) + ("  [%s]" % it["note"] if it["note"] else ""))
    w("")
    w("WITH / WITHOUT: CHOP-day difference of each line against the same line in its base run (filters, gates,"
      " exit rules, added lines)")
    w("%-60s %-54s %6s %6s %10s %8s %8s %8s" % ("line", "base", "n", "n base", "CHOP $ diff", "$/tr", "$/tr b",
                                                 "diff"))
    for it in items:
        b = by.get(it["base"]) if it["base"] else None
        if b is None or it["ref"]:
            continue
        x, y = it["res"][("CHOP", "ALL")], b["res"][("CHOP", "ALL")]
        dv = x["avg"] - y["avg"] if (x["avg"] == x["avg"] and y["avg"] == y["avg"]) else float("nan")
        w("%-60s %-54s %6d %6d %+10.0f %s %s %s" % (it["key"][:60], b["key"][:54], x["n"], y["n"], x["tot"] - y["tot"],
                                                  fnum(x["avg"]), fnum(y["avg"]), fnum(dv)))
    missing = sorted({it["base"] for it in items if it["base"] and it["base"] not in by})
    if missing:
        w("   (bases not found, no difference printed: %s)" % ", ".join(missing))
    w("")
    w("BASE RUNS (references, not ranked)")
    for it in [x for x in items if x["ref"]] + nb_items:
        w("   " + cs.headline(it["key"][:16], it["res"]) + "   " + it["key"])
    w("")
    w("FULL TABLES OF THE LINES THAT PASS THE SCREEN")
    if not passes:
        w("   none")
    for it in passes:
        cs.print_table(it["key"], it["res"], "usd", w)
        w("")
    w("")
    w("NOT SCORED")
    for k, why in NOT_SCORED:
        w("   %-24s %s" % (k, why))
    for fam in sorted(errors):
        w("   %-24s failed to run in this script: %s" % (fam, errors[fam].strip().splitlines()[-1]))
    w("")
    w("Multiple testing: hundreds of lines are scored here; a PASS is a candidate for a pre-registered desk test,"
      " not a result. CHOP is a hindsight label; RT11 is the real-time read.")
    return "\n".join(L)


def main(argv):
    global LAB
    smoke = "--smoke" in argv
    fresh = "--fresh" in argv
    jobs = 3
    only = None
    for i, a in enumerate(argv):
        if a == "--jobs":
            jobs = int(argv[i + 1])
        if a == "--only":
            only = argv[i + 1].split(",")
    LAB = cs.load_labels()
    os.makedirs(SCRATCH, exist_ok=True)
    print("prepare ...", flush=True)
    prep_s = prepare(smoke)
    print("prepare done in %.0f s" % prep_s, flush=True)
    nbF = Fam("REF")
    nbF.desk("NEWBASE", P["NEWBASE"], [c["cid"] for c in P["ten"] + P["jb1"]], ref=True)
    todo = [f for f in ORDER if (only is None or f in only)]
    run = [f for f in todo if fresh or not os.path.exists(res_path(f))]
    errors = {}
    ctx = mp.get_context("fork")
    with ctx.Pool(jobs, maxtasksperchild=1) as pool:
        for fam, sec, err, n in pool.imap_unordered(worker, run):
            print("%-8s %6.0f s  %s" % (fam, sec, "ERROR" if err else "%d lines" % n), flush=True)
            if err:
                errors[fam] = err
                print(err, flush=True)
    items = []
    done = []
    for f in FAMILIES:
        if f in errors:
            continue
        p = res_path(f)
        if os.path.exists(p) and (only is None or f in only or not smoke):
            with open(p, "rb") as fh:
                items += pickle.load(fh)
            done.append(f)
    txt = report(items, nbF.items, prep_s, done, errors, smoke)
    out = os.path.join(SCRATCH, "chop_scoreboard_p3_smoke.txt") if smoke else os.path.join(OUT, "chop_scoreboard_p3.txt")
    with open(out, "w") as f:
        f.write(txt + "\n")
    print("wrote %s" % out)


if __name__ == "__main__":
    main(sys.argv[1:])
