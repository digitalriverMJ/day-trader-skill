"""CHOP-DAY SCOREBOARD, PACKET 2: batches 63..104 scored with the pre-registered screen (research only).
Jose, Tue 15 Dec 2026: "look at every strategy we have that we've checked ... mathematically go through every single
one to see which one can help us to do these choppy days."

What this does. For every in-scope (QQQ / TQQQ, same-day) family of batches 63..104 it rebuilds the per-trade list
with the batch script's OWN trade functions (imported, never edited), then scores each line with
research/chop_scoreboard.py (imported, never edited): the frozen day labels (CHOP, RT11, T1), the frozen periods
(dev 2016-2021, check 2022-2023, hold 2024-), the statistics and the screen. Nothing is tuned and no variant is
added: the lines are exactly the versions each batch ran (its grids, chosen lines, info lines and filters).
Research only: no orders, no broker calls, no downloads; nothing here changes trader-desk/, research/jb1_bb.py, a
card, a scheduled task or research/chop_scoreboard.py.

UNITS (one per line, written in the output next to each line):
  $100R   $ at the desk's $100 risk: shares = floor(100 / |entry - stop|), P&L = side x (exit - entry) x shares
          minus the batch's own costs (1 cent a share slippage + $0.0035 a share commission each side, unless the
          batch used other costs, e.g. TQQQ batch 84: 1 cent a side). Used when the trade record carries the stop,
          or when the batch itself sized at $100 risk (98-102), or at 1% of $100,000 (Card 46 lines: $ / 10).
  $74sh   $ at the batch's fixed 74 QQQ shares (batches 85, 87, 93 and the batch 95 research-route lines), the
          batch's own costs. These records carry no stop, so no $100-risk figure without rework.
  bp      the trade's return on a $100,000 account at the batch's own size (1x unless said), in basis points,
          after the batch's own costs (index_engine.day_return at 1 cent; for $ books = $ / 10). Used when the
          record has no stop. Watcher turn records (batches 99, 100, 102 "flip" lines) are gross moves with no
          costs (marked "gross"); batch 103 day calls are $ on $10,000 notional after its costs = bp.
  A screen verdict holds within a line whatever its unit; values of different units are never compared.

FILTERS, GATES AND EXIT RULES (MOD lines). Each is scored on its own AND next to the line it was applied to (its
"base"); the output lists the CHOP-day difference (filtered minus base: $ or bp per trade, total, trades removed).

Usage (RESEARCH_DATA = the research data folder, as the batches use it):
  python3 -I research/chop_scoreboard_p2.py list
  RESEARCH_DATA=<dir> nice -n 10 python3 -I research/chop_scoreboard_p2.py run FAM [FAM ...]
      writes trader/research/chop_trades/p2_<FAM>.csv (outside git), one row per trade
  python3 -I research/chop_scoreboard_p2.py report
      reads every p2_*.csv and writes trader/research/chop_scoreboard_p2.txt (outside git)
"""
import contextlib
import csv
import datetime as dt
import io
import math
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(REPO, "trader-desk"))
import chop_scoreboard as cs  # noqa: E402

NY = ZoneInfo("America/New_York")
OUTDIR = os.path.join(REPO, "trader", "research", "chop_trades")
OUT_TXT = os.path.join(REPO, "trader", "research", "chop_scoreboard_p2.txt")
SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
COMM, SLIP = 0.0035, 0.01
FIELDS = ["line", "family", "batch", "unit", "kind", "base", "date", "side", "entry_time", "value"]


# ---------------------------------------------------------------- converters

def ets(ts):
    """HH:MM (New York) of an epoch, or '' when unknown."""
    if ts is None:
        return ""
    return dt.datetime.fromtimestamp(ts, NY).strftime("%H:%M")


