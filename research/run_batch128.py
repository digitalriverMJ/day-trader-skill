"""Batch 128: 5-MINUTE BOUNCES WITH CONTEXT (the bounce review's proposals P1 to P5), FOR JOSE'S CHOPPY-MARKET BOUNCE.
Jose, Tue 15 Dec 2026: catch the bounces in a choppy market: buy when the sellers are finished at the bottom of a run,
short the mirror at the top; research it back to 2016 and build it from everything learned so far. Batch 126
(run_batch126.py) found the plain 1-minute band bounce has no edge (move after entry about zero). The review of about
40 earlier tests (trader/research/bounce_review.md, outside git) says: context beats the trigger, 5-minute beats
1-minute, the second test of the band (W) is the one structural lead, longs are better than shorts, stops at the
signal bar's extreme fail (use at least 0.15%), at most 2 parameters per line, and screen the move after entry
first. This batch implements its proposals P1 to P5 as the fourteen variants below.
Research only: no orders, no broker calls, nothing here changes trader-desk/, trail_watch.py, research/jb1_bb.py, a
card file or a scheduled task. THESE RULES, VARIANTS, PARAMETER VALUES, PERIODS AND THE PASS RULE WERE WRITTEN AND
COMMITTED BEFORE THE FIRST RUN. Any later change is added below as a labelled AMENDMENT, committed before the re-run.

ENGINE, DATA, PERIODS: batch 126's (run_batch126.py, imported). Engine = batch 120's sim_desk120 (P400: each line
its own take at +$400 open profit; keeper arm at +$200, lock +$100, then trail 0.5%; $100 risk at the line's own
stop, shares = floor(100 / |entry - stop|), stop rounded to the cent toward the entry; 1 cent a share a side; flat at
the open of the 15:54 minute; the $750 daily loss limit on new entries, shared by every line), rebuilt here from batch
108's sim_desk source with batch 120's one replacement plus THREE additions that act only on cards carrying the new
keys (every NEWBASE card carries none, so NEWBASE is untouched, and the reproduction check proves it):
  tmax     at the open of a minute, a line in a position whose entry minute is tmax or more minutes earlier exits at
           that open (label "time"); checked before the signal exit and the open-through-stop check.
  maxtr    the line takes no new entry once it has made maxtr entries that day (2 for every new line here).
  stop entry (card "stopentry"): the event carries (stop, level); the fill is at the level, or at the bar's open
           when the open is already beyond the level (long: max(level, open); short: min(level, open)), in the
           minute whose high (low for a short) first reaches the level; the stop is checked in that same minute as
           the engine does for every entry (a minute reaching both is a stop-out).
Data: run_batch88.load (cached RESEARCH_DATA, no new download), trade days = run_batch107.build_days.
PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold-out 2024-01-01..end.

COMPARISON DESK: NEWBASE = batch 126's NEWBASE: batch 120's BASE (batch 108's ten lines with no daily trade limits +
JB-1 v6, P400, batch 115's live_gate) with JB-1 taking no new entry while the CHOP read is on (run_batch116.make_gate,
block "XONLY", scope JB-1). REPRODUCTION CHECK (printed first): NEWBASE run with this batch's engine must give batch
126's NEWBASE row exactly (trades equal; total, max drawdown, dev, check and hold-out each within $1), read from
trader/research/batch126_out.txt. If it does not, the script prints FAILED CHECK and stops; no variant is run.

THE NEW LINE (card id r-qqq-bounce128), added to NEWBASE one variant at a time, not gated by Rule One (batch 120's
chopline_gate around NEWBASE's gate), as batch 126. $100 risk, the live keeper exit unless stated, flat by 15:54, at
most 2 entries a day (maxtr), one position at a time (a signal while in a position is ignored; re-entry after an exit
allowed), the desk's $750 daily limit applies. Entry minute 10:30..15:29 (and before the 15:54 minute).
CHOP CONDITION: XONLY = batch 116's XONLY read at the entry minute (the live CHOP read: 4 or more VWAP crosses in the
previous 60 closed 1-minute bars, false before 10:30; run_batch116.prep_chop unchanged). ANY = every day. Every
variant is XONLY except the P4 ones, which run both XONLY and ANY (the review says context matters there).

BARS AND INDICATORS (QQQ regular-session 1-minute bars of the research data; no look-ahead: a value is read at the
close of the bar it belongs to, and the entry is later):
  5-minute bars: today's 1-minute bars grouped by (minute - 570) // 5; a 5-minute bar exists only when its last
    minute (570 + 5q + 4) is present (as run_batch123.prep_bands). Its signal index k = that last 1-minute bar; a
    market entry is at the open of 1-minute bar k + 1.
  5-minute series carried across the trade days in date order (one continuous series):
    BB20/2: middle = mean of the last 20 5-minute closes including the bar, upper / lower = middle +/- 2 x population
      standard deviation. BandWidth BW = (upper - lower) / middle. %b = (close - lower) / (upper - lower).
    ADX14: batch 103's Ind5 (Wilder smoothing alpha 1/14 seeded with the first value; TR, +DM, -DM against the
      previous 5-minute bar, the overnight gap included; DX = 100 |+DI - -DI| / (+DI + -DI), 0 when the sum is 0).
    ATR14: batch 99's ATR (simple mean of the last 14 5-minute true ranges; the day's first 5-minute bar uses its own
      high - low), carried across days.
    EMA20 of 5-minute closes (alpha 2/21, seeded with the first close); ema_slope = (EMA20 now - EMA20 three 5-minute
      bars earlier) / ATR14 (batch 103's ema_slope).
  1-minute BB20/2 and BB100/2 on 1-minute closes (population std), carried across days (as batches 123 / 126).
  candles20 at a 1-minute bar i = (green - red) over today's 1-minute bars i-19..i (batch 103), green c > o, red c < o.
  VWAP = run_batch88.dix.vwap_line on today's bars.
  Card 2 noise band (Zarattini, Card 2 as batch 107's prep_day): sigma(m) = dix.sigma_from(the previous 14 days'
    dix.moves, 14, 10); up = max(open, prev close - dividend), lo = min(open, prev close - dividend); UB = up x (1 +
    sigma(m)), LB = lo x (1 - sigma(m)), m = dix.minute_of(the bar). Inside = LB <= close <= UB (missing sigma = no).
  Daily bars for the P4 context: from the research 1-minute data (session high, low, last close); RSI5 = Wilder RSI
    of daily closes (batch 17's rsi_wilder); "yesterday" = the previous research day.

P1 TRIGGER (5-minute BB20/2 re-entry with a turn candle). Long at 5-minute bar p (both p-1 and p today): close[p-1] <
  lower[p-1]; close[p] > lower[p]; close[p] >= (high[p] + low[p]) / 2 (closes in its upper half). Short mirror:
  close[p-1] > upper[p-1]; close[p] < upper[p]; close[p] <= (high[p] + low[p]) / 2. Entry at the open of the next
  1-minute bar. Stop: long min(low[p-1], low[p]) - 0.05 (short max(high[p-1], high[p]) + 0.05); its distance from the
  entry is floored at 0.15% of the entry; NO TRADE when it is wider than 0.40%.
  RANGE FILTERS (read at bar p, on the continuous 5-minute series):
    BW     band not widening: BW[p] <= 1.10 x BW[p-6].
    WALK   no band walk: at most 1 of the 6 closes p-6..p-1 is beyond the same band (lower for a long, upper for a
           short; each against its own band); p-1 is one of them, so no earlier close of the six may be beyond.
    ADX    ADX14[p] < 20.
    NOISE  close[p] inside the Card 2 noise band at bar p's last 1-minute bar.
    NONE   no filter (control).
  EXITS: KEEP = the live keeper only. MID5 = also exit at the next 1-minute open after a 5-minute close at or through
    the 5-minute BB20 middle (long close >= middle, short close <= middle; a signal whose re-entry close is already
    there is skipped). T60 = the keeper plus a 60-minute time stop (tmax 60).
P3 TRIGGER (1-minute extreme on the slow band, 5-minute confirmation). Setup at 1-minute bar s (today): long close[s] <
  BB20 lower[s] AND low[s] <= BB100 lower[s] x 1.0005 (within 0.05% of the slow band, or beyond it). Short mirror:
  close[s] > BB20 upper[s] AND high[s] >= BB100 upper[s] x 0.9995. Trigger: the FIRST 5-minute bar whose last minute
  k is after s must close back inside the 1-minute BB20 band at k (long close > lower[k], short close < upper[k]) and
  close above its own open (short: below); otherwise the setup dies. Several setups giving the same k give one signal.
  Stop: long lowest low from s to k - 0.05 (short highest high + 0.05), floored at 0.20%; NO TRADE when wider than
  0.50%. Exit MID100: the keeper plus an exit at the next open after a 1-minute close at or through the BB100 middle
  (skipped when the trigger close is already there).
P4 CONTEXT-GATED BOUNCES (the two contexts the review found with strength, each at its own published definition):
  C40 (Card 40, batch 17, run_batch17.card40): long only on a weak yesterday: RSI5 < 35 AND close in the bottom 20% of
    its range ((close - low) / (high - low) <= 0.20). Short mirror on a strong yesterday: RSI5 > 65 AND close in the
    top 20% (>= 0.80). Candidate 5-minute bar p (p-1 today): long close[p] < VWAP x (1 - 0.001) AND close[p] >
    high[p-1]; the FIRST candidate of the day whose entry minute is in 10:30..15:29 decides the day: it is taken only
    if its close is in the bottom 40% of the day's 5-minute range so far (bars 0..p) and every earlier 5-minute close
    today was below VWAP x 1.01 (Card 40's two checks); short mirror (close > VWAP x 1.001 and < low[p-1]; top 40%;
    every earlier close above VWAP x 0.99). At most one signal a day. The chop condition is applied to that signal
    (it never moves the choice to a later candidate). Stop: long lowest low of 5-minute bars p-5..p (today's) - 0.05
    (short highest high + 0.05), floored at 0.20%, CAPPED at 0.50% (a wider stop is placed at 0.50%). Exit VWAP40
    (Card 40's): the keeper plus an exit at the next open after a 5-minute close at or above VWAP x 1.00025 (short:
    at or below VWAP x 0.99975).
  F1 (batch 103's passed finalist, "UP when ema_slope >= +0.5469 and candles20 <= -2; DOWN when ema_slope <= -0.5469
    and candles20 >= +2"): read at each 5-minute bar p's last minute k; the FIRST bar per day per side whose entry
    minute is in 10:30..15:29 is the signal (the chop condition applied to it, as C40). Stop as C40 (p-5..p, 0.05,
    floor 0.20%, cap 0.50%). Exit KEEP (F1 held to the close; the keeper and 15:54 are the desk's nearest).
P5 TRIGGER (W at the band, longs only; the M mirror is not traded because the M family was closed after ~140 tries).
  For 5-minute bar b (today, b >= 6): a = the bar with the lowest low among today's bars 0..b-1 (the earliest on a
  tie); it needs a <= b - 6 and close[a] <= lower[a] (%b <= 0, the first low closed at or below the band). Bar b:
  |low[b] - low[a]| <= 0.25 x ATR14[b] (the second test, a little above or below the first low, as the review's
  W-1); %b[b] > 0.20 (inside the band, so a higher %b than the first low's breach); close[b] >= (high[b] + low[b]) / 2.
  (A first draft also required low[b] >= low[a]; the B128_SMOKE signal count gave 0 signals in six months, so the
  review's wording was used instead, before the commit; no outcome was looked at.) Entry: a buy stop at high[b] + 0.01, live for the 5 1-minute bars
  after b (k+1..k+5); the fill is in the first of them whose high reaches it (engine stop entry above). Stop: low[a] -
  0.05, floored at 0.20%; NO TRADE when wider than 0.60%. Exit KEEP.

VARIANTS (exactly these fourteen; all XONLY unless the name says ANY):
   1. P1-KEEP       P1, filters BW and WALK, KEEP
   2. P1-MID        P1, filters BW and WALK, MID5
   3. P1-T60        P1, filters BW and WALK, keeper + 60-minute time stop
   4. P2-BW         P1, filter BW only, KEEP
   5. P2-ADX        P1, filter ADX only, KEEP
   6. P2-WALK       P1, filter WALK only, KEEP
   7. P2-NOISE      P1, filter NOISE only, KEEP
   8. P2-NONE       P1, no filter, KEEP (control)
   9. P3-SLOW       P3, MID100
  10. P4-C40-XONLY  C40, VWAP40
  11. P4-C40-ANY    C40, VWAP40, every day
  12. P4-F1-XONLY   F1, KEEP
  13. P4-F1-ANY     F1, KEEP, every day
  14. P5-W          P5, KEEP
PARAMETER VALUES (all fixed above, from the review's text; Judgment where the review gave none: the 0.50% / 0.60%
  limits of P3, P4 and P5, P4's stop window p-5..p, and P5's 5-bar life of the buy stop).

PASS RULE (frozen, batch 115's): a variant PASSES when the desk total $ beats NEWBASE's in EACH of dev (2016-2021),
  check (2022-2023) and hold-out (2024-end) AND its full-sample max drawdown (desk trades in entry order) is at most
  NEWBASE's. Luck control (reported, not part of the rule): moving block bootstrap of the day-by-day desk difference
  vs NEWBASE, blocks of 20 trade days, 1,000 draws, seed 128, one generator drawn in variant order (full then hold per
  variant); share of draws ahead, full sample and hold-out; a pass under 0.90 full sample is flagged "could be luck".
REPORTED, in this order: (1) MOVE-AFTER SCREEN per variant on every signal (after the entry window, chop condition and
  stop rule, before the desk): the move in the trade direction from the entry price to the close of the minute
  entry + 15 / 30 / 60 minutes (the last bar at or before it), mean QQQ points and % > 0, longs / shorts, and +30m per
  period; the review's screen mark (info only): >= 53% right way at +30m with a positive +30m mean in all three
  periods. Information line (no desk run): the P5 W signals on every day (ANY), because the W is rare inside chop.
  (2) Desk table: trades, won %, total, max drawdown, dev / check / hold, PASS / fail, bootstrap. (3) Per
  period difference vs NEWBASE. (4) The line's own trades: count, won %, line $ (longs / shorts), exits, the other
  lines' change, the move after for the traded signals. (5) DEV-ONLY RANKING (2016-2021): variants by desk dev $ vs
  NEWBASE, with the line's dev $ and dev +30m move. (6) BEST VARIANT (highest desk total) year by year: the line's
  trades / won % / $ and the desk difference vs NEWBASE. (7) Verdict.
TODAY (15 Dec 2026): the research data ends before it; the Yahoo 1-minute file batch 126 used (scratchpad/b125/
  qqq_yahoo_1m_5d.json; $B128_TODAY overrides; no new download) is loaded as batch 126 (history = the 80 research
  sessions before the first Yahoo day, then the Yahoo days); the report says where the file stops. Printed per
  variant: every signal (entry minute, side, entry price, stop, XONLY, the move after) and the line alone on the day,
  ungated (trades, exits, $; an open trade marked at the last bar).
CODE CHECK BEFORE THE FIRST RUN: B128_SMOKE=1 runs the signal code on 2016-04..2016-09 and prints signal counts, and
  runs each new line alone (ungated) on those days printing only trade counts, exit labels and engine checks (no
  move, no $), and runs the TODAY report with its output thrown away (crash check). It was used to check the code
  before the commit. No outcome was looked at.
A PASS is evidence only: nothing is approved here; a change goes live only if Jose or Major decide.
Usage: nice -n 10 python3 -I research/run_batch128.py > trader/research/batch128_out.txt

AMENDMENTS:
  A0 (before the first run, nothing run yet): ref_b126 would have matched batch 126's line "NEWBASE vs batch 116 ..."
     before the NEWBASE results row (the bug batch 127's A1 fixed). Fix: skip a NEWBASE line whose second word is not
     a number. Reading the reference only; no rule, variant, parameter, period or pass rule changed.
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
import run_batch126 as b126  # noqa: E402

b123, b120 = b126.b123, b126.b120
b119, b116, b115, b112 = b126.b119, b126.b116, b126.b115, b126.b112
b108, b108d, b109 = b126.b108, b126.b108d, b126.b109
b107, b105, b106, b95, b88 = b126.b107, b126.b105, b126.b106, b126.b95, b126.b88
core = b126.core
dix = b88.dix
PERIODS = b108.PERIODS
SEED = 128
MODE = "P400"
JB1 = b126.JB1
hm = b107.hm
TODAY = dt.date(2026, 12, 15)
TODAY_FILE = b126.TODAY_FILE
B126_OUT = os.path.join(b123.REPO, "trader", "research", "batch126_out.txt")

CID = "r-qqq-bounce128"
FIRST_M, LAST_M = 630, 930
MAXTR = 2
N5, KSD = 20, 2.0
PAD = 0.05
P1_FLOOR, P1_MAX = 0.15, 0.40
BW_X, LOOK = 1.10, 6
ADX_MAX = 20.0
P3_NEAR, P3_FLOOR, P3_MAX = 0.0005, 0.20, 0.50
C40_RSI_LO, C40_RSI_HI, C40_POS = 35.0, 65.0, 0.20
C40_VW, C40_RANGE, C40_EARLY, C40_EXIT = 0.001, 0.40, 0.01, 0.00025
F1_SLOPE, F1_CANDLES = 0.5469, 2
P4_FLOOR, P4_CAP = 0.20, 0.50
W_GAP, W_ATR, W_PB, W_LIFE, W_FLOOR, W_MAX = 6, 0.25, 0.20, 5, 0.20, 0.60

# name: (trigger, filter, exit, condition)
VARIANTS = [
    ("P1-KEEP", "P1", "BW+WALK", "KEEP", "chop"),
    ("P1-MID", "P1", "BW+WALK", "MID5", "chop"),
    ("P1-T60", "P1", "BW+WALK", "T60", "chop"),
    ("P2-BW", "P1", "BW", "KEEP", "chop"),
    ("P2-ADX", "P1", "ADX", "KEEP", "chop"),
    ("P2-WALK", "P1", "WALK", "KEEP", "chop"),
    ("P2-NOISE", "P1", "NOISE", "KEEP", "chop"),
    ("P2-NONE", "P1", "NONE", "KEEP", "chop"),
    ("P3-SLOW", "P3", "-", "MID100", "chop"),
    ("P4-C40-XONLY", "C40", "-", "VWAP40", "chop"),
    ("P4-C40-ANY", "C40", "-", "VWAP40", "all"),
    ("P4-F1-XONLY", "F1", "-", "KEEP", "chop"),
    ("P4-F1-ANY", "F1", "-", "KEEP", "all"),
    ("P5-W", "W", "-", "KEEP", "chop"),
]


def card(v):
    name, trig, _flt, ex, _cond = v
    c = {"cid": CID, "name": name, "kind": "want" if ex in ("MID5", "MID100", "VWAP40") else "enter",
         "src": "b128_" + name, "stop": ("index",), "sym": "QQQ", "chopline": True, "maxtr": MAXTR}
    if ex == "T60":
        c["tmax"] = 60
    if trig == "W":
        c["stopentry"] = True
    return c


# ---------------------------------------------------------------- the engine

def entry_px128(card_, D, e, side):
    """batch 107's entry_px; for a stop-entry card the fill is at the level (or the open when already beyond)."""
    if not card_.get("stopentry"):
        return b107.entry_px(card_, D, e, side)
    B = D["B"]
    if B[e] is None:
        return None
    S_raw, lvl = D["_istop"]
    o = B[e]["o"]
    P = max(lvl, o) if side > 0 else min(lvl, o)
    S = b107.cents_stop(S_raw, side)
    if (P - S) * side <= 0:
        return None
    q = int(math.floor(b107.RISK / abs(P - S) + 1e-9))
    if q < 1:
        return None
    return B, P, S, q


