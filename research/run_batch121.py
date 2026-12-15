"""Batch 121: THREE BIG CANDLES (Jose).
Jose, Tue 15 Dec 2026 about 13:25 ET: "if there was three big candles, like three big buy candles, then that's a good
indication of a buy. And if you get three red candles, then it's a good indication of a sell."
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card
file or a trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS, BOOTSTRAP: batch 120's (run_batch120.py, which builds on batches 119 and 115). Engine =
batch 120's sim_desk120 (batch 108's sim_desk, P400 exit: each line its own take at +$400 open profit; the keeper
arm at +$200, lock +$100, then trail 0.5%; $100 risk at the line's own stop, shares = floor(100 / |entry - stop|),
stop rounded to the cent toward the entry; 1 cent a share a side; flat at the open of the 15:54 minute; the $750
daily loss limit on new entries, shared by every line). Data: run_batch88.load (RESEARCH_DATA, as batches 88-120,
cached, no new download), trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

BASE = batch 120's BASE exactly: batch 108's ten lines with no daily trade limits (batch 119's no_limit) + JB-1 v6
(batch 109's signals, no daily cap, filter F2), P400, gated by batch 115's live_gate (desk.card_filter as live, F2
against the side blocks a new entry on every line, DAY on every line, OPEN before 10:30).
REPRODUCTION CHECK (printed first): BASE must give batch 120's BASE row: 19658 trades, total within $1 of +95307,
max drawdown within $1 of 12971. If it does not, the script prints FAILED CHECK and stops; no variant is run.

THE NEW LINE (card id r-qqq-3candle), added to BASE, one variant at a time:
  Candles: 1-minute = QQQ regular-session 1-minute bars (09:30 on, filled minutes as batch 107); 5-minute = those
    bars grouped from 09:30 (as batch 120's EB5), only complete 5-minute candles (last minute present) are used.
  Colour: green = close > open, red = close < open (close = open is neither).
  Signal on a closed candle k: candles k-2, k-1, k all green (long) or all red (short), each one "big": its body
    |close - open| >= K x the average body of the 20 candles before the three (k-22..k-3), average > 0. The three
    candles are all from the same day; the 20 candles before them are the 20 previous regular-session candles of
    the same size, reaching back into the previous trade days' sessions when today has fewer (as batch 120 carried
    its EMA and ATR across days). Same for the volume average where used.
  Entry: at the open of the next 1-minute bar after candle k (for 5-minute candles, the first 1-minute bar after
    that 5-minute candle), long after three green, short after three red. Entry minute from 09:45 to before 15:30
    (09:45..15:29) and before 15:54.
  Stop: long = low of the FIRST of the three candles - 0.05; short = high of the FIRST candle + 0.05. The distance
    from the third candle's close is held between 0.05% and 0.40% of that close (a closer stop is widened to 0.05%,
    a wider one is capped at 0.40%), rounded to the cent toward the entry; no trade when the entry open is already
    at or beyond the stop.
  Size $100 risk; exits by the live keeper as every desk line (+$200 lock +$100, trail 0.5%, take +$400), flat by
    15:54. One position at a time; re-entry allowed after an exit (from the minute after the exit, as every desk
    line); a signal while the line is in a position is ignored. No daily trade cap; the desk's $750 daily loss
    limit applies.
  Gate: NOT gated (Jose's chop-day rule: F1, F2, DAY and OPEN do not apply to it), except the GATED variants, which
    run the line under the same live gate as BASE's lines (batch 115's live_gate; desk.card_filter gives the id
    r-qqq-3candle its default filter F1; F2 against the side blocks; DAY; OPEN before 10:30).

VARIANTS:
  1. C3-1M-K1         1-minute candles, K = 1.0.
  2. C3-1M-K15        1-minute candles, K = 1.5.
  3. C3-5M-K1         5-minute candles, K = 1.0.
  4. C3-5M-K15        5-minute candles, K = 1.5.
  5. C3-1M-K15-VOL    as 2, plus each of the three candles' volume >= the 20-candle average volume (average > 0).
  6. C3-1M-K15-GATED  as 2, under the live gate.
  7. C3-5M-K15-GATED  as 4, under the live gate.

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats BASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  BASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs
  BASE, blocks of 20 trade days, 1,000 draws, seed 121; share of draws ahead, full sample and hold-out; a pass under
  0.90 full sample is flagged "could be luck".
REPORTED per variant: desk trades, won %, desk total, max drawdown, dev / check / hold-out and each vs BASE,
  bootstrap, PASS / fail; the line's own trades inside the desk (line_stats: count, won %, total, per period),
  longs / shorts, exits, and the other lines' change vs BASE; the line ALONE (no other lines, same gate) for the
  record.
TODAY (15 Dec 2026): QQQ 1-minute bars from Yahoo's chart JSON, scratchpad/b120/qqq_yahoo_1m_5d.json ($B121_TODAY
  overrides; one request at most, never data.alpaca.markets during market hours), loaded as batch 116 (regular
  session, bars with a missing value skipped, the last bar dropped), missing minutes filled flat; history = the 80
  research sessions before the first Yahoo day, then the Yahoo days. Printed per variant: every signal with its
  entry minute, side, entry open, stop, (gated variants: the live gate's verdict), what the price did after it
  (close 15 and 30 minutes on, best and worst over the next 30 minutes, per share), and the line alone on the day
  (trades and exits; an open trade marked at the last bar).
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch121.py > trader/research/batch121_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import os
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
SEED = 121
MODE = "P400"
JB1 = b120.JB1
hm = b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b120", "qqq_yahoo_1m_5d.json")
REF = (19658, 95307.0, 12971.0)

CID = "r-qqq-3candle"
N_AVG = 20
FIRST_M, LAST_M = 585, 930
PAD, MIN_PCT, MAX_PCT = 0.05, 0.05, 0.40

# name: (candle minutes, K, volume check, gated)
VARIANTS = [
    ("C3-1M-K1", 1, 1.0, False, False),
    ("C3-1M-K15", 1, 1.5, False, False),
    ("C3-5M-K1", 5, 1.0, False, False),
    ("C3-5M-K15", 5, 1.5, False, False),
    ("C3-1M-K15-VOL", 1, 1.5, True, False),
    ("C3-1M-K15-GATED", 1, 1.5, False, True),
    ("C3-5M-K15-GATED", 5, 1.5, False, True),
]


def src_key(size, K, vol):
    return "c3_%d_%g_%d" % (size, K, int(vol))


def card_of(v):
    name, size, K, vol, gated = v
    return {"cid": CID, "name": name, "kind": "enter", "src": src_key(size, K, vol), "stop": ("index",),
            "sym": "QQQ", "chopline": not gated}


# ---------------------------------------------------------------- the signals

def candles(D, size):
    """[(last 1-minute index, candle dict)] of the day's regular-session candles of this size, complete only."""
    B = D["B"]
    idx = [i for i, b in enumerate(B) if b is not None and 570 <= b["m"] < 960]
    if size == 1:
        return [(i, B[i]) for i in idx]
    groups = {}
    for i in idx:
        groups.setdefault((B[i]["m"] - 570) // size, []).append(i)
    out = []
    for q in sorted(groups):
        g = groups[q]
        if B[g[-1]]["m"] != 570 + size * q + size - 1:
            continue
        out.append((g[-1], {"o": B[g[0]]["o"], "h": max(B[i]["h"] for i in g), "l": min(B[i]["l"] for i in g),
                            "c": B[g[-1]]["c"], "v": sum(B[i]["v"] for i in g), "m": B[g[0]]["m"]}))
    return out


def c3_stop(side, ref, first):
    raw = (first["l"] - PAD) if side > 0 else (first["h"] + PAD)
    dist = side * (ref - raw)
    dist = min(max(dist, ref * MIN_PCT / 100.0), ref * MAX_PCT / 100.0)
    return ref - side * dist


def c3_day(D, size, K, vol, hist):
    """Events (last index of candle k, side, stop) for the day; hist = previous days' candles (carried)."""
    B, F = D["B"], D["F"]
    cs = candles(D, size)
    ev = []
    for p in range(2, len(cs)):
        three = [cs[p - 2][1], cs[p - 1][1], cs[p][1]]
        if all(c["c"] > c["o"] for c in three):
            side = 1
        elif all(c["c"] < c["o"] for c in three):
            side = -1
        else:
            continue
        prior = (hist + [c for _i, c in cs[:p - 2]])[-N_AVG:]
        if len(prior) < N_AVG:
            continue
        ab = sum(abs(c["c"] - c["o"]) for c in prior) / float(N_AVG)
        if ab <= 0 or any(abs(c["c"] - c["o"]) < K * ab - 1e-12 for c in three):
            continue
        if vol:
            av = sum(c["v"] for c in prior) / float(N_AVG)
            if av <= 0 or any(c["v"] < av - 1e-9 for c in three):
                continue
        k = cs[p][0]
        e = k + 1
        if e >= len(B) or e >= F or B[e] is None:
            continue
        if not (FIRST_M <= B[e]["m"] < LAST_M):
            continue
        ev.append((k, side, c3_stop(side, three[2]["c"], three[0])))
    hist = (hist + [c for _i, c in cs])[-(N_AVG + 5):]
    return ev, hist


def c3_events(DAYS):
    keys = sorted(set((v[1], v[2], v[3]) for v in VARIANTS))
    for size, K, vol in keys:
        h = []
        for D in DAYS:
            D["ev"][src_key(size, K, vol)], h = c3_day(D, size, K, vol, h)


# ---------------------------------------------------------------- reporting helpers

def gate_for(base_gate):
    return b120.chopline_gate(base_gate)


def row(name, rows):
    p = b112.per(rows)
    dd = b108d.maxdd([r[3] for r in rows])
    return p, dd, "%-16s %6d %6.1f %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f |" % (
        name, len(rows), b120.won(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2])


# ---------------------------------------------------------------- today

def today_report(days):
    path = os.environ.get("B121_TODAY") or TODAY_FILE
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
    Ds = []
    for d in sorted(comb):
        bars = comb[d]
        n = len(bars)
        F = next((i for i, b in enumerate(bars) if b["m"] >= 954), n)
        over = F < n
        Ds.append({"d": d, "B": bars, "TQ": None, "F": F if over else n, "n": n, "ev": {}, "chk": {},
                   "replay": not over, "t930": core.ts_at(d, "09:30")})
    c3_events(Ds)
    D = Ds[-1] if Ds[-1]["d"] == TODAY else next(x for x in Ds if x["d"] == TODAY)
    bars = D["B"]
    print("   %s: %d bars, last %s (%.2f); the day is %s" % (
        TODAY, len(bars), hm(bars[-1]["m"]), bars[-1]["c"], "over" if not D["replay"] else "NOT over"))
    for v in VARIANTS:
        c = card_of(v)
        ev = D["ev"][c["src"]]
        g = live if v[4] else (lambda *a: True)
        log = []
        rows = sim([c], g, [D], MODE, log)
        taken = {x["e"] for x in log}
        print("   %s: %d signals; alone on the day %d trades, $%+.0f" % (v[0], len(ev), len(rows),
                                                                      sum(x[3] for x in rows)))
        for k, side, stop in ev:
            e = k + 1
            P = bars[e]["o"]
            after = []
            for mm in (15, 30):
                j = min(e + mm - 1, len(bars) - 1)
                after.append("%+.2f" % (side * (bars[j]["c"] - P)) if e + mm - 1 < len(bars) else "n/a")
            w = bars[e:e + 30]
            best = max(side * ((b["h"] if side > 0 else b["l"]) - P) for b in w)
            worst = min(side * ((b["l"] if side > 0 else b["h"]) - P) for b in w)
            gv = ""
            if v[4]:
                r = G.reads(CID, TODAY, bars[e]["t"], side)
                gv = " | F1 %+d F2 %+d DAY %+d OPEN %+d gate %s" % (
                    r["f"][0], r["f"][1], r["DAYr"], r["OPEN"],
                    "ENTER" if live(c, D, bars[e]["t"], side) else "block")
            print("      %s %s @%.2f stop %.2f%s | after +15m %s, +30m %s, best %+.2f worst %+.2f (30m, $/sh)%s" % (
                hm(bars[e]["m"]), "L" if side > 0 else "S", P, stop, gv, after[0], after[1], best, worst,
                " TRADED" if e in taken else " (not taken)"))
        for x in log:
            print("         trade %s %s %3d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
                hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                hm(bars[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    c3_events(DAYS)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    print("Batch 121: three big candles (Jose), new line r-qqq-3candle on the live desk. P400, $750.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    base = sim(base_cards, gate, DAYS, MODE)
    tot, dd = sum(r[3] for r in base), b108d.maxdd([r[3] for r in base])
    same = len(base) == REF[0] and abs(tot - REF[1]) <= 1 and abs(dd - REF[2]) <= 1
    print("REPRODUCTION CHECK vs batch 120 BASE %s: BASE %d trades, $%+.0f, maxDD %.0f -> %s" % (
        REF, len(base), tot, dd, "same" if same else "FAILED CHECK"))
    if not same:
        print("STOP: BASE does not reproduce; no variant run.")
        return
    print()
    sys.stdout.flush()
    cg = gate_for(gate)
    res, alone = {}, {}
    for v in VARIANTS:
        c = card_of(v)
        nsig = sum(len(D["ev"][c["src"]]) for D in DAYS)
        res[v[0]] = sim(base_cards + [c], cg, DAYS, MODE)
        alone[v[0]] = sim([c], cg, DAYS, MODE)
        print("   ran %s (signals %d)" % (v[0], nsig))
        sys.stdout.flush()
    print()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    bp = b112.per(base)
    bdd = dd
    bd = b108.daily(base, dates)
    print("DESK RESULTS vs BASE (pass = beats BASE in dev, check and hold AND maxDD <= BASE's)")
    print("%-16s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(row("BASE", base)[2] + " base  |")
    passing = []
    for v in VARIANTS:
        rows = res[v[0]]
        p, ddv, head = row(v[0], rows)
        ok = all(p[i] > bp[i] for i in range(3)) and ddv <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(v[0])
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs BASE per period ($ dev / check / hold), total, and maxDD")
    for v in VARIANTS:
        rows = res[v[0]]
        p = b112.per(rows)
        print("   %-16s %+8.0f %+8.0f %+8.0f | total %+8.0f | maxDD %+6.0f" % (
            v[0], p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], sum(r[3] for r in rows) - tot,
            b108d.maxdd([r[3] for r in rows]) - bdd))
    print()
    print("THE LINE'S OWN TRADES inside the desk")
    for v in VARIANTS:
        fr = [r for r in res[v[0]] if r[6] == CID]
        print("   %-16s %s" % (v[0], b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-16s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-16s exits: %s | other lines vs BASE $%+.0f | JB-1 %s" % (
            "", b119.exits(fr), sum(r[3] for r in res[v[0]] if r[6] != CID) - tot,
            "%+.0f" % (sum(r[3] for r in res[v[0]] if r[6] == JB1) - sum(r[3] for r in base if r[6] == JB1))))
    print()
    print("THE LINE ALONE (no other lines, same gate; record only)")
    for v in VARIANTS:
        print("   %-16s %s" % (v[0], b112.line_stats(alone[v[0]])))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days)


if __name__ == "__main__":
    main()
