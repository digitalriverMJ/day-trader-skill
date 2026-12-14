"""Batch 104: THE WATCHER TRAINING GROUND (a trend detection scoreboard). Research only: no orders, no broker calls
except free market-data reads, nothing here changes trader-desk/, a card, a trigger or a running process.
Jose, 14 Dec 2026: "I didn't want to create a new strategy. All I wanted to do was create a watcher that we can
keep training, you adjusting until you're happy that it can catch the trends, the day trends or the intermediate
day trends." The Watcher is a trend DETECTOR (UP / DOWN / NONE now), not a trade. This batch scores DETECTION
against a truth labelled after the fact: how fast and how reliably a detector recognises a trend that is really
there. There is no $ P&L anywhere in this batch.
THIS PROTOCOL (TRUTH, SCOREBOARD, BASELINES, DETECTOR FAMILIES AND GRIDS, TRAINING PROTOCOL AND PASS RULE) WAS
WRITTEN AND COMMITTED BEFORE ANY DETECTOR SCORE WAS LOOKED AT. Any later change is added below as a labelled
AMENDMENT and counted as an extra variant. Jose's two additions of 14 Dec (BREAK WITH GRACE and AUTO TREND LINE)
arrived before this commit and are part of the frozen protocol, not amendments.

DATA. QQQ 1-minute SIP research files via run_batch88.load (regular session 09:30-15:59 New York), 2016-01-04 ..
2026-12-02 (the 3-10 Dec 2026 extension is used only to warm the 14 Dec replay). All loaded sessions form ONE
continuous 1-minute series in time order (indicators that carry across days see yesterday's bars, overnight gap
included). SCORED DAYS = batch 99's trade days (not a 1:00 p.m. early close, at least 385 bars, a bar at or after
15:55) that have ADR20. ADR20 = mean session high - low of the previous 20 trade days (as batch 103, run_batch103
is_trade_day). ATR5 = batch 99's 5-minute ATR14 (run_batch99.ATR, carried across days; at a 1-minute bar = the
ATR of the last 5-minute bar ended by that bar). VWAP = session VWAP (run_batch99.vwap_list). 5-minute bars =
clock buckets (minute - 570) // 5 built per session with run_batch99.five_min and chained into one continuous
series; a bucket k is COMPLETED at the close of the 1-minute bar with minute >= 570 + 5k + 4 (clock completion).
A 5-minute detector's call at a minute is its state at the last completed 5-minute bar (possibly yesterday's).

1. THE TRUTH (hindsight labels; no detector sees them). Per scored session, a zigzag on 1-minute CLOSES (no
  overnight carry), reversal threshold R: INTERMEDIATE R_I = 0.25 x ADR20, minimum leg 15 minutes; DAY R_D =
  0.50 x ADR20, minimum leg 45 minutes.
  Zigzag: from the first close track the running high and low (closes). The direction is set the first time
  close - running low >= R (UP; the first pivot is the running low, first bar holding it) or running high - close
  >= R (DOWN; the first pivot is the running high). Then in UP the running maximum is tracked; when max - close >=
  R the max (first bar holding it) is a HIGH pivot and the direction turns DOWN (mirror). At the end of the
  session the last running extreme is the final pivot. Legs run between consecutive pivots; a leg ending at a
  high is UP.
  Minimum duration: repeatedly take the leg with the shortest duration (minutes between its pivots; ties: the
  smaller move, then the earlier) and, while it is shorter than the minimum: an interior leg is removed with both
  its pivots and the two pivots around the gap are re-anchored (a high to the highest close, a low to the lowest
  close, first bar holding it, strictly between its neighbouring pivots), so its neighbours merge into one leg; a
  short FIRST leg removes the first pivot (the next pivot is re-anchored from the session start); a short LAST
  leg removes the final pivot (the previous pivot is re-anchored to the session end); a day whose only leg is
  short has no legs. Every remaining leg moves >= R and lasts >= the minimum.
  Labels: the minutes after a leg's start pivot up to and including its end pivot get the leg's direction. The
  minutes up to and including the first pivot (the part of the day before a trend was there) and the minutes after
  the final pivot (the unfinished tail) are NONE: any call there is early or late but not scored.
  Printed: legs per day, days without a leg, share of minutes labelled, median leg length (minutes) and size ($, %
  of price, in R), per level and period.

2. THE SCOREBOARD. A detector outputs UP / DOWN / NONE at every minute using only bars closed by that minute.
  Per level and period, over the labelled minutes of the scored days:
  (a) AGREEMENT = share of labelled minutes where the call equals the label (NONE counts wrong); PRECISION =
      share of UP/DOWN calls on labelled minutes that are right; COVER = share of labelled minutes with an UP/DOWN
      call.
  (b) DETECTION LAG per true leg (start pivot s, end pivot e, direction d): j = the first minute in [s, e] at which
      the call is d and stays d for 5 minutes (minutes j..j+4 of the same session, or to the session end); lag =
      minute(j) - minute(s). A call already in place at the pivot counts as lag 0 (a sticky detector pays on the
      leg it missed). MISSED = no such j up to e. Reported: median and 75th percentile over ALL legs with a missed
      leg counted as infinitely late (the PASS number), the same over detected legs only, and the missed share.
  (c) CAPTURED = per leg d x (close(e) - close(j)) / (d x (close(e) - close(s))), clipped to [0, 1], 0 when
      missed; averaged over legs. The share of the leg's move the desk can still use.
  (d) FALSE FLIPS per day: a change of call at minute j (call(j) != call(j-1), same session) TO UP or DOWN, where
      the label at j is UP or DOWN and differs from the new call, and the call changes again within 15 minutes
      (same session); counted per scored day.
  HEADLINE S = agreement x (1 - false flips per day / 10). Every part is reported too.

BASELINES, scored the same way:
  B0 sign(close now - close 30 bars ago) on the continuous series (0 = NONE).
  B1 side of the session VWAP (close above = UP, below = DOWN, equal = NONE).
  B2 coin flip: each session cut into 30-minute blocks from 09:30, each block UP or DOWN at random; 20 seeds
     (104 .. 123); "B2" alone = seed 104; the distribution over the 20 seeds is the LUCK CONTROL.
  B3 THE CURRENT LIVE WATCHER'S VERDICT (trend_watcher.verdict on desk.trend_read), rebuilt minute by minute as
     batch 99 did: DAY = run_batch99.day_read logic on completed 10-minute buckets (with the 14 Dec 11:51 fix);
     OPEN = the last two completed 10-minute bars (both higher high and higher low = UP, both lower = DOWN);
     F1 = the last two completed 30-minute bars, only once 60 minutes have passed (minute + 1 - 570 >= 60);
     F2 = close vs session VWAP AND the 5-minute EMA50 (one continuous 5-minute series, seeded with the first
     close) against its value 6 completed 5-minute bars earlier; F4 = the 09:59 close vs yesterday's close from
     10:00. verdict = BUYERS when DAY, F1 and F2 are all UP -> UP; SELLERS when all DOWN -> DOWN; MIXED -> NONE.
  Information only (not baselines of the PASS rule): each read DAY, OPEN, F1, F2, F4 alone (NEUTRAL = NONE), and
  B3z = the live TREND REPORT zigzag added to trend_watcher.py on 14 Dec (a zigzag on today's closes turning only
  after a full R against it: the zigzag-confirm rule below with k = 1 at the level's R).

3. CANDIDATE DETECTORS (grids frozen here).
  ZZC zigzag-confirm (level-specific): an online zigzag per session on closes with threshold k x R_level, k in
      {0.3, 0.5, 0.7}: NONE until close - running low >= kR (UP) or running high - close >= kR (DOWN); in UP the
      call turns DOWN when close <= running max - kR (mirror). 3 per level.
  ST1 / ST5 Supertrend on 1-minute / 5-minute bars (continuous series; ATR = Wilder RMA of the true range seeded
      with the first value; hl2 basis; standard final-band carry; the flip compares the close with the previous
      final bands, as run_batch103.Ind5): ATR period {7, 10, 14} x multiplier {1.5, 2, 2.5, 3}. 12 + 12.
  EMA1 / EMA5 EMA cross on 1-minute / 5-minute closes (continuous; seeded with the first close): fast {5, 9, 13}
      x slow {20, 34, 50}; UP when fast > slow, DOWN when fast < slow. 9 + 9.
  DON Donchian break on 1-minute bars (continuous): UP when the close > the highest high of the previous N bars,
      DOWN when the close < the lowest low of the previous N bars, else the last break holds; N {15, 30, 60}. 3.
  LR linear-regression slope of the last N 1-minute closes (continuous, including the current bar): t = slope /
      its standard error (OLS); UP when t >= c, DOWN when t <= -c, else NONE; N {15, 30, 60} x c {1, 2, 3}. 9.
  SW swing structure on 5-minute swings (continuous 5-minute series). Swing low at 5-minute bar s: low(s) <
      low(s-1), low(s) < low(s-2), low(s) <= low(s+1), low(s) <= low(s+2) (batch 99 W2's fractal), confirmed when
      bar s+2 completes; swing high mirror. STRUCTURE (at each confirmation) = UP when the last two swing highs
      AND the last two swing lows are rising, DOWN when both falling, else 0. A structure signal fires when the
      structure becomes UP or DOWN having been different at the previous confirmation. Variants: SW-hold (the call
      is the last structure signal), SW-none (the call is the current structure, 0 = NONE), SW-break (as SW-hold,
      plus: in UP, a 1-minute close below the last confirmed swing low turns the call DOWN at once; in DOWN, a
      close above the last confirmed swing high turns it UP). 3.
  BWG-SW BREAK WITH GRACE on SW-break (Jose, 14 Dec: the rising trend from the 12:30 low dipped just under the last
      higher low 636.76 to 636.67 at 14:30, was taken back within minutes and kept going up; "the trend never
      changed"): in UP a break starts at the first 1-minute close below level - b x ATR5 (level = the last
      confirmed swing low at that minute, fixed for that break); the call flips to DOWN only when G minutes (1-minute
      bars) pass from the break with no 1-minute close back above the level; a close above the level within G
      minutes ends the break, keeps UP and marks a FALSE BREAK event. Mirror in DOWN with the last swing high. A
      structure signal during a pending break clears it. b in {0, 0.25, 0.5}, G in {5, 10, 15}. 9.
  BWG-ZZ BREAK WITH GRACE on ZZC (level-specific): in UP a break starts at the first close <= running max - kR -
      b x ATR5; the reversal line (running max - kR) is fixed for that break; flip to DOWN only if no close above
      the line within G minutes (then the new running low is the lowest close since the break); a close above it
      ends the break (FALSE BREAK) and UP is kept. Mirror. k {0.3, 0.5, 0.7} x b {0, 0.25, 0.5} x G {5, 10, 15}.
      27 per level.
  ATL AUTO TREND LINE (Jose, 14 Dec; trend_watcher.zigzag and trend_watcher.trend_line as committed in e34bb4d,
      re-implemented minute by minute and checked against the live functions on sampled minutes before the run):
      at each minute, the live zigzag on the session's closes with threshold z x ADR20 gives the current direction
      and pivot; trend_line draws from the pivot's 5-minute bucket the steepest line under the later 5-minute lows
      (over the highs for DOWN) that no low has crossed, using the 5-minute buckets after the pivot bucket and before
      the bucket of the current minute; TOUCHES = buckets whose low is within 0.15 x ATR of the line (ATR = mean of
      the last 14 true ranges of today's 5-minute buckets, the current one included), 15+ minutes apart; BROKEN =
      the last two of those buckets close beyond the line drawn through the buckets before them. No line (fewer
      than 3 such buckets) = no touches and no break.
      (i) the call is the zigzag direction until BROKEN; a break latches for that pivot until the zigzag makes a
      new extreme in its direction (clears the latch) or turns (new pivot); while latched the call is NONE or the
      OPPOSITE direction (grid). (ii) the same, but a NEW direction (each new zigzag pivot, the first of the day
      included) is only said once its line has at least T touches (until then NONE); once said it stays said for
      that pivot. z {0.25, 0.50} x latched call {NONE, OPPOSITE} x T {0 (= variant i), 1, 2}. 12, scored on both
      levels.
  KALMAN / simple-filter trend: not included (optional in the brief; left out to keep the grid small).
  MODEL (level-specific) L2 logistic regression (run_batch103.fit_logit, lam 1.0, standardised, missing = 0)
      predicting the CURRENT truth label (UP = 1 vs DOWN = 0) at labelled minutes, on a per-minute version of the
      batch 103 metric library (27 metrics: vwap_dist, vwap_side, vwap_slope30, move_adr, vwap_share, er30, er60,
      dmi, supertrend, ema_slope, ema_stack, ha_streak, range_pos, orb, vs_yclose, vs_yhl, gap, candles20,
      body20, bb_walk, ext_recency, day_read, adx, er60_abs, body_ratio, range_adr, tod; hl_lh and rvol are left
      out for speed; windows within the session as batch 103; the 5-minute ones from run_batch103.Ind5 on the
      continuous 5-minute series, the last completed bucket of the day, else missing). WALK-FORWARD ONLY: year Y
      (2017 .. 2026) is predicted by a model trained on every 5th labelled minute of all scored days of the years
      before Y; 2016 has no prediction. Call UP when p > 0.5 + m, DOWN when p < 0.5 - m, else NONE; m {0, 0.05,
      0.10, 0.15}. 4 per level. Its TRAIN score uses 2017-2021.
  COMBINATIONS (level-specific, built from each non-model family's TRAIN-best of that level: ZZC, ST1, ST5, EMA1,
      EMA5, DON, LR, SW, BWG-SW, BWG-ZZ, ATL = 11 families):
      CV family AND VWAP side: strict (the family call where it equals the VWAP side, else NONE) and hold (where they
      agree the call is that side, else the last agreed call holds, carried on the continuous series). 22.
      CP any two families agreeing: strict and hold the same way. 55 pairs x 2 = 110.

4. TRAINING PROTOCOL. TRAIN 2016-01-04..2021-12-31; VALIDATE 2022-01-01..2023-12-31; LOCKED TEST
  2024-01-01..2026-12-02. For each level separately:
  (1) every variant is scored on TRAIN; each family's best = the highest TRAIN S (ties: the lower all-legs median
      lag, then the grid order). Families: ZZC, ST1, ST5, EMA1, EMA5, DON, LR, SW, BWG-SW, BWG-ZZ, ATL, MODEL,
      CV, CP (14).
  (2) the 5 family-bests with the highest TRAIN S are the finalists (at most 5 per level).
  (3) VALIDATE: the finalist with the highest VALIDATE S is THE CHOSEN DETECTOR of the level.
  (4) LOCKED TEST: scored ONCE, only the chosen detector of each level and the baselines (B0, B1, B2 x 20 seeds,
      B3; the information reads too). The code computes no TEST score for anything else.
  PASS (per level) = on the LOCKED TEST the chosen detector (a) has a higher S than B0, B1, B2 (seed 104) and B3;
  (b) has a lower all-legs median lag than each of them (an infinite median never beats); (c) has false flips per
  day not above B3's; and (d) LUCK: its S is above the MAXIMUM S of B2 over the 20 seeds.
  The chosen rule of each level is written to trader/research/watcher_v_next.json (git-ignored) with its exact
  rule and its PASS / FAIL, so a later step can build it into the live Watcher if Jose agrees. This batch does NOT
  change the live Watcher.
  Variants counted per level: ZZC 3, ST1 12, ST5 12, EMA1 9, EMA5 9, DON 3, LR 9, SW 3, BWG-SW 9, BWG-ZZ 27, ATL 12,
  MODEL 4, CV 22, CP 110 = 244 (printed by the script).

5. JOSE'S EXTRA REPORTS (information; computed on TRAIN in the training section and on all years after the locked
  test). (A) BREAKS OF THE LAST HIGHER LOW / LOWER HIGH: while SW-hold says UP, the first 1-minute close below
  the last confirmed 5-minute swing low (once per swing level; mirror for DOWN): the share taken back (a close above
  the level) within 5, 10 and 15 minutes, and the truth label (both levels) 15 and 30 minutes after the break, as
  WITH the prior trend / AGAINST / NONE, by group (taken back in 1-5, 6-10, 11-15 minutes, not within 15).
  (B) TOUCHES: at every completed 5-minute bucket where the ATL core (z = 0.25, the live setting) has a direction, a
  line and no break so far for that pivot: the chance the truth leg (both levels) is still going 30 minutes later
  (the label at that minute equals the zigzag direction and that same truth leg ends 30+ minutes later), by touches
  0, 1, 2 and 3+.
  (C) FALSE BREAK events per day of the BWG-SW and BWG-ZZ family-bests.

6. REPLAY 14 DEC 2026 (information). QQQ IEX 1-minute bars from the Alpaca data API saved before the run to
  scratchpad/b104/qqq_iex_1m_1214.json ($B104_TODAY; only bars closed by the file time; the day may not be over),
  history = the research series from 2026-08-03 through the 3-10 Dec SIP extension plus IEX bars for 11 Dec
  (scratchpad/b103/hist_0.json, $B104_HIST). Shown: ADR20, the truth legs so far (hindsight on the bars so far)
  for both levels, the chosen detectors' and B3's calls through the day (every change) with the lag and captured
  share on each leg, the BWG-SW and BWG-ZZ family-bests minute by minute 14:15-14:45 with their break / false
  break / flip events, and the ATL family-best's changes. The model (if chosen) uses its walk-forward 2026 weights.

BEFORE THE FIRST RUN (code checks only, no detector score looked at): a smoke run on 2016 (B104_SMOKE=1) checked
the truth invariants (alternation, every leg >= R and >= the minimum length), the rebuilt DAY read against
run_batch99.day_read, the ATL core against trend_watcher.zigzag / trend_line on sampled minutes, the scoreboard on
the truth itself used as a call (agreement 1, no false flips), and the run time of every family. If the full grid
had been too slow it would have been cut here, before the run, and noted; no cut was needed.
Usage: python3 -I research/run_batch104.py > trader/research/batch104_out.txt
"""
import datetime as dt
import json
import math
import os
import sys
import time
from itertools import combinations
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch99 as b99  # noqa: E402