def _build_engine():
    src = inspect.getsource(b108.sim_desk)
    reps = [
        ('tk = None if M["take"] is None else P + side * M["take"] / q',
         'tk = None if l["c"].get("take", M["take"]) is None else P + side * l["c"].get("take", M["take"]) / q'),
        ('                if l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:\n',
         '                if l["c"].get("tmax") and b["m"] - l["B"][l["e"]]["m"] >= l["c"]["tmax"]:\n'
         '                    close(l, j, b["o"], "time")\n'
         '                elif l["chk"] is not None and l["chk"].get(j - 1, l["side"]) != l["side"]:\n'),
        ('            c = l["c"]\n            if c.get("losers") and l["losers"] >= c["losers"]:\n',
         '            c = l["c"]\n            if c.get("maxtr") and l["ntr"] >= c["maxtr"]:\n                return\n'
         '            if c.get("losers") and l["losers"] >= c["losers"]:\n'),
    ]
    for old, new in reps:
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    src = src.replace("def sim_desk(", "def sim_desk128(")
    ns = dict(vars(b108))
    ns["entry_px"] = entry_px128
    exec(compile(src, "<sim_desk128>", "exec"), ns)
    return ns["sim_desk128"]


sim = _build_engine()


# ---------------------------------------------------------------- indicators