def hmm(m):
    return "%02d:%02d" % (m // 60, m % 60) if m is not None else ""


def usd_r(e, x, side, stop, comm=COMM, slip=SLIP, minc=0.0):
    """$ at $100 risk (desk rule: floor(100 / stop distance) shares), the batch's costs. None if no shares."""
    dist = abs(e - stop)
    if dist <= 0:
        return None
    sh = math.floor(100.0 / dist + 1e-9)
    if sh < 1:
        return None
    return side * (x - e) * sh - 2 * slip * sh - 2 * max(minc, comm * sh)


def bp1x(e, x, size):
    """Return of one 1x trade on the $100,000 account in bp, the batches' own costs (1 cent + $0.0035)."""
    import index_engine as ie
    return ie.day_return([(e, x, size)], COMM, SLIP) * 1e4


def res_bp(res):
    """{date: [(entry, exit, size)]} -> [(date, side, '', bp)]."""
    out = []
    for d in sorted(res):
        for e, x, size in res[d]:
            out.append((d, 1 if size > 0 else -1, "", bp1x(e, x, size)))
    return out


def tr_usd(tr, keys=("entry", "exit", "side", "stop"), tkey="t"):
    """{date: trade dict} -> $100R rows."""
    ek, xk, sk, stk = keys
    out = []
    for d in sorted(tr):
        t = tr[d]
        v = usd_r(t[ek], t[xk], t[sk], t[stk])
        if v is not None:
            out.append((d, t[sk], ets(t.get(tkey)) if tkey else "", v))
    return out


def trb_usd(tr):
    """{date: (bars, [a dicts with e, px, x, side, stop])} (batches 72, 72b, 72c, 73, 81, 81b) -> $100R rows."""
    out = []
    for d in sorted(tr):
        bars, al = tr[d]
        for a in al:
            v = usd_r(a["px"], a["x"], a["side"], a["stop"])
            if v is not None:
                out.append((d, a["side"], ets(bars[a["e"]][0]) if a.get("e") is not None else "", v))
    return out


def L(name, fam, batch, unit, trades, kind="line", base=""):
    return {"name": name, "fam": fam, "batch": str(batch), "unit": unit, "kind": kind, "base": base,
            "trades": trades}


@contextlib.contextmanager
def quiet():
    with contextlib.redirect_stdout(io.StringIO()):
        yield


# ---------------------------------------------------------------- families (one function each)

def fam_b63():
    """C1/C3: S21-1 VWAP wave (both, trend, balance), S21-2 big red candles (+ mirror, 1-min), S21-3, S21-4."""
    import index_engine as ie
    import run_batch63 as b63
    days, _p = ie.load("QQQ")
    R = b63.build(days)
    out = []
    for k, nm in b63.NAMES.items():
        kind = "info" if nm.startswith("  ") else "line"
        out.append(L("b63 %s %s" % (k, nm.strip()), "b63", 63, "bp", res_bp(R[k]), kind))
    return out


def _m64_choose(cand):
    import run_batch64 as b64
    ch = []
    for gname, sts in b64.GROUPS:
        ok = [(k, v) for k, v in cand.items() if k[0] in sts and v[2] >= 50 and v[3]]
        if ok:
            ch.append(max(ok, key=lambda kv: kv[1][3]["t"])[0])
    return ch


def fam_b64():
    """A13: M short, E1/E2/E2F/E3 x drop x filter A-E (every version the batch ran), mirrors, no-neck."""
    import run_batch64 as b64
    ctxs, days, _prev = b64.contexts("QQQ")
    alld = [d for d, _ in days]
    byd = {c["d"]: c for c in ctxs}
    out, cand = [], {}

    def rows(res, tr, mirror=False):
        o = []
        for d in sorted(res):
            e, x, size = res[d][0]
            t = tr[d]
            stop = (2 * byd[d]["b5"][0][1] - t["stop"]) if mirror else t["stop"]
            v = usd_r(e, x, 1 if size > 0 else -1, stop)
            if v is not None:
                o.append((d, 1 if size > 0 else -1, "", v))
        return o
    for st in b64.STYLES:
        for D in b64.DROPS:
            base_res, base_tr = b64.collect(ctxs, D, st, "A")
            for f in b64.FILTERS:
                res = {d: v for d, v in base_res.items() if b64.filt_ok(byd[d], base_tr[d], f)}
                sa = b64.qstats(res, alld)[2]
                cand[(st, D, f)] = (res, {d: base_tr[d] for d in res}, sum(1 for d in res if d.year < 2023), sa)
                nm = "b64 M %s drop %.2f%% filter %s" % (st, D * 100, f)
                base = "" if f == "A" else "b64 M %s drop %.2f%% filter A" % (st, D * 100)
                out.append(L(nm, "b64", 64, "$100R", rows(res, cand[(st, D, f)][1]),
                             "grid" if f == "A" else "filter", base))
    for st, D, f in _m64_choose(cand):
        nm = "b64 M %s drop %.2f%% filter %s" % (st, D * 100, f)
        for x in out:
            if x["name"] == nm:
                x["kind"] = "chosen" if x["kind"] == "grid" else x["kind"] + ",chosen"
        mres, mtr = b64.collect(ctxs, D, st, f, mirror=True)
        out.append(L(nm + " | mirror W long", "b64", 64, "$100R", rows(mres, mtr, True), "info"))
        if st in ("E2", "E2F"):
            nres, ntr = b64.collect(ctxs, D, st, f, neck_rule=False)
            out.append(L(nm + " | without neck rule", "b64", 64, "$100R", rows(nres, ntr), "info"))
    return out


def _m66_rows(res, tr, C, mirror=False):
    byd = {c["d"]: c for c in C}
    o = []
    for d in sorted(res):
        e, x, size = res[d][0]
        t = tr[d]
        stop = (2 * byd[d]["bt"][0][1] - t["stop"]) if mirror else t["stop"]
        side = 1 if size > 0 else -1
        v = usd_r(e, x, side, stop)
        if v is not None:
            o.append((d, side, ets(t["t"]), v))
    return o


def fam_b66():
    """A13: M part 2, E4 retest and E2/E2F + RSI divergence (every version the batch ran), chosen mirrors."""
    import run_batch64 as b64
    import run_batch66 as b66
    C = {tf: b66.contexts("QQQ", tf) for tf in (5, 15)}
    alld = C[5][1]
    out, cand = [], {}
    b66.E4_STOP = getattr(b66, "E4_STOP", "high2")
    for gname, items in b66.GROUPS:
        for st, f in items:
            for tf in (5, 15):
                for D in b66.DROPS:
                    res, tr = b66.collect(C[tf][0], D, st, tf, f)
                    sa = b64.qstats(res, alld)[2]
                    cand[(gname, st, f, tf, D)] = (res, tr, sum(1 for d in res if d.year < 2023), sa)
                    out.append(L("b66 M %s filter %s %d-min drop %.2f%%" % (st, f, tf, D * 100), "b66", 66, "$100R",
                                 _m66_rows(res, tr, C[tf][0]), "grid"))
    for gname, _items in b66.GROUPS:
        ok = [(k, v) for k, v in cand.items() if k[0] == gname and v[2] >= 40 and v[3]]
        if not ok:
            continue
        (_g, st, f, tf, D), _v = max(ok, key=lambda kv: kv[1][3]["t"])
        nm = "b66 M %s filter %s %d-min drop %.2f%%" % (st, f, tf, D * 100)
        for x in out:
            if x["name"] == nm:
                x["kind"] = "chosen"
        mres, mtr = b66.collect(C[tf][0], D, st, tf, f, mirror=True)
        out.append(L(nm + " | mirror W long", "b66", 66, "$100R", _m66_rows(mres, mtr, C[tf][0], True), "info"))
    return out


def fam_b66b():
    """A13: M retest with a workable stop (retest / mid) x filter x tf x drop, chosen mirror."""
    import run_batch64 as b64
    import run_batch66 as b66
    C = {tf: b66.contexts("QQQ", tf) for tf in (5, 15)}
    alld = C[5][1]
    out, cand = [], {}
    for stop in ("retest", "mid"):
        b66.E4_STOP = stop
        for f in ("A", "R"):
            for tf in (5, 15):
                for D in b66.DROPS:
                    res, tr = b66.collect(C[tf][0], D, "E4", tf, f)
                    sa = b64.qstats(res, alld)[2]
                    cand[(stop, f, tf, D)] = (res, tr, sum(1 for d in res if d.year < 2023), sa)
                    out.append(L("b66b M retest stop %s filter %s %d-min drop %.2f%%" % (stop, f, tf, D * 100),
                                 "b66b", "66b", "$100R", _m66_rows(res, tr, C[tf][0]), "grid"))
    ok = [(k, v) for k, v in cand.items() if v[2] >= 40 and v[3]]
    if ok:
        (stop, f, tf, D), _v = max(ok, key=lambda kv: kv[1][3]["t"])
        nm = "b66b M retest stop %s filter %s %d-min drop %.2f%%" % (stop, f, tf, D * 100)
        for x in out:
            if x["name"] == nm:
                x["kind"] = "chosen"
        b66.E4_STOP = stop
        mres, mtr = b66.collect(C[tf][0], D, "E4", tf, f, mirror=True)
        out.append(L(nm + " | mirror W long", "b66b", "66b", "$100R", _m66_rows(mres, mtr, C[tf][0], True), "info"))
    return out


def fam_b65():
    """C4: S23-1 green-to-red (+ mirror), S23-2 WRB climax (+ mirror), S23-3 Low 2 (+ mirror), S23-4 first red day
    (+ the other days), S23-5 RSI2 overbought short (+ other days, + mirror)."""
    import run_batch65 as b65
    R, _g, _days = b65.build("QQQ")
    out = []
    for k, nm in b65.NAMES.items():
        kind = "info" if nm.startswith("  ") else "line"
        base = ""
        if k == "F":
            kind, base = "filter", "b65 G S23-1 green-to-red short"
        out.append(L("b65 %s %s" % (k, nm.strip()), "b65", 65, "bp", res_bp(R[k]), kind, base))
    return out


def fam_b67():
    """C5: QQQ parts of the 17-strategy library (S24-1b RSI2 oversold, bull flag, squeeze, gap fill + controls)."""
    import run_batch67 as b67
    Lx = {}
    for key in ("1b", "1bc", "4", "4c", "2", "3", "3c"):
        Lx[key, "QQQ"] = b67.Line(1.0)
    b67.run_symbol("QQQ", Lx, True)
    names = {"1b": "S24-1b QQQ oversold day (RSI2<5, above 200d), long", "1bc": "control: other days above 200d",
             "2": "S24-2a bull flag, QQQ long", "3": "S24-3a Bollinger squeeze, QQQ long/short",
             "3c": "control: band break without the squeeze", "4": "S24-4 small gap-fill fade with stall, QQQ",
             "4c": "control: gap fill without the stall"}
    out = []
    for k, nm in names.items():
        kind, base = ("info", "") if k.endswith("c") else ("line", "")
        if k == "3":
            kind, base = "filter", "b67 3c control: band break without the squeeze"
        if k == "4":
            kind, base = "filter", "b67 4c control: gap fill without the stall"
        out.append(L("b67 %s %s" % (k, nm), "b67", 67, "bp", res_bp(Lx[k, "QQQ"].res), kind, base))
    return out


def fam_b68():
    """C6: S25-1 VWAP cross in / EMA out, 3-min (EMA 9, 21, plain VWAP), long only and long/short."""
    import run_batch68 as b68
    res, _st, _alld = b68.run("QQQ", "QQQ")
    out = []
    for kk, nm in b68.NAMES.items():
        out.append(L("b68 %s" % nm, "b68", 68, "bp", res_bp(res[kk].res), "info" if nm.startswith("info") else "line"))
    return out


def fam_b69():
    """A13: M versions RS-1..RS-4 (every version the batch ran) and the chosen lines' info lines."""
    import run_batch64 as b64
    import run_batch69 as b69
    C, alld = b69.contexts("QQQ")
    out = []

    def rows(tr):
        o = []
        for d in sorted(tr):
            t = tr[d]
            v = usd_r(t["entry"], t["exit"], -1, t["stop"])
            if v is not None:
                o.append((d, -1, ets(t["t"]), v))
        return o
    v1 = [("D %.2f%% entry %s target %.1fH" % (D * 100, en, m), b69.m_line, (D, "RS1", {"vol": True, "entry": en, "m": m}))
          for D in (0.002, 0.003, 0.005) for en in ("a", "b") for m in (0.5, 1.0)]
    v2 = [("D %.2f%% %s" % (D * 100, "Plus One" if p else "plain"), b69.rs2, (D, p, "mid"))
          for D in (0.0015, 0.003) for p in (False, True)]
    v3 = [("T %.2f%% entry %s" % (T * 100, en), b69.rs3, (T, en)) for T in (0.0002, 0.0005) for en in ("f", "r")]
    v4 = [("D %.2f%% %s stop %s" % (D * 100, cf, sp), b69.m_line, (D, "RS4", {"conf": cf, "stop": sp}))
          for D in (0.002, 0.003, 0.005) for cf in ("c5", "c15") for sp in ("ldr", "open")]
    for title, vers, tag in (("RS-1 weak return", v1, "rs1"), ("RS-2 first-hour high M", v2, "rs2"),
                             ("RS-3 equal-high sweep", v3, "rs3"), ("RS-4 neck break, Brandt stop", v4, "rs4")):
        best = None
        for label, fn, args in vers:
            res, tr = b69.collect(C, fn, *args)
            sa = b64.qstats(res, alld)[2]
            n_a = sum(1 for d in res if d.year < 2023)
            out.append(L("b69 %s %s" % (title, label), "b69", 69, "$100R", rows(tr), "grid"))
            if n_a >= 40 and sa and (best is None or sa["t"] > best[3]):
                best = (label, fn, args, sa["t"])
        if best is None:
            continue
        label, fn, args, _t = best
        for x in out:
            if x["name"] == "b69 %s %s" % (title, label):
                x["kind"] = "chosen"
        if tag == "rs1":
            o = dict(args[2])
            o["vol"] = False
            out.append(L("b69 %s %s | without the volume tests" % (title, label), "b69", 69, "$100R",
                         rows(b69.collect(C, b69.m_line, args[0], "RS1", o)[1]), "filter",
                         "b69 %s %s" % (title, label)))
        if tag == "rs2":
            out.append(L("b69 %s %s | IB low as the target" % (title, label), "b69", 69, "$100R",
                         rows(b69.collect(C, b69.rs2, args[0], args[1], "low")[1]), "exit",
                         "b69 %s %s" % (title, label)))
        if tag == "rs4":
            out.append(L("b69 %s | E3 on this engine (plain break, halfway stop) D %.2f%%" % (title, args[0] * 100),
                         "b69", 69, "$100R",
                         rows(b69.collect(C, b69.m_line, args[0], "RS4", {"conf": "plain", "stop": "mid"})[1]), "info"))
    return out


def fam_b70():
    """C7: Thermostat S21-5A and regime switch S21-5B (stop none / 1xR5), chosen line's info modes."""
    import run_batch64 as b64
    import run_batch70 as b70
    per, alld, c2 = b70.prepare("QQQ")
    MR = {st: b70.mode_results(per, st) for st in (False, True)}
    out = []
    for line, title in (("A", "S21-5A Thermostat"), ("B", "S21-5B regime switch (Card 2 / KD fade)")):
        best = None
        for st in (False, True):
            res = b70.build(MR[st], c2, line, b70.by_cmi)
            sa = b64.qstats(res, alld)[2]
            n_a = sum(len(v) for d, v in res.items() if d.year < 2023)
            nm = "b70 %s, stop %s" % (title, "1xR5" if st else "none")
            out.append(L(nm, "b70", 70, "bp", res_bp(res), "grid"))
            if n_a >= 40 and sa and (best is None or sa["t"] > best[1]):
                best = (st, sa["t"], nm)
        if best is None:
            continue
        st, _t, nm = best
        for x in out:
            if x["name"] == nm:
                x["kind"] = "chosen"
        out.append(L("%s | info: swing mode on every day" % nm, "b70", 70, "bp",
                     res_bp(b70.build(MR[st], c2, "A", lambda d, cmi: "swing" if cmi is not None else None)), "info"))
        if line == "A":
            out.append(L("%s | info: trend mode on every day" % nm, "b70", 70, "bp",
                         res_bp(b70.build(MR[st], c2, "A", lambda d, cmi: "trend" if cmi is not None else None)),
                         "info"))
            out.append(L("%s | info: CMI on the 5-minute bars" % nm, "b70", 70, "bp",
                         res_bp({d: v["intra"] for d, v in MR[st].items() if v["intra"]}), "info"))
        else:
            pn = "%s | plain Card 2 (research engine, 1x)" % nm
            out.append(L(pn, "b70", 70, "bp", res_bp({d: v for d, v in c2.items() if d in MR[st]}), "base"))
            for x in out:
                if x["name"] == nm:
                    x["kind"], x["base"] = "chosen,filter", pn
    return out


def fam_b71():
    """C6: S25-2 EMA9 / VWAP(OHLC4) line cross, 3 and 5-min, long/short and long only."""
    import run_batch71 as b71
    out = []
    for tf in (3, 5):
        lines, _alld, _n, _m = b71.run("QQQ", tf)
        out.append(L("b71 S25-2B EMA9 / VWAP(OHLC4) cross, %d-min, long/short" % tf, "b71", 71, "bp",
                     res_bp(lines["B"].res), "grid"))
        out.append(L("b71 S25-2L same, %d-min, long only" % tf, "b71", 71, "bp", res_bp(lines["L"].res), "info"))
    return out


def fam_b72():
    """C1: S21-1b VWAP bounce (first test, band 1 / 2 sd; every test), 72b RIDE / NEAR / BOTH, 72c first pullback."""
    import index_engine as ie
    import run_batch72 as b72
    import run_batch72b as b72b
    import run_batch72c as b72c
    out = []
    for k in (1, 2):
        _r, tr, _a = b72.run("QQQ", k)
        out.append(L("b72 S21-1b VWAP bounce, first test, band %d sd" % k, "b72", 72, "$100R", trb_usd(tr), "grid"))
        _r, tr, _a = b72.run("QQQ", k, every=True)
        out.append(L("b72 S21-1b every test on trend days, band %d sd" % k, "b72", 72, "$100R", trb_usd(tr), "info"))
    for tag, near, ride in b72b.VARS:
        for k in (1, 2):
            _r, tr, _a = b72b.run("QQQ", k, near, ride)
            out.append(L("b72b S21-1b %s, first test, band %d sd" % (tag, k), "b72", "72b", "$100R", trb_usd(tr),
                         "grid"))
    q, _p = ie.load("QQQ")
    for tag, ride in b72c.VERSIONS:
        _r, tr, _a = b72c.run(q, ride)
        out.append(L("b72c S21-1c first pullback to the 1 sd band, %s" % tag, "b72", "72c", "$100R", trb_usd(tr),
                     "grid"))
    return out


def fam_b73():
    """C8: S26-1 Noon Curve and S6-2 first hour by order (with / plain either / mirror)."""
    import index_engine as ie
    import run_batch73 as b73
    q, _p = ie.load("QQQ")
    out = []
    for tag, te, name in b73.LINES:
        base = "b73 %s plain: first break either side" % tag
        for mode, lab, kind in (("with", name, "filter"), ("either", "plain: first break either side", "base"),
                                ("mirror", "info: mirror (extreme printed first)", "info")):
            _r, tr, _a, _s = b73.run(q, te, mode)
            out.append(L("b73 %s %s" % (tag, lab), "b73", 73, "$100R", trb_usd(tr), kind,
                         base if mode == "with" else ""))
    return out


def fam_b76():
    """A11: S28-1 vol-control lagged flow 15:30 to close (lag 2; every day; lag 1, lag 3; same-day sign)."""
    import index_engine as ie
    import run_batch76 as b76
    dates, X = b76.exposure()
    fl = {lag: b76.flows(dates, X, lag) for lag in (1, 2, 3)}
    q, _p = ie.load("QQQ")
    out = []
    for nm, lag, mode, kind in (("S28-1 lag 2 (signal days)", 2, "sig", "line"),
                                ("plain: every day in the sign of F (lag 2)", 2, "all", "info"),
                                ("lag 1 (signal days; the vc-lag1 shadow rule)", 1, "sig", "line"),
                                ("lag 3 (signal days)", 3, "sig", "info"),
                                ("same days, sign of today's 09:30-15:30 move", 2, "sameday", "info")):
        res, _a = b76.run(q, fl[lag], mode)
        out.append(L("b76 %s" % nm, "b76", 76, "bp", [(d, s, "15:30", v) for d, s, _e, v in res_bp(res)], kind))
    return out


def fam_b79():
    """C11: ORC-1 opening reverse counter-trade, all 72 versions."""
    import run_batch79 as b79
    C, _alld = b79.contexts("QQQ")
    out = []
    versions = [(D, N, vol, T, q) for D in (0.0035, 0.005, 0.0075) for N in (2, 3) for vol in (False, True)
                for T in ("half", "vwap", "open") for q in ("q2", "none")]
    for v in versions:
        _res, tr = b79.collect(C, *v)
        label = "D %.2f%% N %d %s T %s Q %s" % (v[0] * 100, v[1], "vol" if v[2] else "any", v[3], v[4])
        out.append(L("b79 ORC-1 " + label, "b79", 79, "$100R", tr_usd(tr), "grid"))
    return out


def fam_b80():
    """C11: BCS-1 buying-climax short, all 48 versions."""
    import run_batch79 as b79
    import run_batch80 as b80
    C, _alld = b79.contexts("QQQ")
    out = []
    versions = [(D, V, E, T, q) for D in (0.0035, 0.005) for V in (2, 3) for E in ("low", "red2")
                for T in ("half", "vwap", "r2") for q in ("q2", "none")]
    for v in versions:
        _res, tr = b80.collect(C, *v)
        label = "D %.2f%% V %d E %s T %s Q %s" % v
        out.append(L("b80 BCS-1 " + label, "b80", 80, "$100R", tr_usd(tr), "grid"))
    return out


def fam_b81():
    """C12: V opening-range break with room (+ plain, inside, against), D Dalton 80% (far, POC, 60%, 80%),
    I initial-balance failure (+ continuation, by value location); 81b F failed break to POC, M Madonna."""
    import index_engine as ie
    import run_batch81 as b81
    import run_batch81b as b81b
    q, _p = ie.load("QQQ")
    vq = b81.prior_va(q)
    out = []
    for mode, kind in (("plain", "base"), ("room", "filter"), ("inside", "filter"), ("against", "filter")):
        _r, tr, _a = b81.run_v(q, vq, mode)
        out.append(L("b81 V opening-range break, %s" % mode, "b81", 81, "$100R", trb_usd(tr), kind,
                     "" if mode == "plain" else "b81 V opening-range break, plain"))
    _r, tr, _a = b81.run_d(q, vq)
    out.append(L("b81 D Dalton 80% rule, target far edge", "b81", 81, "$100R", trb_usd(tr), "line"))
    _r, tr, _a = b81.run_d(q, vq, "poc")
    out.append(L("b81 D Dalton 80% rule, target POC", "b81", 81, "$100R", trb_usd(tr), "exit",
                 "b81 D Dalton 80% rule, target far edge"))
    for pct in (0.60, 0.80):
        _r, tr, _a = b81.run_d(q, b81.prior_va(q, pct))
        out.append(L("b81 D Dalton rule, value area %d%%" % round(pct * 100), "b81", 81, "$100R", trb_usd(tr), "info"))
    _r, tr, _a = b81.run_i(q)
    out.append(L("b81 I initial-balance failure", "b81", 81, "$100R", trb_usd(tr), "line"))
    _r, tr, _a = b81.run_i(q, "cont")
    out.append(L("b81 I continuation (with the break, stop IBM)", "b81", 81, "$100R", trb_usd(tr), "info"))
    for w in ("above", "inside", "below"):
        _r, tr, _a = b81.run_i(q, "fail", vq, w)
        out.append(L("b81 I failure on %s-value days" % w, "b81", 81, "$100R", trb_usd(tr), "filter",
                     "b81 I initial-balance failure"))
    _r, tr, _a = b81b.run_f(q, vq)
    out.append(L("b81b F failed breakout to yesterday's POC", "b81", "81b", "$100R", trb_usd(tr), "line"))
    for lab, sw, tg in (("short only (his reel)", -1, "poc"), ("long only (mirror)", 1, "poc"),
                        ("target the far value edge", 0, "far")):
        _r, tr, _a = b81b.run_f(q, vq, sw, tg)
        out.append(L("b81b F %s" % lab, "b81", "81b", "$100R", trb_usd(tr), "filter" if sw else "exit",
                     "b81b F failed breakout to yesterday's POC"))
    for k in (1, 2, 3):
        _r, tr, _a = b81b.run_m(q, k)
        out.append(L("b81b M Madonna, test number %d of an IB edge" % k, "b81", "81b", "$100R", trb_usd(tr),
                     "line" if k == 1 else "info"))
    return out


def fam_b82():
    """A6 filter: 46V (Card 46 skipping days that open inside yesterday's value area), skipped trades, room,
    Card 46C with the same skip. Card 46 sizing is 1% risk; here $ at $100 risk from its own stop."""
    import run_batch81 as b81
    import run_batch82 as b82
    import card46_reentry as c46
    days, daily = b82.load("QQQ")
    va = b81.prior_va(days)

    def rows(res):
        o = []
        for d in sorted(res):
            for side, entry, stop, px, _how in res[d]:
                v = usd_r(entry, px, side, stop)
                if v is not None:
                    o.append((d, side, "", v))
        return o
    base = c46.card46_multi(days, daily, "10:30", 1)
    c46c = c46.card46_multi(days, daily, "10:30", 99)
    b46, b46c = "b82 Card 46 plain (one trade a day)", "b82 Card 46C (re-entries)"
    return [L(b46, "b82", 82, "$100R", rows(base), "base"),
            L("b82 46V: Card 46, skip inside-value days", "b82", 82, "$100R", rows(b82.filtered(days, base, va, "skip")),
              "filter", b46),
            L("b82 info: the skipped trades (inside-value days)", "b82", 82, "$100R",
              rows(b82.filtered(days, base, va, "inside")), "filter", b46),
            L("b82 info: room version (aligned with the open)", "b82", 82, "$100R",
              rows(b82.filtered(days, base, va, "room")), "filter", b46),
            L(b46c, "b82", 82, "$100R", rows(c46c), "base"),
            L("b82 Card 46C, skip inside-value days", "b82", 82, "$100R", rows(b82.filtered(days, c46c, va, "skip")),
              "filter", b46c)]


def fam_b83():
    """C13: OF-T order-flow continuation from the trade tape (2 years, cached), price-only twin and info lines."""
    import run_batch83 as b83
    q = b83.build("QQQ")
    th_i, th_r, th_b = b83.thresholds(q, b83.imb5), b83.thresholds(q, b83.ret5), b83.thresholds(q, b83.big5)

    def rows(trl):
        o = []
        for t in trl:
            v = usd_r(t["px"], t["x"], t["side"], t["stop"])
            if v is not None:
                o.append((t["d"], t["side"], ets(t["bars"][t["e"]][0]), v))
        return o
    out = []
    for nm, th, key, kw, kind in (("OF-T order-flow continuation", th_i, b83.imb5, {}, "line"),
                                  ("plain: price-only twin (bar return)", th_r, b83.ret5, {}, "info"),
                                  ("info: reversal (same signals, other way)", th_i, b83.imb5, {"flip": True}, "info"),
                                  ("info: hold 15 minutes", th_i, b83.imb5, {"hold": 15}, "exit"),
                                  ("info: hold 60 minutes", th_i, b83.imb5, {"hold": 60}, "exit"),
                                  ("info: imbalance alone (no bar conditions)", th_i, b83.imb5, {"mode": "alone"}, "info"),
                                  ("info: divergence (flow up, bar down -> short)", th_i, b83.imb5, {"mode": "div"}, "info"),
                                  ("info: big trades only", th_b, b83.big5, {}, "info"),
                                  ("info: price-only twin, return alone", th_r, b83.ret5, {"mode": "alone"}, "info")):
        _res, trl = b83.run(q, th, key, **kw)
        out.append(L("b83 %s" % nm, "b83", 83, "$100R", rows(trl), kind,
                     "b83 OF-T order-flow continuation" if kind == "exit" else ""))
    return out


def fam_b84():
    """A12: TQQQ floors (v1 long), strong ceilings (S2 short), BOTH (2 years). $ at $100 risk from the card's stop,
    1 cent a share each side (batch 84's costs). The entry and stop are read through a wrapper on simulate()."""
    import run_batch84 as b84
    os.environ.setdefault("TQQQ_DATA", os.path.join(SCRATCH, "nas", "tqqq"))
    b84.DATA = os.environ.get("TQQQ_DATA")
    days = b84.load_days()
    keys = sorted(days)
    orig = b84.simulate
    log = []

    def wrap(bars, i, p, side):
        r = orig(bars, i, p, side)
        if r is not None:
            log.append((bars[i + 1]["o"], p["stop"]))
        return r
    b84.simulate = wrap
    out = []
    try:
        for w in ("v1", "S2", "BOTH"):
            rows = []
            for j in range(1, len(keys)):
                d = keys[j]
                if not (b84.START <= d <= b84.END):
                    continue
                prev = days[keys[j - 1]]
                pdx = {"pdh": max(b["h"] for b in prev), "pdc": prev[-1]["c"], "pdl": min(b["l"] for b in prev)}
                bars = days[d]
                if len(bars) < 300:
                    continue
                sig = b84.signals(bars, pdx)
                del log[:]
                trs = b84.run_day(bars, sig, w)
                ok = len(log) >= len(trs)
                for k, t in enumerate(trs):
                    if not ok:
                        break
                    e, stop = log[-len(trs) + k] if len(log) > len(trs) else log[k]
                    dist = abs(e - stop)
                    if dist <= 0:
                        continue
                    sh = math.floor(100.0 / dist + 1e-9)
                    rows.append((dt.date.fromisoformat(d), t["side"], t["t"], (t["pnl"] - 0.02) * sh))
            out.append(L("b84 TQQQ %s" % {"v1": "v1 long at floors", "S2": "S2 short at strong ceilings",
                                          "BOTH": "BOTH cards, one position"}[w], "b84", 84, "$100R", rows, "line"))
    finally:
        b84.simulate = orig
    return out


def fam_b85():
    """A7: JB-1 / JB-2 research versions (batch 85 JB1, JB1-100, JB2, JB1-SQ, JB1-JX, JB2-JX; batch 87 VWAP / prior
    close / follow-through / late filters and the fade), QQQ 2016-2026, 74 shares, 1 cent a side."""
    import run_batch85 as b85
    import run_batch87 as b87
    out = []
    d85 = b85.load()
    meta85 = {"JB1": ("line", ""), "JB1-100": ("exit", "b85 JB1"), "JB2": ("line", ""),
              "JB1-SQ": ("filter", "b85 JB1-100"), "JB1-JX": ("exit", "b85 JB1-100"), "JB2-JX": ("exit", "b85 JB2")}
    for v in ("JB1", "JB1-100", "JB2", "JB1-SQ", "JB1-JX", "JB2-JX"):
        rows = [(d, s, "", p * b85.SH - 2 * 0.01 * b85.SH) for d in sorted(d85) for s, p in b85.run_day(v, d85[d])]
        out.append(L("b85 %s" % v, "b85", 85, "$74sh", rows, *meta85[v]))
    del d85
    d87 = b87.load()
    meta87 = {"JB1-TRV": "b85 JB1-100", "JB1-TR": "b85 JB1-100", "JB2-TR": "b85 JB2", "JB1-FT": "b85 JB1-100",
              "JB1-TRFT": "b85 JB1-100", "JB1-LT": "b85 JB1-100"}
    for v in b87.VARS:
        if v in ("JB1-100", "JB2"):
            continue
        rows = [(d, s, "", p * b87.SH - 2 * 0.01 * b87.SH) for d in sorted(d87) for s, p in b87.run_day(v, *d87[d])]
        out.append(L("b87 %s" % v, "b85", 87, "$74sh", rows, "filter" if v in meta87 else "line", meta87.get(v, "")))
    return out


def fam_b88():
    """A5: Major's pivots (88 C2, C2-MP, O1, O1-MP, P2, P2-O, P3, P3-O), 89 bracket and TQQQ, 90 $100 trail,
    91 TQQQ $200 trail, 92 QQQ $200 trail. bp of $100,000 (= $ / 10; TQQQ lines $33,333 a trade)."""
    import run_batch88 as b88
    import run_batch89 as b89
    import run_batch90 as b90
    import run_batch91 as b91
    import run_batch92 as b92
    dix = b88.dix
    days = b88.load()
    tq = b89.load_tqqq()
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    hist, prev_last = [], None
    keys = ("C2", "C2-MP", "O1", "O1-MP", "P2", "P2-O", "P3", "P3-O", "C2-MP-BR", "C2-MP-100", "O1-MP-100",
            "C2-MP-200", "O1-MP-200", "C2-MP-T", "O1-MP-T", "C2-MP-T100", "O1-MP-T100", "C2-MP-T200", "O1-MP-T200")
    R = {k: [] for k in keys}
    for d in sorted(days):
        bars = days[d]
        ok = b88.START <= d <= b88.END and not dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= 954
        if ok and d in pvt and len(hist) >= 14:
            pc, div = dv.get(d, (prev_last, 0.0))
            pv, h14 = pvt[d], hist[-14:]
            o = {"C2": b88.card2_trades(bars, h14, pc, div), "C2-MP": b88.card2_trades(bars, h14, pc, div, pv),
                 "O1": b88.o1_trades(bars, h14, pc, div), "O1-MP": b88.o1_trades(bars, h14, pc, div, pv),
                 "P2": b88.pivot_trade(bars, pv, "P2", False), "P2-O": b88.pivot_trade(bars, pv, "P2", True),
                 "P3": b88.pivot_trade(bars, pv, "P3", False), "P3-O": b88.pivot_trade(bars, pv, "P3", True)}
            wants = b89.card2_wants(bars, h14, pc, div, pv)
            if wants is not None:
                o["C2-MP-BR"] = b89.card2_exec(bars, bars, wants, 0.01, 0.02)
                o["C2-MP-100"] = b90.card2_trail(bars, bars, wants, b90.TR_Q)
                o["O1-MP-100"] = b90.o1_trail(bars, bars, h14, pc, div, pv, b90.TR_Q)
                o["C2-MP-200"] = b90.card2_trail(bars, bars, wants, b92.TR_Q2)
                o["O1-MP-200"] = b90.o1_trail(bars, bars, h14, pc, div, pv, b92.TR_Q2)
                if b89.T0 <= d <= b89.T1 and d in tq:
                    ib = b89.align(bars, tq[d])
                    o["C2-MP-T"] = b89.card2_exec(bars, ib, wants, 0.03, 0.06)
                    o["O1-MP-T"] = b89.o1_exec(bars, ib, h14, pc, div, pv, 3)
                    o["C2-MP-T100"] = b90.card2_trail(bars, ib, wants, b90.TR_T)
                    o["O1-MP-T100"] = b90.o1_trail(bars, ib, h14, pc, div, pv, b90.TR_T)
                    o["C2-MP-T200"] = b90.card2_trail(bars, ib, wants, b91.TR_T2)
                    o["O1-MP-T200"] = b90.o1_trail(bars, ib, h14, pc, div, pv, b91.TR_T2)
            for k, v in o.items():
                if v:
                    R[k].append((d, v))
        hist.append(dix.moves(bars))
        prev_last = bars[-1]["c"]
    meta = {"C2": (88, "base", ""), "C2-MP": (88, "filter", "C2"), "O1": (88, "base", ""), "O1-MP": (88, "filter", "O1"),
            "P2": (88, "line", ""), "P2-O": (88, "filter", "P2"), "P3": (88, "line", ""), "P3-O": (88, "filter", "P3"),
            "C2-MP-BR": (89, "exit", "C2-MP"), "C2-MP-100": (90, "exit", "C2-MP-BR"), "O1-MP-100": (90, "exit", "O1-MP"),
            "C2-MP-200": (92, "exit", "C2-MP-BR"), "O1-MP-200": (92, "exit", "O1-MP"),
            "C2-MP-T": (89, "line", ""), "O1-MP-T": (89, "line", ""), "C2-MP-T100": (90, "exit", "C2-MP-T"),
            "O1-MP-T100": (90, "exit", "O1-MP-T"), "C2-MP-T200": (91, "exit", "C2-MP-T"),
            "O1-MP-T200": (91, "exit", "O1-MP-T")}
    out = []
    for k in keys:
        notional = b89.TQ_NOTIONAL if "-T" in k else 100000.0
        rows = [(d, t["side"], ets(t["entry_t"]), b89.pnl(t, 0.01, notional) / 10.0) for d, ts in R[k] for t in ts]
        batch, kind, base = meta[k]
        out.append(L("b%d %s" % (batch, k), "b88", batch, "bp", rows, kind,
                     ("b%d %s" % (meta[base][0], base)) if base else ""))
    return out


def fam_b93():
    """C15: v-qqq-bb-bounce A (mid target), B strong day, C VWAP+1sd, D double bottom, E all, A2R (74 shares)."""
    import run_batch93 as b93
    ts = b93.trades(os.path.join(os.environ.get("RESEARCH_DATA", os.path.join(SCRATCH, "nas")), "qqq"))
    sets = {"A": lambda f: True, "B": lambda f: f["B"], "C": lambda f: f["C"], "D": lambda f: f["D"],
            "E": lambda f: f["B"] and f["C"] and f["D"]}
    out = []
    for nm, keep in sets.items():
        rows = [(d, 1, "", t["res"]["mid"][0]) for d, t in ts if keep(t["feats"])]
        out.append(L("b93 BB bounce %s target mid band" % nm, "b93", 93, "$74sh", rows,
                     "line" if nm == "A" else "filter", "" if nm == "A" else "b93 BB bounce A target mid band"))
    out.append(L("b93 BB bounce A2R target 2R", "b93", 93, "$74sh", [(d, 1, "", t["res"]["2R"][0]) for d, t in ts], "exit",
                 "b93 BB bounce A target mid band"))
    return out


def fam_b94():
    """C16: v-qqq-j2g-bounce A-C, v-qqq-reject-short A-D ($ at $100 risk from the card's stop, batch 94 costs)."""
    import run_batch94 as b94
    days = b94.load()
    res = b94.run_all(days)
    out = []
    for key, cid in (("j2g", "v-qqq-j2g-bounce"), ("rej", "v-qqq-reject-short")):
        rows_all = [(d, t, pc) for d, t, pc in res[key] if d != b94.CHECK_DAY]
        for v, keep in b94.VARIANTS[key].items():
            rows = []
            for d, t, pc in rows_all:
                if keep(t, pc):
                    x = usd_r(t["entry"], t["exit"], t["side"], t["stop"], minc=0.35)
                    if x is not None:
                        rows.append((d, t["side"], ets(t["entry_t"]), x))
            out.append(L("b94 %s %s" % (cid, v), "b94", 94, "$100R", rows, "line" if v == "A" else "filter",
                         "" if v == "A" else "b94 %s A" % cid))
    return out


def fam_b95():
    """C17 / C19 / C20-NOCHASE: every batch 95 card through batch 95's own routes, unfiltered and with F1..F6 (95),
    V2a = OPEN + card filter (97), OPEN, DAY, V2 full (97b), NOCHASE 0.20 / 0.30 / 0.40 (98, its lines only)."""
    import run_batch95 as b95
    import run_batch97 as b97
    import run_batch97b as b97b
    import run_batch98 as b98
    import desk
    cap = []

    def collector(cid, rows, trend, h1=None, note=""):
        cap.append((cid, list(rows)))
    b95.report = collector
    days = b95.b88.load()
    trend = b97b.TrendDay(days)
    idx = b98.Idx(days)
    with quiet():
        b95.desk_route(days, trend)
        b95.b88_route(days, trend)
        del days
        b95.vc_route(trend)
        b95.mretest_route(trend)
        b95.jb_route(trend)
        b95.bb_route(trend)
        b95.mtouch_route(trend)
        b95.new_cards_route(trend)

    def unit_of(cid):
        if cid.startswith("i46"):
            return "$100R", 10.0
        if cid in ("v-qqq-jb1-bb", "v-qqq-jb2-bb", "v-qqq-bb-bounce", "v-qqq-m-touch-short", "v-qqq-j2g-bounce",
                   "v-qqq-reject-short"):
            return "$74sh", 1.0
        return "bp", 10.0
    out = []
    for cid, rows in cap:
        base_id = cid.split(" ")[0]
        unit, div = unit_of(base_id)
        fname = desk.card_filter(base_id)
        fi = b97.FIDX[fname]
        R = []
        for r in rows:
            d, E, side, usd = r[0], r[1], r[2], r[3]
            f = trend.get(d, E)
            op, dy = trend.open_read(d, E), trend.day_read(d, E)
            R.append((d, E, side, usd / div, f, op, dy))
        nm0 = "b95 %s" % base_id

        def mk(tag, keep, batch, kind="filter"):
            tr = [(d, s, ets(E), v) for d, E, s, v, f, op, dy in R if keep(s, f, op, dy, d, E)]
            return L("%s | %s" % (nm0, tag), "b95", batch, unit, tr, kind, nm0)
        out.append(L(nm0, "b95", 95, unit, [(d, s, ets(E), v) for d, E, s, v, f, op, dy in R], "base"))
        for k, fn in enumerate(b95.FILTERS):
            out.append(mk("%s kept" % fn, lambda s, f, op, dy, d, E, k=k: b95.kept(f[k], s), 95))
        out.append(mk("V2a kept (OPEN + card filter %s)" % fname,
                      lambda s, f, op, dy, d, E: b95.kept(f[fi], s) and b95.kept(op, s), 97))
        out.append(mk("OPEN kept", lambda s, f, op, dy, d, E: b95.kept(op, s), 97))
        out.append(mk("DAY kept", lambda s, f, op, dy, d, E: b95.kept(dy, s), "97b"))

        def v2(s, f, op, dy, d, E):
            cf_used = not (fname == "F4" and dy != 0)
            return (not cf_used or b95.kept(f[fi], s)) and b95.kept(dy, s) and b95.kept(op, s)
        out.append(mk("V2 kept (97b full rule)", v2, "97b"))
        if base_id in b98.NC_LINES:
            for pct in b98.NC_PCTS:
                x = pct / 100.0
                out.append(mk("NOCHASE %.2f kept" % pct,
                              lambda s, f, op, dy, d, E, x=x: (lambda c: c is None or c <= x)(idx.chase(d, E, s)), 98))
    return out


def fam_b96():
    """C18: options walls (cached chains, Nov 2024 - Dec 2026): OW-P put-wall bounce, OW-C call-wall short; same-day
    gamma filter on Card 2 (F1), the control (F4) and Card 2 v1; 96b wall room filter W-F, breakout W-B, wall
    take-profit W-T on Card 2 (F1). bp of $100,000."""
    os.environ["B96_START"] = os.environ.get("B96_START", "2024-11-01")
    import run_batch96 as b96
    import run_batch96b as b96b
    days = b96.minute_days()
    chains = {}
    for d in sorted(days):
        if b96.START <= d <= b96.END:
            c = b96.load_chain(d)
            if c and c["rows"]:
                chains[d] = c
    sample = sorted(chains)
    out = []
    for side, name in ((1, "OW-P put-wall bounce long"), (-1, "OW-C call-wall rejection short")):
        rows = []
        for d in sample:
            b = days[d]
            w = b96.walls(chains[d], b[0]["o"])
            if not w:
                continue
            v = b96.run_wall(b, side, w[0], w[1], 0.01)
            if v is not None:
                rows.append((d, side, "", v / 10.0))
        out.append(L("b96 %s" % name, "b96", 96, "bp", rows, "line"))
    neg = {}
    for d in sample:
        g, n = b96.same_day_gex(d, chains[d])
        if n >= 10:
            neg[d] = g < 0
    with quiet():
        k2, kc = b96.card_trades(days)
        allv1, f1 = b96b.card2_full(days)
    for nm, rows in (("Card 2 (F1), from Nov 2024", k2), ("control (F4), from Nov 2024", kc),
                     ("Card 2 v1 (no F1), from Nov 2024", [(x[0], x[1]["entry_t"], x[1]["side"], x[2]) for x in allv1])):
        base = "b96 %s" % nm
        out.append(L(base, "b96", 96, "bp", [(d, s, ets(E), v / 10.0) for d, E, s, v in rows], "base"))
        out.append(L("%s | negative same-day gamma only" % base, "b96", 96, "bp",
                     [(d, s, ets(E), v / 10.0) for d, E, s, v in rows if neg.get(d) is True], "filter", base))
    W = {}
    for d in chains:
        w = b96.walls(chains[d], days[d][0]["o"])
        if w:
            W[d] = (w[0], w[1])
    base = [x for x in f1 if x[0] in W]
    bn = "b96b Card 2 (F1) on wall days"
    out.append(L(bn, "b96", "96b", "bp", [(d, t["side"], ets(t["entry_t"]), v / 10.0) for d, t, v in base], "base"))
    wf, wb, wt = [], [], []
    for d, t, pnl in base:
        pw, cw = W[d]
        e, s = t["entry"], t["side"]
        near = (s > 0 and 0 <= (cw - e) / e < 0.0025) or (s < 0 and 0 <= (e - pw) / e < 0.0025)
        if not near:
            wf.append((d, s, ets(t["entry_t"]), pnl / 10.0))
        if (s > 0 and e > cw) or (s < 0 and e < pw):
            wb.append((d, s, ets(t["entry_t"]), pnl / 10.0))
        wall = cw if s > 0 else pw
        new = pnl
        if (s > 0 and wall > e) or (s < 0 and wall < e):
            for y in days[d]:
                if y["t"] < t["entry_t"] or y["t"] >= t["exit_t"]:
                    continue
                if s > 0 and y["h"] >= wall:
                    px = max(y["o"], wall)
                elif s < 0 and y["l"] <= wall:
                    px = min(y["o"], wall)
                else:
                    continue
                new = pnl + s * (px - t["exit"]) * (b96.EQ / e)
                break
        wt.append((d, s, ets(t["entry_t"]), new / 10.0))
    out.append(L("b96b W-F room filter", "b96", "96b", "bp", wf, "filter", bn))
    out.append(L("b96b W-B breakout only", "b96", "96b", "bp", wb, "filter", bn))
    out.append(L("b96b W-T wall take-profit", "b96", "96b", "bp", wt, "exit", bn))
    return out


def fam_b98():
    """C20: early entries P1 middle-band pullback, P2 VWAP pullback, P3 lower high (DAY read, $100 risk, Major's exit)."""
    import run_batch95 as b95
    import run_batch97b as b97b
    import run_batch98 as b98
    days = b95.b88.load()
    trend = b97b.TrendDay(days)
    P = {r: [] for r, _ in b98.RULES}
    for d in sorted(days):
        b = days[d]
        if not (b95.b88.START <= d <= b95.b88.END) or b95.di.is_early_close(d) or len(b) < 385 or b[-1]["m"] < 954:
            continue
        read = (lambda E, d=d: trend.day_read(d, E))
        for rule, _ in b98.RULES:
            for t in b98.run_day(b98.rule_sigs(rule, b), b, read):
                P[rule].append((d, t["side"], hmm(t["m"]), t["pnl"]))
    return [L("b98 %s %s" % (r, nm), "b98", 98, "$100R", P[r], "line") for r, nm in b98.RULES]


def fam_b99():
    """C21: the Watcher W0, W0b, W1, W2, C1 ($100 risk) and W3 / W3-flip turn moves to 15:55 (gross bp)."""
    import run_batch88 as b88
    import run_batch99 as b99
    days = b88.load()
    rows = {r: [] for r in b99.RULES}
    turns = []
    at = b99.ATR()
    for d in sorted(days):
        if d > b99.END:
            break
        bars = days[d]
        for x in bars:
            x["hm"] = b99.hm(x["m"])
        B = b99.five_min(bars)
        atr_min = at.day(bars, B)
        if d < b99.START or b88.dix.is_early_close(d) or len(bars) < 385 or bars[-1]["m"] < b99.FLAT:
            continue
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= b99.FLAT)
        res = b99.run_day(bars, i_end, atr_min, B, None)
        for r in b99.RULES:
            for t in res["trades"][r]:
                rows[r].append((d, t["side"], hmm(t["m"]), t["pnl"]))
        turns += [(d, x) for x in res["turns"]]
    out = [L("b99 %s %s" % (r, b99.RULE_NAMES[r]), "b99", 99, "$100R", rows[r], "line") for r in b99.RULES]
    out.append(L("b99 W3 all CONFIRMED turns, move to 15:55 (gross)", "b99", 99, "bp",
                 [(d, x["side"], "", x["close_pct"] * 100) for d, x in turns], "info"))
    out.append(L("b99 W3-flip CONFIRMED turns with witnesses >= 3, move to 15:55 (gross)", "b99", 99, "bp",
                 [(d, x["side"], "", x["close_pct"] * 100) for d, x in turns if x["score"] >= 3], "info"))
    return out


