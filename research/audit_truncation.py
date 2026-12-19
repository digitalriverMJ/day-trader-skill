"""TRUNCATION AUDIT: an independent look-ahead check of the research engines (read only).

Idea: a signal that is honest at decision time T can be recomputed from the data that existed at T alone. For each
sampled entry, this script cuts the day's 1-minute bars at the decision point (and drops every later session), reruns
the SAME signal code on the cut data, and compares side, entry price and stop with what the full-day run produced. Any
difference means the full-day run used information from after T (look-ahead). It also re-derives some inputs with its
own code (EMA, 5-minute buckets, pivots, prior close, VIX date) so that a wrong definition is caught too.

Parts (each prints its counts; every mismatch goes to the CSV):
  0  data alignment: daily file vs 1-minute bars (which date a "previous close" belongs to), first bar at 09:30 ET
     across DST, missing minutes, flat zero-volume bars (forward fill), VIX date alignment (lag of the strongest
     correlation with QQQ's same-day return), day_cards pre_vix = the latest VIX date strictly before the day.
  1  EMA cards (run_batch148): sampled trades from trader/research/batch148_trades.csv (mode OWN). Events rebuilt
     from earlier sessions + today's bars before each candidate minute; the order that filled the trade must match
     (side, level, stop), the fill must be reachable (stop order: the bar trades through the level; entry =
     level or a gap open; market: the bar's open). Plus an own-code EMA9 / EMA20 rebuild of every sampled E1 entry.
  2  desk lines (run_batch107.prep_day, run_batch109.jb_events): sampled trades from
     trader/research/newbase_trades.csv (QQQ lines). prep_day / jb_events rerun on the bars up to the entry bar,
     with inputs re-derived here from earlier sessions only (sigma history, prior close and dividend, own floor
     pivots, earlier daily rows).
  3  gate reads at entry (run_batch95.Trend F1 / F2 / F4, run_batch105.Lines DAY / OPEN / zigzag / line, the live
     keep decision, run_batch116 CHOP X / XONLY): the full-data objects vs objects built from 40 earlier sessions plus
     today's closed bars only; at every sampled desk entry and at random (day, minute) points.
  4  desk_index directly (the original-cards signal engine): Card 2 with the 1% bracket, O1, Mauricio v1, Card 46,
     Card 46C. Every entry of sampled days: the full-day run (final=True) vs a run on the bars up to the entry bar
     (final=False).
  5  day_cards (pre_ and m1030_ fields used by the day-condition search) recomputed from earlier sessions and the
     09:30..10:29 bars; batch 150's N90 recomputed from the bars before 11:00.
  6  positive controls: two signals with a planted peek at the future (Card 2 on the day's final VWAP; E1 kept only
     when the day's last close is beyond the order level). The harness must flag them, or it is blind.
Usage: RESEARCH_DATA=<data dir> nice -n 10 python3 -I research/audit_truncation.py [--n 40] [--seed 7] [--parts 0123456]
Outputs (outside git): trader/research/audit/truncation_out.txt and truncation_mismatches.csv.
Read only: no research output, ledger, card or live file is written; no order, no download.
"""
import argparse
import bisect
import csv
import datetime as dt
import json
import math
import os
import random
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
import run_batch148 as b148  # noqa: E402  (also makes run_batch88.load cached)
import run_batch88 as b88  # noqa: E402
import desk_index as dix  # noqa: E402

OUTDIR = os.path.join(REPO, "trader", "research", "audit")
OUT_TXT = os.path.join(OUTDIR, "truncation_out.txt")
OUT_CSV = os.path.join(OUTDIR, "truncation_mismatches.csv")
RES = os.path.join(REPO, "trader", "research")

LOG = []
MISM = []


def say(s=""):
    print(s)
    LOG.append(s)
    sys.stdout.flush()


def bad(part, what, d, detail):
    MISM.append({"part": part, "what": what, "date": str(d), "detail": detail})


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def near(a, b, tol=1e-6):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= tol


# ---------------------------------------------------------------- part 0: data alignment

