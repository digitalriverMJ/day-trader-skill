"""Batch 99: backtest of THE WATCHER (trader-desk/trend_watcher.py with research/trend_turn_watch.py), the live
intraday trend-turn detector for QQQ. Research only: no orders, no broker calls, nothing here changes
trader-desk/, a card, a trigger or a running line. Jose, 14 Dec 2026: "back test this [the watcher] to show if
it does really have a place in our trading desk."
THESE RULES, PARAMETERS, PERIODS, COSTS AND PASS CRITERIA WERE WRITTEN AND COMMITTED BEFORE THE FIRST RUN.
Any later change is added below as a labelled AMENDMENT and counted as an extra variant.

DATA. QQQ 1-minute SIP research files loaded with run_batch88.load (regular session 09:30-15:59 New York),
2016-01-04 .. 2026-12-02 only (the 3-10 Dec 2026 extension is not used). Trade days: not a 1:00 p.m.
early-close day (desk_index.is_early_close), at least 385 bars, and a bar at or after 15:55 (the "15:55 bar" =
the first bar with minute >= 15:55).
PERIODS. Development 2016-01-04..2021-12-31; check 2022-01-01..2023-12-31; hold-out 2024-01-01..2026-12-02
(run once, frozen, in the same run as the others).

COMMON TRADE RULES (every trade rule). No look-ahead: a signal at 1-minute bar i uses only bars 0..i (bars that
have closed); entry at the OPEN of bar i + 1. The entry minute must be 10:00..15:30 inclusive. Flat at the OPEN
of the 15:55 bar. Risk $100 a trade: shares = floor(100 / |entry - stop|); a signal with the entry at or beyond
the stop, or |entry - stop| < $0.05, is not taken. One position at a time per rule (a signal whose entry bar is
not after the previous trade's exit bar is not taken), at most 2 trades a day per rule. A signal that is not
taken is consumed (never carried forward). Intrabar stop: walking 1-minute bars from the entry bar, a bar
opening through the stop exits at its open, else a bar touching the stop exits at the stop.
COSTS per trade: 1 cent a share each side (slippage) plus commission $0.0035 a share each side with a $0.35
minimum per side (as batch 88): cost = 0.02 x shares + 2 x max(0.35, 0.0035 x shares).

W0 THE WATCHER AS BUILT. trend_turn_watch.read is IMPORTED and called unchanged, bar by bar: at each 1-minute
  bar i (from the 40th bar, as read() needs 40) on b = bars[0..i] with side +1 (up turn after the day low) and
  -1 (down turn after the day high). Exactly as trend_watcher.main: a turn is reported once per (direction,
  extreme_time, stage); FORMING when read() says forming and steps >= 3; CONFIRMED when read() says confirmed
  and steps >= 3 (forming: >= 3 rising consecutive 5-minute lows since the day low, 5-minute groups counted
  from the day-low bar, last close above the 20-bar average; confirmed: last 1-minute close above the ceiling =
  highest high since the day low excluding the last 5 bars; mirror for the day high). Trade: long at the first
  CONFIRMED UP for a given day low, short at the first CONFIRMED DOWN for a given day high; stop = read()'s
  stop idea (the lower of the last two 5-minute lows; mirror the higher of the last two 5-minute highs). Exit at
  the stop or at the 15:55 open. No target.
W0b = W0 plus the live keeper's whole-trade take-profit: exit when open profit reaches +$200, i.e. at price
  entry +/- 200 / shares, approximated on 1-minute highs/lows (a bar opening beyond the take exits at its open);
  if one bar touches both the stop and the take, the stop is assumed.
W1 = W0 but a CONFIRMED signal is taken only when trend_watcher.votes (IMPORTED, unchanged) gives >= 3 of 5,
  computed at the signal bar on bars 0..i (counted from the day low / high as votes() does): candle count,
  candle size (bodies), volume, the DAY read, price vs VWAP. DAY read = desk.trend_read's DAY read rebuilt on
  the same bars (10-minute buckets (m - 570) // 10 completed by the close of bar i; >= 3 completed; hi_i =
  latest bar with the highest high, lo_i = latest bar with the lowest low; DOWN if hi_i > lo_i, hi_i <= n - 3
  and the last two completed highs < the day high; UP mirror; the 14 Dec 11:51 fix: else DOWN if lo_i > hi_i
  and lo_i >= n - 2, UP if hi_i > lo_i and hi_i >= n - 2; else NEUTRAL). VWAP = session VWAP of typical price
  x volume through bar i (desk_core.vwap_series); last = close of bar i. Live uses IEX volume; here SIP.
  W1 is its own trade sequence (one position, 2 a day). Also reported: every W0 trade split by its witness
  score 0..5.
W2 SWING MACHINE (the report's Judgment rules). 5-minute bars = buckets (m - 570) // 5; a 5-minute bar closes
  at its last 1-minute bar; actions at the next 1-minute open. ATR14 = simple mean of the last 14 true ranges of
  5-minute bars, carried across days (the first bar of a day uses its own high - low, no overnight gap); the
  ATR "at" a 5-minute bar includes that bar. Up turn: L0 = the day low over completed 5-minute bars (a new
  strictly lower low resets everything). A swing low at bar s is confirmed at the close of bar s + 2: low[s] <
  the lows of bars s - 1 and s - 2 (bars before the open are ignored) and low[s] <= the lows of s + 1 and
  s + 2. FORMING: a confirmed swing low L2 at s > s0 (the L0 bar) with L2 >= L0 + 0.1 x ATR (ATR at the
  confirming bar); the latest qualifying one replaces an earlier one; H1 = highest high of bars s0..s.
  FAILED (before confirmation): a 5-minute close < L2 - 0.1 x ATR clears L2 (wait for another higher low).
  CONFIRMED: a 5-minute close > H1 + 0.05 x ATR while L2 is armed; at most one CONFIRMED per L0. Trade: long at
  the next 1-minute open; sizing stop = L2 - 0.1 x ATR (at the signal); EXIT on FAILED: the first 5-minute close
  after entry below L2 - 0.1 x ATR (ATR at that bar) exits at the next 1-minute open; else at the 15:55 open.
  No intrabar stop (the failure rule is close-based, so a loss can exceed $100). Mirror for down turns after
  the day high.
C1 JOSE'S CANDLE COUNT (information). At bar i >= 19: d = green - red over bars i-19..i (green c > o, red
  c < o). Long when d >= +5 and the day low (first bar holding the lowest low so far) is within the last 60
  bars (index >= i - 59); short when d <= -5 and the day high is within the last 60 bars. Edge-triggered (the
  condition was false at bar i - 1). Stop = the day low (long) / day high (short) at the signal. Exit at the stop
  or 15:55. Same common rules.
W3 THE TURN AS A TREND-FLIP SIGNAL (no trade). For every W0 CONFIRMED turn whose entry minute (bar i + 1) is
  10:00..15:30, taken as a trade or not: P = open of bar i + 1. Move in the turn direction (side x (price - P))
  to the 15:55 open, to +30 and +60 minutes (open of the first bar >= entry minute + 30 / + 60, capped at the
  15:55 bar), in % of P and in ATR14 (5-minute ATR of the last completed 5-minute bar at bar i). FAILED TURN:
  any 1-minute low below the day low (up turn; high above the day high for a down turn) as reported by read(),
  from the entry bar to the last bar of the session. Delay: entry minute - extreme minute; and % of the move to
  the close already done at the signal = (P - X) / (C - X) x side-adjusted, X = the extreme, C = the 15:55 open,
  over turns with side x (C - X) > 0. Reported for all turns (W3) and for turns with witnesses >= 3 (W3-flip,
  the live flip rule; its no-flip-in-the-first-30-minutes and 2-a-day limits are not applied). Also W3 on W2
  confirmations (information).

BASELINE (random time, bootstrap 1,000 draws, seed 99). For each trade of a rule: the same day, the same side,
  the same stop distance in $ and the same shares, but the entry minute drawn uniformly from 10:00..15:30 of
  that day; exit at that stop (intrabar) or the 15:55 open (W0b: plus the +$200 take). W2's baseline uses the
  intrabar stop at W2's sizing distance (its close-based exit is not simulated: an approximation). For each draw
  the mean $ per trade over all trades; p = (1 + number of draws with mean >= the rule's mean) / 1001.
  W3 baseline: random entry minutes on the same days and sides; the move to the 15:55 open in %.

REPORT per rule and period (development, check, hold-out, all): trades, win %, avg $ a trade, total $, t of
  per-trade $ (mean / (sample sd / sqrt n)), worst day, max drawdown of the daily P&L curve, share of the total
  from the best 10 days, results with the best 10 days removed, long vs short, the random baseline mean and p;
  per-year lines; signals not taken by reason. 14 Dec 2026 replay: QQQ IEX 1-minute bars from the Alpaca data
  API saved before the run ($B99_TODAY, default scratchpad/b99/qqq_iex_1m_1214.json; the day is not over: only
  bars closed by the file time are used and an open trade is marked at the last close), every FORMING /
  CONFIRMED event of the replication against the live alerts in trader/desk/watcher.jsonl (live: FORMING UP
  ~13:17/13:18, CONFIRMED UP ~13:30, ceiling 637.91; the first live alert of each stage is compared with the
  replication's first event of that stage for the same day low; MATCH = same extreme time, same ceiling, time
  within 2 minutes). The replay's W2 ATR starts from the 2026-12-02 ATR (3-11 Dec not loaded).

PASS (pre-registered). A trade rule passes only if: avg $ a trade > 0 after costs in ALL three periods; t >= 2
  over the full sample; total still > 0 with the best 10 days (full sample) removed; and it beats the random
  baseline over the full sample with p < 0.05. W3 "has a place" as a flip signal if the mean move to the 15:55
  open in the turn direction is > 0 in all three periods and the failed-turn share over the full sample is below
  50% (judged for W3 and W3-flip separately). Variants counted: W0, W0b, W1, W2, C1, W3, W3-flip = 7; one pass
  near the line can come by luck.
Usage: python3 -I research/run_batch99.py > trader/research/batch99_out.txt
"""
import datetime as dt
import json
import math
import os
import statistics as st
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "trader-desk"))
sys.path.insert(0, HERE)
import run_batch88 as b88  # noqa: E402
import trend_turn_watch as tt  # noqa: E402
import trend_watcher as tw  # noqa: E402

