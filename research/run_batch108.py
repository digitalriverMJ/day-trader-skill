"""Batch 108: THE KEEPER'S TAKE-PROFIT. Which take level, and counted per line or shared across lines?
Jose, 14 Dec 2026: which take-profit should the keeper use? In the live keeper (trader-desk/trail_watch.py
take_profit, TAKE_USD = 200) the +$200 take is SHARED: once every open major-mode line in the same symbol and
direction adds up to +$200, it closes them all at market. Batch 107 (research/run_batch107.py) wrote an exit walk
that copies the live keeper and found, with no gate, the desk-wide joint run (shared take) far below the same lines
run one at a time (own +$200 take each). This batch tests the exit only, with everything else held as batch 107.
Research only: no orders, no broker calls, nothing here changes trader-desk/, the keeper, a card or a trigger.
THESE RULES, PARAMETERS, PERIODS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

REUSED FROM BATCH 107 (IMPORTED, unchanged): the data and trade days (build_days), the lines and their entry signals
(CARDS, prep_day), entry prices, stops and sizing (entry_px: $100 risk at the card's own stop, cents toward the
entry), costs (1 cent a share a side), the $750 daily loss limit on new entries (today's realised loss on closed
trades + $100 must be <= $750), the 4-loser rule, the WANT lines' signal exits, the 15:54 flatten (Lag-1: its
15:59 market-on-close), the re-entry rules, the gate object (Gates) and the engine check (engine_check).
ENTRY GATE: LIVE (Rule Number One as it runs now, batch 107's "LIVE": run_batch105.live_keep through
run_batch106.decisions). Every variant uses the same gate, so the entries can differ only through the exits
(a line flat earlier may re-enter, and the $750 limit and the 4-loser rule see different realised $).
THE DESK: lines Card 2, Control, Mauricio v1, O1, Card 46C, Card 2 MP QQQ, O1 MP QQQ, Card 2 MP TQQQ, O1 MP TQQQ,
Lag-1 (batch 107's desk-wide set), all together in one account minute by minute, as live.

THE VARIANTS (the exit only; every one keeps the same $100-risk stop leg, the signal exits and the 15:54 flatten):
  S200   shared +$200: the whole trade (every open line in the same symbol and side, summed) reaching +$200 closes
         them all at that price (at the open if the open is beyond it); the per-line arm at +$200 / lock +$100 /
         0.5% trail runs below it. This is batch 107's sim_desk exactly (the keeper as live now).
  P200   +$200 per line: each line's own open P&L reaching +$200 closes that line only.
  P300   +$300 per line (3:1); below it the per-line arm at +$200: stop to the tighter of lock +$100 and 0.5%
         behind the best price.
  P400   +$400 per line; arm / lock / trail below it as P300.
  PNONE  no take: only the arm at +$200 (lock +$100, then the 0.5% trail), the stop, the signal exits and 15:54.
  P200T  at +$200 per line, bank half: floor(shares / 2) shares are sold at the take price (a 1-share line takes
         it all), the line is armed at the same moment, and the rest trails: stop = the tighter of the line's lock
         price (entry +/- $100 / original shares) and 0.5% behind the best price, from the next minute; no further
         take on the rest. Its trade row is the banked half plus the rest.
  Each minute of an open trade (batch 107's order): at the open the 15:54 flatten, a signal exit, an open through
  the stop, then the take at the open (a line entered at this open is not checked at the open); new entries; in
  the minute a low / high through the stop = exit at the stop (the stop is assumed hit first when one minute
  reaches both); then the take at its price; then the best price moves and the arm / trail sets the stop for the
  next minute (arm when the line's own P&L at its best price, on its original shares, is >= +$200).
  EXIT LABELS: take (the take, whole line), half (P200T, banked half, counted apart), trail (a stop exit with the
  stop at or past the lock price, i.e. after the arm), stop (the first stop), flat (15:54), signal (a WANT line's
  check exit), close (Lag-1 market on close), open (marked) (replay only). A trade's label is its last exit.

PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end (run_batch105.PERIODS),
all run once in the same run.
PASS RULE (frozen): a variant PASSES when its total $ is greater than S200's total $ in EACH of dev, check and
hold-out, AND its full-sample max drawdown (cumulative $ of the trades in entry order) is at most 1.25 x S200's.
Among the variants that pass, the one with the highest hold-out total $ is RECOMMENDED. No variant passing = keep
S200 (no change). All variants are reported.
LUCK CONTROL (reported next to the pass rule, not part of it): the day-by-day $ difference variant minus S200 over
every trade day (days without trades count 0), a moving block bootstrap with blocks of 20 consecutive trade days,
1,000 draws (seed 108); printed: the share of draws whose summed difference is > 0 (variant ahead), full sample
(the frozen figure) and, for information, hold-out days only. A passing variant whose full-sample share is under
0.90 is flagged "could be luck" in the verdict (it still passes).
REPORT per variant: n, avg $ a trade, t, total $, max DD, per period n / avg / total, long / short; the share of
trades ending at take / half / trail / stop / flat / signal / close; per line inside the joint run n / avg / total.
CHECKS: batch 107's engine check (Card 2 wants and O1 entries vs the index engine); S200 here vs batch 107's
sim_desk with the LIVE gate: the same trades and $ (a difference is printed as a FAILED CHECK). INFORMATION: the
lines run one at a time with the LIVE gate (batch 107's sim_card, own +$200 take, no $750 limit), pooled.
The V2 no-look-ahead check of batch 107 is not repeated (the LIVE gate does not read V2).
TODAY'S REPLAY (14 Dec 2026): QQQ IEX 1-minute bars scratchpad/b104/qqq_iex_1m_1214.json ($B108_TODAY overrides;
only bars closed by the file time; missing minutes filled flat as batch 107), 11 Dec bars scratchpad/b105/
qqq_1m_1211.json, history from the research data as batch 107. The QQQ desk lines (no TQQQ file; Lag-1 enters at
15:30, after the file) run together for each variant with the LIVE gate; the day is not over, so a trade still
open at the last bar is marked at its close. Printed per variant: each trade (line, entry, shares, stop, exit, why,
$) and the total.
Usage: python3 -I research/run_batch108.py > trader/research/batch108_out.txt

AMENDMENTS: none.
"""
import bisect
import datetime as dt
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch107 as b107  # noqa: E402
import run_batch105 as b105  # noqa: E402
import run_batch106 as b106  # noqa: E402
import run_batch95 as b95  # noqa: E402
import run_batch88 as b88  # noqa: E402

