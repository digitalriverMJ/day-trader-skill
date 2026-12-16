"""CHOP-DAY SCOREBOARD, PHASE 2, PACKET 1 RUNNER: batches 1..62 and the library scripts.
Jose, Tue 15 Dec 2026: "look at every strategy we have that we've checked ... mathematically go through every single
one to see which one can help us to do these choppy days."
Research only: no orders, no broker calls, no downloads, nothing here changes trader-desk/, research/jb1_bb.py, a card,
a scheduled task or research/chop_scoreboard.py (the pre-registered harness: labels, periods, statistics and the
screen are imported from it unchanged). Plan: trader/research/chop_scoreboard_plan.md, "Packet 1".

WHAT IS SCORED (fixed before the run; no new variant, nothing tuned):
  POOL   every line pool_series._compute() rebuilds (the 131 QQQ lines of batches 1..39 and the named near misses),
         trade by trade, with the script's own code. Each line's pool check (rebuilt vs printed total and t) is shown;
         a line that no longer matches its print (the data now runs past the print date) is still scored and marked.
  OWN    every in-scope QQQ family of batches 40..62 and of the library scripts, called with the arguments its own
         main() used; only the glue that sat inside a main() is re-written here.
  MOD    filters, gates, exit and execution changes: the filtered line AND the line it was applied to are scored; the
         CHOP-day difference (filtered minus base, value per trade) is listed in its own table.
  Left out by the same rule the pool used: random / coin-flip controls, baselines labelled "control", long-only or
  short-only leg splits of a line that was gated on both sides, lines on SPY / IWM / DIA / single stocks, cost-only
  re-runs of the same trades (2 cents, no slippage), and date splits of the same trades (they carry no new rule).

UNITS:
  usd = $ at the desk's $100 risk, for families sized by risk at a stop (trade tuples (side, entry, stop, exit, how)):
        100 x R, R = (side x (exit - entry) - 2 x $0.0035) / |entry - stop| with 1 cent slippage each side on the
        entry and the exit (run_fabio_bootcamp.acct_multi's own R; no leverage cap: the desk sizes by risk).
  bp  = return in basis points of a $100,000 account for families traded at a fixed fraction of the account (trade
        tuples (entry, exit, signed size)): index_engine.day_return of the one trade at $0.0035 a share (0.35
        minimum) + 1 cent each side. POOL lines are all bp; for the pool lines sized at 1% risk (at most 4x) 100 bp is
        1R, about $100 at the desk's risk while the 4x cap does not bind.
  Daily-bar lines carry trades before 2016: the label file starts 2016-01-04, so those trades show as unlabelled.
  Entry time: the engines of this packet return prices, not times, so entry_time is blank.

OUTPUT (outside git): trader/research/chop_scoreboard_p1.txt and per-family trade files in
  trader/research/chop_trades/p1_<family>.csv (usd lines) and p1_<family>_ret.csv (return lines, ret as a fraction).

Usage: RESEARCH_DATA=<dir> nice -n 10 python3 -I research/chop_scoreboard_p1.py
"""
import csv
import datetime as dt
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chop_scoreboard as cs  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

COMM, SLIP = 0.0035, 0.01
OUTD = os.path.join(cs.OUT, "chop_trades")
OUT_TXT = os.path.join(cs.OUT, "chop_scoreboard_p1.txt")

LINES = []          # {"id", "fam", "label", "unit", "rows", "base", "kind", "note", "res"}
NOT_SCORED = []     # (inventory id, family, reason)
LOG = []
_T0 = time.time()

POOL_FAM = {"card2": "A1", "card46": "A6", "o1": "A4", "1": "B10", "2": "B13", "3": "B2", "4": "B16", "5": "B17",
            "6": "B2", "7": "B19", "9": "B21", "10": "B22", "13": "B18", "14": "B25", "16": "B27", "17": "B31",
            "18": "B10", "19": "B33", "21": "B35", "22": "B36", "23": "B37", "24": "A4", "26": "B39", "27": "B40",
            "28": "B40", "29": "A2", "30": "B41", "31": "B36", "32": "A2", "34": "B43", "35": "B44", "37": "B46",
            "38": "B47", "39": "B47", "pat_orb": "B5"}
POOL_FAM_ID = {"b1_D1": "B11", "b1_D2": "B11", "b3_K1": "B2", "b3_K1b": "B2", "b3_K2": "B15", "b5_M2L": "B17",
               "b5_M2S": "B17", "b5_M2b": "B17", "b5_M3": "B18", "b5_M3m": "B18", "b13_W1": "B18", "b13_W1a": "B18",
               "b13_W2": "B2", "b17_C40": "B28", "b17_C42": "B29", "b17_C43": "B30", "b18_I1": "B10",
               "b18_I1b": "B10", "b18_I2": "B32", "b18_I2s": "B32", "o1": "A4", "b32_S46": "A6"}
# pool lines that are a filter / execution / exit change of another pool line (MOD, scored against that base)
POOL_BASE = {"b6_N1": "b3_K1", "b6_N3": "b3_K1", "b13_W2": "b3_K1", "b7_P1": "card2", "b7_P1h": "card2",
             "b7_P2": "card46", "b29_X1d5": "card2", "b29_X3d5": "card2", "b32_P1": "card2", "b32_T1": "card2",
             "b32_T2": "card2", "b32_S2": "card2", "b32_S46": "card46", "b22_F1d": "b22_F1", "b22_F1h": "b22_F1",
             "b16_Z1d": "b16_Z1", "b31_G1d": "b31_G1", "b31_G2d": "b31_G2", "b17_C45t": "b17_C45",
             "b23_G1n": "b23_G1", "b23_G1b": "b23_G1", "b23_V1o": "b23_V1", "b23_W1h": "b23_W1",
             "b2_F1t_1.5": "b2_F1_1.5", "b2_F1t_2.5": "b2_F1_2.5", "b3_K1b": "b3_K1", "b4_L3m": "b4_L3",
             "b18_I2s": "b18_I2", "b18_I1b": "b18_I1", "b27_E1-0931": "b27_E1", "b28_G1-0931": "b28_G1",
             "b30_F1-0931": "b30_F1"}
for _k in ("b24_R1", "b24_R2", "b24_R3", "b24_R7s20", "b24_R7s30", "b24_R7t125", "b24_R7t20", "b24_R7c25",
           "b24_R7c40", "b24_R9"):
    POOL_BASE[_k] = "o1"


def log(msg):
    s = "[%5.0fs] %s" % (time.time() - _T0, msg)
    LOG.append(s)
    print(s, flush=True)


# ---------------------------------------------------------------- conversion


def _date(x):
    if isinstance(x, dt.datetime):
        return x.date()
    if isinstance(x, dt.date):
        return x
    return dt.date.fromisoformat(str(x)[:10])


def risk_usd(side, entry, stop, px):
    """$ at $100 risk: 100 x R, R as run_fabio_bootcamp.acct_multi computes it at 1 cent."""
    e, x = entry + side * SLIP, px - side * SLIP
    rps = abs(entry - stop)
    return 100.0 * (side * (x - e) - 2 * COMM) / rps


def _is_trade(t):
    return isinstance(t, (tuple, list)) and len(t) in (3, 5) and not isinstance(t[0], (tuple, list, dict))


