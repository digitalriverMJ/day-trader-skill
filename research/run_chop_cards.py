"""Choppy-day cards: FADE-RN, ACD-FILTER-46C, WAVE (5m, 2m), WAVE-ROUGH-5m, CLIFF (5m, 2m). Pre-registered in
research/chop_cards_prereg.md (commit 36d91e8) before this code existed; 7 trials registered in
trader-desk/trial_ledger.py (batch and family chop-cards) before the first result run.

Research only, shadow: no orders, no broker calls, no change to research/run_desk_chop_exit.py or the batch 149
engine (imported, not edited), trader-desk/, a card file, a live runner or a scheduled task. Windows 1-3 stay
frozen; a PASS is only a candidate for a separate pre-registered shadow card that Jose and Major decide (Major first).

Standalone cards: a minute-by-minute simulator on QQQ 1-minute bars (market entries at the next bar's open, stops
and targets on highs and lows, stop first, $100 risk capped at floor(200,000 / entry) shares, 1 cent slippage +
$0.0035 commission a share a side judged, 2 cents information). ACD-FILTER-46C runs inside the batch 149 engine
(research/run_desk_chop_exit.py, W1 TAKE) as an extra gate condition on Card 46C only.

Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/run_chop_cards.py > trader/research/chop_cards_out.txt
       CC_SMOKE=1 ... (counts only, no $; also prints e* from dev ER values)

E_STAR below: printed by CC_SMOKE=1 (dev full sessions, minutes 10:00..15:50, no $), frozen here before the first
scoring run.
Smoke finding (counts only, before any $): the ACD filter refuses no Card 46C entry in W1 (46C enters by 10:29,
mostly before 09:45; only 71 failed-A events happen by 10:29 and none precede a same-side 46C entry). The rule is
run as registered anyway; its difference is 0 on every day.
AMENDMENTS: none.
"""
import csv
import datetime as dt
import json
import math
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_desk_chop_exit as dce  # noqa: E402

b144, b149, b108, b108d, b131, b133, b88 = dce.b144, dce.b149, dce.b108, dce.b108d, dce.b131, dce.b133, dce.b88
NY = b88.NY
PERIODS = dce.PERIODS
PNAMES = dce.PNAMES
SEED = 20261218
NRAND = 200
SLIP1, SLIP2, COMM = 0.01, 0.02, 0.0035
RISK, BP = 100.0, 200000.0
CID46C = "i46c-narrow-range-orb-qqq-reentry"
OUT = dce.OUT
OUTDIR = os.path.join(OUT, "chop_cards")
DAYCARDS = os.path.join(OUT, "day_cards.csv")
E_STAR = 0.072641  # frozen from CC_SMOKE=1 (503,334 dev ER values, 1,434 full dev sessions) before the first
# scoring run; the sea gauge code (bb76b9e) froze 0.072653 for its own G1 from the same definition (small
# difference in the dev minutes counted); this card uses its own value as pre-registered.
TRIALS = ("FADE-RN", "ACD-FILTER-46C", "WAVE-5m", "WAVE-2m", "WAVE-ROUGH-5m", "CLIFF-5m", "CLIFF-2m")
W0, W1E = 600, 900  # WAVE / CLIFF entry window (fill minute)
F0, F1 = 660, 900   # FADE-RN touch window

X = {}       # date -> per-day arrays and reads
SESS = []
G = {}       # global concatenated arrays over the trade days (for the vector re-score and controls)


# ---------------------------------------------------------------- data

def load():
    raw = b88.load()
    sess = sorted(raw)
    SESS[:] = sess
    for d in sess:
        bars = raw[d]
        m = np.array([b["m"] for b in bars], int)
        assert np.all(np.diff(m) > 0)
        x = {"m": m, "o": np.array([b["o"] for b in bars], float), "h": np.array([b["h"] for b in bars], float),
             "l": np.array([b["l"] for b in bars], float), "c": np.array([b["c"] for b in bars], float)}
        x["n"] = len(m)
        x["F"] = min(954, int(m[-1]) - 5)
        x["full"] = bool(m[-1] == 959 and len(m) >= 385 and 954 in set(m.tolist()))
        x["rng"] = float(x["h"].max() - x["l"].min())
        # grid closes for ER
        cg = np.empty(390)
        bi, last = 0, x["o"][0]
        for k in range(390):
            while bi < len(m) and m[bi] <= 570 + k:
                last = x["c"][bi]
                bi += 1
            cg[k] = last
        x["cg"] = cg
        x["cs"] = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(cg)))])  # cs[k] = sum_{i=1..k} |cg[i]-cg[i-1]|
        X[d] = x
    for i, d in enumerate(sess):
        x = X[d]
        x["M20"] = float(np.median([X[q]["rng"] for q in sess[i - 20:i]])) if i >= 20 else None
        if i >= 15:
            trs = []
            for q0, q in zip(sess[i - 15:i - 1], sess[i - 14:i]):
                pc = X[q0]["c"][-1]
                trs.append(max(X[q]["h"].max(), pc) - min(X[q]["l"].min(), pc))
            x["ATR14"] = float(np.mean(trs))
        else:
            x["ATR14"] = None


