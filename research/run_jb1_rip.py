"""JB-1 rip: an autopsy of JB-1 and up to 8 pre-registered one-change variants (family jb1-rip, idea I-20261218-JB1R).

Who asked: Jose, Fri 18 Dec 2026 ~15:20 ET: "i want teh brain to rip to peaces jb-1 and test diffirent variations to
improve it".

Research only, shadow: no orders, no broker or Alpaca trading calls, no runner, no change to any card, gate or window.
Windows 1, 2 and 3 stay FROZEN. A PASS is only a DRAFT card for Major first (shadow), never placed in a window here.

Reused, not edited: research/run_desk_chop_exit.py (batch 149's desk engine; one card alone, per-card $750 day limit,
mode P100 = +$100 take per line, $100 risk at the card's stop, flat 15:54), research/run_batch144_lock.py prepare
pieces (the W1 engine gate G4BASE = live gate + JB chop block XONLY + G4 on JB-1), research/run_batch109.py (JB-1
events: 1-minute Bollinger(20, 2) close beyond the band, middle sloping the same way, entry at the next open, stop
middle +/- 0.10 capped at 0.25%, no entry from 15:30).

Baselines:
  V7     JB-1 alone with the W1 engine gate (as window 1 runs it, v7 with G4; the live chop call is not simulated).
  PLAIN  JB-1 alone with no gate (as window 2 runs it).
Every variant = V7 with ONE change (prereg trader/research/jb1_rip/prereg.md, outside git; its sha256 is below).

Costs: judged at 1 cent + $0.0035 a share a side (COST 0.0135), and again with a 10 cent ENTRY slippage (fill 10 cents
worse than the engine's next-open fill, shares sized on the open as live sizes on the signal, stop unchanged).

Modes (env JR_MODE):
  autopsy_dev  the autopsy on DEV days only (2016-04-01..2021-12-31); run before the prereg froze.
  step_a       the dev-only Step A grid (21 settings) and the selection rule; run before the prereg froze.
  smoke        counts only (trades per period per trial), no $.
  live         the live days (IEX bars in trader/research/jb1_rip/live_bars.json), information only.
  score        the pre-registered run: full autopsy (check/hold as description), variants, control, DSR, TREND/CHOP,
               desk effect, live days (if trader/research/jb1_rip/live_bars.json exists).

Usage: RESEARCH_DATA=<data dir> JR_MODE=score nice -n 10 python3 -I research/run_jb1_rip.py > trader/research/jb1_rip/out.txt
"""
import csv
import datetime as dt
import hashlib
import json
import math
import os
import statistics as st
import sys
from collections import Counter, defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_desk_chop_exit as dce  # noqa: E402

b144 = dce.b144
b137, b139, b107 = b144.b137, b144.b139, dce.b107
b109 = b137.b109

REPO = os.path.dirname(HERE)
RES = os.path.join(REPO, "trader", "research")
OUTDIR = os.path.join(RES, "jb1_rip")
PREREG = os.path.join(OUTDIR, "prereg.md")
PREREG_SHA256 = "dce6e5589c5a26285173d8b2ceea6aee4fdd1aebc8926ea2ca1f153435ffea97"
LABELS_CSV = os.path.join(RES, "day_labels.csv")
BOOK = os.path.join(REPO, "trader", "desk", "learn", "trade_book.jsonl")
LIVE_BARS = os.path.join(OUTDIR, "live_bars.json")
SEED = 20261218
NRAND = 200
COMM = 0.0035
COST_J = 0.0135
DAY_LIMIT = 750.0
MODE = "P100"
JB1 = "v-qqq-jb1-bb"
DEV = (dt.date(2016, 4, 1), dt.date(2021, 12, 31))
S = {}


# ---------------------------------------------------------------- setup

def setup():
    DAYS, cards, ngate, G, trend, DR = b137.prepare()
    rt = b137.RT(trend, DR)
    gate = b139.arm_gate(ngate, rt, "G4BASE", {JB1}, set())
    b144.STATE.update(DAYS=DAYS, cards=cards, gate=gate)
    dates = [D["d"] for D in DAYS]
    dce.STATE.update(DAYS=DAYS, cards=cards, dates=dates)
    S.update(DAYS=DAYS, cards={c["cid"]: c for c in cards}, dates=dates, ix={d: i for i, d in enumerate(dates)},
             byd={D["d"]: D for D in DAYS}, gate=gate, rt=rt, trend=trend)
    S["jb"] = S["cards"][JB1]


class DayLog(list):
    cur = None

    def append(self, x):
        x["d"] = self.cur
        super().append(x)


def run_card(card, gatefn, cost=COST_J, limit=DAY_LIMIT, days=None, slip=0.0):
    """One card alone in the batch 149 desk engine. gatefn(card, D, E, side) -> bool. Returns trade dicts."""
    log = DayLog()

    def gate(c, D, E, side):
        log.cur = D["d"]
        return gatefn(c, D, E, side)

    old_px = dce.NS["entry_px"]

    def px(c, D, e, side):
        if c.get("limit"):
            return px_limit(c, D, e, side, slip)
        r = old_px(c, D, e, side)
        if r is None or not slip:
            return r
        Bx, P, Sx, q = r
        return Bx, P + side * slip, Sx, q
    dce.NS["entry_px"] = px
    dce.NS.update(COST=cost, SW=None, TK2=None, STOPDAY=False, DAY_LIMIT=limit, DMAX={})
    try:
        rows = dce.NS["sim_dce"]([card], gate, days if days is not None else S["DAYS"], MODE, log)
    finally:
        dce.NS.update(COST=dce.b107.COST, DAY_LIMIT=dce.DAY_LIMIT0)
        dce.NS["entry_px"] = old_px
    assert len(rows) == len(log)
    by = {(L["d"], L["e"], L["side"]): L for L in log}
    tr = []
    for r in rows:
        L = by[(r[0], r[4][2], r[2])]
        D = S["byd"].get(r[0]) or S["live_byd"][r[0]]
        tr.append({"d": r[0], "e": L["e"], "m": D["B"][L["e"]]["m"], "side": r[2], "P": L["P"], "S0": L["S0"],
                   "q": L["q"], "j": L["j"], "x": L["x"], "why": r[5], "pnl": r[3]})
    return tr


LIMIT_INTRABAR = set()


