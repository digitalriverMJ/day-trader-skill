"""Batch 136: FAST-ALPHA ENTRY TIMING (wait for one counter-colour 5-minute bar) AND A STREAK BOUNCE LINE, FOR JOSE'S
BOUNCE PROGRAMME.
Jose wants the desk to get in when "the sellers are finished and the buyers start", not after the run. Source: Zarattini
and Pagani (Concretum Group, February 2026), "Improving Performance with Fast Alphas: A Tactical Overlay for Intraday
Trend Trading", summarised in research_notes/Choppy market intraday strategies/instinct_reply.md (Item 4, outside git):
on SPY 5-minute bars 2007-2026, after N or more same-sign 5-minute bars the next bar tends to reverse slightly
(symmetric, rising with N); standalone it loses after costs, but used as an ENTRY-TIMING overlay on an intraday trend
strategy ("delay entry until one 5-minute bar prints in the opposite direction") it lifted net Sharpe in their test.
Earlier JB-1 timing batches (117 limit pullbacks, run cap, tight stop; 118 30-second bars; 120; 124 touch entries) all
failed; none used a completed counter-colour 5-minute bar as the trigger and none applied timing to the whole desk.
Card id of the new line: r-qqq-streak136.
Research only: no orders, no broker calls, no download (the cached research data only), nothing here changes
trader-desk/, trail_watch.py, research/jb1_bb.py, a card file or a scheduled task. THESE ARMS, PARAMETER VALUES (one
value each, no tuning), PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN. Before the commit
the code was only run with B136_SMOKE=1 (about 40 dev days, counts only, no $ and no move after entry). Any later
change is added below as a labelled AMENDMENT, committed separately before the re-run.

ENGINE, DATA, DESK, PERIODS (reused, not invented):
  Data and days: run_batch133.prepare (run_batch88.load, cached RESEARCH_DATA QQQ 1-minute bars; trade days =
    run_batch107.build_days, 2016-04-01..2026-12-10; batch 128's per-day 5-minute bars D["f5"] with the continuous
    EMA20 / ATR14 series; JB-1 events, the CHOP read). No new download.
  Engine: batch 108's sim_desk rebuilt with exactly batch 131's replacements (= sim_desk120 with the P400 keeper: $100
    risk at the line's stop, shares = floor(100 / |entry - stop|), stop rounded to the cent toward the entry; each line
    its own +$400 take; at +$200 open profit lock +$100, then trail 0.5%; $750 daily loss limit on new entries; flat at
    the open of the 15:54 minute; 1 cent a share a side), plus the overlay additions below that act ONLY on cards
    carrying the key "ovl" (no NEWBASE card carries it; the reproduction check proves the engine unchanged for them),
    plus the date and card id added to the optional trade log (reporting only).
  NEWBASE (comparison desk): batch 131 / 133's NEWBASE: batch 108's ten lines with no daily trade limits + JB-1 v6, P400,
    batch 115's live_gate; JB-1 takes no new entry while the XONLY CHOP read is on.
  PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.
REPRODUCTION CHECK (printed first; FAILED CHECK and stop if either fails; batches 127 / 128 once read the wrong row):
  (a) NEWBASE with this engine vs the NEWBASE row of trader/research/batch133_out.txt (trades equal; total, max drawdown,
      dev, check and hold each within $1);
  (b) NEWBASE's total and max drawdown vs the NEWBASE figures written in trader/desk/HANDOVER.md (the batch 133 line,
      "vs NEWBASE +x" and "max DD y (vs z)"), each within $1.
  Both files are outside git; no figure is written in this script.

5-MINUTE BARS (all arms): QQQ regular-session 1-minute bars grouped on clock boundaries ((minute - 570) // 5), a bar
  exists when its last minute is present (batch 128's D["f5"]); colour: up = close > open, down = close < open, a bar
  with close = open is neither and ends any streak. Streaks are counted inside the day only (the day's first bar starts
  a new streak; a missing 5-minute bar ends the streak).
F1 STATE (batch 128 / 103's F1 slope, read at the close of a 5-minute bar): slope = (EMA20 now - EMA20 three 5-minute
  bars earlier) / ATR14 on the continuous 5-minute series. F1 UP when slope >= +0.5469, F1 DOWN when slope <= -0.5469,
  else MID ("5-minute EMA20 rising / falling" at batch 128's threshold; batch 128's candles20 part is not used here: the
  streak replaces it as the dip trigger).

ARMS (exactly these; pre-registered):
  INFO (information, not an arm in the count). On every trade day: for each 5-minute bar p with a streak of at least N
    same-colour bars ending at p (N = 1..5, Zarattini-Pagani's "N or more"), the return of the next 5-minute bar of the
    same day (the clock-consecutive bar p+1; close[p+1] / close[p] - 1, in basis points). Mean, n and t (mean / (sd /
    sqrt n)) for up and down streaks, per period (dev, check, hold) and full sample. Then the same, full sample and per
    period, split by the F1 state at bar p (UP / DOWN / MID), as the reversal in bp (down streak: next return; up streak:
    minus the next return; positive = reversal). "With the trend" = a down streak in F1 UP, or an up streak in F1 DOWN.
  O-ALL  Entry overlay on EVERY desk line of NEWBASE. When a line would enter at minute t (its entry bar; every line
    check, the gate, the losers rule and the $750 limit are read at t exactly as NEWBASE reads them), it does not
    enter. It waits for the first completed 5-minute bar whose start minute is at or after t's minute and whose close
    is against the trade (close < open for a long, close > open for a short) and enters at the open of the next
    1-minute bar (j2). It SKIPS the signal when: no such bar gives an entry minute at or before t + 30 minutes (or
    before the 15:54 flat minute); any 1-minute bar of the line's own instrument from t to j2 - 1 reached the line's
    original stop (long low <= stop, short high >= stop: the stop would already be hit / price moved beyond it); for a
    check line (Card 2, control, Card 2 MP QQQ and TQQQ) a check of the line from t to j2 - 1 no longer wants that
    side; at j2 the stop is on the wrong side or the risk |fill - stop| <= 0.02; at j2 the $750 daily limit (realised
    desk loss + $100 > $750) refuses a new entry. The line's own stop price is the stop it would have had at t (Card 46C:
    the other band; percent / point stops measured from t's entry price; index stops as given); at j2 the fill is the
    1-minute open, shares = floor(100 / |fill - stop|) (Card 46C's fixed band quantity is replaced by this, its stop
    entry by the market entry at j2). While a line waits, its new signals are ignored; after a skip its next signal
    starts a new wait. The 5-minute bars are QQQ's (the TQQQ lines time on QQQ and fill and check stops on their own
    aligned TQQQ bars). Exits, the keeper and the 15:54 flat are unchanged.
  O-JB1  The same overlay on JB-1 only; the ten other lines as NEWBASE.
  O-NOJB1  The same overlay on every line except JB-1; JB-1 as NEWBASE.
  S3  NEWBASE plus a new line (card r-qqq-streak136). Long signal at 5-minute bar p: bar p is the 3rd consecutive down
    bar of a streak (one signal per streak, at the bar where the streak reaches 3), bar p ends at or after 10:00 and
    before 15:00 (bar start 09:55..14:50), and F1 is UP at bar p. Entry at the open of the next 1-minute bar. Stop =
    lowest low of the streak's 3 bars - 0.02, its distance capped at 0.30% of the entry (a wider stop is placed at
    0.30%); no trade when the stop is on the wrong side or the risk is <= 0.02. Short mirror (3rd consecutive up bar,
    F1 DOWN, stop = highest high + 0.02, cap 0.30%). Exits: the desk's (P400 keeper, 15:54 flat). One position at a
    time on this line (the engine; a signal while in a position is ignored, a later streak may re-enter). Not gated by
    Rule One (run_batch120.chopline_gate, as every programme line since batch 126); the $750 limit applies.
  S4  As S3 with 4 bars (signal at the bar where the streak reaches 4; stop from the 4 bars).
  S3-PERM  Random-entry baseline for S3: each S3 signal (day, side, entry minute m) gets a random 5-minute boundary
    minute drawn uniformly from the boundaries b with m <= b <= 14:55 (10:00, 10:05, ..; at or after the signal so the
    day choice carries no look-ahead, incidents 8 Dec 2026), entry at the open of minute b, stop = lowest low (short:
    highest high) of the 3 completed 5-minute bars ending at b - 0.02 (+ 0.02), cap 0.30%, same skips; F1 is not
    re-read. 5 seeds (13601..13605, one generator per seed drawn in day and signal order); the 5 desks are run and
    AVERAGED (trades, $, drawdown, periods; bootstrap on the mean daily series).

PASS RULE (frozen, batch 115's): an arm PASSES only if its desk total $ beats NEWBASE's in EACH of dev, check and
  hold-out AND its full-sample max drawdown (desk trades in entry order, run_batch108d.maxdd) is no worse than
  NEWBASE's. Nothing is chosen on check or hold; there is nothing to choose (one value per parameter).
LUCK CONTROL (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference vs NEWBASE,
  blocks of 20 trade days, 1,000 draws (run_batch108.boot_share), seed 136, one generator drawn in arm order O-ALL,
  O-JB1, O-NOJB1, S3, S4, S3-PERM (full sample then hold-out per arm); share of draws ahead. A pass under 0.90 is
  flagged "could be luck".
REPORTED, in this order: (0) reproduction checks; (1) INFO tables; (2) signals and overlay waits per arm (waited,
  filled, each skip reason, average wait minutes); (3) desk table vs NEWBASE: trades, won %, total, max drawdown, dev /
  check / hold, PASS / fail with the failing criterion, bootstrap full / hold, net per trade; (4) per arm: the affected
  lines' trades, won %, $ and net per trade vs NEWBASE's same lines, per line for the overlay arms; (5) the LATE
  measure: for the affected lines' desk trades, the points the price had already moved from the 30-minute extreme to
  the entry (long: fill - lowest low of the 30 one-minute bars before the entry minute; short: highest high - fill;
  batch 124's run_before), and the stop distance |fill - stop|, mean points (QQQ lines) and mean % of price (all
  lines), arm vs NEWBASE's same lines; (6) S3 / S4 line vs S3-PERM (per seed and mean); (7) verdict and variant count.
MULTIPLE TESTING: about 61 variants were tried in the bounce programme before batch 135; batch 135 adds its 7 (about
  68). These 6 arms (O-ALL, O-JB1, O-NOJB1, S3, S4, S3-PERM) raise it to about 74. A pass is taken seriously only with
  a full-sample bootstrap well above 0.99 (about 0.05 / 74 from 1, so about 0.999).
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide, and a new line goes
  to SHADOW first.
Usage: nice -n 10 python3 -I research/run_batch136.py > trader/research/batch136_out.txt
       B136_SMOKE=1 nice -n 10 python3 -I research/run_batch136.py   (counts only, about 40 days of 2016)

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
import run_batch133 as b133  # noqa: E402

b131 = b133.b131
b128, b123, b120 = b131.b128, b131.b123, b131.b120
b119, b116, b115, b112 = b131.b119, b131.b116, b131.b115, b131.b112
b108, b108d, b109 = b131.b108, b131.b108d, b131.b109
b107, b105 = b131.b107, b131.b105
PERIODS = b108.PERIODS
PNAMES = ("dev", "check", "hold")
SEED = 136
PERM_SEEDS = (13601, 13602, 13603, 13604, 13605)
MODE = "P400"
JB1 = b131.JB1
CID = "r-qqq-streak136"
OUT = os.path.join(b123.REPO, "trader", "research")
B133_OUT = os.path.join(OUT, "batch133_out.txt")
HANDOVER = os.path.join(b123.REPO, "trader", "desk", "HANDOVER.md")

WAIT_MAX = 30          # minutes after t for the delayed entry
MIN_RISK = 0.02        # skip when |fill - stop| <= this
F1_SLOPE = b128.F1_SLOPE
S_PAD, S_CAP = 0.02, 0.30
S_FIRST_START, S_LAST_START = 595, 890   # streak's last bar starts 09:55..14:50 (ends 10:00..14:55)
PERM_LAST = 895                          # 14:55
NMAX = 5
ARMS = ["O-ALL", "O-JB1", "O-NOJB1", "S3", "S4", "S3-PERM"]
PROGRAMME_BEFORE = 68
NEW_ARMS = 6

WAITS = {}             # arm -> cid -> {reason: count}
CUR = {"arm": None}


# ---------------------------------------------------------------- the engine

def plan(D, Bl, jj, side, S0, chk):
    """(j2, reason): the delayed entry index, or None with the skip reason."""
    B = D["B"]
    if jj >= len(B) or B[jj] is None:
        return None, "no bar at t"
    mt = B[jj]["m"]
    F, n = D["F"], len(B)
    j2 = None
    for x in D["f5"]:
        start = B[x["k"]]["m"] - 4
        if start < mt:
            continue
        e2 = x["k"] + 1
        if e2 >= F or e2 >= n or B[e2] is None or B[e2]["m"] > mt + WAIT_MAX:
            break
        if side * (x["c"] - x["o"]) < 0:
            j2 = e2
            break
    if j2 is None:
        return None, "no counter bar in 30 min"
    for i in range(jj, j2):
        b = Bl[i]
        if b is not None and ((side > 0 and b["l"] <= S0) or (side < 0 and b["h"] >= S0)):
            return None, "stop reached while waiting"
    if chk is not None:
        for i in range(jj, j2):
            if chk.get(i, side) != side:
                return None, "line no longer wants it"
    return j2, "waiting"


def note(cid, why, add=1):
    d = WAITS.setdefault(CUR["arm"], {}).setdefault(cid, {})
    d[why] = d.get(why, 0) + add


def ovl_wait(l, jj, side, S0, D):
    j2, why = plan(D, l["B"], jj, side, S0, l["chk"])
    note(l["c"]["cid"], "signals")
    if j2 is None:
        note(l["c"]["cid"], why)
        return
    l["pend"] = (j2, side, S0)
    note(l["c"]["cid"], "wait minutes", D["B"][j2]["m"] - D["B"][jj]["m"])


OVL_FILL_SRC = '''
        def ovl_fill(l, jj):
            _j2, side, S = l.pop("pend")
            cid = l["c"]["cid"]
            b = l["B"][jj]
            if b is None:
                note(cid, "no bar at fill")
                return
            if max(0.0, -realised) + RISK > DAY_LIMIT:
                note(cid, "day limit at fill")
                return
            P = b["o"]
            if side * (P - S) <= MIN_RISK + 1e-9:
                note(cid, "wrong side or risk <= 0.02 at fill")
                return
            q = int(math.floor(RISK / abs(P - S) + 1e-9))
            if q < 1:
                note(cid, "under 1 share")
                return
            open_(l, jj, P, S, q, side, b["t"])
            note(cid, "filled")

'''


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    reps = [
        # batch 131's replacements, unchanged (batch 128's three + the line's own realised P&L)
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
        ('"losers": 0, "blocked": set()', '"losers": 0, "lreal": 0.0, "blocked": set()'),
        ('            if tot < 0:\n                l["losers"] += 1\n',
         '            l["lreal"] += tot\n            if tot < 0:\n                l["losers"] += 1\n'),
        # batch 136: trade log carries the date and card id (reporting only)
        ('"pnl": tot, "half": l["halfinfo"]})', '"pnl": tot, "half": l["halfinfo"], "d": D["d"], "cid": l["c"]["cid"]})'),
        # batch 136 overlay: a signal of an "ovl" card starts a wait instead of an entry
        ('                return\n            open_(l, jj, P, S, q, side, E)\n',
         '                return\n            if c.get("ovl"):\n                ovl_wait(l, jj, side, S, D)\n'
         '                return\n            open_(l, jj, P, S, q, side, E)\n'),
        # the loop visits every minute while a line waits
        ('            if not any(l["pos"] for l in L):\n                k = bisect',
         '            if not any(l["pos"] or l.get("pend") for l in L):\n                k = bisect'),
        # the delayed fill comes first in its minute; a waiting line takes no new signal
        ('            if j < F or D["replay"]:\n                for l in L:\n                    c = l["c"]\n'
         '                    if l["pos"] or l["done"] or c["kind"] == "orb" or j not in l["ent"]:\n',
         '            if j < F or D["replay"]:\n                for l in L:\n'
         '                    if l.get("pend") and l["pend"][0] == j:\n                        ovl_fill(l, j)\n'
         '                for l in L:\n                    c = l["c"]\n'
         '                    if l["pos"] or l.get("pend") or l["done"] or c["kind"] == "orb" or j not in l["ent"]:\n'),
        ('                    if c["kind"] != "orb" or l["pos"] or l["done"] or j not in l["ent"]:\n',
         '                    if c["kind"] != "orb" or l["pos"] or l.get("pend") or l["done"] or j not in l["ent"]:\n'),
        ('        take_fn = None if M["take"] is None else', OVL_FILL_SRC.lstrip("\n") +
         '        take_fn = None if M["take"] is None else'),
    ]
    for old, new in reps:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk136(")
    ns = dict(vars(b108))
    ns.update({"entry_px": b131.entry_px131, "ovl_wait": ovl_wait, "note": note, "math": math, "MIN_RISK": MIN_RISK})
    exec(compile(src, "<sim_desk136>", "exec"), ns)
    return ns["sim_desk136"]


sim = _build_engine()


def run(arm, cards, gate, DAYS, log=None):
    CUR["arm"] = arm
    WAITS.pop(arm, None)
    return sim(cards, gate, DAYS, MODE, log)


# ---------------------------------------------------------------- 5-minute bars, streaks, F1

def bars5(D):
    """[(start minute, k, o, h, l, c, f1)] of today's 5-minute bars; f1 = +1 UP, -1 DOWN, 0 MID, None unknown."""
    B = D["B"]
    out = []
    for x in D["f5"]:
        f1 = None
        if x["e20d"] is not None and x["atr"]:
            sl = x["e20d"] / x["atr"]
            f1 = 1 if sl >= F1_SLOPE - 1e-12 else (-1 if sl <= -F1_SLOPE + 1e-12 else 0)
        out.append((B[x["k"]]["m"] - 4, x["k"], x["o"], x["h"], x["l"], x["c"], f1))
    return out