b88 = b99.b88
os.environ.setdefault("RESEARCH_DATA", b88.DATA)
import run_batch103 as b103  # noqa: E402

tw = b99.tw

NY = ZoneInfo("America/New_York")
START, END = dt.date(2016, 1, 4), dt.date(2026, 12, 2)
PERIODS = {"TRAIN": (START, dt.date(2021, 12, 31)), "TRAIN17": (dt.date(2017, 1, 1), dt.date(2021, 12, 31)),
           "VALIDATE": (dt.date(2022, 1, 1), dt.date(2023, 12, 31)), "TEST": (dt.date(2024, 1, 1), END),
           "ALL": (START, END)}
LEVELS = (("INT", 0.25, 15), ("DAY", 0.50, 45))
HOLD, FF_WIN, N_SEEDS, SEED = 5, 15, 20, 104
SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
TODAY = dt.date(2026, 12, 14)
TODAY_FILE = os.environ.get("B104_TODAY", os.path.join(SCRATCH, "b104", "qqq_iex_1m_1214.json"))
HIST_FILE = os.environ.get("B104_HIST", os.path.join(SCRATCH, "b103", "hist_0.json"))
OUT_JSON = os.path.join(REPO, "trader", "research", "watcher_v_next.json")
SMOKE = os.environ.get("B104_SMOKE") == "1"
EPS = 1e-9
FEATS = ["vwap_dist", "vwap_side", "vwap_slope30", "move_adr", "vwap_share", "er30", "er60", "dmi", "supertrend",
         "ema_slope", "ema_stack", "ha_streak", "range_pos", "orb", "vs_yclose", "vs_yhl", "gap", "candles20",
         "body20", "bb_walk", "ext_recency", "day_read", "adx", "er60_abs", "body_ratio", "range_adr", "tod"]
FI = {f: k for k, f in enumerate(FEATS)}
WORD = {1: "UP", -1: "DOWN", 0: "NONE"}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def log(s):
    sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), s))
    sys.stderr.flush()


def ffill_events(ev):
    """ev int8 with 0 = no event: the last nonzero value carried forward (0 before the first)."""
    idx = np.where(ev != 0, np.arange(len(ev)), -1)
    idx = np.maximum.accumulate(idx)
    return np.where(idx >= 0, ev[np.maximum(idx, 0)], 0).astype(np.int8)


# ---------------------------------------------------------------- the continuous series

class Series(object):
    def __init__(self, day_list):
        self.day_list = day_list
        self.dates = [d for d, _ in day_list]
        nd = len(day_list)
        nb = np.array([len(b) for _, b in day_list])
        self.start = np.concatenate([[0], np.cumsum(nb)[:-1]]).astype(int)
        self.end = (self.start + nb).astype(int)
        allb = [x for _, b in day_list for x in b]
        self.N = len(allb)
        self.O = np.array([x["o"] for x in allb], float)
        self.H = np.array([x["h"] for x in allb], float)
        self.L = np.array([x["l"] for x in allb], float)
        self.C = np.array([x["c"] for x in allb], float)
        self.V = np.array([x["v"] for x in allb], float)
        self.M = np.array([x["m"] for x in allb], int)
        self.D = np.repeat(np.arange(nd), nb)
        self.year = np.array([d.year for d in self.dates])[self.D]
        vw, atr, f5 = [], [], []
        at = b99.ATR()
        for k, (d, bars) in enumerate(day_list):
            for x in bars:
                x["hm"] = hm(x["m"])
            vw += b99.vwap_list(bars)
            B = b99.five_min(bars)
            am = at.day(bars, B)
            atr += [float("nan") if a is None else a for a in am]
            for b in B:
                f5.append((k, b["k"], b["o"], b["h"], b["l"], b["c"]))
        self.VW = np.array(vw, float)
        self.A = np.array(atr, float)
        self.A0 = np.nan_to_num(self.A, nan=0.0)
        f5 = np.array(f5, float)
        self.d5 = f5[:, 0].astype(int)
        self.k5 = f5[:, 1].astype(int)
        self.o5, self.h5, self.l5, self.c5 = f5[:, 2], f5[:, 3], f5[:, 4], f5[:, 5]
        comp = self.d5 * 10000 + 570 + 5 * self.k5 + 4
        key = self.D * 10000 + self.M
        self.avail5 = np.searchsorted(comp, key, side="right") - 1
        ok = self.avail5 >= 0
        same = np.zeros(self.N, bool)
        same[ok] = self.d5[self.avail5[ok]] == self.D[ok]
        self.avail5_today = np.where(same, self.avail5, -1)
        # trade days, ADR20, yesterday
        self.trade = np.array([b103.is_trade_day(d, b) for d, b in day_list])
        self.adr = np.full(nd, np.nan)
        rngs = []
        self.yc = np.full(nd, np.nan)
        self.yh = np.full(nd, np.nan)
        self.yl = np.full(nd, np.nan)
        for k, (d, bars) in enumerate(day_list):
            if len(rngs) >= 20:
                self.adr[k] = sum(rngs[-20:]) / 20.0
            if k > 0:
                pb = day_list[k - 1][1]
                self.yc[k] = pb[-1]["c"]
                self.yh[k] = max(x["h"] for x in pb)
                self.yl[k] = min(x["l"] for x in pb)
            if self.trade[k] and d >= START:
                rngs.append(max(x["h"] for x in bars) - min(x["l"] for x in bars))
        self.scored = self.trade & np.isfinite(self.adr) & np.isfinite(self.yc) & \
            np.array([START <= d <= END for d in self.dates])

    def map5(self, v5, today_only=False):
        a = self.avail5_today if today_only else self.avail5
        out = np.zeros(self.N, v5.dtype)
        ok = a >= 0
        out[ok] = v5[a[ok]]
        return out


# ---------------------------------------------------------------- the truth

