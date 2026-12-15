"""Batch 131: DRAWDOWN CONTROL ON THE F1 DIP LINE (batch 128's lead P4-F1-ANY), FOR JOSE'S BOUNCE PROGRAMME.
Jose, Tue 15 Dec 2026: build a line that catches the bounces, research it back to 2016. Batch 128 (run_batch128.py,
output trader/research/batch128_out.txt, outside git) found one lead: P4-F1-ANY, batch 103's F1 rule used as an
entry (buy the first dip of the day while the 5-minute EMA20 slope is steep up and the last 20 one-minute candles lean
red; short the mirror), traded every day, keeper exit. It beat NEWBASE in dev, check and hold-out with a high
bootstrap share, but FAILED the frozen pass rule on full-sample max drawdown alone, and its hold-out was weak (longs
almost flat there). This batch asks one question: can a SIMPLE, pre-registered risk control bring that line inside
the drawdown rule, with no parameter search. Card id r-qqq-f1dip131.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, research/jb1_bb.py, a
card file or a scheduled task. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE
FIRST RUN. Any later change is added below as a labelled AMENDMENT, committed before the re-run.

MULTIPLE TESTING: about 44 variants were tried in the bounce programme before this batch (batches 126, 127, 128 and
earlier bounce tests). These 8 raise the count to about 52. A single pass among about 52 tries is expected by luck
alone now and then; a pass here is taken seriously only with a full-sample bootstrap share well above 0.99
(Bonferroni-style: 0.05 / 52 is about 0.001, so about 0.999), and the output says so.

ENGINE, DATA, DESK, PERIODS: batch 128's (run_batch128.py, imported; it imports batch 126's chain). Engine = batch
108's sim_desk with batch 120's per-line take and batch 128's additions (tmax, maxtr, stop entry; only maxtr is used
here), rebuilt here with TWO MORE additions that act only on cards carrying the new keys (NEWBASE cards and F1-REPRO
carry none, and the two reproduction checks prove the engine is unchanged for them):
  risk      shares = floor(risk / |entry - stop|) instead of floor(100 / |entry - stop|) (no trade when under 1).
            Only the share count changes; the keeper's dollar thresholds stay (arm at +$200 open profit, lock +$100,
            trail 0.5%, take +$400 per line), so with half the shares they sit twice as far away in price. The desk's
            $750 daily limit check is unchanged: a new entry of any line needs realised desk loss + $100 <= $750
            (MAJOR_RULE.md 7: count $100 for each new entry).
  linecap   the line takes no new entry once its own realised P&L that day (sum of its closed trades, after costs)
            is at or below -linecap.
  (existing) losers  the line takes no new entry once it has had that many losing trades (net $ < 0) that day.
Data: run_batch88.load (cached RESEARCH_DATA, no new download), trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

COMPARISON DESK: NEWBASE = batch 126 / 128's NEWBASE (batch 120's BASE: batch 108's ten lines with no daily trade
limits + JB-1 v6, P400, batch 115's live_gate; JB-1 takes no new entry while the XONLY CHOP read is on).
REPRODUCTION CHECKS (printed first; if either fails the script prints FAILED CHECK and stops):
  (a) NEWBASE with this engine must give batch 128's NEWBASE row (trades equal; total, max drawdown, dev, check and
      hold-out each within $1), read from trader/research/batch128_out.txt. Checked before any variant runs.
  (b) F1-REPRO (variant 1) must give batch 128's P4-F1-ANY desk row the same way. Checked right after variant 1 runs;
      if it fails, no other variant runs.

THE F1 SIGNAL (unchanged from batch 128's P4-F1-ANY; run_batch128.f1_signals(D, "all") is called, not copied): at each
5-minute bar's last 1-minute bar k, slope = (EMA20 now - EMA20 three 5-minute bars earlier) / ATR14 on the continuous
5-minute series; candles20 = green minus red count of today's last 20 one-minute candles. Long when slope >= +0.5469
and candles20 <= -2; short when slope <= -0.5469 and candles20 >= +2. The FIRST such bar per day per side whose entry
minute (k + 1) is in 10:30..15:29 is the signal; entry at the open of minute k + 1. Stop: lowest low of today's
5-minute bars p-5..p minus 0.05 (short: highest high plus 0.05), distance floored at 0.20% and capped at 0.50% of the
entry. Exit: the live keeper (P400) and the 15:54 flat. At most 2 entries a day (maxtr 2; one signal per side), one
position at a time, every day (no chop condition), not gated by Rule One (batch 120's chopline_gate), the desk's $750
daily limit applies.

VARIANTS (exactly these eight; everything not named is F1-REPRO's):
   1. F1-REPRO            batch 128's P4-F1-ANY exactly ($100 risk).
   2. F1-HALF             risk $50 a trade (shares = floor(50 / stop distance)); keeper thresholds unchanged in $.
   3. F1-LONG             longs only (the short signals are dropped).
   4. F1-LONG-HALF        longs only and $50 risk.
   5. F1-1LOSS            no new F1 entry after the line's first losing trade of the day (losers 1).
   6. F1-LINECAP          the line's own daily loss limit $150 (linecap 150), inside the desk's $750.
   7. F1-NOLATE           entry minute 10:30..14:29 only (signals whose entry minute is 14:30 or later are dropped;
                          because the signal is the first hit per side in time order, this equals F1 with a
                          10:30..14:29 window).
   8. F1-HALF-LONG-1LOSS  variants 2, 3 and 5 together.

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats NEWBASE's in EACH of dev, check and
  hold-out AND its full-sample max drawdown (desk trades in entry order, run_batch108d.maxdd) is at most NEWBASE's.
LUCK CONTROL (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs NEWBASE,
  blocks of 20 trade days, 1,000 draws, seed 131, one generator drawn in variant order (full then hold per variant);
  share of draws ahead, full sample and hold-out. A pass under 0.90 is flagged "could be luck"; any pass also gets the
  multiple-testing caution above.
REPORTED, in this order: (1) reproduction checks; (2) signals per variant; (3) desk table: trades, won %, total, max
  drawdown, dev / check / hold, PASS / fail, bootstrap full / hold; (4) per variant: the line's trades, won %, line $
  (longs / shorts), exits, the other lines' change, desk $, max drawdown with its peak date and trough date, dev /
  check / hold difference vs NEWBASE; (5) year by year for every passing variant (or the best by desk total when
  none passes): line trades, won %, line $ (longs / shorts), desk difference vs NEWBASE; (6) WORST DRAWDOWN anatomy:
  NEWBASE's worst stretch (peak to trough, in entry order) with each line's $ in it; for each variant its own worst
  stretch with each line's $ in it (the F1 line included) and NEWBASE's $ over the same dates; (7) verdict with the
  multiple-testing count.
CODE CHECK BEFORE THE FIRST RUN: B131_SMOKE=1 runs the signal code on 2016-04..2016-09 and prints signal counts, and
  runs each variant's line alone (ungated) on those days printing only trade counts, exits and engine checks (shorts
  in the longs-only variants, entries at or after 14:30 in F1-NOLATE, entries after a losing trade in the 1LOSS
  variants, entries after the line's day loss reached $150 in F1-LINECAP, the share ratio HALF / REPRO); no $ and no
  move is printed. No outcome was looked at.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide, and a new line
  goes to SHADOW first.
Usage: nice -n 10 python3 -I research/run_batch131.py > trader/research/batch131_out.txt

AMENDMENTS: none.
"""
import datetime as dt
import inspect
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch128 as b128  # noqa: E402