def er(x, t):
    g = t - 570
    L = min(60, g)
    den = x["cs"][g - 1] - x["cs"][g - L]
    if den <= 0:
        return 1.0
    return abs(x["cg"][g - 1] - x["cg"][g - L]) / den


def build_global(dates):
    offs, parts = {}, {k: [] for k in "ohlcm"}
    o = 0
    for d in dates:
        x = X[d]
        offs[d] = o
        for k in "ohlcm":
            parts[k].append(x[k])
        o += x["n"]
    for k in "ohlcm":
        G[k] = np.concatenate(parts[k])
    G["off"] = offs


# ---------------------------------------------------------------- trade mechanics

def shares(P, S):
    dist = abs(P - S)
    if dist <= 0:
        return 0
    return int(min(math.floor(RISK / dist + 1e-9), math.floor(BP / P)))


def sim_trade(x, j0, s, P, S, T, hold, limit=False):
    """Scalar: (exit index, exit price, why). Entry at bar j0 (open fill, or a limit fill inside it)."""
    m, o, h, l = x["m"], x["o"], x["h"], x["l"]
    xm = min(int(m[j0]) + hold, x["F"])
    why_t = "flat" if xm == x["F"] else "time"
    for k in range(j0, x["n"]):
        if k > j0 and m[k] >= xm:
            return k, o[k], why_t
        adv, fav = (l[k], h[k]) if s > 0 else (h[k], l[k])
        if s * (adv - S) <= 0:
            return k, (o[k] if (k > j0 and s * (o[k] - S) <= 0) else S), "stop"
        if T is not None and not (limit and k == j0) and s * (fav - T) >= 0:
            return k, (o[k] if (k > j0 and s * (o[k] - T) >= 0) else T), "target"
    return x["n"] - 1, x["c"][-1], "eod"


def pnl(q, s, P, xp, slip):
    return q * s * (xp - P) - 2 * q * (slip + COMM)


def vec_sim(days, j0, s, P, S, T, hold, no_t0):
    """Vector version of sim_trade over many trades (same rules). Returns exit prices and why codes."""
    n = len(days)
    if n == 0:
        return np.zeros(0), np.zeros(0, int)
    off = np.array([G["off"][d] for d in days])
    nn = np.array([X[d]["n"] for d in days])
    Fd = np.array([X[d]["F"] for d in days])
    g = off + j0
    m0 = G["m"][g]
    xm = np.minimum(m0 + hold, Fd)
    e = np.array([np.searchsorted(X[d]["m"], v) for d, v in zip(days, xm)])
    e = np.maximum(e, j0 + 1)
    has_e = e < nn
    E = off + np.minimum(e, nn - 1)
    Wn = int((E - g).max()) + 1
    idx = g[:, None] + np.arange(Wn)[None, :]
    valid = idx < np.where(has_e, E, off + nn)[:, None]
    idx = np.minimum(idx, len(G["o"]) - 1)
    H, Lw, O = G["h"][idx], G["l"][idx], G["o"][idx]
    sc = s[:, None]
    adv = np.where(sc > 0, Lw, H)
    fav = np.where(sc > 0, H, Lw)
    hs = (sc * (adv - S[:, None]) <= 0) & valid
    ht = (sc * (fav - T[:, None]) >= 0) & valid
    ht[:, 0] &= ~no_t0
    BIG = 10 ** 9
    ps = np.where(hs.any(1), hs.argmax(1), BIG)
    pt = np.where(ht.any(1), ht.argmax(1), BIG)
    r = np.arange(n)
    xp = np.where(has_e, G["o"][E], G["c"][off + nn - 1])
    why = np.where(has_e, 0, 3)
    st = (ps < BIG) & (ps <= pt)
    tg = (pt < BIG) & ~st
    os_ = O[r, np.minimum(ps, Wn - 1)]
    ot = O[r, np.minimum(pt, Wn - 1)]
    xs = np.where((ps > 0) & (s * (os_ - S) <= 0), os_, S)
    xt = np.where((pt > 0) & (s * (ot - T) >= 0), ot, T)
    xp = np.where(st, xs, np.where(tg, xt, xp))
    why = np.where(st, 1, np.where(tg, 2, why))
    return xp, why


WHY = {"time": 0, "flat": 0, "stop": 1, "target": 2, "eod": 3}


