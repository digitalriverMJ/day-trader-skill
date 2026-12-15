"""Batch 126: BOUNCE AT THE BOTTOM (AND TOP) OF THE RUN, IN CHOP, AS JB-1'S CHOP-DAY REPLACEMENT (Jose).
Jose, Tue 15 Dec 2026 about 15:08 ET, on a choppy day where JB-1's Bollinger breakout entries kept being reversed:
"we need to teach you how to bounce when the candles hit the bottom of the run, then bounce up, and vice versa".
So on CHOPPY days, FADE the extremes: buy when a down run of candles hits bottom (at or below the lower Bollinger
band) and turns up; short when an up run hits the top (at or above the upper band) and turns down. JB-1 is now
switched OFF in chop in the live desk (desk.py trend_gate, commit 479f5d7); this line would be its chop replacement.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card
file or a trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS, BOOTSTRAP: batch 125's (run_batch125.py, building on run_batch120.py, run_batch123.py,
run_batch116.py). Engine = batch 120's sim_desk120 (P400: each line its own take at +$400 open profit; keeper arm at
+$200, lock +$100, then trail 0.5%; $100 risk at the line's own stop, shares = floor(100 / |entry - stop|), stop
rounded to the cent toward the entry; 1 cent a share a side; flat at the open of the 15:54 minute; the $750 daily
loss limit on new entries, shared by every line). Data: run_batch88.load (RESEARCH_DATA, cached, no new download),
trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

TWO COMPARISON DESKS (both printed; the pass rule is judged against NEWBASE):
  BASE    = batch 120's BASE exactly: batch 108's ten lines with no daily trade limits + JB-1 v6 (batch 109's
            signals, no daily cap, filter F2), P400, gated by batch 115's live_gate.
            REPRODUCTION CHECK (printed first): BASE must give batch 120's BASE row (trades, total within $1, max
            drawdown within $1), read from trader/research/batch120_out.txt. If it does not, the script prints
            FAILED CHECK and stops; no variant is run.
  NEWBASE = the live desk now: BASE, but JB-1 takes no new entry while the CHOP read is on (batch 116's CBJB-XONLY:
            run_batch116.make_gate(live gate, block "XONLY", scope JB-1 only); XONLY = 4 or more VWAP crosses in the
            previous 60 closed 1-minute bars, false before 10:30, run_batch116.prep_chop unchanged). The live rule
            also blocks JB-1 on hand-listed CHOP_DAYS; those are not in the research data, so XONLY is the whole
            rule here. NEWBASE is compared with batch 116's CBJB-XONLY row (trader/research/batch116_out.txt:
            trades, total within $1, max drawdown within $1) and the script says "same" or "differs"; a
            difference is reported, it does not stop the run (NEWBASE as defined here stays the comparison).

THE NEW LINE (card id r-qqq-bounce), added to NEWBASE, one variant at a time; NOT gated by Rule One (a chop line:
F1, F2, DAY and OPEN do not apply to it; batch 120's chopline_gate around NEWBASE's gate).
  Bars: QQQ regular-session 1-minute bars (09:30 on, filled minutes as batch 107; a filled minute is a doji).
  Bands: BB20 / 2 on 1-minute closes: middle = mean of the last 20 closes including the candle, upper / lower =
    middle +/- 2 x population standard deviation; the 20 closes reach back into the previous trade days' sessions
    when today has fewer (as batch 123 / 125).
  Candle colour: green close > open, red close < open, doji close == open.
  RUN signal, R = 2 or 3 (long; short is the mirror with green / red, high / low and upper / lower swapped):
    a run = a maximal block of consecutive red candles inside today's session; it qualifies when it has at least R
    candles AND a candle of the run whose low equals the run's lowest low has that low at or below the lower band
    at that candle. After the run's last candle, doji candles are skipped; the first non-doji candle after the run
    is the bounce candle only if it is green and closes above the previous candle's high (the candle just before
    it). Any other first non-doji candle (red, or green not closing above the previous high) means no signal from
    that run. Extreme = the run's lowest low.
  TOUCH signal (long; short mirrored): candle k-1 has low at or below the lower band at k-1, and candle k is green
    and closes above the lower band at k. Extreme = the lower of the two candles' lows (short: the higher high).
  Entry at the open of the next 1-minute bar after the bounce candle k; entry minute 10:30 to before 15:30
    (10:30..15:29), before 15:54 (batch 123's entry_ok).
  Stop: extreme - 0.02 (long) or extreme + 0.02 (short); its distance from the entry open is held between 0.05% and
    0.25% of the entry open (a closer stop, or one on the wrong side of the entry, is widened to 0.05%; a wider one
    is capped at 0.25%); rounded to the cent toward the entry by the engine (as batch 125).
  Size $100 risk; the live keeper (+$200 lock +$100, trail 0.5%, take +$400), flat by 15:54.
  EXIT variants:
    KEEP = the live keeper only (card kind "enter").
    MID  = also exit at market (the open of the next 1-minute bar) when a 1-minute close reaches the middle line
           (long: close >= middle at that candle; short: close <= middle). Card kind "want" with a check dict, as
           the engine's signal exits; the check is read from the entry bar's close on (never the bounce candle).
    OPP  = also exit at market (next open) when a close reaches the opposite band (long: close >= upper; short:
           close <= lower), same mechanics.
    For MID and OPP a signal is skipped when the bounce candle's close is already at or past that exit line.
  CHOP filter variants (read at the entry minute):
    XONLY = batch 116's XONLY read (the live CHOP read). ANY = no chop filter, every day.
  One position at a time; re-entry allowed after an exit (from the minute after the exit, as every desk line; with
    the engine's "want" kind an entry is also allowed in the same minute as the line's own MID / OPP exit, as the
    engine does for every signal exit); a signal while the line is in a position is ignored. No daily trade cap;
    the desk's $750 daily loss limit applies.
VARIANTS (exactly these ten):
   1. R2-KEEP-XONLY   2. R2-MID-XONLY   3. R2-OPP-XONLY
   4. R3-KEEP-XONLY   5. R3-MID-XONLY   6. R3-OPP-XONLY
   7. TOUCH-MID-XONLY 8. TOUCH-OPP-XONLY
   9. R2-MID-ANY     10. R3-MID-ANY

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats NEWBASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  NEWBASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference
  vs NEWBASE, blocks of 20 trade days, 1,000 draws, seed 126, one generator drawn in variant order (full then hold
  per variant); share of draws ahead, full sample and hold-out; a pass under 0.90 full sample is flagged "could be
  luck". Information row (after the variants, same generator): NEWBASE vs BASE.
REPORTED per variant: desk trades, won %, desk total, max drawdown, dev / check / hold-out and each vs NEWBASE (and
  the total vs BASE), bootstrap, PASS / fail; the line's own trades inside the desk (count, won %, total, per
  period; longs / shorts; exits; the move after entry); the other lines' change vs NEWBASE. BEST VARIANT = the one
  with the highest desk total: the line's year-by-year trades / won % / total and the desk's year-by-year
  difference vs NEWBASE. For R2-MID-ANY and R3-MID-ANY the line's trades split by XONLY at the entry minute.
TODAY (15 Dec 2026): the research data (run_batch88.load) is checked for 15 Dec first. If it is not there, the
  latest Yahoo 1-minute file already cached for batch 125 (scratchpad/b125/qqq_yahoo_1m_5d.json; $B126_TODAY
  overrides; no new download) is used, loaded as batch 116 / 125 (regular session, bars with a missing value
  skipped, the last bar dropped, missing minutes filled flat; history = the 80 research sessions before the first
  Yahoo day, then the Yahoo days), and the report says plainly how far that file reaches. Printed per variant (all
  ten, the XONLY ones first): every signal (entry minute, side, entry open, stop, XONLY read, the move after it)
  and the line alone on the day, ungated (trades, exits, P&L; an open trade marked at the last bar).
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch126.py > trader/research/batch126_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import os
import re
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
SEED = 126
MODE = "P400"
JB1 = b120.JB1
hm = b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b125", "qqq_yahoo_1m_5d.json")
B116_OUT = os.path.join(b123.REPO, "trader", "research", "batch116_out.txt")

CID = "r-qqq-bounce"
NBB, KSD = 20, 2.0
PAD = 0.02
MIN_PCT, MAX_PCT = 0.05, 0.25

# name: (pattern "R2" / "R3" / "TOUCH", exit "KEEP" / "MID" / "OPP", condition "chop" (XONLY) / "all")
VARIANTS = [
    ("R2-KEEP-XONLY", "R2", "KEEP", "chop"),
    ("R2-MID-XONLY", "R2", "MID", "chop"),
    ("R2-OPP-XONLY", "R2", "OPP", "chop"),
    ("R3-KEEP-XONLY", "R3", "KEEP", "chop"),
    ("R3-MID-XONLY", "R3", "MID", "chop"),
    ("R3-OPP-XONLY", "R3", "OPP", "chop"),
    ("TOUCH-MID-XONLY", "TOUCH", "MID", "chop"),
    ("TOUCH-OPP-XONLY", "TOUCH", "OPP", "chop"),
    ("R2-MID-ANY", "R2", "MID", "all"),
    ("R3-MID-ANY", "R3", "MID", "all"),
]


def card(v):
    name, pat, ex, cond = v
    return {"cid": CID, "name": name, "kind": "enter" if ex == "KEEP" else "want",
            "src": "bo_%s_%s_%s" % (pat, ex, cond), "stop": ("index",), "sym": "QQQ", "chopline": True}


def bo_stop(side, P, extreme):
    raw = extreme - side * PAD
    dist = side * (P - raw)
    dist = min(max(dist, P * MIN_PCT / 100.0), P * MAX_PCT / 100.0)
    return P - side * dist


# ---------------------------------------------------------------- bands and signals

def prep(D, st):
    """D['bb'] {index: (upper, middle, lower)} for BB20 / 2, carried across days; D['idx'] today's indices."""
    B = D["B"]
    idx = [i for i, b in enumerate(B) if b is not None and 570 <= b["m"] < 960]
    hc = st.get("c", [])
    cl = hc + [B[i]["c"] for i in idx]
    D["bb"] = {}
    if len(cl) >= NBB:
        u, m, lo = b123.bb(cl, NBB)
        off = len(hc) - (NBB - 1)
        for p, i in enumerate(idx):
            q = p + off
            if q >= 0:
                D["bb"][i] = (u[q], m[q], lo[q])
    st["c"] = cl[-(NBB - 1):]
    D["idx"] = idx