def fam_b100():
    """C22: Watcher v2 V1-V3 big turn entries and DT day-type call ($100 risk), V1-V3 turn moves (gross bp)."""
    import run_batch100 as r100
    b99 = r100.b99
    days = b99.b88.load()
    rows = {r: [] for r in r100.RULES}
    flips = {v: [] for v in r100.VARS}
    ranges = []
    at = b99.ATR()
    for d in sorted(days):
        if d > r100.END:
            break
        bars = days[d]
        for x in bars:
            x["hm"] = b99.hm(x["m"])
        B = b99.five_min(bars)
        atr_min = at.day(bars, B)
        if d < r100.START or b99.b88.dix.is_early_close(d) or len(bars) < 385 or bars[-1]["m"] < r100.FLAT:
            continue
        rng_d = max(x["h"] for x in bars) - min(x["l"] for x in bars)
        if len(ranges) < r100.ADR_N:
            ranges.append(rng_d)
            continue
        adr = sum(ranges[-r100.ADR_N:]) / r100.ADR_N
        ranges.append(rng_d)
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= r100.FLAT)
        res = r100.run_day(bars, i_end, atr_min, B, adr, with_base=False)
        for r in r100.RULES:
            for t in res["trades"][r]:
                rows[r].append((d, t["side"], hmm(t["m"]), t["pnl"]))
        for v in r100.VARS:
            flips[v] += [(d, x["side"], hmm(x.get("m")), x["close_pct"] * 100) for x in res["flips"][v]]
    out = [L("b100 %s %s" % (r, r100.NAMES[r]), "b100", 100, "$100R", rows[r], "line") for r in r100.RULES]
    out += [L("b100 %s turn move to 15:55 (gross)" % v, "b100", 100, "bp", flips[v], "info") for v in r100.VARS]
    return out


