"""Batch 123: SLOW BOLLINGER BAND BREAK IN CHOP (Jose), and the slow band merged into JB-1.
Jose, Tue 15 Dec 2026 about 13:45 ET, on the wide green line of his chart (the slow Bollinger band): "when it
breaks either going down or up that line, there's quite a big move on the choppy markets ... If it breaks under,
it's a sell. If it breaks over, it's a buy." Then: "You can merge that with JB1."
Today the slow band is best matched by Bollinger 100 / 2 on 1-minute closes (or 20 / 2 on 5-minute closes); QQQ
broke under it with a big red candle about 13:40-13:42 and came back to it.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card
file or a trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS, BOOTSTRAP: batch 120's / 121's (run_batch120.py, run_batch121.py, which build on
batches 119 and 115). Engine = batch 120's sim_desk120 (batch 108's sim_desk, P400 exit: each line its own take at
+$400 open profit; the keeper arm at +$200, lock +$100, then trail 0.5%; $100 risk at the line's own stop, shares =
floor(100 / |entry - stop|), stop rounded to the cent toward the entry; 1 cent a share a side; flat at the open of
the 15:54 minute; the $750 daily loss limit on new entries, shared by every line). Data: run_batch88.load
(RESEARCH_DATA, as batches 88-121, cached, no new download), trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

BASE = batch 120's BASE exactly: batch 108's ten lines with no daily trade limits (batch 119's no_limit) + JB-1 v6
(batch 109's signals, no daily cap, filter F2), P400, gated by batch 115's live_gate (desk.card_filter as live, F2
against the side blocks a new entry on every line, DAY on every line, OPEN before 10:30).
REPRODUCTION CHECK (printed first): BASE must give batch 120's BASE row (trades, total within $1, max drawdown
within $1), read from trader/research/batch120_out.txt. If it does not, the script prints FAILED CHECK and stops;
no variant is run.

THE SLOW BAND. Bars: QQQ regular-session 1-minute bars (09:30 on, filled minutes as batch 107).
  SB100: Bollinger 100 / 2 on 1-minute closes: middle = mean of the last 100 closes including the bar, upper /
    lower = middle +/- 2 x population standard deviation (as JB-1's band). The 100 closes are the previous
    regular-session closes, reaching back into the previous trade days' sessions when today has fewer.
  SB5M: Bollinger 20 / 2 on 5-minute closes; 5-minute candles grouped from 09:30, only complete candles (last
    minute present); the 20 closes reach back into previous trade days as above.
  CHOP = batch 116's XONLY read at the entry minute (4 or more VWAP crosses in the previous 60 closed 1-minute bars,
    false before 10:30), run_batch116.prep_chop unchanged.
  CHOPDAY = at least 6 VWAP crosses (batch 116's cross count) over the day's bars from 09:30 closed before the entry
    minute.

THE NEW LINE (card id r-qqq-slowband), added to BASE, one variant at a time (variants 1-6):
  Signal: a candle k CLOSES beyond the slow band computed with that candle (close < lower = short, close > upper =
    long). Entry at the open of the next 1-minute bar (for 5-minute candles, the first 1-minute bar after that
    candle). Entry minute 10:30 to before 15:30 (10:30..15:29), before 15:54.
  Stop: the slow band's middle line at candle k (the last value known at entry); its distance from the entry open
    is held between 0.10% and 0.40% of the entry open (a closer stop, or a middle on the wrong side, is widened to
    0.10%; a wider one is capped at 0.40%), rounded to the cent toward the entry.
  Size $100 risk; exits by the live keeper as every desk line (+$200 lock +$100, trail 0.5%, take +$400), flat by
    15:54. One position at a time; re-entry allowed after an exit (from the minute after the exit, as every desk
    line); a signal while the line is in a position is ignored. No daily trade cap; the desk's $750 daily loss
    limit applies. NOT gated (a chop line: F1, F2, DAY and OPEN do not apply to it).
  1. SB100-CHOP         SB100, only while CHOP at the entry minute.
  2. SB100-ALL          SB100, any time.
  3. SB5M-CHOP          SB5M, only while CHOP at the entry minute.
  4. SB5M-ALL           SB5M, any time.
  5. SB100-CHOPDAY      SB100, only when CHOPDAY at the entry minute.
  6. SB100-CHOP-STRONG  as 1, and the break candle's body |close - open| >= 1.5 x the average body of the previous
                        20 1-minute candles (carried across days as the band; average > 0).

THE SLOW BAND MERGED INTO JB-1 (variants 7-10; added on the coordinator's message before the commit). These change
JB-1 itself (same card id v-qqq-jb1-bb, filter F2 as live); the desk is BASE with JB-1 changed and no separate
slow-band line. JB-1 as live: 20 / 2 Bollinger on the day's 1-minute closes from 09:30, signal bar i (i >= 20 bars
into the day) closes below the lower band with the middle falling (short) or above the upper with the middle rising
(long), entry at the next open before 15:30, stop middle +/- 0.10 capped at 0.25% (batch 109's jb_events).
  7. JB1-SLOWCONF          JB-1 takes a signal only if the same bar's close is also beyond the SB100 band on the
                           same side (close < SB100 lower for a short, > SB100 upper for a long). Stop and gate as
                           live.
  8. JB1-SLOWCONF-CHOPFREE as 7, and while CHOP is on at the entry minute the gate blocks nothing for JB-1 (F2, F1,
                           DAY, OPEN all off); outside CHOP the live gate.
  9. JB1-SWAP-CHOP         while CHOP is on at the entry minute JB-1 uses the SB100 band for its signal and stop and
                           is not gated; outside CHOP, JB-1 exactly as live (its own signals, live gate).
 10. JB1-SWAP-ALL          JB-1 always uses the SB100 band for its signal and stop, with the gate as live.
  "Uses the SB100 band for its signal": JB-1's own rule with the band swapped: bar i (same bars and entry window as
  JB-1) closes below the SB100 lower band with the SB100 middle falling from bar i-1 (short), or above the upper
  with the middle rising (long). Stop: the SB100 middle at bar i, held between 0.10% and 0.40% of the entry open as
  the new line's stop.

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats BASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  BASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs
  BASE, blocks of 20 trade days, 1,000 draws, seed 123; share of draws ahead, full sample and hold-out; a pass under
  0.90 full sample is flagged "could be luck".
REPORTED per variant: desk trades, won %, desk total, max drawdown, dev / check / hold-out and each vs BASE,
  bootstrap, PASS / fail; the line's own trades inside the desk (line_stats: count, won %, total, per period;
  longs / shorts; exits) and for 7-10 JB-1's own trades vs BASE's JB-1; the other lines' change vs BASE; the line
  alone (1-6, no other lines) for the record; Jose's "big move": the average move in the trade direction 15 and 30
  minutes after entry, in QQQ points (side x (close of the bar 14 / 29 bars after the entry bar - entry open)), over
  the line's (JB-1's) desk trades, and for 1-6 over every signal too.
TODAY (15 Dec 2026): QQQ 1-minute bars from Yahoo's chart JSON, scratchpad/b123/qqq_yahoo_1m_5d.json (one Yahoo
  request, refreshed for this batch; $B123_TODAY overrides; never data.alpaca.markets during market hours), loaded as
  batch 116 (regular session, bars with a missing value skipped, the last bar dropped), missing minutes filled flat;
  history = the 80 research sessions before the first Yahoo day, then the Yahoo days. Printed: the SB100 / SB5M band
  at a few minutes; per variant 1-6 every signal (entry minute, side, entry open, stop, what the price did after it)
  and the line alone on the day (trades, exits; an open trade marked at the last bar); per variant 7-10 and BASE's
  JB-1 the JB-1 signals and JB-1 alone on the day under its gate (trades and results).
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch123.py > trader/research/batch123_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch120 as b120  # noqa: E402

b119, b116, b115, b112 = b120.b119, b120.b116, b120.b115, b120.b112
b108, b108d, b109 = b120.b108, b120.b108d, b120.b109
b107, b105, b106, b95, b88 = b120.b107, b120.b105, b120.b106, b120.b95, b120.b88
core = b120.core
sim = b120.sim_desk120
PERIODS = b108.PERIODS
SEED = 123
MODE = "P400"
JB1 = b120.JB1
hm = b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b123", "qqq_yahoo_1m_5d.json")
REPO = os.path.dirname(HERE)
B120_OUT = os.path.join(REPO, "trader", "research", "batch120_out.txt")

CID = "r-qqq-slowband"
N1, N5, KSD = 100, 20, 2.0
FIRST_M, LAST_M = 630, 930
MIN_PCT, MAX_PCT = 0.10, 0.40
CHOPDAY_X = 6
STRONG_K, STRONG_N = 1.5, 20

# name: (band "1" / "5", condition "chop" / "all" / "chopday", strong)
LINE_VARIANTS = [
    ("SB100-CHOP", "1", "chop", False),
    ("SB100-ALL", "1", "all", False),
    ("SB5M-CHOP", "5", "chop", False),
    ("SB5M-ALL", "5", "all", False),
    ("SB100-CHOPDAY", "1", "chopday", False),
    ("SB100-CHOP-STRONG", "1", "chop", True),
]
# name: (JB-1 event source, chop-free gate)
JB_VARIANTS = [
    ("JB1-SLOWCONF", "jb1_conf", False),
    ("JB1-SLOWCONF-CHOPFREE", "jb1_conf", True),
    ("JB1-SWAP-CHOP", "jb1_swapchop", True),
    ("JB1-SWAP-ALL", "jb1_slow", False),
]


def line_card(v):
    name, band, cond, strong = v
    return {"cid": CID, "name": name, "kind": "enter", "src": "sb_%s_%s_%d" % (band, cond, int(strong)),
            "stop": ("index",), "sym": "QQQ", "chopline": True}


def jb_card(base_jb, src):
    c = dict(base_jb)
    c["src"] = src
    return c


# ---------------------------------------------------------------- bands and reads

def bb(closes, n):
    """(upper, middle, lower) arrays for each position of closes[n-1:]."""
    a = np.asarray(closes, dtype=float)
    w = np.lib.stride_tricks.sliding_window_view(a, n)
    m = w.mean(axis=1)
    s = w.std(axis=1)
    return m + KSD * s, m, m - KSD * s


def cross_slots(bars):
    """Batch 116's VWAP cross per clock slot (m - 570), as chop_reads."""
    vw = b116.dix.vwap_line(bars)
    cx = np.zeros(390)
    last = 0
    for b, v in zip(bars, vw):
        s = 1 if b["c"] > v else (-1 if b["c"] < v else 0)
        if not s:
            continue
        if last and s != last:
            cx[b["m"] - 570] = 1
        last = s
    return np.concatenate([[0.0], np.cumsum(cx)])