def convert(res, equity=100000.0):
    """{date: trade or [trades]} -> ([(date, side, entry_time, value)], unit). Risk tuples -> usd, sized -> bp."""
    rows, unit, skipped = [], None, 0
    for d, v in res.items():
        items = [v] if _is_trade(v) else list(v)
        for t in items:
            if len(t) == 5 and isinstance(t[4], str):
                side, entry, stop, px, _how = t
                if abs(entry - stop) <= 1e-12:
                    skipped += 1
                    continue
                u, val, sd = "usd", risk_usd(side, entry, stop, px), (1 if side > 0 else -1)
            elif len(t) == 3:
                e, x, s = t
                if not s:
                    continue
                u, val, sd = "bp", 1e4 * ie.day_return([(e, x, s)], COMM, SLIP, equity), (1 if s > 0 else -1)
            else:
                raise ValueError("unexpected trade %r on %s" % (t, d))
            if unit is None:
                unit = u
            elif unit != u:
                raise ValueError("mixed units in one line")
            rows.append((_date(d), sd, "", float(val)))
    rows.sort(key=lambda r: r[0])
    return rows, unit, skipped


def add_rows(fam, lid, label, rows, unit, base=None, note=""):
    LINES.append({"id": lid, "fam": fam, "label": label, "unit": unit, "rows": rows, "base": base,
                  "kind": "MOD" if base else "line", "note": note})


def add(fam, lid, label, res, base=None, note="", equity=100000.0):
    rows, unit, skipped = convert(res, equity)
    if skipped:
        note = (note + "; " if note else "") + "%d trade(s) with entry = stop left out" % skipped
    if not rows:
        NOT_SCORED.append((fam, "%s %s" % (lid, label), "no trades produced"))
        return
    add_rows(fam, lid, label, rows, unit, base, note)


def family(fam, name):
    """Decorator: run one family's builder; a failure lists the family as not scored with the error."""
    def wrap(fn):
        def run():
            n0 = len(LINES)
            log("start %s %s" % (fam, name))
            try:
                fn()
            except Exception as exc:  # the family is reported, the packet goes on
                del LINES[n0:]
                NOT_SCORED.append((fam, name, "error while rebuilding: %s: %s" % (type(exc).__name__, exc)))
                traceback.print_exc()
            log("done %s %s: %d line(s)" % (fam, name, len(LINES) - n0))
        run.__name__ = fn.__name__
        return run
    return wrap


# ---------------------------------------------------------------- shared data

_D = {}


def qqq():
    if "q" not in _D:
        days, prev = ie.load("QQQ")
        _D["q"] = (days, prev, [d for d, _ in days])
    return _D["q"]


def daily():
    if "daily" not in _D:
        _D["daily"] = json.load(open(os.path.join(ie.ROOT, "qqq", "QQQ-daily.json")))
    return _D["daily"]


def c2data():
    if "c2" not in _D:
        import card2_stop_target as c2
        days, prev, _ = qqq()
        _D["c2"] = c2.signals(days, prev)
    return _D["c2"]


def vix_prev():
    if "vp" not in _D:
        vix = json.load(open(os.path.join(ie.ROOT, "vix_daily.json")))
        keys = sorted(vix)
        out, j = {}, 0
        for d in qqq()[2]:
            ds = d.isoformat()
            while j < len(keys) and keys[j] < ds:
                j += 1
            out[d] = vix[keys[j - 1]] if j > 0 else None
        _D["vp"] = out
    return _D["vp"]


def line_trades(lid):
    for x in LINES:
        if x["id"] == lid:
            return x
    return None


# ---------------------------------------------------------------- POOL (batches 1..39 and named near misses)


@family("POOL", "pool_series lines (batches 1..39, near-miss members, Card 2 / Card 46 / O1 bases)")
def fam_pool():
    import pool_series as ps
    recs = ps._compute()
    _D["pool_recs"] = recs
    nmatch = sum(1 for r in recs if r["match"])
    LOG.append("pool_series: %d lines rebuilt, %d MATCH their printed 1 cent total and t, %d duplicates; builders"
               " failed: %s" % (len(recs), nmatch, sum(1 for r in recs if r["dup_of"]),
                                ", ".join(n for n, _e in ps._ERRORS) or "none"))
    for name, err in ps._ERRORS:
        NOT_SCORED.append(("POOL", name, "pool builder failed: %s" % err))
    for r in recs:
        if r["dup_of"]:
            continue
        fam = POOL_FAM_ID.get(r["id"]) or POOL_FAM.get(r["batch"], "B?")
        note = "pool check %s (rebuilt %+.1f%% t %.2f vs printed %+.1f%% t %.2f)" % (
            "MATCH" if r["match"] else "MISMATCH", r["total"], r["t"], r["printed"][0], r["printed"][1])
        add(fam, r["id"], r["label"], r["trades"], base=POOL_BASE.get(r["id"]), note=note)


# ---------------------------------------------------------------- A10: MIX-A / MIX-N (batch 40)


@family("A10", "MIX-A / MIX-N (batch 40), the mix as one daily row, and its mirror members")
def fam_mix():
    import pool_series as ps
    import run_batch40 as b40
    base = ps.build()
    days = ps.qqq_days()
    pre = [d for d in days if d < b40.SPLIT]
    full = b40.with_mirrors(base)
    near = {k: v for k, v in full.items() if not v.get("incumbent")}
    have = {x["id"] for x in LINES}
    for name, pool in (("MIX-N", near), ("MIX-A", full)):
        chosen = b40.select(pool, pre)
        w = b40.weights(chosen)
        if not w:
            NOT_SCORED.append(("A10", name, "no member reached the selection threshold"))
            continue
        tot = {}
        for k, wk in w.items():
            for d, v in pool[k]["trades"].items():
                tot[d] = tot.get(d, 0.0) + ie.day_return([(e, x, s * wk) for e, x, s in v], COMM, SLIP)
            if k.endswith("~mirror") and k not in have:
                have.add(k)
                add("A10", k, "mirror of " + pool[k]["label"] + " (%s member)" % name, pool[k]["trades"])
        rows = [(_date(d), 0, "", 1e4 * r) for d, r in sorted(tot.items())]
        add_rows("A10", name, "%s mix of %d members (%s); one row per day with a member trade, bp" % (
            name, len(w), ", ".join(sorted(w))), rows, "bp", note="a daily portfolio row, not a single trade")


# ---------------------------------------------------------------- A1: Card 2 versions (run_card2.py)


@family("A1", "Card 2 noise band versions (run_card2.py: long-only, 2% vol target <= 4x)")
def fam_card2():
    days, prev, _ = qqq()
    data = c2data()
    size = {}
    daily_r = []
    sigd = {d for d, _b, _c, _t in data}
    for d, bars in days:
        ds = d.isoformat()
        if d in sigd:
            s = 1.0
            if len(daily_r) >= 14:
                last = daily_r[-14:]
                mu = sum(last) / 14
                vol = (sum((x - mu) ** 2 for x in last) / 13) ** 0.5 or 1e-9
                s = min(4.0, 0.02 / vol)
            size[d] = s
        if ds in prev:
            daily_r.append(bars[-1][4] / prev[ds][0] - 1)
    for lid, lo, vt in (("card2_LO", True, False), ("card2_VT", False, True), ("card2_LO_VT", True, True)):
        res = {}
        for d, bars, _c, tg in data:
            t = [(max(0.0, x) if lo else x) * (size[d] if vt else 1.0) for x in tg]
            tr = ie.run_positions(bars, t, "next_open")
            if tr:
                res[d] = tr
        add("A1", lid, "Card 2 %s%s" % ("long-only " if lo else "", "2%% vol target <= 4x" if vt else "1x"), res,
            base="card2")