def px_limit(c, D, e, side, slip=0.0):
    """Limit at the signal close, valid for the entry minute only. slip > 0: the bar must trade `slip` through the
    limit to fill (queue model). (bars, fill, stop, shares) or None (unfilled = no trade)."""
    B = D["B"]
    b, sb = B[e], B[e - 1]
    if b is None or sb is None:
        return None
    lvl = sb["c"]
    thr = lvl - side * slip
    if side * (b["o"] - thr) <= 0:
        P = b["o"]
    elif (side > 0 and b["l"] <= thr) or (side < 0 and b["h"] >= thr):
        P = lvl
        LIMIT_INTRABAR.add((D["d"], e, side))
    else:
        return None
    Sx = b107.cents_stop(D["_istop"], side)
    if (P - Sx) * side <= 0:
        return None
    q = int(math.floor(b107.RISK / abs(P - Sx) + 1e-9))
    if q < 1:
        return None
    return B, P, Sx, q


def g_plain(c, D, E, side):
    return True


def g_v7(c, D, E, side):
    return S["gate"](c, D, E, side)


def daily(tr):
    a = np.zeros(len(S["dates"]))
    for t in tr:
        a[S["ix"][t["d"]]] += t["pnl"]
    return a


def pidx(d):
    return dce.pidx(d)


def in_dev(d):
    return DEV[0] <= d <= DEV[1]


# ---------------------------------------------------------------- features of a JB-1 trade

def bands(B, g):
    c = [B[i]["c"] for i in range(g - 19, g + 1)]
    m = sum(c) / 20.0
    s = st.pstdev(c)
    return m + 2 * s, m, m - 2 * s, s


def _day_cache(D):
    k = id(D)
    cch = S.setdefault("_dc", {})
    if k in cch:
        return cch[k]
    B = D["B"]
    n = len(B)
    vw, cum_pv, cum_v = [None] * n, 0.0, 0.0
    hi, lo = [None] * n, [None] * n
    h, lw = -1e18, 1e18
    bw = [None] * n
    for i, b in enumerate(B):
        if b is None:
            vw[i], hi[i], lo[i] = vw[i - 1] if i else None, hi[i - 1] if i else None, lo[i - 1] if i else None
            continue
        tp = (b["h"] + b["l"] + b["c"]) / 3.0
        cum_pv += tp * max(b["v"], 0)
        cum_v += max(b["v"], 0)
        vw[i] = cum_pv / cum_v if cum_v > 0 else b["c"]
        h, lw = max(h, b["h"]), min(lw, b["l"])
        hi[i], lo[i] = h, lw
        if i >= 19 and all(B[x] is not None for x in range(i - 19, i + 1)):
            u, _m, l_, _s = bands(B, i)
            bw[i] = u - l_
    cch[k] = (vw, hi, lo, bw)
    return cch[k]


def atr1(B, g, k=14):
    trs = []
    for i in range(max(1, g - k + 1), g + 1):
        b, p = B[i], B[i - 1]
        if b is None or p is None:
            continue
        trs.append(max(b["h"], p["c"]) - min(b["l"], p["c"]))
    return sum(trs) / len(trs) if trs else float("nan")


def features(t):
    D = S["byd"].get(t["d"]) or S["live_byd"][t["d"]]
    B = D["B"]
    e, side, P, S0 = t["e"], t["side"], t["P"], t["S0"]
    g = e - 1
    vw, hi, lo, bw = _day_cache(D)
    u, m, l_, sd = bands(B, g)
    cg = B[g]["c"]
    a1 = atr1(B, g)
    f = {}
    f["stop_c"] = abs(P - S0) * 100.0
    f["stop_atr"] = abs(P - S0) / a1 if a1 > 0 else float("nan")
    f["stop_bp"] = abs(P - S0) / P * 1e4
    f["capped"] = abs(abs(P - S0) - P * 0.0025) < 0.011
    f["excess_sd"] = side * (cg - (u if side > 0 else l_)) / sd if sd > 0 else float("nan")
    f["bw_bp"] = (u - l_) / cg * 1e4
    prev = [x for x in bw[19:g] if x is not None]
    f["bw_ratio"] = (u - l_) / (sum(prev) / len(prev)) if prev else float("nan")
    f["gap_c"] = side * (P - cg) * 100.0
    f["vs_open"] = side * (cg - B[0]["o"]) > 0
    f["vs_vwap"] = side * (cg - vw[g]) > 0
    # new extreme chase: the signal close beyond the day's high (long) / low (short) of the bars before it
    if side > 0:
        f["new_ext"] = g >= 1 and cg >= hi[g - 1]
        f["dist_ext_atr"] = (hi[g] - P) / a1 if a1 > 0 else float("nan")
    else:
        f["new_ext"] = g >= 1 and cg <= lo[g - 1]
        f["dist_ext_atr"] = (P - lo[g]) / a1 if a1 > 0 else float("nan")
    f["atr1"] = a1
    f["min"] = B[e]["m"]
    f["hold"] = max(0, t["j"] - e)
    return f


def walk_R(t, takes=(0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0)):
    """From the fill, stop fixed at S0, no take, flat at F: MFE in R before the stop, stop hit, and the R of each fixed
    take (gross). Stop before take inside one bar (conservative)."""
    D = S["byd"][t["d"]]
    B, F = D["B"], D["F"]
    s, P, S0 = t["side"], t["P"], t["S0"]
    R = abs(P - S0)
    mfe = 0.0
    res = {k: None for k in takes}
    out_end = None
    for j in range(t["e"], len(B)):
        b = B[j]
        if b is None:
            continue
        if j >= F:
            out_end = s * (b["o"] - P) / R
            break
        if j > t["e"]:
            if s * (b["o"] - S0) <= 0:
                out_end = s * (b["o"] - P) / R
                for k in takes:
                    if res[k] is None and s * (b["o"] - P) / R >= k:
                        res[k] = s * (b["o"] - P) / R
                break
            fo = s * (b["o"] - P) / R
            for k in takes:
                if res[k] is None and fo >= k:
                    res[k] = fo
        adv = (b["l"] if s > 0 else b["h"])
        if s * (adv - S0) <= 0:
            out_end = -1.0
            break
        fav = s * ((b["h"] if s > 0 else b["l"]) - P) / R
        for k in takes:
            if res[k] is None and fav >= k:
                res[k] = k
        mfe = max(mfe, fav)
    if out_end is None:
        last = [b for b in B[:F] if b is not None][-1]
        out_end = s * (last["c"] - P) / R
    for k in takes:
        if res[k] is None:
            res[k] = out_end
    return mfe, out_end <= -1.0 + 1e-9, res, out_end