b126 = b128.b126
b123, b120 = b128.b123, b128.b120
b119, b116, b115, b112 = b128.b119, b128.b116, b128.b115, b128.b112
b108, b108d, b109 = b128.b108, b128.b108d, b128.b109
b107, b105, b106, b95, b88 = b128.b107, b128.b105, b128.b106, b128.b95, b128.b88
PERIODS = b108.PERIODS
SEED = 131
MODE = "P400"
JB1 = b128.JB1
hm = b107.hm
B128_OUT = os.path.join(b123.REPO, "trader", "research", "batch128_out.txt")

CID = "r-qqq-f1dip131"
NOLATE_M = 870  # 14:30
PROGRAMME_BEFORE = 44

# name: options
VARIANTS = [
    ("F1-REPRO", {}),
    ("F1-HALF", {"risk": 50.0}),
    ("F1-LONG", {"long": True}),
    ("F1-LONG-HALF", {"long": True, "risk": 50.0}),
    ("F1-1LOSS", {"losers": 1}),
    ("F1-LINECAP", {"linecap": 150.0}),
    ("F1-NOLATE", {"nolate": True}),
    ("F1-HALF-LONG-1LOSS", {"risk": 50.0, "long": True, "losers": 1}),
]


def card(v):
    name, opt = v
    c = {"cid": CID, "name": name, "kind": "enter", "src": "b131_" + name, "stop": ("index",), "sym": "QQQ",
         "chopline": True, "maxtr": b128.MAXTR}
    for k in ("risk", "losers", "linecap"):
        if k in opt:
            c[k] = opt[k]
    return c


