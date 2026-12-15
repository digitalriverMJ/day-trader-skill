"""Batch 129: THE FAILURE-TEST FAMILY FOR JOSE'S CHOPPY-MARKET BOUNCE (a structural level breaks, the break fails, price
comes back). Jose, Tue 15 Dec 2026: catch the bounces in a choppy market (buy when the sellers are finished at the
bottom, short the mirror at the top), researched back to 2016. Batches 126 and 127 (run_batch126.py, run_batch127.py)
found that Bollinger band bounces on 1-minute bars, with any candle trigger or indicator filter, have no edge (the move
after entry is about zero). The outside research (research_notes/Choppy market intraday strategies/, outside git)
says the practitioner lead is the FAILURE TEST of a structural level (Brooks second entry, Wyckoff test, Raschke's
Turtle Soup Plus One, Dalton's look-below-and-fail of a balance area) and that reversal shows up inside the normal
"noise area"; the in-house review (trader/research/bounce_review.md) names the double bottom / second test (batch 93
D) as the one structural lead and batch 81b F (failed breakout back to yesterday's POC) as a near miss. This batch
tests that family, not band fades.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, research/jb1_bb.py, a
card file or a scheduled task. THESE RULES, VARIANTS, PARAMETER VALUES, PERIODS AND THE PASS RULE WERE WRITTEN AND
COMMITTED BEFORE THE FIRST RUN. Any later change is added below as a labelled AMENDMENT, committed before the re-run.
Before the commit, the code was only checked with the B129_SMOKE switch below, which prints signal COUNTS for a few
months and no outcome of any kind (no price after a signal, no P&L).

ENGINE, DATA, PERIODS: batch 126's (run_batch126.py, imported). Engine = batch 120's sim_desk120 (P400: each line its
own take at +$400 open profit; keeper arm at +$200, lock +$100, then trail 0.5%; $100 risk at the line's own stop,
shares = floor(100 / |entry - stop|), stop rounded to the cent toward the entry; 1 cent a share a side; flat at the
open of the 15:54 minute; the $750 daily loss limit on new entries, shared by every line), rebuilt here from batch
108's sim_desk source with batch 120's one replacement plus FOUR additions that act only on a card carrying the new
keys or on an event carrying a dict instead of a stop price (no NEWBASE card or event does, so NEWBASE is untouched;
the reproduction check proves it):
  stop entry  the event's dict carries "lvl": the fill is in the 1-minute bar the event names (the first bar whose high,
              for a short the low, reaches lvl), at lvl, or at that bar's open when the open is already beyond lvl
              (long max(lvl, open), short min(lvl, open)). With no "lvl" the fill is that bar's open (a market entry).
              The stop is checked in the fill minute as the engine does for every entry (a minute reaching both the
              fill and the stop counts as a stop-out).
  target      the dict's "tgt": a resting limit exit for the WHOLE position at that price, fixed at entry: filled at
              tgt when a later minute's high (short: low) reaches it, or at a minute's open when the open is already
              beyond it; it replaces the +$400 take when it is nearer (label "target"). The stop is checked first in
              a minute, as the engine does for the take.
  time exit   the dict's "tx": the 1-minute index at whose open the line, if still in that trade, exits at that open
              (label "time"); checked before the open-through-stop check.
  maxtr       the card takes no new entry once it has made maxtr entries that day (2 for every variant here: Brooks'
              "no third attempt").
Data: run_batch88.load (cached RESEARCH_DATA, no new download), trade days = run_batch107.build_days, the 5-minute
ATR from run_batch120.prep_reads. PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out
2024-01-01..end.

COMPARISON DESK: NEWBASE = batch 126's NEWBASE: batch 120's BASE (batch 108's ten lines with no daily trade limits +
JB-1 v6, P400, batch 115's live_gate) with JB-1 taking no new entry while the CHOP read is on (run_batch116.make_gate,
block "XONLY", scope JB-1). REPRODUCTION CHECK (printed first): NEWBASE run with this batch's engine must give batch
126's NEWBASE row exactly (trades equal; total, max drawdown, dev, check and hold-out each within $1), read from
trader/research/batch126_out.txt. If it does not, the script prints FAILED CHECK and stops; no variant is run.

THE NEW LINE (card id r-qqq-fail129), added to NEWBASE one variant at a time, not gated by Rule One (batch 120's
chopline_gate around NEWBASE's gate), as batches 126 / 127. $100 risk, the live keeper exit unless stated, flat by
15:54, at most 2 entries a day (maxtr), one position at a time (a signal while in a position is ignored; re-entry
after an exit allowed), the desk's $750 daily limit applies. Entry (fill) minute 10:30..15:29 and before the 15:54
minute. NO CHOP GATE: our chop read fires on most days, so every variant runs on EVERY trade day, and the line's
trades are reported split by the CHOP read (batch 116's XONLY: 4 or more VWAP crosses in the previous 60 closed
1-minute bars, false before 10:30) on / off at the entry minute.
STOP RULE (every variant): the variant's structural stop price, then its distance from the fill held between 0.15%
and 0.40% of the fill (a closer stop is widened to 0.15%, a wider one is placed at 0.40%), rounded to the cent by the
engine. A target already reached at the fill (long fill >= tgt, short fill <= tgt) means no trade.

BARS AND READS (QQQ regular-session 1-minute bars; a value is read at the close of the bar it belongs to, and the
entry is later; no look-ahead):
  5-minute bars: today's 1-minute bars grouped by (minute - 570) // 5 (every research trade day has all 390 minutes,
    so every group is complete); open, high, low, close, volume = sum of the five 1-minute volumes; its signal index k
    = its last 1-minute bar; a market entry is at the open of 1-minute bar k + 1.
  ATR14 (5-minute): run_batch120.atr14 (simple mean of the true ranges of the last 14 completed 5-minute bars,
    yesterday's last bars filling in), read at the close of the bar (its minute 575 + 5q).
  VWAP: run_batch88.dix.vwap_line on today's bars (hlc3, from 09:30), the value at the signal bar k.
  Previous sessions: the research data's sessions in date order (an early-close session counts as a session).
    Yesterday's low YL, high YH: of the previous session. Value areas: batch 81's code reused unchanged
    (run_batch81.rows_from_bars: $0.05 rows, each 1-minute bar's volume spread over its range;
    run_batch81.value_area: POC = the row with most volume, value area grown to 70% of the volume).
    Yesterday's POC = the previous session's POC (as batch 81b F).
  NOISE AREA (Zarattini-Aziz-Barbon style, as the brief): sigma(m) = the mean of |close at minute m / open - 1| over
    the previous 14 sessions (run_batch88.dix.moves and dix.sigma_from(history, 14, 10), Card 2's helpers); band =
    today's 09:30 open x (1 - sigma(m)) .. open x (1 + sigma(m)), m = the signal bar's minute (dix.minute_of: 1 for
    the 09:30 bar). INSIDE = the failed level lies inside the band (a missing sigma = no trade).
  NR SKIP: the previous session's range (high - low) is the smallest of the last 4 sessions (NR4) or of the last 7
    (NR7), ties counting, or it is an inside day (its high <= the session before's high AND its low >= that low).

THE FOUR FAMILIES (long side described; the short is the exact mirror: high / low, above / below swapped):
  SE  SECOND ENTRY AT THE DAY'S LOW (Brooks + Wyckoff, practitioner candidate 1; numbers from the in-house W-1 rule in
      the bounce review). At 5-minute bar b of today (b >= 6), with a = the earliest of today's bars 0..b-1 holding
      their lowest low L1 (the first low = the day's low so far):
        b - a >= 6 (at least 30 minutes between the two lows);
        |low[b] - L1| <= 0.25 x ATR14 at b's close (the second low, a little above or below the first);
        the neck: max high of bars a+1..b-1 >= L1 + 1.0 x ATR14 (a real first bounce that failed);
        location: close[b] in the bottom third of the day's range so far (close[b] <= Ld + (Hd - Ld) / 3, Hd, Ld =
          today's high / low through bar b);
        volume: the second low on lower volume: volume[b] < volume[a] (sums of the 1-minute volumes);
        the signal bar closed in its upper half: close[b] >= (high[b] + low[b]) / 2.
      Entry: a buy stop at high[b] + 0.01 (rounded up to the cent), valid for the 3 five-minute bars after b (the
      1-minute bars k+1..k+15); cancelled if a 1-minute low reaches the protective stop before the fill.
      Stop: min(L1, low[b]) - 0.01 (then the stop rule). Time exit: with q = the 5-minute bar of the fill minute, if
      no 1-minute high in the 3 five-minute bars after q exceeds high[q], the trade exits at the open of the first
      minute after them (tx); otherwise the keeper.
      Mirror short at the day's high: a = earliest bar with the highest high H1; |high[b] - H1| <= 0.25 ATR; the
      neck min low of a+1..b-1 <= H1 - 1.0 ATR; close[b] in the top third; volume[b] < volume[a]; close[b] <=
      the bar's midpoint; sell stop at low[b] - 0.01 (rounded down); stop max(H1, high[b]) + 0.01.
  TS  TURTLE SOUP PLUS ONE on 5-minute bars (Raschke). One continuous series of 5-minute bars across the trade days.
      Bar b (today's): oldlow = the lowest low of the 20 bars before b; p = the latest of them holding it; b - p >= 4
      (the old low at least 4 bars old); low[b] < oldlow and close[b] < oldlow (the bar CLOSES below the old low).
      Entry: next bar, a buy stop at oldlow (rounded up to the cent), valid for the next 5-minute bar only (1-minute
      bars k+1..k+5). Stop: one cent under the new low = min(low[b], the 1-minute lows after b before the fill
      minute) - 0.01. Skipped on a day after an NR4 / NR7 / inside day (NR SKIP). Mirror short at a new 20-bar high
      closing above the old high, sell stop at the old high (rounded down).
  LBF LOOK-BELOW-AND-FAIL OF A MULTI-DAY BALANCE (Dalton / ShadowTrader). Balance of the last N sessions (N = 3 or 5):
      the overlap of their session ranges (the brief's first definition): BL = the highest of their lows, BH = the
      lowest of their highs; no overlap (BL >= BH) = no balance that day. Target = the POC of the N sessions'
      combined volume profile (their batch 81 rows summed, batch 81's value_area) when it lies strictly inside
      BL..BH, else the midpoint (BL + BH) / 2. (Design note before the commit, structure only, no outcome looked
      at: the overlap of the 70% VALUE AREAS exists on only 451 (N = 3) and 37 (N = 5) of 2,751 sessions, against
      1,539 and 489 for the range overlap, so the range overlap is used for both N.)
      Long: today's open >= BL; the probe starts at the first 1-minute bar whose low < BL (t0); the first 5-minute
      bar (from t0's bar on) that closes above BL ends the probe: a signal when that bar's close time (its last
      minute + 1) is at most t0 + 30 minutes, else no signal; either way the next 1-minute low below BL starts a new
      probe. Entry at the open of the next 1-minute bar (market). Stop: the excursion low (lowest low from t0 to
      the signal bar) - 0.01. Exit at the target (resting limit), else the keeper. Mirror short above BH.
  FBY FAILED BREAK OF YESTERDAY'S LOW / HIGH. As LBF with the level = YL, a break = a 1-minute low <= YL x (1 -
      0.0005) (at least 0.05% through), the probe ends at the first 5-minute close back above YL (a signal when
      within 30 minutes of the break minute), today's open >= YL required. Entry next 1-minute open. Stop: the
      excursion low (from the break minute to the signal bar) - 0.01. Target: yesterday's POC (batch 81b's), else
      the keeper. Mirror short: YH, a high >= YH x 1.0005, close back below YH, open <= YH.
  NOISE GATE: the signal is taken only when the failed level is INSIDE the noise area at the signal bar's minute: SE:
      the first low L1 (short H1); FBY: YL (short YH).

VARIANTS (exactly these ten, every day, maxtr 2, stop rule above):
   1. SE-KEEP    SE, time exit, keeper.
   2. SE-VWAP    SE, time exit, plus the whole position exits at VWAP (a resting limit at the session VWAP of the
                 signal bar b, fixed at entry). The practitioner rule is "half off at VWAP"; this engine has no
                 per-line half exit outside the take, so the WHOLE position exits there (said so in the report).
                 A signal whose fill is already at or past that VWAP is skipped.
   3. SE-NOISE   SE-KEEP with the noise gate.
   4. TS-KEEP    TS, keeper.
   5. TS-VWAP    TS, plus the whole position exits at the VWAP of the signal bar b (resting limit, fixed at entry).
   6. LBF3       LBF, balance of the last 3 sessions, target, else keeper.
   7. LBF5       LBF, balance of the last 5 sessions, target, else keeper.
   8. FBY-POC    FBY, target yesterday's POC, else keeper.
   9. FBY-KEEP   FBY, keeper only (no target; the review's "let the keeper run" lesson against 81b's small wins).
  10. FBY-NOISE  FBY-POC with the noise gate.
PARAMETER VALUES: all fixed above, taken from the brief and the notes (0.25 ATR, 6 bars and 1 ATR neck from the
  review's W-1; 20 / 4 bars from Turtle Soup; 3 / 5 sessions and 30 minutes from the brief; 0.05% from the brief).
  Judgment where the notes gave none: SE's buy-stop cancel at the protective stop, the definition of "no new high"
  (a 1-minute high above the fill bar's 5-minute high within the next 3 five-minute bars), LBF's open >= BL and
  FBY's open >= YL (the break has to come from inside), the POC-inside-else-midpoint target rule, maxtr 2.

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats NEWBASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  NEWBASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference
  vs NEWBASE, blocks of 20 trade days, 1,000 draws, seed 129, one generator drawn in variant order (full then hold per
  variant); share of draws ahead, full sample and hold-out; a pass under 0.90 full sample is flagged "could be luck".
REPORTED, in this order: (1) MOVE-AFTER SCREEN per variant on every signal (after the entry window and the stop rule,
  before the desk; one per fill minute and side): the move in the trade direction from the fill price to the close of
  the minute fill + 15 / 30 / 60 minutes (the last bar of the day when later), mean QQQ points and % > 0; longs /
  shorts; +30m per period. (2) the desk table: desk trades, won %, desk total, max drawdown, dev / check / hold-out,
  PASS / fail, bootstrap. (3) per variant: the line's own trades inside the desk (count, won %, total, longs /
  shorts), split by the CHOP read on / off at the entry minute, exits, the move after entry on the traded entries.
  (4) a summary table. (5) DEV-ONLY RANKING by the desk's dev total. (6) BEST VARIANT (highest desk total): year by
  year line $ and desk vs NEWBASE. (7) the number of variants run in this batch and in the bounce programme.
A PASS is evidence only: nothing is approved here; a winner goes to SHADOW first and to paper only if Jose or Major
decide.
Usage: nice -n 10 python3 -I research/run_batch129.py > trader/research/batch129_out.txt
       B129_SMOKE=1 nice python3 -I research/run_batch129.py   (signal counts only, first months; no outcome)

AMENDMENTS: none.
"""
import inspect
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_batch126 as b126  # noqa: E402
import run_batch81 as b81  # noqa: E402

