"""Batch 142: OUT-OF-HOURS QQQ (PRE-MARKET 04:00-09:29 AND AFTER-HOURS 16:00-19:59), MENTAL STOPS, SPREAD COSTS.
Who asked: Major (the desk's reviewer; Jose: "his lead overrules my rules in this session"), Tue 15 Dec 2026 about
22:30 ET: "Can you work after working hours, meaning after 4:30, after 4 p.m., till 09:30, which is opening time? Can
you take trades during that time?" and then "yes run the out-of-hours backtest".
Today the desk trades only 09:30-15:54, flat by 15:54, $100 risk per trade, keeper (+$200 lock +$100, trail 0.5%, take
+$400), $750 daily loss limit, QQQ and TQQQ only. This batch asks whether seven simple out-of-hours lines would have
earned anything after REAL out-of-hours costs and order rules.
Research only: no orders, no broker calls (the only network calls are GET requests to Alpaca's MARKET DATA host
data.alpaca.markets/v2/stocks/bars; never a trading or account endpoint), nothing here changes trader-desk/,
trail_watch.py, research/jb1_bb.py, a card file or a scheduled task. THESE RULES, ARMS, ONE VALUE PER PARAMETER,
PERIODS AND THE PASS RULE WERE WRITTEN AND COMMITTED BEFORE THE FIRST FULL RUN. Before the commit the code ran only in
download mode (stores bars, looks at no outcome) and smoke mode (counts only, no $). Any later change is added below
as a labelled AMENDMENT, committed before the re-run.

DATA (new download, kept outside git)
  Source: Alpaca market data, GET https://data.alpaca.markets/v2/stocks/bars, timeframe 1Min, feed sip, adjustment
    all (splits and dividends; QQQ's dividend gaps vs the prior close are removed, TQQQ's splits handled), limit 10000,
    page_token paging, one symbol per request, one calendar year per paging chain, headers APCA-API-KEY-ID /
    APCA-API-SECRET-KEY set to "placeholder" (the session proxy injects the keys; no key is stored or printed). 0.35 s
    pause between requests; HTTP 429 / 5xx / network errors retried with backoff 2, 4, 8 .. 60 s, 8 tries.
    Period 2016-01-01 .. 2026-12-16T01:00Z (the end of Tue 15 Dec 2026's after-hours, the latest full day).
  Kept: every bar starting 04:00..19:59 New York. Storage
    /tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/b142/<SYM>.npz
    (env B142_DATA overrides): d (yyyymmdd NY), m (minute of the NY day of the bar START), o, h, l, c, v. Parsed with
    json only (python3 -I). QQQ is the test; TQQQ is downloaded for coverage and spread information only.
  Sessions: PM = bars 04:00..09:29 (minutes 240..569, 330 minutes); RTH = 09:30..15:59; AH = 16:00..19:59 (minutes
    960..1199, 240 minutes). Trade days = dates with at least one RTH bar. HALF DAY = a trade day whose last RTH bar
    starts before 15:00; on half days the after-hours session runs at other times, so half days are left out of every
    AH arm and of the AH coverage and spread. "Prior 16:00 close" = the close of the previous trade day's last RTH bar
    (the 15:59 bar on a normal day; 12:59 after a half day).
  OVERNIGHT 20:00-04:00 is NOT backtested: there is no history for it here (Alpaca's overnight venue is new and its
    bars are not in this feed's past). Said so in the output.
  COVERAGE (reported per year): share of PM minutes (330 a day) and AH minutes (240 a full day) that have a bar.

EXECUTION MODEL (pre-registered; meant to match what Alpaca really allows)
  Alpaca takes only LIMIT orders with extended_hours=true in 04:00-09:30 and 16:00-20:00, and stop orders do not
  trigger outside regular hours. Therefore:
  ENTRY: a marketable limit order sent when the decision minute T starts (after the bar T-1 has closed); it fills at
    the OPEN of the first bar starting in T .. T+4 (the order lives 5 minutes); no bar in those 5 minutes = no fill,
    no trade. The entry reference price P = that bar's open; the fill is P + half-spread (long) or P - half-spread.
  STOP: MENTAL. A watcher reads each CLOSED 1-minute bar, the entry bar included. If the close is at or beyond the stop
    (long: close <= stop; short: close >= stop), the position is closed with a marketable limit at the OPEN of the
    NEXT bar in the session (minus / plus half a spread), which can be far worse than the stop. A minute with no bar
    = no fill that minute (the exit waits for the next bar).
  KEEPER (as the desk, all on CLOSED bars only), in this order at each bar's close:
    1. take: open profit at the close (side x (close - P) x shares) >= +$400 -> exit at the next bar's open;
    2. stop: close at or beyond the current stop -> exit at the next bar's open;
    3. update: best close so far; once the best close's open profit has reached +$200 (armed, stays armed), the stop
       becomes the most favourable of (the stop so far, P + side x 100 / shares (lock +$100), best close x (1 - side x
       0.005) (trail 0.5%)), moving only in the trade's favour.
  TARGET (PM-REV only): a resting sell (buy) limit at the target placed right after the entry fill; it fills AT the
    target when a bar from the entry bar on trades through it by a cent (long: high >= target + 0.01; short: low <=
    target - 0.01), checked before the bar's close checks. [Replaced by amendment A2: open or close, not the wick.] A limit fill pays commission but no half-spread.
  TIME EXIT: when the clock reaches the arm's exit minute X with the position open, a marketable limit fills at the
    open of the first bar starting in X .. the session's last minute (PM 09:29, AH 19:59). PM only: if there is no
    09:29 bar, the fill is the open of the 09:30 bar (the opening print, the first chance; PM half-spread). Bars
    starting at or after X are not read by the stop / keeper. Every position is flat by 09:29 (PM) or 19:59 (AH);
    nothing is held into the regular session or overnight.
  STRANDED: if an exit is due and no later bar exists in the session, the position is closed at the last bar's close
    with TWICE the half-spread on that side (counted and reported as "stranded").
  SIZE: shares = floor(100 / |P - stop|) at the initial stop; no trade if |P - stop| < 0.05% of P, if the stop is on
    the wrong side of P, or if shares < 1.
  ONE POSITION AT A TIME per arm. DAILY LIMIT per arm and calendar date: no new entry when (realised loss so far that
    date at base cost) + $100 > $750.
  COST, per share per side: c = 0.01 (commission-equivalent) + h(s, y), h = half the estimated spread.
    Estimated spread S(s, y) = 0.5 x median over all bars of session s (PM or AH) in calendar year y of (high - low),
    in dollars, from that symbol's bars; h(s, y) = S(s, y) / 2 = 0.25 x median(high - low).
    Exact formula: per side cost = 0.01 + 0.25 x median_{bars of session s, year y}(high - low).
    Trade $ (base) = side x (exit ref - P) x shares - shares x (c_in + c_out); a limit target exit has c_out = 0.01.
    2x cost: shares x 2 x (c_in + c_out). Note: the year's median uses that whole year's bars (a cost parameter, not a
    signal); single-print bars have range 0, so in thin years the estimate can be LOW (stated in the output).
  "Fill worse than the stop": a stop or trail exit whose fill (exit ref -/+ half-spread) is beyond the stop price.

ARMS (exactly these; one value per parameter; no tuning). Decision minute T = when the order is sent.
  PM-MOM     p = close of the last bar starting 07:00..07:59; move = p / prior close - 1. If |move| > 0.30%: trade in the
             direction of the move at T = 08:00; stop 0.30% from P; exit X = 09:29.
  PM-REV     the same trigger, trade AGAINST it at 08:00; stop 0.30% from P; target = the prior close (no trade if P is
             already at or beyond the target); exit 09:29.
  MACRO-0830 volume spike at 08:30, a stand-in for a data release (no calendar): per-minute volume 08:00..08:29 with a
             missing minute = 0; needs at least 15 of those 30 minutes with a bar and median > 0. Spike when the MEAN
             per-minute volume of 08:30..08:34 (sum of their volume / 5) >= 5 x that median. (Reading of "the
             08:30-08:34 volume >= 5x the median per-minute volume": per minute against per minute, so the bar is
             not 5 x total vs 1 minute.) Move = close of the last bar in 08:30..08:34 minus the close of the last bar
             starting 07:30..08:29; trade its direction at T = 08:35 (no trade if 0 or no bar in the window); stop =
             low of the 08:30..08:34 bars - 0.01 (long) / high + 0.01 (short); exit 09:29.
  AH-CONT    full days only. move = RTH close (last RTH bar) / close of the last bar starting 15:00..15:29 - 1. If |move|
             > 0.20%: trade its direction at T = 16:05; stop 0.30% from P; exit X = 17:00.
  AH-REV     the same trigger, against it; stop 0.30%; exit 17:00.
  EXT-JB1    JB-1's Bollinger(20, 2) on 1-minute closes (population std), computed on each extended session's own bars
             only (PM 04:00..09:29; AH 16:00..19:59 on full days); bands reset each session; missing minutes are
             skipped (the bands run over bars). Signal at bar i (i >= 20th index, so both mid[i] and mid[i-1] exist):
             long when close[i] > upper[i] and mid[i] > mid[i-1]; short when close[i] < lower[i] and mid[i] < mid[i-1].
             G4-style direction filter: a long only when close[i] > the session's first price (open of its first bar)
             AND close[i] > the session VWAP through bar i (sum of typical price (h + l + c) / 3 x volume / sum of
             volume); short the mirror. T = start of the next minute. Stop: long mid[i] - 0.10, short mid[i] + 0.10,
             at most 0.25% from P (a farther stop is set at 0.25%). No new entry decision at or after 09:05 (PM) or
             19:35 (AH) (the desk's 15:30 vs 15:54 gap). Exit X = 09:29 (PM) / 19:59 (AH). Signals while in a
             position are ignored; after an exit at bar k's open, signals from bar k's close count again.
  EXT-NOISE  Card-2-style noise band, PM only. Check times T = 04:30, 05:00, .. 09:00 (every :00 and :30). Price p(T) =
             close of the last bar starting T-30 .. T-1 (none = no check). sigma(T) = mean of |p(T) / prior close - 1|
             over the 14 most recent PREVIOUS trade days that have p(T), looking back at most 40 trade days (fewer
             than 14 = no check). k = 1. Upper = prior close x (1 + sigma), lower = prior close x (1 - sigma). At a
             check with no position: p > upper -> long at T, stop = upper; p < lower -> short at T, stop = lower.
             Re-entry at a later check is allowed after an exit. Exit X = 09:29.

PERIODS: dev 2016-01-01..2021-12-31, check 2022-01-01..2023-12-31, hold 2024-01-01..2026-12-15.
PASS RULE (frozen): an arm passes only if, standalone at base cost, its $/trade is > 0 in dev, check and hold; the
  full-sample t of $/trade (base cost) >= 2; its $/trade is > 0 in all three periods at 2x cost; and a moving-block
  bootstrap of the arm's day-by-day $ at base cost (every trade day in the data, 0 on days without a trade; 20-day
  blocks, 1,000 draws, share of draws whose sum is > 0 = P(mean > 0); one generator, seed 142, drawn in arm order)
  >= 0.95. MULTIPLE TESTING: about 100 desk variants were tested this year plus these 7; any pass with bootstrap
  under 0.99 is flagged "could be luck".
REPORTED per arm: trades, win %, $/trade and total per period at 1x and 2x cost, t, bootstrap, exit mix, share of
  stop/trail exits that filled worse than the stop, worst gap beyond the stop ($), worst single loss ($), max
  drawdown (trades in entry order, base cost), stranded exits, longs / shorts. Also: coverage per year, the cost
  estimate per session and year (QQQ; TQQQ information), and the overnight note.
A PASS is evidence only: nothing is approved here; a new line goes to SHADOW first and live paper only on Jose's or
  Major's yes.
Usage:
  B142_DOWNLOAD=1 python3 -I research/run_batch142.py       (resumable: a symbol whose .npz exists is kept)
  B142_SMOKE=1 python3 -I research/run_batch142.py           (2016-01..2016-06, counts only, no $)
  nice -n 10 python3 -I research/run_batch142.py > trader/research/batch142_out.txt

AMENDMENTS (written after the first full run, committed before the re-run; the first run's output is kept as
trader/research/batch142_out_run1_registered.txt and both are reported):
  A1 (bug fix, HALF DAYS). The registered half-day test ("last RTH bar starts before 15:00") found 0 half days on QQQ,
    because on an early-close day the after-hours bars 13:00..15:59 sit in the RTH minutes. So on the 22 early closes
    the "prior close" and "RTH close" were after-hours prices, and the AH arms ran on those days. Fix: half days = the
    fixed NYSE early-close list 2016-2026 (HALF_DAYS below; checked against the data: on each of them the 13:00..15:59
    volume is <= 0.25 x the 09:30..12:59 volume, on every other day >= 0.325). On a half day the RTH session is
    09:30..12:59 (rclose = the last bar starting 09:30..12:59); the rest is as registered.
  A2 (fill model, TARGET). Found after looking at the first run's outcome (PM-REV passed strongly): most of PM-REV's
    target fills came only from a bar's WICK (high / low), mostly single stray prints far from the bar's open and
    close (median 38 bps beyond the bar body; e.g. 10 Aug 2018 08:00 bar o 171.14 h 172.14 l 171.14 c 171.14). A
    resting limit order would not be filled by such prints in thin extended-hours trading. New rule: the target limit
    fills AT the target only when the bar's OPEN or CLOSE is through the target by a cent (long: max(open, close) >=
    target + 0.01; short: min(open, close) <= target - 0.01). Everything else unchanged. Because A2 was chosen after
    seeing a result, PM-REV's amended result is treated as a NEW, post-hoc test: even a pass is "could be luck" and
    shadow-only at most. The output also shows each arm's $ by exit type (information).
"""
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