class Ind5(object):
    """One continuous 5-minute series: BB20/2, ADX14 (batch 103's Ind5), ATR14 (batch 99), EMA20 slope."""

    def __init__(self):
        self.pc = self.ph = self.pl = None
        self.sm_tr = self.sm_p = self.sm_m = self.adx = None
        self.e20 = None
        self.e20h = []
        self.trs = []
        self.closes = []
        self.dpc = None

    @staticmethod
    def rma(prev, x, n):
        return x if prev is None else prev + (x - prev) / n

    def new_day(self):
        self.dpc = None

    def push(self, o, h, l, c):
        pc = self.pc
        tr = h - l if pc is None else max(h - l, abs(h - pc), abs(l - pc))
        if self.ph is None:
            pdm = mdm = 0.0
        else:
            up, dn = h - self.ph, self.pl - l
            pdm = up if (up > dn and up > 0) else 0.0
            mdm = dn if (dn > up and dn > 0) else 0.0
        self.sm_tr = self.rma(self.sm_tr, tr, 14)
        self.sm_p = self.rma(self.sm_p, pdm, 14)
        self.sm_m = self.rma(self.sm_m, mdm, 14)
        pdi = 100 * self.sm_p / self.sm_tr if self.sm_tr > 0 else 0.0
        mdi = 100 * self.sm_m / self.sm_tr if self.sm_tr > 0 else 0.0
        dx = 100 * abs(pdi - mdi) / (pdi + mdi) if (pdi + mdi) > 0 else 0.0
        self.adx = self.rma(self.adx, dx, 14)
        self.pc, self.ph, self.pl = c, h, l
        # batch 99 ATR: true range against the previous 5-minute bar of the same day
        dpc = self.dpc
        tr99 = h - l if dpc is None else max(h - l, abs(h - dpc), abs(l - dpc))
        self.dpc = c
        self.trs.append(tr99)
        if len(self.trs) > 14:
            self.trs.pop(0)
        atr = sum(self.trs) / len(self.trs)
        self.e20 = c if self.e20 is None else self.e20 + (c - self.e20) * 2 / 21
        self.e20h.append(self.e20)
        if len(self.e20h) > 4:
            self.e20h.pop(0)
        e20d = (self.e20h[-1] - self.e20h[0]) if len(self.e20h) == 4 else None
        self.closes.append(c)
        if len(self.closes) > N5:
            self.closes.pop(0)
        u = mid = lo = None
        if len(self.closes) == N5:
            mid = sum(self.closes) / N5
            sd = math.sqrt(sum((x - mid) ** 2 for x in self.closes) / N5)
            u, lo = mid + KSD * sd, mid - KSD * sd
        return {"adx": self.adx, "atr": atr, "e20d": e20d, "u": u, "mid": mid, "lo": lo,
                "bw": (u - lo) / mid if (mid and u is not None) else None}