def zz_pivots(c, R):
    n = len(c)
    piv = []
    hi = lo = c[0]
    hi_i = lo_i = 0
    dirn, ext, ext_i = 0, None, None
    for j in range(1, n):
        x = c[j]
        if dirn == 0:
            if x > hi:
                hi, hi_i = x, j
            if x < lo:
                lo, lo_i = x, j
            if x - lo >= R - EPS:
                piv.append([lo_i, -1])
                dirn, ext, ext_i = 1, x, j
            elif hi - x >= R - EPS:
                piv.append([hi_i, 1])
                dirn, ext, ext_i = -1, x, j
        elif dirn == 1:
            if x > ext:
                ext, ext_i = x, j
            elif ext - x >= R - EPS:
                piv.append([ext_i, 1])
                dirn, ext, ext_i = -1, x, j
        else:
            if x < ext:
                ext, ext_i = x, j
            elif x - ext >= R - EPS:
                piv.append([ext_i, -1])
                dirn, ext, ext_i = 1, x, j
    if dirn != 0:
        piv.append([ext_i, dirn])
    return piv


def reanchor(piv, j, c):
    n = len(c)
    lo_b = piv[j - 1][0] + 1 if j > 0 else 0
    hi_b = piv[j + 1][0] - 1 if j < len(piv) - 1 else n - 1
    seg = c[lo_b:hi_b + 1]
    piv[j][0] = lo_b + int(np.argmax(seg) if piv[j][1] > 0 else np.argmin(seg))


def merge_legs(piv, c, m, dmin):
    piv = [list(p) for p in piv]
    while len(piv) >= 2:
        K = len(piv) - 1
        best = None
        for k in range(K):
            dur = m[piv[k + 1][0]] - m[piv[k][0]]
            key = (dur, abs(c[piv[k + 1][0]] - c[piv[k][0]]), k)
            if best is None or key < best:
                best = key
        if best[0] >= dmin:
            break
        k = best[2]
        if K == 1:
            return []
        if k == 0:
            del piv[0]
            reanchor(piv, 0, c)
        elif k == K - 1:
            del piv[-1]
            reanchor(piv, len(piv) - 1, c)
        else:
            del piv[k:k + 2]
            reanchor(piv, k - 1, c)
            reanchor(piv, k, c)
    return piv


class Truth(object):
    def __init__(self, S, frac, dmin, days=None):
        self.lab = np.zeros(S.N, np.int8)
        self.legend = np.full(S.N, -1, int)
        ls, le, ld, lday, lR = [], [], [], [], []
        rng = range(len(S.dates)) if days is None else days
        for d in rng:
            if days is None and not S.scored[d]:
                continue
            s, e = S.start[d], S.end[d]
            R = frac * S.adr[d]
            if not np.isfinite(R):
                continue
            c = S.C[s:e]
            piv = merge_legs(zz_pivots(c, R), c, S.M[s:e], dmin)
            for k in range(len(piv) - 1):
                a, b = piv[k][0], piv[k + 1][0]
                dirn = 1 if piv[k + 1][1] > 0 else -1
                self.lab[s + a + 1:s + b + 1] = dirn
                self.legend[s + a + 1:s + b + 1] = s + b
                ls.append(s + a)
                le.append(s + b)
                ld.append(dirn)
                lday.append(d)
                lR.append(R)
        self.ls, self.le = np.array(ls, int), np.array(le, int)
        self.ld, self.lday, self.lR = np.array(ld, int), np.array(lday, int), np.array(lR, float)


# ---------------------------------------------------------------- the scoreboard

