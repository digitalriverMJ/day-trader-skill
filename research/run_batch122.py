"""Batch 122: RECOUP THE DAY'S LOSS (Jose).
Jose, Tue 15 Dec 2026 about 13:40 ET, after a line sold at the bottom of a move: "When we're losing money, the main
goal is to recoup the money ... if we're down on our money and we've got a position where we can recoup, say, 50%
of our losses, that's when we take the money."
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, jb1_bb.py, a card
file or a trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS, BOOTSTRAP: batch 120's (run_batch120.py, which builds on batches 119 and 115). Engine =
batch 108's sim_desk with batch 120's one change (a line may carry its own take; no live line does) plus the recoup
take below, built from batch 108's source by exact text replacements (sim_desk122). P400 exit as live: each line its
own take at +$400 open profit; the keeper arm at +$200, lock +$100, then trail 0.5%; $100 risk at the line's own
stop, shares = floor(100 / |entry - stop|), stop rounded to the cent toward the entry; 1 cent a share a side; flat
at the open of the 15:54 minute; the $750 daily loss limit on new entries, shared by every line. Data:
run_batch88.load (RESEARCH_DATA, as batches 88-121, cached, no new download), trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

BASE = batch 120's BASE exactly: batch 108's ten lines with no daily trade limits (batch 119's no_limit) + JB-1 v6
(batch 109's signals, no daily cap, filter F2), P400, gated by batch 115's live_gate (desk.card_filter as live, F2
against the side blocks a new entry on every line, DAY on every line, OPEN before 10:30).
CHECKS (printed first): ENGINE CHECK, sim_desk122 with no recoup rule must give the same trades as batch 120's
sim_desk120 on BASE; REPRODUCTION CHECK, BASE must equal batch 120's BASE row (trades, total within $1, max drawdown
within $1, read from trader/research/batch120_out.txt). If either fails, the script prints FAILED CHECK and stops;
no variant is run.

THE RECOUP TAKE. Day realised P&L = the sum of the P&L (after costs) of every trade closed so far that day, all
lines. At each 1-minute bar j, L = minus the day realised P&L as it stands after the bar's open actions (stops,
takes and flats filled at the open of bar j, and entries at that open) and before anything inside bar j; n = the
number of losing trades (P&L < 0) closed that day by the same point. When L > 0 (the day is down) and the variant
is active, the recoup level R = f(L, n). Inside bar j, after the stop checks (as the engine does stops before
takes) and before the +$400 take: every open line whose open profit touches R closes at R exactly. Open profit and
the touch are read as the engine's take: the recoup price is entry + side x R / shares, touched when the bar's high
(long) or low (short) reaches it, filled at that price (also when the bar opened beyond it), costs as any exit.
Every line uses the same L and n for the whole bar (a recoup close inside bar j changes L from bar j + 1). When R
is at or above the line's take (+$400) the take handles it and no recoup applies. It applies from the entry bar on.
When the day realised P&L is zero or positive there is no recoup take. Everything else as live: keeper lock and
trail, +$400 take, stops, the $750 limit (on the realised P&L, recoup closes included), 15:54 flat, re-entry after
an exit as every desk line.
VARIANTS:
  RC50         R = 0.5 x L.
  RC100        R = 1.0 x L (back to breakeven on the day).
  RC50-MIN100  R = max(0.5 x L, $100).
  RC50-MAX200  R = min(0.5 x L, $200), with a floor of $50: max(min(0.5 x L, 200), 50).
  RC50-LOSS2   RC50, active only when n >= 2 (two or more losing trades closed that day).

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats BASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  BASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs
  BASE, blocks of 20 trade days, 1,000 draws, seed 122; share of draws ahead, full sample and hold-out; a pass under
  0.90 full sample is flagged "could be luck".
REPORTED per variant: trades, won %, desk total, max drawdown, dev / check / hold-out and each vs BASE, bootstrap,
  PASS / fail; the trades the recoup take closed (count, total $, won %, per period); what those same trades (same
  line, day, entry bar and side) made in BASE (how many are found there, their BASE total and BASE exits); the
  exit mix of the whole desk.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch122.py > trader/research/batch122_out.txt

AMENDMENTS: none.
"""
import inspect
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
PERIODS = b108.PERIODS
SEED = 122
MODE = "P400"
JB1 = b120.JB1
REPO = os.path.dirname(HERE)
B120_OUT = os.path.join(REPO, "trader", "research", "batch120_out.txt")


# ---------------------------------------------------------------- the engine

REPL = [
    ("def sim_desk(cards, gate, DAYS, mode, log=None):",
     "def sim_desk122(cards, gate, DAYS, mode, log=None, recoup=None):"),
    ('tk = None if M["take"] is None else P + side * M["take"] / q',
     'tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q'),
    ("        realised = 0.0\n        j = 0\n",
     "        realised = 0.0\n        day = {\"lost\": 0}\n        snap = (0.0, 0)\n        j = 0\n"),
    ('            if tot < 0:\n                l["losers"] += 1\n',
     '            if tot < 0:\n                l["losers"] += 1\n                day["lost"] += 1\n'),
    ("            # in the minute\n",
     "            snap = (realised, day[\"lost\"])\n            # in the minute\n"),
    ("            if take_fn:\n                take_fn(j, False)\n",
     "            if recoup is not None and snap[0] < -1e-9:\n"
     "                R = recoup(-snap[0], snap[1])\n"
     "                for l in L:\n"
     "                    if R is None or not l[\"pos\"]:\n"
     "                        continue\n"
     "                    b = l[\"B\"][j]\n"
     "                    if b is None:\n"
     "                        continue\n"
     "                    tkv = l[\"c\"].get(\"take\", M[\"take\"])\n"
     "                    if tkv is not None and R >= tkv - 1e-9:\n"
     "                        continue\n"
     "                    s = l[\"side\"]\n"
     "                    t = l[\"P\"] + s * R / l[\"q\"]\n"
     "                    if (s > 0 and b[\"h\"] >= t) or (s < 0 and b[\"l\"] <= t):\n"
     "                        close(l, j, t, \"recoup\")\n"
     "            if take_fn:\n                take_fn(j, False)\n"),
]


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    for old, new in REPL:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    ns = dict(vars(b108))
    exec(compile(src, "<sim_desk122>", "exec"), ns)
    return ns["sim_desk122"]