def rsi_wilder(closes, n=5):
    out = [None] * len(closes)
    if len(closes) <= n:
        return out
    gains = [max(0.0, closes[i] - closes[i - 1]) for i in range(1, n + 1)]
    losses = [max(0.0, closes[i - 1] - closes[i]) for i in range(1, n + 1)]
    ag, al = sum(gains) / n, sum(losses) / n
    out[n] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(closes)):
        ch = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(0.0, ch)) / n
        al = (al * (n - 1) + max(0.0, -ch)) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def day_context(days, dv=None):
    """{date: {'ctx': +1 weak yesterday / -1 strong yesterday / 0, 'sig', 'up', 'lo'}} for every day in days."""
    srt = sorted(days)
    daily = [(d, max(b["h"] for b in days[d]), min(b["l"] for b in days[d]), days[d][-1]["c"]) for d in srt]
    rsi = rsi_wilder([r[3] for r in daily])
    if dv is None:
        dv = b88.divs()
    out, hist, prev_last = {}, [], None
    for i, d in enumerate(srt):
        ctx = 0
        if i >= 1 and rsi[i - 1] is not None:
            _yd, h, lo, c = daily[i - 1]
            if h > lo:
                pos = (c - lo) / (h - lo)
                if rsi[i - 1] < C40_RSI_LO and pos <= C40_POS:
                    ctx = 1
                elif rsi[i - 1] > C40_RSI_HI and pos >= 1 - C40_POS:
                    ctx = -1
        bars = days[d]
        sig = dix.sigma_from(hist[-14:], 14, 10) if len(hist) >= 14 else {}
        pc, div = dv.get(d, (prev_last, 0.0))
        o = bars[0]["o"]
        if pc is None:
            up = lo_ = None
        else:
            up, lo_ = max(o, pc - div), min(o, pc - div)
        out[d] = {"ctx": ctx, "sig": sig, "up": up, "lo": lo_, "t0": bars[0]["t"]}
        hist.append(dix.moves(bars))
        hist = hist[-30:]
        prev_last = bars[-1]["c"]
    return out


# ---------------------------------------------------------------- per-day preparation