core = b95.core
dix = b88.dix
NY = ZoneInfo("America/New_York")
PERIODS = b105.PERIODS
stats, in_p = b105.stats, b105.in_p
RISK, ARM, LOCK, TRAIL, COST, DAY_LIMIT = b107.RISK, 200.0, b107.LOCK, b107.TRAIL, b107.COST, b107.DAY_LIMIT
cents_stop, entry_px, hm = b107.cents_stop, b107.entry_px, b107.hm
GATE = "LIVE"
MODES = {
    "S200": {"shared": True, "take": 200.0, "half": False},
    "P200": {"shared": False, "take": 200.0, "half": False},
    "P300": {"shared": False, "take": 300.0, "half": False},
    "P400": {"shared": False, "take": 400.0, "half": False},
    "PNONE": {"shared": False, "take": None, "half": False},
    "P200T": {"shared": False, "take": 200.0, "half": True},
}
ORDER = ("S200", "P200", "P300", "P400", "PNONE", "P200T")
TESTED = ORDER[1:]
BLOCK, NBOOT, SEED = 20, 1000, 108
DD_MAX = 1.25
LUCK_FLAG = 0.90
LABELS = ("take", "half", "trail", "stop", "flat", "signal", "close", "open (marked)")
TODAY_FILE = os.path.join(b107.SCRATCH, "b104", "qqq_iex_1m_1214.json")