# ---------------------------------------------------------------- A2: Card 2 execution (batches 29, 54)


@family("A2", "Card 2 limit entries X2a / X2b and market-on-close X4 (batch 29)")
def fam_b29():
    import run_batch29 as b29
    data = c2data()
    yc = b29.yahoo_close("QQQ")
    for lid, kw in (("b29_X2a_w1", dict(mode="X2a", w=1)), ("b29_X2b_w1", dict(mode="X2b", w=1)),
                    ("b29_X2a_w5", dict(mode="X2a", w=5)), ("b29_X2b_w5", dict(mode="X2b", w=5)),
                    ("b29_X4", dict(yclose=yc))):
        rows = []
        for d, bars, _c, tg in data:
            cp = kw["yclose"].get(d) if "yclose" in kw else None
            k2 = {k: v for k, v in kw.items() if k != "yclose"}
            tr, _st = b29.sim_day(bars, tg, close_px=cp, **k2)
            for t in tr:
                rows.append((d, 1 if t[2] > 0 else -1, "", 1e4 * b29.leg_return([t])))
        add_rows("A2", lid, "b29 Card 2 %s (batch's own leg costs)" % lid[4:], rows, "bp", base="card2")


@family("A2", "Card 2 pullback entry PB (batch 54, desk book)")
def fam_b54():
    import run_batch54 as b54
    rows, _alld = b54.card2_trades("QQQ")
    early = [r for r in rows if r[0].year <= 2022]
    pick = {}
    for n in (2, 3):
        acc = 1.0
        for v in b54.delayed(early, n=n).values():
            acc *= 1 + ie.day_return(v, COMM, 0.01)
        pick[n] = acc - 1
    N = max(pick, key=lambda n: pick[n])
    add("A2", "b54_plain", "b54 plain Card 2 from the desk book (base of PB)", b54.delayed(rows, mode="plain"))
    add("A2", "b54_PB", "b54 PB pullback entry, N=%d (chosen on 2016-2022 as the script does), cap 30 min" % N,
        b54.delayed(rows, n=N), base="b54_plain")


# ---------------------------------------------------------------- A3: Mauricio v1 / v2


@family("A3", "Mauricio v1 (card2_stop_target J1 / J2 / OV) and v2 scale-out (card2_scale_out)")
def fam_mauricio():
    import card2_scale_out as so
    import card2_stop_target as c2
    data = c2data()
    for sp, tp in ((0.01, 0.02), (0.005, 0.01), (0.0075, 0.015)):
        for mode in ("J1", "J2", "OV"):
            res, _h = c2.run(data, sp, tp, mode)
            tag = " = Mauricio v1" if (mode == "J2" and sp == 0.01) else ""
            add("A3", "maur_%s_%g_%g" % (mode, sp * 100, tp * 100),
                "Card 2 %s stop %.2f%% / target %.2f%%%s" % (mode, sp * 100, tp * 100, tag), res)
    for t1, t2, sp in ((0.005, 0.01, 0.005), (0.003, 0.006, 0.005), (0.0075, 0.015, 0.005)):
        for rc in (True, False):
            for re_ in (False, True):
                res, _k = so.run(data, t1, t2, sp, rc, re_)
                add("A3", "maur2_%g_%s_%s" % (t1 * 100, "chk" if rc else "cls", "re" if re_ else "1"),
                    "Mauricio v2 targets %.2f%% / %.2f%%, runner %s, %s" % (
                        t1 * 100, t2 * 100, "+check exit" if rc else "to close", "re-entry" if re_ else "1 a day"),
                    res)


# ---------------------------------------------------------------- A6 / B51: Card 46 family in $ at $100 risk


@family("A6", "Card 46 at $100 risk: base, re-entries B/C/D (card46_reentry), OX-1 (batch 47), OF-1 / OF-2 (batch 48)")
def fam_card46():
    import card46_reentry as c46r
    import run_batch47 as b47
    import run_batch48 as b48
    days, prev, _ = qqq()
    dl = daily()
    add("A6", "card46_usd", "Card 46 as tested (card46_multi A, one trade a day)", c46r.card46_multi(days, dl))
    for lid, until, mx in (("c46_B", "10:30", 2), ("c46_C", "10:30", 99), ("c46_D", "15:00", 99)):
        add("A6", lid, "Card 46 %s re-entries (until %s, max %d)" % (lid[-1], until, mx),
            c46r.card46_multi(days, dl, until, mx), base="card46_usd")
    bd = b47.daily_rows("QQQ")
    nr = b47.nr_gate(bd)
    plain = b47.stretch_trades(days, bd, nr)
    base = "card46_usd"
    if convert(plain)[0] != line_trades("card46_usd")["rows"]:
        add("A6", "b47_C46", "b47 plain Card 46 (stretch_trades, the OX / OF control)", plain)
        base = "b47_C46"
    for n in b47.NS:
        add("A6", "b47_OX1_N%d" % n, "b47 OX-1 Card 46 + %d-day channel filter" % n,
            b47.stretch_trades(days, bd, nr, b47.channel_ok(bd, n)), base=base)
    ft = b48.flow_tables(days)
    add("A6", "b48_OF1", "b48 OF-1 Card 46 + net flow", b47.stretch_trades(days, bd, nr, b48.of1_ok(days, ft)),
        base=base)
    add("A6", "b48_OF2", "b48 OF-2 Card 46 + whale minute", b47.stretch_trades(days, bd, nr, b48.of2_ok(days, ft)),
        base=base)
    add("A1", "b48_C2", "b48 plain Card 2 (research engine, 1x; base of OF-3)", b48.card2_flow(days, prev, ft, None))
    add("A1", "b48_OF3", "b48 OF-3 Card 2 + 30-minute net flow", b48.card2_flow(days, prev, ft, "with"),
        base="b48_C2")
    add("B52", "b48_CAM5", "b48 CAM5 Camarilla H4/L4 breakout, 5-minute closes", b48.camarilla5(days, prev))


@family("B51", "Oxford Strat OX-2 stretch after wide days, OX-3 Smash Day (batch 47)")
def fam_ox():
    import run_batch47 as b47
    days, _prev, _ = qqq()
    bd = b47.daily_rows("QQQ")
    add("B51", "b47_OX2", "b47 OX-2 stretch after wide-range days (Y=20)", b47.stretch_trades(days, bd, b47.wide_gate(bd)))
    add("B51", "b47_OX2_rev", "b47 OX-2 reversal only (Scenario 1)",
        b47.stretch_trades(days, bd, b47.wide_gate(bd), b47.scenario_ok(bd, True)), base="b47_OX2")
    add("B51", "b47_OX2_cont", "b47 OX-2 continuation only (Scenario 2)",
        b47.stretch_trades(days, bd, b47.wide_gate(bd), b47.scenario_ok(bd, False)), base="b47_OX2")
    add("B51", "b47_OX2_Y10", "b47 OX-2 Y=10", b47.stretch_trades(days, bd, b47.wide_gate(bd, 10)))
    add("B51", "b47_OX2_Y40", "b47 OX-2 Y=40", b47.stretch_trades(days, bd, b47.wide_gate(bd, 40)))
    add("B51", "b47_OX3", "b47 OX-3 Smash Day, same day (1x)", b47.smash(days, bd))
    add("B51", "b47_OX3_T20", "b47 OX-3 with 20-day trend filter", b47.smash(days, bd, trend=20), base="b47_OX3")