def qt(x, q):
    """Quantile with linear interpolation where +inf (missed) counts as larger than everything."""
    x = np.sort(np.asarray(x, float))
    if len(x) == 0:
        return float("nan")
    pos = q * (len(x) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if not np.isfinite(x[hi]) or not np.isfinite(x[lo]):
        return float("inf")
    return float(x[lo] + (x[hi] - x[lo]) * (pos - lo))


class Board(object):
    def __init__(self, S, T, name):
        self.S, self.T, self.name = S, T, name
        dts = np.array(S.dates)
        self.pm = {}
        for p, (a, b) in PERIODS.items():
            self.pm[p] = S.scored & np.array([a <= d <= b for d in S.dates])
        self.mm = {p: v[S.D] & (T.lab != 0) for p, v in self.pm.items()}
        self.lm = {p: v[T.lday] for p, v in self.pm.items()}
        self.nd = {p: int(v.sum()) for p, v in self.pm.items()}
        del dts

    def score(self, call, periods):
        S, T = self.S, self.T
        call = np.asarray(call, np.int8)
        lab = T.lab
        N = S.N
        right = (call == lab) & (lab != 0)
        dirc = call != 0
        # held for HOLD minutes (same session or to its end)
        held = np.ones(N, bool)
        for k in range(1, HOLD):
            sh = np.zeros(N, bool)
            sh[:-k] = (call[k:] == call[:-k]) | (S.D[k:] != S.D[:-k])
            held &= sh
        lag = np.full(len(T.ls), np.inf)
        cap = np.zeros(len(T.ls))
        for dirn in (1, -1):
            pos = np.flatnonzero((call == dirn) & held)
            sel = np.flatnonzero(T.ld == dirn)
            if not len(sel):
                continue
            if len(pos):
                k = np.searchsorted(pos, T.ls[sel], side="left")
                j = pos[np.minimum(k, len(pos) - 1)]
                ok = (k < len(pos)) & (j <= T.le[sel])
            else:
                j = T.ls[sel]
                ok = np.zeros(len(sel), bool)
            jj = np.where(ok, j, T.ls[sel])
            lag[sel] = np.where(ok, S.M[jj] - S.M[T.ls[sel]], np.inf)
            tot = dirn * (S.C[T.le[sel]] - S.C[T.ls[sel]])
            rem = dirn * (S.C[T.le[sel]] - S.C[jj])
            cap[sel] = np.where(ok, np.clip(rem / np.where(tot > 0, tot, 1.0), 0.0, 1.0), 0.0)
        # false flips
        chg = np.zeros(N, bool)
        chg[1:] = (call[1:] != call[:-1]) & (S.D[1:] == S.D[:-1])
        cpos = np.flatnonzero(chg)
        cand = np.flatnonzero(chg & (call != 0) & (lab != 0) & (call != lab))
        nx = np.searchsorted(cpos, cand, side="right")
        has = nx < len(cpos)
        nn = cpos[np.minimum(nx, max(len(cpos) - 1, 0))] if len(cpos) else cand
        rev = has & (S.D[nn] == S.D[cand]) & (S.M[nn] - S.M[cand] <= FF_WIN)
        ffm = np.zeros(N, bool)
        ffm[cand[rev]] = True
        out = {}
        for p in periods:
            mm = self.mm[p]
            nl = mm.sum()
            agree = right[mm].sum() / nl if nl else float("nan")
            nd_ = (mm & dirc).sum()
            prec = right[mm & dirc].sum() / nd_ if nd_ else float("nan")
            cover = nd_ / nl if nl else float("nan")
            lm = self.lm[p]
            lg = lag[lm]
            det = lg[np.isfinite(lg)]
            ff = (ffm & self.pm[p][S.D]).sum() / max(self.nd[p], 1)
            out[p] = {"agree": agree, "prec": prec, "cover": cover, "lag_med": qt(lg, 0.5), "lag_p75": qt(lg, 0.75),
                      "dlag_med": qt(det, 0.5) if len(det) else float("nan"),
                      "dlag_p75": qt(det, 0.75) if len(det) else float("nan"),
                      "missed": 1.0 - len(det) / max(len(lg), 1), "captured": float(cap[lm].mean()) if lm.any() else 0.0,
                      "ff": ff, "S": agree * (1 - ff / 10.0), "n_legs": int(lm.sum()), "n_min": int(nl),
                      "n_days": self.nd[p]}
        return out


def fmt_lag(x):
    return "never" if not np.isfinite(x) else "%.0f" % x


def line(name, r):
    return ("%-44s S %.4f | agree %.3f prec %.3f cover %.3f | lag med %s p75 %s min (detected legs: med %s p75 %s)"
            " missed %4.1f%% | captured %.3f | false flips/day %.2f" % (
                name, r["S"], r["agree"], r["prec"], r["cover"], fmt_lag(r["lag_med"]), fmt_lag(r["lag_p75"]),
                fmt_lag(r["dlag_med"]), fmt_lag(r["dlag_p75"]), 100 * r["missed"], r["captured"], r["ff"]))


# ---------------------------------------------------------------- live Watcher reads (B3)

def day_read_list(m10):
    n = len(m10)
    if n < 3:
        return 0
    hi_i = max(range(n), key=lambda q: (m10[q][0], q))
    lo_i = min(range(n), key=lambda q: (m10[q][1], -q))
    hi, lo = m10[hi_i][0], m10[lo_i][1]
    if hi_i > lo_i and hi_i <= n - 3 and all(x[0] < hi for x in m10[-2:]):
        return -1
    if lo_i > hi_i and lo_i <= n - 3 and all(x[1] > lo for x in m10[-2:]):
        return 1
    if lo_i > hi_i and lo_i >= n - 2:
        return -1
    if hi_i > lo_i and hi_i >= n - 2:
        return 1
    return 0


def hhll(a, b):
    if b[0] < a[0] and b[1] < a[1]:
        return -1
    if b[0] > a[0] and b[1] > a[1]:
        return 1
    return 0


def buckets(m, h, l, size):
    keys = (m - 570) // size
    uk, first = np.unique(keys, return_index=True)
    out = []
    for q, k in enumerate(uk):
        a = first[q]
        b = first[q + 1] if q + 1 < len(uk) else len(keys)
        out.append((float(h[a:b].max()), float(l[a:b].min())))
    comp = 570 + size * uk + size - 1
    return out, comp


def ema_list(x, n):
    a = 2.0 / (n + 1)
    out = np.empty(len(x))
    e = None
    for k, v in enumerate(x.tolist()):
        e = v if e is None else e + a * (v - e)
        out[k] = e
    return out


def live_reads(S):
    N = S.N
    R = {k: np.zeros(N, np.int8) for k in ("DAY", "OPEN", "F1", "F2", "F4")}
    e50 = ema_list(S.c5, 50)
    g = S.avail5
    ok = g >= 6
    prev = np.where(ok, e50[np.maximum(g - 6, 0)], np.nan)
    cur = np.where(g >= 0, e50[np.maximum(g, 0)], np.nan)
    with np.errstate(invalid="ignore"):
        dn = ok & (S.C < S.VW) & (cur < prev)
        up = ok & (S.C > S.VW) & (cur > prev)
    R["F2"][dn] = -1
    R["F2"][up] = 1
    for d in range(len(S.dates)):
        s, e = S.start[d], S.end[d]
        m, h, l, c = S.M[s:e], S.H[s:e], S.L[s:e], S.C[s:e]
        m10, comp10 = buckets(m, h, l, 10)
        n10 = np.searchsorted(comp10, m, side="right")
        dv = [day_read_list(m10[:n]) for n in range(len(m10) + 1)]
        ov = [0, 0] + [hhll(m10[n - 2], m10[n - 1]) for n in range(2, len(m10) + 1)]
        R["DAY"][s:e] = np.array(dv, np.int8)[n10]
        R["OPEN"][s:e] = np.array(ov, np.int8)[n10]
        m30, comp30 = buckets(m, h, l, 30)
        n30 = np.searchsorted(comp30, m, side="right")
        fv = [0, 0] + [hhll(m30[n - 2], m30[n - 1]) for n in range(2, len(m30) + 1)]
        f1 = np.array(fv, np.int8)[n30]
        f1[m + 1 - 570 < 60] = 0
        R["F1"][s:e] = f1
        pre = np.flatnonzero(m < 600)
        if len(pre) and np.isfinite(S.yc[d]):
            pc = c[pre[-1]]
            v = -1 if pc < S.yc[d] else (1 if pc > S.yc[d] else 0)
            f4 = np.zeros(e - s, np.int8)
            f4[m >= 599] = v
            R["F4"][s:e] = f4
    v = np.zeros(N, np.int8)
    v[(R["DAY"] == 1) & (R["F1"] == 1) & (R["F2"] == 1)] = 1
    v[(R["DAY"] == -1) & (R["F1"] == -1) & (R["F2"] == -1)] = -1
    R["B3"] = v
    return R


# ---------------------------------------------------------------- detectors

def det_zz(S, frac, k, b=0.0, G=0, trace=None, events=None):
    """ZZC (b = 0, G = 0) and BWG-ZZ, per session. trace: list to collect (i, text). events: dict counter."""
    C, A = S.C.tolist(), S.A0.tolist()
    out = np.zeros(S.N, np.int8)
    fb = 0
    for d in range(len(S.dates)):
        R = frac * S.adr[d]
        if not np.isfinite(R):
            continue
        th = k * R
        s, e = int(S.start[d]), int(S.end[d])
        st, hi, lo, ext, pend = 0, C[s], C[s], None, None
        for i in range(s, e):
            c = C[i]
            if st == 0:
                if c > hi:
                    hi = c
                if c < lo:
                    lo = c
                if c - lo >= th - EPS:
                    st, ext = 1, c
                elif hi - c >= th - EPS:
                    st, ext = -1, c
            elif st == 1:
                if pend is None:
                    if c > ext:
                        ext = c
                    elif ext - c >= th + b * A[i] - EPS:
                        if G == 0:
                            if trace is not None:
                                trace.append((i, "flip DOWN at %.2f (max %.2f - kR %.2f)" % (c, ext, th)))
                            st, ext = -1, c
                        else:
                            pend = [i, ext - th, c]
                            if trace is not None:
                                trace.append((i, "break starts: close %.2f under the line %.2f" % (c, ext - th)))
                else:
                    if c < pend[2]:
                        pend[2] = c
                    if c > pend[1]:
                        fb += 1
                        if trace is not None:
                            trace.append((i, "FALSE BREAK: close %.2f back above %.2f, UP kept" % (c, pend[1])))
                        pend = None
                        if c > ext:
                            ext = c
                    elif i - pend[0] >= G:
                        if trace is not None:
                            trace.append((i, "flip DOWN: %d minutes under %.2f" % (G, pend[1])))
                        st, ext, pend = -1, pend[2], None
            else:
                if pend is None:
                    if c < ext:
                        ext = c
                    elif c - ext >= th + b * A[i] - EPS:
                        if G == 0:
                            st, ext = 1, c
                            if trace is not None:
                                trace.append((i, "flip UP at %.2f" % c))
                        else:
                            pend = [i, ext + th, c]
                            if trace is not None:
                                trace.append((i, "break starts: close %.2f over the line %.2f" % (c, ext + th)))
                else:
                    if c > pend[2]:
                        pend[2] = c
                    if c < pend[1]:
                        fb += 1
                        if trace is not None:
                            trace.append((i, "FALSE BREAK: close %.2f back under %.2f, DOWN kept" % (c, pend[1])))
                        pend = None
                        if c < ext:
                            ext = c
                    elif i - pend[0] >= G:
                        if trace is not None:
                            trace.append((i, "flip UP: %d minutes over %.2f" % (G, pend[1])))
                        st, ext, pend = 1, pend[2], None
            out[i] = st
    if events is not None:
        events["false_breaks"] = fb
    return out


def supertrend(h, l, c, n, mult):
    out = np.empty(len(c), np.int8)
    atr = fub = flb = pc = None
    trend = 1
    for j, (hh, ll, cc) in enumerate(zip(h.tolist(), l.tolist(), c.tolist())):
        tr = hh - ll if pc is None else max(hh - ll, abs(hh - pc), abs(ll - pc))
        atr = tr if atr is None else atr + (tr - atr) / n
        hl2 = (hh + ll) / 2
        bub, blb = hl2 + mult * atr, hl2 - mult * atr
        if fub is None:
            nfub, nflb = bub, blb
        else:
            nfub = bub if (bub < fub or pc > fub) else fub
            nflb = blb if (blb > flb or pc < flb) else flb
            if trend < 0 and cc > fub:
                trend = 1
            elif trend > 0 and cc < flb:
                trend = -1
        fub, flb, pc = nfub, nflb, cc
        out[j] = trend
    return out


def det_don(S, N):
    from numpy.lib.stride_tricks import sliding_window_view
    ev = np.zeros(S.N, np.int8)
    mx = sliding_window_view(S.H, N).max(axis=1)[:-1]
    mn = sliding_window_view(S.L, N).min(axis=1)[:-1]
    c = S.C[N:]
    ev[N:] = np.where(c > mx, 1, np.where(c < mn, -1, 0))
    return ffill_events(ev)


def lr_t(S, N):
    y = S.C - S.C.mean()
    x = np.arange(N) - (N - 1) / 2.0
    sxx = float((x * x).sum())
    sxy = np.convolve(y, x[::-1], "valid")
    sy = np.convolve(y, np.ones(N), "valid")
    syy = np.convolve(y * y, np.ones(N), "valid")
    b = sxy / sxx
    ssr = np.maximum(syy - sy * sy / N - b * b * sxx, 0.0)
    se = np.sqrt(ssr / (N - 2) / sxx)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(se > 0, b / np.where(se > 0, se, 1), np.sign(b) * np.inf)
    out = np.full(S.N, np.nan)
    out[N - 1:] = t
    return out


def det_lr(S, N, thr, cache):
    key = ("lrt", N)
    if key not in cache:
        cache[key] = lr_t(S, N)
    t = cache[key]
    with np.errstate(invalid="ignore"):
        return np.where(t >= thr, 1, np.where(t <= -thr, -1, 0)).astype(np.int8)


def swing_points(S):
    h, l = S.h5, S.l5
    n = len(h)
    swL = np.full(n, np.nan)
    swH = np.full(n, np.nan)
    s = np.arange(2, n - 2)
    cl = (l[s] < l[s - 1]) & (l[s] < l[s - 2]) & (l[s] <= l[s + 1]) & (l[s] <= l[s + 2])
    ch = (h[s] > h[s - 1]) & (h[s] > h[s - 2]) & (h[s] >= h[s + 1]) & (h[s] >= h[s + 2])
    swL[s[cl] + 2] = l[s[cl]]
    swH[s[ch] + 2] = h[s[ch]]
    return swH, swL


def det_sw(S, mode, b=0.0, G=0, sw=None, trace=None, events=None, census=None):
    """mode: hold, none, break (b = 0, G = 0 flips at once), grace (b, G)."""
    swH, swL = sw
    swH, swL = swH.tolist(), swL.tolist()
    C, A, av = S.C.tolist(), S.A0.tolist(), S.avail5.tolist()
    out = np.zeros(S.N, np.int8)
    SH, SL = [None, None], [None, None]
    slid = shid = -1
    brk_l = brk_h = -2
    struct_prev, state, pend, gd, fb = 0, 0, None, -1, 0
    brk = mode in ("break", "grace")
    for i in range(S.N):
        ga = av[i]
        while gd < ga:
            gd += 1
            upd = False
            if swH[gd] == swH[gd]:
                SH = [SH[1], swH[gd]]
                shid = gd
                upd = True
            if swL[gd] == swL[gd]:
                SL = [SL[1], swL[gd]]
                slid = gd
                upd = True
            if upd:
                st = 0
                if SH[0] is not None and SL[0] is not None:
                    if SH[1] > SH[0] and SL[1] > SL[0]:
                        st = 1
                    elif SH[1] < SH[0] and SL[1] < SL[0]:
                        st = -1
                if mode == "none":
                    state = st
                elif st != 0 and st != struct_prev:
                    if trace is not None and st != state:
                        trace.append((i, "structure turns %s" % WORD[st]))
                    state, pend = st, None
                struct_prev = st
        c = C[i]
        if census is not None and state != 0:
            if state == 1 and SL[1] is not None and slid != brk_l and c < SL[1]:
                census.append((i, 1, SL[1]))
                brk_l = slid
            elif state == -1 and SH[1] is not None and shid != brk_h and c > SH[1]:
                census.append((i, -1, SH[1]))
                brk_h = shid
        if brk and state != 0:
            if pend is None:
                lv = SL[1] if state == 1 else SH[1]
                if lv is not None and state * (lv - c) > b * A[i]:
                    if G == 0:
                        if trace is not None:
                            trace.append((i, "flip %s: close %.2f through %.2f" % (WORD[-state], c, lv)))
                        state = -state
                    else:
                        pend = (i, lv)
                        if trace is not None:
                            trace.append((i, "break starts: close %.2f %s the last swing %s %.2f" % (
                                c, "under" if state == 1 else "over", "low" if state == 1 else "high", lv)))
            else:
                if state * (c - pend[1]) > 0:
                    fb += 1
                    if trace is not None:
                        trace.append((i, "FALSE BREAK: close %.2f back %s %.2f, %s kept" % (
                            c, "above" if state == 1 else "below", pend[1], WORD[state])))
                    pend = None
                elif i - pend[0] >= G:
                    if trace is not None:
                        trace.append((i, "flip %s: %d minutes beyond %.2f" % (WORD[-state], G, pend[1])))
                    state, pend = -state, None
        out[i] = state
    if events is not None:
        events["false_breaks"] = fb
    return out


# ---------------------------------------------------------------- AUTO TREND LINE (live zigzag + trend_line)

def atl_core(S, z):
    """Per minute: zigzag dir, pivot id, new-extreme flag, BROKEN flag, touches (-1 = no line)."""
    N = S.N
    zd = np.zeros(N, np.int8)
    pid = np.full(N, -1, np.int64)
    nx = np.zeros(N, bool)
    br = np.zeros(N, bool)
    tc = np.full(N, -1, np.int16)
    npiv = 0
    for d in range(len(S.dates)):
        R = z * S.adr[d]
        if not np.isfinite(R) or R <= 0:
            continue
        s, e = int(S.start[d]), int(S.end[d])
        m = S.M[s:e].tolist()
        c = S.C[s:e].tolist()
        h = S.H[s:e].tolist()
        l = S.L[s:e].tolist()
        n = e - s
        bk = [(x - 570) // 5 * 5 + 570 for x in m]       # bucket start minute
        keys = sorted(set(bk))
        qpos = {k: q for q, k in enumerate(keys)}
        bq = [qpos[k] for k in bk]
        nb = len(keys)
        fh, fl, fc = [None] * nb, [None] * nb, [None] * nb
        for j in range(n):
            q = bq[j]
            fh[q] = h[j] if fh[q] is None else max(fh[q], h[j])
            fl[q] = l[j] if fl[q] is None else min(fl[q], l[j])
            fc[q] = c[j]
        trc = []
        for q in range(nb):
            trc.append(fh[q] - fl[q] if q == 0 else max(fh[q] - fl[q], abs(fh[q] - fc[q - 1]), abs(fl[q] - fc[q - 1])))
        hi = lo = c[0]
        hi_j = lo_j = 0
        dirn, pj = 0, None
        ph = pl = None
        cache_key, cache_val = None, None
        for j in range(n):
            x = c[j]
            newx = False
            if dirn == 0:
                if x > hi:
                    hi, hi_j = x, j
                if x < lo:
                    lo, lo_j = x, j
                if x - lo >= R:
                    dirn, pj, hi, hi_j = 1, lo_j, x, j
                    npiv += 1
                elif hi - x >= R:
                    dirn, pj, lo, lo_j = -1, hi_j, x, j
                    npiv += 1
            elif dirn == 1:
                if x > hi:
                    hi, hi_j = x, j
                    newx = True
                if hi - x >= R:
                    dirn, pj, lo, lo_j = -1, hi_j, x, j
                    npiv += 1
                    newx = False
            else:
                if x < lo:
                    lo, lo_j = x, j
                    newx = True
                if x - lo >= R:
                    dirn, pj, hi, hi_j = 1, lo_j, x, j
                    npiv += 1
                    newx = False
            i = s + j
            zd[i] = dirn
            if dirn == 0:
                continue
            pid[i] = npiv
            nx[i] = newx
            q = bq[j]                              # the current (possibly forming) bucket
            # partial values of the current bucket
            q0 = j
            while q0 > 0 and bq[q0 - 1] == q:
                q0 -= 1
            ph_ = max(h[q0:j + 1])
            pl_ = min(l[q0:j + 1])
            tr_f = ph_ - pl_ if q == 0 else max(ph_ - pl_, abs(ph_ - fc[q - 1]), abs(pl_ - fc[q - 1]))
            trs = trc[max(0, q - 13):q] + [tr_f]
            atr = sum(trs) / len(trs)
            idx = bq[pj]
            if nb_lt4(q) or q - 1 - idx < 3:
                continue
            up = dirn == 1
            pk = keys[idx]
            P = fl[idx] if up else fh[idx]
            ck = (npiv, q)
            if ck != cache_key:
                done = list(range(idx + 1, q))
                vals = [(keys[r], fl[r] if up else fh[r], fc[r]) for r in done]

                def fit(rows):
                    sl = None
                    for t, v, _ in rows:
                        s1 = (v - P) / (t - pk)
                        sl = s1 if sl is None else (min(sl, s1) if up else max(sl, s1))
                    return sl
                base = fit(vals[:-2])
                broken = all((cc < P + base * (t - pk)) if up else (cc > P + base * (t - pk)) for t, _, cc in vals[-2:])
                slope = fit(vals)
                dist = [(t, abs(v - (P + slope * (t - pk)))) for t, v, _ in vals]
                cache_key, cache_val = ck, (broken, dist)
            broken, dist = cache_val
            tol = 0.15 * atr
            nt, lastt = 0, None
            for t, dv in dist:
                if dv <= tol and (lastt is None or t - lastt >= 15):
                    nt += 1
                    lastt = t
            br[i] = broken
            tc[i] = nt
    return {"zd": zd, "pid": pid, "nx": nx, "br": br, "tc": tc}


def nb_lt4(q):
    return q + 1 < 4


def det_atl(core, after, T):
    zd, pid, nx, br, tc = (core[k].tolist() for k in ("zd", "pid", "nx", "br", "tc"))
    out = np.zeros(len(zd), np.int8)
    cur, latch, conf = None, False, False
    for i in range(len(zd)):
        z = zd[i]
        if z == 0:
            cur = None
            continue
        if pid[i] != cur:
            cur, latch, conf = pid[i], False, T == 0
        if not conf and tc[i] >= T:
            conf = True
        if br[i]:
            latch = True
        elif nx[i]:
            latch = False
        if not conf:
            continue
        if latch:
            out[i] = -z if after == "OPP" else 0
        else:
            out[i] = z
    return out


# ---------------------------------------------------------------- model features

def features(S, reads):
    N = S.N
    X = np.full((N, len(FEATS)), np.nan, np.float32)
    ind = b103.Ind5()
    iv = [ind.push(o, h, l, c) for o, h, l, c in zip(S.o5.tolist(), S.h5.tolist(), S.l5.tolist(), S.c5.tolist())]
    a5 = S.avail5_today
    ok = a5 >= 0
    for k in ("dmi", "adx", "supertrend", "ema_stack", "ha_streak", "bb_walk"):
        v = np.array([x[k] for x in iv], float)
        X[ok, FI[k]] = v[a5[ok]]
    e20d = np.array([x["e20d"] for x in iv], float)
    with np.errstate(invalid="ignore", divide="ignore"):
        X[ok, FI["ema_slope"]] = e20d[a5[ok]] / S.A[ok]
    X[:, FI["day_read"]] = reads["DAY"]
    X[:, FI["tod"]] = S.M
    for d in range(len(S.dates)):
        adr = S.adr[d]
        if not np.isfinite(adr):
            continue
        s, e = S.start[d], S.end[d]
        n = e - s
        c, o, h, l = S.C[s:e], S.O[s:e], S.H[s:e], S.L[s:e]
        vw, a, m = S.VW[s:e], S.A[s:e], S.M[s:e]
        q = np.arange(n)
        R = np.full((n, len(FEATS)), np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            R[:, FI["vwap_dist"]] = (c - vw) / a
            R[:, FI["vwap_side"]] = np.sign(c - vw)
            sl = np.full(n, np.nan)
            sl[30:] = (vw[30:] - vw[:-30]) / a[30:]
            R[:, FI["vwap_slope30"]] = sl
            R[:, FI["move_adr"]] = (c - o[0]) / adr
            a6 = ((c > vw) & (m >= 600)).astype(float)
            n6 = np.cumsum((m >= 600).astype(float))
            R[:, FI["vwap_share"]] = np.where(n6 > 0, 2 * np.cumsum(a6) / np.where(n6 > 0, n6, 1) - 1, np.nan)
            cad = np.concatenate([[0.0], np.cumsum(np.abs(np.diff(c)))])
            for w, f in ((30, "er30"), (60, "er60")):
                v = np.full(n, np.nan)
                if n > w:
                    den = cad[w:] - cad[:-w]
                    v[w:] = np.where(den > 0, (c[w:] - c[:-w]) / np.where(den > 0, den, 1), 0.0)
                R[:, FI[f]] = v
            R[:, FI["er60_abs"]] = np.abs(R[:, FI["er60"]])
            newh = np.concatenate([[True], h[1:] > np.maximum.accumulate(h)[:-1]])
            newl = np.concatenate([[True], l[1:] < np.minimum.accumulate(l)[:-1]])
            hix = np.maximum.accumulate(np.where(newh, q, 0))
            lix = np.maximum.accumulate(np.where(newl, q, 0))
            hi, lo = h[hix], l[lix]
            R[:, FI["range_pos"]] = np.where(hi > lo, 2 * (c - lo) / np.where(hi > lo, hi - lo, 1) - 1, 0.0)
            R[:, FI["range_adr"]] = (hi - lo) / adr
            orm = m < 600
            if orm.any():
                orh, orl = h[orm].max(), l[orm].min()
                v = np.where(c > orh, 1.0, np.where(c < orl, -1.0, 0.0))
                v[m < 599] = np.nan
                R[:, FI["orb"]] = v
            yc, yh, yl = S.yc[d], S.yh[d], S.yl[d]
            R[:, FI["vs_yclose"]] = (c - yc) / adr
            R[:, FI["vs_yhl"]] = np.where(c > yh, 1.0, np.where(c < yl, -1.0, 0.0))
            R[:, FI["gap"]] = (o[0] - yc) / adr
            g = np.concatenate([[0.0], np.cumsum(np.sign(c - o))])
            bd = np.concatenate([[0.0], np.cumsum(c - o)])
            ab = np.concatenate([[0.0], np.cumsum(np.abs(c - o))])
            rg = np.concatenate([[0.0], np.cumsum(h - l)])
            if n >= 20:
                r20 = rg[20:] - rg[:-20]
                for f, cs in (("candles20", None), ("body20", bd), ("body_ratio", ab)):
                    v = np.full(n, np.nan)
                    if f == "candles20":
                        v[19:] = g[20:] - g[:-20]
                    else:
                        v[19:] = np.where(r20 > 0, (cs[20:] - cs[:-20]) / np.where(r20 > 0, r20, 1), 0.0)
                    R[:, FI[f]] = v
            R[:, FI["ext_recency"]] = (m[hix] - m[lix]) / (m - 569.0)
        for f in ("vwap_dist", "vwap_side", "vwap_slope30", "move_adr", "vwap_share", "er30", "er60", "er60_abs",
                  "range_pos", "range_adr", "orb", "vs_yclose", "vs_yhl", "gap", "candles20", "body20", "body_ratio",
                  "ext_recency"):
            X[s:e, FI[f]] = R[:, FI[f]]
    return X


def model_walk(S, X, T, years):
    """Walk-forward probabilities for each year in `years` (trained on scored labelled minutes of earlier years)."""
    p = np.full(S.N, np.nan)
    W = {}
    lab = T.lab
    base = S.scored[S.D] & (lab != 0) & (np.arange(S.N) % 5 == 0)
    for Y in years:
        tr = base & (S.year < Y)
        if tr.sum() < 1000:
            continue
        Xt = X[tr].astype(float)
        mu, sd = b103.standardise(Xt)
        w = b103.fit_logit(b103.zx(Xt, mu, sd), (lab[tr] > 0).astype(float))
        te = S.year == Y
        p[te] = b103.predict(w, mu, sd, X[te].astype(float))
        W[Y] = (w, mu, sd)
    return p, W


def model_calls(p, mg):
    with np.errstate(invalid="ignore"):
        return np.where(p > 0.5 + mg, 1, np.where(p < 0.5 - mg, -1, 0)).astype(np.int8)


# ---------------------------------------------------------------- specs

def grid(level):
    lv = level
    G = []
    G += [{"fam": "ZZC", "lvl": lv, "k": k} for k in (0.3, 0.5, 0.7)]
    G += [{"fam": "ST1", "n": n, "m": m} for n in (7, 10, 14) for m in (1.5, 2.0, 2.5, 3.0)]
    G += [{"fam": "ST5", "n": n, "m": m} for n in (7, 10, 14) for m in (1.5, 2.0, 2.5, 3.0)]
    G += [{"fam": "EMA1", "f": f, "s": s} for f in (5, 9, 13) for s in (20, 34, 50)]
    G += [{"fam": "EMA5", "f": f, "s": s} for f in (5, 9, 13) for s in (20, 34, 50)]
    G += [{"fam": "DON", "n": n} for n in (15, 30, 60)]
    G += [{"fam": "LR", "n": n, "t": t} for n in (15, 30, 60) for t in (1.0, 2.0, 3.0)]
    G += [{"fam": "SW", "mode": m} for m in ("hold", "none", "break")]
    G += [{"fam": "BWG-SW", "b": b, "G": g} for b in (0.0, 0.25, 0.5) for g in (5, 10, 15)]
    G += [{"fam": "BWG-ZZ", "lvl": lv, "k": k, "b": b, "G": g} for k in (0.3, 0.5, 0.7) for b in (0.0, 0.25, 0.5)
          for g in (5, 10, 15)]
    G += [{"fam": "ATL", "z": z, "after": a, "T": t} for z in (0.25, 0.50) for a in ("NONE", "OPP") for t in (0, 1, 2)]
    G += [{"fam": "MODEL", "lvl": lv, "mg": m} for m in (0.0, 0.05, 0.10, 0.15)]
    return G


BASE_FAMS = ("ZZC", "ST1", "ST5", "EMA1", "EMA5", "DON", "LR", "SW", "BWG-SW", "BWG-ZZ", "ATL")
FRAC = {"INT": 0.25, "DAY": 0.50}


def sname(sp):
    f = sp["fam"]
    if f == "ZZC":
        return "ZZC k %.1f x R_%s" % (sp["k"], sp["lvl"])
    if f in ("ST1", "ST5"):
        return "%s ATR %d mult %.1f" % (f, sp["n"], sp["m"])
    if f in ("EMA1", "EMA5"):
        return "%s %d/%d" % (f, sp["f"], sp["s"])
    if f == "DON":
        return "DON %d" % sp["n"]
    if f == "LR":
        return "LR %d t %.0f" % (sp["n"], sp["t"])
    if f == "SW":
        return "SW-%s" % sp["mode"]
    if f == "BWG-SW":
        return "BWG-SW b %.2f G %d" % (sp["b"], sp["G"])
    if f == "BWG-ZZ":
        return "BWG-ZZ k %.1f x R_%s b %.2f G %d" % (sp["k"], sp["lvl"], sp["b"], sp["G"])
    if f == "ATL":
        return "ATL z %.2f latched %s T %d" % (sp["z"], sp["after"], sp["T"])
    if f == "MODEL":
        return "MODEL_%s m %.2f" % (sp["lvl"], sp["mg"])
    if f == "CV":
        return "CV %s [%s] AND VWAP" % (sp["mode"], sname(sp["a"]))
    if f == "CP":
        return "CP %s [%s] & [%s]" % (sp["mode"], sname(sp["a"]), sname(sp["b"]))
    if f == "B":
        return sp["name"]
    return str(sp)


def describe(sp):
    f = sp["fam"]
    if f == "ZZC":
        return ("Zigzag-confirm on 1-minute closes within the session: R = %.2f x ADR20 (mean session high-low of the"
                " previous 20 trade days); NONE until the close is %.1f x R above the session's lowest close (UP) or"
                " below its highest close (DOWN); in UP track the highest close since the call and say DOWN when the"
                " close falls %.1f x R below it; mirror in DOWN." % (FRAC[sp["lvl"]], sp["k"], sp["k"]))
    if f == "BWG-ZZ":
        return ("Break with grace on zigzag-confirm: R = %.2f x ADR20, k = %.1f; in UP the reversal line is (highest"
                " close since the call - k x R); a break starts at the first close at or below line - %.2f x ATR5"
                " (5-minute ATR14); the trend flips to DOWN only if no 1-minute close gets back above the line within"
                " %d minutes, else it is a false break and UP is kept; mirror in DOWN." % (
                    FRAC[sp["lvl"]], sp["k"], sp["b"], sp["G"]))
    if f in ("ST1", "ST5"):
        return "Supertrend on %s bars, Wilder ATR %d, multiplier %.1f, hl2 basis: UP / DOWN = its trend state." % (
            "1-minute" if f == "ST1" else "completed 5-minute", sp["n"], sp["m"])
    if f in ("EMA1", "EMA5"):
        return "EMA%d vs EMA%d of %s closes: UP when the fast is above the slow, DOWN when below." % (
            sp["f"], sp["s"], "1-minute" if f == "EMA1" else "completed 5-minute")
    if f == "DON":
        return ("Donchian %d: UP when a 1-minute close is above the highest high of the previous %d bars, DOWN when"
                " below the lowest low; otherwise the last break holds." % (sp["n"], sp["n"]))
    if f == "LR":
        return ("Regression slope of the last %d 1-minute closes: UP when its t-stat >= %.0f, DOWN when <= -%.0f,"
                " else NONE." % (sp["n"], sp["t"], sp["t"]))
    if f == "SW":
        return {"hold": "5-minute swing structure: UP after higher highs and higher lows, DOWN after lower highs and"
                        " lower lows (2-bar fractal swings), held until the opposite structure.",
                "none": "5-minute swing structure: UP while the last two swing highs and lows rise, DOWN while both"
                        " fall, else NONE.",
                "break": "5-minute swing structure (held) plus: in UP a 1-minute close under the last swing low turns"
                         " it DOWN at once (mirror)."}[sp["mode"]]
    if f == "BWG-SW":
        return ("Break with grace on 5-minute swing structure: UP after higher highs and higher lows (DOWN mirror);"
                " in UP a break starts at the first 1-minute close below (last confirmed 5-minute swing low - %.2f x"
                " ATR5); it flips to DOWN only if no 1-minute close gets back above that swing low within %d minutes;"
                " a reclaim keeps UP and marks a false break; mirror in DOWN." % (sp["b"], sp["G"]))
    if f == "ATL":
        return ("Auto trend line (trend_watcher.zigzag + trend_line): zigzag on closes at %.2f x ADR20 gives the"
                " direction and pivot; the steepest line from the pivot under the 5-minute lows (over the highs);"
                " the call is the zigzag direction until BROKEN (two 5-minute closes beyond the line), then %s until a"
                " new extreme or a new pivot%s." % (
                    sp["z"], "NONE" if sp["after"] == "NONE" else "the opposite direction",
                    "" if sp["T"] == 0 else "; a new direction is only said once its line has >= %d touches" % sp["T"]))
    if f == "MODEL":
        return ("Logistic model (27 batch 103 metrics, walk-forward yearly) predicting the current %s truth: UP when"
                " p > %.2f, DOWN when p < %.2f." % (sp["lvl"], 0.5 + sp["mg"], 0.5 - sp["mg"]))
    if f == "CV":
        return "(%s) AND VWAP side, %s: %s" % (describe(sp["a"]), sp["mode"], "where they disagree NONE" if
                                                sp["mode"] == "strict" else "where they disagree the last agreed call holds")
    if f == "CP":
        return "Two detectors agreeing (%s): A = %s | B = %s" % (sp["mode"], describe(sp["a"]), describe(sp["b"]))
    return sname(sp)


class Ctx(object):
    """Builds detector calls on a Series, with caches."""

    def __init__(self, S, models=None):
        self.S = S
        self.cache = {}
        self.aux = {}
        self.reads = None
        self.sw = None
        self.atl = {}
        self.X = None
        self.models = models or {}      # level -> {year: (w, mu, sd)}
        self.prob = {}                  # level -> p array
        self.events = {}

    def get_reads(self):
        if self.reads is None:
            self.reads = live_reads(self.S)
        return self.reads

    def calls(self, sp):
        key = sname(sp)
        if key in self.cache:
            return self.cache[key]
        S = self.S
        f = sp["fam"]
        if f == "ZZC":
            v = det_zz(S, FRAC[sp["lvl"]], sp["k"])
        elif f == "BWG-ZZ":
            ev = {}
            v = det_zz(S, FRAC[sp["lvl"]], sp["k"], sp["b"], sp["G"], events=ev)
            self.events[key] = ev
        elif f == "ST1":
            v = supertrend(S.H, S.L, S.C, sp["n"], sp["m"])
        elif f == "ST5":
            v = S.map5(supertrend(S.h5, S.l5, S.c5, sp["n"], sp["m"]))
        elif f == "EMA1":
            v = np.sign(self.ema1(sp["f"]) - self.ema1(sp["s"])).astype(np.int8)
        elif f == "EMA5":
            v = S.map5(np.sign(self.ema5(sp["f"]) - self.ema5(sp["s"])).astype(np.int8))
        elif f == "DON":
            v = det_don(S, sp["n"])
        elif f == "LR":
            v = det_lr(S, sp["n"], sp["t"], self.aux)
        elif f in ("SW", "BWG-SW"):
            if self.sw is None:
                self.sw = swing_points(S)
            if f == "SW":
                mode = sp["mode"]
                v = det_sw(S, mode, sw=self.sw)
            else:
                ev = {}
                v = det_sw(S, "grace", sp["b"], sp["G"], sw=self.sw, events=ev)
                self.events[key] = ev
        elif f == "ATL":
            if sp["z"] not in self.atl:
                self.atl[sp["z"]] = atl_core(S, sp["z"])
            v = det_atl(self.atl[sp["z"]], sp["after"], sp["T"])
        elif f == "MODEL":
            v = model_calls(self.prob[sp["lvl"]], sp["mg"])
        elif f == "CV":
            a = self.calls(sp["a"])
            b = np.sign(S.C - S.VW).astype(np.int8)
            v = self.combine(a, b, sp["mode"])
        elif f == "CP":
            v = self.combine(self.calls(sp["a"]), self.calls(sp["b"]), sp["mode"])
        elif f == "B":
            v = sp["fn"](self)
        else:
            raise ValueError(f)
        v = np.asarray(v, np.int8)
        self.cache[key] = v
        return v

    @staticmethod
    def combine(a, b, mode):
        agree = (a == b) & (a != 0)
        v = np.where(agree, a, 0).astype(np.int8)
        return v if mode == "strict" else ffill_events(v)

    def ema1(self, n):
        k = ("ema1", n)
        if k not in self.aux:
            self.aux[k] = ema_list(self.S.C, n)
        return self.aux[k]

    def ema5(self, n):
        k = ("ema5", n)
        if k not in self.aux:
            self.aux[k] = ema_list(self.S.c5, n)
        return self.aux[k]


def baselines():
    def b0(cx):
        S = cx.S
        v = np.zeros(S.N, np.int8)
        v[30:] = np.sign(S.C[30:] - S.C[:-30])
        return v

    def b1(cx):
        return np.sign(cx.S.C - cx.S.VW).astype(np.int8)

    def b2(seed):
        def f(cx):
            S = cx.S
            rng = np.random.default_rng(seed)
            vals = rng.choice(np.array([-1, 1], np.int8), size=len(S.dates) * 14)
            return vals[S.D * 14 + (S.M - 570) // 30]
        return f

    def rd(k):
        return lambda cx: cx.get_reads()[k]

    B = {"B0": {"fam": "B", "name": "B0 close vs 30 bars ago", "fn": b0},
         "B1": {"fam": "B", "name": "B1 side of VWAP", "fn": b1},
         "B2": {"fam": "B", "name": "B2 coin flip 30 min (seed %d)" % SEED, "fn": b2(SEED)},
         "B3": {"fam": "B", "name": "B3 live Watcher verdict", "fn": rd("B3")}}
    seeds = [{"fam": "B", "name": "B2 seed %d" % (SEED + s), "fn": b2(SEED + s)} for s in range(N_SEEDS)]
    info = [{"fam": "B", "name": "info: live read %s alone" % k, "fn": rd(k)} for k in ("DAY", "OPEN", "F1", "F2", "F4")]
    return B, seeds, info


def b3z(level):
    return {"fam": "ZZC", "lvl": level, "k": 1.0}


# ---------------------------------------------------------------- truth stats and Jose's reports

def truth_stats(S, T, B, R_name):
    print("TRUTH %s (R = %.2f x ADR20, legs >= %d minutes)" % R_name)
    for p in ("TRAIN", "VALIDATE", "TEST", "ALL"):
        lm = B.lm[p]
        nd = B.nd[p]
        if not nd:
            continue
        cnt = np.bincount(T.lday[lm], minlength=len(S.dates))[B.pm[p]]
        ln = S.M[T.le[lm]] - S.M[T.ls[lm]]
        sz = np.abs(S.C[T.le[lm]] - S.C[T.ls[lm]])
        pc = sz / S.C[T.ls[lm]] * 100
        inR = sz / T.lR[lm]
        lab = (T.lab != 0) & B.pm[p][S.D]
        print("   %-9s days %4d | legs %5d = %.2f a day (days without a leg %.1f%%, max %d) | labelled minutes %.1f%%"
              " (UP %.1f%%, DOWN %.1f%%) | leg length median %.0f min (p25 %.0f, p75 %.0f) | size median $%.2f ="
              " %.2f%% = %.2f R (p75 %.2f R)" % (
                  p, nd, lm.sum(), lm.sum() / nd, 100.0 * (cnt == 0).mean(), cnt.max(),
                  100.0 * lab.sum() / B.pm[p][S.D].sum(), 100.0 * ((T.lab == 1) & lab).sum() / B.pm[p][S.D].sum(),
                  100.0 * ((T.lab == -1) & lab).sum() / B.pm[p][S.D].sum(), np.median(ln), np.percentile(ln, 25),
                  np.percentile(ln, 75), np.median(sz), np.median(pc), np.median(inR), np.percentile(inR, 75)))


def break_census(S, census, truths, pmask, title):
    print("JOSE (A) BREAKS OF THE LAST HIGHER LOW / LOWER HIGH (%s): while SW-hold says UP, the first 1-minute close"
          " under the last 5-minute swing low (mirror for DOWN)" % title)
    rows = []
    for i, dirn, lv in census:
        d = S.D[i]
        if not pmask[d]:
            continue
        e = S.end[d]
        r = None
        for j in range(i + 1, min(i + 16, e)):
            if dirn * (S.C[j] - lv) > 0:
                r = S.M[j] - S.M[i]
                break
        lab = {}
        for name, T in truths:
            for w in (15, 30):
                j = i + w
                lab[(name, w)] = (dirn * int(T.lab[j])) if (j < e and S.D[j] == d) else None
        rows.append((r, lab))
    n = len(rows)
    if not n:
        print("   no breaks\n")
        return
    for g in (5, 10, 15):
        print("   taken back within %2d minutes: %5.1f%% of %d breaks" % (
            g, 100.0 * sum(1 for r, _ in rows if r is not None and r <= g) / n, n))
    groups = (("taken back in 1-5 min", lambda r: r is not None and r <= 5),
              ("taken back in 6-10 min", lambda r: r is not None and 5 < r <= 10),
              ("taken back in 11-15 min", lambda r: r is not None and 10 < r <= 15),
              ("not taken back in 15 min", lambda r: r is None))
    for gname, fn in groups:
        sel = [lab for r, lab in rows if fn(r)]
        if not sel:
            continue
        parts = []
        for name, _ in truths:
            for w in (15, 30):
                v = [x[(name, w)] for x in sel]
                k = len(v)
                parts.append("%s +%d: WITH %.0f%% AGAINST %.0f%% NONE %.0f%% (day over %.0f%%)" % (
                    name, w, 100.0 * sum(1 for x in v if x == 1) / k, 100.0 * sum(1 for x in v if x == -1) / k,
                    100.0 * sum(1 for x in v if x == 0) / k, 100.0 * sum(1 for x in v if x is None) / k))
        print("   %-25s n %5d | %s" % (gname, len(sel), " | ".join(parts)))
    print()


def touch_census(S, core, truths, pmask, title):
    print("JOSE (B) TOUCHES OF THE AUTO TREND LINE (%s; zigzag 0.25 x ADR20 as live; sampled at each completed"
          " 5-minute bucket with a line and no break so far for that pivot)" % title)
    zd, pid, br, tc = core["zd"], core["pid"], core["br"], core["tc"]
    # no break so far for that pivot
    seen = np.zeros(S.N, bool)
    cur, b = -1, False
    for i in np.flatnonzero(zd != 0):
        if pid[i] != cur:
            cur, b = pid[i], False
        if br[i]:
            b = True
        seen[i] = b
    smp = (zd != 0) & (tc >= 0) & ~seen & (S.M % 5 == 4) & pmask[S.D]
    for name, T in truths:
        idx = np.flatnonzero(smp)
        going = (T.lab[idx] == zd[idx]) & (T.legend[idx] >= 0) & (S.M[np.maximum(T.legend[idx], 0)] - S.M[idx] >= 30)
        parts = []
        for lo, hi_, tag in ((0, 0, "0"), (1, 1, "1"), (2, 2, "2"), (3, 999, "3+")):
            s = (tc[idx] >= lo) & (tc[idx] <= hi_)
            if s.sum():
                parts.append("touches %s: %.1f%% (n %d, pivots %d)" % (tag, 100.0 * going[s].mean(), s.sum(),
                                                                       len(np.unique(pid[idx][s]))))
        print("   %s truth leg still going 30 min later | %s" % (name, " | ".join(parts)))
    print()


# ---------------------------------------------------------------- replay

def replay(days, chosen, extra, models, levels_bwg, atl_best):
    print("REPLAY 14 Dec 2026 (Alpaca IEX 1-minute QQQ, %s)" % TODAY_FILE)
    if not os.path.exists(TODAY_FILE):
        print("   no file\n")
        return
    tod, asof = b103.load_alpaca(TODAY_FILE, TODAY)
    bars = tod.get(TODAY) or []
    if not bars:
        print("   no bars\n")
        return
    hist = b103.load_alpaca(HIST_FILE)[0] if os.path.exists(HIST_FILE) else {}
    dl = [(d, days[d]) for d in sorted(days) if dt.date(2026, 8, 3) <= d <= dt.date(2026, 12, 10)]
    if dt.date(2026, 12, 11) in hist:
        dl.append((dt.date(2026, 12, 11), hist[dt.date(2026, 12, 11)]))
    dl.append((TODAY, bars))
    S = Series(dl)
    t = len(S.dates) - 1
    s, e = S.start[t], S.end[t]
    print("   %d regular-session bars closed by the file time %s New York (%s..%s); ADR20 %.2f from the 20 trade days"
          " through %s; history %s..%s" % (
              len(bars), dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S"), hm(bars[0]["m"]),
              hm(bars[-1]["m"]), S.adr[t], S.dates[t - 1], S.dates[0], S.dates[t - 1]))
    hi_i = s + int(np.argmax(S.H[s:e]))
    lo_i = s + int(np.argmin(S.L[s:e]))
    print("   day high %.2f at %s, day low %.2f at %s, last close %.2f at %s" % (
        S.H[hi_i], hm(S.M[hi_i]), S.L[lo_i], hm(S.M[lo_i]), S.C[e - 1], hm(S.M[e - 1])))
    cx = Ctx(S, models)
    for lvl, frac, dmin in LEVELS:
        if lvl in models:
            X = cx.X if cx.X is not None else features(S, cx.get_reads())
            cx.X = X
            w, mu, sd = models[lvl]
            cx.prob[lvl] = b103.predict(w, mu, sd, X.astype(float))
    for lvl, frac, dmin in LEVELS:
        T = Truth(S, frac, dmin, days=[t])
        print("\n   TRUTH %s so far (R = %.2f x ADR20 = $%.2f, legs >= %d min; hindsight on the bars so far):" % (
            lvl, frac, frac * S.adr[t], dmin))
        if not len(T.ls):
            print("      no leg yet")
        for a, b, dirn in zip(T.ls, T.le, T.ld):
            print("      %-4s %s %.2f -> %s %.2f | %d min | %+.2f" % (
                WORD[dirn], hm(S.M[a]), S.C[a], hm(S.M[b]), S.C[b], S.M[b] - S.M[a], S.C[b] - S.C[a]))
        dets = [("CHOSEN " + sname(chosen[lvl]), chosen[lvl])] + [(n_, sp) for n_, sp in extra[lvl]]
        for tag, sp in dets:
            v = cx.calls(sp)
            seg = v[s:e]
            ch = [s] + [s + k for k in range(1, e - s) if seg[k] != seg[k - 1]]
            print("   %s calls: %s" % (tag, ", ".join("%s %s" % (hm(S.M[i]), WORD[int(v[i])]) for i in ch)))
            for a, b, dirn in zip(T.ls, T.le, T.ld):
                j = None
                for q in range(a, b + 1):
                    if v[q] == dirn and all(v[r] == dirn for r in range(q, min(q + HOLD, e))):
                        j = q
                        break
                if j is None:
                    print("      leg %s %s->%s: not detected yet" % (WORD[dirn], hm(S.M[a]), hm(S.M[b])))
                else:
                    tot = dirn * (S.C[b] - S.C[a])
                    print("      leg %s %s->%s: seen at %s, lag %d min, captured %.0f%% of the leg so far" % (
                        WORD[dirn], hm(S.M[a]), hm(S.M[b]), hm(S.M[j]), S.M[j] - S.M[a],
                        100 * max(0.0, dirn * (S.C[b] - S.C[j])) / tot if tot > 0 else 0))
    print("\n   BREAK WITH GRACE around 14:20-14:40 (family-bests; minute by minute 14:15-14:45):")
    for lvl, sp in levels_bwg:
        tr = []
        if sp["fam"] == "BWG-SW":
            sw = swing_points(S)
            v = det_sw(S, "grace", sp["b"], sp["G"], sw=sw, trace=tr)
        else:
            v = det_zz(S, FRAC[sp["lvl"]], sp["k"], sp["b"], sp["G"], trace=tr)
        print("   [%s best] %s" % (lvl, sname(sp)))
        evs = [(i, x) for i, x in tr if s <= i < e]
        for i, x in evs:
            print("      event %s %s" % (hm(S.M[i]), x))
        row = ["%s %s %.2f" % (hm(S.M[i]), WORD[int(v[i])][0], S.C[i]) for i in range(s, e) if 855 <= S.M[i] <= 885]
        print("      " + " | ".join(row))
    print("\n   AUTO TREND LINE family-best per level (changes through the day):")
    for lvl, sp in atl_best:
        v = cx.calls(sp)
        seg = v[s:e]
        ch = [s] + [s + k for k in range(1, e - s) if seg[k] != seg[k - 1]]
        core = cx.atl[sp["z"]]
        print("   [%s] %s: %s" % (lvl, sname(sp), ", ".join("%s %s" % (hm(S.M[i]), WORD[int(v[i])]) for i in ch)))
        tt = [i for i in range(s, e) if S.M[i] % 15 == 14 and core["tc"][i] >= 0]
        print("      line touches at quarter hours: " + ", ".join("%s %d%s" % (hm(S.M[i]), core["tc"][i],
                                                                           " BROKEN" if core["br"][i] else "")
                                                               for i in tt))
    print()


# ---------------------------------------------------------------- smoke test (no detector scores)

def smoke(days):
    t0 = time.time()
    dl = [(d, days[d]) for d in sorted(days) if d <= dt.date(2016, 9, 30)]
    S = Series(dl)
    log("smoke series %d minutes, %d days, %d scored in %.1f s" % (S.N, len(S.dates), S.scored.sum(), time.time() - t0))
    for lvl, frac, dmin in LEVELS:
        T = Truth(S, frac, dmin)
        bad = 0
        for d in np.flatnonzero(S.scored):
            sel = np.flatnonzero(T.lday == d)
            for q in sel:
                mv = S.C[T.le[q]] - S.C[T.ls[q]]
                if T.ld[q] * mv < T.lR[q] - 1e-6 or S.M[T.le[q]] - S.M[T.ls[q]] < dmin:
                    bad += 1
            dirs = T.ld[sel]
            if len(dirs) > 1 and np.any(dirs[1:] == dirs[:-1]):
                bad += 1
        Bd = Board(S, T, lvl)
        r = Bd.score(T.lab, ["TRAIN"])["TRAIN"]
        log("truth %s: %d legs, invariant failures %d; truth-as-call agreement %.4f ff/day %.3f missed %.3f" % (
            lvl, len(T.ls), bad, r["agree"], r["ff"], r["missed"]))
    # DAY read vs run_batch99.day_read
    R = live_reads(S)
    rng = np.random.default_rng(1)
    mism = 0
    for _ in range(400):
        d = int(rng.integers(0, len(S.dates)))
        bars = S.day_list[d][1]
        i = int(rng.integers(0, len(bars)))
        w = b99.day_read(bars, i)
        mine = {1: "UP", -1: "DOWN", 0: "NEUTRAL"}[int(R["DAY"][S.start[d] + i])]
        mism += w != mine
    log("DAY read vs run_batch99.day_read on 400 sampled minutes: %d mismatches" % mism)
    # ATL core vs live functions
    core = atl_core(S, 0.25)
    mism = n = 0
    for _ in range(300):
        d = int(rng.integers(0, len(S.dates)))
        if not np.isfinite(S.adr[d]):
            continue
        bars = S.day_list[d][1]
        j = int(rng.integers(10, len(bars)))
        z = tw.zigzag(bars[:j + 1], 0.25 * S.adr[d])
        tl = tw.trend_line(bars[:j + 1], z)
        i = S.start[d] + j
        n += 1
        zd = {"UP": 1, "DOWN": -1, "NONE": 0}[z["dir"]]
        if zd != core["zd"][i]:
            mism += 1
            continue
        if tl is None:
            mism += core["tc"][i] != -1
        else:
            mism += (len(tl["touches"]) != core["tc"][i]) or (tl["status"].startswith("BROKEN") != bool(core["br"][i]))
    log("ATL core vs trend_watcher.zigzag / trend_line on %d sampled minutes: %d mismatches" % (n, mism))
    cx = Ctx(S)
    for lvl in ("INT",):
        for sp in grid(lvl):
            if sp["fam"] == "MODEL":
                continue
            t1 = time.time()
            cx.calls(sp)
            log("built %-40s %.2f s" % (sname(sp), time.time() - t1))
    t1 = time.time()
    X = features(S, R)
    T = Truth(S, 0.25, 15)
    p, W = model_walk(S, X, T, [2016])
    log("features %s in %.1f s; model fit ran (%d year models)" % (X.shape, time.time() - t1, len(W)))
    log("smoke done in %.0f s for %d minutes" % (time.time() - t0, S.N))


# ---------------------------------------------------------------- main

def clean_json(o):
    if isinstance(o, dict):
        return {str(k): clean_json(v) for k, v in o.items() if not callable(v)}
    if isinstance(o, (list, tuple)):
        return [clean_json(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return float(o) if np.isfinite(o) else str(float(o))
    return o


def main():
    t0 = time.time()
    days = b88.load()
    log("loaded %d days" % len(days))
    if SMOKE:
        smoke(days)
        return
    S = Series([(d, days[d]) for d in sorted(days) if d <= END])
    log("series: %d minutes, %d days, %d scored (%.0f s)" % (S.N, len(S.dates), S.scored.sum(), time.time() - t0))
    print("Batch 104: THE WATCHER TRAINING GROUND, a trend DETECTION scoreboard (no $). QQQ 1-minute SIP %s..%s;"
          " TRAIN 2016-2021, VALIDATE 2022-2023, LOCKED TEST 2024-2026 (scored once, chosen detectors and baselines"
          " only). Protocol committed before the run.\n" % (START, END))
    print("scored days: %d (TRAIN %d, VALIDATE %d, TEST %d) of %d loaded sessions\n" % (
        S.scored.sum(), sum(1 for k, d in enumerate(S.dates) if S.scored[k] and d <= PERIODS["TRAIN"][1]),
        sum(1 for k, d in enumerate(S.dates) if S.scored[k] and PERIODS["VALIDATE"][0] <= d <= PERIODS["VALIDATE"][1]),
        sum(1 for k, d in enumerate(S.dates) if S.scored[k] and d >= PERIODS["TEST"][0]), len(S.dates)))
    truths, boards = {}, {}
    for lvl, frac, dmin in LEVELS:
        truths[lvl] = Truth(S, frac, dmin)
        boards[lvl] = Board(S, truths[lvl], lvl)
        truth_stats(S, truths[lvl], boards[lvl], (lvl, frac, dmin))
    print()
    sys.stdout.flush()
    cx = Ctx(S)
    reads = cx.get_reads()
    log("live reads built")
    X = features(S, reads)
    cx.X = X
    log("features built")
    models = {}
    yrs = sorted(set(int(y) for y in S.year if 2017 <= y <= END.year))
    for lvl, frac, dmin in LEVELS:
        p, W = model_walk(S, X, truths[lvl], yrs)
        cx.prob[lvl] = p
        models[lvl] = W[max(W)]
        log("model %s walk-forward done" % lvl)
    B, seeds, info = baselines()
    nvar = {}
    chosen, finals_all, fam_best_all = {}, {}, {}
    for lvl, frac, dmin in LEVELS:
        Bd = boards[lvl]
        print("=" * 30 + " LEVEL %s " % lvl + "=" * 30)
        print("BASELINES on TRAIN and VALIDATE")
        for k in ("B0", "B1", "B2", "B3"):
            r = Bd.score(cx.calls(B[k]), ["TRAIN", "VALIDATE"])
            print("   TRAIN    " + line(sname(B[k]), r["TRAIN"]))
            print("   VALIDATE " + line(sname(B[k]), r["VALIDATE"]))
        for sp in info + [b3z(lvl)]:
            r = Bd.score(cx.calls(sp), ["TRAIN", "VALIDATE"])
            nm = sname(sp) if sp["fam"] == "B" else "info: B3z live TREND REPORT zigzag (k 1.0 x R_%s)" % lvl
            print("   TRAIN    " + line(nm, r["TRAIN"]))
            print("   VALIDATE " + line(nm, r["VALIDATE"]))
        print()
        sys.stdout.flush()
        print("TRAIN SCORES, every variant (MODEL on 2017-2021)")
        G = grid(lvl)
        res = []
        for sp in G:
            per = "TRAIN17" if sp["fam"] == "MODEL" else "TRAIN"
            r = Bd.score(cx.calls(sp), [per])[per]
            res.append((sp, r))
            print("   " + line(sname(sp), r))
            sys.stdout.flush()
        log("level %s base grid scored" % lvl)

        def best_of(rows):
            return max(rows, key=lambda x: (x[1]["S"], -x[1]["lag_med"] if np.isfinite(x[1]["lag_med"]) else -1e9))

        fam_best = {}
        for fam in BASE_FAMS + ("MODEL",):
            rows = [x for x in res if x[0]["fam"] == fam]
            fam_best[fam] = best_of(rows) if rows else None
        cv = [{"fam": "CV", "a": fam_best[f][0], "mode": m} for f in BASE_FAMS for m in ("strict", "hold")]
        cp = [{"fam": "CP", "a": fam_best[a][0], "b": fam_best[b][0], "mode": m}
              for a, b in combinations(BASE_FAMS, 2) for m in ("strict", "hold")]
        for fam, specs in (("CV", cv), ("CP", cp)):
            rows = []
            for sp in specs:
                r = Bd.score(cx.calls(sp), ["TRAIN"])["TRAIN"]
                rows.append((sp, r))
                print("   " + line(sname(sp), r))
            fam_best[fam] = best_of(rows)
            res += rows
        sys.stdout.flush()
        nvar[lvl] = len(res)
        print("\nVARIANTS TRIED at level %s: %d (%s)" % (lvl, len(res), ", ".join(
            "%s %d" % (f, sum(1 for x in res if x[0]["fam"] == f)) for f in BASE_FAMS + ("MODEL", "CV", "CP"))))
        print("FAMILY BESTS on TRAIN (level %s)" % lvl)
        order = sorted(fam_best, key=lambda f: -fam_best[f][1]["S"])
        for f in order:
            print("   %-7s " % f + line(sname(fam_best[f][0]), fam_best[f][1]))
        fin = [fam_best[f][0] for f in order[:5]]
        finals_all[lvl] = fin
        fam_best_all[lvl] = fam_best
        print("FINALISTS (top 5 family bests by TRAIN S): " + "; ".join(sname(x) for x in fin))
        print("\nVALIDATE (finalists)")
        vres = []
        for sp in fin:
            r = Bd.score(cx.calls(sp), ["VALIDATE"])["VALIDATE"]
            vres.append((sp, r))
            print("   " + line(sname(sp), r))
        ch = best_of(vres)[0]
        chosen[lvl] = ch
        print("CHOSEN DETECTOR for level %s: %s\n   rule: %s\n" % (lvl, sname(ch), describe(ch)))
        if fam_best["BWG-SW"] and fam_best["BWG-ZZ"]:
            for f in ("BWG-SW", "BWG-ZZ"):
                ev = cx.events.get(sname(fam_best[f][0]), {})
                ntr = int(sum(1 for d in range(len(S.dates)) if S.scored[d] and S.dates[d] <= PERIODS["TRAIN"][1]))
                print("JOSE (C) %s family best %s: false breaks over the whole series %d (%.2f per loaded day);"
                      " TRAIN scored days %d" % (f, sname(fam_best[f][0]), ev.get("false_breaks", 0),
                                                 ev.get("false_breaks", 0) / len(S.dates), ntr))
        print()
        sys.stdout.flush()
    # Jose's reports on TRAIN
    if cx.sw is None:
        cx.sw = swing_points(S)
    census = []
    det_sw(S, "hold", sw=cx.sw, census=census)
    trs = [(lvl, truths[lvl]) for lvl, _, _ in LEVELS]
    break_census(S, census, trs, boards["INT"].pm["TRAIN"], "TRAIN 2016-2021")
    if 0.25 not in cx.atl:
        cx.atl[0.25] = atl_core(S, 0.25)
    touch_census(S, cx.atl[0.25], trs, boards["INT"].pm["TRAIN"], "TRAIN 2016-2021")
    sys.stdout.flush()

    # ---------------- LOCKED TEST (once): chosen detectors and baselines only
    print("=" * 30 + " LOCKED TEST 2024-01-01..2026-12-02 (scored once) " + "=" * 30)
    verdicts = {}
    test_rows = {}
    for lvl, frac, dmin in LEVELS:
        Bd = boards[lvl]
        rc = Bd.score(cx.calls(chosen[lvl]), ["TEST"])["TEST"]
        rb = {k: Bd.score(cx.calls(B[k]), ["TEST"])["TEST"] for k in ("B0", "B1", "B2", "B3")}
        rs = [Bd.score(cx.calls(sp), ["TEST"])["TEST"] for sp in seeds]
        ri = [(sname(sp), Bd.score(cx.calls(sp), ["TEST"])["TEST"]) for sp in info]
        ri.append(("info: B3z live TREND REPORT zigzag (k 1.0 x R_%s)" % lvl,
                   Bd.score(cx.calls(b3z(lvl)), ["TEST"])["TEST"]))
        print("LEVEL %s" % lvl)
        print("   " + line("CHOSEN " + sname(chosen[lvl]), rc))
        for k in ("B0", "B1", "B2", "B3"):
            print("   " + line(sname(B[k]), rb[k]))
        for nm, r in ri:
            print("   " + line(nm, r))
        s2 = np.array([r["S"] for r in rs])
        print("   LUCK: B2 over %d seeds: S min %.4f median %.4f max %.4f; median lag %s" % (
            N_SEEDS, s2.min(), np.median(s2), s2.max(), ", ".join(fmt_lag(r["lag_med"]) for r in rs)))
        okS = all(rc["S"] > rb[k]["S"] for k in rb)
        okL = all(np.isfinite(rc["lag_med"]) and rc["lag_med"] < rb[k]["lag_med"] for k in rb)
        okF = rc["ff"] <= rb["B3"]["ff"]
        okLuck = rc["S"] > s2.max()
        ok = okS and okL and okF and okLuck
        verdicts[lvl] = ok
        test_rows[lvl] = (rc, rb, s2)
        print("   PASS TEST: S above every baseline %s (%s); median lag below every baseline %s (%s vs %s); false"
              " flips/day not above B3 %s (%.2f vs %.2f); S above the B2 maximum %s (%.4f vs %.4f) -> %s\n" % (
                  "yes" if okS else "NO", ", ".join("%s %.4f" % (k, rb[k]["S"]) for k in rb), "yes" if okL else "NO",
                  fmt_lag(rc["lag_med"]), ", ".join("%s %s" % (k, fmt_lag(rb[k]["lag_med"])) for k in rb),
                  "yes" if okF else "NO", rc["ff"], rb["B3"]["ff"], "yes" if okLuck else "NO", rc["S"], s2.max(),
                  "PASS" if ok else "FAIL"))
        sys.stdout.flush()
    # cross-level information: each chosen detector on the other level's truth
    for lvl, _, _ in LEVELS:
        for other, _, _ in LEVELS:
            if other != lvl:
                r = boards[other].score(cx.calls(chosen[lvl]), ["TEST"])["TEST"]
                print("info: %s-chosen scored on the %s truth (TEST): " % (lvl, other) + line(sname(chosen[lvl]), r))
    print()
    break_census(S, census, trs, boards["INT"].pm["ALL"], "ALL 2016-2026, after the locked test")
    touch_census(S, cx.atl[0.25], trs, boards["INT"].pm["ALL"], "ALL 2016-2026, after the locked test")
    sys.stdout.flush()

    # ---------------- json for a later step (git-ignored folder)
    out = {"batch": 104, "written": time.strftime("%Y-%m-%d %H:%M:%S"), "note": "research proposal only; the live"
           " Watcher is unchanged", "levels": {}}
    for lvl, frac, dmin in LEVELS:
        sp = chosen[lvl]
        rc, rb, s2 = test_rows[lvl]
        clean = clean_json(sp)
        out["levels"][lvl] = {"truth": {"R_x_ADR20": frac, "min_leg_minutes": dmin}, "detector": sname(sp),
                              "spec": clean, "rule": describe(sp), "locked_test_pass": bool(verdicts[lvl]),
                              "locked_test": rc, "baselines_test": rb, "b2_seed_S_max": float(s2.max())}
        if sp["fam"] == "MODEL":
            w, mu, sd = models[lvl]
            out["levels"][lvl]["model"] = {"features": FEATS, "w": w.tolist(), "mu": mu.tolist(), "sd": sd.tolist()}
    try:
        with open(OUT_JSON, "w") as f:
            json.dump(clean_json(out), f, indent=1)
        print("wrote %s\n" % OUT_JSON)
    except OSError as e:
        print("could not write %s: %s\n" % (OUT_JSON, e))

    # ---------------- replay
    extra = {}
    for lvl, _, _ in LEVELS:
        extra[lvl] = [("B3 live Watcher verdict", B["B3"]),
                      ("info B3z live TREND REPORT zigzag", b3z(lvl))]
    bw = [(lvl, fam_best_all[lvl][f][0]) for lvl, _, _ in LEVELS for f in ("BWG-SW", "BWG-ZZ")]
    ab = [(lvl, fam_best_all[lvl]["ATL"][0]) for lvl, _, _ in LEVELS]
    replay(days, chosen, extra, models, bw, ab)

    print("SUMMARY")
    for lvl, _, _ in LEVELS:
        rc, rb, s2 = test_rows[lvl]
        print("%s: chosen %s | TEST S %.4f (B3 %.4f, B0 %.4f, B1 %.4f, B2 max %.4f) | median lag %s (B3 %s) |"
              " captured %.3f (B3 %.3f) | false flips/day %.2f (B3 %.2f) | %s" % (
                  lvl, sname(chosen[lvl]), rc["S"], rb["B3"]["S"], rb["B0"]["S"], rb["B1"]["S"], s2.max(),
                  fmt_lag(rc["lag_med"]), fmt_lag(rb["B3"]["lag_med"]), rc["captured"], rb["B3"]["captured"], rc["ff"],
                  rb["B3"]["ff"], "PASS" if verdicts[lvl] else "FAIL"))
    print("variants tried: " + ", ".join("%s %d" % kv for kv in nvar.items()))
    log("done in %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
