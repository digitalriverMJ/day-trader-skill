"""Batch 119: THREE NEAR MISSES RE-TESTED UNDER TODAY'S LIVE DESK (trend gate, P200 take, $750 limit).
Jose, Tue 15 Dec 2026, after the handover listed three near misses (Parabolic SAR with DMI, Friday 30-minute
opening range, VWAP bounce on trend days): "and you tested with trend direction?", then "yes run them tonight with
the trend gate". Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py,
jb1_bb.py, a card file or a trigger. THESE RULES, VARIANTS, PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED
BEFORE THE FIRST RUN. Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

ENGINE, DESK, GATE, PERIODS: batches 115 / 116. Batch 108's sim_desk is COPIED below (sim_desk119) with two new
entry kinds ("sar" and "fo", below); a check runs the copy and batch 108's sim_desk on the BASE desk and prints any
difference as a FAILED CHECK. Data: run_batch88.load (RESEARCH_DATA, as batches 88-116), trade days =
run_batch107.build_days (2016-04-01 .. end of the research data), b107 Gates.
EXIT AS LIVE NOW (commit 0403eaa, 15 Dec 12:30): P200 = each line its own take at +$200 open profit; below it the
keeper arm at +$200 (lock +$100, then trail 0.5%), which the +$200 take reaches first; $100 risk at the card's own
stop, shares = floor(100 / |entry - stop|), stop rounded to the cent toward the entry; 1 cent a share a side; flat
at the open of the 15:54 minute; the $750 daily loss limit on new entries, shared by every line of the desk.
GATE AS LIVE NOW: batch 115's live_gate = G.fn("LIVE") (desk.card_filter as live, JB-1 on F2) plus F2 against the
side blocks on every line. The three new cards get what desk.card_filter gives an unknown id: F1 (checked and
printed below), so a new entry needs F1, F2 and DAY not against it, and OPEN not against it before 10:30.
Exits are never gated.

BASE = the live desk now: batch 108's ten lines (Card 2, Control, Mauricio v1, O1, Card 46C, Card 2 MP QQQ, O1 MP
QQQ, Card 2 MP TQQQ, O1 MP TQQQ, Lag-1) + JB-1 v6 (batch 109's signals, 20 / 2.0 band, no daily cap), with the card
files as committed: O1 / O1 MP max_losses 99 (the paper 4-loser rule off on O1, O1 MP QQQ and O1 MP TQQQ),
Card 46 max_trades 99 (= Card 46C, the desk line), and the P200 exit.

THE THREE CARDS (each card's own entry signal and own stop as first written; the sizing and management replaced by
the live desk's above; the card's own exits stay where they come first):
 P5  "r-qqq-p5-sar-dmi", kind "sar". Batch 34's P5 (research/run_batch34.py run_p, handover B1.2): QQQ 1-minute
     bars grouped into 5-minute bars from 09:30 (batch 34's group), Wilder SAR (AF 0.02, step 0.02, cap 0.20, the
     SAR may not enter the last two bars' range, at a reversal the new SAR = the old extreme point, max / min with
     the reversal bar's and the previous bar's extremes) and DMI(14) running continuously across days on the
     regular-session bars (the first bar of a day: true range = its own high - low, no directional movement);
     the first 20 sessions only warm up; the day list is index_engine.load's (days under 300 bars dropped unless
     an early close, early closes cut at 13:00). A 5-minute bar trading through the SAR reverses the system AT the
     SAR (at the bar's open if it opens beyond). A reversal inside a 5-minute bar starting 10:00 to 14:30 opens a
     trade on the new side if DMI agreed at the previous 5-minute close (+DI > -DI for a long, -DI > +DI for a
     short). The fill minute = the first 1-minute bar of that 5-minute bar whose low (long system) / high (short
     system) reaches the SAR, or its first minute when the 5-minute bar opens beyond; price = the SAR or that open.
     STOP: the card's stop is the SAR. At entry the new SAR is the old extreme point, the previous bar's extreme
     and the reversal bar's extreme; the part of the reversal bar after the fill is not known at entry, so the
     stop at entry = max(old extreme point, previous 5-minute high, highs of the reversal bar's 1-minute bars
     before the fill minute) for a short (min of the lows for a long), cents toward the entry. From each later
     5-minute bar the stop moves to that bar's SAR (cents toward the entry) when the system is still on the
     trade's side and that is tighter; the keeper's lock / trail can only tighten it further. A trade on the side
     of the system ends at the next reversal (the stop, label "sar"); at that minute the opposite trade may open
     at the same price under the same conditions. Exit at the stop / SAR, the P200 take, or flat at 15:54
     (the card's own end of day was the last bar's close).
 FO  "r-qqq-fo-friday-orb", kind "fo". Batch 62's FO (research/run_batch62.py orb_day, handover B1.14): Fridays
     only; range = high and low of the 09:30-09:59 minutes (at least 25 of them), w = high - low > 0. From the 10:00
     minute stop orders rest at both edges: a minute that opens at or beyond an edge fills at its open, else a
     minute whose high reaches the upper edge buys at it, whose low reaches the lower edge sells at it; a minute
     touching both with its open inside takes the edge nearer the open first. STOP = entry -/+ w, fixed (cents
     toward the entry). No target. One trade a day. GATE ON AN ORB (the desk's Card 46 convention): an edge whose
     fill the gate blocks is cancelled for the day; the other edge's order keeps resting and may fill later (in
     the same minute if that minute also reached it). Exit at the stop, the P200 take, or flat at 15:54 (the card's
     own exit was the last bar's close).
 RIDE "r-qqq-s21-1b-ride", kind "enter". Batch 72b's S21-1b RIDE, first test, band 1 sd (run_batch72b.day_trade
     with k = 1, near False, ride True, called unchanged; handover B1.22): 5-minute bars, VWAP +/- 1 sd of the
     5-minute bars, three 5-minute closes in a row beyond a band set the day's direction, first test of VWAP, in the
     touch bar or the next two the first bar closing against its open on the trend side of VWAP, entry at the next
     1-minute open (10:00 to 15:30), STOP 1 cent beyond that signal bar's high (short) / low (long). One trade a
     day. No target. Exit at the stop, the P200 take, or flat at 15:54 (the card's own exit was the 15:55 open).

VARIANTS (all with the live gate and P200; each tested one vs BASE):
  BASE    the live desk (above).
  +P5     BASE + P5.      +FO     BASE + FO.      +RIDE   BASE + RIDE.      +ALL3   BASE + all three.
INFORMATION (no pass rule): each new card ALONE in the account (its own $750 limit), GATED (live gate) and UNGATED
  (no gate at all), so the gate's effect shows; the gate's blocked share of each new card's entry attempts inside
  +ALL3; each new card's own trades inside the desk (line_stats, per period, longs / shorts, exits).
PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats BASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  BASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs
  BASE, blocks of 20 trade days, 1,000 draws, seed 119; share of draws ahead, full sample and hold-out; a pass under
  0.90 full sample is flagged "could be luck".
CHECKS (printed first): (1) sim_desk119 vs batch 108's sim_desk on BASE, P200: same trades and $. (2) Reference rows,
  information only: B108-P200 = batch 108's ten lines with G.fn("LIVE") and the paper 4-loser rule, P200, as batch
  108 ran it (compare trader/research/batch108_out.txt, row P200); LIVE6-P400 = batch 116's LIVE6 (ten lines +
  JB-1, live gate, 4-loser rule, P400; compare batch116_out.txt); LIVE6-P400-L99 = the same with the 4-loser rule
  off; then BASE (P200, rule off), so the step from batch 116's baseline to today's is shown in two parts.
  (3) Signal checks: P5 entries (day, price, side) vs run_batch34.run_p(QQQ, 5, DMI on); FO first fills vs
  run_batch62.orb_day on the Fridays; RIDE vs run_batch72b.day_trade; matches / differences over the trade days.
  (4) desk.card_filter of each new id (expected F1).
TODAY (15 Dec 2026) and the days after the research data: QQQ 1-minute bars from Yahoo's chart JSON,
  scratchpad/b119/qqq_yahoo_1m_5d.json ($B119_TODAY overrides), loaded as batch 116 (regular session, bars with a
  missing value skipped, the last bar dropped), missing minutes filled flat as batch 107; history for the gate = the
  30 research sessions before plus the Yahoo days (as batch 108's replay); P5's SAR / DMI run on through the Yahoo
  days. Printed for each new card alone, gated and ungated: its signals and trades on 15 Dec (the day may not be
  over: a trade still open at the last bar is marked at its close).
A PASS is evidence only: nothing is approved here; a new line goes live only if Jose or Major decide.
Usage: RESEARCH_DATA=... nice -n 10 python3 -I research/run_batch119.py > trader/research/batch119_out.txt

AMENDMENTS: none.
"""
import bisect
import datetime as dt
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch116 as b116  # noqa: E402
import run_batch34 as b34  # noqa: E402
import run_batch62 as b62  # noqa: E402
import run_batch72b as b72b  # noqa: E402
import common as cm  # noqa: E402
import index_engine as ie  # noqa: E402