NY = ZoneInfo("America/New_York")
START, END = dt.date(2016, 1, 4), dt.date(2026, 12, 2)
PERIODS = (("dev 2016-2021", START, dt.date(2021, 12, 31)),
           ("check 2022-2023", dt.date(2022, 1, 1), dt.date(2023, 12, 31)),
           ("hold 2024-2026", dt.date(2024, 1, 1), END))
ALL = ("all 2016-2026", START, END)
RISK, TAKE, MIN_DIST, MAX_TRADES = 100.0, 200.0, 0.05, 2
SLIP, COMM, MINC = 0.01, 0.0035, 0.35
FIRST_ENTRY, LAST_ENTRY, FLAT = 600, 930, 955
N_BOOT, SEED = 1000, 99
SCRATCH = "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad"
TODAY = dt.date(2026, 12, 14)
TODAY_FILE = os.environ.get("B99_TODAY", os.path.join(SCRATCH, "b99", "qqq_iex_1m_1214.json"))
WATCH_LOG = os.path.join(REPO, "trader", "desk", "watcher.jsonl")
RULES = ("W0", "W0b", "W1", "W2", "C1")
RULE_NAMES = {"W0": "the Watcher as built (CONFIRMED turn, stop idea, out 15:55)",
              "W0b": "W0 + take-profit at +$200",
              "W1": "W0 only with witnesses >= 3 of 5",
              "W2": "swing machine (confirmed swings, ATR buffers, exit on FAILED)",
              "C1": "Jose's candle count (+/-5 of 20, after a new day extreme in 60 min)"}


def cost(q):
    return 2 * SLIP * q + 2 * max(MINC, COMM * q)