# ---------------------------------------------------------------- the desk, all lines together

def sim_desk(cards, gate, DAYS, mode, log=None):
    """Joint run with the exit of MODES[mode]. rows: (d, E, side, pnl, key, why, cid, banked_half)."""
    M = MODES[mode]
    rows = []
    for D in DAYS:
        act = [c for c in cards if D["ev"].get(c["src"]) and (c["sym"] != "TQQQ" or D["TQ"] is not None)]
        if not act:
            continue
        n, F = D["n"], D["F"]
        evb = set()
        L = []
        for c in act:
            ent = {}
            for cc, side, istop in D["ev"][c["src"]]:
                k = cc if c["kind"] == "orb" else cc + 1
                ent.setdefault(k, (side, istop))
                evb.add(k)
            L.append({"c": c, "B": D["TQ"] if c["sym"] == "TQQQ" else D["B"], "ent": ent, "pos": 0, "last_exit": -1,
                      "last_why": None, "losers": 0, "blocked": set(), "done": False, "ntr": 0,
                      "chk": D["chk"].get(c["src"]) if c["kind"] == "want" else None})
        evs = sorted(evb)
        realised = 0.0
        j = 0

        def close(l, jj, x, why):
            nonlocal realised
            s = l["side"]
            if why == "stop" and l["armed"] and s * (l["S"] - l["lock"]) >= -1e-9:
                why = "trail"
            p = s * (x - l["P"]) * l["q"] - 2 * COST * l["q"]
            realised += p
            tot = p + l["bank"]
            rows.append((D["d"], l["E"], s, tot, (l["c"]["cid"], D["d"], l["e"], s), why, l["c"]["cid"],
                         l["halfdone"]))
            if log is not None:
                log.append({"name": l["c"]["name"], "e": l["e"], "side": s, "P": l["P"], "S0": l["S0"], "q": l["q0"],
                            "j": jj, "x": x, "why": why, "pnl": tot, "half": l["halfinfo"]})
            if tot < 0:
                l["losers"] += 1
            l["pos"], l["last_exit"], l["last_why"] = 0, jj, why
            if why in ("flat", "close", "open (marked)"):
                l["done"] = True

        def open_(l, jj, P, S, q, side, E):
            tk = None if M["take"] is None else P + side * M["take"] / q
            l.update(pos=1, side=side, P=P, S=S, S0=S, q=q, q0=q, e=jj, E=E, best=P, armed=False, bank=0.0,
                     halfdone=False, halfinfo=None, lock=cents_stop(P + side * LOCK / q, side), tk=tk)
            l["ntr"] += 1

        def group_take(jj, at_open):
            groups = {}
            for l in L:
                if l["pos"] and l["B"][jj] is not None and (not at_open or jj > l["e"]):
                    groups.setdefault((l["c"]["sym"], l["side"]), []).append(l)
            for (sym, side), xs in groups.items():
                Q = sum(l["q"] for l in xs)
                EQ = sum(l["P"] * l["q"] for l in xs)
                pstar = (EQ + side * M["take"]) / Q
                b = xs[0]["B"][jj]
                if at_open:
                    if side * (b["o"] - pstar) >= 0:
                        for l in xs:
                            close(l, jj, b["o"], "take")
                elif (side > 0 and b["h"] >= pstar) or (side < 0 and b["l"] <= pstar):
                    for l in xs:
                        close(l, jj, pstar, "take")

        def line_take(jj, at_open):
            nonlocal realised
            for l in L:
                if not l["pos"] or l["tk"] is None:
                    continue
                b = l["B"][jj]
                if b is None or (at_open and jj <= l["e"]):
                    continue
                s, t = l["side"], l["tk"]
                if at_open:
                    hit, x = s * (b["o"] - t) >= 0, b["o"]
                else:
                    hit, x = (s > 0 and b["h"] >= t) or (s < 0 and b["l"] <= t), t
                if not hit:
                    continue
                if M["half"] and l["q"] // 2 >= 1:
                    h = l["q"] // 2
                    bank = s * (x - l["P"]) * h - 2 * COST * h
                    l["bank"] += bank
                    realised += bank
                    l["q"] -= h
                    l["tk"] = None
                    l["halfdone"] = True
                    l["armed"] = True
                    l["halfinfo"] = (jj, x, h, bank)
                    continue
                close(l, jj, x, "take")

        take_fn = None if M["take"] is None else (group_take if M["shared"] else line_take)

        def attempt(l, jj, side, istop):
            c = l["c"]
            if c.get("losers") and l["losers"] >= c["losers"]:
                return
            if max(0.0, -realised) + RISK > DAY_LIMIT:
                return
            D["_istop"] = istop
            px = entry_px(c, D, jj, side)
            if px is None:
                return
            Bx, P, S, q = px
            E = Bx[jj]["t"]
            if not gate(c, D, E, side):
                if c["kind"] == "orb":
                    l["blocked"].add(side)
                return
            open_(l, jj, P, S, q, side, E)

        while j < n:
            if not any(l["pos"] for l in L):
                k = bisect.bisect_left(evs, j)
                if k >= len(evs):
                    break
                j = evs[k]
            # at the open
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if l["c"].get("flat") != "close" and j == F and not D["replay"]:
                    close(l, j, b["o"], "flat")
                    continue
                if b is None or j <= l["e"]:
                    continue
                if l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:
                    close(l, j, b["o"], "signal")
                elif l["side"] * (b["o"] - l["S"]) <= 0:
                    close(l, j, b["o"], "stop")
            if take_fn:
                take_fn(j, True)
            if j < F or D["replay"]:
                for l in L:
                    c = l["c"]
                    if l["pos"] or l["done"] or c["kind"] == "orb" or j not in l["ent"]:
                        continue
                    if l["B"][j] is None:
                        continue
                    ok = l["last_exit"] <= j - 1 or (l["last_why"] == "signal" and l["last_exit"] == j)
                    if ok:
                        attempt(l, j, *l["ent"][j])
                for l in L:
                    c = l["c"]
                    if c["kind"] != "orb" or l["pos"] or l["done"] or j not in l["ent"]:
                        continue
                    if l["ntr"] and (not c.get("reentry") or l["last_why"] != "stop" or l["last_exit"] >= j):
                        continue
                    side = l["ent"][j][0]
                    if side in l["blocked"]:
                        continue
                    attempt(l, j, side, None)
            # in the minute
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                if (l["side"] > 0 and b["l"] <= l["S"]) or (l["side"] < 0 and b["h"] >= l["S"]):
                    close(l, j, l["S"], "stop")
            if take_fn:
                take_fn(j, False)
            for l in L:
                if not l["pos"]:
                    continue
                b = l["B"][j]
                if b is None:
                    continue
                s = l["side"]
                l["best"] = max(l["best"], b["h"]) if s > 0 else min(l["best"], b["l"])
                if not l["armed"] and s * (l["best"] - l["P"]) * l["q0"] >= ARM:
                    l["armed"] = True
                if l["armed"]:
                    tr = l["best"] * (1 - s * TRAIL)
                    new = cents_stop(max(l["lock"], tr) if s > 0 else min(l["lock"], tr), s)
                    if (s > 0 and new > l["S"]) or (s < 0 and new < l["S"]):
                        l["S"] = new
                if l["c"].get("flat") == "close" and j == n - 1 and not D["replay"]:
                    close(l, j, b["c"], "close")
            if j == n - 1:
                for l in L:
                    if l["pos"]:
                        close(l, j, l["B"][j]["c"], "open (marked)")
            j += 1
            if j > F and not D["replay"] and not any(l["pos"] for l in L):
                break
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