def part0(days, rng):
    say("PART 0: DATA ALIGNMENT")
    srt = sorted(days)
    daily = json.load(open(os.path.join(b88.DATA, "qqq", "QQQ-daily.json")))
    drow = {r[0]: r for r in daily}
    miss = [d for d in srt if d.isoformat() not in drow]
    extra = [r[0] for r in daily if r[0] >= srt[0].isoformat() and dt.date.fromisoformat(r[0]) not in days]
    say("   QQQ-daily dates vs 1-minute sessions: %d sessions without a daily row (%s), %d daily rows without a session"
        % (len(miss), ", ".join(str(x) for x in miss[:8]), len(extra)))
    for x in extra[:5]:
        bad(0, "daily row without a 1-minute session (date shift?)", x, "")
    # which session does the daily row of date d describe? lag of the best match of close-to-close returns
    q1 = {srt[i]: days[srt[i]][-1]["c"] / days[srt[i - 1]][-1]["c"] - 1 for i in range(1, len(srt))}
    dd = [r for r in daily if r[0] >= srt[0].isoformat()]
    qd = {dt.date.fromisoformat(dd[i][0]): dd[i][4] / dd[i - 1][4] - 1 for i in range(1, len(dd))}
    out = []
    for lag in (-1, 0, 1):
        xs, ys = [], []
        for i, d in enumerate(srt):
            j = i + lag
            if 0 <= j < len(srt) and d in q1 and srt[j] in qd:
                xs.append(q1[d])
                ys.append(qd[srt[j]])
        out.append((lag, float(np.corrcoef(xs, ys)[0, 1]), len(xs)))
    say("   daily-file alignment: corr(1-minute close-to-close return on d, daily-file return on d + lag): %s" % ", ".join(
        "lag %+d %.4f (n %d)" % x for x in out))
    if max(out, key=lambda x: x[1])[0] != 0:
        bad(0, "daily file shifted against the 1-minute sessions", "-", str(out))
    dv = b88.divs()
    dp, do = [], []
    for i, d in enumerate(srt[1:], 1):
        if d in dv:
            dp.append(abs(dv[d][0] - days[srt[i - 1]][-1]["c"]))
            do.append(abs(dv[d][0] - days[d][-1]["c"]))
    say("   run_batch88.divs prior close vs the previous session's last 1-minute close: median |diff| %.4f, 99th pct"
        " %.4f; vs the SAME session's last close: median %.4f (look-ahead would make the second one small)" % (
            float(np.median(dp)), float(np.percentile(dp, 99)), float(np.median(do))))
    if np.median(do) <= np.median(dp):
        bad(0, "prior close looks like the same day's close", "-", "")
    ndv = sum(1 for d in srt if d in dv and dv[d][1] > 0)
    say("   dividend adjustments found in the prior close (ex-dividend sessions): %d" % ndv)
    first = {}
    for d in srt:
        first.setdefault(days[d][0]["m"], []).append(d)
    say("   first bar minute of day (count): %s" % ", ".join("%s %d" % (hm(m), len(v)) for m, v in sorted(first.items())))
    for m, v in sorted(first.items()):
        if m != 570:
            for d in v[:5]:
                bad(0, "first bar not 09:30 ET", d, "first bar %s" % hm(m))
    dst = [d for d in srt if d.month in (3, 4, 10, 11)]
    say("   DST-transition months (Mar, Apr, Oct, Nov): %d days, first bar 09:30 on %d" % (
        len(dst), sum(1 for d in dst if days[d][0]["m"] == 570)))
    gaps = flat0 = 0
    full = [d for d in srt if not dix.is_early_close(d)]
    for d in full:
        b = days[d]
        if len(b) < 390:
            gaps += 1
        for k in range(1, len(b)):
            x, p = b[k], b[k - 1]
            if x["v"] == 0 and x["o"] == x["h"] == x["l"] == x["c"] == p["c"]:
                flat0 += 1
    say("   full sessions with fewer than 390 minutes: %d of %d (missing minutes are absent, not filled)" % (gaps, len(full)))
    say("   zero-volume flat bars equal to the previous close (a sign of forward fill): %d" % flat0)
    vp = os.path.join(RES, "day_cards_inputs", "vix.json")
    if os.path.exists(vp):
        vix = {dt.date.fromisoformat(k): v["c"] for k, v in json.load(open(vp)).items()}
        vd = sorted(vix)
        vr = {vd[i]: math.log(vix[vd[i]] / vix[vd[i - 1]]) for i in range(1, len(vd))}
        qr = {srt[i]: math.log(days[srt[i]][-1]["c"] / days[srt[i - 1]][-1]["c"]) for i in range(1, len(srt))}
        out = []
        for lag in (-1, 0, 1):
            xs, ys = [], []
            for i, d in enumerate(srt):
                j = i + lag
                if 0 <= j < len(srt) and d in qr and srt[j] in vr:
                    xs.append(qr[d])
                    ys.append(vr[srt[j]])
            out.append((lag, float(np.corrcoef(xs, ys)[0, 1]), len(xs)))
        say("   VIX date alignment: corr(QQQ return on day d, VIX log change on day d + lag): %s" % ", ".join(
            "lag %+d %.3f (n %d)" % x for x in out))
        best = min(out, key=lambda x: x[1])
        if best[0] != 0:
            bad(0, "VIX dates shifted", "-", "strongest correlation at lag %+d" % best[0])
        import day_cards as dc
        rows = [r for r in dc.load_cards() if r.get("pre_vix") is not None]
        smp = rng.sample(rows, min(400, len(rows)))
        mm = 0
        for r in smp:
            d = dt.date.fromisoformat(r["date"])
            k = max([x for x in vd if x < d], default=None)
            if k is None or abs(vix[k] - r["pre_vix"]) > 1e-3:
                mm += 1
                bad(0, "pre_vix not the latest VIX before the day", d, "csv %s own %s" % (r["pre_vix"], vix.get(k)))
            if d in vix and k is not None and abs(vix[d] - r["pre_vix"]) < 1e-9 and abs(vix[d] - vix[k]) > 1e-9:
                bad(0, "pre_vix equals the SAME day's VIX close", d, "")
        say("   day_cards pre_vix vs the VIX close of the latest date before the day: %d rows checked, %d differ"
            % (len(smp), mm))
    else:
        say("   (no VIX input file; VIX checks skipped)")
    say()


# ---------------------------------------------------------------- part 1: EMA cards (batch 148)

def own_buckets(days):
    """Independent 5-minute buckets from 09:30, continuous across sessions: list of dicts (d, T, o, h, l, c)."""
    out = []
    for d in sorted(days):
        cur = None
        for x in days[d]:
            k = (x["m"] - 570) // 5
            if cur is None or cur["k"] != k:
                if cur is not None:
                    out.append(cur)
                cur = {"d": d, "k": k, "T": min(570 + 5 * (k + 1), 960), "o": x["o"], "h": x["h"], "l": x["l"],
                       "c": x["c"]}
            else:
                cur["h"], cur["l"], cur["c"] = max(cur["h"], x["h"]), min(cur["l"], x["l"]), x["c"]
        if cur is not None:
            out.append(cur)
    return out