def fam_b101():
    """C23: rising-line retest R1, R2, R3 ($100 risk)."""
    import run_batch101 as r101
    b99, b88 = r101.b99, r101.b88
    days = b88.load()
    rows = {r: [] for r in r101.RULES}
    at = b99.ATR()
    ranges = []
    for d in sorted(days):
        bars = days[d]
        if d > r101.END:
            continue
        for x in bars:
            x["hm"] = r101.hm(x["m"])
        B = b99.five_min(bars)
        atr_min = at.day(bars, B)
        adr20 = sum(ranges[-20:]) / 20.0 if len(ranges) >= 20 else None
        ranges.append(max(x["h"] for x in bars) - min(x["l"] for x in bars))
        if d < r101.START or b88.dix.is_early_close(d) or len(bars) < 385 or bars[-1]["m"] < r101.FLAT:
            continue
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= r101.FLAT)
        res = r101.run_day(bars, i_end, atr_min, B, adr20, None)
        for r in r101.RULES:
            for t in res["trades"][r]:
                rows[r].append((d, t["side"], hmm(t["m"]), t["pnl"]))
    return [L("b101 %s %s" % (r, r101.RULE_NAMES[r]), "b101", 101, "$100R", rows[r], "line") for r in r101.RULES]


def fam_b102():
    """C24: Watcher v3 B102A / B102B and DT2 ($100 risk), flip moves (gross bp)."""
    import run_batch102 as r102
    b99 = r102.b99
    days = b99.b88.load()
    keys = r102.RULES + ("DT2",)
    rows = {r: [] for r in keys}
    flips = []
    ranges = []
    at = b99.ATR()
    for d in sorted(days):
        if d > r102.END:
            break
        bars = days[d]
        for x in bars:
            x["hm"] = b99.hm(x["m"])
        B = b99.five_min(bars)
        atr_min = at.day(bars, B)
        if d < r102.START or b99.b88.dix.is_early_close(d) or len(bars) < 385 or bars[-1]["m"] < r102.FLAT:
            continue
        rg = max(x["h"] for x in bars) - min(x["l"] for x in bars)
        if len(ranges) < r102.ADR_N:
            ranges.append(rg)
            continue
        adr = sum(ranges[-r102.ADR_N:]) / r102.ADR_N
        ranges.append(rg)
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= r102.FLAT)
        res = r102.run_day(bars, i_end, atr_min, B, adr, with_base=False)
        for r in keys:
            for t in res["trades"][r]:
                rows[r].append((d, t["side"], hmm(t["m"]), t["pnl"]))
        flips += [(d, x["side"], hmm(x.get("m")), x["close_pct"] * 100) for x in res["flips"]]
    out = [L("b102 %s %s" % (r, r102.NAMES.get(r, "day-type call DT2 as a trade")), "b102", 102, "$100R", rows[r],
             "line" if r != "DT2" else "info") for r in keys]
    out.append(L("b102 flip move to 15:55 (gross)", "b102", 102, "bp", flips, "info"))
    return out