b115, b112 = b116.b115, b116.b112
b108, b108d, b109 = b112.b108, b112.b108d, b112.b109
b107, b105, b106, b95, b88 = b112.b107, b112.b105, b112.b106, b112.b95, b112.b88
core = b95.core
desk = b107.desk
PERIODS = b108.PERIODS
SEED = 119
MODE = "P200"
JB1 = b112.JB1
RISK, ARM, LOCK, TRAIL, COST, DAY_LIMIT = b107.RISK, 200.0, b107.LOCK, b107.TRAIL, b107.COST, b107.DAY_LIMIT
cents_stop, entry_px, hm = b107.cents_stop, b107.entry_px, b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = os.path.join(b107.SCRATCH, "b119", "qqq_yahoo_1m_5d.json")
O1_LINES = ("v-qqq-o1", "v-qqq-o1-mp", "v-tqqq-o1-mp")
NO_LIMIT = 99

P5 = {"cid": "r-qqq-p5-sar-dmi", "name": "P5 SAR+DMI", "kind": "sar", "src": "p5", "stop": ("event",), "sym": "QQQ"}
FO = {"cid": "r-qqq-fo-friday-orb", "name": "FO Fri ORB", "kind": "fo", "src": "fo", "stop": ("event",), "sym": "QQQ"}
RIDE = {"cid": "r-qqq-s21-1b-ride", "name": "S21-1b RIDE", "kind": "enter", "src": "ride", "stop": ("index",),
        "sym": "QQQ"}