SYMBOLS = ["QQQ", "TQQQ"]
DATA_DIR = os.environ.get(
    "B142_DATA", "/tmp/claude-0/-home-user-day-trader-skill/05541b74-e0c0-560d-8eac-ecdef0010b25/scratchpad/b142")
URL = "https://data.alpaca.markets/v2/stocks/bars"
NY = ZoneInfo("America/New_York")
DL_START_YEAR, DL_END = 2016, "2026-12-16T01:00:00Z"
FIRST_DAY, LAST_DAY = 20160104, 20261215
PAUSE = 0.35
SEED = 142
RISK, LOCK_AT, LOCK, TRAIL, TAKE = 100.0, 200.0, 100.0, 0.005, 400.0
DAY_LIMIT = 750.0
COMM = 0.01
MIN_STOP = 0.0005
VALID = 5
PM0, PM1, RTH0, RTH1, AH0, AH1 = 240, 569, 570, 959, 960, 1199
HALF_DAYS = {20161125, 20170703, 20171124, 20180703, 20181123, 20181224, 20190703, 20191129, 20191224, 20201127,
             20201224, 20211126, 20221125, 20230703, 20231124, 20240703, 20241129, 20241224, 20250703, 20251128,
             20251224, 20261127}  # A1: NYSE early closes (13:00)