def fam_b103():
    """C25: the metric-search finalists F1, F2, F3, FM as day calls (first call of the day, P = open after T,
    C = the 15:55 open, $10,000 notional after batch 103's costs = bp). The batch's main() runs unchanged with its
    output discarded; finalist_report is wrapped only to keep the calls it is given."""
    import numpy as np
    import run_batch103 as b103
    got = []
    orig = b103.finalist_report

    def wrap(tag, rule, up, dn, SU, SD, dates, periods, Tcount=True):
        got.append((tag, up.copy(), dn.copy(), SU, SD, list(dates)))
        return orig(tag, rule, up, dn, SU, SD, dates, periods, Tcount)
    b103.finalist_report = wrap
    try:
        with quiet():
            b103.main()
    finally:
        b103.finalist_report = orig
    out, seen = [], set()
    for tag, up, dn, SU, SD, dates in got:
        if tag in seen:
            continue
        seen.add(tag)
        has, code, v = b103.day_scores(up, dn, SU, SD)
        rows = []
        for i in np.nonzero(has)[0]:
            c = int(code[i])
            rows.append((dates[i], 1 if c < 10 else -1, hmm(b103.T_LIST[c % 10] + 1), float(v[i])))
        out.append(L("b103 finalist %s day call to 15:55" % tag, "b103", 103, "bp", rows, "line"))
    return out