def prep(D, st, ctx):
    B = D["B"]
    idx = [i for i, b in enumerate(B) if b is not None and 570 <= b["m"] < 960]
    D["idx"] = idx
    D["ctx"] = ctx
    # 1-minute BB20 and BB100
    for key, n in (("bb20", 20), ("bb100", 100)):
        h = st.get(key, [])
        cl = h + [B[i]["c"] for i in idx]
        D[key] = {}
        if len(cl) >= n:
            u, m, lo = b123.bb(cl, n)
            off = len(h) - (n - 1)
            for p, i in enumerate(idx):
                q = p + off
                if q >= 0:
                    D[key][i] = (u[q], m[q], lo[q])
        st[key] = cl[-(n - 1):]
    # candles20 (today's bars)
    col = [0] + [(1 if B[i]["c"] > B[i]["o"] else (-1 if B[i]["c"] < B[i]["o"] else 0)) for i in idx]
    cum = np.cumsum(col)
    D["c20"] = {}
    for p, i in enumerate(idx):
        if p >= 19:
            D["c20"][i] = int(cum[p + 1] - cum[p - 19])
    # VWAP
    sess = [B[i] for i in idx]
    vw = dix.vwap_line(sess) if sess else []
    D["vw"] = {i: vw[p] for p, i in enumerate(idx)}
    # 5-minute bars
    groups = {}
    for i in idx:
        groups.setdefault((B[i]["m"] - 570) // 5, []).append(i)
    ind = st.setdefault("ind", Ind5())
    S5 = st.setdefault("S5", [])
    ind.new_day()
    f5 = []
    for q in sorted(groups):
        g = groups[q]
        if B[g[-1]]["m"] != 570 + 5 * q + 4:
            continue
        o, h, l, c = B[g[0]]["o"], max(B[i]["h"] for i in g), min(B[i]["l"] for i in g), B[g[-1]]["c"]
        x = ind.push(o, h, l, c)
        x.update({"k": g[-1], "o": o, "h": h, "l": l, "c": c, "g": len(S5)})
        S5.append(x)
        f5.append(x)
    if len(S5) > 5000:
        drop = len(S5) - 200
        del S5[:drop]
        for x in S5:
            x["g"] -= drop
    D["f5"] = f5
    D["S5"] = S5


def entry_ok_e(D, e):
    B, F = D["B"], D["F"]
    if e >= len(B) or e >= F or B[e] is None:
        return None
    me = B[e]["m"]
    if not (FIRST_M <= me < LAST_M):
        return None
    return me


def cond_ok(D, me, cond):
    return cond == "all" or bool(D["chop"]["XONLY"][me - 570])


def noise_inside(D, k):
    cx = D["ctx"]
    if cx["up"] is None:
        return False
    b = D["B"][k]
    s = cx["sig"].get(dix.minute_of(b, cx["t0"]))
    if s is None:
        return False
    return cx["lo"] * (1 - s) <= b["c"] <= cx["up"] * (1 + s)


def stop_from(side, P, raw, floor, cap=None, skip=None):
    """Stop price from a raw structural stop: distance floored at floor %, capped at cap % or None when > skip %."""
    dist = side * (P - raw)
    dist = max(dist, P * floor / 100.0)
    if skip is not None and dist > P * skip / 100.0 + 1e-12:
        return None
    if cap is not None:
        dist = min(dist, P * cap / 100.0)
    return P - side * dist


# ---------------------------------------------------------------- signals

def p1_raw(D):
    """[(p, side)] re-entry bars (positions in today's 5-minute list)."""
    f5 = D["f5"]
    out = []
    for p in range(1, len(f5)):
        a, b = f5[p - 1], f5[p]
        if a["lo"] is None or b["lo"] is None:
            continue
        half = (b["h"] + b["l"]) / 2.0
        if a["c"] < a["lo"] and b["c"] > b["lo"] and b["c"] >= half:
            out.append((p, 1))
        elif a["c"] > a["u"] and b["c"] < b["u"] and b["c"] <= half:
            out.append((p, -1))
    return out


def p1_filter(D, p, side, flt):
    S5 = D["S5"]
    x = D["f5"][p]
    g = x["g"]
    if flt == "NONE":
        return True
    oks = []
    for f in flt.split("+"):
        if f == "BW":
            if g - LOOK < 0 or S5[g - LOOK]["bw"] is None or x["bw"] is None:
                oks.append(False)
            else:
                oks.append(x["bw"] <= BW_X * S5[g - LOOK]["bw"] + 1e-15)
        elif f == "WALK":
            if g - LOOK < 0:
                oks.append(False)
                continue
            n = 0
            ok = True
            for y in S5[g - LOOK:g]:
                if y["lo"] is None:
                    ok = False
                    break
                if (side > 0 and y["c"] < y["lo"]) or (side < 0 and y["c"] > y["u"]):
                    n += 1
            oks.append(ok and n <= 1)
        elif f == "ADX":
            oks.append(x["adx"] is not None and x["adx"] < ADX_MAX)
        elif f == "NOISE":
            oks.append(noise_inside(D, x["k"]))
    return all(oks)


def p1_signals(D, flt, ex, cond):
    B, f5 = D["B"], D["f5"]
    out = []
    for p, side in p1_raw(D):
        a, x = f5[p - 1], f5[p]
        k = x["k"]
        e = k + 1
        me = entry_ok_e(D, e)
        if me is None or not cond_ok(D, me, cond):
            continue
        if not p1_filter(D, p, side, flt):
            continue
        if ex == "MID5" and ((side > 0 and x["c"] >= x["mid"]) or (side < 0 and x["c"] <= x["mid"])):
            continue
        P = B[e]["o"]
        raw = min(a["l"], x["l"]) - PAD if side > 0 else max(a["h"], x["h"]) + PAD
        S = stop_from(side, P, raw, P1_FLOOR, skip=P1_MAX)
        if S is None:
            continue
        out.append({"k": k, "e": e, "side": side, "P": P, "stop": S})
    return out


def p3_signals(D, cond):
    B, idx, f5 = D["B"], D["idx"], D["f5"]
    b20, b100 = D["bb20"], D["bb100"]
    ks = [x["k"] for x in f5]
    seen = {}
    for s in idx:
        if s not in b20 or s not in b100:
            continue
        c = B[s]
        if c["c"] < b20[s][2] and c["l"] <= b100[s][2] * (1 + P3_NEAR):
            side = 1
        elif c["c"] > b20[s][0] and c["h"] >= b100[s][0] * (1 - P3_NEAR):
            side = -1
        else:
            continue
        p = next((j for j, k in enumerate(ks) if k > s), None)
        if p is None:
            continue
        x = f5[p]
        k = x["k"]
        if k not in b20 or k not in b100:
            continue
        if side > 0 and not (x["c"] > b20[k][2] and x["c"] > x["o"]):
            continue
        if side < 0 and not (x["c"] < b20[k][0] and x["c"] < x["o"]):
            continue
        key = (k, side)
        ext = min(B[i]["l"] for i in idx if s <= i <= k) if side > 0 else max(B[i]["h"] for i in idx if s <= i <= k)
        if key in seen:
            seen[key] = min(seen[key], ext) if side > 0 else max(seen[key], ext)
        else:
            seen[key] = ext
    out = []
    for (k, side), ext in sorted(seen.items()):
        e = k + 1
        me = entry_ok_e(D, e)
        if me is None or not cond_ok(D, me, cond):
            continue
        m100 = b100[k][1]
        if (side > 0 and B[k]["c"] >= m100) or (side < 0 and B[k]["c"] <= m100):
            continue
        P = B[e]["o"]
        S = stop_from(side, P, ext - side * PAD, P3_FLOOR, skip=P3_MAX)
        if S is None:
            continue
        out.append({"k": k, "e": e, "side": side, "P": P, "stop": S})
    return out


def p4_stop(D, p, side, P):
    w = D["f5"][max(0, p - 5):p + 1]
    raw = min(x["l"] for x in w) - PAD if side > 0 else max(x["h"] for x in w) + PAD
    return stop_from(side, P, raw, P4_FLOOR, cap=P4_CAP)


def c40_signals(D, cond):
    side = D["ctx"]["ctx"]
    if side == 0:
        return []
    B, f5, vw = D["B"], D["f5"], D["vw"]
    for p in range(1, len(f5)):
        x = f5[p]
        k = x["k"]
        e = k + 1
        me = entry_ok_e(D, e)
        if me is None:
            continue
        v = vw[k]
        if side > 0:
            cand = x["c"] < v * (1 - C40_VW) and x["c"] > f5[p - 1]["h"]
        else:
            cand = x["c"] > v * (1 + C40_VW) and x["c"] < f5[p - 1]["l"]
        if not cand:
            continue
        hi = max(y["h"] for y in f5[:p + 1])
        lo = min(y["l"] for y in f5[:p + 1])
        pos = (x["c"] - lo) / (hi - lo) if hi > lo else (1.0 if side > 0 else 0.0)
        if side > 0:
            ok = pos <= C40_RANGE and all(y["c"] < vw[y["k"]] * (1 + C40_EARLY) for y in f5[:p])
        else:
            ok = pos >= 1 - C40_RANGE and all(y["c"] > vw[y["k"]] * (1 - C40_EARLY) for y in f5[:p])
        if not ok or not cond_ok(D, me, cond):
            return []
        P = B[e]["o"]
        return [{"k": k, "e": e, "side": side, "P": P, "stop": p4_stop(D, p, side, P)}]
    return []


def f1_signals(D, cond):
    B, f5 = D["B"], D["f5"]
    out = []
    for side in (1, -1):
        for p in range(len(f5)):
            x = f5[p]
            k = x["k"]
            e = k + 1
            me = entry_ok_e(D, e)
            if me is None or x["e20d"] is None or not x["atr"] or k not in D["c20"]:
                continue
            sl = x["e20d"] / x["atr"]
            c20 = D["c20"][k]
            if side > 0:
                hit = sl >= F1_SLOPE - 1e-12 and c20 <= -F1_CANDLES
            else:
                hit = sl <= -F1_SLOPE + 1e-12 and c20 >= F1_CANDLES
            if not hit:
                continue
            if cond_ok(D, me, cond):
                P = B[e]["o"]
                out.append({"k": k, "e": e, "side": side, "P": P, "stop": p4_stop(D, p, side, P)})
            break
    return sorted(out, key=lambda s: s["k"])


def w_signals(D, cond):
    B, f5 = D["B"], D["f5"]
    out = []
    for b in range(W_GAP, len(f5)):
        lows = [y["l"] for y in f5[:b]]
        L1 = min(lows)
        a = lows.index(L1)
        if a > b - W_GAP:
            continue
        xa, xb = f5[a], f5[b]
        if xa["lo"] is None or xb["lo"] is None or xa["c"] > xa["lo"]:
            continue
        if abs(xb["l"] - L1) > W_ATR * xb["atr"] + 1e-12:
            continue
        if xb["u"] <= xb["lo"] or (xb["c"] - xb["lo"]) / (xb["u"] - xb["lo"]) <= W_PB:
            continue
        if xb["c"] < (xb["h"] + xb["l"]) / 2.0:
            continue
        lvl = round(xb["h"] + 0.01, 2)
        k = xb["k"]
        j = None
        for jj in range(k + 1, min(k + 1 + W_LIFE, len(B))):
            if B[jj] is not None and B[jj]["h"] >= lvl:
                j = jj
                break
        if j is None:
            continue
        me = entry_ok_e(D, j)
        if me is None or not cond_ok(D, me, cond):
            continue
        P = max(lvl, B[j]["o"])
        S = stop_from(1, P, L1 - PAD, W_FLOOR, skip=W_MAX)
        if S is None:
            continue
        out.append({"k": j - 1, "e": j, "side": 1, "P": P, "stop": S, "lvl": lvl})
    return out


def chk_dicts(D):
    B = D["B"]
    mid5, vw40, mid100 = {}, {}, {}
    for x in D["f5"]:
        k = x["k"]
        if x["mid"] is not None:
            mid5[k] = -1 if x["c"] > x["mid"] else (1 if x["c"] < x["mid"] else 0)
        v = D["vw"][k]
        if x["c"] >= v * (1 + C40_EXIT):
            vw40[k] = -1
        elif x["c"] <= v * (1 - C40_EXIT):
            vw40[k] = 1
    for i, (_u, m, _lo) in D["bb100"].items():
        c = B[i]["c"]
        mid100[i] = -1 if c > m else (1 if c < m else 0)
    return {"MID5": mid5, "VWAP40": vw40, "MID100": mid100}


def events(D):
    chks = chk_dicts(D)
    D["s128"] = {}
    for v in VARIANTS:
        name, trig, flt, ex, cond = v
        c = card(v)
        if trig == "P1":
            sg = p1_signals(D, flt, ex, cond)
        elif trig == "P3":
            sg = p3_signals(D, cond)
        elif trig == "C40":
            sg = c40_signals(D, cond)
        elif trig == "F1":
            sg = f1_signals(D, cond)
        else:
            sg = w_signals(D, cond)
        D["s128"][name] = sg
        D["ev"][c["src"]] = sorted((s["k"], s["side"], (s["stop"], s["lvl"]) if "lvl" in s else s["stop"])
                                   for s in sg)
        if ex in chks:
            D["chk"][c["src"]] = chks[ex]


def all_events(DAYS, days):
    ctx = day_context(days)
    st = {}
    for D in DAYS:
        prep(D, st, ctx[D["d"]])
        events(D)
    for D in DAYS:
        for key in ("bb20", "bb100", "c20", "vw", "S5"):
            D.pop(key, None)


# ---------------------------------------------------------------- reporting

def move3(D, e, side, P):
    B = D["B"]
    me = B[e]["m"]
    out = []
    for mm in (15, 30, 60):
        tgt = me + mm - 1
        j = None
        for jj in range(e, len(B)):
            if B[jj] is None:
                continue
            if B[jj]["m"] > tgt:
                break
            j = jj
        out.append(side * (B[j]["c"] - P) if (j is not None and B[-1]["m"] >= tgt) else None)
    return out


def fmt_moves(ms):
    parts = []
    for h, lab in ((0, "+15m"), (1, "+30m"), (2, "+60m")):
        a = [m[h] for m in ms if m[h] is not None]
        if a:
            parts.append("%s %+.3f (%4.1f%%)" % (lab, sum(a) / len(a), 100.0 * sum(1 for x in a if x > 0) / len(a)))
        else:
            parts.append("%s n/a" % lab)
    return " | ".join(parts)


def screen(name, items):
    """items [(date, side, (m15, m30, m60))]."""
    ms = [x[2] for x in items]
    print("   %-14s n %5d | %s" % (name, len(items), fmt_moves(ms)))
    for s, nm in ((1, "longs"), (-1, "shorts")):
        sub = [x[2] for x in items if x[1] == s]
        if sub:
            print("   %-14s   %-6s n %5d | %s" % ("", nm, len(sub), fmt_moves(sub)))
    per = []
    okp = True
    for p, lab in zip(PERIODS, ("dev", "check", "hold")):
        a = [x[2][1] for x in items if b105.in_p(x[0], p) and x[2][1] is not None]
        if a:
            mu = sum(a) / len(a)
            okp = okp and mu > 0
            per.append("%s n %d %+.3f (%4.1f%%)" % (lab, len(a), mu, 100.0 * sum(1 for x in a if x > 0) / len(a)))
        else:
            okp = False
            per.append("%s n 0" % lab)
    a30 = [x[2][1] for x in items if x[2][1] is not None]
    share = 100.0 * sum(1 for x in a30 if x > 0) / len(a30) if a30 else 0.0
    mark = "screen PASS" if (okp and share >= 53.0) else "screen fail"
    print("   %-14s   +30m by period: %s | %s (>= 53%% right way at +30m and mean > 0 in all three)" % (
        "", "; ".join(per), mark))


def ref_b126():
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


# ---------------------------------------------------------------- today

def today_report(days):
    print("15 DEC 2026")
    print("   15 Dec is %sin the cached research data (it ends %s)." % ("" if TODAY in days else "NOT ", max(days)))
    path = os.environ.get("B128_TODAY") or TODAY_FILE
    print("   Using the Yahoo 1-minute file batch 126 used (no new download): %s" % path)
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
    all_events(Ds, comb)
    D = next(x for x in Ds if x["d"] == TODAY)
    bars = D["B"]
    print("   %s: %d bars, last closed bar %s (close %.2f); the day is %s. PARTIAL DAY: nothing after %s is seen." % (
        TODAY, len(bars), hm(bars[-1]["m"]), bars[-1]["c"], "over" if not D["replay"] else "NOT over",
        hm(bars[-1]["m"])))
    print("   CHOP XONLY on: %s | yesterday's context (C40): %s" % (
        b116.intervals(D["chop"]["XONLY"]), {1: "weak (longs)", -1: "strong (shorts)", 0: "none"}[D["ctx"]["ctx"]]))
    ung = lambda *a: True
    for v in VARIANTS:
        c = card(v)
        sg = D["s128"][v[0]]
        log = []
        rows = sim([c], ung, [D], MODE, log)
        taken = {x["e"] for x in log}
        print("   %s: %d signals; the line alone on the day %d trades, $%+.0f" % (
            c["name"], len(sg), len(rows), sum(x[3] for x in rows)))
        for s in sg:
            e = s["e"]
            m = move3(D, e, s["side"], s["P"])
            f = lambda x: "%+.2f" % x if x is not None else "n/a"
            print("      %s %s @%.2f stop %.2f | XONLY %s | +15m %s +30m %s +60m %s%s" % (
                hm(bars[e]["m"]), "L" if s["side"] > 0 else "S", s["P"], s["stop"],
                "Y" if xonly_at(D, e) else "-", f(m[0]), f(m[1]), f(m[2]),
                " TRADED" if e in taken else " (not taken)"))
        for x in log:
            print("         trade %s %s %3d @%.2f stop %.2f -> %s %.2f %s $%+.0f" % (
                hm(bars[x["e"]]["m"]), "L" if x["side"] > 0 else "S", x["q"], x["P"], x["S0"],
                hm(bars[x["j"]]["m"]), x["x"], x["why"], x["pnl"]))


# ---------------------------------------------------------------- main

def smoke():
    days = b88.load()
    trend = b95.Trend(days)
    DAYS, _cj = b107.build_days(days)
    DAYS = [D for D in DAYS if dt.date(2016, 4, 1) <= D["d"] <= dt.date(2016, 9, 30)]
    b116.prep_chop(days, DAYS, trend)
    all_events(DAYS, days)
    print("SMOKE (code check, signal counts only, 2016-04..2016-09, %d days)" % len(DAYS))
    for v in VARIANTS:
        sg = [s for D in DAYS for s in D["s128"][v[0]]]
        print("   %-14s signals %5d (longs %d, shorts %d)" % (v[0], len(sg), sum(1 for s in sg if s["side"] > 0),
                                                            sum(1 for s in sg if s["side"] < 0)))
    ung = lambda *a: True
    Dmap = {D["d"]: D for D in DAYS}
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
        bad_fill = sum(1 for D, x in log if c.get("stopentry") and x["P"] < next(
            s["lvl"] for s in D["s128"][v[0]] if s["e"] == x["e"]) - 1e-9)
        long_t = sum(1 for D, x in log if c.get("tmax") and x["why"] == "time" and
                     D["B"][x["j"]]["m"] - D["B"][x["e"]]["m"] != 60)
        print("   %-14s alone: trades %d, max a day %d, exits %s | stop-entry fills below the level %d | time exits"
              " not at 60 min %d" % (v[0], len(rows), max(per_day.values()) if per_day else 0, b119.exits(rows),
                                     bad_fill, long_t))
    _ = Dmap
    so = sys.stdout
    sys.stdout = open(os.devnull, "w")
    try:
        today_report(days)
    finally:
        sys.stdout.close()
        sys.stdout = so
    print("   TODAY report ran without error (output discarded)")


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
    print("Batch 128: 5-minute bounces with context (bounce review P1-P5), new line %s, vs NEWBASE (JB-1 off in chop)."
          % CID)
    print("P400, $750. Trade days %d (%s..%s). Rules committed before the run." % (
        len(DAYS), DAYS[0]["d"], DAYS[-1]["d"]))
    sys.stdout.flush()
    ngate = b116.make_gate(gate, trend, block="XONLY", scope="jb")
    nb = sim(base_cards, ngate, DAYS, MODE)
    ntot, ndd = sum(r[3] for r in nb), b108d.maxdd([r[3] for r in nb])
    np_ = b112.per(nb)
    ref = ref_b126()
    same = (ref is not None and len(nb) == ref[0] and abs(ntot - ref[1]) <= 1 and abs(ndd - ref[2]) <= 1
            and all(abs(np_[i] - ref[3 + i]) <= 1 for i in range(3)))
    print("REPRODUCTION CHECK vs batch 126 NEWBASE %s: NEWBASE %d trades, $%+.0f, maxDD %.0f, dev %+.0f check %+.0f"
          " hold %+.0f -> %s" % (ref, len(nb), ntot, ndd, np_[0], np_[1], np_[2], "same" if same else "FAILED CHECK"))
    if not same:
        print("STOP: NEWBASE does not reproduce; no variant run.")
        return
    print()
    Dmap = {D["d"]: D for D in DAYS}
    print("SIGNALS per variant (after the entry window, chop condition and stop rule)")
    for v in VARIANTS:
        sg = [s for D in DAYS for s in D["s128"][v[0]]]
        print("   %-14s %5d (longs %d, shorts %d)" % (v[0], len(sg), sum(1 for s in sg if s["side"] > 0),
                                                     sum(1 for s in sg if s["side"] < 0)))
    print()
    print("(1) MOVE-AFTER SCREEN on every signal: QQQ points in the trade direction from the entry price to the close"
          " +15 / +30 / +60 minutes later (% > 0)")
    for v in VARIANTS:
        items = []
        for D in DAYS:
            for s in D["s128"][v[0]]:
                items.append((D["d"], s["side"], move3(D, s["e"], s["side"], s["P"])))
        screen(v[0], items)
    items = [(D["d"], s["side"], move3(D, s["e"], s["side"], s["P"])) for D in DAYS for s in w_signals(D, "all")]
    print("   information only (no desk run): the P5 W signals on every day")
    screen("P5-W-ANY info", items)
    print()
    sys.stdout.flush()
    cg = b120.chopline_gate(ngate)
    res, names = {}, []
    for v in VARIANTS:
        c = card(v)
        res[v[0]] = sim(base_cards + [c], cg, DAYS, MODE)
        names.append(v[0])
        print("   ran %s" % v[0])
        sys.stdout.flush()
    print()
    dates = [D["d"] for D in DAYS]
    hmask = np.array([b105.in_p(d, PERIODS[2]) for d in dates])
    rng = np.random.default_rng(SEED)
    nbd = b108.daily(nb, dates)
    print("(2) DESK RESULTS vs NEWBASE (pass = beats NEWBASE in dev, check and hold AND maxDD <= NEWBASE's)")
    print("%-22s %6s %6s %10s %8s | %9s %9s %9s | %-5s | %5s %5s" % (
        "variant", "n", "won%", "total $", "maxDD", "dev $", "check $", "hold $", "pass", "boot", "b-hold"))
    print(b123.row("NEWBASE", nb)[2] + " base  |")
    passing = []
    boots = {}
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
    print("(3) DIFFERENCE vs NEWBASE per period ($ dev / check / hold), total, maxDD")
    for name in names:
        rows = res[name]
        p = b112.per(rows)
        t = sum(r[3] for r in rows)
        print("   %-22s %+8.0f %+8.0f %+8.0f | total %+8.0f | maxDD %+6.0f" % (
            name, p[0] - np_[0], p[1] - np_[1], p[2] - np_[2], t - ntot, b108d.maxdd([r[3] for r in rows]) - ndd))
    print()
    print("(4) THE LINE'S OWN TRADES inside the desk, and the move after entry for those trades")
    for name in names:
        fr = [r for r in res[name] if r[6] == CID]
        print("   %-22s %s" % (name, b112.line_stats(fr)))
        for s, nm in ((1, "longs"), (-1, "shorts")):
            print("   %-22s   %-6s %s" % ("", nm, b112.line_stats([r for r in fr if r[2] == s])))
        print("   %-22s exits: %s | other lines vs NEWBASE $%+.0f" % (
            "", b119.exits(fr), sum(r[3] for r in res[name] if r[6] != CID) - ntot))
        ms = []
        for r in fr:
            D = Dmap[r[0]]
            e = r[4][2]
            sg = next((s for s in D["s128"][name] if s["e"] == e), None)
            P = sg["P"] if sg else D["B"][e]["o"]
            ms.append(move3(D, e, r[2], P))
        print("   %-22s move after: %s" % ("", fmt_moves(ms)))
    print()
    print("(5) DEV-ONLY RANKING (2016-2021): desk dev $ vs NEWBASE; the line's own dev $ and dev +30m move")
    rk = []
    for name in names:
        p = b112.per(res[name])
        fr = [r for r in res[name] if r[6] == CID and b105.in_p(r[0], PERIODS[0])]
        sg = [(D["d"], s) for D in DAYS if b105.in_p(D["d"], PERIODS[0]) for s in D["s128"][name]]
        a30 = [m for m in (move3(Dmap[d], s["e"], s["side"], s["P"])[1] for d, s in sg) if m is not None]
        rk.append((p[0] - np_[0], name, len(fr), sum(r[3] for r in fr), b120.won(fr),
                   (sum(a30) / len(a30)) if a30 else float("nan"), len(a30)))
    for i, x in enumerate(sorted(rk, reverse=True)):
        print("   %2d. %-14s desk dev vs NEWBASE %+8.0f | line dev trades %5d won %5.1f%% $%+8.0f | dev signals +30m"
              " %+.3f (n %d)" % (i + 1, x[1], x[0], x[2], x[4], x[3], x[5], x[6]))
    print()
    best = max(names, key=lambda nm: sum(r[3] for r in res[nm]))
    print("(6) BEST VARIANT by desk total: %s. Year by year (line's own trades; desk difference vs NEWBASE)" % best)
    rows = res[best]
    fr = [r for r in rows if r[6] == CID]
    for y in sorted({d.year for d in dates}):
        ly = [r for r in fr if r[0].year == y]
        dy = sum(r[3] for r in rows if r[0].year == y) - sum(r[3] for r in nb if r[0].year == y)
        print("   %d  line trades %5d | won %5.1f%% | line $%+8.0f (longs $%+7.0f, shorts $%+7.0f) | desk vs NEWBASE"
              " $%+8.0f" % (y, len(ly), b120.won(ly), sum(r[3] for r in ly), sum(r[3] for r in ly if r[2] > 0),
                            sum(r[3] for r in ly if r[2] < 0), dy))
    print()
    print("(7) VERDICT (frozen rule): " + ("passing: %s" % ", ".join(
        "%s (boot %.3f%s)" % (n, boots[n][0], ", could be luck" if boots[n][0] < 0.90 else "") for n in passing)
        if passing else "no variant passes") + ". Nothing is approved by this batch.")
    print()
    sys.stdout.flush()
    today_report(days)


if __name__ == "__main__":
    if os.environ.get("B128_SMOKE"):
        smoke()
    else:
        main()