def streaks(b5):
    """[(signed streak length at each bar)]: +n up streak, -n down streak, 0 doji."""
    out = []
    prev_start, cur = None, 0
    for st, _k, o, _h, _l, c, _f in b5:
        col = 1 if c > o else (-1 if c < o else 0)
        if prev_start is None or st != prev_start + 5 or col == 0:
            cur = col
        elif cur != 0 and (cur > 0) == (col > 0):
            cur += col
        else:
            cur = col
        out.append(cur)
        prev_start = st
    return out


def streak_events(D, N):
    b5 = D["_b5"]
    sk = D["_sk"]
    B, F = D["B"], D["F"]
    ev = []
    for p, s in enumerate(sk):
        if abs(s) != N:
            continue
        st, k, _o, _h, _l, _c, f1 = b5[p]
        if not (S_FIRST_START <= st <= S_LAST_START):
            continue
        side = 1 if s < 0 else -1
        if f1 != side:
            continue
        e = k + 1
        if e >= F or e >= len(B) or B[e] is None:
            continue
        w = b5[p - N + 1:p + 1]
        raw = min(x[4] for x in w) - S_PAD if side > 0 else max(x[3] for x in w) + S_PAD
        S = capped_stop(side, B[e]["o"], raw)
        if S is None:
            continue
        ev.append((k, side, S))
    return ev


