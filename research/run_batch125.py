"""Batch 125: STRONG CANDLE THROUGH THE BOLLINGER MIDDLE LINE, IN CHOP, AS A PARTNER LINE FOR JB-1 (Jose).
Jose, Tue 15 Dec 2026 about 14:05 ET, on the blue middle line of his chart (the BB20 middle on 1-minute closes):
"When there's a huge breakout, a strong, powerful candle that breaks that blue line, if it be a red candle or a
green candle, I want you to backtest that position to do a buy or a sell", "if JB1 is good, a good partner for
this one", "I want it for only choppy markets".
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card
file or a trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS, BOOTSTRAP: batch 120's / 123's (run_batch120.py, run_batch123.py, building on batches
115, 116, 119). Engine = batch 120's sim_desk120 (P400: each line its own take at +$400 open profit; keeper arm at
+$200, lock +$100, then trail 0.5%; $100 risk at the line's own stop, shares = floor(100 / |entry - stop|), stop
rounded to the cent toward the entry; 1 cent a share a side; flat at the open of the 15:54 minute; the $750 daily
loss limit on new entries, shared by every line). Data: run_batch88.load (RESEARCH_DATA, cached, no new download),
trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

BASE = batch 120's BASE exactly: batch 108's ten lines with no daily trade limits + JB-1 v6 (batch 109's signals,
no daily cap, filter F2), P400, gated by batch 115's live_gate. JB-1 stays exactly as live.
REPRODUCTION CHECK (printed first): BASE must give batch 120's BASE row (trades, total within $1, max drawdown
within $1), read from trader/research/batch120_out.txt. If it does not, the script prints FAILED CHECK and stops.

THE NEW LINE (card id r-qqq-midstrong), added to BASE, one variant at a time; NOT gated by Rule One (a chop line:
F1, F2, DAY and OPEN do not apply to it; batch 120's chopline_gate).
  Bars: QQQ regular-session 1-minute bars (09:30 on, filled minutes as batch 107).
  Middle line: BB20 middle = mean of the last 20 1-minute closes including the candle; the 20 closes reach back
    into the previous trade days' sessions when today has fewer (as batch 123's band).
  Signal on a completed candle k: it OPENED on one side of the middle line mid[k] and CLOSED on the other side:
    green (close > open) with open < mid[k] < close = long; red (close < open) with open > mid[k] > close = short.
  Strong: body |close - open| >= K x the average body of the previous 20 1-minute candles (k-20..k-1, carried
    across days; average > 0) AND body >= 60% of the candle's high - low range.
  Entry at the open of the next 1-minute bar; entry minute 10:30 to before 15:30 (10:30..15:29), before 15:54.
  Stop: the candle's own low - 0.02 (long) or high + 0.02 (short); its distance from the entry open is held
    between 0.05% and 0.25% of the entry open (a closer stop, or one on the wrong side of the entry, is widened to
    0.05%; a wider one is capped at 0.25%); rounded to the cent toward the entry by the engine.
  Size $100 risk; the live keeper (+$200 lock +$100, trail 0.5%, take +$400), flat by 15:54. One position at a
    time; re-entry allowed after an exit (from the minute after the exit, as every desk line); a signal while the
    line is in a position is ignored. No daily trade cap; the desk's $750 daily loss limit applies.
CHOP (read at the entry minute):
  XONLY   = batch 116's XONLY (4 or more VWAP crosses in the previous 60 closed 1-minute bars, false before 10:30),
            run_batch116.prep_chop unchanged.
  CHOPDAY = at least 6 VWAP crosses (batch 116's cross count) over the day's bars from 09:30 closed before the entry
            minute (batch 123's CHOPDAY).
VARIANTS:
  1. MS15-XONLY    K = 1.5, only while XONLY.
  2. MS15-CHOPDAY  K = 1.5, only on CHOPDAY.
  3. MS20-XONLY    K = 2.0, only while XONLY.
  4. MS20-CHOPDAY  K = 2.0, only on CHOPDAY.
  5. MS15-ANY      K = 1.5, any time (information: chop vs not chop; still shown with the pass rule).

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats BASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  BASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs
  BASE, blocks of 20 trade days, 1,000 draws, seed 125; share of draws ahead, full sample and hold-out; a pass under
  0.90 full sample is flagged "could be luck".
REPORTED per variant: desk trades, won %, desk total, max drawdown, dev / check / hold-out and each vs BASE,
  bootstrap, PASS / fail; the line's own trades inside the desk (count, won %, total, per period; longs / shorts;
  exits); the other lines' change vs BASE; for MS15-ANY the line's trades split by XONLY and by CHOPDAY at the entry
  minute. PARTNER STATS: the correlation of the line's daily P&L with JB-1's daily P&L inside the same desk run (over
  every trade day, and over the days either traded), JB-1's own P&L on the days the line traded and on the other
  days, and the line's P&L on JB-1's losing days.
TODAY (15 Dec 2026): QQQ 1-minute bars from Yahoo's chart JSON, scratchpad/b125/qqq_yahoo_1m_5d.json (one Yahoo
  request for this batch; $B125_TODAY overrides; never data.alpaca.markets), loaded as batch 116 (regular session,
  bars with a missing value skipped, the last bar dropped), missing minutes filled flat; history = the 80 research
  sessions before the first Yahoo day, then the Yahoo days. Printed per variant: every signal (entry minute, side,
  entry open, stop, chop reads, the move after it) and the line alone on the day (trades and exits; an open trade
  marked at the last bar); and live JB-1's signals and trades on the day for comparison.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch125.py > trader/research/batch125_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch123 as b123  # noqa: E402

b120 = b123.b120
b119, b116, b115, b112 = b120.b119, b120.b116, b120.b115, b120.b112
b108, b108d, b109 = b120.b108, b120.b108d, b120.b109
b107, b105, b106, b95, b88 = b120.b107, b120.b105, b120.b106, b120.b95, b120.b88
core = b120.core
sim = b120.sim_desk120
PERIODS = b108.PERIODS
SEED = 125
MODE = "P400"
JB1 = b120.JB1
hm = b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b125", "qqq_yahoo_1m_5d.json")

CID = "r-qqq-midstrong"
NMID, NBODY = 20, 20
RANGE_FRAC = 0.60
PAD = 0.02
MIN_PCT, MAX_PCT = 0.05, 0.25
CHOPDAY_X = 6

# name: (K, condition "chop" (XONLY) / "chopday" / "all")
VARIANTS = [
    ("MS15-XONLY", 1.5, "chop"),
    ("MS15-CHOPDAY", 1.5, "chopday"),
    ("MS20-XONLY", 2.0, "chop"),
    ("MS20-CHOPDAY", 2.0, "chopday"),
    ("MS15-ANY", 1.5, "all"),
]


def card(v):
    name, k, cond = v
    return {"cid": CID, "name": name, "kind": "enter", "src": "ms_%d_%s" % (int(k * 10), cond),
            "stop": ("index",), "sym": "QQQ", "chopline": True}


def ms_stop(side, P, c):
    raw = (c["l"] - PAD) if side > 0 else (c["h"] + PAD)
    dist = side * (P - raw)
    dist = min(max(dist, P * MIN_PCT / 100.0), P * MAX_PCT / 100.0)
    return P - side * dist


def prep(D, st):
    """D['mid'] {index: BB20 middle}, D['avgbody'] {index: mean body of the previous 20}, D['cumx']."""
    B = D["B"]
    idx = [i for i, b in enumerate(B) if b is not None and 570 <= b["m"] < 960]
    hc = st.get("c", [])
    cl = hc + [B[i]["c"] for i in idx]
    D["mid"] = {}
    if len(cl) >= NMID:
        m = np.lib.stride_tricks.sliding_window_view(np.asarray(cl, dtype=float), NMID).mean(axis=1)
        off = len(hc) - (NMID - 1)
        for p, i in enumerate(idx):
            if p + off >= 0:
                D["mid"][i] = m[p + off]
    st["c"] = cl[-(NMID - 1):]
    hb = st.get("b", [])
    bodies = hb + [abs(B[i]["c"] - B[i]["o"]) for i in idx]
    D["avgbody"] = {}
    for p, i in enumerate(idx):
        q = len(hb) + p
        if q >= NBODY:
            D["avgbody"][i] = sum(bodies[q - NBODY:q]) / float(NBODY)
    st["b"] = bodies[-NBODY:]
    D["cumx"] = b123.cross_slots(B)


def events(D):
    B = D["B"]
    for v in VARIANTS:
        _n, K, cond = v
        ev = []
        for k in sorted(D["mid"]):
            c = B[k]
            mid = D["mid"][k]
            if c["o"] < mid < c["c"]:
                side = 1
            elif c["o"] > mid > c["c"]:
                side = -1
            else:
                continue
            body = abs(c["c"] - c["o"])
            ab = D["avgbody"].get(k)
            if not ab or ab <= 0 or body < K * ab - 1e-12 or body < RANGE_FRAC * (c["h"] - c["l"]) - 1e-12:
                continue
            me = b123.entry_ok(D, k)
            if me is None or not b123.cond_ok(D, me, cond):
                continue
            ev.append((k, side, ms_stop(side, B[k + 1]["o"], c)))
        D["ev"][card(v)["src"]] = ev


def all_events(DAYS):
    st = {}
    for D in DAYS:
        prep(D, st)
        events(D)


def chop_at(D, e):
    me = D["B"][e]["m"]
    return bool(D["chop"]["XONLY"][me - 570]), D["cumx"][me - 570] >= CHOPDAY_X


def corr(a, b):
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


# ---------------------------------------------------------------- today

def today_report(days, base_jb):
    path = os.environ.get("B125_TODAY") or TODAY_FILE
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
    print("   CHOP XONLY %s | CHOPDAY from %s" % (
        b116.intervals(D["chop"]["XONLY"]),
        next((hm(570 + j) for j in range(391) if D["cumx"][j] >= CHOPDAY_X), "never")))

    def show(c, gate, evsrc):
        ev = D["ev"][evsrc]
        log = []
        rows = sim([c], gate, [D], MODE, log)
        taken = {x["e"] for x in log}
        print("   %s: %d signals; alone on the day %d trades, $%+.0f" % (
            c["name"], len(ev), len(rows), sum(x[3] for x in rows)))
        for k, side, stop in ev:
            e = k + 1
            P = bars[e]["o"]
            a = b123.move_after(D, e, side)
            w = bars[e:e + 30]
            best = max(side * ((b["h"] if side > 0 else b["l"]) - P) for b in w)
            worst = min(side * ((b["l"] if side > 0 else b["h"]) - P) for b in w)
            xo, cd = chop_at(D, e)
            mid = D["mid"].get(k)
            print("      %s %s @%.2f stop %.2f | candle o %.2f c %.2f mid %s | XONLY %s CHOPDAY %s | +15m %s +30m %s"
                  " best %+.2f worst %+.2f%s" % (
                      hm(bars[e]["m"]), "L" if side > 0 else "S", P, stop, bars[k]["o"], bars[k]["c"],
                      "%.2f" % mid if mid is not None else "n/a", "Y" if xo else "-", "Y" if cd else "-",
                      "%+.2f" % a[0] if a[0] is not None else "n/a", "%+.2f" % a[1] if a[1] is not None else "n/a",
                      best, worst, " TRADED" if e in taken else " (not taken)"))
        for x in log:
            print("         trade %s %s %3d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
                hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                hm(bars[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))
    ung = lambda *a: True
    for v in VARIANTS:
        c = dict(card(v))
        show(c, ung, c["src"])
    show(dict(base_jb, name="JB-1 (live, gated)"), live, "jb1")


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
    print("Batch 125: strong candle through the BB20 middle line (Jose), new line r-qqq-midstrong, in chop.")
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    base = sim(base_cards, gate, DAYS, MODE)
    tot, dd = sum(r[3] for r in base), b108d.maxdd([r[3] for r in base])
    ref = b123.ref_b120()
    same = ref is not None and len(base) == ref[0] and abs(tot - ref[1]) <= 1 and abs(dd - ref[2]) <= 1
    print("REPRODUCTION CHECK vs batch 120 BASE %s: BASE %d trades, $%+.0f, maxDD %.0f -> %s" % (
        ref, len(base), tot, dd, "same" if same else "FAILED CHECK"))
    if not same:
        print("STOP: BASE does not reproduce; no variant run.")
        return
    print()
    sys.stdout.flush()
    cg = b120.chopline_gate(gate)
    res, names = {}, []
    for v in VARIANTS:
        c = card(v)
        nsig = sum(len(D["ev"][c["src"]]) for D in DAYS)
        res[v[0]] = sim(base_cards + [c], cg, DAYS, MODE)
        names.append(v[0])
        print("   ran %s (signals %d)" % (v[0], nsig))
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
    print(b123.row("BASE", base)[2] + " base  |")
    passing = []
    for name in names:
        rows = res[name]
        p, ddv, head = b123.row(name, rows)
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
    print("THE LINE'S OWN TRADES inside the desk, and the move after entry (QQQ points, trade direction)")
    for name in names:
        fr = [r for r in res[name] if r[6] == CID]
        print("   %-22s %s" % (name, b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-22s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-22s exits: %s | other lines vs BASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in res[name] if r[6] != CID) - tot))
        print("   %-22s move after: %s" % ("", b123.avg_moves([(Dmap[r[0]], r[4][2], r[2]) for r in fr])))
    print()
    print("MS15-ANY: the line's trades in chop vs not chop (read at the entry minute)")
    fr = [r for r in res["MS15-ANY"] if r[6] == CID]
    tags = [(r, chop_at(Dmap[r[0]], r[4][2])) for r in fr]
    for lab, sel in (("XONLY on", lambda t: t[0]), ("XONLY off", lambda t: not t[0]),
                     ("CHOPDAY on", lambda t: t[1]), ("CHOPDAY off", lambda t: not t[1]),
                     ("either on", lambda t: t[0] or t[1]), ("neither", lambda t: not (t[0] or t[1]))):
        print("   %-12s %s" % (lab, b112.line_stats([r for r, t in tags if sel(t)])))
    print()
    print("PARTNER STATS vs JB-1 (inside the same desk run; daily P&L)")
    bjd = b108.daily([r for r in base if r[6] == JB1], dates)
    print("   BASE JB-1: %s" % b112.line_stats([r for r in base if r[6] == JB1]))
    for name in names:
        rows = res[name]
        ld = b108.daily([r for r in rows if r[6] == CID], dates)
        jd = b108.daily([r for r in rows if r[6] == JB1], dates)
        lday = np.array(sorted({r[0] for r in rows if r[6] == CID}))
        lmask = np.isin(np.array(dates), lday) if len(lday) else np.zeros(len(dates), bool)
        jmask = np.isin(np.array(dates), np.array(sorted({r[0] for r in rows if r[6] == JB1})))
        either = lmask | jmask
        both = lmask & jmask
        jl = jd < 0
        print("   %-14s corr all days %+.3f | corr days either traded %+.3f (n %d) | both traded %d days, corr %+.3f" % (
            name, corr(ld, jd), corr(ld[either], jd[either]), int(either.sum()), int(both.sum()),
            corr(ld[both], jd[both])))
        print("   %-14s line days %d: line $%+.0f, JB-1 $%+.0f (BASE JB-1 those days $%+.0f) | other days JB-1 $%+.0f"
              % ("", int(lmask.sum()), ld[lmask].sum(), jd[lmask].sum(), bjd[lmask].sum(), jd[~lmask].sum()))
        print("   %-14s on JB-1's losing days (%d): line $%+.0f, line won %d / lost %d of them | on JB-1's winning"
              " days (%d): line $%+.0f | JB-1 vs BASE JB-1 $%+.0f" % (
                  "", int(jl.sum()), ld[jl].sum(), int(((ld > 0) & jl).sum()), int(((ld < 0) & jl).sum()),
                  int((jd > 0).sum()), ld[jd > 0].sum(), jd.sum() - bjd.sum()))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days, jb1[0])


if __name__ == "__main__":
    main()