@family("A6", "Card 46 variant grid: the card and the five one-change entry modes (card46_variants)")
def fam_c46var():
    import card46_variants as cv
    cv.DAYS = cv.build()
    for e in cv.ENTRY:
        v = (1.0, 60, "narrow", e, "band", True)
        rows = []
        for d in cv.DAYS:
            r = cv.sim(d, v)
            if r:
                rows.append((_date(d["d"]), 0, "", 1e4 * r))
        add_rows("A6", "c46v_%s" % e, "card46_variants entry=%s (else the card)%s" % (
            e, " = the card" if e == "touch" else ""), rows, "bp",
            base=None if e == "touch" else "c46v_touch", note="one row per day (one trade a day), bp of account")


@family("A6", "walk-forward learners on Cards 2 and 46 (walkforward_learn: skip, logistic)")
def fam_wfl():
    import walkforward_learn as wl
    rows = wl.collect()
    for card, tag in (("i2-noise-band-qqq", "C2"), ("i46-narrow-range-orb-qqq", "C46")):
        rs = sorted([r for r in rows if r["card"] == card], key=lambda r: r["date"])
        years = sorted({r["year"] for r in rs})
        out = {"base": [], "skip": [], "logistic": []}
        for y in [y for y in years if y >= wl.FIRST_TEST]:
            train = [r for r in rs if r["year"] < y]
            test = [r for r in rs if r["year"] == y]
            ks, _ds = wl.learn_skip(train)
            kl, _dl = wl.learn_logistic(train)
            for k, keep in (("base", lambda r: True), ("skip", ks), ("logistic", kl)):
                out[k] += [(_date(r["date"]), 1 if r["f"]["long"] else -1, "", 1e4 * r["ret"]) for r in test if keep(r)]
        b = "wfl_%s_base" % tag
        add_rows("A6", b, "walkforward_learn %s, every trade of the test years %d+" % (tag, wl.FIRST_TEST),
                 out["base"], "bp")
        for k in ("skip", "logistic"):
            add_rows("A6", "wfl_%s_%s" % (tag, k), "walkforward_learn %s %s learner (test years)" % (tag, k),
                     out[k], "bp", base=b)


# ---------------------------------------------------------------- B1: Card 4


@family("B1", "Card 4 VWAP cross (index_engine.card4_targets)")
def fam_card4():
    days, _prev, _ = qqq()
    for fill in ("close", "next_open"):
        res = {}
        for d, bars in days:
            tr = ie.run_positions(bars, ie.card4_targets(bars), fill)
            if tr:
                res[d] = tr
        add("B1", "card4_%s" % fill, "Card 4 VWAP cross, fill at the %s" % fill.replace("_", " "), res,
            equity=25000.0)


# ---------------------------------------------------------------- B3, B4: run_qqq_more


@family("B3", "Cards 37, 38, 39, 41 and the Fed-day lines (run_qqq_more)")
def fam_qqq_more():
    import run_qqq_more as rq
    days, _prev, _ = qqq()
    fomc = set(json.load(open(os.path.join(ie.ROOT, "fomc.json"))))
    add("B4", "fed_rev", "Fed-day reversal 13:50 -> close", rq.fed_reversal(days, fomc))
    add("B4", "fed_drift", "Fed-morning drift 09:30 -> 13:59", rq.fed_drift(days, fomc))
    add("B3", "card41", "Card 41 VWAP 5 closes", rq.card41(days))
    add("B3", "card37", "Card 37 15-minute ORB to the close", rq.range_breakout(days, 15, "09:45"))
    add("B3", "card38", "Card 38 first-hour breakout", rq.range_breakout(days, 60, "10:30"))
    add("B3", "card39", "Card 39 prior-day high/low, 5-minute close, 2R", rq.card39(days, daily()))


# ---------------------------------------------------------------- B5 .. B9: library ORB / profile / CRT / SMC


@family("B5", "Pat ORB A, B, C, E, F, G (run_pat_orb)")
def fam_pat():
    import run_pat_orb as po
    days, _prev, _ = qqq()
    for tag, kw in (("A", dict(entry_mode="retest", part=0.3)), ("B", dict(entry_mode="midline", part=0.3)),
                    ("C", dict(entry_mode="retest", part=0.0)),
                    ("E", dict(entry_mode="retest", part=0.3, use_ema=True)),
                    ("F", dict(entry_mode="retest", part=0.3, use_bias=True)),
                    ("G", dict(entry_mode="retest", part=0.3, use_ema=True, use_bias=True))):
        add("B5", "pat_%s" % tag, "Pat %s %s" % (tag, ", ".join("%s=%s" % kv for kv in sorted(kw.items()))),
            po.pat_days(days, daily(), **kw), base=None if tag in ("A", "B", "C") else "pat_A")


@family("B6", "FVG ORB A, B (run_fvg_orb)")
def fam_fvg():
    import run_fvg_orb as fv
    days, _prev, _ = qqq()
    for tag, retest in (("A", False), ("B", True)):
        res = {}
        for d, bars in days:
            x = fv.fvg_day(d, bars, retest)
            if x:
                res[d] = x
        add("B6", "fvg_%s" % tag, "FVG breakout %s%s" % (tag, " (with retests)" if retest else ""), res)


@family("B7", "Fabio profile models 1, 2 and bootcamp T1, T2, T3 (run_profile_models, run_fabio_bootcamp)")
def fam_fabio():
    import run_fabio_bootcamp as fb
    import run_profile_models as pm
    days, _prev, _ = qqq()
    profs, prv = {}, None
    for d, bars in days:
        if prv is not None:
            profs[d] = prv
        prv = pm.profile(bars)
    for lid, fn, be_r, months in (("fab1_be", pm.model1, 1.0, None), ("fab1_nobe", pm.model1, 0, None),
                                  ("fab2_be", pm.model2, 1.0, None), ("fab2_nobe", pm.model2, 0, None),
                                  ("fab2_mayaug", pm.model2, 1.0, (5, 6, 7, 8))):
        res = {}
        for d, bars in days:
            if d in profs and len(bars) >= 200 and (months is None or d.month in months):
                x = fn(d, bars, profs[d], be_r)
                if x:
                    res[d] = x
        add("B7", lid, "Fabio model %s, %s%s" % (lid[3], "break-even at 1R" if be_r else "no break-even",
                                                  ", May-August only" if months else ""), res)
    P = [fb.prof(bars, 0.0005) if len(bars) >= 200 else None for _, bars in days]

    def ok(i):
        return all(P[j] is not None for j in range(i - 3, i)) and len(days[i][1]) >= 200
    for lid, be_r in (("boot_T1_be", 1.0), ("boot_T1_nobe", 0)):
        res = {}
        for i in range(3, len(days)):
            if ok(i):
                x = fb.t1(days[i][0], days[i][1], P[i - 1], P[i - 2], True, be_r)
                if x:
                    res[days[i][0]] = x
        add("B7", lid, "bootcamp T1 locked value + bias, %s" % ("BE at 1R" if be_r else "no BE"), res)
    res = {}
    for i in range(3, len(days)):
        if ok(i):
            x = fb.t2(days[i][0], days[i][1], (P[i - 1], P[i - 2], P[i - 3]), True)
            if x:
                res[days[i][0]] = x
    add("B7", "boot_T2", "bootcamp T2 stacked, open outside merged value", res)
    for lid, filt, at_poc in (("boot_T3", False, False), ("boot_T3_bias", True, False), ("boot_T3_poc", False, True)):
        res = {}
        for i in range(3, len(days)):
            if ok(i):
                b = fb.migration(P[i - 1], P[i - 2]) if filt else None
                if filt and not b:
                    continue
                tr = fb.t3(days[i][0], days[i][1], b, at_poc)
                if tr:
                    res[days[i][0]] = tr
        add("B7", lid, "bootcamp T3 value migration%s" % (
            " + daily bias" if filt else (", entry at the candle POC" if at_poc else ", every signal")), res,
            base=None if lid == "boot_T3" else "boot_T3")