def capped_stop(side, P, raw):
    dist = side * (P - raw)
    if dist <= 0:
        return None
    dist = min(dist, P * S_CAP / 100.0)
    S = P - side * dist
    if abs(P - b107.cents_stop(S, side)) <= MIN_RISK + 1e-9 or side * (P - b107.cents_stop(S, side)) <= 0:
        return None
    return S


def perm_events(D, base_ev, rng):
    B, F = D["B"], D["F"]
    bym = {b["m"]: i for i, b in enumerate(B) if b is not None}
    b5 = {x[0]: x for x in D["_b5"]}
    ev = []
    for k, side, _S in base_ev:
        m = B[k + 1]["m"]
        lo = int(math.ceil((m - 570) / 5.0)) * 5 + 570
        choices = list(range(lo, PERM_LAST + 1, 5))
        if not choices:
            continue
        b = choices[int(rng.integers(len(choices)))]
        e = bym.get(b)
        w = [b5.get(b - 15), b5.get(b - 10), b5.get(b - 5)]
        if e is None or e < 1 or e >= F or any(x is None for x in w):
            continue
        raw = min(x[4] for x in w) - S_PAD if side > 0 else max(x[3] for x in w) + S_PAD
        S = capped_stop(side, B[e]["o"], raw)
        if S is None:
            continue
        ev.append((e - 1, side, S))
    return sorted(ev)