def run_trades(sigs_by_day, hold, rough=False):
    """sigs_by_day: d -> list of (fill_j, side, P, S, T or callable, limit, signal_bar_j, info) in time order. One trade
    at a time. Returns trade dicts."""
    out = []
    for d in sorted(sigs_by_day):
        x = X[d]
        busy = -1
        for sg in sigs_by_day[d]:
            j0, s, P, S, T, limit, kb, info = sg
            if kb < busy or (limit and j0 <= busy):
                continue
            if rough and not (er(x, int(x["m"][j0])) <= E_STAR):
                continue
            if s * (P - S) <= 0:
                continue
            q = shares(P, S)
            if q < 1:
                continue
            k, xp, why = sim_trade(x, j0, s, P, S, T, hold, limit)
            busy = k
            out.append({"d": d, "j0": j0, "m": int(x["m"][j0]), "s": s, "P": P, "S": S, "T": T, "q": q, "k": k,
                        "xm": int(x["m"][k]), "x": float(xp), "why": why, "pnl": pnl(q, s, P, xp, SLIP1),
                        "pnl2": pnl(q, s, P, xp, SLIP2), "info": info})
    return out


# ---------------------------------------------------------------- the cards' signals

def fade_sigs(off_lv):
    sig = {}
    for d in DATES:
        x = X[d]
        m, h, l = x["m"], x["h"], x["l"]
        Hg = np.full(390, np.nan)
        Lg = np.full(390, np.nan)
        Hg[m - 570] = h
        Lg[m - 570] = l
        lo, hi = l.min(), h.max()
        k0 = int(math.floor((lo * 0.99 - off_lv) / 5.0))
        k1 = int(math.ceil((hi * 1.01 - off_lv) / 5.0))
        ev = []
        for kk in range(k0, k1 + 1):
            L = 5.0 * kk + off_lv
            if L <= 0:
                continue
            badB = np.concatenate([[0], np.cumsum(np.nan_to_num(Hg, nan=-1e9) > L * (1 - 0.0030))])
            badA = np.concatenate([[0], np.cumsum(np.nan_to_num(Lg, nan=1e9) < L * (1 + 0.0030))])
            armB = armA = spent = False
            for j in range(x["n"]):
                g = m[j] - 570
                if g >= 30:
                    if badB[g] - badB[g - 30] == 0:
                        armB = True
                    if badA[g] - badA[g - 30] == 0:
                        armA = True
                tB, tA = h[j] >= L, l[j] <= L
                inwin = F0 <= m[j] <= F1 and m[j] < x["F"]
                if not spent and inwin and armB and tB:
                    ev.append((j, -1, L))
                    spent = True
                elif not spent and inwin and armA and tA:
                    ev.append((j, 1, L))
                    spent = True
                if tB:
                    armB = False
                if tA:
                    armA = False
        ev.sort()
        out = []
        for j, s, L in ev:
            P = L - 0.01 if s < 0 else L + 0.01
            S = L * 1.0012 if s < 0 else L * 0.9988
            T = P * (1 - 0.0020) if s < 0 else P * (1 + 0.0020)
            out.append((j, s, P, S, T, True, j, {"L": L}))
        if out:
            sig[d] = out
    return sig


def candles(x, N):
    m = x["m"]
    k = (m - 570) // N
    C = []
    st = 0
    for i in range(1, x["n"] + 1):
        if i == x["n"] or k[i] != k[st]:
            C.append({"a": st, "b": i - 1, "o": x["o"][st], "h": x["h"][st:i].max(), "l": x["l"][st:i].min(),
                      "c": x["c"][i - 1]})
            st = i
    return C


def wave_sigs(N, mult=0.5):
    sig = {}
    for d in DATES:
        x = X[d]
        M20 = x["M20"]
        C = candles(x, N)
        out = []
        for i in range(4, len(C)):
            ci = C[i]
            jf = ci["b"] + 1
            if jf >= x["n"]:
                continue
            fm = x["m"][jf]
            if not (W0 <= fm <= W1E and fm < x["F"]):
                continue
            pv = C[i - 1]
            for s, trig in ((-1, ci["c"] < ci["o"] and ci["c"] < pv["l"]), (1, ci["c"] > ci["o"] and ci["c"] > pv["h"])):
                if not trig:
                    continue
                leg = None
                for L in range(12, 3, -1):
                    if i - L < 0:
                        continue
                    cs = C[i - L:i]
                    col = sum(1 for c in cs if (c["c"] > c["o"] if s < 0 else c["c"] < c["o"]))
                    if col < 0.75 * L:
                        continue
                    net = (cs[-1]["c"] - cs[0]["o"]) * (-s)
                    if net < 0.25 * M20:
                        continue
                    bodies = [abs(c["c"] - c["o"]) for c in cs]
                    if not bodies[-1] < 0.5 * max(bodies):
                        continue
                    leg = (L, net, cs)
                    break
                if leg is None:
                    continue
                L, net, cs = leg
                P = x["o"][jf]
                if s < 0:
                    S = max(max(c["h"] for c in cs), ci["h"]) + 0.01
                else:
                    S = min(min(c["l"] for c in cs), ci["l"]) - 0.01
                T = P + s * mult * net
                out.append((jf, s, P, S, T, False, ci["b"], {"L": L, "net": net}))
        if out:
            sig[d] = out
    return sig