PERIODS = [("dev", 20160101, 20211231), ("check", 20220101, 20231231), ("hold", 20240101, 20261215)]
ARMS = ["PM-MOM", "PM-REV", "MACRO-0830", "AH-CONT", "AH-REV", "EXT-JB1", "EXT-NOISE"]
PRIOR_VARIANTS = 100


# ---------------------------------------------------------------- download (market data GET only)

def fetch(params):
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params), headers={
        "APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder", "Accept": "application/json"})
    last = ""
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8")), None
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:300]
            last = "HTTP %d: %s" % (e.code, body)
            if e.code == 429 or e.code >= 500:
                time.sleep(min(60, 2 ** (attempt + 1)))
                continue
            return None, last
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            last = "network: %s" % e
            time.sleep(min(60, 2 ** (attempt + 1)))
    return None, "gave up after 8 tries: " + last


def download_symbol(sym, log):
    path = os.path.join(DATA_DIR, sym + ".npz")
    if os.path.exists(path):
        log("%s: kept existing file" % sym)
        return
    cols = {k: [] for k in ("d", "m", "o", "h", "l", "c", "v")}
    nreq = 0
    end_year = int(DL_END[:4])
    for y in range(DL_START_YEAR, end_year + 1):
        start = "%d-01-01T00:00:00Z" % y
        end = DL_END if y == end_year else "%d-01-01T00:00:00Z" % (y + 1)
        token = None
        while True:
            params = {"symbols": sym, "timeframe": "1Min", "start": start, "end": end, "feed": "sip",
                      "adjustment": "all", "limit": 10000}
            if token:
                params["page_token"] = token
            js, err = fetch(params)
            nreq += 1
            time.sleep(PAUSE)
            if js is None:
                raise SystemExit("DOWNLOAD FAILED %s %d: %s" % (sym, y, err))
            for b in (js.get("bars") or {}).get(sym, []) or []:
                t = dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
                m = t.hour * 60 + t.minute
                if not (PM0 <= m <= AH1):
                    continue
                cols["d"].append(t.year * 10000 + t.month * 100 + t.day)
                cols["m"].append(m)
                for k in ("o", "h", "l", "c", "v"):
                    cols[k].append(float(b[k]))
            token = js.get("next_page_token")
            if not token:
                break
        log("%s: %d done, %d bars so far, %d requests" % (sym, y, len(cols["d"]), nreq))
    arr = {"d": np.array(cols["d"], dtype=np.int64), "m": np.array(cols["m"], dtype=np.int64)}
    for k in ("o", "h", "l", "c", "v"):
        arr[k] = np.array(cols[k], dtype=np.float64)
    order = np.lexsort((arr["m"], arr["d"]))
    for k in arr:
        arr[k] = arr[k][order]
    tmp = os.path.join(DATA_DIR, sym + ".tmp.npz")
    np.savez_compressed(tmp, **arr)
    os.replace(tmp, path)
    with open(os.path.join(DATA_DIR, sym + ".meta.json"), "w") as f:
        json.dump({"symbol": sym, "feed": "sip", "requests": nreq, "bars": int(len(arr["d"])),
                   "adjustment": "all", "timeframe": "1Min", "end": DL_END}, f)
    log("%s: saved %d bars, %d requests" % (sym, len(arr["d"]), nreq))