NEW = (P5, FO, RIDE)
NEW_IDS = tuple(c["cid"] for c in NEW)
OWN_KINDS = ("orb", "sar", "fo")


# ---------------------------------------------------------------- the cards' signals

def tup(bars):
    return [(b["t"], b["o"], b["h"], b["l"], b["c"], b["v"]) for b in bars]


def ie_style(d, bars):
    """index_engine.load's day filter and session cut, on the run_batch88 bars (None = day dropped)."""
    c_ts = cm.ts_at(d, cm.close_hhmm(d))
    o_ts = cm.ts_at(d, "09:30")
    bb = [b for b in bars if o_ts <= b["t"] < c_ts]
    if len(bb) < 300 and d not in cm.EARLY:
        return None
    if len(bb) < 150:
        return None
    return bb


def p5_run(day_list):
    """Batch 34's run_p (5-minute, DMI on, no ADXR filter), with the fill minute and the SAR per minute.
    day_list: [(d, bars)] in date order (bars = run_batch88 dicts). Returns {d: {"ev": [(j, side, (P, S0))],
    "q": [5-minute bar of each 1-minute index], "side": [...], "sar": [...]}} (side / sar in force at the start of
    that minute's 5-minute bar)."""
    out = {}
    ind = b34.DMI(14, 7)
    side = 0
    sar = ep = af = None
    ph = pl = None
    for di_, (d, bars) in enumerate(day_list):
        b1 = tup(bars)
        bb = b34.group(d, b1, 5)
        day_ok = di_ >= b34.WARM
        n = len(b1)
        qa, sa, xa = [None] * n, [0] * n, [None] * n
        ev = []
        for q, x in enumerate(bb):
            o, h, lo = x[0], x[1], x[2]
            for i in range(x[4], x[5] + 1):
                qa[i], sa[i], xa[i] = q, side, sar
            if side == 0:
                side, sar, ep, af = 1, lo, h, 0.02
                ind.update(h, lo, x[3], q == 0)
                ph, pl = h, lo
                continue
            pdi, mdi = ind.di()
            rev_px, new = None, 0
            if side > 0 and lo <= sar:
                rev_px, new = (o if o <= sar else sar), -1
            elif side < 0 and h >= sar:
                rev_px, new = (o if o >= sar else sar), 1
            if rev_px is not None:
                if day_ok and 30 <= x[6] <= 300 and ((new > 0 and pdi > mdi) or (new < 0 and mdi > pdi)):
                    if (new < 0 and o <= sar) or (new > 0 and o >= sar):
                        j = x[4]
                    else:
                        j = next(i for i in range(x[4], x[5] + 1)
                                 if (new < 0 and b1[i][3] <= sar) or (new > 0 and b1[i][2] >= sar))
                    if new < 0:
                        s0 = max([ep, ph] + [b1[i][2] for i in range(x[4], j)])
                    else:
                        s0 = min([ep, pl] + [b1[i][3] for i in range(x[4], j)])
                    ev.append((j, new, (rev_px, s0)))
                if new < 0:
                    sar, ep = max(ep, h, ph), lo
                else:
                    sar, ep = min(ep, lo, pl), h
                side, af = new, 0.02
            else:
                if side > 0:
                    if h > ep:
                        ep, af = h, min(0.20, af + 0.02)
                    sar = min(sar + af * (ep - sar), lo, pl)
                else:
                    if lo < ep:
                        ep, af = lo, min(0.20, af + 0.02)
                    sar = max(sar + af * (ep - sar), h, ph)
            ind.update(h, lo, x[3], q == 0)
            ph, pl = h, lo
        out[d] = {"ev": ev, "q": qa, "side": sa, "sar": xa}
    return out