# ---------------------------------------------------------------- judging and printing

def per_tot(rows):
    return [sum(r[3] for r in rows if in_p(r[0], p)) for p in PERIODS]


def daily(rows, dates):
    ix = {d: i for i, d in enumerate(dates)}
    a = np.zeros(len(dates))
    for r in rows:
        a[ix[r[0]]] += r[3]
    return a


def boot_share(diff, rng):
    """Moving block bootstrap of the summed day-by-day difference: share of draws > 0."""
    N = len(diff)
    if N == 0:
        return float("nan")
    b = min(BLOCK, N)
    nb = -(-N // b)
    starts = rng.integers(0, N - b + 1, size=(NBOOT, nb))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]).reshape(NBOOT, -1)[:, :N]
    sums = diff[idx].sum(axis=1)
    return float((sums > 0).mean())


def exit_mix(rows):
    c = {k: 0 for k in LABELS}
    for r in rows:
        c[r[5]] = c.get(r[5], 0) + 1
    half = sum(1 for r in rows if r[7])
    n = len(rows) or 1
    return c, half, n


def report(res, DAYS, dcards):
    print("DESK-WIDE, ALL LINES TOGETHER (%s), gate LIVE, $750 daily loss limit" % ", ".join(c["name"] for c in dcards))
    print("   %-15s %-66s | %-14s | %-14s | %-14s | %s" % ("", "full sample", "dev 16-21", "check 22-23", "hold 24-26",
                                                         "long / short (n avg)"))
    S = {}
    for v in ORDER:
        a, per = b105.block(v, res[v])
        S[v] = {"a": a, "per": per, "tot": per_tot(res[v])}
    print()
    print("   EXITS (share of trades by the last exit; P200T 'half banked' = trades whose half was banked first)")
    print("   %-6s %6s | %s | half banked" % ("", "n", " | ".join("%-13s" % k for k in LABELS[:-1] if k != "half")))
    for v in ORDER:
        c, half, n = exit_mix(res[v])
        cells = ["%5d %5.1f%%  " % (c[k], 100.0 * c[k] / n) for k in LABELS[:-1] if k != "half"]
        print("   %-6s %6d | %s | %5d %5.1f%%" % (v, len(res[v]), " | ".join(cells), half, 100.0 * half / n))
    print()
    dates = [D["d"] for D in DAYS]
    hold = np.array([in_p(d, PERIODS[2]) for d in dates])
    base = daily(res["S200"], dates)
    rng = np.random.default_rng(SEED)
    print("   MAIN TABLE (total $ per period; DD = full-sample max drawdown, trades in entry order; beats = total > S200 in"
          " dev / check / hold; boot = share of 1,000 block-bootstrap draws with the variant ahead of S200)")
    print("   %-6s %6s %8s %10s %8s %6s | %9s %9s %9s | %-14s %-4s | %6s %6s" % (
        "", "n", "avg $", "total $", "maxDD $", "DD x", "dev $", "check $", "hold $", "beats d/c/h", "",
        "boot", "boot-h"))
    passing = []
    sb = S["S200"]
    for v in ORDER:
        s = S[v]
        ddx = s["a"]["dd"] / sb["a"]["dd"] if sb["a"]["dd"] else float("nan")
        if v == "S200":
            print("   %-6s %6d %+8.2f %+10.0f %8.0f %6.2f | %+9.0f %+9.0f %+9.0f | %-14s %-4s | %6s %6s" % (
                v, s["a"]["n"], s["a"]["avg"], s["a"]["total"], s["a"]["dd"], 1.0, s["tot"][0], s["tot"][1],
                s["tot"][2], "(baseline)", "", "", ""))
            continue
        beats = [s["tot"][i] > sb["tot"][i] for i in range(3)]
        ok = all(beats) and s["a"]["dd"] <= DD_MAX * sb["a"]["dd"]
        diff = daily(res[v], dates) - base
        bf = boot_share(diff, rng)
        bh = boot_share(diff[hold], rng)
        s.update(ok=ok, boot=bf, booth=bh, ddx=ddx, beats=beats)
        if ok:
            passing.append(v)
        print("   %-6s %6d %+8.2f %+10.0f %8.0f %6.2f | %+9.0f %+9.0f %+9.0f | %-14s %-4s | %6.3f %6.3f" % (
            v, s["a"]["n"], s["a"]["avg"], s["a"]["total"], s["a"]["dd"], ddx, s["tot"][0], s["tot"][1], s["tot"][2],
            "/".join("Y" if b else "n" for b in beats), "PASS" if ok else "fail", bf, bh))
    print()
    print("   difference vs S200 per period ($): " + " | ".join(
        "%s %s" % (v, " ".join("%+.0f" % (S[v]["tot"][i] - sb["tot"][i]) for i in range(3))) for v in TESTED))
    print()
    print("   PER LINE INSIDE THE JOINT RUN (n / avg $ / total $)")
    print("   %-16s %s" % ("line", " | ".join("%-22s" % v for v in ORDER)))
    for c in dcards:
        cells = []
        for v in ORDER:
            xs = [r[3] for r in res[v] if r[6] == c["cid"]]
            cells.append("%5d %+6.2f %+9.0f" % (len(xs), sum(xs) / len(xs) if xs else 0.0, sum(xs)))
        print("   %-16s %s" % (c["name"], " | ".join(cells)))
    print("   per line per period (total $ dev / check / hold):")
    for c in dcards:
        cells = []
        for v in ORDER:
            t = per_tot([r for r in res[v] if r[6] == c["cid"]])
            cells.append("%+6.0f %+6.0f %+6.0f" % tuple(t))
        print("   %-16s %s" % (c["name"], " | ".join(cells)))
    print()
    print("VERDICT (frozen rule)")
    for v in TESTED:
        s = S[v]
        why = []
        for i, p in enumerate(PERIODS):
            if not s["beats"][i]:
                why.append("%s %+.0f <= S200 %+.0f" % (p[0], s["tot"][i], sb["tot"][i]))
        if s["a"]["dd"] > DD_MAX * sb["a"]["dd"]:
            why.append("max DD %.0f > 1.25 x %.0f" % (s["a"]["dd"], sb["a"]["dd"]))
        print("   %-6s %s%s; bootstrap share ahead %.3f%s" % (
            v, "PASS" if s["ok"] else "FAIL", "" if s["ok"] else " (" + "; ".join(why) + ")", s["boot"],
            " (could be luck)" if s["ok"] and s["boot"] < LUCK_FLAG else ""))
    if passing:
        best = max(passing, key=lambda v: S[v]["tot"][2])
        print("   RECOMMENDED: %s (highest hold-out total among the passing variants: %s)" % (
            best, ", ".join("%s %+.0f" % (v, S[v]["tot"][2]) for v in passing)))
    else:
        print("   RECOMMENDED: none passes; keep S200 (no change)")
    print()
    return S