def add_events(DAYS):
    rngs = [np.random.default_rng(s) for s in PERM_SEEDS]
    for D in DAYS:
        D["_b5"] = bars5(D)
        D["_sk"] = streaks(D["_b5"])
        D["ev"]["b136_S3"] = streak_events(D, 3)
        D["ev"]["b136_S4"] = streak_events(D, 4)
        for i, rg in enumerate(rngs):
            D["ev"]["b136_P%d" % i] = perm_events(D, D["ev"]["b136_S3"], rg)


def line_card(src):
    return {"cid": CID, "name": "streak " + src, "kind": "enter", "src": src, "stop": ("index",), "sym": "QQQ",
            "chopline": True}


# ---------------------------------------------------------------- INFO

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def info(DAYS):
    obs = []   # (date, signed streak, f1, next return bp)
    for D in DAYS:
        b5, sk = D["_b5"], D["_sk"]
        for p in range(len(b5) - 1):
            if b5[p + 1][0] != b5[p][0] + 5 or sk[p] == 0:
                continue
            r = (b5[p + 1][5] / b5[p][5] - 1.0) * 1e4
            obs.append((D["d"], sk[p], b5[p][6], r))
    pers = [("dev", PERIODS[0]), ("check", PERIODS[1]), ("hold", PERIODS[2]), ("full", None)]
    print("(1) INFO: next 5-minute bar return (close to close, bp) after a streak of AT LEAST N same-colour bars")
    print("    (QQQ, regular hours, clock-aligned 5-minute bars, streaks inside the day; t = mean / (sd / sqrt n))")
    for pn, pr in pers:
        sel = [o for o in obs if pr is None or b105.in_p(o[0], pr)]
        print("   %s (%d bars with a next bar)" % (pn, len(sel)))
        print("     N | up streak: mean bp      t        n | down streak: mean bp      t        n | reversal bp (pooled)   t")
        for N in range(1, NMAX + 1):
            up = [o[3] for o in sel if o[1] >= N]
            dn = [o[3] for o in sel if o[1] <= -N]
            rev = [-x for x in up] + dn
            print("    %2d |        %+8.3f %7.2f %8d |          %+8.3f %7.2f %8d |       %+8.3f %7.2f" % (
                N, np.mean(up) if up else float("nan"), tstat(up), len(up),
                np.mean(dn) if dn else float("nan"), tstat(dn), len(dn),
                np.mean(rev) if rev else float("nan"), tstat(rev)))
    print()
    print("   INFO by F1 state at the streak's last bar: REVERSAL in bp (down streak: next return; up streak: minus the")
    print("   next return; > 0 = the next bar reverses). WITH = down streak in F1 UP or up streak in F1 DOWN (a dip in an")
    print("   up trend / a pop in a down trend); AGAINST = down streak in F1 DOWN or up streak in F1 UP; MID = F1 MID.")
    for pn, pr in pers:
        sel = [o for o in obs if (pr is None or b105.in_p(o[0], pr)) and o[2] is not None]
        print("   %s" % pn)
        print("     N | WITH: rev bp      t       n | AGAINST: rev bp      t       n | MID: rev bp      t       n")
        for N in range(1, NMAX + 1):
            cells = []
            for kind in ("with", "against", "mid"):
                xs = []
                for _d, s, f1, r in sel:
                    if abs(s) < N:
                        continue
                    sd = 1 if s > 0 else -1
                    if kind == "mid":
                        ok = f1 == 0
                    elif kind == "with":
                        ok = f1 == -sd
                    else:
                        ok = f1 == sd
                    if ok:
                        xs.append(-sd * r)
                cells.append((np.mean(xs) if xs else float("nan"), tstat(xs), len(xs)))
            print("    %2d |      %+8.3f %6.2f %7d |         %+8.3f %6.2f %7d |     %+8.3f %6.2f %7d" % (
                N, *cells[0], *cells[1], *cells[2]))
    print()