b123 = b126.b123
b120 = b126.b120
b119, b116, b115, b112 = b126.b119, b126.b116, b126.b115, b126.b112
b108, b108d, b109 = b126.b108, b126.b108d, b126.b109
b107, b105, b106, b95, b88 = b126.b107, b126.b105, b126.b106, b126.b95, b126.b88
dix = b88.dix
PERIODS = b108.PERIODS
SEED = 129
MODE = "P400"
B126_OUT = os.path.join(b123.REPO, "trader", "research", "batch126_out.txt")

CID = "r-qqq-fail129"
MAXTR = 2
FIRST_M, LAST_M = 630, 930
MIN_PCT, MAX_PCT = 0.15, 0.40
SE_GAP, SE_TOL, SE_NECK, SE_LIFE, SE_TX = 6, 0.25, 1.0, 15, 3
TS_N, TS_AGE, TS_LIFE = 20, 4, 5
FB_PCT, FB_WIN = 0.0005, 30
PROGRAMME_BEFORE = 30   # variants tried in the bounce programme before batch 128 and this batch (batches 126, 127)

# name: (family, exit, noise gate, balance N)
VARIANTS = [
    ("SE-KEEP", "SE", "KEEP", False, None),
    ("SE-VWAP", "SE", "VWAP", False, None),
    ("SE-NOISE", "SE", "KEEP", True, None),
    ("TS-KEEP", "TS", "KEEP", False, None),
    ("TS-VWAP", "TS", "VWAP", False, None),
    ("LBF3", "LBF", "TGT", False, 3),
    ("LBF5", "LBF", "TGT", False, 5),
    ("FBY-POC", "FBY", "TGT", False, None),
    ("FBY-KEEP", "FBY", "KEEP", False, None),
    ("FBY-NOISE", "FBY", "TGT", True, None),
]