# ---------------------------------------------------------------- today's replay

def replay(days, cards_json):
    path = os.environ.get("B108_TODAY") or TODAY_FILE
    print("TODAY'S REPLAY 14 Dec 2026 (QQQ IEX 1-minute, %s), gate LIVE, QQQ desk lines together" % path)
    tb, asof = b105.load_bars(path, b107.TODAY)
    if not tb:
        print("   no file for today; replay skipped")
        return
    nraw = len(tb)
    tb = b107.fill_minutes(tb)
    pb, _ = b105.load_bars(b107.PREV_FILE, b107.PREV)
    srt = sorted(d for d in days if d < b107.PREV)
    rd = {d: [dict(x) for x in days[d]] for d in srt[-30:]}
    long_ = {d: days[d] for d in srt[-120:]}
    if pb:
        rd[b107.PREV] = pb
        long_[b107.PREV] = pb
    else:
        print("   no 11 Dec file: history ends 10 Dec")
    rd[b107.TODAY] = tb
    long_[b107.TODAY] = tb
    G = b107.Gates(b105.Lines(rd), b95.Trend(rd), b106.V2([(d, rd[d]) for d in sorted(rd)]))
    pvt = b88.pivot_table(long_)
    prevs = [d for d in sorted(long_) if d < b107.TODAY]
    h14 = [dix.moves(long_[d]) for d in prevs[-14:]]
    pc = long_[prevs[-1]][-1]["c"]
    dprev = [{"o": long_[d][0]["o"], "h": max(x["h"] for x in long_[d]), "l": min(x["l"] for x in long_[d]),
              "c": long_[d][-1]["c"]} for d in prevs[-30:]]
    D = b107.prep_day(b107.TODAY, tb, h14, pc, 0.0, pvt.get(b107.TODAY), dprev, None, None, cards_json, replay=True)
    print("   bars %d (%d from the file, %d filled), last closed bar %s, file time %s NY" % (
        len(tb), nraw, len(tb) - nraw, hm(tb[-1]["m"]), dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S")))
    dcards = [c for c in b107.CARDS if c["sym"] == "QQQ" and c["src"] != "lag1" and c.get("desk", True)]
    for v in ORDER:
        log = []
        rows = sim_desk(dcards, G.fn(GATE), [D], v, log)
        print("   %-6s %2d trades $%+7.0f" % (v, len(rows), sum(r[3] for r in rows)))
        for x in sorted(log, key=lambda x: (x["e"], x["name"])):
            hf = ""
            if x["half"]:
                hf = " (half %d banked %s @%.2f $%+.0f)" % (x["half"][2], hm(tb[x["half"][0]]["m"]), x["half"][1],
                                                          x["half"][3])
            print("          %-14s %s %s %3d @%.2f stop %.2f -> %s %.2f %s%s $%+.0f" % (
                x["name"], hm(tb[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                hm(tb[x["j"]]["m"]), x["x"], x["why"], hf, x["pnl"]))
    print("   (batch 107's desk-wide LIVE replay for comparison with S200: 6 trades $-536)")


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    print("Batch 108: the keeper's take-profit, which level and per line or shared. Rules committed before the run.")
    sys.stdout.flush()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, cards_json = b107.build_days(days)
    print("Trade days %d (%s..%s); TQQQ days %d" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"],
                                                    sum(1 for D in DAYS if D["TQ"] is not None)))
    b107.engine_check(DAYS, cards_json, days)
    sys.stdout.flush()
    G = b107.Gates(lines, trend, v2)
    gate = G.fn(GATE)
    dcards = [c for c in b107.CARDS if c.get("desk", True)]
    res = {}
    for v in ORDER:
        res[v] = sim_desk(dcards, gate, DAYS, v)
        sys.stdout.flush()
    ref = b107.sim_desk(dcards, gate, DAYS)
    ref.sort(key=lambda r: (r[0], r[1]))
    norm = lambda rs: sorted((r[0], r[1], r[2], round(r[3], 6), r[4], "stop" if r[5] == "trail" else r[5])
                             for r in rs)
    a, b = norm(res["S200"]), norm(ref)
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    print("S200 CHECK vs batch 107 sim_desk (LIVE gate): %d trades here, %d there, %d differ%s, total $%+.0f vs $%+.0f"
          % (len(a), len(b), nd, "" if nd == 0 else " (FAILED CHECK)", sum(x[3] for x in a), sum(x[3] for x in b)))
    print()
    report(res, DAYS, dcards)
    print("INFORMATION: the same lines run ONE AT A TIME with the LIVE gate (batch 107's sim_card: own +$200 take, no"
          " $750 limit), pooled")
    pooled = []
    for c in dcards:
        rows, _, _ = b107.sim_card(c, gate, DAYS)
        pooled += [r[:4] for r in rows]
    pooled.sort(key=lambda r: (r[0], r[1]))
    b105.block("alone pooled", pooled)
    print()
    sys.stdout.flush()
    replay(days, cards_json)


if __name__ == "__main__":
    main()