def hm(m):
    return "%02d:%02d" % (m // 60, m % 60)


# ---------------------------------------------------------------- per-day helpers

def five_min(bars):
    B = []
    for i, x in enumerate(bars):
        k = (x["m"] - 570) // 5
        if B and B[-1]["k"] == k:
            b = B[-1]
            if x["h"] > b["h"]:
                b["h"], b["hi_i"] = x["h"], i
            if x["l"] < b["l"]:
                b["l"], b["lo_i"] = x["l"], i
            b["c"], b["last"] = x["c"], i
        else:
            B.append({"k": k, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "last": i, "hi_i": i, "lo_i": i})
    return B


class ATR(object):
    """5-minute ATR14 carried across days (first bar of a day: its own high - low)."""

    def __init__(self):
        self.trs = []
        self.prev = None

    def day(self, bars, B):
        pc = None
        for b in B:
            tr = b["h"] - b["l"] if pc is None else max(b["h"] - b["l"], abs(b["h"] - pc), abs(b["l"] - pc))
            pc = b["c"]
            self.trs.append(tr)
            if len(self.trs) > 14:
                self.trs.pop(0)
            b["atr"] = sum(self.trs) / len(self.trs)
        # ATR of the last completed 5-minute bar at each 1-minute close
        per_min, cur, j = [], self.prev, 0
        for i in range(len(bars)):
            while j < len(B) and B[j]["last"] < i:
                j += 1
            if j < len(B) and B[j]["last"] == i:
                cur = B[j]["atr"]
            per_min.append(cur)
        if B:
            self.prev = B[-1]["atr"]
        return per_min


def vwap_list(bars):
    out, pv, vv = [], 0.0, 0.0
    for x in bars:
        pv += (x["h"] + x["l"] + x["c"]) / 3.0 * x["v"]
        vv += x["v"]
        out.append(pv / vv if vv else x["c"])
    return out


def day_read(bars, i):
    """desk.trend_read DAY read (with the 14 Dec 11:51 fix) on the 10-minute bars completed by bar i's close."""
    now = bars[i]["m"] + 1
    g = {}
    for x in bars[:i + 1]:
        c = (x["m"] - 570) // 10
        if 570 + 10 * (c + 1) > now:
            continue
        if c in g:
            g[c][0], g[c][1] = max(g[c][0], x["h"]), min(g[c][1], x["l"])
        else:
            g[c] = [x["h"], x["l"]]
    m10 = [g[c] for c in sorted(g)]
    n = len(m10)
    if n < 3:
        return "NEUTRAL"
    hi_i = max(range(n), key=lambda q: (m10[q][0], q))
    lo_i = min(range(n), key=lambda q: (m10[q][1], -q))
    hi, lo = m10[hi_i][0], m10[lo_i][1]
    if hi_i > lo_i and hi_i <= n - 3 and all(x[0] < hi for x in m10[-2:]):
        return "DOWN"
    if lo_i > hi_i and lo_i <= n - 3 and all(x[1] > lo for x in m10[-2:]):
        return "UP"
    if lo_i > hi_i and lo_i >= n - 2:
        return "DOWN"
    if hi_i > lo_i and hi_i >= n - 2:
        return "UP"
    return "NEUTRAL"


def witnesses(bars, i, side, vw):
    r = {"DAY": day_read(bars, i), "last": bars[i]["c"], "vwap": vw[i]}
    n, _, det = tw.votes(bars[:i + 1], r, side)
    return n, det, r["DAY"]


def last_signal_index(bars, i_end):
    """Largest i with bar i + 1 existing, before i_end, and entry minute <= 15:30."""
    k = -1
    for i in range(len(bars) - 1):
        if i + 1 < i_end and bars[i + 1]["m"] <= LAST_ENTRY:
            k = i
    return k


# ---------------------------------------------------------------- signals

def watcher_events(bars, last_i):
    """Bar-by-bar replication of trend_watcher.main's turn alerts (read() imported unchanged)."""
    ev, said = [], set()
    for i in range(39, last_i + 1):
        b = bars[:i + 1]
        for side in (1, -1):
            r = tt.read(b, side)
            if not r:
                continue
            for flag in ("forming", "confirmed"):
                key = (side, r["extreme_time"], flag)
                if r[flag] and r["steps"] >= 3 and key not in said:
                    said.add(key)
                    ev.append((i, side, flag, r))
    return ev


def w2_events(bars, B):
    """Swing machine CONFIRMED signals: [(signal 1-minute index, side, stop, info)]."""
    out = []
    for side in (1, -1):
        if side > 0:
            h, lo, c = [b["h"] for b in B], [b["l"] for b in B], [b["c"] for b in B]
        else:
            h, lo, c = [-b["l"] for b in B], [-b["h"] for b in B], [-b["c"] for b in B]
        L0, s0, L2, s2, H1, done = float("inf"), -1, None, None, None, False
        for j in range(len(B)):
            a = B[j]["atr"]
            if lo[j] < L0:
                L0, s0, L2, s2, H1, done = lo[j], j, None, None, None, False
            if done:
                continue
            if L2 is not None and c[j] < L2 - 0.1 * a:
                L2, s2, H1 = None, None, None
            s = j - 2
            if s >= 0 and s > s0:
                left = all(lo[s] < lo[q] for q in (s - 1, s - 2) if q >= 0)
                right = lo[s] <= lo[s + 1] and lo[s] <= lo[s + 2]
                if left and right and lo[s] >= L0 + 0.1 * a:
                    L2, s2, H1 = lo[s], s, max(h[s0:s + 1])
            if L2 is not None and c[j] > H1 + 0.05 * a:
                done = True
                stop = L2 - 0.1 * a
                ext_i = B[s0]["lo_i"] if side > 0 else B[s0]["hi_i"]
                out.append((B[j]["last"], side, side * stop,
                            {"L2": side * L2, "extreme": side * L0, "ext_i": ext_i, "H1": side * H1, "atr": a}))
    return out


def c1_events(bars):
    out = []
    g = [1 if x["c"] > x["o"] else (-1 if x["c"] < x["o"] else 0) for x in bars]
    klo = khi = 0
    prevL = prevS = False
    for i in range(len(bars)):
        if bars[i]["l"] < bars[klo]["l"]:
            klo = i
        if bars[i]["h"] > bars[khi]["h"]:
            khi = i
        if i < 19:
            continue
        d = sum(g[i - 19:i + 1])
        cL = d >= 5 and klo >= i - 59
        cS = d <= -5 and khi >= i - 59
        if cL and not prevL:
            out.append((i, 1, bars[klo]["l"], {"d": d}))
        if cS and not prevS:
            out.append((i, -1, bars[khi]["h"], {"d": d}))
        prevL, prevS = cL, cS
    return out


# ---------------------------------------------------------------- trades

def walk(bars, e, i_end, side, entry, stop, qty, take=False):
    target = entry + side * TAKE / qty if take else None
    for j in range(e, i_end):
        x = bars[j]
        if side > 0:
            if x["o"] <= stop:
                return x["o"], j, "stop"
            if x["l"] <= stop:
                return stop, j, "stop"
            if target is not None:
                if x["o"] >= target:
                    return x["o"], j, "take"
                if x["h"] >= target:
                    return target, j, "take"
        else:
            if x["o"] >= stop:
                return x["o"], j, "stop"
            if x["h"] >= stop:
                return stop, j, "stop"
            if target is not None:
                if x["o"] <= target:
                    return x["o"], j, "take"
                if x["l"] <= target:
                    return target, j, "take"
    if i_end < len(bars):
        return bars[i_end]["o"], i_end, "15:55"
    return bars[-1]["c"], len(bars) - 1, "open (marked at last close)"


def walk_w2(bars, e, i_end, side, L2, B, lastmap):
    for j in range(e, i_end):
        k = lastmap.get(j)
        if k is not None and side * B[k]["c"] < side * L2 - 0.1 * B[k]["atr"]:
            if j + 1 < len(bars):
                return bars[j + 1]["o"], j + 1, "failed"
            return bars[j]["c"], j, "failed"
    if i_end < len(bars):
        return bars[i_end]["o"], i_end, "15:55"
    return bars[-1]["c"], len(bars) - 1, "open (marked at last close)"


def take_trades(sigs, bars, i_end, mode, skips, B=None, lastmap=None):
    """mode: 'plain', 'take', 'w2'. sigs: [(i, side, stop, info)]."""
    trades, last_exit, n = [], -1, 0
    for i, side, stop, info in sorted(sigs, key=lambda s: (s[0], -s[1])):
        e = i + 1
        why = None
        if e >= len(bars) or e >= i_end or not (FIRST_ENTRY <= bars[e]["m"] <= LAST_ENTRY):
            why = "entry minute outside 10:00-15:30"
        elif e <= last_exit:
            why = "position open"
        elif n >= MAX_TRADES:
            why = "2 trades already"
        else:
            entry = bars[e]["o"]
            dist = side * (entry - stop)
            if dist < MIN_DIST:
                why = "entry beyond the stop or stop < $0.05 away"
        if why:
            skips[why] = skips.get(why, 0) + 1
            continue
        qty = int(math.floor(RISK / dist + 1e-9))
        if mode == "w2":
            px, xj, xwhy = walk_w2(bars, e, i_end, side, info["L2"], B, lastmap)
        else:
            px, xj, xwhy = walk(bars, e, i_end, side, entry, stop, qty, mode == "take")
        pnl = side * (px - entry) * qty - cost(qty)
        trades.append({"i": i, "e": e, "m": bars[e]["m"], "side": side, "entry": entry, "stop": stop, "qty": qty,
                       "dist": dist, "exit": px, "xm": bars[xj]["m"], "why": xwhy, "pnl": pnl, "info": info})
        last_exit, n = xj, n + 1
    return trades


class Baseline(object):
    """Outcomes of random-time entries (all entry minutes 10:00..15:30) for a given side and stop distance."""

    def __init__(self, bars, i_end):
        self.bars = bars
        self.E = np.array([e for e in range(len(bars)) if FIRST_ENTRY <= bars[e]["m"] <= LAST_ENTRY and e < i_end])
        self.i_end = i_end
        self.O = np.array([x["o"] for x in bars])
        self.H = np.array([x["h"] for x in bars])
        self.L = np.array([x["l"] for x in bars])
        self.cache = {}
        self.exit_px = self.O[i_end]

    def runs(self, side):
        if side not in self.cache:
            J = np.arange(self.E[0], self.i_end)
            mask = J[None, :] >= self.E[:, None]
            lo = np.where(mask, self.L[J][None, :], np.inf)
            hi = np.where(mask, self.H[J][None, :], -np.inf)
            rmin = np.minimum.accumulate(lo, axis=1)
            rmax = np.maximum.accumulate(hi, axis=1)
            self.cache[side] = (J, rmin, rmax)
        return self.cache[side]

    def pnl(self, side, dist, take=False):
        J, rmin, rmax = self.runs(side)
        entry = self.O[self.E]
        qty = math.floor(RISK / dist + 1e-9)
        stop = entry - side * dist
        nJ = len(J)
        if side > 0:
            hs = rmin <= stop[:, None]
        else:
            hs = rmax >= stop[:, None]
        js = np.where(hs.any(axis=1), hs.argmax(axis=1), nJ)
        oj = self.O[J]
        px = np.full(len(entry), self.exit_px, dtype=float)
        has = js < nJ
        ojs = oj[np.minimum(js, nJ - 1)]
        stop_px = np.where(side * (ojs - stop) <= 0, ojs, stop)
        px = np.where(has, stop_px, px)
        if take:
            tgt = entry + side * TAKE / qty
            if side > 0:
                ht = rmax >= tgt[:, None]
            else:
                ht = rmin <= tgt[:, None]
            jt = np.where(ht.any(axis=1), ht.argmax(axis=1), nJ)
            ojt = oj[np.minimum(jt, nJ - 1)]
            tgt_px = np.where(side * (ojt - tgt) >= 0, ojt, tgt)
            px = np.where(jt < js, tgt_px, px)
        return side * (px - entry) * qty - cost(qty)

    def move(self, side):
        entry = self.O[self.E]
        return side * (self.exit_px - entry) / entry * 100.0


# ---------------------------------------------------------------- W3

def turn_stats(bars, i_end, i, side, extreme, ext_m, atr):
    e = i + 1
    P = bars[e]["o"]
    C = bars[i_end]["o"]
    me = bars[e]["m"]

    def at(mins):
        for j in range(e, i_end + 1):
            if bars[j]["m"] >= me + mins:
                return bars[j]["o"]
        return C
    p30, p60 = at(30), at(60)
    failed = any((x["l"] < extreme) if side > 0 else (x["h"] > extreme) for x in bars[e:])
    tot = side * (C - extreme)
    done = 100.0 * side * (P - extreme) / tot if tot > 0 else None
    rec = {"side": side, "close_pct": side * (C - P) / P * 100, "m30_pct": side * (p30 - P) / P * 100,
           "m60_pct": side * (p60 - P) / P * 100, "failed": failed, "delay": me - ext_m, "done": done}
    if atr:
        rec.update(close_atr=side * (C - P) / atr, m30_atr=side * (p30 - P) / atr, m60_atr=side * (p60 - P) / atr)
    return rec


# ---------------------------------------------------------------- one day

def run_day(bars, i_end, atr_min, B, bl=None):
    """All signals, trades and turn records of one day. bl: Baseline or None."""
    res = {"trades": {r: [] for r in RULES}, "turns": [], "turns_w2": [], "skips": {r: {} for r in RULES},
           "events": []}
    vw = vwap_list(bars)
    last_i = last_signal_index(bars, i_end)
    ev = watcher_events(bars, last_i)
    res["events"] = ev
    conf = []
    m_of = {x["hm"]: x["m"] for x in bars}
    for i, side, flag, r in ev:
        if flag != "confirmed":
            continue
        n, det, dread = witnesses(bars, i, side, vw)
        info = {"score": n, "det": det, "day": dread, "r": r}
        conf.append((i, side, r["stop_idea"], info))
        if i + 1 < i_end and FIRST_ENTRY <= bars[i + 1]["m"] <= LAST_ENTRY and i_end < len(bars):
            rec = turn_stats(bars, i_end, i, side, r["extreme"], m_of[r["extreme_time"]], atr_min[i])
            rec["score"] = n
            res["turns"].append(rec)
    res["trades"]["W0"] = take_trades(conf, bars, i_end, "plain", res["skips"]["W0"])
    res["trades"]["W0b"] = take_trades(conf, bars, i_end, "take", res["skips"]["W0b"])
    res["trades"]["W1"] = take_trades([s for s in conf if s[3]["score"] >= 3], bars, i_end, "plain",
                                      res["skips"]["W1"])
    lastmap = {b["last"]: k for k, b in enumerate(B)}
    w2 = w2_events(bars, B)
    res["w2_events"] = w2
    res["trades"]["W2"] = take_trades(w2, bars, i_end, "w2", res["skips"]["W2"], B, lastmap)
    for i, side, stop, info in w2:
        if i + 1 < i_end and FIRST_ENTRY <= bars[i + 1]["m"] <= LAST_ENTRY and i_end < len(bars):
            res["turns_w2"].append(turn_stats(bars, i_end, i, side, info["extreme"], bars[info["ext_i"]]["m"],
                                              atr_min[i]))
    c1 = c1_events(bars)
    res["c1_events"] = c1
    res["trades"]["C1"] = take_trades(c1, bars, i_end, "plain", res["skips"]["C1"])
    if bl is not None:
        for rule in RULES:
            for t in res["trades"][rule]:
                v = bl.pnl(t["side"], t["dist"], rule == "W0b")
                t["base"] = v.astype(np.float32)
                k = np.searchsorted(bl.E, t["e"])
                t["base_match"] = (rule == "W2") or (k < len(bl.E) and bl.E[k] == t["e"]
                                                     and abs(float(v[k]) - t["pnl"]) < 0.01)
        moves = {1: bl.move(1).astype(np.float32), -1: bl.move(-1).astype(np.float32)}
        for rec in res["turns"] + res["turns_w2"]:
            rec["base"] = moves[rec["side"]]
    return res


# ---------------------------------------------------------------- statistics

def stats(xs):
    n = len(xs)
    if not n:
        return {"n": 0, "win": 0.0, "total": 0.0, "avg": 0.0, "t": 0.0}
    a = sum(xs) / n
    sd = st.stdev(xs) if n > 1 else 0.0
    return {"n": n, "win": 100.0 * sum(1 for x in xs if x > 0) / n, "total": sum(xs), "avg": a,
            "t": a / (sd / n ** 0.5) if sd else 0.0}


def in_p(d, p):
    return p[1] <= d <= p[2]


def boot(vecs, actual, rng):
    if not vecs:
        return 0.0, 1.0
    acc = np.zeros(N_BOOT)
    for v in vecs:
        acc += v[rng.integers(0, len(v), N_BOOT)]
    acc /= len(vecs)
    return float(acc.mean()), (1 + int((acc >= actual - 1e-12).sum())) / (N_BOOT + 1.0)


def daily(rows):
    D = {}
    for d, t in rows:
        D[d] = D.get(d, 0.0) + t["pnl"]
    return D


def maxdd(D):
    peak = cum = dd = 0.0
    for d in sorted(D):
        cum += D[d]
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    return dd


def period_block(rows, rng):
    s = stats([t["pnl"] for _, t in rows])
    D = daily(rows)
    best = sorted(D, key=lambda d: D[d], reverse=True)[:10]
    bset = set(best)
    top = sum(D[d] for d in best)
    rest = stats([t["pnl"] for d, t in rows if d not in bset])
    lo = stats([t["pnl"] for _, t in rows if t["side"] > 0])
    sh = stats([t["pnl"] for _, t in rows if t["side"] < 0])
    bmean, bp = boot([t["base"] for _, t in rows if "base" in t], s["avg"], rng)
    return {"s": s, "worst": min(D.values()) if D else 0.0, "dd": maxdd(D), "top": top,
            "share": (100.0 * top / s["total"]) if s["total"] > 0 else None, "rest": rest, "lo": lo, "sh": sh,
            "bmean": bmean, "bp": bp, "days": len(D)}


def print_rule(rule, rows, skips, rng):
    print("== %s %s" % (rule, RULE_NAMES[rule]))
    out = {}
    for p in PERIODS + (ALL,):
        sel = [(d, t) for d, t in rows if in_p(d, p)]
        b = period_block(sel, rng)
        out[p[0]] = b
        s = b["s"]
        print("   %-16s n %5d (days %4d) win %5.1f%% avg $%+7.2f total $%+9.0f t %+5.2f | worst day $%+7.0f maxDD $%+8.0f"
              " | best10 $%+7.0f (%s of total) | w/o best10 n %5d avg $%+7.2f total $%+9.0f t %+5.2f" % (
                  p[0], s["n"], b["days"], s["win"], s["avg"], s["total"], s["t"], b["worst"], b["dd"], b["top"],
                  ("%.0f%%" % b["share"]) if b["share"] is not None else "n/a", b["rest"]["n"], b["rest"]["avg"],
                  b["rest"]["total"], b["rest"]["t"]))
        print("   %-16s long n %5d avg $%+7.2f t %+5.2f | short n %5d avg $%+7.2f t %+5.2f | random-time baseline"
              " avg $%+7.2f, p(rule <= random) %.3f" % (
                  "", b["lo"]["n"], b["lo"]["avg"], b["lo"]["t"], b["sh"]["n"], b["sh"]["avg"], b["sh"]["t"],
                  b["bmean"], b["bp"]))
    whys = {}
    for _, t in rows:
        w = whys.setdefault(t["why"], [0, 0.0])
        w[0] += 1
        w[1] += t["pnl"]
    print("   exits: " + "; ".join("%s %d ($%+.0f)" % (k, v[0], v[1]) for k, v in sorted(whys.items())))
    print("   signals not taken: " + ("; ".join("%s %d" % kv for kv in sorted(skips.items())) or "none"))
    if rows:
        print("   avg shares %.0f; avg stop distance $%.3f; avg entry %s" % (
            sum(t["qty"] for _, t in rows) / len(rows), sum(t["dist"] for _, t in rows) / len(rows),
            hm(int(sum(t["m"] for _, t in rows) / len(rows)))))
    for y in range(2016, 2027):
        s = stats([t["pnl"] for d, t in rows if d.year == y])
        print("     %d n %4d win %5.1f%% total $%+8.0f avg $%+7.2f" % (y, s["n"], s["win"], s["total"], s["avg"]))
    a = out[ALL[0]]
    ok_periods = all(out[p[0]]["s"]["n"] > 0 and out[p[0]]["s"]["avg"] > 0 for p in PERIODS)
    ok_t = a["s"]["t"] >= 2
    ok_rest = a["rest"]["total"] > 0
    ok_base = a["bp"] < 0.05
    verdict = ok_periods and ok_t and ok_rest and ok_base
    print("   PASS TEST: avg > 0 in all 3 periods %s; t >= 2 full %s (t %+.2f); w/o best 10 days > 0 %s ($%+.0f);"
          " beats random p < 0.05 %s (p %.3f) -> %s" % (
              "yes" if ok_periods else "NO", "yes" if ok_t else "NO", a["s"]["t"], "yes" if ok_rest else "NO",
              a["rest"]["total"], "yes" if ok_base else "NO", a["bp"], "PASS" if verdict else "FAIL"))
    print()
    return out, verdict


def print_turns(tag, rows, rng):
    print("== %s" % tag)
    res = {}
    for p in PERIODS + (ALL,):
        sel = [r for d, r in rows if in_p(d, p)]
        n = len(sel)
        if not n:
            print("   %-16s no turns" % p[0])
            res[p[0]] = None
            continue
        cl = stats([r["close_pct"] for r in sel])
        ca = [r["close_atr"] for r in sel if "close_atr" in r]
        m30 = sum(r["m30_pct"] for r in sel) / n
        m60 = sum(r["m60_pct"] for r in sel) / n
        a30 = [r["m30_atr"] for r in sel if "m30_atr" in r]
        a60 = [r["m60_atr"] for r in sel if "m60_atr" in r]
        fail = 100.0 * sum(1 for r in sel if r["failed"]) / n
        delay = st.median([r["delay"] for r in sel])
        dn = [r["done"] for r in sel if r["done"] is not None]
        bmean, bp = boot([r["base"] for r in sel if "base" in r], cl["avg"], rng)
        res[p[0]] = {"n": n, "close": cl["avg"], "fail": fail, "t": cl["t"], "bp": bp, "bmean": bmean,
                     "delay": delay, "done": st.median(dn) if dn else None}
        print("   %-16s turns %5d (up %d, down %d) | to 15:55: avg %+.3f%% (t %+.2f, positive %.0f%%), median %+.3f%%,"
              " avg %+.2f ATR | +30 min avg %+.3f%% (%+.2f ATR) | +60 min avg %+.3f%% (%+.2f ATR)" % (
                  p[0], n, sum(1 for r in sel if r["side"] > 0), sum(1 for r in sel if r["side"] < 0), cl["avg"],
                  cl["t"], cl["win"], st.median([r["close_pct"] for r in sel]), sum(ca) / len(ca) if ca else 0.0,
                  m30, sum(a30) / len(a30) if a30 else 0.0, m60, sum(a60) / len(a60) if a60 else 0.0))
        print("   %-16s failed (day extreme broken later) %.1f%%, held to the close %.1f%% | delay from the extreme:"
              " median %.0f min (p25 %.0f, p75 %.0f) | share of the extreme-to-15:55 move already done at the"
              " signal: median %s (n %d; >100%% in %.0f%%) | random time to 15:55 avg %+.3f%%, p %.3f" % (
                  "", fail, 100 - fail, delay, np.percentile([r["delay"] for r in sel], 25),
                  np.percentile([r["delay"] for r in sel], 75),
                  ("%.0f%%" % st.median(dn)) if dn else "n/a", len(dn),
                  100.0 * sum(1 for x in dn if x > 100) / len(dn) if dn else 0.0, bmean, bp))
    up = all(res[p[0]] is not None and res[p[0]]["close"] > 0 for p in PERIODS)
    fl = res[ALL[0]] is not None and res[ALL[0]]["fail"] < 50
    print("   FLIP TEST: move to 15:55 > 0 in all 3 periods %s; failed share < 50%% (full) %s -> %s" % (
        "yes" if up else "NO", "yes" if fl else "NO", "HAS A PLACE" if (up and fl) else "FAIL"))
    print()
    return res, up and fl


# ---------------------------------------------------------------- 14 Dec 2026 replay

def load_today():
    if not os.path.exists(TODAY_FILE):
        return None, None
    j = json.load(open(TODAY_FILE))
    asof = os.path.getmtime(TODAY_FILE)
    bars = []
    for x in j.get("bars") or []:
        t = dt.datetime.fromisoformat(x["t"].replace("Z", "+00:00"))
        ts = int(t.timestamp())
        n = t.astimezone(NY)
        m = n.hour * 60 + n.minute
        if n.date() != TODAY or not 570 <= m < 960 or ts + 60 > asof:
            continue
        bars.append({"t": ts, "m": m, "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x["v"] or 0,
                     "hm": hm(m)})
    return bars, asof


def replay_today(atr_prev):
    print("REPLAY 14 Dec 2026 (Alpaca IEX 1-minute QQQ, %s)" % TODAY_FILE)
    bars, asof = load_today()
    if not bars:
        print("   no bars for 14 Dec 2026\n")
        return None
    print("   %d regular-session bars closed by the file time %s New York (%s..%s); the day is not over" % (
        len(bars), dt.datetime.fromtimestamp(asof, NY).strftime("%H:%M:%S"), bars[0]["hm"], bars[-1]["hm"]))
    lo = min(bars, key=lambda x: x["l"])
    hi = max(bars, key=lambda x: x["h"])
    print("   day high %.2f at %s, day low %.2f at %s, last close %.2f" % (hi["h"], hi["hm"], lo["l"], lo["hm"],
                                                                       bars[-1]["c"]))
    vw = vwap_list(bars)
    ev = watcher_events(bars, len(bars) - 1)
    print("   replication events (completed bars only; time = the last completed bar, as the live 'time'):")
    rep = []
    for i, side, flag, r in ev:
        n, det, dread = witnesses(bars, i, side, vw)
        rep.append((r["time"], "UP" if side > 0 else "DOWN", flag.upper(), r["extreme_time"], r["ceiling"],
                    r["stop_idea"]))
        print("      %s %-4s %-9s extreme %.2f at %s | steps %d | %s %.2f | last %.2f | stop idea %.3f | witnesses"
              " %d of 5 (%s; DAY %s)" % (
                  r["time"], "UP" if side > 0 else "DOWN", flag.upper(), r["extreme"], r["extreme_time"], r["steps"],
                  "ceiling" if side > 0 else "floor", r["ceiling"], r["last"], r["stop_idea"], n,
                  ", ".join("%s %s" % (k, "yes" if v else "no") for k, v in det.items()), dread))
    live = []
    if os.path.exists(WATCH_LOG):
        for line in open(WATCH_LOG):
            try:
                x = json.loads(line)
            except ValueError:
                continue
            if x.get("kind") == "turn" and x.get("date", TODAY.isoformat()) == TODAY.isoformat():
                live.append(x)
    print("   live alerts in trader/desk/watcher.jsonl (%d):" % len(live))
    for x in live:
        print("      %s %-4s %-9s extreme %.2f at %s | steps %d | ceiling/floor %.2f | last %.2f | stop idea %.3f%s" % (
            x["time"], x["dir"], x["stage"], x["extreme"], x["extreme_time"], x["steps"], x["ceiling"], x["last"],
            x["stop_idea"], (" | witnesses %d of %d" % (x["votes"], x["of"])) if "votes" in x else ""))
    for stage in ("FORMING", "CONFIRMED"):
        lv = [x for x in live if x["dir"] == "UP" and x["stage"] == stage]
        rp = [x for x in rep if x[1] == "UP" and x[2] == stage]
        if lv and any(x[3] == lv[0]["extreme_time"] for x in rp):
            rp = [x for x in rp if x[3] == lv[0]["extreme_time"]]   # the same day low as the live alert
        if lv and rp:
            a, b = lv[0], rp[0]
            dm = abs(int(a["time"][:2]) * 60 + int(a["time"][3:]) - int(b[0][:2]) * 60 - int(b[0][3:]))
            same = a["extreme_time"] == b[3] and abs(a["ceiling"] - b[4]) < 0.005 and dm <= 2
            print("   first %s UP: live %s (extreme %s, ceiling %.2f) vs replication %s (extreme %s, ceiling %.2f)"
                  " -> %s" % (stage, a["time"], a["extreme_time"], a["ceiling"], b[0], b[3], b[4],
                              "MATCH" if same else "DIFFERENT (time within 2 min, same extreme and ceiling needed)"))
        else:
            print("   first %s UP: live %s, replication %s" % (stage, lv[0]["time"] if lv else "none",
                                                               rp[0][0] if rp else "none"))
    B = five_min(bars)
    at = ATR()
    if atr_prev is not None:
        at.trs = list(atr_prev)
    atr_min = at.day(bars, B)
    i_end = next((k for k, x in enumerate(bars) if x["m"] >= FLAT), len(bars))
    res = run_day(bars, i_end, atr_min, B)
    for rule in RULES:
        T = res["trades"][rule]
        print("   %s: %d trades $%+.2f" % (rule, len(T), sum(t["pnl"] for t in T)))
        for t in T:
            sc = t["info"].get("score") if isinstance(t["info"], dict) else None
            print("      %s %s entry %.2f stop %.3f shares %d -> %s %.2f (%s) $%+.2f%s" % (
                hm(t["m"]), "long" if t["side"] > 0 else "short", t["entry"], t["stop"], t["qty"], hm(t["xm"]),
                t["exit"], t["why"], t["pnl"], (" | witnesses %d" % sc) if sc is not None else ""))
    for i, side, stop, info in res["w2_events"]:
        print("   W2 CONFIRMED %s at %s: extreme %.2f, higher low/high %.2f, H1 %.2f, ATR %.3f, stop %.3f" % (
            "UP" if side > 0 else "DOWN", bars[i]["hm"], info["extreme"], info["L2"], info["H1"], info["atr"], stop))
    print()
    return rep


# ---------------------------------------------------------------- main

def main():
    days = b88.load()
    print("Batch 99: THE WATCHER backtest (W0 as built, W0b +$200 take, W1 witnesses >= 3, W2 swing machine,")
    print("C1 candle count, W3 turn as a flip signal), QQQ 1-minute SIP %s..%s, $100 risk, 1 cent a side +"
          " $0.0035/share. Rules committed before the run.\n" % (START, END))
    sys.stdout.flush()
    rows = {r: [] for r in RULES}
    turns, turns_w2 = [], []
    skips = {r: {} for r in RULES}
    nconf = nform = 0
    mism = {r: 0 for r in RULES}
    at = ATR()
    ndays = 0
    yr = None
    for d in sorted(days):
        if d > END:
            break
        bars = days[d]
        for x in bars:
            x["hm"] = hm(x["m"])
        B = five_min(bars)
        atr_min = at.day(bars, B)
        if d < START or b88.dix.is_early_close(d) or len(bars) < 385 or bars[-1]["m"] < FLAT:
            continue
        i_end = next(k for k, x in enumerate(bars) if x["m"] >= FLAT)
        if d.year != yr:
            yr = d.year
            sys.stderr.write("year %d\n" % yr)
            sys.stderr.flush()
        ndays += 1
        res = run_day(bars, i_end, atr_min, B, Baseline(bars, i_end))
        nform += sum(1 for e in res["events"] if e[2] == "forming")
        nconf += sum(1 for e in res["events"] if e[2] == "confirmed")
        for r in RULES:
            for t in res["trades"][r]:
                rows[r].append((d, t))
                if not t["base_match"]:
                    mism[r] += 1
            for k, v in res["skips"][r].items():
                skips[r][k] = skips[r].get(k, 0) + v
        turns += [(d, x) for x in res["turns"]]
        turns_w2 += [(d, x) for x in res["turns_w2"]]
    atr_prev = list(at.trs)
    del days
    rng = np.random.default_rng(SEED)
    print("%d trade days; Watcher events before 15:30: %d FORMING, %d CONFIRMED (both directions)" % (
        ndays, nform, nconf))
    print("check: random-baseline engine reproduces each actual trade at its own entry minute (W2 excluded): "
          + ", ".join("%s %d mismatches" % (r, mism[r]) for r in RULES if r != "W2"))
    print()
    print("TRADE RULES ($ per trade after costs)\n")
    V = {}
    for r in RULES:
        V[r] = print_rule(r, rows[r], skips[r], rng)
        sys.stdout.flush()
    print("W0 TRADES BY WITNESS SCORE (votes at the signal bar)")
    for sc in range(6):
        for p in PERIODS + (ALL,):
            s = stats([t["pnl"] for d, t in rows["W0"] if t["info"]["score"] == sc and in_p(d, p)])
            print("   score %d %-16s n %5d win %5.1f%% avg $%+7.2f total $%+9.0f t %+5.2f" % (
                sc, p[0], s["n"], s["win"], s["avg"], s["total"], s["t"]))
    print("   each witness alone (W0 trades, full sample): yes vs no")
    for k in ("count", "size", "volume", "day read", "vwap"):
        y = stats([t["pnl"] for _, t in rows["W0"] if t["info"]["det"][k]])
        n = stats([t["pnl"] for _, t in rows["W0"] if not t["info"]["det"][k]])
        print("   %-9s yes n %5d avg $%+7.2f t %+5.2f | no n %5d avg $%+7.2f t %+5.2f" % (
            k, y["n"], y["avg"], y["t"], n["n"], n["avg"], n["t"]))
    print()
    print("W3 THE TURN AS A TREND-FLIP SIGNAL (move in the turn direction from the next-bar open)\n")
    W3 = print_turns("W3 all Watcher CONFIRMED turns", turns, rng)
    W3f = print_turns("W3-flip Watcher CONFIRMED turns with witnesses >= 3", [(d, x) for d, x in turns
                                                                               if x["score"] >= 3], rng)
    print_turns("W3 by witness score <= 2 (information)", [(d, x) for d, x in turns if x["score"] <= 2], rng)
    print_turns("W3 on W2 swing-machine CONFIRMED turns (information)", turns_w2, rng)
    sys.stdout.flush()
    rep = replay_today(atr_prev)
    print("SUMMARY (pre-registered pass test)")
    for r in RULES:
        out, ok = V[r]
        a = out[ALL[0]]
        print("%-4s %s | full n %d avg $%+.2f t %+.2f | %s | w/o best10 $%+.0f | random avg $%+.2f p %.3f | %s" % (
            r, RULE_NAMES[r], a["s"]["n"], a["s"]["avg"], a["s"]["t"],
            " ".join("%s avg $%+.2f (n %d)" % (p[0].split(" ")[0], out[p[0]]["s"]["avg"], out[p[0]]["s"]["n"])
                     for p in PERIODS), a["rest"]["total"], a["bmean"], a["bp"], "PASS" if ok else "FAIL"))
    for tag, (res, ok) in (("W3", W3), ("W3-flip", W3f)):
        a = res[ALL[0]]
        print("%-7s turns %d | to 15:55 avg %s | failed %.1f%% | median delay %.0f min | random p %.3f | %s" % (
            tag, a["n"] if a else 0,
            " ".join("%s %+.3f%%" % (p[0].split(" ")[0], res[p[0]]["close"]) if res[p[0]] else "n/a"
                     for p in PERIODS),
            a["fail"] if a else 0, a["delay"] if a else 0, a["bp"] if a else 1, "HAS A PLACE" if ok else "FAIL"))
    print("14 Dec replication: %s" % ("see REPLAY above" if rep is not None else "no data"))


if __name__ == "__main__":
    main()