# ---------------------------------------------------------------- the engine

def entry_px131(card_, D, e, side):
    """batch 128's entry_px128; a card with 'risk' sizes shares on that risk instead of $100."""
    px = b128.entry_px128(card_, D, e, side)
    if px is None or card_.get("risk") is None:
        return px
    Bx, P, S, _q = px
    q = int(math.floor(card_["risk"] / abs(P - S) + 1e-9))
    if q < 1:
        return None
    return Bx, P, S, q


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    reps = [
        # batch 128's three replacements (per-line take, tmax, maxtr), unchanged
        ('tk = None if M["take"] is None else P + side * M["take"] / q',
         'tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q'),
        ('                if l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:\n',
         '                if l["c"].get("tmax") and b["m"] - l["B"][l["e"]]["m"] >= l["c"]["tmax"]:\n'
         '                    close(l, j, b["o"], "time")\n'
         '                elif l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:\n'),
        ('            c = l["c"]\n            if c.get("losers") and l["losers"] >= c["losers"]:\n',
         '            c = l["c"]\n            if c.get("maxtr") and l["ntr"] >= c["maxtr"]:\n                return\n'
         '            if c.get("linecap") is not None and -l["lreal"] >= c["linecap"] - 1e-9:\n'
         '                return\n'
         '            if c.get("losers") and l["losers"] >= c["losers"]:\n'),
        # batch 131: the line's own realised P&L for the day
        ('"losers": 0, "blocked": set()', '"losers": 0, "lreal": 0.0, "blocked": set()'),
        ('            if tot < 0:\n                l["losers"] += 1\n',
         '            l["lreal"] += tot\n            if tot < 0:\n                l["losers"] += 1\n'),
    ]
    for old, new in reps:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk131(")
    ns = dict(vars(b108))
    ns["entry_px"] = entry_px131
    exec(compile(src, "<sim_desk131>", "exec"), ns)
    return ns["sim_desk131"]


sim = _build_engine()


# ---------------------------------------------------------------- signals

def events131(D):
    sg = b128.f1_signals(D, "all")
    B = D["B"]
    D["s131"] = {}
    for v in VARIANTS:
        name, opt = v
        keep = []
        for s in sg:
            if opt.get("long") and s["side"] < 0:
                continue
            if opt.get("nolate") and B[s["e"]]["m"] >= NOLATE_M:
                continue
            keep.append(s)
        D["s131"][name] = keep
        D["ev"][card(v)["src"]] = sorted((s["k"], s["side"], s["stop"]) for s in keep)


def all_events(DAYS, days):
    ctx = b128.day_context(days)
    st = {}
    for D in DAYS:
        b128.prep(D, st, ctx[D["d"]])
        events131(D)
    for D in DAYS:
        for key in ("bb20", "bb100", "c20", "vw", "S5"):
            D.pop(key, None)


# ---------------------------------------------------------------- reporting helpers

def ref_row(name):
    """(n, total, maxDD, dev, check, hold) of the row `name` in batch 128's desk table."""
    try:
        for ln in open(B128_OUT):
            if ln.startswith(name + " "):
                x = re.split(r"\s+", ln.strip())
                if not x[1].isdigit():
                    continue
                return int(x[1]), float(x[3]), float(x[4]), float(x[6]), float(x[7]), float(x[8])
    except OSError:
        return None
    return None


def same_as(ref, rows):
    tot, dd, p = sum(r[3] for r in rows), b108d.maxdd([r[3] for r in rows]), b112.per(rows)
    ok = (ref is not None and len(rows) == ref[0] and abs(tot - ref[1]) <= 1 and abs(dd - ref[2]) <= 1
          and all(abs(p[i] - ref[3 + i]) <= 1 for i in range(3)))
    return ok, "%d trades, $%+.0f, maxDD %.0f, dev %+.0f check %+.0f hold %+.0f" % (
        len(rows), tot, dd, p[0], p[1], p[2])


def dd_info(rows):
    """(maxDD, peak index or -1, trough index) over rows in entry order (run_batch108d.maxdd's walk)."""
    peak = cum = dd = 0.0
    ip, best = -1, (0.0, -1, -1)
    for i, r in enumerate(rows):
        cum += r[3]
        if cum > peak:
            peak, ip = cum, i
        if peak - cum > dd:
            dd = peak - cum
            best = (dd, ip, i)
    return best


def stretch(rows):
    dd, ip, it = dd_info(rows)
    if it < 0:
        return dd, None, None, []
    d0 = rows[ip][0] if ip >= 0 else rows[0][0]
    return dd, d0, rows[it][0], rows[ip + 1:it + 1]


def by_line(rows, names):
    agg = {}
    for r in rows:
        k = names.get(r[6], r[6])
        n, s = agg.get(k, (0, 0.0))
        agg[k] = (n + 1, s + r[3])
    return sorted(agg.items(), key=lambda kv: kv[1][1])


def fmt_lines(items):
    return "; ".join("%s %+.0f (%d)" % (k, s, n) for k, (n, s) in items)


# ---------------------------------------------------------------- smoke

def smoke():
    days = b88.load()
    trend = b95.Trend(days)
    DAYS, _cj = b107.build_days(days)
    DAYS = [D for D in DAYS if dt.date(2016, 4, 1) <= D["d"] <= dt.date(2016, 9, 30)]
    b116.prep_chop(days, DAYS, trend)
    all_events(DAYS, days)
    print("SMOKE (code check, counts only, 2016-04..2016-09, %d days)" % len(DAYS))
    for v in VARIANTS:
        sg = [s for D in DAYS for s in D["s131"][v[0]]]
        print("   %-20s signals %5d (longs %d, shorts %d)" % (v[0], len(sg), sum(1 for s in sg if s["side"] > 0),
                                                            sum(1 for s in sg if s["side"] < 0)))
    ung = lambda *a: True
    qs = {}
    for v in VARIANTS:
        c = card(v)
        log = []
        rows = []
        for D in DAYS:
            lg = []
            rows += sim([c], ung, [D], MODE, lg)
            log += [(D, x) for x in lg]
        per_day = {}
        for r in rows:
            per_day[r[0]] = per_day.get(r[0], 0) + 1
        qs[v[0]] = {(D["d"], x["e"]): x["q"] for D, x in log}
        shorts = sum(1 for _D, x in log if x["side"] < 0)
        late = sum(1 for D, x in log if D["B"][x["e"]]["m"] >= NOLATE_M)
        after_loss = after_cap = 0
        byday = {}
        for D, x in log:
            byday.setdefault(D["d"], []).append(x)
        for xs in byday.values():
            xs.sort(key=lambda x: x["e"])
            run = 0.0
            lost = False
            for x in xs:
                if lost:
                    after_loss += 1
                if run <= -150 + 1e-9:
                    after_cap += 1
                run += x["pnl"]
                lost = lost or x["pnl"] < 0
        print("   %-20s alone: trades %d, max a day %d, exits %s | shorts %d | entries at/after 14:30 %d | entries"
              " after a loss %d | entries after line day loss >= 150 %d" % (
                  v[0], len(rows), max(per_day.values()) if per_day else 0, b119.exits(rows), shorts, late,
                  after_loss, after_cap))
    common = [k for k in qs["F1-HALF"] if k in qs["F1-REPRO"]]
    ratios = sorted(qs["F1-HALF"][k] / qs["F1-REPRO"][k] for k in common)
    if ratios:
        print("   share ratio F1-HALF / F1-REPRO on common entries: n %d, min %.3f, median %.3f, max %.3f" % (
            len(ratios), ratios[0], ratios[len(ratios) // 2], ratios[-1]))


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
    all_events(DAYS, days)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    names = {c["cid"]: c.get("name", c["cid"]) for c in base_cards}
    names[CID] = "F1 line"
    print("Batch 131: drawdown control on the F1 dip line (batch 128 P4-F1-ANY), new line %s, vs NEWBASE." % CID)
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    nb = sim(base_cards, ngate, DAYS, MODE)
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    ref = ref_row("NEWBASE")
    ok, txt = same_as(ref, nb)
    print("(1a) REPRODUCTION CHECK vs batch 128 NEWBASE %s: %s -> %s" % (ref, txt, "same" if ok else "FAILED CHECK"))
    if not ok:
        print("STOP: NEWBASE does not reproduce; no variant run.")
        return
    sys.stdout.flush()
    cg = b120.chopline_gate(ngate)
    res = {}
    for i, v in enumerate(VARIANTS):
        res[v[0]] = sim(base_cards + [card(v)], cg, DAYS, MODE)
        print("   ran %s" % v[0])
        sys.stdout.flush()
        if i == 0:
            ref = ref_row("P4-F1-ANY")
            ok, txt = same_as(ref, res[v[0]])
            print("(1b) REPRODUCTION CHECK F1-REPRO vs batch 128 P4-F1-ANY %s: %s -> %s" % (
                ref, txt, "same" if ok else "FAILED CHECK"))
            if not ok:
                print("STOP: F1-REPRO does not reproduce batch 128's P4-F1-ANY; no other variant run.")
                return
    vnames = [v[0] for v in VARIANTS]
    print()
    print("(2) SIGNALS per variant (entry window 10:30..15:29 unless stated, stop rule applied)")
    for nm in vnames:
        sg = [s for D in DAYS for s in D["s131"][nm]]
        print("   %-20s %5d (longs %d, shorts %d)" % (nm, len(sg), sum(1 for s in sg if s["side"] > 0),
                                                     sum(1 for s in sg if s["side"] < 0)))
    print()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    print("(3) DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    passing, boots = [], {}
    for nm in vnames:
        rows = res[nm]
        p, ddv, head = b123.row(nm, rows)
        ok = all(p[i] > np_[i] for i in range(3)) and ddv <= ndd
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        boots[nm] = (bs, bh)
        if ok:
            passing.append(nm)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("(4) PER VARIANT: the line's own trades, desk $, max drawdown and when, difference vs NEWBASE")
    ndd_, nd0, nd1, _nst = stretch(nb)
    print("   NEWBASE: desk $%+.0f | maxDD %.0f (peak %s, trough %s)" % (ntot, ndd_, nd0, nd1))
    for nm in vnames:
        rows = res[nm]
        fr = [r for r in rows if r[6] == CID]
        lg, sh = [r for r in fr if r[2] > 0], [r for r in fr if r[2] < 0]
        p = b112.per(rows)
        dd, d0, d1, _st = stretch(rows)
        print("   %-20s line trades %5d | won %5.1f%% | line $%+8.0f (longs $%+7.0f, shorts $%+7.0f) | exits %s"
              % (nm, len(fr), b120.won(fr), sum(r[3] for r in fr), sum(r[3] for r in lg), sum(r[3] for r in sh),
                 b119.exits(fr)))
        print("   %-20s line dev / check / hold $%+.0f / %+.0f / %+.0f | other lines vs NEWBASE $%+.0f" % (
            "", *b112.per(fr), sum(r[3] for r in rows if r[6] != CID) - ntot))
        print("   %-20s desk $%+8.0f | maxDD %6.0f (peak %s, trough %s; vs NEWBASE %+.0f) | vs NEWBASE dev %+.0f"
              " check %+.0f hold %+.0f | boot %.3f / hold %.3f | %s" % (
                  "", sum(r[3] for r in rows), dd, d0, d1, dd - ndd, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2],
                  boots[nm][0], boots[nm][1], "PASS" if nm in passing else "fail"))
    print()
    years = sorted({d.year for d in dates})
    show = passing if passing else [max(vnames, key=lambda n: sum(r[3] for r in res[n]))]
    print("(5) YEAR BY YEAR for %s (%s)" % (", ".join(show), "passing" if passing else
                                            "none passes: best by desk total"))
    for nm in show:
        rows = res[nm]
        fr = [r for r in rows if r[6] == CID]
        print("   %s" % nm)
        for y in years:
            ly = [r for r in fr if r[0].year == y]
            dy = sum(r[3] for r in rows if r[0].year == y) - sum(r[3] for r in nb if r[0].year == y)
            print("   %d  line trades %5d | won %5.1f%% | line $%+8.0f (longs $%+7.0f, shorts $%+7.0f) | desk vs"
                  " NEWBASE $%+8.0f" % (y, len(ly), b120.won(ly), sum(r[3] for r in ly),
                                        sum(r[3] for r in ly if r[2] > 0), sum(r[3] for r in ly if r[2] < 0), dy))
    print()
    print("(6) WORST DRAWDOWN ANATOMY (peak to trough in entry order; each line's $ in the stretch, (trades))")
    print("   NEWBASE: maxDD %.0f, %s .. %s" % (ndd_, nd0, nd1))
    print("      lines: %s" % fmt_lines(by_line(_nst, names)))
    for nm in vnames:
        dd, d0, d1, st = stretch(res[nm])
        nbs = [r for r in nb if d0 <= r[0] <= d1]
        fl = [r for r in st if r[6] == CID]
        print("   %s: maxDD %.0f, %s .. %s; F1 line in it $%+.0f (%d trades); NEWBASE over the same dates $%+.0f"
              % (nm, dd, d0, d1, sum(r[3] for r in fl), len(fl), sum(r[3] for r in nbs)))
        print("      lines: %s" % fmt_lines(by_line(st, names)))
        nwin = [r for r in res[nm] if nd0 <= r[0] <= nd1]
        print("      over NEWBASE's worst dates (%s .. %s): desk $%+.0f, F1 line $%+.0f" % (
            nd0, nd1, sum(r[3] for r in nwin), sum(r[3] for r in nwin if r[6] == CID)))
    print()
    total_n = PROGRAMME_BEFORE + len(VARIANTS)
    if passing:
        v = "passing: %s" % ", ".join("%s (boot %.3f%s)" % (
            n, boots[n][0], ", could be luck" if boots[n][0] < 0.90 else "") for n in passing)
    else:
        v = "no variant passes"
    print("(7) VERDICT (frozen rule): %s. Nothing is approved by this batch." % v)
    print("   Multiple testing: these %d variants raise the bounce programme to about %d tries. A pass among about %d"
          " tries needs a full-sample bootstrap well above 0.99 (about 0.999, 0.05 / %d) to be taken seriously; a"
          " pass below that is treated as a likely lucky winner." % (len(VARIANTS), total_n, total_n, total_n))


if __name__ == "__main__":
    if os.environ.get("B131_SMOKE"):
        smoke()
    else:
        main()