# ---------------------------------------------------------------- reporting helpers

def late_stats(log, DAYS_by_d, cids):
    """LATE (30-minute extreme to the fill) and stop distance: (QQQ pts late, QQQ pts stop, n QQQ, % late, % stop, n)."""
    lq, sq, lp, sp = [], [], [], []
    for x in log:
        if x["cid"] not in cids:
            continue
        D = DAYS_by_d[x["d"]]
        e, s, P = x["e"], x["side"], x["P"]
        tq = x["cid"] in TQ_CIDS
        Bl = D["TQ"] if tq else D["B"]
        w = [b for b in Bl[max(0, e - b124_RUN):e] if b is not None]
        if not w:
            continue
        ext = min(b["l"] for b in w) if s > 0 else max(b["h"] for b in w)
        late = s * (P - ext)
        stop = abs(P - x["S0"])
        lp.append(late / P * 100.0)
        sp.append(stop / P * 100.0)
        if not tq:
            lq.append(late)
            sq.append(stop)
    m = lambda a: float(np.mean(a)) if a else float("nan")
    return m(lq), m(sq), len(lq), m(lp), m(sp), len(lp)


b124_RUN = 30
TQ_CIDS = set()


def fails(p, dd, np_, ndd):
    out = [PNAMES[i] for i in range(3) if not p[i] > np_[i]]
    if dd > ndd:
        out.append("max DD")
    return out


def handover_newbase():
    """(total, maxDD) of NEWBASE as written in HANDOVER.md's batch 133 line."""
    try:
        txt = open(HANDOVER).read()
    except OSError:
        return None
    m = re.search(r"Batch 133 \(F1 dip-buy instead of JB-1\).*?\(vs NEWBASE \+([\d,]+)\), max DD [\d,]+ \(vs ([\d,]+)\)",
                  txt)
    if not m:
        return None
    return float(m.group(1).replace(",", "")), float(m.group(2).replace(",", ""))