# ---------------------------------------------------------------- printing helpers

def grp(title, trs, keyfn, order=None, periods=False):
    by = defaultdict(list)
    for t in trs:
        by[keyfn(t)].append(t)
    keys = order if order else sorted(by, key=lambda k: (str(type(k)), k))
    print("   %s" % title)
    for k in keys:
        xs = by.get(k, [])
        if not xs:
            continue
        n = len(xs)
        tot = sum(x["pnl"] for x in xs)
        won = 100.0 * sum(x["pnl"] > 0 for x in xs) / n
        rr = [x["pnl"] / 100.0 for x in xs]
        tt = dce.tstat(rr) if n > 2 else float("nan")
        line = "      %-22s n %5d won %5.1f%% $ %+9.0f $/tr %+7.2f t %+5.2f" % (str(k)[:22], n, won, tot, tot / n, tt)
        if periods:
            pp = []
            for i in range(3):
                ys = [x["pnl"] for x in xs if pidx(x["d"]) == i]
                pp.append("%+7.2f(%d)" % (sum(ys) / len(ys), len(ys)) if ys else "   -   ")
            line += " | dev %s check %s hold %s" % tuple(pp)
        print(line)


def bucket(x, edges, fmt="%g"):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "nan"
    for i, e in enumerate(edges):
        if x < e:
            lo = edges[i - 1] if i else None
            return ("<" + fmt % e) if lo is None else (fmt % lo + "-" + fmt % e)
    return ">=" + fmt % edges[-1]


def border(edges, fmt="%g"):
    out = ["<" + fmt % edges[0]]
    for i in range(1, len(edges)):
        out.append(fmt % edges[i - 1] + "-" + fmt % edges[i])
    out.append(">=" + fmt % edges[-1])
    return out


def day_labels():
    lab = {}
    for r in csv.DictReader(open(LABELS_CSV)):
        d = dt.date.fromisoformat(r["date"])
        lab[d] = "CHOP" if r["CHOP"] == "1" else ("TREND" if r["T1"] in ("1", "-1") else "OTHER")
    return lab


# ---------------------------------------------------------------- the autopsy

TB = border([600, 630, 660, 690, 720, 750, 780, 810, 840, 870, 900, 930], "%d")