def download():
    os.makedirs(DATA_DIR, exist_ok=True)
    logf = open(os.path.join(DATA_DIR, "download_log.txt"), "a")
    t0 = time.time()

    def log(s):
        line = "%s %6.0fs %s" % (dt.datetime.now(NY).strftime("%H:%M:%S"), time.time() - t0, s)
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    for sym in SYMBOLS:
        download_symbol(sym, log)
    log("all done")


# ---------------------------------------------------------------- data

class Day:
    __slots__ = ("d", "m", "o", "h", "l", "c", "v", "pc", "half", "rclose")

    def __init__(self, d, m, o, h, l, c, v):
        self.d, self.m, self.o, self.h, self.l, self.c, self.v = d, m, o, h, l, c, v
        self.pc = None
        self.half = d in HALF_DAYS  # A1
        rth = np.nonzero((m >= RTH0) & (m <= (779 if self.half else RTH1)))[0]
        self.rclose = float(c[rth[-1]]) if len(rth) else None

    def first_at_or_after(self, lo, hi):
        """index of the first bar starting in lo..hi, or None."""
        i = int(np.searchsorted(self.m, lo))
        if i < len(self.m) and self.m[i] <= hi:
            return i
        return None

    def last_in(self, lo, hi):
        """index of the last bar starting in lo..hi, or None."""
        i = int(np.searchsorted(self.m, hi, side="right")) - 1
        if i >= 0 and self.m[i] >= lo:
            return i
        return None


def load(sym, lo=FIRST_DAY, hi=LAST_DAY):
    z = np.load(os.path.join(DATA_DIR, sym + ".npz"), allow_pickle=False)
    d = z["d"]
    keep = (d >= lo) & (d <= hi)
    a = {k: z[k][keep] for k in ("d", "m", "o", "h", "l", "c", "v")}
    cuts = np.nonzero(np.diff(a["d"]))[0] + 1
    starts = np.concatenate([[0], cuts])
    ends = np.concatenate([cuts, [len(a["d"])]])
    days = []
    for s, e in zip(starts, ends):
        D = Day(int(a["d"][s]), a["m"][s:e], a["o"][s:e], a["h"][s:e], a["l"][s:e], a["c"][s:e], a["v"][s:e])
        if D.rclose is None:
            continue  # no regular-session bar: not a trade day
        days.append(D)
    for i in range(1, len(days)):
        days[i].pc = days[i - 1].rclose
    return days