def own_ema(closes, n):
    """SMA seed of the first n closes, alpha 2 / (n + 1), usable from the 3n-th value (the card document's rule)."""
    a = 2.0 / (n + 1)
    out, val = [], None
    for i, c in enumerate(closes):
        if i == n - 1:
            val = sum(closes[:n]) / n
        elif i >= n:
            val = a * c + (1 - a) * val
        out.append(val if i >= 3 * n - 1 else None)
    return out


def part1(days, rng, n_per):
    say("PART 1: EMA CARDS (run_batch148) - truncation at every candidate order minute")
    path = os.path.join(RES, "batch148_trades.csv")
    if not os.path.exists(path):
        say("   no batch148_trades.csv; part skipped")
        return
    rows = [r for r in csv.DictReader(open(path)) if r["mode"] == "OWN"]
    by = {}
    for r in rows:
        by.setdefault(r["card"], []).append(r)
    smp = []
    for c in b148.CARDS:
        xs = by.get(c, [])
        smp += rng.sample(xs, min(n_per, len(xs)))
    srt = sorted(days)
    sdays = sorted({dt.date.fromisoformat(r["date"]) for r in smp})
    sset = set(sdays)
    prev = {}
    for i, d in enumerate(srt):
        p = srt[i - 1] if i else None
        prev[d] = (max(x["h"] for x in days[p]), min(x["l"] for x in days[p])) if p else (None, None)
    t0 = time.time()
    # full-data events (as run_batch148.main builds them)
    S5, S15, S60 = b148.new_series()
    for d in srt:
        for S in (S5, S15, S60):
            S.add(d, days[d])
    EVF = {}
    for d in sdays:
        V = b148.View(S5, S15, S60, d, days[d], *prev[d])
        EVF[d] = b148.day_events(V, days[d])
    del S5, S15, S60
    # truncated events, built forward in time (no later session is ever added before a sampled day is judged)
    T5, T15, T60 = b148.new_series()
    need = {}
    for r in smp:
        d = dt.date.fromisoformat(r["date"])
        hh, mm_ = r["time"].split(":")
        need.setdefault(d, []).append((r, int(hh) * 60 + int(mm_)))
    EVT = {}
    for d in srt:
        if d in sset:
            marks = [S.mark() for S in (T5, T15, T60)]
            bars = days[d]
            ms = [b["m"] for b in bars]
            js = set()
            for r, me in need[d]:
                je = ms.index(me) if me in ms else None
                if je is None:
                    bad(1, "entry minute not in the bars", d, "%s %s" % (r["card"], r["time"]))
                    continue
                js.update(range(max(0, je - 6), je + 1))
            evt = {c: {} for c in b148.CARDS}
            for j in sorted(js):
                m = bars[j]["m"]
                vis = bars[:j]
                for S, mk in zip((T5, T15, T60), marks):
                    S.rollback(mk)
                    S.add(d, vis, now_m=m)
                V = b148.View(T5, T15, T60, d, vis, *prev[d])
                mprev = bars[j - 1]["m"] if j else -1
                newg = [g for g in T5.today(d) if mprev < T5.T[g] <= m]
                for c in b148.CARDS:
                    evs = [ev for ev in (b148.ev5(c, V, g) for g in newg) if ev is not None]
                    if c == "E5" and j >= 1 and b148.in_win("E5", m):
                        ev = b148.card_e5_trig(V, j - 1)
                        if ev is not None:
                            ev["o"] = ev["o"][:4] + (m,) + ev["o"][5:]
                            evs.append(ev)
                    evt[c][j] = evs
            for S, mk in zip((T5, T15, T60), marks):
                S.rollback(mk)
            EVT[d] = evt
        for S in (T5, T15, T60):
            S.add(d, days[d])
    say("   events built in %.0f s; %d sampled OWN trades on %d days" % (time.time() - t0, len(smp), len(sdays)))
    # compare
    nev = nevbad = ntr = ok_sig = ok_fill = 0
    per = {c: [0, 0, 0] for c in b148.CARDS}
    for r in smp:
        d = dt.date.fromisoformat(r["date"])
        c = r["card"]
        bars = days[d]
        ms = [b["m"] for b in bars]
        hh, mm_ = r["time"].split(":")
        me = int(hh) * 60 + int(mm_)
        if me not in ms:
            continue
        je = ms.index(me)
        ntr += 1
        per[c][0] += 1
        side = 1 if r["direction"] == "long" else -1
        P, S0 = float(r["entry"]), float(r["stop"])
        for j in range(max(0, je - 6), je + 1):
            a, b_ = EVT[d][c].get(j, []), EVF[d][c].get(j, [])
            nev += 1
            if not b148.same_ev(a, b_):
                nevbad += 1
                bad(1, "event differs: full-day vs cut at that minute", d, "%s bar %s full %s cut %s" % (
                    c, hm(bars[j]["m"]), b_, a))
        cand = None
        for j in range(max(0, je - 6), je + 1):
            for ev in EVT[d][c].get(j, []):
                if ev.get("o") is not None:
                    cand = (j, ev["o"])
        if cand is None:
            bad(1, "no order found in the cut data for this trade", d, "%s %s %s" % (c, r["time"], r["direction"]))
            continue
        j0, o = cand
        o_side, kind, lv, st = o[0], o[1], o[2], o[3]
        sig_ok = o_side == side and abs(round(st, 2) - S0) < 0.005
        if sig_ok:
            ok_sig += 1
            per[c][1] += 1
        else:
            bad(1, "side / stop differ from the cut-data order", d, "%s %s trade %s %.2f order %s %.4f" % (
                c, r["time"], r["direction"], S0, o_side, st))
        b = bars[je]
        if kind == "mkt":
            fill_ok = j0 == je and abs(P - b["o"]) < 1e-4
        else:
            exp_ok = me < o[4]
            hit = (b["h"] >= lv) if side > 0 else (b["l"] <= lv)
            px = max(lv, b["o"]) if side > 0 else min(lv, b["o"])
            fill_ok = exp_ok and hit and abs(P - px) < 1e-4
        if fill_ok:
            ok_fill += 1
            per[c][2] += 1
        else:
            bad(1, "entry price not reachable / not equal to the order", d, "%s %s entry %.4f order %s bar o %.4f h %.4f"
                " l %.4f" % (c, r["time"], P, o, b["o"], b["h"], b["l"]))
    say("   events compared (7 minutes up to each entry): %d, differ: %d" % (nev, nevbad))
    say("   trades: %d; side and stop equal to the order rebuilt from the cut data: %d; entry price reachable and"
        " equal to the order's fill: %d" % (ntr, ok_sig, ok_fill))
    say("   per card (trades / signal same / fill same): " + ", ".join("%s %d/%d/%d" % (c, *per[c]) for c in b148.CARDS))
    # own-code EMA rebuild of E1 entries
    B = own_buckets(days)
    cl = [x["c"] for x in B]
    e9, e20 = own_ema(cl, 9), own_ema(cl, 20)
    Ts = [(x["d"], x["T"]) for x in B]
    pos = {k: i for i, k in enumerate(Ts)}
    n1 = ok1 = 0
    for r in smp:
        if r["card"] != "E1":
            continue
        d = dt.date.fromisoformat(r["date"])
        hh, mm_ = r["time"].split(":")
        me = int(hh) * 60 + int(mm_)
        side = 1 if r["direction"] == "long" else -1
        g = None
        for T in range(me, me - 5, -1):
            if (d, T) in pos:
                g = pos[(d, T)]
                break
        n1 += 1
        if g is None or g < 1 or B[g - 1]["d"] != d or None in (e9[g], e20[g], e9[g - 1], e20[g - 1]):
            bad(1, "own E1 rebuild: no 5-minute signal bar for the entry", d, "%s %s" % (r["time"], r["direction"]))
            continue
        x = B[g]
        up = e9[g] > e20[g] and e9[g - 1] <= e20[g - 1] and x["c"] > e20[g]
        dn = e9[g] < e20[g] and e9[g - 1] >= e20[g - 1] and x["c"] < e20[g]
        own_side = 1 if up else (-1 if dn else 0)
        st = b148.stopr(x["l"] - 0.01 if side > 0 else x["h"] + 0.01, side)
        lv = b148.cup(x["h"] + 0.01) if side > 0 else b148.cdown(x["l"] - 0.01)
        bb = days[d][[b["m"] for b in days[d]].index(me)]
        px = max(lv, bb["o"]) if side > 0 else min(lv, bb["o"])
        if own_side == side and 585 <= x["T"] <= 900 and abs(st - float(r["stop"])) < 0.005 and \
                abs(px - float(r["entry"])) < 1e-4:
            ok1 += 1
        else:
            bad(1, "own E1 rebuild differs", d, "%s %s own side %s T %s stop %.2f entry %.4f | trade stop %s entry %s" % (
                r["time"], r["direction"], own_side, hm(x["T"]), st, px, r["stop"], r["entry"]))
    say("   own-code EMA9/EMA20 rebuild (SMA seed, 3n warm-up, continuous 5-minute closes): E1 trades %d, same signal,"
        " stop and fill %d" % (n1, ok1))
    say()