def colour(c):
    return 1 if c["c"] > c["o"] else (-1 if c["c"] < c["o"] else 0)


def run_signals(D, R, side):
    """[(k, side, extreme)] for the RUN rule: a run of the opposite colour, then the bounce candle k."""
    B, bb, idx = D["B"], D["bb"], D["idx"]
    col = [colour(B[i]) for i in idx]
    runcol = -side
    out = []
    p, N = 0, len(idx)
    while p < N:
        if col[p] != runcol:
            p += 1
            continue
        q = p
        while q + 1 < N and col[q + 1] == runcol:
            q += 1
        if q - p + 1 >= R:
            run = idx[p:q + 1]
            if side > 0:
                ext = min(B[i]["l"] for i in run)
                hit = any(B[i]["l"] == ext and i in bb and B[i]["l"] <= bb[i][2] + 1e-12 for i in run)
            else:
                ext = max(B[i]["h"] for i in run)
                hit = any(B[i]["h"] == ext and i in bb and B[i]["h"] >= bb[i][0] - 1e-12 for i in run)
            if hit:
                r = q + 1
                while r < N and col[r] == 0:
                    r += 1
                if r < N and col[r] == side:
                    k, kp = idx[r], idx[r - 1]
                    if (side > 0 and B[k]["c"] > B[kp]["h"]) or (side < 0 and B[k]["c"] < B[kp]["l"]):
                        out.append((k, side, ext))
        p = q + 1
    return out