@family("B8", "CRT three-candle (run_crt)")
def fam_crt():
    import run_crt as cr
    days, _prev, _ = qqq()
    for lid, kw in (("crt_direct", {}), ("crt_rebreak", dict(rebreak=True)), ("crt_15", dict(tfs=(15,))),
                    ("crt_30", dict(tfs=(30,))), ("crt_60", dict(tfs=(60,))), ("crt_bias", dict(bias=True)),
                    ("crt_full", dict(rebreak=True, bias=True, skip_mon=True)), ("crt_inverse", dict(inverse=True))):
        res = {}
        for i in range(1, len(days)):
            x = cr.crt_day(days[i][0], days[i][1], days[i - 1][1], **kw)
            if x:
                res[days[i][0]] = x
        add("B8", lid, "CRT %s" % (", ".join("%s=%s" % kv for kv in sorted(kw.items())) or "direct break, 15/30/60"),
            res)


@family("B9", "SMC change of character + FVG (run_smc_choch)")
def fam_smc():
    import run_smc_choch as sm
    days, _prev, _ = qqq()
    for lid, kw in (("smc_base", dict(be=True, poi=False, sweep=False)), ("smc_nobe", dict(be=False, poi=False, sweep=False)),
                    ("smc_poi", dict(be=True, poi=True, sweep=False)), ("smc_sweep", dict(be=True, poi=False, sweep=True)),
                    ("smc_all", dict(be=True, poi=True, sweep=True)),
                    ("smc_2R", dict(be=True, poi=False, sweep=False, target_r=2.0))):
        res = {}
        for i in range(1, len(days)):
            x = sm.smc_day(days[i][0], days[i][1], days[i - 1][1], **kw)
            if x:
                res[days[i][0]] = x
        add("B9", lid, "SMC %s" % ", ".join("%s=%s" % kv for kv in sorted(kw.items())), res)


# ---------------------------------------------------------------- B12 and other split filters (batches 1, 2, 3, 7, 10, 16, 24)