def card(v):
    return {"cid": CID, "name": v[0], "kind": "enter", "src": "b129_%s" % v[0], "stop": ("index",), "sym": "QQQ",
            "chopline": True, "maxtr": MAXTR}


# ---------------------------------------------------------------- the engine (batch 120's plus four additions)

def entry_px129(card_, D, e, side):
    x = D.get("_istop")
    if not isinstance(x, dict):
        return b107.entry_px(card_, D, e, side)
    B = D["B"]
    if B[e] is None:
        return None
    o = B[e]["o"]
    lvl = x.get("lvl")
    P = o if lvl is None else (max(lvl, o) if side > 0 else min(lvl, o))
    S = b107.cents_stop(x["stop"], side)
    if (P - S) * side <= 0:
        return None
    q = int(math.floor(b107.RISK / abs(P - S) + 1e-9))
    if q < 1:
        return None
    return B, P, S, q


def x129(l, D):
    x = D.get("_istop")
    l["tx"], l["tkwhy"] = None, None
    if not isinstance(x, dict):
        return
    l["tx"] = x.get("tx")
    t = x.get("tgt")
    if t is not None and (l["tk"] is None or l["side"] * (t - l["tk"]) < 0):
        l["tk"], l["tkwhy"] = t, "target"


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    reps = [
        ('tk = None if M["take"] is None else P + side * M["take"] / q',
         'tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q'),
        ("            open_(l, jj, P, S, q, side, E)\n",
         "            open_(l, jj, P, S, q, side, E)\n            x129(l, D)\n"),
        ('        def attempt(l, jj, side, istop):\n            c = l["c"]\n',
         '        def attempt(l, jj, side, istop):\n            c = l["c"]\n'
         '            if c.get("maxtr") and l["ntr"] >= c["maxtr"]:\n                return\n'),
        ('                if b is None or j <= l["e"]:\n                    continue\n                if l["chk"]',
         '                if b is None or j <= l["e"]:\n                    continue\n'
         '                if l.get("tx") is not None and j >= l["tx"]:\n'
         '                    close(l, j, b["o"], "time")\n                    continue\n                if l["chk"]'),
        ('close(l, jj, x, "take")', 'close(l, jj, x, l.get("tkwhy") or "take")'),
    ]
    for old, new in reps:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk129(")
    ns = dict(vars(b108))
    ns["entry_px"] = entry_px129
    ns["x129"] = x129
    exec(compile(src, "<sim_desk129>", "exec"), ns)
    return ns["sim_desk129"]


sim = _build_engine()


# ---------------------------------------------------------------- day context (previous sessions)

def tuples(bars):
    return [(b["t"], b["o"], b["h"], b["l"], b["c"], b["v"]) for b in bars]


def day_context(days):
    """{date: context} from the sessions before each date (no look-ahead)."""
    srt = sorted(days)
    rows, vas, rng, hist = [], [], [], []
    hl = []
    out = {}
    for d in srt:
        bars = days[d]
        c = {}
        if hl:
            c["yh"], c["yl"] = hl[-1]
            c["ypoc"] = vas[-1]["poc"] if vas[-1] else None
            last = [h - lo for h, lo in hl]
            r = last[-1]
            nr4 = len(last) >= 4 and r <= min(last[-4:]) + 1e-12
            nr7 = len(last) >= 7 and r <= min(last[-7:]) + 1e-12
            ins = len(hl) >= 2 and hl[-1][0] <= hl[-2][0] + 1e-12 and hl[-1][1] >= hl[-2][1] - 1e-12
            c["nrskip"] = bool(nr4 or nr7 or ins)
            for N in (3, 5):
                c["bal%d" % N] = balance(hl[-N:], rows[-N:]) if len(hl) >= N else None
        c["sig"] = dix.sigma_from(hist[-14:], 14, 10) if hist else {}
        out[d] = c
        rv = b81.rows_from_bars(tuples(bars))
        rows.append(rv)
        vas.append(b81.value_area(rv))
        hl.append((max(b["h"] for b in bars), min(b["l"] for b in bars)))
        hist.append(dix.moves(bars))
        rows, vas, hl, hist = rows[-6:], vas[-6:], hl[-8:], hist[-14:]
    return out


def balance(hl, rows):
    BL = max(x[1] for x in hl)
    BH = min(x[0] for x in hl)
    if BL >= BH:
        return None
    comb = {}
    for rv in rows:
        for k, x in rv.items():
            comb[k] = comb.get(k, 0.0) + x
    va = b81.value_area(comb)
    tgt = va["poc"] if (va and BL < va["poc"] < BH) else (BL + BH) / 2.0
    return BL, BH, tgt


# ---------------------------------------------------------------- per-day prep

def prep(D, st, ctx):
    B = D["B"]
    D["ctx"] = ctx
    D["mi"] = {b["m"]: i for i, b in enumerate(B)}
    f5 = {}
    for i, b in enumerate(B):
        q = (b["m"] - 570) // 5
        x = f5.get(q)
        if x is None:
            f5[q] = {"q": q, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"], "f": i, "k": i}
        else:
            x["h"], x["l"], x["c"], x["v"], x["k"] = max(x["h"], b["h"]), min(x["l"], b["l"]), b["c"], x["v"] + b["v"], i
    D["f5"] = [f5[q] for q in sorted(f5) if B[f5[q]["k"]]["m"] == 570 + 5 * q + 4 and f5[q]["k"] - f5[q]["f"] == 4]
    D["vw"] = dix.vwap_line(B)
    hist = st.get("ts5", [])
    D["ts_hist"] = list(hist)
    st["ts5"] = (hist + [(x["h"], x["l"]) for x in D["f5"]])[-(TS_N + 5):]


def atr_at(D, x):
    return b120.atr14(D, 575 + 5 * x["q"])


def in_noise(D, level, k):
    sg = D["ctx"].get("sig", {})
    s = sg.get(dix.minute_of(D["B"][k], D["B"][0]["t"]))
    if s is None:
        return False
    o = D["B"][0]["o"]
    return o * (1 - s) - 1e-9 <= level <= o * (1 + s) + 1e-9


def win_ok(D, j):
    B = D["B"]
    return 0 <= j < len(B) and j < D["F"] and FIRST_M <= B[j]["m"] < LAST_M


def clamp_stop(side, P, raw):
    dist = side * (P - raw)
    dist = min(max(dist, P * MIN_PCT / 100.0), P * MAX_PCT / 100.0)
    return P - side * dist


def up_cent(x):
    return math.ceil(x * 100 - 1e-6) / 100


def dn_cent(x):
    return math.floor(x * 100 + 1e-6) / 100


def stop_fill(D, k, life, side, lvl, cancel=None):
    """First 1-minute bar j in k+1..k+life whose high (short: low) reaches lvl; None if cancelled or never."""
    B = D["B"]
    for j in range(k + 1, min(k + 1 + life, len(B))):
        b = B[j]
        if (side > 0 and b["h"] >= lvl) or (side < 0 and b["l"] <= lvl):
            return j
        if cancel is not None and ((side > 0 and b["l"] <= cancel) or (side < 0 and b["h"] >= cancel)):
            return None
    return None


def time_exit(D, j, side):
    """SE time exit: tx index or None (a new high / low was made in the 3 five-minute bars after the fill's bar)."""
    B = D["B"]
    q = (B[j]["m"] - 570) // 5
    lo_m, hi_m = 570 + 5 * q, 570 + 5 * (q + 4) - 1
    ref = [B[D["mi"][m]] for m in range(lo_m, lo_m + 5) if m in D["mi"]]
    if not ref:
        return None
    H = max(b["h"] for b in ref) if side > 0 else min(b["l"] for b in ref)
    for m in range(lo_m + 5, hi_m + 1):
        i = D["mi"].get(m)
        if i is None:
            continue
        b = B[i]
        if (side > 0 and b["h"] > H) or (side < 0 and b["l"] < H):
            return None
    return D["mi"].get(hi_m + 1)


# ---------------------------------------------------------------- signals: (fill index j, side, dict)

def se_sigs(D, side, noise):
    B, f5 = D["B"], D["f5"]
    out = []
    for b in range(SE_GAP, len(f5)):
        xb = f5[b]
        prev = f5[:b]
        if side > 0:
            L1 = min(x["l"] for x in prev)
            a = next(i for i, x in enumerate(prev) if x["l"] == L1)
        else:
            L1 = max(x["h"] for x in prev)
            a = next(i for i, x in enumerate(prev) if x["h"] == L1)
        if b - a < SE_GAP:
            continue
        atr = atr_at(D, xb)
        if not atr:
            continue
        ext_b = xb["l"] if side > 0 else xb["h"]
        if abs(ext_b - L1) > SE_TOL * atr + 1e-12:
            continue
        mid = f5[a + 1:b]
        if side > 0:
            if not mid or max(x["h"] for x in mid) < L1 + SE_NECK * atr - 1e-12:
                continue
        else:
            if not mid or min(x["l"] for x in mid) > L1 - SE_NECK * atr + 1e-12:
                continue
        Hd = max(x["h"] for x in f5[:b + 1])
        Ld = min(x["l"] for x in f5[:b + 1])
        third = (Hd - Ld) / 3.0
        if side > 0 and not xb["c"] <= Ld + third + 1e-12:
            continue
        if side < 0 and not xb["c"] >= Hd - third - 1e-12:
            continue
        if not xb["v"] < f5[a]["v"]:
            continue
        midp = (xb["h"] + xb["l"]) / 2.0
        if (side > 0 and xb["c"] < midp) or (side < 0 and xb["c"] > midp):
            continue
        if noise and not in_noise(D, L1, xb["k"]):
            continue
        if side > 0:
            lvl, prot = up_cent(xb["h"] + 0.01), min(L1, xb["l"]) - 0.01
        else:
            lvl, prot = dn_cent(xb["l"] - 0.01), max(L1, xb["h"]) + 0.01
        j = stop_fill(D, xb["k"], SE_LIFE, side, lvl, cancel=prot)
        if j is None or not win_ok(D, j):
            continue
        P = max(lvl, B[j]["o"]) if side > 0 else min(lvl, B[j]["o"])
        out.append((j, side, {"lvl": lvl, "stop": clamp_stop(side, P, prot), "tx": time_exit(D, j, side), "P": P,
                              "vw": D["vw"][xb["k"]]}))
    return out


def ts_sigs(D, side):
    B, f5, hist = D["B"], D["f5"], D["ts_hist"]
    if D["ctx"].get("nrskip", True):
        return []
    ser = hist + [(x["h"], x["l"]) for x in f5]
    off = len(hist)
    out = []
    for b, xb in enumerate(f5):
        g = off + b
        if g < TS_N:
            continue
        w = ser[g - TS_N:g]
        if side > 0:
            old = min(x[1] for x in w)
            p = max(i for i, x in enumerate(w) if x[1] == old) + g - TS_N
            if g - p < TS_AGE or not (xb["l"] < old and xb["c"] < old):
                continue
            lvl = up_cent(old)
        else:
            old = max(x[0] for x in w)
            p = max(i for i, x in enumerate(w) if x[0] == old) + g - TS_N
            if g - p < TS_AGE or not (xb["h"] > old and xb["c"] > old):
                continue
            lvl = dn_cent(old)
        k = xb["k"]
        j = stop_fill(D, k, TS_LIFE, side, lvl)
        if j is None or not win_ok(D, j):
            continue
        seg = [B[i] for i in range(k + 1, j)]
        if side > 0:
            ext = min([xb["l"]] + [x["l"] for x in seg]) - 0.01
            P = max(lvl, B[j]["o"])
        else:
            ext = max([xb["h"]] + [x["h"] for x in seg]) + 0.01
            P = min(lvl, B[j]["o"])
        out.append((j, side, {"lvl": lvl, "stop": clamp_stop(side, P, ext), "P": P, "vw": D["vw"][k]}))
    return out


def fail_sigs(D, level, side, pct, strict):
    """Probe through the level and a 5-minute close back within FB_WIN minutes: [(k, extreme)]."""
    B, f5 = D["B"], D["f5"]
    o = B[0]["o"]
    if (side > 0 and o < level) or (side < 0 and o > level):
        return []
    thr = level * (1 - side * pct)
    out = []
    t0, ext = None, None
    for x in f5:
        for i in range(x["f"], x["k"] + 1):
            b = B[i]
            if t0 is None:
                if side > 0:
                    hit = b["l"] < thr if strict else b["l"] <= thr + 1e-12
                else:
                    hit = b["h"] > thr if strict else b["h"] >= thr - 1e-12
                if hit:
                    t0, ext = b["m"], (b["l"] if side > 0 else b["h"])
            else:
                ext = min(ext, b["l"]) if side > 0 else max(ext, b["h"])
        if t0 is None:
            continue
        c = x["c"]
        if (side > 0 and c > level) or (side < 0 and c < level):
            if (B[x["k"]]["m"] + 1) - t0 <= FB_WIN:
                out.append((x["k"], ext))
            t0, ext = None, None
    return out


def lbf_fby_sigs(D, fam, side, N, tgt_mode, noise):
    B, ctx = D["B"], D["ctx"]
    if fam == "LBF":
        bal = ctx.get("bal%d" % N)
        if not bal:
            return []
        level = bal[0] if side > 0 else bal[1]
        tgt = bal[2]
        raw = fail_sigs(D, level, side, 0.0, True)
    else:
        if "yl" not in ctx:
            return []
        level = ctx["yl"] if side > 0 else ctx["yh"]
        tgt = ctx.get("ypoc")
        if tgt_mode == "TGT" and tgt is None:
            return []
        raw = fail_sigs(D, level, side, FB_PCT, False)
    out = []
    for k, ext in raw:
        j = k + 1
        if not win_ok(D, j):
            continue
        if noise and not in_noise(D, level, k):
            continue
        P = B[j]["o"]
        x = {"stop": clamp_stop(side, P, ext - 0.01 if side > 0 else ext + 0.01), "P": P}
        if tgt_mode == "TGT":
            if side * (tgt - P) <= 0:
                continue
            x["tgt"] = tgt
        out.append((j, side, x))
    return out


def events(D):
    for v in VARIANTS:
        name, fam, ex, noise, N = v
        sg = []
        for side in (1, -1):
            if fam == "SE":
                xs = se_sigs(D, side, noise)
            elif fam == "TS":
                xs = ts_sigs(D, side)
            else:
                xs = lbf_fby_sigs(D, fam, side, N, ex, noise)
            if ex == "VWAP":
                ys = []
                for j, s, x in xs:
                    if s * (x["vw"] - x["P"]) <= 0:
                        continue
                    x = dict(x)
                    x["tgt"] = x["vw"]
                    ys.append((j, s, x))
                xs = ys
            sg += xs
        sg.sort(key=lambda t: (t[0], -t[1]))
        seen, ev = set(), []
        for j, s, x in sg:
            if j in seen:
                continue
            seen.add(j)
            ev.append((j - 1, s, x))
        D["ev"][card(v)["src"]] = ev


def all_events(DAYS, ctx):
    st = {}
    for D in DAYS:
        prep(D, st, ctx[D["d"]])
        events(D)


# ---------------------------------------------------------------- reports

def move_at(D, j, side, P, mm):
    B = D["B"]
    i = min(j + mm - 1, len(B) - 1)
    return side * (B[i]["c"] - P)


def fmt_moves(a):
    if not a:
        return "%-22s" % "n/a"
    return "%+.3f (%4.1f%%>0)" % (sum(a) / len(a), 100.0 * sum(1 for x in a if x > 0) / len(a))


def screen(DAYS, v):
    src = card(v)["src"]
    rows = []
    for D in DAYS:
        for cc, s, x in D["ev"][src]:
            j = cc + 1
            rows.append((D["d"], s, [move_at(D, j, s, x["P"], mm) for mm in (15, 30, 60)]))
    return rows


def ref_newbase():
    try:
        for ln in open(B126_OUT):
            if ln.startswith("NEWBASE "):
                x = re.split(r"\s+", ln.strip())
                if not x[1].isdigit():
                    continue
                return int(x[1]), float(x[3]), float(x[4]), float(x[6]), float(x[7]), float(x[8])
    except OSError:
        return None
    return None


def xonly_at(D, e):
    return bool(D["chop"]["XONLY"][D["B"][e]["m"] - 570])


def trade_moves(Dmap, fr):
    """+15 / +30 / +60 move from the fill price of the line's traded entries."""
    out = [[], [], []]
    for r in fr:
        D = Dmap[r[0]]
        e, s = r[4][2], r[2]
        x = next((x for cc, ss, x in D["ev"][CURSRC[0]] if cc + 1 == e), None)
        P = x["P"] if x else D["B"][e]["o"]
        for t, mm in enumerate((15, 30, 60)):
            out[t].append(move_at(D, e, s, P, mm))
    return " | ".join("+%dm %s" % (mm, fmt_moves(a)) for mm, a in zip((15, 30, 60), out))


CURSRC = [None]


# ---------------------------------------------------------------- main

def smoke(days, DAYS, ctx):
    import datetime as dt
    DAYS = [D for D in DAYS if D["d"] <= dt.date(2016, 9, 30)]
    all_events(DAYS, ctx)
    print("B129_SMOKE: signal counts only, %d trade days (%s..%s); no outcome printed" % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    for v in VARIANTS:
        src = card(v)["src"]
        ev = [e for D in DAYS for e in D["ev"][src]]
        print("   %-10s signals %4d (long %4d, short %4d), with tx %d, with tgt %d" % (
            v[0], len(ev), sum(1 for e in ev if e[1] > 0), sum(1 for e in ev if e[1] < 0),
            sum(1 for e in ev if e[2].get("tx") is not None), sum(1 for e in ev if e[2].get("tgt") is not None)))


def main():
    days = b88.load()
    trend = b95.Trend(days)
    lines = b105.Lines(days)
    v2 = b106.V2([(d, days[d]) for d in sorted(days)])
    DAYS, _cj = b107.build_days(days)
    b120.prep_reads(DAYS)
    ctx = day_context(days)
    if os.environ.get("B129_SMOKE"):
        b116.prep_chop(days, DAYS, trend)
        smoke(days, DAYS, ctx)
        return
    for D in DAYS:
        b109.jb_events(D)
    b116.prep_chop(days, DAYS, trend)
    all_events(DAYS, ctx)
    G = b107.Gates(lines, trend, v2)
    gate = b115.live_gate(G)
    jb1 = [c for c in b109.JB if c["cid"] == b126.JB1]
    ten = b119.no_limit([c for c in b107.CARDS if c.get("desk", True)])
    base_cards = ten + jb1
    print("Batch 129: the failure-test family (second entry, Turtle Soup Plus One, look-below-and-fail, failed break of")
    print("yesterday's low / high, noise-area gate), new line r-qqq-fail129, every day, vs NEWBASE.")
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    nb = sim(base_cards, ngate, DAYS, MODE)
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    ref = ref_newbase()
    same = (ref is not None and len(nb) == ref[0] and abs(ntot - ref[1]) <= 1 and abs(ndd - ref[2]) <= 1
            and all(abs(np_[i] - ref[3 + i]) <= 1 for i in range(3)))
    print("REPRODUCTION CHECK (this batch's engine) vs batch 126 NEWBASE %s: NEWBASE %d trades, $%+.0f, maxDD %.0f, "
          "dev %+.0f check %+.0f hold %+.0f -> %s" % (ref, len(nb), ntot, ndd, np_[0], np_[1], np_[2],
                                                      "same" if same else "FAILED CHECK"))
    if not same:
        print("STOP: NEWBASE does not reproduce; no variant run.")
        return
    print()
    dates = [D["d"] for D in DAYS]
    Dmap = {D["d"]: D for D in DAYS}
    print("(1) MOVE-AFTER SCREEN: every signal (entry window and stop rule applied, before the desk; one per fill minute)")
    print("    move in the trade direction from the fill price to the close at fill + 15 / 30 / 60 minutes, QQQ points")
    for v in VARIANTS:
        rows = screen(DAYS, v)
        for lab, sel in (("all", rows), ("longs", [r for r in rows if r[1] > 0]),
                         ("shorts", [r for r in rows if r[1] < 0])):
            print("   %-10s %-6s n %5d | +15m %-20s | +30m %-20s | +60m %-20s" % (
                v[0] if lab == "all" else "", lab, len(sel), fmt_moves([r[2][0] for r in sel]),
                fmt_moves([r[2][1] for r in sel]), fmt_moves([r[2][2] for r in sel])))
        print("   %-10s +30m by period: %s" % ("", " | ".join(
            "%s n %d %s" % (nm, len([r for r in rows if b105.in_p(r[0], p)]),
                            fmt_moves([r[2][1] for r in rows if b105.in_p(r[0], p)]))
            for nm, p in zip(("dev", "check", "hold"), PERIODS))))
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
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    print("(2) DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    passing, boots = [], {}
    for name in names:
        rows = res[name]
        p, ddv, head = b123.row(name, rows)
        ok = all(p[i] > np_[i] for i in range(3)) and ddv <= ndd
        diff = b108.daily(rows, dates) - nbd
        bs = b108.boot_share(diff, rng)
        bh = b108.boot_share(diff[hmask], rng)
        boots[name] = (bs, bh)
        if ok:
            passing.append(name)
        print(head + " %-5s | %5.3f %5.3f%s" % ("PASS" if ok else "fail", bs, bh,
                                               "  could be luck" if ok and bs < 0.90 else ""))
    print()
    print("DIFFERENCE vs NEWBASE per period ($ dev / check / hold), total, maxDD")
    for name in names:
        rows = res[name]
        p = b112.per(rows)
        t = sum(r[3] for r in rows)
        print("   %-10s %+8.0f %+8.0f %+8.0f | total %+8.0f | maxDD %+6.0f" % (
            name, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], t - ntot, b108d.maxdd([r[3] for r in rows]) - ndd))
    print()
    print("(3) THE LINE'S OWN TRADES inside the desk (CHOP = XONLY read at the entry minute)")
    for v in VARIANTS:
        name = v[0]
        CURSRC[0] = card(v)["src"]
        fr = [r for r in res[name] if r[6] == CID]
        print("   %-10s %s" % (name, b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-10s   %-9s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        on = [r for r in fr if xonly_at(Dmap[r[0]], r[4][2])]
        off = [r for r in fr if not xonly_at(Dmap[r[0]], r[4][2])]
        print("   %-10s   %-9s %s" % ("", "CHOP on", b112.line_stats(on)))
        print("   %-10s   %-9s %s" % ("", "CHOP off", b112.line_stats(off)))
        print("   %-10s exits: %s | other lines vs NEWBASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in res[name] if r[6] != CID) - ntot))
        print("   %-10s move after (traded entries): %s" % ("", trade_moves(Dmap, fr)))
    if any(v[2] == "VWAP" for v in VARIANTS):
        print("   NOTE: SE-VWAP and TS-VWAP exit the WHOLE position at the VWAP target (the engine has no per-line half"
              " exit outside the take); the practitioner rule is half off there.")
    print()
    print("(4) SUMMARY TABLE (line = the new line's own trades inside the desk)")
    print("%-10s %6s %6s %9s %9s %9s %9s %9s | %9s %8s | %8s %8s %8s | %5s %5s | %-4s" % (
        "variant", "line n", "won%", "line $", "longs $", "shorts $", "CHOP on$", "CHOP off$", "desk $", "maxDD",
        "dev vsNB", "chk vsNB", "hld vsNB", "boot", "b-hld", "pass"))
    for name in names:
        rows = res[name]
        fr = [r for r in rows if r[6] == CID]
        p = b112.per(rows)
        on = sum(r[3] for r in fr if xonly_at(Dmap[r[0]], r[4][2]))
        off = sum(r[3] for r in fr if not xonly_at(Dmap[r[0]], r[4][2]))
        print("%-10s %6d %6.1f %+9.0f %+9.0f %+9.0f %+9.0f %+9.0f | %+9.0f %8.0f | %+8.0f %+8.0f %+8.0f | %5.3f %5.3f |"
              " %-4s" % (
                  name, len(fr), b120.won(fr), sum(r[3] for r in fr), sum(r[3] for r in fr if r[2] > 0),
                  sum(r[3] for r in fr if r[2] < 0), on, off, sum(r[3] for r in rows),
                  b108d.maxdd([r[3] for r in rows]), p[0] - np_[0], p[1] - np_[1], p[2] - np_[2],
                  boots[name][0], boots[name][1], "PASS" if name in passing else "FAIL"))
    print()
    print("(5) DEV-ONLY RANKING (2016-2021 only; desk dev $ vs NEWBASE dev %+.0f; line's own dev $)" % np_[0])
    dev_p = PERIODS[0]
    order = sorted(names, key=lambda nm: -b112.per(res[nm])[0])
    for rk, name in enumerate(order, 1):
        rows = res[name]
        fr = [r for r in rows if r[6] == CID and b105.in_p(r[0], dev_p)]
        dv = b112.per(rows)[0]
        print("   %2d. %-10s desk dev %+9.0f (vs NEWBASE %+8.0f) | line dev n %5d won %5.1f%% $%+8.0f" % (
            rk, name, dv, dv - np_[0], len(fr), b120.won(fr), sum(r[3] for r in fr)))
    print()
    best = max(names, key=lambda nm: sum(r[3] for r in res[nm]))
    print("(6) BEST VARIANT by desk total: %s. Year by year (line's own trades; desk difference vs NEWBASE)" % best)
    rows = res[best]
    fr = [r for r in rows if r[6] == CID]
    for y in sorted({d.year for d in dates}):
        ly = [r for r in fr if r[0].year == y]
        dy = sum(r[3] for r in rows if r[0].year == y) - sum(r[3] for r in nb if r[0].year == y)
        print("   %d  line trades %5d | won %5.1f%% | line $%+8.0f | desk vs NEWBASE $%+8.0f" % (
            y, len(ly), b120.won(ly), sum(r[3] for r in ly), dy))
    print()
    print("(7) VARIANTS: %d run in this batch; the bounce programme had %d before batch 128 and this batch (batch 128's"
          " count is added by its own report)." % (len(VARIANTS), PROGRAMME_BEFORE))
    print("VERDICT (frozen rule): " + ("passing: %s" % ", ".join(passing) if passing else "no variant passes")
          + ". Nothing is approved by this batch.")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