def cliff_sigs(N):
    sig = {}
    for d in DATES:
        x = X[d]
        M20 = x["M20"]
        C = candles(x, N)
        c1 = x["c"]
        setup = {-1: None, 1: None}
        trig = []
        for bi, cd in enumerate(C):
            # (1) armed setups: 1-minute closes inside this candle
            hits = []
            for s in (-1, 1):
                su = setup[s]
                if su is None or len(su["P"]) < 2:
                    continue
                for j in range(cd["a"], cd["b"] + 1):
                    if (s < 0 and c1[j] < su["plo"]) or (s > 0 and c1[j] > su["phi"]):
                        hits.append((j, s, su))
                        break
            for j, s, su in sorted(hits, key=lambda z: z[0]):
                trig.append((j, s, su["phi"] if s < 0 else su["plo"], su["size"]))
                setup[s] = None
            # (2) the candle closes: pause update
            for s in (-1, 1):
                su = setup[s]
                if su is None:
                    continue
                su["P"].append(cd)
                hi = max(c["h"] for c in su["P"])
                lo = min(c["l"] for c in su["P"])
                ok = hi - lo < 0.35 * su["size"] and len(su["P"]) <= 6
                if s < 0:
                    ok = ok and hi - su["ext"] <= 0.5 * su["size"]
                else:
                    ok = ok and su["ext"] - lo <= 0.5 * su["size"]
                if not ok:
                    setup[s] = None
                else:
                    su["phi"], su["plo"] = hi, lo
            # (3) new legs ending at this candle
            for s in (-1, 1):
                if setup[s] is not None:
                    continue
                best = None
                for L in range(3, 13):
                    a = bi - L + 1
                    if a < 0:
                        break
                    size = (C[a]["o"] - cd["c"]) if s < 0 else (cd["c"] - C[a]["o"])
                    if best is None or size > best[0]:
                        best = (size, a)
                if best is not None and best[0] >= 0.35 * M20:
                    size, a = best
                    ext = min(c["l"] for c in C[a:bi + 1]) if s < 0 else max(c["h"] for c in C[a:bi + 1])
                    setup[s] = {"size": size, "ext": ext, "P": []}
        out = []
        for j, s, edge, size in sorted(trig, key=lambda z: z[0]):
            jf = j + 1
            if jf >= x["n"]:
                continue
            fm = x["m"][jf]
            if not (W0 <= fm <= W1E and fm < x["F"]):
                continue
            P = x["o"][jf]
            S = edge + 0.01 if s < 0 else edge - 0.01
            T = P + s * size
            out.append((jf, s, P, S, T, False, j, {"size": size}))
        if out:
            sig[d] = out
    return sig


# ---------------------------------------------------------------- ACD (QQQ bars only)

ACD = {}


def build_acd():
    for d in DATES:
        x = X[d]
        m, h, l, c = x["m"], x["h"], x["l"], x["c"]
        orm = (m >= 570) & (m <= 584)
        if not orm.any() or x["ATR14"] is None:
            continue
        ORH, ORL = h[orm].max(), l[orm].min()
        Au, Ad = ORH + 0.25 * x["ATR14"], ORL - 0.25 * x["ATR14"]
        res = {}
        for s, A, edge in ((1, Au, ORH), (-1, Ad, ORL)):
            touched, cnt = False, 0
            for j in range(x["n"]):
                if m[j] < 585:
                    continue
                if not touched and s * ((h[j] if s > 0 else l[j]) - A) >= 0:
                    touched = True
                if not touched:
                    continue
                if s * (c[j] - A) > 0:
                    cnt += 1
                    if cnt >= 8:
                        res[("made", s)] = int(m[j])
                        break
                elif s * (c[j] - edge) <= 0:
                    res[s] = int(m[j])
                    break
                else:
                    cnt = 0
        ACD[d] = res


def acd_gate_factory(base_gate):
    def gate(c, D, E, side):
        ok = base_gate(c, D, E, side)
        if not ok or c["cid"] != CID46C:
            return ok
        fm = ACD.get(D["d"], {}).get(side)
        if fm is None:
            return True
        t = dt.datetime.fromtimestamp(E, NY)
        mm = t.hour * 60 + t.minute
        if mm > fm:
            STATS["acd_refused"][side] += 1
            return False
        return True
    return gate