def touch_signals(D, side):
    B, bb, idx = D["B"], D["bb"], D["idx"]
    out = []
    for p in range(1, len(idx)):
        k, kp = idx[p], idx[p - 1]
        if k not in bb or kp not in bb:
            continue
        c, cp = B[k], B[kp]
        if side > 0:
            if cp["l"] <= bb[kp][2] + 1e-12 and colour(c) == 1 and c["c"] > bb[k][2]:
                out.append((k, 1, min(cp["l"], c["l"])))
        else:
            if cp["h"] >= bb[kp][0] - 1e-12 and colour(c) == -1 and c["c"] < bb[k][0]:
                out.append((k, -1, max(cp["h"], c["h"])))
    return out


def past_line(D, k, side, ex):
    """True when the bounce candle's close is already at or past the exit line (MID / OPP skip)."""
    u, m, lo = D["bb"][k]
    c = D["B"][k]["c"]
    if ex == "MID":
        return c >= m if side > 0 else c <= m
    if ex == "OPP":
        return c >= u if side > 0 else c <= lo
    return False


def chk_dict(D, ex):
    """The engine's check dict for the "want" kind: {index: wanted side}; a long exits when the value is not +1,
    a short when it is not -1, read from the close of the bar before the exit open."""
    out = {}
    for i in D["idx"]:
        x = D["bb"].get(i)
        if x is None:
            continue
        u, m, lo = x
        c = D["B"][i]["c"]
        if ex == "MID":
            out[i] = -1 if c > m else (1 if c < m else 0)
        else:
            up, dn = c >= u, c <= lo
            if up and dn:
                out[i] = 0
            elif up:
                out[i] = -1
            elif dn:
                out[i] = 1
    return out