def sb_stop(side, P, mid):
    dist = side * (P - mid)
    dist = min(max(dist, P * MIN_PCT / 100.0), P * MAX_PCT / 100.0)
    return P - side * dist


def prep_bands(D, st):
    """D['sb1'] {index: (u, m, l)} for SB100; D['sb5'] [(last 1-minute index, candle, (u, m, l))] for SB5M;
    D['avgbody'] {index: average body of the previous 20 1-minute candles}; D['cumx'] crosses. st carries history."""
    B = D["B"]
    idx = [i for i, b in enumerate(B) if b is not None and 570 <= b["m"] < 960]
    h1 = st.get("c1", [])
    cl = h1 + [B[i]["c"] for i in idx]
    D["sb1"] = {}
    if len(cl) >= N1:
        u, m, lo = bb(cl, N1)
        off = len(h1) - (N1 - 1)
        for p, i in enumerate(idx):
            q = p + off
            if q >= 0:
                D["sb1"][i] = (u[q], m[q], lo[q])
    hb = st.get("body", [])
    bodies = hb + [abs(B[i]["c"] - B[i]["o"]) for i in idx]
    D["avgbody"] = {}
    for p, i in enumerate(idx):
        q = len(hb) + p
        if q >= STRONG_N:
            D["avgbody"][i] = sum(bodies[q - STRONG_N:q]) / float(STRONG_N)
    st["c1"] = cl[-(N1 - 1):]
    st["body"] = bodies[-STRONG_N:]
    groups = {}
    for i in idx:
        groups.setdefault((B[i]["m"] - 570) // 5, []).append(i)
    cs = []
    for q in sorted(groups):
        g = groups[q]
        if B[g[-1]]["m"] != 570 + 5 * q + 4:
            continue
        cs.append((g[-1], {"o": B[g[0]]["o"], "h": max(B[i]["h"] for i in g), "l": min(B[i]["l"] for i in g),
                           "c": B[g[-1]]["c"]}))
    h5 = st.get("c5", [])
    c5 = h5 + [c["c"] for _i, c in cs]
    D["sb5"] = []
    if len(c5) >= N5:
        u, m, lo = bb(c5, N5)
        off = len(h5) - (N5 - 1)
        for p, (i, c) in enumerate(cs):
            q = p + off
            if q >= 0:
                D["sb5"].append((i, c, (u[q], m[q], lo[q])))
    st["c5"] = c5[-(N5 - 1):]
    D["cumx"] = cross_slots(B)


def entry_ok(D, k):
    B, F = D["B"], D["F"]
    e = k + 1
    if e >= len(B) or e >= F or B[e] is None:
        return None
    me = B[e]["m"]
    if not (FIRST_M <= me < LAST_M):
        return None
    return me


def cond_ok(D, me, cond):
    if cond == "all":
        return True
    if cond == "chop":
        return bool(D["chop"]["XONLY"][me - 570])
    return D["cumx"][me - 570] >= CHOPDAY_X


def line_events(D):
    """D['ev'][src] for every line variant: (signal index k, side, stop); entry at k + 1."""
    B = D["B"]
    for v in LINE_VARIANTS:
        _n, band, cond, strong = v
        src = line_card(v)["src"]
        ev = []
        if band == "1":
            items = [(k, B[k], D["sb1"][k]) for k in sorted(D["sb1"])]
        else:
            items = D["sb5"]
        for k, c, (u, m, lo) in items:
            side = -1 if c["c"] < lo else (1 if c["c"] > u else 0)
            if not side:
                continue
            me = entry_ok(D, k)
            if me is None or not cond_ok(D, me, cond):
                continue
            if strong:
                ab = D["avgbody"].get(k)
                if not ab or ab <= 0 or abs(c["c"] - c["o"]) < STRONG_K * ab - 1e-12:
                    continue
            ev.append((k, side, sb_stop(side, B[k + 1]["o"], m)))
        D["ev"][src] = ev


def jb_slow_events(D):
    """JB-1's rule with the SB100 band (same bars and entry window as batch 109's jb_events); and the merges."""
    B = D["B"]
    k0 = next((i for i, b in enumerate(B) if b is not None and b["m"] >= 570), None)
    slow = []
    if k0 is not None:
        sub = B[k0:]
        if all(b is not None for b in sub):
            for i in range(20, len(sub) - 1):
                g = k0 + i
                if g + 1 >= D["F"]:
                    break
                if sub[i + 1]["m"] >= b109.LAST_ENTRY_M:
                    break
                if g not in D["sb1"] or g - 1 not in D["sb1"]:
                    continue
                u, m, lo = D["sb1"][g]
                m0 = D["sb1"][g - 1][1]
                c = sub[i]["c"]
                side = -1 if (c < lo and m < m0) else (1 if (c > u and m > m0) else 0)
                if not side:
                    continue
                P = sub[i + 1]["o"]
                stop = sb_stop(side, P, m)
                if abs(P - stop) <= 0.02 or side * (P - stop) <= 0:
                    continue
                slow.append((g, side, stop))
    conf = []
    for g, side, stop in D["ev"]["jb1"]:
        x = D["sb1"].get(g)
        if x is None:
            continue
        c = B[g]["c"]
        if (side < 0 and c < x[2]) or (side > 0 and c > x[0]):
            conf.append((g, side, stop))

    def in_chop(g):
        return bool(D["chop"]["XONLY"][B[g + 1]["m"] - 570])
    swap = sorted([x for x in D["ev"]["jb1"] if not in_chop(x[0])] + [x for x in slow if in_chop(x[0])])
    D["ev"]["jb1_slow"], D["ev"]["jb1_conf"], D["ev"]["jb1_swapchop"] = slow, conf, swap


def all_events(DAYS):
    st = {}
    for D in DAYS:
        prep_bands(D, st)
        line_events(D)
        jb_slow_events(D)


# ---------------------------------------------------------------- gates

def chopfree_gate(base):
    """Line cards ungated (chopline); JB-1 ungated while CHOP at the entry minute; else the live gate."""
    def g(card, D, E, side):
        if card.get("chopline"):
            return True
        if card["cid"] == JB1 and D["chop"]["XONLY"][b116.T_of(D, E) - 570]:
            return True
        return base(card, D, E, side)
    return g


# ---------------------------------------------------------------- reporting helpers

def row(name, rows):
    p = b112.per(rows)
    dd = b108d.maxdd([r[3] for r in rows])
    return p, dd, "%-22s %6d %6.1f %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f |" % (
        name, len(rows), b120.won(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2])


def move_after(D, e, side):
    """(+15m, +30m) move in the trade direction from the entry open, points; None past the day's bars."""
    B = D["B"]
    P = B[e]["o"]
    out = []
    for mm in (15, 30):
        j = e + mm - 1
        out.append(side * (B[j]["c"] - P) if j < len(B) and B[j] is not None else None)
    return out


def avg_moves(pairs):
    """pairs [(D, e, side)] -> string with the averages and the share positive."""
    a15 = [x for x in (move_after(D, e, s)[0] for D, e, s in pairs) if x is not None]
    a30 = [x for x in (move_after(D, e, s)[1] for D, e, s in pairs) if x is not None]
    f = lambda a: ("%+.3f pts (%4.1f%% >0, n %d)" % (sum(a) / len(a), 100.0 * sum(1 for x in a if x > 0) / len(a),
                                                       len(a))) if a else "n/a"
    return "+15m %s | +30m %s" % (f(a15), f(a30))


def ref_b120():
    try:
        for ln in open(B120_OUT):
            if ln.startswith("BASE "):
                x = re.split(r"\s+", ln.strip())
                return int(x[1]), float(x[3]), float(x[4])
    except OSError:
        return None
    return None


# ---------------------------------------------------------------- today

def today_report(days, base_jb):
    path = os.environ.get("B123_TODAY") or TODAY_FILE
    print("15 DEC 2026 (Yahoo 1-minute, %s)" % path)
    if not os.path.exists(path):
        print("   no file: skipped")
        return
    yd = b116.load_yahoo(path)
    if TODAY not in yd:
        print("   the file has no bars for %s: skipped" % TODAY)
        return
    first = min(yd)
    comb = {d: [dict(x) for x in days[d]] for d in sorted(d for d in days if d < first)[-80:]}
    for d in sorted(yd):
        comb[d] = b107.fill_minutes(yd[d])
    trend = b95.Trend(comb)
    G = b107.Gates(b105.Lines(comb), trend, b106.V2([(d, comb[d]) for d in sorted(comb)]))
    live = b115.live_gate(G)
    hist, Rs, A = [], {}, {}
    for d in sorted(comb):
        A[d] = b116.avg_range(hist)
        Rs[d] = b116.range_by_T(comb[d])
        hist.append(Rs[d])
        hist = hist[-b116.AVG_N:]
    Ds = []
    for d in sorted(comb):
        bars = comb[d]
        n = len(bars)
        F = next((i for i, b in enumerate(bars) if b["m"] >= 954), n)
        over = F < n
        D = {"d": d, "B": bars, "TQ": None, "F": F if over else n, "n": n, "ev": {}, "chk": {},
             "replay": not over, "t930": core.ts_at(d, "09:30")}
        D["chop"], _det = b116.chop_reads(bars, Rs[d], A[d], b116.f2_series(trend, d))
        b109.jb_events(D)
        Ds.append(D)
    all_events(Ds)
    D = next(x for x in Ds if x["d"] == TODAY)
    bars = D["B"]
    print("   %s: %d bars, last %s (%.2f); the day is %s" % (
        TODAY, len(bars), hm(bars[-1]["m"]), bars[-1]["c"], "over" if not D["replay"] else "NOT over"))
    print("   CHOP XONLY %s" % b116.intervals(D["chop"]["XONLY"]))
    for mm in (13 * 60 + 35, 13 * 60 + 40, 13 * 60 + 41, 13 * 60 + 42, 13 * 60 + 46):
        k = next((i for i, b in enumerate(bars) if b["m"] == mm), None)
        if k is None:
            continue
        x = D["sb1"].get(k)
        y = [z for z in D["sb5"] if z[0] <= k]
        print("      %s close %.2f low %.2f | SB100 %s | SB5M (last complete candle) %s | crosses since 09:30 %d" % (
            hm(mm), bars[k]["c"], bars[k]["l"], "%.2f / %.2f / %.2f" % x if x else "n/a",
            "%.2f / %.2f / %.2f" % y[-1][2] if y else "n/a", D["cumx"][mm + 1 - 570]))

    def show(c, gate, evsrc):
        ev = D["ev"][evsrc]
        log = []
        rows = sim([c], gate, [D], MODE, log)
        taken = {x["e"] for x in log}
        print("   %s: %d signals; alone on the day %d trades, $%+.0f" % (c["name"], len(ev), len(rows),
                                                                      sum(x[3] for x in rows)))
        for k, side, stop in ev:
            e = k + 1
            P = bars[e]["o"]
            a = move_after(D, e, side)
            w = bars[e:e + 30]
            best = max(side * ((b["h"] if side > 0 else b["l"]) - P) for b in w)
            worst = min(side * ((b["l"] if side > 0 else b["h"]) - P) for b in w)
            gv = "ENTER" if gate(c, D, bars[e]["t"], side) else "block"
            print("      %s %s @%.2f stop %.2f | gate %s | chop %s | +15m %s +30m %s best %+.2f worst %+.2f%s" % (
                hm(bars[e]["m"]), "L" if side > 0 else "S", P, stop, gv,
                "Y" if D["chop"]["XONLY"][bars[e]["m"] - 570] else "-",
                "%+.2f" % a[0] if a[0] is not None else "n/a", "%+.2f" % a[1] if a[1] is not None else "n/a",
                best, worst, " TRADED" if e in taken else " (not taken)"))
        for x in log:
            print("         trade %s %s %3d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
                hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                hm(bars[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))
    ung = lambda *a: True
    for v in LINE_VARIANTS:
        c = line_card(v)
        show(c, ung, c["src"])
    cf = chopfree_gate(live)
    jb = dict(base_jb, name="JB-1 (BASE, live)")
    show(jb, live, "jb1")
    for name, src, free in JB_VARIANTS:
        c = dict(jb_card(base_jb, src), name=name)
        show(c, cf if free else live, src)


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    b116.prep_chop(days, DAYS, trend)
    all_events(DAYS)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    print("Batch 123: slow Bollinger band break (Jose): new line r-qqq-slowband, and the slow band merged into JB-1.")
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    base = sim(base_cards, gate, DAYS, MODE)
    tot, dd = sum(r[3] for r in base), b108d.maxdd([r[3] for r in base])
    ref = ref_b120()
    same = ref is not None and len(base) == ref[0] and abs(tot - ref[1]) <= 1 and abs(dd - ref[2]) <= 1
    print("REPRODUCTION CHECK vs batch 120 BASE %s: BASE %d trades, $%+.0f, maxDD %.0f -> %s" % (
        ref, len(base), tot, dd, "same" if same else "FAILED CHECK"))
    if not same:
        print("STOP: BASE does not reproduce; no variant run.")
        return
    print()
    sys.stdout.flush()
    cg = b120.chopline_gate(gate)
    cf = chopfree_gate(gate)
    res, alone, names = {}, {}, []
    for v in LINE_VARIANTS:
        c = line_card(v)
        nsig = sum(len(D["ev"][c["src"]]) for D in DAYS)
        res[v[0]] = sim(base_cards + [c], cg, DAYS, MODE)
        alone[v[0]] = sim([c], cg, DAYS, MODE)
        names.append(v[0])
        print("   ran %s (signals %d)" % (v[0], nsig))
        sys.stdout.flush()
    for name, src, free in JB_VARIANTS:
        c = jb_card(jb1[0], src)
        nsig = sum(len(D["ev"][src]) for D in DAYS)
        res[name] = sim(ten + [c], cf if free else gate, DAYS, MODE)
        names.append(name)
        print("   ran %s (JB-1 signals %d, live JB-1 %d)" % (name, nsig, sum(len(D["ev"]["jb1"]) for D in DAYS)))
        sys.stdout.flush()
    print()
    dates = [D["d"] for D in DAYS]
    Dmap = {D["d"]: D for D in DAYS}
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    bp = b112.per(base)
    bdd = dd
    bd = b108.daily(base, dates)
    print("DESK RESULTS vs BASE (pass = beats BASE in dev, check and hold AND maxDD <= BASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(row("BASE", base)[2] + " base  |")
    passing = []
    for name in names:
        rows = res[name]
        p, ddv, head = row(name, rows)
        ok = all(p[i] > bp[i] for i in range(3)) and ddv <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs BASE per period ($ dev / check / hold), total, and maxDD")
    for name in names:
        rows = res[name]
        p = b112.per(rows)
        print("   %-22s %+8.0f %+8.0f %+8.0f | total %+8.0f | maxDD %+6.0f" % (
            name, p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], sum(r[3] for r in rows) - tot,
            b108d.maxdd([r[3] for r in rows]) - bdd))
    print()
    print("THE LINE'S OWN TRADES inside the desk (variants 1-6), and the move after entry (QQQ points, trade direction)")
    for v in LINE_VARIANTS:
        fr = [r for r in res[v[0]] if r[6] == CID]
        print("   %-22s %s" % (v[0], b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-22s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-22s exits: %s | other lines vs BASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in res[v[0]] if r[6] != CID) - tot))
        print("   %-22s move after, desk trades:  %s" % ("", avg_moves([(Dmap[r[0]], r[4][2], r[2]) for r in fr])))
        src = line_card(v)["src"]
        print("   %-22s move after, every signal: %s" % ("", avg_moves(
            [(D, k + 1, s) for D in DAYS for k, s, _st in D["ev"][src]])))
    print()
    print("JB-1's OWN TRADES (variants 7-10 vs BASE), the other lines' change, and the move after entry")
    bj = [r for r in base if r[6] == JB1]
    print("   %-22s %s" % ("BASE JB-1", b112.line_stats(bj)))
    print("   %-22s move after: %s" % ("", avg_moves([(Dmap[r[0]], r[4][2], r[2]) for r in bj])))
    for name, _src, _f in JB_VARIANTS:
        fr = [r for r in res[name] if r[6] == JB1]
        print("   %-22s %s" % (name, b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-22s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-22s exits: %s | JB-1 vs BASE $%+.0f (%+d trades) | other lines vs BASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in fr) - sum(r[3] for r in bj), len(fr) - len(bj),
            sum(r[3] for r in res[name] if r[6] != JB1) - sum(r[3] for r in base if r[6] != JB1)))
        print("   %-22s move after: %s" % ("", avg_moves([(Dmap[r[0]], r[4][2], r[2]) for r in fr])))
    print()
    print("THE LINE ALONE (variants 1-6, no other lines, ungated; record only)")
    for v in LINE_VARIANTS:
        print("   %-22s %s" % (v[0], b112.line_stats(alone[v[0]])))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days, jb1[0])


if __name__ == "__main__":
    main()