@family("B12", "split filters on Cards 2 / 46: VIX (E), calendar (G), 200/50-day trend (K3), check time (T1), weekday (T2)")
def fam_b12():
    import run_batch10 as b10
    import run_batch2 as b2
    import run_batch3 as b3
    days, prev, alld = qqq()
    c2t = line_trades("card2")
    c46 = line_trades("card46_usd")
    if c2t is None or c46 is None:
        raise RuntimeError("Card 2 (pool) or Card 46 ($) base line missing")
    vp = vix_prev()

    def split(fam, base, lid, label, keep):
        rows = [r for r in base["rows"] if keep(r[0], r[1])]
        add_rows(fam, lid, label, rows, base["unit"], base=base["id"])
    for nm, b in (("C2", c2t), ("C46", c46)):
        for lvl in (20, 25):
            split("B12", b, "E_%s_vix_lt%d" % (nm, lvl), "%s, VIX (previous close) < %d" % (nm, lvl),
                  lambda d, s, lv=lvl: vp.get(d) is not None and vp[d] < lv)
            split("B12", b, "E_%s_vix_ge%d" % (nm, lvl), "%s, VIX (previous close) >= %d" % (nm, lvl),
                  lambda d, s, lv=lvl: vp.get(d) is not None and vp[d] >= lv)
    fl = b2.calendar_flags(alld)
    for nm, b in (("C2", c2t), ("C46", c46)):
        for tag in ("opex Friday", "last day of month", "first day of month", "day before a holiday"):
            k = tag.replace(" ", "_")
            split("B12", b, "G_%s_%s" % (nm, k), "%s on %s" % (nm, tag), lambda d, s, t=tag: t in fl.get(d, ()))
            split("B12", b, "G_%s_NOT_%s" % (nm, k), "%s NOT on %s" % (nm, tag),
                  lambda d, s, t=tag: t not in fl.get(d, ()))
    dl = daily()
    for n in (200, 50):
        tr = b3.trend_ok(dl, n)
        for nm, b in (("C2", c2t), ("C46", c46)):
            split("B12", b, "K3_%s_with%d" % (nm, n), "%s with the %d-day trend" % (nm, n),
                  lambda d, s, tr=tr: tr.get(d.isoformat(), 0) == s)
            split("B12", b, "K3_%s_against%d" % (nm, n), "%s against the %d-day trend" % (nm, n),
                  lambda d, s, tr=tr: tr.get(d.isoformat(), 0) == -s)
    parts = {"morning": [], "midday": [], "afternoon": []}
    for d, bars, _c, tg in c2data():
        for ei, e, x, size in b10.timed_positions(bars, tg):
            hm = cm.ny_hm(bars[ei][0] + 60)
            parts[b10.bucket(bars, ei)].append((d, 1 if size > 0 else -1, "%02d:%02d" % (hm // 100, hm % 100),
                                                1e4 * ie.day_return([(e, x, size)], COMM, SLIP)))
    for k, rows in parts.items():
        add_rows("B12", "T1_C2_%s" % k, "Card 2 entries in the %s (b10 bucket)" % k, rows, "bp", base="card2")
    for nm, b in (("C2", c2t), ("C46", c46)):
        for wd, wname in enumerate(b10.DAYS):
            split("B12", b, "T2_%s_%s" % (nm, wname[:3]), "%s on %s" % (nm, wname),
                  lambda d, s, w=wd: d.weekday() == w)
    z1 = line_trades("b16_Z1")
    if z1 is not None:
        split("B27", z1, "Z1v_vix_ge20", "b16 Z1 on days VIX >= 20", lambda d, s: vp.get(d) is not None and vp[d] >= 20)
        split("B27", z1, "Z1v_vix_lt20", "b16 Z1 on days VIX < 20", lambda d, s: vp.get(d) is not None and vp[d] < 20)


@family("B2", "N4 / N4c: N2 on big-five agree days and on the other days (batch 7 info)")
def fam_n4():
    import run_batch6 as b6
    days, _prev, _ = qqq()
    import pool_series as ps
    n2 = b6.atr_stop(days, daily())
    yes, no = b6.agree_days(days)
    # sized as the pool sizes b6_N2 (1% risk, at most 4x), so the lines are in bp like their base
    add("B2", "b7_N4", "b7 N4 N2 on big-five agree days", ps._conv({d: v for d, v in n2.items() if d in yes}),
        base="b6_N2")
    add("B2", "b7_N4c", "b7 N4c N2 on the other days", ps._conv({d: v for d, v in n2.items() if d in no}),
        base="b6_N2")


@family("A4", "O1 robustness R4 / R5 / R6 (batch 24 information lines)")
def fam_r456():
    import run_batch24 as b24
    days, prev, _ = qqq()
    add("A4", "b24_R4", "b24 R4 O1 leverage cap 1x", b24.ob(days, prev, lev=1.0), base="o1")
    add("A4", "b24_R5", "b24 R5 O1 long only", b24.ob(days, prev, long_only=True), base="o1")
    add("A4", "b24_R6", "b24 R6 O1 with Card 2's VWAP rule", b24.ob(days, prev, vwap=True), base="o1")


# ---------------------------------------------------------------- batches 41..62


@family("B47", "Architect / Ticker set: RD (41), GF3 (42), OC (43), FH (44), LH (45)")
def fam_b41_45():
    import run_batch41 as b41
    import run_batch42 as b42
    import run_batch43 as b43
    import run_batch44 as b44
    import run_batch45 as b45
    days, prev, _ = qqq()
    rows = b41.load_y("QQQ")
    sig = b41.signals(rows)
    add("B47", "b41_RD", "b41 RD reversal day after a 4-day slide (daily bars)", b41.build(rows, sig))
    add("B47", "b41_RD_nostop", "b41 RD no stop", b41.build(rows, sig, use_stop=False), base="b41_RD")
    add("B47", "b41_RD_close", "b41 RD streak of falling closes", b41.build(rows, b41.signals(rows, by="close")))
    add("B47", "b41_RD_5d", "b41 RD 5-day streak", b41.build(rows, b41.signals(rows, n=5)))
    add("B47", "b41_RD_hold3", "b41 RD held up to 3 days (flat each night)", b41.build(rows, sig, hold=3),
        base="b41_RD")
    add("B47", "b42_GF3", "b42 GF3 three-day run, extreme close, fade the gap", b42.run(days, prev))
    add("B47", "b42_GF3_tubbs", "b42 GF3 with Tubbs's last-hour bulge", b42.run(days, prev, tubbs=True), base="b42_GF3")
    add("B47", "b42_GF3_gap05", "b42 GF3 gaps of at least 0.5%", b42.run(days, prev, gap=0.005), base="b42_GF3")
    add("B47", "b42_literal", "b42 the Architect's literal long rule", b42.run(days, prev, "literal"))
    add("B47", "b43_OC", "b43 OC 1 p.m., below the prior close and dull: buy", b43.run(days, prev))
    add("B47", "b43_OC_1230", "b43 OC 12:30 entry, 10:30-12:29 window", b43.run(days, prev, "12:30", "10:30"))
    add("B47", "b43_OC_nostop", "b43 OC no stop", b43.run(days, prev, use_stop=False), base="b43_OC")
    add("B47", "b43_OC_vol", "b43 OC volume test only", b43.run(days, prev, mode="vol"))
    add("B47", "b43_OC_rng", "b43 OC range test only", b43.run(days, prev, mode="rng"))
    add("B47", "b43_OC_above", "b43 OC dull days ABOVE the prior close", b43.run(days, prev, mode="above"))
    s44 = b44.signals(days)
    add("B47", "b44_FH", "b44 FH fade a sharp first hour, 10:30 to close", b44.run(days, s44))
    add("B47", "b44_FH_nostop", "b44 FH no stop", b44.run(days, s44, use_stop=False), base="b44_FH")
    add("B47", "b44_FH_k1", "b44 FH threshold 1.0 x", b44.run(days, b44.signals(days, 1.0)))
    add("B47", "b44_FH_k2", "b44 FH threshold 2.0 x", b44.run(days, b44.signals(days, 2.0)))
    add("B47", "b44_FH_mirror", "b44 FH mirror (follow the sharp first hour)", b44.run(days, s44, flip=-1))
    add("B47", "b45_LH", "b45 LH strong last hour, trendless day -> next morning", b45.run(days))
    add("B47", "b45_LH_close", "b45 LH held to the close", b45.run(days, to_close=True), base="b45_LH")
    add("B47", "b45_LH_notrend", "b45 LH no trend filter", b45.run(days, use_trend=False), base="b45_LH")
    add("B47", "b45_arch", "b45 Architect: closed at the bottom -> long", b45.run(days, mode="arch"))


@family("B48", "gap-failure short GF and ORB pullback to the profile PB (batch 46)")
def fam_b46():
    import run_batch46 as b46
    days, prev, _ = qqq()
    up = b46.prior_up("QQQ")
    add("B48", "b46_GF", "b46 GF gap failure short at 10:00", b46.gf(days, prev, up))
    add("B48", "b46_GF_noon", "b46 GF out at 12:00", b46.gf(days, prev, up, exit_noon=True), base="b46_GF")
    add("B48", "b46_GF_bar2", "b46 GF second 5-minute bar", b46.gf(days, prev, up, second_bar=True))
    add("B49", "b46_PB", "b46 PB 15-min ORB break, pullback entry to the profile", b46.pb(days))


@family("B53", "hourly-open sweep and return HS (batch 49)")
def fam_b49():
    import run_batch49 as b49
    days, _prev, _ = qqq()
    add("B53", "b49_HS", "b49 HS hourly sweep, fade back to the hour open", b49.sweeps(days))
    add("B53", "b49_HS_break", "b49 HS continuation side", b49.sweeps(days, mode="break"))
    add("B53", "b49_HS_m0", "b49 HS sweep in minutes 0-9", b49.sweeps(days, bucket=(0, 9)), base="b49_HS")
    add("B53", "b49_HS_m10", "b49 HS sweep in minutes 10-19", b49.sweeps(days, bucket=(10, 19)), base="b49_HS")
    for hh in b49.HOURS:
        add("B53", "b49_HS_%s" % hh.replace(":", ""), "b49 HS hour %s only" % hh, b49.sweeps(days, hours=(hh,)),
            base="b49_HS")


@family("B29", "third-Friday morning short TF (batch 50)")
def fam_b50():
    import run_batch50 as b50
    days, prev, _ = qqq()
    add("B29", "b50_TF", "b50 TF third-Friday short 09:31 -> 12:00", b50.morning_short(days, prev))
    add("B29", "b50_TF_q", "b50 TF quarterly expiries only", b50.morning_short(days, prev, quarterly=True), base="b50_TF")
    add("B29", "b50_TF_gapup", "b50 TF only after an open above yesterday's close",
        b50.morning_short(days, prev, gap_up=True), base="b50_TF")
    add("B29", "b50_TF_open", "b50 TF short from the 09:30 open", b50.morning_short(days, prev, at_open=True))


@family("B54", "VIX settlement Wednesday fade VS (batch 51)")
def fam_b51():
    import run_batch51 as b51
    days, _prev, alld = qqq()
    sd = b51.settlement_days(alld)
    r, mv = b51.fade(days, sd)
    add("B54", "b51_VS", "b51 VS settlement-day fade 10:00 -> 12:00", r)
    add("B54", "b51_VS_close", "b51 VS out at the close", b51.fade(days, sd, exit_at="close")[0], base="b51_VS")
    early = sorted(v for d, v in mv.items() if d.year <= 2022)
    med = early[len(early) // 2]
    add("B54", "b51_VS_big", "b51 VS only |move| above the 2016-22 median", b51.fade(days, sd, min_abs=med)[0],
        base="b51_VS")


@family("B56", "morning up, buy the afternoon AU (batch 53)")
def fam_b53():
    import run_batch53 as b53
    days, _prev, _ = qqq()
    add("B56", "b53_AU", "b53 AU up at 10:39 -> buy 13:00, out at the close", b53.afternoon(days))
    add("B56", "b53_AU_down", "b53 AU days DOWN at 10:39, same buy", b53.afternoon(days, want=-1))
    add("B56", "b53_AU_react", "b53 AU with the react filter", b53.afternoon(days, react=True), base="b53_AU")
    add("B56", "b53_AU_1110", "b53 AU literal clock 11:10 / 13:30", b53.afternoon(days, "11:10", "13:30"))
    add("B56", "b53_AU_1101", "b53 AU proportional 11:01 / 14:03", b53.afternoon(days, "11:01", "14:03"))


@family("B57", "double top / bottom limit retest DT (batch 55, QQQ)")
def fam_b55():
    import run_batch55 as b55
    days, _prev, _ = qqq()
    add("B57", "b55_DT", "b55 DT double top/bottom limit retest", b55.run(days)[0])


@family("B58", "adaptive-k volatility breakout VB (batch 56)")
def fam_b56():
    import run_batch47 as b47
    import run_batch56 as b56
    days, _prev, _ = qqq()
    pre = b56.pre_open(b47.daily_rows("QQQ"))
    add("B58", "b56_VB", "b56 VB adaptive k + MA score, long, out 15:55", b56.breakout(days, pre))
    add("B58", "b56_VB_full", "b56 VB adaptive k, full size", b56.breakout(days, pre, True, False))
    add("B58", "b56_VB_k05s", "b56 VB k 0.5 with the score", b56.breakout(days, pre, False, True))


@family("B59", "TTM squeeze SQ (batch 57)")
def fam_b57():
    import run_batch57 as b57
    days, _prev, _ = qqq()
    add("B59", "b57_SQ", "b57 SQ TTM squeeze fire, 5-minute bars", b57.squeeze(days)[0])
    add("B59", "b57_SQ_min1", "b57 SQ fires without the 5-bar minimum", b57.squeeze(days, min_on=1)[0])
    add("B59", "b57_SQ_hold", "b57 SQ held to 15:55 (stop kept)", b57.squeeze(days, hold=True)[0], base="b57_SQ")


@family("B60", "pre-weekend / pre-holiday evening EV (batch 60)")
def fam_b60():
    import run_batch60 as b60
    days, _prev, _ = qqq()
    rs = b60.rows(days)
    x = b60.threshold(rs)
    add("B60", "b60_EV", "b60 EV pre-weekend evening 15:00 -> close", b60.ev(rs, x, True))
    add("B60", "b60_EVx", "b60 EVx opposite side, same days", b60.ev(rs, x, True, flip=True))


@family("B62", "Friday 30-minute ORB FO (batch 62)")
def fam_b62():
    import run_batch62 as b62
    days, _prev, _ = qqq()
    add("B62", "b62_FO", "b62 FO Friday 30-minute ORB, stop 1 range, to the close", b62.run(days, True))


# ---------------------------------------------------------------- not scored (fixed list, with reasons)

FIXED_NOT_SCORED = [
    ("A6", "card46_variants full 1,080-cell grid, its top-15 by training t and the walk-forward selector",
     "a parameter search, not named lines; the card and its five one-change entry modes are scored; the selector "
     "stitches a different grid cell each year and needs the whole grid run (4 processes) while three other runs "
     "share the 4 CPUs"),
    ("A6", "card46_preconditions (meta-labelling of Card 46 by 12 features in thirds, best single / pair)",
     "a feature study: about 36 tercile splits and their pairs picked on training, no rule adopted; scoring every "
     "cell would add hundreds of split lines with no named strategy"),
    ("A6", "Card 46 late fills and value-area skip 46V, TP grid (batch 82)", "batch 82 is outside packet 1 "
     "(batches 63..104 are packet 2)"),
    ("A4", "b24 R8 O1 before / after the noise-band paper", "a date split of the same O1 trades (no new rule)"),
    ("B62", "b62 HO (FO outside the author's sample)", "a date split of the same FO trades (no new rule)"),
    ("B2", "Card 36 (run_card36_46.card36_day)", "the same rule as batch 3 K1, scored in the pool (b3_K1)"),
    ("B29", "b50 info Card 42 open to close", "the same trades as pool b17_C42"),
    ("B33", "b48 info batch 19 P4b on 1-minute closes", "the same trades as pool b19_P4b"),
    ("A2", "b29 X1 / X3 delays other than 5 bars, X5 slippage grid", "sensitivity re-runs of the gated X1d5 / X3d5"
     " (scored in the pool) and cost-only re-runs of the same trades"),
    ("A1", "Card 2 cost variants (0, 0.1, 1, 2 cents) and 2024-05 / 2025-09 splits (run_card2.py)",
     "cost-only re-runs and date splits of the same trades"),
    ("A10", "MIX-A / MIX-N information mixes (equal weights, t >= 1.5, no mirrors)", "information re-weightings; the"
     " two gated mixes and their mirror members are scored"),
    ("B65", "stress_2_46 / combo_2_46 / barsize_robust", "information on Cards 2 and 46 (wild vs calm days, late "
     "fills, combined account, bar size); no new entry rule, and the combined account is a weighting of lines "
     "scored here"),
    ("B12", "b1 E VIX filter, b2 G calendar, b3 K3 trend, b10 T1 / T2", "scored as split filters (B12 rows)"),
    ("OUT", "batches 8, 9 (SPY part), 11, 12, 15, 20, 25, 33, 36, 52, 58, 61; batch 2 I, 10 T3, 35 MS13 / MS100, "
     "the stock / SPY information lines of 38-57", "out of scope: SPY, single stocks or analysis only"),
    ("B63", "library Card 26", "the band formula is missing; no script exists"),
]


# ---------------------------------------------------------------- scoring and output


def write_csvs():
    os.makedirs(OUTD, exist_ok=True)
    by = {}
    for x in LINES:
        by.setdefault((x["fam"], x["unit"]), []).append(x)
    for (fam, unit), xs in sorted(by.items()):
        path = os.path.join(OUTD, "p1_%s%s.csv" % (fam, "" if unit == "usd" else "_ret"))
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["line", "date", "side", "entry_time", "usd" if unit == "usd" else "ret"])
            for x in xs:
                for d, s, et, v in x["rows"]:
                    w.writerow([x["id"], d.isoformat(), s, et, "%.4f" % v if unit == "usd" else "%.8f" % (v / 1e4)])


def fnum(v, w=8, p=2):
    return ("%" + str(w) + "s") % "-" if v != v else ("%+" + str(w) + "." + str(p) + "f") % v


def table_rows(xs):
    out = []
    hdr = ("   %3s %-16s %-4s %-4s %5s %9s | %8s %8s %8s %8s | %6s %5s | %5s %8s | %s" % (
        "#", "line", "fam", "kind", "CHOPn", "CHOP tot", "dev/tr", "check/tr", "hold/tr", "ALL/tr", "t", "boot",
        "RT11n", "RT11/tr", "screen"))
    out.append(hdr)
    for i, x in enumerate(xs, 1):
        r = x["res"]
        c = lambda pn: r[("CHOP", pn)]  # noqa: E731
        ok, why = cs.screen(r)
        out.append("   %3d %-16s %-4s %-4s %5d %9.0f | %s %s %s %s | %6s %5s | %5d %s | %s" % (
            i, x["id"][:16], x["fam"], x["kind"], c("ALL")["n"], c("ALL")["tot"], fnum(c("dev")["avg"]),
            fnum(c("check")["avg"]), fnum(c("hold")["avg"]), fnum(c("ALL")["avg"]), fnum(c("ALL")["t"], 6),
            "%5.3f" % c("ALL")["boot"] if c("ALL")["boot"] == c("ALL")["boot"] else "    -",
            r[("RT11", "ALL")]["n"], fnum(r[("RT11", "ALL")]["avg"]),
            "PASS (candidate only)" if ok else "fail: " + "; ".join(why)))
    return out


def main():
    for fn in (fam_pool, fam_card2, fam_b29, fam_mauricio, fam_card46, fam_ox, fam_card4, fam_qqq_more, fam_pat,
               fam_fvg, fam_fabio, fam_crt, fam_smc, fam_b12, fam_r456, fam_b41_45, fam_b46, fam_b49, fam_b50,
               fam_b51, fam_b53, fam_b55, fam_b56, fam_b57, fam_b60, fam_b62, fam_mix, fam_n4, fam_b54, fam_wfl,
               fam_c46var):
        fn()
    NOT_SCORED.extend(FIXED_NOT_SCORED)
    labels = cs.load_labels()
    log("scoring %d lines" % len(LINES))
    for x in LINES:
        x["res"] = cs.score([(d, s, et, v) for d, s, et, v in x["rows"]], labels)
    write_csvs()
    ids = {x["id"]: x for x in LINES}
    key = lambda x: -x["res"][("CHOP", "ALL")]["avg"] if x["res"][("CHOP", "ALL")]["n"] else 1e9  # noqa: E731
    usd = sorted([x for x in LINES if x["unit"] == "usd"], key=key)
    bp = sorted([x for x in LINES if x["unit"] == "bp"], key=key)
    passes = [x for x in LINES if cs.screen(x["res"])[0]]
    o = []
    w = o.append
    w("CHOP-DAY SCOREBOARD, PHASE 2, PACKET 1: batches 1..62 and the library scripts (research/chop_scoreboard_p1.py)")
    w("Labels %s; periods dev 2016-2021, check 2022-2023, hold 2024-end; screen and statistics from"
      " research/chop_scoreboard.py, unchanged." % cs.LABEL_CSV)
    w("Lines scored: %d (%d in $ at $100 risk, %d in bp of the account; %d of them MOD = a filter / exit /"
      " execution change scored against its base line). PASSES: %d. Families or lines not scored: %d." % (
          len(LINES), len(usd), len(bp), sum(1 for x in LINES if x["kind"] == "MOD"), len(passes), len(NOT_SCORED)))
    w("Multiple testing: every line here counts toward the scoreboard's total. Under no edge about 1 line in 40"
      " clears a one-sided t >= 2 by luck, before the period and RT11 conditions; a PASS is a candidate for a"
      " pre-registered desk test, not a result.")
    w("Read the CHOP label with care: CHOP = the close ends near the open, mid-range. That favours fades and hurts"
      " momentum entries by construction; RT11 (known at 11:00) is the real-time check.")
    w("")
    for s in LOG:
        if s.startswith("pool_series"):
            w(s)
    w("")
    w("PASSES (all of: CHOP value per trade > 0 in dev, check and hold; CHOP t >= 2 over all periods; RT11 value per"
      " trade > 0):")
    if not passes:
        w("   none")
    for x in passes:
        w("   %-16s %-4s %s | %s" % (x["id"], x["unit"], x["label"], cs.headline(x["id"][:16], x["res"])))
    w("")
    w("TABLE A: lines in $ at the desk's $100 risk (risk-sized families), ranked by full-sample CHOP-day $ per trade")
    o.extend(table_rows(usd))
    w("")
    w("TABLE B: lines in bp of the account (fixed-size families and every pool line), ranked by full-sample CHOP-day bp"
      " per trade (pool lines sized at 1% risk: 100 bp = 1R)")
    o.extend(table_rows(bp))
    w("")
    w("TABLE C: MOD lines (filter / exit / execution change) against their base, CHOP-day value per trade over all"
      " periods (filtered - base), with RT11 and the other days for reference")
    w("   %-16s %-16s %-4s | %6s %6s %9s %9s %9s | %9s %9s %9s | %9s %9s" % (
        "line", "base", "unit", "CHOPn", "base n", "CHOP/tr", "base/tr", "diff", "RT11/tr", "base", "diff",
        "notCHOP/tr", "base"))
    for x in sorted([x for x in LINES if x["kind"] == "MOD"], key=lambda x: x["base"] + x["id"]):
        b = ids.get(x["base"])
        if b is None:
            w("   %-16s %-16s base line not scored" % (x["id"], x["base"]))
            continue
        if b["unit"] != x["unit"]:
            w("   %-16s %-16s units differ (%s vs %s): not compared" % (x["id"], x["base"], x["unit"], b["unit"]))
            continue
        r, rb = x["res"], b["res"]
        g = lambda rr, ls: rr[(ls, "ALL")]["avg"]  # noqa: E731
        w("   %-16s %-16s %-4s | %6d %6d %s %s %s | %s %s %s | %s %s" % (
            x["id"][:16], x["base"][:16], x["unit"], r[("CHOP", "ALL")]["n"], rb[("CHOP", "ALL")]["n"],
            fnum(g(r, "CHOP"), 9), fnum(g(rb, "CHOP"), 9), fnum(g(r, "CHOP") - g(rb, "CHOP"), 9),
            fnum(g(r, "RT11"), 9), fnum(g(rb, "RT11"), 9), fnum(g(r, "RT11") - g(rb, "RT11"), 9),
            fnum(g(r, "notCHOP"), 9), fnum(g(rb, "notCHOP"), 9)))
    w("")
    w("NOT SCORED (family, what, reason):")
    for fam, what, why in NOT_SCORED:
        w("   %-4s %s: %s" % (fam, what, why))
    w("")
    w("LINE INDEX (id, family, unit, label, notes):")
    for x in LINES:
        un = x["res"]["unlabelled"]
        w("   %-16s %-4s %-3s %s%s%s%s" % (x["id"], x["fam"], x["unit"], x["label"],
                                         " | base " + x["base"] if x["base"] else "",
                                         " | " + x["note"] if x["note"] else "",
                                         " | unlabelled trades %d (before the label file)" % un[0] if un[0] else ""))
    w("")
    w("HEADLINES (chop_scoreboard.headline format):")
    for x in usd + bp:
        w("   " + cs.headline(x["id"][:16], x["res"]))
    w("")
    w("FULL TABLES of the passes:")
    for x in passes:
        cs.print_table("%s (%s, %s)" % (x["id"], x["label"], x["unit"]), x["res"], "usd", w)
        w("")
    w("RUN LOG:")
    o.extend("   " + s for s in LOG)
    txt = "\n".join(o)
    with open(OUT_TXT, "w") as f:
        f.write(txt + "\n")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