def coverage_and_spread(days):
    """per year: PM coverage, AH coverage (full days), median ranges -> half-spread per session."""
    out = {}
    years = sorted(set(D.d // 10000 for D in days))
    for y in years:
        dd = [D for D in days if D.d // 10000 == y]
        pm_n = sum(int(((D.m >= PM0) & (D.m <= PM1)).sum()) for D in dd)
        full = [D for D in dd if not D.half]
        ah_n = sum(int(((D.m >= AH0) & (D.m <= AH1)).sum()) for D in full)
        pm_r = np.concatenate([(D.h - D.l)[(D.m >= PM0) & (D.m <= PM1)] for D in dd])
        ah_r = np.concatenate([(D.h - D.l)[(D.m >= AH0) & (D.m <= AH1)] for D in full]) if full else np.array([])
        rth_r = np.concatenate([(D.h - D.l)[(D.m >= RTH0) & (D.m <= RTH1)] for D in dd])
        px = np.median(np.concatenate([D.c for D in dd]))
        out[y] = {
            "days": len(dd), "full": len(full),
            "pm_cov": pm_n / (330.0 * len(dd)) if dd else 0.0,
            "ah_cov": ah_n / (240.0 * len(full)) if full else 0.0,
            "pm_med": float(np.median(pm_r)) if len(pm_r) else float("nan"),
            "ah_med": float(np.median(ah_r)) if len(ah_r) else float("nan"),
            "rth_med": float(np.median(rth_r)) if len(rth_r) else float("nan"),
            "px": float(px),
        }
        out[y]["pm_spread"] = 0.5 * out[y]["pm_med"]
        out[y]["ah_spread"] = 0.5 * out[y]["ah_med"]
        out[y]["pm_h"] = out[y]["pm_spread"] / 2.0
        out[y]["ah_h"] = out[y]["ah_spread"] / 2.0
    return out


# ---------------------------------------------------------------- execution engine

def run_trade(D, side, T, stop_fn, X, s_end, hs, target=None):
    """One trade under the pre-registered execution model. Returns (trade dict, exit bar index) or (None, reason)."""
    i0 = D.first_at_or_after(T, min(T + VALID - 1, X - 1))
    if i0 is None:
        return None, "nofill"
    P = float(D.o[i0])
    stop = stop_fn(P)
    if stop is None:
        return None, "nostop"
    dist = side * (P - stop)
    if dist <= 0:
        return None, "wrongside"
    if dist < MIN_STOP * P:
        return None, "tight"
    sh = int(math.floor(RISK / dist + 1e-9))
    if sh < 1:
        return None, "size"
    if target is not None and side * (target - P) <= 0:
        return None, "pasttarget"
    stop0 = stop
    best = P
    armed = False
    n = len(D.m)
    j = i0
    kind = None
    ex_ref = None
    ex_i = None
    limit_exit = False
    stranded = False
    stop_at_exit = None
    while True:
        if j >= n or D.m[j] > s_end or D.m[j] >= X:
            # time exit
            k = D.first_at_or_after(X, s_end)
            if k is None and s_end == PM1:
                k = D.first_at_or_after(RTH0, RTH0)
            if k is not None and k >= j:
                kind, ex_ref, ex_i = "time", float(D.o[k]), k
            else:
                last = j - 1
                kind, ex_ref, ex_i, stranded = "time", float(D.c[last]), last, True
            break
        if target is not None and ((side > 0 and max(D.o[j], D.c[j]) >= target + 0.01) or
                                   (side < 0 and min(D.o[j], D.c[j]) <= target - 0.01)):  # A2: body, not wick
            kind, ex_ref, ex_i, limit_exit = "target", float(target), j, True
            break
        c = float(D.c[j])
        pnl = side * (c - P) * sh
        due = None
        if pnl >= TAKE:
            due = "take"
        elif side * (c - stop) <= 0:
            due = "trail" if armed else "stop"
        if due:
            stop_at_exit = stop
            k = j + 1
            if k < n and (D.m[k] <= s_end or (s_end == PM1 and D.m[k] == RTH0)):
                kind, ex_ref, ex_i = due, float(D.o[k]), k
            else:
                kind, ex_ref, ex_i, stranded = due, c, j, True
            break
        if side * c > side * best:
            best = c
        if side * (best - P) * sh >= LOCK_AT:
            armed = True
        if armed:
            lock = P + side * LOCK / sh
            trail = best * (1 - side * TRAIL)
            cand = [stop, lock, trail]
            stop = max(cand) if side > 0 else min(cand)
        j += 1
    h_in = hs
    h_out = 0.0 if limit_exit else (2 * hs if stranded else hs)
    c_in = COMM + h_in
    c_out = COMM + h_out
    gross = side * (ex_ref - P) * sh
    cost = sh * (c_in + c_out)
    worse = None
    gap = 0.0
    if kind in ("stop", "trail"):
        fill = ex_ref - side * h_out
        gap = side * (stop_at_exit - fill) * sh  # $ lost beyond the stop price (>0 = worse)
        worse = gap > 1e-9
    tr = {"d": D.d, "side": side, "sh": sh, "P": P, "stop0": stop0, "ex": ex_ref, "kind": kind,
          "pnl1": gross - cost, "pnl2": gross - 2 * cost, "worse": worse, "gap": gap, "stranded": stranded,
          "tin": int(D.m[i0]), "tout": int(D.m[ex_i]) if ex_i is not None else -1}
    nxt = ex_i + 1 if limit_exit else ex_i
    return tr, nxt


def pct_stop(pct, side):
    return lambda P: P * (1 - side * pct)


# ---------------------------------------------------------------- arms

def arm_pm_open(days, cs, rev):
    out = []
    for D in days:
        if D.pc is None:
            continue
        i = D.last_in(420, 479)
        if i is None:
            continue
        mv = D.c[i] / D.pc - 1
        if abs(mv) <= 0.003:
            continue
        side = (1 if mv > 0 else -1) * (-1 if rev else 1)
        hs = cs[D.d // 10000]["pm_h"]
        tr, _ = run_trade(D, side, 480, pct_stop(0.003, side), PM1, PM1, hs, target=D.pc if rev else None)
        if tr:
            out.append(tr)
    return out


def arm_macro(days, cs):
    out = []
    for D in days:
        if D.pc is None:
            continue
        sel = (D.m >= 480) & (D.m <= 509)
        if int(sel.sum()) < 15:
            continue
        vols = np.zeros(30)
        vols[D.m[sel] - 480] = D.v[sel]
        med = float(np.median(vols))
        if med <= 0:
            continue
        w = (D.m >= 510) & (D.m <= 514)
        if not w.any():
            continue
        if D.v[w].sum() / 5.0 < 5 * med:
            continue
        r = D.last_in(450, 509)
        if r is None:
            continue
        wi = np.nonzero(w)[0]
        mv = D.c[wi[-1]] - D.c[r]
        if mv == 0:
            continue
        side = 1 if mv > 0 else -1
        lo, hi = float(D.l[wi].min()), float(D.h[wi].max())
        st = (lo - 0.01) if side > 0 else (hi + 0.01)
        hs = cs[D.d // 10000]["pm_h"]
        tr, _ = run_trade(D, side, 515, lambda P, st=st: st, PM1, PM1, hs)
        if tr:
            out.append(tr)
    return out


def arm_ah(days, cs, rev):
    out = []
    for D in days:
        if D.half:
            continue
        i = D.last_in(900, 929)
        if i is None:
            continue
        mv = D.rclose / D.c[i] - 1
        if abs(mv) <= 0.002:
            continue
        side = (1 if mv > 0 else -1) * (-1 if rev else 1)
        hs = cs[D.d // 10000]["ah_h"]
        tr, _ = run_trade(D, side, 965, pct_stop(0.003, side), 1020, AH1, hs)
        if tr:
            out.append(tr)
    return out


def limit_ok(day_pnl, d):
    return max(0.0, -day_pnl.get(d, 0.0)) + RISK <= DAY_LIMIT


def arm_jb1(days, cs, counts=None):
    out = []
    day_pnl = {}
    for D in days:
        y = D.d // 10000
        sess = [(PM0, PM1, 545, cs[y]["pm_h"])]
        if not D.half:
            sess.append((AH0, AH1, 1175, cs[y]["ah_h"]))
        for s0, s1, last_dec, hs in sess:
            ix = np.nonzero((D.m >= s0) & (D.m <= s1))[0]
            if len(ix) < 21:
                continue
            c = D.c[ix]
            tp = (D.h[ix] + D.l[ix] + D.c[ix]) / 3.0
            v = D.v[ix]
            cv = np.cumsum(v)
            vwap = np.where(cv > 0, np.cumsum(tp * v) / np.maximum(cv, 1e-12), c)
            first = float(D.o[ix[0]])
            win = np.lib.stride_tricks.sliding_window_view(c, 20)
            mid = np.full(len(c), np.nan)
            sd = np.full(len(c), np.nan)
            mid[19:] = win.mean(axis=1)
            sd[19:] = win.std(axis=1)
            up, dn = mid + 2 * sd, mid - 2 * sd
            nxt_ok = 0
            for k in range(20, len(ix)):
                if k < nxt_ok:
                    continue
                T = int(D.m[ix[k]]) + 1
                if T >= last_dec:
                    break
                side = 0
                if c[k] > up[k] and mid[k] > mid[k - 1] and c[k] > first and c[k] > vwap[k]:
                    side = 1
                elif c[k] < dn[k] and mid[k] < mid[k - 1] and c[k] < first and c[k] < vwap[k]:
                    side = -1
                if not side:
                    continue
                if counts is not None:
                    counts["signals"] = counts.get("signals", 0) + 1
                if not limit_ok(day_pnl, D.d):
                    continue
                mk = float(mid[k])

                def sfn(P, mk=mk, side=side):
                    st = mk - side * 0.10
                    if side * (P - st) > 0.0025 * P:
                        st = P * (1 - side * 0.0025)
                    return st
                tr, nx = run_trade(D, side, T, sfn, s1, s1, hs)
                if tr is None:
                    continue
                out.append(tr)
                day_pnl[D.d] = day_pnl.get(D.d, 0.0) + tr["pnl1"]
                # signals count again from the exit bar's close (global index nx -> local)
                nxt_ok = int(np.searchsorted(ix, nx))
    return out


def arm_noise(days, cs):
    out = []
    day_pnl = {}
    checks = list(range(270, 541, 30))  # 04:30 .. 09:00
    hist = {T: [] for T in checks}  # list of (day index, abs move)
    for di, D in enumerate(days):
        if D.pc is None:
            continue
        p_at = {}
        for T in checks:
            i = D.last_in(T - 30, T - 1)
            if i is not None:
                p_at[T] = float(D.c[i])
        hs = cs[D.d // 10000]["pm_h"]
        busy_min = -1  # minute of the open position's exit; checks at or before it are ignored
        for T in checks:
            if T not in p_at:
                continue
            prev = [a for (k, a) in hist[T][-40:] if di - 40 <= k < di][-14:]
            if len(prev) < 14:
                continue
            sig = sum(prev) / 14.0
            if T <= busy_min:
                continue
            p = p_at[T]
            up, lo = D.pc * (1 + sig), D.pc * (1 - sig)
            if p > up:
                side, st = 1, up
            elif p < lo:
                side, st = -1, lo
            else:
                continue
            if not limit_ok(day_pnl, D.d):
                continue
            tr, nx = run_trade(D, side, T, lambda P, st=st: st, PM1, PM1, hs)
            if tr:
                out.append(tr)
                day_pnl[D.d] = day_pnl.get(D.d, 0.0) + tr["pnl1"]
                busy_min = tr["tout"]
        for T in checks:
            if T in p_at:
                hist[T].append((di, abs(p_at[T] / D.pc - 1)))
    return out


def run_arms(days, cs):
    return {
        "PM-MOM": arm_pm_open(days, cs, False),
        "PM-REV": arm_pm_open(days, cs, True),
        "MACRO-0830": arm_macro(days, cs),
        "AH-CONT": arm_ah(days, cs, False),
        "AH-REV": arm_ah(days, cs, True),
        "EXT-JB1": arm_jb1(days, cs),
        "EXT-NOISE": arm_noise(days, cs),
    }


# ---------------------------------------------------------------- stats

def maxdd(p):
    peak = cum = dd = 0.0
    for x in p:
        cum += x
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    return dd


def boot_share(diff, rng, block=20, nboot=1000):
    N = len(diff)
    if N == 0:
        return float("nan")
    b = min(block, N)
    nb = -(-N // b)
    starts = rng.integers(0, N - b + 1, size=(nboot, nb))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]).reshape(nboot, -1)[:, :N]
    return float((diff[idx].sum(axis=1) > 0).mean())


def tstat(x):
    x = np.asarray(x, dtype=float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / x.std(ddof=1) * math.sqrt(len(x)))


def per(trs, key, lo, hi):
    x = [t[key] for t in trs if lo <= t["d"] <= hi]
    return len(x), (sum(x) / len(x) if x else float("nan")), sum(x), (
        100.0 * sum(1 for v in x if v > 0) / len(x) if x else float("nan"))


# ---------------------------------------------------------------- report

def print_coverage(sym, cs):
    print("%s coverage and cost estimate per year (PM 04:00-09:29, 330 min/day; AH 16:00-19:59, 240 min/full day)" % sym)
    print("  per side cost = $0.01 + 0.25 x median(high - low) of that session's 1-min bars in that year")
    print("  %-5s %5s %5s | %7s %7s | %8s %8s %8s | %9s %9s | %8s %8s | %7s" % (
        "year", "days", "full", "PM cov", "AH cov", "PM medR", "AH medR", "RTH medR", "PM sprd", "AH sprd",
        "PM side", "AH side", "price"))
    for y in sorted(cs):
        r = cs[y]
        print("  %-5d %5d %5d | %6.1f%% %6.1f%% | %8.4f %8.4f %8.4f | %9.4f %9.4f | %8.4f %8.4f | %7.2f" % (
            y, r["days"], r["full"], 100 * r["pm_cov"], 100 * r["ah_cov"], r["pm_med"], r["ah_med"], r["rth_med"],
            r["pm_spread"], r["ah_spread"], COMM + r["pm_h"], COMM + r["ah_h"], r["px"]))
    print("  (medR = median 1-min high-low $; sprd = estimated spread = 0.5 x medR; side = cost per share per side;"
          " single-print bars have range 0, so thin years can UNDERSTATE the spread)")
    print()


def report(res, days):
    rng = np.random.default_rng(SEED)
    dates = [D.d for D in days]
    pos = {d: i for i, d in enumerate(dates)}
    hold_n = sum(1 for d in dates if d >= 20240101)
    print("PER ARM (standalone, $100 risk, keeper, base cost = 1x; 2x = double cost)")
    print("  %-11s %-6s %6s %6s %9s %10s %9s %10s" % ("arm", "period", "trades", "win%", "$/tr 1x", "total 1x",
                                                       "$/tr 2x", "total 2x"))
    summ = []
    for a in ARMS:
        trs = sorted(res[a], key=lambda t: (t["d"], t["tin"]))
        for name, lo, hi in PERIODS + [("all", 0, 99999999)]:
            n1, m1, s1, w1 = per(trs, "pnl1", lo, hi)
            n2, m2, s2, _ = per(trs, "pnl2", lo, hi)
            print("  %-11s %-6s %6d %6.1f %9.2f %10.0f %9.2f %10.0f" % (a, name, n1, w1, m1, s1, m2, s2))
        daily = np.zeros(len(dates))
        for t in trs:
            daily[pos[t["d"]]] += t["pnl1"]
        boot = boot_share(daily, rng)
        t1 = tstat([t["pnl1"] for t in trs])
        stops = [t for t in trs if t["kind"] in ("stop", "trail")]
        worse = sum(1 for t in stops if t["worse"])
        kinds = {}
        for t in trs:
            kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
        worst = min((t["pnl1"] for t in trs), default=float("nan"))
        wgap = max((t["gap"] for t in stops), default=0.0)
        dd = maxdd([t["pnl1"] for t in trs])
        strand = sum(1 for t in trs if t["stranded"])
        longs = [t["pnl1"] for t in trs if t["side"] > 0]
        shorts = [t["pnl1"] for t in trs if t["side"] < 0]
        byk = {}
        for t in trs:
            byk[t["kind"]] = byk.get(t["kind"], 0.0) + t["pnl1"]
        print("  %-11s $ by exit type (1x): %s" % (a, ", ".join("%s %.0f" % kv for kv in sorted(byk.items()))))
        print("  %-11s t %.2f | boot %.3f | exits %s | stop/trail exits worse than stop %d / %d (%.0f%%), worst gap "
              "$%.0f | worst loss $%.0f | maxDD $%.0f | stranded %d | longs %d ($%.0f) shorts %d ($%.0f) | median "
              "shares %s" % (
                  a, t1, boot, ", ".join("%s %d" % kv for kv in sorted(kinds.items())), worse, len(stops),
                  100.0 * worse / len(stops) if stops else 0.0, wgap, worst, dd, strand, len(longs), sum(longs),
                  len(shorts), sum(shorts), int(np.median([t["sh"] for t in trs])) if trs else 0))
        pm = [per(trs, "pnl1", lo, hi)[1] for _, lo, hi in PERIODS]
        pm2 = [per(trs, "pnl2", lo, hi)[1] for _, lo, hi in PERIODS]
        crit = []
        if not all(x > 0 for x in pm if not math.isnan(x)) or any(math.isnan(x) for x in pm):
            crit.append("1x period")
        if not (t1 >= 2):
            crit.append("t")
        if not all(x > 0 for x in pm2 if not math.isnan(x)) or any(math.isnan(x) for x in pm2):
            crit.append("2x period")
        if not (boot >= 0.95):
            crit.append("boot")
        ok = not crit
        flag = ""
        if ok and boot < 0.99:
            flag = " (could be luck: boot < 0.99 after about %d tests)" % (PRIOR_VARIANTS + len(ARMS))
        print("  %-11s %s%s" % (a, "PASS" if ok else "FAIL (" + ", ".join(crit) + ")", flag))
        print()
        summ.append((a, len(trs), pm, pm2, t1, boot, worst, ok, flag, dd))
    print("SUMMARY (one line per arm): trades | $/trade 1x dev/check/hold | $/trade 2x dev/check/hold | t | boot | "
          "worst loss | maxDD | verdict")
    for a, n, pm, pm2, t1, boot, worst, ok, flag, dd in summ:
        print("  %-11s %5d | %7.2f %7.2f %7.2f | %7.2f %7.2f %7.2f | %5.2f | %.3f | %6.0f | %6.0f | %s%s" % (
            a, n, pm[0], pm[1], pm[2], pm2[0], pm2[1], pm2[2], t1, boot, worst, dd, "PASS" if ok else "FAIL", flag))
    print("  (bootstrap: day-by-day $ over %d trade days, %d in hold; 20-day blocks, 1,000 draws, seed %d)" % (
        len(dates), hold_n, SEED))
    return summ


def smoke():
    days = load("QQQ", 20160104, 20160630)
    cs = coverage_and_spread(load("QQQ"))
    print("smoke: %d QQQ days 2016-01..06, half days %d, first pc set %s" % (
        len(days), sum(D.half for D in days), days[1].pc is not None))
    res = run_arms(days, cs)
    for a in ARMS:
        trs = res[a]
        kinds = {}
        for t in trs:
            kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
        bad_t = sum(1 for t in trs if not ((PM0 <= t["tin"] <= PM1 and (t["tout"] <= RTH0)) or
                                            (AH0 <= t["tin"] <= AH1 and t["tout"] <= AH1)))
        print("  %-11s trades %4d  longs %4d  exits %s  outside-session entries/exits %d  stranded %d" % (
            a, len(trs), sum(1 for t in trs if t["side"] > 0), kinds, bad_t, sum(1 for t in trs if t["stranded"])))
    print("smoke done (counts only, no $)")


def main():
    print("Batch 142: out-of-hours QQQ (pre-market 04:00-09:29, after-hours 16:00-19:59), mental stops, spread costs.")
    print("Research only; no orders. Overnight 20:00-04:00 is NOT backtested (no history in this feed).")
    print()
    for sym in SYMBOLS:
        if not os.path.exists(os.path.join(DATA_DIR, sym + ".npz")):
            print("%s: no data file (not downloaded)" % sym)
            continue
        dd = load(sym)
        print("%s: %d trade days %d..%d, %d half days" % (sym, len(dd), dd[0].d, dd[-1].d, sum(D.half for D in dd)))
        print_coverage(sym, coverage_and_spread(dd))
    days = load("QQQ")
    cs = coverage_and_spread(days)
    res = run_arms(days, cs)
    report(res, days)


if __name__ == "__main__":
    if os.environ.get("B142_DOWNLOAD") == "1":
        download()
    elif os.environ.get("B142_SMOKE") == "1":
        smoke()
    else:
        main()