def wait_text(arm, cids=None):
    w = WAITS.get(arm, {})
    tot = {}
    for cid, d in w.items():
        if cids is not None and cid not in cids:
            continue
        for k, v in d.items():
            tot[k] = tot.get(k, 0) + v
    if not tot:
        return "no waits"
    sig = tot.get("signals", 0)
    fil = tot.get("filled", 0)
    wm = tot.get("wait minutes", 0)
    waited = sig - sum(v for k, v in tot.items() if k in ("no counter bar in 30 min", "stop reached while waiting",
                                                            "line no longer wants it", "no bar at t"))
    parts = ["signals %d" % sig, "filled %d (%.1f%%)" % (fil, 100.0 * fil / (sig or 1))]
    for k in ("no counter bar in 30 min", "stop reached while waiting", "line no longer wants it",
              "wrong side or risk <= 0.02 at fill", "day limit at fill", "under 1 share", "no bar at fill",
              "no bar at t"):
        if tot.get(k):
            parts.append("%s %d" % (k, tot[k]))
    parts.append("avg wait %.1f min" % (wm / (waited or 1)))
    return ", ".join(parts)


def lstat(rows):
    n = len(rows)
    t = sum(r[3] for r in rows)
    return n, b120.won(rows), t, t / (n or 1)


# ---------------------------------------------------------------- arms

def arm_cards(arm, nb_cards):
    if arm == "O-ALL":
        return [dict(c, ovl=True) for c in nb_cards]
    if arm == "O-JB1":
        return [dict(c, ovl=True) if c["cid"] == JB1 else c for c in nb_cards]
    if arm == "O-NOJB1":
        return [dict(c, ovl=True) if c["cid"] != JB1 else c for c in nb_cards]
    if arm == "S3":
        return nb_cards + [line_card("b136_S3")]
    if arm == "S4":
        return nb_cards + [line_card("b136_S4")]
    raise ValueError(arm)


def affected(arm, all_cids):
    if arm == "O-ALL":
        return set(all_cids)
    if arm == "O-JB1":
        return {JB1}
    if arm == "O-NOJB1":
        return set(all_cids) - {JB1}
    return {CID}


def setup(lo=None, hi=None):
    DAYS, spec, names = b133.prepare(lo, hi)
    nb_cards, ngate = spec["NEWBASE"]
    cg = b120.chopline_gate(ngate)
    add_events(DAYS)
    for c in nb_cards:
        if c["sym"] == "TQQQ":
            TQ_CIDS.add(c["cid"])
    names = dict(names)
    names[CID] = "streak line"
    return DAYS, nb_cards, cg, names