def fo_events(d, bars):
    """[(minute j, [(side, price), ...] in fill order, w)] for a Friday, from the 10:00 minute; [] otherwise."""
    if d.weekday() != 4 or d in cm.EARLY:
        return []
    t10 = cm.ts_at(d, "10:00")
    rng = [b for b in bars if b["t"] < t10]
    if len(rng) < 25:
        return []
    hi, lo = max(b["h"] for b in rng), min(b["l"] for b in rng)
    w = hi - lo
    if w <= 0:
        return []
    ev = []
    for j, b in enumerate(bars):
        if b["t"] < t10:
            continue
        o = b["o"]
        up = o >= hi or b["h"] >= hi
        dn = o <= lo or b["l"] <= lo
        if not (up or dn):
            continue
        cu = (1, o if o >= hi else hi)
        cd = (-1, o if o <= lo else lo)
        if up and dn:
            if o >= hi:
                c = [cu, cd]
            elif o <= lo:
                c = [cd, cu]
            else:
                c = [cu, cd] if hi - o <= o - lo else [cd, cu]
        else:
            c = [cu] if up else [cd]
        ev.append((j, c, w))
    return ev


def ride_events(d, bars, full=True):
    """[(e - 1, side, stop)]: run_batch72b.day_trade (k 1, near False, ride True) unchanged; entry at bar e.
    full = False for a day still trading (the 300-bar rule of batch 72b's run is for whole days)."""
    if d in cm.EARLY or (full and len(bars) < 300):
        return []
    a = b72b.day_trade(d, tup(bars), 1, False, True)
    if not a or a["e"] < 1:
        return []
    return [(a["e"] - 1, a["side"], a["stop"])]


def add_new_events(DAYS, p5):
    for D in DAYS:
        d = D["d"]
        r = p5.get(d)
        if r is not None and len(r["q"]) == len(D["B"]):
            D["ev"]["p5"] = r["ev"]
            D["p5"] = r
        else:
            D["ev"]["p5"] = []
            D["p5"] = None
        D["ev"]["fo"] = fo_events(d, D["B"])
        D["ev"]["ride"] = ride_events(d, D["B"])


# ---------------------------------------------------------------- the engine (batch 108's sim_desk + sar / fo)