STATS = {"acd_refused": Counter()}


# ---------------------------------------------------------------- stats

def pidx(d):
    return dce.pidx(d)


def pmask(i):
    return np.array([pidx(d) == i for d in DATES])


def daily_of(trades, key="pnl"):
    a = np.zeros(len(DATES))
    for t in trades:
        a[DIX[t["d"]]] += t[key]
    return a


def maxdd_daily(a):
    cum = np.cumsum(a)
    peak = np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:]
    return float((peak - cum).max()) if len(a) else 0.0


def labels():
    lab = {}
    for r in csv.DictReader(open(DAYCARDS)):
        v = r["eod_label"]
        lab[dt.date.fromisoformat(r["date"])] = "OTHER" if v == "MIXED" else v
    return np.array([lab.get(d, "NA") for d in DATES])


def control(trades, hold, limit, rng):
    """200 random-entry runs: hold mean daily $ of each."""
    hm = pmask(2)
    days = [t["d"] for t in trades]
    s = np.array([t["s"] for t in trades], float)
    q = np.array([t["q"] for t in trades], float)
    ds = np.array([abs(t["P"] - t["S"]) for t in trades])
    dt_ = np.array([abs(t["T"] - t["P"]) for t in trades])
    lo = np.array([t["m"] for t in trades])
    hi = np.array([min(900, X[t["d"]]["F"] - 1) for t in trades])
    hi = np.maximum(hi, lo)
    dix = np.array([DIX[d] for d in days])
    means, fulls = [], []
    for _ in range(NRAND):
        r = rng.integers(lo, hi + 1)
        j0 = np.array([np.searchsorted(X[d]["m"], v) for d, v in zip(days, r)])
        ok = np.array([j < X[d]["n"] and X[d]["m"][j] < X[d]["F"] for d, j in zip(days, j0)])
        dd_, jj = [d for d, k in zip(days, ok) if k], j0[ok]
        P = np.array([X[d]["o"][j] for d, j in zip(dd_, jj)])
        S = P - s[ok] * ds[ok]
        T = P + s[ok] * dt_[ok]
        xp, _w = vec_sim(dd_, jj, s[ok], P, S, T, hold, np.zeros(len(jj), bool))
        p = q[ok] * s[ok] * (xp - P) - 2 * q[ok] * (SLIP1 + COMM)
        a = np.zeros(len(DATES))
        np.add.at(a, dix[ok], p)
        means.append(a[hm].mean())
        fulls.append(a.mean())
    return np.array(means), np.array(fulls)


def write_csv(name, arr):
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, name + "_daily.csv")
    with open(p, "w") as f:
        f.write("date,pnl\n")
        for d, v in zip(DATES, arr):
            f.write("%s,%.6f\n" % (d.isoformat(), v))
    return p


def write_trades(name, trades):
    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, name + "_trades.csv")
    with open(p, "w") as f:
        f.write("date,entry_min,side,entry,stop,target,shares,exit_min,exit,why,pnl_1c,pnl_2c,info\n")
        for t in trades:
            f.write("%s,%s,%d,%.4f,%.4f,%.4f,%d,%s,%.4f,%s,%.4f,%.4f,%s\n" % (
                t["d"].isoformat(), "%02d:%02d" % divmod(t["m"], 60), t["s"], t["P"], t["S"], t["T"], t["q"],
                "%02d:%02d" % divmod(t["xm"], 60), t["x"], t["why"], t["pnl"], t["pnl2"],
                json.dumps(t["info"], sort_keys=True).replace(",", ";")))
    return p


def summary(name, a, a2, trades=None):
    per = [a[pmask(i)].mean() for i in range(3)]
    s = "%-16s" % name
    if trades is not None:
        won = 100.0 * sum(1 for t in trades if t["pnl"] > 0) / (len(trades) or 1)
        s += " n %5d won %5.1f%%" % (len(trades), won)
    s += " $%+8.0f $/day %+6.2f | dev %+6.2f check %+6.2f hold %+6.2f | t %+5.2f | maxDD %6.0f | 2c $%+8.0f" % (
        a.sum(), a.mean(), per[0], per[1], per[2], dce.tstat(a), maxdd_daily(a), a2.sum())
    return s, per


def by_type(a, LAB):
    return " | ".join("%s days %d $/day %+7.2f" % (ty, (LAB == ty).sum(), a[LAB == ty].mean() if (LAB == ty).any() else 0)
                      for ty in ("CHOP", "TREND", "OTHER"))