sim_desk122 = _build_engine()

VARIANTS = [
    ("RC50", lambda L, n: 0.5 * L),
    ("RC100", lambda L, n: 1.0 * L),
    ("RC50-MIN100", lambda L, n: max(0.5 * L, 100.0)),
    ("RC50-MAX200", lambda L, n: max(min(0.5 * L, 200.0), 50.0)),
    ("RC50-LOSS2", lambda L, n: 0.5 * L if n >= 2 else None),
]


# ---------------------------------------------------------------- helpers

def won(rows):
    return 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)


def row_line(name, rows):
    p = b112.per(rows)
    dd = b108d.maxdd([r[3] for r in rows])
    return p, dd, "%-12s %6d %6.1f %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f |" % (
        name, len(rows), won(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2])


def ref_b120():
    """(n, total, maxDD) of batch 120's BASE row, or None."""
    try:
        for ln in open(B120_OUT):
            if ln.startswith("BASE "):
                x = re.split(r"\s+", ln.strip())
                return int(x[1]), float(x[3]), float(x[4])
    except OSError:
        return None
    return None


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    for D in DAYS:
        b109.jb_events(D)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    print("Batch 122: recoup the day's loss (Jose). Live desk, gate as live, P400, $750.")
    print("Trade days %d (%s..%s). Rules committed before the run." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    base = sim_desk122(base_cards, gate, DAYS, MODE)
    ref = b120.sim_desk120(base_cards, gate, DAYS, MODE)
    norm = lambda rs: sorted((r[0], r[1], r[2], round(r[3], 6), r[5]) for r in rs)
    a, b = norm(base), norm(ref)
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    print("ENGINE CHECK: sim_desk122 (no recoup) vs batch 120 sim_desk120 on BASE: %d vs %d trades, %d differ%s" % (
        len(a), len(b), nd, "" if nd == 0 else " (FAILED CHECK)"))
    r120 = ref_b120()
    tot, dd = sum(r[3] for r in base), b108d.maxdd([r[3] for r in base])
    same = r120 is not None and r120[0] == len(base) and abs(r120[1] - tot) <= 1 and abs(r120[2] - dd) <= 1
    print("REPRODUCTION CHECK vs batch 120 BASE %s: BASE %d trades, $%+.0f, maxDD %.0f -> %s" % (
        r120, len(base), tot, dd, "same" if same else "FAILED CHECK"))
    if not same or nd:
        print("STOP: BASE does not reproduce; no variant run.")
        return
    print()
    sys.stdout.flush()
    res = {"BASE": base}
    for name, f in VARIANTS:
        res[name] = sim_desk122(base_cards, gate, DAYS, MODE, recoup=f)
        print("   ran %s" % name)
        sys.stdout.flush()
    print()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    bp = b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    bd = b108.daily(base, dates)
    order = [v[0] for v in VARIANTS]
    print("DESK RESULTS vs BASE (pass = beats BASE in dev, check and hold AND maxDD <= BASE's)")
    print("%-12s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(row_line("BASE", base)[2] + " base  |")
    passing = []
    for name in order:
        rows = res[name]
        p, dd, head = row_line(name, rows)
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs BASE per period ($ total / dev / check / hold), and maxDD")
    for name in order:
        rows = res[name]
        p = b112.per(rows)
        print("   %-12s %+8.0f | %+8.0f %+8.0f %+8.0f | maxDD %+6.0f" % (
            name, sum(r[3] for r in rows) - sum(r[3] for r in base), p[0] - bp[0], p[1] - bp[1], p[2] - bp[2],
            b108d.maxdd([r[3] for r in rows]) - bdd))
    print()
    bkey = {r[4]: r for r in base}
    print("TRADES THE RECOUP TAKE CLOSED, and the same trades (line, day, entry bar, side) in BASE")
    for name in order:
        rc = [r for r in res[name] if r[5] == "recoup"]
        found = [bkey[r[4]] for r in rc if r[4] in bkey]
        print("   %-12s recoup %s" % (name, b112.line_stats(rc)))
        print("   %-12s in BASE found %d of %d | %s" % ("", len(found), len(rc), b112.line_stats(found)))
        print("   %-12s BASE exits of those: %s | recoup minus BASE on the found ones $%+.0f" % (
            "", b119.exits(found),
            sum(r[3] for r in rc if r[4] in bkey) - sum(r[3] for r in found)))
    print()
    print("EXIT MIX of the whole desk")
    for name in ["BASE"] + order:
        print("   %-12s %s" % (name, b119.exits(res[name])))
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")


if __name__ == "__main__":
    main()
