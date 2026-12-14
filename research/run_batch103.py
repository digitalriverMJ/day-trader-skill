"""Batch 103: THE WATCHER metric search, with a luck control. Research only: no orders, no broker calls except
free market-data reads, nothing here changes trader-desk/, a card, a trigger or a running line.
Jose, 14 Dec 2026, after batches 99-102 failed: "can you creatively do an iteration to play around with other
metrics until we get a really good result?" The Watcher should tell the desk which way the day trend is going
("if it's going down, only shorts; if up, only longs"). This batch searches broadly, but in a way that cannot
fool us: a frozen metric library, a frozen rule grammar, a search on 2016-2021 only, a luck control that runs
the identical search on shuffled outcomes, and one final look at 2022-2023 and 2024-2026 for the finalists only.
THIS PROTOCOL (METRICS, RULE GRAMMAR, PERIODS, COSTS, LUCK CONTROL AND PASS CRITERIA) WAS WRITTEN AND COMMITTED
BEFORE ANY SEARCH RESULT WAS LOOKED AT. Any later change is added below as a labelled AMENDMENT.

DATA. QQQ 1-minute SIP research files via run_batch88.load (regular session 09:30-15:59 New York),
2016-01-04 .. 2026-12-02. Trade days as batch 99: not a 1:00 p.m. early close (desk_index.is_early_close), at
least 385 bars, and a bar at or after 15:55 (the "15:55 bar" = the first bar with minute >= 15:55). A day also
needs 20 earlier trade days (ADR20, relative volume) and an earlier loaded session (yesterday), so the first 20
trade days of January 2016 are not used.
PERIODS. SEARCH 2016-01-04..2021-12-31. CHECK 2022-01-01..2023-12-31. HOLD-OUT 2024-01-01..2026-12-02.
CHECK and HOLD-OUT are evaluated ONCE, at the end of the same run, and only for the finalists picked on SEARCH.
The script computes the CHECK and HOLD-OUT numbers only after the finalists are fixed.

TARGET. Decision times T = 10:30, 11:00, 11:30, 12:00, 12:30, 13:00, 13:30, 14:00, 14:30, 15:00. "At T" means at
the close of the 1-minute bar labelled T (the last bar with minute <= T; only bars with minute <= T are used).
CALL = UP, DOWN or NONE. Outcome: P = open of the first bar with minute >= T + 1, C = open of the 15:55 bar;
move = (C - P) / P. Score of a call ($, $10,000 notional, no stop): side x move x 10,000 - costs, shares =
10,000 / P, costs = shares x 2 x (0.01 + 0.0035) = 270 / P (1 cent slippage and $0.0035 commission a share each
side, as the task states, without batch 99's $0.35 minimum).
PER-DAY SCORE. At most one call per day per candidate: the FIRST T at which it calls; the day's score is that
call's score; days with no call are not counted. Statistic: t = mean / (sd / sqrt(n)) over the called days
(sample sd). A candidate needs n >= 300 called days on SEARCH.

ATR = batch 99's 5-minute ATR14 (run_batch99.ATR, carried across days; at a 1-minute bar i = the ATR of the last
5-minute bar completed by bar i). ADR20 = mean session range (high - low) of the previous 20 trade days. VWAP =
session VWAP of typical price x volume (run_batch99.vwap_list). 5-minute bars = buckets (minute - 570) // 5; a
bucket is COMPLETED at T when 570 + 5 x (k + 1) <= T + 1. 5-minute indicators below are computed on ONE
continuous series of 5-minute bars over all loaded days (true range with the overnight gap), Wilder smoothing
(alpha = 1/n, seeded with the first value); the value at T is the one of the last completed bucket of the day.

METRIC LIBRARY (FROZEN). SIGNED metrics (positive = up-ish; 23):
  vwap_dist      (close - VWAP) / ATR
  vwap_side      +1 close above VWAP, -1 below, 0 equal
  vwap_slope30   (VWAP now - VWAP 30 bars earlier) / ATR
  move_adr       (close - the day's first open) / ADR20
  vwap_share     2 x (share of 1-minute bars 10:00..T whose close is above their VWAP) - 1
  er30, er60     signed efficiency ratio: (close - close n bars earlier) / sum of |1-minute close changes| over
                 those n bars (0 when the sum is 0)
  dmi            (+DI14 - -DI14) on 5-minute bars (Wilder)
  supertrend     Supertrend(10, 3) state on 5-minute bars (ATR10 Wilder, hl2 basis, standard band carry), +1/-1
  ema_slope      (EMA20 now - EMA20 three 5-minute bars earlier) / ATR, 5-minute closes
  ema_stack      +1 if 5-minute close > EMA20 > EMA50, -1 if close < EMA20 < EMA50, else 0
  ha_streak      Heikin-Ashi colour streak on 5-minute bars: +n after n green in a row, -n after n red
  hl_lh          on the day's completed 5-minute bars: (number of bars after the day-low bar whose low is above the
                 previous bar's low) - (number of bars after the day-high bar whose high is below the previous
                 bar's high); the first bar holding the extreme
  range_pos      2 x (close - day low) / (day high - day low) - 1 (day so far; 0 if the range is 0)
  orb            +1 close above the opening-range high (bars 09:30..09:59), -1 below its low, else 0
  vs_yclose      (close - yesterday's close) / ADR20
  vs_yhl         +1 close above yesterday's high, -1 below yesterday's low, else 0
  gap            (the day's first open - yesterday's close) / ADR20
  candles20      green - red over the last 20 1-minute bars (green c > o, red c < o)
  body20         sum(close - open) / sum(high - low) over the last 20 1-minute bars
  bb_walk        over the last 6 completed 5-minute bars: (closes above the upper Bollinger(20, 2) band) - (closes
                 below the lower band); population sd
  ext_recency    (minute of the day high - minute of the day low) / (T - 569): positive when the day high is more
                 recent than the day low (minutes since the low minus minutes since the high, scaled)
  day_read       batch 99's rebuilt DAY read (run_batch99.day_read at bar i): +1 UP, -1 DOWN, 0 NEUTRAL
UNSIGNED metrics (filters; 6):
  adx            ADX14 on 5-minute bars (Wilder)
  rvol           cumulative volume through T / mean of the cumulative volume through the same minute over the
                 previous 20 trade days
  er60_abs       |er60|
  body_ratio     sum|close - open| / sum(high - low) over the last 20 1-minute bars
  range_adr      (day high - day low so far) / ADR20
  tod            T itself in minutes (a time-of-day filter)
A metric that cannot be computed is missing (NaN); a condition on a missing value is false.

FAMILY 1: RULE SEARCH (SEARCH period only). Thresholds from the SEARCH cells (all days x all 10 T pooled):
  signed metric f: c in the 20/40/60/80% quantiles of |f|; UP condition f >= c and f > 0; DOWN condition
  f <= -c and f < 0 (symmetric by construction).
  unsigned metric u: q in the 20/40/60/80% quantiles of u; filter "above" u >= q or "below" u < q.
  Thresholds that give an identical condition on the SEARCH cells are merged (counted once).
  Rule grammar (call UP or DOWN at a cell; the two are exclusive):
   R1 one signed metric A at threshold cA: base UP = UP_A, base DOWN = DOWN_A.
   R2 two signed metrics A, B (unordered pair), cA, cB, orientation SAME (base UP = UP_A and UP_B, DOWN =
      DOWN_A and DOWN_B) or OPPOSITE (base UP = UP_A and DOWN_B, DOWN = DOWN_A and UP_B).
   R3 a signed metric A at cA and an unsigned filter (u, q, above/below): base UP = UP_A and filter, DOWN =
      DOWN_A and filter.
  Every base rule is tried in BOTH directions: WITH (call = base) and FADE (UP and DOWN swapped).
  The exact number of rules tried (both directions) is printed. Each rule's first call per day, its per-day
  scores and its t on SEARCH are computed; candidates need n >= 300.
FAMILY 2: ONE SIMPLE MODEL. L2 logistic regression (numpy Newton steps, penalty 0.5 x 1.0 x |w|^2 on the
  standardised weights, intercept free) on all 29 metrics of a cell, standardised with the training cells'
  mean and sd, missing values set to 0 after standardising. Label: 1 if move > 0, 0 if move < 0 (move = 0
  cells dropped from training). Walk-forward inside SEARCH: for each year Y = 2017..2021, train on all SEARCH
  cells of the years before Y, predict year Y. CALL UP when p > 0.55, DOWN when p < 0.45; first call per day as
  above. Its SEARCH t uses 2017-2021 (2016 has no prediction). For CHECK, HOLD-OUT, the Card 2 filter and the
  replay the model is trained ONCE on all SEARCH cells (2016-2021) and frozen.

RANKING AND FINALISTS. All rules with n >= 300 ranked by SEARCH t (high to low). The finalists are the TOP 3
  rules with distinct metric sets (the best rule of each metric set {A} or {A, B} or {A, u}, so three near
  copies of one rule with neighbouring thresholds do not fill all three places), plus the model. The plain top
  10 is printed too.

LUCK CONTROL. The identical rule search (the same rules, thresholds, first calls and n >= 300 rule) is run 20
  times on SEARCH with the outcomes shuffled across days: the SEARCH days' outcome rows (the whole day, all 10
  T, with that day's costs) are permuted, so the metric values and the time-of-day structure are kept and only
  the link between a day's metrics and its own later move is broken. Seed 103. The best t of each shuffled
  search is recorded; LUCK95 = the 95th percentile of those 20 maxima (numpy percentile, linear). A finalist
  (the model too) beats luck only if its SEARCH t > LUCK95. Information only: the model's own shuffle
  distribution (the walk-forward refit on the same 20 shuffles).

FINAL TEST (once, finalists only). A finalist PASSES only if ALL hold: (1) SEARCH t > LUCK95; (2) avg score > 0
  in CHECK and > 0 in HOLD-OUT separately; (3) t >= 2 over CHECK + HOLD-OUT combined (per-day scores); (4) the
  CHECK + HOLD-OUT total is still > 0 with its 10 best days removed. Per finalist also shown: n, avg, total,
  long/short split, calls by T, per-year lines.

DESK USE TEST (information; for every finalist, the one that matters being any that passes, else the best
  finalist by SEARCH t).
  (a) Realistic trade on the first call of each day: entry at P (open of bar T + 1), $100 risk, stop = P -/+
      1.5 x ATR (batch 99 ATR at bar T), shares = floor(100 / distance) (no trade when the distance < $0.05),
      intrabar stop as batch 99 (run_batch99.walk), flat at the 15:55 open, batch 99 costs (run_batch99.cost:
      0.02 x shares + 2 x max(0.35, 0.0035 x shares)). Per period: n, win %, avg, t, total, total without the
      best 10 days.
  (b) FILTER ON CARD 2. Card 2's own trades from the desk book (trader-desk/desk_index.py noise_band, card
      i2-noise-band-qqq, unchanged, captured as in research/run_batch54.py through compare_desk.load_series),
      on this batch's trade days. For each trade, the check bar S = the bar before the entry minute (Card 2
      checks at the close of 09:59, 10:29, .., 15:29 and enters at the next open); the finalist's CURRENT call
      at S (its rule evaluated on the metrics at S, not the first-call-of-day; the model's frozen p at S) is
      AGREE (same side), AGAINST, or NONE. Trades with S before 10:29 are NONE for every finalist. Per trade
      $ on $10,000 notional with this batch's search costs (270 / entry). Per period: all trades vs AGREE-only
      vs AGAINST vs NONE: n, avg, t, total.

REPLAY 14 DEC 2026 (information). QQQ IEX 1-minute bars from the Alpaca data API (free market-data read) saved
  before the run to scratchpad/b103/qqq_iex_1m_1214.json ($B103_TODAY); only bars closed by the file time are
  used; the day may not be over. History for the replay: research SIP data through 2026-12-02, the SIP extension
  file for 2026-12-03..10 (run_batch88.load includes it), IEX bars for 2026-11-09..12-11 (scratchpad/b103/
  hist_0.json, $B103_HIST) for 2026-12-11 prices and for relative volume (today's IEX volume against the IEX
  volume of the 20 previous trade days; the research uses SIP volume). Shown: each finalist's call at each T
  that has closed, its first call, and the move since then to the last close.

BEFORE THE FIRST RUN (code checks only, no score looked at): a smoke test built the metrics on Jan-Aug 2016,
ran the rule engine and the model on RANDOM outcomes and checked that rule_calls reproduces the engine's first
calls; the replay code ran on today's bars. Expected run time is minutes, so no metric was cut for speed.

Not part of the search: stops, targets, sizing and the other cards. No result of this batch changes a card or
the desk by itself; anything that passes is a proposal to Jose.
Usage: python3 -I research/run_batch103.py > trader/research/batch103_out.txt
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
import compare_desk as cdk  # noqa: E402

NY = ZoneInfo("America/New_York")
START, END = dt.date(2016, 1, 4), dt.date(2026, 12, 2)
S_END, C_END = dt.date(2021, 12, 31), dt.date(2023, 12, 31)
T_LIST = [630 + 30 * k for k in range(10)]                 # 10:30 .. 15:00
C2_LIST = [599 + 30 * k for k in range(12)]                # Card 2 check bars 09:59 .. 15:29
FLAT, MIN_CALLS, N_SHUF, SEED = 955, 300, 20, 103
NOTIONAL, CPS = 10000.0, 2 * (0.01 + 0.0035)
QS = (0.2, 0.4, 0.6, 0.8)
SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
TODAY = dt.date(2026, 12, 14)
TODAY_FILE = os.environ.get("B103_TODAY", os.path.join(SCRATCH, "b103", "qqq_iex_1m_1214.json"))
HIST_FILE = os.environ.get("B103_HIST", os.path.join(SCRATCH, "b103", "hist_0.json"))
SIGNED = ["vwap_dist", "vwap_side", "vwap_slope30", "move_adr", "vwap_share", "er30", "er60", "dmi", "supertrend",
          "ema_slope", "ema_stack", "ha_streak", "hl_lh", "range_pos", "orb", "vs_yclose", "vs_yhl", "gap",
          "candles20", "body20", "bb_walk", "ext_recency", "day_read"]
UNSIGNED = ["adx", "rvol", "er60_abs", "body_ratio", "range_adr", "tod"]
FEATS = SIGNED + UNSIGNED
FI = {f: k for k, f in enumerate(FEATS)}


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def log(s):
    sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), s))
    sys.stderr.flush()


# ---------------------------------------------------------------- 5-minute indicators (one continuous series)

class Ind5(object):
    def __init__(self):
        self.pc = None
        self.atr10 = self.sm_tr = self.sm_p = self.sm_m = self.adx = None
        self.ph = self.pl = None
        self.fub = self.flb = None
        self.trend = 1
        self.e20 = self.e50 = None
        self.e20h = []
        self.hao = self.hac = None
        self.streak = 0
        self.closes = []
        self.bbf = []

    @staticmethod
    def rma(prev, x, n):
        return x if prev is None else prev + (x - prev) / n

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
        # supertrend(10, 3)
        self.atr10 = self.rma(self.atr10, tr, 10)
        hl2 = (h + l) / 2
        bub, blb = hl2 + 3 * self.atr10, hl2 - 3 * self.atr10
        if self.fub is None:
            fub, flb = bub, blb
        else:
            fub = bub if (bub < self.fub or pc > self.fub) else self.fub
            flb = blb if (blb > self.flb or pc < self.flb) else self.flb
        if self.fub is not None:
            if self.trend < 0 and c > self.fub:
                self.trend = 1
            elif self.trend > 0 and c < self.flb:
                self.trend = -1
        self.fub, self.flb = fub, flb
        # EMAs
        self.e20 = c if self.e20 is None else self.e20 + (c - self.e20) * 2 / 21
        self.e50 = c if self.e50 is None else self.e50 + (c - self.e50) * 2 / 51
        self.e20h.append(self.e20)
        if len(self.e20h) > 4:
            self.e20h.pop(0)
        stack = 1 if c > self.e20 > self.e50 else (-1 if c < self.e20 < self.e50 else 0)
        # Heikin-Ashi
        hac = (o + h + l + c) / 4
        hao = (o + c) / 2 if self.hao is None else (self.hao + self.hac) / 2
        col = 1 if hac > hao else (-1 if hac < hao else 0)
        if col == 0:
            self.streak = 0
        elif self.streak * col > 0:
            self.streak += col
        else:
            self.streak = col
        self.hao, self.hac = hao, hac
        # Bollinger(20, 2)
        self.closes.append(c)
        if len(self.closes) > 20:
            self.closes.pop(0)
        if len(self.closes) == 20:
            mu = sum(self.closes) / 20
            sd = math.sqrt(sum((x - mu) ** 2 for x in self.closes) / 20)
            f = 1 if c > mu + 2 * sd else (-1 if c < mu - 2 * sd else 0)
        else:
            f = 0
        self.bbf.append(f)
        if len(self.bbf) > 6:
            self.bbf.pop(0)
        self.pc, self.ph, self.pl = c, h, l
        return {"dmi": pdi - mdi, "adx": self.adx, "supertrend": float(self.trend),
                "e20d": (self.e20h[-1] - self.e20h[0]) if len(self.e20h) == 4 else float("nan"),
                "ema_stack": float(stack), "ha_streak": float(self.streak), "bb_walk": float(sum(self.bbf))}

    def day(self, B):
        return [self.push(b["o"], b["h"], b["l"], b["c"]) for b in B]


# ---------------------------------------------------------------- per-day context and metrics

class DayCtx(object):
    def __init__(self, bars, atr_min, B, iv, adr, yday, cvbase):
        self.bars = bars
        self.O = np.array([x["o"] for x in bars], float)
        self.H = np.array([x["h"] for x in bars], float)
        self.L = np.array([x["l"] for x in bars], float)
        self.C = np.array([x["c"] for x in bars], float)
        self.V = np.array([x["v"] for x in bars], float)
        self.M = np.array([x["m"] for x in bars], int)
        self.VW = np.array(b99.vwap_list(bars), float)
        self.atr = atr_min
        self.B, self.iv = B, iv
        self.adr, self.yday, self.cvbase = adr, yday, cvbase
        z = np.concatenate([[0.0], np.cumsum(np.sign(self.C - self.O))])
        self.cG = z
        self.cBody = np.concatenate([[0.0], np.cumsum(self.C - self.O)])
        self.cAbsBody = np.concatenate([[0.0], np.cumsum(np.abs(self.C - self.O))])
        self.cRng = np.concatenate([[0.0], np.cumsum(self.H - self.L)])
        self.cAbsD = np.concatenate([[0.0, 0.0], np.cumsum(np.abs(np.diff(self.C)))])   # cAbsD[i+1] = sum to i
        above = ((self.C > self.VW) & (self.M >= 600)).astype(float)
        self.cAbove = np.concatenate([[0.0], np.cumsum(above)])
        self.cN600 = np.concatenate([[0.0], np.cumsum((self.M >= 600).astype(float))])
        self.CV = np.cumsum(self.V)
        orm = self.M < 600
        self.orh = self.H[orm].max() if orm.any() else float("nan")
        self.orl = self.L[orm].min() if orm.any() else float("nan")
        # first bar holding the running max / min
        n = len(bars)
        self.hix = np.zeros(n, int)
        self.lix = np.zeros(n, int)
        hi, lo, a, b = -1e18, 1e18, 0, 0
        for i in range(n):
            if self.H[i] > hi:
                hi, a = self.H[i], i
            if self.L[i] < lo:
                lo, b = self.L[i], i
            self.hix[i], self.lix[i] = a, b
        self.i_end = next((k for k, x in enumerate(bars) if x["m"] >= FLAT), None)

    def idx(self, T):
        return int(np.searchsorted(self.M, T, side="right")) - 1

    def cv_at(self, T):
        i = self.idx(T)
        return self.CV[i] if i >= 0 else 0.0

    def metrics(self, T):
        nan = float("nan")
        out = np.full(len(FEATS), nan)
        i = self.idx(T)
        if i < 0:
            return out
        c, vw, a, adr = self.C[i], self.VW[i], self.atr[i], self.adr
        f = {}
        f["vwap_dist"] = (c - vw) / a if a else nan
        f["vwap_side"] = float(np.sign(c - vw))
        f["vwap_slope30"] = (vw - self.VW[i - 30]) / a if (i >= 30 and a) else nan
        f["move_adr"] = (c - self.O[0]) / adr
        n6 = self.cN600[i + 1]
        f["vwap_share"] = 2 * self.cAbove[i + 1] / n6 - 1 if n6 > 0 else nan
        for n, k in ((30, "er30"), (60, "er60")):
            if i >= n:
                den = self.cAbsD[i + 1] - self.cAbsD[i - n + 1]
                f[k] = (c - self.C[i - n]) / den if den > 0 else 0.0
            else:
                f[k] = nan
        f["er60_abs"] = abs(f["er60"])
        # last completed bucket of the day
        j = -1
        for q in range(len(self.B)):
            if 570 + 5 * (self.B[q]["k"] + 1) <= T + 1:
                j = q
            else:
                break
        if j >= 0:
            v = self.iv[j]
            for k in ("dmi", "adx", "supertrend", "ema_stack", "ha_streak", "bb_walk"):
                f[k] = v[k]
            f["ema_slope"] = v["e20d"] / a if a else nan
            lows = [b["l"] for b in self.B[:j + 1]]
            highs = [b["h"] for b in self.B[:j + 1]]
            jl, jh = int(np.argmin(lows)), int(np.argmax(highs))
            hl = sum(1 for q in range(jl + 1, j + 1) if lows[q] > lows[q - 1])
            lh = sum(1 for q in range(jh + 1, j + 1) if highs[q] < highs[q - 1])
            f["hl_lh"] = float(hl - lh)
        hi, lo = self.H[self.hix[i]], self.L[self.lix[i]]
        f["range_pos"] = 2 * (c - lo) / (hi - lo) - 1 if hi > lo else 0.0
        f["range_adr"] = (hi - lo) / adr
        if T >= 599:
            f["orb"] = 1.0 if c > self.orh else (-1.0 if c < self.orl else 0.0)
        yc, yh, yl = self.yday
        f["vs_yclose"] = (c - yc) / adr
        f["vs_yhl"] = 1.0 if c > yh else (-1.0 if c < yl else 0.0)
        f["gap"] = (self.O[0] - yc) / adr
        if i >= 19:
            f["candles20"] = self.cG[i + 1] - self.cG[i - 19]
            rng = self.cRng[i + 1] - self.cRng[i - 19]
            f["body20"] = (self.cBody[i + 1] - self.cBody[i - 19]) / rng if rng > 0 else 0.0
            f["body_ratio"] = (self.cAbsBody[i + 1] - self.cAbsBody[i - 19]) / rng if rng > 0 else 0.0
        f["ext_recency"] = (self.M[self.hix[i]] - self.M[self.lix[i]]) / float(T - 569)
        dr = b99.day_read(self.bars, i)
        f["day_read"] = 1.0 if dr == "UP" else (-1.0 if dr == "DOWN" else 0.0)
        base = self.cvbase.get(T) if self.cvbase else None
        f["rvol"] = self.CV[i] / base if base else nan
        f["tod"] = float(T)
        for k, x in f.items():
            out[FI[k]] = x
        return out

    def outcome(self, T):
        """(P index, P, C) or None."""
        if self.i_end is None:
            return None
        e = int(np.searchsorted(self.M, T + 1, side="left"))
        if e >= self.i_end:
            return None
        return e, self.O[e], self.O[self.i_end]


# ---------------------------------------------------------------- build the data set

def is_trade_day(d, bars):
    return not b88.dix.is_early_close(d) and len(bars) >= 385 and bars[-1]["m"] >= FLAT


class Builder(object):
    """Walks the days in order, keeping ATR, 5-minute indicators, ADR20, yesterday and volume baselines."""

    def __init__(self):
        self.at = b99.ATR()
        self.ind = Ind5()
        self.ranges = []        # previous trade days' ranges
        self.cvs = []           # previous trade days' {minute: cumulative volume}
        self.yday = None

    def ctx(self, d, bars, trade, cv_override=None, cvs_override=None):
        for x in bars:
            x["hm"] = hm(x["m"])
        B = b99.five_min(bars)
        atr_min = self.at.day(bars, B)
        iv = self.ind.day(B)
        cx = None
        cvs = self.cvs if cvs_override is None else cvs_override
        if self.yday is not None and len(self.ranges) >= 20 and len(cvs) >= 20:
            adr = sum(self.ranges[-20:]) / 20.0
            base = {}
            for T in T_LIST + C2_LIST:
                vals = [x[T] for x in cvs[-20:]]
                base[T] = sum(vals) / len(vals)
            cx = DayCtx(bars, atr_min, B, iv, adr, self.yday, base)
        if trade:
            self.ranges.append(max(x["h"] for x in bars) - min(x["l"] for x in bars))
            cvd = {}
            CVa = np.cumsum([x["v"] for x in bars])
            Ma = np.array([x["m"] for x in bars])
            for T in T_LIST + C2_LIST:
                k = int(np.searchsorted(Ma, T, side="right")) - 1
                cvd[T] = float(CVa[k]) if k >= 0 else 0.0
            if cv_override is None:
                self.cvs.append(cvd)
        self.yday = (bars[-1]["c"], max(x["h"] for x in bars), min(x["l"] for x in bars))
        return cx


def build(days):
    bd = Builder()
    rec = []
    n = 0
    for d in sorted(days):
        if d > END:
            break
        bars = days[d]
        trade = d >= START and is_trade_day(d, bars)
        cx = bd.ctx(d, bars, trade)
        if not trade or cx is None:
            continue
        XT = np.array([cx.metrics(T) for T in T_LIST])
        XC = np.array([cx.metrics(T) for T in C2_LIST])
        P = np.full(len(T_LIST), np.nan)
        E = np.full(len(T_LIST), -1, int)
        C = np.nan
        for k, T in enumerate(T_LIST):
            o = cx.outcome(T)
            if o:
                E[k], P[k], C = o
        rec.append({"d": d, "XT": XT, "XC": XC, "P": P, "E": E, "C": C, "bars": bars, "atr": cx.atr,
                    "i_end": cx.i_end})
        n += 1
        if n % 250 == 0:
            log("built %d days (%s)" % (n, d))
    return rec, bd


# ---------------------------------------------------------------- scores and statistics

def score_mats(P, C):
    """SU, SD (D x 10): $ score of an UP / DOWN call at each T."""
    mv = (C[:, None] - P) / P
    cost = CPS * NOTIONAL / P
    return NOTIONAL * mv - cost, -NOTIONAL * mv - cost


def tstat(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return float("nan")
    sd = x.std(ddof=1)
    return x.mean() / (sd / math.sqrt(n)) if sd > 0 else float("nan")


def first_codes(up, dn):
    """up, dn: (..., D, 10) bool -> code (..., D) int8: t for UP at t, 10 + t for DOWN, -1 none."""
    anyc = up | dn
    has = anyc.any(-1)
    first = anyc.argmax(-1)
    isup = np.take_along_axis(up, first[..., None], -1)[..., 0]
    code = np.where(has, first + np.where(isup, 0, 10), -1)
    return code.astype(np.int8)


def eval_codes(codes, S20):
    """codes (R x D) int8, S20 (D x 20) -> n, mean, t (each R) for WITH (S20) ; caller swaps halves for FADE."""
    R, D = codes.shape
    n = np.zeros(R)
    s1 = np.zeros(R)
    s2 = np.zeros(R)
    ar = np.arange(D)[None, :]
    for a in range(0, R, 2000):
        cc = codes[a:a + 2000].astype(np.int64)
        has = cc >= 0
        v = S20[ar, np.where(has, cc, 0)]
        v = np.where(has, v, 0.0)
        n[a:a + 2000] = has.sum(1)
        s1[a:a + 2000] = v.sum(1)
        s2[a:a + 2000] = (v * v).sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = s1 / n
        var = (s2 - n * m * m) / (n - 1)
        t = m / np.sqrt(var / n)
    return n, m, t


# ---------------------------------------------------------------- rule grammar

def sconds(f, c):
    with np.errstate(invalid="ignore"):
        return (f >= c) & (f > 0), (f <= -c) & (f < 0)


def uconds(u, q, above):
    with np.errstate(invalid="ignore"):
        return (u >= q) if above else (u < q)


def thresholds(XS):
    """Per metric, the merged thresholds from the SEARCH cells. XS: (D, 10, F)."""
    th = {}
    for f in SIGNED:
        v = XS[:, :, FI[f]]
        qs = np.nanquantile(np.abs(v), QS)
        seen, keep = set(), []
        for c in qs:
            up, dn = sconds(v, c)
            key = (up.tobytes(), dn.tobytes())
            if key in seen:
                continue
            seen.add(key)
            keep.append(float(c))
        th[f] = keep
    for u in UNSIGNED:
        v = XS[:, :, FI[u]]
        qs = np.nanquantile(v, QS)
        seen, keep = set(), []
        for q in qs:
            for above in (True, False):
                m = uconds(v, q, above)
                key = m.tobytes()
                if key in seen:
                    continue
                seen.add(key)
                keep.append((float(q), above))
        th[u] = keep
    return th


def rule_masks(rule, X):
    """Base UP / DOWN masks of a rule (without its direction) on X (D, 10, F)."""
    kind = rule["kind"]
    ua, da = sconds(X[:, :, FI[rule["a"]]], rule["ca"])
    if kind == "R1":
        return ua, da
    if kind == "R2":
        ub, db = sconds(X[:, :, FI[rule["b"]]], rule["cb"])
        if rule["orient"] > 0:
            return ua & ub, da & db
        return ua & db, da & ub
    fm = uconds(X[:, :, FI[rule["u"]]], rule["q"], rule["above"])
    return ua & fm, da & fm


def rule_calls(rule, X):
    up, dn = rule_masks(rule, X)
    if rule["dir"] < 0:
        up, dn = dn, up
    return up, dn


def all_base_rules(XS, th):
    """Yields (list of base rules, codes R x D)."""
    rules, codes = [], []
    st = {}
    for f in SIGNED:
        v = XS[:, :, FI[f]]
        U, Dn = [], []
        for c in th[f]:
            a, b = sconds(v, c)
            U.append(a)
            Dn.append(b)
        st[f] = (np.array(U), np.array(Dn))
    ut = {}
    for u in UNSIGNED:
        v = XS[:, :, FI[u]]
        ut[u] = np.array([uconds(v, q, ab) for q, ab in th[u]])
    for f in SIGNED:
        U, Dn = st[f]
        cc = first_codes(U, Dn)
        for k, c in enumerate(th[f]):
            rules.append({"kind": "R1", "a": f, "ca": c})
            codes.append(cc[k])
    for fa, fb in combinations(SIGNED, 2):
        Ua, Da = st[fa]
        Ub, Db = st[fb]
        for orient in (1, -1):
            if orient > 0:
                up = Ua[:, None] & Ub[None, :]
                dn = Da[:, None] & Db[None, :]
            else:
                up = Ua[:, None] & Db[None, :]
                dn = Da[:, None] & Ub[None, :]
            cc = first_codes(up, dn)
            for ka, ca in enumerate(th[fa]):
                for kb, cb in enumerate(th[fb]):
                    rules.append({"kind": "R2", "a": fa, "ca": ca, "b": fb, "cb": cb, "orient": orient})
                    codes.append(cc[ka, kb])
    for fa in SIGNED:
        Ua, Da = st[fa]
        for u in UNSIGNED:
            Fm = ut[u]
            up = Ua[:, None] & Fm[None, :]
            dn = Da[:, None] & Fm[None, :]
            cc = first_codes(up, dn)
            for ka, ca in enumerate(th[fa]):
                for ku, (q, ab) in enumerate(th[u]):
                    rules.append({"kind": "R3", "a": fa, "ca": ca, "u": u, "q": q, "above": ab})
                    codes.append(cc[ka, ku])
    return rules, np.array(codes, dtype=np.int8)


def describe(rule):
    def sg(f, c, side):
        return "%s %s %s" % (f, ">=" if side > 0 else "<=", ("%+.4g" % (side * c)) if c else ("> 0" if side > 0
                                                                                                else "< 0"))
    if rule.get("model"):
        return "logistic model on all 29 metrics: UP when p > 0.55, DOWN when p < 0.45"
    d = rule["dir"]
    up_parts = [sg(rule["a"], rule["ca"], 1)]
    dn_parts = [sg(rule["a"], rule["ca"], -1)]
    if rule["kind"] == "R2":
        o = rule["orient"]
        up_parts.append(sg(rule["b"], rule["cb"], o))
        dn_parts.append(sg(rule["b"], rule["cb"], -o))
    elif rule["kind"] == "R3":
        flt = "%s %s %.4g" % (rule["u"], ">=" if rule["above"] else "<", rule["q"])
        up_parts.append(flt)
        dn_parts.append(flt)
    a, b = " and ".join(up_parts), " and ".join(dn_parts)
    if d > 0:
        return "UP when %s; DOWN when %s (WITH)" % (a, b)
    return "UP when %s; DOWN when %s (FADE)" % (b, a)


def metric_set(rule):
    if rule["kind"] == "R1":
        return (rule["a"],)
    if rule["kind"] == "R2":
        return tuple(sorted((rule["a"], rule["b"])))
    return (rule["a"], rule["u"])


# ---------------------------------------------------------------- the model

def standardise(Xtr):
    mu = np.nanmean(Xtr, 0)
    sd = np.nanstd(Xtr, 0)
    sd[~np.isfinite(sd) | (sd == 0)] = 1.0
    mu[~np.isfinite(mu)] = 0.0
    return mu, sd


def zx(X, mu, sd):
    Z = (X - mu) / sd
    Z[~np.isfinite(Z)] = 0.0
    return Z


def fit_logit(X, y, lam=1.0):
    n, p = X.shape
    Xb = np.hstack([np.ones((n, 1)), X])
    w = np.zeros(p + 1)
    r = np.ones(p + 1)
    r[0] = 0.0
    for _ in range(50):
        z = np.clip(Xb @ w, -30, 30)
        pr = 1 / (1 + np.exp(-z))
        g = Xb.T @ (pr - y) + lam * r * w
        Hs = (Xb * (pr * (1 - pr))[:, None]).T @ Xb + lam * np.diag(r)
        step = np.linalg.solve(Hs, g)
        w -= step
        if np.abs(step).max() < 1e-9:
            break
    return w


def predict(w, mu, sd, X):
    shp = X.shape[:-1]
    Z = zx(X.reshape(-1, X.shape[-1]), mu, sd)
    z = np.clip(w[0] + Z @ w[1:], -30, 30)
    return (1 / (1 + np.exp(-z))).reshape(shp)


def train_model(X, mv):
    """X (D, 10, F), mv (D, 10) move. Returns (w, mu, sd)."""
    Xf = X.reshape(-1, X.shape[-1])
    yf = mv.reshape(-1)
    ok = np.isfinite(yf) & (yf != 0)
    mu, sd = standardise(Xf[ok])
    w = fit_logit(zx(Xf[ok], mu, sd), (yf[ok] > 0).astype(float))
    return w, mu, sd


def model_walk(X, mv, years):
    """Walk-forward inside SEARCH: p (D, 10), NaN for 2016."""
    p = np.full(mv.shape, np.nan)
    for Y in range(2017, 2022):
        tr = years < Y
        te = years == Y
        w, mu, sd = train_model(X[tr], mv[tr])
        p[te] = predict(w, mu, sd, X[te])
    return p


def model_calls(p):
    with np.errstate(invalid="ignore"):
        return p > 0.55, p < 0.45


# ---------------------------------------------------------------- reporting helpers

def day_scores(up, dn, SU, SD):
    code = first_codes(up, dn).astype(int)
    has = code >= 0
    S20 = np.hstack([SU, SD])
    v = S20[np.arange(len(code)), np.where(has, code, 0)]
    return has, code, v


def block(name, v, extra=""):
    v = np.asarray(v, float)
    if len(v) == 0:
        print("   %-18s n    0" % name)
        return
    srt = np.sort(v)[::-1]
    print("   %-18s n %5d win %5.1f%% avg $%+7.2f total $%+9.0f t %+5.2f | w/o best10 $%+9.0f%s" % (
        name, len(v), 100.0 * (v > 0).mean(), v.mean(), v.sum(), tstat(v), srt[10:].sum(), extra))


def finalist_report(tag, rule, up, dn, SU, SD, dates, periods, Tcount=True):
    has, code, v = day_scores(up, dn, SU, SD)
    print("== %s %s" % (tag, describe(rule)))
    out = {}
    for pname, pm in periods:
        sel = has & pm
        vv = v[sel]
        cc = code[sel]
        isup = cc < 10
        block(pname, vv, " | long n %d avg $%+.2f | short n %d avg $%+.2f" % (
            isup.sum(), vv[isup].mean() if isup.any() else 0.0, (~isup).sum(),
            vv[~isup].mean() if (~isup).any() else 0.0))
        out[pname] = vv
        if Tcount and len(cc):
            cnt = np.bincount(cc % 10, minlength=10)
            print("      first calls by T: " + " ".join("%s %d" % (hm(T), cnt[k]) for k, T in enumerate(T_LIST)))
    yrs = np.array([d.year for d in dates])
    print("      by year: " + " | ".join("%d n %d avg $%+.1f" % (y, (has & (yrs == y)).sum(),
                                                                   v[has & (yrs == y)].mean() if (has & (yrs == y)).any()
                                                                   else 0.0) for y in sorted(set(yrs))))
    return out


# ---------------------------------------------------------------- Card 2 trades from the desk book

def card2_trades():
    di = cdk.di
    cap = []
    orig = di.day_result

    def wrap(card, day, *a, **k):
        res = orig(card, day, *a, **k)
        cap.append((str(day)[:10], res.get("trades") or []))
        return res
    di.day_result = wrap
    try:
        series = cdk.load_series("QQQ")
        cards = [c for c in di.load_cards() if c["id"] == "i2-noise-band-qqq"]
        di.run_days(cards, series, di.book_cfg({}))
    finally:
        di.day_result = orig
    return {d: tr for d, tr in cap}


# ---------------------------------------------------------------- 14 Dec replay

def load_alpaca(path, want=None):
    j = json.load(open(path))
    asof = os.path.getmtime(path)
    out = {}
    for x in j.get("bars") or []:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00"))
        ts = int(t.timestamp())
        n = t.astimezone(NY)
        m = n.hour * 60 + n.minute
        if not 570 <= m < 960 or ts + 60 > asof:
            continue
        if want is not None and n.date() != want:
            continue
        out.setdefault(n.date(), []).append({"t": ts, "m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"],
                                             "v": x["v"] or 0})
    return out, asof


def replay(days, bd, finals, th_model):
    print("REPLAY 14 Dec 2026 (Alpaca IEX 1-minute QQQ, %s)" % TODAY_FILE)
    if not os.path.exists(TODAY_FILE):
        print("   no file\n")
        return
    tod, asof = load_alpaca(TODAY_FILE, TODAY)
    bars = tod.get(TODAY) or []
    if not bars:
        print("   no bars\n")
        return
    hist = load_alpaca(HIST_FILE)[0] if os.path.exists(HIST_FILE) else {}
    # warm the builder through 2026-12-10 (SIP extension) and 2026-12-11 (IEX)
    for d in sorted(days):
        if END < d < dt.date(2026, 12, 11):
            bd.ctx(d, days[d], is_trade_day(d, days[d]))
    if dt.date(2026, 12, 11) in hist:
        bd.ctx(dt.date(2026, 12, 11), hist[dt.date(2026, 12, 11)], True)
    # IEX volume baselines (20 previous IEX trade days)
    iex_cvs = []
    for d in sorted(hist):
        hb = hist[d]
        if d >= TODAY or b88.dix.is_early_close(d):
            continue
        Ma = np.array([x["m"] for x in hb])
        CVa = np.cumsum([x["v"] for x in hb])
        iex_cvs.append({T: float(CVa[int(np.searchsorted(Ma, T, side="right")) - 1]) for T in T_LIST + C2_LIST})
    print("   %d regular-session bars closed by the file time %s New York (%s..%s); IEX volume baselines from %d"
          " days; ADR20 from the 20 trade days through 2026-12-11" % (
              len(bars), dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S"), hm(bars[0]["m"]),
              hm(bars[-1]["m"]), len(iex_cvs)))
    cx = bd.ctx(TODAY, bars, False, cvs_override=iex_cvs)
    print("   ADR20 %.2f, yesterday close %.2f high %.2f low %.2f, first open %.2f, last close %.2f" % (
        cx.adr, cx.yday[0], cx.yday[1], cx.yday[2], bars[0]["o"], bars[-1]["c"]))
    last_m = bars[-1]["m"]
    Ts = [T for T in T_LIST if T <= last_m]
    X = np.array([[cx.metrics(T) for T in T_LIST]])
    for k in range(len(T_LIST)):
        if T_LIST[k] > last_m:
            X[0, k, :] = np.nan
    print("   metrics at each closed T:")
    for k, T in enumerate(Ts):
        print("      %s " % hm(T) + " ".join("%s %+.2f" % (f, X[0, k, FI[f]]) for f in FEATS))
    for tag, rule in finals:
        if rule.get("model"):
            w, mu, sd = th_model
            p = predict(w, mu, sd, X)
            up, dn = model_calls(p)
            extra = [" p %.3f" % p[0, k] for k in range(len(Ts))]
        else:
            up, dn = rule_calls(rule, X)
            extra = [""] * len(Ts)
        calls = ["%s %s%s" % (hm(T), "UP" if up[0, k] else ("DOWN" if dn[0, k] else "none"), extra[k])
                 for k, T in enumerate(Ts)]
        print("   %s: %s" % (tag, " | ".join(calls)))
        fk = next((k for k in range(len(Ts)) if up[0, k] or dn[0, k]), None)
        if fk is None:
            print("      no call so far")
        else:
            o = cx.outcome(T_LIST[fk]) if cx.i_end is not None else None
            e = int(np.searchsorted(cx.M, T_LIST[fk] + 1, side="left"))
            if e < len(bars):
                side = 1 if up[0, fk] else -1
                P = bars[e]["o"]
                endp = o[2] if o else bars[-1]["c"]
                print("      first call %s at %s: entry %.2f (%s open) -> %s %.2f: %+.3f%% in the call's direction" % (
                    "UP" if side > 0 else "DOWN", hm(T_LIST[fk]), P, hm(bars[e]["m"]),
                    "15:55 open" if o else "last close %s" % hm(bars[-1]["m"]), endp, side * (endp - P) / P * 100))
    print()


# ---------------------------------------------------------------- main

def main():
    t0 = time.time()
    days = b88.load()
    log("loaded %d days" % len(days))
    rec, bd = build(days)
    log("built %d days in %.0f s" % (len(rec), time.time() - t0))
    dates = [r["d"] for r in rec]
    years = np.array([d.year for d in dates])
    X = np.array([r["XT"] for r in rec])
    XC = np.array([r["XC"] for r in rec])
    P = np.array([r["P"] for r in rec])
    C = np.array([r["C"] for r in rec])
    SU, SD = score_mats(P, C)
    mv = (C[:, None] - P) / P
    dts = np.array(dates)
    mS = dts <= S_END
    mC = (dts > S_END) & (dts <= C_END)
    mH = dts > C_END
    print("Batch 103: Watcher metric search with a luck control. QQQ 1-minute SIP %s..%s; SEARCH 2016-2021, CHECK"
          " 2022-2023, HOLD-OUT 2024-2026 (evaluated once, finalists only). Protocol committed before the run.\n"
          % (START, END))
    print("days: SEARCH %d, CHECK %d, HOLD-OUT %d (from %s); decision times %s" % (
        mS.sum(), mC.sum(), mH.sum(), dates[0], " ".join(hm(T) for T in T_LIST)))
    bad = ~np.isfinite(SU)
    print("cells without an outcome: %d" % bad.sum())
    SU[bad] = 0.0
    SD[bad] = 0.0
    miss = np.isnan(X[mS]).mean(axis=(0, 1))
    print("missing share on SEARCH cells: " + ", ".join("%s %.3f" % (f, miss[FI[f]]) for f in FEATS if miss[FI[f]] > 0)
          + "\n")
    sys.stdout.flush()

    # ---------------- family 1: rule search on SEARCH
    XS = X[mS]
    th = thresholds(XS)
    print("THRESHOLDS (from SEARCH cells, merged)")
    for f in FEATS:
        print("   %-13s %s" % (f, ", ".join(("%.4g" % c) if not isinstance(c, tuple) else
                                           ("%s %.4g" % (">=" if c[1] else "<", c[0])) for c in th[f])))
    t1 = time.time()
    base, codes = all_base_rules(XS, th)
    log("codes for %d base rules in %.0f s" % (len(base), time.time() - t1))
    nrules = 2 * len(base)
    S20 = np.hstack([SU[mS], SD[mS]])
    S20f = np.hstack([SD[mS], SU[mS]])
    n, mw, tw = eval_codes(codes, S20)
    _, mf, tf = eval_codes(codes, S20f)
    elig = n >= MIN_CALLS
    print("\nRULE SEARCH: %d base rules x 2 directions = %d RULES TRIED (R1 %d, R2 %d, R3 %d, each x 2); %d have"
          " n >= %d on SEARCH (x 2 directions = %d)" % (
              len(base), nrules, 2 * sum(1 for r in base if r["kind"] == "R1"),
              2 * sum(1 for r in base if r["kind"] == "R2"), 2 * sum(1 for r in base if r["kind"] == "R3"),
              elig.sum(), MIN_CALLS, 2 * elig.sum()))
    T_all = np.concatenate([np.where(elig, tw, -np.inf), np.where(elig, tf, -np.inf)])
    M_all = np.concatenate([mw, mf])
    N_all = np.concatenate([n, n])
    order = np.argsort(-T_all)
    R = len(base)

    def rule_of(k):
        r = dict(base[k % R])
        r["dir"] = 1 if k < R else -1
        return r
    print("top 10 rules on SEARCH by t (n >= %d):" % MIN_CALLS)
    for k in order[:10]:
        print("   t %+.2f n %4d avg $%+.2f | %s" % (T_all[k], N_all[k], M_all[k], describe(rule_of(k))))
    fin, seen = [], set()
    for k in order:
        if not np.isfinite(T_all[k]):
            break
        r = rule_of(k)
        ms = metric_set(r)
        if ms in seen:
            continue
        seen.add(ms)
        fin.append((k, r))
        if len(fin) == 3:
            break
    print("rules with SEARCH t > 2: %d, > 3: %d (of %d eligible rule-directions)" % (
        (T_all > 2).sum(), (T_all > 3).sum(), np.isfinite(T_all).sum()))
    sys.stdout.flush()

    # ---------------- family 2: the model (walk-forward inside SEARCH)
    yS = years[mS]
    pS = model_walk(XS, mv[mS], yS)
    up, dn = model_calls(pS)
    has, code, v = day_scores(up, dn, SU[mS], SD[mS])
    model_t, model_n = tstat(v[has]), has.sum()
    print("\nMODEL (walk-forward 2017-2021 inside SEARCH): n %d calls, avg $%+.2f, t %+.2f%s" % (
        model_n, v[has].mean() if has.any() else 0.0, model_t,
        "" if model_n >= MIN_CALLS else " (fewer than %d calls: not eligible)" % MIN_CALLS))
    sys.stdout.flush()

    # ---------------- luck control
    rng = np.random.default_rng(SEED)
    maxima, mod_null = [], []
    for s in range(N_SHUF):
        perm = rng.permutation(mS.sum())
        A = S20[perm]
        Bf = S20f[perm]
        _, _, t1w = eval_codes(codes, A)
        _, _, t1f = eval_codes(codes, Bf)
        best = max(np.nanmax(np.where(elig, t1w, -np.inf)), np.nanmax(np.where(elig, t1f, -np.inf)))
        maxima.append(best)
        mvp = mv[mS][perm]
        pp = model_walk(XS, mvp, yS)
        u2, d2 = model_calls(pp)
        h2, c2, v2 = day_scores(u2, d2, SU[mS][perm], SD[mS][perm])
        mod_null.append(tstat(v2[h2]))
        log("shuffle %d: best rule t %.2f, model t %.2f" % (s + 1, best, mod_null[-1]))
    luck95 = float(np.percentile(maxima, 95))
    print("\nLUCK CONTROL: the identical rule search on SEARCH with outcomes shuffled across days, %d times" % N_SHUF)
    print("   best t found by pure luck each time: " + ", ".join("%.2f" % x for x in maxima))
    print("   LUCK95 (95th percentile of the maxima) = %.2f; median %.2f; max %.2f" % (
        luck95, float(np.median(maxima)), max(maxima)))
    print("   (information) the model under the same shuffles, t: " + ", ".join("%.2f" % x for x in mod_null)
          + " | 95th percentile %.2f" % float(np.nanpercentile(mod_null, 95)))
    sys.stdout.flush()

    # ---------------- final test, once
    wF, muF, sdF = train_model(XS, mv[mS])
    pAll = predict(wF, muF, sdF, X)
    pAll[mS] = pS                          # SEARCH rows keep the walk-forward predictions
    finals = [("F%d" % (j + 1), r) for j, (k, r) in enumerate(fin)] + [("FM", {"model": True})]
    fin_t = [T_all[k] for k, _ in fin] + [model_t]
    print("\nFINAL TEST (CHECK and HOLD-OUT evaluated once; per-day $ score of the first call, $10,000 notional)")
    periods = (("SEARCH 2016-2021", mS), ("CHECK 2022-2023", mC), ("HOLD 2024-2026", mH),
               ("CHECK+HOLD", mC | mH))
    verdict = {}
    calls_cache = {}
    for (tag, r), ts in zip(finals, fin_t):
        if r.get("model"):
            up, dn = model_calls(pAll)
        else:
            up, dn = rule_calls(r, X)
        calls_cache[tag] = (up, dn)
        out = finalist_report(tag, r, up, dn, SU, SD, dates, periods)
        cvv, hvv, chv = out["CHECK 2022-2023"], out["HOLD 2024-2026"], out["CHECK+HOLD"]
        nS = int((first_codes(up, dn)[mS] >= 0).sum())
        c1 = np.isfinite(ts) and ts > luck95 and nS >= MIN_CALLS
        c2 = len(cvv) > 0 and cvv.mean() > 0
        c3 = len(hvv) > 0 and hvv.mean() > 0
        tc = tstat(chv) if len(chv) > 1 else float("nan")
        c4 = np.isfinite(tc) and tc >= 2
        c5 = len(chv) > 10 and np.sort(chv)[::-1][10:].sum() > 0
        ok = c1 and c2 and c3 and c4 and c5
        verdict[tag] = ok
        print("   PASS TEST: SEARCH t %+.2f > LUCK95 %.2f %s; CHECK avg > 0 %s; HOLD avg > 0 %s; CHECK+HOLD t %+.2f"
              " >= 2 %s; w/o best 10 days > 0 %s -> %s\n" % (
                  ts, luck95, "yes" if c1 else "NO", "yes" if c2 else "NO", "yes" if c3 else "NO", tc,
                  "yes" if c4 else "NO", "yes" if c5 else "NO", "PASS" if ok else "FAIL"))
        sys.stdout.flush()

    # ---------------- desk use (a): realistic trade
    print("DESK USE (a): first call of the day as a trade: entry T+1 open, $100 risk, stop 1.5 x ATR, flat 15:55,"
          " batch 99 costs")
    main_tag = next((t for t, _ in finals if verdict[t]), None)
    if main_tag is None:
        main_tag = finals[int(np.nanargmax(fin_t))][0]
    print("   the finalist that matters here: %s (%s)" % (main_tag, "passed" if verdict[main_tag] else
                                                          "no finalist passed: the best by SEARCH t, information"))
    for tag, r in finals:
        up, dn = calls_cache[tag]
        code = first_codes(up, dn).astype(int)
        pnl = {p: [] for p, _ in periods}
        for di_, rr in enumerate(rec):
            cdx = code[di_]
            if cdx < 0:
                continue
            k, side = cdx % 10, (1 if cdx < 10 else -1)
            e = int(rr["E"][k])
            if e < 0:
                continue
            bars = rr["bars"]
            entry = bars[e]["o"]
            a = rr["atr"][e - 1]
            dist = 1.5 * a
            if not a or dist < 0.05:
                continue
            stop = entry - side * dist
            qty = int(math.floor(100.0 / dist + 1e-9))
            px, xj, why = b99.walk(bars, e, rr["i_end"], side, entry, stop, qty)
            pl = side * (px - entry) * qty - b99.cost(qty)
            for pn, pm in periods:
                if pm[di_]:
                    pnl[pn].append(pl)
        print("== %s%s" % (tag, " (the one that matters)" if tag == main_tag else ""))
        for pn, _ in periods:
            block(pn, pnl[pn])
    sys.stdout.flush()

    # ---------------- desk use (b): filter on Card 2
    print("\nDESK USE (b): Card 2 (desk book, i2-noise-band-qqq) trades filtered by the finalist's current call at the"
          " check bar; $ per trade on $10,000 notional, search costs")
    c2 = card2_trades()
    log("card 2 trades captured")
    pC2 = predict(wF, muF, sdF, XC)
    rows = []
    cidx = {T: k for k, T in enumerate(C2_LIST)}
    for di_, rr in enumerate(rec):
        for t in c2.get(rr["d"].isoformat(), []):
            em = dt.datetime.fromtimestamp(t["entry_t"], NY)
            S = em.hour * 60 + em.minute - 1
            side = 1 if t["side"] > 0 else -1
            pl = side * (t["exit"] - t["entry"]) * NOTIONAL / t["entry"] - CPS * NOTIONAL / t["entry"]
            rows.append((di_, cidx.get(S), side, pl))
    print("   Card 2 trades on this batch's trade days: %d (check bars: %s)" % (
        len(rows), ", ".join("%s %d" % (hm(T), sum(1 for x in rows if x[1] == k)) for T, k in cidx.items())))
    for tag, r in finals:
        if r.get("model"):
            u2, d2 = model_calls(pC2)
        else:
            u2, d2 = rule_calls(r, XC)
        print("== %s%s" % (tag, " (the one that matters)" if tag == main_tag else ""))
        for pn, pm in periods:
            grp = {"all": [], "AGREE": [], "AGAINST": [], "NONE": []}
            for di_, k, side, pl in rows:
                if not pm[di_]:
                    continue
                grp["all"].append(pl)
                if k is None or C2_LIST[k] < 629:
                    grp["NONE"].append(pl)
                    continue
                call = 1 if u2[di_, k] else (-1 if d2[di_, k] else 0)
                grp["AGREE" if call == side else ("AGAINST" if call == -side else "NONE")].append(pl)
            print("   %s" % pn)
            for g in ("all", "AGREE", "AGAINST", "NONE"):
                block("  " + g, grp[g])
    sys.stdout.flush()

    # ---------------- replay
    print()
    replay(days, bd, finals, (wF, muF, sdF))

    print("SUMMARY")
    print("rules tried %d; LUCK95 %.2f" % (nrules, luck95))
    for (tag, r), ts in zip(finals, fin_t):
        up, dn = calls_cache[tag]
        has, code, v = day_scores(up, dn, SU, SD)
        cv_, hv_, ch_ = v[has & mC], v[has & mH], v[has & (mC | mH)]
        print("%s %s | SEARCH t %+.2f | CHECK avg $%+.2f (n %d) | HOLD avg $%+.2f (n %d) | CHECK+HOLD t %+.2f | %s" % (
            tag, describe(r), ts, cv_.mean() if len(cv_) else 0.0, len(cv_), hv_.mean() if len(hv_) else 0.0,
            len(hv_), tstat(ch_), "PASS" if verdict[tag] else "FAIL"))
    log("done in %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