def hedge(a, w1, LAB):
    cor = np.corrcoef(a, w1)[0, 1] if a.std() > 0 else float("nan")
    ch = LAB == "CHOP"
    corc = np.corrcoef(a[ch], w1[ch])[0, 1] if a[ch].std() > 0 else float("nan")
    comb = a + w1
    lines = ["   corr with W1 TAKE desk daily: all days %+.3f, CHOP days %+.3f" % (cor, corc)]
    for nm, arr in (("W1 TAKE", w1), ("W1 TAKE + card", comb)):
        lines.append("   %-15s $/day dev %+7.2f check %+7.2f hold %+7.2f | total $%+9.0f | maxDD (daily) %7.0f | t %+5.2f" % (
            nm, arr[pmask(0)].mean(), arr[pmask(1)].mean(), arr[pmask(2)].mean(), arr.sum(), maxdd_daily(arr),
            dce.tstat(arr)))
    return lines, float(cor), float(corc)


# ---------------------------------------------------------------- main

DATES = []
DIX = {}


def setup():
    DAYS, cards = b144.prepare()
    dates = [D["d"] for D in DAYS]
    dce.STATE.update(DAYS=DAYS, cards=cards, dates=dates)
    DATES[:] = dates
    DIX.update({d: i for i, d in enumerate(dates)})
    load()
    assert all(d in X and X[d]["M20"] is not None and X[d]["ATR14"] is not None for d in DATES)
    build_global(DATES)
    build_acd()
    return DAYS, cards


def card_trades():
    return {
        "FADE-RN": (run_trades(fade_sigs(0.0), 30), 30, True),
        "FADE-RN-placebo": (run_trades(fade_sigs(2.37), 30), 30, True),
        "WAVE-5m": (run_trades(wave_sigs(5), 60), 60, False),
        "WAVE-2m": (run_trades(wave_sigs(2), 60), 60, False),
        "WAVE-ROUGH-5m": (run_trades(wave_sigs(5), 60, rough=True), 60, False),
        "CLIFF-5m": (run_trades(cliff_sigs(5), 60), 60, False),
        "CLIFF-2m": (run_trades(cliff_sigs(2), 60), 60, False),
        "WAVE-5m-T1.0 (info)": (run_trades(wave_sigs(5, 1.0), 60), 60, False),
        "WAVE-2m-T1.0 (info)": (run_trades(wave_sigs(2, 1.0), 60), 60, False),
    }


def recheck(trades, hold, limit):
    """The vector simulator re-scores the real trades; must give the same exits."""
    if not trades:
        return True
    xp, _w = vec_sim([t["d"] for t in trades], np.array([t["j0"] for t in trades]),
                     np.array([t["s"] for t in trades], float), np.array([t["P"] for t in trades]),
                     np.array([t["S"] for t in trades]), np.array([t["T"] for t in trades]), hold,
                     np.full(len(trades), limit))
    return bool(np.allclose(xp, [t["x"] for t in trades], atol=1e-9))


def smoke():
    global E_STAR
    setup()
    print("SMOKE (counts only, no $): trade days %d (%s..%s)" % (len(DATES), DATES[0], DATES[-1]))
    vals = [er(X[d], t) for d in DATES if pidx(d) == 0 and X[d]["full"] for t in range(600, 951)]
    E_STAR = float(np.percentile(vals, 33.33))
    print("E_STAR = %.6f (dev ER values %d, full dev sessions %d)" % (
        E_STAR, len(vals), sum(1 for d in DATES if pidx(d) == 0 and X[d]["full"])))
    print("ACD failed A days: up %d down %d; made up %d down %d" % (
        sum(1 for d in ACD if 1 in ACD[d]), sum(1 for d in ACD if -1 in ACD[d]),
        sum(1 for d in ACD if ("made", 1) in ACD[d]), sum(1 for d in ACD if ("made", -1) in ACD[d])))
    T = card_trades()
    for k, (tr, hold, limit) in T.items():
        print("   %-20s trades %5d days %4d sides %s exits %s per period %s vector re-score %s" % (
            k, len(tr), len({t["d"] for t in tr}), dict(Counter(t["s"] for t in tr)), dict(Counter(t["why"] for t in tr)),
            [sum(1 for t in tr if pidx(t["d"]) == i) for i in range(3)], "same" if recheck(tr, hold, limit) else "DIFF"))
    base_gate = b144.STATE["gate"]
    b144.STATE["gate"] = acd_gate_factory(base_gate)
    try:
        rows = dce.run("W1", "P100")
    finally:
        b144.STATE["gate"] = base_gate
    base = dce.run("W1", "P100")
    print("   ACD-FILTER-46C: base trades %d (46C %d), variant trades %d (46C %d), refused %s" % (
        len(base), sum(1 for r in base if r[6] == CID46C), len(rows), sum(1 for r in rows if r[6] == CID46C),
        dict(STATS["acd_refused"])))