FAMILIES = {
    "b63": fam_b63, "b64": fam_b64, "b65": fam_b65, "b66": fam_b66, "b66b": fam_b66b, "b67": fam_b67, "b68": fam_b68,
    "b69": fam_b69, "b70": fam_b70, "b71": fam_b71, "b72": fam_b72, "b73": fam_b73, "b76": fam_b76, "b79": fam_b79,
    "b80": fam_b80, "b81": fam_b81, "b82": fam_b82, "b83": fam_b83, "b84": fam_b84, "b85": fam_b85, "b88": fam_b88,
    "b93": fam_b93, "b94": fam_b94, "b95": fam_b95, "b96": fam_b96, "b98": fam_b98, "b99": fam_b99, "b100": fam_b100,
    "b101": fam_b101, "b102": fam_b102, "b103": fam_b103,
}

NOT_SCORED = [
    ("74", "C2 Drysdale setups on single stocks", "out of scope: single stocks, not QQQ / TQQQ"),
    ("75", "C9 pre-earnings lottery run-up", "out of scope: single stocks, multi-day"),
    ("77", "C10 10-minute overreaction followed", "out of scope: single stocks"),
    ("78", "A11 lag-2 vol-control flow on IWM / DIA", "out of scope: IWM / DIA (the QQQ lines are scored in b76)"),
    ("86", "C14 overnight QQQ card", "out of scope: overnight hold"),
    ("104, 104b", "C26 Watcher training ground (trend detectors)", "no trades: detection scores only"),
    ("63, 65, 67", "SPY travel lines and the 13-stock lines of batch 67", "out of scope: SPY / single stocks"),
    ("64, 66, 69, 72, 73, 79, 81, 82, 83", "random-entry controls (20-200 seeds)",
     "controls, not strategies: random entries by construction"),
    ("64", "M-P logistic probability filter on E2", "built inside main_run from a fitted model on 2016-2022 trades;"
     " no per-trade function returns its kept trades without copying the fit glue"),
    ("73", "box-size buckets (small / middle / large)", "information splits of the scored line, not a rule"),
    ("79", "ORC-1 chosen line split by side (shorts / longs)", "information splits of a scored grid version"),
    ("84", "inside-BOTH parts (v1 / S2 within BOTH)", "information splits of the scored BOTH line"),
    ("96", "PIN check", "no trades: distance of the 15:55 price to the biggest strike"),
    ("96", "OW-G 30-day gamma", "not possible with the data (the batch says so)"),
    ("97, 97b", "per-card gate summaries", "scored as the V2a / OPEN / DAY / V2 lines of family b95"),
    ("99-102", "14 Dec replays", "one day, not a sample"),
    ("103", "luck control (shuffled outcomes) and DESK USE (a) / (b)", "the shuffles are controls; desk uses are"
     " printed inside main() only (no per-trade function); the finalists' own day calls are scored"),
]