def sim_desk119(cards, gate, DAYS, mode, log=None):
    """batch 108's sim_desk, unchanged for its kinds, plus the "sar" and "fo" kinds."""
    M = b108.MODES[mode]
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
                k = cc if c["kind"] in OWN_KINDS else cc + 1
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
            elif why == "stop" and l["c"]["kind"] == "sar" and l.get("Sby") == "sar":
                why = "sar"
            p = s * (x - l["P"]) * l["q"] - 2 * COST * l["q"]
            realised += p
            tot = p + l["bank"]
            rows.append((D["d"], l["E"], s, tot, (l["c"]["cid"], D["d"], l["e"], s), why, l["c"]["cid"],
                         l["halfdone"]))
            if log is not None:
                log.append({"name": l["c"]["name"], "e": l["e"], "side": s, "P": l["P"], "S0": l["S0"], "q": l["q0"],
                            "j": jj, "x": x, "why": why, "pnl": tot})
            if tot < 0:
                l["losers"] += 1
            l["pos"], l["last_exit"], l["last_why"] = 0, jj, why
            if why in ("flat", "close", "open (marked)"):
                l["done"] = True

        def open_(l, jj, P, S, q, side, E):
            tk = None if M["take"] is None else P + side * M["take"] / q
            l.update(pos=1, side=side, P=P, S=S, S0=S, q=q, q0=q, e=jj, E=E, best=P, armed=False, bank=0.0,
                     halfdone=False, halfinfo=None, lock=cents_stop(P + side * LOCK / q, side), tk=tk, Sby="sar")
            if l["c"]["kind"] == "sar":
                l["qbar"] = D["p5"]["q"][jj]
            l["ntr"] += 1

        def line_take(jj, at_open):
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
                if hit:
                    close(l, jj, x, "take")

        assert not M["shared"] and not M["half"]
        take_fn = None if M["take"] is None else line_take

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

        def attempt_px(l, jj, side, P, S_raw):
            """The new kinds: entry at P, the card's stop S_raw. Returns 'open', 'gate' or 'skip'."""
            c = l["c"]
            if c.get("losers") and l["losers"] >= c["losers"]:
                return "skip"
            if max(0.0, -realised) + RISK > DAY_LIMIT:
                return "skip"
            B = l["B"]
            if B[jj] is None:
                return "skip"
            S = cents_stop(S_raw, side)
            if (P - S) * side <= 0:
                return "skip"
            q = int(math.floor(RISK / abs(P - S) + 1e-9))
            if q < 1:
                return "skip"
            E = B[jj]["t"]
            if not gate(c, D, E, side):
                return "gate"
            open_(l, jj, P, S, q, side, E)
            return "open"

        while j < n:
            if not any(l["pos"] for l in L):
                k = bisect.bisect_left(evs, j)
                if k >= len(evs):
                    break
                j = evs[k]
            # P5: the stop follows the SAR of each later 5-minute bar while the system is on the trade's side
            for l in L:
                if not l["pos"] or l["c"]["kind"] != "sar" or j <= l["e"]:
                    continue
                pz = D["p5"]
                if pz["q"][j] is None or pz["q"][j] <= l["qbar"] or pz["side"][j] != l["side"]:
                    continue
                s = l["side"]
                new = cents_stop(pz["sar"][j], s)
                if (s > 0 and new > l["S"]) or (s < 0 and new < l["S"]):
                    l["S"], l["Sby"] = new, "sar"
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
                    if l["pos"] or l["done"] or c["kind"] in OWN_KINDS or j not in l["ent"]:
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
                for l in L:
                    c = l["c"]
                    if c["kind"] != "sar" or l["done"] or j not in l["ent"]:
                        continue
                    side, (P, S0) = l["ent"][j]
                    if l["pos"]:
                        if l["side"] == side:
                            continue
                        close(l, j, l["S"], "stop")       # the reversal: the minute trades through the SAR
                    attempt_px(l, j, side, P, S0)
                for l in L:
                    c = l["c"]
                    if c["kind"] != "fo" or l["pos"] or l["done"] or l["ntr"] or j not in l["ent"]:
                        continue
                    cands, w = l["ent"][j]
                    for side, P in cands:
                        if side in l["blocked"]:
                            continue
                        r = attempt_px(l, j, side, P, P - side * w)
                        if r == "gate":
                            l["blocked"].add(side)
                            continue
                        break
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
                        l["S"], l["Sby"] = new, "keeper"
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


# ---------------------------------------------------------------- gates and desks

def counting(gate, cnt):
    def g(card, D, E, side):
        ok = gate(card, D, E, side)
        if card["cid"] in NEW_IDS:
            a = cnt.setdefault(card["cid"], [0, 0])
            a[0] += 1
            a[1] += (not ok)
        return ok
    return g