def tbucket(m):
    k = (m - 570) // 30
    h0 = 570 + 30 * k
    return "%02d:%02d" % (h0 // 60, h0 % 60)


def autopsy(name, trs, periods):
    lab = S["lab"]
    print("=" * 10, "AUTOPSY %s: %d trades %s" % (name, len(trs), "(all periods; check/hold = description only)"
                                                  if periods else "(DEV 2016-04-01..2021-12-31 only)"))
    for t in trs:
        if "f" not in t:
            t["f"] = features(t)
    tot = sum(t["pnl"] for t in trs)
    print("   total $ %+.0f over %d trades, $/tr %+.2f, won %.1f%%" % (tot, len(trs), tot / max(1, len(trs)),
                                                                     100.0 * sum(t["pnl"] > 0 for t in trs) / max(1, len(trs))))
    grp("side", trs, lambda t: "long" if t["side"] > 0 else "short", periods=periods)
    grp("time of day (30-min bucket of the entry)", trs, lambda t: tbucket(t["m"]), periods=periods)
    nth = {}
    cnt = Counter()
    for t in sorted(trs, key=lambda t: (t["d"], t["e"])):
        cnt[t["d"]] += 1
        nth[(t["d"], t["e"])] = cnt[t["d"]]
    grp("n-th trade of the day", trs, lambda t: min(nth[(t["d"], t["e"])], 6), periods=periods)
    ed = [20, 30, 40, 50, 60, 80, 100, 150]
    grp("stop width, cents", trs, lambda t: bucket(t["f"]["stop_c"], ed), border(ed), periods)
    ea = [1, 1.5, 2, 3, 4, 6]
    grp("stop width, 1-min ATR(14) units", trs, lambda t: bucket(t["f"]["stop_atr"], ea), border(ea), periods)
    eb = [5, 7.5, 10, 15, 20, 25]
    grp("stop width, basis points of price (cap 25)", trs, lambda t: bucket(t["f"]["stop_bp"], eb), border(eb), periods)
    ew = [0.6, 0.8, 1.0, 1.25, 1.5, 2.0]
    grp("band width / the day's mean band width so far (squeeze < 1 < expansion)", trs,
        lambda t: bucket(t["f"]["bw_ratio"], ew), border(ew), periods)
    ex = [0.1, 0.25, 0.5, 1.0]
    grp("close beyond the band, in band sd", trs, lambda t: bucket(t["f"]["excess_sd"], ex), border(ex), periods)
    grp("G4 parts at the signal: (with open, with VWAP)", trs,
        lambda t: "open %s vwap %s" % ("Y" if t["f"]["vs_open"] else "n", "Y" if t["f"]["vs_vwap"] else "n"),
        periods=periods)
    grp("W1 engine gate (G4BASE) would allow", trs, lambda t: "allowed" if t["g4"] else "refused", periods=periods)
    grp("day type (END OF DAY label, split only)", trs, lambda t: lab.get(t["d"], "NA"), periods=periods)
    grp("signal close at a new day extreme (high for longs, low for shorts)", trs,
        lambda t: "new extreme" if t["f"]["new_ext"] else "inside range", periods=periods)
    ed2 = [0.5, 1, 2, 4]
    grp("fill to the day's extreme so far, ATR units (0 = at the high/low)", trs,
        lambda t: bucket(t["f"]["dist_ext_atr"], ed2), border(ed2), periods)
    eh = [2, 5, 10, 20, 40, 80]
    grp("minutes in the trade", trs, lambda t: bucket(t["f"]["hold"], eh, "%d"), border(eh, "%d"), periods)
    eg = [-5, -1, 1, 5, 10]
    grp("next-open fill vs the signal close, cents (+ = worse)", trs, lambda t: bucket(t["f"]["gap_c"], eg, "%d"),
        border(eg, "%d"), periods)
    grp("exit", trs, lambda t: t["why"], periods=periods)
    # MFE / fixed takes
    takes = (0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0)
    rows = [walk_R(t, takes) for t in trs]
    n = len(rows) or 1
    print("   MFE before the stop (stop fixed at entry, no take, flat 15:54): reach +0.5R %.1f%% | +1R %.1f%% | +2R %.1f%%"
          " | stopped %.1f%% | held to the flat %.1f%%" % (
              100.0 * sum(r[0] >= 0.5 for r in rows) / n, 100.0 * sum(r[0] >= 1 for r in rows) / n,
              100.0 * sum(r[0] >= 2 for r in rows) / n, 100.0 * sum(r[1] for r in rows) / n,
              100.0 * sum(not r[1] for r in rows) / n))
    costR = [2 * COST_J * t["q"] / 100.0 for t in trs]
    print("   fixed take in R (gross R/trade; net at 1c+comm; stop at entry; no keeper):")
    for k in takes + ("none",):
        g = [(r[2][k] if k != "none" else r[3]) for r in rows]
        net = [x - c for x, c in zip(g, costR)]
        print("      take %-5s gross %+.4f R  net %+.4f R  t(net) %+5.2f" % (k, np.mean(g), np.mean(net), dce.tstat(net)))
    grossR = [t["pnl"] / 100.0 + c for t, c in zip(trs, costR)]
    print("   cost per trade at 1c+comm: mean %.3f R; by stop width (cents):" % np.mean(costR))
    by = defaultdict(list)
    for t, c, gr in zip(trs, costR, grossR):
        by[bucket(t["f"]["stop_c"], ed)].append((c, gr, t["pnl"] / 100.0))
    for k in border(ed):
        xs = by.get(k)
        if xs:
            print("      %-8s n %5d cost %.3f R | gross %+.4f R | net %+.4f R" % (
                k, len(xs), np.mean([x[0] for x in xs]), np.mean([x[1] for x in xs]), np.mean([x[2] for x in xs])))


def cost_sens(name, card, gfn, mask_dev):
    print("   COST / SLIPPAGE SENSITIVITY %s (%s): $ total and $/trade at each per-share cost a side" % (
        name, "dev only" if mask_dev else "all periods"))
    for lab_, cost in (("commission only (0c)", COMM), ("1c + comm (desk)", COST_J), ("3c + comm", 0.03 + COMM),
                       ("10c + comm", 0.10 + COMM), ("15c + comm", 0.15 + COMM)):
        tr = run_card(card, gfn, cost)
        if mask_dev:
            tr = [t for t in tr if in_dev(t["d"])]
        tot = sum(t["pnl"] for t in tr)
        print("      %-22s n %5d $ %+9.0f $/tr %+6.2f" % (lab_, len(tr), tot, tot / max(1, len(tr))))
    tr = run_card(card, gfn, COST_J, slip=0.10)
    if mask_dev:
        tr = [t for t in tr if in_dev(t["d"])]
    tot = sum(t["pnl"] for t in tr)
    print("      %-22s n %5d $ %+9.0f $/tr %+6.2f" % ("1c+comm, 10c ENTRY slip", len(tr), tot, tot / max(1, len(tr))))


def live_book():
    if not os.path.exists(BOOK):
        print("   (no trade book)")
        return
    rows = [json.loads(x) for x in open(BOOK) if x.strip()]
    jb = [r for r in rows if r.get("card_id") and "jb1" in r["card_id"].lower() or str(r.get("line", "")).lower()
          in ("jb-1", "jb1")]
    print("   LIVE TRADE BOOK (trader/desk/learn/trade_book.jsonl), JB-1 rows: %d" % len(jb))
    for w in sorted({r["window"] for r in jb}):
        xs = [r for r in jb if r["window"] == w and r.get("usd") is not None]
        if not xs:
            continue
        sl = [((r["entry_px"] - r["signal_px"]) * (1 if r["side"] == "long" else -1) * 100) for r in xs
              if r.get("signal_px")]
        rk = [r["risk_usd"] for r in xs if r.get("risk_usd")]
        stops = [r for r in xs if r.get("exit_reason") == "stop"]
        print("      %s n %d won %d $ %+.2f | fill vs signal close: mean %+.1fc (n %d) | risk at fill: mean $%.0f, over $110"
              " on %d | stops %d, mean R %.3f | sides %s" % (
                  w, len(xs), sum(r["usd"] > 0 for r in xs), sum(r["usd"] for r in xs), np.mean(sl) if sl else 0,
                  len(sl), np.mean(rk) if rk else 0, sum(x > 110 for x in rk), len(stops),
                  np.mean([r["R"] for r in stops]) if stops else 0, dict(Counter(r["side"] for r in xs))))


def run_autopsy(dev_only):
    S["lab"] = day_labels()
    card = S["jb"]
    for name, gfn in (("PLAIN", g_plain), ("V7", g_v7)):
        tr = run_card(card, gfn)
        for t in tr:
            D = S["byd"][t["d"]]
            t["g4"] = bool(S["gate"](card, D, D["B"][t["e"]]["t"], t["side"]))
        if dev_only:
            tr = [t for t in tr if in_dev(t["d"])]
        S["auto_" + name] = tr
        autopsy(name, tr, periods=not dev_only)
        cost_sens(name, card, gfn, dev_only)
        print()
    live_book()


# ---------------------------------------------------------------- variants (V7 with one change)

STEP_A = [
    ("TAKE", "TAKE150", {"take": 150.0}), ("TAKE", "TAKE200", {"take": 200.0}), ("TAKE", "TAKE300", {"take": 300.0}),
    ("TAKE", "TAKE400", {"take": 400.0}), ("TAKE", "TAKENONE", {"take": None}),
    ("MINSTOP", "MINSTOP10", {"minstop_bp": 10}), ("MINSTOP", "MINSTOP15", {"minstop_bp": 15}),
    ("MINSTOP", "MINSTOP20", {"minstop_bp": 20}),
    ("SKIPTIGHT", "SKIPTIGHT10", {"skiptight_bp": 10}), ("SKIPTIGHT", "SKIPTIGHT15", {"skiptight_bp": 15}),
    ("LIMIT", "LIMIT", {"limit": True}),
    ("FIRSTN", "FIRST1", {"maxtr": 1}), ("FIRSTN", "FIRST2", {"maxtr": 2}), ("FIRSTN", "FIRST3", {"maxtr": 3}),
    ("WINDOW", "WIN1000-1530", {"window": (600, 930)}), ("WINDOW", "WIN0930-1400", {"window": (570, 840)}),
    ("WINDOW", "WIN1000-1400", {"window": (600, 840)}),
    ("SQUEEZE", "SKIPSQZ06", {"squeeze": ("lt", 0.6)}), ("SQUEEZE", "SKIPWIDE125", {"squeeze": ("gt", 1.25)}),
    ("TWOCLOSE", "TWOCLOSE", {"twoclose": True}),
    ("LONGONLY", "LONGONLY", {"longonly": True}),
]


def spec_events(D, sp):
    B = D["B"]
    out = []
    for g, side, stop in D["ev"]["jb1"]:
        P = B[g + 1]["o"]
        m = B[g + 1]["m"]
        if "window" in sp and not (sp["window"][0] <= m < sp["window"][1]):
            continue
        if "skiptight_bp" in sp and abs(P - stop) < P * sp["skiptight_bp"] / 1e4:
            continue
        if "minstop_bp" in sp:
            x = P * sp["minstop_bp"] / 1e4
            if abs(P - stop) < x:
                stop = P - side * x
        if "squeeze" in sp:
            vw, hi, lo, bw = _day_cache(D)
            u, _m, l_, _s = bands(B, g)
            prev = [x for x in bw[19:g] if x is not None]
            if prev:
                r = (u - l_) / (sum(prev) / len(prev))
                k, v = sp["squeeze"]
                if (k == "lt" and r < v) or (k == "gt" and r > v):
                    continue
        if sp.get("twoclose"):
            if g - 1 < 20 or any(B[x] is None for x in range(g - 20, g)):
                continue
            u1, _m1, l1, _s1 = bands(B, g - 1)
            c1 = B[g - 1]["c"]
            if not ((side > 0 and c1 > u1) or (side < 0 and c1 < l1)):
                continue
        out.append((g, side, stop))
    return out


def variant(name, sp, days=None):
    """(card, gate) of V7 with the change sp. Writes D['ev'][src] on the days."""
    src = "jbv_" + name
    for D in (days if days is not None else S["DAYS"]):
        D["ev"][src] = spec_events(D, sp)
    card = dict(S["jb"], src=src, cid=JB1)
    if "take" in sp:
        card["take"] = sp["take"]
    if sp.get("maxtr"):
        card["maxtr"] = sp["maxtr"]
    if sp.get("limit"):
        card["limit"] = True
    if sp.get("longonly"):
        return card, (lambda c, D, E, side: side > 0 and g_v7(c, D, E, side))
    return card, g_v7


def step_a():
    dev_days = [D for D in S["DAYS"] if in_dev(D["d"])]
    nd = len(dev_days)
    S["dates"], S["ix"] = [D["d"] for D in dev_days], {D["d"]: i for i, D in enumerate(dev_days)}
    base_tr = run_card(S["jb"], g_v7, days=dev_days)
    v7 = sum(t["pnl"] for t in base_tr) / nd
    print("STEP A (DEV days only, %d trade days; $ per trade day = dev total / dev days). V7 dev: n %d $/day %+.3f" % (
        nd, len(base_tr), v7))
    # reproduction: V7 with an empty change must give the same trades
    c0, g0 = variant("NOCHANGE", {}, dev_days)
    same = run_card(c0, g0, days=dev_days)
    print("   check: V7 rebuilt from copied events: n %d $/day %+.3f -> %s" % (
        len(same), sum(t["pnl"] for t in same) / nd,
        "same" if [(t["d"], t["e"], t["side"], round(t["pnl"], 6)) for t in same] ==
        [(t["d"], t["e"], t["side"], round(t["pnl"], 6)) for t in base_tr] else "DIFFERENT"))
    res = []
    for fam, name, sp in STEP_A:
        c, g = variant(name, sp, dev_days)
        LIMIT_INTRABAR.clear()
        tr = run_card(c, g, days=dev_days)
        pd_ = sum(t["pnl"] for t in tr) / nd
        extra = ""
        if sp.get("limit"):
            amb = sum(1 for t in tr if (t["d"], t["e"], t["side"]) in LIMIT_INTRABAR and t["j"] == t["e"]
                      and t["why"] == "take")
            extra = " | intrabar limit fills %d, of them take on the entry bar %d" % (
                sum(1 for t in tr if (t["d"], t["e"], t["side"]) in LIMIT_INTRABAR), amb)
        res.append((fam, name, pd_, len(tr)))
        print("   %-10s %-14s n %5d $/day %+8.3f gain vs V7 %+7.3f%s" % (fam, name, len(tr), pd_, pd_ - v7, extra))
    print("   SELECTION (rule in the prereg): per family the dev-best setting; kept if it beats V7; top 8 by gain")
    best = {}
    for fam, name, pd_, n in res:
        if fam not in best or pd_ > best[fam][1] + 1e-12 or (abs(pd_ - best[fam][1]) <= 1e-12 and n < best[fam][2]):
            best[fam] = (name, pd_, n)
    kept = sorted([(f, b) for f, b in best.items() if b[1] > v7], key=lambda x: -(x[1][1] - v7))[:8]
    for f, b in best.items():
        print("      %-10s best %-14s gain %+7.3f %s" % (f, b[0], b[1] - v7, "KEPT" if (f, b) in kept else "dropped"))
    print("   CHOSEN: %s" % ", ".join(b[0] for f, b in kept))
    S["dates"], S["ix"] = [D["d"] for D in S["DAYS"]], {D["d"]: i for i, D in enumerate(S["DAYS"])}


# ---------------------------------------------------------------- scoring (the pre-registered run)

CHOSEN = ["TAKENONE", "LONGONLY", "FIRST1", "WIN1000-1400", "MINSTOP20", "SKIPWIDE125", "TWOCLOSE", "SKIPTIGHT15"]
PRIOR_TRIES = 100
N_JB = PRIOR_TRIES + len(STEP_A)
ARM, LOCK, TRAIL = 200.0, 100.0, 0.005


def sim_rand(D, j0, side, P, Sx, q, take, cost):
    """A random-entry trade from the open of bar j0: stop, take (or none), the desk keeper (arm +$200, lock +$100,
    trail 0.5%), flat at F. Same order of checks as the engine (open: flat, stop, take; then in the minute)."""
    B, F = D["B"], D["F"]
    tk = None if take is None else P + side * take / q
    lock = b107.cents_stop(P + side * LOCK / q, side)
    best, armed, Sc = P, False, Sx
    for j in range(j0, len(B)):
        b = B[j]
        if b is None:
            continue
        if j > j0:
            if j >= F:
                return side * (b["o"] - P) * q - 2 * cost * q
            if side * (b["o"] - Sc) <= 0:
                return side * (b["o"] - P) * q - 2 * cost * q
            if tk is not None and side * (b["o"] - tk) >= 0:
                return side * (b["o"] - P) * q - 2 * cost * q
        if (side > 0 and b["l"] <= Sc) or (side < 0 and b["h"] >= Sc):
            return side * (Sc - P) * q - 2 * cost * q
        if tk is not None and ((side > 0 and b["h"] >= tk) or (side < 0 and b["l"] <= tk)):
            return side * (tk - P) * q - 2 * cost * q
        best = max(best, b["h"]) if side > 0 else min(best, b["l"])
        if not armed and side * (best - P) * q >= ARM:
            armed = True
        if armed:
            tr = best * (1 - side * TRAIL)
            new = b107.cents_stop(max(lock, tr) if side > 0 else min(lock, tr), side)
            if side * (new - Sc) > 0:
                Sc = new
    last = [b for b in B if b is not None][-1]
    return side * (last["c"] - P) * q - 2 * cost * q


def control(tr, take, rng, cost=COST_J):
    hm = dce.pmask(2)
    prep = []
    for t in tr:
        D = S["byd"][t["d"]]
        mins = [(j, b["m"]) for j, b in enumerate(D["B"]) if b is not None and j < D["F"]]
        fm = D["B"][D["F"]]["m"] if D["F"] < D["n"] and D["B"][D["F"]] is not None else 954
        lo = t["m"]
        hi = max(lo, min(900, fm - 1))
        prep.append((D, mins, lo, hi, t["side"], t["S0"] - t["P"], t["q"]))
    means, fulls = [], []
    for _ in range(NRAND):
        a = np.zeros(len(S["dates"]))
        for D, mins, lo, hi, side, ds, q in prep:
            r = int(rng.integers(lo, hi + 1))
            j0 = next((j for j, m in mins if m >= r), None)
            if j0 is None:
                continue
            P = D["B"][j0]["o"]
            a[S["ix"][D["d"]]] += sim_rand(D, j0, side, P, P + ds, q, take, cost)
        means.append(a[hm].mean())
        fulls.append(a.mean())
    return np.array(means), np.array(fulls)


def maxdd(a):
    c = np.cumsum(a)
    return float((np.maximum.accumulate(np.concatenate([[0.0], c]))[1:] - c).max()) if len(a) else 0.0


def write_series(name, a, tr):
    with open(os.path.join(OUTDIR, name + "_daily.csv"), "w") as f:
        f.write("date,pnl\n")
        for d, v in zip(S["dates"], a):
            f.write("%s,%.6f\n" % (d.isoformat(), v))
    with open(os.path.join(OUTDIR, name + "_trades.csv"), "w") as f:
        f.write("date,entry_min,side,entry,stop,shares,exit_bar,exit,why,pnl\n")
        for t in tr:
            f.write("%s,%02d:%02d,%d,%.4f,%.4f,%d,%d,%.4f,%s,%.4f\n" % (
                t["d"].isoformat(), t["m"] // 60, t["m"] % 60, t["side"], t["P"], t["S0"], t["q"], t["j"], t["x"],
                t["why"], t["pnl"]))


def ledger_mod():
    sys.path.insert(0, os.path.join(REPO, "trader-desk"))
    import trial_ledger  # noqa: E402
    return trial_ledger


def desk_other():
    """The W1 desk without JB-1: every other W1 card alone with the W1 gate and its own $750 limit, summed by day."""
    a = np.zeros(len(S["dates"]))
    for cid, c in S["cards"].items():
        if cid == JB1:
            continue
        a += daily(run_card(c, g_v7))
    return a


def score():
    S["lab"] = day_labels()
    lab = np.array([S["lab"].get(d, "NA") for d in S["dates"]])
    years = len(S["dates"]) / 252.0
    tl = ledger_mod()
    print("JB-1 rip, the pre-registered run (prereg trader/research/jb1_rip/prereg.md sha256 %s). Trade days %d "
          "(%s..%s). Engine run_desk_chop_exit (batch 149), one card alone, mode %s, per-card day limit $%.0f, judged "
          "at 1c + $0.0035 a share a side; 10 cent entry slip as the second cost test. Seed %d." % (
              PREREG_SHA256[:12], len(S["dates"]), S["dates"][0], S["dates"][-1], MODE, DAY_LIMIT, SEED))
    print("DSR at N_JB = %d (prior JB-1 tries %d + Step A settings %d) and at the trial ledger's N." % (
        N_JB, PRIOR_TRIES, len(STEP_A)))
    print()
    run_autopsy(False)
    print()
    base = {}
    for name, (c, g) in (("V7", (S["jb"], g_v7)), ("PLAIN", (S["jb"], g_plain))):
        tr = run_card(c, g)
        a = daily(tr)
        a10 = daily(run_card(c, g, slip=0.10))
        base[name] = (tr, a, a10)
        write_series(name, a, tr)
        per = [float(a[dce.pmask(i)].mean()) for i in range(3)]
        print("BASELINE %-5s n %5d (%.0f a year) $ %+9.0f | $/day dev %+7.3f check %+7.3f hold %+7.3f | t %+5.2f | "
              "10c entry slip $ %+9.0f" % (name, len(tr), len(tr) / years, a.sum(), *per, dce.tstat(a), a10.sum()))
    print()
    other = desk_other()
    print("W1 desk without JB-1 (10 cards, each alone, W1 gate, own $750 limit): $ %+.0f | hold $ %+.0f" % (
        other.sum(), other[dce.pmask(2)].sum()))
    print()
    verdicts = {}
    hm = dce.pmask(2)
    for name in CHOSEN:
        sp = dict(STEP_A[[x[1] for x in STEP_A].index(name)][2])
        c, g = variant(name, sp)
        LIMIT_INTRABAR.clear()
        tr = run_card(c, g)
        a = daily(tr)
        tr10 = run_card(c, g, slip=0.10)
        a10 = daily(tr10)
        a0 = daily(run_card(c, g, cost=COMM))
        write_series(name, a, tr)
        per = [float(a[dce.pmask(i)].mean()) for i in range(3)]
        per10 = [float(a10[dce.pmask(i)].mean()) for i in range(3)]
        diffs = {}
        for bn in ("V7", "PLAIN"):
            ba = base[bn][1]
            diffs[bn] = [float((a - ba)[dce.pmask(i)].mean()) for i in range(3)]
        t = dce.tstat(a)
        bt = dce.boot_t(a, np.random.default_rng(SEED))
        d = tl.describe([float(x) for x in a])
        dsr_jb = tl.deflate(d, N=N_JB)["dsr"]
        dsr_all = tl.deflate(d)
        take = c.get("take", 100.0)
        cm, cf = control(tr, take, np.random.default_rng(SEED))
        p95 = float(np.percentile(cm, 95))
        prank = 100.0 * float(np.mean(cm < per[2]))
        fails = []
        for bn in ("V7", "PLAIN"):
            if not all(x > 0 for x in diffs[bn]):
                fails.append("not ahead of %s in every period" % bn)
        if not t >= 3:
            fails.append("t < 3")
        if not bt >= 3:
            fails.append("bootstrap t < 3")
        if not per[2] > p95:
            fails.append("hold <= random-entry p95")
        if not (dsr_jb is not None and dsr_jb >= 0.95):
            fails.append("DSR < 0.95")
        if not a.sum() > 0:
            fails.append("total <= 0 at 1c")
        if not a10.sum() > 0:
            fails.append("total <= 0 with 10c entry slip")
        v = "FAIL" if fails else "PASS"
        won = 100.0 * sum(x["pnl"] > 0 for x in tr) / max(1, len(tr))
        print("=" * 20, name, v, "(" + "; ".join(fails) + ")" if fails else "")
        print("   n %5d (%.0f a year) won %5.1f%% $ %+9.0f | $/day dev %+7.3f check %+7.3f hold %+7.3f | t %+5.2f "
              "boot t %+5.2f | maxDD %.0f" % (len(tr), len(tr) / years, won, a.sum(), *per, t, bt, maxdd(a)))
        for bn in ("V7", "PLAIN"):
            print("   vs %-5s $/day diff dev %+7.3f check %+7.3f hold %+7.3f" % (bn, *diffs[bn]))
        print("   DSR at N %d: %s | at ledger N %s: %s (psr0 %s)" % (N_JB, dsr_jb, dsr_all["N"], dsr_all["dsr"],
                                                                       dsr_all["psr0"]))
        print("   random-entry control (200 runs; same day, side, shares, stop distance and take; entry minute in "
              "[fill, 15:00]; keeper and flat as the engine): hold mean %+.3f p95 %+.3f; variant hold %+.3f at "
              "percentile %.1f; full-sample control mean %+.3f vs variant %+.3f" % (
                  cm.mean(), p95, per[2], prank, cf.mean(), a.mean()))
        print("   costs: commission only $ %+.0f | 1c+comm $ %+.0f | 10c entry slip $ %+.0f (n %d), $/day dev %+.3f "
              "check %+.3f hold %+.3f" % (a0.sum(), a.sum(), a10.sum(), len(tr10), *per10))
        if sp.get("limit"):
            print("   limit intrabar fills %d" % len(LIMIT_INTRABAR))
        bytype = {}
        for ty in ("TREND", "CHOP", "OTHER"):
            m = lab == ty
            bytype[ty] = {"days": int(m.sum()), "mean": float(a[m].mean()), "v7": float(base["V7"][1][m].mean())}
            print("   %-5s days %4d $/day %+7.3f (V7 %+7.3f) | dev %+7.3f check %+7.3f hold %+7.3f" % (
                ty, m.sum(), a[m].mean(), base["V7"][1][m].mean(),
                *[a[m & dce.pmask(i)].mean() for i in range(3)]))
        dv7 = other + base["V7"][1]
        dvar = other + a
        desk = {}
        for per_, m in (("hold", hm), ("all", np.ones(len(a), bool))):
            desk[per_] = {"with_v7": float(dv7[m].sum()), "with_var": float(dvar[m].sum()),
                          "dd_v7": maxdd(dv7[m]), "dd_var": maxdd(dvar[m]), "t_v7": dce.tstat(dv7[m]),
                          "t_var": dce.tstat(dvar[m])}
            x = desk[per_]
            print("   DESK EFFECT (%s): W1 desk with V7 $ %+.0f maxDD %.0f t %+.2f | with %s $ %+.0f maxDD %.0f t %+.2f | "
                  "change $ %+.0f" % (per_, x["with_v7"], x["dd_v7"], x["t_v7"], name, x["with_var"], x["dd_var"],
                                     x["t_var"], x["with_var"] - x["with_v7"]))
        verdicts[name] = {"verdict": v, "fails": fails, "trades": len(tr), "trades_per_year": len(tr) / years,
                          "won": won, "total": float(a.sum()), "per_day": per, "diff": diffs, "t": t, "boot_t": bt,
                          "dsr_jb": dsr_jb, "n_jb": N_JB, "dsr_ledger": dsr_all, "ctrl_hold_mean": float(cm.mean()),
                          "ctrl_p95": p95, "ctrl_pct": prank, "total_comm_only": float(a0.sum()),
                          "total_10c": float(a10.sum()), "per_day_10c": per10, "by_type": bytype, "desk": desk,
                          "daily_csv": os.path.relpath(os.path.join(OUTDIR, name + "_daily.csv"), REPO)}
        print()
        sys.stdout.flush()
    print("VERDICTS")
    for k in CHOSEN:
        print("   %-14s %s%s" % (k, verdicts[k]["verdict"], "" if not verdicts[k]["fails"] else
                                 " (" + "; ".join(verdicts[k]["fails"]) + ")"))
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1, default=float)
    print("Research only, shadow. Windows 1-3 stay frozen; a PASS is only a DRAFT card for Major first.")