# ---------------------------------------------------------------- run / report

def write_csv(fam, lines):
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, "p2_%s.csv" % fam)
    with open(p, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for ln in lines:
            if not ln["trades"]:
                w.writerow([ln["name"], ln["fam"], ln["batch"], ln["unit"], ln["kind"], ln["base"], "", "", "", ""])
            for d, side, et, v in ln["trades"]:
                w.writerow([ln["name"], ln["fam"], ln["batch"], ln["unit"], ln["kind"], ln["base"],
                            d.isoformat(), int(side), et, "%.4f" % v])
    return p


def read_all():
    lines = {}
    for fn in sorted(os.listdir(OUTDIR)):
        if not (fn.startswith("p2_") and fn.endswith(".csv")):
            continue
        with open(os.path.join(OUTDIR, fn)) as f:
            for r in csv.DictReader(f):
                k = r["line"]
                if k not in lines:
                    lines[k] = {"name": k, "fam": r["family"], "batch": r["batch"], "unit": r["unit"],
                                "kind": r["kind"], "base": r["base"], "trades": []}
                if r["date"]:
                    lines[k]["trades"].append((dt.date.fromisoformat(r["date"]), int(r["side"]), r["entry_time"],
                                               float(r["value"])))
    return lines


def run(fams):
    for fam in fams:
        t0 = time.time()
        sys.stderr.write("family %s ...\n" % fam)
        sys.stderr.flush()
        with quiet():
            lines = FAMILIES[fam]()
        p = write_csv(fam, lines)
        sys.stderr.write("family %s: %d lines, %d trades -> %s (%.0f s)\n" % (
            fam, len(lines), sum(len(x["trades"]) for x in lines), p, time.time() - t0))
        sys.stderr.flush()


def fnum(v, w=8, p=2):
    return ("%" + str(w) + "." + str(p) + "f") % v if v == v else ("%" + str(w) + "s") % "n/a"


def report():
    labels = cs.load_labels()
    lines = read_all()
    res, scr = {}, {}
    for k, ln in lines.items():
        if not ln["trades"]:
            continue
        res[k] = cs.score([(d, s, et, v) for d, s, et, v in ln["trades"]], labels)
        scr[k] = cs.screen(res[k])
    out = []
    w = out.append
    w("CHOP-DAY SCOREBOARD, PACKET 2 (batches 63..104), scored with research/chop_scoreboard.py (labels, periods,")
    w("statistics and screen frozen there). Runner: research/chop_scoreboard_p2.py. Per-trade files: %s/p2_*.csv." % OUTDIR)
    w("Screen: CHOP-day value per trade > 0 in dev AND check AND hold, full-sample CHOP t >= 2, RT11-day value per trade"
      " > 0. A PASS is a candidate for a pre-registered desk test, not a result.")
    w("Units: $100R = $ at the desk's $100 risk; $74sh = $ at 74 QQQ shares; bp = return on $100,000 at the batch's"
      " size (gross = no costs). Values of different units are not comparable.")
    nl = len(lines)
    nempty = sum(1 for x in lines.values() if not x["trades"])
    npass = sum(1 for k in scr if scr[k][0])
    w("Lines: %d built, %d with trades scored, %d with no trades at all; screen passes: %d. Families scored: %d;"
      " not-scored items: %d (list at the end)." % (nl, len(res), nempty, npass, len(set(x["fam"] for x in lines.values())),
                                                    len(NOT_SCORED)))
    w("")
    cols = ("   %-4s %-78s %-6s %-14s %6s %8s %8s %8s %8s %9s %6s %5s %8s  %s")
    for unit_set, title in ((("$100R",), "$ AT THE DESK'S $100 RISK"), (("$74sh",), "$ AT 74 QQQ SHARES"),
                            (("bp",), "BP OF A $100,000 ACCOUNT (batch's own size)")):
        ks = [k for k in res if lines[k]["unit"] in unit_set]
        ks.sort(key=lambda k: -(res[k][("CHOP", "ALL")]["avg"] if res[k][("CHOP", "ALL")]["n"] else -1e18))
        w("RANKED BY FULL-SAMPLE CHOP-DAY VALUE PER TRADE: %s (%d lines)" % (title, len(ks)))
        w(cols % ("rank", "line", "batch", "kind", "CHOP n", "CHOP/tr", "dev", "check", "hold", "CHOP tot", "t",
                  "boot", "RT11/tr", "screen"))
        for i, k in enumerate(ks):
            r = res[k]
            c = lambda pn: r[("CHOP", pn)]
            ok, why = scr[k]
            w(cols % (i + 1, k[:78], lines[k]["batch"], lines[k]["kind"][:14], c("ALL")["n"], fnum(c("ALL")["avg"]),
                      fnum(c("dev")["avg"]), fnum(c("check")["avg"]), fnum(c("hold")["avg"]), fnum(c("ALL")["tot"], 9, 0),
                      fnum(c("ALL")["t"], 6), fnum(c("ALL")["boot"], 5, 3), fnum(r[("RT11", "ALL")]["avg"]),
                      "PASS" if ok else "fail: " + "; ".join(why)))
        w("")
    w("NO TRADES AT ALL (built, nothing to score): " + ("; ".join(sorted(k for k, x in lines.items() if not x["trades"]))
                                                       or "none"))
    w("")
    w("FILTERS, GATES AND EXIT RULES: CHOP-day difference vs the line they were applied to (filtered minus base;"
      " 'removed' = base CHOP trades not in the filtered line, by count)")
    w("   %-86s %-6s %7s %9s %9s %9s %9s %10s %9s" % ("line (base in the next row)", "unit", "CHOP n", "CHOP/tr",
                                                       "base/tr", "diff/tr", "tot diff", "removed n", "RT11 dif"))
    for k in sorted(res, key=lambda k: (lines[k]["fam"], lines[k]["base"], k)):
        b = lines[k]["base"]
        if not b or b not in res:
            continue
        r, rb = res[k], res[b]
        ca, cb = r[("CHOP", "ALL")], rb[("CHOP", "ALL")]
        w("   %-86s %-6s %7d %9s %9s %9s %9s %10d %9s" % (
            k[:86], lines[k]["unit"], ca["n"], fnum(ca["avg"], 9), fnum(cb["avg"], 9),
            fnum(ca["avg"] - cb["avg"], 9) if ca["n"] and cb["n"] else "      n/a",
            fnum(ca["tot"] - cb["tot"], 9, 0), cb["n"] - ca["n"],
            fnum(r[("RT11", "ALL")]["avg"] - rb[("RT11", "ALL")]["avg"], 9)))
        w("      base: %s" % b[:100])
    w("")
    passes = [k for k in res if scr[k][0]]
    w("FULL TABLES OF THE LINES THAT PASS THE SCREEN (%d)" % len(passes))
    for k in passes:
        cs.print_table("%s [%s, batch %s, %s]" % (k, lines[k]["unit"], lines[k]["batch"], lines[k]["kind"]), res[k],
                       "usd", w)
        w("")
    w("NOT SCORED (with the reason)")
    for b, what, why in NOT_SCORED:
        w("   batch %-34s %-56s %s" % (b, what, why))
    w("")
    w("Multiple testing: %d lines screened in this packet (grid versions, info lines and filter lines all count). Under"
      " no edge a few pass by luck; every pass is a candidate only." % len(res))
    txt = "\n".join(out)
    with open(OUT_TXT, "w") as f:
        f.write(txt + "\n")
    print(txt)


def main(argv):
    if not argv or argv[0] not in ("list", "run", "report"):
        print(__doc__.split("Usage")[1])
        return 2
    if argv[0] == "list":
        for k, fn in FAMILIES.items():
            print("%-6s %s" % (k, " ".join((fn.__doc__ or "").split())))
        return 0
    if argv[0] == "run":
        fams = argv[1:] or list(FAMILIES)
        bad = [f for f in fams if f not in FAMILIES]
        if bad:
            print("unknown families: %s" % bad)
            return 2
        run(fams)
        return 0
    report()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