def ungated(card, D, E, side):
    return True


def no_limit(cards):
    out = []
    for c in cards:
        c = dict(c)
        if c["cid"] in O1_LINES:
            c["losers"] = NO_LIMIT
        out.append(c)
    return out


def won(rows):
    return 100.0 * sum(1 for r in rows if r[3] > 0) / (len(rows) or 1)


def exits(rows):
    ex = {}
    for r in rows:
        ex[r[5]] = ex.get(r[5], 0) + 1
    return ", ".join("%s %d" % kv for kv in sorted(ex.items()))


def row_line(name, rows):
    p = b112.per(rows)
    dd = b108d.maxdd([r[3] for r in rows])
    return p, dd, "%-15s %6d %6.1f %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f |" % (
        name, len(rows), won(rows), sum(r[3] for r in rows), dd, p[0], p[1], p[2])


# ---------------------------------------------------------------- checks

def signal_checks(DAYS, p5):
    print("SIGNAL CHECKS vs the original batch functions (index_engine.load bars, trade days only)")
    qd, _prev = ie.load("QQQ")
    orig = dict(qd)
    tdays = [D for D in DAYS if D["d"] in orig]
    rp = b34.run_p(qd, 5, True, None)
    same = diff = 0
    for D in tdays:
        a = sorted((round(t[0], 6), int(t[2])) for t in rp.get(D["d"], []))
        r = p5.get(D["d"])
        b = sorted((round(e[2][0], 6), e[1]) for e in (r["ev"] if r else []))
        if a == b:
            same += 1
        else:
            diff += 1
    print("   P5   days with the same entries (price, side) as run_batch34.run_p: %d, differing: %d%s" % (
        same, diff, "" if not diff else " (FAILED CHECK)"))
    same = diff = 0
    for D in tdays:
        if D["d"].weekday() != 4:
            continue
        t = b62.orb_day(D["d"], orig[D["d"]])
        ev = D["ev"]["fo"]
        a = (round(t[0], 6), int(t[2])) if t else None
        b = (round(ev[0][1][0][1], 6), ev[0][1][0][0]) if ev else None
        if a == b:
            same += 1
        else:
            diff += 1
    print("   FO   Fridays with the same first fill (price, side) as run_batch62.orb_day: %d, differing: %d%s" % (
        same, diff, "" if not diff else " (FAILED CHECK)"))
    same = diff = 0
    for D in tdays:
        a = b72b.day_trade(D["d"], orig[D["d"]], 1, False, True)
        a = (round(a["px"], 6), a["side"], round(a["stop"], 6)) if a else None
        ev = D["ev"]["ride"]
        b = (round(D["B"][ev[0][0] + 1]["o"], 6), ev[0][1], round(ev[0][2], 6)) if ev else None
        if a == b:
            same += 1
        else:
            diff += 1
    print("   RIDE days with the same signal (price, side, stop) as run_batch72b.day_trade on the original bars: %d, "
          "differing: %d%s" % (same, diff, "" if not diff else " (FAILED CHECK)"))
    print("   events on the trade days: P5 %d, FO days %d, RIDE %d" % (
        sum(len(D["ev"]["p5"]) for D in DAYS), sum(1 for D in DAYS if D["ev"]["fo"]),
        sum(len(D["ev"]["ride"]) for D in DAYS)))
    del qd, orig


# ---------------------------------------------------------------- today