def main():
    assert E_STAR is not None, "E_STAR not frozen"
    setup()
    print("Choppy-day cards (prereg research/chop_cards_prereg.md, 36d91e8). Trade days %d (%s..%s). 1 cent slippage "
          "+ $0.0035 a share a side judged; 2 cents information. Seed %d. E_STAR %.6f." % (
              len(DATES), DATES[0], DATES[-1], SEED, E_STAR))
    LAB = labels()
    print("Day labels (eod_label of day_cards.csv, MIXED = OTHER): %s" % dict(Counter(LAB.tolist())))
    sys.stdout.flush()

    # (0) the desk base and its reproduction
    base = dce.run("W1", "P100")
    base2 = dce.run("W1", "P100", 2)
    ref149 = b149.run_job(("TP100", 1))[1][0]
    ok = dce.same_rows(base, ref149)
    refrow = b133.ref_row(dce.B149_OUT, "TP100")
    ok2, txt = b131.same_as(refrow, base)
    print("(0) W1 TAKE vs batch 149 engine TP100 trade for trade: %s; vs batch 149 TP100 row %s: %s -> %s" % (
        "same" if ok else "FAILED CHECK", refrow, txt, "same" if ok2 else "FAILED CHECK"))
    if not (ok and ok2):
        print("FAILED CHECK. STOP: nothing else reported.")
        return
    w1 = dce.daily(base)
    print()

    verdicts = {}
    os.makedirs(OUTDIR, exist_ok=True)

    # (1) ACD-FILTER-46C
    base_gate = b144.STATE["gate"]
    b144.STATE["gate"] = acd_gate_factory(base_gate)
    try:
        var2 = dce.run("W1", "P100", 2)
        STATS["acd_refused"].clear()
        var = dce.run("W1", "P100")
    finally:
        b144.STATE["gate"] = base_gate
    b46 = dce.daily([r for r in base if r[6] == CID46C])
    v46 = dce.daily([r for r in var if r[6] == CID46C])
    diff = v46 - b46
    vd = dce.daily(var)
    rng = np.random.default_rng(SEED)
    bt = dce.boot_t(diff, rng)
    per = [diff[pmask(i)].mean() for i in range(3)]
    desk_per = [(vd[pmask(i)].sum(), w1[pmask(i)].sum()) for i in range(3)]
    fails = []
    if not all(x > 0 for x in per):
        fails.append("46C difference not > 0 in every period")
    if not dce.tstat(diff) >= 3:
        fails.append("t < 3")
    if not bt >= 3:
        fails.append("bootstrap t < 3")
    if not all(v >= b - 1e-6 for v, b in desk_per):
        fails.append("W1 desk total worse in a period")
    v = "FAIL" if fails else "PASS"
    print("=" * 20, "ACD-FILTER-46C:", v, ("(" + "; ".join(fails) + ")") if fails else "")
    print("   ACD days: failed A up %d down %d; 46C entries refused by the filter: long %d short %d" % (
        sum(1 for d in ACD if 1 in ACD[d]), sum(1 for d in ACD if -1 in ACD[d]), STATS["acd_refused"][1],
        STATS["acd_refused"][-1]))
    print("   " + dce.desk_line("W1 TAKE", base) + " | 2c $%+9.0f" % dce.tot(base2))
    print("   " + dce.desk_line("W1 + ACD", var) + " | 2c $%+9.0f" % dce.tot(var2))
    b46r = [r for r in base if r[6] == CID46C]
    v46r = [r for r in var if r[6] == CID46C]
    print("   46C base n %d won %.1f%% $%+.0f | variant n %d won %.1f%% $%+.0f" % (
        len(b46r), 100.0 * sum(r[3] > 0 for r in b46r) / max(1, len(b46r)), dce.tot(b46r), len(v46r),
        100.0 * sum(r[3] > 0 for r in v46r) / max(1, len(v46r)), dce.tot(v46r)))
    print("   46C daily difference: dev %+.3f check %+.3f hold %+.3f | all %s | bootstrap t %.2f" % (
        per[0], per[1], per[2], dce.desc(diff), bt))
    print("   desk total by period (variant vs base): %s" % "  ".join(
        "%s %+.0f vs %+.0f" % (PNAMES[i], a, b) for i, (a, b) in enumerate(desk_per)))
    print("   46C difference by day type: %s" % by_type(diff, LAB))
    print("   max drawdown (daily) desk base %.0f variant %.0f" % (maxdd_daily(w1), maxdd_daily(vd)))
    print("   by line (vs W1 TAKE):")
    for s in dce.by_line("ACD", var, base):
        print(s)
    p = write_csv("ACD-FILTER-46C", diff)
    write_csv("ACD-FILTER-46C_desk_variant", vd)
    write_csv("W1_TAKE_desk", w1)
    verdicts["ACD-FILTER-46C"] = {"verdict": v, "fails": fails, "csv": os.path.relpath(p, b108.REPO),
                                  "t": dce.tstat(diff), "boot_t": bt, "per_day": per,
                                  "trades_46c": [len(b46r), len(v46r)]}
    print()
    sys.stdout.flush()

    # (2) standalone cards
    T = card_trades()
    pl = daily_of(T["FADE-RN-placebo"][0])
    for name in ("FADE-RN", "FADE-RN-placebo", "WAVE-5m", "WAVE-2m", "WAVE-ROUGH-5m", "CLIFF-5m", "CLIFF-2m",
                 "WAVE-5m-T1.0 (info)", "WAVE-2m-T1.0 (info)"):
        tr, hold, limit = T[name]
        judged = name in TRIALS
        a, a2 = daily_of(tr), daily_of(tr, "pnl2")
        line, per = summary(name, a, a2, tr)
        tag = name.split(" ")[0]
        write_trades(tag, tr)
        p = write_csv(tag, a)
        rc = recheck(tr, hold, limit)
        if not judged:
            print("=" * 20, name, "(information only, not judged)")
            print("   " + line)
            print("   exits %s | by day type: %s | vector re-score %s" % (
                dict(Counter(t["why"] for t in tr)), by_type(a, LAB), "same" if rc else "DIFFERENT"))
            for s in hedge(a, w1, LAB)[0]:
                print(s)
            print()
            continue
        rng = np.random.default_rng(SEED)
        bt = dce.boot_t(a, rng)
        cm, cf = control(tr, hold, limit, np.random.default_rng(SEED))
        p95 = float(np.percentile(cm, 95))
        hold_m = a[pmask(2)].mean()
        prank = 100.0 * float(np.mean(cm < hold_m))
        t = dce.tstat(a)
        fails = []
        if not all(x > 0 for x in per):
            fails.append("mean not > 0 in every period")
        if not t >= 3:
            fails.append("t < 3")
        if not bt >= 3:
            fails.append("bootstrap t < 3")
        if not hold_m > p95:
            fails.append("hold <= random-entry p95")
        if name == "FADE-RN":
            plp = [pl[pmask(i)].mean() for i in range(3)]
            if not all(per[i] > plp[i] for i in range(3)):
                fails.append("not above placebo levels in every period")
        v = "FAIL" if fails else "PASS"
        hl, cor, corc = hedge(a, w1, LAB)
        print("=" * 20, name, v, ("(" + "; ".join(fails) + ")") if fails else "")
        print("   " + line)
        print("   bootstrap t %.2f | random-entry control: hold mean of 200 runs avg %+.2f, p95 %+.2f; card hold %+.2f at "
              "percentile %.1f (control full-sample avg %+.2f)" % (bt, cm.mean(), p95, hold_m, prank, cf.mean()))
        if name == "FADE-RN":
            print("   placebo levels (+$2.37) $/day: dev %+.2f check %+.2f hold %+.2f" % tuple(
                pl[pmask(i)].mean() for i in range(3)))
        print("   exits %s | sides %s | vector re-score %s" % (dict(Counter(t_["why"] for t_ in tr)),
                                                               dict(Counter(t_["s"] for t_ in tr)),
                                                               "same" if rc else "DIFFERENT"))
        print("   by day type: %s" % by_type(a, LAB))
        for s in hl:
            print(s)
        for i in range(3):
            pt = [t_ for t_ in tr if pidx(t_["d"]) == i]
            print("      %-5s trades %5d won %5.1f%% $%+8.0f" % (PNAMES[i], len(pt), 100.0 * sum(
                t_["pnl"] > 0 for t_ in pt) / max(1, len(pt)), sum(t_["pnl"] for t_ in pt)))
        verdicts[name] = {"verdict": v, "fails": fails, "csv": os.path.relpath(p, b108.REPO), "trades": len(tr),
                          "won": 100.0 * sum(1 for t_ in tr if t_["pnl"] > 0) / max(1, len(tr)), "per_day": per,
                          "t": t, "boot_t": bt, "ctrl_p95": p95, "ctrl_pct": prank, "maxdd": maxdd_daily(a),
                          "corr_w1": cor, "corr_w1_chop": corc}
        print()
        sys.stdout.flush()
    print("(3) VERDICTS")
    for k in TRIALS:
        v = verdicts[k]
        print("   %-15s %s%s" % (k, v["verdict"], "" if not v["fails"] else " (" + "; ".join(v["fails"]) + ")"))
    with open(os.path.join(OUTDIR, "verdicts.json"), "w") as f:
        json.dump(verdicts, f, indent=1, default=float)
    print("   Research only. Windows 1-3 stay frozen; a PASS is only a candidate for a shadow card Jose and Major decide.")


if __name__ == "__main__":
    if os.environ.get("CC_SMOKE"):
        smoke()
    else:
        main()