def events(D):
    sigs = {}
    for pat in ("R2", "R3", "TOUCH"):
        if pat == "TOUCH":
            xs = touch_signals(D, 1) + touch_signals(D, -1)
        else:
            R = int(pat[1:])
            xs = run_signals(D, R, 1) + run_signals(D, R, -1)
        sigs[pat] = sorted(xs)
    chks = {"MID": chk_dict(D, "MID"), "OPP": chk_dict(D, "OPP")}
    for v in VARIANTS:
        _n, pat, ex, cond = v
        c = card(v)
        ev = []
        for k, side, ext in sigs[pat]:
            if k not in D["bb"]:
                continue
            me = b123.entry_ok(D, k)
            if me is None or not b123.cond_ok(D, me, cond):
                continue
            if past_line(D, k, side, ex):
                continue
            ev.append((k, side, bo_stop(side, D["B"][k + 1]["o"], ext)))
        D["ev"][c["src"]] = ev
        if ex != "KEEP":
            D["chk"][c["src"]] = chks[ex]


def all_events(DAYS):
    st = {}
    for D in DAYS:
        prep(D, st)
        events(D)


def xonly_at(D, e):
    return bool(D["chop"]["XONLY"][D["B"][e]["m"] - 570])


def ref_b116():
    try:
        for ln in open(B116_OUT):
            if ln.startswith("CBJB-XONLY "):
                x = re.split(r"\s+", ln.strip())
                return int(x[2]), float(x[4]), float(x[5])
    except OSError:
        return None
    return None


# ---------------------------------------------------------------- today