def today_report(days):
    path = os.environ.get("B119_TODAY") or TODAY_FILE
    print("15 DEC 2026 AND THE DAYS AFTER THE RESEARCH DATA (Yahoo 1-minute, %s)" % path)
    if not os.path.exists(path):
        print("   no file: skipped")
        return
    yd = b116.load_yahoo(path)
    last_research = max(days)
    new_days = sorted(d for d in yd if d > last_research)
    if TODAY not in new_days:
        print("   the file has no bars for %s: skipped" % TODAY)
        return
    yfill = {d: b107.fill_minutes(yd[d]) for d in new_days}
    srt = sorted(days)
    hist = []
    for d in srt:
        bb = ie_style(d, days[d])
        if bb is not None:
            hist.append((d, bb))
    p5 = p5_run(hist + [(d, yfill[d]) for d in new_days])
    rd = {d: [dict(x) for x in days[d]] for d in srt[-30:]}
    rd.update(yfill)
    G = b107.Gates(b105.Lines(rd), b95.Trend(rd), b106.V2([(d, rd[d]) for d in sorted(rd)]))
    gate = b115.live_gate(G)
    bars = yfill[TODAY]
    n = len(bars)
    F = next((i for i, b in enumerate(bars) if b["m"] >= 954), n)
    over = F < n
    D = {"d": TODAY, "B": bars, "TQ": None, "F": F if over else n, "n": n, "ev": {}, "chk": {}, "replay": not over}
    r = p5[TODAY]
    D["ev"]["p5"], D["p5"] = r["ev"], r
    D["ev"]["fo"] = fo_events(TODAY, bars)
    D["ev"]["ride"] = ride_events(TODAY, bars, full=over)
    print("   %s: %d bars (%d from the file), last %s; the day is %s" % (
        TODAY, n, len(yd[TODAY]), hm(bars[-1]["m"]), "over" if over else "NOT over (open trades marked at the last bar)"))
    for c in NEW:
        ev = D["ev"][c["src"]]
        if c["src"] == "fo":
            sig = "not a Friday, no signal" if TODAY.weekday() != 4 else "%d touch minutes" % len(ev)
        elif c["src"] == "p5":
            sig = "%d reversals in the window with DMI agreeing: %s" % (len(ev), ", ".join(
                "%s %s @%.2f stop %.2f" % (hm(bars[j]["m"]), "L" if s > 0 else "S", p[0], p[1]) for j, s, p in ev))
        else:
            sig = "%d signal: %s" % (len(ev), ", ".join("%s %s stop %.2f" % (
                hm(bars[e + 1]["m"]), "L" if s > 0 else "S", st) for e, s, st in ev) or "none")
        print("   %-12s %s" % (c["name"], sig))
        for tag, g in (("gated", gate), ("ungated", ungated)):
            log = []
            cnt = {}
            rows = sim_desk119([c], counting(g, cnt), [D], MODE, log)
            a = cnt.get(c["cid"], [0, 0])
            print("      %-8s attempts %d, blocked by the gate %d, trades %d, $%+.0f" % (
                tag, a[0], a[1], len(rows), sum(x[3] for x in rows)))
            for x in log:
                print("         %s %s %3d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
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
    hist = []
    for d in sorted(days):
        bb = ie_style(d, days[d])
        if bb is not None:
            hist.append((d, bb))
    p5 = p5_run(hist)
    del hist
    add_new_events(DAYS, p5)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == JB1]
    ten4 = [c for c in b107.CARDS if c.get("desk", True)]
    ten = no_limit(ten4)
    base_cards = ten + jb1
    print("Batch 119: near misses P5 (SAR + DMI), FO (Friday ORB), S21-1b RIDE (VWAP bounce) added to the live desk.")
    print("Gate as live now (batch 115), P200 take per line, $750 limit shared. Rules committed before the run.")
    print("Trade days %d (%s..%s)." % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    print("desk.card_filter of the new ids: " + ", ".join("%s %s" % (c["cid"], desk.card_filter(c["cid"])) for c in NEW))
    sys.stdout.flush()
    signal_checks(DAYS, p5)
    print()
    sys.stdout.flush()
    mine = sim_desk119(base_cards, gate, DAYS, MODE)
    ref = b108.sim_desk(base_cards, gate, DAYS, MODE)
    norm = lambda rs: sorted((r[0], r[1], r[2], round(r[3], 6), r[5]) for r in rs)
    a, b = norm(mine), norm(ref)
    nd = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
    print("ENGINE CHECK: sim_desk119 vs batch 108 sim_desk on BASE (P200): %d vs %d trades, %d differ%s" % (
        len(a), len(b), nd, "" if nd == 0 else " (FAILED CHECK)"))
    print()
    print("REFERENCE ROWS (information: from batch 108's P200 and batch 116's LIVE6 to today's BASE)")
    print("%-15s %6s %6s %10s %8s | %9s %9s %9s |" % ("row", "n", "won%", "total $", "maxDD", "dev $", "check $",
                                                      "hold $"))
    refs = [("B108-P200", ten4, G.fn("LIVE"), "P200"),
            ("LIVE6-P400", ten4 + jb1, gate, "P400"),
            ("LIVE6-P400-L99", ten + jb1, gate, "P400")]
    for name, cards, g, mode in refs:
        print(row_line(name, b108.sim_desk(cards, g, DAYS, mode))[2])
        sys.stdout.flush()
    print(row_line("BASE (P200)", mine)[2])
    print("   B108-P200 = batch 108's desk and gate (compare batch108_out.txt P200); LIVE6-P400 = batch 116's LIVE6"
          " (compare batch116_out.txt LIVE6); BASE = LIVE6 with the 4-loser rule off and P200.")
    print()
    sys.stdout.flush()
    cnt = {}
    SPEC = [("BASE", base_cards, gate),
            ("+P5", base_cards + [P5], gate),
            ("+FO", base_cards + [FO], gate),
            ("+RIDE", base_cards + [RIDE], gate),
            ("+ALL3", base_cards + list(NEW), counting(gate, cnt))]
    res = {"BASE": mine}
    for name, cards, g in SPEC[1:]:
        res[name] = sim_desk119(cards, g, DAYS, MODE)
        sys.stdout.flush()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    base = res["BASE"]
    bp = b112.per(base)
    bdd = b108d.maxdd([r[3] for r in base])
    bd = b108.daily(base, dates)
    print("DESK RESULTS vs BASE (pass = beats BASE in dev, check and hold AND maxDD <= BASE's)")
    print("%-15s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    passing = []
    for name, _c, _g in SPEC:
        rows = res[name]
        p, dd, head = row_line(name, rows)
        if name == "BASE":
            print(head + " base  |")
            continue
        ok = all(p[i] > bp[i] for i in range(3)) and dd <= bdd
        diff = b108.daily(rows, dates) - bd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs BASE per period ($ dev / check / hold), and maxDD")
    for name, _c, _g in SPEC[1:]:
        p = b112.per(res[name])
        print("   %-8s %+8.0f %+8.0f %+8.0f | maxDD %+6.0f" % (
            name, p[0] - bp[0], p[1] - bp[1], p[2] - bp[2], b108d.maxdd([r[3] for r in res[name]]) - bdd))
    print()
    print("THE NEW CARDS' OWN TRADES inside the desk")
    for name, cs in (("+P5", [P5]), ("+FO", [FO]), ("+RIDE", [RIDE]), ("+ALL3", list(NEW))):
        for c in cs:
            fr = [r for r in res[name] if r[6] == c["cid"]]
            print("   %-6s %-12s %s" % (name, c["name"], b112.line_stats(fr)))
            for s, nm in ((1, "longs"), (-1, "shorts")):
                print("   %-6s %-12s   %-6s %s" % ("", "", nm, b112.line_stats([r for r in fr if r[2] == s])))
            print("   %-6s %-12s exits: %s" % ("", "", exits(fr)))
    print("   gate inside +ALL3 (entry attempts / blocked by the gate): " + ", ".join(
        "%s %d / %d" % (c["name"], cnt.get(c["cid"], [0, 0])[0], cnt.get(c["cid"], [0, 0])[1]) for c in NEW))
    print("   other lines inside +ALL3 vs BASE (total $): %+.0f vs %+.0f" % (
        sum(r[3] for r in res["+ALL3"] if r[6] not in NEW_IDS), sum(r[3] for r in base)))
    print()
    print("EACH NEW CARD ALONE (no other line, its own $750 limit, P200): GATED (live gate) vs UNGATED (no gate)")
    for c in NEW:
        for tag, g in (("GATED", gate), ("UNGATED", ungated)):
            cn = {}
            rows = sim_desk119([c], counting(g, cn), DAYS, MODE)
            a = cn.get(c["cid"], [0, 0])
            print("   %-12s %-8s %s" % (c["name"], tag, b112.line_stats(rows)))
            for s, nm in ((1, "longs"), (-1, "shorts")):
                print("   %-12s %-8s   %-6s %s" % ("", "", nm, b112.line_stats([r for r in rows if r[2] == s])))
            print("   %-12s %-8s maxDD of the line alone $%.0f | attempts %d, blocked by the gate %d | exits: %s" % (
                "", "", b108d.maxdd([r[3] for r in rows]), a[0], a[1], exits(rows)))
        sys.stdout.flush()
    print()
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days)


if __name__ == "__main__":
    main()