# ---------------------------------------------------------------- shared: inputs from earlier sessions only

def own_pivots(srt, days, i):
    """Floor pivots of the previous calendar week / month / quarter from sessions strictly before srt[i]'s period
    (own code; run_batch88.pivot_table's levels must equal these)."""
    d = srt[i]
    keyf = {"w": lambda x: x.isocalendar()[:2], "m": lambda x: (x.year, x.month), "q": lambda x: (x.year, (x.month - 1) // 3)}
    out = {}
    for k, f in keyf.items():
        cur = f(d)
        j = i - 1
        while j >= 0 and f(srt[j]) == cur:
            j -= 1
        if j < 0:
            return None
        pk = f(srt[j])
        per = []
        while j >= 0 and f(srt[j]) == pk:
            per.append(srt[j])
            j -= 1
        per.sort()                          # (the data starts on 2016-01-04, the first session of its week, month
        #                                      and quarter, so the first period in the data is complete)
        h = max(max(x["h"] for x in days[p]) for p in per)
        lo = min(min(x["l"] for x in days[p]) for p in per)
        c = days[per[-1]][-1]["c"]
        out[k] = b88.piv(h, lo, c)
    return out


def inputs_before(srt, days, i, dv):
    d = srt[i]
    h14 = [dix.moves(days[x]) for x in srt[max(0, i - 14):i]]
    pc, div = dv.get(d, (days[srt[i - 1]][-1]["c"], 0.0))
    dp = [{"o": days[x][0]["o"], "h": max(b["h"] for b in days[x]), "l": min(b["l"] for b in days[x]),
           "c": days[x][-1]["c"]} for x in srt[max(0, i - 30):i]]
    return h14, pc, div, dp


def trunc_days(srt, days, i, m_cut, keep=40):
    """{date: bars}: `keep` earlier sessions in full + today's bars with minute < m_cut, plus an open-only stub of the
    minute m_cut (its opening price is known at its first second; high = low = close = open, no volume). Nothing later."""
    out = {x: days[x] for x in srt[max(0, i - keep):i]}
    cut = [b for b in days[srt[i]] if b["m"] < m_cut]
    nxt = [b for b in days[srt[i]] if b["m"] == m_cut]
    if nxt:
        b = nxt[0]
        cut.append({"t": b["t"], "m": b["m"], "o": b["o"], "h": b["o"], "l": b["o"], "c": b["o"], "v": 0})
    out[srt[i]] = cut
    return out


# ---------------------------------------------------------------- part 2 + 3: desk lines and gate reads

def gate_reads(trend, lines, d, E):
    f = trend.get(d, E)
    st = lines.state(d, E)
    ln = st.get("line")
    lk = None if not ln else (ln["dir"], tuple(ln["bounces"]), ln["broken"], round(ln["slope"], 10))
    return {"F1": f[0], "F2": f[1], "F3": f[2], "F4": f[3], "DAY": st.get("DAY", 0), "OPEN": st.get("OPEN", 0),
            "zz": st["zz"], "line": lk}, f, st


def chop_at(b116, b95, days, srt, i, bars, trend, T):
    hist = [b116.range_by_T(days[x]) for x in srt[max(0, i - b116.AVG_N):i]]
    A = b116.avg_range(hist) if len(hist) >= b116.AVG_N else b116.avg_range([])
    R = b116.range_by_T(bars) if bars else np.full(331, np.nan)
    f2 = b116.f2_series(trend, srt[i])
    out, _ = b116.chop_reads(bars, R, A, f2)
    return {v: bool(out[v][T - 570]) for v in ("X", "XONLY")}


def part23(days, rng, n_per, n_rand):
    say("PART 2: DESK LINES (run_batch107.prep_day, run_batch109.jb_events) - rerun on the bars up to the entry bar")
    import desk_core as core
    import run_batch95 as b95
    import run_batch105 as b105
    import run_batch107 as b107
    import run_batch109 as b109
    import run_batch116 as b116
    path = os.path.join(RES, "newbase_trades.csv")
    if not os.path.exists(path):
        say("   no newbase_trades.csv; part skipped")
        return
    srt = sorted(days)
    pos = {d: i for i, d in enumerate(srt)}
    dv = b88.divs()
    pvt = b88.pivot_table(days)
    cards_json = {k: core.read_json(os.path.join(REPO, "trader-desk", v)) for k, v in b107.CARD_FILES.items()}
    src_of = {c["name"]: c for c in b107.CARDS}
    lines_ = ["Card 2", "Control", "Mauricio v1", "O1", "Card 46C", "Card 2 MP QQQ", "O1 MP QQQ", "JB-1"]
    rows = list(csv.DictReader(open(path)))
    smp = []
    for ln in lines_:
        xs = [r for r in rows if r["line"] == ln]
        smp += rng.sample(xs, min(n_per * (2 if ln == "JB-1" else 1), len(xs)))
    t0 = time.time()
    trend, lines = b95.Trend(days), b105.Lines(days)
    say("   full-data gate objects built in %.0f s; %d sampled trades" % (time.time() - t0, len(smp)))
    per = {ln: [0, 0, 0] for ln in lines_}
    pv_bad = 0
    nread = readbad = 0
    gate_bad = 0
    for r in smp:
        d = dt.date.fromisoformat(r["date"])
        i = pos[d]
        bars = days[d]
        hh, mm_ = r["entry_time"].split(":")
        me = int(hh) * 60 + int(mm_)
        ms = [b["m"] for b in bars]
        if me not in ms:
            bad(2, "entry minute not in the bars", d, "%s %s" % (r["line"], r["entry_time"]))
            continue
        e = ms.index(me)
        side = int(r["side"])
        ln = r["line"]
        per[ln][0] += 1
        h14, pc, div, dp = inputs_before(srt, days, i, dv)
        mypv = own_pivots(srt, days, i)
        if (mypv is None) != (d not in pvt):
            pv_bad += 1
            bad(2, "pivot table has levels where own pivots have none (or the reverse)", d, "")
        elif mypv is not None:
            for k in ("w", "m", "q"):
                if any(abs(mypv[k][x] - pvt[d][k][x]) > 1e-9 for x in mypv[k]):
                    pv_bad += 1
                    bad(2, "pivot table differs from own earlier-period pivots", d, "%s" % k)
                    break
        F = next((q for q, b in enumerate(bars) if b["m"] >= 954), len(bars))
        if ln == "JB-1":
            Df = {"B": bars, "F": F, "ev": {}}
            Dt = {"B": bars[:e + 1], "F": F, "ev": {}}
            b109.jb_events(Df)
            b109.jb_events(Dt)
            ef = [x for x in Df["ev"]["jb1"] if x[0] == e - 1]
            et = [x for x in Dt["ev"]["jb1"] if x[0] == e - 1]
        else:
            c = src_of[ln]
            src = c["src"]
            Df = b107.prep_day(d, bars, h14, pc, div, pvt.get(d), dp, None, None, cards_json)
            Dt = b107.prep_day(d, bars[:e + 1], h14, pc, div, mypv, dp, None, None, cards_json)
            k = e if c["kind"] == "orb" else e - 1
            ef = [x for x in Df["ev"].get(src, []) if x[0] == k]
            et = [x for x in Dt["ev"].get(src, []) if x[0] == k]
            if c["kind"] == "orb" and (Df.get("orb") or {}).get("qty") != (Dt.get("orb") or {}).get("qty"):
                bad(2, "Card 46 bands / qty differ", d, "")
            if c["kind"] == "want" and Df["chk"][src].get(e - 1) != Dt["chk"][src].get(e - 1):
                bad(2, "want-line check differs", d, "%s %s" % (ln, r["entry_time"]))
        same = len(ef) == len(et) and all(a[0] == b_[0] and a[1] == b_[1] and near(a[2], b_[2]) for a, b_ in zip(ef, et))
        side_ok = bool(et) and et[0][1] == side
        if same:
            per[ln][1] += 1
        else:
            bad(2, "event differs full-day vs cut", d, "%s %s full %s cut %s" % (ln, r["entry_time"], ef, et))
        if side_ok:
            per[ln][2] += 1
        else:
            bad(2, "trade side not produced by the cut data", d, "%s %s side %d cut %s" % (ln, r["entry_time"], side, et))
        # gate reads at E
        E = bars[e]["t"]
        td = trunc_days(srt, days, i, me)
        tt, lt = b95.Trend(td), b105.Lines(td)
        rf, ff, sf = gate_reads(trend, lines, d, E)
        rt, ft, st_t = gate_reads(tt, lt, d, E)
        nread += 1
        if rf != rt:
            readbad += 1
            bad(3, "gate reads differ full vs cut", d, "%s %s full %s cut %s" % (ln, r["entry_time"], rf, rt))
        cid = src_of[ln]["cid"] if ln != "JB-1" else b109.JB[0]["cid"]
        t930 = core.ts_at(d, "09:30")
        keep_t = b105.live_keep(cid, st_t, ft, side, E, t930) and ft[1] != -side
        if ln == "JB-1":
            ch = chop_at(b116, b95, days, srt, i, td[d], tt, me)
            if ch["XONLY"]:
                keep_t = False
        if not keep_t:
            gate_bad += 1
            bad(3, "live gate (cut data) would have BLOCKED a trade the backtest took", d, "%s %s %s" % (
                ln, r["entry_time"], rt))
    say("   per line (trades / event same full vs cut / side produced by cut data): " + ", ".join(
        "%s %d/%d/%d" % (ln, *per[ln]) for ln in lines_))
    say("   floor pivots (run_batch88.pivot_table) vs own pivots from earlier periods only: %d days differ" % pv_bad)
    say("PART 3: GATE READS AT ENTRY (Trend F1-F4, Lines DAY / OPEN / zigzag / line, live keep, CHOP XONLY for JB-1)")
    say("   at the sampled desk entries: %d compared, reads differ %d; cut-data live gate would block %d of these"
        " taken trades" % (nread, readbad, gate_bad))
    # random (day, minute) points, including CHOP X / XONLY
    nr = rb = cb = 0
    cand = [d for d in srt if d >= dt.date(2016, 4, 1) and not dix.is_early_close(d) and len(days[d]) >= 385]
    for d in rng.sample(cand, min(n_rand, len(cand))):
        i = pos[d]
        bars = days[d]
        m = rng.randrange(600, 954)
        E = core.ts_at(d, hm(m))
        td = trunc_days(srt, days, i, m)
        tt, lt = b95.Trend(td), b105.Lines(td)
        rf, _, _ = gate_reads(trend, lines, d, E)
        rt, _, _ = gate_reads(tt, lt, d, E)
        nr += 1
        if rf != rt:
            rb += 1
            bad(3, "gate reads differ at a random minute", d, "%s full %s cut %s" % (hm(m), rf, rt))
        if m >= 630:
            cf = chop_at(b116, b95, days, srt, i, bars, trend, m)
            ct = chop_at(b116, b95, days, srt, i, td[d], tt, m)
            if cf != ct:
                cb += 1
                bad(3, "CHOP read differs at a random minute", d, "%s full %s cut %s" % (hm(m), cf, ct))
    say("   at random (day, minute) points: %d compared, gate reads differ %d, CHOP X / XONLY differ %d" % (nr, rb, cb))
    say()


# ---------------------------------------------------------------- part 4: desk_index directly (original cards engine)

def part4(days, rng, n_days):
    say("PART 4: desk_index (original-cards signal engine) - full-day run vs run on the bars up to each entry bar")
    import desk_core as core
    srt = sorted(days)
    dv = b88.divs()

    def rd(p):
        return core.read_json(os.path.join(REPO, "trader-desk", p))
    c2 = rd("index_cards/i2-noise-band-qqq.json")
    c2["params"] = dict(c2["params"], bracket_stop_pct=1.0, bracket_target_pct=1e6)
    ctl = rd("index_cards/i2c-noise-band-qqq-control.json")
    ctl["params"] = dict(ctl["params"], bracket_stop_pct=1.0, bracket_target_pct=1e6)
    c2plain = rd("index_cards/i2-noise-band-qqq.json")
    cards = {"Card 2 (1% bracket)": c2, "Control (1% bracket)": ctl, "Card 2 plain": c2plain,
             "O1": rd("variant_cards/v-qqq-o1.json"), "Mauricio v1": rd("variant_cards/v-qqq-mauricio-v1.json"),
             "Card 46": rd("index_cards/i46-narrow-range-orb-qqq.json"),
             "Card 46C": rd("index_cards/i46c-narrow-range-orb-qqq-reentry.json")}
    cand = [i for i, d in enumerate(srt) if i >= 31 and d >= dt.date(2016, 4, 1) and not dix.is_early_close(d)
            and len(days[d]) >= 385]
    per = {k: [0, 0] for k in cards}
    for i in rng.sample(cand, min(n_days, len(cand))):
        d = srt[i]
        bars = days[d]
        h14, pc, div, dp = inputs_before(srt, days, i, dv)
        tix = {b["t"]: k for k, b in enumerate(bars)}
        for name, card in cards.items():
            if card["family"] == "noise_band":
                full, op, _ = dix.noise_band_day(card, bars, h14, pc, div, True, None)
            else:
                full, op, _ = dix.narrow_range_day(card, bars, dp, d, True)
            for t in full:
                e = tix.get(t["entry_t"])
                if e is None:
                    continue
                cut = bars[:e + 1]
                if card["family"] == "noise_band":
                    tr, opt, _ = dix.noise_band_day(card, cut, h14, pc, div, False, None)
                else:
                    tr, opt, _ = dix.narrow_range_day(card, cut, dp, d, False)
                got = [x for x in tr + ([opt] if opt else []) if x["entry_t"] == t["entry_t"]]
                per[name][0] += 1
                ok = bool(got) and got[0]["side"] == t["side"] and near(got[0]["entry"], t["entry"]) and \
                    near(got[0].get("stop"), t.get("stop"))
                if ok:
                    per[name][1] += 1
                else:
                    bad(4, "desk_index entry differs full vs cut", d, "%s %s full %s cut %s" % (
                        name, hm(bars[e]["m"]), {k: t.get(k) for k in ("side", "entry", "stop")}, got[:1]))
    say("   entries (full-day run) / reproduced from the cut bars with the same side, entry and stop: " + ", ".join(
        "%s %d/%d" % (k, *v) for k, v in per.items()))
    say()


# ---------------------------------------------------------------- part 5: day cards and N90

def part5(days, rng, n_days):
    say("PART 5: day_cards pre_ / m1030_ fields and batch 150's N90")
    import chop_scoreboard as cs
    import day_cards as dc
    rows = {r["date"]: r for r in dc.load_cards()}
    srt = sorted(days)
    m10 = []
    med = {}
    for d in srt:
        mb = [b for b in days[d] if b["m"] < 630]
        med[d] = float(statistics.median(m10[-60:])) if len(m10) >= 60 else None
        if mb:
            m10.append(max(b["h"] for b in mb) - min(b["l"] for b in mb))
    cand = [d for d in srt if d.isoformat() in rows and d >= dt.date(2016, 4, 1)]
    n = nb = 0
    for d in rng.sample(cand, min(n_days, len(cand))):
        r = rows[d.isoformat()]
        i = srt.index(d)
        cut = [b for b in days[d] if b["m"] < 630]
        if not cut:
            continue
        o = cut[0]["o"]
        mr = max(b["h"] for b in cut) - min(b["l"] for b in cut)
        own = {"m1030_range": mr, "m1030_range_rel": mr / med[d] if med[d] else None,
               "m1030_move": (cut[-1]["c"] - o) / mr if mr > 0 else 0.0, "m1030_vwap_x": float(cs.vwap_crosses(cut)),
               "pre_gap_pct": (o / days[srt[i - 1]][-1]["c"] - 1) * 100 if i else None}
        path, last = 0.0, o
        for b in cut:
            path += abs(b["c"] - last)
            last = b["c"]
        own["m1030_eff"] = abs(cut[-1]["c"] - o) / path if path > 0 else 0.0
        n += 1
        for k, v in own.items():
            cv = r.get(k)
            if (v is None) != (cv is None) or (v is not None and abs(v - cv) > 6e-4 * max(1.0, abs(v))):
                nb += 1
                bad(5, "day_cards field differs from the cut-data value", d, "%s csv %s own %s" % (k, cv, v))
                break
    say("   day_cards rows: %d recomputed from earlier sessions and the 09:30..10:29 bars; rows with a differing field %d"
        % (n, nb))
    try:
        import importlib
        b150 = importlib.import_module("run_batch150_vwapx")
        nfun = b150.n90
    except Exception as ex:      # the engine import can need the full batch setup; the read itself is tiny
        say("   (run_batch150_vwapx import failed: %s; N90 part skipped)" % type(ex).__name__)
        say()
        return
    k = kb = 0
    for d in rng.sample(srt, min(n_days, len(srt))):
        full = nfun(days[d])
        cut = nfun([b for b in days[d] if b["m"] < 660])
        k += 1
        if full != cut:
            kb += 1
            bad(5, "N90 differs full vs bars before 11:00", d, "full %d cut %d" % (full, cut))
    say("   N90: %d days, full-day value vs bars before 11:00 only: %d differ" % (k, kb))
    say()


# ---------------------------------------------------------------- part 6: positive controls (does the test catch look-ahead?)

def part6(days, rng, n_days):
    """Two deliberately broken signals run through the same harness. The test is only worth something if it flags
    them: (a) desk_index Card 2 with the VWAP replaced by the day's FINAL VWAP; (b) the E1 card keeping only the
    orders whose level the day's LAST visible close is already beyond (a peek at the future close)."""
    say("PART 6: POSITIVE CONTROLS (planted look-ahead; the harness must flag them)")
    import desk_core as core
    srt = sorted(days)
    dv = b88.divs()
    card = core.read_json(os.path.join(REPO, "trader-desk", "index_cards", "i2-noise-band-qqq.json"))
    real_vw = dix.vwap_line

    def final_vwap(bars):
        v = real_vw(bars)
        return [v[-1]] * len(v) if v else v
    cand = [i for i, d in enumerate(srt) if i >= 31 and not dix.is_early_close(d) and len(days[d]) >= 385]
    n = caught = 0
    dix.vwap_line = final_vwap
    try:
        for i in rng.sample(cand, min(n_days, len(cand))):
            d = srt[i]
            bars = days[d]
            h14, pc, div, _dp = inputs_before(srt, days, i, dv)
            full, _op, _ = dix.noise_band_day(card, bars, h14, pc, div, True, None)
            tix = {b["t"]: k for k, b in enumerate(bars)}
            for t in full:
                e = tix.get(t["entry_t"])
                if e is None:
                    continue
                tr, opt, _ = dix.noise_band_day(card, bars[:e + 1], h14, pc, div, False, None)
                got = [x for x in tr + ([opt] if opt else []) if x["entry_t"] == t["entry_t"] and x["side"] == t["side"]]
                n += 1
                caught += not got
    finally:
        dix.vwap_line = real_vw
    say("   (a) Card 2 with the final-VWAP peek: %d entries, flagged as not reproducible from the cut bars: %d" % (n, caught))
    real_e1 = b148.card_e1

    def peek_e1(V, g, kind):
        ev = real_e1(V, g, kind)
        if ev is None or ev["o"] is None:
            return ev
        last = V.day1[-1]["c"] if V.day1 else None
        side, lv = ev["o"][0], ev["o"][2]
        if last is None or side * (last - lv) <= 0:
            ev = dict(ev, o=None)
        return ev
    S5, S15, S60 = b148.new_series()
    T5, T15, T60 = b148.new_series()
    smp = set(rng.sample([d for d in srt if d >= dt.date(2016, 4, 1)], min(n_days, len(srt))))
    n2 = caught2 = 0
    b148.card_e1 = peek_e1
    try:
        prevd = None
        for d in srt:
            if d in smp and prevd is not None:
                pH, pL = max(x["h"] for x in days[prevd]), min(x["l"] for x in days[prevd])
                marks = [S.mark() for S in (T5, T15, T60)]
                for S in (S5, S15, S60):
                    S.add(d, days[d])
                V = b148.View(S5, S15, S60, d, days[d], pH, pL)
                full = b148.day_events(V, days[d], cards=("E1",))["E1"]
                for j, evs in full.items():
                    if not any(ev.get("o") for ev in evs):
                        continue
                    m = days[d][j]["m"]
                    for S, mk in zip((T5, T15, T60), marks):
                        S.rollback(mk)
                        S.add(d, days[d][:j], now_m=m)
                    Vt = b148.View(T5, T15, T60, d, days[d][:j], pH, pL)
                    mprev = days[d][j - 1]["m"] if j else -1
                    cut = [ev for ev in (b148.ev5("E1", Vt, g) for g in T5.today(d) if mprev < T5.T[g] <= m)
                           if ev is not None]
                    n2 += 1
                    caught2 += not b148.same_ev(evs, cut)
                for S, mk in zip((T5, T15, T60), marks):
                    S.rollback(mk)
                for S in (T5, T15, T60):
                    S.add(d, days[d])
            else:
                for S in (S5, S15, S60, T5, T15, T60):
                    S.add(d, days[d])
            prevd = d
    finally:
        b148.card_e1 = real_e1
    say("   (b) E1 with a peek at the day's last close: %d order minutes, flagged: %d" % (n2, caught2))
    if not caught or not caught2:
        bad(6, "positive control NOT caught: the harness may be blind", "-", "a %d/%d b %d/%d" % (caught, n, caught2, n2))
    say()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30, help="sampled trades per card / line")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--parts", default="0123456")
    a = ap.parse_args()
    os.makedirs(OUTDIR, exist_ok=True)
    days = b148._cached_load()
    say("TRUNCATION AUDIT (independent look-ahead check). Sessions %d (%s..%s). Seed %d, %d per card / line." % (
        len(days), min(days), max(days), a.seed, a.n))
    say()
    t0 = time.time()
    if "0" in a.parts:
        part0(days, random.Random(a.seed))
    if "1" in a.parts:
        part1(days, random.Random(a.seed + 1), a.n)
    if "2" in a.parts or "3" in a.parts:
        part23(days, random.Random(a.seed + 2), a.n, 8 * a.n)
    if "4" in a.parts:
        part4(days, random.Random(a.seed + 4), 4 * a.n)
    if "5" in a.parts:
        part5(days, random.Random(a.seed + 5), 8 * a.n)
    if "6" in a.parts:
        part6(days, random.Random(a.seed + 6), 2 * a.n)
    say("MISMATCHES: %d (details in %s). Run time %.0f s." % (len(MISM), OUT_CSV, time.time() - t0))
    by = {}
    for x in MISM:
        by.setdefault((x["part"], x["what"]), 0)
        by[(x["part"], x["what"])] += 1
    for (p, w), c in sorted(by.items()):
        say("   part %s: %s: %d" % (p, w, c))
    with open(OUT_TXT, "w") as fh:
        fh.write("\n".join(LOG) + "\n")
    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["part", "what", "date", "detail"])
        w.writeheader()
        for x in MISM:
            w.writerow(x)


if __name__ == "__main__":
    main()