def today_report(days):
    print("15 DEC 2026")
    if TODAY in days:
        print("   the research data has 15 Dec (not expected); this report still uses the Yahoo file below")
    else:
        print("   15 Dec is NOT in the cached research data (it ends %s)." % max(days))
    path = os.environ.get("B126_TODAY") or TODAY_FILE
    print("   Using the Yahoo 1-minute file already cached for batch 125 (no new download): %s" % path)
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
        Ds.append(D)
    all_events(Ds)
    D = next(x for x in Ds if x["d"] == TODAY)
    bars = D["B"]
    print("   %s: %d bars, last closed bar %s (close %.2f); the day is %s. PARTIAL DAY: nothing after %s is seen." % (
        TODAY, len(bars), hm(bars[-1]["m"]), bars[-1]["c"], "over" if not D["replay"] else "NOT over",
        hm(bars[-1]["m"])))
    print("   CHOP XONLY on: %s" % b116.intervals(D["chop"]["XONLY"]))
    ung = lambda *a: True
    for v in VARIANTS:
        c = card(v)
        ev = D["ev"][c["src"]]
        log = []
        rows = sim([c], ung, [D], MODE, log)
        taken = {x["e"] for x in log}
        print("   %s: %d signals; the line alone on the day %d trades, $%+.0f" % (
            c["name"], len(ev), len(rows), sum(x[3] for x in rows)))
        for k, side, stop in ev:
            e = k + 1
            P = bars[e]["o"]
            a = b123.move_after(D, e, side)
            u, m, lo = D["bb"][k]
            print("      %s %s @%.2f stop %.2f | bounce candle o %.2f c %.2f | bands %.2f / %.2f / %.2f | XONLY %s |"
                  " +15m %s +30m %s%s" % (
                      hm(bars[e]["m"]), "L" if side > 0 else "S", P, stop, bars[k]["o"], bars[k]["c"], lo, m, u,
                      "Y" if xonly_at(D, e) else "-",
                      "%+.2f" % a[0] if a[0] is not None else "n/a", "%+.2f" % a[1] if a[1] is not None else "n/a",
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
    b116.prep_chop(days, DAYS, trend)
    all_events(DAYS)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    print("Batch 126: bounce at the bottom / top of the run (Jose), new line r-qqq-bounce, vs NEWBASE (JB-1 off in "
          "chop).")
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
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    nb = sim(base_cards, ngate, DAYS, MODE)
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    r16 = ref_b116()
    nsame = r16 is not None and len(nb) == r16[0] and abs(ntot - r16[1]) <= 1 and abs(ndd - r16[2]) <= 1
    print("NEWBASE vs batch 116 CBJB-XONLY %s: NEWBASE %d trades, $%+.0f, maxDD %.0f -> %s" % (
        r16, len(nb), ntot, ndd, "same" if nsame else "differs (reported; NEWBASE as defined stays the comparison)"))
    print()
    sys.stdout.flush()
    cg = b120.chopline_gate(ngate)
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
    np_ = b112.per(nb)
    nbd = b108.daily(nb, dates)
    print("DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("BASE", base)[2] + " ref   |")
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    passing = []
    for name in names:
        rows = res[name]
        p, ddv, head = b123.row(name, rows)
        ok = all(p[i] > np_[i] for i in range(3)) and ddv <= ndd
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    diff = nbd - b108.daily(base, dates)
    print("   information: NEWBASE vs BASE: dev %+.0f check %+.0f hold %+.0f | total %+.0f | maxDD %+.0f | boot %.3f"
          " b-hold %.3f" % (np_[0] - bp[0], np_[1] - bp[1], np_[2] - bp[2], ntot - tot, ndd - dd,
                            b108.boot_share(diff, rng), b108.boot_share(diff[hmask], rng)))
    print()
    print("DIFFERENCE vs NEWBASE per period ($ dev / check / hold), total, maxDD; and total vs BASE")
    for name in names:
        rows = res[name]
        p = b112.per(rows)
        t = sum(r[3] for r in rows)
        print("   %-22s %+8.0f %+8.0f %+8.0f | total %+8.0f | maxDD %+6.0f | vs BASE total %+8.0f" % (
            name, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], t - ntot,
            b108d.maxdd([r[3] for r in rows]) - ndd, t - tot))
    print()
    print("THE LINE'S OWN TRADES inside the desk, and the move after entry (QQQ points, trade direction)")
    for name in names:
        fr = [r for r in res[name] if r[6] == CID]
        print("   %-22s %s" % (name, b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-22s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-22s exits: %s | other lines vs NEWBASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in res[name] if r[6] != CID) - ntot))
        print("   %-22s move after: %s" % ("", b123.avg_moves([(Dmap[r[0]], r[4][2], r[2]) for r in fr])))
    print()
    print("ANY variants: the line's trades with XONLY on vs off at the entry minute")
    for name in ("R2-MID-ANY", "R3-MID-ANY"):
        fr = [r for r in res[name] if r[6] == CID]
        on = [r for r in fr if xonly_at(Dmap[r[0]], r[4][2])]
        off = [r for r in fr if not xonly_at(Dmap[r[0]], r[4][2])]
        print("   %-12s XONLY on  %s" % (name, b112.line_stats(on)))
        print("   %-12s XONLY off %s" % (name, b112.line_stats(off)))
    print()
    best = max(names, key=lambda nm: sum(r[3] for r in res[nm]))
    print("BEST VARIANT by desk total: %s. Year by year (line's own trades; desk difference vs NEWBASE)" % best)
    rows = res[best]
    fr = [r for r in rows if r[6] == CID]
    for y in sorted({d.year for d in dates}):
        ly = [r for r in fr if r[0].year == y]
        dy = sum(r[3] for r in rows if r[0].year == y) - sum(r[3] for r in nb if r[0].year == y)
        print("   %d  line trades %5d | won %5.1f%% | line $%+8.0f | desk vs NEWBASE $%+8.0f" % (
            y, len(ly), b120.won(ly), sum(r[3] for r in ly), dy))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days)


if __name__ == "__main__":
    main()