# ---------------------------------------------------------------- live days (IEX bars, information only)

def ema_rising_5m(allbars, upto_t):
    """5-minute EMA50 on closes of 5-minute bars ending at or before upto_t (all days, in order): did its last step
    rise? (+1 rose, -1 fell, 0 flat or unknown)"""
    closes = []
    cur = None
    for b in allbars:
        if b["t"] > upto_t:
            break
        k = b["t"] // 300
        if cur is None or k != cur[0]:
            if cur is not None:
                closes.append(cur[1])
            cur = [k, b["c"]]
        else:
            cur[1] = b["c"]
    if cur is not None:
        closes.append(cur[1])
    if len(closes) < 52:
        return 0
    a = 2.0 / 51
    e = closes[0]
    prev = e
    for c in closes[1:]:
        prev, e = e, e + a * (c - e)
    return 1 if e > prev else (-1 if e < prev else 0)


def live():
    """Replay V7~ (G4 only, from this file's own reads), PLAIN and the 8 variants on the live days in LIVE_BARS
    (rows [epoch seconds, o, h, l, c, v, "YYYY-MM-DD" New York, minute of day], IEX feed)."""
    raw = json.load(open(LIVE_BARS))
    days = {}
    for r in raw:
        days.setdefault(r[6], []).append({"t": r[0], "m": r[7], "o": r[1], "h": r[2], "l": r[3], "c": r[4], "v": r[5]})
    allbars = []
    LD = []
    for ds in sorted(days):
        bars = sorted(days[ds], key=lambda b: b["m"])
        bym = {b["m"]: b for b in bars}
        grid, last = [], None
        t0 = bars[0]["t"] - 60 * (bars[0]["m"] - 570)
        for m in range(570, 960):
            b = bym.get(m)
            if b is None:
                c = last["c"] if last else bars[0]["o"]
                b = {"t": t0 + 60 * (m - 570), "m": m, "o": c, "h": c, "l": c, "c": c, "v": 0}
            grid.append(b)
            last = b
        for b in grid:
            b["hm"] = "%02d:%02d" % (b["m"] // 60, b["m"] % 60)
        allbars += grid
        d = dt.date.fromisoformat(ds)
        F = next(i for i, b in enumerate(grid) if b["m"] >= 954)
        D = {"d": d, "B": grid, "TQ": None, "F": F, "n": len(grid), "ev": {}, "chk": {}, "replay": False}
        b109.jb_events(D)
        LD.append(D)
    S["live_byd"] = {D["d"]: D for D in LD}
    S["byd"] = S.get("byd", {})
    S["jb"] = {"cid": JB1, "name": "JB-1", "kind": "enter", "src": "jb1", "stop": ("index",), "sym": "QQQ"}

    def g4(c, D, E, side):
        B = D["B"]
        jj = next(i for i, b in enumerate(B) if b["t"] == E)
        if jj < 1:
            return False
        lc = B[jj - 1]["c"]
        vw, _h, _l, _bw = _day_cache(D)
        er = ema_rising_5m(allbars, B[jj - 1]["t"])
        if side > 0:
            return lc > B[0]["o"] and lc > vw[jj - 1] and er > 0
        return lc < B[0]["o"] and lc < vw[jj - 1] and er < 0
    global g_v7
    g_v7 = g4
    print("LIVE DAYS (IEX 1-minute bars from Alpaca data, %s; information only). V7~ = JB-1 with G4 only (this file's "
          "own open / VWAP / 5-minute EMA50 reads; window 1 also has Rule One and the choppy-day block, not simulated). "
          "Engine as the backtest; fills at the next open, 1c + comm." % ", ".join(sorted(days)))
    runs = [("V7~", S["jb"], g4), ("PLAIN", S["jb"], g_plain)]
    for name in CHOSEN:
        sp = dict(STEP_A[[x[1] for x in STEP_A].index(name)][2])
        c, g = variant(name, sp, LD)
        runs.append((name, c, g))
    for name, c, g in runs:
        tr = run_card(c, g, days=LD)
        byday = defaultdict(list)
        for t in tr:
            byday[t["d"]].append(t)
        cells = []
        for D in LD:
            xs = byday.get(D["d"], [])
            cells.append("%s n %d $ %+.0f" % (D["d"].strftime("%d %b"), len(xs), sum(x["pnl"] for x in xs)))
        print("   %-13s total n %3d $ %+7.0f | %s" % (name, len(tr), sum(t["pnl"] for t in tr), " | ".join(cells)))
        if name in ("V7~", "PLAIN"):
            for t in tr:
                if t["d"] == LD[-1]["d"]:
                    print("        %s %s %s fill %.2f stop %.2f q %d -> %s %.2f $ %+.2f" % (
                        t["d"], "%02d:%02d" % (t["m"] // 60, t["m"] % 60), "long" if t["side"] > 0 else "short",
                        t["P"], t["S0"], t["q"], t["why"], t["x"], t["pnl"]))


# ---------------------------------------------------------------- run modes

def frozen_ok():
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    assert h == PREREG_SHA256, "prereg changed since the code froze it (%s)" % h


def main():
    mode = os.environ.get("JR_MODE", "score")
    if mode == "autopsy_dev":
        setup()
        print("JB-1 rip, AUTOPSY on DEV days only (2016-04-01..2021-12-31). Engine run_desk_chop_exit (batch 149), "
              "JB-1 alone, mode %s, per-card day limit $%.0f, 1c + $0.0035 a share a side unless stated." % (
                  MODE, DAY_LIMIT))
        run_autopsy(True)
        return
    if mode == "step_a":
        setup()
        step_a()
        return
    if mode == "live":
        live()
        return
    frozen_ok()
    setup()
    os.makedirs(OUTDIR, exist_ok=True)
    if mode == "smoke":
        for name in CHOSEN:
            sp = dict(STEP_A[[x[1] for x in STEP_A].index(name)][2])
            c, g = variant(name, sp)
            tr = run_card(c, g)
            print("   %-14s trades %5d per period %s" % (name, len(tr), [sum(1 for t in tr if pidx(t["d"]) == i)
                                                                         for i in range(3)]))
        return
    score()


if __name__ == "__main__":
    main()