def smoke():
    DAYS, nb_cards, cg, _names = setup(dt.date(2016, 4, 1), dt.date(2016, 5, 27))
    print("SMOKE (code check, counts only, %d days %s..%s)" % (len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    for src in ("b136_S3", "b136_S4") + tuple("b136_P%d" % i for i in range(len(PERM_SEEDS))):
        ev = [x for D in DAYS for x in D["ev"][src]]
        print("   events %-9s %4d (longs %d, shorts %d)" % (src, len(ev), sum(1 for x in ev if x[1] > 0),
                                                         sum(1 for x in ev if x[1] < 0)))
    lg = []
    nb = run("NEWBASE", nb_cards, cg, DAYS, lg)
    print("   NEWBASE trades %d, log %d, waits %s" % (len(nb), len(lg), WAITS.get("NEWBASE")))
    for arm in ARMS[:5]:
        lg = []
        rows = run(arm, arm_cards(arm, nb_cards), cg, DAYS, lg)
        ac = affected(arm, {c["cid"] for c in nb_cards})
        early = 0
        for x in lg:
            if x["cid"] == CID and not (600 <= [D for D in DAYS if D["d"] == x["d"]][0]["B"][x["e"]]["m"] <= 895):
                early += 1
        print("   %-8s trades %5d (affected lines %d) | entries of the new line outside 10:00..14:55: %d | %s" % (
            arm, len(rows), sum(1 for r in rows if r[6] in ac), early, wait_text(arm)))
    for i in range(len(PERM_SEEDS)):
        rows = run("S3-PERM", nb_cards + [line_card("b136_P%d" % i)], cg, DAYS)
        print("   S3-PERM seed %d trades %d (line %d)" % (PERM_SEEDS[i], len(rows), sum(1 for r in rows if r[6] == CID)))


def main():
    DAYS, nb_cards, cg, names = setup()
    DAYS_by_d = {D["d"]: D for D in DAYS}
    all_cids = [c["cid"] for c in nb_cards]
    print("Batch 136: fast-alpha entry timing (wait for one counter-colour 5-minute bar) and a streak bounce line,"
          " vs NEWBASE.")
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    # NEWBASE: the reference gate (cg passes every NEWBASE card to ngate: none carries "chopline")
    nlog = []
    nb = run("NEWBASE", nb_cards, cg, DAYS, nlog)
    ref = b133.ref_row(B133_OUT, "NEWBASE")
    ok, txt = b131.same_as(ref, nb)
    print("(0a) REPRODUCTION CHECK NEWBASE vs batch 133's NEWBASE row %s: %s -> %s" % (
        ref, txt, "same" if ok else "FAILED CHECK"))
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    hv = handover_newbase()
    ok2 = hv is not None and abs(ntot - hv[0]) <= 1 and abs(ndd - hv[1]) <= 1
    print("(0b) REPRODUCTION CHECK NEWBASE vs HANDOVER.md's NEWBASE figures (total, maxDD) %s: $%+.0f, maxDD %.0f -> %s"
          % (hv, ntot, ndd, "same" if ok2 else "FAILED CHECK"))
    if WAITS.get("NEWBASE"):
        print("FAILED CHECK: NEWBASE recorded overlay waits %s" % WAITS["NEWBASE"])
        ok = False
    sys.stdout.flush()
    if not (ok and ok2):
        print("STOP: NEWBASE does not reproduce; no arm run.")
        return
    print()
    info(DAYS)
    sys.stdout.flush()

    res, logs = {}, {}
    for arm in ARMS[:5]:
        lg = []
        res[arm] = run(arm, arm_cards(arm, nb_cards), cg, DAYS, lg)
        logs[arm] = lg
        print("   ran %s" % arm)
        sys.stdout.flush()
    perm = []
    for i in range(len(PERM_SEEDS)):
        lg = []
        rows = run("S3-PERM", nb_cards + [line_card("b136_P%d" % i)], cg, DAYS, lg)
        perm.append((rows, lg))
        print("   ran S3-PERM seed %d" % PERM_SEEDS[i])
        sys.stdout.flush()
    print()

    print("(2) SIGNALS AND OVERLAY WAITS")
    for src in ("b136_S3", "b136_S4"):
        ev = [x for D in DAYS for x in D["ev"][src]]
        dist = [abs(DAYS_by_d[D["d"]]["B"][x[0] + 1]["o"] - x[2]) for D in DAYS for x in D["ev"][src]]
        print("   %s signals %d (longs %d, shorts %d) | stop distance pts min %.3f median %.3f max %.3f" % (
            src[5:], len(ev), sum(1 for x in ev if x[1] > 0), sum(1 for x in ev if x[1] < 0),
            min(dist) if dist else 0, float(np.median(dist)) if dist else 0, max(dist) if dist else 0))
    pe = [len([x for D in DAYS for x in D["ev"]["b136_P%d" % i]]) for i in range(len(PERM_SEEDS))]
    print("   S3-PERM events per seed %s (S3 signals that kept an entry after the random draw)" % pe)
    for arm in ARMS[:3]:
        print("   %-8s all affected lines: %s" % (arm, wait_text(arm)))
        for cid in sorted(WAITS.get(arm, {})):
            print("   %-8s    %-16s %s" % ("", names.get(cid, cid), wait_text(arm, {cid})))
    print()

    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    np_ = b112.per(nb)
    print("(3) DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s | %8s | %s" % (
        "arm", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold", "$/trade",
        "fails on"))
    print(b123.row("NEWBASE", nb)[2] + " base  |             | %+8.2f |" % (ntot / len(nb)))
    verdict = {}
    for arm in ARMS:
        if arm == "S3-PERM":
            prow = [b112.per(r) for r, _ in perm]
            p = [float(np.mean([x[i] for x in prow])) for i in range(3)]
            dd = float(np.mean([b108d.maxdd([r[3] for r in rs]) for rs, _ in perm]))
            n = float(np.mean([len(rs) for rs, _ in perm]))
            tot = float(np.mean([sum(r[3] for r in rs) for rs, _ in perm]))
            wn = float(np.mean([b120.won(rs) for rs, _ in perm]))
            dd_ = np.mean([b108.daily(rs, dates) for rs, _ in perm], axis=0)
            diff = dd_ - nbd
            head = "%-22s %6.0f %6.1f %+10.0f %8.0f | %+9.0f %+9.0f %+9.0f |" % (
                "S3-PERM (mean of 5)", n, wn, tot, dd, p[0], p[1], p[2])
            per_t = tot / (n or 1)
        else:
            rows = res[arm]
            p, dd, head = b123.row(arm, rows)
            diff = b108.daily(rows, dates) - nbd
            per_t = sum(r[3] for r in rows) / (len(rows) or 1)
        f = fails(p, dd, np_, ndd)
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        verdict[arm] = (not f, f, bs, bh, p, dd)
        print(head + " %-5s | %5.3f %5.3f | %+8.2f | %s%s" % (
            "PASS" if not f else "fail", bs, bh, per_t, ", ".join(f) if f else "-",
            "  could be luck" if (not f and bs < 0.90) else ""))
    sys.stdout.flush()
    print()
    print("   difference vs NEWBASE: arm | dev | check | hold | total | maxDD")
    for arm in ARMS:
        _ok, _f, _bs, _bh, p, dd = verdict[arm]
        print("   %-8s %+9.0f %+9.0f %+9.0f %+10.0f %+8.0f" % (
            arm, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], sum(p) - sum(np_), dd - ndd))
    print()

    print("(4) AFFECTED LINES: trades, won %, $ and net per trade, arm vs NEWBASE's same lines")
    for arm in ARMS[:5]:
        ac = affected(arm, all_cids)
        a = [r for r in res[arm] if r[6] in ac]
        b = [r for r in nb if r[6] in ac]
        n1, w1, t1, pt1 = lstat(a)
        n0, w0, t0, pt0 = lstat(b)
        print("   %-8s lines %d trades, won %.1f%%, $%+.0f, $/trade %+.2f (dev / check / hold %+.0f / %+.0f / %+.0f) |"
              " NEWBASE same lines %d trades, won %.1f%%, $%+.0f, $/trade %+.2f" % (
                  arm, n1, w1, t1, pt1, *b112.per(a), n0, w0, t0, pt0))
        if arm in ("S3", "S4"):
            lo_ = [r for r in a if r[2] > 0]
            sh_ = [r for r in a if r[2] < 0]
            print("   %-8s    longs %d $%+.0f, shorts %d $%+.0f | exits %s | other lines vs NEWBASE $%+.0f" % (
                "", len(lo_), sum(r[3] for r in lo_), len(sh_), sum(r[3] for r in sh_), b119.exits(a),
                sum(r[3] for r in res[arm] if r[6] != CID) - ntot))
        if arm.startswith("O-"):
            for cid in all_cids:
                if cid not in ac:
                    continue
                a1 = [r for r in a if r[6] == cid]
                b1 = [r for r in b if r[6] == cid]
                print("   %-8s    %-16s %5d trades won %5.1f%% $%+8.0f ($/tr %+7.2f) | NEWBASE %5d won %5.1f%% $%+8.0f"
                      " ($/tr %+7.2f)" % ("", names.get(cid, cid), *lstat(a1), *lstat(b1)))
            other = [r for r in res[arm] if r[6] not in ac]
            if other:
                print("   %-8s    unaffected lines vs NEWBASE $%+.0f" % (
                    "", sum(r[3] for r in other) - sum(r[3] for r in nb if r[6] not in ac)))
    pl = [[r for r in rs if r[6] == CID] for rs, _ in perm]
    print("   S3-PERM  line (mean of 5 seeds) %.0f trades, won %.1f%%, $%+.0f, $/trade %+.2f | per seed $ %s" % (
        np.mean([len(x) for x in pl]), np.mean([b120.won(x) for x in pl]), np.mean([sum(r[3] for r in x) for x in pl]),
        np.mean([sum(r[3] for r in x) / (len(x) or 1) for x in pl]),
        ", ".join("%+.0f" % sum(r[3] for r in x) for x in pl)))
    print()

    print("(5) LATE MEASURE: points already moved from the 30-minute extreme to the fill, vs the stop distance")
    print("    (affected lines' desk trades; pts = QQQ lines only; % = all lines incl. TQQQ)")
    for arm in ARMS[:5]:
        ac = affected(arm, all_cids)
        la = late_stats(logs[arm], DAYS_by_d, ac)
        lb = late_stats(nlog, DAYS_by_d, ac)
        print("   %-8s LATE %.3f pts, stop %.3f pts, LATE/stop %.2f (n %d) | %.3f%% vs stop %.3f%% (n %d)" % (
            arm, la[0], la[1], la[0] / la[1] if la[1] else float("nan"), la[2], la[3], la[4], la[5]))
        if arm.startswith("O-"):
            print("   %-8s NEWBASE same lines: LATE %.3f pts, stop %.3f pts, LATE/stop %.2f (n %d) | %.3f%% vs stop"
                  " %.3f%% (n %d) | change in LATE %+.3f pts (%+.3f%%)" % (
                      "", lb[0], lb[1], lb[0] / lb[1] if lb[1] else float("nan"), lb[2], lb[3], lb[4], lb[5],
                      la[0] - lb[0], la[3] - lb[3]))
    lp = [late_stats(lg, DAYS_by_d, {CID}) for _rs, lg in perm]
    print("   S3-PERM  LATE %.3f pts, stop %.3f pts (mean of 5 seeds)" % (
        np.mean([x[0] for x in lp]), np.mean([x[1] for x in lp])))
    allb = late_stats(nlog, DAYS_by_d, set(all_cids))
    print("   NEWBASE all lines: LATE %.3f pts, stop %.3f pts, LATE/stop %.2f (n %d)" % (
        allb[0], allb[1], allb[0] / allb[1] if allb[1] else float("nan"), allb[2]))
    print()

    print("(6) S3 / S4 LINE vs RANDOM ENTRY (S3-PERM): line $ and $/trade")
    s3 = [r for r in res["S3"] if r[6] == CID]
    s4 = [r for r in res["S4"] if r[6] == CID]
    for nm, x in (("S3", s3), ("S4", s4)):
        n, w, t, pt = lstat(x)
        beat = sum(1 for y in pl if t > sum(r[3] for r in y))
        print("   %s line %d trades won %.1f%% $%+.0f ($/tr %+.2f; dev / check / hold %+.0f / %+.0f / %+.0f) | beats"
              " %d of 5 PERM seeds' line $ (PERM mean $%+.0f)" % (nm, n, w, t, pt, *b112.per(x), beat,
                                                                 np.mean([sum(r[3] for r in y) for y in pl])))
    print()

    passing = [a for a in ARMS if verdict[a][0] and a != "S3-PERM"]
    total_n = PROGRAMME_BEFORE + NEW_ARMS
    if passing:
        v = "passing: %s" % ", ".join("%s (boot %.3f%s)" % (
            a, verdict[a][2], ", could be luck" if verdict[a][2] < 0.90 else "") for a in passing)
    else:
        v = "no arm passes"
    print("(7) VERDICT (frozen rule): %s. S3-PERM is the random baseline (%s). Nothing is approved by this batch." % (
        v, "it would pass the same rule" if verdict["S3-PERM"][0] else "fails the same rule"))
    for a in ARMS:
        print("   %-8s %s%s" % (a, "PASS" if verdict[a][0] else "fail", "" if verdict[a][0] else
                               " (fails on: %s)" % ", ".join(verdict[a][1])))
    print("   Multiple testing: these %d arms raise the bounce programme to about %d tries (about 61 before batch 135,"
          " its 7, these %d). A pass needs a full-sample bootstrap well above 0.99 (about 0.999) to be taken"
          " seriously." % (NEW_ARMS, total_n, NEW_ARMS))


if __name__ == "__main__":
    if os.environ.get("B136_SMOKE"):
        smoke()
    else:
        main()
